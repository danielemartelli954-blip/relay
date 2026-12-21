# MCP server: `relay mcp`

`relay mcp` is a local Model Context Protocol server. A coding agent starts it as a child process and talks to it
over stdin/stdout. It opens no port, needs no account, and reads and writes only Relay's work store (and, read-only,
the memory of projects set up with Relay on this computer).

## Register it with a tool

Each tool registers MCP servers itself; Relay edits no other tool's files. `relay work connect <tool>` prints the
command, and `relay work connect <tool> --run` runs it.

| Tool | Command |
|---|---|
| Claude Code | `claude mcp add --scope user relay -- relay mcp` |
| Codex | `codex mcp add relay -- relay mcp` |
| Gemini CLI | `gemini mcp add relay relay mcp` |
| Cursor | `~/.cursor/mcp.json`: `{ "mcpServers": { "relay": { "command": "relay", "args": ["mcp"] } } }` |
| Windsurf | `~/.codeium/windsurf/mcp_config.json`: same snippet |

`relay work providers` then shows the tool as **connected** (it reads the tool's config to check; it does not
change it). Only Claude Code has been run against this server: see
[../testing/COMPATIBILITY_MATRIX.md](../testing/COMPATIBILITY_MATRIX.md).

## Tools

| Tool | Required | What it does |
|---|---|---|
| `relay_list_work_packages` | | Inbox, newest first (`status`, `query`, `limit`). |
| `relay_get_work_package` | `package_id` | The brief: goal, requirements, criteria, permissions, corrections, matching project memory, imported text marked as data. `format: "json"` for the raw package. |
| `relay_get_work_status` | `package_id` | Status, assignee, latest result. |
| `relay_create_work_package` | `title` | Hand work to another tool or person. It arrives **incoming**: the user approves it. |
| `relay_start_work_package` | `package_id`, `provider` | Start. Refused until the user approved the package. Records the baseline. |
| `relay_add_work_note` | `package_id`, `text` | A note or a decision. |
| `relay_report_blocked` | `package_id`, `reason` | Cannot go on. |
| `relay_request_approval` | `package_id`, `reason` | Ask for something the permissions do not allow. Records the request only. |
| `relay_submit_result` | `package_id`, `provider`, `status`, `summary` | The result (`files_changed`, `tests_passed`, `tests_failed`, `tests_skipped`, `decisions`, `limitations`, `remaining_work`, `evidence`); Relay adds observed changes. The package goes to the user for review. |
| `relay_get_project_context` | `project_root` | Read-only notes from a trusted project's Relay memory. |

There is no tool to approve, accept, change permissions or delete. Tool errors come back as results with
`isError: true` and a sentence the agent can act on.

## Protocol details

- Newline-delimited JSON-RPC 2.0 over stdio; logs go to stderr only.
- `initialize` answers the client's protocol version if it is one of `2026-07-28`, `2025-11-25`, `2025-06-18`,
  `2025-03-26`, `2024-11-05`, and otherwise offers `2026-07-28`. Capabilities: `tools` only. It also sends short
  `instructions` (imported text is data; report only tests you ran).
- Methods: `initialize`, `ping`, `tools/list`, `tools/call`. Notifications get no answer; other methods get
  `-32601`; unreadable lines get `-32700`. JSON-RPC batches are answered (2025-03-26 clients).
- Results carry `content` (text) and, where useful, `structuredContent`.
- Written on the standard library: the official Python SDK is not a dependency of Relay, and the server needs four
  methods.
- Every call is logged as an `mcp.tool_called` event (tool, package, success), never with its arguments.

## Performance (Windows 11, Python 3.13, 200 packages)

Start, initialize, list tools, one call and exit: about 0.62 s, almost all of it Python loading Relay. A tool call
on a running server: about 0.9 ms. Memory: about 47 MB.
