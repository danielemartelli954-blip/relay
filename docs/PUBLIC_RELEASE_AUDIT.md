# Public release audit

Audit of Relay for its first public release, 2026-12-16, at version 0.4.0 plus the unreleased changes in CHANGELOG.md.
Every status below comes from something that was run: the test suite, CI on three systems, real Claude Code sessions,
the benchmarks, or a check made for this audit. "Not verified" means exactly that.

Priorities: **Blocker** (no public release until fixed), **Must fix** (before a stable release), **Should fix**,
**Nice to have**.

## Update: simplification and validation (same day, later)

The "user value and simplification" pass made after this audit changes no classification. It added `relay save`,
grouped help, subfolder support and a simpler dashboard Overview, and fixed eight defects found by testing workflows and
real agent sessions (CHANGELOG.md, "simplification and reliability"). Results:

- Local suite (Windows 11, Python 3.13): ruff clean; **136 passed, 4 skipped** (the same four symlink tests).
- Real Claude Code sessions, model Haiku: resume, save, hand over and resume again all went through Relay
  ([REAL_AGENT_TEST_RESULTS.md](REAL_AGENT_TEST_RESULTS.md)). The seven user workflows: [USER_WORKFLOW_VALIDATION.md](USER_WORKFLOW_VALIDATION.md).
- CI now uses actions/checkout v7.0.1 and actions/setup-python v7.1.0 (Node 24), pinned by SHA. Not run in CI yet.

**Recommended version for the next release: 0.5.0.** It adds a command and changes what several commands print, with
no removed command, no changed syntax and the same state format (1). Before 1.0, that is a minor version.

**Blockers before any public release**, unchanged in substance:

1. Private vulnerability reporting enabled on the repository, or SECURITY.md pointed at another private channel (owner).
2. These commits pushed, with every CI job green, including the new action versions and the `security` job.

## Update: second pass of the quality gate (2026-12-17)

The hardening specification was run again against `main` at ade2cb1.

- **One new blocker found and fixed**: commands run below a folder holding someone else's `.relay/` used that memory
  (SECURITY_AUDIT.md). It was on `main` from 7e0f6ef; no tagged release contains it. It stays open for users of `main`
  until the fix is pushed.
- Type checking was the one requested CI job missing: added, with a baseline configuration (five noisy error codes off).
- Local, Windows 11, Python 3.13: ruff clean, mypy clean, **137 passed, 4 skipped**; wheel and sdist pass
  `twine check --strict`; the onboarding steps of the specification were run from a clean install of the wheel (connecting
  an agent only as the `relay agents-md` preview, no agent session in this pass); memory
  written by 0.3.0 (commit 1cb7404) reads correctly with the current code.
- Measured on that wheel (init once, the rest median of 5): 200 files: init 1.5 s, update 0.58 s, state 44 KB;
  3,000 files: init 12.8 s, update 1.17 s, state 372 KB; start-up 0.48 s, prompt hook 0.49 s.
- Of the two blockers listed above, the second (push with green CI) was closed by CI run 50000309456 on ade2cb1. Private
  vulnerability reporting is still disabled. Classification is unchanged: **Alpha**.

## Update: release preparation (2026-12-17)

- Plugin installation from GitHub tried for real in an empty Claude Code configuration: works. `/relay`, `/relay save` and `/relay handoff` run in real headless Claude Code 2.1.334 sessions.
- Fixed: saved next step ignored by `resume` and the dashboard; traceback when output is cut off; `relay share` refusing right after a save; Codex skill name did not give `$relay`. Regression tests added.
- README, screenshots, GIF and videos regenerated from current output. Videos are assembled from real material and silent; they are not live screen recordings.
- Unchanged: Codex never run; private vulnerability reporting disabled on GitHub; version string still 0.4.0; no tag, no PyPI.

## Classification: Alpha

Relay is **alpha**. It is ready for a **public beta** once the one open blocker is closed and these changes are pushed
with green CI.

Why not higher:
- **Release gate failed: security policy.** SECURITY.md asks reporters to use GitHub private vulnerability reporting,
  which is disabled on the repository, so there is no private channel today. That is a settings change for the owner.
- One user so far. Every workflow was tested by hand on Windows only; macOS and Linux run the full test suite and
  installers in CI, but nobody has used Relay there. Codex was never run.
- Not on PyPI; installation is from the GitHub archive with install.py, pipx or uv.

Why not lower: the other gates pass (table below). The core workflows run in real Claude Code sessions. Data-loss
defects found in this audit are fixed and tested. The package builds and passes `twine check --strict`. Installation is
tested on all three systems in CI, and upgrade and downgrade between 0.4.0 and the current code were checked.

## Release gates

| Gate | Status | Evidence |
|---|---|---|
| No unresolved critical security issue | Pass | fsmonitor execution fixed and tested; dashboard protections tested; docs/SECURITY_AUDIT.md |
| No known data-loss defect | Pass | restore keeps the replaced state; uninstall names backups; interrupted writes roll back (tests) |
| No broken core workflow | Pass | init, update, fact, task, decision, brief, resume, checkpoint, share, check, recover: tests plus real sessions |
| Working installation | Pass | CI `install` job: install.py with venv, pipx and uv on Windows, macOS, Ubuntu |
| Valid package | Pass | `python -m build`, `twine check --strict` PASSED; wheel installs in a clean environment |
| Real tests | Pass | see Test results |
| Verified memory recovery | Pass | real `/compact` in Claude Code with recovery brief; corrupted database, interrupted write and restore tests |
| Verified handoff | Pass | share, check and import tests, including hostile handoffs |
| Accurate compatibility statements | Pass | docs/SUPPORTED_PLATFORMS.md separates tested, CI only and not verified |
| Complete security policy | **Fail** | the private reporting channel SECURITY.md names is disabled |
| Clear support instructions | Pass | `relay support`, TROUBLESHOOTING.md, bug template |

## Components

| Component | Actual status | Verified workflows | Known bugs and gaps | Security | Missing tests | Compatibility | Priority |
|---|---|---|---|---|---|---|---|
| CLI | Alpha, complete | every command has tests; new `doctor --full`, `verify --full`, `support` | about 0.5 s start-up per command | no shell, no network | none known | Windows tested; macOS, Ubuntu CI | Should fix: start-up time |
| Core engine (memory, facts, decisions) | Alpha | facts doubted on change and revived when the code returns; dependencies; branches | facts match by line hash, not meaning (by design) | paths confined to the project; secrets skipped by name | none known | all | none open |
| Persistent storage (SQLite) | Alpha | transactions, rollback after a killed process, 12 concurrent writers, corruption detection | format version 1 since the start; no migration code was needed yet | state not encrypted | migration test for a future format 2 | network drives not verified | Must fix before format 2: migration framework and test |
| Backup and restore | Alpha | backup while others write; restore checks the file and keeps the replaced state | backups live inside `.relay/` unless copied out | | none known | all | none open |
| Git integration | Alpha | branches, worktrees, non-git folders, fsmonitor disabled | | fsmonitor fixed this release | | git 2.x | none open |
| Coordination (sessions, claims, conflicts) | Alpha | real Claude Code sessions with overlap; benchmark: 10/10 scenarios, strict race 3/3, 40/40 events | advisory by design | event payloads masked | | shared across worktrees | none open |
| Mesh (several projects) | Experimental | unit tests | reads `.relay-mesh/mesh.json` outside the project | validated, shown as text | real multi-repo use | not verified by hand | Should fix: real-use test |
| Autopilot (watcher, Git hooks) | Experimental | unit tests; hooks installed only with preview | not run for long periods | started from the terminal only | long-running soak test | not verified by hand | Should fix: soak test |
| Handoffs | Alpha | share, check, receive, import with preview; outside paths ignored | | received files are data; facts never imported | | all | none open |
| Evidence (proof, tests reported) | Alpha | tests | records what was said, never runs tests (by design) | | | all | none open |
| Claude Code plugin and skill | Alpha | real headless sessions: resume, save, overlap, compaction | Notification hook untestable headless | hooks speak only in trusted projects | interactive (non-headless) session | Windows tested | Should fix: test on macOS and Linux |
| Codex skill | Not verified | install and preview tests | never run in Codex | | real Codex session | not verified | **Must fix** before claiming Codex support |
| Dashboard | Alpha | unit, API, security and headless-browser tests; measured 3 to 44 ms per API call | | loopback, token, CSRF, CSP, no innerHTML | | browsers: Chrome, Edge (CI uses Chrome) | none open |
| Companion | Separate project | not audited here | | | | | Not part of this release |
| Packaging | Alpha | build, twine check, clean install, sdist without media | dependencies have no upper bounds; not on PyPI | pip-audit clean | | Python 3.11, 3.13 | Should fix: tested lower bounds; PyPI with Trusted Publishing |
| install.py | Alpha | CI on three systems with venv, pipx, uv; by hand on Windows | | no sudo, PATH only with `--add-to-path` | | | none open |
| Documentation | Alpha | rewritten for this release; every claim tied to a test or run | README images use relative paths, broken on PyPI | | | | Nice to have: absolute image URLs for PyPI |
| CI/CD | Alpha | tests, lint, packaging, pip-audit, install on three systems | type checking is a baseline (five error codes off) | least privilege, SHA-pinned actions | | | Should fix: enable the remaining mypy codes |
| Tests | 131 tests (see below) | | Apple silicon not in CI | | Codex, interactive Claude Code | | |

## Fixed in this audit

1. `relay restore` lost the current state. Now kept, even when damaged (test).
2. Coordination ran git with the repository's fsmonitor enabled (test proves plain git runs it, Relay does not).
3. `relay check` revealed whether files outside the project exist (test).
4. `relay uninstall` deleted backups without saying so.
5. Facts stayed "to check" forever after switching branches and back; now they hold again, and retired facts never
   come back. A fact still in doubt through a dependency is no longer re-reported on every update (tests).
6. `relay init` opened each file three times and parsed it twice: 16.4 s to 11.3 s on 2,316 files, identical result.
7. Package metadata was missing (description, readme, license, URLs); the sdist carried 25 MB of media.
8. A performance measurement bug was caught before publishing: on Windows a virtual environment's `python.exe` is a
   launcher, so memory and CPU were first measured on the launcher (4 MB, 0 s). The tool now measures child processes.

Found earlier in real Claude Code sessions and fixed in the previous commit: the agent ignoring Relay on "resume"; saving
without recording facts; the recovery brief after `/compact` hiding the agent's own checkpoint.

## Test results

- CI on the previous commit (7502a41): all 9 jobs green; 108 tests on each of Windows, macOS and Ubuntu with Python 3.11
  and 3.13, none skipped in any of the six (the headless-browser and symlink tests run there). The CI changes made in
  this audit (pinned actions, twine check, pip-audit job) have not run in CI yet: they run on the next push.
- Real Claude Code 2.1.334 sessions (Windows): hooks, skill, two live sessions, `/compact`. docs/BENCHMARK.md.
- `relay benchmark coordination`, 3 trials: 10/10 conflict scenarios, 1 winner in 3/3 strict races, 40/40 events with no
  gaps, recovery and handoff exact.
- Packaging: build, `twine check --strict` passed; `pip-audit`: no known vulnerabilities.
- Upgrade: state written by 0.4.0 read by the current code (`verify --full` all ok, memory intact); state written by the
  current code read back by 0.4.0.

Local run for this audit (Windows 11, Python 3.13): ruff clean; 126 passed, 4 skipped. All four skips are symlink tests:
this Windows account has no right to create symlinks. They run in CI. A further lab test added afterwards (markers still
found after the init change) passes on its own; init on a fixture with a DECISION comment, a TODO and a decision record
gives the same items as 0.4.0.

## Remaining work

| Item | Priority |
|---|---|
| Enable private vulnerability reporting on the repository | **Blocker** (owner) |
| Push these changes and see CI green on all jobs, including the new `security` job | **Blocker** |
| Run Relay inside a real Codex session, or keep Codex marked not verified everywhere | Must fix (for a Codex claim) |
| Use Relay by hand on macOS and Linux | Must fix (for a stable release) |
| A migration framework and test before the state format ever changes | Must fix (before format 2) |
| Publish to PyPI with Trusted Publishing and attestations (RELEASE_CHECKLIST.md) | Should fix |
| Tested lower bounds for dependencies | Should fix |
| Make mypy pass, then add it to CI | Should fix |
| Shorten start-up (imports) for hooks that run on every prompt | Should fix |
| Soak test for autopilot; real multi-repository test for mesh | Should fix |
| Absolute image URLs in README for PyPI | Nice to have |

## Exact release commands

Nothing is released without the owner's written approval (step 10 of RELEASE_CHECKLIST.md). For a GitHub-only release:

```
python -m build --outdir dist .
twine check --strict dist/*
git tag -a v0.5.0 -m "Relay 0.5.0"
git push origin v0.5.0
gh release create v0.5.0 dist/* --title "Relay 0.5.0 (beta)" --notes-file RELEASE_NOTES.md --prerelease
```

The version number is the owner's choice; `0.5.0` is an example. PyPI publishing is not set up (see RELEASE_CHECKLIST.md).
