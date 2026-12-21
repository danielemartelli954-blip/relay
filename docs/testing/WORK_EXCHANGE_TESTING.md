# Work Exchange testing

What was run, how, and what it proves. Date: 2026-12-18. Machine: Windows 11, Python 3.13.17, Node 26.13.1,
Claude Code 2.1.352. Codex, Gemini CLI, Cursor and Windsurf are not installed. (Earlier real-agent runs of the rest
of Relay: [../REAL_AGENT_TEST_RESULTS.md](../REAL_AGENT_TEST_RESULTS.md).)

## Automated tests

`tests/test_work_exchange.py`, 42 tests, all passing, about 4 s. Every provider in them is simulated.

| Area | Tests |
|---|---|
| Schema | round trip and versioning; deterministic spec structuring; long text kept, secrets masked; unsafe paths refused; newer major and wrong schema refused, newer minor read; JSON Schemas generated; transitions; result outcomes |
| Store | duplicates; start needs a person's approval; invalid moves refused; revision conflict; observed changes vs claims (agent-forged `observed`/`verification` dropped); same result stored once; accept, rework, history; export/import resets trust; Companion summary; a damaged package does not break the inbox; stale lock recovered; ambiguous or unsafe ids refused |
| Providers | deterministic, honest routing (installed / not installed / not configured / manual / extension); "connected" only when MCP is registered; unknown provider refused |
| MCP | handshake with version negotiation; no approve/accept/delete tool; unknown method; an agent cannot start its own package; full cycle with audit events that hold no arguments; the real stdio loop (unknown version, parse error); project context refused for folders without trusted memory |
| Browser bridge | unpaired extension refused; capture → duplicate → recent through real framing; unknown project, empty text, unknown type, oversized message refused; install writes a correct manifest; the real host process started the way the browser starts it |
| CLI | the whole flow (create, open, start, show, result, review, feedback, rework, list, export); approval refused without a terminal; invalid import refused; providers and summary |
| Scenarios | A: ChatGPT capture → Claude Code over MCP → result → review → corrections reach the agent's brief. B: Claude Code creates over MCP → a person routes to Codex → Codex reports. D: import from a file. E: the chosen tool is missing → nothing lost → routed elsewhere. C (extension capture → preview → inbox) is covered on the host side by the bridge tests. |
| Dashboard | list, approve (recorded as `via: dashboard`), accept without a result refused, unknown action refused |

**Full suite:** 212 passed, 4 skipped (the same 4 as before), 0 failed, in about 2.5 minutes. Before this work:
170 passed, 4 skipped. No existing test was removed or weakened. `ruff check src tests`: clean. `mypy` (project
configuration): no issues in 32 files.

## Real tool: Claude Code against `relay mcp`

Isolated: a temporary `RELAY_HOME`, a temporary project folder with `greet.py`, and Relay's server given only to this
run through `--mcp-config <file> --strict-mcp-config`. Nothing was registered in the user's Claude Code configuration.

```
relay work create "Make greet capitalize the name" --goal "greet('bob') returns 'hi Bob'" \
  --accept "greet('bob') == 'hi Bob'" --file greet.py --project <tmp>/proj --to claude_code
relay work open <id> --no-copy            # approved by the person, in a terminal
claude -p "Use the relay MCP tools: read Relay work package <id> with relay_get_work_package, start it as provider
  claude_code, do the work in greet.py, then submit the result with relay_submit_result ..." \
  --mcp-config mcp.json --strict-mcp-config \
  --allowedTools "mcp__relay__relay_get_work_package,mcp__relay__relay_start_work_package,mcp__relay__relay_submit_result,Read,Edit"
```

What happened:

1. Claude Code connected, read the package and started it.
2. Its first edit was blocked by a hook in the user's own Claude Code setup, and it submitted a result anyway, saying
   `greet.py` changed. **Relay recorded "Files changed (observed by Relay): none" and "Reported as changed but
   unchanged on disk: greet.py".**
3. It retried the edit, which succeeded (`return "hi " + name.capitalize()`), and submitted a second result saying
   the first one was premature. Relay observed `greet.py` changed, matching the claim.
4. The package stayed **review_needed**: the agent could not complete it. It reported no tests run, citing the
   package's permissions (no commands).

This is the separation the Result Package is built on, shown with a real agent: the first report was wrong, and the
disk said so.

## Real browser: the dashboard

`relay dashboard` against a temporary home with three packages, opened in the app's built-in Chromium browser. The
**Work between tools** page listed them by state; **Approve** moved one to ready and **Accept** completed another,
each recorded in `events.jsonl` with `via: dashboard`. The first attempt found a bug (the page sent no project and
the server refused the request); it was fixed and checked again.

## Not tested, and why

| What | Why |
|---|---|
| Codex, Gemini CLI, Cursor, Windsurf with `relay mcp` | Not installed here. Same server and protocol as Claude Code; the registration commands come from each tool's documentation. |
| The extension popup in a real Chrome/Edge with the host installed | Loading an unpacked extension and writing the HKCU registry key have to be done by the user (registry writes from this app are sandboxed). The host process and its framing are tested; the extension's files are syntax-checked. |
| ChatGPT/Claude/Gemini page helpers ("last answer", "prompt") | They need the user's signed-in sessions. Selection does not depend on them. |
| macOS and Linux | Windows only. Native host paths for both follow the browsers' documentation; a test writes the Linux manifest. |

## Performance

Same machine, 200 packages with 2 KB of imported text each:

| Operation | Time |
|---|---|
| `relay --version` (Python loading Relay: the floor for any command) | 0.52 s |
| `relay work list --json` | 0.62 s |
| `relay work summary` | 0.62 s |
| `relay mcp`: start + initialize + tools/list + one call + exit | 0.62 s |
| One MCP tool call on a running server | 0.9 ms |
| Create a package (in process, with lock and files) | 63 ms |
| List / summary of 200 packages (in process) | 110 ms / 105 ms |
| MCP server memory | about 47 MB |
| Disk for 200 packages | 1.4 MB |
| Import time `relay.work` adds to every `relay` command | about 31 ms of 427 ms |

The measuring script is not part of the repository: create packages with `relay work create` in a scratch
`RELAY_HOME` and time the commands.
