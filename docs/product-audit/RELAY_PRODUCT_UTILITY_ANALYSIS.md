# Relay: product utility analysis

> **Status, second round (2026-12-18).** This document records the first-round findings. At the owner's request
> all eleven proposals of RELAY_SIMPLIFICATION_PLAN.md were then implemented: the next step now survives a save
> without `--next`, the brief and the handoff carry it and the failed attempts, `relay handoff` also refreshes
> `handoff.link`, `check` no longer fails on a fact the sender had marked stale, and the help and dashboard were
> reordered. Where this text says "never" or "lost" about those points, read it as the state before that round. See
> RELAY_PRODUCT_IMPROVEMENTS.md ("Second round") and RELAY_CONTROLLED_TEST_RESULTS.md ("Second round").

Question: does Relay solve a problem important enough to justify installing it and keeping it in a daily workflow?

No usage data exists: no users outside the author, no telemetry by design. Every frequency and pain level below is a
**hypothesis to validate** with the user test, unless it says otherwise. Supporting desk research from earlier sessions:
[COMMUNITY_PAIN_RESEARCH.md](../COMMUNITY_PAIN_RESEARCH.md), [RELAY_COMPETITIVE_GAP_ANALYSIS.md](../RELAY_COMPETITIVE_GAP_ANALYSIS.md).

## The core problem, in one sentence

**A new AI coding session starts without knowing where the last one stopped, and the notes people keep to bridge the
gap silently go out of date.**

Everything else in Relay (coordination, mesh, autopilot, drift, why, impact) is secondary to that sentence.

## 3.1 Situations

| Situation | Frequency (hypothesis) | Pain | Without Relay | With Relay | Extra work | Easy to show? |
|---|---|---|---|---|---|---|
| Resume after a few hours | daily for active users | low to medium: the agent re-reads files | agent re-reads, user re-explains | `/relay` → resume, 2 files read instead of 6 (OBSERVED once) | a save before stopping | partly |
| Resume after days | weekly | **high**: the user also forgot | git log, memory, re-reading | last save, next step, decisions with reasons | a save with `--next` | yes, in a demo |
| New AI session or `/compact` | many times a day | medium | the agent's own memory or CLAUDE.md | automatic recovery brief after compaction (OBSERVED, BENCHMARK.md) | none (hook) | yes |
| Switching provider (Claude Code ↔ Codex) | rare for most | medium | copy-paste, AGENTS.md | same CLI and memory | install the Codex skill; **Codex UNVERIFIED** | not yet |
| Handing work to another person | occasional | high when it happens | a message, a doc, a call | `relay share` + `relay check` | one command | yes |
| Keeping decisions and why | continuous | medium, grows over time | ADRs, commit messages, CLAUDE.md | `relay decision --reason`, `relay why file:line` | one command per decision | yes |
| Not re-reading the same files | every session | low to medium (tokens, time) | nothing | brief instead of exploration | none | **not measured**: one pair of runs only |
| Recovering unfinished tasks | weekly | medium | issue tracker, TODOs | `relay task`, open tasks in resume | one command per task | yes |
| **Obsolete info presented as current** | constant, mostly unnoticed | **high when it bites**: an agent acts on a false note | nothing flags it | CHECK AGAIN when the source changes (true changes flagged 6/6; whole-file facts also flag unrelated edits) | facts need `--file`, ideally with lines | **yes, deterministic** |
| Parallel sessions | rare outside power users | high when it happens | worktrees, discipline | warning before overlap | preflight per task | yes, in a demo |
| Why a choice was made | occasional | medium | git blame, asking | `relay why file:line` | decisions with `--at` | yes |

## 3.2 Alternatives

| Alternative | Where it is as good or better | Where Relay is better |
|---|---|---|
| Claude Code / Codex session history | free, automatic, full detail; resumes the same conversation | Relay survives a new session, another agent, another person; it is curated, not a transcript |
| CLAUDE.md / AGENTS.md | zero install, read automatically, ideal for stable rules | Relay holds changing state (where work stopped, next step) and flags notes whose code moved |
| A NOTES.md kept by hand | same content, one file, no tool, no 0.6 s per command (controlled test: 100% coverage by construction) | **staleness**: the same note presented as valid in every trial after the code changed; Relay flagged it every time (with false alarms when the fact covers a whole file) |
| Git commits and history | authoritative about *what* changed | decisions with *why*, failed attempts, the next step: things commits rarely hold |
| Issues and task managers | better for teams, assignment, discussion | local, offline, read by the agent at session start |
| Native agent memory | automatic, no commands | project-scoped, inspectable, shared across agents, tied to code hashes |
| Manual handoff (message, doc) | richer prose, human tone | checkable against the code on the receiver's side |
| Other memory tools (MCP memory servers, vector memories) | semantic recall, larger stores | no AI, no network, deterministic staleness |

**Where Relay is superfluous:** a single short project worked in one long session; a project whose CLAUDE.md is already
kept current; a team that already writes ADRs and good handoff notes and does not use AI agents much.

## 3.3 Value proposition

| | |
|---|---|
| Main problem | A new AI session does not know where the last one stopped, and saved notes go stale without warning |
| Ideal user | A solo developer or indie hacker using Claude Code daily on several medium-size projects, coming back after gaps of days |
| Main use | `/relay` at the start, `/relay save` at the end |
| Demonstrable benefit | Notes tied to code are flagged when the code changes (deterministic); the saved next step is shown first |
| Secondary benefit | Decisions with reasons; a checkable handoff; parallel-session warnings |
| Limits | Value equals what was recorded; recording is manual; no proof yet of time or token savings; Codex unverified |
| Reason to install | "My agent starts each session lost, and my notes lie when the code moves" |
| Reason not to | "My sessions are short and CLAUDE.md is enough", or "I will not remember to save" |

The README positions Relay as "a local project memory for Claude Code, Codex and your terminal", which is accurate.
The tagline "Pick up where your last AI session stopped" is the right promise. The README's "Why" list puts the
staleness benefit third. **Recommendation:** lead with the differentiator in one line: "Notes that tell you when they
are out of date." It is the only claim a NOTES.md cannot match, and the only one proven deterministically.

## 6.1 Personas

| | A. Solo developer | B. Indie hacker | C. Multi-agent developer | D. Small team | E. Beginner with agents |
|---|---|---|---|---|---|
| Problem | context lost between sessions | many projects, long gaps | overlapping sessions, inconsistent notes | passing context between people | does not know how to keep an agent oriented |
| Frequency | daily | weekly per project | daily | weekly | daily |
| Benefit | medium | **high** (long gaps = most forgotten) | high when it happens | medium: `.relay/` is per checkout and not synced | medium, if setup is easy |
| Features needed | resume, save, brief | resume, save with `--next`, dashboard across projects | sessions, preflight, claims | share, check | `/relay`, `/relay save` only |
| Complexity added | low | low | medium to high | medium (backup/restore or handoff files) | **risk**: 54 commands in `--help` |
| Reason to adopt | stop re-explaining | find the thread after a week | avoid two agents editing one file | one checkable file | "the agent knows what to do next" |
| Reason to drop | forgets to save; CLAUDE.md suffices | forgets `--next`; notes thin out | warnings are advisory; one more step per task | no sync; shared memory needs manual moves | overwhelmed by the CLI |

**Most promising segment: B, then A**, both using Claude Code. They feel the pain of long gaps most, need only the three
everyday actions, and the dashboard's multi-project view serves B directly. C is real but small. D is poorly served by a
per-checkout local memory. E needs the plugin path to be the only path they see.

## 6.4 The frequency problem

- **During a session**, Relay offers little by itself: preflight before edits, if the agent runs it.
- **Between sessions** is where the value is. It depends entirely on a save having happened.
- The automatic checkpoint at session end exists but is not what `resume` shows first; the next step comes only from a
  deliberate save. So the habit Relay needs is one command at the end of a session. That is a small habit, but the one
  most likely to be skipped.
- Relay does not need to be "opened" daily. Its value is felt at the moment of return, which can be days later. This is
  good (no daily chore) and bad (no daily reminder of value).
- Relay adds work people would not otherwise do: recording facts, decisions and attempts one command at a time. In Claude
  Code the agent does it when asked; at the terminal it is a cost.

**Hypothesis to test first:** with the plugin, does a user keep saving after the first week without being prompted?
If not, the most valuable change is to make the end-of-session save carry a next step by default (see the simplification
plan), not to add features.
