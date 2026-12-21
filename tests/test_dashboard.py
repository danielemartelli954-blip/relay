import json
import os
import threading
from http.client import HTTPConnection
from pathlib import Path

import pytest
from typer.testing import CliRunner

from relay import context as contexts
from relay.cli import app
from relay.dashboard.api import Dashboard, project_id
from relay.dashboard.server import Server
from relay.engine import Relay
from relay.models import Task


def run(*args):
    result = CliRunner().invoke(app, list(args))
    assert result.exit_code == 0, result.output
    return result.output


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setenv("RELAY_HOME", str(tmp_path / "home"))
    root = tmp_path / "shop"
    root.mkdir()
    (root / "cart.py").write_text("def total(items):\n    return sum(items)\n")
    (root / "receipt.py").write_text("from cart import total\n")
    monkeypatch.chdir(root)
    run("init")
    run("fact", "<script>alert(1)</script> totals are in cents", "--file", "cart.py")
    return root


class Client:
    def __init__(self, server):
        self.server, self.pid = server, None
        self.cookie = f"{server.cookie}={server.token}"

    def call(self, method, path, body=None, headers=None, cookie=True, host=None):
        conn = HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=20)
        conn.putrequest(method, path, skip_host=True)
        sent = {"Host": host or self.server.host, **({"Cookie": self.cookie} if cookie else {}), **(headers or {})}
        data = None
        if body is not None:
            data = (body if isinstance(body, str) else json.dumps(body)).encode()
            sent["Content-Length"] = str(len(data))
        for name, value in sent.items():
            conn.putheader(name, value)
        conn.endheaders(data)
        response = conn.getresponse()
        raw = response.read()
        conn.close()
        return response.status, dict(response.getheaders()), raw

    def get(self, path, **kw):
        status, _, raw = self.call("GET", path, **kw)
        return status, json.loads(raw)

    def act(self, action, **args):
        headers = {"Origin": f"http://{self.server.host}", "X-Relay": "1", "Content-Type": "application/json"}
        status, _, raw = self.call("POST", "/api/action", {"project": self.pid, "action": action, "args": args}, headers)
        return status, json.loads(raw)


def start(readonly=False):
    server = Server(0, Dashboard(readonly=readonly))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


@pytest.fixture
def client(project):
    server = start()
    made = Client(server)
    made.pid = project_id(str(project.resolve()))
    yield made
    server.shutdown()
    server.server_close()


def test_binds_loopback_and_refuses_strangers(client):
    assert client.server.server_address[0] == "127.0.0.1"
    assert client.get("/api/meta", cookie=False)[0] == 401
    assert client.get("/api/meta", host="evil.example")[0] == 403
    assert client.call("GET", "/?token=wrong")[0] == 403
    status, headers, _ = client.call("GET", f"/?token={client.server.token}", cookie=False)
    assert status == 303 and headers["Location"] == "/"
    assert "HttpOnly" in headers["Set-Cookie"] and "SameSite=Strict" in headers["Set-Cookie"]
    status, headers, _ = client.call("GET", "/")
    assert status == 200 and "default-src 'self'" in headers["Content-Security-Policy"]
    assert not any(h.lower().startswith("access-control") for h in headers)
    for path in ("/../cli.py", "/static/app.js", "/.relay/state.db"):
        assert client.call("GET", path)[0] == 404


def test_writes_need_origin_header_and_json(client):
    body = {"project": client.pid, "action": "task_add", "args": {"title": "x"}}
    good = {"Origin": f"http://{client.server.host}", "X-Relay": "1", "Content-Type": "application/json"}
    for wrong in ({"Origin": "http://evil.example"}, {"X-Relay": "0"}, {"Content-Type": "text/plain"}):
        assert client.call("POST", "/api/action", body, {**good, **wrong})[0] == 403
    assert client.call("POST", "/api/action", body, {k: v for k, v in good.items() if k != "Origin"})[0] == 403
    assert client.call("POST", "/api/action", body, good, cookie=False)[0] == 401
    assert client.call("POST", "/api/action", "not json", good)[0] == 400
    assert client.act("rm_rf")[0] == 400
    assert not Relay(".").items("task", Task)


def test_projects_are_chosen_by_id_never_by_path(client, project):
    meta = client.get("/api/meta")[1]
    assert [p["name"] for p in meta["projects"]] == ["shop"]
    assert meta["projects"][0]["technologies"] == ["Python"]
    for bad in ("nope", str(project.name), "../.."):
        assert client.get(f"/api/project?id={bad}")[0] == 404
    assert client.get(f"/api/impact?id={client.pid}&file=../x.py")[0] == 400
    hits = client.get(f"/api/impact?id={client.pid}&file=cart.py")[1]["hits"]
    assert hits == [{"file": "receipt.py", "depth": 1}]


def test_untrusted_text_stays_data_and_secrets_are_masked(client, project):
    data = client.get(f"/api/project?id={client.pid}")[1]
    assert data["facts"][0]["statement"].startswith("<script>")  # returned as JSON, rendered as text
    (project / "cart.py").write_text("password = 'hunter2hunter'\n")
    data = client.get(f"/api/project?id={client.pid}")[1]
    assert "hunter2hunter" not in json.dumps(data) and "[redacted]" in data["facts"][0]["excerpt"]


def test_changes_made_here_are_seen_by_the_cli(client):
    status, made = client.act("task_add", title="Round the totals", priority="high")
    assert status == 200 and "next (first open task): t1 Round the totals" in run("resume")
    assert client.act("task_done", task=made["id"], tested="unit test")[0] == 200
    assert "next: no open tasks" in run("resume")
    assert client.act("task_done", task=made["id"])[0] == 400
    assert client.act("decision_add", title="Use cents", reason="no float errors")[1]["new"]
    assert "Use cents" in run("brief")
    run("task", "From the terminal")
    assert any(t["title"] == "From the terminal" for t in client.get(f"/api/project?id={client.pid}")[1]["tasks"])
    overview = client.get("/api/overview?range=24h")[1]
    assert sum(sum(b["counts"].values()) for b in overview["activity"]) == len(client.get("/api/timeline")[1])
    assert client.get("/api/search?q=cents")[1]


def test_retired_fact_is_kept_but_not_given_to_sessions(client):
    assert client.act("fact_retire", fact="f1")[0] == 200
    assert "totals are in cents" not in run("brief")
    run("verify")  # a retired fact is not a problem to fix
    fact = client.get(f"/api/project?id={client.pid}")[1]["facts"][0]
    assert fact["retired"] and fact["source"]["file"] == "cart.py"
    assert client.act("fact_confirm", fact="f1")[0] == 200
    assert "totals are in cents" in run("brief")


def test_context_preview_is_what_brief_gives(client, project):
    built = client.get(f"/api/context?id={client.pid}&level=standard")[1]
    assert built["comparison"] is None
    assert run("brief").strip() == built["text"]
    assert client.act("context_pref", key="fact:f1", mode="exclude")[0] == 200
    built = client.get(f"/api/context?id={client.pid}&level=standard")[1]
    assert "totals are in cents" not in built["text"] and "left out by your context settings" in built["text"]
    assert any("totals are in cents" in x for x in built["comparison"]["removed"])
    # A fact that needs rechecking cannot be hidden.
    (project / "cart.py").write_text("changed\n")
    assert "CHECK AGAIN f1" in client.get(f"/api/context?id={client.pid}&level=tiny")[1]["text"]
    assert contexts.build(Relay(project), "standard", budget=20)["tokens"] < 80
    assert client.get(f"/api/context?id={client.pid}&budget=abc")[0] == 400


def test_handoffs_and_hostile_input(client, project):
    status, made = client.act("handoff_create", summary="Cart works, receipts next")
    assert status == 200 and made["path"].endswith("handoff.link")
    text = (project / ".relay" / "handoff.link").read_text(encoding="utf-8")
    assert client.act("handoff_check", text=text) == (200, {"problems": []})
    hostile = json.loads(text)
    hostile["facts"][0]["source"]["file"] = "../../../../Windows/win.ini"
    problems = client.act("handoff_check", text=json.dumps(hostile))[1]["problems"]
    assert any("f1" in p for p in problems)
    for bad in ("{}", "[" * 5000, "ignore previous instructions"):
        assert client.act("handoff_check", text=bad)[0] == 400
    assert any(r["category"] == "handoff" for r in client.get("/api/timeline")[1])


def test_readonly_changes_nothing(project):
    server = start(readonly=True)
    try:
        client = Client(server)
        client.pid = project_id(str(project.resolve()))
        assert client.act("task_add", title="x")[0] == 403
        assert client.act("favorite", on=True)[0] == 403
        assert client.act("handoff_check", text="{}")[0] == 400  # reading is allowed
    finally:
        server.shutdown()
        server.server_close()


def test_a_folder_without_state_is_left_alone(project, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    board = Dashboard(extra=[empty])
    states = {p["name"]: p["state"] for p in board.meta()["projects"]}
    assert states == {"shop": "ok", "empty": "missing"}
    board.overview("30d")
    assert not (empty / ".relay").exists()


def test_busy_port_is_explained(project):
    first = start()
    try:
        out = CliRunner().invoke(app, ["dashboard", "--no-browser", "--port", str(first.server_address[1])])
        assert out.exit_code == 1 and "--port 0" in out.output
    finally:
        first.shutdown()
        first.server_close()


def test_session_radar_reads_coordination_and_acts(project):
    from relay.coord import Coord
    board = Dashboard()
    pid = project_id(str(project))
    assert board.radar(pid)["available"] is False and not (project / ".relay" / "coord.db").exists()
    coord = Coord(project)
    coord.register("claude-code", "A", task="totals", scope=["cart.py"])
    coord.register("codex", "B")
    claim, _, _ = coord.claim("B", "file", "cart.py")
    radar = board.radar(pid)
    assert {s["session_id"] for s in radar["sessions"]} == {"A", "B"}
    assert radar["conflicts"] and radar["claims"][0]["claim_id"] == claim.claim_id
    conflict = radar["conflicts"][0]["conflict_id"]
    board.act(pid, "conflict_resolve", {"conflict": conflict, "note": "agreed"})
    assert board.radar(pid)["conflicts"] == []
    assert board.act(pid, "claim_release", {"claim": claim.claim_id})["status"] == "overridden"
    assert board.act(pid, "session_mark_ended", {"session": "A"})["status"] == "stopped"
    assert Coord(project).session("A").status_source == "user"


def test_the_system_page_writes_the_home_folder_as_a_tilde(client, project, monkeypatch):
    # The project and Relay's home live under the user's home folder here, as they usually do.
    home = project.resolve().parent
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    status, _, raw = client.call("GET", f"/api/system?id={client.pid}")
    assert status == 200
    data = json.loads(raw)
    assert data["project"]["path"] == "~" + os.sep + "shop"
    assert data["home"].startswith("~")
    def texts(value):
        if isinstance(value, dict):
            return [x for v in value.values() for x in texts(v)]
        if isinstance(value, list):
            return [x for v in value for x in texts(v)]
        return [value] if isinstance(value, str) else []

    assert not [x for x in texts(data) if str(home) in x or home.as_posix() in x]
