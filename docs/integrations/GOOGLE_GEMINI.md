# Gemini

(This page is not called `GEMINI.md` on purpose: Gemini CLI loads files with that name as instructions.)

Two different things share the name.

## Gemini CLI (coding agent)

**Method: MCP**, the same server as Claude Code and Codex.

```
gemini mcp add relay relay mcp
```

(or `relay work connect gemini_cli --run`). Gemini CLI keeps MCP servers in `~/.gemini/settings.json`
(`mcpServers`); Relay reads that file to report **connected** and never writes it. Then hand it a package:

```
relay work open <id> --to gemini_cli
```

Source: geminicli.com/docs/tools/mcp-server. **Not run:** Gemini CLI is not installed on the test machine, so this
integration is configured and documented, not verified.

## Gemini in the browser (gemini.google.com)

**Method: the browser extension or the clipboard**, like ChatGPT ([CHATGPT.md](CHATGPT.md)). Selection always
works; the "last answer" helper is best effort because the page's structure is not documented.
