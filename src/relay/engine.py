"""Local incremental engine: what changed, and which facts that puts in doubt.

Project files are only read, never executed.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from . import symbols
from .models import Decision, Event, EventType, Fact, SourceRef, now

SKIP_DIRS = {".git", ".relay", "node_modules", "dist", "build", ".venv", "venv", "__pycache__", "target", "vendor", ".pytest_cache"}
SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".keystore", ".jks", ".ppk", ".kdbx", ".tfstate", ".tfvars")
SECRET_NAMES = {".netrc", "_netrc", ".npmrc", ".pypirc", ".pgpass", ".git-credentials", ".htpasswd",
                "credentials", "credentials.json", "service-account.json", "secrets.json", "secrets.yaml",
                "secrets.yml", "secrets.toml"}
SCHEMA = 1
MAX_BYTES = 500_000
LIMIT = 20
SOURCE_SUFFIXES = (".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".rs", ".go", ".java", ".kt", ".rb", ".php", ".cs", ".c", ".h", ".cpp", ".swift", ".sh", ".sql")
MARKER = re.compile(r"(?:#|//|/\*|<!--|--)\s*(TODO|FIXME|HACK|XXX|DECISION)\b[:\s-]*(.*)")
# Sample code bundled with a project: indexed, but its TODOs and decisions are not the project's own.
SAMPLE_DIRS = {"examples", "example", "samples", "sample", "fixtures", "__fixtures__", "testdata", "test_data"}
ADR = re.compile(r"(^|/)(adr|adrs|decisions)/[^/]+\.md$", re.I)
WHY = re.compile(r"\b(because|instead of|decid\w*|switch(?:ed)? to)\b", re.I)


def _git(root: Path, *args: str) -> str | None:
    # A cloned repository can configure an fsmonitor program: keep git from running it.
    try:
        return subprocess.run(
            ["git", "-c", "core.fsmonitor=false", *args],
            cwd=root, capture_output=True, check=True, encoding="utf-8", errors="replace",
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None


def _is_secret(name: str) -> bool:
    base = name.rsplit("/", 1)[-1].lower()
    if base.startswith(".env"):
        return not base.endswith((".example", ".sample", ".template"))
    return (base in SECRET_NAMES or base.endswith(SECRET_SUFFIXES)
            or (base.startswith(("id_rsa", "id_dsa", "id_ecdsa", "id_ed25519")) and not base.endswith(".pub")))


def _list_files(root: Path) -> list[str]:
    out = _git(root, "ls-files", "-co", "--exclude-standard", "-z")
    if out is not None:
        names = [n for n in out.split("\0") if n]
    else:
        names = []
        for folder, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            names += [Path(folder, f).relative_to(root).as_posix() for f in files]
    return sorted(n for n in names if not SKIP_DIRS.intersection(n.split("/")[:-1]))


def _read(path: Path) -> str | None:
    """Text of a small, non-binary file, with line endings normalised."""
    try:
        if not path.is_file() or path.stat().st_size > MAX_BYTES:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data:
        return None
    return data.decode("utf-8", errors="replace").replace("\r\n", "\n")


def atomic_write(path: Path, text: str) -> None:
    """Readers see the old file or the new one, never half of it."""
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        for attempt in range(50):
            try:
                os.replace(temp, path)
                return
            except PermissionError:  # Windows: someone is reading it right now
                if attempt == 49:
                    raise
                time.sleep(0.02)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


class Relay:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.dir = self.root / ".relay"

    @contextmanager
    def _db(self, write: bool = True):
        """One transaction: everything is saved, or nothing. Writers take turns."""
        self.dir.mkdir(exist_ok=True)
        ignore = self.dir / ".gitignore"
        if not ignore.exists():
            # Private until the user decides otherwise.
            ignore.write_text("*\n", encoding="utf-8")
        db = sqlite3.connect(self.dir / "state.db", timeout=30, isolation_level=None)
        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA:
                raise ValueError("this state was written by a newer Relay: update Relay")
            if version < SCHEMA:
                db.execute("CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, hash TEXT NOT NULL)")
                db.execute("CREATE TABLE IF NOT EXISTS symbols (path TEXT PRIMARY KEY, names TEXT NOT NULL)")
                db.execute("CREATE TABLE IF NOT EXISTS items (id TEXT PRIMARY KEY, kind TEXT NOT NULL, body TEXT NOT NULL)")
                db.execute(f"PRAGMA user_version = {SCHEMA}")
            yield db
            db.execute("COMMIT")
        except sqlite3.OperationalError as error:
            raise ValueError(f"cannot use the state right now ({error}): try again")
        except sqlite3.DatabaseError:
            raise ValueError("the state is damaged: run relay restore <backup>, or relay uninstall --yes then relay init")
        finally:
            db.close()  # closing without COMMIT rolls back

    @staticmethod
    def _rows(db, kind: str, model) -> list:
        return [model.model_validate_json(body) for (body,) in
                db.execute("SELECT body FROM items WHERE kind = ? ORDER BY rowid", (kind,))]

    def items(self, kind: str, model):
        with self._db(write=False) as db:
            return self._rows(db, kind, model)

    def initialized(self) -> bool:
        if not (self.dir / "state.db").exists():
            return False
        with self._db(write=False) as db:
            return db.execute("SELECT 1 FROM items WHERE kind = 'event' LIMIT 1").fetchone() is not None

    @staticmethod
    def _put(db, kind: str, item) -> None:
        db.execute("INSERT OR REPLACE INTO items VALUES (?, ?, ?)", (item.id, kind, item.model_dump_json()))

    @staticmethod
    def _next_id(db, kind: str, prefix: str) -> str:
        ids = [int(i[len(prefix):]) for (i,) in db.execute("SELECT id FROM items WHERE kind = ?", (kind,))]
        return f"{prefix}{max(ids, default=0) + 1}"

    def inside(self, name: str, folders: dict | None = None) -> bool:
        """False for a link that leaves the project or points at a secret."""
        path = self.root / name
        # Resolving every file is slow: a plain file only needs its folder checked, once.
        if folders is not None and not path.is_symlink():
            if path.parent not in folders:
                folders[path.parent] = path.parent.resolve().is_relative_to(self.root)
            return folders[path.parent]
        real = path.resolve()
        return real.is_relative_to(self.root) and not _is_secret(real.name)

    def snapshot(self) -> dict[str, str]:
        found, folders = {}, {}
        for name in _list_files(self.root):
            if _is_secret(name) or not self.inside(name, folders):
                continue
            text = _read(self.root / name)
            if text is not None:
                found[name] = _digest(text)
        return found

    def commit(self) -> str | None:
        out = _git(self.root, "rev-parse", "HEAD")
        return out.strip() if out else None

    def source(self, file: str, start: int | None = None, end: int | None = None) -> SourceRef:
        path = (self.root / file).resolve()
        if not path.is_relative_to(self.root) or _is_secret(path.name):
            raise ValueError(f"not a readable project file: {file}")
        text = _read(path)
        if text is None:
            raise ValueError(f"not a readable project file: {file}")
        if start is not None:
            lines = text.split("\n")
            end = end or start
            if not 1 <= start <= end <= len(lines):
                raise ValueError(f"lines {start}-{end} are outside {file}")
            text = "\n".join(lines[start - 1:end])
        return SourceRef(file=path.relative_to(self.root).as_posix(), start=start, end=end, hash=_digest(text))

    def _holds(self, ref: SourceRef) -> str:
        """'same', 'changed' or 'gone'."""
        try:
            return "same" if self.source(ref.file, ref.start, ref.end).hash == ref.hash else "changed"
        except ValueError:
            return "changed" if (self.root / ref.file).is_file() else "gone"

    def _moved(self, ref: SourceRef) -> bool:
        """The watched lines only shifted: follow them, if they are in exactly one place."""
        if ref.start is None or not self.inside(ref.file):
            return False
        text = _read(self.root / ref.file)
        if text is None:
            return False
        lines, size = text.split("\n"), (ref.end or ref.start) - ref.start + 1
        hits = [i for i in range(len(lines) - size + 1) if _digest("\n".join(lines[i:i + size])) == ref.hash]
        if len(hits) != 1:
            return False
        ref.start, ref.end = hits[0] + 1, hits[0] + size
        return True

    def add_fact(self, statement: str, file: str | None = None, start: int | None = None,
                 end: int | None = None, status: str = "inferred", confidence: str = "medium",
                 dependencies: list[str] | None = None) -> Fact:
        source = self.source(file, start, end) if file else None
        with self._db() as db:
            known = {i for (i,) in db.execute("SELECT id FROM items WHERE kind = 'fact'")}
            missing = set(dependencies or []) - known
            if missing:
                raise ValueError(f"unknown facts: {', '.join(sorted(missing))}")
            fact = Fact(id=self._next_id(db, "fact", "f"), statement=" ".join(statement.split()),
                        source=source, status=status, confidence=confidence,
                        dependencies=dependencies or [])
            self._put(db, "fact", fact)
        return fact

    def confirm(self, fact_id: str) -> Fact:
        """The user or agent checked it again: watch the source as it is now."""
        with self._db() as db:
            fact = next((f for f in self._rows(db, "fact", Fact) if f.id == fact_id), None)
            if fact is None:
                raise ValueError(f"unknown fact: {fact_id}")
            if fact.source:
                self._moved(fact.source)
                fact.source = self.source(fact.source.file, fact.source.start, fact.source.end)
            fact.status, fact.last_verified, fact.retired = "user_confirmed", now(), False
            self._put(db, "fact", fact)
        return fact

    def _doubt(self, facts: list[Fact]) -> list[Fact]:
        """Mark facts whose source moved, then everything that depends on them."""
        hit = []
        for fact in facts:
            if fact.status in ("stale", "invalidated") or not fact.source:
                continue
            holds = self._holds(fact.source)
            if holds == "changed" and self._moved(fact.source):
                continue
            if holds != "same":
                fact.status = "stale" if holds == "changed" else "invalidated"
                hit.append(fact)
        doubted = {f.id for f in facts if f.status in ("stale", "invalidated")}
        grew = True
        while grew:
            grew = False
            for fact in facts:
                if fact.id not in doubted and doubted.intersection(fact.dependencies):
                    fact.status = "stale"
                    doubted.add(fact.id)
                    hit.append(fact)
                    grew = True
        return hit

    def _symbols(self, names) -> dict[str, list[str]]:
        return {n: symbols.parse(n, _read(self.root / n) or "")[0] for n in names if symbols.supported(n)}

    @staticmethod
    def _store_symbols(db, found: dict, gone=()) -> None:
        db.executemany("INSERT OR REPLACE INTO symbols VALUES (?, ?)", [(n, json.dumps(v)) for n, v in found.items()])
        db.executemany("DELETE FROM symbols WHERE path = ?", [(n,) for n in gone])

    def record(self, type: EventType, description: str) -> None:
        with self._db() as db:
            self._put(db, "event", Event(id=self._next_id(db, "event", "e"), type=type,
                                         description=description, commit=self.commit()))

    def init(self, depth: str = "standard") -> dict:
        """Record the project. Beyond 'quick', also propose risks and decisions that have evidence."""
        if depth not in ("quick", "standard", "deep"):
            raise ValueError("depth must be quick, standard or deep")
        if self.initialized():
            raise ValueError("already initialized: run update")
        files = self.snapshot()
        source = [f for f in files if f.endswith(SOURCE_SUFFIXES)]
        modules = {f.split("/")[0] if "/" in f else "." for f in source}
        risks, decisions = ([], []) if depth == "quick" else self._detect(files)
        if depth == "deep":
            decisions += self._from_commits()
        found = self._symbols(files)
        facts = [(f"Marked in the code: {text}", self.source(file, line)) for file, line, text in risks[:LIMIT]]
        with self._db() as db:
            db.executemany("INSERT OR REPLACE INTO files VALUES (?, ?)", files.items())
            self._store_symbols(db, found)
            for i, (statement, ref) in enumerate(facts, 1):
                self._put(db, "fact", Fact(id=f"f{i}", statement=statement, source=ref,
                                           status="inferred", confidence="low"))
            for title, reason, ref in decisions[:LIMIT]:
                self._put(db, "decision", Decision(id=self._next_id(db, "decision", "d"), title=title,
                                                   reason=reason, evidence=[ref] if ref else []))
            self._put(db, "event", Event(id="e1", type=EventType.INITIALIZED,
                                         description=f"{len(files)} files recorded", commit=self.commit()))
        return {"files": len(files), "source_files": len(source), "modules": len(modules),
                "risks": min(len(risks), LIMIT), "decisions": min(len(decisions), LIMIT),
                "not_kept": max(len(risks) - LIMIT, 0) + max(len(decisions) - LIMIT, 0)}

    def _detect(self, files) -> tuple[list, list]:
        """Risks from TODO-style comments; decisions from DECISION comments and decision records."""
        risks, decisions = [], []
        for name in files:
            if SAMPLE_DIRS.intersection(part.lower() for part in name.split("/")[:-1]):
                continue
            text = _read(self.root / name) or ""
            if ADR.search(name):
                title = next((row.lstrip("# ").strip() for row in text.split("\n") if row.startswith("#")), "")
                if title:
                    decisions.append((title, f"recorded in {name}", self.source(name)))
            if not name.endswith(SOURCE_SUFFIXES):
                continue
            lines = (symbols.comments(name, text) if symbols.supported(name)
                     else enumerate(text.split("\n"), 1))
            for number, line in lines:
                found = MARKER.search(line)
                if not found:
                    continue
                tag, note = found.group(1), found.group(2).strip() or "(no text)"
                if tag == "DECISION":
                    decisions.append((note, f"comment in {name}", self.source(name, number)))
                else:
                    risks.append((name, number, f"{tag} {note}"))
        return risks, decisions

    def _from_commits(self) -> list:
        out = _git(self.root, "log", "-200", "--no-show-signature", "--pretty=%h%x09%s") or ""
        rows = (line.split("\t", 1) for line in out.splitlines() if "\t" in line)
        return [(subject, f"commit {sha}", None) for sha, subject in rows if WHY.search(subject)]

    def since(self, commit: str) -> list[str]:
        """Files git reports as different from a commit, including uncommitted ones."""
        if commit.startswith("-"):
            raise ValueError("not a commit")
        out = _git(self.root, "diff", "--name-status", "--no-ext-diff", commit, "--")
        if out is None:
            raise ValueError(f"git cannot compare with {commit}")
        return [line.replace("\t", " ") for line in out.splitlines()]

    def update(self, dry_run: bool = False) -> dict:
        """Only what is new since the last update."""
        if not self.initialized():
            raise ValueError("not initialized: run init")
        with self._db(write=not dry_run) as db:
            current = self.snapshot()
            before = dict(db.execute("SELECT path, hash FROM files"))
            added = sorted(current.keys() - before.keys())
            deleted = sorted(before.keys() - current.keys())
            changed = sorted(f for f in current.keys() & before.keys() if current[f] != before[f])
            renamed = {}
            for old_name in deleted:
                same = [n for n in added if current[n] == before[old_name]]
                if len(same) == 1 and sum(before[o] == before[old_name] for o in deleted) == 1:
                    renamed[old_name] = same[0]
            added = [n for n in added if n not in renamed.values()]
            deleted = [n for n in deleted if n not in renamed]
            facts = self._rows(db, "fact", Fact)
            decisions = self._rows(db, "decision", Decision)
            sources = [f.source for f in facts if f.source] + [r for d in decisions for r in d.evidence]
            old_places = [(r.file, r.start) for r in sources]
            for ref in sources:
                ref.file = renamed.get(ref.file, ref.file)
            doubted = self._doubt(facts)
            for d in decisions:
                for ref in d.evidence:
                    if self._holds(ref) == "changed":
                        self._moved(ref)
            packet = {"added": added, "changed": changed, "deleted": deleted,
                      "renamed": [f"{a} -> {b}" for a, b in renamed.items()],
                      "doubted": [{"id": f.id, "status": f.status, "statement": f.statement} for f in doubted]}
            now_symbols = self._symbols(added + changed + list(renamed.values()))
            old = {p: json.loads(n) for p, n in db.execute("SELECT path, names FROM symbols")}
            for a, b in renamed.items():
                old[b] = old.get(a, [])
            packet["symbols"] = [f"{n}: +{s}" for n, found in now_symbols.items() for s in sorted(set(found) - set(old.get(n, [])))]
            packet["symbols"] += [f"{n}: -{s}" for n in changed + deleted for s in sorted(set(old.get(n, [])) - set(now_symbols.get(n, [])))]
            moved = old_places != [(r.file, r.start) for r in sources]
            if dry_run or not (added or changed or deleted or renamed or doubted or moved):
                return packet
            db.execute("DELETE FROM files")
            db.executemany("INSERT INTO files VALUES (?, ?)", current.items())
            self._store_symbols(db, now_symbols, deleted + list(renamed))
            for fact in facts:
                self._put(db, "fact", fact)
            for d in decisions:
                self._put(db, "decision", d)
            if added or changed or deleted or renamed or doubted:
                described = f"{len(added)} added, {len(changed)} changed, {len(deleted)} deleted"
                if renamed:
                    described += f", {len(renamed)} renamed"
                self._put(db, "event", Event(
                    id=self._next_id(db, "event", "e"), type=EventType.FILES_CHANGED, commit=self.commit(),
                    description=described, impact=added + changed + deleted + list(renamed.values())))
        return packet

    def backup(self, target: Path) -> Path:
        """A consistent copy of the state, safe while others write."""
        if not self.initialized():
            raise ValueError("not initialized: run init")
        source, copy = sqlite3.connect(self.dir / "state.db"), sqlite3.connect(target)
        try:
            source.backup(copy)
        finally:
            source.close()
            copy.close()
        return target

    def restore(self, backup: Path) -> None:
        if not backup.is_file():
            raise ValueError(f"no such backup: {backup}")
        check = sqlite3.connect(backup)
        try:
            if check.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise sqlite3.DatabaseError
            check.execute("SELECT kind, body FROM items LIMIT 1")
        except sqlite3.DatabaseError:
            raise ValueError("that file is not a usable Relay backup")
        finally:
            check.close()
        self.dir.mkdir(exist_ok=True)
        (self.dir / ".gitignore").write_text("*\n", encoding="utf-8")
        temp = self.dir / "state.db.restore"
        shutil.copyfile(backup, temp)
        os.replace(temp, self.dir / "state.db")
