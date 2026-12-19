# Troubleshooting

Start with `relay doctor` (in a project: `relay doctor --full`). Each problem it finds comes with the command that fixes
it. Installation problems (Python, pip, PATH, proxies, Claude Code not finding relay, and more) each have a section in
[INSTALLATION.md](INSTALLATION.md#if-something-goes-wrong).

## Messages

| Message | What it means | What to do |
|---|---|---|
| `relay` not found | the program is not on PATH, or the terminal was opened before installing | open a new terminal; then see INSTALLATION.md |
| `not initialized: run relay init` | neither this folder nor any parent folder up to the Git root has `.relay/` | `relay init` in the project root |
| `There is Relay memory in ..., but it was not set up on this machine, so it was ignored` | a parent folder has a `.relay/` that was not created or restored on this computer; Relay does not read or write it | if it is not yours, `relay init` here. If it is yours and you trust it, run relay from that folder |
| `... is already a Relay project and this folder is inside it` | `relay init` was run in a subfolder of a project | nothing to do: commands run from here use that project. A separate Git repository inside it can have its own |
| `too large or binary to watch now (not deleted; last known content kept)` | a watched file grew past 500 KB or became binary | nothing is lost; facts on it are checked again once it is readable |
| Claude Code: a hook error at session start mentioning `relay` | `relay` is not on the PATH Claude Code sees | run `relay doctor` in a terminal; reopen Claude Code after installing |
| `already initialized: run update` | init was run before; nothing was changed | `relay update` |
| `the state is damaged` | `.relay/state.db` cannot be read | `relay restore <backup> --yes` (the damaged file is kept in `.relay/backups/`), or `relay uninstall --yes` then `relay init` |
| `cannot use the state right now` | another relay process is writing | try again; if it repeats, check that no relay process is stuck |
| `this state was written by a newer Relay` | the project was used with a newer version | upgrade Relay (UPGRADING.md) |
| `not a readable project file` | the file is outside the project, a secret, binary, over 500 KB, or missing | point the fact at a source file inside the project |
| `which session?` | a coordination command needs a session id | pass `--session <id>` (printed by `relay session start` and by the Claude Code hook) or set `RELAY_SESSION` |
| `the coordination state is damaged` | `.relay/coord.db` cannot be read; it holds only live coordination | stop every session, move `.relay/coord.db` aside, run the command again |

## Situations

**Facts show as "to check" after switching branches.** Relay doubts a fact when the lines it watches change. When you
switch back and run `relay update`, facts whose code is exactly as before hold again. If the code really changed, read
it and run `relay confirm <id>`, or retire the fact.

**The Claude Code hooks print nothing.** Hooks speak only in projects initialized on this machine. Run `relay init` (or
`relay restore`) in the project, and check `relay doctor`: "hooks trust this project". Also check that Claude Code was
opened after Relay was installed, so it sees `relay` on PATH.

**The agent does not use Relay when asked to resume.** The SessionStart hook tells it to; if it still reads files first,
ask "use the relay skill to resume", or type `/relay`.

**A restore went wrong.** Every restore keeps the state it replaced in `.relay/backups/before-restore-*.db`.
Restore that file to go back.

**Something was interrupted (crash, power loss, killed process).** Relay saves in transactions: an interrupted write is
rolled back the next time the state is opened. `relay verify --full` confirms the state is whole; `relay recover` shows
what changed since the last checkpoint.

**`relay init` is slow.** It reads and parses every source file once; about 11 s for 2,300 files on the measured machine.
Later commands only look at what changed.

**Too many `drift` findings.** Missing files are listed first and are certain. The second list, functions the code never
mentions, includes library functions your project does not use: check those by hand.

## Asking for help

1. `relay support` shows a diagnostic report: versions, system, how Relay was installed, which agents it sees, the
   state's health and size. It contains no source code, project notes, conversations, environment variables or
   credentials, and replaces folder names and your user name with placeholders. Nothing is saved or sent.
2. If you are happy with it: `relay support --output relay-report.md --yes`.
3. Open an issue at https://github.com/danielemartelli954-blip/relay/issues and attach the file.

Security problems: do not open a public issue; see [SECURITY.md](../SECURITY.md).
