# Relay Companion: audit of the existing project

Inspected: `main` at `40f3c32` (Relay 0.4.0), on Windows 11. Branch for this work: `companion`.

## Existing architecture

| Layer | Where | Notes |
|---|---|---|
| Project memory | `src/relay/engine.py`, `models.py`, `services.py` | Facts, tasks, decisions, attempts, checkpoints, history. |
| Coordination | `src/relay/coord.py`, `protocol.py`, `cli_coord.py` | Sessions, advisory claims, conflicts, an ordered event log. |
| Autopilot | `src/relay/autopilot.py` | Foreground file watcher. Writes a heartbeat to `.relay/autopilot.json`; "running" means a heartbeat in the last 15 s. |
| Mesh | `src/relay/mesh.py` | Cross-project links. |
| CLI | `src/relay/cli.py` (Typer) | Python 3.11+, installed as `relay`. |
| Dashboard | `src/relay/dashboard/` | Stdlib HTTP server on 127.0.0.1, per-run token + HttpOnly cookie, Host/Origin checks. Vanilla HTML/CSS/JS, strict CSP (`default-src 'self'`). No build step. |
| Agent integrations | `skills/relay`, `codex/project-relay`, `hooks/hooks.json`, `.claude-plugin/` | Claude Code skill + hooks, Codex skill. |

## Storage

- `.relay/state.db` (SQLite): project memory, including the history events.
- `.relay/coord.db` (SQLite, WAL): sessions, claims, events, conflict resolutions. Lives at the root of the
  repository's main checkout and **does not exist until a session registers**. Readers never create it.
- `.relay/autopilot.json`: autopilot heartbeat and counters.

## Available events

Two real sources exist.

**1. Coordination event log** (`coord.db`, table `events`, ordered by `seq`), 17 types from `protocol.EVENT_TYPES`:
`session_started`, `session_heartbeat`, `session_idle`, `session_resumed`, `session_waiting`, `session_stopped`,
`work_intent_declared`, `resource_claim_acquired`, `resource_claim_released`, `resource_conflict_detected`,
`task_started`, `task_completed`, `checkpoint_created`, `handoff_created`, `handoff_received`,
`verification_completed`, `project_state_updated`.

Being in the enum does not mean Relay emits a type by itself: several are only recorded when an adapter or
`relay event emit` sends them. The companion reacts to a type only when it appears in the log.

**2. Project history** (`state.db`): `initialized`, `files_changed`, `feature_added`, `bug_fixed`, `decision_made`.

## Events the spec asks for that do not exist as events

| Spec event | Reality | What the companion does |
|---|---|---|
| `fact_became_stale` | A fact *status*, computed by the engine. | Derived: the number of stale facts in a snapshot went up. |
| `autopilot_changed` | A heartbeat file. | Derived: `autopilot.status()["running"]` changed between snapshots. |
| `verification_failed` | `verification_completed` exists, with an adapter-defined payload. | "Failed" only when the payload explicitly says so. Otherwise neutral. |
| `handoff_verified` | No such event. | Not mapped. No animation claims a handoff was verified. |
| "Agent paused" | A reported session *status* (`paused`). | Read from the session list. |

## Existing interfaces

- `relay event log --since N --json`: ordered events as JSON lines. Made for adapters.
- `relay session list --json`: sessions, observed status, claims, conflicts.
- `relay autopilot status`, `relay status`, `relay verify --json`.
- Dashboard HTTP API: protected by a per-run token meant for one browser. Not a good integration surface for
  another process.

## Current UI technologies

Dashboard: hand-written HTML/CSS/JS with design tokens in `dashboard/static/tokens.css`. No React, no bundler.
Brand: navy-black `#0B0E14`, cyan `#22D3EE`, blue `#3B82F6`, amber `#F2B45A` (`assets/branding/brand-colors.md`).

## Installation structure

One Python wheel (hatchling, `src/relay`), installed with pipx, uv or a private venv by `install.py`.
Nothing native today. A Tauri app is a separate, optional artifact and must not become a dependency of the wheel.

## Cross-platform limitations

- Relay core is tested in CI on Windows, macOS and Linux.
- A transparent, always-on-top, click-through window is platform-specific. Only Windows 11 is available for
  testing in this work; macOS and Linux behavior is unverified.
- Wayland compositors generally do not let an app position its own window or read the global cursor position,
  both of which a desktop companion needs.

## Integration decision

The companion talks to Relay through a **controlled CLI JSON interface**: the Tauri backend runs the `relay`
executable with a fixed argument vector (no shell, no string concatenation) in the selected project folder.

- Read path: one new read-only command, `relay companion snapshot --since N --json`, which returns in a single
  process the minimal state the pet needs (session statuses, conflict count, task counts, stale-fact count,
  autopilot running flag, new events reduced to type + time + a few whitelisted payload keys). It reuses
  `Coord`, `Relay`, `services` and `autopilot`; it has no storage and no business logic of its own.
- Write path (quick actions): existing commands and services only.
- No new network listener, no second database, no background service.

Rejected: reading the SQLite files from Rust (duplicates the schema and the staleness rules), and calling the
dashboard API (token is per run and browser-bound).

## Integration opportunities

- Dashboard: a "Companion" page serving the same GLB and viewer bundle (same origin, fits the existing CSP).
- `relay companion start|stop|status|doctor` in the existing Typer app.
- Coordination hooks already report `waiting_for_approval` from Claude Code notifications, which maps directly to
  the Waiting animation.
