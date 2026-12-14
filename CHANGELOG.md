# Changelog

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
