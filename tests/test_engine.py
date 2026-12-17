import pytest

from relay.engine import Relay
from relay.models import Fact


@pytest.fixture
def project(tmp_path):
    (tmp_path / "pay.py").write_text("RATE = 1\n\ndef pay():\n    return RATE\n")
    (tmp_path / ".env").write_text("KEY=hidden\n")
    relay = Relay(tmp_path)
    assert relay.init()["files"] == 1
    return tmp_path, relay


def statuses(relay):
    return {f.id: f.status for f in relay.items("fact", Fact)}


def test_nothing_changed_gives_an_empty_packet(project):
    _, relay = project
    assert not any(relay.update().values())


def test_only_the_watched_lines_count_and_doubt_spreads(project):
    root, relay = project
    rate = relay.add_fact("the rate is 1", "pay.py", 1)
    relay.add_fact("pay returns the rate", "pay.py", 3, 4)
    relay.add_fact("invoices use the rate", dependencies=[rate.id])

    (root / "pay.py").write_text("RATE = 2\n\ndef pay():\n    return RATE\n")
    assert relay.update(dry_run=True)["changed"] == ["pay.py"]
    assert statuses(relay)["f1"] == "inferred"

    packet = relay.update()
    assert [d["id"] for d in packet["doubted"]] == ["f1", "f3"]
    assert statuses(relay) == {"f1": "stale", "f2": "inferred", "f3": "stale"}
    assert relay.confirm("f1").status == "user_confirmed"


def test_deleted_source_invalidates(project):
    root, relay = project
    relay.add_fact("pay exists", "pay.py")
    (root / "pay.py").unlink()
    assert relay.update()["deleted"] == ["pay.py"]
    assert statuses(relay) == {"f1": "invalidated"}


def test_refuses_secrets_and_outside_files(project):
    _, relay = project
    for bad in (".env", "../x.py"):
        with pytest.raises(ValueError):
            relay.add_fact("x", bad)


def test_cli_share_writes_the_handoff(project, monkeypatch):
    from typer.testing import CliRunner

    from relay.cli import app

    root, _ = project
    monkeypatch.chdir(root)
    run = lambda *args: CliRunner().invoke(app, list(args))
    assert run("fact", "the rate is 1", "--file", "pay.py", "--start", "1").exit_code == 0
    assert run("task", "add tax", "--priority", "high").exit_code == 0
    assert run("share", "--summary", "a payment script").exit_code == 0
    link = (root / ".relay" / "handoff.link").read_text()
    assert "the rate is 1" in link and "add tax" in link and "hidden" not in link
    (root / "pay.py").write_text("RATE = 9\n")
    assert run("verify").exit_code == 1
    assert run("done", "t9").exit_code == 1


def test_cli_brief_history_stats(project, monkeypatch):
    from typer.testing import CliRunner

    from relay.cli import app

    root, relay = project
    monkeypatch.chdir(root)
    run = lambda *args: CliRunner().invoke(app, list(args))
    relay.add_fact("the rate is 1", "pay.py", 1)
    assert "the rate is 1" not in run("brief", "--level", "tiny").output
    (root / "pay.py").write_text("RATE = 9\n")
    assert "CHECK AGAIN f1" in run("brief", "--level", "tiny").output
    assert "initialized" in run("history").output
    assert "1 files watched" in run("stats").output


def test_reports_card_impact_and_redaction(project, monkeypatch):
    from typer.testing import CliRunner

    from relay.cli import app

    root, relay = project
    monkeypatch.chdir(root)
    (root / "shop.py").write_text("from pay import pay\n")
    run = lambda *args: CliRunner().invoke(app, list(args))
    relay.add_fact("login uses password=hunter22 <b>", "pay.py")
    assert "hunter22" not in relay.items("fact", Fact)[0].statement
    assert run("handoff", "--format", "html").exit_code == 0
    assert "&lt;b&gt;" in (root / ".relay" / "handoff.html").read_text()
    assert run("digest").exit_code == 0
    assert "shop.py" in run("impact", "pay.py").output
    assert run("benchmark").exit_code == 1
    assert run("share", "--summary", "s").exit_code == 0
    assert "not a measured session" in run("benchmark").output
    assert run("share", "--format", "svg").exit_code == 0
    assert "password" not in (root / ".relay" / "card.svg").read_text()
    assert run("uninstall").exit_code == 0 and (root / ".relay").exists()
    assert run("uninstall", "--yes").exit_code == 0 and not (root / ".relay").exists()


def test_hook_only_speaks_for_trusted_projects(project, monkeypatch, tmp_path_factory):
    from typer.testing import CliRunner

    from relay.cli import _trust, app

    root, relay = project
    monkeypatch.chdir(root)
    monkeypatch.setenv("RELAY_HOME", str(tmp_path_factory.mktemp("home")))
    run = lambda *args: CliRunner().invoke(app, list(args))
    from relay import services
    services.add_task(relay, "ship it", "high", None, None)
    assert run("hook", "session-start").output == ""
    _trust(relay.root)
    started = run("hook", "session-start").output
    assert "ship it" in started
    assert "run relay resume, then relay brief" in started  # a real session ignored the skill without this line
    assert run("config", "recent_decisions", "2").exit_code == 0
    (root / "AGENTS.md").write_text("mine\n")
    run("agents-md")
    assert (root / "AGENTS.md").read_text() == "mine\n"
    run("agents-md", "--write"); run("agents-md", "--write")
    text = (root / "AGENTS.md").read_text()
    assert text.startswith("mine") and text.count("<!-- relay -->") == 1


def test_init_proposes_risks_and_decisions_with_evidence(tmp_path):
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "docs" / "adr" / "1.md").write_text("# Use SQLite\n")
    (tmp_path / "a.py").write_text("x = 1  # TODO handle zero\n# DECISION: keep cents as integers\n")
    relay = Relay(tmp_path)
    found = relay.init()
    assert (found["risks"], found["decisions"], found["source_files"], found["modules"]) == (1, 2, 1, 1)
    fact = relay.items("fact", Fact)[0]
    assert (fact.source.file, fact.source.start, fact.confidence) == ("a.py", 1, "low")
    assert "handle zero" in fact.statement


def test_quick_init_proposes_nothing(tmp_path):
    (tmp_path / "a.py").write_text("# TODO x\n")
    assert Relay(tmp_path).init("quick")["risks"] == 0


def test_drift_received_handoff_and_filters(project, monkeypatch):
    from typer.testing import CliRunner

    from relay.cli import app

    root, relay = project
    monkeypatch.chdir(root)
    run = lambda *args: CliRunner().invoke(app, list(args))
    (root / "README.md").write_text("Run `pay.py`, see [docs](docs/gone.md).\n")
    out = run("drift").output
    assert "docs/gone.md" in out and "names pay.py" not in out
    relay.add_fact("rate is 1", "pay.py", 1)
    run("share", "--summary", "s")
    assert run("check", ".relay/handoff.link").exit_code == 0
    (root / "pay.py").write_text("RATE = 5\n")
    assert "CHECK AGAIN f1" in run("check", ".relay/handoff.link").output
    assert "initialized" not in run("history", "--filter", "zzz").output
    assert run("update", "--since=--output=x").exit_code == 1


def test_symbols_impact_and_events(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from relay import reports
    from relay.cli import app

    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "__init__.py").write_text("")
    (tmp_path / "pkg" / "core.py").write_text("def total():\n    return 1\n")
    (tmp_path / "pkg" / "api.py").write_text("from .core import total\n")
    (tmp_path / "main.py").write_text("from pkg import api\n")
    (tmp_path / "a.ts").write_text("export function one() {}\n")
    (tmp_path / "b.ts").write_text("import { one } from './a';\nconst two = () => one();\n")
    relay = Relay(tmp_path)
    relay.init()
    assert reports.impact(relay, "pkg/core.py") == [("pkg/api.py", 1), ("main.py", 2)]
    assert reports.impact(relay, "a.ts") == [("b.ts", 1)]
    (tmp_path / "pkg" / "core.py").write_text("def grand_total():\n    return 1\n")
    assert relay.update()["symbols"] == ["pkg/core.py: +grand_total", "pkg/core.py: -total"]

    monkeypatch.chdir(tmp_path)
    run = lambda *args: CliRunner().invoke(app, list(args))
    run("task", "fix rounding"); run("done", "t1")
    assert "bug_fixed" in run("history").output
    run("share", "--summary", "s")
    out = run("benchmark", "--full", "--verify", "--report", "bench.md").output
    assert "large file" in out and (tmp_path / "bench.md").exists()
    assert run("export").exit_code == 0 and (tmp_path / ".relay" / "handoff.html").exists()


def test_a_decision_is_not_recorded_twice(project, monkeypatch):
    from typer.testing import CliRunner

    from relay.cli import app
    from relay.models import Decision

    root, relay = project
    monkeypatch.chdir(root)
    for title in ("Keep cents", "keep  cents."):
        CliRunner().invoke(app, ["decision", title, "--reason", "r"])
    assert len(relay.items("decision", Decision)) == 1
