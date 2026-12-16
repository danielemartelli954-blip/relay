"""Coordination layer. Unit tests call coord directly; simulation tests drive the CLI and the
Claude Code hook entry point with the documented payload shape; the integration tests run two
separate OS processes. No test talks to a real Claude Code or Codex session."""
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path

import pytest
import test_dashboard as base
from typer.testing import CliRunner

from relay import recovery, services
from relay.cli import app
from relay.coord import ConflictRefused, Coord
from relay.engine import Relay
from relay.models import now

project, run = base.project, base.run
SRC = str(Path(__file__).resolve().parents[1] / "src")


def fails(*args, code=1):
    result = CliRunner().invoke(app, list(args))
    assert result.exit_code == code, result.output
    return result.output


def _git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                   check=True, capture_output=True)


def _age(coord, sid, minutes):
    """Pretend a session has been silent for a while."""
    with coord._db() as db:
        s = coord._get(db, sid)
        s.last_seen_at = now() - timedelta(minutes=minutes)
        coord._save(db, s)


# ---------------------------------------------------------------- sessions

def test_session_start_duplicate_heartbeat_and_end(project):
    c = Coord(project)
    s, created = c.register("claude-code", "A", task="auth")
    again, created2 = c.register("claude-code", "A")
    assert created and not created2 and again.current_task == "auth"
    assert len(c.sessions()) == 1
    c.touch("A", "waiting_for_approval", source="provider_event")
    assert c.observed(c.session("A")) == "waiting_for_approval"
    c.end("A", "completed")
    assert c.session("A").status == "completed"
    types = [e.type for e in c.events()]
    assert types[0] == "session_started" and "session_waiting" in types and "session_stopped" in types


def test_silence_is_stale_then_unknown_never_stopped(project):
    c = Coord(project)
    c.register("codex", "B")
    _age(c, "B", 45)
    assert c.observed(c.session("B")) == "stale"
    _age(c, "B", 60 * 25)
    assert c.observed(c.session("B")) == "unknown"
    assert c.session("B").status == "active"  # what was reported is kept; only the observation changes
    assert c.sessions() == [] and len(c.sessions(everything=True)) == 1
    c.register("codex", "B")
    assert "session_resumed" in [e.type for e in c.events()]


def test_prune_forgets_expired_sessions_and_their_claims(project):
    c = Coord(project)
    c.register("codex", "B")
    c.claim("B", "file", "cart.py")
    _age(c, "B", 60 * 30)
    gone = c.prune()
    assert gone["sessions"] == ["B"] and c.claims(everything=True) == []


def test_multiple_providers_and_branches(project):
    _git(project, "init", "-q")
    _git(project, "add", "-A")
    _git(project, "commit", "-qm", "x")
    _git(project, "checkout", "-qb", "feature/auth")
    c = Coord(project)
    c.register("claude-code", "A")
    c.register("human", "H")
    assert {s.provider for s in c.sessions()} == {"claude-code", "human"}
    assert c.session("A").git_branch == "feature/auth"


def test_worktrees_share_one_registry_and_no_false_file_conflicts(project, tmp_path):
    _git(project, "init", "-q")
    _git(project, "add", "-A")
    _git(project, "commit", "-qm", "x")
    other = tmp_path / "wt"
    _git(project, "worktree", "add", "-q", "-b", "other", str(other))
    main, side = Coord(project), Coord(other)
    assert main.root == side.root and main.worktree != side.worktree
    main.register("claude-code", "A")
    side.register("codex", "B")
    main.claim("A", "file", "cart.py")
    _, found, _ = side.claim("B", "file", "cart.py")
    assert found == []  # separate checkouts: no editing conflict
    main.claim("A", "port", "8000")
    _, shared, _ = side.claim("B", "port", "8000")
    assert shared and shared[0].kind == "shared_resource" and not shared[0].same_worktree


# ---------------------------------------------------------------- coordination

def test_identical_directory_glob_and_named_overlaps(project):
    c = Coord(project)
    c.register("a", "A")
    c.register("b", "B")
    c.claim("A", "file", "cart.py")
    _, same, _ = c.claim("B", "file", "cart.py")
    assert same[0].kind == "exact" and same[0].severity == "high" and same[0].evidence
    (project / "pkg").mkdir()
    c.claim("A", "directory", "pkg")
    _, inner, _ = c.claim("B", "glob", "pkg/*.py")
    assert inner and inner[0].kind == "scope"
    c.claim("A", "module", "billing")
    _, mod, _ = c.claim("B", "module", "Billing")
    assert mod[0].kind == "shared_resource"
    c.claim("A", "migration", "0042_users")
    _, mig, _ = c.claim("B", "migration", "0042_users")
    assert mig[0].severity == "high"


def test_dependency_conflict_uses_the_import_graph(project):
    c = Coord(project)
    c.register("a", "A")
    c.register("b", "B")
    graph = lambda f: {"receipt.py"} if f == "cart.py" else set()  # noqa: E731
    c.claim("A", "file", "cart.py", dependents=graph)
    _, found, _ = c.claim("B", "file", "receipt.py", dependents=graph)
    assert found[0].kind == "dependency" and "imports" in found[0].explanation


def test_declared_scope_counts_and_cli_reports_it(project):
    run("session", "start", "--provider", "claude-code", "--id", "A", "--scope", "cart.py")
    run("session", "start", "--provider", "codex", "--id", "B")
    out = run("preflight", "--session", "B", "--task", "Fix totals", "--scope", "cart.py")
    assert "CONFLICT" in out and "Work intent recorded for B" in out
    listing = run("sessions")
    assert "CLAUDE-CODE" in listing and "WARNING" in listing
    data = json.loads(run("sessions", "--json"))
    assert {s["session_id"] for s in data["sessions"]} == {"A", "B"} and data["conflicts"]


def test_expiry_release_override_and_ownership(project):
    c = Coord(project)
    c.register("a", "A")
    c.register("b", "B")
    k, _, _ = c.claim("A", "file", "cart.py", minutes=1)
    with c._db() as db:  # let it run out
        claim = c._active_claims(db)[0]
        claim.expires_at = now() - timedelta(seconds=1)
        db.execute("UPDATE claims SET body = ? WHERE id = ?", (claim.model_dump_json(), claim.claim_id))
    assert c.claims() == []
    k2, _, _ = c.claim("A", "file", "cart.py")
    _, _, renewed = c.claim("A", "file", "cart.py")
    assert renewed
    with pytest.raises(ValueError, match="belongs to session A"):
        c.release(k2.claim_id, "B")
    assert c.release(k2.claim_id, "B", force=True).status == "overridden"
    assert any(e.payload.get("reason") == "overridden" for e in c.events())


def test_review_policy_refuses_until_accepted(project):
    c = Coord(project)
    c.configure("policy", "review")
    c.register("a", "A")
    c.register("b", "B")
    c.claim("A", "file", "cart.py")
    with pytest.raises(ConflictRefused):
        c.claim("B", "file", "cart.py")
    assert len(c.claims()) == 1
    run("session", "start", "--id", "C")
    fails("claim", "cart.py", "--session", "C", code=3)
    run("claim", "cart.py", "--session", "C", "--accept-conflict")


def _grab(args):
    folder, sid = args
    c = Coord(folder)
    try:
        c.claim(sid, "file", "cart.py")
        return "ok"
    except ConflictRefused:
        return "refused"


def test_concurrent_claims_from_separate_processes(project):
    c = Coord(project)
    c.configure("policy", "review")
    for sid in ("A", "B", "C", "D"):
        c.register("p", sid)
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(_grab, [(str(project), s) for s in ("A", "B", "C", "D")]))
    assert results.count("ok") == 1 and results.count("refused") == 3
    assert len(c.claims()) == 1


def test_strict_policy_hook_denies_edits_to_claimed_files_only(project):
    c = Coord(project)
    c.configure("policy", "strict")
    c.register("a", "A")
    c.claim("A", "file", "cart.py", reason="refactor")
    payload = {"session_id": "B", "cwd": str(project), "hook_event_name": "PreToolUse", "tool_name": "Edit",
               "tool_input": {"file_path": str(project / "cart.py")}}
    out = CliRunner().invoke(app, ["hook", "pre-tool-use"], input=json.dumps(payload)).output
    decision = json.loads(out.strip().splitlines()[-1])["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny" and "claimed by session A" in decision["permissionDecisionReason"]
    payload["session_id"] = "A"
    assert CliRunner().invoke(app, ["hook", "pre-tool-use"], input=json.dumps(payload)).output.strip() == ""
    c.configure("policy", "advisory")
    payload["session_id"] = "B"
    assert CliRunner().invoke(app, ["hook", "pre-tool-use"], input=json.dumps(payload)).output.strip() == ""


# ---------------------------------------------------------------- recovery

def test_checkpoint_history_diff_export_delete(project):
    run("checkpoint", "first", "--name", "start", "--objective", "Totals", "--done", "cart", "--test", "pytest: 3 passed")
    (project / "cart.py").write_text("def total(items):\n    return sum(items) * 100\n")
    run("checkpoint", "second", "--milestone")
    diff = json.loads(run("checkpoint", "--diff", "c1", "--diff", "c2"))
    assert diff["changed"] == ["cart.py"]
    exported = json.loads(run("checkpoint", "--export", "c1"))
    assert exported["objective"] == "Totals" and exported["tests"] == ["pytest: 3 passed"]
    fails("checkpoint", "--delete", "c1")
    run("checkpoint", "--delete", "c1", "--yes")
    assert "c1" not in run("checkpoint", "--list") and "c2" in run("checkpoint", "--list")


def test_recover_reports_changes_missing_files_and_doubt(project):
    run("task", "Round the totals", "--file", "cart.py")
    run("checkpoint", "before the change", "--next", "round in total()")
    (project / "cart.py").write_text("def total(items):\n    return round(sum(items))\n")
    (project / "receipt.py").unlink()
    (project / "tax.py").write_text("RATE = 10\n")
    out = run("recover")
    assert "not the previous conversation" in out
    assert "Changed since: cart.py" in out and "Deleted since: receipt.py" in out and "Added since: tax.py" in out
    assert "Open task: t1" in out and "Check again" in out


def test_recover_skips_a_damaged_checkpoint(project):
    run("checkpoint", "good one")
    relay = Relay(project)
    with relay._db() as db:
        db.execute("INSERT INTO items VALUES ('c9', 'checkpoint', '{not json')")
    report = recovery.recover(relay)
    assert report["checkpoint"]["id"] == "c1" and report["damaged_checkpoints"] == ["c9"]
    assert any("could not be read" in u for u in report["uncertain"])


def test_recover_without_any_checkpoint_says_so(project):
    report = recovery.recover(Relay(project))
    assert report["checkpoint"] is None and any("no checkpoint yet" in u for u in report["uncertain"])


def test_after_compaction_the_sessions_own_checkpoint_is_shown(project):
    """Found in a real Claude Code session: the brief after /compact opened on Relay's automatic checkpoint, so the
    note the agent had saved was not shown, and the agent was listed as another session."""
    def hook(event, **data):
        return CliRunner().invoke(app, ["hook", event], input=json.dumps({"session_id": "cc-7", "cwd": str(project),
                                                                          **data})).output
    hook("session-start", source="startup")
    run("checkpoint", "read coord.py", "--next", "read cli_coord.py", "--session", "cc-7")
    hook("pre-compact", trigger="manual")
    out = hook("session-start", source="compact")
    assert "pre_compact" in out and "Last checkpoint written by a session: c1" in out and "Next actions: read cli_coord.py" in out
    assert "Other session: claude-code cc-7" not in out


def test_hooks_register_track_status_checkpoint_and_end(project):
    def hook(event, **data):
        result = CliRunner().invoke(app, ["hook", event], input=json.dumps({"session_id": "cc-1", "cwd": str(project),
                                                                             **data}))
        assert result.exit_code == 0
        return result.output
    out = hook("session-start", source="startup", hook_event_name="SessionStart")
    assert "Relay session id: cc-1" in out
    c = Coord(project)
    assert c.session("cc-1").status_source == "provider_event"
    hook("waiting", hook_event_name="Notification")
    assert c.session("cc-1").status == "waiting_for_approval"
    hook("stop", hook_event_name="Stop")
    assert c.session("cc-1").status == "idle"
    hook("pre-compact", trigger="auto", hook_event_name="PreCompact")
    assert "pre_compact" in run("checkpoint", "--list")
    after = hook("session-start", source="compact", hook_event_name="SessionStart")
    assert "Recovery brief" in after
    hook("session-end", reason="prompt_input_exit", hook_event_name="SessionEnd")
    assert c.session("cc-1").status == "stopped"


def test_proof_of_done_follows_the_evidence(project):
    run("task", "Round the totals", "--file", "cart.py")
    assert "implemented" in run("proof", "t1", "--criterion", "totals are ints")
    run("proof", "t1", "--test", "pytest tests/test_cart.py: 4 passed")
    fails("proof", "t1", "--verified-by", "Dana")
    run("proof", "t1", "--test", "pytest: 4 passed", "--verified-by", "Dana")
    listing = run("proof", "t1")
    assert "[implemented]" in listing and "[tested]" in listing and "[verified]" in listing


# ---------------------------------------------------------------- security

def test_events_from_unknown_sessions_bad_types_and_payloads_are_refused(project):
    c = Coord(project)
    with pytest.raises(ValueError, match="register it first"):
        c.emit("task_started", "ghost")
    with pytest.raises(ValueError, match="unknown event type"):
        c.emit("drop_tables", None)
    with pytest.raises(ValueError, match="too large"):
        c.emit("project_state_updated", None, {"x": "y" * 9000})
    fails("event", "emit", "task_started", "--payload", "[1,2]")
    c.register("a", "A")
    first, dup = c.emit("task_started", "A", {"task": "t1"}, idem="same")
    again, dup2 = c.emit("task_started", "A", {"task": "t1"}, idem="same")
    assert not dup and dup2 and again is None


def test_paths_and_names_are_validated(project):
    c = Coord(project)
    c.register("a", "A")
    for bad in ("../outside.py", "/etc/passwd", "C:/Windows/x", "pkg/../../x"):
        with pytest.raises(ValueError):
            c.claim("A", "file", bad)
    with pytest.raises(ValueError):
        c.claim("A", "service", "api; rm -rf /")
    with pytest.raises(ValueError):
        c.register("a", "bad id with spaces")


def test_symlink_out_of_the_project_is_refused(project, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        os.symlink(outside, project / "link", target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("no permission to create symlinks here")
    c = Coord(project)
    c.register("a", "A")
    with pytest.raises(ValueError, match="leaves the project"):
        c.claim("A", "file", "link/x.py")


def test_secrets_in_declared_work_are_masked(project):
    c = Coord(project)
    s, _ = c.register("a", "A", task="deploy with token=abcd1234secret")
    assert "abcd1234secret" not in s.current_task and "[redacted]" in s.current_task
    event, _ = c.emit("task_started", "A", {"note": "used password=hunter2hunter2", "list": ["token=abcdef123456"]})
    assert "hunter2hunter2" not in json.dumps(event.payload) and "abcdef123456" not in json.dumps(event.payload)


def test_damaged_coordination_state_does_not_touch_memory(project):
    c = Coord(project)
    c.register("a", "A")
    (project / ".relay" / "coord.db").write_bytes(b"not a database at all" * 50)
    for leftover in ("coord.db-wal", "coord.db-shm"):
        (project / ".relay" / leftover).unlink(missing_ok=True)
    with pytest.raises(ValueError, match="project memory is in state.db"):
        Coord(project).sessions()
    assert "totals are in cents" in run("search", "cents")


# ---------------------------------------------------------------- integration: two processes

def test_two_separate_processes_see_the_same_state(project):
    env = {**os.environ, "PYTHONPATH": SRC, "PYTHONIOENCODING": "utf-8"}

    def relay(*args):
        done = subprocess.run([sys.executable, "-m", "relay.cli", *args], cwd=project, env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=120)
        assert done.returncode in (0, 3), done.stderr
        return done.stdout
    relay("session", "start", "--provider", "adapter-one", "--id", "one", "--scope", "cart.py")
    relay("session", "start", "--provider", "adapter-two", "--id", "two")
    relay("claim", "cart.py", "--session", "one")
    out = relay("claim", "cart.py", "--session", "two", "--json")
    assert json.loads(out)["conflicts"][0]["kind"] == "exact"
    seen = json.loads(relay("sessions", "--json"))
    assert {s["session_id"] for s in seen["sessions"]} == {"one", "two"}
    log = relay("event", "log", "--json").splitlines()
    assert [json.loads(x)["seq"] for x in log] == sorted(json.loads(x)["seq"] for x in log)


def test_demo_builds_its_own_folder_and_refuses_others(tmp_path, monkeypatch):
    monkeypatch.setenv("RELAY_HOME", str(tmp_path / "home"))
    target = tmp_path / "demo"
    out = run("demo", "coordination", "--dir", str(target))
    assert "SIMULATED" in out and "CONFLICT" in out and "Recovery brief" in out
    fails("demo", "coordination", "--dir", str(target))
    run("demo", "coordination", "--dir", str(target), "--reset")
    busy = tmp_path / "mine"
    busy.mkdir()
    (busy / "keep.txt").write_text("mine")
    fails("demo", "coordination", "--dir", str(busy), "--reset")
    assert (busy / "keep.txt").exists()


def test_protocol_schemas_cover_every_event_type(tmp_path):
    out = json.loads(run("protocol", "schemas"))
    event_schema = out["schemas"]["coordevent.schema.json"]
    assert set(event_schema["properties"]["type"]["enum"]) == set(out["event_types"])
    run("protocol", "schemas", "--write", str(tmp_path / "s"))
    assert len(list((tmp_path / "s").glob("*.schema.json"))) == 4


def test_services_checkpoint_stays_compatible_with_old_records(project):
    relay = Relay(project)
    with relay._db() as db:
        db.execute("INSERT INTO items VALUES ('c1', 'checkpoint', ?)",
                   (json.dumps({"id": "c1", "timestamp": "2026-12-01T10:00:00Z", "note": "old style"}),))
    report = recovery.recover(relay)
    assert report["checkpoint"]["note"] == "old style"
    assert any("predates file hashes" in u for u in report["uncertain"])
    assert services.checkpoint(relay, "new style").id == "c2"


def test_example_adapter_runs_against_a_real_project(project):
    script = Path(__file__).resolve().parents[1] / "examples" / "adapters" / "minimal_adapter.py"
    env = {**os.environ, "PYTHONPATH": SRC, "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run([sys.executable, str(script), "--provider", "example", "--file", "cart.py"], cwd=project,
                          env=env, capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    c = Coord(project)
    assert c.claims() == [] and [s.status for s in c.sessions(everything=True)] == ["completed"]
    assert "task_started" in [e.type for e in c.events()]


def test_published_schemas_match_the_code():
    folder = Path(__file__).resolve().parents[1] / "docs" / "protocol"
    from relay.protocol import schemas
    for name, schema in schemas().items():
        assert json.loads((folder / name).read_text(encoding="utf-8")) == schema, f"run relay protocol schemas --write docs/protocol ({name})"


def test_memory_commands_and_reads_never_create_coordination_state(project):
    run("task", "Round the totals", "--file", "cart.py")
    run("checkpoint", "plain checkpoint")
    run("proof", "t1", "--criterion", "ints")
    run("recover")
    run("sessions")
    run("claims")
    run("conflicts")
    assert not (project / ".relay" / "coord.db").exists()
    run("session", "start", "--id", "A")
    assert (project / ".relay" / "coord.db").exists()
