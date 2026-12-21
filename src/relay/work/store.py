"""The Work Exchange store: work packages, results and their history, as plain files on this computer.

Layout (under RELAY_HOME, default ~/.relay-home):

    work/
      events.jsonl                 one line per event, with a sequence number (the Companion polls this)
      seq                          last sequence number
      settings.json                routing preferences
      packages/<package-id>/
        package.json               the Work Package (relay.work-package)
        brief.md                   the same, readable by a person or an agent
        history.jsonl              this package's events
        baseline.json              file hashes when work started (to see what really changed)
        results/<result-id>.json   Result Packages (relay.result-package)
        attachments/

Packages live outside any project because a package captured from a chat may not have a project yet. Every write
holds one lock and checks the package revision, so the CLI, the MCP server and the browser bridge can write at once
without losing an update. Nothing here calls a network service or a language model.
"""
from __future__ import annotations

import builtins
import hashlib
import json
import os
import re
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from ..engine import Relay, _git, atomic_write, find_root, foreign
from ..models import now
from .schema import (
    RESULT_SCHEMA,
    RESULT_TO_STATUS,
    STATUSES,
    WORK_SCHEMA,
    Approval,
    Imported,
    Note,
    Observation,
    ProjectRef,
    ResultPackage,
    WorkPackage,
    can_move,
    migrate,
)

MAX_PACKAGE_BYTES = 512_000
MAX_BASELINE_FILES = 50_000
LOCK_STALE_SECONDS = 30

HUMAN_VIA = ("cli", "dashboard", "browser_extension", "manual")  # channels where a person acts directly


def home() -> Path:
    from ..services import trusted_file
    return trusted_file().parent / "work"


class Busy(ValueError):
    pass


class Conflict(ValueError):
    """The package changed since it was read."""


class WorkStore:
    def __init__(self, root: Path | None = None):
        self.dir = Path(root) if root else home()
        self.packages = self.dir / "packages"

    # ------------------------------------------------------------ plumbing

    @contextmanager
    def _lock(self):
        self.packages.mkdir(parents=True, exist_ok=True)
        path = self.dir / ".lock"
        token = f"{os.getpid()} {uuid.uuid4().hex}"
        deadline = time.monotonic() + 15
        while True:
            try:
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, token.encode())
                os.close(fd)
                break
            except FileExistsError:
                try:
                    if time.time() - path.stat().st_mtime > LOCK_STALE_SECONDS:
                        path.unlink(missing_ok=True)  # left by a process that died
                        continue
                except FileNotFoundError:
                    continue
                if time.monotonic() > deadline:
                    raise Busy("the work exchange is busy right now: try again")
                time.sleep(0.02)
        held = threading.Event()

        def heartbeat():  # a long snapshot (a big project) must not look like a dead holder
            while not held.wait(LOCK_STALE_SECONDS / 4):
                try:
                    os.utime(path)
                except OSError:
                    return
        beat = threading.Thread(target=heartbeat, daemon=True)
        beat.start()
        try:
            yield
        finally:
            held.set()
            beat.join(timeout=1)
            try:  # remove only our own lock, never one a later holder took over
                if path.read_text(encoding="utf-8") == token:
                    path.unlink(missing_ok=True)
            except OSError:
                pass

    def _folder(self, package_id: str) -> Path:
        if not re.fullmatch(r"[0-9a-f-]{36}", package_id):
            raise ValueError(f"not a package id: {package_id}")
        return self.packages / package_id

    def _emit(self, type: str, package_id: str | None, actor: str, data: dict | None = None) -> dict:
        """Append one event. Called with the lock held."""
        seq_file = self.dir / "seq"
        try:
            seq = int(seq_file.read_text(encoding="utf-8").strip() or 0) + 1
        except (OSError, ValueError):
            seq = 1
        event = {"seq": seq, "at": now().isoformat(), "type": type, "package_id": package_id, "actor": actor,
                 "data": data or {}}
        line = json.dumps(event, ensure_ascii=False) + "\n"
        with open(self.dir / "events.jsonl", "a", encoding="utf-8") as f:
            f.write(line)
        if package_id:
            with open(self._folder(package_id) / "history.jsonl", "a", encoding="utf-8") as f:
                f.write(line)
        atomic_write(seq_file, str(seq))
        return event

    def _write(self, pkg: WorkPackage) -> None:
        text = json.dumps(pkg.dump(), indent=1, ensure_ascii=False)
        if len(text.encode()) > MAX_PACKAGE_BYTES:
            raise ValueError(f"package too large ({len(text.encode()) // 1000} kB, limit {MAX_PACKAGE_BYTES // 1000} kB): "
                             "keep references to files instead of their content")
        folder = self._folder(pkg.package_id)
        folder.mkdir(parents=True, exist_ok=True)
        atomic_write(folder / "package.json", text)
        from .brief import render
        atomic_write(folder / "brief.md", render(pkg, self.results(pkg)))

    def _read(self, package_id: str) -> WorkPackage:
        path = self._folder(package_id) / "package.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise ValueError(f"no work package {package_id}")
        except ValueError:
            raise ValueError(f"work package {package_id} is damaged (package.json is not valid JSON)")
        return WorkPackage.model_validate(migrate(data, WORK_SCHEMA))

    def _save(self, pkg: WorkPackage, expected: int | None, type: str, actor: str, data: dict | None = None) -> WorkPackage:
        """Store a changed package. With `expected`, refuse if someone else changed it since it was read."""
        current = self._read(pkg.package_id)
        if expected is not None and current.provenance.revision != expected:
            raise Conflict(f"work package {pkg.short} changed meanwhile (revision {current.provenance.revision}, "
                           f"you read {expected}): read it again")
        pkg.provenance.revision = current.provenance.revision + 1
        pkg.updated_at = now()
        self._write(pkg)
        self._emit(type, pkg.package_id, actor, data)
        return pkg

    # ------------------------------------------------------------ reading

    def resolve(self, ref: str) -> str:
        """A full package id from an id or a unique prefix of at least 4 characters."""
        ref = (ref or "").strip().lower()
        if re.fullmatch(r"[0-9a-f-]{36}", ref):
            return ref
        if len(ref) < 4 or not re.fullmatch(r"[0-9a-f-]+", ref):
            raise ValueError(f"unknown work package {ref!r}: give its id or at least 4 characters of it")
        found = [p.name for p in self.packages.glob(f"{ref}*")] if self.packages.is_dir() else []
        if not found:
            raise ValueError(f"no work package starts with {ref}")
        if len(found) > 1:
            raise ValueError(f"{ref} matches {len(found)} work packages: give more characters")
        return found[0]

    def get(self, ref: str) -> WorkPackage:
        return self._read(self.resolve(ref))

    def all(self, include_archived: bool = False) -> builtins.list[WorkPackage]:
        out: builtins.list[WorkPackage] = []
        if not self.packages.is_dir():
            return out
        for folder in self.packages.iterdir():
            if not (folder / "package.json").is_file():
                continue
            try:
                pkg = self._read(folder.name)
            except ValueError:
                continue  # a damaged package is reported by `relay work doctor`, not here
            if include_archived or not pkg.archived:
                out.append(pkg)
        return sorted(out, key=lambda p: p.updated_at, reverse=True)

    def list(self, status: str | None = None, query: str = "", include_archived: bool = False,
             provider: str | None = None, limit: int = 200) -> builtins.list[WorkPackage]:
        if status and status not in STATUSES:
            raise ValueError(f"status is one of {', '.join(STATUSES)}")
        words = query.lower().split()
        rows = []
        for pkg in self.all(include_archived):
            if status and pkg.status != status:
                continue
            if provider and provider not in (pkg.source.provider, pkg.lifecycle.assigned_provider,
                                             pkg.execution.preferred_provider):
                continue
            hay = " ".join([pkg.intent.title, pkg.intent.goal, pkg.project.project_name or "", pkg.source.provider,
                            pkg.lifecycle.assigned_provider or ""]).lower()
            if all(w in hay for w in words):
                rows.append(pkg)
        return rows[:limit]

    def results(self, pkg: WorkPackage) -> builtins.list[ResultPackage]:
        out = []
        folder = self._folder(pkg.package_id) / "results"
        for rid in pkg.results:
            try:
                data = json.loads((folder / f"{rid}.json").read_text(encoding="utf-8"))
                out.append(ResultPackage.model_validate(migrate(data, RESULT_SCHEMA)))
            except (OSError, ValueError):
                continue
        return out

    def history(self, pkg: WorkPackage) -> builtins.list[dict]:
        path = self._folder(pkg.package_id) / "history.jsonl"
        if not path.is_file():
            return []
        out = []
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
        return out

    def events(self, since: int = 0, limit: int = 500) -> builtins.list[dict]:
        path = self.dir / "events.jsonl"
        if not path.is_file():
            return []
        out = []
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("seq", 0) > since:
                out.append(event)
        return out[-limit:]

    def last_seq(self) -> int:
        try:
            return int((self.dir / "seq").read_text(encoding="utf-8").strip() or 0)
        except (OSError, ValueError):
            return 0

    def summary(self) -> dict:
        """Counts for the Companion and the dashboard: small, no package content beyond short titles."""
        counts = {s: 0 for s in STATUSES}
        working, attention = [], []
        for pkg in self.all():
            counts[pkg.status] += 1
            if pkg.status == "in_progress":
                working.append({"id": pkg.short, "title": pkg.intent.title[:80],
                                "provider": pkg.lifecycle.assigned_provider})
            if pkg.status in ("incoming", "review_needed", "blocked", "failed"):
                attention.append({"id": pkg.short, "title": pkg.intent.title[:80], "status": pkg.status})
        return {"schema": 1, "seq": self.last_seq(), "counts": counts, "working": working[:5],
                "attention": attention[:10], "needs_attention": len(attention)}

    # ------------------------------------------------------------ creating

    @staticmethod
    def dedupe_key(pkg: WorkPackage) -> str:
        basis = "\n".join([pkg.intent.title, pkg.intent.description, pkg.intent.goal, str(pkg.project.root or ""),
                           *pkg.acceptance_criteria, *(i.text for i in pkg.context.imported)])
        return hashlib.sha256(" ".join(basis.lower().split()).encode()).hexdigest()[:20]

    def create(self, pkg: WorkPackage, actor: str = "user") -> tuple[WorkPackage, bool]:
        """Store a new package. The same content sent twice (a double click, a retried request) returns the
        package already stored instead of a duplicate, as long as that one is still open. Returns (package, duplicate)."""
        pkg.provenance.dedupe_key = pkg.provenance.dedupe_key or self.dedupe_key(pkg)
        with self._lock():
            for existing in self.all():
                if (existing.provenance.dedupe_key == pkg.provenance.dedupe_key
                        and existing.status in ("incoming", "ready", "in_progress", "blocked")):
                    return existing, True
            if (self.packages / pkg.package_id).exists():
                raise ValueError(f"work package {pkg.short} already exists")
            pkg.provenance.revision = 1
            self._write(pkg)
            self._emit("work_package.created", pkg.package_id, actor,
                       {"source": pkg.source.provider, "via": pkg.source.capture_method})
        return pkg, False

    # ------------------------------------------------------------ lifecycle

    def _change(self, ref: str, actor: str, type: str, change, expected: int | None = None,
                data: dict | None = None) -> WorkPackage:
        with self._lock():
            pkg = self.get(ref)
            change(pkg)
            return self._save(pkg, expected, type, actor, data)

    def move(self, pkg: WorkPackage, target: str) -> None:
        if pkg.status == target:
            return
        if not can_move(pkg.status, target):
            raise ValueError(f"work package {pkg.short} is {pkg.status}: it cannot become {target}")
        pkg.lifecycle.status = target

    def approve(self, ref: str, by: str, via: str, note: str = "") -> WorkPackage:
        """A person approves the package to be worked on, with its permissions. Agents cannot approve (MCP has no
        such tool), so 'approval_required' really means a person looked at it."""
        if via not in HUMAN_VIA:
            raise ValueError("only a person can approve a work package (from the CLI, the dashboard or the extension)")

        def change(pkg):
            pkg.approvals.append(Approval(by=by, via=via, note=note))
            if pkg.status == "incoming":
                self.move(pkg, "ready")
        return self._change(ref, "user", "approval.granted", change, data={"via": via})

    def route(self, ref: str, provider: str, actor: str = "user", via: str = "cli", approve: bool = True) -> WorkPackage:
        """Choose who works on it. Routing from the CLI or the dashboard is a person's decision, so it also counts as
        approval unless approve=False."""
        from .providers import get_provider
        prov = get_provider(provider)

        def change(pkg):
            pkg.execution.preferred_provider = prov.id
            pkg.lifecycle.assigned_provider = prov.id
            if approve and via in HUMAN_VIA and not pkg.approvals:
                pkg.approvals.append(Approval(by="user", via=via, note=f"routed to {prov.name}"))
            if pkg.status in ("incoming", "review_needed", "blocked", "failed", "completed"):
                self.move(pkg, "ready")
        return self._change(ref, actor, "work_package.routed", change, data={"provider": prov.id})

    def start(self, ref: str, provider: str, agent: str | None = None, session: str | None = None,
              actor: str = "agent") -> WorkPackage:
        """An agent starts working. Refused until a person approved the package (when approval is required).
        Records the project's file hashes, so the result can be compared with what really changed."""
        with self._lock():
            pkg = self.get(ref)
            if pkg.execution.approval_required and not pkg.approvals:
                raise ValueError(f"work package {pkg.short} is waiting for a person to approve it: "
                                 f"ask the user to run  relay work approve {pkg.short}")
            if pkg.status == "in_progress" and pkg.lifecycle.assigned_provider not in (None, provider):
                raise ValueError(f"work package {pkg.short} is already being worked on by {pkg.lifecycle.assigned_provider}")
            if pkg.status != "in_progress":
                self.move(pkg, "in_progress")
            pkg.lifecycle.assigned_provider = provider
            pkg.lifecycle.assigned_agent = agent
            pkg.lifecycle.session_reference = session
            pkg.lifecycle.started_at = now()
            pkg.lifecycle.blocker = ""
            self._baseline(pkg)
            return self._save(pkg, None, "work_package.started", actor, {"provider": provider})

    def block(self, ref: str, reason: str, actor: str = "agent") -> WorkPackage:
        def change(pkg):
            self.move(pkg, "blocked")
            pkg.lifecycle.blocker = reason
            pkg.notes.append(Note(author=actor, kind="blocker", text=reason, trust="agent" if actor == "agent" else "user"))
        return self._change(ref, actor, "work_package.blocked", change)

    def unblock(self, ref: str, actor: str = "user") -> WorkPackage:
        def change(pkg):
            self.move(pkg, "ready")
            pkg.lifecycle.blocker = ""
        return self._change(ref, actor, "work_package.updated", change, data={"status": "ready"})

    def note(self, ref: str, text: str, kind: str = "note", author: str = "user", trust: str = "user") -> WorkPackage:
        if not text.strip():
            raise ValueError("the note is empty")

        def change(pkg):
            pkg.notes.append(Note(author=author, kind=kind, text=text, trust=trust))
        event = "approval.requested" if kind == "approval_request" else (
            "work_package.review_received" if kind == "review" else "work_package.note_added")
        return self._change(ref, author if author in ("agent", "user") else "user", event, change, data={"kind": kind})

    def accept(self, ref: str, note: str = "") -> WorkPackage:
        """A person accepts the latest result: the package is completed."""
        with self._lock():
            pkg = self.get(ref)
            if not pkg.results:
                raise ValueError(f"work package {pkg.short} has no result to accept yet")
            self.move(pkg, "completed")
            pkg.lifecycle.completed_at = now()
            self._set_verification(pkg, "human_accepted")
            if note:
                pkg.notes.append(Note(author="user", kind="review", text=note))
            return self._save(pkg, None, "work_package.completed", "user")

    def rework(self, ref: str, corrections: str, provider: str | None = None) -> WorkPackage:
        """Send it back for another round, with what to correct. The latest result is marked rejected."""
        with self._lock():
            pkg = self.get(ref)
            if pkg.status not in ("review_needed", "completed", "failed", "blocked"):
                raise ValueError(f"work package {pkg.short} is {pkg.status}: nothing to rework yet")
            self.move(pkg, "ready")
            if pkg.results:
                self._set_verification(pkg, "human_rejected")
            if corrections.strip():
                pkg.notes.append(Note(author="user", kind="correction", text=corrections))
            if provider:
                from .providers import get_provider
                pkg.lifecycle.assigned_provider = pkg.execution.preferred_provider = get_provider(provider).id
            pkg.lifecycle.completed_at = None
            return self._save(pkg, None, "work_package.reopened", "user", {"provider": provider})

    def archive(self, ref: str, archived: bool = True) -> WorkPackage:
        def change(pkg):
            if archived and pkg.status == "in_progress":
                raise ValueError(f"work package {pkg.short} is in progress: block or finish it before archiving")
            pkg.archived = archived
        return self._change(ref, "user", "work_package.archived" if archived else "work_package.updated", change)

    def fail(self, ref: str, reason: str, actor: str = "user") -> WorkPackage:
        def change(pkg):
            self.move(pkg, "failed")
            pkg.notes.append(Note(author=actor, kind="note", text=f"Failed: {reason}"))
        return self._change(ref, actor, "work_package.failed", change)

    # ------------------------------------------------------------ results

    def submit_result(self, ref: str, data: dict, actor: str = "agent") -> tuple[WorkPackage, ResultPackage]:
        """Store a Result Package. Relay adds what it observed in the files; the agent's own claims stay as claims."""
        with self._lock():
            pkg = self.get(ref)
            data = {**data, "schema": RESULT_SCHEMA, "work_package_id": pkg.package_id}
            data.pop("observed", None)            # never trusted from the sender
            data.pop("verification", None)
            data.pop("received_at", None)
            result = ResultPackage.model_validate(migrate(data, RESULT_SCHEMA))
            if result.result_id in pkg.results:
                return pkg, next(r for r in self.results(pkg) if r.result_id == result.result_id)  # repeated send
            if pkg.status not in ("in_progress", "blocked", "review_needed", "ready"):
                raise ValueError(f"work package {pkg.short} is {pkg.status}: it is not waiting for a result")
            result.started_at = result.started_at or pkg.lifecycle.started_at
            result.completed_at = result.completed_at or now()
            result.observed = self._observe(pkg, result)
            folder = self._folder(pkg.package_id) / "results"
            folder.mkdir(exist_ok=True)
            atomic_write(folder / f"{result.result_id}.json", json.dumps(result.dump(), indent=1, ensure_ascii=False))
            pkg.results.append(result.result_id)
            target = RESULT_TO_STATUS[result.status]
            if pkg.status == "ready":
                pkg.lifecycle.status = "in_progress"  # a result for work started outside Relay
            if pkg.status != target:
                self.move(pkg, target)
            if target == "blocked":
                pkg.lifecycle.blocker = result.summary[:1000]
            self._save(pkg, None, "result_package.received", actor,
                       {"result_id": result.result_id, "status": result.status, "provider": result.provider})
        return pkg, result

    def _set_verification(self, pkg: WorkPackage, value: str) -> None:
        if not pkg.results:
            return
        path = self._folder(pkg.package_id) / "results" / f"{pkg.results[-1]}.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        data["verification"] = value
        atomic_write(path, json.dumps(data, indent=1, ensure_ascii=False))

    # ------------------------------------------------------------ what really changed

    def _project_root(self, pkg: WorkPackage) -> Path | None:
        """The package's project folder, only if it still exists and its Relay memory (if any) is trusted here."""
        if not pkg.project.root:
            return None
        root = Path(pkg.project.root)
        if not root.is_dir() or foreign(root):
            return None
        return root.resolve()

    def _baseline(self, pkg: WorkPackage) -> None:
        root = self._project_root(pkg)
        path = self._folder(pkg.package_id) / "baseline.json"
        if root is None:
            path.unlink(missing_ok=True)
            return
        files = Relay(root).snapshot()
        if len(files) > MAX_BASELINE_FILES:
            path.unlink(missing_ok=True)
            return
        atomic_write(path, json.dumps({"root": str(root), "at": now().isoformat(), "commit": Relay(root).commit(),
                                       "files": files}))

    def _observe(self, pkg: WorkPackage, result: ResultPackage) -> Observation:
        path = self._folder(pkg.package_id) / "baseline.json"
        root = self._project_root(pkg)
        if root is None or not path.is_file():
            return Observation(note="no project folder or no baseline recorded when work started: changes not observed")
        try:
            base = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return Observation(note="baseline unreadable: changes not observed")
        before, after = base.get("files", {}), Relay(root).snapshot()
        changed = sorted(f for f in before.keys() & after.keys() if before[f] != after[f])
        added, removed = sorted(after.keys() - before.keys()), sorted(before.keys() - after.keys())
        touched = set(changed) | set(added) | set(removed)
        claimed = {c.replace("\\", "/").removeprefix("./") for c in result.files_changed}
        return Observation(method="file_hashes", files_changed=changed[:500], files_added=added[:500],
                           files_removed=removed[:500],
                           claimed_but_unchanged=sorted(claimed - touched)[:200],
                           changed_but_unclaimed=sorted(touched - claimed)[:200],
                           git_commit_before=base.get("commit"), git_commit_after=Relay(root).commit(),
                           note="compared file contents from when work started with now; other sessions may "
                                "have changed files meanwhile")

    # ------------------------------------------------------------ import / export

    def export(self, ref: str) -> dict:
        """One portable JSON bundle: the package, its results and its history. No server needed to move it."""
        pkg = self.get(ref)
        bundle = {"schema": "relay.work-bundle", "schema_version": "1.0.0", "exported_at": now().isoformat(),
                  "package": pkg.dump(), "results": [r.dump() for r in self.results(pkg)],
                  "history": self.history(pkg)}
        with self._lock():
            self._emit("work_package.exported", pkg.package_id, "user")
        return bundle

    def import_(self, data: dict, origin: str = "file") -> tuple[WorkPackage, bool]:
        """Read a bundle or a bare package. Its content came from elsewhere: it starts as incoming, unapproved, with
        its project folder cleared (a path from another computer means nothing here)."""
        if not isinstance(data, dict):
            raise ValueError("not a Relay work package")
        results: builtins.list = []
        if data.get("schema") == "relay.work-bundle":
            results = data.get("results") or []
            data = data.get("package") or {}
        pkg = WorkPackage.model_validate(migrate(data, WORK_SCHEMA))
        with self._lock():
            folder = self.packages / pkg.package_id
            if folder.exists():
                existing = self._read(pkg.package_id)
                if existing.provenance.dedupe_key == (pkg.provenance.dedupe_key or self.dedupe_key(pkg)):
                    return existing, True
                raise ValueError(f"a different work package with id {pkg.short} already exists here")
            pkg.provenance.imported_from = origin[:300]
            pkg.provenance.dedupe_key = pkg.provenance.dedupe_key or self.dedupe_key(pkg)
            pkg.provenance.created_by = "import"
            pkg.approvals = []
            pkg.lifecycle.status = "incoming"
            pkg.lifecycle.started_at = None
            pkg.project.root = None
            pkg.execution.approval_required = True  # what may be done is decided here, by a person
            pkg.permissions = type(pkg.permissions)()
            for note in pkg.notes:
                note.trust = "untrusted"  # nobody here wrote it
            pkg.provenance.revision = 1
            kept = []
            for raw in results:
                try:
                    result = ResultPackage.model_validate(migrate({**raw, "work_package_id": pkg.package_id},
                                                                  RESULT_SCHEMA))
                except ValueError:
                    continue
                result.verification = "agent_reported"  # a review or an observation made elsewhere is a claim here
                result.observed = Observation()
                kept.append(result)
            pkg.results = [r.result_id for r in kept]
            self._write(pkg)
            (folder / "results").mkdir(exist_ok=True)
            for result in kept:
                atomic_write(folder / "results" / f"{result.result_id}.json",
                             json.dumps(result.dump(), indent=1, ensure_ascii=False))
            self._write(pkg)  # again, so brief.md lists the results
            self._emit("work_package.imported", pkg.package_id, "import", {"origin": origin[:120]})
        return pkg, False

    def doctor(self) -> builtins.list[str]:
        """Problems in the store, one line each."""
        problems: builtins.list[str] = []
        if not self.packages.is_dir():
            return problems
        for folder in self.packages.iterdir():
            try:
                self._read(folder.name)
            except ValueError as error:
                problems.append(f"{folder.name}: {error}")
        return problems


# ---------------------------------------------------------------- building packages


def project_ref(path: str | Path | None) -> ProjectRef:
    """Describe the project at `path` (or the Relay project around it). Refuses a folder that does not exist."""
    if not path:
        return ProjectRef()
    folder = Path(path).expanduser().resolve()
    if not folder.is_dir():
        raise ValueError(f"project folder not found: {path}")
    root = find_root(folder) or folder
    top = _git(root, "rev-parse", "--show-toplevel")
    if top and not find_root(folder):
        root = Path(top.strip()).resolve()
    branch = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    commit = _git(root, "rev-parse", "HEAD")
    return ProjectRef(project_name=root.name, root=str(root), git_branch=branch.strip() if branch else None,
                      git_commit=commit.strip()[:40] if commit else None)


EXTRACTED_NOTE = ("extracted from imported text ({origin}): {fields}. Relay copied these from the imported text "
                  "without any AI; they are the person's requirements only once a person has read and approved them.")

_HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)]|\[[ xX]\])\s+(.*)$")
SECTIONS = {
    "acceptance": ("acceptance", "criteri di accettazione", "criteri", "done when", "definition of done",
                   "success criteria", "criterios de aceptación", "critères d'acceptation"),
    "functional": ("requirement", "requisiti", "functional", "requisitos", "exigences"),
    "constraints": ("constraint", "vincoli", "restrizioni", "limitations", "restricciones", "contraintes"),
    "non_functional": ("non-functional", "non functional", "non funzionali", "performance", "security"),
    "excluded": ("out of scope", "non incluso", "excluded", "fuori scope", "non-goals", "non goals"),
    "included": ("in scope", "scope", "incluso"),
    "questions": ("open question", "domande aperte", "questions", "domande"),
    "assumptions": ("assumption", "assunzioni", "ipotesi"),
}
TYPE_WORDS = [("review", ("review", "revisiona", "code review", "audit")),
              ("research", ("research", "ricerca", "investigate", "compare", "confronta")),
              ("design", ("design", "architettura", "architecture", "progetta")),
              ("documentation", ("document", "readme", "documentazione", "docs")),
              ("question", ("?",)),
              ("development", ("implement", "build", "fix", "add", "create", "implementa", "aggiungi", "crea",
                               "refactor", "bug"))]


def structure(text: str) -> dict:
    """Deterministic structuring of a captured text (a spec from a chat): title, goal and the lists under familiar
    headings. No language model: what is not found stays in the text, which travels with the package anyway."""
    lines = text.replace("\r\n", "\n").split("\n")
    out: dict = {k: [] for k in SECTIONS}
    goal_lines: list[str] = []
    title, section, seen_heading = "", None, False
    for raw in lines:
        heading = _HEADING.match(raw)
        bold = re.match(r"^\s*\*\*(.+?)\*\*:?\s*$", raw)
        label = (heading.group(2) if heading else bold.group(1) if bold else None)
        if label is not None:
            if not title and heading:
                title = label
                continue
            low = label.lower()
            section = next((k for k, words in SECTIONS.items() if any(w in low for w in words)), None)
            seen_heading = True
            continue
        bullet = _BULLET.match(raw)
        if section and bullet:
            out[section].append(bullet.group(1).strip())
        elif not seen_heading and raw.strip() and not bullet:
            if not title:
                title = raw.strip()
            elif len(" ".join(goal_lines)) < 400:
                goal_lines.append(raw.strip())
    title = re.sub(r"^[#*\s]+|[*\s]+$", "", title)[:120] or "Work from a captured text"
    low = text.lower()
    task_type = next((t for t, words in TYPE_WORDS if any(w in low[:600] for w in words)), "other")
    return {"title": title, "goal": " ".join(goal_lines)[:600], "task_type": task_type, **out}


def build(*, title: str | None = None, text: str = "", goal: str = "", description: str = "",
          provider: str = "user", capture_method: str = "cli", created_by: str = "user", project: str | None = None,
          task_type: str | None = None, priority: str = "normal", acceptance: list[str] | None = None,
          constraints: list[str] | None = None, files: list[str] | None = None, destination: str | None = None,
          url: str | None = None, conversation_title: str | None = None, prompt: str | None = None,
          application: str = "", approval_required: bool = True, permissions: dict | None = None,
          parent: str | None = None) -> WorkPackage:
    """A Work Package from the few things a person or a capture gives. `text` is imported (untrusted) content: its
    familiar sections are extracted, the whole text travels as 'imported'."""
    found = structure(text) if text.strip() else {}
    data = {
        "source": {"provider": provider, "application": application, "capture_method": capture_method,
                   "conversation_title": conversation_title, "url": url},
        "project": project_ref(project).model_dump(),
        "intent": {"title": title or found.get("title") or "Untitled work",
                   "goal": goal or found.get("goal", ""), "description": description,
                   "task_type": task_type or (found.get("task_type") if found.get("task_type") != "other" else None)
                   or "development", "priority": priority},
        "requirements": {"functional": found.get("functional", []), "non_functional": found.get("non_functional", []),
                         "constraints": [*(constraints or []), *found.get("constraints", [])]},
        "scope": {"included": found.get("included", []), "excluded": found.get("excluded", [])},
        "acceptance_criteria": [*(acceptance or []), *found.get("acceptance", [])],
        "assumptions": found.get("assumptions", []),
        "open_questions": found.get("questions", []),
        "context": {"relevant_files": files or [],
                    "imported": [Imported(text=text, origin=provider, prompt=prompt).model_dump()] if text.strip() else []},
        "execution": {"preferred_provider": destination, "approval_required": approval_required},
        "provenance": {"created_by": created_by, "parent_package_id": parent},
    }
    if permissions:
        data["permissions"] = permissions
    extracted = [name for name, given, got in (("title", title, found.get("title")), ("goal", goal, found.get("goal")))
                 if got and not given]
    extracted += [k for k in ("functional", "non_functional", "constraints", "acceptance", "included", "excluded")
                  if found.get(k)]
    if extracted:  # say where these came from: an agent must not mistake text copied from a chat for the person's words
        data["notes"] = [{"author": "relay", "kind": "note", "trust": "user",
                          "text": EXTRACTED_NOTE.format(origin=provider, fields=", ".join(extracted))}]
    return WorkPackage.model_validate(data)


def age(moment: datetime) -> str:
    seconds = max(0, int((now() - moment).total_seconds()))
    for size, unit in ((86400, "d"), (3600, "h"), (60, "m")):
        if seconds >= size:
            return f"{seconds // size}{unit} ago"
    return "just now"
