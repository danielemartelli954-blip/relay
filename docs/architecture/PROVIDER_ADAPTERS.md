# Provider adapters

A provider is a tool that can create, do or review work. Relay describes each one by **methods** it really
supports, and reports a **status** measured on this computer. It never shows "connected" for a tool it cannot
reach.

## Methods

| Method | Meaning | Who |
|---|---|---|
| `mcp` | The tool calls Relay's MCP server itself (read, start, report). | Claude Code, Codex, Gemini CLI, Cursor, Windsurf |
| `cli` | Relay can open the tool in a new terminal with the one-line handoff. | Claude Code, Codex, Gemini CLI |
| `extension` | The Send to Relay extension captures from the site, after a click. | ChatGPT, Claude, Gemini, Perplexity |
| `manual` | Clipboard and files: `relay work open --copy`, `relay work review`, `relay work feedback`. | every provider |
| `file` | Export/import of a `.relaywork.json` bundle. | every provider |

## Status (measured, in this order)

| Status | Shown when |
|---|---|
| `connected` | The tool is installed **and** Relay's MCP server is registered in its own config file (read only). |
| `available` | The tool's command is on PATH, but MCP is not registered: Relay can launch it and copy the handoff. |
| `extension` | A chat site, and a browser extension is paired with Relay on this computer. |
| `manual` | A chat site with no paired extension: clipboard only. |
| `not_configured` | An editor (Cursor, Windsurf) without a detectable command or MCP entry. |
| `not_installed` | A CLI tool whose command is not on PATH. |

`relay work providers` prints the table, with the reason for each line; `--json` for scripts.

## Built-in providers

| id | Kind | MCP config Relay reads | Registration command it suggests |
|---|---|---|---|
| `claude_code` | execution | `~/.claude.json` (user and per-project), `.mcp.json` | `claude mcp add --scope user relay -- relay mcp` |
| `codex` | execution | `~/.codex/config.toml` (`[mcp_servers.relay]`) | `codex mcp add relay -- relay mcp` |
| `gemini_cli` | execution | `~/.gemini/settings.json` | `gemini mcp add relay relay mcp` |
| `cursor` | execution | `~/.cursor/mcp.json` | snippet (Relay edits no other tool's files) |
| `windsurf` | execution | `~/.codeium/windsurf/mcp_config.json` | snippet |
| `chatgpt`, `claude_web`, `gemini`, `perplexity` | reasoning | n/a | extension or clipboard |
| `human` | review | n/a | n/a |

`relay work connect <provider>` prints the command; `--run` runs it for you (it is the tool's own command).

## Adding a provider

Add a `Provider(...)` to `PROVIDERS` in `src/relay/work/providers.py` with its binary, the config files that would
contain a `relay` MCP entry, and its kind. Nothing else is needed: the store, the MCP server and the CLI are
provider-neutral. Do not add a provider whose integration has not been tried: list it in
[../testing/COMPATIBILITY_MATRIX.md](../testing/COMPATIBILITY_MATRIX.md) with what was verified.

## What adapters do not do

- No private or unofficial APIs, no automation of a chat site's page, no reading cookies or sessions.
- No provider credentials stored or used: a tool authenticates itself.
- No model call to decide routing.
