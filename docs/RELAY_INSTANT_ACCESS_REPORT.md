# Relay Instant Access: final report

2026-12-18. Branch `companion`, uncommitted (nothing was committed, pushed or released). Windows 11, one machine.

## A. Starting point and reuse

The Companion layer already existed uncommitted: permission ceiling, audit, stop flag, action lifecycle, router, initiative engine, panel, mascot. Instant Access reuses all of it. **No Intent Runtime, Memory Lab or Context Intelligence exists in this tree**; the companion's own goal list is the only "intent" and is used as such. Full audit: [INSTANT_ACCESS_ARCHITECTURE.md](INSTANT_ACCESS_ARCHITECTURE.md).

## B. Differentiation

A hypothesis, not a claim of uniqueness: project memory as context, cheapest road first and shown, honest context labels, an advice-only AI behind approval, verified and audited actions, a real Stop. Hotkeys, selected-text sharing and agent-status mascots already exist elsewhere. See [DIFFERENTIATION](INSTANT_ACCESS_DIFFERENTIATION.md) and [RESEARCH](INSTANT_ACCESS_COMPETITIVE_RESEARCH.md).

## C. Built

Global launcher shortcut (with fallbacks and a settings field); foreground-window capture before focus; launcher view in the existing panel; context providers with confidence; context envelope; five request categories; six adapters; AI road through the `claude` command (off by default); stoppable child processes; request de-duplication; mascot signals. 31 new tests.

## D. How it works for a person

Press the key, type "dove ero rimasto?", read the answer from the project's recorded state in about 0.6 s with zero tokens, press Esc. Screenshot of this run was read during the session (the launcher with context chips and a verified result). Guide: [USER_GUIDE](RELAY_INSTANT_ACCESS_USER_GUIDE.md).

## E. Context

Project, task, goals: always (your Relay data). Window title and clipboard: off until you turn them on; clipboard once per request and only if you tick the box. No screenshots, no microphone, no continuous reading. Items are marked verified, inferred or unavailable. **The window-title capture was not seen working end to end**: the live run had no other application in front, so the chip read "non condivisa" (this is the expected result when the foreground window is Relay itself).

## F. Agents

- Claude: through the `claude` command, no tools. Tested against a fake `claude`. **The live run failed**: with the first flags a one-line question loaded 821,878 input tokens (the whole local skills/MCP/plugin setup) and hit the 0.25 USD cap with no answer. Flags to strip that were added and **verified on a third live call**: 940 input tokens, 76 output, 0.009 USD list price, 3.1 s, answer returned and verified; cap now 0.05 USD. One call only; quality of answers on real tasks untested.
- Codex: not installed, not integrated. "Prepare for Codex" prints the existing handoff.
- No agent can edit code through Instant Access.

## G. Actions

Verified end to end: `relay.resume` through the real launcher and the audit chain (intact). Tested in code: the other read adapters, `agent.claude` (fake), approval, rejection, stop, halt, de-duplication. Not exercised: clipboard copy, folder and file open (carried over from the Companion report).

## H. Tokens

0 on every local road (tested). Envelope for the sample project: 13 tokens, an **estimate**. Measured live: 821,878 input tokens for one short question with the original flags (a failure, see F). No saving is claimed. See [BENCHMARK](RELAY_INSTANT_ACCESS_BENCHMARK.md).

## I. Performance

Key press to focused panel: p50 2.8 ms, p95 3.7 ms (30 runs, simulated key presses; not a frame measurement). Local context and result: 0.6 to 1.2 s, **missing the 100 ms target** because each call starts Python. Idle: 0.47 % of one core, 498 MB, 8 processes (previous build 0.73 %, 467 MB; single samples).

## J. Security

[SECURITY](RELAY_INSTANT_ACCESS_SECURITY.md). Highlights: default-off context, taint and approval for outside text, no tools for the AI, kill on Stop, audit. Honest limits: not a sandbox against a program running as you; a context file with selected text exists while an approval waits.

## K. Testing

| Check | Result |
|---|---|
| `pytest` (whole repository) | **204 passed, 3 skipped** (before: 173 passed, 3 skipped) |
| `npm test` | 12 passed; `tsc --noEmit` clean |
| `tauri build --no-bundle` | built twice, no warnings read |
| Live: launcher opened 30 times, one real request, audit verified, mascot trace shows open, working, done (curious, thinking, happy) | yes |
| `ruff check` (used by CI) | **not run**: ruff is not installed here |
| Rust unit tests, panel DOM tests | none exist for the new code |
| Live `claude` call: first version failed, fixed version passed once. Not done: Codex, clipboard path, window-title path with another app, Stop pressed by hand in the panel, approval button clicked by hand, shortcut change field, multi-monitor, DPI, sleep, other OS | **not done** |

## L. User validation

None. No participants, no feedback. Protocol and scorecard: [USABILITY_PROTOCOL](INSTANT_ACCESS_USABILITY_PROTOCOL.md).

## M. Limitations and things I could not finish

- The 100 ms local-context target is missed (see I).
- Part 10 (proactive) is the existing initiative engine; nothing was added, and the launcher does not show suggestions.
- Part 16 (personal assistance) was not started, as the spec asks.
- Selected content other than the clipboard (a "Send selection" key) is not implemented; sending Ctrl+C to other apps was deliberately avoided.
- Screenshots and voice are not implemented.
- No setting turns the launcher off without quitting the app.
- Default shortcut `Ctrl+Alt+Space` is taken on this machine by an unidentified program; the fallback was used. Other machines may differ.
- The installed `relay-companion.exe` registered on the test machine was not replaced; the new build is `<build-dir>\target-ia\release\relay-companion.exe`.

## N. Release readiness

**READY FOR INTERNAL TESTING.** Not ready for external users: no live AI run, no human testing, one machine, performance targets partly missed.

The AI road works on one live call. It stays off by default and needs more live use, especially DEVELOPMENT and DOCUMENT requests with selected text.
