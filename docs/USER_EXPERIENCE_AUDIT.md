# User experience audit

Stage 1 of the product refinement. What someone who has never used Relay runs into, judged by running it the way they
would. Done on 2026-12-16 against the code at commit 6043a05, not against older audit documents.

## How this was done

- A clean virtual environment with the current code installed as a package; a separate `RELAY_HOME`; the bundled
  demo project (`examples/demo`) copied into a new git repository. Every command below was typed there and the output
  is quoted as printed.
- Claude Code 2.1.334, run headless (`claude -p`) with this repository as a plugin and `relay` removed from PATH.
- Hook timings: each hook run three times with a JSON payload on standard input, on Windows 11, Python 3.13.
- The dashboard was started on the demo project and every page opened in a browser.
- The test suite: 126 passed, 4 skipped (symlink tests, no rights on this account), ruff clean.
- **Not done:** no person other than the author has tried Relay. Codex is not installed on this machine, so nothing about
  Codex was run. No macOS or Linux session by hand.

Severity: **High** stops or misleads a new user; **Medium** costs time or trust; **Low** is friction.

## Findings

### 1. "Save" has no command, and the CLI points the wrong way — High
- **User problem.** The README, the skill and the SessionStart text all teach three actions: resume, save, hand off.
  Resume is `relay resume`, hand off is `relay share`, but save is "run `relay update`, then record facts, decisions,
  tasks, attempts, then `relay checkpoint`". A person who types the word they were taught gets sent to the wrong command.
- **Evidence.** `relay save` → `No such command 'save'. Did you mean 'share'?` (exit 2). `share` writes a handoff; it does
  not save progress. The default `relay` menu says `relay checkpoint  save where you are now`, while the skill's save
  starts with `relay update`. Three different answers to "how do I save".
- **Component.** CLI, skill, README.
- **Recommendation.** One documented meaning of save everywhere. Consider `relay save` as the one alias this
  release adds: `update` + `checkpoint` with a one-line summary, which the skill already does by hand. At minimum,
  make the menu and the unknown-command hint say `update` / `checkpoint`, never `share`.
- **Existing feature can solve it?** Yes: `update` and `checkpoint` already do the work; only the entry point is missing.

### 2. Relay does not work from a subfolder of the project — High
- **User problem.** Run from `project/shop`, every command says the project is not initialized. A developer who `cd`s
  into a package, or an agent whose working folder is a subfolder, is told to run `init` again, which would create a
  second, empty memory inside the subfolder.
- **Evidence.** `cd ux-demo/shop && relay resume` → `relay: not initialized: run relay init` (the parent has `.relay/`).
- **Component.** CLI project-root detection (`Relay(Path.cwd())`).
- **Recommendation.** Look for `.relay/` in the current folder and its parents (stopping at the git root or home), and
  say which project was found. Never suggest `init` when a parent already has one.
- **Existing feature?** No; this is a fix.

### 3. A file that grows past 500 KB is reported as deleted — High (data correctness)
- **User problem.** The memory says a file was deleted when it was not. Facts on it go stale, its symbols disappear,
  and the dashboard's activity shows a deletion that never happened.
- **Evidence.** After appending 600 KB to `shop/receipt.py`: `relay update` → `deleted: shop/receipt.py`,
  `symbol shop/receipt.py: -receipt`, `stale: f2 receipt prints plain text`. When the file shrank back:
  `added: shop/receipt.py`. The dashboard's Recent activity shows `0 added, 0 changed, 1 deleted`. The 0.2.0 audit
  listed this as open; it still is.
- **Component.** `engine.snapshot` / `update` (files not read are absent from the snapshot).
- **Recommendation.** Keep ignored, oversized, unsupported and deleted as separate states. A file that exists but is
  over the limit is "too large to watch", its facts are "cannot be checked", not stale, and nothing is reported deleted.
- **Existing feature?** No; this is a fix.

### 4. Without `relay` on PATH, Claude Code shows raw shell errors — High
- **User problem.** If the plugin is installed but `relay` is missing (new terminal not opened, uninstalled, another
  machine), every hook fails with a localized PowerShell error that does not say what Relay is or how to fix it.
- **Evidence.** Headless Claude Code with `relay` removed from PATH: the SessionStart hook result was
  `relay : Termine 'relay' non riconosciuto come nome di cmdlet...` (exit 1, outcome error), and at exit
  `SessionEnd hook [relay hook session-end] failed:` followed by six lines of PowerShell error. docs/CLAUDE_CODE.md
  already says this happens "each turn" on prompts and Stop.
- **Component.** `hooks/hooks.json` (bare `relay hook ...` commands).
- **Recommendation.** Run hooks through a small wrapper that prints one clear line once (for example "Relay is not
  installed or not on PATH: see docs/INSTALLATION.md") and exits 0, so the session is not flooded every turn.
- **Existing feature?** Partly: `relay doctor` explains the problem, but only if the user knows to run it.

### 5. Hooks add about 1.4 s to every turn in an initialized project, and 0.55 s in every other project — Medium
- **User problem.** The plugin runs `relay hook prompt` on every prompt and `relay hook stop` on every Stop. The user
  waits for both, in every project once the plugin is enabled, even where Relay is not used.
- **Evidence.** Median of three runs: `session-start` 763 ms, `prompt` 707 ms, `stop` 701 ms in the demo project;
  `prompt` 554 ms and `session-start` 588 ms in an uninitialized folder, where they print nothing. `relay --version`
  alone takes 0.53 s (docs/BENCHMARK.md): almost all of it is Python start-up and imports.
- **Component.** CLI import time; hook design.
- **Recommendation.** A fast path for hooks that checks for `.relay/` and the trust list before importing the engine,
  Typer or tree-sitter. Measure again; target well under 200 ms outside projects.
- **Existing feature?** No.

### 6. Connecting Claude Code needs a local copy of the repository — High (first five minutes)
- **User problem.** The README's install line downloads only `install.py`. docs/CLAUDE_CODE.md then asks for
  `/plugin marketplace add <path to your copy>`: a user who followed the README has no copy. The GitHub form is
  documented as "not verified yet", although the repository is public.
- **Evidence.** README Installation table and docs/CLAUDE_CODE.md, lines 5 to 10.
- **Component.** Installation path, Claude Code docs.
- **Recommendation.** Verify `/plugin marketplace add danielemartelli954-blip/relay` in a real Claude Code session and
  make it the documented way; or have the installer print the exact next command for Claude Code and Codex.
- **Existing feature?** Yes, once verified.

### 7. 53 commands in one unordered help list — Medium
- **User problem.** `relay --help` prints 53 commands in source order (`init`, `update`, `fact`, `confirm`, `task`,
  `block`, `drop`, `decision`, ...), with `resume` 25th and `share` 12th. Nothing says which three to learn first.
  `--version` is shown as `--version <bool>`.
- **Evidence.** `relay --help | grep -cE "^\| [a-z]"` → 53.
- **Component.** CLI help.
- **Recommendation.** Group the existing commands (Typer `rich_help_panel`): Everyday, Project knowledge, Analysis,
  Several sessions and projects, Maintenance. No command renamed or removed.
- **Existing feature?** Yes: only presentation changes.

### 8. Several commands answer nearly the same question — Medium
- **User problem.** To learn "where are we", a user can run `relay`, `resume`, `brief`, `context`, `status`, `recover`,
  `digest` or `history`; for a handoff, `share`, `handoff` or `export` (documented as "same as `handoff`"). The
  difference between `share` (machine file) and `handoff` (readable file) is not in the names.
- **Evidence.** On the demo, `resume` and `brief` print the same two decisions; `status` repeats the first line of
  `relay`. `relay handoff` prints a path to `handoff.md`; `relay share` prints a path to `handoff.link`.
- **Component.** CLI, docs.
- **Recommendation.** Keep every command. In help, the default menu, the skill and the README, present `resume` (with
  `brief` folded in as its detail), and `share` as "the handoff". Describe the others as details or advanced.
- **Existing feature?** Yes.

### 9. A decision record's location is printed as its reason — Medium
- **User problem.** `resume`, `brief` and the dashboard print `decided: Keep prices in cents, because recorded in
  docs/adr/0001-cents.md`. "because recorded in" reads as the reason; the reason was never captured.
- **Evidence.** `relay resume` on the demo, two decisions found by `init`.
- **Component.** `init` decision detection, report wording.
- **Recommendation.** Store the file as the decision's source, leave the reason empty, and print "from
  docs/adr/0001-cents.md".
- **Existing feature?** Yes: decisions already have a source.

### 10. "next: no open task is ready" when there are no tasks — Low
- **User problem.** A new project with no tasks says no task "is ready", which suggests something is blocked.
- **Evidence.** `relay` right after `init`: `next: no open task is ready`. Same on the dashboard Overview and Projects.
- **Component.** `cli.py` lines 417 and 681, dashboard.
- **Recommendation.** "No open tasks. Add one with `relay task \"...\"`, or ask your agent to save." Distinguish "none"
  from "all blocked".
- **Existing feature?** Yes.

### 11. Small output defects a beginner notices — Low
- `relay` menu: `relay preflight F before changing a file`. The column cuts `FILE`.
- Plurals: `1 facts`, `1 risks`, `1 open tasks`.
- Two wordings for one error: `not initialized: run relay init` and `not initialized: run init` (`update`).
- `init` prints `Done in 0.1s` while the command took 0.63 s, and does not say what to do next (connect an agent, resume).
- **Component.** CLI. **Existing feature?** Yes.

### 12. The dashboard Overview repeats numbers and leads with tiles — Medium
- **User problem.** The first page shows seven count tiles ("1 projects", "0 autopilot running", "3 items to review",
  ...), then an activity chart, then the Inbox, which repeats "3 items to review". The project card shows the first line
  of the README with raw backticks (`` Run `python main.py`. ``).
- **Evidence.** Overview of the demo project, read from the page.
- **Component.** `dashboard/static/views.js` Overview.
- **Recommendation.** Lead with what needs attention (Inbox), the next task and the last change; keep counts small and
  move zero-value tiles (autopilot when off) out of the way. Render or strip Markdown in the project description.
- **Existing feature?** Yes: all data is already there.

### 13. Seventeen navigation entries, advanced ones mixed with daily ones — Medium
- **User problem.** The sidebar lists Overview, Inbox, Projects, Sessions, Activity, Replay, Memory, Tasks, Decisions,
  Lessons, Knowledge graph, Insights, Mesh, Handoffs, Context Inspector, Guide and System. Mesh and Insights sit with
  Memory and Tasks; Handoffs, a daily action, is near the bottom.
- **Evidence.** `NAV` in `dashboard/static/app.js`.
- **Component.** Dashboard navigation.
- **Recommendation.** Same pages, regrouped: Overview, Inbox, Projects, Activity, Handoffs, Memory up front; Tasks,
  Decisions, Lessons, Knowledge graph under Project intelligence; Context Inspector, Sessions, Replay under Continuity;
  Mesh, Insights under Advanced (collapsed); Guide and System under System.
- **Existing feature?** Yes.

### 14. The dashboard links to a document that does not exist — Low
- **Evidence.** System page, Integrations: "see docs/AGENTS.md" (`dashboard/api.py` line 294). There is no
  docs/AGENTS.md; the right pages are docs/CLAUDE_CODE.md and docs/AGENT_CAPABILITIES.md.
- **Existing feature?** Yes.

### 15. Docs say the coordination hooks never ran in a real session; they did — Medium (trust)
- **User problem.** The README Agents table says the coordination hooks are "not yet run in the product", and
  docs/CLAUDE_CODE.md says they are not yet tested "in a real session". docs/BENCHMARK.md records real Claude Code
  2.1.334 sessions with those hooks. Outdated "not tested" statements make the tested parts look untested.
- **Component.** README, README.it.md, docs/CLAUDE_CODE.md.
- **Recommendation.** One compatibility table, worded as in SUPPORTED_PLATFORMS.md, used everywhere.
- **Existing feature?** Yes.

### 16. Autopilot counters lose updates and can fail on Windows — Medium
- **User problem.** The watcher, `autopilot run --once` and the git hooks update `.relay/autopilot.json` by reading,
  changing and replacing it. Counters shown on the dashboard can be wrong, and on Windows a write can fail while
  another process reads the file.
- **Evidence.** Four processes each adding 1 to `batches` 25 times: the file ended at **24**, not 100, and one process
  raised `PermissionError [Errno 13]` on the replace.
- **Component.** `autopilot._beat`.
- **Recommendation.** Keep these counters in the existing state database (a transaction), or take a file lock around the
  read-modify-replace and retry on Windows sharing errors. `mesh.json` is a full rescan written whole, so last writer
  wins there is acceptable and should be documented as such.
- **Existing feature?** Yes: the state database already handles concurrent writers.

### 17. `drift` states uncertain names as missing — Medium (trust)
- **User problem.** `drift` says a documented name "is not in the code" when it is a library function the project
  uses but does not define, so a user may "fix" correct documentation.
- **Evidence.** README line with `` `dumps()` `` and `` `Decimal()` `` → `names dumps(), which is not in the code` and
  `names Decimal(), which is not in the code`. Built-ins (`sorted()`, `print()`) and dotted names (`json.dumps()`) are
  already skipped.
- **Component.** `drift`.
- **Recommendation.** Separate "file missing" (certain) from "name not defined in this project" (uncertain: may come from
  a library); say which, and do not count the uncertain ones as defects.
- **Existing feature?** Partly.

### 18. Secret protection misses common formats — Medium
- **User problem.** Users are told Relay skips secret files and masks tokens. Some common ones get through.
- **Evidence.** Read (not skipped): `kubeconfig`, `.kube/config`, `gcp-key.json`, `.docker/config.json`. Not masked:
  `Authorization: Bearer eyJ...` (JWT), `xoxb-...` (Slack), `-----BEGIN RSA PRIVATE KEY-----`, `DB_PASS=hunter2`.
  Skipped correctly: `.env*`, `secrets.yaml/json`, `.git-credentials`, `.aws/credentials`, `terraform.tfstate`, keys,
  `.pgpass`. Masked correctly: `password = ...`, `api_key: ...`, GitHub, AWS and Anthropic key formats, URL passwords.
- **Component.** `engine._is_secret`, `models.SECRETS`.
- **Recommendation.** Add these names and patterns, with tests. Keep saying it is not a scanner.
- **Existing feature?** Yes: extend the lists.

### 19. Sessions without an end look alive — Low
- **Evidence.** After two hook payload tests, the session-start text and the dashboard showed `claude-code ux-1 [idle]`
  and `ux-2 active`. A Claude Code session that ends without SessionEnd (crash, killed terminal) stays "active" until the
  stale timer (30 minutes) runs out. This is the documented design, but a new user just sees "2 live sessions".
- **Recommendation.** Show the age of the last signal next to "active" ("active, 2 min ago").

### 20. Codex cannot be validated on this machine — High (release gate)
- **Evidence.** `codex` is not installed and there is no `~/.codex`. The skill has never run in Codex (also in the
  0.2.0 audit).
- **Recommendation.** Needs the owner: install Codex and sign in, or keep "not verified" everywhere. Not something
  Stage 2 can fix.

## What works well (keep)

- `relay` outside a project prints three clear next steps; inside, a status line and a menu.
- `init` on the demo took 0.63 s and found two decisions and one TODO, each with its source.
- `update` lists exactly what changed; facts doubted by a change hold again when the code returns.
- `share` + `check` round trip: "the handoff still matches this project".
- Error messages for a missing file (`not a readable project file: nothere.py`) and unknown commands with a suggestion.
- Empty states on Lessons ("Nothing recorded. relay attempt ... adds one.") and Mesh ("run: relay mesh init").
- The installer's `--dry-run` shows exact commands and changes nothing; INSTALLATION.md already separates "The short
  way" from troubleshooting.
- The dashboard's Insights page shows counts only, no score.

## Revalidated open items from docs/RELAY_2_AUDIT.md

| Old item | Status now | Evidence |
|---|---|---|
| Codex never run | still open | finding 20 |
| One real-session benchmark | still open | docs/BENCHMARK.md |
| Files over 500 KB shown as deleted when they grow | **still open** | finding 3 |
| Mesh: Python and JS/TS only | still true (design) | docs/MESH.md |
| Secret masking is a short list | still true, gaps found | finding 18 |
| mesh/autopilot last writer wins | autopilot: **lost updates confirmed**; mesh: whole rescans, acceptable | finding 16 |
| drift reports library functions | **partly fixed**: dotted and built-in names skipped; bare library names still reported | finding 17 |
| Only Windows run | CI now runs Linux and macOS (108 tests each); no hand use there | SUPPORTED_PLATFORMS.md |
| No type checker | still none; mypy reports 61 errors | KNOWN_LIMITATIONS.md |

## Proposed order for Stages 2 and 3

1. Subfolder detection (2), oversized-file states (3), hook wrapper and fast path (4, 5): correctness and the
   first-session experience.
2. Save entry point and consistent wording (1, 8, 10, 11), grouped help (7).
3. Claude Code connection without a local copy, verified (6); outdated agent statements (15).
4. Dashboard Overview and navigation regrouping (12, 13, 14).
5. Autopilot counters (16), drift wording (17), secret lists (18).
6. Codex (20) when the owner can provide an environment.

No new command is proposed except possibly `relay save` (finding 1), and no new page.
