# Claude Code

Install the CLI first ([INSTALLATION.md](INSTALLATION.md)), then add this repository as a plugin marketplace:

```
/plugin marketplace add <path to your copy>
/plugin install relay@relay
```

After publication the first line can be `/plugin marketplace add danielemartelli954-blip/relay` (not verified yet).

- `/relay` or "save where we are": the skill records what is new and writes a handoff.
- Session start: a short brief, only in projects where you ran `relay init` on this machine.
- Session end: the state is updated. Neither hook calls a model on its own.
- Coordination: the hooks also register the session under Claude Code's own `session_id`, mark it active (`UserPromptSubmit`), idle (`Stop`) or waiting for approval (`Notification`, permission prompts), save a checkpoint before compaction (`PreCompact`) and print the recovery brief after it, and end the session at `SessionEnd`. Other live sessions and overlaps are printed at start. See [AGENT_CAPABILITIES.md](AGENT_CAPABILITIES.md).

Since 0.4.0 the plugin runs `relay hook` on every prompt and every Stop as well, so `relay` must be on your PATH; if it is not, Claude Code reports a hook error each turn. Outside trusted, initialized projects the hooks do nothing.

Tested with `claude -p`: the start and end hooks, and the skill with an earlier version of its instructions. The coordination hooks are tested with the payloads from Claude Code's hooks reference, not yet in a real session.

### Optional: deny edits to claimed files

Only with `relay coordination policy strict`. Add to your project's `.claude/settings.json`:

```json
{ "hooks": { "PreToolUse": [ { "matcher": "Edit|Write",
  "hooks": [ { "type": "command", "command": "relay hook pre-tool-use" } ] } ] } }
```

An edit to a file that another live session in the same checkout has claimed is then denied, with the claim and how to release it. Under the other policies the hook does nothing.
