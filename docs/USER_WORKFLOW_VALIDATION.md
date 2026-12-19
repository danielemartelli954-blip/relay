# User workflow validation

The seven workflows from the release plan, run on 2026-12-16 on one Windows 11 machine (Python 3.13, Claude Code
2.1.334), against the code of this release. Every result below was observed; nothing is estimated.

**Who ran them.** An AI agent (Claude Code) ran every workflow, not a person new to Relay. No independent user testing
has been done, so "confusion points" are what the agent noticed, not what users reported.

**Projects.** A small demo project (7 files: a cart, a receipt, a test, a README, one decision record), copied fresh for
each workflow, with its own `RELAY_HOME`, so nothing touched the machine's own Relay settings or PATH.

## Summary

| Workflow | Result | Problems found and fixed during the run |
|---|---|---|
| A. First installation | Works: 1 install command (28 s), then `relay init` (0.66 s) | None blocking. Two confusion points below |
| B. Resume | Works in real Claude Code sessions: the agent ran `relay resume` first and read 2 files instead of 6 | `relay resume` did not show the last save's note or next step (fixed) |
| C. Save | Works: changes captured, unchanged facts kept, stale facts named, no duplicates | Saving the same note twice with nothing changed added a second checkpoint (fixed) |
| D. Handoff | Works: the receiver's check passes on the same code and names the stale fact after a change | None |
| E. Multiple sessions | Works: the overlap is reported while both sessions live and gone when one ends | None |
| F. Recovery | State intact after killed writers | Right after a killed write, `verify --full` once advised a restore that was not needed (fixed) |
| G. Dashboard | Shows the project, next action, warnings, recent changes and handoff status | It opened on the alphabetically first project, not the current one (fixed) |

## A. First installation

Steps, from a copy of the repository:

1. `py install.py --method venv --dir <folder>`: 28 s, exit code 0. It installed Relay and printed "One step left"
   with the exact PowerShell line that adds the folder to PATH. (`--add-to-path` does that step in the same command; it
   was not used here, to leave the machine's PATH alone.)
2. `relay doctor`: every check passed.
3. `relay init` in the project: 0.66 s wall time, 7 files recorded, 2 decisions and 1 TODO-style note proposed, and a
   "Next:" line naming `relay resume` and `relay save`.
4. `relay resume`: 0.58 s, showing the two decisions with where they came from.

Errors: none. Confusion points noticed:

- The PATH step: without `--add-to-path`, typing `relay` does not work until PATH is set and a new terminal is opened.
  The installer says so, with the command.
- `relay doctor` said "relay on PATH is this version" while PATH pointed at a different, older install of the same
  version number: it compares the version, not the location.

## B. Resume

In real Claude Code sessions ([REAL_AGENT_TEST_RESULTS.md](REAL_AGENT_TEST_RESULTS.md)), "riprendiamo" made the agent run
`relay resume` and `relay brief` first, then search for one TODO and read 2 files (8 turns). The same prompt in a
session where Relay's guidance did not reach the agent led to `git status`, a full file listing, 6 files read and a
test run (12 turns). In a later session, after a save, the agent picked up the saved task straight from
`relay resume`. Single runs: they show the behaviour, not a rate or a saving.

At the command line, after a save with a next step:

```
last saved: c2 2026-12-16 23:24 settled X
  next step then: add Y
...
next (from the last save): finish Y
```

Before the fix, `relay resume` showed the last recorded event and the open tasks, but not the note or next step of the
last save: what the previous session wrote for the next one was stored and never shown on resume.

## C. Save

On the demo project, with a fact on lines 1 to 8 of `shop/cart.py`:

| Action | What `relay save` reported | Stored afterwards |
|---|---|---|
| First save | the checkpoint | 1 checkpoint, 2 facts, 2 decisions |
| A comment added to `shop/receipt.py` (no fact there) | `changed: shop/receipt.py`; the fact untouched | facts unchanged |
| A line inserted above the fact's lines | `changed: shop/cart.py`, `+extra`; the fact holds (its lines moved, their text is the same) | facts unchanged |
| Same note again, nothing changed | before the fix: a second identical checkpoint. Now: "already saved as c3, and nothing changed since" | no new checkpoint |
| A price changed inside the fact's lines | `stale: f2 total() sums prices in cents` | 1 fact to check |

No fact, decision or task was duplicated by saving.

## D. Handoff

1. In the project: `relay share --summary "..."` wrote `.relay/handoff.link` (about 460 tokens).
2. In a copy of the code without any Relay state: `relay check <handoff>` printed "the handoff still matches this
   project".
3. After changing a price in the copy's `shop/cart.py`: `CHECK AGAIN f2 code changed (shop/cart.py): ...` and
   "the project's files differ from when the handoff was written", exit code 1.

## E. Multiple sessions

Two sessions registered at the command line (a Claude Code one and a Codex one) on the same project:

1. Session A declared `shop/cart.py` and claimed it.
2. Session B declared `shop/*`; its preflight printed `CONFLICT ... [high, confidence high]` naming `shop/cart.py`.
3. `relay sessions` listed both as active, from agent signals, also when run from the `shop/` subfolder.
4. After `relay session end A` ("its claims were released"), B's preflight printed no conflict.

The same flow with two real Claude Code sessions is recorded in [BENCHMARK.md](BENCHMARK.md).

## F. Recovery

1. A process adding facts in a loop was killed after 3 s, twice. Afterwards every stored item was readable (308, then
   613 facts) and `relay verify --full` passed.
2. The first time, `relay verify --full` reported "attempt to write a readonly database" and advised `relay restore`.
   The state was not damaged: the killed write had left a journal that a read-only check cannot undo. The check now
   reports "an interrupted write is waiting to be undone" and says to run any relay command first. The message was not
   seen again in two later tries, so the fix is covered by a test that simulates the crash.
3. A simulated crash in the middle of a transaction (the lab test) is rolled back: the half-written task never appears.

## G. Dashboard

Opened with `relay dashboard` from the project, in a new browser profile:

- Current project, next action: "Welcome back — wfE2: next is "Decide unknown items"". Before the fix it showed another
  project (the first in alphabetical order) with "no open tasks".
- Warnings: "Needs your attention (2)" with the unconfirmed TODO-style note and why it is listed.
- Recent changes: the activity chart and the "Recent activity" list (handoff written, task opened, fact confirmed, code
  changes).
- Handoff status: the project card says "Handoff: written".

No page needed the manual. Whether a beginner finds these without help has not been tested with people.
