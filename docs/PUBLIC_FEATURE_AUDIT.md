# What may be claimed about Relay 0.2.0

Based on the code and tests in this repository (32 tests passed, 1 skipped, Windows 11, Python 3.13).

## Implemented and tested
`init`, `update`, `fact`, `confirm`, `decision`, `task`, `block`, `done`, `drop`, `brief`, `resume`, `search`, `share`, `check`, `why`,
`impact`, `verify`, `drift`, `mesh init/sync/impact/migrate`, `autopilot run/status/logs/config/install-hooks`, `backup`, `restore`,
`doctor`, `codex-skill`, `uninstall`, Claude Code SessionStart and SessionEnd hooks (checked once with `claude -p`), local operation without network.

## Implemented but not fully tested
`handoff`, `export`, `digest`, `history`, `status`, `stats`, `benchmark`, `config`, `agents-md`, `share --format svg`, `mesh status`
(run by hand or covered indirectly). Claude Code skill: tried headless with an earlier version of its text. Symlink protection: the test is skipped on this machine.
Go, Rust and Java: symbol and import parsing tested on small samples only.

## Experimental
Codex skill (never run in Codex). `mesh migrate --write`. Benchmark figures.

## Planned
PyPI release, broader benchmark. The automated tests pass on Windows, macOS and Linux (Python 3.11 and 3.13).

## Unsupported
Mesh for Go, Rust and Java; dynamic imports; signed handoffs; comparing two handoffs; Codex session hooks.
