"""The companion's read-only view of a project, against the real engine and coordination code."""
import json

import pytest
from typer.testing import CliRunner

from relay import companion, services
from relay.cli import app
from relay.coord import Coord
from relay.engine import Relay


def test_empty_folder_is_neutral_and_nothing_is_created(tmp_path):
    data = companion.snapshot(tmp_path)
    assert not data["initialized"] and data["seq"] == 0 and data["events"] == []
    assert not (tmp_path / ".relay").exists()


def test_sessions_and_events(tmp_path):
    coord = Coord(tmp_path)
    session, _ = coord.register("claude-code")
    first = companion.snapshot(tmp_path)
    assert first["sessions"]["active"] == 1 and first["events"] == [] and first["seq"] > 0

    coord.touch(session.session_id, "waiting_for_approval")
    second = companion.snapshot(tmp_path, since=first["seq"])
    assert second["sessions"]["waiting"] == 1
    assert [e["type"] for e in second["events"]] == ["session_waiting"]
    assert companion.snapshot(tmp_path, since=second["seq"])["events"] == []


def test_conflicts(tmp_path):
    coord = Coord(tmp_path)
    a, _ = coord.register("claude-code")
    b, _ = coord.register("codex")
    coord.claim(a.session_id, "file", "app.py")
    coord.claim(b.session_id, "file", "app.py")
    assert companion.snapshot(tmp_path)["conflicts"] == 1


def test_payloads_never_leave_relay(tmp_path):
    coord = Coord(tmp_path)
    coord.emit("verification_completed", None, {"passed": False, "note": "private detail"})
    data = companion.snapshot(tmp_path, since=0)
    assert data["events"] == [{"seq": 1, "type": "verification_completed", "failed": True}]
    assert "private detail" not in json.dumps(data)


def test_tasks(tmp_path):
    (tmp_path / "main.py").write_text("print('hi')\n", encoding="utf-8")
    relay = Relay(tmp_path)
    relay.init()
    services.add_task(relay, "fix login", "high")
    data = companion.snapshot(tmp_path)
    assert data["initialized"] and "fix login" in data["tasks"]["high"]


def test_cli_json(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(app, ["companion", "snapshot", "--json"])
    assert result.exit_code == 0 and json.loads(result.output)["schema"] == 1


def test_uninstall_keeps_project_memory(tmp_path, monkeypatch):
    home = tmp_path / "cfg"
    home.mkdir()
    (home / "settings.json").write_text("{}", encoding="utf-8")
    project = tmp_path / "proj"
    project.mkdir()
    (project / ".relay").mkdir()
    (project / ".relay" / "state.db").write_bytes(b"keep")
    monkeypatch.setenv("RELAY_COMPANION_HOME", str(home))
    monkeypatch.delenv("RELAY_COMPANION_BIN", raising=False)
    monkeypatch.chdir(project)
    result = CliRunner().invoke(app, ["companion", "uninstall"])
    assert result.exit_code == 0 and not (home / "settings.json").exists()
    assert (project / ".relay" / "state.db").read_bytes() == b"keep"


def test_dashboard_companion_routes_need_the_token(tmp_path, monkeypatch):
    import threading
    import urllib.error
    import urllib.request

    from relay.dashboard.api import Dashboard
    from relay.dashboard.server import Server

    monkeypatch.setenv("RELAY_COMPANION_HOME", str(tmp_path))
    server = Server(0, Dashboard(None, False))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://{server.host}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        for path in ("/api/companion", "/companion-viewer/preview.html"):
            with pytest.raises(urllib.error.HTTPError) as refused:
                opener.open(base + path, timeout=10)
            assert refused.value.code in (401, 404)
        cookie = {"Cookie": f"{server.cookie}={server.token}"}
        reply = opener.open(urllib.request.Request(base + "/api/companion", headers=cookie), timeout=10)
        assert "registered" in json.load(reply)
        with pytest.raises(urllib.error.HTTPError) as outside:
            opener.open(urllib.request.Request(base + "/companion-viewer/../package.json", headers=cookie), timeout=10)
        assert outside.value.code == 404
    finally:
        server.shutdown()
        server.server_close()


def test_the_dashboard_shows_the_settings_folder_without_the_user_name(tmp_path, monkeypatch):
    from pathlib import Path

    from relay import companion
    home = tmp_path / "someone"
    (home / "cfg").mkdir(parents=True)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    monkeypatch.setenv("RELAY_COMPANION_HOME", str(home / "cfg"))
    shown = companion.describe()["settings_dir"]
    assert shown.startswith("~") and "someone" not in shown
