# CLI reference

Generated from the program. Add `--help` to any command.

## `relay agents-md`
Preview, then add, the Codex instructions. Existing text is never changed.
- `--write` Append the block to AGENTS.md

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

## `relay benchmark`
Compare reading every file with reading the handoff.
- `--quick`
- `--full`
- `--verify` Also check the handoff against the code.
- `--report` Write a Markdown report to this path.

## `relay block <task_id>`
Say why a task cannot move.
- `--reason`

## `relay brief`
A short text to give an assistant at the start of a session.
- `--level` tiny, standard or deep

## `relay check <file>`
Check a handoff you received against the code here. Saves nothing.

## `relay codex-skill`
Preview, then install or update, the Codex skill.
- `--write` Install it.
- `--project` In this project instead of your home.
- `--force` Replace a different version.

## `relay config <key> <value>`
Show or set a setting.

## `relay confirm <fact_id>`
Mark a fact as checked again.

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

## `relay done <task_id>`
Close a task. Without --tested it is recorded as unverified.
- `--tested` How you checked it works.

## `relay drift`
Documentation that names files which no longer exist.

## `relay drop <task_id>`
Close a task that will not be done.

## `relay export`
Export the handoff (same as `handoff`, HTML by default).
- `--format`
- `--output`

## `relay fact <statement>`
Note something about the project, watching the file it comes from.
- `--file`
- `--start`
- `--end`

## `relay handoff`
A readable handoff for a person.
- `--format`
- `--output`

## `relay history`
What happened, oldest first.
- `--filter` Keep events containing this text.

## `relay impact <file>`
What may break if this file changes.

## `relay init`
Record the project and propose risks and decisions found in it.
- `--depth` quick, standard or deep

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

## `relay restore <file>`
Put a backup back.
- `--yes` Replace the current state.

## `relay resume`
Where work stopped and what to do next, from what is recorded.

## `relay search <query>`
Find facts, decisions, tasks, events and symbols that contain every word.
- `--limit`

## `relay share`
Write .relay/handoff.link.
- `--summary` What the project is and where it stands.
- `--format` link or svg

## `relay stats`
Size of what Relay keeps.

## `relay status`
Counts of what Relay knows.

## `relay task <title>`
Add an open task.
- `--priority`
- `--file` A file it concerns. Repeatable.
- `--after` A task id that must close first. Repeatable.

## `relay uninstall`
Delete everything Relay stored in this project, and its git hook lines.
- `--yes` Really delete .relay/

## `relay update`
Show only what changed since the last update.
- `--dry-run` Show without saving.
- `--since` List git changes since a commit, saving nothing.

## `relay verify`
Exit with an error if any fact or decision can no longer be trusted.
- `--json`

## `relay why <target>`
Why is this line like this? Decisions, history and tests for file:line.
