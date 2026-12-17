"""CLI for coordination: sessions, work intent, claims, conflicts, recovery, proof, events.

Registered on the main app by relay.cli. Exit codes: 0 done, 1 error, 3 refused by the
coordination policy (review or strict) until the conflict is accepted.
"""
from __future__ import annotations

import json
import os
import time
from datetime import timedelta
from pathlib import Path

import typer

from . import recovery, reports, services
from .coord import POLICIES, ConflictRefused, Coord
from .engine import Relay, find_root, foreign, not_initialized
from .models import Checkpoint, Event, Proof, local, now
from .protocol import EVENT_TYPES, schemas


def _root() -> Path:
    """The Relay project containing the current folder, so coordination works from any subfolder."""
    return find_root(Path.cwd()) or Path.cwd()


def _coord() -> Coord:
    """Coordination state of this project, refused when its memory did not come from this computer."""
    if problem := foreign(_root()):
        raise ValueError(problem)
    return Coord(_root())


def _proj(name: str) -> str:
    """A path named from the current folder, as a path inside the project."""
    root, here = _root().resolve(), Path.cwd().resolve()
    if here == root or any(c in name for c in "*?["):
        return name
    path = (here / name).resolve()
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else name


LIVE = ("starting", "active", "idle", "waiting_for_approval", "paused")


def register(app: typer.Typer, command) -> None:
    session_app = typer.Typer(no_args_is_help=True, help="Register and inspect one session.")
    event_app = typer.Typer(no_args_is_help=True, help="The coordination event log, for adapters.")
    protocol_app = typer.Typer(no_args_is_help=True, help="The Relay Coordination Protocol.")
    demo_app = typer.Typer(no_args_is_help=True, help="Demonstrations on synthetic projects.")
    app.add_typer(session_app, name="session")
    app.add_typer(event_app, name="event")
    app.add_typer(protocol_app, name="protocol")
    app.add_typer(demo_app, name="demo")

    def sub(group, name=None):
        def wrap(fn):
            import functools

            @functools.wraps(fn)
            def run(*args, **kwargs):
                try:
                    return fn(*args, **kwargs)
                except ConflictRefused as refused:
                    _print_conflicts(refused.conflicts)
                    typer.echo(f"relay: {refused}", err=True)
                    raise typer.Exit(3)
                except ValueError as error:
                    typer.echo(f"relay: {error}", err=True)
                    raise typer.Exit(1)
            return group.command(name=name)(run)
        return wrap

    root = sub(app)

    @root
    def sessions(everything: bool = typer.Option(False, "--all", help="Include ended and long-silent sessions"),
                 provider: str = typer.Option(None, help="Only this provider"),
                 prune: bool = typer.Option(False, "--prune", help="Forget sessions silent past expire_hours"),
                 json_out: bool = typer.Option(False, "--json")):
        """Sessions working on this project, with their task, scope, claims and true status."""
        coord = _coord()
        if prune:
            gone = coord.prune()
            typer.echo(f"forgot {len(gone['sessions'])} session(s), {gone['claims']} closed claim(s), "
                       f"{gone['events']} old event(s)")
            return
        found = [s for s in coord.sessions(everything) if provider in (None, s.provider)]
        claims = coord.claims()
        conflicts = coord.conflicts(_dependents(coord))
        if json_out:
            typer.echo(json.dumps({"project_id": coord.project_id, "sessions": [
                {**s.model_dump(mode="json"), "observed_status": coord.observed(s),
                 "claims": [c.model_dump(mode="json") for c in claims if c.session_id == s.session_id]}
                for s in found], "conflicts": [c.model_dump(mode="json") for c in conflicts]}, indent=2))
            return
        typer.echo(f"PROJECT RELAY - SESSIONS ({coord.root.name})")
        if not found:
            typer.echo("\nNo session has registered here. Agents register through their hooks or with "
                       "relay session start.")
        for s in found:
            typer.echo("")
            _session_block(coord, s, [c for c in claims if c.session_id == s.session_id])
        if conflicts:
            typer.echo("\nWARNING")
            for c in conflicts:
                typer.echo(f"  [{c.severity}] {c.explanation} ({' and '.join(c.sessions)}) - relay conflicts")

    @sub(session_app)
    def start(provider: str = typer.Option("human", help="claude-code, codex, human, or your adapter's name"),
              session_id: str = typer.Option(None, "--id", help="The provider's own session id, if it has one"),
              task: str = typer.Option(None, help="What this session is working on"),
              scope: list[str] = typer.Option(None, "--scope", help="Path or glob it will change; repeat"),
              simulated: bool = typer.Option(False, "--simulated", help="Mark it as a test or demo session"),
              json_out: bool = typer.Option(False, "--json")):
        """Register a session (or refresh one that exists)."""
        scope = [_proj(x) for x in scope or []]
        session, created = _coord().register(provider, session_id, task, scope, simulated=simulated)
        if json_out:
            typer.echo(json.dumps({**session.model_dump(mode="json"), "created": created}))
            return
        typer.echo(f"{session.session_id} {'registered' if created else 'refreshed'}")
        typer.echo(f"Pass --session {session.session_id} to later commands, or set RELAY_SESSION={session.session_id}")

    @sub(session_app)
    def show(session_id: str, json_out: bool = typer.Option(False, "--json")):
        """One session: declared work, claims, checkpoints, recent events, conflicts. No conversation content."""
        coord = _coord()
        s = coord.session(session_id)
        claims = coord.claims(everything=True, session_id=session_id)
        events = coord.events(session_id=session_id, limit=10000)[-20:]
        conflicts = [c for c in coord.conflicts(_dependents(coord)) if session_id in c.sessions]
        relay = Relay(s.worktree)
        points = [c for c in (relay.items("checkpoint", Checkpoint) if not foreign(relay.root) and relay.initialized() else [])
                  if c.session_id == session_id]
        if json_out:
            typer.echo(json.dumps({**s.model_dump(mode="json"), "observed_status": coord.observed(s),
                                   "claims": [c.model_dump(mode="json") for c in claims],
                                   "events": [e.model_dump(mode="json") for e in events],
                                   "checkpoints": [c.id for c in points],
                                   "conflicts": [c.model_dump(mode="json") for c in conflicts]}, indent=2))
            return
        _session_block(coord, s, [c for c in claims if c.status == "active"])
        typer.echo(f"  Started: {local(s.started_at):%Y-%m-%d %H:%M}; latest event: {s.last_event or 'none'}")
        for c in points:
            typer.echo(f"  Checkpoint {c.id}: {c.note}")
        for e in events:
            typer.echo(f"  {local(e.timestamp):%H:%M:%S} {e.type} {json.dumps(e.payload)[:120]}")
        for c in conflicts:
            typer.echo(f"  Conflict [{c.severity}] {c.explanation}")

    @sub(session_app)
    def status(session_id: str = typer.Argument(None, help="Defaults to RELAY_SESSION"),
               value: str = typer.Argument(None, help="starting, active, idle, waiting_for_approval, paused"),
               json_out: bool = typer.Option(False, "--json")):
        """Report a heartbeat, optionally with a new status. Without a value it only says 'still here'."""
        allowed = ("starting", "active", "idle", "waiting_for_approval", "paused")
        if value and value not in allowed:
            raise ValueError(f"status is one of {', '.join(allowed)} (end a session with relay session end)")
        coord = _coord()
        s = coord.touch(_sid(session_id), value, source="agent_signal" if value else "heartbeat")
        typer.echo(json.dumps({"session_id": s.session_id, "status": s.status, "observed_status": coord.observed(s)})
                   if json_out else f"{s.session_id} {coord.observed(s)}")

    @sub(session_app)
    def end(session_id: str = typer.Argument(None, help="Defaults to RELAY_SESSION"),
            completed: bool = typer.Option(False, "--completed", help="The work is finished, not just stopped"),
            by_user: bool = typer.Option(False, "--by-user", help="A person marks it ended (recorded as such)")):
        """End a session. Its claims are released."""
        coord = _coord()
        s = coord.end(_sid(session_id), "completed" if completed else "stopped",
                      source="user" if by_user else "agent_signal")
        typer.echo(f"{s.session_id} {s.status}; its claims were released")

    @root
    def claim(resource: str = typer.Argument(..., help="A path or glob, or a name for other types"),
              type: str = typer.Option("file", "--type", help="file, directory, glob, module, api, migration, "
                                       "config, service, port, environment"),
              session: str = typer.Option(None, "--session", help="Defaults to RELAY_SESSION"),
              minutes: int = typer.Option(None, help="How long it lasts unless renewed (default 120)"),
              reason: str = typer.Option("", help="Why"),
              priority: str = typer.Option("normal", help="low, normal or high"),
              accept: bool = typer.Option(False, "--accept-conflict", help="Take it even if it overlaps"),
              json_out: bool = typer.Option(False, "--json")):
        """Tell other sessions you are working on something. Advisory: it warns, it does not lock files."""
        coord = _coord()
        if type in ("file", "directory", "glob"):
            resource = _proj(resource)
        found, conflicts, renewed = coord.claim(_sid(session), type, resource, reason, minutes, priority, accept,
                                                dependents=_dependents(coord))
        if json_out:
            typer.echo(json.dumps({"claim": found.model_dump(mode="json"), "renewed": renewed,
                                   "conflicts": [c.model_dump(mode="json") for c in conflicts]}, indent=2))
            return
        typer.echo(f"{found.claim_id} {'renewed' if renewed else 'claimed'}: {found.type} {found.resource} "
                   f"until {local(found.expires_at):%H:%M}")
        _print_conflicts(conflicts)

    @root
    def release(claim_id: str, session: str = typer.Option(None, "--session", help="Defaults to RELAY_SESSION"),
                force: bool = typer.Option(False, "--force", help="Release another session's claim (logged)")):
        """Give a claim back."""
        sid = session or os.environ.get("RELAY_SESSION")
        found = _coord().release(claim_id, sid, force)
        typer.echo(f"{claim_id} {found.status}")

    @root
    def claims(everything: bool = typer.Option(False, "--all", help="Include released and expired"),
               session: str = typer.Option(None, "--session"), json_out: bool = typer.Option(False, "--json")):
        """Claims held by sessions on this project."""
        found = _coord().claims(everything, session)
        if json_out:
            typer.echo(json.dumps([c.model_dump(mode="json") for c in found], indent=2))
            return
        for c in found:
            typer.echo(f"{c.claim_id} [{c.status}] {c.type} {c.resource} by {c.session_id}, "
                       f"expires {local(c.expires_at):%Y-%m-%d %H:%M}" + (f" - {c.reason}" if c.reason else ""))
        if not found:
            typer.echo("no claims")

    @root
    def conflicts(everything: bool = typer.Option(False, "--all", help="Include resolved ones"),
                  resolve: str = typer.Option(None, "--resolve", help="Mark this conflict id as handled"),
                  note: str = typer.Option("", help="How it was handled"),
                  json_out: bool = typer.Option(False, "--json")):
        """Where live sessions may get in each other's way, with evidence and a suggestion."""
        coord = _coord()
        if resolve:
            coord.resolve(resolve, note or "resolved")
            typer.echo(f"{resolve} marked as handled; it reappears if the claims or scopes change")
            return
        found = coord.conflicts(_dependents(coord), everything)
        if json_out:
            typer.echo(json.dumps([c.model_dump(mode="json") for c in found], indent=2))
            return
        _print_conflicts(found)
        if not found:
            typer.echo("no conflicts between live sessions")

    @root
    def recover(checkpoint_id: str = typer.Option(None, "--from", help="A checkpoint id; default the newest"),
                json_out: bool = typer.Option(False, "--json")):
        """After a crash, a compaction or a break: what is known, what changed since the checkpoint, what is uncertain."""
        relay = Relay(_root())
        if problem := foreign(relay.root) or (not relay.initialized() and not_initialized(Path.cwd())):
            raise ValueError(problem)
        relay.update()
        report = recovery.recover(relay, checkpoint_id, _coord())
        typer.echo(json.dumps(report, indent=2) if json_out else recovery.brief(report))

    @root
    def proof(task: str,
              criterion: list[str] = typer.Option(None, "--criterion", help="An acceptance criterion; repeat"),
              test_required: list[str] = typer.Option(None, "--needs-test", help="A test that should be run"),
              test: list[str] = typer.Option(None, "--test", help="A test that was run and its result; repeat"),
              evidence: list[str] = typer.Option(None, "--evidence", help="Other evidence; repeat"),
              limitation: list[str] = typer.Option(None, "--limitation", help="What is still missing; repeat"),
              file: list[str] = typer.Option(None, "--file", help="A file changed; default the task's files"),
              verified_by: str = typer.Option(None, "--verified-by", help="The person who checked it"),
              json_out: bool = typer.Option(False, "--json")):
        """Record what backs a finished task: implemented, tested or verified. Relay never runs your tests."""
        relay = Relay(_root())
        if problem := foreign(relay.root) or (not relay.initialized() and not_initialized(Path.cwd())):
            raise ValueError(problem)
        if not any([criterion, test, evidence, limitation, verified_by]):
            earlier = [p for p in relay.items("proof", Proof) if p.task == task]
            for p in earlier:
                typer.echo(f"{p.id} {p.timestamp:%Y-%m-%d} [{p.status}] tests: {'; '.join(p.tests_run) or 'none'}"
                           + (f"; limits: {'; '.join(p.limitations)}" if p.limitations else ""))
            if not earlier:
                typer.echo(f"no proof for {task}: add --criterion, --test or --evidence")
            return
        found = services.proof(relay, task, criterion or [], test_required or [], test or [], evidence or [],
                               limitation or [], file or [], verified_by)
        coord = _coord()
        if coord.exists():  # log it only where sessions are coordinating already
            payload = {"task": task, "proof": found.id, "status": found.status}
            try:
                coord.emit("verification_completed", os.environ.get("RELAY_SESSION"), payload)
            except ValueError:
                coord.emit("verification_completed", None, payload)
        if json_out:
            typer.echo(found.model_dump_json(indent=2))
            return
        typer.echo(f"{found.id} {found.status}: {task} {found.objective}")
        if found.status == "implemented":
            typer.echo("No test result was given, so it is recorded as implemented, not tested.")

    @root
    def coordination(key: str = typer.Argument(None, help="policy, stale_minutes, expire_hours, claim_minutes, "
                                               "event_days"),
                     value: str = typer.Argument(None)):
        """Show or change coordination settings. Policies: advisory (warn), review (ask before a conflicting
        claim), strict (also deny edits to claimed files through Claude Code's PreToolUse hook, if installed)."""
        coord = _coord()
        if key:
            if value is None:
                raise ValueError("give a value")
            coord.configure(key, value)
        typer.echo(json.dumps({**coord.settings(), "policies": list(POLICIES), "state": str(coord.dir / "coord.db")},
                              indent=1))

    @sub(event_app)
    def emit(type: str = typer.Argument(..., help="One of the protocol event types"),
             session: str = typer.Option(None, "--session"),
             payload: str = typer.Option("{}", help="A JSON object"),
             key: str = typer.Option(None, "--idempotency-key", help="Same key twice is recorded once"),
             source: str = typer.Option("relay-cli", help="Your adapter's name"),
             evidence: list[str] = typer.Option(None, "--evidence")):
        """Record a protocol event from an adapter."""
        try:
            data = json.loads(payload)
        except ValueError:
            raise ValueError("payload must be JSON")
        if not isinstance(data, dict):
            raise ValueError("payload must be a JSON object")
        event, _ = _coord().emit(type, session, data, source, key, evidence or [])
        typer.echo(json.dumps({"duplicate": True} if event is None else {"duplicate": False, "seq": event.seq,
                                                                       "event_id": event.event_id}))

    @sub(event_app)
    def log(since: int = typer.Option(0, help="Only events after this sequence number"),
            session: str = typer.Option(None, "--session"),
            follow: bool = typer.Option(False, "--follow", help="Keep printing new events (Ctrl+C to stop)"),
            interval: float = typer.Option(2.0, help="Seconds between checks with --follow"),
            json_out: bool = typer.Option(False, "--json")):
        """Events in order. Adapters can subscribe with --since and --follow."""
        coord = _coord()
        while True:
            found = coord.events(since, session)
            for e in found:
                typer.echo(e.model_dump_json() if json_out else
                           f"{e.seq} {local(e.timestamp):%Y-%m-%d %H:%M:%S} {e.type} {e.session_id or '-'} "
                           f"{json.dumps(e.payload)[:140]}")
                since = e.seq
            if not follow:
                return
            time.sleep(max(0.2, interval))

    @sub(protocol_app, 'schemas')
    def schemas_cmd(write: Path = typer.Option(None, "--write", help="Folder to write the JSON Schemas to")):
        """Print or write the protocol's JSON Schemas."""
        found = schemas()
        if write:
            write.mkdir(parents=True, exist_ok=True)
            for name, schema in found.items():
                (write / name).write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
            typer.echo(f"{len(found)} schemas written to {write}")
            return
        typer.echo(json.dumps({"event_types": list(EVENT_TYPES), "schemas": found}, indent=2))

    @sub(demo_app, 'coordination')
    def coordination_demo(folder: Path = typer.Option(None, "--dir", help="Where to build it (default: a new "
                                                      "temporary folder)"),
                          reset: bool = typer.Option(False, "--reset", help="Rebuild a previous demo folder")):
        """Two simulated sessions on a synthetic project: intent, claims, a conflict, a checkpoint, a handoff, recovery."""
        from .demo import run
        run(folder, reset, typer.echo)


def _dependents(coord: Coord):
    """Direct importers from Relay's import graph, when this checkout is initialized."""
    relay = Relay(coord.worktree)
    try:
        if foreign(relay.root) or not relay.initialized():
            return None
    except ValueError:
        return None
    cache: dict[str, set[str]] = {}

    def find(path: str) -> set[str]:
        if path not in cache:
            try:
                cache[path] = {name for name, depth in reports.impact(relay, path) if depth == 1}
            except ValueError:
                cache[path] = set()
        return cache[path]
    return find


def _sid(session: str | None) -> str:
    sid = session or os.environ.get("RELAY_SESSION")
    if not sid:
        raise ValueError("which session? pass --session ID (relay session start prints one) or set RELAY_SESSION")
    return sid


def _ago(delta: timedelta) -> str:
    seconds = int(delta.total_seconds())
    if seconds < 90:
        return f"{seconds} seconds ago"
    if seconds < 5400:
        return f"{seconds // 60} minutes ago"
    if seconds < 172800:
        return f"{seconds // 3600} hours ago"
    return f"{seconds // 86400} days ago"


def _session_block(coord: Coord, s, claims) -> None:
    observed = coord.observed(s)
    label = observed.replace("_", " ").capitalize()
    if observed in ("stale", "unknown"):
        label += f" (no signal; last reported: {s.status.replace('_', ' ')})"
    else:
        label += f" (from {s.status_source.replace('_', ' ')})"
    here = "this checkout" if Path(s.worktree) == coord.worktree else s.worktree
    typer.echo(f"{s.provider.upper()}{' (SIMULATED)' if s.simulated else ''}  {s.session_id}")
    typer.echo(f"  Task: {s.current_task or 'not declared'}")
    typer.echo(f"  Branch: {s.git_branch or 'unknown'}  |  Worktree: {here}")
    typer.echo(f"  Scope: {', '.join(s.declared_scope) or 'not declared'}")
    typer.echo(f"  Status: {label}")
    typer.echo(f"  Last seen: {_ago(now() - s.last_seen_at)}")
    for c in claims:
        typer.echo(f"  Claim {c.claim_id}: {c.type} {c.resource} (until {local(c.expires_at):%H:%M})")


def _print_conflicts(found) -> None:
    for c in found:
        typer.echo(f"\nCONFLICT {c.conflict_id} [{c.severity}, confidence {c.confidence}] {c.explanation}")
        typer.echo(f"  Sessions: {', '.join(c.sessions)}" + ("" if c.same_worktree else " (separate worktrees)"))
        for line in c.evidence:
            typer.echo(f"  Evidence: {line}")
        typer.echo(f"  Suggestion: {c.suggestion}")


# ---------------------------------------------------------------- Claude Code hooks

def hook(event: str, relay: Relay, data: dict) -> None:
    """Coordination part of the Claude Code hooks. Events and fields from code.claude.com/docs/en/hooks."""
    sid = data.get("session_id")
    if not isinstance(sid, str) or not sid:
        return
    coord = Coord(relay.root)
    adapter = "claude-code-hooks"
    caps = ["session-lifecycle", "waiting-status", "pre-compact-checkpoint", "work-claims", "handoff"]
    if event == "session-start":
        source = str(data.get("source", "startup"))
        coord.register("claude-code", sid, status="active", source="provider_event", adapter=adapter,
                       capabilities=caps, event=f"SessionStart:{source}")
        others = [s for s in coord.sessions() if s.session_id != sid and coord.observed(s) in LIVE]
        typer.echo(f"\nRelay session id: {sid}. Before changing shared code, run: relay preflight --session {sid} "
                   f"--task \"...\" --scope <path>; claim with relay claim <path> --session {sid}.")
        for s in others:
            typer.echo(f"Other session: {s.provider} {s.session_id} [{coord.observed(s)}] "
                       f"{s.current_task or 'no task declared'}; scope {', '.join(s.declared_scope) or 'not declared'}")
        for c in coord.conflicts()[:3]:
            typer.echo(f"Coordination warning [{c.severity}]: {c.explanation}")
        if source == "compact":
            report = recovery.recover(relay, coord=coord, me=sid)
            typer.echo("\n" + recovery.brief(report)[:2500])
    elif event == "prompt":
        _touch_or_register(coord, sid, "active", adapter, caps, "UserPromptSubmit")
    elif event == "stop":
        _touch_or_register(coord, sid, "idle", adapter, caps, "Stop")
    elif event == "waiting":
        _touch_or_register(coord, sid, "waiting_for_approval", adapter, caps, "Notification:permission_prompt")
    elif event == "pre-compact":
        relay.update()
        trigger = str(data.get("trigger", "auto"))
        services.checkpoint(relay, f"Before {trigger} compaction", trigger="pre_compact", session_id=sid)
        _touch_or_register(coord, sid, "active", adapter, caps, f"PreCompact:{trigger}")
    elif event == "session-end":
        reason = str(data.get("reason", "other"))
        previous = relay.items("checkpoint", Checkpoint)
        if not previous or len(relay.items("event", Event)) > previous[-1].events:
            services.checkpoint(relay, f"Session ended ({reason})", trigger="session_end", session_id=sid)
        try:
            coord.end(sid, "stopped", source="provider_event", adapter=adapter, event=f"SessionEnd:{reason}")
        except ValueError:
            pass
    elif event == "pre-tool-use":
        _strict_guard(coord, sid, data)


def _touch_or_register(coord: Coord, sid: str, status: str, adapter: str, caps, event: str) -> None:
    try:
        coord.touch(sid, status, source="provider_event", adapter=adapter, event=event)
    except ValueError:
        coord.register("claude-code", sid, status=status, source="provider_event", adapter=adapter,
                       capabilities=caps, event=event)


def _strict_guard(coord: Coord, sid: str, data: dict) -> None:
    """Strict policy only: deny an edit to a file another live session in this checkout has claimed."""
    if coord.settings()["policy"] != "strict":
        return
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict):
        return
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not isinstance(target, str):
        return
    path = Path(target)
    path = (path if path.is_absolute() else Path(data.get("cwd") or coord.cwd) / path).resolve()
    if not path.is_relative_to(coord.worktree):
        return
    name = path.relative_to(coord.worktree).as_posix()
    import fnmatch
    for c in coord.claims():
        if c.session_id == sid or Path(c.worktree) != coord.worktree or c.type not in ("file", "directory", "glob"):
            continue
        hit = (c.type == "file" and c.resource == name) or \
              (c.type == "directory" and name.startswith(c.resource.rstrip("/") + "/")) or \
              (c.type == "glob" and fnmatch.fnmatch(name, c.resource))
        if hit:
            typer.echo(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse", "permissionDecision": "deny",
                "permissionDecisionReason": f"Relay strict policy: {name} is claimed by session {c.session_id} "
                                            f"({c.claim_id}, {c.reason or 'no reason given'}). Coordinate first, or "
                                            f"the user can run: relay release {c.claim_id} --force"}}))
            return


def intent(task: str | None, scope: list[str], session: str | None, json_out: bool) -> dict:
    """Declare work intent, then report overlapping sessions, claims and scopes."""
    coord = _coord()
    sid = _sid(session)
    current = coord.session(sid)
    declared = coord.declare(sid, task or current.current_task or "not described", scope)
    mine = [c for c in coord.conflicts(_dependents(coord)) if sid in c.sessions]
    others = [s for s in coord.sessions() if s.session_id != sid and coord.observed(s) in LIVE]
    if json_out:
        typer.echo(json.dumps({"session": declared.model_dump(mode="json"),
                               "other_sessions": [s.model_dump(mode="json") for s in others],
                               "conflicts": [c.model_dump(mode="json") for c in mine]}, indent=2))
    else:
        typer.echo(f"Work intent recorded for {sid}: {declared.current_task}")
        typer.echo(f"  Scope: {', '.join(declared.declared_scope) or 'not declared'}")
        for s in others:
            typer.echo(f"  Other live session: {s.provider} {s.session_id} [{coord.observed(s)}] "
                       f"{s.current_task or 'no task declared'}; scope {', '.join(s.declared_scope) or 'not declared'}")
        _print_conflicts(mine)
        if not mine:
            typer.echo("  No overlap with other live sessions or claims.")
    return {"conflicts": mine}


def record_checkpoint(found: Checkpoint) -> None:
    """Log a checkpoint in the coordination log, only where sessions are coordinating already."""
    coord = _coord()
    if not coord.exists():
        return
    try:
        coord.emit("checkpoint_created", found.session_id, {"checkpoint": found.id, "note": found.note,
                                                            "trigger": found.trigger})
    except ValueError:
        coord.emit("checkpoint_created", None, {"checkpoint": found.id, "note": found.note, "trigger": found.trigger})
