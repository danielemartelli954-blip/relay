"""Keeps Relay's state current. Local only: no AI, no tests, no network, no git writes."""
from __future__ import annotations

import json
import os
import threading
import time
import tomllib
from contextlib import contextmanager
from datetime import datetime
from fnmatch import fnmatch
from pathlib import Path

import psutil
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from . import reports
from .engine import SKIP_DIRS, Relay, _git, atomic_write

HOOKS = ("post-commit", "post-merge")
HOOK_LINE = "relay autopilot run --once --quiet || true  # relay"


DEFAULTS = {"enabled": True, "debounce_seconds": 5.0, "auto_regenerate_handoff": True, "ignore": ["*.log", "*.pyc"]}
TEMPLATE = """[autopilot]
enabled = true                 # false stops the watcher and the git hooks
debounce_seconds = 5
auto_regenerate_handoff = true # only if handoff.link already exists
ignore = ["*.log", "*.pyc"]    # changes to these do not wake the watcher
"""


def config(relay: Relay) -> dict:
    f = relay.dir / "config.toml"
    try:
        saved = tomllib.loads(f.read_text(encoding="utf-8")).get("autopilot", {}) if f.exists() else {}
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"config.toml: {error}")
    return {**DEFAULTS, **saved}


def init_config(relay: Relay) -> Path:
    f = relay.dir / "config.toml"
    if not f.exists():
        f.write_text(TEMPLATE, encoding="utf-8")
    return f


def _state_file(relay: Relay) -> Path:
    return relay.dir / "autopilot.json"


def _load(f: Path) -> dict:
    for _ in range(50):
        try:
            return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        except PermissionError:  # Windows: being replaced right now
            time.sleep(0.02)
        except ValueError:
            return {}
    return {}


@contextmanager
def _locked(relay: Relay):
    """The watcher, `autopilot run --once` and the git hooks may update the counters at the same moment: take turns,
    so no increment is lost. A lock older than 10 seconds belongs to a process that died and is taken over."""
    lock = relay.dir / "autopilot.lock"
    deadline = time.time() + 30  # longer than the 10 s after which a dead holder's lock is taken over
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except (FileExistsError, PermissionError):  # Windows: PermissionError while the old lock is being deleted
            try:
                if time.time() - lock.stat().st_mtime > 10:
                    lock.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
            if time.time() > deadline:
                break  # better a lost counter than a stuck watcher
            time.sleep(0.01)
    try:
        yield
    finally:
        try:
            lock.unlink(missing_ok=True)
        except OSError:
            pass


def status(relay: Relay) -> dict:
    state = _load(_state_file(relay))
    # The watcher writes a heartbeat; a stale one means it stopped.
    state["running"] = time.time() - state.get("heartbeat", 0) < 15
    return state


def _beat(relay: Relay, add: dict | None = None, **values) -> None:
    """Set values and add to counters (add={"batches": 1}) in one locked read-change-write."""
    with _locked(relay):
        state = _load(_state_file(relay))
        for key, step in (add or {}).items():
            state[key] = state.get(key, 0) + step
        state.update(values, heartbeat=values.get("heartbeat", state.get("heartbeat", 0)))
        atomic_write(_state_file(relay), json.dumps(state))


def process(relay: Relay) -> str | None:
    """One incremental update. Returns a log line if something changed."""
    began = time.perf_counter()
    if not config(relay)["enabled"]:
        return None
    packet = relay.update()
    if not (packet["added"] or packet["changed"] or packet["deleted"] or packet["doubted"]):
        return None
    line = (f"{datetime.now():%H:%M:%S} {len(packet['changed'])} modified, {len(packet['added'])} added, "
            f"{len(packet['deleted'])} deleted, {len(packet['doubted'])} facts to check "
            f"({time.perf_counter() - began:.2f}s)")
    link = relay.dir / "handoff.link"
    if config(relay)["auto_regenerate_handoff"] and link.exists():
        try:
            summary = json.loads(link.read_text(encoding="utf-8"))["project_summary"]
        except (ValueError, KeyError):
            summary = None
        if summary:
            reports.write_link(relay, summary)
            line += ", handoff rewritten"
            _beat(relay, add={"handoffs": 1})
    with (relay.dir / "autopilot.log").open("a", encoding="utf-8") as log:
        log.write(line + "\n")
    _beat(relay, add={"batches": 1}, last=line)
    return line


class _Changes(FileSystemEventHandler):
    def __init__(self, root: Path, ignore: list[str]):
        self.root = root
        self.ignore = ignore
        self.at = 0.0
        self.pending = threading.Event()

    def on_any_event(self, event):
        if event.is_directory or event.event_type not in ("created", "modified", "deleted", "moved"):
            return
        parts = Path(os.fsdecode(event.src_path)).parts[len(self.root.parts):]
        if not SKIP_DIRS.intersection(parts) and not any(fnmatch("/".join(parts), p) for p in self.ignore):
            self.at = time.time()
            self.pending.set()


def watch(relay: Relay, debounce: float | None = None, stop: threading.Event | None = None, say=print) -> None:
    """Watch the project until stopped (Ctrl+C), updating after a quiet period."""
    stop = stop or threading.Event()
    settings = config(relay)
    if not settings["enabled"]:
        raise ValueError("autopilot is disabled in .relay/config.toml")
    debounce = debounce or float(settings["debounce_seconds"])
    changes = _Changes(relay.root, settings["ignore"])
    process_info = psutil.Process()
    _beat(relay, started=time.time(), watched=len(relay.snapshot()))
    observer = Observer()
    observer.schedule(changes, str(relay.root), recursive=True)
    observer.start()
    try:
        while not stop.is_set():
            cpu = process_info.cpu_times()
            _beat(relay, pid=os.getpid(), heartbeat=time.time(), cpu_seconds=round(cpu.user + cpu.system, 2),
                  memory_mb=round(process_info.memory_info().rss / 1e6))
            if changes.pending.is_set() and time.time() - changes.at >= debounce:
                changes.pending.clear()
                try:
                    line = process(relay)
                except (ValueError, OSError) as error:  # a failed update is recorded, never silent
                    line = f"{datetime.now():%H:%M:%S} ERROR update failed: {error}"
                    with (relay.dir / "autopilot.log").open("a", encoding="utf-8") as log:
                        log.write(line + "\n")
                    _beat(relay, add={"failures": 1}, last_error=line)
                if line:
                    say(line)
            stop.wait(min(1.0, debounce))
    except KeyboardInterrupt:
        pass
    finally:
        observer.stop()
        observer.join()
        _beat(relay, heartbeat=0)


def remove_hooks(relay: Relay, write: bool = False) -> list[str]:
    """Take out only Relay's line. Other lines in the hook stay."""
    out = _git(relay.root, "rev-parse", "--git-path", "hooks")
    if not out:
        raise ValueError("not a git project")
    actions = []
    for name in HOOKS:
        path = relay.root / out.strip() / name
        lines = path.read_bytes().decode("utf-8", errors="surrogateescape").split("\n") if path.exists() else []
        if HOOK_LINE not in lines:
            actions.append(f"{name}: nothing of Relay's")
            continue
        if write:
            rest = [line for line in lines if line != HOOK_LINE]
            if [line for line in rest if line.strip()] in ([], ["#!/bin/sh"]):
                path.unlink()
            else:
                path.write_bytes("\n".join(rest).encode("utf-8", errors="surrogateescape"))
        actions.append(f"{name}: {'removed' if write else 'would remove'} the relay line")
    return actions


def install_hooks(relay: Relay, write: bool = False) -> list[str]:
    """Add one line to post-commit and post-merge. Existing content is kept."""
    out = _git(relay.root, "rev-parse", "--git-path", "hooks")
    if not out:
        raise ValueError("not a git project")
    folder = relay.root / out.strip()
    actions = []
    for name in HOOKS:
        path = folder / name
        old = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
        if HOOK_LINE in old:
            actions.append(f"{name}: already installed")
            continue
        if old and not old.startswith(("#!/bin/sh", "#!/bin/bash", "#!/usr/bin/env sh", "#!/usr/bin/env bash")):
            actions.append(f"{name}: not a shell script, left untouched")
            continue
        if write:
            folder.mkdir(parents=True, exist_ok=True)
            start = old.rstrip("\n") + "\n" if old else "#!/bin/sh\n"
            path.write_text(start + HOOK_LINE + "\n", encoding="utf-8", newline="\n")
            path.chmod(path.stat().st_mode | 0o111)
        actions.append(f"{name}: {'added' if write else 'would add'}: {HOOK_LINE}")
    return actions
