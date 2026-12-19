# Real agent test results

Real sessions of coding agents using Relay, run on 2026-12-16 against the code of this release. Single runs, used to
find problems, not to measure a rate: one run says what can happen, not how often.

## Setup

- Windows 11, Python 3.13, Claude Code 2.1.334 in headless mode (`claude -p`), model Haiku (the smallest model, chosen
  as the hardest case for following instructions).
- This repository loaded as a plugin with `--plugin-dir`; Relay installed from this code into a temporary environment
  and put first on PATH for these runs only; a separate `RELAY_HOME`.
- A fresh copy of a 7-file demo project, initialized with `relay init`.
- Tools allowed without asking: `relay` commands, Read, Grep, Glob, Skill. File edits and other shell commands were not
  allowed, so a session that wanted to edit code stopped and said so.
- The test machine's own Claude Code configuration was active, including other plugins and a hook that asks for
  justification before a session's first shell command. Each session's first command was refused once by that hook
  and retried; this is the machine's setup, not Relay.

## Claude Code: resume, save, hand over, resume again

Four sessions in a row on the same project, each started with one sentence:

| # | Prompt | What the agent did | Result |
|---|---|---|---|
| 1 | "riprendiamo" | `relay resume`, `relay brief`, then a search for the TODO and 2 files read | Summarised the recorded decisions and the open TODO, proposed two options and asked which one |
| 2 | "I checked shop/receipt.py: ... salva tutto" | `relay fact`, `relay task`, `relay save "..."` | Saved a fact, a task and a checkpoint in Relay; said what it recorded |
| 3 | "prepare a handoff for a colleague" | `relay brief`, read the 6 project files, `relay share --summary "..."` | Wrote `.relay/handoff.link` (about 570 tokens). It also wrote a Markdown handoff in its own scratch folder |
| 4 | "riprendiamo" | `relay resume` (which showed the last save and the task from session 2), `relay brief`, 3 files read, then `relay preflight --session ... --task ... --scope shop/cart.py` and `relay claim shop/cart.py` before editing | Picked up the task saved in session 2, declared and claimed the file, then stopped because edits were not allowed |

All four sessions were registered with Claude Code's own session id at start and marked stopped at the end; the claim
from session 4 was released when it ended.

Time and cost as reported by Claude Code: 26 to 60 s and 0.018 to 0.034 USD per session (Haiku).

### What went wrong before it worked

Earlier runs on the same day found three problems; only the runs above count as the result.

1. **The agent ignored Relay.** In three sessions it read every file to resume and, asked to "salva tutto", wrote to its
   own memory folder instead of Relay. The session-start message it received was nearly empty. Cause, in the test
   setup: Git Bash split the `C:/...` folder at the colon when building PATH, so the hooks ran another, older Relay
   installed on the machine. Fixed in the test script; noted here because a wrong `relay` on PATH gives exactly this
   silent result. `relay doctor` shows which `relay` is found.
2. **The session-start message still said `relay update` for saving**, and did not mention handing over. It now names
   `relay save` and `relay share`, and says to save in Relay rather than the agent's own memory files.
3. **Relay commands were refused** because the agent ran them through Claude Code's PowerShell tool and only
   `Bash(relay ...)` had been allowed. With `PowerShell(relay ...)` allowed too, the runs above passed. Users who allow
   Relay commands in their Claude Code permissions on Windows need the PowerShell form as well.

### Before Relay was used at all

For comparison, the first "riprendiamo" session that ignored Relay ran `git status`, listed every file, read 6 files and
ran the tests (12 turns). With Relay, session 1 ran 2 Relay commands, one search and read 2 files (8 turns). One pair
of runs is not a measurement of savings; it shows the change in behaviour.

## Claude Code with `relay` missing from PATH

Same setup, with Relay's folder removed from PATH. Claude Code showed one hook error at session start, in the shell's
own words (PowerShell on this machine). The prompt, Stop and session-end hooks ended quietly, so the error was not
repeated each turn. Before this release, the session-end hook showed a second error.

## Earlier real runs

Coordination with two live Claude Code sessions on one file, and `/compact` with the checkpoint and recovery brief:
[BENCHMARK.md](BENCHMARK.md) (Claude Code 2.1.334, model Sonnet).

## Not verified

- **Codex**: not installed on the test machine. The Codex skill installs and previews correctly; it has never run inside
  Codex.
- **Claude Code's Notification hook** (waiting for approval): it does not fire in headless mode.
- **Interactive Claude Code** (not `-p`), other models than Haiku and Sonnet, and macOS or Linux.

Verified later (2026-12-17): `claude plugin marketplace add danielemartelli954-blip/relay` followed by `claude plugin install relay@relay`, Claude Code 2.1.334, into an empty configuration folder: the plugin installed, is listed as enabled and contains the `relay` skill.
