# Changelog

## Unreleased (consolidation, docs/consolidation/FINAL_CONSOLIDATION_REPORT.md)

Not released. Brings together three lines of work that existed apart: the 0.6.0 release, the Work Exchange (an
uncommitted worktree) and the Companion (draft PR #3).

### Added (Work Exchange, docs/architecture/WORK_EXCHANGE.md)
- `relay work`: work packages that move between AI tools (create, paste, open, start, result, review, feedback, accept, rework, export, import, providers, connect, summary, events, schema, doctor). Versioned Work Package and Result Package formats with JSON Schemas in `docs/protocol/`.
- A result keeps what the agent reported apart from the files Relay observed changing since it started, and from the person's decision. Agents cannot mark a package completed.
- `relay mcp`: a local stdio MCP server (10 tools, no approve or accept tool) for Claude Code, Codex, Gemini CLI, Cursor and Windsurf. Verified with Claude Code 2.1.352.
- Browser extension "Send to Relay" (`extension/`, Chrome/Edge MV3) and its native messaging host (`relay work bridge install`).
- Dashboard: **Work between tools** page (approve, accept, rework, archive). Guide step and skill sections for Claude Code and Codex.
- `relay work providers` reports each tool's real connection (connected / available / extension / manual / not installed / not configured).

### Added (Companion, experimental, docs/RELAY_COMPANION_USER_GUIDE.md)
- `relay companion`: the optional 3D desktop mascot (Tauri app in `companion-desktop/`, built separately), Instant Access, the rule-based tutor, permissions with a ceiling, an audit chain and a stop flag. Dashboard page **Companion**.

### Changed (consolidation)
- One Work Exchange: packages the tutor prepares are ordinary Work Packages (`relay work`, dashboard, MCP) instead of a second store under `<project>/.relay/exchange/`. Sending to a provider records the person's approval on the package; the result goes through the same lifecycle (review needed until a person accepts it) and Relay observes changed files by content hash.
- Fields that `relay work paste` or the browser extension extract from imported text (title, goal, requirements, criteria) are labelled as extracted in the brief, so neither the person approving nor the agent mistakes text copied from a chat for the person's own words.

### Fixed (consolidation)
- The tutor routes "choose between X and Y" requests to Think-with-me, and "continuiamo con python" resumes a lesson already started (keeping the person's goal) instead of running the project resume.
- A Windows-only call is no longer type-checked on Linux and macOS (mypy clean on all three).
- Stopping a provider (or the timeout) now ends the processes it started too, not only the direct child. On Windows a provider also ends when Relay itself is killed, so it cannot keep editing a project unsupervised.
- A provider that fails or is stopped marks its package failed instead of leaving it "in progress".
- Type errors in the companion modules that made `mypy` (and CI) fail.
- Tests no longer can write into the real companion settings folder (APPDATA): `RELAY_COMPANION_HOME` is isolated like `RELAY_HOME`.

### Fixed (independent review, docs/consolidation/SECURITY_AUDIT.md findings 6–17)
- A provider that cannot start, or a result that cannot be recorded, marks the package failed with a readable reason. A failed package can be sent again.
- Duplicate detection includes the goal, the project and the acceptance criteria, and ignores finished packages.
- Imported text cannot close the fence around it in an agent's brief, whatever backticks it contains.
- The work store lock has an owner token and a heartbeat: a holder whose lock was taken over no longer deletes the new one.
- `relay work import` does not keep approvals, reviews, observed changes or permissions from another machine: the package needs approval again.
- The browser bridge skips an oversized message without reading it whole. Windows handles and pipes are released after a provider stops.
- The Companion runs a provider in the package's project folder.
- `relay companion ceiling`, `option`, `providers add` and turning a provider on refuse without a person at a terminal.
- The dashboard's System, Handoffs and Companion pages write the home folder as `~` instead of showing the user name.

### Known issue
- `relay companion approve` does not check for a person at a terminal, because the desktop app calls it that way: a program running as you can approve Companion packages.

## 0.6.0 (2026-12-19, pre-release)

### Changed (product audit, docs/product-audit/)
- A save without `--next` keeps the earlier save's next step, and says so, until a task is closed or a new `--next` is given.
- `relay brief` and the SessionStart brief start with the last save's line and the next step, and list the 3 latest failed attempts.
- `handoff.link` format 1.1: optional `next_steps` and `tried` (failed attempts). 1.0 readers ignore them.
- `relay handoff` adds where things stand and failed attempts, and refreshes `.relay/handoff.link` too, keeping the summary `relay share` wrote.
- `relay check` given the Markdown copy checks the `handoff.link` next to it; facts the sender had already marked stale are notes and no longer make it exit 1.
- `relay resume` names facts to check again with their text, shows the 5 latest decisions and the newest failed attempt.
- Dashboard: "Needs your attention" counts changed items only; notes nobody confirmed yet are listed after them.
- `relay --help`: `init` is in Everyday, overlapping commands name the everyday one, plain types are hidden; README leads with "check again".
- Dashboard: lists across projects name a project once per group, not above every row; counts read "1 failed attempt", not "1 failed attempts".
- Screenshots and the README GIF are regenerated from this version (`tools/make_media.py` takes `RELAY_BIN` to pick which `relay` it runs). The videos still show an earlier 0.5.0 build.

## 0.5.0 (2026-12-17, pre-release)

### Fixed (release gate)
- Windows: a character outside the system code page (an arrow, an emoji) in any note made `resume`, `brief`, `history` and `search` fail when output was piped or redirected, made `save` exit 1 after saving, and silently removed the automatic brief from Claude Code sessions. Relay now reads and writes UTF-8.
- **Security:** a `.relay/` folder that came with a downloaded or copied project was read like the project's own memory, so its "next step" could reach an agent. Such memory is now read only after `relay init --trust`. Projects you moved need that once too.
- Re-running `install.py` to update kept the old code when the version number had not changed. It now reinstalls Relay.
- The next step saved right after closing a task was sometimes not shown: the two times were compared to the second.
- `relay share` without `--summary` now points out when work was recorded after the save it takes its summary from.
- Stripe-style `sk_live_` / `rk_live_` keys are masked.
- Both skills say that resuming is read-only: the agent reports and waits before editing anything.

### Fixed (security)
- Relay used the memory of **any** parent folder with `.relay/state.db`, including one never set up on this computer. Someone able to write to a parent folder (a shared folder, a drive root, `/tmp`) could choose what `relay resume` and `relay brief` showed an agent, and receive what `relay save` and `relay share` recorded. A parent folder is now used only if the project was set up on this computer; otherwise Relay says it ignored it. Introduced with subfolder support (7e0f6ef), never in a tagged release. Hooks were not affected.

### Fixed (release preparation)
- `relay resume` and the dashboard Overview recommended the highest-priority open task even when the last `relay save --next "..."` said what to do next. The saved step now comes first, until a task is closed after it.
- A command whose output was cut off by the reading program (`relay ... | head`) could end with a Python traceback on Windows. It now exits quietly.
- `relay share` without `--summary` stopped with an error even right after a `relay save "..."`. It now uses the line from the last save.

### Changed (release preparation)
- The Codex skill is named `relay`, so it is called with `$relay` (OpenAI's `$name` form), like `/relay` in Claude Code. `relay codex-skill --write` installs to `.agents/skills/relay/` and points out a copy under the old name `project-relay` without touching it. Still not run in a real Codex session.
- Both skills say what to do when the installed Relay is older than the skill.
- README rewritten around resume, save and hand over, in the four languages; new screenshots, GIF and two videos with English and Italian subtitles.

### Added
- Type checking in CI (`mypy`, baseline configuration in `pyproject.toml`).

### Added (simplification and reliability)
- Documentation in Italian, French and Spanish: `README.it.md`, `README.fr.md`, `README.es.md` and the user guides in `docs/it/`, `docs/fr/`, `docs/es/` (quick start, installation, CLI reference, dashboard, Claude Code, Codex, troubleshooting, upgrading, supported platforms, known limitations, privacy, security). English stays the reference; audits, reports and the changelog are English only. Command output and the dashboard are not translated.
- `relay save "<where things stand>"`: the "save" step in one command (update, then a checkpoint). `relay save` without a note only updates and asks for one line. The skill, Codex skill and dashboard Guide use it.
- `relay --help` lists commands in five groups (Everyday, Project knowledge, Questions about the code, Several sessions and projects, Setup and care). No command was removed or renamed.
- `relay drift` separates files the docs name that are missing (certain) from `functions()` the code never mentions (not proven wrong, may come from a library).
- Secrets: kubeconfig, `.kube/config`, `.docker/config.json`, `.aws/config`, `.ssh/config` and cloud service-account key files are never read; bearer tokens, JWTs, Slack and GitLab tokens, Google API keys, private-key blocks and `*_PASS=`-style assignments are masked.

### Changed (simplification and reliability)
- Every command works from a subfolder of a project: Relay uses the nearest parent with `.relay/state.db`, if that project was set up on this computer (stopping at a Git root or the home folder), and reads file arguments relative to where you are. `relay init` inside an existing project is refused unless the folder is a separate Git repository.
- `relay` with no command leads with resume, save and share; plurals and "next" read correctly ("no open tasks" is not "every task is blocked").
- `relay init` ends with what to do next instead of only a time.
- `relay resume` shows the last save: its note, next steps and reported tests. Before, the note and `--next` steps of a checkpoint were stored but not shown when resuming.
- The Claude Code session-start message tells the agent to save with `relay save` and hand over with `relay share`, not in its own memory files (seen in a real session).
- Decisions found in comments or decision records show where they came from ("(from docs/adr/0001.md)") instead of "because recorded in ...".
- Dashboard: Overview leads with what needs attention; fewer tiles, autopilot shown only when running, Markdown marks removed from the project description. Navigation: everyday pages first, then Project intelligence, Continuity, Advanced (folded) and Help and system. No page added or removed.
- Hooks: outside Relay projects `relay hook` returns without loading Relay (about 0.55 s to 0.17 s per prompt on the test machine). With `relay` missing from PATH, Claude Code now shows one error at session start instead of errors at every prompt, Stop and session end.

### Fixed (simplification and reliability)
- A file that grew past 500 KB, or became binary, was reported as deleted and its facts marked as gone. It is now reported as "too large or binary to watch now", its last known state is kept, and its facts are left unchanged.
- Autopilot counters lost increments when the watcher, `autopilot run --once` and git hooks wrote at once, and could fail on Windows with PermissionError. Updates now take turns through a lock file and retry.
- The dashboard linked to a missing docs/AGENTS.md.
- The dashboard opened on the alphabetically first project, not the one `relay dashboard` was started in. It now starts there (then on the most recently active project) until you pick another.
- `relay verify --full` / `doctor --full` right after a killed write could report "attempt to write a readonly database" and advise a restore. An interrupted write is now reported as such, with "run any relay command, then check again".

### Added
- `install.py`: one-command installer using only Python's standard library. Uses pipx, uv or a private environment; `--add-to-path`, `--uninstall`, `--dry-run`; explains Python, pip, venv, network and PATH failures and links to the matching fix.
- docs/INSTALLATION.md rewritten: the short way per system, other ways, update, uninstall, and a section for every known installation problem, each marked as reproduced, sourced or described.
- `relay doctor` checks that the `relay` on PATH is this version, that every dependency loads, that the dashboard files are present, that Relay's settings folder is writable and that SQLite supports WAL, with the command that fixes each problem for your system.
- Dashboard: Guide page, a step-by-step tutorial of the whole skill with progress from the project's stored state. Linked from the "No project yet" screen.
- CI: an `install` job on Windows, macOS and Linux runs install.py with each method and checks the wheel's contents.
- `relay benchmark coordination`: measures the coordination layer on a synthetic project with simulated sessions (conflict detection against fixed expected results, simultaneous claims under the strict policy, the event log under concurrent writers, time per command and hook, recovery, stale handoff). Real measurements only, no score. Results from one machine in docs/BENCHMARK.md.
- `relay session start --simulated` marks a test or demo session.

- `relay doctor --full` and `relay verify --full`: integrity of both databases, the state format version, every stored item (unreadable ones are named), files left by an interrupted write, the newest backup, the handoff, facts against their sources, and the Git branch and worktree. Read-only.
- `relay support`: a diagnostic report for bug reports, shown in full before it is saved, with no source code, notes, environment variables or credentials, and paths replaced by placeholders.
- Compatibility lab (`tests/test_release_lab.py`): unicode and long names, large and binary files, secrets, symlinks, branches, worktrees, a monorepo, a 1,500-file tree, idempotent init and share, restore, a corrupted database, an unreadable item, an interrupted write, 12 concurrent processes, hostile handoffs and a repository fsmonitor program.
- `tools/perf_measure.py` and measured speed, memory and size in docs/BENCHMARK.md.
- Docs: PUBLIC_RELEASE_AUDIT, SECURITY_AUDIT, SUPPORTED_PLATFORMS, KNOWN_LIMITATIONS, UPGRADING, RELEASE_CHECKLIST; TROUBLESHOOTING rewritten.
- Package metadata (description, readme, license, URLs, classifiers); the source package no longer includes the 25 MB of demo media.
- CI: GitHub Actions pinned to commit SHAs without persisted credentials; `twine check --strict`; a `security` job running pip-audit.

### Changed
- A fact Relay doubted because its code changed holds again when the code is back exactly as it was, for example after switching back to a branch (`relay update` says "holds again"). Facts a person retired are never brought back. Stored as an optional `doubted_from` field; older versions ignore it.
- `relay init` reads each file once and parses comments only in files that contain a TODO-style marker: 16.4 s to 11.3 s on a 2,316-file project, same result, up to 64 MB more memory while it runs.

### Fixed (release review)
- `relay restore` replaced the state without keeping it: restoring the wrong backup lost data. The replaced state, even a damaged one, is now copied to `.relay/backups/before-restore-*.db` first.
- Coordination ran `git` without disabling `core.fsmonitor`, so a repository unpacked with its own `.git/config` could make git start a program. Disabled, as elsewhere in Relay.
- `relay check` no longer reveals whether a file outside the project exists when a received handoff points there.
- `relay uninstall` says that it also deletes `.relay/backups/`.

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
