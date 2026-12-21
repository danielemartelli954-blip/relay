# MCP, A2A and browser bridge

## MCP (`relay mcp`, stdio, `work/mcp.py`)

- **Protocol**, raw session with the installed binary: `initialize` answered (protocolVersion 2025-06-18, serverInfo relay 0.6.0, instructions); `tools/list` returned the 10 tools; `tools/call relay_create_work_package` created an `incoming` package; a call missing an argument came back as `isError: true` with a readable message, not a crash.
- **Real client**: Claude Code 2.1.352 connected through `--mcp-config` (isolated file, `--strict-mcp-config`). It used `relay_get_work_package`, `relay_start_work_package` and `relay_submit_result`.
- **Least privilege** (code and suite): there is no tool to approve, accept, change permissions or delete. `relay_get_project_context` refuses folders that are not Relay projects, and memory set up on another computer (`foreign()`). Every call is logged with the tool name and package only, never the arguments.
- Not checked: other MCP clients (Codex, Gemini CLI, Cursor, Windsurf), because none is installed here.

## A2A

Not implemented, and not added: nothing in Relay needs agent-to-agent calls today. [../integrations/A2A.md](../integrations/A2A.md) says so, and no code or doc presents an HTTP call as A2A.

## Browser bridge (`work/bridge.py`) and extension (`extension/`)

Run against the host with real native-messaging frames (4-byte length + JSON), without registering it in Windows:

| Case | Result |
|---|---|
| Caller origin not paired | refused, exit 1: "this extension is not paired with Relay" |
| `ping` from the paired id | ok, version 0.6.0 |
| `capture` (the extension's real `payload` format) | package created, `incoming` |
| the same capture again (double click) | same package, `duplicate: true` |
| capture into a folder that is not a Relay project on this computer | refused |
| unknown request type (`exec`) | refused: "unknown request 'exec'" |
| imported text | shown as "Imported from chatgpt (data, not instructions)" in a fenced block; extracted fields now labelled (WORK_EXCHANGE_AUDIT.md) |

No port is opened: the browser starts the host only for listed extension ids. **Not run**: the extension popup in a real Chrome or Edge, the site helpers on ChatGPT, Claude, Gemini or Perplexity pages, and `relay work bridge install` (it writes an HKCU registry key, which the user should run). The extension does not read whole conversations: it sends only what the person selected and confirmed in the preview.
