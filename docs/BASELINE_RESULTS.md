# Baseline before Relay 2.0

Measured on Windows 11, Python 3.13.17, before any 2.0 change (version 0.1.0).

| Check | Result |
|---|---|
| Tests | 21 passed, 0 failed |
| Lint | no linter configured |
| Type checking | none configured (still none) |
| `init` on a copy of rich + pydantic (209 files) | 1.52 s |
| `update` with no changes, same copy | 0.096 to 0.101 s |

After the changes: 32 passed, 1 skipped; `ruff check` clean; `update` 0.103 to 0.105 s (15 runs, median); `init` 1.38 s (single run).
The folder was not a Git repository, so there were no prior user changes to separate; a full copy was taken before editing.
