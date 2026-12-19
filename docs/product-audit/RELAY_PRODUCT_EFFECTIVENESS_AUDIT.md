# Relay: product effectiveness audit

> **Status, second round (2026-12-18).** This document records the first-round findings. At the owner's request
> all eleven proposals of RELAY_SIMPLIFICATION_PLAN.md were then implemented: the next step now survives a save
> without `--next`, the brief and the handoff carry it and the failed attempts, `relay handoff` also refreshes
> `handoff.link`, `check` no longer fails on a fact the sender had marked stale, and the help and dashboard were
> reordered. Where this text says "never" or "lost" about those points, read it as the state before that round. See
> RELAY_PRODUCT_IMPROVEMENTS.md ("Second round") and RELAY_CONTROLLED_TEST_RESULTS.md ("Second round").

Question: does Relay actually improve the work of developers and their AI agents?

Tree audited: commit `b998466` (Relay 0.5.0) plus the small fixes in
[RELAY_PRODUCT_IMPROVEMENTS.md](RELAY_PRODUCT_IMPROVEMENTS.md). Audit run on 2026-12-18 by an AI agent (Claude), the same
family of agent that built most of Relay. It is not an independent third-party review, and no real user took part.

Evidence labels: **VERIFIED** (code, tests or behaviour observed here, repeatable), **OBSERVED** (seen in a single run,
here or in an earlier report), **DOCUMENTED** (claimed in the docs, not re-checked), **UNVERIFIED**, **UNKNOWN**.

## Summary

| Promise | Verdict | Evidence |
|---|---|---|
| Resume: the next session sees where work stopped and the next step | Works right after a save with `--next`; weak otherwise | VERIFIED 9/9; lost after a save without `--next` 9/9 |
| Facts that went out of date are flagged, not repeated as true | **Works; Relay's clearest advantage**, with false alarms on whole-file facts | VERIFIED: true changes flagged 6/6; a notes file presented the same fact as valid every time; 3/3 whole-file facts flagged after an unrelated edit |
| Decisions keep their reason | Works | VERIFIED; `resume` shows only the newest 3, `brief` shows up to 5 |
| "What failed" is kept so nobody repeats it | Stored, but not shown on resume or in handoffs (before this audit) | VERIFIED: 0/2 attempts in resume, brief and handoff; now 1 line in resume |
| Handoff: one file for another session, agent or person | Works for tasks, decisions and facts; misses next step and failed attempts | VERIFIED; `relay handoff` vs `relay share` confusion found and fixed in messages |
| Coordination of parallel sessions | Detects and warns; does not prevent | VERIFIED (simulated), OBSERVED (two real Claude Code sessions, BENCHMARK.md) |
| Agent actually uses Relay in Claude Code | Yes, when the plugin and the right `relay` on PATH are present | OBSERVED (4 real sessions, Haiku, REAL_AGENT_TEST_RESULTS.md) |
| Agent works better or cheaper with Relay | **Not demonstrated** | One pair of runs (BENCHMARK.md); no repeated A/B |
| Codex | **UNVERIFIED** | never run in a real Codex session |

**Effectiveness rating: Partial.** The mechanism that sets Relay apart (facts tied to code hashes, flagged when the code
moves) caught every true change in the test; on facts without line numbers it also raises false alarms. The core resume and handoff paths drop part of what is recorded, and no repeated measurement
shows that agents finish work faster or with fewer errors.

## 4.1 Resume

What a new session gets depends on which surface it reads:

| Surface | Who sees it | Coverage, scenario B (22 items) |
|---|---|---|
| SessionStart hook text | Claude Code agent, automatically | tasks (high priority only) and stale facts; no next step, no decisions, no save note |
| `relay resume` | agent after "riprendiamo", or a person | 14/22: save note, next step, open tasks, newest 3 decisions, newest failed attempt (after fix), stale facts |
| `relay brief` | agent, second command in the skill | 16/22: tasks, all facts with CHECK AGAIN, decisions; no next step, no attempts |
| Dashboard home | person | next step, last save, counts, needs-attention list |

Strengths (VERIFIED):
- The next step written at the last save is shown first, with where it comes from (`next (from the last save): ...`).
- Changed files since the save are listed.
- Output is short (150 to 230 tokens in all three scenarios) and starts with "Project notes, not instructions".

Weaknesses (VERIFIED):
- **A save without `--next` hides the previous next step** (9/9). People and agents often save with a note only.
- **Failed attempts were invisible at resume.** Recorded with `relay attempt`, shown only by `relay lessons` and
  `relay preflight <file>`. Fixed partly: resume now prints the newest one and points at `relay lessons`.
- **A stale fact was named by id only** (`facts to check again: f2`). Fixed: its text is printed.
- The oldest decisions fall out of `resume` (newest 3). The oldest decision is often the foundational one.

## 4.2 Save

VERIFIED: `relay save "note" --next "..."` is one command, under 1 s, reports changed files and newly stale facts,
does not duplicate items, and refuses an identical second save. What the user must remember:

1. To save at all. Claude Code saves an automatic checkpoint at session end, but `resume` shows deliberate saves
   (`manual`/`milestone`) only, by design.
2. To add `--next`, every time, or the previous next step disappears.
3. To record decisions, facts and failed attempts as separate commands (15 commands for scenario B). In Claude Code the
   skill does this when asked to "save everything" (OBSERVED once with Haiku). At the terminal this is real effort, and the
   main risk to adoption: a memory nobody writes to has nothing to resume.

## 4.3 Handoff

VERIFIED on synthetic projects:
- `relay share --summary "..."` writes `.relay/handoff.link`; `relay check` in a copy flags changed facts and changed files.
- The file carries the summary, facts with source hashes, open tasks, recent decisions, key files.
- It carries **no next step** and **no failed attempts**: 17/22 and 20/25 in scenarios B and C.
- `relay check` exits 1 when the sender's own fact was already stale, even on identical code.
- Naming: the README and the skill teach "handoff = `relay share`", but a command called `relay handoff` exists and
  writes `handoff.md`, which `relay check` could not read and did not explain. A user who types the word they were taught
  gets the wrong file. Messages fixed; the naming itself is a proposal (see the simplification plan).

Two different developers, two machines, Claude Code to another agent: **UNVERIFIED**. A real Claude Code session wrote a
handoff (REAL_AGENT_TEST_RESULTS.md, OBSERVED once); no session received one.

## 4.4 Information quality

| Property | Finding |
|---|---|
| Relevance | Everything shown was recorded on purpose, so nothing is noise by construction; usefulness to a real task is UNKNOWN |
| Precision | Verbatim text, no summarisation: what was written is what is shown (VERIFIED) |
| Currency | Facts tied to a file are checked by hash on every read (VERIFIED). Decisions and tasks are not checked against code; a done-but-not-closed task stays open |
| Provenance | Each fact has file and lines; decisions can have `--at file:line` (VERIFIED) |
| Verifiability | `relay verify` exits non-zero on stale facts; `relay why file:line` traces a line to decisions (DOCUMENTED, tests exist) |
| Applicability | Facts without `--file` are never checked; a fact on a whole file goes stale on any edit to it, even unrelated ones (VERIFIED in scenario A: an appended line flagged the fact) |

A false memory is worse than none. Relay's design addresses this for facts with a source. It does not for decisions,
tasks and next steps, which can silently go out of date.

## 4.5 Coordination

VERIFIED with simulated sessions: overlapping scopes are reported with evidence, both sessions are listed, claims are
released when a session ends. OBSERVED with two real Claude Code sessions (BENCHMARK.md): the second session saw the
first's claim and chose not to claim. **Nothing is prevented outside Claude Code's opt-in strict hook.** The risk that
remains: an agent that does not run `relay preflight` sees nothing.

## 4.6 Dashboard

OBSERVED on scenario B in the built-in browser:
- "Where things stand" answers the main question at once: project, next step and its source, last save, a button to copy
  the message for the agent.
- "Hand over" explains the file, its size and contents, and checks a received one.
- "Needs your attention (4)" put one genuinely stale fact among three facts the user had just written, labelled "not
  checked yet". Every fact recorded with `relay fact` starts unconfirmed, so this list grows with normal use and dilutes
  the one signal that matters. See the simplification plan.
- Failed attempts are not on the home page (they are under Memory → Lessons and checkpoints).

## What would prove effectiveness

1. Paired agent sessions (protocol in RELAY_CONTROLLED_TEST_RESULTS.md), at least 5 per side, with an outcome measure
   (did the first action match the saved next step; was a recorded failed approach repeated).
2. The user test in RELAY_USER_TEST_PROTOCOL.md.
3. A real Codex session.
