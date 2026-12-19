"""Relay 3.0 additions: inbox, preflight, attempts, checkpoints, the home screen, and static safety checks."""
import re
from pathlib import Path

import pytest
import test_dashboard as base
from typer.testing import CliRunner

from relay.cli import app
from relay.dashboard.api import project_id
from relay.models import Fact

project, client, run, start, Client = base.project, base.client, base.run, base.start, base.Client

STATIC = Path(__file__).parents[1] / "src" / "relay" / "dashboard" / "static"


def test_relay_alone_shows_the_state_and_creates_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    out = CliRunner().invoke(app, [])
    assert out.exit_code == 0 and "relay init" in out.output
    assert not (tmp_path / ".relay").exists()


def test_home_screen_in_a_project(project):
    run("task", "Round the totals")
    run("checkpoint", "cart done")
    out = run()
    assert "next (first open task): t1 Round the totals" in out and "last save" in out and "cart done" in out


def test_preflight_lists_decisions_failures_importers_and_tests(project):
    (project / "test_receipt.py").write_text("import receipt\n")
    run("decision", "Totals stay in cents", "--reason", "cart.py rounds once")
    run("attempt", "Use floats for totals", "--lesson", "rounding drifted", "--file", "cart.py")
    out = run("preflight", "cart.py")
    assert "d1 Totals stay in cents" in out
    assert "x1 [failed] Use floats for totals: rounding drifted" in out
    assert "receipt.py (depth 1)" in out and "test_receipt.py" in out
    assert "lesson: rounding drifted" in run("lessons", "floats")
    bad = CliRunner().invoke(app, ["preflight", "../outside.py"])
    assert bad.exit_code == 1 and "not found" in bad.output


def test_checkpoint_records_changed_files_since_the_last(project):
    first = run("checkpoint", "start")
    (project / "cart.py").write_text("def total(items):\n    return round(sum(items))\n")
    second = run("checkpoint", "rounded")
    assert "c1 saved" in first and "c2 saved: 1 file(s) changed" in second
    assert "rounded" in run("checkpoint", "--list")


def test_dismissed_inbox_item_is_hidden_not_deleted(client, project):
    (project / "cart.py").write_text("def total(items):\n    return 0\n")
    items = client.get("/api/inbox")[1]
    fact = next(i for i in items if i["kind"] == "fact")
    assert "cart.py changed" in fact["why"]
    assert client.act("inbox_dismiss", key=fact["key"])[0] == 200
    assert all(i["key"] != fact["key"] for i in client.get("/api/inbox")[1])
    kept = [i for i in client.get("/api/inbox?all=1")[1] if i["key"] == fact["key"]]
    assert kept and kept[0]["dismissed"]
    assert any(f["id"] == "f1" for f in client.get(f"/api/project?id={client.pid}")[1]["facts"])
    assert client.act("inbox_restore", key=fact["key"])[0] == 200
    assert any(i["key"] == fact["key"] for i in client.get("/api/inbox")[1])


def test_dashboard_attempts_checkpoints_and_preflight(client):
    assert client.act("attempt_add", approach="Inline the tax", outcome="partial", lesson="slow", files="cart.py")[0] == 200
    assert client.act("checkpoint_add", note="tax half done")[0] == 200
    assert client.act("attempt_add", approach="x", outcome="exploded")[0] == 400
    data = client.get(f"/api/project?id={client.pid}")[1]
    assert data["attempts"][0]["outcome"] == "partial" and data["checkpoints"][0]["note"] == "tax half done"
    pre = client.get(f"/api/preflight?id={client.pid}&target=cart.py")[1]
    assert pre["attempts"][0]["approach"] == "Inline the tax" and ["receipt.py", 1] in pre["dependents"]
    assert client.get(f"/api/preflight?id={client.pid}&target=../../etc/passwd")[0] == 400
    assert "[partial] Inline the tax" in run("lessons")


def test_new_routes_need_the_session_and_readonly_refuses_new_writes(project):
    server = start(readonly=True)
    try:
        c = Client(server)
        c.pid = project_id(str(project.resolve()))
        for path in ("/api/inbox", f"/api/preflight?id={c.pid}&target=cart.py"):
            assert c.get(path, cookie=False)[0] == 401
            assert c.get(path)[0] == 200
        for action, args in (("attempt_add", {"approach": "x"}), ("checkpoint_add", {"note": "x"}),
                             ("inbox_dismiss", {"key": "k"})):
            assert c.act(action, **args)[0] == 403
    finally:
        server.shutdown()


def test_frontend_never_writes_html_and_controls_are_labelled():
    for name in ("app.js", "views.js", "ui.js"):
        code = (STATIC / name).read_text(encoding="utf-8")
        assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(|new Function", code), name
    views = (STATIC / "views.js").read_text(encoding="utf-8")
    # Every free-standing form control carries an accessible name (date inputs sit inside a <label>).
    for tag in re.findall(r'h\("(?:input|select)", \{[^}]*\}', views):
        assert "aria-label" in tag or 'type: "date"' in tag, tag
    page = (STATIC / "index.html").read_text(encoding="utf-8")
    assert '<html lang="en"' in page and "http" not in page.split("<body")[1]
    css = (STATIC / "app.css").read_text(encoding="utf-8") + (STATIC / "tokens.css").read_text(encoding="utf-8")
    assert "prefers-reduced-motion" in css and "focus-visible" in css


def test_system_insights_and_mesh_report_real_state(client, project):
    run("task", "Ship it")
    run("attempt", "Try A", "--outcome", "worked")
    system = client.get(f"/api/system?id={client.pid}")[1]
    texts = [c["text"] for c in system["checks"]]
    assert "shop: database integrity" in texts and system["project"]["name"] == "shop"
    codex = next(i for i in system["integrations"] if i["name"] == "Codex")
    assert "Not tested live" in codex["note"]
    row = client.get("/api/insights")[1][0]
    assert row["tasks_open"] == 1 and row["attempts"]["worked"] == 1 and row["facts_total"] == 1
    assert client.get("/api/mesh")[1] == []  # no mesh was made: nothing is invented
    assert client.get("/api/system", cookie=False)[0] == 401


def test_mesh_file_is_untrusted_data(client, project):
    mesh = project.parent / ".relay-mesh"
    mesh.mkdir()
    (mesh / "mesh.json").write_text('{"projects": ["other"], "uses": [], "signatures": {}}')
    assert client.get("/api/mesh")[1] == []  # does not list this project: ignored
    (mesh / "mesh.json").write_text('{"projects": ["shop", "lib"], "uses": "<script>", "signatures": []}')
    status, body = client.get("/api/mesh")
    assert status == 200 and "not readable" in body[0]["error"]
    (mesh / "mesh.json").write_text('{"projects": ["shop", "lib"], "signatures": {}, "uses": ['
                                    '{"user": "shop", "file": "a.py", "line": 1, "target": "lib", "target_file": "b.py", "symbol": "f"},'
                                    '{"user": "evil", "file": "a.py", "line": 1, "target": "lib", "target_file": "b.py", "symbol": "f"}]}')
    assert [u["user"] for u in client.get("/api/mesh")[1][0]["uses"]] == ["shop"]


def test_unknown_actions_and_symlink_escapes_are_refused(client, project, tmp_path):
    for name in ("update; rm -rf /", "__init__", "_db", "act"):
        assert client.act(name)[0] == 400
    outside = tmp_path / "secret.py"
    outside.write_text("x = 1\n")
    try:
        (project / "link.py").symlink_to(outside)
    except OSError:
        pytest.skip("symlinks need extra rights on this system")
    assert client.get(f"/api/preflight?id={client.pid}&target=link.py")[0] == 400
    assert CliRunner().invoke(app, ["preflight", "link.py"]).exit_code == 1


def test_end_to_end_through_the_api(project):
    """The spec's walkthrough, at the HTTP API level (no browser automation here)."""
    run("decision", "Totals stay in cents", "--reason", "rounding")
    run("task", "Show item count")
    server = start()  # 2. start the dashboard
    pid = project_id(str(project.resolve()))
    try:
        c = Client(server)
        c.pid = pid
        assert c.get("/api/overview?range=7d")[0] == 200                         # 3 overview
        data = c.get(f"/api/project?id={pid}")[1]                                # 4-6 project, memory, fact
        assert data["facts"][0]["source"]["file"] == "cart.py" and data["facts"][0]["excerpt"]
        ctx = c.get(f"/api/context?id={pid}&level=standard")[1]                  # 7-8 context preview
        assert "Show item count" in ctx["text"]
        assert c.act("handoff_create", summary="Cart works")[0] == 200            # 9 handoff
        assert any(r["category"] == "handoff" for r in c.get("/api/timeline")[1])  # 10 history
        assert c.get(f"/api/impact?id={pid}&file=cart.py")[1]["hits"][0]["file"] == "receipt.py"  # 11 impact
        assert c.get("/api/mesh")[0] == 200                                       # 12 mesh (none here)
        assert c.get(f"/api/system?id={pid}")[1]["project"]["autopilot"]["running"] is False  # 13 autopilot
        assert c.get("/api/insights")[1][0]["tasks_open"] == 1                    # 14 insights
        assert c.act("task_done", task="t1", tested="clicked through")[0] == 200  # 15 change a task
        assert "t1" not in run("resume").split("next:")[-1]                       # 16 CLI sees it
    finally:
        server.shutdown()                                                         # 17 close
        server.server_close()
    again = start()                                                               # 18 reopen
    try:
        c = Client(again)
        task = next(t for t in c.get(f"/api/project?id={pid}")[1]["tasks"] if t["id"] == "t1")
        assert task["state"] == "done" and task["tested"] == "clicked through"     # 19 persisted
    finally:
        again.shutdown()


def test_inbox_lists_conflicts_unverified_failures_and_drift(client, project):
    run("task", "Old plan")
    run("task", "New plan", "--after", "t1")
    run("drop", "t1")
    (project / "README.md").write_text("Call `vanished()` to start.\n")
    run("fact", "nobody checked this")  # inferred, no source
    (project / ".relay" / "autopilot.json").write_text('{"last_error": "10:00:00 ERROR update failed: disk full"}')
    kinds = {i["kind"]: i for i in client.get("/api/inbox")[1]}
    assert "can never start" in kinds["conflict"]["why"]
    assert kinds["unverified"]["title"] == "nobody checked this"
    assert "disk full" in kinds["failed update"]["title"]
    assert "drift" not in kinds  # needs a full scan
    assert any(i["kind"] == "drift" and "vanished" in i["title"] for i in client.get("/api/inbox?scan=1")[1])


def test_fact_edit_keeps_source_and_old_wording(client):
    assert client.act("fact_edit", fact="f1", statement="Totals are integer cents")[0] == 200
    fact = client.get(f"/api/project?id={client.pid}")[1]["facts"][0]
    assert fact["statement"] == "Totals are integer cents" and fact["source"]["file"] == "cart.py"
    assert fact["status"] == "user_confirmed"
    assert any("was \"<script>" in r["text"] for r in client.get("/api/timeline")[1])
    assert client.act("fact_edit", fact="f1", statement="  ")[0] == 400


def test_received_handoff_is_kept_previewed_then_imported_without_facts(client, project, tmp_path):
    run("task", "Send receipts")
    run("decision", "Use cents", "--reason", "no float drift")
    run("share", "--summary", "Shop state")
    text = (project / ".relay" / "handoff.link").read_text(encoding="utf-8")
    other = tmp_path / "other"
    other.mkdir()
    (other / "cart.py").write_text("x = 1\n")
    import os
    here = os.getcwd()
    os.chdir(other)
    try:
        run("init")
    finally:
        os.chdir(here)
    board = base.Dashboard(extra=[other])
    oid = project_id(str(other.resolve()))
    name = board.act(oid, "handoff_receive", {"text": text})["name"]
    assert any(i["kind"] == "handoff" for i in board.inbox())
    preview = board.act(oid, "handoff_import", {"name": name})["items"]
    assert "task: Send receipts [medium]" in preview and any(p.startswith("decision: Use cents") for p in preview)
    assert not base.Relay(other).items("task", base.Task)  # a preview writes nothing
    board.act(oid, "handoff_import", {"name": name, "write": True})
    relay = base.Relay(other)
    assert [t.title for t in relay.items("task", base.Task)] == ["Send receipts"]
    assert len(relay.items("fact", Fact)) == 0  # facts are never imported
    assert board.act(oid, "handoff_import", {"name": name})["items"] == []  # nothing twice
    for bad in ("../state.db", "x.link", ".hidden.link", "a/b.link"):
        with pytest.raises(ValueError):
            board.act(oid, "handoff_import", {"name": bad})
    with pytest.raises(ValueError):
        board.act(oid, "handoff_receive", {"text": "<script>not a handoff</script>"})


def test_menu_runs_the_chosen_action(project, monkeypatch):
    import relay.cli as cli
    run("task", "Ship it")
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True, raising=False)
    monkeypatch.setattr(cli.sys.stdout, "isatty", lambda: True, raising=False)
    answers = iter(["4", "menu checkpoint"])
    monkeypatch.setattr(cli.typer, "prompt", lambda *a, **k: next(answers))
    cli._menu()
    assert "menu checkpoint" in run("checkpoint", "--list")
    for choice in ("2", "7", "9", ""):
        answers = iter([choice])
        cli._menu()
