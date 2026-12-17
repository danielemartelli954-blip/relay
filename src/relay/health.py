"""Deep checks of a project's stored state, for `relay doctor --full` and `relay verify --full`.

Read-only: nothing here changes or deletes anything. Each check is (ok, what was checked, how to fix it).
"""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from pydantic import ValidationError

from .engine import SCHEMA, Relay, _git
from .models import Attempt, Checkpoint, Decision, Event, Fact, Proof, Task

MODELS = {"fact": Fact, "task": Task, "decision": Decision, "event": Event, "attempt": Attempt,
          "checkpoint": Checkpoint, "proof": Proof}


def _integrity(path: Path) -> str:
    """'ok', or what SQLite reports. Opened read-only so a damaged file is not touched."""
    try:
        db = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=10)
    except sqlite3.Error as error:
        return str(error)
    try:
        return db.execute("PRAGMA integrity_check").fetchone()[0]
    except sqlite3.Error as error:
        return str(error)
    finally:
        db.close()


def unreadable_items(relay: Relay) -> list[str]:
    """Ids of stored items that no longer parse (other items stay usable)."""
    bad = []
    with relay._db(write=False) as db:
        rows = db.execute("SELECT id, kind, body FROM items").fetchall()
    for item_id, kind, body in rows:
        model = MODELS.get(kind)
        if model is None:
            continue  # kinds this version does not know (written by a newer Relay): left alone
        try:
            model.model_validate_json(body)  # type: ignore[attr-defined]
        except (ValidationError, ValueError):
            bad.append(f"{item_id} ({kind})")
    return bad


def deep_checks(relay: Relay) -> list[tuple[bool, str, str]]:
    from . import reports, services
    checks: list[tuple[bool, str, str]] = []
    state = relay.dir / "state.db"
    if not state.exists():
        return [(False, "project state exists", "run relay init")]
    result = _integrity(state)
    if result != "ok" and (relay.dir / "state.db-journal").exists():
        # A write was interrupted (crash, killed process). SQLite undoes it the next time the state is opened for
        # writing; this check opens it read-only, so it cannot. That is not damage: never advise a restore for it.
        checks.append((False, "an interrupted write is waiting to be undone",
                       "run any relay command, such as relay status, then check again"))
        return checks
    checks.append((result == "ok", "state database integrity" + ("" if result == "ok" else f": {result}"),
                   "relay restore <backup> (the current file is kept in .relay/backups/ first)"))
    if result != "ok":
        return checks
    with relay._db(write=False) as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
    checks.append((version == SCHEMA, f"state format version {version} (this Relay writes {SCHEMA})", "update Relay"))
    bad = unreadable_items(relay)
    checks.append((not bad, "every stored item readable" + (f": not {', '.join(bad[:10])}" if bad else ""),
                   "relay restore <backup>, or report it with relay support"))
    coord = relay.dir / "coord.db"
    if coord.exists():
        result = _integrity(coord)
        checks.append((result == "ok", "coordination database integrity" + ("" if result == "ok" else f": {result}"),
                       "stop every session, then move .relay/coord.db aside: it holds only live coordination, not memory"))
    leftovers = [p.name for p in relay.dir.glob("state.db.restore")]
    leftovers += [p.name for p in relay.dir.glob(".*.*") if p.is_file() and p.name != ".gitignore"]
    checks.append((not leftovers, "no files left by an interrupted write" + (f": {', '.join(leftovers[:5])}" if leftovers else ""),
                   "leftovers of an interrupted write; once no relay command is running they can be deleted"))
    folder = relay.dir / "backups"
    backups = sorted(folder.glob("*.db"), key=lambda p: p.stat().st_mtime) if folder.is_dir() else []
    if backups:
        days = (time.time() - backups[-1].stat().st_mtime) / 86400
        checks.append((True, f"newest backup {backups[-1].name}, {days:.0f} day(s) old", ""))
    else:
        checks.append((True, "no backup yet (relay backup makes one)", ""))
    link = relay.dir / "handoff.link"
    if bad:
        pass  # the checks below read every item, and would stop on the unreadable ones
    elif link.exists():
        try:
            stale = reports.check_link(relay, str(link))
            checks.append((True, "handoff.link readable" + (f"; {len(stale)} item(s) no longer match the code: relay share"
                                                             if stale else ", matches the code"), ""))
        except ValueError as error:
            checks.append((False, f"handoff.link: {error}", "relay share writes it again"))
    if not bad:
        found = services.verify(relay)
        checks.append((not found["to_check"], "facts and decisions match their sources"
                       + (f": check {', '.join(found['to_check'][:10])}" if found["to_check"] else ""),
                       "relay verify, then relay confirm <id>"))
    branch = (_git(relay.root, "rev-parse", "--abbrev-ref", "HEAD") or "").strip()
    common = (_git(relay.root, "rev-parse", "--git-common-dir") or "").strip()
    gitdir = (_git(relay.root, "rev-parse", "--git-dir") or "").strip()
    if branch:
        linked = common and gitdir and (relay.root / common).resolve() != (relay.root / gitdir).resolve()
        checks.append((True, f"git branch {branch}, {'a linked worktree' if linked else 'the main worktree'}", ""))
    else:
        checks.append((True, "not a git repository: history comes from Relay's own snapshots", ""))
    return checks
