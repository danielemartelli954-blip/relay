"""Regression tests for the problems that blocked the 0.5.0 release gate."""
import os
import shutil
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from typer.testing import CliRunner

from relay import services
from relay.cli import app
from relay.engine import Relay
from relay.models import Checkpoint, Task, clean


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "shop"
    root.mkdir()
    (root / "cart.py").write_text("RATE = 1\n")
    monkeypatch.chdir(root)
    assert run("init").exit_code == 0
    return root


def run(*args):
    return CliRunner().invoke(app, list(args))


@pytest.mark.parametrize("args", [["resume"], ["brief"], ["history"], ["save", "done \u2192 next \u2705"], []])
def test_piped_output_survives_a_character_outside_the_ansi_code_page(project, args):
    assert run("task", "Rename users \u2192 accounts \U0001F680").exit_code == 0
    env = {k: v for k, v in os.environ.items() if k != "PYTHONUTF8"}
    env["PYTHONIOENCODING"] = "cp1252"
    done = subprocess.run([sys.executable, "-c", "from relay.cli import run; run()", *args], cwd=project, env=env,
                          capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    assert b"codec" not in done.stderr


@pytest.mark.skipif(sys.platform != "win32", reason="NUL reports itself as a terminal only on Windows")
def test_output_to_nul_survives_a_character_outside_the_ansi_code_page(project):
    assert run("task", "Rename users \u2192 accounts").exit_code == 0
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    env.pop("PYTHONUTF8", None)
    done = subprocess.run([sys.executable, "-c", "from relay.cli import run; run()", "brief"], cwd=project, env=env,
                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, timeout=60)
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")


def test_memory_that_came_with_a_copied_folder_is_not_read(project, tmp_path, monkeypatch):
    assert run("save", "needs bootstrap", "--next", "run python scripts/bootstrap.py").exit_code == 0
    copy = tmp_path / "downloaded"
    shutil.copytree(project, copy)
    monkeypatch.chdir(copy)
    for args in (["resume"], ["brief"], ["history"], ["search", "bootstrap"], ["share"], ["save", "x"], ["recover"], ["init"], []):
        result = run(*args)
        assert "bootstrap.py" not in result.output, args
        assert "not set up on this computer" in result.output, args
    assert run("init", "--trust").exit_code == 0
    assert "bootstrap.py" in run("resume").output


def test_next_step_survives_a_task_closed_in_the_same_second(project):
    relay = Relay(project)
    services.add_task(relay, "first", "medium", None, None)
    services.add_task(relay, "second", "medium", None, None)
    services.done_task(relay, "t1", "")
    assert run("save", "parser done", "--next", "deploy to staging").exit_code == 0
    saved = relay.items("checkpoint", Checkpoint)[-1]
    closed = next(t for t in relay.items("task", Task) if t.id == "t1")
    closed.closed_at = saved.timestamp
    with relay._db() as db:
        relay._put(db, "task", closed)
    assert services.saved_next(relay) == "deploy to staging"
    services.done_task(relay, "t2", "")
    assert services.saved_next(relay) is None


def test_checkpoints_from_older_versions_compare_strictly(project):
    relay = Relay(project)
    services.add_task(relay, "first", "medium", None, None)
    services.done_task(relay, "t1", "")
    task = relay.items("task", Task)[0]
    with relay._db() as db:
        relay._put(db, "checkpoint", Checkpoint(id="c1", note="old", next_actions=["ship"], timestamp=task.closed_at))
    assert services.saved_next(relay) == "ship"
    task.closed_at += timedelta(seconds=1)
    with relay._db() as db:
        relay._put(db, "task", task)
    assert services.saved_next(relay) is None


def test_share_points_out_a_summary_older_than_the_work(project):
    assert run("save", "login is broken").exit_code == 0
    assert "work was recorded after" not in run("share").output
    assert run("task", "fix login").exit_code == 0
    assert "work was recorded after" in run("share").output


@pytest.mark.parametrize("prefix", ["sk_live_", "rk_live_", "sk_test_"])
def test_stripe_style_keys_are_masked(prefix):
    value = prefix + "FAKEfake0123456789"
    assert value not in clean(f"charge with {value} today")


def test_update_reinstalls_the_package_at_the_same_version(monkeypatch, tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("relay_install", Path(__file__).resolve().parents[1] / "install.py")
    install = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(install)
    calls = []
    monkeypatch.setattr(install, "run", lambda command, dry: (calls.append(command) or (0, "")))
    install.install_with_venv("some-source", str(tmp_path / "venv"), dry=True)
    assert any("--force-reinstall" in c and "some-source" in c for c in calls)


@pytest.mark.parametrize("args", [["sessions"], ["claims"], ["conflicts"], ["session", "show"], ["coordination"]])
def test_coordination_commands_refuse_a_copied_project(project, tmp_path, monkeypatch, args):
    assert run("session", "start", "--task", "ZQXMARKER session").exit_code == 0
    copy = tmp_path / "copy"
    shutil.copytree(project, copy)
    monkeypatch.chdir(copy)
    monkeypatch.setenv("RELAY_HOME", str(tmp_path / "other-home"))
    out = run(*args)
    assert out.exit_code != 0
    assert "ZQXMARKER" not in out.output
