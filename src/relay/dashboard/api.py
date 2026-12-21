"""What the dashboard shows and may do. Every value comes from stored state; projects are chosen by id."""
from __future__ import annotations

import hashlib
import json
import platform
import re
import shutil
import sqlite3
import sys
from datetime import timedelta
from pathlib import Path, PurePosixPath

from .. import __version__, autopilot, reports, services
from .. import context as contexts
from ..engine import Relay, _read, atomic_write
from ..models import SECRETS, Activity, Attempt, Checkpoint, Decision, Event, Fact, Task, now

LANGUAGES = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".ts": "TypeScript",
             ".tsx": "TypeScript", ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin", ".rb": "Ruby",
             ".php": "PHP", ".cs": "C#", ".c": "C", ".cpp": "C++", ".swift": "Swift", ".sh": "Shell", ".sql": "SQL"}
RANGES = {"24h": 1, "7d": 7, "30d": 30}
READ_ACTIONS = {"handoff_check"}  # handoff_import without write=true only previews, but stays a write action



def _tilde(value):
    """The home folder written as ~ in every text of a page, so the System page (or a screenshot of it) does not
    show the user name. Only for display: actions use project ids, never these strings."""
    home = Path.home()
    marks = sorted({str(home), home.as_posix()}, key=len, reverse=True)
    if isinstance(value, str):
        for mark in marks:
            value = value.replace(mark, "~")
        return value
    if isinstance(value, list):
        return [_tilde(v) for v in value]
    if isinstance(value, dict):
        return {k: _tilde(v) for k, v in value.items()}
    return value

class NotFound(Exception):
    pass


def project_id(path: str) -> str:
    return hashlib.sha256(path.encode()).hexdigest()[:10]


def _settings_file() -> Path:
    return services.trusted_file().with_name("dashboard.json")


def _favorites() -> list[str]:
    try:
        return list(json.loads(_settings_file().read_text(encoding="utf-8"))["favorites"])
    except (OSError, ValueError, KeyError, TypeError):
        return []


def _mask(text: str) -> str:
    for pattern, repl in SECRETS:
        text = re.sub(pattern, repl, text)
    return text


class Dashboard:
    def __init__(self, extra: list[Path] | None = None, readonly: bool = False):
        self.extra = [str(Path(p).resolve()) for p in extra or []]
        self.readonly = readonly

    # ----- projects -----
    def paths(self) -> dict[str, str]:
        return {project_id(p): p for p in dict.fromkeys(self.extra + services.trusted()) if p}

    def relay(self, pid: str) -> Relay:
        path = self.paths().get(pid)
        if not path:
            raise NotFound("unknown project")
        relay = Relay(path)
        # Reading through the engine would create .relay/ in a folder that has none.
        if not (relay.dir / "state.db").is_file() or not relay.initialized():
            raise ValueError("this project has no Relay state any more: run relay init there")
        return relay

    def summary(self, pid: str, path: str) -> dict:
        base = {"id": pid, "name": Path(path).name, "path": path, "favorite": path in _favorites(), "state": "ok"}
        if not (Path(path) / ".relay" / "state.db").is_file():
            return {**base, "state": "missing"}
        try:
            relay = self.relay(pid)
            tasks = relay.items("task", Task)
            facts = relay.items("fact", Fact)
            events = relay.items("event", Event)
            step = services.next_step(relay)
            saves = [c for c in relay.items("checkpoint", Checkpoint) if c.trigger in ("manual", "milestone")]
            with relay._db(write=False) as db:
                names = [row[0] for row in db.execute("SELECT path FROM files")]
            count: dict[str, int] = {}
            for name in names:
                language = LANGUAGES.get(PurePosixPath(name).suffix.lower())
                if language:
                    count[language] = count.get(language, 0) + 1
            return {**base,
                    "description": self._description(relay),
                    "technologies": sorted(count, key=lambda k: -count[k])[:4],
                    "files": len(names),
                    "last_event": _event(events[-1]) if events else None,
                    "open_tasks": sum(not t.done for t in tasks),
                    "blocked": sum(t.state == "blocked" and not t.done for t in tasks),
                    "facts": sum(not f.retired for f in facts),
                    "to_check": sum(f.status in services.DOUBT and not f.retired for f in facts),
                    "decisions": sum(not d.superseded_by for d in relay.items("decision", Decision)),
                    "next_task": step[0] if step else None,
                    "next_source": step[1] if step else None,
                    "last_save": {"note": saves[-1].note, "time": saves[-1].timestamp.isoformat(),
                                  "since": max(0, len(events) - saves[-1].events)} if saves else None,
                    "handoff": (relay.dir / "handoff.link").is_file(),
                    "autopilot": autopilot.status(relay)["running"]}
        except (ValueError, OSError, sqlite3.Error) as error:
            return {**base, "state": "error", "error": str(error)}

    def _description(self, relay: Relay) -> str:
        if not (relay.root / "README.md").is_file() or not relay.inside("README.md"):
            return ""
        for block in (_read(relay.root / "README.md") or "").split("\n\n"):
            line = " ".join(block.split())
            if line and line[0].isalnum():
                return _mask(line)[:220]
        return ""

    def meta(self) -> dict:
        projects = [self.summary(pid, path) for pid, path in self.paths().items()]
        projects.sort(key=lambda p: (not p["favorite"], p["state"] != "ok", p["name"].lower()))
        # The project `relay dashboard` was started in is the current one until the user picks another.
        started = project_id(self.extra[0]) if self.extra else None
        return {"version": __version__, "readonly": self.readonly, "projects": projects, "started_in": started}

    def _ready_projects(self):
        for pid, path in self.paths().items():
            try:
                yield pid, Path(path).name, self.relay(pid)
            except (ValueError, OSError, sqlite3.Error):
                continue  # shown with its error in the project list

    # ----- overview and history -----
    def timeline(self) -> list[dict]:
        rows = []
        for pid, name, relay in self._ready_projects():
            for e in relay.items("event", Event):
                rows.append({**_event(e), "project": pid, "project_name": name})
            for a in relay.items("activity", Activity):
                rows.append({"id": a.id, "time": a.timestamp.isoformat(), "category": a.category,
                             "text": a.description, "files": [], "project": pid, "project_name": name})
        return sorted(rows, key=lambda r: r["time"], reverse=True)

    def inbox(self, everything: bool = False, scan: bool = False) -> list[dict]:
        """Things that need a person, each with the reason. Reads only the files that items point at.

        A dismissed item is hidden only while its reason stays the same; it is never deleted."""
        rows = []
        for pid, name, relay in self._ready_projects():
            hidden = set(_dismissed(relay))

            def add(kind, ref, title, why, pid=pid, name=name, hidden=hidden):
                key = f"{kind}:{ref}:{why}"
                if everything or key not in hidden:
                    rows.append({"project": pid, "project_name": name, "kind": kind, "ref": ref, "title": title,
                                 "why": why, "key": key, "dismissed": key in hidden})

            for f in relay.items("fact", Fact):
                if f.retired:
                    continue
                if f.status == "invalidated":
                    add("fact", f.id, f.statement, "the file it was noted from is gone")
                elif f.status == "stale":
                    add("fact", f.id, f.statement, "its source, or a fact it depends on, changed")
                elif f.source and relay._holds(f.source) != "same" and not relay._moved(f.source.model_copy()):
                    add("fact", f.id, f.statement, f"{f.source.file} changed since this was last checked")
                elif f.status == "inferred":
                    add("unverified", f.id, f.statement, "written by Relay or an agent; nobody has checked it against the code yet")
            for d in relay.items("decision", Decision):
                if not d.superseded_by and any(
                        relay._holds(r) != "same" and not relay._moved(r.model_copy()) for r in d.evidence):
                    add("decision", d.id, d.title, "the code behind this decision changed")
            for kind, ref, why in services.conflicts(relay):
                add("conflict", ref, f"{kind} {ref}", why)
            state = autopilot.status(relay)
            if state.get("last_error"):
                add("failed update", "autopilot", state["last_error"], "the last automatic update failed; run relay update to see why")
            for r in services.received(relay):
                if r.get("error"):
                    add("handoff", r["name"], r["name"], "a received handoff cannot be read")
                elif not r["imported"]:
                    add("handoff", r["name"], r["summary"], "received, not reviewed or imported yet (Handoffs page)")
            if scan:
                for line in reports.drift(relay):
                    add("drift", line.split(" ", 1)[0], line,
                        "a function the code never mentions: maybe removed, maybe from a library; check by hand"
                        if reports.UNCERTAIN in line else "documentation names a file that is not there")
            if str(relay.root) not in services.trusted():
                add("integration", relay.root.name, "hooks do not trust this project",
                    "it was added with --project; run relay init in it on this machine")
            for t in relay.items("task", Task):
                if t.state == "blocked" and not t.done:
                    add("task", t.id, t.title, f"blocked: {t.blocker}")
                elif t.state == "done" and not t.tested:
                    add("task", t.id, t.title, "closed without saying how it was checked")
        # Something that changed comes before a note nobody has confirmed yet: those are many and rarely urgent.
        return sorted(rows, key=lambda r: r["kind"] == "unverified")

    def overview(self, span: str) -> dict:
        if span not in RANGES:
            raise ValueError("range must be 24h, 7d or 30d")
        step = timedelta(hours=1) if span == "24h" else timedelta(days=1)
        key = "%Y-%m-%dT%H" if span == "24h" else "%Y-%m-%d"
        buckets = 24 if span == "24h" else RANGES[span]
        current = now()
        labels = [(current - step * i).strftime(key) for i in range(buckets - 1, -1, -1)]
        counts: dict[str, dict] = {label: {} for label in labels}
        rows = self.timeline()
        for row in rows:
            label = row["time"][:len(labels[0])]
            if label in counts:
                counts[label][row["category"]] = counts[label].get(row["category"], 0) + 1
        week = (current - timedelta(days=7)).isoformat()
        return {"range": span, "activity": [{"label": k, "counts": v} for k, v in counts.items()],
                "recent": rows[:12], "inbox": self.inbox(),
                "handoffs_7d": sum(r["category"] == "handoff" and r["time"] >= week for r in rows),
                "changes_7d": sum(r["category"] == "files_changed" and r["time"] >= week for r in rows)}

    # ----- one project -----
    def project(self, pid: str) -> dict:
        relay = self.relay(pid)
        facts = []
        for f in relay.items("fact", Fact):
            row = f.model_dump(mode="json")
            row["excerpt"] = self._excerpt(relay, f.source) if f.source else ""
            row["holds"] = relay._holds(f.source) if f.source else None
            facts.append(row)
        with relay._db(write=False) as db:
            names = [row[0] for row in db.execute("SELECT path FROM files ORDER BY path")]
            found = {path: json.loads(value) for path, value in db.execute("SELECT path, names FROM symbols ORDER BY path")}
        modules: dict[str, int] = {}
        for name in names:
            folder = name.split("/")[0] if "/" in name else "(root)"
            modules[folder] = modules.get(folder, 0) + 1
        link = relay.dir / "handoff.link"
        try:
            settings = autopilot.config(relay)
        except ValueError as error:
            settings = {"error": str(error)}
        return {"summary": self.summary(pid, str(relay.root)), "facts": facts,
                "decisions": _dump(relay.items("decision", Decision)), "tasks": _dump(relay.items("task", Task)),
                "attempts": _dump(relay.items("attempt", Attempt)), "checkpoints": _dump(relay.items("checkpoint", Checkpoint)),
                "modules": modules, "symbols": dict(list(found.items())[:200]),
                "handoff": {"path": str(link), "text": link.read_text(encoding="utf-8")} if link.is_file() else None,
                "autopilot": {"status": autopilot.status(relay), "config": settings}}

    def _excerpt(self, relay: Relay, ref) -> str:
        try:
            if not relay.inside(ref.file):
                return ""
            relay.source(ref.file)  # refuses secrets and paths outside the project
        except (ValueError, OSError):
            return ""
        lines = (_read(relay.root / ref.file) or "").split("\n")
        start = (ref.start or 1) - 1
        end = ref.end or ref.start or 8
        return _mask("\n".join(lines[start:min(end, start + 20)]))

    def check(self, pid: str) -> dict:
        relay = self.relay(pid)
        return {**services.verify(relay), "drift": reports.drift(relay)}

    def impact(self, pid: str, file: str) -> dict:
        relay = self.relay(pid)
        if not (relay.root / file).resolve().is_relative_to(relay.root):
            raise ValueError(f"file not found: {file}")
        return {"file": file, "hits": [{"file": f, "depth": d} for f, d in reports.impact(relay, file)]}

    def context(self, pid: str, level: str, budget: int | None) -> dict:
        return contexts.build(self.relay(pid), level, budget)

    def benchmark(self, pid: str) -> dict:
        """Same as relay benchmark --full: text sizes (characters / 4) and scan time. On request only."""
        return reports.benchmark(self.relay(pid), full=True)

    def received(self, pid: str) -> list[dict]:
        return services.received(self.relay(pid))

    def preflight(self, pid: str, target: str) -> dict:
        found = services.preflight(self.relay(pid), target)
        return {k: _dump(v) if isinstance(v, list) and v and hasattr(v[0], "model_dump") else v
                for k, v in found.items()}

    def search(self, query: str) -> list[dict]:
        rows = []
        for pid, name, relay in self._ready_projects():
            for where, text, note in services.search(relay, query):
                kind, ref = where.split(" ", 1)
                rows.append({"project": pid, "project_name": name, "kind": kind, "ref": ref,
                             "text": text.strip(), "note": note})
        return rows[:40]


    # ----- system, insights, mesh -----
    def system(self, pid: str | None) -> dict:
        """What relay doctor checks, plus integrations and autopilot for the current project. Changes nothing."""
        checks = [
            {"ok": sys.version_info >= (3, 11), "text": "Python 3.11 or newer", "fix": "install a newer Python"},
            {"ok": bool(shutil.which("git")), "text": "git available", "fix": "install git (Relay works without it)"},
            {"ok": bool(shutil.which("relay")), "text": "relay on PATH (hooks and Skills need it)",
             "fix": "install with pipx or uv tool install"},
        ]
        home = Path.home() / ".agents" / "skills" / "relay" / "SKILL.md"
        integrations = [
            {"name": "Claude Code", "state": "found on PATH" if shutil.which("claude") else "not found",
             "note": "Relay ships a Claude Code Skill and hooks; see docs/CLAUDE_CODE.md."},
            {"name": "Codex", "state": "skill installed" if home.exists() else "skill not installed",
             "note": "Not tested live with Codex. Install with relay codex-skill --write."},
        ]
        result = {"version": __version__, "python": platform.python_version(),
                  "platform": f"{platform.system()} {platform.release()}", "home": str(services.trusted_file().parent),
                  "readonly": self.readonly, "checks": checks, "integrations": integrations, "project": None}
        if not pid:
            return _tilde(result)
        relay = self.relay(pid)
        with relay._db(write=False) as db:
            integrity = db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        checks += [
            {"ok": integrity, "text": f"{relay.root.name}: database integrity", "fix": "relay restore <backup>"},
            {"ok": str(relay.root) in services.trusted(), "text": f"{relay.root.name}: hooks trust this project",
             "fix": "run relay init in it on this machine"},
        ]
        agents = relay.root / "AGENTS.md"
        integrations.append({"name": "AGENTS.md block", "state": "present" if agents.is_file()
                             and "<!-- relay -->" in agents.read_text(encoding="utf-8", errors="replace") else "absent",
                             "note": "relay agents-md --write adds it; existing text is never changed."})
        try:
            hooks = autopilot.install_hooks(relay, write=False)
            integrations.append({"name": "Git hooks", "state": "installed" if all("already" in h for h in hooks)
                                 else "not installed", "note": "; ".join(hooks)})
        except ValueError as error:
            integrations.append({"name": "Git hooks", "state": "unavailable", "note": str(error)})
        log = relay.dir / "autopilot.log"
        try:
            settings = autopilot.config(relay)
        except ValueError as error:
            settings = {"error": str(error)}
        backups = sorted((relay.dir / "backups").glob("*.db")) if (relay.dir / "backups").is_dir() else []
        result["project"] = {
            "name": relay.root.name, "path": str(relay.root),
            "autopilot": autopilot.status(relay), "autopilot_config": settings,
            "autopilot_log": log.read_text(encoding="utf-8", errors="replace").splitlines()[-15:] if log.is_file() else [],
            "context": contexts.prefs(relay), "backups": [b.name for b in backups[-10:]],
            "state_bytes": (relay.dir / "state.db").stat().st_size}
        return _tilde(result)

    def insights(self) -> list[dict]:
        """Counts computed from stored memory, per project. No estimates, no scores."""
        out = []
        for pid, name, relay in self._ready_projects():
            facts = [f for f in relay.items("fact", Fact) if not f.retired]
            tasks = relay.items("task", Task)
            done = [t for t in tasks if t.state == "done"]
            opened = [t for t in tasks if not t.done]
            decisions = relay.items("decision", Decision)
            attempts = relay.items("attempt", Attempt)
            ages = sorted((now() - t.created_at).days for t in opened)
            out.append({
                "project": pid, "name": name,
                "facts": {s: sum(f.status == s for f in facts) for s in
                          ("verified", "user_confirmed", "inferred", "stale", "invalidated")},
                "facts_with_source": sum(bool(f.source) for f in facts), "facts_total": len(facts),
                "tasks_open": len(opened), "tasks_blocked": sum(t.state == "blocked" for t in opened),
                "tasks_done": len(done), "tasks_done_verified": sum(bool(t.tested) for t in done),
                "tasks_dropped": sum(t.state == "abandoned" for t in tasks),
                "open_task_age_median_days": ages[len(ages) // 2] if ages else None,
                "decisions_current": sum(not d.superseded_by for d in decisions),
                "decisions_replaced": sum(bool(d.superseded_by) for d in decisions),
                "attempts": {o: sum(a.outcome == o for a in attempts) for o in ("failed", "partial", "worked")},
                "checkpoints": len(relay.items("checkpoint", Checkpoint)),
                "handoffs": sum(a.category == "handoff" for a in relay.items("activity", Activity))})
        return out

    def mesh(self) -> list[dict]:
        """Meshes found in the parent folders of known projects. Reads the saved baseline only."""
        from ..mesh import Mesh

        found, seen = [], set()
        for path in self.paths().values():
            root = Path(path).parent
            if root in seen or not (root / ".relay-mesh" / "mesh.json").is_file():
                continue
            seen.add(root)
            # The parent folder is outside every trusted project: read its file as untrusted data.
            try:
                state = Mesh(root).load()
                projects = [p for p in state["projects"] if isinstance(p, str)]
                if Path(path).name not in projects:
                    continue  # a mesh that does not list this project is not this project's mesh
                keys = ("user", "file", "line", "target", "target_file", "symbol")
                uses = [{k: str(u[k]) for k in keys} for u in state.get("uses", [])
                        if isinstance(u, dict) and all(k in u for k in keys)
                        and u["user"] in projects and u["target"] in projects]
                signatures = {p: len(v) for p, v in state.get("signatures", {}).items()
                              if p in projects and isinstance(v, dict)}
            except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
                found.append({"root": str(root), "error": f"mesh.json is not readable: {error}"})
                continue
            found.append({"root": str(root), "projects": projects[:50], "uses": uses[:2000], "signatures": signatures})
        return found

    # ----- the tutorial: works with no project at all -----
    def guide(self, pid: str | None) -> dict:
        from .. import guide
        relay = None
        if pid:
            try:
                relay = self.relay(pid)
            except (NotFound, ValueError):
                relay = None
        return {"version": __version__, "steps": guide.STEPS, "progress": guide.progress(relay),
                "project": str(relay.root.name) if relay else None}

    # ----- coordination: the radar reads .relay/coord.db through relay.coord, never its own copy -----
    def radar(self, pid: str) -> dict:
        from ..coord import Coord
        relay = self.relay(pid)
        if not (Coord(relay.root).dir / "coord.db").is_file():
            return {"available": False, "sessions": [], "claims": [], "conflicts": [], "events": [],
                    "note": "No session has registered for this project yet."}
        coord = Coord(relay.root)
        graph = _importers(relay)
        sessions = coord.sessions(everything=True)
        return {"available": True, "settings": coord.settings(), "worktree": str(coord.worktree),
                "sessions": [{**s.model_dump(mode="json"), "observed_status": coord.observed(s)} for s in sessions],
                "claims": [c.model_dump(mode="json") for c in coord.claims()],
                "conflicts": [c.model_dump(mode="json") for c in coord.conflicts(graph)],
                "events": [e.model_dump(mode="json") for e in coord.events(limit=100000)[-80:]][::-1]}

    # ----- the only things that can be changed -----
    def work(self) -> dict:
        """The work packages between AI tools, for the Work page (relay work list, as data)."""
        from ..work.store import WorkStore, age
        store = WorkStore()
        rows = [{"id": p.short, "title": p.intent.title, "status": p.status, "type": p.intent.task_type,
                 "priority": p.intent.priority, "source": p.source.provider, "to": p.lifecycle.assigned_provider or p.execution.preferred_provider,
                 "project": p.project.project_name or "", "approved": bool(p.approvals), "results": len(p.results),
                 "age": age(p.updated_at), "goal": p.intent.goal or ""}
                for p in store.list(include_archived=False)]
        return {"packages": rows, "summary": store.summary()}

    def work_act(self, action: str, text) -> dict:
        """A person in the dashboard (signed in, same origin) acts on a work package."""
        from ..work.store import WorkStore
        store, ref = WorkStore(), text("package", limit=64)
        if action == "work_approve":
            pkg = store.approve(ref, by="user", via="dashboard")
        elif action == "work_accept":
            pkg = store.accept(ref, text("note", "", limit=4000))
        elif action == "work_rework":
            corrections = text("corrections", limit=4000)
            if not corrections:
                raise ValueError("say what needs to change")
            pkg = store.rework(ref, corrections)
        elif action == "work_archive":
            pkg = store.archive(ref)
        else:
            raise ValueError(f"unknown action {action}")
        return {"id": pkg.short, "status": pkg.status}

    def act(self, pid: str, action: str, args: dict) -> dict:
        def text(name: str, default: str | None = None, limit: int = 300) -> str:
            value = args.get(name, default)
            if not isinstance(value, str) or len(value) > limit:
                raise ValueError(f"'{name}' is missing or not valid")
            return value.strip()

        if action.startswith("work_"):  # work packages are not tied to one project's memory
            return self.work_act(action, text)
        relay = self.relay(pid)
        if action == "companion_start":
            from .. import companion
            return {"started": companion.launch(relay.root)}
        if action == "companion_stop":
            from .. import companion
            return {"stopped": companion.shut_down()}
        if action == "update":
            return relay.update()
        if action == "task_add":
            priority = text("priority", "medium")
            if priority not in services.PRIORITY:
                raise ValueError("priority must be high, medium or low")
            return {"id": services.add_task(relay, text("title"), priority).id}
        if action == "task_done":
            return {"id": services.done_task(relay, text("task"), text("tested", "")).id}
        if action == "task_block":
            return {"id": services.block_task(relay, text("task"), text("reason")).id}
        if action == "task_drop":
            return {"id": services.drop_task(relay, text("task")).id}
        if action == "decision_add":
            found, new = services.add_decision(relay, text("title"), text("reason"))
            return {"id": found.id, "new": new}
        if action == "fact_add":
            statement = text("statement")
            if not statement:
                raise ValueError("a fact needs a statement")
            return {"id": relay.add_fact(statement, text("file", "") or None).id}
        if action == "fact_confirm":
            return {"id": services.confirm_fact(relay, text("fact")).id}
        if action == "fact_retire":
            return {"id": services.retire_fact(relay, text("fact")).id}
        if action == "handoff_create":
            summary = text("summary")
            if not summary:
                raise ValueError("a handoff needs a summary of where the project stands")
            relay.update()
            path, link = reports.write_link(relay, summary)
            services.log(relay, "handoff", f"handoff written: {summary}")
            return {"path": str(path), "tokens": link.estimated_context_tokens}
        if action == "handoff_check":
            return {"problems": reports.check_text(relay, text("text", limit=400_000), "the pasted text")}
        if action == "fact_edit":
            return {"id": services.edit_fact(relay, text("fact"), text("statement")).id}
        if action == "handoff_receive":
            name, problems = services.receive_handoff(relay, text("text", limit=400_000), "the received handoff")
            return {"name": name, "problems": problems}
        if action == "handoff_import":
            return {"items": services.import_handoff(relay, text("name"), args.get("write") is True)}
        if action == "attempt_add":
            files = [f for f in text("files", "").split(",") if f.strip()]
            return {"id": services.add_attempt(relay, text("approach"), text("outcome", "failed"), text("lesson", ""),
                                               [f.strip() for f in files]).id}
        if action == "checkpoint_add":
            relay.update()
            return {"id": services.checkpoint(relay, text("note")).id}
        if action in ("claim_release", "conflict_resolve", "session_mark_ended"):
            from ..coord import Coord
            coord = Coord(relay.root)
            if action == "claim_release":  # a person in the dashboard; logged as an override
                claim = coord.release(text("claim"), None, force=True, adapter="dashboard")
                return {"id": claim.claim_id, "status": claim.status}
            if action == "conflict_resolve":
                coord.resolve(text("conflict"), text("note", "handled in the dashboard"), by="dashboard")
                return {"id": text("conflict"), "resolved": True}
            ended = coord.end(text("session"), "stopped", source="user", adapter="dashboard")
            return {"id": ended.session_id, "status": ended.status}
        if action in ("inbox_dismiss", "inbox_restore"):
            key = text("key", limit=1000)
            keys = [k for k in _dismissed(relay) if k != key] + ([key] if action == "inbox_dismiss" else [])
            atomic_write(relay.dir / "inbox.json", json.dumps({"dismissed": keys[-500:]}))
            return {"dismissed": action == "inbox_dismiss"}
        if action == "context_pref":
            return contexts.set_pref(relay, text("key"), text("mode"))
        if action == "favorite":
            favorites = [p for p in _favorites() if p != str(relay.root)]
            if args.get("on") is True:
                favorites.append(str(relay.root))
            _settings_file().parent.mkdir(parents=True, exist_ok=True)
            atomic_write(_settings_file(), json.dumps({"favorites": favorites}))
            return {"favorite": args.get("on") is True}
        raise ValueError(f"unknown action: {action}")


def _dismissed(relay: Relay) -> list[str]:
    try:
        return [k for k in json.loads((relay.dir / "inbox.json").read_text(encoding="utf-8"))["dismissed"]
                if isinstance(k, str)]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def _event(e: Event) -> dict:
    return {"id": e.id, "time": e.timestamp.isoformat(), "category": e.type.value, "text": e.description,
            "files": e.impact}


def _dump(items) -> list[dict]:
    return [i.model_dump(mode="json") for i in items]


def _importers(relay: Relay):
    cache: dict[str, set[str]] = {}

    def find(path: str) -> set[str]:
        if path not in cache:
            try:
                cache[path] = {name for name, depth in reports.impact(relay, path) if depth == 1}
            except ValueError:
                cache[path] = set()
        return cache[path]
    return find
