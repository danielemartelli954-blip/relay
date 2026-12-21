# Instant Access: competitive research

2026-12-18. This extends [RELAY_COMPANION_COMPETITIVE_RESEARCH.md](RELAY_COMPANION_COMPETITIVE_RESEARCH.md) (18 searches the same day), which already covers Cowork, ChatGPT Work and Skydive, Copilot, Kimi Work, Rabbit, Raycast AI, Open Interpreter, browser-use, DesktopCtl, BEBO, AgentPet and its relatives, Enconvo and APOLO. Only what is new for a *launcher* is added here.

**Method and limits.** Web search only, standard mode, five queries in this session. Nothing was installed or tried. Where a query returned nothing useful that is written as "not found". Cost and latency of competitors are not compared: no comparable figures were found.

## New findings

| Product | Finding | Source |
|---|---|---|
| Raycast | Quick AI is reached from root search (type, then Tab) or its own command. **Screen Awareness** has commands that send the selected text, a screen area or the whole screen to AI, each with its own hotkey. Some apps do not expose their selection, and then nothing is sent. Raycast also lists a Windows version. | manual.raycast.com (quick-ai, screen-awareness); 9to5mac 2026-08-12; Raycast changelog 0.71 (2026-08-19) |
| ChatGPT desktop | "Work with Apps" started on macOS through the Accessibility API for coding apps and Notes. In July 2026 ChatGPT Work was announced; Codex is folded into the new desktop app. A forum post said Work with Apps had disappeared from the macOS app; I could not confirm whether it came back. | help.openai.com; MacRumors 2026-07-09; community.openai.com |
| Claude Desktop quick entry | **Not found** in the search results. Not claimed. | |
| Claude Code in headless mode | `claude -p` with `--output-format json` returns a result and cost fields; `--tools`, `--allowedTools`, `--no-session-persistence` and `--max-budget-usd` exist on the installed version 2.1.352 (checked with `claude --help`). An official page in another language says that from 2026-06-15 `claude -p` usage on subscription plans draws from a separate monthly Agent SDK credit. I did not read the English page, so treat it as a lead. | code.claude.com/docs/en/headless; `claude --help` |
| Alfred, Spotlight | Not searched in this session. Both are launchers without a language model in the sources I know from earlier work; **unverified today**. | |
| APOLO, BEBO, DesktopCtl, Agent Pet Companion, Kimi Work | Unchanged from the earlier document (APOLO not found as a desktop product; "Agent Pet Companion" not found under that name). | |

## Feature comparison for the launcher dimension

`Y` stated in the sources read, `p` partial, `?` not found. This is not a ranking.

| | Global hotkey | Typed request | Selected text | Screen | Clipboard | Local deterministic actions | Per-action permission | Project memory across sessions | Stop |
|---|---|---|---|---|---|---|---|---|---|
| Raycast | Y | Y | Y (Screen Awareness) | Y | ? | Y (commands) | p | p (agent memory) | ? |
| ChatGPT desktop | Y (older versions) | Y | p (Work with Apps) | Y | ? | n | p | Y | ? |
| Claude Desktop | ? | Y | ? | ? | ? | n | Y (Cowork) | p | ? |
| Windows Copilot | Y | Y | ? | Y (Vision) | ? | p | Y (opt-in) | Y | ? |
| **Relay Instant Access (this build)** | **Y (3 ms to a focused panel, measured; default key was taken on this PC, see benchmark)** | **Y** | **p (one-shot clipboard, opt-in)** | **n** | **Y (opt-in)** | **Y (rules, 0 tokens)** | **Y (ceiling 0 to 4, approval, taint)** | **Y (Relay `.relay`)** | **Y (kills the child)** |

What this shows: a hotkey, typed requests and selected-text sharing are common. Screen understanding is where Instant Access is behind, on purpose.
