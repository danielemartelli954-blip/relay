"""Compatibility lab: real runs of the relay command line on fixture projects built in a temporary folder.

Each test builds its own project (unicode and long names, large and binary files, secrets, no git, branches,
worktrees, a monorepo, a larger tree), then drives Relay the way a user would. Data-safety tests damage the
state on purpose (a corrupted database, an unreadable item, an interrupted write) and check that Relay says so,
keeps what was there and can be put back. Nothing here talks to an agent or the network.
"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from typer.testing import CliRunner

from relay.cli import app
from relay.engine import Relay
from relay.models import Decision, Fact

SRC = str(Path(__file__).resolve().parents[1] / "src")
HAS_GIT = shutil.which("git") is not None
needs_git = pytest.mark.skipif(not HAS_GIT, reason="git is not installed")


def run(*args, code=0):
    result = CliRunner().invoke(app, list(args))
    assert result.exit_code == code, result.output
    return result.output


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                   check=True, capture_output=True)


def build(root: Path, files: dict, use_git: bool = True) -> Path:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, bytes):
            path.write_bytes(text)
        else:
            path.write_text(text, encoding="utf-8")
    if use_git and HAS_GIT:
        git(root, "init", "-q")
        git(root, "add", ".")
        git(root, "commit", "-q", "-m", "fixture")
    return root


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("RELAY_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("RELAY_SESSION", raising=False)
    return tmp_path


def to_check():
    result = CliRunner().invoke(app, ["verify", "--json"])
    assert result.exit_code in (0, 1), result.output
    return json.loads(result.output)["to_check"]


# ----------------------------------------------------------------- file names and contents

@pytest.mark.parametrize("use_git", [True, False], ids=["git", "no-git"])
def test_unicode_and_spaces_in_paths(home, monkeypatch, use_git):
    if use_git and not HAS_GIT:
        pytest.skip("git is not installed")
    root = build(home / "progetto ñ", {"café/naïve module.py": "def prezzo():\n    return 1\n", "日本/読む.py": "X = 1\n"}, use_git)
    monkeypatch.chdir(root)
    assert "2 files" in run("init")
    run("fact", "prezzo returns 1", "--file", "café/naïve module.py")
    (root / "café/naïve module.py").write_text("def prezzo():\n    return 2\n", encoding="utf-8")
    assert "café/naïve module.py" in run("update")
    assert to_check() == ["f1"]


def test_long_file_names(home, monkeypatch):
    name = "a" * 120 + ".py"
    root = build(home / "long", {f"pkg/{name}": "VALUE = 1\n"})
    monkeypatch.chdir(root)
    run("init")
    run("fact", "value is one", "--file", f"pkg/{name}")
    assert to_check() == []


def test_large_and_binary_files_are_skipped_not_fatal(home, monkeypatch):
    root = build(home / "big", {"app.py": "A = 1\n", "data.bin": b"\x00\x01" * 1000, "dump.sql": "-- x\n" * 200_000})
    monkeypatch.chdir(root)
    run("init")
    assert sorted(Relay(root).snapshot()) == ["app.py"]
    run("fact", "big file", "--file", "dump.sql", code=1)


def test_secret_files_are_never_read(home, monkeypatch):
    secrets = {".env": "TOKEN=abc", ".env.local": "TOKEN=abc", "id_rsa": "KEY", "deploy/server.pem": "KEY",
               "credentials.json": "{}", "infra/prod.tfvars": "x"}
    root = build(home / "secrets", {"app.py": "A = 1\n", ".env.example": "TOKEN=\n", **secrets}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    assert sorted(Relay(root).snapshot()) == [".env.example", "app.py"]
    for name in secrets:
        run("fact", "secret", "--file", name, code=1)
    assert b"TOKEN=abc" not in (root / ".relay" / "state.db").read_bytes()


@pytest.mark.skipif(os.name == "nt", reason="creating symlinks needs extra rights on Windows")
def test_symlink_out_of_the_project_is_not_followed(home, monkeypatch):
    outside = home / "outside.py"
    outside.write_text("SECRET = 1\n")
    root = build(home / "links", {"app.py": "A = 1\n"}, use_git=False)
    (root / "escape.py").symlink_to(outside)
    monkeypatch.chdir(root)
    run("init")
    assert "escape.py" not in Relay(root).snapshot()
    run("fact", "outside", "--file", "escape.py", code=1)


# ----------------------------------------------------------------- repositories

@needs_git
def test_branch_switch_marks_facts_and_switching_back_restores_them(home, monkeypatch):
    root = build(home / "branches", {"price.py": "RATE = 1\n"})
    monkeypatch.chdir(root)
    run("init")
    run("fact", "rate is one", "--file", "price.py")
    git(root, "checkout", "-q", "-b", "feature")
    (root / "price.py").write_text("RATE = 2\n")
    git(root, "commit", "-qam", "rate 2")
    run("update")
    assert to_check() == ["f1"]
    git(root, "checkout", "-q", "-")
    run("update")
    assert to_check() == []


@needs_git
def test_linked_worktree_has_its_own_memory_and_shared_coordination(home, monkeypatch):
    root = build(home / "main", {"app.py": "A = 1\n"})
    git(root, "worktree", "add", "-q", str(home / "wt"), "-b", "other")
    monkeypatch.chdir(root)
    run("init")
    sid = json.loads(run("session", "start", "--provider", "human", "--task", "main work", "--json"))["session_id"]
    monkeypatch.chdir(home / "wt")
    run("init")
    assert (home / "wt" / ".relay" / "state.db").exists()
    assert sid in run("sessions")
    assert "linked worktree" in run("verify", "--full")


@needs_git
def test_monorepo_with_nested_packages(home, monkeypatch):
    root = build(home / "mono", {
        "packages/web/package.json": '{"name": "web"}',
        "packages/web/src/index.ts": "import { total } from '../../core/src/total'\n",
        "packages/core/pyproject.toml": "[project]\nname='core'\n", "packages/core/src/total.ts": "export const total = 1\n",
        "services/api/main.go": "package main\n"})
    monkeypatch.chdir(root)
    assert "5 files" in run("init")
    # an import across packages is followed
    assert "packages/web/src/index.ts" in run("preflight", "packages/core/src/total.ts")


def test_larger_tree(home, monkeypatch):
    files = {f"pkg{i // 100}/mod{i}.py": f"from pkg0.mod0 import A\nVALUE = {i}\n" for i in range(1500)}
    files["pkg0/mod0.py"] = "A = 1\n"
    root = build(home / "large", files)
    monkeypatch.chdir(root)
    assert "1500 files" in run("init")
    (root / "pkg3/mod300.py").write_text("VALUE = -1\n")
    assert "pkg3/mod300.py" in run("update")


def test_init_and_share_are_idempotent(home, monkeypatch):
    root = build(home / "again", {"app.py": "A = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    run("fact", "a is one", "--file", "app.py")
    assert "already initialized" in run("init", code=1)  # a second init changes nothing
    assert to_check() == [] and "1 facts" in run("status")
    run("share", "--summary", "s")
    first = json.loads((root / ".relay" / "handoff.link").read_text())
    run("share", "--summary", "s")
    second = json.loads((root / ".relay" / "handoff.link").read_text())
    assert [f["id"] for f in first["facts"]] == [f["id"] for f in second["facts"]]


# ----------------------------------------------------------------- data safety

def _project(home, monkeypatch, name="safe"):
    root = build(home / name, {"app.py": "A = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    run("fact", "a is one", "--file", "app.py")
    return root


def _kept(out: str) -> Path:
    return Path(out.split("kept in ")[1].splitlines()[0].strip())


def test_restore_keeps_the_state_it_replaces(home, monkeypatch):
    _project(home, monkeypatch)
    backup = run("backup").strip().splitlines()[-1]
    run("task", "added after the backup")
    kept = _kept(run("restore", backup, "--yes"))
    assert "0 open tasks" in run("status")
    run("restore", str(kept), "--yes")  # what was replaced can itself be put back
    assert "1 open tasks" in run("status")


def test_corrupted_database_is_reported_and_recoverable(home, monkeypatch):
    root = _project(home, monkeypatch)
    backup = run("backup").strip().splitlines()[-1]
    state = root / ".relay" / "state.db"
    data = bytearray(state.read_bytes())
    data[100:4096] = b"\xff" * (4096 - 100)
    state.write_bytes(bytes(data))
    out = run("status", code=1)
    assert "damaged" in out and "relay restore" in out
    assert "integrity" in run("verify", "--full", code=1)
    kept = _kept(run("restore", backup, "--yes"))
    assert kept.read_bytes() == bytes(data)  # the damaged bytes are kept, not thrown away
    assert "a is one" in run("brief")
    run("verify", "--full")


def test_one_unreadable_item_is_named(home, monkeypatch):
    root = _project(home, monkeypatch)
    with sqlite3.connect(root / ".relay" / "state.db") as db:
        db.execute("INSERT INTO items VALUES ('f9', 'fact', '{not json')")
    assert "f9 (fact)" in run("verify", "--full", code=1)


def test_interrupted_write_is_rolled_back(home, monkeypatch):
    root = _project(home, monkeypatch)
    crash = ("import sqlite3, os, sys\n"
             "db = sqlite3.connect(sys.argv[1], isolation_level=None)\n"
             "db.execute('BEGIN IMMEDIATE')\n"
             "db.execute(\"INSERT INTO items VALUES ('t99', 'task', '{half')\")\n"
             "os._exit(9)\n")
    assert subprocess.run([sys.executable, "-c", crash, str(root / ".relay" / "state.db")]).returncode == 9
    run("verify", "--full")
    assert "0 open tasks" in run("status")


def test_concurrent_relay_processes_lose_nothing(home, monkeypatch):
    root = _project(home, monkeypatch)
    env = dict(os.environ, PYTHONPATH=SRC + os.pathsep + os.environ.get("PYTHONPATH", ""))

    def add(i):
        return subprocess.run([sys.executable, "-m", "relay.cli", "task", f"parallel task {i}"], cwd=root, env=env,
                              capture_output=True, text=True, timeout=120).returncode

    with ThreadPoolExecutor(6) as pool:
        codes = list(pool.map(add, range(12)))
    assert codes == [0] * 12
    with sqlite3.connect(root / ".relay" / "state.db") as db:
        rows = db.execute("SELECT id, body FROM items WHERE kind = 'task'").fetchall()
    assert sorted(json.loads(b)["title"] for _, b in rows) == sorted(f"parallel task {i}" for i in range(12))
    assert len({i for i, _ in rows}) == 12
    run("verify", "--full")


def test_handoff_pointing_outside_the_project_is_ignored(home, monkeypatch):
    root = _project(home, monkeypatch)
    run("share", "--summary", "s")
    link = json.loads((root / ".relay" / "handoff.link").read_text())
    link["facts"][0]["source"]["file"] = "../../../../etc/passwd"
    received = home / "received.link"
    received.write_text(json.dumps(link))
    assert "points outside this project" in run("check", str(received), code=1)


# ----------------------------------------------------------------- diagnostics

def test_support_report_shows_first_and_leaves_out_notes_and_paths(home, monkeypatch):
    _project(home, monkeypatch, name="private-client-name")
    run("task", "call the bank about token=abcdef123456")
    out = run("support")
    assert "relay:" in out and "every stored item readable" in out and "Nothing was saved" in out
    assert "a is one" not in out and "call the bank" not in out and "abcdef123456" not in out
    assert "private-client-name" not in out and str(home) not in out
    report = home / "report.md"
    assert "Run again with --yes" in run("support", "--output", str(report)) and not report.exists()
    run("support", "--output", str(report), "--yes")
    assert "private-client-name" not in report.read_text(encoding="utf-8")


def test_doctor_full_lists_the_deep_checks(home, monkeypatch):
    _project(home, monkeypatch)
    out = CliRunner().invoke(app, ["doctor", "--full"]).output
    assert "every stored item readable" in out and "facts and decisions match their sources" in out


def test_fact_holds_again_when_its_code_comes_back_but_a_retired_one_does_not(home, monkeypatch):
    from relay import services
    from relay.models import Fact
    root = _project(home, monkeypatch)
    run("fact", "second", "--file", "app.py")
    (root / "app.py").write_text("A = 2\n")
    run("update")
    services.retire_fact(Relay(root), "f2")  # a person set this one aside
    (root / "app.py").write_text("A = 1\n")
    assert "holds again" in run("update")
    status = {f.id: f.status for f in Relay(root).items("fact", Fact)}
    assert status["f1"] != "stale" and status["f2"] == "invalidated"


@needs_git
def test_a_repository_fsmonitor_program_is_never_run(home, monkeypatch):
    """A repository unpacked from an archive brings its own .git/config; git must not run what it names."""
    root = build(home / "hostile", {"app.py": "A = 1\n"})
    marker = home / "ran.txt"
    script = home / ("monitor.bat" if os.name == "nt" else "monitor.sh")
    script.write_text(f"echo ran > \"{marker}\"\n" if os.name == "nt" else f"#!/bin/sh\necho ran > '{marker}'\n")
    script.chmod(0o755)
    git(root, "config", "core.fsmonitor", script.as_posix())
    subprocess.run(["git", "status"], cwd=root, capture_output=True)
    if not marker.exists():
        pytest.skip("this git does not run the configured fsmonitor, so there is nothing to guard against")
    marker.unlink()
    monkeypatch.chdir(root)
    run("init")
    sid = json.loads(run("session", "start", "--provider", "human", "--task", "x", "--json"))["session_id"]
    run("preflight", "--session", sid, "--task", "t", "--scope", "app.py")
    run("update")
    assert not marker.exists()


def test_fact_in_doubt_through_a_dependency_is_not_news_on_every_update(home, monkeypatch):
    root = build(home / "deps", {"a.py": "A = 1\n", "b.py": "B = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    relay = Relay(root)
    relay.add_fact("a is one", "a.py")
    relay.add_fact("b follows a", "b.py", dependencies=["f1"])
    (root / "a.py").write_text("A = 2\n")
    first = run("update")
    assert "f1" in first and "f2" in first
    assert run("update").strip() == "nothing new"
    (root / "a.py").write_text("A = 1\n")
    assert "holds again" in run("update")
    assert to_check() == []


def test_init_reads_each_file_once_and_still_finds_every_marker(home, monkeypatch):
    """init keeps file text between reading and parsing, and skips parsing files without a marker: a
    DECISION-only file, a TODO-only file and a decision record must all still be found."""
    root = build(home / "proj", {
        "pay.py": "def pay():\n    # DECISION: amounts are integer cents\n    return 1\n",
        "cart.py": "def total():\n    # TODO: round half up\n    return 2\n",
        "plain.py": "X = 1\n",
        "docs/adr/0001-storage.md": "# Use SQLite for local state\n",
        "notes.txt": "TODO: this is not source, ignored\n",
    }, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    relay = Relay(root)
    decisions = [d.title for d in relay.items("decision", Decision)]
    facts = [f.statement for f in relay.items("fact", Fact)]
    assert any("integer cents" in t for t in decisions), decisions
    assert any("SQLite" in t for t in decisions), decisions
    assert any("round half up" in t for t in facts), facts
    assert not any("not source" in t for t in facts)
