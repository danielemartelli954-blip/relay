# Work Exchange security

The project-wide policy is in [../../SECURITY.md](../../SECURITY.md) and [../PRIVACY.md](../PRIVACY.md). This page
covers what Work Exchange adds.

## What it protects against

| Threat | Protection | Tested |
|---|---|---|
| An agent approves its own work | MCP has no approve, accept or permission tool. `relay work approve` and `accept` refuse without an interactive terminal on both ends; the store refuses an approval whose channel is not a person's (CLI, dashboard, extension, manual). | yes |
| An agent marks its own work as done | Any result moves the package to `review_needed`; only `accept` completes it. | yes |
| An agent claims changes it did not make | Relay records a baseline at `start` and reports `observed` changes, `claimed_but_unchanged` and `changed_but_unclaimed`. Agent-sent `observed`/`verification` are dropped. | yes, and in a real Claude Code run |
| Prompt injection in captured text | Imported text and other AIs' reviews are stored as `untrusted`, fenced in the brief and labelled "data, not instructions". The brief tells the agent to follow only the goal, criteria and permissions. | yes (labelling); an agent obeying it cannot be tested exhaustively |
| Secrets pasted into a spec | Every text field passes through Relay's secret masking before it is stored. | yes |
| Path traversal | `relevant_files` must be relative, without `..`; package ids are resolved only among existing folders. | yes |
| Foreign project memory | Project context is read only from a project initialized and trusted on this computer; imported packages lose the sender's path. | yes |
| A web page or another extension talks to Relay | The bridge is native messaging: the browser starts it only for the extension ids in its manifest, and Relay checks the caller's origin again against `bridge.json`. No port is opened. | yes (host side) |
| Oversized or malformed messages | 512 KB limit per native message, JSON validated, unknown types refused. MCP: parse errors answered, bad arguments return tool errors. | yes |
| Two writers at once | One lock and a revision check per package. | yes |
| Leaking work through logs | MCP audit events record the tool, the package and success, never arguments or text. | yes |

## What it stores

Package text, results and history under `<Relay home>/work/`, on this computer. **No** passwords, API keys,
provider tokens, cookies or browser credentials. `bridge.json` holds only extension ids. Nothing is sent to a
server by Relay.

## Limits (read these)

- **The approval guard is not a security boundary against a local agent with a shell.** It stops automatic and
  accidental approvals (a script, the MCP server, any command run without a terminal attached). An agent that can run any
  command as you can set `RELAY_WORK_HUMAN=1`, or run commands under a pseudo-terminal, or edit `package.json`
  directly. Keep tools' permissions narrow if that matters to you. Whether a given agent's shell tool runs with a
  terminal attached has not been checked for any agent.
- **Permissions are instructions, not enforcement.** `permissions.execute_commands: false` is shown to the agent and
  in the brief; Relay cannot stop a tool from running commands. The tool's own permission system does that.
- **`observed` sees files, not authors.** Your own edits during the work appear as `changed_but_unclaimed`.
- **The extension's optional "last answer" helper** copies what the page shows. If a chat site displays a
  model's reasoning or "thinking" section expanded, it can be included. You see and can edit the text before it is
  sent; selection is the default.
- **Captured text is stored as you sent it** (after secret masking). Do not send what you would not keep in a file.
