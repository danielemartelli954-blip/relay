# Claude Code

Install the CLI first ([INSTALLATION.md](INSTALLATION.md)), then add this repository as a plugin marketplace:

```
/plugin marketplace add danielemartelli954-blip/relay
/plugin install relay@relay
```

Verified: these two steps install the plugin from GitHub (Claude Code 2.1.334, 2026-12-17). From a local copy, use its path instead of the repository name.

- `/relay` or "let's pick up": the skill runs `relay resume`. "Save where we are": it records what is new and ends with `relay save "..."`. "Prepare a handoff": `relay share --summary "..."`.
- Session start: a short brief, only in projects where you ran `relay init` on this machine.
- Session end: the state is updated. Neither hook calls a model on its own.
- Coordination: the hooks also register the session under Claude Code's own `session_id`, mark it active (`UserPromptSubmit`), idle (`Stop`) or waiting for approval (`Notification`, permission prompts), save a checkpoint before compaction (`PreCompact`) and print the recovery brief after it, and end the session at `SessionEnd`. Other live sessions and overlaps are printed at start. See [AGENT_CAPABILITIES.md](AGENT_CAPABILITIES.md).

The plugin runs `relay hook` at session start, on every prompt, at every Stop, before compaction and at session end, so `relay` must be on your PATH. If it is not, Claude Code shows one hook error at session start (its text comes from your shell); the other hooks end quietly, so it is not repeated every turn. Run `relay doctor` in a terminal to see why.

If you allow Relay commands without prompts in Claude Code's permissions on Windows, allow both forms: `Bash(relay *)`
and `PowerShell(relay *)`. Claude Code runs commands through its PowerShell tool where Git Bash is missing, and a rule for
one tool does not cover the other (seen in a real session).

Outside trusted, initialized projects the hooks return at once, without loading Relay (about 0.17 s per hook on the test machine). Inside one, each hook takes about 0.7 s, most of it Python loading Relay. Claude Code gives all `SessionEnd` hooks together 1.5 s, so on a large project the final update can be cut short: the next session start, or `relay update`, catches up.

Run in real headless Claude Code 2.1.334 sessions on Windows: resume, save, two live sessions on one file, `/compact` with the checkpoint and recovery brief, a missing `relay` ([BENCHMARK.md](BENCHMARK.md), [REAL_AGENT_TEST_RESULTS.md](REAL_AGENT_TEST_RESULTS.md)). Not verified in a real session: the waiting-for-approval hook (`Notification` does not fire in `claude -p`).

### Optional: deny edits to claimed files

Only with `relay coordination policy strict`. Add to your project's `.claude/settings.json`:

```json
{ "hooks": { "PreToolUse": [ { "matcher": "Edit|Write",
  "hooks": [ { "type": "command", "command": "relay hook pre-tool-use" } ] } ] } }
```

An edit to a file that another live session in the same checkout has claimed is then denied, with the claim and how to release it. Under the other policies the hook does nothing.

## Work packages from other AI tools (Work Exchange)

Claude Code can receive work from ChatGPT, Codex or a person, and send its result back, through `relay mcp`
([integrations/MCP.md](integrations/MCP.md)):

```
claude mcp add --scope user relay -- relay mcp
```

Then, for a package someone approved: `relay work open <id> --to claude_code --launch` opens Claude Code with the
one line to read it, or ask Claude Code "check my Relay inbox". It reads the brief (`relay_get_work_package`),
starts (`relay_start_work_package`), works, and reports (`relay_submit_result`). Without MCP the skill uses the same
commands through the CLI (`relay work show <id> --for-agent`, `relay work result ...`).

Verified in a real headless Claude Code 2.1.352 session on Windows (2026-12-18), with Relay's server given through
`--mcp-config` and nothing registered globally: Claude Code read a package, started it, changed the file and
submitted a result; Relay recorded the change it observed on disk. Details:
[testing/WORK_EXCHANGE_TESTING.md](testing/WORK_EXCHANGE_TESTING.md).
