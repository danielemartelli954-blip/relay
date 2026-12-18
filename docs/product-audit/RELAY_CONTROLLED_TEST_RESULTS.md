# Relay: controlled test results

Run on 2026-12-18, Windows 11, Python 3.13.17, against commit `b998466` (Relay 0.5.0), then again with the fixes
listed in [RELAY_PRODUCT_IMPROVEMENTS.md](RELAY_PRODUCT_IMPROVEMENTS.md). Script:
[controlled_experiment.py](controlled_experiment.py). Every number below was measured in this run.

## What this is, and what it is not

**This is a deterministic comparison of what each condition puts in front of a new session.** No AI agent ran. It
measures whether the information needed to continue the work is *present* and whether a changed fact is *flagged*. It
does not measure whether an agent then works faster, better or cheaper. That needs paired agent sessions, which cost
money and were not run without the owner's consent (see "Not done" below).

## Method

Three synthetic projects, built from scratch in a temporary folder for every trial, each a git repository:

| Scenario | Files | Recorded by "session 1" |
|---|---|---|
| A, small | 7 (the bundled `examples/demo`) | 1 decision, 1 failed attempt, 1 task, 1 fact, a save with a next step |
| B, medium | 45 (api, worker, db, web, billing, tests) | 4 decisions, 2 failed attempts, 5 tasks, 3 facts, a save with a next step |
| C, complex | 155 (B plus three services sharing code) | 5 decisions, 2 failed attempts, 6 tasks, 3 facts, a save, then two parallel sessions |

The same simulated session records **the same sentences** in three conditions:

- **A0, git only:** commit subjects, README, TODO/FIXME comments. What a developer gets for free.
- **A1, hand-kept notes:** a `NOTES.md` holding exactly the sentences given to Relay, plus A0.
- **B, Relay:** `relay resume` (what the skill tells the agent to run first), `relay brief`, and `.relay/handoff.link`.

Ground truth is a fixed list of items a next session needs (objective, next step, each decision, each reason, each
failed attempt, each lesson, each open task, each fact). An item counts as recovered when its exact phrase appears in the
condition's text. Then the code under one fact changes (a constant in scenarios B and C, an appended line in A), and we
check whether each condition still presents that fact as true. 3 trials per scenario; content results were identical in
all trials, timings vary slightly.

### Read these numbers correctly

- **A1 scores 100% by construction.** It contains the exact sentences we match. It shows that a disciplined developer
  with a notes file can store the same content. It does not show that notes beat Relay, or the reverse.
- **A0 is a weak baseline.** Synthetic commits are one-liners. A real developer or agent would also read diffs and
  code, which this test does not model.
- Phrase matching is strict: a paraphrase would count as missing. Relay prints stored text verbatim, so this does not
  disadvantage it.

## Results

### Coverage: items present in what a new session sees

| Scenario | A0 git | A1 notes | B `relay resume` (before fixes) | B `relay resume` (after fixes) | B `relay brief` | B `handoff.link` |
|---|---|---|---|---|---|---|
| A, small | 0/8 | 8/8 | 5/8 | 6/8 | 4/8 | 5/8 |
| B, medium | 1/22 | 22/22 | 13/22 | 14/22 | 16/22 | 17/22 |
| C, complex | 1/25 | 25/25 | 13/25 | 14/25 | 19/25 | 20/25 |

Per item type, scenario B (C shows the same pattern):

| Item | `resume` before | `resume` after | `brief` | `handoff.link` |
|---|---|---|---|---|
| objective (last save note) | 1/1 | 1/1 | 0/1 | 1/1 (only because the summary repeated it) |
| next step | 1/1 | 1/1 | **0/1** | **0/1** |
| decisions | 3/4 (newest 3 only) | 3/4 | 4/4 | 4/4 |
| decision reasons | 3/4 | 3/4 | 4/4 | 4/4 |
| failed attempts | **0/2** | 1/2 (newest, plus a pointer to `relay lessons`) | **0/2** | **0/2** |
| lessons | 0/2 | 0/2 | 0/2 | 0/2 |
| open tasks | 5/5 | 5/5 | 5/5 | 5/5 |
| facts | 0/3 (by design: only facts to check) | 0/3 | 3/3 | 3/3 |

`relay resume` + `relay brief` together, which is what the skill runs: 18/22 in B before the fixes and 19/22 after,
missing the lessons and (before) the failed attempts. The next step is present only in `resume`.

The SessionStart hook text that Claude Code injects by itself was captured with a synthetic payload on the demo
project **right after** `relay save "..." --next "Add a tax line to the receipt"`. It held the high-priority task, the
stale fact, the other active session and the instructions to run `relay resume`. It held no next step, no save note and
no decision: the agent gets those only if it follows the instruction to run `relay resume`.

### Stale context: the changed fact after the code changed

| Condition | 9 of 9 trials |
|---|---|
| A1 `NOTES.md` | **presented as valid** (nothing tells the reader the code moved) |
| B `relay brief` | flagged: `CHECK AGAIN f2 Session lifetime is one hour` |
| B `relay resume`, before fixes | flagged by id only: `facts to check again: f2` (the reader has to look up f2) |
| B `relay resume`, after fixes | flagged with its text: `CHECK AGAIN f2 (its source changed): Session lifetime is one hour` |
| `relay save` after the change | names the stale fact |

**Read the 9/9 in two parts.** In scenarios B and C (6 trials) the fact pointed at one line and that line's value
really changed (`SESSION_TTL = 3600` → `900`): a true change, flagged 6/6. In scenario A (3 trials) the fact pointed at
the whole file and the edit only appended an unrelated line: what `total()` does did not change, yet it was flagged 3/3.
That is a **false alarm**, the cost of facts without line numbers. The false-alarm rate in general was not measured.
With line numbers, an insertion above the fact's lines does not flag it (USER_WORKFLOW_VALIDATION.md §C).

**This is the one advantage over a notes file that is deterministic and repeatable**, with its cost next to it. Stale
Context Rate (stale items presented as valid ÷ stale items shown): notes 1/1 in every trial; Relay 0/1 in every trial.
One stale item per trial shows the mechanism works, not how often it matters.

### Handoff to a receiver

| Check | Result (9/9) |
|---|---|
| `relay check handoff.link` in a copy of the same code | exit 1: `CHECK AGAIN f2 was already marked stale by the sender` |
| after the receiver edits the file under the fact | exit 1, adds `the project's files differ from when the handoff was written` |
| handoff contains the saved next step | **no** (the format has no field for it) |
| handoff contains failed attempts or lessons | **no** |

Exit 1 on identical code is correct (the fact really is stale) but a receiver or CI job may read it as "the handoff is
broken". The clean case (handoff written before any change) passes with exit 0: see
[USER_WORKFLOW_VALIDATION.md](../USER_WORKFLOW_VALIDATION.md) §D.

`relay handoff` (a different command) writes `.relay/handoff.md`. Before the fixes, `relay check .relay/handoff.md`
answered only `relay: not a readable handoff`.

### A save without `--next`

After `relay save "Checked after the change"` (no `--next`), `relay resume` no longer shows the next step that was
saved before: 9/9. It falls back to `next (first open task): t1 ...`. Known limitation QA-12, reproduced.

### Parallel sessions (scenario C)

Two simulated sessions; one claims `api/auth.py`, the other declares scope `api/*`. Preflight reported
`CONFLICT ... The scopes api/auth.py and api/* can cover the same files` in 3/3 trials, and `relay sessions` listed both.
Nothing stopped the second session from writing the file: claims are advisory by design (the `strict` policy can deny
edits only inside Claude Code through an opt-in hook). **A warning was given; a conflict was not prevented.**

### Operational overhead

| Action | Commands | Machine time (median of 3) |
|---|---|---|
| `relay init` | 1 | 0.64 s (7 files), 0.68 s (45), 0.70 s (155) |
| Recording session 1 in Relay, scenario B | 15 separate commands | 9.2 to 9.5 s |
| Same content in A1 | 1 file write | (not comparable: typing time) |
| `relay save` | 1 | 0.85 to 0.94 s |
| `relay resume` | 1 | 0.57 to 0.63 s |
| `relay share` | 1 | 0.70 to 0.78 s |

Every Relay command costs about 0.6 s of Python start-up. For an agent this is negligible; for a person typing 15
commands with flags it is real work. The content of `resume` stayed small: about 150 to 230 tokens (characters ÷ 4).
`handoff.link` is 800 to 1,550 tokens because it is JSON with hashes.

### Install (one run)

`install.py --method venv` from the source tree into a new folder: 29 s, exit 0, ends with the exact PowerShell line to
add Relay to PATH. `relay doctor` without Relay on PATH: one `FIX` line with the same command. Matches the 28 s
recorded in USER_WORKFLOW_VALIDATION.md. Not run: `--add-to-path` (it changes the machine's user PATH), macOS, Linux.

## Metrics, as defined for this audit

| Metric | Formula | Here |
|---|---|---|
| Context Coverage | essential items present ÷ essential items recorded | above, per surface |
| Stale Context Rate | stale items presented as valid ÷ stale items shown | notes 100%, Relay 0% (1 stale item, 9 trials) |
| Resume Accuracy | trials where resume names the saved next step ÷ trials | 9/9 right after a save with `--next`; 0/9 after a later save without `--next` |
| Handoff Completeness | items in `handoff.link` ÷ items recorded | 5/8, 17/22, 20/25; never the next step, never attempts |
| Operational Overhead | commands and seconds to record and save | 15 commands, ~9 s for scenario B; save under 1 s |
| Context Relevance | lines that helped the task ÷ lines shown | not measured: needs a person or an agent doing a real task; left for the user test |
| Task Continuity, Recovery Reliability | | not measured with an agent here; crash recovery is in USER_WORKFLOW_VALIDATION.md §F |

## Not done, and why

- **Paired agent sessions (with/without Relay).** Earlier headless Claude Code runs cost 0.02 to 0.40 USD each. The
  audit brief forbids paid experiments without consent. Protocol if approved: same commit, same prompt ("riprendiamo"),
  same model, Relay plugin on vs. off, 5 runs each per scenario; measure files read, turns, whether the first action
  matches the saved next step, and whether a recorded failed approach is repeated.
- **Codex.** Not installed on the machine. Missing test: `relay codex-skill --write`, start Codex in the demo project,
  type `$relay`, then "where were we?", and check that it runs `relay resume` and names the saved next step.
- **Real users.** See [RELAY_USER_TEST_PROTOCOL.md](RELAY_USER_TEST_PROTOCOL.md).

## Reproduce

```
cd <an empty scratch folder>
python <repo>/docs/product-audit/controlled_experiment.py
```

It uses the `relay` on PATH (or `RELAY_BIN`), builds every project under `./exp`, and writes `experiment-results.json`.

## Second round: after the simplification plan was implemented

Same script (`controlled_experiment.py`), same scenarios, 3 trials each, run on the working tree with the eleven
changes. Raw results: scratchpad `exp-final/experiment-results.json` (not in the repo; rerun the script to reproduce).

| Surface | A small | B medium | C complex |
|---|---|---|---|
| A0 git only | 0/8 | 1/22 | 1/25 |
| A1 NOTES.md (100% by construction) | 8/8 | 22/22 | 25/25 |
| `relay resume` | 6/8 | 16/22 | 18/25 |
| `relay brief` | **8/8** (was 4/8) | **22/22** (was 16/22) | **25/25** (was 19/25) |
| `handoff.link` | **8/8** (was 5/8) | **22/22** (was 17/22) | **25/25** (was 20/25) |

**Limit of these numbers.** The item list (what counts as covered) was written in the first round, and the second-round
changes were made knowing which items were missing. Full coverage here means nothing checked is lost on the way; it
does not show that the list is the right one, nor that an agent works better with it.

- Next step after a save without `--next`: kept 9/9 (was lost 9/9).
- `relay check` on identical code: exit 0 with a note (was exit 1, 9/9); after a receiver edit: exit 1 and flagged (9/9).
- After the code under a fact changed: NOTES.md still presents it as valid 9/9; resume and brief flag it 9/9.
- Resume misses by design: facts whose code did not change (0/3), lessons, and all but the newest failed attempt.
- Tokens grew with the added lines: brief 255 (B) and 288 (C), handoff 1545 and 1701 (rough, characters / 4).
- Timings on this machine were higher in this run for every command, including `init` which did not change
  (0.71-0.87 s vs 0.64-0.70 s): machine load, not a measured regression. `save` 1.25-1.36 s, `share` 1.05-1.21 s.
- Parallel sessions: CONFLICT reported 3/3, nothing prevented (unchanged).
