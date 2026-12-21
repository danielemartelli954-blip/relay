# CLI reference

Generated from the program. Add `--help` to any command.

## `relay`
With no command: the project's open tasks, facts to check, next step (the one written at the last save, otherwise the first open task) and last save, then the commands to type next. In a terminal it then offers a numbered menu (resume, context, preflight, save, attempt, search, verify); Enter quits. In a folder without Relay state it says so and creates nothing. `relay --help` lists every command, in groups (Everyday, Project knowledge, Questions about the code, Several sessions and projects, Setup and care).

Every command works from any folder inside a project: Relay uses the nearest parent folder with `.relay/state.db`, and stops looking at a Git repository's root or your home folder. A parent folder is used only if the project was set up on this computer (`relay init` or `relay restore` there): memory placed above you by someone else is ignored. File arguments are read relative to where you are. `relay init` refuses to start a second memory inside a project, unless the folder is a separate Git repository.

## `relay agents-md`
Preview, then add, the Codex instructions. Existing text is never changed.
- `--write` Append the block to AGENTS.md

## `relay attempt <approach>`
Record an approach that was tried, so nobody repeats a known failure.
- `--outcome` failed, worked or partial (default failed)
- `--lesson` What it taught
- `--file` A file it concerned; repeat for more. Must exist in the project

## `relay autopilot config`
Create .relay/config.toml if missing and show the settings in use.

## `relay autopilot install-hooks`
Preview, then add, the post-commit and post-merge lines.
- `--write` Change .git/hooks.
- `--remove` Take Relay's lines out.

## `relay autopilot logs`
The last updates.
- `--tail`

## `relay autopilot run`
Watch this project (Ctrl+C to stop), or update once.
- `--once`
- `--quiet`
- `--debounce` Default: config.toml, else 5.

## `relay autopilot status`
Is it running, and what did it do last.

## `relay backup`
Copy the state, to keep it or move it to another machine.
- `--output` Default: .relay/backups/

## `relay benchmark [suite]`
Compare reading every file with reading the handoff; or `relay benchmark coordination`.
- `suite` coordination: measure the coordination layer on a synthetic project
- `--quick`
- `--full`
- `--verify` Also check the handoff against the code.
- `--report` Write a Markdown report to this path.
- `--trials` coordination: trials per case. Default: 3
- `--json` coordination: print the measurements as JSON

`relay benchmark coordination` creates a synthetic project in a temporary folder, runs the real `relay` command in a new process for every step, with sessions marked simulated, and deletes the folder at the end. It measures conflict detection against fixed expected results, claims at the same moment under the strict policy, the event log under concurrent writers, time per command and hook, recovery after a checkpoint and stale-handoff detection. It runs no agent, estimates nothing and gives no overall score. About two minutes with 3 trials.

## `relay block <task_id>`
Say why a task cannot move.
- `--reason`

## `relay brief`
A short text to give an assistant at the start of a session: the last save's line and the next step (kept at every level), changed files, open tasks, facts (those to check again first), the 5 latest decisions and the 3 latest failed attempts. The SessionStart hook gives the tiny level by itself. For people, `relay resume` reads better.
- `--level` tiny, standard or deep

## `relay check <file>`
Check a handoff you received against the code here. Saves nothing. It reads the `.relay/handoff.link` that `relay share` (or `relay handoff`) writes; given the Markdown copy, it checks the `handoff.link` next to it instead. Exits 1 only when something changed since the handoff was written; facts the sender had already marked stale are listed as `note:` lines and do not fail the check.

## `relay checkpoint [note]`
Save a short, durable note of where work stands (not a transcript): the note, the next task, the number of open tasks, and the files changed since the previous checkpoint. Runs `relay update` first. With no note, or with `--list`, shows the last 20.

## `relay codex-skill`
Preview, then install or update, the Codex skill.
- `--write` Install it.
- `--project` In this project instead of your home.
- `--force` Replace a different version.

## `relay config <key> <value>`
Show or set a setting.

## `relay confirm <fact_id>`
Mark a fact as checked again.

## `relay context`

What the next session will receive, and why each item is in or out.

```
relay context [--level tiny|standard|deep] [--budget N] [--pin KEY] [--exclude KEY] [--clear KEY] [--json]
```

Keys look like `fact:f1`, `task:t2`, `decision:d1`. Facts that need rechecking cannot be excluded. Token counts are estimates (characters / 4).

## `relay dashboard`

Open the local web dashboard. See [DASHBOARD.md](DASHBOARD.md).

```
relay dashboard [--port 8787] [--no-browser] [--readonly] [--project <folder>]
```

## `relay decision <title>`
Record a decision, why it was taken and what it explains.
- `--reason`
- `--alternative` An option that was rejected. Repeatable.
- `--at` The code it explains: file:line.
- `--commit`
- `--author`
- `--supersedes` The decision id this one replaces.

## `relay digest`
What happened in a period, such as 1d, 7d or 30d.
- `--period`
- `--format`
- `--output`

## `relay doctor`
Check the installation and this project, and say how to repair problems.
- `--full` Also check every stored item, backups, the handoff and Git

### `relay support`
A diagnostic report to attach to a GitHub issue. Shown in full first; nothing is sent anywhere. It holds versions, the system, how Relay was installed, which agents it sees, the state's health, size and settings, and the result of `relay doctor --full`; never source code, project notes, conversations, environment variables or credentials. Folder names and your user name are replaced with `<project>`, `<home>`, `<user>`.
- `--output` Save the report to this file (after you have read it)
- `--yes` Save without showing it again
- `--keep-paths` Keep folder names and your user name in the report

## `relay done <task_id>`
Close a task. Without --tested it is recorded as unverified.
- `--tested` How you checked it works.

## `relay drift`
Documentation that names files which do not exist (certain), and `functions()` the project's code never mentions (not proven wrong: the name may come from a library). It cannot tell whether the prose is still true.

## `relay drop <task_id>`
Close a task that will not be done.

## `relay export`
Export the handoff (same as `handoff`, HTML by default).
- `--format`
- `--output`

## `relay fact <statement>`
Note something about the project, watching the file it comes from.
- `--file` The file it comes from. Relay marks the fact CHECK AGAIN when that file (or those lines) change.
- `--start` First line it is about (optional)
- `--end` Last line it is about (optional)

## `relay handoff`
A Markdown or HTML handoff for a person to read: where things stand and the next step, open tasks, decisions, facts and failed attempts. After a save it also refreshes `.relay/handoff.link` (the file another agent and `relay check` read) keeping the summary `relay share --summary "..."` wrote, or with the last save's line when there is no link yet.
- `--format` md, html or json
- `--output` Where to write it (default: .relay/handoff.<format>)

## `relay history`
What happened, oldest first.
- `--filter` Keep events containing this text.

## `relay impact <file>`
What may break if this file changes.

## `relay init`

If the folder already contains Relay memory that was not set up on this computer (a clone, a download, a copied or moved project), Relay refuses to read it. `relay init --trust` accepts that memory. Only use it if the project is yours or you trust where it came from.
Record the project and propose risks and decisions found in it.
- `--depth` quick, standard or deep

## `relay lessons [query]`
What was tried before and what it taught, newest first, filtered by words.

## `relay mesh impact <project>`
What changed in a project since the baseline, and who uses it. Writes a guide.

## `relay mesh init`
Find the projects in this folder and how they use each other.

## `relay mesh migrate <project>`
Preview (or apply) the renames; list what needs a person.
- `--write` Change the files.

## `relay mesh status`
What the baseline knows.

## `relay mesh sync`
Accept the current code as the new baseline.

## `relay preflight <file-or-folder>`
Before a significant change: current decisions that mention it or point at it, attempts on it, open tasks on it, facts whose evidence there changed, files that import it (Python, JavaScript, TypeScript; single files only) and test files to run. Reads only.
- `--json` Machine-readable output

## `relay restore <file>`
Put a backup back. The backup is checked first, and the state it replaces (even a damaged one) is kept in `.relay/backups/before-restore-*.db`.
- `--yes` Replace the current state.

## `relay resume`
Where work stopped and what to do next, from what is recorded: the last recorded change, the last save (its note, next steps and reported tests), files changed since, each fact to check again with its text (the first five), open tasks, the 5 latest decisions, the newest failed attempt (with `relay lessons` for the rest) and the next task. With no task ready, the next step from the last save is shown.

## `relay save [note]`
Save where work stands in one step: what changed in the files since the last save (as `relay update`), then a checkpoint the next session resumes from. Without a note it only updates and asks for one line. Saving the same note again with nothing changed adds no new checkpoint. A save without `--next` keeps the next step of an earlier save (it says so) until a task is closed or a new `--next` is given.
- `--next` The next step; repeat
- `--test` A test you ran and its result; repeat
- `--session` Your session id, when several sessions share the project

## `relay search <query>`
Find facts, decisions, tasks, events and symbols that contain every word.
- `--limit`

## `relay share`
Write .relay/handoff.link (format 1.1, see FORMAT.md): summary, facts, open tasks, recent decisions, the next step from the last save and up to 5 failed attempts.
- `--summary` What the project is and where it stands.
- `--format` link or svg

## `relay stats`
Size of what Relay keeps.

## `relay status`
Counts of what Relay knows.

## `relay task <title>`
Add an open task.
- `--priority` high, medium or low
- `--file` A file it concerns. Repeatable.
- `--after` A task id that must close first. Repeatable.

## `relay uninstall`
Delete everything Relay stored in this project, and its git hook lines. The preview says how many backups `.relay/backups/` holds: copy them elsewhere first if you may want them.
- `--yes` Really delete .relay/

## `relay update`
Show only what changed since the last update.
- `--dry-run` Show without saving.
- `--since` List git changes since a commit, saving nothing.

## `relay verify`
Exit with an error if any fact or decision can no longer be trusted.
- `--json`
- `--full` Also check the databases, every stored item and the handoff. Read-only; exits 1 if any check fails.

## `relay why <target>`
Why is this line like this? Decisions, history and tests for file:line.

## Coordination (0.4.0)

Several sessions on one repository. State in `.relay/coord.db`, shared by every git worktree. `--session` defaults to the `RELAY_SESSION` environment variable. Exit code 3 means the coordination policy refused the action. Protocol: [RELAY_COORDINATION_PROTOCOL.md](RELAY_COORDINATION_PROTOCOL.md).

### `relay sessions`
Sessions on this project with task, branch, worktree, scope, status (and where it came from) and claims, then conflicts. Status comes from events only: no signal for 30 minutes is `stale`, for 24 hours `unknown`.
- `--all` Include ended and long-silent sessions
- `--provider <name>` Only this provider
- `--prune` Forget sessions silent past `expire_hours` and old events
- `--json` Machine-readable output

### `relay session start|show|status|end`
- `start --provider <name> [--id <provider's id>] [--task "..."] [--scope <path or glob>]... [--simulated] [--json]` registers or refreshes a session and prints its id. `--simulated` marks a test or demo session.
- `show <id> [--json]` declared work, claims, checkpoints, recent events and conflicts. No conversation content.
- `status [<id>] [starting|active|idle|waiting_for_approval|paused] [--json]` a heartbeat, optionally with a new status.
- `end [<id>] [--completed] [--by-user]` ends the session and releases its claims.

### `relay preflight --task --scope --session`
With `--task` or `--scope`, records the session's work intent and lists other live sessions and overlaps; with one existing file in `--scope` it also runs the file preflight. `relay preflight <file-or-folder>` alone is unchanged.

### `relay claim <resource>`
Tell other sessions you are working on something. Advisory: it warns, it does not lock files. Claiming again renews it.
- `--type file|directory|glob|module|api|migration|config|service|port|environment` (default file)
- `--session <id>`, `--minutes <n>` (default 120), `--reason "..."`, `--priority low|normal|high`
- `--accept-conflict` Take it even when the policy is review or strict and it overlaps
- `--json`

### `relay release <claim_id>`
Give a claim back. `--session <id>`; `--force` releases another session's claim and records it as overridden.

### `relay claims`
Live claims. `--all` includes released and expired; `--session <id>`; `--json`.

### `relay conflicts`
Overlaps between live sessions, each with kind, severity, confidence, evidence and a suggestion. `--resolve <id> --note "..."` marks one handled until the claims or scopes change; `--all` shows handled ones; `--json`.

### `relay checkpoint` options added in 0.4.0
`--name`, `--objective`, `--done` (repeat), `--doing` (repeat), `--next` (repeat), `--test` (a result as reported; repeat), `--session`, `--milestone`, `--show <id>`, `--diff <a> --diff <b>`, `--export <id>` (JSON), `--delete <id> --yes`.

### `relay recover`
A recovery brief from the latest valid checkpoint (or `--from <id>`): what it recorded, files added, deleted and changed since, uncommitted changes, open tasks, facts to check again, past failures, other sessions and conflicts, and what is uncertain. It is not the previous conversation. `--json`.

### `relay proof <task_id>`
Record what backs a finished task: `--criterion`, `--needs-test`, `--test "<command: result>"`, `--evidence`, `--limitation`, `--file`, `--verified-by <person>` (needs a test). Status is implemented, tested or verified from what was given; Relay runs no tests. With no option, lists the proofs for the task.

### `relay coordination [key value]`
Show or change `policy` (advisory, review, strict), `stale_minutes`, `expire_hours`, `claim_minutes`, `event_days`.

### `relay event emit <type>` and `relay event log`
`emit` records a protocol event: `--session`, `--payload '{...}'` (JSON object, at most 8000 characters), `--idempotency-key`, `--source`, `--evidence`. `log` prints events in order: `--since <seq>`, `--session`, `--follow`, `--interval`, `--json`.

### `relay protocol schemas`
Prints the event types and JSON Schemas; `--write <folder>` writes them.

### `relay demo coordination`
Two simulated sessions, labelled as such, on a synthetic project in a new temporary folder (or `--dir`, empty or a previous demo with `--reset`). Relay's side is real: registry, claims, conflict detection with the import graph, checkpoint, handoff and recovery. It never touches another folder.

## `relay work`

Work packages between AI tools ([architecture/WORK_EXCHANGE.md](architecture/WORK_EXCHANGE.md)). With no
subcommand: what needs you, what is ready, what is being worked on. Ids accept any unique prefix of 4+ characters.

| Command | What it does |
|---|---|
| `relay work list` | Packages, newest first. `--status`, `--query`, `--provider`, `--all` (archived too), `--json`. |
| `relay work create [title]` | `--goal`, `--text` / `--stdin` / `--paste` / `--text-file` (a spec, kept as imported data), `--from`, `--project`, `--type`, `--priority`, `--accept` (repeat), `--constraint` (repeat), `--file` (repeat), `--to`, `--ready` (approve now; interactive terminal only), `--json`. |
| `relay work paste` | Same, from the clipboard. `--from`, `--project`, `--to`, `--title`, `--json`. |
| `relay work show <id>` | The package and its results. `--for-agent` (the brief an agent reads), `--history`, `--json`. |
| `relay work suggest <id>` | Providers ranked for this package, from what is installed and the kind of work. |
| `relay work open <id>` | Route it (`--to`, or its preferred provider), approve it if run in an interactive terminal, and print the one line to give the tool. `--launch` opens the tool, `--copy/--no-copy`, `--json`. |
| `relay work approve <id>` | Approve with its permissions. Interactive terminal only; exit code 4 otherwise. |
| `relay work start <id>` | `--provider`: the tool starts; Relay records a baseline of the project's files. Refused until approved. |
| `relay work block <id> --reason` / `unblock <id>` | Blocked and back to ready. |
| `relay work note <id> <text>` | `--kind` note, decision, blocker... |
| `relay work result <id>` | `--status` completed, partial, blocked, failed, needs_review; `--summary`; `--provider`; `--file`, `--test`, `--failed-test`, `--skipped`, `--decision`, `--limitation`, `--remaining`, `--evidence` (repeat); `--session`; or `--from-json <file>`; `--json`. Relay adds observed changes; the package goes to review. |
| `relay work review <id> --to <provider>` | Chat tools: a review request on the clipboard. Coding agents: a read-only review package of its own. |
| `relay work feedback <id> <text>` | Attach a review from another AI (`--from`), kept as untrusted. |
| `relay work accept <id>` | Accept the latest result: completed. Interactive terminal only. |
| `relay work rework <id>` | Back to ready with `--corrections` and/or `--use-review`; `--to` another provider. |
| `relay work fail <id> --reason` / `archive <id>` | Give up (can be retried) / hide (nothing deleted). |
| `relay work export <id>` / `import <file>` | One portable `.relaywork.json` file / import it (arrives incoming, unapproved). |
| `relay work providers` | Each tool and how it is really connected here. `--json`. |
| `relay work connect <provider>` | The tool's own MCP registration command; `--run` runs it. |
| `relay work summary` | JSON counts for the Companion and status bars. |
| `relay work events` | Event log as JSON lines. `--since <seq>`, `--limit`. |
| `relay work schema` | JSON Schemas; `--write` writes them to `docs/protocol/`. |
| `relay work doctor` | Checks the store. |
| `relay work bridge install --extension-id <id>` / `status` / `uninstall` | The browser extension's native messaging host. `--browser chrome, edge, brave, chromium`. |

## `relay mcp`

Runs the local MCP server on stdin/stdout, for an AI tool to start ([integrations/MCP.md](integrations/MCP.md)).
