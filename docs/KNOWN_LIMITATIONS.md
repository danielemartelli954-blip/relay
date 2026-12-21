# Known limitations

What Relay does not do, or does not do well yet. Each item is a known fact about the current code, not a guess.
Compatibility by platform and agent is in [SUPPORTED_PLATFORMS.md](SUPPORTED_PLATFORMS.md).

## Not verified

- **Codex.** The Codex skill and AGENTS.md block install and preview correctly, but Relay has never been used inside a
  real Codex session.
- **macOS and Linux by hand.** The test suite and installers run there in CI on every push; nobody has used Relay there
  day to day. Apple silicon is not in CI.
- **Claude Code's Notification hook** (permission prompts): it does not fire in headless mode, so it was only tested with a
  simulated payload.
- **Repositories larger than about 2,500 files** have not been measured.

## By design

- Relay keeps notes, it does not understand code. A fact is "checked" when the lines it points at are unchanged, not
  when it is true.
- Coordination is advisory: claims warn other sessions, they do not lock files. The `strict` policy can make Claude Code
  refuse edits to claimed files through its PreToolUse hook; other agents are not stopped.
- Relay never runs your tests. `relay done --tested` and `relay proof` record what you or an agent say was run.
- Memory is per checkout: each Git worktree has its own `.relay/`. Coordination is shared between worktrees of one repository.
- Nothing is synchronised between machines. Move memory with `relay backup` and `relay restore`, or share a handoff file.

## Current limits

- Secret protection is by file name and location (`.env`, keys, credentials, kubeconfig, `.docker/config.json`, cloud
  service-account keys) plus text patterns (common API tokens, bearer tokens, JWTs, private-key blocks,
  `PASSWORD=`-style assignments); it is not a secret scanner. Read a handoff before sharing it.
- Files over 500 KB and binary files are not watched; facts cannot point at them. A watched file that grows past the
  limit is reported as "too large or binary to watch now" with its last known content kept, not as deleted, and facts
  on it are left as they were until it can be read again.
- Symbols and imports are parsed for Python, JavaScript, TypeScript, Go, Rust and Java; other languages are watched as text only.
- Every command starts a Python process, about 0.5 s before any work. Inside a project each Claude Code hook takes about
  0.7 s on the measured machine; outside Relay projects a hook returns in about 0.17 s without loading Relay.
- Claude Code gives all `SessionEnd` hooks together 1.5 s. On a large project the update at session end can be cut
  short; the next session start or `relay update` catches up.
- If `relay` is not on PATH, Claude Code shows one hook error at session start, in your shell's words.
- `relay init` on a large project is slow the first time (about 11 s for 2,300 files on the measured machine) and keeps
  up to 64 MB of source text in memory while it runs.
- SQLite on network drives or cloud-synced folders (OneDrive, Dropbox, iCloud) can be unreliable with several writers.
- `relay drift` lists `functions()` that the code never mentions separately, as "not proven wrong": a library function
  the project does not use appears there.
- Preflight matching by name is broad for very short file names.
- Not on PyPI yet: install from the GitHub archive (see INSTALLATION.md).

## Not part of Relay core

- If `.relay/state.db` is deleted, `relay init` starts empty and does not mention the earlier memory. Keep backups with `relay backup`.
- The Companion (desktop mascot) is a separate project. Relay core neither includes nor needs it, and it is not covered by this release's audit.

Ideas noticed but not built: [FUTURE_IDEAS.md](FUTURE_IDEAS.md).

## Work Exchange

- **Only Claude Code has been run against `relay mcp`.** Codex, Gemini CLI, Cursor and Windsurf are configured from
  their documentation and tested with simulated clients. [Compatibility matrix](testing/COMPATIBILITY_MATRIX.md).
- **The browser extension popup has not been run in a real browser yet.** Its native messaging host is tested,
  including as a real process. Firefox is not supported.
- **No ChatGPT MCP connector.** It would need a server reachable from the internet; Relay uses the extension or
  the clipboard instead.
- **Approval needs an interactive terminal, the dashboard or the extension.** This stops automatic approvals; it
  is not a security boundary against an agent that can run any command as you (it could set
  `RELAY_WORK_HUMAN=1` or edit the files). [Work Exchange security](architecture/SECURITY.md).
- **Permissions in a package are instructions to the agent**, enforced by the agent's own permission system, not
  by Relay.
- **Observed changes compare file contents**, so they show what changed, not who changed it.
- **The Companion does not show work packages yet**: `relay work summary` exists, the snapshot change is proposed
  in [integrations/COMPANION.md](integrations/COMPANION.md).
