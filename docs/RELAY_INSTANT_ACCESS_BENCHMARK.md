# Relay Instant Access: benchmark

2026-12-18, one Windows 11 machine (16 logical cores), release build from `<build-dir>\target-ia`, demo project `D:\Relay\prova-companion` (2 open tasks). Scripts are in the session scratchpad and are not part of the repository. Every number is one run of the stated size; there are no repeated sessions, no other machine and no cold-boot case.

## Time to Access (shortcut to usable launcher)

| Step | Method | n | min | p50 | p95 | max |
|---|---|---|---|---|---|---|
| Key press to **panel visible and OS foreground** | `keybd_event` presses the hotkey; the script polls `IsWindowVisible` and `GetForegroundWindow` every 0.5 ms from the moment of the key press | 30 | 2.4 ms | 2.8 ms | 3.7 ms | 3.8 ms |
| Shortcut handler to `input.focus()` called | trace lines (Rust and page, same clock) | 30 | 0 ms | 1 ms | 8 ms | 10 ms |

Target was p95 < 300 ms: met. What this does **not** measure: when pixels reach the screen (no frame capture), a first launch after boot, a webview that Windows has paged out, or a heavy foreground app. The window already exists hidden, which is why it is fast; it costs the memory listed below.

Shortcut: the intended default `Ctrl+Alt+Space` was **already registered by another program** on this machine (`ERROR_HOTKEY_ALREADY_REGISTERED`; I could not identify the program). The app fell back to `Ctrl+Shift+Alt+Space` and saved it. The numbers above are for the fallback key. `Ctrl+Space` was rejected as a default because it is autocomplete in VS Code and an input-method toggle on some layouts; this is from general knowledge of those products, not tested here.

## Local context and local actions

| Operation | n | p50 | p95 | Target | Result |
|---|---|---|---|---|---|
| `categorize()` in-process | 2000 | 0.003 ms | 0.005 ms | | |
| `gather()` in-process (reads the Relay snapshot) | 30 | 140 ms | 156 ms | p95 < 100 ms | **missed** |
| `relay companion ia context` as a process | 15 | 639 ms | 710 ms | p95 < 100 ms | **missed** |
| `relay companion ia ask "status"` as a process | 15 | 703 ms | 716 ms | p95 < 100 ms | **missed** |
| `relay companion ia ask "dove ero rimasto?"` (runs `relay resume` as a second process) | 15 | 1146 ms | 1253 ms | p95 < 100 ms | **missed** |
| floor: `python -c "import relay.cli"` | 15 | 486 ms | 506 ms | | the interpreter and imports dominate |

The launcher does not wait for any of this: the input is focused first, chips fill in about 0.6 s later, and a result appears about 0.6 to 1.2 s after Enter (585 ms was read in the panel in the live run). The 100 ms targets are not met by this design because every Relay call starts a Python process. The fix, not done, is a long-lived local process or a cache of the last snapshot in the Rust shell; both add a permanent process or state, which the spec asks to avoid, so it is left as a decision.

## Idle cost (30 s sample, launcher hidden, mascot 3D running)

| Build | CPU (share of one core) | Processes | RAM, whole process tree |
|---|---|---|---|
| Previous build (`target-d`) | 0.73 % | 8 | 467 MB |
| With Instant Access | 0.47 % | 8 | 498 MB |

One sample each. The CPU difference is noise; the +31 MB is within what one sample can show but cannot be called zero. Both builds keep two webviews alive. Network use: none observed from Relay code (no network module is imported by the new files; the `claude` command, when turned on, networks by itself). AI calls while idle: 0 (no code path runs between requests).

## Tokens

| Item | Value | Basis |
|---|---|---|
| Launcher, local actions, context requests | 0 | no model is called on those roads (tested) |
| Context envelope, sample project, window title off | 13 tokens | **estimate**, characters / 4 |
| Static skill text | not changed by this work | |
| Envelope plus request, AI road | logged per call in `ia-tokens.jsonl` with the provider's measured `usage` fields and an estimate beside it | tested with a fake `claude`; the live calls failed (see below) so no answer-bearing record exists |
| Overhead of Claude Code's own fixed prompt in `-p` mode, original flags | **821,878 input tokens** for one short question, measured from the CLI's JSON | live call, see below |

No saving is claimed. A fair comparison needs the same question with and without the envelope on the real provider, after the baseline is fixed.


## Live `claude -p` run (2026-12-18, approved by the owner)

Two calls were made (the launcher path, then the same command by hand to read the raw output), both with the first version of the adapter flags. **Both failed with `error_max_budget_usd`.** The raw result of the second: one short question produced **821,878 cache-creation input tokens** (list cost 0.82 USD against a 0.25 USD cap), 105 output tokens, `is_error: true`, no answer. The cause is not the question: a plain `claude -p` loads the whole local setup (skills, MCP tool lists, plugins, instruction files; this machine has very many), and the neutral working folder does not prevent that, because most of it is user-level.

Consequences: (1) the AI road as first built was unusable and costly on a heavily configured machine; (2) the 0.25 USD cap did stop it, but only after the cost was incurred (the CLI reports the cost at list price; how it counted against the subscription quota was not checked); (3) the "100 to 150 dynamic tokens" goal cannot be judged until the fixed baseline is small.

Fix applied and **verified live on a third call** (cap lowered to 0.05 USD, login claude.ai, no API key): status done, answer returned, **938 cache-creation + 2 input + 76 output tokens, cost 0.009 USD at list price, 3.1 s** (about 880 times fewer input tokens than before). One call, one prompt: not a statistical result. The flags: `--disable-slash-commands --strict-mcp-config --setting-sources "" --system-prompt <short>` were added to the command. Of the 940 input tokens, the envelope is about 13 (estimate), the system prompt and Claude Code's own fixed text the rest; the split was not measured. The cap is now 0.05 USD.

## Storage

Companion folder files used: `core.json`, `audit.jsonl`, `ia-tokens.jsonl` (one short line per AI call), `pending-ctx/` (temporary, removed when the action ends), `ia-sandbox/` (empty working folder). No `.relay/` change.
