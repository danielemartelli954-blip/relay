"""Coordination between sessions: registry, advisory claims, conflicts and the event log.

State lives in .relay/coord.db at the root of the repository's main checkout, so sessions in
separate Git worktrees of one repository see each other. SQLite in WAL mode; every change is one
IMMEDIATE transaction, so concurrent sessions take turns instead of corrupting anything.
Nothing here runs in the background: sessions report themselves, silence makes them stale.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import re
import sqlite3
import subprocess
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path, PurePosixPath

from .engine import atomic_write
from .models import SECRETS, now
from .protocol import EVENT_TYPES, PATH_CLAIMS, SHARED_INFRA, Claim, Conflict, CoordEvent, Session, _resource_name, new_id

SCHEMA = 1
POLICIES = ("advisory", "review", "strict")
DEFAULTS = {"policy": "advisory", "stale_minutes": 30, "expire_hours": 24, "claim_minutes": 120,
            "event_days": 30}
ENDED = ("completed", "stopped")
SEVERITY = {"high": 3, "medium": 2, "low": 1}


class ConflictRefused(ValueError):
    """A claim was refused because the policy asks for approval first."""

    def __init__(self, conflicts: list[Conflict]):
        self.conflicts = conflicts
        super().__init__(f"{len(conflicts)} conflict(s); the policy asks for approval: "
                         "run again with --accept-conflict, or change the scope")


def _git(cwd: Path, *args: str) -> str | None:
    try:
        # As in engine._git: a repository's own config may name an fsmonitor program; never let git run it.
        done = subprocess.run(["git", "-c", "core.fsmonitor=false", *args], cwd=cwd, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def project_id(root: Path) -> str:
    """Same id as the dashboard uses for a project folder."""
    return hashlib.sha256(str(root).encode()).hexdigest()[:10]


def _posix(text: str) -> str:
    return text.replace("\\", "/").strip().removeprefix("./").rstrip("/")


def _static(pattern: str) -> str:
    """The part of a glob before its first wildcard: what it can match must start with this."""
    cut = min([i for i, ch in enumerate(pattern) if ch in "*?["] or [len(pattern)])
    return pattern[:cut]


def _within(child: str, parent: str) -> bool:
    return child == parent or child.startswith(parent.rstrip("/") + "/") or parent == ""


class Coord:
    def __init__(self, path: str | Path = "."):
        self.cwd = Path(path).resolve()
        top = _git(self.cwd, "rev-parse", "--show-toplevel")
        self.worktree = Path(top).resolve() if top else self.cwd
        common = _git(self.cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
        root = Path(common).resolve().parent if common and Path(common).name == ".git" else self.worktree
        self.root = root
        self.project_id = project_id(root)
        self.dir = root / ".relay"
        self.branch = _git(self.cwd, "rev-parse", "--abbrev-ref", "HEAD") if top else None

    # ------------------------------------------------------------------ storage

    def exists(self) -> bool:
        """Whether any session ever registered here. Reading never creates the state."""
        return (self.dir / "coord.db").is_file()

    @contextmanager
    def _db(self, write: bool = True):
        if self.exists() or write:
            self.dir.mkdir(exist_ok=True)
            ignore = self.dir / ".gitignore"
            if not ignore.exists():
                ignore.write_text("*\n", encoding="utf-8")
            target = self.dir / "coord.db"
        else:
            target = ":memory:"  # nothing registered yet: read an empty state, create no file
        db = sqlite3.connect(target, timeout=30, isolation_level=None)
        try:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA busy_timeout=30000")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA:
                raise ValueError("coordination state written by a newer Relay: update Relay")
            if version < SCHEMA:
                db.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
                db.execute("CREATE TABLE IF NOT EXISTS claims (id TEXT PRIMARY KEY, session TEXT NOT NULL, "
                           "status TEXT NOT NULL, body TEXT NOT NULL)")
                db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY AUTOINCREMENT, "
                           "id TEXT UNIQUE NOT NULL, idem TEXT UNIQUE NOT NULL, ts TEXT NOT NULL, "
                           "type TEXT NOT NULL, session TEXT, body TEXT NOT NULL)")
                db.execute("CREATE TABLE IF NOT EXISTS resolutions (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
                db.execute(f"PRAGMA user_version = {SCHEMA}")
            yield db
            db.execute("COMMIT")
        except sqlite3.OperationalError as error:
            raise ValueError(f"cannot use the coordination state right now ({error}): try again")
        except sqlite3.DatabaseError:
            raise ValueError("the coordination state is damaged: delete .relay/coord.db to start it again "
                             "(project memory is in state.db and is not affected)")
        finally:
            db.close()

    def settings(self) -> dict:
        f = self.dir / "coordination.json"
        try:
            saved = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        except ValueError:
            saved = {}
        merged = {**DEFAULTS, **{k: v for k, v in saved.items() if k in DEFAULTS}}
        if merged["policy"] not in POLICIES:
            merged["policy"] = "advisory"
        return merged

    def configure(self, key: str, value: str) -> dict:
        settings = self.settings()
        if key not in DEFAULTS:
            raise ValueError(f"unknown setting {key}: use one of {', '.join(DEFAULTS)}")
        if key == "policy":
            if value not in POLICIES:
                raise ValueError(f"policy is one of {', '.join(POLICIES)}")
            settings[key] = value
        else:
            if not value.isdigit() or int(value) < 1:
                raise ValueError(f"{key} needs a whole number above 0")
            settings[key] = int(value)
        self.dir.mkdir(exist_ok=True)
        atomic_write(self.dir / "coordination.json", json.dumps(settings, indent=1))
        return settings

    # ------------------------------------------------------------------ events

    def _emit(self, db, type: str, session_id: str | None, payload: dict, source: str,
              idem: str | None = None, evidence: list[str] | None = None) -> CoordEvent | None:
        event = CoordEvent(type=type, session_id=session_id, payload=payload, source=source,
                           project_id=self.project_id, evidence=evidence or [],
                           **({"idempotency_key": idem} if idem else {}))
        cursor = db.execute("INSERT OR IGNORE INTO events (id, idem, ts, type, session, body) VALUES (?,?,?,?,?,?)",
                            (event.event_id, event.idempotency_key, event.timestamp.isoformat(), type,
                             session_id, event.model_dump_json()))
        if not cursor.rowcount:
            return None  # same idempotency key: already recorded
        event.seq = cursor.lastrowid
        return event

    def emit(self, type: str, session_id: str | None, payload: dict | None = None, source: str = "relay-cli",
             idem: str | None = None, evidence: list[str] | None = None) -> tuple[CoordEvent | None, bool]:
        """Record an event from an adapter. Returns (event, duplicate)."""
        if type not in EVENT_TYPES:
            raise ValueError(f"unknown event type {type}")
        payload = _scrub(payload or {})
        if len(json.dumps(payload)) > 8000:
            raise ValueError("payload too large (over 8000 characters)")
        with self._db() as db:
            if session_id is not None and type != "session_started" and not self._get(db, session_id):
                raise ValueError(f"no session {session_id}: register it first")
            event = self._emit(db, type, session_id, payload, source, idem, evidence)
        return event, event is None

    def events(self, since: int = 0, session_id: str | None = None, limit: int = 200) -> list[CoordEvent]:
        query, args = "SELECT seq, body FROM events WHERE seq > ?", [since]
        if session_id:
            query, args = query + " AND session = ?", args + [session_id]
        with self._db(write=False) as db:
            rows = db.execute(query + " ORDER BY seq LIMIT ?", (*args, limit)).fetchall()
        found = []
        for seq, body in rows:
            event = CoordEvent.model_validate_json(body)
            event.seq = seq
            found.append(event)
        return found

    # ------------------------------------------------------------------ sessions

    @staticmethod
    def _get(db, session_id: str) -> Session | None:
        row = db.execute("SELECT body FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return Session.model_validate_json(row[0]) if row else None

    @staticmethod
    def _save(db, session: Session) -> None:
        db.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?)", (session.session_id, session.model_dump_json()))

    def _scope(self, items) -> list[str]:
        return [self._path(p) for p in items or []]

    def register(self, provider: str, session_id: str | None = None, task: str | None = None,
                 scope: list[str] | None = None, capabilities: list[str] | None = None,
                 status: str = "active", source: str = "agent_signal", adapter: str = "relay-cli",
                 simulated: bool = False, event: str | None = None) -> tuple[Session, bool]:
        """Register a session, or refresh it if it exists. Returns (session, created)."""
        sid = session_id or new_id("s")
        scope = self._scope(scope)
        with self._db() as db:
            old = self._get(db, sid)
            if old:
                was = self.observed(old)
                old.last_seen_at, old.status, old.status_source = now(), status, source
                old.working_directory, old.worktree, old.git_branch = str(self.cwd), str(self.worktree), self.branch
                old.ended_at, old.last_event = None, event or old.last_event
                if task:
                    old.current_task = task
                if scope:
                    old.declared_scope = scope
                if capabilities:
                    old.capabilities = sorted(set(old.capabilities) | set(capabilities))
                self._save(db, old)
                if was in ("stale", "unknown", *ENDED):
                    self._emit(db, "session_resumed", sid, {"was": was}, adapter)
                return old, False
            session = Session(session_id=sid, provider=provider, project_id=self.project_id,
                              working_directory=str(self.cwd), worktree=str(self.worktree),
                              git_branch=self.branch, status=status, status_source=source, current_task=task,
                              declared_scope=scope, capabilities=capabilities or [], simulated=simulated,
                              last_event=event)
            self._save(db, session)
            self._emit(db, "session_started", sid, {"provider": provider, "simulated": simulated}, adapter)
            return session, True

    def touch(self, session_id: str, status: str | None = None, source: str = "heartbeat",
              adapter: str = "relay-cli", event: str | None = None) -> Session:
        """A heartbeat, optionally with a new reported status."""
        kinds = {"idle": "session_idle", "waiting_for_approval": "session_waiting", "stopped": "session_stopped",
                 "completed": "session_stopped"}
        with self._db() as db:
            session = self._get(db, session_id)
            if not session:
                raise ValueError(f"no session {session_id}: register it first")
            changed = status is not None and status != session.status
            session.last_seen_at = now()
            session.last_event = event or session.last_event
            if status:
                session.status, session.status_source = status, source
                session.ended_at = now() if status in ENDED else None
            self._save(db, session)
            if changed:
                self._emit(db, kinds.get(status, "session_heartbeat"), session_id, {"status": status}, adapter)
            if status in ENDED:
                self._release_all(db, session_id, by=session_id, adapter=adapter)
            return session

    def end(self, session_id: str, status: str = "stopped", source: str = "agent_signal",
            adapter: str = "relay-cli", event: str | None = None) -> Session:
        if status not in ENDED:
            raise ValueError("a session ends as completed or stopped")
        return self.touch(session_id, status, source, adapter, event)

    def observed(self, session: Session) -> str:
        """The status to show: the reported one while fresh, stale or unknown once silent."""
        if session.status in ENDED:
            return session.status
        settings = self.settings()
        age = now() - session.last_seen_at
        if age > timedelta(hours=settings["expire_hours"]):
            return "unknown"
        if age > timedelta(minutes=settings["stale_minutes"]):
            return "stale"
        return session.status

    def sessions(self, everything: bool = False) -> list[Session]:
        with self._db(write=False) as db:
            found = [Session.model_validate_json(b) for (b,) in db.execute("SELECT body FROM sessions")]
        found.sort(key=lambda s: s.last_seen_at, reverse=True)
        if everything:
            return found
        return [s for s in found if self.observed(s) not in ("unknown",)
                and not (s.status in ENDED and s.ended_at and now() - s.ended_at > timedelta(hours=1))]

    def session(self, session_id: str) -> Session:
        with self._db(write=False) as db:
            found = self._get(db, session_id)
        if not found:
            raise ValueError(f"no session {session_id}")
        return found

    def declare(self, session_id: str, task: str, scope: list[str] | None = None,
                adapter: str = "relay-cli") -> Session:
        """Work intent: what this session is about to do and where."""
        scope = self._scope(scope)
        with self._db() as db:
            session = self._get(db, session_id)
            if not session:
                raise ValueError(f"no session {session_id}: register it first")
            session.current_task, session.declared_scope, session.last_seen_at = task, scope, now()
            self._save(db, session)
            self._emit(db, "work_intent_declared", session_id, {"task": session.current_task, "scope": scope},
                       adapter)
        return session

    def prune(self) -> dict:
        """Forget sessions silent past expire_hours, closed claims and old events."""
        settings = self.settings()
        cutoff = now() - timedelta(hours=settings["expire_hours"])
        old_events = (now() - timedelta(days=settings["event_days"])).isoformat()
        with self._db() as db:
            gone = [s.session_id for s in (Session.model_validate_json(b) for (b,) in
                                           db.execute("SELECT body FROM sessions"))
                    if (s.ended_at or s.last_seen_at) < cutoff]
            for sid in gone:
                self._release_all(db, sid, by="relay", adapter="relay-cli", status="expired")
                db.execute("DELETE FROM sessions WHERE id = ?", (sid,))
            claims = db.execute("DELETE FROM claims WHERE status != 'active'").rowcount
            events = db.execute("DELETE FROM events WHERE ts < ?", (old_events,)).rowcount
        return {"sessions": gone, "claims": claims, "events": events}

    # ------------------------------------------------------------------ claims

    def _path(self, text: str) -> str:
        """A project-relative path or glob that stays inside the checkout."""
        raw = _posix(text)
        if not raw or raw.startswith("/") or (len(raw) > 1 and raw[1] == ":") or ".." in PurePosixPath(raw).parts:
            raise ValueError(f"use a path inside the project: {text}")
        static = _static(raw).rsplit("/", 1)[0] if any(c in raw for c in "*?[") else raw
        probe = (self.worktree / static).resolve() if static else self.worktree
        if not probe.is_relative_to(self.worktree):
            raise ValueError(f"that path leaves the project (link or ..): {text}")
        return raw

    def _resource(self, type: str, resource: str) -> str:
        if type in PATH_CLAIMS:
            return self._path(resource)
        return _resource_name(resource.strip()).lower()

    def _expire(self, db, adapter: str = "relay-cli") -> None:
        for (body,) in db.execute("SELECT body FROM claims WHERE status = 'active'").fetchall():
            claim = Claim.model_validate_json(body)
            if claim.expires_at <= now():
                claim.status, claim.released_at, claim.released_by = "expired", now(), "relay"
                db.execute("UPDATE claims SET status = ?, body = ? WHERE id = ?",
                           (claim.status, claim.model_dump_json(), claim.claim_id))
                self._emit(db, "resource_claim_released", claim.session_id,
                           {"claim_id": claim.claim_id, "reason": "expired"}, adapter, idem=f"expire:{claim.claim_id}")

    def _release_all(self, db, session_id: str, by: str, adapter: str, status: str = "released") -> None:
        for (body,) in db.execute("SELECT body FROM claims WHERE session = ? AND status = 'active'",
                                  (session_id,)).fetchall():
            claim = Claim.model_validate_json(body)
            claim.status, claim.released_at, claim.released_by = status, now(), by
            db.execute("UPDATE claims SET status = ?, body = ? WHERE id = ?",
                       (claim.status, claim.model_dump_json(), claim.claim_id))
            self._emit(db, "resource_claim_released", session_id, {"claim_id": claim.claim_id, "reason": status},
                       adapter)

    def _active_claims(self, db) -> list[Claim]:
        return [Claim.model_validate_json(b) for (b,) in
                db.execute("SELECT body FROM claims WHERE status = 'active' ORDER BY rowid")]

    def claims(self, everything: bool = False, session_id: str | None = None) -> list[Claim]:
        with self._db(write=self.exists()) as db:
            self._expire(db)
            rows = db.execute("SELECT body FROM claims ORDER BY rowid").fetchall()
        found = [Claim.model_validate_json(b) for (b,) in rows]
        if not everything:
            found = [c for c in found if c.status == "active"]
        return [c for c in found if session_id in (None, c.session_id)]

    def claim(self, session_id: str, type: str, resource: str, reason: str = "", minutes: int | None = None,
              priority: str = "normal", accept: bool = False, adapter: str = "relay-cli",
              dependents=None) -> tuple[Claim, list[Conflict], bool]:
        """Acquire (or renew) an advisory claim. Returns (claim, conflicts, renewed)."""
        settings = self.settings()
        minutes = minutes or settings["claim_minutes"]
        resource = self._resource(type, resource)
        with self._db() as db:
            self._expire(db, adapter)
            session = self._get(db, session_id)
            if not session:
                raise ValueError(f"no session {session_id}: register it first")
            if session.status in ENDED:
                raise ValueError(f"session {session_id} has ended")
            for existing in self._active_claims(db):
                if existing.session_id == session_id and existing.type == type and existing.resource == resource:
                    existing.expires_at = now() + timedelta(minutes=minutes)
                    db.execute("UPDATE claims SET body = ? WHERE id = ?", (existing.model_dump_json(), existing.claim_id))
                    return existing, [], True
            candidate = Claim(claim_id=new_id("k"), session_id=session_id, project_id=self.project_id,
                              worktree=session.worktree, type=type, resource=resource, reason=reason,
                              priority=priority, expires_at=now() + timedelta(minutes=minutes))
            sessions = {s.session_id: s for s in (Session.model_validate_json(b) for (b,) in
                                                  db.execute("SELECT body FROM sessions"))}
            others = [c for c in self._units(sessions, self._active_claims(db)) if c[0] != session_id]
            found = [x for other in others for x in self._compare((session_id, candidate.type, resource,
                                                                    session.worktree, "claim"), other, dependents)]
            serious = [c for c in found if c.severity != "low"]
            if serious and settings["policy"] in ("review", "strict") and not accept:
                raise ConflictRefused(serious)
            db.execute("INSERT INTO claims VALUES (?, ?, ?, ?)",
                       (candidate.claim_id, session_id, "active", candidate.model_dump_json()))
            session.last_seen_at = now()
            self._save(db, session)
            self._emit(db, "resource_claim_acquired", session_id,
                       {"claim_id": candidate.claim_id, "type": type, "resource": resource,
                        "accepted_conflicts": [c.conflict_id for c in found] if accept else []}, adapter)
            for conflict in found:
                self._emit(db, "resource_conflict_detected", session_id, conflict.model_dump(mode="json"),
                           adapter, idem=f"conflict:{conflict.conflict_id}:{candidate.claim_id}",
                           evidence=conflict.evidence)
        return candidate, found, False

    def release(self, claim_id: str, session_id: str | None = None, force: bool = False,
                adapter: str = "relay-cli") -> Claim:
        """Release a claim. Another session's claim needs force, and the override is logged."""
        with self._db() as db:
            row = db.execute("SELECT body FROM claims WHERE id = ?", (claim_id,)).fetchone()
            if not row:
                raise ValueError(f"no claim {claim_id}")
            claim = Claim.model_validate_json(row[0])
            if claim.status != "active":
                raise ValueError(f"claim {claim_id} is already {claim.status}")
            mine = session_id == claim.session_id
            if not mine and not force:
                raise ValueError(f"claim {claim_id} belongs to session {claim.session_id}: "
                                 "release it from that session, or use --force (recorded as an override)")
            claim.status = "released" if mine else "overridden"
            claim.released_at, claim.released_by = now(), session_id or "user"
            db.execute("UPDATE claims SET status = ?, body = ? WHERE id = ?",
                       (claim.status, claim.model_dump_json(), claim_id))
            self._emit(db, "resource_claim_released", claim.session_id,
                       {"claim_id": claim_id, "reason": claim.status, "by": claim.released_by}, adapter)
        return claim

    # ------------------------------------------------------------------ conflicts

    def _units(self, sessions: dict, claims: list[Claim]) -> list[tuple]:
        """(session, type, resource, worktree, origin) for live claims and declared scopes."""
        live = {sid for sid, s in sessions.items() if self.observed(s) not in ("unknown", *ENDED)}
        units = [(c.session_id, c.type, c.resource, c.worktree, f"claim {c.claim_id}")
                 for c in claims if c.session_id in live]
        for sid in live:
            for item in sessions[sid].declared_scope:
                if any(ch in item for ch in "*?["):
                    kind = "glob"
                else:  # a declared path that is a file now is compared as a file
                    kind = "file" if (Path(sessions[sid].worktree) / item).is_file() else "directory"
                units.append((sid, kind, item, sessions[sid].worktree, "declared scope"))
        return units

    def _compare(self, a: tuple, b: tuple, dependents=None) -> list[Conflict]:
        sa, ta, ra, wa, oa = a
        sb, tb, rb, wb, ob = b
        same = wa == wb
        out = []

        def add(kind, severity, confidence, explanation, evidence, suggestion):
            key = "|".join(sorted([f"{sa}:{ta}:{ra}", f"{sb}:{tb}:{rb}"]) + [kind])
            out.append(Conflict(conflict_id="x" + hashlib.sha1(key.encode()).hexdigest()[:10], kind=kind,
                                severity=severity, confidence=confidence, sessions=sorted({sa, sb}),
                                resources=sorted({f"{ta}:{ra}", f"{tb}:{rb}"}), same_worktree=same,
                                explanation=explanation, evidence=evidence, suggestion=suggestion))

        where = [f"{sa}: {ta} {ra} ({oa})", f"{sb}: {tb} {rb} ({ob})"]
        if ta in PATH_CLAIMS and tb in PATH_CLAIMS:
            if not same:
                return []  # separate checkouts: overlaps meet only at merge time, not while editing
            if ta == tb == "file" and ra == rb:
                add("exact", "high", "high", f"Both sessions claim {ra}.", where,
                    "Agree who edits it first; the other waits for a checkpoint or works in a separate worktree.")
            elif "glob" not in (ta, tb) and (_within(ra, rb) or _within(rb, ra)):
                inner, outer = (ra, rb) if _within(ra, rb) else (rb, ra)
                add("directory", "medium", "high", f"{inner} is inside {outer}.", where,
                    "Narrow one scope, or split the folder between the sessions.")
            elif "glob" in (ta, tb):
                pa = ra if ta != "glob" else _static(ra)
                pb = rb if tb != "glob" else _static(rb)
                exact = (ta != "glob" and fnmatch.fnmatch(ra, rb)) or (tb != "glob" and fnmatch.fnmatch(rb, ra))
                if exact or _within(pa, pb) or _within(pb, pa):
                    add("scope", "medium" if exact else "low", "high" if exact else "medium",
                        f"The scopes {ra} and {rb} can cover the same files.", where,
                        "Declare narrower scopes, or agree on an order.")
            if not out and dependents and ta == tb == "file":
                for x, y in ((ra, rb), (rb, ra)):
                    if y in dependents(x):  # files that import x directly
                        add("dependency", "medium", "medium",
                            f"{y} imports {x}: a change to one can break the other.",
                            where + [f"import graph: {y} imports {x} (static imports only)"],
                            "Change the shared interface first and checkpoint it, then update its users.")
                        break
            return out
        if ta == tb and ra == rb:
            if ta in SHARED_INFRA:
                add("shared_resource", "high" if same or ta != "migration" else "medium", "high",
                    f"Both sessions use {ta} {ra}" + ("" if same else ", even from separate worktrees") + ".",
                    where, "Only one session should change it at a time; agree an order or use separate instances.")
            elif same:
                add("shared_resource", "high", "high", f"Both sessions claim {ta} {ra}.", where,
                    "Agree the contract first, then change its producers and consumers in order.")
        return out

    def conflicts(self, dependents=None, everything: bool = False) -> list[Conflict]:
        with self._db(write=self.exists()) as db:
            self._expire(db)
            sessions = {s.session_id: s for s in (Session.model_validate_json(b) for (b,) in
                                                  db.execute("SELECT body FROM sessions"))}
            units = self._units(sessions, self._active_claims(db))
            resolved = {i for (i,) in db.execute("SELECT id FROM resolutions")}
        seen, found = set(), []
        for i, a in enumerate(units):
            for b in units[i + 1:]:
                if a[0] == b[0]:
                    continue
                for conflict in self._compare(a, b, dependents):
                    if conflict.conflict_id in seen:
                        continue
                    seen.add(conflict.conflict_id)
                    conflict.resolved = conflict.conflict_id in resolved
                    if everything or not conflict.resolved:
                        found.append(conflict)
        found.sort(key=lambda c: -SEVERITY[c.severity])
        return found

    def resolve(self, conflict_id: str, note: str, by: str = "user") -> None:
        """Mark a conflict as handled. It stays hidden while the same claims or scopes stay."""
        if not any(c.conflict_id == conflict_id for c in self.conflicts(everything=True)):
            raise ValueError(f"no current conflict {conflict_id}")
        with self._db() as db:
            db.execute("INSERT OR REPLACE INTO resolutions VALUES (?, ?)",
                       (conflict_id, json.dumps({"note": note[:300], "by": by, "at": now().isoformat()})))


def _scrub(value):
    """Mask obvious secrets in every string of an event payload (not a full secret scanner)."""
    if isinstance(value, str):
        for pattern, repl in SECRETS:
            value = re.sub(pattern, repl, value)
        return value
    if isinstance(value, dict):
        return {str(k): _scrub(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub(v) for v in value]
    return value
