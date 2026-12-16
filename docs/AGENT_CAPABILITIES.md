# Agent capabilities

What each integration does today, and how that was checked. "Tested" means an automated test in this
repository; "verified in the product" means it was run in the real tool.

## Claude Code (plugin hooks in `hooks/hooks.json`)

Event names and payload fields follow the official hooks reference, https://code.claude.com/docs/en/hooks
(checked 2026-12-15).

| Capability | Hook | What Relay does | Status |
|---|---|---|---|
| Session registration | `SessionStart` (startup, resume, clear, compact) | Registers the session with Claude Code's `session_id`; prints the brief, the session id, other live sessions and overlaps | Tested with the documented payload. `SessionStart` + brief verified in the product with `claude -p` in 0.2. Registration, other live sessions and overlaps also run in real headless Claude Code 2.1.334 sessions ([BENCHMARK.md](BENCHMARK.md)) |
| Active | `UserPromptSubmit` | status `active` | Tested with the documented payload. Also run in real headless Claude Code 2.1.334 sessions (BENCHMARK.md) |
| Idle | `Stop` | status `idle` | Tested with the documented payload. Also run in real headless Claude Code 2.1.334 sessions (BENCHMARK.md) |
| Waiting for approval | `Notification` with matcher `permission_prompt` | status `waiting_for_approval` | Tested with the documented payload only: it does not fire in `claude -p`, so not verified in a real session |
| Checkpoint before compaction | `PreCompact` (manual, auto) | Automatic checkpoint, trigger `pre_compact` | Tested with the documented payload. Verified with `/compact` in a real session |
| Recovery after compaction | `SessionStart` with source `compact` | Prints the recovery brief | Tested with the documented payload. Verified with `/compact` in a real session |
| Session end | `SessionEnd` | Updates the state, checkpoints if anything happened, ends the session and releases its claims | Tested with the documented payload. State update verified in the product in 0.2. Also run in real headless Claude Code 2.1.334 sessions (BENCHMARK.md) |
| Deny edits to claimed files | `PreToolUse` matcher `Edit\|Write`, opt-in | Under `strict` policy only, returns `permissionDecision: "deny"` with the reason | Tested with the documented payload; not installed by default |

Hooks run only in projects initialized and trusted on this machine (`relay init`). A hook never calls a
model and never fails the session: errors go to stderr.

## Codex

**Not verified.** Codex has hooks of its own, but Relay does not use them yet, because their event
list and payloads have not been checked against Codex's documentation and a real Codex. What exists:

- The `$project-relay` skill (`relay codex-skill --write`) tells Codex to register with
  `relay session start --provider codex`, declare work, claim files and end the session.
- Without hooks, a Codex session's status is only what it reports. If it stops reporting, Relay shows
  it as `stale`, then `unknown`, never as finished.

## Any other tool

Through the CLI, as described in [RELAY_COORDINATION_PROTOCOL.md](RELAY_COORDINATION_PROTOCOL.md).
The example adapter is tested against a real project; two independent processes registering, claiming
and reading the same state are tested too.

## Not claimed

- No integration reads conversation content.
- No exact recovery of a conversation.
- No support for Cursor, Windsurf, Gemini or other tools beyond the generic CLI.
