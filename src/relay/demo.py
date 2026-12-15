"""relay demo coordination: two simulated sessions on a synthetic project.

Everything Relay does here is real (registry, claims, conflict detection with the import graph,
checkpoint, handoff, recovery). Only the two agent sessions are simulated, and they are labelled so.
It never touches a user's project: it builds its own folder and refuses to reuse one it did not make.
"""
from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

from . import recovery, reports, services
from .coord import Coord
from .engine import Relay

MARKER = ".relay-demo"
FILES = {
    "README.md": "# Demo shop API\n\nSynthetic project for `relay demo coordination`.\n",
    "auth/__init__.py": "",
    "auth/session.py": "def refresh(token: str) -> dict:\n    \"\"\"Return the new session.\"\"\"\n"
                       "    return {\"token\": token[::-1], \"expires_in\": 3600}\n",
    "api/__init__.py": "",
    "api/users.py": "from auth.session import refresh\n\n\ndef me(token: str) -> dict:\n"
                    "    session = refresh(token)\n    return {\"user\": \"demo\", \"expires_in\": session[\"expires_in\"]}\n",
    "tests/test_users.py": "from api.users import me\n\n\ndef test_me():\n    assert me(\"abc\")[\"user\"] == \"demo\"\n",
}


def _git(folder: Path, *args: str) -> None:
    try:
        subprocess.run(["git", "-c", "user.name=Relay demo", "-c", "user.email=demo@example.invalid", *args],
                       cwd=folder, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        pass


def _writable(func, path, _info):
    """Git marks its objects read-only; Windows refuses to delete those until that is lifted."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def _prepare(folder: Path | None, reset: bool) -> Path:
    if folder is None:
        return Path(tempfile.mkdtemp(prefix="relay-coordination-demo-")).resolve()
    folder = folder.resolve()
    if folder.exists() and any(folder.iterdir()):
        if not (folder / MARKER).exists():
            raise ValueError(f"{folder} is not empty and was not made by the demo: choose an empty folder")
        if not reset:
            raise ValueError(f"{folder} already holds a demo: add --reset to rebuild it")
        if sys.version_info >= (3, 12):  # only a folder carrying the demo marker
            shutil.rmtree(folder, onexc=_writable)
        else:
            shutil.rmtree(folder, onerror=_writable)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def run(folder: Path | None, reset: bool, say) -> Path:
    folder = _prepare(folder, reset)
    (folder / MARKER).write_text("Made by relay demo coordination. Safe to delete.\n", encoding="utf-8")
    for name, text in FILES.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(folder, "init", "-q")
    _git(folder, "add", "-A")
    _git(folder, "commit", "-q", "-m", "demo project")
    relay = Relay(folder)
    relay.init()
    coord = Coord(folder)
    graph = lambda f: {n for n, d in reports.impact(relay, f) if d == 1}  # noqa: E731

    say(f"Relay coordination demo in {folder}")
    say("Two SIMULATED sessions stand in for Claude Code and Codex. Relay's side is real.\n")

    say("Scene A - Claude Code (simulated) starts on authentication")
    coord.register("claude-code", "sim-claude", simulated=True, adapter="relay-demo")
    coord.declare("sim-claude", "Rotate refresh tokens", ["auth/**"], adapter="relay-demo")
    first, _, _ = coord.claim("sim-claude", "file", "auth/session.py", "changing refresh()", adapter="relay-demo",
                              dependents=graph)
    coord.claim("sim-claude", "api", "session-contract", "refresh() return shape", adapter="relay-demo")
    say(f"  intent: Rotate refresh tokens, scope auth/**; claims {first.claim_id} on auth/session.py "
        "and api session-contract\n")

    say("Scene B - Codex (simulated) starts on the user API")
    coord.register("codex", "sim-codex", simulated=True, adapter="relay-demo")
    coord.declare("sim-codex", "Show session expiry in /me", ["api/**"], adapter="relay-demo")
    _, found, _ = coord.claim("sim-codex", "file", "api/users.py", "uses refresh()", adapter="relay-demo",
                              dependents=graph)
    _, contract, _ = coord.claim("sim-codex", "api", "session-contract", "reads expires_in",
                                 adapter="relay-demo")

    say("Scene C/D - Relay detects the overlap and explains it")
    for c in found + contract:
        say(f"  CONFLICT [{c.severity}, confidence {c.confidence}] {c.explanation}")
        for line in c.evidence:
            say(f"    evidence: {line}")
        say(f"    suggestion: {c.suggestion}")
    say("")

    say("Scene E - Claude Code finishes, records a decision and a checkpoint, and releases its claims")
    services.add_decision(relay, "Keep expires_in in refresh()", "api/users.py reads it", at="auth/session.py:3")
    relay.update()
    point = services.checkpoint(relay, "Refresh rotation done; expires_in unchanged", session_id="sim-claude",
                                objective="Rotate refresh tokens", done=["refresh() rotates the token"],
                                next_actions=["api/users.py can rely on expires_in"], trigger="milestone")
    coord.emit("checkpoint_created", "sim-claude", {"checkpoint": point.id}, source="relay-demo")
    coord.end("sim-claude", "completed", adapter="relay-demo")
    say(f"  checkpoint {point.id}; decision recorded; sim-claude completed (its claims are released)\n")

    say("Scene F - Codex receives a handoff and the recovery brief, then continues")
    path, _ = reports.write_link(relay, "Auth refresh rotation is done; expires_in is kept for /me.")
    coord.emit("handoff_created", "sim-claude", {"file": path.name}, source="relay-demo")
    coord.emit("handoff_received", "sim-codex", {"file": path.name}, source="relay-demo")
    report = recovery.recover(relay, coord=coord)
    for line in recovery.brief(report).splitlines()[:16]:
        say(f"  {line}")
    left = coord.conflicts(graph)
    say(f"\nConflicts left now that sim-claude has finished: {len(left)}")
    say(f"Explore it: cd {folder} && relay sessions --all && relay event log && relay dashboard")
    return folder
