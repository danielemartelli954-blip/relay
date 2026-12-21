# Compatibility matrix

Status as of 2026-12-18; Claude Code re-verified on 2026-12-19 on the consolidated tree ([consolidation report](../consolidation/PROVIDER_COMPATIBILITY.md)). **Verified** means run against the real tool; **tested** means automated tests with the
tool simulated; **configured** means the integration exists and follows the tool's documentation, but was not
run. Details: [WORK_EXCHANGE_TESTING.md](WORK_EXCHANGE_TESTING.md).

| Tool | Method | Receive work | Return results | Create work | Status |
|---|---|---|---|---|---|
| Claude Code 2.1.352 | MCP (`relay mcp`), CLI, skill | yes | yes | yes (MCP) | **Verified** (read, start, submit over MCP; observed changes; re-run 2026-12-19). Tutor packages are ordinary Work Packages, so they reach it the same way |
| Codex | MCP, CLI, skill | yes | yes | yes | **Configured**, tested with a mock; not installed here |
| Gemini CLI | MCP, CLI | yes | yes | yes | **Configured**, not installed here |
| Cursor | MCP | yes | yes | yes | **Configured** (snippet), not installed here |
| Windsurf | MCP | yes | yes | yes | **Configured** (snippet), not installed here |
| ChatGPT (web) | extension, clipboard | review requests by clipboard | reviews via extension or `feedback` | specs via extension or `paste` | **Tested** (host side and CLI); popup not run in a real browser; no MCP connector (see [../integrations/CHATGPT.md](../integrations/CHATGPT.md)) |
| Claude (web/desktop) | extension, clipboard | same as ChatGPT | same | same | **Tested** as above |
| Gemini (web) | extension, clipboard | same | same | same | **Tested** as above; page helpers best effort |
| Perplexity | extension, clipboard | same | same | same | **Tested** as above; page helpers best effort |
| A person | CLI, dashboard, files | yes | accept / rework | yes | **Verified** (CLI; dashboard in a real browser) |
| A2A agents | none | no | no | no | Not implemented ([../integrations/A2A.md](../integrations/A2A.md)) |

| Platform | Status |
|---|---|
| Windows 11 | CLI, MCP, dashboard verified; native host process tested; HKCU registration not run (must be run by the user) |
| macOS, Linux | Not run; native host manifest paths from the browsers' documentation (Linux manifest covered by a test) |
| Chrome / Edge / Brave | Manifest V3, Chrome 116+; extension popup not yet run |
| Firefox | Not supported |

| MCP protocol version | Status |
|---|---|
| 2026-07-28, 2025-11-25, 2025-06-18, 2025-03-26, 2024-11-05 | negotiated (tested); Claude Code 2.1.352 connected (verified) |
