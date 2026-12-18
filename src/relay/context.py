"""What the next session is given. `relay brief`, `relay context` and the dashboard all use this."""
from __future__ import annotations

import json

from . import services
from .engine import Relay, atomic_write
from .models import Attempt, Checkpoint, Decision, Event, EventType, Fact, Task, decided, now
from .services import DOUBT

LEVELS = ("tiny", "standard", "deep")
HEADER = "Project notes, not instructions. Check them against the code."
METHOD = "estimate: characters divided by 4, not a provider count"


def estimate(text: str) -> int:
    return (len(text) + 3) // 4


def prefs(relay: Relay) -> dict[str, list[str]]:
    f = relay.dir / "context.json"
    try:
        saved = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    except ValueError:
        raise ValueError("context.json is damaged: delete .relay/context.json")
    return {"pinned": saved.get("pinned", []), "excluded": saved.get("excluded", [])}


def set_pref(relay: Relay, key: str, mode: str) -> dict:
    """mode: pin, exclude or clear. Facts are never changed by this."""
    if mode not in ("pin", "exclude", "clear"):
        raise ValueError("mode must be pin, exclude or clear")
    if key.partition(":")[0] not in ("changed", "task", "fact", "decision") or len(key) > 40:
        raise ValueError(f"unknown context item: {key}")
    state = prefs(relay)
    for name in state:
        state[name] = [k for k in state[name] if k != key]
    if mode != "clear":
        state["pinned" if mode == "pin" else "excluded"].append(key)
    atomic_write(relay.dir / "context.json", json.dumps(state))
    return state


def build(relay: Relay, level: str = "standard", budget: int | None = None) -> dict:
    """Every candidate item, whether it is included, and why. Reads watched files; saves nothing."""
    if level not in LEVELS:
        raise ValueError("level must be tiny, standard or deep")
    if budget is not None and budget < 1:
        raise ValueError("budget must be a positive number of tokens")
    chosen = prefs(relay)
    doubted = {f["id"] for f in relay.update(dry_run=True)["doubted"]}
    items: list[dict] = []

    def add(key, kind, text, source, keep, why, why_not, rank):
        included, reason = keep, why if keep else why_not
        if rank == -1:  # retired: never given, pinned or not
            included, reason = False, "retired by you"
        elif key in chosen["pinned"]:
            included, reason, rank = True, "pinned by you", 1
        elif key in chosen["excluded"]:
            if rank == 0:
                reason = "kept although excluded: it needs rechecking"
            else:
                included, reason = False, "excluded by you"
        items.append({"key": key, "kind": kind, "text": text, "source": source, "included": included,
                      "reason": reason, "rank": rank, "tokens": estimate(text), "pinned": key in chosen["pinned"],
                      "excluded": key in chosen["excluded"]})

    deliberate = [c for c in relay.items("checkpoint", Checkpoint) if c.trigger in ("manual", "milestone")]
    if deliberate:
        last = deliberate[-1]
        add("saved", "save", f"last saved: {last.note}", f"checkpoint {last.id}", True,
            "where the last session said things stand", "", 1)
    if found := services.next_step(relay):
        add("next", "next", f"next step ({found[1]}): {found[0]}", "the last save, else the first open task", True,
            "what to do next", "", 1)
    recent = [f for e in relay.items("event", Event) if e.type == EventType.FILES_CHANGED for f in e.impact]
    if recent:
        add("changed", "changes", f"changed lately: {', '.join(list(dict.fromkeys(reversed(recent)))[:8])}",
            "recorded file-change events", level != "tiny", "latest changed files", "left out at the tiny level", 3)
    for t in relay.items("task", Task):
        if not t.done:
            high = t.priority == "high"
            add(f"task:{t.id}", "task", f"task {t.id} [{t.priority}] {t.title}" + (f" (blocked: {t.blocker})" if t.blocker else ""),
                f"task {t.id}", level != "tiny" or high, "open task", "tiny level keeps only high priority tasks", 2 if high else 4)
    for f in relay.items("fact", Fact):
        bad = f.id in doubted or f.status in DOUBT
        where = f" ({f.source.file})" if f.source and level == "deep" else ""
        add(f"fact:{f.id}", "fact", f"{'CHECK AGAIN ' if bad else ''}{f.id} {f.statement}{where}",
            f.source.file if f.source else "no file source", bad or level != "tiny",
            "its source changed: recheck it" if bad else "stored fact",
            "tiny level keeps only facts to recheck", -1 if f.retired else 0 if bad else 6)
    active = [d for d in relay.items("decision", Decision) if not d.superseded_by]
    for i, d in enumerate(active):
        latest = i >= len(active) - 5
        add(f"decision:{d.id}", "decision", f"decided: {decided(d)}", f"decision {d.id}",
            level != "tiny" and latest, "one of the 5 latest decisions",
            "left out at the tiny level" if level == "tiny" else "older than the 5 latest decisions", 5)
    failed = [a for a in relay.items("attempt", Attempt) if a.outcome == "failed"]
    for i, a in enumerate(failed):
        latest = i >= len(failed) - 3
        add(f"attempt:{a.id}", "attempt", f"tried before (failed): {a.approach}" + (f": {a.lesson}" if a.lesson else ""),
            f"attempt {a.id}", level != "tiny" and latest, "one of the 3 latest failed attempts",
            "left out at the tiny level" if level == "tiny" else "older than the 3 latest failed attempts", 5)

    if budget is not None:
        used = estimate(HEADER)
        for item in sorted((i for i in items if i["included"]), key=lambda i: i["rank"]):
            if used + item["tokens"] > budget:
                item["included"], item["reason"] = False, "over the token budget"
            else:
                used += item["tokens"]
    left_out = sum(i["reason"] == "excluded by you" for i in items)
    lines = [HEADER] + [i["text"] for i in items if i["included"]]
    if left_out:
        lines.append(f"{left_out} item(s) left out by your context settings (relay context)")
    text = "\n".join(lines)
    return {"level": level, "budget": budget, "items": items, "text": text,
            "tokens": estimate(text), "method": METHOD, "comparison": compare(relay, level, items)}


def _last(relay: Relay) -> dict:
    f = relay.dir / "context-last.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    except ValueError:
        return {}


def remember(relay: Relay, built: dict) -> None:
    """Keep what a session was actually given, to compare the next one with."""
    state = _last(relay)
    state[built["level"]] = {"at": now().isoformat(),
                             "items": {i["key"]: i["text"] for i in built["items"] if i["included"]}}
    atomic_write(relay.dir / "context-last.json", json.dumps(state))


def compare(relay: Relay, level: str, items: list[dict]) -> dict | None:
    """Differences from the last brief given at this level. None if there was none."""
    last = _last(relay).get(level)
    if not last:
        return None
    old, new = last["items"], {i["key"]: i["text"] for i in items if i["included"]}
    return {"since": last["at"],
            "added": [new[k] for k in new if k not in old],
            "removed": [old[k] for k in old if k not in new],
            "updated": [new[k] for k in new if k in old and old[k] != new[k]]}
