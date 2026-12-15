# What may be claimed about Relay 0.4.0

Based on the code and tests in this repository at 0.4.0: 89 tests passed and 3 skipped on Windows 11 with Python 3.13
(the skipped tests need permission to create symbolic links). CI runs the same suite on Ubuntu, Windows and macOS
(Intel) with Python 3.11 and 3.13; all six jobs passed for 0.4.0 (run 49671988157). The symlink tests run there.

## Implemented and tested
- Memory and continuity: `init`, `update`, `fact`, `confirm`, `decision`, `task`, `block`, `done`, `drop`, `brief`, `resume`, `search`,
  `share`, `check`, `why`, `impact`, `verify`, `drift`, `backup`, `restore`, `doctor`, `codex-skill`, `uninstall`, `context`,
  `attempt`, `lessons`, `checkpoint` (with the 0.4.0 options), `preflight`, `relay` with no command.
- Several projects: `mesh init/sync/impact/migrate`. Automation: `autopilot run/status/logs/config/install-hooks`.
- Dashboard: every page renders real data in a headless browser test (Chrome, Chromium or Edge, when installed); actions tested through the API.
- Coordination (0.4.0): `sessions`, `session start/show/status/end`, `claim`, `release`, `claims`, `conflicts`, `coordination`,
  `preflight --task/--scope/--session`, `recover`, `proof`, `event emit/log`, `protocol schemas`, `demo coordination`.
  Tested: duplicate registration, stale and unknown status, expiry, release and override, concurrent claims from four processes,
  no false file conflicts across git worktrees, review policy refusal (exit code 3), path traversal, unknown sessions,
  oversized payloads, idempotency, secret masking, damaged state, and two separate processes sharing one state.
- Claude Code hooks: SessionStart and SessionEnd checked once in the product with `claude -p` (0.2). The 0.4.0 coordination hooks
  (`UserPromptSubmit`, `Stop`, `Notification` for permission prompts, `PreCompact`, opt-in `PreToolUse`) are tested with the
  payloads from Claude Code's hooks reference.
- Local operation without network.

## Implemented but not fully tested
- `handoff`, `export`, `digest`, `history`, `status`, `stats`, `benchmark`, `config`, `agents-md`, `share --format svg`, `mesh status`
  (run by hand or covered indirectly). `relay event log --follow` has no automated test.
- The Claude Code coordination hooks have not been run in a real Claude Code session yet.
- Claude Code skill: tried headless with an earlier version of its text; the coordination section has not been tried by an agent.
- Go, Rust and Java: symbol and import parsing tested on small samples only. Dependency conflicts use direct static imports only.

## Experimental
Codex skill, including its coordination steps (never run in Codex). `mesh migrate --write`. Benchmark figures.
The `strict` coordination policy, which denies edits through an opt-in hook.

## Planned
PyPI release, a broader benchmark, a coordination benchmark with real paired sessions, a Codex hooks adapter after checking
Codex's documentation and a real run.

## Unsupported
Mesh for Go, Rust and Java; dynamic imports; signed handoffs; comparing two handoffs; Codex session hooks;
reading or recovering conversation content; locking files by default; Cursor, Windsurf, Gemini or other tools beyond the generic CLI.
