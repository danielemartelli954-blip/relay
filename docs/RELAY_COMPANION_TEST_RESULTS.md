# Relay Companion — test results

2026-12-18, one Windows 11 machine. "Automated" means a test that runs without a person; "live" means I ran it on the real app or CLI and read the result; neither means untested.

## Automated

| Suite | Result |
|---|---|
| `pytest` whole repository | **173 passed, 3 skipped** (75.8 s). Before this work: 114 passed, 3 skipped. |
| `tests/companion/test_core.py` (new) | 59 passed. Permissions and ceiling, excluded categories, audit chain and tamper detection, lifecycle order, stop between steps, approval and rejection, tainted plans, untrusted text flags, path containment, never-overwrite notes, refusal to open programs and scripts, extension validation (8 refusals, ceiling), initiative (first look silent, evidence, determinism, budget, quiet hours incl. empty window, mute, dismissal back-off and disable, accept), router, intents, voice state machine with a fake provider, zero AI calls, snapshot summary. |
| `npm test` (node, pure logic) | 12 passed, including the new companion-state test. `tsc --noEmit` clean. |
| Rust | `tauri build --no-bundle` compiled the release exe. A plain `cargo build --release` produced an exe whose window showed nothing useful (no trace output); `tauri build` fixed it. Use `tauri build`. |
| `relay --help` and `relay status` through the user's installed venv | exit 0 after the changes. |

## Live, on the throwaway project `<demo-project>` with an isolated settings folder

| Check | Result |
|---|---|
| `ask "nota ..."`, `ask "git"` | done and verified; the note file exists |
| `ask "checkpoint ..."` at ceiling 4 | `awaiting_approval`, then `approve <id>` ran the real `relay checkpoint` and the Relay event log recorded it |
| request no rule understands | refused, exit code 2, nothing done |
| `halt`, then `ask "status"` | `stopped`, exit code 1; `resume` clears it |
| `audit --verify` after 30 entries | intact |
| New mascot build, real window, trace log | a pending approval changed the base clip to `waiting` and fired `reaction attention (handoff)`; the approved checkpoint fired `reaction happy (completion)` |
| New mascot build calls initiative on its own | with a new high-priority task and quiet hours off, trace shows `suggestion shown` and the suggestion text is "Nuovo task importante: ..." |
| Same, with default quiet hours (22:00–08:00) at 00:3x | correctly suppressed (`suppressed: 1`) |
| Window title | one call returned a real title in 14 ms (not recorded here) |

A defect found by the live run and fixed: empty quiet-hours strings (the mascot's own default) made the initiative engine raise an error. Fixed in `_quiet`, with a test.

## Not tested

- `clipboard.copy` (would overwrite your clipboard), and the successful path of `folder.open` and `file.open`.
- The panel buttons clicked by hand (the Rust command and its argument checks compile; nothing clicked).
- Approving from the panel with an id typed in the field.
- Mascot idle CPU and memory after these changes (last measured before).
- The new build installed over `relay-companion.exe` registered on the test machine: not done. Your installed app is still the earlier build (it ignores the new `companion` field). The new build is at `<build-dir>\target-d\release\relay-companion.exe`.
- Multi-monitor, DPI, sleep, full-screen apps, macOS, Linux, a second user, a very large audit log.
- Any speech or language provider (none exists), real microphone capture (not implemented).
- Usability with people: not run (see [protocol](RELAY_COMPANION_USABILITY_PROTOCOL.md)); no result exists.
