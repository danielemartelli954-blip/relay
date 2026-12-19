"""Operations shared by the CLI and the dashboard. They return data; callers present it."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from . import models
from . import why as timetravel
from .engine import Relay, atomic_write
from .models import Activity, Attempt, Checkpoint, Decision, Event, EventType, Fact, Proof, Task, now

DOUBT = ("stale", "invalidated")
PRIORITY = ("high", "medium", "low")


# Projects initialized on this machine: the only folders hooks and the dashboard act on.
def trusted_file() -> Path:
    return Path(os.environ.get("RELAY_HOME", Path.home() / ".relay-home")) / "trusted.txt"


def trusted() -> list[str]:
    f = trusted_file()
    return f.read_text(encoding="utf-8").splitlines() if f.exists() else []


def trust(root: Path) -> None:
    if str(root) not in trusted():
        f = trusted_file()
        f.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(f, "\n".join(trusted() + [str(root)]) + "\n")


def untrust(root: Path) -> None:
    if str(root) in trusted():
        atomic_write(trusted_file(), "".join(f"{p}\n" for p in trusted() if p != str(root)))


def open_tasks(relay: Relay) -> list[Task]:
    return sorted((t for t in relay.items("task", Task) if not t.done), key=lambda t: PRIORITY.index(t.priority))


def saved_next(relay: Relay) -> str | None:
    """The next step written at the last deliberate save, until a task is closed after it. Shown by resume and the
    dashboard before any task: it is what the previous session said to do."""
    found = saved_next_source(relay)
    return found[0] if found else None


def saved_next_source(relay: Relay) -> tuple[str, Checkpoint] | None:
    """The next step and the save it was written at. A later save without a next step keeps the earlier one: saving a
    note only should not erase what the previous session said to do. It lapses once a task is closed after it."""
    found = [c for c in relay.items("checkpoint", Checkpoint) if c.trigger in ("manual", "milestone")]
    saved = next((c for c in reversed(found) if c.next_actions), None)
    if not saved:
        return None
    tasks = relay.items("task", Task)
    if saved.closed_tasks is None:
        closed_since = any(t.closed_at and t.closed_at > saved.timestamp for t in tasks)
    else:
        closed_since = any(t.done and t.id not in saved.closed_tasks for t in tasks)
    if closed_since:
        return None
    return saved.next_actions[0], saved


def next_task(relay: Relay) -> Task | None:
    closed = {t.id for t in relay.items("task", Task) if t.done}
    return next((t for t in open_tasks(relay) if not t.blocker and all(a in closed for a in t.after)), None)


def next_step(relay: Relay) -> tuple[str, str] | None:
    """The one next step every view shows, and where it comes from: the step written at the last save, else the
    first open task that can start."""
    if found := saved_next_source(relay):
        step, saved = found
        deliberate = [c for c in relay.items("checkpoint", Checkpoint) if c.trigger in ("manual", "milestone")]
        return step, "from the last save" if deliberate[-1].id == saved.id else f"from save {saved.id}"
    if task := next_task(relay):
        return f"{task.id} {task.title}", "first open task"
    return None


def _add(relay: Relay, kind: str, prefix: str, build):
    with relay._db() as db:
        item = build(relay._next_id(db, kind, prefix))
        relay._put(db, kind, item)
    return item


def log(relay: Relay, category: str, description: str) -> Activity:
    """Things that happen to the memory itself: handoffs written, facts confirmed or retired."""
    return _add(relay, "activity", "a", lambda i: Activity(id=i, category=category, description=description))


def add_task(relay: Relay, title: str, priority: str = "medium", files=None, after=None) -> Task:
    if not title.strip():
        raise ValueError("a task needs a title")
    missing = set(after or []) - {t.id for t in relay.items("task", Task)}
    if missing:
        raise ValueError(f"unknown tasks: {', '.join(sorted(missing))}")
    item = _add(relay, "task", "t", lambda i: Task(id=i, title=title, priority=priority, files=files or [], after=after or []))
    relay.record(EventType.FEATURE_ADDED, f"task opened: {title}")
    return item


def _change_task(relay: Relay, task_id: str, event: str | None = None, **values) -> Task:
    with relay._db() as db:
        found = next((t for t in relay._rows(db, "task", Task) if t.id == task_id), None)
        if not found:
            raise ValueError(f"unknown task: {task_id}")
        if found.done:
            raise ValueError(f"{task_id} is already closed ({found.state})")
        changed = Task.model_validate({**found.model_dump(), **values})
        relay._put(db, "task", changed)
    if event:
        kind = EventType.BUG_FIXED if any(w in found.title.lower() for w in ("fix", "bug")) else EventType.FEATURE_ADDED
        relay.record(kind, f"task {event}: {found.title}")
    return changed


def block_task(relay: Relay, task_id: str, reason: str) -> Task:
    if not reason.strip():
        raise ValueError("say why the task is blocked")
    return _change_task(relay, task_id, state="blocked", blocker=reason)


def drop_task(relay: Relay, task_id: str) -> Task:
    return _change_task(relay, task_id, "abandoned", state="abandoned", done=True, closed_at=now())


def done_task(relay: Relay, task_id: str, tested: str = "") -> Task:
    return _change_task(relay, task_id, "done" if tested else "done (unverified)", state="done", done=True,
                        tested=tested, closed_at=now())


def add_decision(relay: Relay, title: str, reason: str, alternatives=None, at: str | None = None,
                 commit: str | None = None, author: str = "", supersedes: str | None = None) -> tuple[Decision, bool]:
    """Returns the decision and whether it is new."""
    if not title.strip() or not reason.strip():
        raise ValueError("a decision needs a title and a reason")
    same = lambda text: " ".join(text.lower().split()).rstrip(".")
    known = relay.items("decision", Decision)
    found = next((d for d in known if same(d.title) == same(title)), None)
    if found:
        return found, False
    if supersedes and supersedes not in {d.id for d in known}:
        raise ValueError(f"unknown decision: {supersedes}")
    evidence = []
    if at:
        name, line, _ = timetravel.parse_target(relay, at)
        evidence = [relay.source(name, line)]
    new = _add(relay, "decision", "d", lambda i: Decision(
        id=i, title=title, reason=reason, alternatives=alternatives or [], author=author,
        commit=commit, evidence=evidence))
    if supersedes:
        with relay._db() as db:
            old = next(d for d in relay._rows(db, "decision", Decision) if d.id == supersedes)
            old.superseded_by = new.id
            relay._put(db, "decision", old)
    relay.record(EventType.DECISION_MADE, title)
    return new, True


def confirm_fact(relay: Relay, fact_id: str) -> Fact:
    fact = relay.confirm(fact_id)
    log(relay, "verification", f"fact {fact.id} confirmed: {fact.statement}")
    return fact


def retire_fact(relay: Relay, fact_id: str) -> Fact:
    """Stop trusting a fact. It stays stored, with its source and dates."""
    with relay._db() as db:
        fact = next((f for f in relay._rows(db, "fact", Fact) if f.id == fact_id), None)
        if fact is None:
            raise ValueError(f"unknown fact: {fact_id}")
        fact.status, fact.retired, fact.doubted_from = "invalidated", True, None
        relay._put(db, "fact", fact)
    log(relay, "verification", f"fact {fact.id} retired: {fact.statement}")
    return fact


def edit_fact(relay: Relay, fact_id: str, statement: str) -> Fact:
    """Correct a fact's wording. The source stays; the old wording is kept in the activity log."""
    if not statement.strip():
        raise ValueError("a fact needs a statement")
    with relay._db() as db:
        fact = next((f for f in relay._rows(db, "fact", Fact) if f.id == fact_id), None)
        if not fact:
            raise ValueError(f"no fact {fact_id}")
        old = fact.statement
        fact.statement = statement
        fact.status = "user_confirmed"
        fact.last_verified = now()
        relay._put(db, "fact", fact)
    log(relay, "verification", f"fact {fact.id} reworded by a person: was \"{old}\"")
    return fact


def conflicts(relay: Relay) -> list[tuple[str, str, str]]:
    """(kind, id, why) for memory that contradicts itself. Read only."""
    tasks = {t.id: t for t in relay.items("task", Task)}
    out = []
    for t in tasks.values():
        if t.done:
            continue
        for a in t.after:
            if a in tasks and tasks[a].state == "abandoned":
                out.append(("task", t.id, f"waits for {a}, which was dropped: it can never start"))
    decisions = relay.items("decision", Decision)
    ids = {d.id for d in decisions}
    current: dict[str, str] = {}
    for d in decisions:
        if d.superseded_by and d.superseded_by not in ids:
            out.append(("decision", d.id, f"says it was replaced by {d.superseded_by}, which does not exist"))
        if not d.superseded_by:
            key = d.title.strip().lower()
            if key in current:
                out.append(("decision", d.id, f"same title as current decision {current[key]}: replace one of them"))
            current[key] = d.id
    return out


def received_dir(relay: Relay) -> Path:
    return relay.dir / "received"


def receive_handoff(relay: Relay, text: str, name: str) -> tuple[str, list[str]]:
    """Keep a handoff someone sent, after checking it. Nothing in it is obeyed or merged yet."""
    from . import reports

    problems = reports.check_text(relay, text, name)
    folder = received_dir(relay)
    folder.mkdir(exist_ok=True)
    stamp = now().strftime("%Y%m%d-%H%M%S")
    path = folder / f"{stamp}.link"
    n = 1
    while path.exists():
        n += 1
        path = folder / f"{stamp}-{n}.link"
    atomic_write(path, text)
    log(relay, "handoff", f"handoff received and kept as {path.name}: {len(problems)} problem(s) found")
    return path.name, problems


def received(relay: Relay) -> list[dict]:
    from .models import HandoffLink

    out = []
    folder = received_dir(relay)
    for path in sorted(folder.glob("*.link")) if folder.is_dir() else []:
        try:
            link = HandoffLink.model_validate_json(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            out.append({"name": path.name, "error": "not a readable handoff"})
            continue
        out.append({"name": path.name, "summary": link.project_summary, "generated_at": link.generated_at.isoformat(),
                    "tasks": [t.title for t in link.open_tasks], "decisions": [d.title for d in link.recent_decisions],
                    "facts": len(link.facts), "imported": (folder / f"{path.stem}.imported").exists()})
    return out


def import_handoff(relay: Relay, name: str, write: bool = False) -> list[str]:
    """Add a received handoff's open tasks and decisions that are not here yet. Facts are not imported:
    a sender's facts were checked against another copy of the code, so they would claim a check never made here."""
    from .models import HandoffLink

    if not name.endswith(".link") or "/" in name or "\\" in name or name.startswith("."):
        raise ValueError("unknown received handoff")
    path = received_dir(relay) / name
    if not path.is_file():
        raise ValueError("unknown received handoff")
    link = HandoffLink.model_validate_json(path.read_text(encoding="utf-8"))
    titles = {t.title.strip().lower() for t in relay.items("task", Task)}
    known = {d.title.strip().lower() for d in relay.items("decision", Decision)}
    plan = [("task", t) for t in link.open_tasks if t.title.strip().lower() not in titles]
    plan += [("decision", d) for d in link.recent_decisions if d.title.strip().lower() not in known]
    done = []
    item: Any
    for kind, item in plan:
        if kind == "task":
            line = f"task: {item.title} [{item.priority}]"
            if write:
                add_task(relay, item.title, item.priority)
        else:
            line = f"decision: {models.decided(item)}"
            if write:
                add_decision(relay, item.title, item.reason, author=f"handoff {name}")
        done.append(line)
    if write:
        atomic_write(path.with_suffix(".imported"), now().isoformat())
        log(relay, "handoff", f"imported {len(done)} item(s) from {name}")
    return done


def verify(relay: Relay) -> dict:
    """What can no longer be trusted. Reads every watched file; saves nothing."""
    facts = relay.items("fact", Fact)
    bad = {f.id for f in facts if f.status in DOUBT}
    packet = relay.update(dry_run=True)
    bad |= {f["id"] for f in packet["doubted"]}
    bad -= {f["id"] for f in packet.get("revived", [])}  # their code is back as it was
    bad -= {f.id for f in facts if f.retired}
    bad |= {d.id for d in relay.items("decision", Decision) if not d.superseded_by
            and any(relay._holds(r) != "same" for r in d.evidence)}
    unverified = [t.id for t in relay.items("task", Task) if t.state == "done" and not t.tested]
    return {"to_check": sorted(bad), "done_but_untested": unverified}


def add_attempt(relay: Relay, approach: str, outcome: str = "failed", lesson: str = "", files=None) -> Attempt:
    if not approach.strip():
        raise ValueError("say what was tried")
    if outcome not in ("failed", "worked", "partial"):
        raise ValueError("outcome must be failed, worked or partial")
    names = [f.replace("\\", "/").removeprefix("./") for f in files or []]
    for name in names:
        if not (relay.root / name).resolve().is_relative_to(relay.root) or not (relay.root / name).exists():
            raise ValueError(f"not found in this project: {name}")
    return _add(relay, "attempt", "x", lambda i: Attempt(id=i, approach=approach, outcome=outcome, lesson=lesson,
                                                           files=names))


def lessons(relay: Relay, query: str = "") -> list[Attempt]:
    words = query.lower().split()
    found = [a for a in relay.items("attempt", Attempt)
             if all(w in f"{a.approach} {a.lesson} {' '.join(a.files)}".lower() for w in words)]
    return list(reversed(found))


def checkpoint(relay: Relay, note: str, **extra) -> Checkpoint:
    """Where work stands now: the note, the next task, the files changed since the last checkpoint,
    and the project state needed to resume (decisions, failures, file hashes). Never a transcript."""
    if not note.strip():
        raise ValueError("a checkpoint needs a short note")
    previous = relay.items("checkpoint", Checkpoint)
    events = relay.items("event", Event)  # stored in order; timestamps are only to the second
    start = previous[-1].events if previous else 0
    changed = sorted({f for e in events[start:] for f in e.impact})
    upcoming = next_task(relay)
    decisions = [d.id for d in relay.items("decision", Decision) if not d.superseded_by][-5:]
    failures = [a.id for a in relay.items("attempt", Attempt) if a.outcome == "failed"][-5:]
    snapshot = relay.snapshot()
    files = dict(list(snapshot.items())[:5000])
    item = _add(relay, "checkpoint", "c", lambda i: Checkpoint(
        id=i, note=note, next_task=f"{upcoming.id} {upcoming.title}" if upcoming else None,
        open_tasks=len(open_tasks(relay)), events=len(events), changed=changed[:200], decisions=decisions,
        closed_tasks=[t.id for t in relay.items("task", Task) if t.done],
        failures=failures, commit=relay.commit(), files=files, **extra))
    return item


def checkpoint_diff(a: Checkpoint, b: Checkpoint) -> dict:
    """What differs between two checkpoints."""
    added = sorted(set(b.files) - set(a.files))
    deleted = sorted(set(a.files) - set(b.files))
    changed = sorted(f for f in set(a.files) & set(b.files) if a.files[f] != b.files[f])
    return {"from": a.id, "to": b.id, "added": added, "deleted": deleted, "changed": changed,
            "open_tasks": [a.open_tasks, b.open_tasks], "notes": [a.note, b.note],
            "decisions_new": [d for d in b.decisions if d not in a.decisions],
            "failures_new": [f for f in b.failures if f not in a.failures],
            "comparable": bool(a.files and b.files)}


def delete_checkpoint(relay: Relay, checkpoint_id: str) -> None:
    """Remove one checkpoint on request. The others are never rewritten."""
    with relay._db() as db:
        if not db.execute("DELETE FROM items WHERE kind = 'checkpoint' AND id = ?", (checkpoint_id,)).rowcount:
            raise ValueError(f"no checkpoint {checkpoint_id}")
    log(relay, "verification", f"checkpoint {checkpoint_id} deleted on request")


def proof(relay: Relay, task_id: str, criteria=(), tests_required=(), tests_run=(), evidence=(),
          limitations=(), files=(), verified_by: str | None = None) -> Proof:
    """Record the evidence for a task's completion. Status follows the evidence:
    implemented (nothing run), tested (tests reported), verified (tests reported and a person confirmed)."""
    task = next((t for t in relay.items("task", Task) if t.id == task_id), None)
    if not task:
        raise ValueError(f"no task {task_id}")
    for name in files:
        if not relay.inside(name) or not (relay.root / name).is_file():
            raise ValueError(f"not a file of this project: {name}")
    if verified_by and not tests_run:
        raise ValueError("verification needs at least one --test result")
    status = "verified" if verified_by else "tested" if tests_run else "implemented"
    item = _add(relay, "proof", "p", lambda i: Proof(
        id=i, task=task_id, objective=task.title, criteria=list(criteria), files=list(files) or list(task.files),
        tests_required=list(tests_required), tests_run=list(tests_run), evidence=list(evidence),
        limitations=list(limitations), status=status, verified_by=verified_by))
    return item


def _touches(name: str, target: str) -> bool:
    return name == target or name.startswith(target.rstrip("/") + "/")


def preflight(relay: Relay, target: str) -> dict:
    """What to know before changing a file or folder. Reads stored memory and the import graph; saves nothing."""
    from . import reports  # reports imports this module

    target = target.replace("\\", "/").removeprefix("./").rstrip("/")
    path = (relay.root / target).resolve()
    if not target or not path.is_relative_to(relay.root) or not path.exists():
        raise ValueError(f"not found in this project: {target}")
    words = {target, target.rsplit("/", 1)[-1]}
    mentions = lambda text: any(w in text for w in words)  # noqa: E731
    decisions = [d for d in relay.items("decision", Decision) if not d.superseded_by and (
        any(_touches(e.file, target) for e in d.evidence) or mentions(f"{d.title} {d.reason}"))]
    facts = [f for f in relay.items("fact", Fact) if not f.retired and f.source and _touches(f.source.file, target)]
    stale = [f for f in facts if f.status in DOUBT or relay._holds(f.source) != "same"]
    attempts = [a for a in relay.items("attempt", Attempt)
                if any(_touches(f, target) for f in a.files) or mentions(f"{a.approach} {a.lesson}")]
    tasks = [t for t in open_tasks(relay) if any(_touches(f, target) for f in t.files) or mentions(t.title)]
    dependents, note = [], ""
    if path.is_file():
        try:
            dependents = reports.impact(relay, target)
        except ValueError as error:
            note = str(error)
    else:
        note = "impact is computed for single files"
    stem = path.stem if path.is_file() else path.name
    tests = sorted({f for f in relay.snapshot() if "test" in f.lower() and (
        stem.lower() in f.lower() or any(f == d for d, _ in dependents))})
    return {"target": target, "decisions": decisions, "facts": facts, "stale": stale, "attempts": attempts,
            "tasks": tasks, "dependents": dependents, "impact_note": note, "tests": tests}


def search(relay: Relay, query: str) -> list[tuple[str, str, str]]:
    """(where, text, note) for facts, decisions, tasks, events and symbols containing every word."""
    words = query.lower().split()
    if not words:
        raise ValueError("give at least one word")
    rows = [(f"fact {f.id}", f"{f.statement} {f.source.file if f.source else ''}",
             f"{f.status}, {f.confidence}, checked {f.last_verified:%Y-%m-%d}") for f in relay.items("fact", Fact)]
    rows += [(f"decision {d.id}", f"{d.title} {d.reason} {' '.join(d.alternatives)}",
              "replaced" if d.superseded_by else f"{d.made_at:%Y-%m-%d}") for d in relay.items("decision", Decision)]
    rows += [(f"task {t.id}", f"{t.title} {' '.join(t.files)}", t.state) for t in relay.items("task", Task)]
    rows += [(f"event {e.id}", e.description, f"{e.timestamp:%Y-%m-%d}") for e in relay.items("event", Event)]
    rows += [(f"attempt {a.id}", f"{a.approach} {a.lesson} {' '.join(a.files)}", f"{a.outcome}, {a.timestamp:%Y-%m-%d}")
             for a in relay.items("attempt", Attempt)]
    rows += [(f"checkpoint {c.id}", c.note, f"{c.timestamp:%Y-%m-%d}") for c in relay.items("checkpoint", Checkpoint)]
    with relay._db(write=False) as db:
        rows += [(f"symbol {name}", f"{name} {path}", path) for path, names in db.execute("SELECT path, names FROM symbols")
                 for name in json.loads(names)]
    return [r for r in rows if all(w in r[1].lower() for w in words)]
