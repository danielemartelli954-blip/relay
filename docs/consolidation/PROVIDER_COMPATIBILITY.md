# Provider compatibility (2026-12-19)

The maintained matrix is [../testing/COMPATIBILITY_MATRIX.md](../testing/COMPATIBILITY_MATRIX.md) (2026-12-18). This page
records what the consolidation re-ran on this machine, from a clean install of the built wheel with isolated
`RELAY_HOME` and `RELAY_COMPANION_HOME`.

| Provider | Integration | Send to it | Receive from it | Status | Tested (kind of test) |
|---|---|---|---|---|---|
| Claude Code 2.1.352 | MCP (`relay mcp`), skill, CLI | yes | yes | **Verified** | Real CLI: `claude -p` with `--strict-mcp-config` pointing only at `relay mcp`. It read the package, started it, created the file and submitted the result; Relay observed the change |
| Codex | MCP, skill, CLI | configured | configured | Not installed here | Mock only (suite). Not verified |
| Gemini CLI | MCP, CLI | configured | configured | Not installed here | Not verified |
| ChatGPT, Claude web, Gemini web, Perplexity | browser extension, clipboard (`relay work paste`, review requests) | manual | manual / extension | Host side verified | Native host driven with real framed messages; the extension itself was not run in a browser. No API or MCP connection is used or claimed |
| Tutor providers (person-declared CLIs) | `relay companion tutor providers add` | after approval | stdout, observed files | Tested | Local stand-in programs (suite and manual crash tests). No real AI CLI was run through the tutor |
| A2A agents | none | no | no | Not implemented | — |

## Kinds of test, kept apart

| Kind | Where |
|---|---|
| Unit and integration with mocks | `tests/` (356 passed in the final run; 4 skipped, all because creating symlinks or links needs extra rights on Windows) |
| Local integration against the real CLI binary | clean-venv runs of `relay`, `relay mcp`, `relay work`, `relay companion` |
| Real provider | Claude Code only (above). A manual run, not part of the automated suite |
| Manual on a provider's website | none in this consolidation |

A mock that passes does not show that a provider works. Only the Claude Code row is marked verified.
