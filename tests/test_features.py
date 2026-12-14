import subprocess
import threading
import time

from typer.testing import CliRunner

from relay import autopilot, symbols
from relay.cli import app
from relay.engine import Relay
from relay.mesh import Mesh


def run(*args):
    return CliRunner().invoke(app, list(args))


def git(root, *args):
    subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.com", *args], cwd=root, check=True, capture_output=True)


def test_why_joins_history_decisions_and_tests(tmp_path, monkeypatch):
    git(tmp_path, "init", "-q")
    (tmp_path / "auth.py").write_text("MODE = 'sessions'\n")
    (tmp_path / "test_auth.py").write_text("import auth\n")
    git(tmp_path, "add", "-A"); git(tmp_path, "commit", "-qm", "Start with sessions")
    (tmp_path / "auth.py").write_text("MODE = 'jwt'\n")
    git(tmp_path, "commit", "-qam", "BREAKING: move to JWT")
    Relay(tmp_path).init("quick")
    monkeypatch.chdir(tmp_path)
    assert "No recorded decision" in run("why", "auth.py:1").output
    run("decision", "Use JWT", "--reason", "stateless scaling", "--alternative", "OAuth2", "--at", "auth.py:1")
    out = run("why", "auth.py:1").output
    for part in ("Use JWT", "stateless scaling", "OAuth2", "Start with sessions", "Marked BREAKING", "test_auth.py"):
        assert part in out
    assert (tmp_path / ".relay" / "reports" / "why-auth.py-1.md").exists()
    assert run("why", "../x.py:1").exit_code == 1 and run("why", "auth.py:99").exit_code == 1


def test_mesh_finds_who_breaks(tmp_path, monkeypatch):
    for folder in ("shared-utils/shared_utils", "api", "web", "libjs"):
        (tmp_path / folder).mkdir(parents=True)
    utils = tmp_path / "shared-utils" / "shared_utils" / "validation.py"
    utils.write_text("def validate_email(email):\n    return '@' in email\n\ndef slug(x):\n    return x\n")
    (tmp_path / "shared-utils" / "shared_utils" / "dataclasses.py").write_text("def dataclass():\n    pass\n")
    (tmp_path / "api" / "service.py").write_text("from shared_utils.validation import validate_email\nfrom dataclasses import dataclass\n")
    (tmp_path / "libjs" / "date.ts").write_text("export function formatDate(d: string) {\n  return d;\n}\n")
    (tmp_path / "web" / "page.ts").write_text("import { formatDate } from '../libjs/date';\n")
    monkeypatch.chdir(tmp_path)
    out = run("mesh", "init").output
    assert "dataclass" not in out
    assert "api uses shared-utils: validate_email" in out and "web uses libjs: formatDate" in out
    utils.write_text("def validate_email(email, strict=False):\n    return '@' in email\n")
    changes = {c["symbol"]: c for c in Mesh(tmp_path).impact("shared-utils")}
    assert changes["validate_email"]["change"] == "signature changed"
    assert changes["validate_email"]["users"][0]["file"] == "service.py"
    assert changes["slug"]["change"] == "removed" and not changes["slug"]["users"]
    assert "check api/service.py:1" in run("mesh", "impact", "shared-utils").output
    (tmp_path / "libjs" / "date.ts").write_text("export function formatDate(d: string) {\n  return d.trim();\n}\n")
    assert Mesh(tmp_path).impact("libjs")[0]["change"] == "body changed"
    assert run("mesh", "impact", "nope").exit_code == 1


def test_autopilot_updates_watches_and_installs_hooks(tmp_path, monkeypatch):
    git(tmp_path, "init", "-q")
    (tmp_path / "a.py").write_text("x = 1\n")
    relay = Relay(tmp_path)
    relay.init("quick")
    relay.add_fact("x is one", "a.py")
    monkeypatch.chdir(tmp_path)
    stop = threading.Event()
    seen = []
    worker = threading.Thread(target=autopilot.watch, args=(relay, 0.2, stop, seen.append))
    worker.start()
    time.sleep(1)
    (tmp_path / "a.py").write_text("x = 2\n")
    for _ in range(100):
        if seen:
            break
        time.sleep(0.1)
    running = autopilot.status(relay)["running"]
    stop.set(); worker.join(10)
    assert running and "1 modified" in seen[0] and "1 facts to check" in seen[0]
    assert not autopilot.status(relay)["running"]
    assert "changed lately: a.py" in run("brief").output
    assert "1 modified" in run("autopilot", "logs").output

    hook = tmp_path / ".git" / "hooks" / "post-commit"
    hook.write_text("#!/bin/sh\necho mine\n")
    assert "Preview only" in run("autopilot", "install-hooks").output
    assert "relay" not in hook.read_text()
    run("autopilot", "install-hooks", "--write"); run("autopilot", "install-hooks", "--write")
    text = hook.read_text()
    assert "echo mine" in text and text.count("# relay") == 1


def test_mesh_renames_module_imports_and_tests(tmp_path, monkeypatch):
    for folder in ("lib/lib", "app"):
        (tmp_path / folder).mkdir(parents=True)
    core = tmp_path / "lib" / "lib" / "core.py"
    core.write_text("def fmt(x):\n    return str(x)\n")
    (tmp_path / "app" / "use.py").write_text("from lib import core as c\n\nprint(c.fmt(1), 'fmt')  # fmt\nother.fmt(fmt=2)\n")
    (tmp_path / "app" / "test_use.py").write_text("import use\n")
    monkeypatch.chdir(tmp_path)
    assert "app uses lib: fmt" in run("mesh", "init").output
    core.write_text("def format_value(x):\n    return str(x)\n")
    change = Mesh(tmp_path).impact("lib")[0]
    assert (change["change"], change["renamed_to"], change["risk"]) == ("renamed", "format_value", "high")
    assert change["tests"] == ["app/test_use.py"]
    use = tmp_path / "app" / "use.py"
    assert "Preview only" in run("mesh", "migrate", "lib").output and "c.fmt(1)" in use.read_text()
    run("mesh", "migrate", "lib", "--write")
    assert "c.format_value(1), 'fmt')  # fmt\nother.fmt(fmt=2)" in use.read_text()


def test_autopilot_config_and_handoff(tmp_path, monkeypatch):
    (tmp_path / "a.py").write_text("x = 1\n")
    relay = Relay(tmp_path)
    relay.init("quick")
    monkeypatch.chdir(tmp_path)
    run("share", "--summary", "keep this summary")
    (tmp_path / "a.py").write_text("x = 2\n")
    assert "handoff rewritten" in autopilot.process(relay)
    assert "keep this summary" in (relay.dir / "handoff.link").read_text()
    assert "config.toml" in run("autopilot", "config").output
    (relay.dir / "config.toml").write_text("[autopilot]\nenabled = false\n")
    (tmp_path / "a.py").write_text("x = 3\n")
    assert autopilot.process(relay) is None
    assert run("autopilot", "run").exit_code == 1
    assert "handoffs rewritten: 1" in run("autopilot", "status").output


def test_go_rust_java_symbols_and_imports():
    sources = {
        "pkg/store/db.go": "package store\ntype DB struct{}\nfunc Open() {}\n",
        "main.go": 'package main\nimport "example.com/app/pkg/store"\nfunc main() {}\n',
        "src/money.rs": "pub struct Money;\npub fn add() {}\n",
        "src/main.rs": "mod money;\nuse crate::money::Money;\nfn main() {}\n",
        "src/main/java/a/Cart.java": "package a; public class Cart { int total() { return 0; } }",
        "src/main/java/b/App.java": "package b; import a.Cart; class App {}",
    }
    assert symbols.parse("pkg/store/db.go", sources["pkg/store/db.go"])[0] == ["DB", "Open"]
    assert symbols.parse("src/money.rs", sources["src/money.rs"])[0] == ["Money", "add"]
    links = symbols.graph(sources)
    assert links["main.go"] == {"pkg/store/db.go"}
    assert links["src/main.rs"] == {"src/money.rs"}
    assert links["src/main/java/b/App.java"] == {"src/main/java/a/Cart.java"}


def test_why_confidence_and_drift_functions(tmp_path, monkeypatch):
    (tmp_path / "a.py").write_text("def real():\n    return 1\n")
    (tmp_path / "README.md").write_text("Call `real()` and `gone()`.\n")
    Relay(tmp_path).init("quick")
    monkeypatch.chdir(tmp_path)
    assert "nothing recorded" in run("why", "a.py:1").output
    run("decision", "Keep it", "--reason", "simple", "--at", "a.py:1")
    assert "Evidence: recorded" in run("why", "a.py:1").output
    (tmp_path / "a.py").write_text("def real(x):\n    return x\n")
    assert "code changed since" in run("why", "a.py:1").output
    out = run("drift").output
    assert "gone()" in out and "real()" not in out


def test_markers_inside_strings_are_not_notes(tmp_path):
    (tmp_path / "a.py").write_text('sample = "# TODO fake"\nother = "# DECISION: fake"\nx = 1  # TODO real one\n')
    result = Relay(tmp_path).init("standard")
    assert (result["risks"], result["decisions"]) == (1, 0)
