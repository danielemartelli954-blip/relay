# Relay Coordination Protocol 1.0

How sessions working on one project tell each other what they are doing, through Relay. It is local:
one SQLite file per repository, no server, no network. Any tool can take part through the `relay` CLI.

The JSON Schemas are in [protocol/](protocol/) and are checked against the code by the tests
(`relay protocol schemas --write docs/protocol` regenerates them).

## What it is for

Two or more sessions (Claude Code, Codex, a script, a person) change the same repository. Each one
declares what it is doing; Relay compares those declarations and warns about overlaps, with the evidence.
It does not lock files, it does not read conversations, and it does not guess what an agent is doing.

## Where the state lives

- `.relay/coord.db` at the repository's main checkout (the parent of the git common directory). Every
  git worktree of the repository shares it, so sessions in separate worktrees see each other.
- WAL mode; every write is one `BEGIN IMMEDIATE` transaction, so concurrent processes cannot both win
  the same claim (tested with four processes).
- `.relay/coordination.json`: settings (below). The project memory stays in `.relay/state.db`; a damaged
  `coord.db` never touches it.

## Sessions

| Field | Meaning |
|---|---|
| `session_id` | The provider's own id when it has one (Claude Code's hook `session_id`), else `<provider>-<12 hex>` |
| `provider` | `claude-code`, `codex`, `human`, or an adapter's name |
| `simulated` | `true` only for demo sessions; shown as SIMULATED everywhere |
| `worktree`, `git_branch` | Where it works |
| `status` | Last reported: `starting`, `active`, `idle`, `waiting_for_approval`, `paused`, `completed`, `stopped` |
| `status_source` | Who reported it: `provider_event`, `agent_signal`, `heartbeat`, `user`, `relay` |
| `current_task`, `declared_scope` | What it said it is doing, and the paths or globs it may change |
| `last_seen_at`, `last_event` | The latest signal |

**Observed status.** Relay never invents a status. A session that reported nothing for `stale_minutes`
is shown as `stale`, and after `expire_hours` as `unknown`; its reported status is kept beside it.
Only an event (`SessionEnd`, `relay session end`, or a person in the dashboard) makes a session
`stopped` or `completed`. `relay sessions --prune` forgets sessions past `expire_hours`.

## Claims

A claim says "I am working on this" until it is released or expires (`claim_minutes`, default 120;
claiming again renews it).

| Type | Resource | Compared |
|---|---|---|
| `file`, `directory`, `glob` | A path relative to the worktree | Within the same worktree only |
| `service`, `port`, `environment`, `migration` | A name | Across worktrees too (they are shared infrastructure) |
| `module`, `api`, `config` | A name | Within the same worktree |

Paths are refused when absolute, when they contain `..`, or when a link takes them out of the project.
Names allow letters, digits and `._:/@+-`. Only the owner releases a claim; anyone else needs `--force`,
which is recorded as `overridden` with who did it.

## Conflicts

Computed on demand from live claims and declared scopes; never stored as truth.

| Kind | When | Severity |
|---|---|---|
| `exact` | Same file, or same named resource | high |
| `scope` | A path inside another's directory, or a glob that can match the other path | medium (low when only scopes overlap) |
| `dependency` | One claimed file imports the other directly (Relay's static import graph: Python, JavaScript, TypeScript) | medium |
| `shared_resource` | Same named resource of another type, or shared infrastructure across worktrees | high or medium |

Each conflict has an id (stable while the pair stays the same), a confidence, the evidence lines it
rests on, and a suggestion. `relay conflicts --resolve <id> --note "..."` hides it until the claims change.
Separate worktrees editing the same path are not a conflict: git merges them later.

**Policies** (`relay coordination policy <name>`):
- `advisory` (default): warn only.
- `review`: a claim that overlaps at medium or high severity is refused (exit code 3) unless
  `--accept-conflict` is given.
- `strict`: as review, and Claude Code's `PreToolUse` hook (opt-in, see [CLAUDE_CODE.md](CLAUDE_CODE.md))
  denies an `Edit`/`Write` to a file another live session in the same checkout has claimed.

## Events

An append-only log with a sequence number. Types (17):
`session_started`, `session_heartbeat`, `session_idle`, `session_resumed`, `session_waiting`,
`session_stopped`, `work_intent_declared`, `resource_claim_acquired`, `resource_claim_released`,
`resource_conflict_detected`, `task_started`, `task_completed`, `checkpoint_created`, `handoff_created`,
`handoff_received`, `verification_completed`, `project_state_updated`.

Rules: an event about a session needs that session to be registered; the payload is a JSON object of
at most 8000 characters; an `idempotency_key` seen before is ignored (retries are safe); secrets in
text are masked as elsewhere in Relay. Events older than `event_days` (30) are pruned.

## Settings

`relay coordination` shows them; `relay coordination <key> <value>` changes one:
`policy` (advisory), `stale_minutes` (30), `expire_hours` (24), `claim_minutes` (120), `event_days` (30).

## Writing an adapter

An adapter maps a tool's own lifecycle to these calls. It needs nothing but the CLI:

| Moment | Command |
|---|---|
| Start | `relay session start --provider <name> --id <tool's id> --task "..." --scope <path> --json` |
| Declare or change work | `relay preflight --session <id> --task "..." --scope <path>` |
| Before changing a file | `relay claim <path> --session <id> --json` (exit 3 = refused by policy) |
| While working | `relay session status <id> active` (also a heartbeat) |
| Waiting for the user | `relay session status <id> waiting_for_approval` |
| Anything else worth recording | `relay event emit <type> --session <id> --payload '{...}' --idempotency-key <key>` |
| Done with a file | `relay release <claim id> --session <id>` |
| End | `relay session end <id> [--completed]` |
| Read others | `relay sessions --json`, `relay conflicts --json`, `relay event log --since <seq> --json [--follow]` |

[examples/adapters/minimal_adapter.py](../examples/adapters/minimal_adapter.py) does all of this and is
run by the test suite against a real project. The Claude Code adapter is Relay's hook command
(`relay hook <event>`, reading the hook's JSON on stdin); see [AGENT_CAPABILITIES.md](AGENT_CAPABILITIES.md).

## What it does not do

- It does not know what an agent is doing unless the agent or its hooks say so.
- It does not recover a conversation. `relay recover` rebuilds a brief from Relay's records and the
  files as they are now, and says what is uncertain.
- It does not stop edits, except in `strict` policy with the opt-in Claude Code hook.
- It does not merge work, schedule agents, or talk to any network service.
