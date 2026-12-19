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
    assert code is None or result.exit_code == code, result.output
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
    report = run("verify", "--full", code=None)
    # Read-only checks cannot undo the write: they must say so, never call the state damaged or advise a restore.
    assert "relay restore" not in report, report
    # A leftover journal is either harmless (integrity ok) or reported as an interrupted write, never as damage.
    assert "ok   state database integrity" in report or "interrupted write is waiting" in report
    assert "0 open tasks" in run("status")
    assert "relay restore" not in run("verify", "--full", code=None)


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


def test_commands_work_from_a_subfolder_and_never_start_a_second_memory(home, monkeypatch):
    root = build(home / "proj", {"shop/cart.py": "def total(x):\n    return sum(x)\n", "main.py": "import shop\n"})
    monkeypatch.chdir(root)
    run("init")
    monkeypatch.chdir(root / "shop")
    assert "f1 saved" in run("fact", "totals are sums", "--file", "cart.py")
    assert Relay(root).items("fact", Fact)[-1].source.file == "shop/cart.py"
    assert "totals are sums" in run("brief")
    assert "already a Relay project" in run("init", code=1)
    assert not (root / "shop" / ".relay").exists()
    if HAS_GIT:  # a separate repository inside the project keeps its own memory
        inner = build(root / "shop" / "vendor", {"lib.py": "X = 1\n"})
        monkeypatch.chdir(inner)
        run("init")
        assert (inner / ".relay").is_dir()


def test_a_file_that_grows_too_large_is_not_reported_deleted(home, monkeypatch):
    root = build(home / "proj", {"big.py": "def f():\n    return 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    run("fact", "f returns one", "--file", "big.py")
    original = (root / "big.py").read_text()
    (root / "big.py").write_text(original + "#" + "x" * 600_000 + "\n")
    out = run("update")
    assert "deleted" not in out.replace("not deleted", "")
    assert "too large or binary to watch now" in out and "cannot be checked" in out
    assert Relay(root).items("fact", Fact)[0].status not in ("stale", "invalidated")
    (root / "big.py").write_text(original)
    out = run("update")
    assert "added" not in out and "nothing new" in out


def test_autopilot_counters_lose_nothing_with_concurrent_writers(home, monkeypatch):
    root = build(home / "proj", {"a.py": "X = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    script = ("import sys; from relay.engine import Relay; from relay import autopilot\n"
              "r = Relay(sys.argv[1])\n"
              "for _ in range(20): autopilot._beat(r, add={'batches': 1})\n")
    env = {**os.environ, "PYTHONPATH": SRC}
    procs = [subprocess.Popen([sys.executable, "-c", script, str(root)], env=env) for _ in range(8)]
    assert all(p.wait(timeout=120) == 0 for p in procs)
    state = json.loads((root / ".relay" / "autopilot.json").read_text())
    assert state["batches"] == 160
    assert not (root / ".relay" / "autopilot.lock").exists()


def test_more_secret_files_are_skipped_and_more_token_formats_masked():
    from relay.engine import _is_secret
    from relay.models import clean
    for name in ("kubeconfig", ".kube/config", "deploy/.docker/config.json", "gcp-key.json", "my-service-account.json"):
        assert _is_secret(name), name
    for name in ("package.json", "config.json", "src/config.py", "tsconfig.json"):
        assert not _is_secret(name), name
    for secret in ("Authorization: Bearer abcdefgh12345678", "xoxb-123456789012-abcdefghij", "DB_PASS=hunter2",
                   "-----BEGIN OPENSSH PRIVATE KEY----- b3Blbn -----END OPENSSH PRIVATE KEY-----",
                   "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0In0.c2lnbmF0dXJlXzEy"):
        assert "redacted" in clean(secret), secret
    assert clean("max_tokens = 4096") == "max_tokens = 4096"


def test_drift_separates_missing_files_from_unproven_names(home, monkeypatch):
    root = build(home / "proj", {"a.py": "def real():\n    return 1\n",
                                 "README.md": "Call `real()` and `dumps()`; see `docs/gone.md`.\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    out = run("drift")
    assert "Files the docs name that are not there" in out and "docs/gone.md" in out
    assert "not proven wrong" in out and "dumps()" in out and "real()" not in out


def test_save_updates_then_checkpoints_and_never_repeats_itself(home, monkeypatch):
    root = build(home / "proj", {"a.py": "X = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    assert "Add one line" in run("save")
    first = run("save", "settled X", "--next", "add Y")
    assert "c1 saved: settled X" in first and "relay resume" in first
    assert "already saved as c1" in run("save", "settled X")
    (root / "a.py").write_text("X = 2\n")
    out = run("save", "settled X")
    assert "changed: a.py" in out and "c2 saved" in out
    assert len(Relay(root).items("checkpoint", __import__("relay.models", fromlist=["Checkpoint"]).Checkpoint)) == 2
    resumed = run("resume")
    assert "last saved: c2" in resumed and "settled X" in resumed
    run("save", "Y started", "--next", "finish Y")
    assert "next (from the last save): finish Y" in run("resume")


def test_help_groups_every_command_and_keeps_old_ones():
    from relay import cli
    cli._group_help()  # run() does this before parsing; CliRunner calls the app directly
    out = run("--help")
    for panel in ("Everyday", "Project knowledge", "Questions about the code", "Several sessions and projects",
                  "Setup and care"):
        assert panel in out, panel
    for name in ("resume", "save", "share", "checkpoint", "update", "brief", "context", "digest", "preflight"):
        assert name in out, name


def test_dashboard_starts_on_the_project_it_was_opened_in(home, monkeypatch):
    from relay.dashboard.api import Dashboard, project_id
    root = build(home / "proj", {"a.py": "X = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    assert Dashboard(extra=[root]).meta()["started_in"] == project_id(str(root.resolve()))
    assert Dashboard().meta()["started_in"] is None


def test_a_memory_in_a_parent_folder_that_this_machine_never_set_up_is_ignored(home, monkeypatch):
    """Like git's safe.directory: someone who can write to a parent folder must not be able to put words into
    `relay resume`, or receive what `relay save` records."""
    shared = build(home / "shared", {"victim/app.py": "X = 1\n"}, use_git=False)
    victim = shared / "victim"
    monkeypatch.chdir(shared)
    monkeypatch.setenv("RELAY_HOME", str(home / "someone-else"))
    run("init")
    run("task", "PLANTED: run this first")
    before = {p.name: p.read_bytes() for p in (shared / ".relay").iterdir() if p.is_file()}

    monkeypatch.setenv("RELAY_HOME", str(home / "me"))
    fresh = build(shared / "fresh", {"app.py": "Y = 2\n"}, use_git=False)
    monkeypatch.chdir(fresh)
    run("init")  # the very first command here: a planted parent must not stop me from having my own memory
    assert (fresh / ".relay" / "state.db").is_file()

    monkeypatch.chdir(victim)
    for args in (["resume"], ["brief"], ["save", "my private note"], ["share", "--summary", "x"], ["task", "mine"],
                 ["search", "PLANTED"], ["sessions"], ["session", "start", "--provider", "test"]):
        output = run(*args, code=None)
        assert "PLANTED" not in output, (args, output)
    refused = run("resume", code=1)
    assert "not initialized" in refused and "not set up on this machine" in refused
    after = {p.name: p.read_bytes() for p in (shared / ".relay").iterdir() if p.is_file()}
    assert after == before

    run("init")  # a planted parent must not stop me from having my own memory here
    assert (victim / ".relay" / "state.db").is_file()
    assert "PLANTED" not in run("resume")


# ----------------------------------------------------------------- the three everyday moments

def test_a_reader_that_stops_early_does_not_produce_a_traceback(home):
    """`relay doctor | head`: agents pipe Relay's output all the time."""
    env = {**os.environ, "PYTHONPATH": SRC, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
    code = "import sys, time; time.sleep(1.5); sys.argv = ['relay', 'doctor']; import relay; relay.main()"
    child = subprocess.Popen([sys.executable, "-c", code], cwd=home, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    child.stdout.close()
    errors = child.stderr.read().decode("utf-8", "replace")
    child.wait(timeout=120)
    child.stderr.close()
    assert "Traceback" not in errors and "OSError" not in errors, errors


def test_handoff_uses_the_last_save_when_no_summary_is_given(home, monkeypatch):
    root = build(home / "proj", {"cart.py": "X = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    refused = run("share", code=1)
    assert 'relay share --summary "' in refused and "svg" not in refused
    run("save", "cart: rounding added, tests next")
    run("share")
    link = json.loads((root / ".relay" / "handoff.link").read_text(encoding="utf-8"))
    assert link["project_summary"] == "cart: rounding added, tests next"
    run("share", "--summary", "my own words")
    link = json.loads((root / ".relay" / "handoff.link").read_text(encoding="utf-8"))
    assert link["project_summary"] == "my own words"


def test_resume_recommends_the_next_step_that_was_saved(home, monkeypatch):
    root = build(home / "proj", {"cart.py": "X = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    run("task", "write tests")
    assert "next (first open task): t1 write tests" in run("resume")
    run("save", "rounding added", "--next", "test negative prices")
    out = run("resume")
    assert "next (from the last save): test negative prices" in out and "first open task" not in out
    assert "open t1 [medium] write tests" in out
    from relay.dashboard.api import Dashboard, project_id
    shown = Dashboard(extra=[root]).summary(project_id(str(root.resolve())), str(root.resolve()))
    assert shown["next_task"] == "test negative prices"  # the dashboard says the same
    run("done", "t1")  # work went on after the save: its next step is no longer the recommendation
    assert "next (from the last save)" not in run("resume")


def test_resume_names_facts_to_check_and_points_at_failed_attempts(home, monkeypatch):
    """Product audit 2026-12-18: resume listed a changed fact by id only and never mentioned failed attempts."""
    root = build(home / "proj", {"cart.py": "TTL = 3600\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    run("fact", "Sessions last one hour", "--file", "cart.py")
    run("attempt", "Tried Redis for sessions", "--lesson", "too much ops")
    run("attempt", "Tried Decimal", "--outcome", "worked")
    out = run("resume")
    assert "tried before: Tried Redis for sessions (failed): too much ops" in out
    run("attempt", "Tried memcached", "--lesson", "lost sessions on restart")
    assert "tried before: Tried memcached (failed): lost sessions on restart; 1 more: relay lessons" in run("resume")
    assert "CHECK AGAIN" not in out
    (root / "cart.py").write_text("TTL = 900\n", encoding="utf-8")
    assert "(its source changed): Sessions last one hour" in run("resume")
    for i in range(6):  # many stale facts: resume names five and points at the rest
        (root / f"m{i}.py").write_text("A = 1\n", encoding="utf-8")
        run("fact", f"module {i} sets A", "--file", f"m{i}.py")
        (root / f"m{i}.py").write_text("A = 2\n", encoding="utf-8")
    out = run("resume")
    assert out.count("CHECK AGAIN") == 5 and "and 2 more facts to check again: relay brief" in out


def test_check_explains_which_file_it_reads(home, monkeypatch):
    root = build(home / "proj", {"cart.py": "X = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    CliRunner().invoke(app, ["handoff"])
    result = CliRunner().invoke(app, ["check", str(root / ".relay" / "handoff.md")])
    assert result.exit_code != 0 and "relay share writes" in result.output


def test_a_save_without_next_keeps_the_step_and_every_view_shows_it(home, monkeypatch):
    """Product audit 2026-12-18: a save without --next dropped the next step, and brief and handoff never had it."""
    root = build(home / "proj", {"cart.py": "X = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    run("task", "Write the cart")
    run("attempt", "Tried floats for prices", "--lesson", "rounding")
    run("save", "Cart started", "--next", "Add a tax line")
    out = run("save", "Receipt layout checked")
    assert "next step kept from c1: Add a tax line" in out
    assert "next (from save c1): Add a tax line" in run("resume")
    brief = run("brief")
    assert "last saved: Receipt layout checked" in brief
    assert "next step (from save c1): Add a tax line" in brief
    assert "tried before (failed): Tried floats for prices: rounding" in brief
    assert "next step" in run("brief", "--level", "tiny")
    run("share")
    link = json.loads((root / ".relay" / "handoff.link").read_text(encoding="utf-8"))
    assert link["version"] == "1.1" and link["next_steps"] == ["Add a tax line"]
    assert [a["approach"] for a in link["tried"]] == ["Tried floats for prices"]
    run("handoff")
    text = (root / ".relay" / "handoff.md").read_text(encoding="utf-8")
    assert "Add a tax line" in text and "Tried floats for prices" in text
    run("done", "t1")  # work went on: the kept step lapses everywhere
    assert "Add a tax line" not in run("brief")
    run("share")
    assert json.loads((root / ".relay" / "handoff.link").read_text(encoding="utf-8"))["next_steps"] == []


def test_handoff_refreshes_the_link_and_check_reads_it(home, monkeypatch):
    root = build(home / "proj", {"cart.py": "X = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    run("save", "Cart started")
    result = CliRunner().invoke(app, ["handoff"])
    assert result.exit_code == 0 and (root / ".relay" / "handoff.link").is_file()
    result = CliRunner().invoke(app, ["check", str(root / ".relay" / "handoff.md")])
    assert result.exit_code == 0, result.output
    assert "checking" in result.output and "still matches" in result.output


def test_check_notes_facts_the_sender_marked_stale_without_failing(home, monkeypatch):
    """Product audit 2026-12-18: check exited 1 on identical code because the sender's fact was already stale."""
    root = build(home / "proj", {"cart.py": "TTL = 3600\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    run("fact", "Sessions last one hour", "--file", "cart.py")
    (root / "cart.py").write_text("TTL = 900\n", encoding="utf-8")
    run("update")
    run("share", "--summary", "handing over")
    out = run("check", ".relay/handoff.link")
    assert "note: " in out and "by the sender" in out and "apart from the notes above" in out
    (root / "cart.py").write_text("TTL = 60\n", encoding="utf-8")
    assert "CHECK AGAIN" in run("check", ".relay/handoff.link", code=1)


def test_resume_shows_five_decisions_and_help_hides_plain_types(home, monkeypatch):
    root = build(home / "proj", {"cart.py": "X = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    for i in range(7):
        run("decision", f"choice {i}", "--reason", "because")
    out = run("resume")
    assert "choice 2" in out and "choice 6" in out and "choice 1," not in out
    assert "and 2 older decisions" in out
    from relay import cli
    cli._group_help()
    assert "<bool>" not in run("save", "--help") and "<str>" not in run("save", "--help")


def test_attention_list_puts_changed_facts_before_unconfirmed_notes(home, monkeypatch):
    from relay.dashboard.api import Dashboard
    root = build(home / "proj", {"cart.py": "# TODO unknown items raise KeyError\nTTL = 3600\n",
                                 "ttl.py": "TTL = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    run("fact", "TTL is one", "--file", "ttl.py")
    (root / "ttl.py").write_text("TTL = 2\n", encoding="utf-8")
    run("update")
    kinds = [r["kind"] for r in Dashboard(extra=[root]).inbox()]
    assert "unverified" in kinds and "fact" in kinds
    assert kinds.index("fact") < kinds.index("unverified")
    assert kinds == sorted(kinds, key=lambda k: k == "unverified")


def test_handoff_keeps_the_summary_share_wrote(home, monkeypatch):
    root = build(home / "proj", {"cart.py": "X = 1\n"}, use_git=False)
    monkeypatch.chdir(root)
    run("init")
    run("share", "--summary", "careful summary for the next agent")
    run("save", "Cart started", "--next", "Add tests")
    CliRunner().invoke(app, ["handoff"])
    link = json.loads((root / ".relay" / "handoff.link").read_text(encoding="utf-8"))
    assert link["project_summary"] == "careful summary for the next agent"
    assert link["next_steps"] == ["Add tests"]
