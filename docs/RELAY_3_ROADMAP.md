# Roadmap after 0.4.0

What is done, what is next, and what Relay will not do. Each "next" item says what would show it works.

## Done in 0.4.0

- Session registry with reported status and its source; stale and unknown instead of guessed states.
- Work intent, advisory claims with expiry and logged overrides, conflicts with evidence (same file,
  nested paths, glob scope, direct imports, shared resources), worktree awareness.
- Policies advisory, review and strict; the strict edit guard as an opt-in Claude Code hook.
- Structured checkpoints, `relay recover`, `relay proof`.
- Event log with idempotency, JSON Schemas, an example adapter, `relay demo coordination`.
- Dashboard Sessions page.

## Next

| Item | Done when |
|---|---|
| Run the coordination hooks in a real Claude Code session | Two real sessions on one repository show in `relay sessions` with correct status changes, and a compaction produces a `pre_compact` checkpoint |
| Codex hooks adapter | Codex's hook events and payloads checked against its documentation and a real Codex run; until then Codex stays "not verified" |
| Dependency conflicts beyond direct imports | Measured on real repositories: how many warnings were useful, how many were noise |
| A coordination benchmark | Real paired sessions, several tasks and runs, with and without Relay, numbers published with their limits |
| PyPI release | `pip install project-relay` works on Windows, macOS and Linux |

## Will not do

- Read or store conversation content.
- Lock files by default, or stop an agent without the user's chosen policy.
- Claim exact recovery of a conversation.
- A cloud service, accounts, or any network call.
- Schedule or run agents.
