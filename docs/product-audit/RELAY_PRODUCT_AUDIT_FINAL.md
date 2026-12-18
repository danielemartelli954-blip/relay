# Relay: product audit, final verdict

Date: 2026-12-18. Product: Relay 0.5.0. When the audit started, `main` was at `b012da8` with 22 uncommitted files from
an earlier session. Those files were committed and pushed as `b998466` at 00:04 during the audit, by another session or
the owner, not by this audit; the content is identical (same diffstat), so every result applies to `b998466`. The
audit's own changes are uncommitted on top of it: [RELAY_PRODUCT_IMPROVEMENTS.md](RELAY_PRODUCT_IMPROVEMENTS.md). This
audit made no commit, push, tag, release or website change.

**Who did this.** An AI agent (Claude), working on synthetic projects. Same model family that built much of Relay, so
not an independent third party. **No real user took part.** Every rating below comes from automated analysis and
deterministic tests, and says so.

**Second round, same day.** After the first verdict (D + B) the owner asked for every proposal in the simplification
plan to be implemented ("IMPLEMENTA TUTTO"). All eleven were implemented, tested and measured again: see
[RELAY_PRODUCT_IMPROVEMENTS.md](RELAY_PRODUCT_IMPROVEMENTS.md), section "Second round". The ratings and the verdict below
are the second-round ones; the first-round verdict is kept at the end for the record.

## Documents

| Document | What it answers |
|---|---|
| [RELAY_PRODUCT_EFFECTIVENESS_AUDIT.md](RELAY_PRODUCT_EFFECTIVENESS_AUDIT.md) | Does Relay improve the work? |
| [RELAY_PRODUCT_UTILITY_ANALYSIS.md](RELAY_PRODUCT_UTILITY_ANALYSIS.md) | Is the problem worth solving, for whom, against which alternatives? |
| [RELAY_USABILITY_AUDIT.md](RELAY_USABILITY_AUDIT.md) | Can a newcomer understand, install and use it? |
| [RELAY_FEATURE_UTILITY_MATRIX.md](RELAY_FEATURE_UTILITY_MATRIX.md) | Which features carry the value? |
| [RELAY_CONTROLLED_TEST_RESULTS.md](RELAY_CONTROLLED_TEST_RESULTS.md) | What was measured, with and without Relay ([script](controlled_experiment.py)) |
| [RELAY_USER_TEST_PROTOCOL.md](RELAY_USER_TEST_PROTOCOL.md), [RELAY_USER_TEST_SCORECARD.csv](RELAY_USER_TEST_SCORECARD.csv) | The human test, ready to run |
| [RELAY_SIMPLIFICATION_PLAN.md](RELAY_SIMPLIFICATION_PLAN.md) | What to simplify, in which order |
| [RELAY_PRODUCT_IMPROVEMENTS.md](RELAY_PRODUCT_IMPROVEMENTS.md) | What was fixed now |

Earlier audits this builds on, not repeated here: [USER_EXPERIENCE_AUDIT.md](../USER_EXPERIENCE_AUDIT.md),
[USER_WORKFLOW_VALIDATION.md](../USER_WORKFLOW_VALIDATION.md), [REAL_AGENT_TEST_RESULTS.md](../REAL_AGENT_TEST_RESULTS.md),
[PUBLIC_FEATURE_AUDIT.md](../PUBLIC_FEATURE_AUDIT.md), [KNOWN_LIMITATIONS.md](../KNOWN_LIMITATIONS.md).

## Problems, by priority

| ID | Problem | Severity | Observed | Who | Value impact | Evidence | Fix cost | Recommendation |
|---|---|---|---|---|---|---|---|---|
| P1-1 | A save without `--next` hides the saved next step | P1 | 9/9 | everyone | resume accuracy | controlled test | small | **fixed** (proposal 1) |
| P1-2 | The agent's automatic brief and `relay brief` hold no next step | P1 | every capture, including right after `save --next` | Claude Code users | the agent must run a second command to know what to do | hook output, controlled test | small | **fixed** (proposal 2) |
| P1-3 | Handoff never carries the next step or failed attempts | P1 | 9/9 | anyone handing over | handoff completeness 17/22, 20/25 | controlled test | medium (format) | **fixed**: format 1.1 (proposal 3) |
| P1-4 | "handoff" names two different files; `relay check` rejected one without a hint | P1 | reproduced | newcomers | wrong file sent | manual run | small | **fixed**: `relay handoff` also writes the link; `check` follows it (proposal 4) |
| P1-5 | Failed attempts invisible at resume | P1 | 9/9 | everyone | repeated failures | controlled test | trivial | **fixed** (one line + pointer) |
| P1-6 | Dashboard "Needs your attention" buries the stale fact among fresh, unconfirmed ones | P1 | 1 run | dashboard users | the main signal is diluted | browser walk-through | small | **fixed** (proposal 5) |
| P1-7 | No evidence that agents work faster or better with Relay | P1 (evidence gap) | | everyone evaluating Relay | adoption argument | one pair of runs only | paid runs | paired sessions, with consent |
| P1-8 | No human has tried Relay for the first time under observation | P1 (evidence gap) | | | simplicity unknown | | 5-8 sessions | run the protocol |
| P2-1 | Stale fact listed by id only in resume | P2 | 9/9 | everyone | extra command | controlled test | trivial | **fixed** |
| P2-2 | Five groups of overlapping commands; `init` listed last in `--help` | P2 | | newcomers | confusion | `--help` | small | **fixed**: order and pointers (items 6-7); the commands remain |
| P2-3 | Options without help (`fact --file/--start/--end`, `task --priority`, `handoff`) | P2 | | everyone | the key option undocumented | `--help` | trivial | **fixed** |
| P2-4 | `relay check` exits 1 on identical code when the sender's fact was already stale | P2 | 9/9 | receivers, CI | false alarm | controlled test | small | **fixed**: a note, exit 0 (proposal 9) |
| P2-5 | Resume shows only the newest 3 decisions | P2 | always | everyone | foundational decisions drop out | code, test | trivial | **fixed**: 5 (proposal 8) |
| P2-6 | README leads with general benefits; the unique one is third | P2 | | visitors | first impression | reading | trivial | **fixed**, en/it/fr/es (item 10) |
| P2-7 | Codex integration never run | P2 | | Codex users | unknown | | one session | run the missing test |
| P3-1 | `<bool>`/`<str>` hints in help tables; pip's "Uninstalling" line on a fresh install | P3 | | | noise | | small | help hints **fixed** (item 11); pip line not changed |

No **P0** was found: install works, resume works right after a save, nothing lost or corrupted in these tests, and the
Claude Code integration was observed doing what it claims (earlier reports). P1-1 to P1-3 come closest: they lose part of
what the user recorded on the main path.

## EFFECTIVENESS: **Good** (second round; was Partial)

Second round, measured with the same experiment (3 trials per scenario): the brief the agent receives and the handoff
now hold every checked item: 8/8, 22/22, 25/25 (they were 4/8, 16/22, 19/25 and 5/8, 17/22, 20/25). The next step
survives a save without `--next` (9/9; it was lost 9/9). `relay check` on identical code exits 0, with the sender's
stale fact as a note (it exited 1, 9/9). Resume, meant for people, is 6/8, 16/22, 18/25: it shows changed facts only
and the newest failed attempt only, by design. These numbers use an item list written in the first round and then fixed against, so they show that
nothing checked is lost, not that the list is complete. **Still not demonstrated:** that agents finish faster or err less; that
is why this is Good and not Strong.

First-round findings, for the record:

- **Delivers:** the saved next step and objective right after a save; open tasks; decisions with reasons; true code
  changes under a fact flagged every time (6/6), where a notes file presented the same fact as valid every time. That
  is the one advantage over the alternatives shown deterministically. Its cost: a fact without line numbers is also
  flagged after unrelated edits to its file (3/3); the false-alarm rate in real use is unknown.
- **Falls short:** the next step is lost after a save without `--next`; the automatic brief and the handoff never carry
  it; failed attempts were not shown anywhere on the main path (now one line in resume).
- **Not demonstrated:** that agents finish faster, read less or err less. One pair of real runs suggests less reading
  (2 files instead of 6); it is not a measurement.

## UTILITY: **Partial** (the problem is credible; the value to users is not yet evidenced)

- The problem (a new session does not know where the last one stopped; notes go stale silently) is real and frequent
  for anyone using AI agents across sessions. Its size is not measured.
- A concrete reason to install exists for solo developers and indie hackers on Claude Code who return to projects after
  days. For short single sessions, a kept-current CLAUDE.md or NOTES.md does as well, without the staleness check.
- Important features: `init`, `save`, `resume`, `share`/`check`, facts with source, decisions with reason, the Claude
  Code hooks. Coordination, mesh and autopilot serve small segments or are unvalidated.
- "Partial" because there is no usage data and no user has said they would keep it. Desk research and the controlled
  test make the problem credible; only the user test can raise this rating.

## SIMPLICITY: **Partial** (automated analysis only; no human test)

- A newcomer can find the path: three actions, taught with the same words in the README, `--help`, the bare `relay`
  menu, the skill and the dashboard. Install is one command plus a new terminal, with actionable errors.
- But: 54 top-level commands and 18 subcommands; five groups of overlapping names; "handoff" means two files; the
  Claude Code path needs the CLI install, a new terminal, two plugin commands and a restart.
- The product is not too complex for its benefit *if* the user stays on the everyday path, which the docs encourage.
  Whether people do is exactly what the user test must answer.

## PRODUCT VERDICT (second round): **B. VALUABLE BUT TOO COMPLEX**

The deterministic gaps that put D first are fixed and measured: nothing the user records on the everyday path is lost
between save, the agent's brief, resume and the handoff in these tests. What remains is B: 54 top-level commands, five
groups of overlapping names (now pointed at the everyday one, not removed: removing commands needs the owner's decision
on each), and a Claude Code setup with several steps. This rests on an agent's reading; the user test must confirm or
reject it. Why not A: still no user evidence and no outcome measurement.

## First-round verdict (kept for the record): D + B. CORE WORKFLOW NEEDS IMPROVEMENT, then VALUABLE BUT TOO COMPLEX

Reason for a composite: the two findings have different strength and a clear order. The core-workflow gaps are
deterministic and repeated (next step lost after a save without `--next`, 9/9; never in the automatic brief or the
handoff; failed attempts absent from the main path before this audit). The "too complex" finding rests on an agent's
reading of the CLI and docs, with no human observed. So D comes first, B second.

Relay solves a credible problem and has one provable differentiator (notes that say when they are out of date). It does
not need more features. It needs the three everyday actions to stop dropping what users record, one name per concept,
and a quieter surface around them. Then it needs evidence from people (the protocol is ready) and from paired agent
sessions (needs the owner's consent to spend on them).

Why not A: no user evidence, no outcome measurement, and P1 losses on the main path. Why not C: the value is specific
and demonstrated for staleness. Why not E: the positioning is accurate; it only needs to lead with the differentiator.

## Verification

- Baseline before changes: 162 passed, 4 skipped (`pytest`, Windows 11, Python 3.13.17).
- After changes: 164 passed, 4 skipped (the 2 new tests included; the 4 skips need symlink rights on this account).
- `ruff check src tests` and the experiment script: clean. `mypy src/relay`: no issues.
- Controlled experiment re-run after the fixes, including once from the portable copy in this folder: same results as
  in RELAY_CONTROLLED_TEST_RESULTS.md (resume 6/8, 14/22, 14/25; handoff 5/8, 17/22, 20/25).
- Second round: 170 passed, 4 skipped (6 more tests); `ruff` clean; `mypy` no issues; JS syntax check clean; the
  dashboard home and Hand over pages checked in a browser. Experiment re-run: brief and handoff 8/8, 22/22, 25/25;
  resume 6/8, 16/22, 18/25; next step kept 9/9; `check` on identical code exit 0, after a receiver edit exit 1 (9/9).

## What only the owner can do next

1. Review the second-round changes (behaviour, the handoff format 1.1, help order, README text) before committing.
   Not updated: the screenshots, demo GIF and videos still show the old `resume` and `--help` output.
2. Run the user test with 5 to 8 developers (RELAY_USER_TEST_PROTOCOL.md).
3. Approve, or not, paid paired agent sessions (protocol in RELAY_CONTROLLED_TEST_RESULTS.md).
4. Try the Codex skill in a real Codex session.
5. Review and commit this folder and the small code fixes.
