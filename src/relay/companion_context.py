"""Companion context engine, initiative engine and deterministic request router.

No AI, no network, no screenshots. The only inputs are: the Relay snapshot, the clock, the person's own
intent list and, if the person turned it on, the title of the active window. Idle cost is whatever one
`relay companion initiative check` costs; between checks nothing runs.
"""
from __future__ import annotations

import re
import sys
import time
import uuid
from collections.abc import Callable
from pathlib import Path

from . import companion_core as core

# ---- context --------------------------------------------------------------------------------------------

def active_window_title() -> str | None:
    """Title of the foreground window (Windows only, no screenshot, no content). None elsewhere or on failure."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        handle = user32.GetForegroundWindow()
        size = user32.GetWindowTextLengthW(handle)
        if not handle or size <= 0:
            return None
        buffer = ctypes.create_unicode_buffer(size + 1)
        user32.GetWindowTextW(handle, buffer, size + 1)
        return buffer.value[:200]
    except (OSError, AttributeError):
        return None


def build(root: Path, since: int = -1) -> dict:
    from .companion import snapshot
    snap = snapshot(Path(root), since)
    out = {"snapshot": snap, "intents": [i["text"] for i in core.intents(root)], "time": time.time()}
    if core.config()["window_title"]:  # opt-in, off by default
        out["window_title"] = active_window_title()
    return out


# ---- initiative -----------------------------------------------------------------------------------------

BASE_COOLDOWN = 30 * 60
MAX_COOLDOWN = 8 * 3600
DISABLE_AFTER = 3


def _quiet(minutes: int, start: str, end: str) -> bool:
    if not start or not end:  # an empty window means "no quiet hours"
        return False

    def m(text: str) -> int:
        h, mm = text.split(":")
        return int(h) * 60 + int(mm)
    a, b = m(start), m(end)
    if a == b:
        return False
    return a <= minutes < b if a < b else minutes >= a or minutes < b


def _candidates(prev: dict | None, snap: dict) -> list[dict]:
    """Rules over snapshot changes. Each suggestion carries the evidence that triggered it."""
    found: list[dict] = []
    if prev is None:
        return found  # the first look at a project never fires: opening the app must not nag about the past
    if snap["conflicts"] > prev["conflicts"]:
        found.append({"kind": "conflict", "text": "Due sessioni toccano risorse simili: vuoi vedere i conflitti?",
                      "evidence": {"conflicts": snap["conflicts"], "before": prev["conflicts"]}})
    if snap["sessions"]["waiting"] > prev["waiting"]:
        found.append({"kind": "waiting", "text": "Una sessione aspetta la tua approvazione.",
                      "evidence": {"waiting": snap["sessions"]["waiting"]}})
    if snap["stale_facts"] > prev["stale_facts"]:
        found.append({"kind": "stale_facts", "text": "Un fatto salvato potrebbe essere obsoleto: da riconfermare?",
                      "evidence": {"stale_facts": snap["stale_facts"], "before": prev["stale_facts"]}})
    if any(e.get("failed") for e in snap["events"]):
        found.append({"kind": "verification_failed", "text": "Una verifica non è passata.",
                      "evidence": {"events": [e["seq"] for e in snap["events"] if e.get("failed")][:5]}})
    fresh = [t for t in snap["tasks"]["high"] if t not in prev["high"]]
    if fresh:
        found.append({"kind": "high_task", "text": "Nuovo task importante: " + fresh[0], "evidence": {"task": fresh[0]}})
    return found


def _compact(snap: dict) -> dict:
    return {"conflicts": snap["conflicts"], "waiting": snap["sessions"]["waiting"], "stale_facts": snap["stale_facts"],
            "high": snap["tasks"]["high"]}


def decide(state: dict, snap: dict, now: float, minutes_of_day: int, cfg: dict | None = None) -> tuple[list[dict], dict]:
    """Pure: which suggestions to show now, and the next state. Deterministic for the same inputs."""
    cfg = cfg or core.config()
    state = {"last": None, "sent": [], "muted_until": 0, "kinds": {}, "suppressed": 0, **state}
    state["kinds"] = {k: dict(v) for k, v in state["kinds"].items()}
    candidates = _candidates(state["last"], snap)
    state["last"] = _compact(snap)
    shown: list[dict] = []
    state["sent"] = [t for t in state["sent"] if now - t < 3600]
    blocked = now < state["muted_until"] or _quiet(minutes_of_day, cfg["quiet_from"], cfg["quiet_to"])
    for c in candidates:
        kind = state["kinds"].setdefault(c["kind"], {"dismissals": 0, "until": 0, "disabled": False})
        if blocked or kind["disabled"] or now < kind["until"] or len(state["sent"]) >= cfg["max_per_hour"]:
            state["suppressed"] += 1
            continue
        kind["until"] = now + BASE_COOLDOWN * (2 ** kind["dismissals"])
        state["sent"].append(now)
        shown.append({"id": uuid.uuid4().hex[:8], **c})
    return shown, state


def dismiss(state: dict, kind: str, now: float) -> dict:
    """The person said no: wait twice as long next time; after three in a row stop suggesting this kind."""
    state = {**state, "kinds": {k: dict(v) for k, v in state.get("kinds", {}).items()}}
    entry = state["kinds"].setdefault(kind, {"dismissals": 0, "until": 0, "disabled": False})
    entry["dismissals"] += 1
    entry["until"] = now + min(MAX_COOLDOWN, BASE_COOLDOWN * (2 ** entry["dismissals"]))
    entry["disabled"] = entry["dismissals"] >= DISABLE_AFTER
    return state


def accept(state: dict, kind: str) -> dict:
    state = {**state, "kinds": {k: dict(v) for k, v in state.get("kinds", {}).items()}}
    if kind in state["kinds"]:
        state["kinds"][kind].update(dismissals=0, disabled=False)
    return state


def check(root: Path, now: float | None = None) -> list[dict]:
    """One initiative pass for a project: reads the snapshot, stores the result for the mascot, returns it."""
    now = time.time() if now is None else now
    state = core._read("initiative.json", {})
    snap = build(root, since=state.get("seq", -1))["snapshot"]
    local = time.localtime(now)
    shown, state = decide(state, snap, now, local.tm_hour * 60 + local.tm_min)
    state["seq"] = snap["seq"]
    core._write("initiative.json", state)
    old = core._read("suggestions.json", [])
    core._write("suggestions.json", (old + shown)[-10:])
    for item in shown:
        core.audit("suggestion", {"kind": item["kind"], "evidence": item["evidence"]}, action_id=item["id"])
    return shown


def answer(root: Path, suggestion_id: str, accepted: bool, now: float | None = None) -> bool:
    rows = core._read("suggestions.json", [])
    item = next((r for r in rows if r["id"] == suggestion_id), None)
    if item is None:
        return False
    now = time.time() if now is None else now
    state = core._read("initiative.json", {})
    state = accept(state, item["kind"]) if accepted else dismiss(state, item["kind"], now)
    core._write("initiative.json", state)
    core._write("suggestions.json", [r for r in rows if r["id"] != suggestion_id])
    core.audit("suggestion_accepted" if accepted else "suggestion_dismissed", {"kind": item["kind"]}, actor="user", action_id=suggestion_id)
    return True


def mute(minutes: int, now: float | None = None) -> None:
    now = time.time() if now is None else now
    state = core._read("initiative.json", {})
    state["muted_until"] = now + max(0, minutes) * 60
    core._write("initiative.json", state)
    core.audit("mute", {"minutes": minutes}, actor="user")


# ---- deterministic router (rules first; an AI is never needed for these) -------------------------------------

_RULES: list[tuple[str, Callable[[re.Match], list[tuple[str, dict]]]]] = [
    (r"^(status|stato|come va)\b", lambda m: [("relay.status", {})]),
    (r"^(next task|prossimo task|cosa devo fare|task corrente)\b", lambda m: [("relay.next_task", {})]),
    (r"^git\b", lambda m: [("git.status", {})]),
    (r"^(copia|copy)\s+(?P<t>.+)$", lambda m: [("clipboard.copy", {"text": m["t"]})]),
    (r"^(apri cartella|open folder)\s+(?P<p>.+)$", lambda m: [("folder.open", {"path": m["p"]})]),
    (r"^(apri file|open file)\s+(?P<p>.+)$", lambda m: [("file.open", {"path": m["p"]})]),
    (r"^(nota|note)\s+(?P<n>[\w.-]{1,40}):\s*(?P<t>.+)$", lambda m: [("note.create", {"name": m["n"], "text": m["t"]})]),
    (r"^(bozza|draft)\s+(?P<t>.+)$", lambda m: [("draft.write", {"text": m["t"]})]),
    (r"^checkpoint\s+(?P<n>.+)$", lambda m: [("relay.checkpoint", {"note": m["n"]})]),
]


# Context requests (Instant Access). Short phrases only: a long text is a question for an AI, not a command.
_CONTEXT_RULES = [
    (r"^(dove (ero|eravamo) rimast[oi]|where did (i|we) (stop|leave)|continuiamo( da ieri)?|riprendi|resume|continue)\b", "relay.resume"),
    (r"^(qual è il )?(prossimo passo|next step|cosa faccio ora|what next)\b", "relay.next_task"),
    (r"^(cosa (è|e'|era) cambiato|what changed|novità|cosa c'è di nuovo)\b", "relay.digest"),
    (r"^(cosa avevamo deciso|decisioni|decisions|storico|history)\b", "relay.history"),
    (r"^(quali problemi|problemi aperti|open (problems|issues)|cosa è bloccato|blocked)\b", "relay.status"),
    (r"^(brief|riassunto del progetto)\b", "relay.brief"),
    (r"^(prepara (questo lavoro )?per (codex|claude|un altro agente)|prepare (this )?for (codex|claude|another agent)|handoff)\b", "relay.handoff_view"),
]


def route(text: str) -> list[tuple[str, dict]] | None:
    """A plan for a typed request, or None when no rule matches (then the person is told no AI is configured)."""
    text = " ".join(text.split())
    if len(text) <= 80:
        for pattern, adapter in _CONTEXT_RULES:
            if re.match(pattern, text, re.I):
                return [(adapter, {})]
    for pattern, build_plan in _RULES:
        match = re.match(pattern, text, re.I)
        if match:
            return build_plan(match)
    return None
