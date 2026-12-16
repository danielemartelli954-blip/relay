# Changelog

## Unreleased

### Added
- `install.py`: one-command installer using only Python's standard library. Uses pipx, uv or a private environment; `--add-to-path`, `--uninstall`, `--dry-run`; explains Python, pip, venv, network and PATH failures and links to the matching fix.
- docs/INSTALLATION.md rewritten: the short way per system, other ways, update, uninstall, and a section for every known installation problem, each marked as reproduced, sourced or described.
- `relay doctor` checks that the `relay` on PATH is this version, that every dependency loads, that the dashboard files are present, that Relay's settings folder is writable and that SQLite supports WAL, with the command that fixes each problem for your system.
- Dashboard: Guide page, a step-by-step tutorial of the whole skill with progress from the project's stored state. Linked from the "No project yet" screen.
- CI: an `install` job on Windows, macOS and Linux runs install.py with each method and checks the wheel's contents.
- `relay benchmark coordination`: measures the coordination layer on a synthetic project with simulated sessions (conflict detection against fixed expected results, simultaneous claims under the strict policy, the event log under concurrent writers, time per command and hook, recovery, stale handoff). Real measurements only, no score. Results from one machine in docs/BENCHMARK.md.
- `relay session start --simulated` marks a test or demo session.

### Fixed (found in real Claude Code sessions)
- Asked to resume ("riprendiamo il lavoro"), the agent read the docs itself instead of using Relay. The SessionStart hook now says when to run `relay resume` and `relay brief`, and the skill's description names resume and save phrases.
- Asked to save, the agent recorded only a checkpoint. The skill now says to record what the session learned as facts, even when no code changed.
- After compaction, the recovery brief opened on Relay's automatic "Before compaction" checkpoint and hid the note the agent had saved; it now also shows the last checkpoint a session wrote. The session itself is no longer listed as "Other session".

### Fixed (found by running Relay on its own repository)
- Windows: a wildcard argument such as `--scope "docs/**"` was expanded into file names before Relay saw it, so the command failed. The `relay` command now receives it unchanged.
- `relay doctor` no longer asks you to add a folder that is already in your PATH: it says the terminal or app was opened before the change and must be reopened.
- `relay init` no longer proposes TODOs and decisions found in bundled sample code (`examples/`, `samples/`, `fixtures/`, `testdata/`) as the project's own.
- The command line shows times in your local time, like the dashboard; before, some were UTC and some were labelled UTC.
- install.py: if pipx or uv fails, it tries the next method; pipx refusing a shared folder has its own fix in the guide.

## 0.4.0 (2026-12-16, not on PyPI)

### Added
- Coordination layer for several sessions on one repository, in `.relay/coord.db` (shared by every git worktree). See docs/RELAY_COORDINATION_PROTOCOL.md.
- `relay sessions`, `relay session start|show|status|end`: a registry with reported status and its source; silence shows as `stale`, then `unknown`, never as finished.
- `relay claim`, `relay release`, `relay claims`: advisory claims on files, directories, globs and named resources (module, api, migration, config, service, port, environment), with expiry, renewal and logged overrides.
- `relay conflicts`: overlaps between live sessions (same file, nested paths, glob scope, direct imports, shared resources), with severity, confidence, evidence and a suggestion; `--resolve` marks one handled.
- Policies `advisory` (default), `review` (exit code 3 on an overlapping claim unless `--accept-conflict`) and `strict` (also an opt-in Claude Code `PreToolUse` hook that denies edits to files another session claimed). `relay coordination` shows and changes settings.
- `relay preflight --task --scope --session` declares work intent and reports overlaps; a plain `relay preflight <file>` is unchanged.
- Checkpoints carry objective, done, in progress, next actions, tests as reported, recent decisions and failures, the commit and file hashes; `--show`, `--diff`, `--export`, `--delete --yes`, `--milestone`.
- `relay recover`: a recovery brief from the latest valid checkpoint, what changed since, open tasks, doubtful facts and other sessions. It says it is not the previous conversation.
- `relay proof <task>`: implemented, tested or verified, from the evidence given. Relay runs no tests.
- `relay event emit|log` (with `--since` and `--follow`) and `relay protocol schemas`: the protocol for adapters, JSON Schemas in docs/protocol, an example adapter in examples/adapters.
- Claude Code hooks for `UserPromptSubmit`, `Stop`, `Notification` (permission prompts) and `PreCompact`, beside `SessionStart` and `SessionEnd`.
- Dashboard: Sessions page (Session Radar).
- `relay demo coordination`: two simulated, labelled sessions on a synthetic project in a folder of its own.

### Changed
- CI runs macOS on `macos-15-intel`, with a 20-minute timeout and cancellation of superseded runs.

## 0.3.0 (2026-12-15, not on PyPI)

### Added
- `relay dashboard`: local web dashboard (127.0.0.1 only, per-run token, `--readonly`, `--port`, `--no-browser`, `--project`) with Overview, Projects, Memory, Activity, Handoffs, Context Inspector and Ctrl+K search. See docs/DASHBOARD.md.
- `relay context`: what the next session will receive and why; pin or exclude items, token budget, `--json`.
- Retiring a fact from the dashboard: kept with its source, no longer given to sessions; `relay confirm` brings it back.
- Skills: plain-language Resume, Save and Handoff; they now use lessons, attempts, checkpoints and preflight.
- Dashboard pages: Relay Inbox (with dismiss that never deletes), Tasks, Decisions, Lessons (attempts, checkpoints, preflight), Insights, Mesh graph, System (doctor, integrations, autopilot, settings).
- `relay` with no command: where the project stands and what to type next, and in a terminal a numbered menu. It never creates `.relay/`.
- Dashboard: Knowledge graph, Replay, fact editing, received handoffs (keep, preview, import tasks and decisions; never facts), Inbox categories for unverified facts, conflicts, failed updates, received handoffs and documentation drift.
- Autopilot records a failed update in its log and state instead of stopping silently.
- Browser end-to-end test over every dashboard page (headless Chrome, Chromium or Edge).
- `relay preflight <file-or-folder>`: related decisions, past failures, open tasks, stale evidence, importers and tests, before a change.
- `relay attempt` and `relay lessons`: record what was tried and what it taught, and find it again. `relay checkpoint`: a short note of where work stands, with the files changed since the previous one.

### Changed
- `relay` alone no longer prints the help; `relay --help` does.
- `relay search` also finds attempts and checkpoints.
- `relay brief` records what it gave (`.relay/context-last.json`) so the next one can be compared.
- Command logic shared with the dashboard moved to `services.py`; CLI output is unchanged.

## 0.2.0 (unreleased)
### Fixed
- Concurrent writers could silently overwrite each other's facts.
- An interrupted `init` or a damaged database left the project stuck.
- More secret files are excluded; links leaving the project are ignored.
- Renamed files and shifted lines no longer invalidate facts that still hold.
### Added
- `resume`, `search`, `backup`, `restore`, `doctor`, `codex-skill`, `--version`.
- Task states: `block`, `drop`, `done --tested`; `task --after`, `--file`.
- `decision --supersedes`; `verify --json`; `install-hooks --remove`.
- `check` also reports closed tasks, replaced decisions and changed files.

## 0.1.0 (unreleased)
First version: incremental memory, handoffs, `why`, `impact`, `drift`, mesh, autopilot, Claude Code and Codex skills.
