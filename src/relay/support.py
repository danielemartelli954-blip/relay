"""`relay support`: a diagnostic report for a bug report, shown in full before anything is saved.

What it holds: versions, system, how Relay was installed, which agents it can see, the state's health and size,
settings, and the result of every check. What it never holds: source code, fact or task text, conversations,
environment variables or their values, credentials. Paths are replaced by <project>, <home> and <user> unless
the person asks to keep them.
"""
from __future__ import annotations

import getpass
import importlib.metadata
import json
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

from . import __version__
from .engine import Relay
from .models import SECRETS

PACKAGES = ("pydantic", "typer", "rich", "tree-sitter", "watchdog", "psutil")


def _run(command: list[str]) -> str:
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=15)
        return (done.stdout or done.stderr).strip().splitlines()[0] if (done.stdout or done.stderr).strip() else "no output"
    except (OSError, subprocess.SubprocessError, IndexError):
        return "not found"


def _installed_by() -> str:
    exe = Path(sys.executable).as_posix().lower()
    for marker, name in (("pipx", "pipx"), ("/uv/", "uv tool"), ("relay/venv", "install.py (private environment)")):
        if marker in exe:
            return name
    return "pip, in " + ("a virtual environment" if sys.prefix != sys.base_prefix else "the system Python")


def collect(relay: Relay) -> dict:
    from . import health
    report: dict = {
        "relay": __version__, "python": platform.python_version(), "implementation": platform.python_implementation(),
        "system": f"{platform.system()} {platform.release()} {platform.machine()}", "installed by": _installed_by(),
        "relay on PATH": _run([shutil.which("relay"), "--version"]) if shutil.which("relay") else "not found",
        "git": _run(["git", "--version"]), "sqlite": sqlite3.sqlite_version,
        "packages": {p: _version(p) for p in PACKAGES},
        "agents": {"Claude Code": _run(["claude", "--version"]) if shutil.which("claude") else "not found",
                   "Codex": _run(["codex", "--version"]) if shutil.which("codex") else "not found"},
    }
    state = relay.dir / "state.db"
    if not state.exists():
        report["project"] = "not initialized"
        return report
    project: dict = {"files on disk": {p.name: p.stat().st_size for p in sorted(relay.dir.glob("*.db"))}}
    try:
        with relay._db(write=False) as db:
            project["format version"] = db.execute("PRAGMA user_version").fetchone()[0]
            project["items"] = dict(db.execute("SELECT kind, COUNT(*) FROM items GROUP BY kind").fetchall())
            project["watched files"] = db.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    except ValueError as error:
        project["state"] = str(error)
    for name in ("config.json", "autopilot.json"):
        f = relay.dir / name
        if f.exists():
            try:
                project[name] = json.loads(f.read_text(encoding="utf-8"))
            except ValueError:
                project[name] = "unreadable"
    try:
        from .coord import Coord
        coord = Coord(relay.root)
        if coord.exists():
            project["coordination"] = coord.settings()
    except (ValueError, OSError) as error:
        project["coordination"] = str(error)
    project["checks"] = [("ok  " if ok else "FIX ") + text for ok, text, _ in health.deep_checks(relay)]
    report["project"] = project
    return report


def _version(package: str) -> str:
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return "not installed"


def sanitize(text: str, relay: Relay, keep_paths: bool = False) -> str:
    if not keep_paths:
        for path, name in ((relay.root, "<project>"), (Path.home(), "<home>")):
            for form in {str(path), path.as_posix(), str(path).replace("\\", "\\\\")}:
                text = text.replace(form, name)
        try:
            user = getpass.getuser()
        except (OSError, KeyError):
            user = ""
        if len(user) > 2:
            text = re.sub(re.escape(user), "<user>", text, flags=re.I)
    for pattern, repl in SECRETS:
        text = re.sub(pattern, repl, text)
    return text


def render(report: dict) -> str:
    lines = ["## Relay diagnostic report", "",
             "Made by `relay support`. No source code, project notes, conversations, environment variables or credentials.", ""]

    def walk(data, indent=""):
        for key, value in data.items():
            if isinstance(value, dict):
                lines.append(f"{indent}- {key}:")
                walk(value, indent + "  ")
            elif isinstance(value, list):
                lines.append(f"{indent}- {key}:")
                lines.extend(f"{indent}  - {v}" for v in value)
            else:
                lines.append(f"{indent}- {key}: {value}")
    walk(report)
    return "\n".join(lines) + "\n"


def report_text(root: Path, keep_paths: bool = False) -> str:
    relay = Relay(root)
    return sanitize(render(collect(relay)), relay, keep_paths)
