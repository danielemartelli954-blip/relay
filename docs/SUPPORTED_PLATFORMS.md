# Supported platforms and compatibility

Every row says how it is known. **Tested** means a real run of the workflow on that platform in this release's work
(named below). **CI** means the automated tests run there on every push, but nobody used Relay there by hand.
**Supported** means expected to work and covered by tests that do not depend on the platform. **Experimental** means
it works in the runs we did but has known gaps. **Not verified** means nobody has run it. Nothing is listed as supported
without one of these.

Status on 2026-12-16, Relay 0.4.0 plus the unreleased changes in CHANGELOG.md.

## Operating systems and Python

| Platform | Install (install.py, pipx, uv) | Test suite | Used by hand | Status |
|---|---|---|---|---|
| Windows 11, Python 3.13 | CI and by hand | CI (3.11, 3.13) and locally | yes: every workflow below, real Claude Code sessions | **Tested** |
| Windows, Python 3.11 | CI | CI | no | Supported |
| macOS 15 (Intel runner), Python 3.11 / 3.13 | CI | CI | no | CI only |
| macOS on Apple silicon | no | no (not in CI) | no | Not verified |
| Ubuntu (latest runner), Python 3.11 / 3.13 | CI | CI | no | CI only |
| Other Linux distributions, Alpine (musl) | no | no | no | Not verified; tree-sitter wheels may need a compiler |
| Python 3.10 or older | refused by install.py with an explanation | n/a | n/a | Unsupported |
| Python 3.14 | no | no | no | Not verified |

## Agents

| Integration | Evidence | Status |
|---|---|---|
| Claude Code plugin (hooks: SessionStart, UserPromptSubmit, Stop, PreCompact, SessionEnd) | Real headless Claude Code 2.1.334 sessions on Windows: resume, save, two live sessions on one file, `/compact` and recovery (docs/BENCHMARK.md) | **Tested** on Windows |
| Claude Code skill (`/relay`) | Same runs: the skill was loaded and followed for resume and save | **Tested** on Windows |
| Claude Code Notification hook (permission prompt) | Does not fire in headless mode; covered only by a simulated payload in tests | Not verified |
| Claude Code PreToolUse hook (strict policy) | Simulated payloads in tests only | Experimental |
| Codex skill and AGENTS.md block | Installed and previewed by commands and tests; never run inside a real Codex session | **Not verified** |
| Other agents (adapters in examples/adapters) | Examples with tests on simulated payloads | Experimental |

## Repositories and projects

All rows below are covered by `tests/test_release_lab.py`, which builds the project and drives the real command line; they run in CI on all three systems.

| Case | What is checked | Status |
|---|---|---|
| Git repository | init, update, facts doubted when code changes | Supported |
| Folder without Git | same workflow, history from Relay's own snapshots | Supported |
| Switching branches | facts doubted on a branch hold again when switching back | Supported |
| Linked Git worktrees | each worktree keeps its own memory; coordination is shared | Supported |
| Monorepo with nested packages (TS, Python, Go) | init, imports followed across packages | Supported |
| 1,500-file synthetic tree; 2,316-file copy of the Python standard library (measured) | init and update; times in docs/BENCHMARK.md | Supported |
| Unicode and spaces in folder and file names | git and non-git | Supported |
| 120-character file names | | Supported; Windows paths over 260 characters are not tested |
| Files over 500 KB and binary files | skipped, never fatal | Supported |
| Secret files (.env, keys, credentials) | never read or stored | Supported (by file name; not a content scanner) |
| Symlinks leaving the project | not followed | Supported: tested in CI on all three systems (locally on Windows the test skips without the right to create symlinks) |
| Several relay processes at once | 12 concurrent writes, nothing lost | Supported |
| Interrupted write, damaged database | rolled back; damage reported; restore keeps the damaged copy | Supported |
| Network drives, cloud-synced folders (OneDrive, Dropbox) | SQLite locking on them is unreliable | Not verified; avoid |

## Components

| Component | Ships in | Needs | Status |
|---|---|---|---|
| Relay core (CLI, memory, handoffs, preflight, coordination) | the `project-relay` package | Python 3.11+, git optional | Alpha, tested |
| Dashboard (`relay dashboard`) | the same package; standard library HTTP server, no extra dependency | a browser; no account, no network | Alpha, tested by unit, API and headless-browser tests |
| Claude Code plugin and skill | this repository (`hooks/`, `skills/`, `.claude-plugin/`) | Claude Code | Alpha, tested on Windows |
| Codex skill | the package (`relay codex-skill`) | Codex | Not verified |
| Companion (desktop mascot) | a separate project, not in this package | nothing in Relay core depends on it | Not audited here |
