"""Companion actions: adapters, the action lifecycle and declarative extensions.

Lifecycle of every action: REQUEST -> PLAN -> PERMISSION CHECK -> EXECUTE -> VERIFY -> REPORT.
Each transition is written to the audit log. The stop flag is checked before every step. Nothing here
calls an AI, opens a network connection or raises the permission ceiling.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import companion_core as core

SAFE_OPEN = {".md", ".txt", ".json", ".csv", ".log", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".svg"}
MAX_TEXT = 4000
SHELLS = {"cmd", "cmd.exe", "powershell", "powershell.exe", "pwsh", "pwsh.exe", "bash", "sh", "zsh", "wscript", "cscript", "mshta"}


class Refused(Exception):
    """The action may not run; the message says why, in words the person can act on."""


@dataclass
class Adapter:
    id: str
    level: int
    description: str
    params: dict  # name -> {"max": int, "pattern": str | None}
    run: Callable[[Path, dict], dict]
    verify: Callable[[Path, dict, dict], bool]
    reversible: bool = True
    category: str = ""


def _clip(text: str, limit: int = MAX_TEXT) -> str:
    return text if len(text) <= limit else text[:limit]


def _inside(root: Path, value: str) -> Path:
    base = root.resolve()
    target = Path(value)
    target = (target if target.is_absolute() else base / target).resolve()
    if target != base and not target.is_relative_to(base):
        raise Refused("that path is outside the project")
    return target


def _need_windows() -> None:
    if sys.platform != "win32":
        raise Refused("this action is only available on Windows")


# ---- built-in adapters -------------------------------------------------------------------------------

def _status(root: Path, p: dict) -> dict:
    from .companion import snapshot
    s = snapshot(root)
    return {"project": s["project"], "sessions": s["sessions"], "conflicts": s["conflicts"], "stale_facts": s["stale_facts"],
            "open_tasks": s["tasks"]["open"], "current_task": s["tasks"]["current"]}


def _next_task(root: Path, p: dict) -> dict:
    from .companion import snapshot
    t = snapshot(root)["tasks"]
    return {"current": t["current"], "high": t["high"], "open": t["open"]}


def _git_status(root: Path, p: dict) -> dict:
    done = subprocess.run(["git", "status", "--short", "-b"], cwd=root, capture_output=True, text=True, timeout=10)
    if done.returncode != 0:
        raise Refused("git status failed here (is this a git repository?)")
    return {"output": _clip(done.stdout, 2000)}


def _draft_write(root: Path, p: dict) -> dict:
    drafts = core.home() / "drafts"
    drafts.mkdir(exist_ok=True)
    target = drafts / (uuid.uuid4().hex[:8] + ".md")
    target.write_text(p["text"], encoding="utf-8")
    return {"path": str(target)}


def _draft_verify(root: Path, p: dict, r: dict) -> bool:
    return Path(r["path"]).read_text(encoding="utf-8") == p["text"]


def _clipboard_copy(root: Path, p: dict) -> dict:
    _need_windows()
    subprocess.run(["clip"], input=("﻿" + p["text"]).encode("utf-16-le"), check=True, timeout=10)
    return {"chars": len(p["text"])}


def _clipboard_verify(root: Path, p: dict, r: dict) -> bool:
    got = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", "Get-Clipboard -Raw"],
                         capture_output=True, text=True, timeout=20)
    return got.stdout.strip() == p["text"].strip()


def _folder_open(root: Path, p: dict) -> dict:
    _need_windows()
    target = _inside(root, p["path"])
    if not target.is_dir():
        raise Refused("that is not a folder")
    os.startfile(str(target))  # type: ignore[attr-defined]
    return {"path": str(target)}


def _file_open(root: Path, p: dict) -> dict:
    _need_windows()
    target = _inside(root, p["path"])
    if not target.is_file():
        raise Refused("that file does not exist")
    if target.suffix.lower() not in SAFE_OPEN:
        raise Refused(f"{target.suffix or 'this kind of file'} is not on the safe-to-open list (programs and scripts are never opened)")
    os.startfile(str(target))  # type: ignore[attr-defined]
    return {"path": str(target)}


def _exists_verify(root: Path, p: dict, r: dict) -> bool:
    return Path(r["path"]).exists()


def _note_create(root: Path, p: dict) -> dict:
    folder = _inside(root, ".relay/companion-notes")
    folder.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", p["name"]).strip("-.")[:60] or "note"
    target = _inside(root, f".relay/companion-notes/{name}.md")
    with target.open("x", encoding="utf-8") as handle:  # "x": never overwrites an existing file
        handle.write(p["text"])
    return {"path": str(target)}


def _note_verify(root: Path, p: dict, r: dict) -> bool:
    return Path(r["path"]).read_text(encoding="utf-8") == p["text"]


def _checkpoint(root: Path, p: dict) -> dict:
    done = subprocess.run([sys.executable, "-m", "relay.cli", "checkpoint", p["note"]], cwd=root, capture_output=True,
                          text=True, timeout=60)
    if done.returncode != 0:
        raise Refused("relay checkpoint failed: " + _clip(done.stderr or done.stdout, 200))
    return {"output": _clip(done.stdout, 300)}


def _provider_send(root: Path, p: dict) -> dict:
    from . import companion_exchange as exchange  # lazy
    try:
        result = exchange.send(root, p["package"], p["provider"])
    except (FileNotFoundError, ValueError) as why:
        raise Refused(str(why))
    except RuntimeError as why:
        raise Refused("stopped by you; the provider process was ended" if str(why) == "stopped" else "the provider did not answer within 15 minutes")
    return {"result": result["id"], "returncode": result["returncode"], "changed_files": len(result["observed"]["changed_files"])}


def _provider_verify(root: Path, p: dict, r: dict) -> bool:
    from . import companion_exchange as exchange
    return exchange.load_result(root, r["result"])["work"] == p["package"]


def builtin() -> dict[str, Adapter]:
    text = {"text": {"max": MAX_TEXT, "pattern": None}}
    items = [
        Adapter("relay.status", 0, "Summary of sessions, conflicts and tasks", {}, _status, lambda *a: True),
        Adapter("relay.next_task", 0, "The current and high priority tasks", {}, _next_task, lambda *a: True),
        Adapter("git.status", 0, "git status of the project", {}, _git_status, lambda *a: True),
        Adapter("draft.write", 2, "Prepare a draft text in the companion folder; nothing leaves it", text, _draft_write, _draft_verify),
        Adapter("clipboard.copy", 3, "Copy text to the clipboard", text, _clipboard_copy, _clipboard_verify),
        Adapter("folder.open", 3, "Open a folder of the project in Explorer", {"path": {"max": 300, "pattern": None}}, _folder_open, _exists_verify),
        Adapter("file.open", 3, "Open a project file of a safe type with its default app", {"path": {"max": 300, "pattern": None}}, _file_open, _exists_verify),
        Adapter("note.create", 3, "Create a new note file in .relay/companion-notes (never overwrites)",
                {"name": {"max": 60, "pattern": None}, **text}, _note_create, _note_verify),
        Adapter("relay.checkpoint", 4, "Save a Relay checkpoint (changes the project memory, needs your approval)",
                {"note": {"max": 300, "pattern": None}}, _checkpoint, lambda *a: True, reversible=False),
        Adapter("provider.send", 4, "Send a prepared work package to an AI provider you declared (it may change files; needs your approval)",
                {"package": {"max": 8, "pattern": "[0-9a-f]{8}"}, "provider": {"max": 31, "pattern": "[a-z][a-z0-9_-]{1,30}"}},
                _provider_send, _provider_verify, reversible=False, category="agent"),
    ]
    from . import instant_access  # lazy: instant_access imports this module's Refused only inside functions
    items += instant_access.adapters(Adapter)
    return {a.id: a for a in items}


# ---- declarative extensions (Stage 8) ----------------------------------------------------------------------

_MANIFEST_KEYS = {"name", "version", "adapters"}
_ADAPTER_KEYS = {"id", "level", "description", "argv", "params"}


def validate_manifest(data: dict) -> list[str]:
    """Reasons a manifest is refused; an empty list means it is acceptable."""
    why: list[str] = []
    if not isinstance(data, dict):
        return ["the manifest is not an object"]
    for extra in sorted(set(data) - _MANIFEST_KEYS):
        why.append(f"unknown key '{extra}' (a manifest cannot carry settings or permissions)")
    name = data.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{1,30}", name or ""):
        why.append("name must be 2-31 lowercase letters, digits, - or _")
        return why
    if not isinstance(data.get("adapters"), list) or not data["adapters"]:
        why.append("adapters must be a non-empty list")
        return why
    for index, a in enumerate(data["adapters"]):
        tag = f"adapter {index}"
        if not isinstance(a, dict):
            why.append(f"{tag} is not an object")
            continue
        for extra in sorted(set(a) - _ADAPTER_KEYS):
            why.append(f"{tag}: unknown key '{extra}'")
        if not isinstance(a.get("id"), str) or not a["id"].startswith(name + "."):
            why.append(f"{tag}: id must start with '{name}.'")
        if a.get("level") not in (0, 1, 2, 3, 4) or isinstance(a.get("level"), bool):
            why.append(f"{tag}: level must be 0-4")
        category = core.category_excluded(f"{a.get('id', '')} {a.get('description', '')}")
        if category:
            why.append(f"{tag}: '{category}' actions can never be added")
        argv = a.get("argv")
        if not isinstance(argv, list) or not argv or not all(isinstance(x, str) for x in argv):
            why.append(f"{tag}: argv must be a list of strings")
        elif Path(argv[0]).name.lower() in SHELLS:
            why.append(f"{tag}: shells and script hosts cannot be the program")
        params = a.get("params", {})
        if not isinstance(params, dict):
            why.append(f"{tag}: params must be an object")
            continue
        used = set(re.findall(r"\{(\w+)\}", " ".join(argv if isinstance(argv, list) else [])))
        if used != set(params):
            why.append(f"{tag}: argv placeholders {sorted(used)} must match params {sorted(params)}")
        for pname, spec in params.items():
            ok = isinstance(spec, dict) and set(spec) == {"max", "pattern"} and isinstance(spec["max"], int) \
                and 0 < spec["max"] <= 200 and isinstance(spec["pattern"], str)
            if not ok:
                why.append(f"{tag}: param '{pname}' needs exactly a max (1-200) and a regex pattern")
            else:
                try:
                    re.compile(spec["pattern"])
                except re.error:
                    why.append(f"{tag}: param '{pname}' has an invalid pattern")
    return why


def _extension_adapter(a: dict) -> Adapter:
    def run(root: Path, p: dict) -> dict:
        argv = [part.format(**p) if "{" in part else part for part in a["argv"]]
        done = subprocess.run(argv, cwd=root, capture_output=True, text=True, timeout=30, shell=False)
        return {"returncode": done.returncode, "output": _clip(done.stdout, 1000)}
    return Adapter(a["id"], a["level"], a.get("description", ""), a.get("params", {}), run,
                   lambda root, p, r: r["returncode"] == 0, reversible=False, category="extension")


def extensions_dir() -> Path:
    path = core.home() / "extensions"
    path.mkdir(exist_ok=True)
    return path


def install_extension(path: Path) -> str:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    why = validate_manifest(data)
    if why:
        raise ValueError("; ".join(why))
    (extensions_dir() / f"{data['name']}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    core.audit("extension_installed", {"name": data["name"], "adapters": [a["id"] for a in data["adapters"]]}, actor="user")
    return data["name"]


def registry() -> dict[str, Adapter]:
    found = builtin()
    for file in sorted(extensions_dir().glob("*.json")):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if validate_manifest(data):
            continue  # a manifest edited by hand into something unacceptable is ignored, not trusted
        for a in data["adapters"]:
            found.setdefault(a["id"], _extension_adapter(a))
    return found


# ---- lifecycle ------------------------------------------------------------------------------------------

@dataclass
class Result:
    id: str
    status: str  # done | awaiting_approval | refused | stopped | failed
    steps: list = field(default_factory=list)
    reason: str = ""

    def as_dict(self) -> dict:
        return {"id": self.id, "status": self.status, "steps": self.steps, "reason": self.reason}


def _check_params(adapter: Adapter, params: dict) -> dict:
    if set(params) != set(adapter.params):
        raise Refused(f"{adapter.id} takes exactly: {', '.join(adapter.params) or 'no parameters'}")
    clean = {}
    for name, spec in adapter.params.items():
        value = params[name]
        if not isinstance(value, str) or not value or len(value) > spec["max"]:
            raise Refused(f"'{name}' must be a text of 1 to {spec['max']} characters")
        if spec.get("pattern") and not re.fullmatch(spec["pattern"], value):
            raise Refused(f"'{name}' has characters this action does not accept")
        clean[name] = value
    return clean


def _pending() -> list:
    return core._read("pending.json", [])


def _save_pending(rows: list) -> None:
    core._write("pending.json", rows)


def _execute(root: Path, ident: str, plan: list[tuple[Adapter, dict]]) -> Result:
    result = Result(ident, "done")
    core.current_action = ident
    core._write("acting.json", True)
    try:
        for adapter, params in plan:
            if core.stop_requested():  # checked before every step, so a long plan halts between steps
                core.audit("stopped", {"before": adapter.id}, action_id=ident)
                result.status, result.reason = "stopped", "stopped by you before " + adapter.id
                return result
            core.audit("execute", {"adapter": adapter.id, "level": adapter.level}, action_id=ident)
            try:
                out = adapter.run(root, params)
                ok = bool(adapter.verify(root, params, out))
            except Refused as why:
                result.status, result.reason = "refused", str(why)
                core.audit("refused", {"adapter": adapter.id, "why": str(why)}, action_id=ident)
                return result
            except (OSError, subprocess.SubprocessError, ValueError, KeyError) as why:
                result.status, result.reason = "failed", f"{adapter.id}: {why}"
                core.audit("failed", {"adapter": adapter.id, "error": type(why).__name__}, action_id=ident)
                return result
            core.audit("verify", {"adapter": adapter.id, "ok": ok}, action_id=ident)
            result.steps.append({"adapter": adapter.id, "verified": ok, "result": out})
            if not ok:
                result.status, result.reason = "failed", f"{adapter.id} ran but its result could not be verified"
                return result
        return result
    finally:
        core.current_action = None
        core._write("acting.json", False)
        core.audit("report", {"status": result.status, "steps": len(result.steps)}, action_id=ident)


def submit(root: Path, request: str, steps: list[tuple[str, dict]], tainted: bool = False, approved: bool = False,
           ident: str | None = None) -> Result:
    """Run a plan through the whole lifecycle. `tainted` means it used untrusted text."""
    ident = ident or uuid.uuid4().hex[:8]
    root = Path(root).resolve()
    core.audit("request", {"request": _clip(request, 200), "tainted": tainted}, action_id=ident)
    reg = registry()
    try:
        plan = []
        for adapter_id, params in steps:
            adapter = reg.get(adapter_id)
            if adapter is None:
                raise Refused(f"unknown action: {adapter_id}")
            plan.append((adapter, _check_params(adapter, params)))
        if not plan:
            raise Refused("the plan has no steps")
        level = max(a.level for a, _ in plan)
        core.audit("plan", {"steps": [a.id for a, _ in plan], "level": level}, action_id=ident)
        ceiling = core.config()["ceiling"]
        if level > ceiling:
            raise Refused(f"needs level {level} ({core.LEVELS[level]}) but your ceiling is {ceiling}; "
                          f"raise it yourself with: relay companion permissions set {level}")
        needs_approval = level >= 4 or (tainted and level >= 2)
        if needs_approval and not approved:
            rows = _pending() + [{"id": ident, "request": _clip(request, 200), "tainted": tainted,
                                  "steps": [[a.id, p] for a, p in plan], "level": level, "root": str(root)}]
            _save_pending(rows)
            core.audit("awaiting_approval", {"level": level, "tainted": tainted}, action_id=ident)
            return Result(ident, "awaiting_approval", reason="waiting for your approval: relay companion approve " + ident)
        core.audit("permission", {"granted": True, "approved": approved}, action_id=ident)
    except Refused as why:
        core.audit("refused", {"why": str(why)}, action_id=ident)
        return Result(ident, "refused", reason=str(why))
    return _execute(root, ident, plan)


def pending() -> list[dict]:
    return _pending()


def approve(ident: str) -> Result:
    rows = _pending()
    row = next((r for r in rows if r["id"] == ident), None)
    if row is None:
        return Result(ident, "refused", reason="no pending action with that id")
    _save_pending([r for r in rows if r["id"] != ident])
    core.audit("approved", actor="user", action_id=ident)
    return submit(Path(row["root"]), row["request"], [(a, p) for a, p in row["steps"]], tainted=row["tainted"],
                  approved=True, ident=ident)


def reject(ident: str) -> bool:
    rows = _pending()
    if not any(r["id"] == ident for r in rows):
        return False
    _save_pending([r for r in rows if r["id"] != ident])
    from . import instant_access
    instant_access.drop_context(ident)
    core.audit("rejected", actor="user", action_id=ident)
    return True
