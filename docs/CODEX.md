# Codex

**Not tested in a real Codex.** What exists:

```
relay codex-skill                    # preview
relay codex-skill --write            # ~/.agents/skills/relay/
relay codex-skill --write --project  # ./.agents/skills/relay/
relay agents-md                      # preview an AGENTS.md block; --write appends it
```

The location follows OpenAI's [skills documentation](https://developers.openai.com/codex/skills). Restart Codex, then ask it to use `$relay`.
There are no automatic session hooks for Codex in Relay. For coordination the skill asks Codex to run `relay session start --provider codex`, report its status and end the session; if it does not, Relay shows it as stale, then unknown. If you try it, please open an issue with what happened.

## Work packages (Work Exchange)

**Configured, not tested in a real Codex** (Codex is not installed on the test machine). Codex reaches Relay through
its MCP client:

```
codex mcp add relay -- relay mcp
```

`relay work providers` then reports Codex as connected (it reads `~/.codex/config.toml`; it does not edit it).
`relay work open <id> --to codex --launch` opens Codex in a new terminal with the one line to read the package. The
Codex skill (`relay codex-skill --write`) has a "Work packages between AI tools" section: read the package, start
it, stay within its permissions, report the result, never approve or accept.

Codex's App Server and SDK (JSON-RPC, for driving Codex programmatically) are not used: exchanging work does not
need Relay to drive Codex, and Relay does not start agents on its own. See
[integrations/MCP.md](integrations/MCP.md) and [architecture/WORK_EXCHANGE.md](architecture/WORK_EXCHANGE.md).
