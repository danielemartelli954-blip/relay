# Changelog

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
