"""Each test here failed before the fix it guards."""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from relay import autopilot
from relay.cli import app
from relay.engine import Relay
from relay.models import Fact


def run(*args):
    return CliRunner().invoke(app, list(args))


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setenv("RELAY_HOME", str(tmp_path / "home"))
    root = tmp_path / "p"
    root.mkdir()
    (root / "a.py").write_text("def f():\n    return 1\n")
    (root / "b.py").write_text("K = 2\n")
    monkeypatch.chdir(root)
    return root


def test_concurrent_writers_lose_nothing(project):
    Relay(project).init("quick")
    code = "import sys\nfrom relay.engine import Relay\nfor i in range(20): Relay(sys.argv[1]).add_fact(f'{sys.argv[2]}-{i}')"
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}
    workers = [subprocess.Popen([sys.executable, "-c", code, str(project), str(w)], env=env) for w in range(4)]
    assert [w.wait(120) for w in workers] == [0, 0, 0, 0]
    assert len(Relay(project).items("fact", Fact)) == 80


def test_damaged_state_is_explained_and_restored(project):
    Relay(project).init("quick")
    Relay(project).add_fact("kept", "a.py")
    saved = run("backup").output.strip()
    copy = project.parent / "copy.db"
    copy.write_bytes(open(saved, "rb").read())
    (project / ".relay" / "state.db").write_bytes(b"garbage" * 200)
    out = run("status")
    assert out.exit_code == 1 and "damaged" in out.output
    assert "Run again with --yes" in run("restore", str(copy)).output
    assert run("restore", str(copy), "--yes").exit_code == 0
    assert "kept" in run("brief").output
    assert run("restore", str(project / "a.py"), "--yes").exit_code == 1


def test_interrupted_init_can_be_retried(project, monkeypatch):
    def stop(self, *args):
        raise KeyboardInterrupt
    with monkeypatch.context() as patch:
        patch.setattr(Relay, "_detect", stop)
        with pytest.raises(KeyboardInterrupt):
            Relay(project).init()
    assert Relay(project).init()["files"] == 2


def test_secrets_are_not_read(project):
    for name in (".netrc", ".npmrc", ".pypirc", "id_ed25519", "credentials.json", "app.keystore", "id_rsa.pub"):
        (project / name).write_text("v")
    assert sorted(Relay(project).snapshot()) == ["a.py", "b.py", "id_rsa.pub"]


def test_link_leaving_the_project_is_ignored(project):
    outside = project.parent / "private.py"
    outside.write_text("# TODO private\n")
    try:
        (project / "link.py").symlink_to(outside)
    except OSError:
        pytest.skip("this system does not allow creating links")
    assert "link.py" not in Relay(project).snapshot()


def test_renames_and_shifted_lines_keep_facts(project):
    relay = Relay(project)
    relay.init("quick")
    relay.add_fact("f returns one", "a.py", 2)
    relay.add_fact("K is two", "b.py")
    (project / "a.py").write_text("# header\ndef f():\n    return 1\n")
    (project / "b.py").rename(project / "c.py")
    packet = relay.update()
    assert packet["doubted"] == [] and packet["renamed"] == ["b.py -> c.py"]
    facts = relay.items("fact", Fact)
    assert (facts[0].source.start, facts[1].source.file) == (3, "c.py")


def test_branch_switch_and_back(project):
    def git(*args):
        subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.com", *args], cwd=project, check=True, capture_output=True)
    git("init", "-q", "-b", "main"); git("add", "-A"); git("commit", "-qm", "one")
    relay = Relay(project)
    relay.init("quick")
    git("checkout", "-qb", "other"); (project / "a.py").write_text("x = 9\n"); git("commit", "-qam", "two")
    assert relay.update()["changed"] == ["a.py"]
    git("checkout", "-q", "main")
    assert relay.update()["changed"] == ["a.py"] and relay.update()["changed"] == []


def test_task_lifecycle_and_superseded_decisions(project):
    Relay(project).init("quick")
    run("task", "first", "--priority", "high")
    run("task", "second", "--after", "t1", "--file", "a.py")
    run("block", "t1", "--reason", "waiting for a key")
    out = run("resume").output
    assert "blocked: waiting for a key" in out and "next: every open task is blocked or waiting" in out
    assert "unverified" in run("done", "t1").output
    assert run("done", "t1").exit_code == 1
    assert "next (first open task): t2 second" in run("resume").output
    assert "done but never tested: t1" in run("verify").output
    run("drop", "t2")
    run("decision", "Use lists", "--reason", "simple", "--at", "a.py:2")
    run("decision", "Use sets", "--reason", "faster", "--supersedes", "d1")
    brief = run("brief").output
    assert "Use sets" in brief and "Use lists" not in brief
    assert "replaced" in run("search", "lists").output
    assert run("decision", "x", "--reason", "y", "--supersedes", "d9").exit_code == 1


def test_check_reports_what_changed_since_the_handoff(project):
    relay = Relay(project)
    relay.init("quick")
    relay.add_fact("f returns one", "a.py")
    run("task", "ship it")
    run("share", "--summary", "s")
    link = project.parent / "received.link"
    link.write_text((project / ".relay" / "handoff.link").read_text())
    assert "differ" not in run("check", str(link)).output
    run("done", "t1", "--tested", "ran it")
    (project / "a.py").unlink()
    out = run("check", str(link)).output
    assert "file deleted" in out and "task already done here" in out and "differ" in out
    from relay.models import FORMAT_VERSION
    assert f'"version": "{FORMAT_VERSION}"' in link.read_text()
    link.write_text(link.read_text().replace(f'"version": "{FORMAT_VERSION}"', '"version": "9.0"'))
    result = run("check", str(link))
    assert result.exit_code == 1 and "not supported" in str(result.output) + str(result.exception)


def test_hooks_are_removed_without_touching_other_lines(project):
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)
    Relay(project).init("quick")
    hook = project / ".git" / "hooks" / "post-commit"
    hook.write_text("#!/bin/sh\necho mine\n")
    autopilot.install_hooks(Relay(project), write=True)
    assert "Run again with --yes" in run("uninstall").output
    assert run("uninstall", "--yes").exit_code == 0
    assert "echo mine" in hook.read_text() and "relay" not in hook.read_text()
    assert not (project / ".git" / "hooks" / "post-merge").exists()


def test_doctor_and_version(project):
    assert "not initialized" in run("doctor").output
    Relay(project).init("quick")
    assert "database integrity" in run("doctor").output
    assert "relay 0.5.0" in run("--version").output
    assert run("hook", "session-start").exit_code == 0


def test_codex_skill_is_previewed_installed_and_not_overwritten(project):
    target = project / ".agents" / "skills" / "relay" / "SKILL.md"
    assert "would write" in run("codex-skill", "--project").output and not target.exists()
    assert "installed" in run("codex-skill", "--project", "--write").output
    assert target.read_text(encoding="utf-8").startswith("---")
    assert "up to date" in run("codex-skill", "--project").output
    target.write_text("mine")
    assert run("codex-skill", "--project", "--write").exit_code == 1 and target.read_text() == "mine"


@pytest.mark.parametrize("path", ["skills/relay/SKILL.md", "codex/relay/SKILL.md"])
def test_both_agents_get_a_skill_named_relay(path):
    """Claude Code is called with /relay and Codex with $relay: the name in the frontmatter is what is typed."""
    text = (Path(__file__).resolve().parents[1] / path).read_text(encoding="utf-8")
    header = text.split("---")[1]
    assert "name: relay" in header.splitlines() and "description:" in header
    assert "$project-relay" not in text
    assert "older than this skill" in text


def test_the_codex_skill_under_its_old_name_is_pointed_out_and_left_alone(project):
    old = project / ".agents" / "skills" / "project-relay" / "SKILL.md"
    old.parent.mkdir(parents=True)
    old.write_text("old skill", encoding="utf-8")
    result = run("codex-skill", "--project", "--write")
    assert result.exit_code == 0 and "old name" in result.output
    assert (project / ".agents" / "skills" / "relay" / "SKILL.md").is_file()
    assert old.read_text(encoding="utf-8") == "old skill"
