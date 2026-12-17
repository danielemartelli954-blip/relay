"""relay recover: rebuild a verifiable picture of the work after an interruption.

It does not restore a provider conversation. It starts from the newest valid checkpoint,
compares it with the files and Git as they are now, and says what is known and what is not.
"""
from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from . import services
from .engine import Relay, _git
from .models import Attempt, Checkpoint, Event, Fact, local

DOUBT = ("stale", "invalidated")


def checkpoints(relay: Relay) -> tuple[list[Checkpoint], list[str]]:
    """Valid checkpoints oldest first, and the ids of any that could not be read."""
    good, bad = [], []
    with relay._db(write=False) as db:
        rows = db.execute("SELECT id, body FROM items WHERE kind = 'checkpoint' ORDER BY rowid").fetchall()
    for item_id, body in rows:
        try:
            good.append(Checkpoint.model_validate_json(body))
        except (ValidationError, ValueError):
            bad.append(item_id)
    return good, bad


AUTOMATIC = ("pre_compact", "session_end")


def recover(relay: Relay, checkpoint_id: str | None = None, coord=None, me: str | None = None) -> dict:
    """`me` is the session asking: it is not listed among the other sessions."""
    found, damaged = checkpoints(relay)
    if checkpoint_id:
        chosen = next((c for c in found if c.id == checkpoint_id), None)
        if chosen is None:
            raise ValueError(f"no readable checkpoint {checkpoint_id}" + (" (it is damaged)" if checkpoint_id in damaged else ""))
    else:
        chosen = found[-1] if found else None
    current = relay.snapshot()
    known, uncertain = [], []
    report: dict[str, Any] = {"checkpoint": chosen.model_dump(mode="json", exclude={"files"}) if chosen else None,
              "damaged_checkpoints": damaged, "commit_then": chosen.commit if chosen else None,
              "commit_now": relay.commit(), "branch": _git(relay.root, "rev-parse", "--abbrev-ref", "HEAD")}
    # A checkpoint Relay saved by itself (before compaction, at session end) says nothing about the work: in a real
    # session the agent's own note ("next: read cli_coord.py") was hidden behind it. Show the last one a session wrote.
    written = [c for c in found if c.trigger not in AUTOMATIC and (chosen is None or found.index(c) < found.index(chosen))]
    report["last_written"] = (written[-1].model_dump(mode="json", exclude={"files"})
                              if chosen and chosen.trigger in AUTOMATIC and written else None)
    status = _git(relay.root, "status", "--porcelain")
    report["uncommitted"] = [line[3:] for line in (status or "").splitlines() if line[3:] and not line[3:].startswith(".relay")]
    if chosen and chosen.files:
        report["added"] = sorted(set(current) - set(chosen.files))
        report["deleted"] = sorted(set(chosen.files) - set(current))
        report["changed"] = sorted(f for f in set(current) & set(chosen.files) if current[f] != chosen.files[f])
        known.append(f"{len(report['changed'])} file(s) changed, {len(report['added'])} added and "
                     f"{len(report['deleted'])} deleted since checkpoint {chosen.id}")
    else:
        report["added"] = report["deleted"] = report["changed"] = []
        if chosen:
            uncertain.append(f"checkpoint {chosen.id} predates file hashes (Relay < 0.4): changes since it are not known")
    if chosen and report["commit_then"] and report["commit_now"] and report["commit_then"] != report["commit_now"]:
        known.append(f"Git moved from {report['commit_then'][:8]} to {report['commit_now'][:8]}")
    events = relay.items("event", Event)
    report["events_since"] = [f"{local(e.timestamp):%Y-%m-%d %H:%M} {e.description}" for e in events[chosen.events if chosen else 0:]][-30:]
    tasks = services.open_tasks(relay)
    report["open_tasks"] = [f"{t.id} [{t.priority}] {t.title}" + (f" (blocked: {t.blocker})" if t.state == "blocked" else "")
                            for t in tasks]
    facts = [f for f in relay.items("fact", Fact) if not f.retired]
    report["doubtful_facts"] = [f"{f.id} {f.status}: {f.statement}" for f in facts if f.status in DOUBT]
    report["failures"] = [f"{a.id} {a.approach}" + (f": {a.lesson}" if a.lesson else "")
                          for a in relay.items("attempt", Attempt) if a.outcome == "failed"][-5:]
    if report["doubtful_facts"]:
        uncertain.append(f"{len(report['doubtful_facts'])} fact(s) no longer match their source: check before relying on them")
    if report["uncommitted"]:
        uncertain.append(f"{len(report['uncommitted'])} uncommitted change(s) in Git: unknown whether they were finished")
    if damaged:
        uncertain.append(f"checkpoint(s) {', '.join(damaged)} could not be read and were skipped")
    if not chosen:
        uncertain.append("no checkpoint yet: this brief is built from project memory only")
    report["sessions"], report["conflicts"] = [], []
    if coord is not None:
        report["sessions"] = [f"{s.provider} {s.session_id} [{coord.observed(s)}] {s.current_task or 'no task declared'}"
                              for s in coord.sessions() if s.session_id != me]
        report["conflicts"] = [f"{c.severity}: {c.explanation}" for c in coord.conflicts()]
    report["known"], report["uncertain"] = known, uncertain
    return report


def brief(report: dict) -> str:
    c = report["checkpoint"]
    lines = ["Recovery brief: rebuilt from Relay's records and the files as they are now.",
             "It is not the previous conversation; check anything marked uncertain.", ""]
    if c:
        lines += [f"Checkpoint {c['id']} ({local(c['timestamp']):%Y-%m-%d %H:%M}, {c['trigger']}): {c['note']}"]
        for label, key in (("Objective", "objective"), ("Next", "next_task")):
            if c.get(key):
                lines.append(f"{label}: {c[key]}")
        for label, key in (("Done", "done"), ("In progress", "in_progress"), ("Next actions", "next_actions"),
                           ("Tests reported", "tests")):
            lines += [f"{label}: {x}" for x in c.get(key) or []]
    w = report.get("last_written")
    if w:
        lines.append(f"Last checkpoint written by a session: {w['id']} ({local(w['timestamp']):%Y-%m-%d %H:%M}): {w['note']}")
        for label, key in (("Objective", "objective"), ("Next", "next_task")):
            if w.get(key):
                lines.append(f"{label}: {w[key]}")
        for label, key in (("Done", "done"), ("In progress", "in_progress"), ("Next actions", "next_actions")):
            lines += [f"{label}: {x}" for x in w.get(key) or []]
    for label, key in (("Known", "known"), ("Uncertain", "uncertain"), ("Changed since", "changed"),
                       ("Added since", "added"), ("Deleted since", "deleted"), ("Uncommitted", "uncommitted"),
                       ("Open task", "open_tasks"), ("Check again", "doubtful_facts"), ("Failed before", "failures"),
                       ("Other session", "sessions"), ("Conflict", "conflicts")):
        items = report.get(key) or []
        lines += [f"{label}: {x}" for x in items[:15]]
        if len(items) > 15:
            lines.append(f"{label}: ... {len(items) - 15} more")
    if report["events_since"]:
        lines.append(f"Recorded since: {len(report['events_since'])} event(s); latest: {report['events_since'][-1]}")
    return "\n".join(lines)
