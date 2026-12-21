# Relay Instant Access: audit and architecture

2026-12-18. Branch `companion` of the development checkout (Relay 0.4.0 plus the uncommitted Companion work). This file is Stage 0: what exists (checked in code, not assumed from earlier conversations) and what Instant Access adds.

## 1. Audit of what exists

Status words: **Verified** (automated test or a live run I read), **Implemented, untested**, **Documented** (only written down), **Prototype**, **Designed only**, **Not found**.

| Component | Status | What it is / API | Reuse | Limits and overhead |
|---|---|---|---|---|
| Relay engine and CLI (`engine.py`, `cli.py`, ...) | Verified: `pytest` 173 passed, 3 skipped before this work | `.relay/state.db` facts, decisions, tasks, handoffs; `resume`, `brief`, `digest`, `history`, `handoff` (read paths used by Instant Access) | Called as a subprocess, argv only | Python start-up plus import is about 0.49 s on this machine; every call pays it |
| Memory | Verified | notes keep their source file and are flagged stale when it changes | Read through the CLI. **Not duplicated**: Instant Access adds no table | none |
| Sessions, claims, conflicts, handoffs (`coord.py`) | Verified (tests); real two-agent runs still on Relay's own roadmap | provider-neutral event log | Counts reach the launcher through the existing snapshot | |
| Intent Runtime / Intent Contract | **Not found.** The only "intent" is the coordination event `work_intent_declared`. | The Companion keeps a per-project list of short sentences you wrote (`relay companion intent`), outside `.relay/state.db` | The list is reused as "Goal" in the context envelope | A prototype, not an Intent Runtime. If another session has one in progress it is not in this tree |
| Memory Lab, Context Intelligence | **Not found** in this branch (searched code and docs) | | | |
| Mascot (Tauri 2, Three.js, 21 clips, state machine) | Verified on one Windows 11 machine | pet window, panel window, snapshot bridge, tray, `Ctrl+Alt+R` recovery | Unchanged. Instant Access adds one listener and one shortcut | idle about 0.5 to 0.7 % of one core, 8 processes, about 470 to 500 MB (single 30 s samples, see the benchmark) |
| Companion core (`companion_core.py`) | Verified: 59 tests plus live runs | ceiling 0 to 4, excluded categories, hash-chained audit, stop flag, `Untrusted` text | Reused for every permission and audit decision | guard rails for a cooperative program, not a sandbox |
| Action lifecycle and adapters (`companion_actions.py`) | Verified | REQUEST, PLAN, PERMISSION, EXECUTE, VERIFY, REPORT; approval; declarative extensions | Reused. Six adapters added through the same registry | |
| Initiative engine (`companion_context.decide`) | Verified (tests, one live run) | deterministic rules, attention budget, quiet hours, mute, back-off | Reused as the proactive layer (Part 10). Nothing added | polls only when the mascot asks for a snapshot after Relay's files changed |
| Router (`companion_context.route`) | Verified | regular expressions, Italian and English | Extended with seven short context rules | does not understand free language |
| Voice (`companion_voice.py`) | Designed: null provider, push-to-talk state machine | no engine ships | Untouched | no speech input exists |
| Dashboard (`relay dashboard`) | Verified (tests) | local web UI | Untouched. No second dashboard | |
| Autopilot, Mesh, Hooks | Verified (tests) | | Untouched | |
| Claude Code integration | Hooks documented and tested with documented payloads; `SessionStart` verified once in the product | see `AGENT_CAPABILITIES.md` | The Instant Access AI road calls the `claude` command; it does not use hooks | |
| Codex integration | **Not verified.** `codex` is not installed on this machine | skill text only | "Prepare this for Codex" prints the existing handoff; nothing is sent to Codex | |
| Installer | Verified (tests) | `install.py` | Untouched. The desktop app is built with `npx tauri build --no-bundle`; the installed copy `relay-companion.exe` registered on the test machine was **not** replaced | |

## 2. What Instant Access adds

```
global shortcut (Rust, only dispatches)
   |  captures foreground window title + program name FIRST, only if you allowed window titles
   v
launcher view in the existing panel window (input focused before anything is read)
   |  chips: context with confidence (verified / inferred / unavailable)
   v
relay companion ia ask -- <text>          (one argument after --, so text can never be an option)
   |  categorize():  route() rules first  ->  CONTEXT_REQUEST / LOCAL_ACTION   (0 tokens, local)
   |                no rule + provider on ->  AI_REQUEST / DEVELOPMENT_TASK / DOCUMENT_TASK
   |                no rule + provider off -> refused, exit code 2, with the command that turns a provider on
   v
companion_actions.submit()  = permission ceiling, taint rule, approval, stop flag, audit, verification
   |
   v
adapter: relay.resume | brief | digest | history | handoff_view | next_task | status ... (read only, level 0)
         agent.claude (level 2, optional, no tools, neutral working folder)
   v
result in the panel (answer first, technical detail folded) and a signal to the mascot
```

Files added or changed:

| File | Change |
|---|---|
| `src/relay/instant_access.py` (new, about 270 lines) | context providers with confidence, envelope, categories, stoppable subprocess, six adapters |
| `src/relay/companion_context.py` | seven short context rules in front of the existing rules |
| `src/relay/companion_core.py` | options `clipboard` (off) and `ai_provider` (off); `current_action` |
| `src/relay/companion_actions.py` | registers the new adapters; removes a request's context file on reject |
| `src/relay/companion_cli.py` | `relay companion ia ask` and `ia context` |
| `companion-desktop/src-tauri/src/main.rs` | launcher shortcut with fallbacks, foreground-window capture, three commands, mascot signal |
| `companion-desktop/panel.html`, `src/panel.ts`, `src/main.ts` | launcher section, shortcut setting, mascot reactions |
| `tests/companion/test_instant_access.py` (new) | 31 tests |

Not created: a second router, a second permission system, a second window, a memory store, a server, a port, an account.

## 3. Design rules and where they are enforced

| Rule | Enforcement |
|---|---|
| Opening needs no AI | the shortcut handler only shows a window; no process starts |
| Zero tokens when idle | nothing runs between requests; no polling was added |
| Deterministic first | `categorize()` calls `route()`; an AI adapter exists only if `ai_provider` is on |
| Context is opt-in | window title (`window_title`) and clipboard (`clipboard`) default to off and are read at most once per request |
| Selected content is data | wrapped in `Untrusted`; a plan that uses it is *tainted* and waits for approval before anything is sent |
| The AI cannot act | `claude -p --tools ""`: no tools, no file access, run in a neutral folder so another project's instructions are not loaded |
| Stop is real | the stop flag is read about every 100 ms while a child runs; the child is killed |
| Repeats do not duplicate | the same request already waiting for approval returns the existing id |
| Everything is audited | same hash-chained `audit.jsonl`; no file contents, clipboard text or window titles are stored |

## 4. Intent Runtime decision

There is none to integrate. Instant Access reads the companion's own short goal list as "Goal" in the envelope. Building an Intent Runtime would touch Relay's schema, which belongs to the Relay 3 work, so it was not done. When one exists, `gather()` is the single place to read it.
