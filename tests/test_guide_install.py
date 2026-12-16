"""The dashboard guide, relay doctor's installation checks, and install.py."""
import importlib.util
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest
import test_dashboard as base
from typer.testing import CliRunner

from relay import guide
from relay.cli import app
from relay.dashboard.api import Dashboard, project_id

project, run = base.project, base.run
ROOT = Path(__file__).resolve().parents[1]


def load_installer():
    spec = importlib.util.spec_from_file_location("relay_install", ROOT / "install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def slugs(markdown: str) -> set[str]:
    """GitHub's heading anchors: lower case, punctuation dropped, spaces to hyphens."""
    found = set()
    for title in re.findall(r"^#{2,4} (.+)$", markdown, re.M):
        found.add(re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-"))
    return found


# ---------------------------------------------------------------- guide

def test_every_guide_command_is_a_real_relay_command():
    commands = [c for step in guide.STEPS for c in step["run"] if c.startswith("relay ")]
    assert len(commands) > 30
    for command in commands:
        words = shlex.split(command.split("  #")[0])[1:]
        result = CliRunner().invoke(app, [*words, "--help"])
        assert result.exit_code == 0, (command, result.output)


def test_guide_covers_every_section_of_the_skill():
    skill = (ROOT / "skills" / "relay" / "SKILL.md").read_text(encoding="utf-8")
    sections = set(re.findall(r"^## (.+?)\s*$", skill, re.M))
    covered = {step["skill"] for step in guide.STEPS}
    assert sections and sections <= covered, sections - covered
    for phrase in ("/relay save", "/relay handoff", "relay preflight", "relay lessons", "relay why", "relay mesh impact",
                   "relay claim", "relay recover", "relay proof", "relay checkpoint", "relay share"):
        assert any(phrase in c for s in guide.STEPS for c in s["say"] + s["run"]), phrase


def test_guide_works_without_any_project(tmp_path, monkeypatch):
    monkeypatch.setenv("RELAY_HOME", str(tmp_path / "home"))
    found = Dashboard().guide(None)
    assert found["project"] is None and len(found["steps"]) == len(guide.STEPS)
    assert found["progress"] == {"installed": {"done": True, "detail": "You are running Relay now."}}
    assert Dashboard().guide("not-a-project")["project"] is None


def test_guide_progress_reads_real_state(project):
    board = Dashboard()
    pid = project_id(str(project))
    before = board.guide(pid)["progress"]
    assert before["initialized"]["done"] and not before["checkpointed"]["done"] and not before["coordinated"]["done"]
    run("checkpoint", "half way")
    run("attempt", "floats", "--file", "cart.py")
    after = board.guide(pid)["progress"]
    assert after["checkpointed"]["done"] and after["attempted"]["done"]
    assert not (project / ".relay" / "coord.db").exists()  # reading progress creates nothing


# ---------------------------------------------------------------- doctor

def test_doctor_names_a_stale_relay_on_path(project, monkeypatch):
    import relay.cli as cli
    monkeypatch.setattr(cli.shutil, "which", lambda name: "/old/bin/relay" if name == "relay" else None)

    class Old:
        stdout = "relay 0.1.0\n"
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: Old())
    out = CliRunner().invoke(app, ["doctor"]).output
    assert "FIX  relay on PATH is this version (/old/bin/relay)" in out and "relay 0.1.0" in out
    assert "ok   dependencies load" in out and "ok   dashboard files present" in out


def test_doctor_explains_relay_missing_from_path(project, monkeypatch):
    import relay.cli as cli
    monkeypatch.setattr(cli.shutil, "which", lambda name: None)
    out = CliRunner().invoke(app, ["doctor"]).output
    assert "FIX  relay on PATH" in out and "open a new terminal" in out


# ---------------------------------------------------------------- install.py

def test_installer_refuses_an_old_python_with_instructions(monkeypatch, capsys):
    installer = load_installer()
    monkeypatch.setattr(installer.sys, "version_info", (3, 9, 6, "final", 0))
    with pytest.raises(SystemExit):
        installer.check_python()
    out = capsys.readouterr().out
    assert "needs Python 3.11 or newer; this is Python 3.9.6" in out and "#python-is-too-old" in out


def test_installer_explains_known_pip_failures(capsys):
    installer = load_installer()
    real = {
        "ERROR: Package 'project-relay' requires a different Python: 3.10.0 not in '>=3.11'": "python-is-too-old",
        "ERROR: Cannot find command 'git' - do you have 'git' installed and in your PATH?": "git-is-not-found",
        "error: externally-managed-environment": "externally-managed-environment",
    }
    for output, section in real.items():
        with pytest.raises(SystemExit):
            installer.explain(output)
        assert "#" + section in capsys.readouterr().out


def test_every_installer_hint_has_a_section_in_the_guide():
    installer = load_installer()
    anchors = slugs((ROOT / "docs" / "INSTALLATION.md").read_text(encoding="utf-8"))
    used = {section for _, _, section in installer.KNOWN} | {"python-is-too-old", "something-else-failed", "no-venv-module",
                                                              "another-relay-is-in-the-way"}
    assert used <= anchors, used - anchors
    source = (ROOT / "install.py").read_text(encoding="utf-8")
    assert set(re.findall(r'"#?([a-z]+(?:-[a-z]+)+)"\)', source)) <= anchors | {"relay-install"}


def test_installer_dry_run_changes_nothing(tmp_path):
    target = tmp_path / "env"
    done = subprocess.run([sys.executable, str(ROOT / "install.py"), "--method", "venv", "--dir", str(target), "--dry-run"],
                          capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Dry run: nothing was installed." in done.stdout and not target.exists()


def test_installer_parses_on_old_pythons():
    import ast
    source = (ROOT / "install.py").read_text(encoding="utf-8")
    ast.parse(source, feature_version=(3, 6))
    assert "f\"" not in source and "f'" not in source  # f-strings would be fine from 3.6, but keep it plain


def test_wildcards_reach_relay_unexpanded(project, monkeypatch, capsys):
    """On Windows, Click expanded "*" into file names before Relay saw it (--scope "docs/**" failed)."""
    import tomllib

    import relay
    # The entry point checks for a hook outside any project first, then runs cli.run().
    assert tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["scripts"]["relay"] == "relay:main"
    monkeypatch.chdir(project)
    monkeypatch.setattr(sys, "argv", ["relay", "lessons", "*"])
    with pytest.raises(SystemExit) as stop:
        relay.main()  # cli.app() here fails on Windows: "*" becomes every file name
    assert stop.value.code in (0, None), capsys.readouterr()


def test_doctor_says_open_a_new_terminal_when_path_is_already_saved(project, monkeypatch):
    import relay.cli as cli
    monkeypatch.setattr(cli.shutil, "which", lambda name: None)
    monkeypatch.setattr(cli, "_path_saved_but_not_loaded", lambda folder: "Your user PATH")
    out = CliRunner().invoke(app, ["doctor"]).output
    assert "already lists" in out and "close and reopen Claude Code" in out and "SetEnvironmentVariable" not in out


def test_audit_skips_decisions_in_bundled_examples(tmp_path, monkeypatch):
    """Found on Relay's own repository: its examples/demo shop's decisions showed up as Relay's."""
    monkeypatch.setenv("RELAY_HOME", str(tmp_path / "home"))
    root = tmp_path / "app"
    (root / "examples" / "demo" / "docs" / "adr").mkdir(parents=True)
    (root / "examples" / "demo" / "docs" / "adr" / "0001-cents.md").write_text("# Keep prices in cents\n")
    (root / "examples" / "demo" / "shop.py").write_text("# TODO demo only\n")
    (root / "docs" / "adr").mkdir(parents=True)
    (root / "docs" / "adr" / "0001-sqlite.md").write_text("# Store state in SQLite\n")
    (root / "main.py").write_text("# TODO real work\n")
    monkeypatch.chdir(root)
    assert CliRunner().invoke(app, ["init"]).exit_code == 0
    brief = CliRunner().invoke(app, ["brief"]).output
    assert "Store state in SQLite" in brief and "real work" in brief
    assert "cents" not in brief and "demo only" not in brief


def test_coordination_benchmark_measures_real_cases(monkeypatch):
    """A small part of `relay benchmark coordination`, run for real: the full suite takes about two minutes."""
    import tempfile

    from relay import bench_coord
    monkeypatch.setattr(bench_coord, "SCENARIOS", [s for s in bench_coord.SCENARIOS
                                                   if s[0] in ("same file claimed by both", "different ports")])
    bench = bench_coord.Bench(Path(tempfile.mkdtemp(prefix="relay-bench-test-")))
    found = bench_coord.detection(bench, trials=1)
    assert [row["correct"] for row in found["scenarios"]] == [True, True]
    assert (found["true_positives"], found["false_positives"], found["missed"]) == (1, 0, 0)
    root = bench.project("simulated")
    sid = bench.session(root, "check")
    assert bench.json(root, "session", "show", sid)["simulated"] is True
    assert bench_coord.recovery(bench)["exact_match"]
    assert bench_coord.handoff(bench)["correct"]
    assert CliRunner().invoke(app, ["benchmark", "nonsense"]).exit_code != 0


def test_a_hook_outside_any_project_returns_without_loading_relay(tmp_path, monkeypatch):
    """Agent hooks run on every prompt in every project: outside Relay projects they must cost almost nothing."""
    import subprocess
    code = ("import sys, io; sys.argv = ['relay', 'hook', 'prompt']; sys.stdin = io.StringIO('{}');"
            "import relay; relay.main(); print('typer' in sys.modules, 'relay.engine' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True,
                         env={**os.environ, "PYTHONPATH": str(ROOT / "src")}, timeout=60)
    assert out.stdout.split() == ["False", "False"], out.stderr
