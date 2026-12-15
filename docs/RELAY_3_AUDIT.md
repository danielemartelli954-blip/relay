# Relay 3.0 audit

State of Relay 0.2.0 before the dashboard work. Based on reading the source and running the tests on Windows 11, Python 3.13.

## Baseline
- `pytest`: 32 passed, 1 skipped (symlink test, needs privileges).
- `ruff check .`: 1 import-order finding in `examples/demo/shop/receipt.py` (pre-existing, left as is).

## Architecture
| Module | Role |
|---|---|
| `cli.py` | Typer commands. Also holds part of the business logic (tasks, decisions, verify, brief, resume, search). |
| `engine.py` | `Relay(root)`: SQLite state, snapshot by content hash, facts and their sources, update, backup/restore. |
| `models.py` | Pydantic models, secret masking on text fields. |
| `reports.py` | Handoff, digest, card, impact, drift, benchmark, check of a received handoff. |
| `mesh.py`, `symbols.py`, `why.py`, `autopilot.py` | Cross-project impact, Tree-sitter symbols, line history, file watcher. |

Stack: Python 3.11+, Pydantic, Typer, Rich, Tree-sitter, watchdog, psutil. No frontend, no server, no network code.

## Storage
- Per project: `.relay/state.db` (SQLite, schema 1; tables `files`, `symbols`, `items`), `handoff.link`, `config.json`, `config.toml`, `autopilot.json/.log`. `.relay/.gitignore` is `*`.
- Per machine: `RELAY_HOME/trusted.txt` (default `~/.relay-home`), the projects initialized here.
- `items` holds facts, decisions, tasks and events as JSON, keyed by `kind`. Unknown kinds are ignored, so new kinds need no schema change.

## Feature status
Present and covered by tests: init, update, fact, confirm, task/block/drop/done, decision, brief, resume, search, share, handoff, export, check, digest, history, why, impact, drift, verify, mesh (init/sync/status/impact/migrate), autopilot (run/status/logs/config/install-hooks), status, stats, benchmark, config, agents-md, uninstall, backup, restore, doctor, codex-skill.
Not present: web UI, `context`, `preflight`, inbox, session checkpoints, attempts/lessons, MCP server.

## Agent integrations
- Claude Code: skill (`skills/relay`) and SessionStart/SessionEnd hooks; checked in real sessions during 0.2.0.
- Codex: skill file and installer. **Never run inside Codex.**

## Findings
| Level | Finding | Action |
|---|---|---|
| Critical | none found | |
| High | Codex integration has never been validated. | Keep it labelled "not verified". |
| Medium | Business logic lives inside CLI functions; a second interface would duplicate it. | Extract into `services.py`. |
| Medium | Reads can write: `Relay._db(write=False)` creates `.relay/`, `.gitignore` and tables. | Dashboard checks that `state.db` exists before any read. |
| Medium | `brief`, `resume`, `verify`, `check`, `stats`, `card` hash every file (`snapshot()`). | Never run them on page load. |
| Medium | No history of handoffs: only the latest `handoff.link`. | Record explicit handoffs as `items` of kind `handoff`. |
| Low | Secret masking is a short pattern list; exclusion is by file name. | Documented limitation. |
| Low | Concurrent writers of `mesh.json` / autopilot counters: last one wins. | Unchanged. |
| Low | Only Windows has been run; no static type checker. | Unchanged. |
| Enhancement | No machine-readable output beyond `verify --json`. | The dashboard API returns JSON. |

## Performance
Not re-measured for this audit. Earlier figure from the 0.2.0 audit: mesh takes about 12 s on 7 projects (270 files). Snapshot cost grows with the number and size of files.

## Security, current surface
No listening sockets today. Git is run with `core.fsmonitor=false`; project code is never executed; symlinks leaving the project and secret-named files are skipped. A dashboard adds the first network surface: it needs loopback binding, authentication, Host and Origin checks, CSP, and no client-supplied paths.

## Existing tests
`tests/test_engine.py`, `tests/test_features.py`, `tests/test_reliability.py`: engine, CLI, reliability and security cases.

## Recommended modifications
1. `services.py`: structured functions shared by CLI and dashboard.
2. `relay dashboard`: standard-library HTTP server and a no-build static frontend (no new dependencies, nothing loaded from a CDN).
3. Projects addressed by id from the trusted list only.
4. One context builder used by both `brief` and the Context Inspector, so the preview is what the next session really gets.
