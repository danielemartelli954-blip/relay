# Connect your AI tools

See what Relay finds on this computer:

```
relay work providers
```

```
Claude Code            available      mcp: not configured, cli: available, file: available
OpenAI Codex           not installed  mcp: not configured, cli: not installed, file: available
...
ChatGPT                manual         browser_extension: not configured, manual: manual
```

**connected** means the tool starts Relay's MCP server itself; **available** means it is installed and Relay can
open it with the handoff line; **extension**/**manual** means a chat site, reached through the browser extension
or copy and paste. Relay never shows "connected" for something it cannot reach.

## Coding agents (MCP)

```
relay work connect claude_code --run      # runs: claude mcp add --scope user relay -- relay mcp
relay work connect codex --run            # runs: codex mcp add relay -- relay mcp
relay work connect gemini_cli --run       # runs: gemini mcp add relay relay mcp
relay work connect cursor                 # prints the JSON to add to ~/.cursor/mcp.json
```

Each command is the tool's own; Relay does not edit other tools' configuration files. Run `relay work providers`
again: the tool shows **connected**.

## Chat tools (ChatGPT, Claude, Gemini, Perplexity)

1. Load the extension (`extension/` folder) in Chrome or Edge: see [../../extension/README.md](../../extension/README.md).
2. `relay work bridge install --extension-id <the id chrome://extensions shows>`
3. `relay work bridge status` says paired; the chat tools show **extension**.

Without the extension everything still works by copy and paste: `relay work paste`, `relay work review <id> --to
chatgpt`, `relay work feedback <id> "..."`.

What has been verified with each tool: [../testing/COMPATIBILITY_MATRIX.md](../testing/COMPATIBILITY_MATRIX.md).
