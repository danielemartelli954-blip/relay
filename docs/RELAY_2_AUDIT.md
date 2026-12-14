# Relay 2.0 audit

## Architecture
Python 3.11+, Typer CLI (`cli.py`) over a local engine (`engine.py`, SQLite in `.relay/state.db`, SHA-256 content hashes).
`symbols.py` parses with Tree-sitter (Python, JavaScript, TypeScript, Go, Rust, Java). `reports.py` builds handoffs and reports,
`why.py` explains a line, `mesh.py` covers sibling projects, `autopilot.py` watches files. Skills and hooks are thin wrappers over the CLI.

## Findings fixed in 0.2.0
Each was reproduced by a script before the fix, except where noted. Tests are in `tests/test_reliability.py`.

| Severity | Where | Evidence | Consequence | Correction |
|---|---|---|---|---|
| Critical | engine `_db` | 4 processes adding 25 facts each kept 89 of 100 | silent data loss (autopilot, hooks and agent write together) | writers take an immediate lock |
| High | engine `_db` | a garbage `state.db` raised a raw `DatabaseError` | no way out for the user | plain message, `backup` and `restore` |
| High | engine `init` | interrupting `init` left "already initialized" with no data | project stuck | one transaction, retry works |
| High | engine `snapshot` | `.netrc`, `.npmrc`, `.pypirc`, `id_ed25519`, `credentials.json`, `*.keystore` were read | secrets could reach symbols and notes | excluded |
| High | engine `snapshot` | by reading the code; not reproducible here (Windows refuses to create links) | a link could pull in files outside the project | links are resolved and checked |
| Medium | engine `update` | renaming a file or adding a line above invalidated still-true facts | needless rechecking | renames and moved lines are followed when unambiguous |
| Medium | state files | `handoff.link`, `trusted.txt`, mesh and autopilot files were written in place | half-written files possible | atomic replace |
| Medium | git hooks | no way to remove them; `uninstall` left them | leftovers | `install-hooks --remove`, `uninstall` cleans up |
| Medium | `doctor` draft / docs | Codex skills live in `.agents/skills`, per OpenAI's documentation | wrong install location | `relay codex-skill` installs there |
| Low | `hook` | an error could surface in a session | noisy session | errors become one line |
| Enhancement | `check` | only compared source hashes | missed closed tasks, replaced decisions | extended |
| Enhancement | tasks, decisions | done meant done, with no evidence | false completion | `--tested`, `block`, `drop`, `--supersedes` |

## Open weaknesses
| Severity | Where | Issue |
|---|---|---|
| High | Codex | the skill has never been run inside Codex |
| Medium | benchmark | one real-session measurement, one run per side; no scenarios A to F |
| Medium | engine | files over 500 KB and binary files are not watched; one that grows past the limit shows as deleted |
| Medium | mesh | Python and JavaScript/TypeScript only; static imports only; about 12 s on 7 projects (270 files) |
| Medium | secrets | masking is a short pattern list, not a scanner; file exclusion is by name |
| Low | mesh, autopilot | two simultaneous writers of `mesh.json` or autopilot counters: the last one wins |
| Low | `drift` | a library function never called in the code is reported as missing |
| Low | platforms | only Windows was run; CI for Linux and macOS is written but has never run |
| Low | typing | no static type checker |

## Not built
`compare`, `pulse` (`resume` covers most of it), task owners, decision context and consequences fields, signed handoffs,
JSON output beyond `verify`, semantic route/table drift, adapters for other agents beyond the CLI and `agents-md`.

## Plan, in order
1. Try the Codex skill in a real Codex.
2. Run CI on GitHub (needs the repository to be published).
3. Benchmark several tasks, several runs, two repository sizes.
4. Use it on a real project for a week before adding features.
