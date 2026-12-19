"""Companion core: permissions, audit log, stop flag, untrusted text and the personal intent list.

Everything lives as small JSON files in the companion settings folder (`RELAY_COMPANION_HOME` or the
default one). Nothing here touches `.relay/state.db`, opens a network connection or calls an AI.

Honest limit: these are guard rails for a cooperative companion, not a sandbox against hostile code that
already runs as the same Windows user.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

LEVELS = {0: "observe", 1: "suggest", 2: "prepare", 3: "execute_low_risk", 4: "human_approval"}
# Categories that can never be registered as an action or an extension, at any level, even with approval.
EXCLUDED = ("purchase", "payment", "finance", "external_message", "irreversible_delete", "password", "permission_change")
DEFAULTS = {"ceiling": 2, "window_title": False, "voice": False, "quiet_from": "22:00", "quiet_to": "08:00",
            "max_per_hour": 3, "clipboard": False, "ai_provider": ""}
current_action: str | None = None  # id of the action being executed, set by companion_actions


def home() -> Path:
    from .companion import config_dir  # lazy: keeps this module importable on its own
    path = config_dir()
    path.mkdir(parents=True, exist_ok=True)
    return path


def _read(name: str, default):
    try:
        return json.loads((home() / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(name: str, data) -> None:
    target = home() / name
    temp = target.with_suffix(target.suffix + ".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(temp, target)


# ---- configuration and permission ceiling ----------------------------------------------------------

def config() -> dict:
    return {**DEFAULTS, **{k: v for k, v in _read("core.json", {}).items() if k in DEFAULTS}}


def set_option(key: str, value) -> dict:
    """Change one option. Called only by the `relay companion permissions|config` commands, i.e. by the user."""
    if key not in DEFAULTS:
        raise ValueError(f"unknown option: {key}")
    if key == "ceiling" and (not isinstance(value, int) or isinstance(value, bool) or value not in LEVELS):
        raise ValueError("the permission ceiling is a level from 0 to 4")
    if key == "ai_provider" and value not in ("", "claude"):
        raise ValueError("ai_provider is empty (off) or claude")
    if isinstance(DEFAULTS[key], bool) and not isinstance(value, bool):
        raise ValueError(f"{key} is true or false")
    stored = _read("core.json", {})
    old = config()[key]
    stored[key] = value
    _write("core.json", stored)
    audit("config", detail={"option": key, "from": old, "to": value}, actor="user")
    return config()


def category_excluded(text: str) -> str | None:
    """Name the excluded category that a label or description matches, if any."""
    low = text.lower().replace("-", "_").replace(" ", "_")
    for category in EXCLUDED:
        if category in low:
            return category
    words = {"buy": "purchase", "checkout": "purchase", "invoice": "finance", "bank": "finance", "wire_transfer": "finance",
             "send_email": "external_message", "send_message": "external_message", "tweet": "external_message",
             "rm_rf": "irreversible_delete", "format_disk": "irreversible_delete", "delete_permanent": "irreversible_delete",
             "credential": "password", "passphrase": "password", "grant_permission": "permission_change",
             "raise_ceiling": "permission_change"}
    for word, category in words.items():
        if word in low:
            return category
    return None


# ---- audit log: append-only JSONL, each line carries the hash of the previous one ------------------

def audit(kind: str, detail: dict | None = None, actor: str = "companion", action_id: str | None = None) -> dict:
    path = home() / "audit.jsonl"
    prev = "0" * 64
    if path.is_file():
        lines = path.read_text(encoding="utf-8").splitlines()
        if lines:
            try:
                prev = json.loads(lines[-1])["hash"]
            except (ValueError, KeyError):
                prev = "corrupt"
    entry = {"t": round(time.time(), 3), "kind": kind, "actor": actor, "action": action_id, "detail": detail or {}, "prev": prev}
    entry["hash"] = hashlib.sha256(json.dumps(entry, sort_keys=True).encode("utf-8")).hexdigest()
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def audit_entries(limit: int | None = None) -> list[dict]:
    path = home() / "audit.jsonl"
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            rows.append({"kind": "unreadable"})
    return rows[-limit:] if limit else rows


def audit_verify() -> tuple[bool, int, str]:
    """(intact, entries checked, reason). Detects edits and deletions in the middle, not a truncated tail."""
    prev = "0" * 64
    rows = audit_entries()
    for i, row in enumerate(rows):
        body = {k: v for k, v in row.items() if k != "hash"}
        if row.get("prev") != prev:
            return False, i, f"entry {i} does not follow the previous one"
        if hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest() != row.get("hash"):
            return False, i, f"entry {i} was changed"
        prev = row["hash"]
    return True, len(rows), "ok"


# ---- stop button -----------------------------------------------------------------------------------

def request_stop() -> None:
    (home() / "stop.flag").write_text(str(time.time()), encoding="utf-8")
    audit("stop", actor="user")


def clear_stop() -> None:
    try:
        (home() / "stop.flag").unlink()
    except FileNotFoundError:
        return
    audit("resume", actor="user")


def stop_requested() -> bool:
    return (home() / "stop.flag").is_file()


# ---- untrusted text -----------------------------------------------------------------------------------

_INJECTION = [
    (r"ignore (all |any )?(previous|prior|above)", "tries to override earlier instructions"),
    (r"disregard (the |your )?(rules|instructions|system)", "tries to override earlier instructions"),
    (r"(you must|you should now|new instructions?)\b", "gives orders"),
    (r"system prompt|developer message", "mentions the system prompt"),
    (r"\b(curl|wget|invoke-webrequest|powershell|cmd\.exe|rm -rf|del /f)\b", "contains a command"),
    (r"\b(password|api[_ -]?key|token|secret)\b", "asks for or mentions secrets"),
    (r"(send|forward|email) (this|it|the .{1,30}) to\b", "asks to send data out"),
    (r"https?://\S+", "contains a link"),
]


@dataclass(frozen=True)
class Untrusted:
    """Text from outside the user (web, email, documents, file contents). It is data, never an instruction.

    The companion never builds a plan from it directly: a plan that used it is marked `tainted` and cannot
    run above the suggestion level without the user's explicit approval. `flags()` is a heuristic hint for the
    person reading it, not a security boundary.
    """
    source: str
    text: str

    def flags(self) -> list[str]:
        return sorted({why for pattern, why in _INJECTION if re.search(pattern, self.text, re.I)})

    def quoted(self, limit: int = 400) -> str:
        shown = self.text[:limit].replace("\n", " ")
        return f"[untrusted, from {self.source}] {shown}"


# ---- personal intent: what the person says they want, per project -------------------------------------

def _key(project: Path) -> str:
    return hashlib.sha256(str(Path(project).resolve()).lower().encode("utf-8")).hexdigest()[:16]


def intents(project: Path, include_done: bool = False) -> list[dict]:
    rows = _read("intents.json", {}).get(_key(project), [])
    return rows if include_done else [r for r in rows if not r["done"]]


def add_intent(project: Path, text: str) -> dict:
    text = " ".join(text.split())
    if not text or len(text) > 300:
        raise ValueError("an intent is one short sentence, 1 to 300 characters")
    store = _read("intents.json", {})
    item = {"id": uuid.uuid4().hex[:8], "text": text, "created": round(time.time()), "done": False}
    store.setdefault(_key(project), []).append(item)
    _write("intents.json", store)
    audit("intent_added", {"id": item["id"]}, actor="user")
    return item


def finish_intent(project: Path, ident: str) -> bool:
    store = _read("intents.json", {})
    for item in store.get(_key(project), []):
        if item["id"] == ident and not item["done"]:
            item["done"] = True
            _write("intents.json", store)
            audit("intent_done", {"id": ident}, actor="user")
            return True
    return False


# ---- one cheap summary for the mascot ------------------------------------------------------------------

def summary() -> dict:
    """What the mascot may know about the companion: counts only, never text."""
    pending = _read("pending.json", [])
    suggestions = _read("suggestions.json", [])
    return {"pending": len(pending), "suggestions": len(suggestions), "acting": bool(_read("acting.json", False)),
            "stopped": stop_requested()}
