"""Relay Companion: the CLI side of the optional desktop mascot.

`snapshot` is the whole data interface of the desktop app: a small read-only summary built from the
existing engine, coordination and autopilot code. It stores nothing of its own.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import psutil
import typer

from . import autopilot, services
from .coord import Coord
from .engine import Relay
from .models import Fact

SCHEMA = 1
IDENTIFIER = "dev.relay.companion"
MAX_EVENTS = 200


def _failed(payload: dict) -> bool:
    return payload.get("passed") is False or payload.get("ok") is False or payload.get("status") in ("failed", "fail")


def snapshot(path: Path, since: int = -1) -> dict:
    """What the mascot may know about a project. since < 0: report the current position, replay nothing."""
    coord = Coord(path)
    out: dict[str, Any] = {"schema": SCHEMA, "project": coord.root.name, "initialized": False, "seq": 0, "events": [],
           "sessions": {"active": 0, "waiting": 0, "idle": 0, "paused": 0, "stale": 0}, "conflicts": 0,
           "stale_facts": 0, "autopilot": False, "tasks": {"open": 0, "current": None, "high": []}}
    if coord.exists():
        with coord._db(write=False) as db:
            last = db.execute("SELECT COALESCE(MAX(seq), 0) FROM events").fetchone()[0]
        out["seq"] = last
        if 0 <= since < last:
            found = coord.events(max(since, last - MAX_EVENTS), limit=MAX_EVENTS)
            # Only the type, the position and one boolean leave Relay: never payloads, paths or notes.
            out["events"] = [{"seq": e.seq, "type": e.type, "failed": _failed(e.payload)} for e in found]
            out["seq"] = found[-1].seq if found else last
        bucket = {"starting": "active", "active": "active", "waiting_for_approval": "waiting", "idle": "idle",
                  "paused": "paused", "stale": "stale"}
        for session in coord.sessions():
            key = bucket.get(coord.observed(session))
            if key:
                out["sessions"][key] += 1
        out["conflicts"] = sum(1 for c in coord.conflicts() if c.severity != "low")
    relay = Relay(coord.root)
    if relay.initialized():
        out["initialized"] = True
        out["stale_facts"] = sum(1 for f in relay.items("fact", Fact) if f.status == "stale")
        tasks = services.open_tasks(relay)
        current = services.next_task(relay)
        out["tasks"] = {"open": len(tasks), "current": current.title[:120] if current else None,
                        "high": [t.title[:120] for t in tasks if t.priority == "high"][:5]}
        out["autopilot"] = bool(autopilot.status(relay)["running"])
    try:  # counts only, from small files in the settings folder; absent when the core was never used
        from . import companion_core
        if (companion_core.home() / "core.json").is_file() or (companion_core.home() / "pending.json").is_file() \
                or (companion_core.home() / "suggestions.json").is_file():
            out["companion"] = companion_core.summary()
    except Exception:  # never let the optional core break the mascot's snapshot
        pass
    return out


def config_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return Path(os.environ.get("RELAY_COMPANION_HOME") or base / IDENTIFIER)


def _launcher_file() -> Path:
    return config_dir() / "launcher.json"


def binary() -> Path | None:
    found = os.environ.get("RELAY_COMPANION_BIN")
    if not found:
        try:
            found = json.loads(_launcher_file().read_text(encoding="utf-8"))["bin"]
        except (OSError, ValueError, KeyError, TypeError):
            return None
    path = Path(found)
    return path if path.is_file() else None


def processes() -> list[psutil.Process]:
    target = binary()
    if not target:
        return []
    found = []
    for process in psutil.process_iter(["exe"]):
        try:
            if process.info["exe"] and os.path.normcase(process.info["exe"]) == os.path.normcase(str(target.resolve())):
                found.append(process)
        except (psutil.Error, OSError):
            continue
    return found


def launch(root: Path, hidden: bool = False) -> bool:
    """Start the registered app for one project. False if it is already running."""
    target = binary()
    if not target:
        raise ValueError("the companion app is not registered: relay companion install <path to relay-companion>")
    if processes():
        return False
    args = [str(target), "--project", str(root)] + (["--hidden"] if hidden else [])
    detached = {"creationflags": 0x00000008 | 0x00000200} if sys.platform == "win32" else {"start_new_session": True}
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached)
    return True


def shut_down() -> bool:
    """Close every running companion. False if none was running."""
    running = processes()
    for process in running:
        process.terminate()
    psutil.wait_procs(running, timeout=5)
    return bool(running)


def viewer_files() -> dict[str, Path]:
    """The built 3D viewer, by served name. Empty unless companion-desktop was built in this checkout."""
    dist = Path(__file__).resolve().parents[2] / "companion-desktop" / "dist"
    if not (dist / "preview.html").is_file():
        return {}
    found = [dist / "preview.html", dist / "relay_companion.glb", *(dist / "assets").glob("*.js"), *(dist / "assets").glob("*.css")]
    return {f.relative_to(dist).as_posix(): f for f in found if f.is_file()}


def _short(path: Path | None) -> str | None:
    """A path with the home folder written as ~, so a page or a screenshot does not show the user name."""
    if path is None:
        return None
    try:
        return str(Path("~") / Path(path).resolve().relative_to(Path.home().resolve()))
    except ValueError:
        return str(path)


def describe() -> dict:
    target, running = binary(), processes()
    return {"registered": bool(target), "app": _short(target) if target else None, "running": bool(running),
            "pids": [p.pid for p in running], "settings_dir": _short(config_dir()), "viewer": bool(viewer_files())}


app = typer.Typer(help="The optional 3D desktop mascot.", no_args_is_help=True)


try:  # the personal-companion commands are optional: a problem there must never break `relay`
    from . import companion_cli
    app.add_typer(companion_cli.app, name="")
except Exception:  # pragma: no cover
    pass


def _fail(message: str) -> None:
    typer.echo(message, err=True)
    raise typer.Exit(1)


@app.command("snapshot")
def snapshot_command(since: int = typer.Option(-1, help="Report coordination events after this sequence number."),
                     json_out: bool = typer.Option(False, "--json")):
    """What the mascot can see of this project. Read-only; this is all the desktop app receives."""
    try:
        data = snapshot(Path.cwd(), since)
    except ValueError as error:
        _fail(str(error))
    typer.echo(json.dumps(data, indent=None if json_out else 2))


@app.command()
def install(app_path: Path = typer.Argument(..., help="The relay-companion executable you built or downloaded.")):
    """Tell Relay where the companion app is. Changes nothing else: no autostart, no PATH."""
    if not app_path.is_file():
        _fail(f"no file at {app_path}")
    config_dir().mkdir(parents=True, exist_ok=True)
    _launcher_file().write_text(json.dumps({"bin": str(app_path.resolve())}), encoding="utf-8")
    typer.echo("Companion registered. Start it with: relay companion start")


@app.command()
def start(hidden: bool = typer.Option(False, "--hidden", help="Start in the tray, without showing the mascot.")):
    """Start the mascot for the project in this folder."""
    try:
        started = launch(Coord(Path.cwd()).root, hidden)
    except ValueError as error:
        _fail(str(error))
    if not started:
        typer.echo("The companion is already running.")
        return
    typer.echo("Companion started. Quit it from its tray icon or with: relay companion stop")


@app.command()
def stop():
    """Close the mascot. Project memory and the Relay engine are not touched."""
    typer.echo("Companion stopped." if shut_down() else "The companion is not running.")


@app.command()
def status(json_out: bool = typer.Option(False, "--json")):
    """Whether the app is registered and running."""
    target = binary()
    running = processes()
    data = {"registered": bool(target), "app": str(target) if target else None,
            "running": bool(running), "pids": [p.pid for p in running]}
    if json_out:
        typer.echo(json.dumps(data))
    elif not target:
        typer.echo("Not registered.")
    else:
        typer.echo(f"Running (pid {', '.join(map(str, data['pids']))})" if running else "Not running.")


@app.command()
def doctor():
    """Check what the companion needs, without changing anything."""
    target = binary()
    typer.echo(f"app       {target or 'not registered (relay companion install <path>)'}")
    typer.echo(f"settings  {config_dir()}")
    typer.echo(f"running   {'yes' if processes() else 'no'}")
    try:
        data = snapshot(Path.cwd())
        typer.echo(f"project   {data['project']} ({'initialized' if data['initialized'] else 'no Relay memory here'})")
    except ValueError as error:
        typer.echo(f"project   unreadable: {error}")


@app.command()
def uninstall():
    """Forget the app and its settings. Never touches .relay/ or any project data."""
    if processes():
        _fail("the companion is running: relay companion stop first")
    removed = []
    for name in ("launcher.json", "settings.json"):
        file = config_dir() / name
        if file.is_file():
            file.unlink()
            removed.append(name)
    typer.echo(f"Removed {', '.join(removed)}." if removed else "Nothing to remove.")
    typer.echo("Project memory (.relay/) was not touched. If you enabled start with Windows, turn it off in the app first.")
