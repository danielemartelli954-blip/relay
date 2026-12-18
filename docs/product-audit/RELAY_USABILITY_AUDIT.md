# Relay: usability audit

> **Status, second round (2026-12-18).** This document records the first-round findings. At the owner's request
> all eleven proposals of RELAY_SIMPLIFICATION_PLAN.md were then implemented: the next step now survives a save
> without `--next`, the brief and the handoff carry it and the failed attempts, `relay handoff` also refreshes
> `handoff.link`, `check` no longer fails on a fact the sender had marked stale, and the help and dashboard were
> reordered. Where this text says "never" or "lost" about those points, read it as the state before that round. See
> RELAY_PRODUCT_IMPROVEMENTS.md ("Second round") and RELAY_CONTROLLED_TEST_RESULTS.md ("Second round").

Question: can a new developer understand, install and use Relay without studying dozens of commands and documents?

Audit of commit `b998466` on 2026-12-18 by an AI agent acting as a first-time user. **This is not a human test.** It
finds friction an agent can see; it cannot say what a person finds confusing. The human test is prepared in
[RELAY_USER_TEST_PROTOCOL.md](RELAY_USER_TEST_PROTOCOL.md). Earlier, more detailed findings (mostly fixed in 0.5.0):
[USER_EXPERIENCE_AUDIT.md](../USER_EXPERIENCE_AUDIT.md), [USER_WORKFLOW_VALIDATION.md](../USER_WORKFLOW_VALIDATION.md).

**Simplicity rating, from automated analysis only: Partial.** The everyday path is short and consistently taught. The
surface around it is large (54 top-level commands, 18 subcommands), some names overlap, and the one person who matters,
a first-time human user, has not been observed.

## 7.1 First impression (README)

| Question a visitor has | Answered? | Where |
|---|---|---|
| What is it? | yes, first screen | "Pick up where your last AI session stopped." / "a local project memory for Claude Code, Codex and your terminal" |
| What does it solve? | yes | "Stop explaining your project again in every new AI session" |
| For whom? | implied (Claude Code / Codex users) | not stated as a person ("developers who use AI coding agents across many sessions") |
| Why try it? | partly | "Why should I use it?" lists four reasons; the unique one (notes flagged when code changes) is third |
| How to start? | yes | a three-row table, then install, then three commands |

Strengths: honest status (alpha, Codex not verified, tokens not measured), the "Three things to remember" table, a real
demo GIF. Friction: the install table needs two commands plus a new terminal; the Claude Code section needs a separate
two-line plugin install after that. Time to the first useful outcome is therefore install (about 30 s) + new terminal +
`relay init` + plugin install + restart Claude Code.

## 7.2 Installation

VERIFIED in one run: `install.py --method venv` into a clean folder, 29 s, exit 0; the final message names the exact
PowerShell line to add PATH, or `--add-to-path`, and says to open a new terminal and restart Claude Code. `relay doctor`
without PATH gives one `FIX` line with the same command, and marks git as optional. Error experience is good.

| Case | Behaviour | Source |
|---|---|---|
| Python missing | install.py cannot start: the shell's own error. README says "You need Python 3.11 or newer" first | DOCUMENTED; not run |
| PATH not set | installer and doctor print the exact fix | VERIFIED |
| Old install on PATH | doctor now compares location, not only version | DOCUMENTED (fixed after USER_WORKFLOW_VALIDATION §A) |
| Project not initialized | `relay resume` → `relay: not initialized: run relay init`; bare `relay` explains and creates nothing | VERIFIED |
| PowerShell vs Bash | both documented in the README table | VERIFIED (PowerShell, Git Bash) |
| Reinstall | install output shows pip's "Uninstalling project-relay-0.5.0" on a fresh folder; harmless, slightly alarming | OBSERVED |
| `relay` missing while the plugin is installed | one hook error at session start in the shell's words | OBSERVED (REAL_AGENT_TEST_RESULTS.md) |

## 7.3 First useful outcome

**Definition:** in an existing project, a new session (agent or person) sees where the last one stopped and the next
step, without reading the docs.

Shortest path today, at the terminal: `relay init` → work → `relay save "..." --next "..."` → later `relay resume`.
Four commands, one flag to remember. In Claude Code: install the plugin once, then `/relay save` and `/relay`.

What `relay init` alone gives (VERIFIED on the demo): decisions and TODO notes found in comments and ADRs, so the very
first `relay resume` already shows two decisions with their source. That is a good zero-effort first result. The next
step appears only after a save.

## 7.4 Everyday workflow

| Moment | Claude Code | Terminal | Commands | What can go wrong |
|---|---|---|---|---|
| Resume | `/relay` or "let's pick up" | `relay resume` | 1 | nothing to resume if nobody saved; previous next step lost after a save without `--next` |
| Save | `/relay save` | `relay save "note" --next "step"` | 1 (plus one per fact/decision) | forgetting `--next` |
| Hand over | `/relay handoff` | `relay share --summary "..."` | 1 | typing `relay handoff`, which writes a different file (see below) |

The words are consistent across README, `relay --help` (new "Start here" line), the bare `relay` menu, the skill and
the dashboard's "How Relay works" box: VERIFIED by reading each.

**Naming problem (P1): "handoff".** The concept is taught as *handoff*; the Claude Code command is `/relay handoff`;
the CLI command for it is `relay share`. A CLI command named `relay handoff` also exists and writes `.relay/handoff.md`
for people, which `relay check` rejected with "not a readable handoff" and no hint. Fixed in messages and help (see
improvements); the naming is a proposal in the simplification plan.

## 7.5 CLI

`relay --help` groups commands into Everyday (8), Project knowledge (16), Questions about the code (7), Several sessions
and projects (14), Setup and care (9). Good: groups exist, a "Start here" paragraph now opens the help.

| Finding | Severity |
|---|---|
| `init`, the first command anyone needs, is listed last, under "Setup and care" | P2 |
| Overlapping commands: `save` / `checkpoint` / `update`; `share` / `handoff` / `export`; `resume` / `brief` / `context` / `recover`; `status` / `stats` | P1: each pair needs a sentence to tell apart |
| Options without help text: `fact --file/--start/--end`, `task --priority`, `handoff --format/--output` | P2, **fixed** |
| Type hints like `<bool>`, `<str>` in every option table are noise for people | P3 |
| Error messages: mostly one line with the next command (`not initialized: run relay init`, doctor's FIX lines) | good |
| `relay check` on the wrong file: no hint | P1, **fixed** |

Commands a beginner should not meet first: everything in "Several sessions and projects", `drift`, `verify`, `stats`,
`benchmark`, `support`, `config`, `agents-md`, `event`, `protocol`, `demo`.

## 7.6 Dashboard

| Page | Question it answers | Action it enables | Finding |
|---|---|---|---|
| Where things stand | "Where are we and what next?" | copy the message for the agent; see what the agent will read | clear; next step and its source on top |
| Needs your attention | "What needs me?" | confirm, review | every newly recorded fact appears as "not checked yet", burying the one stale fact (P1) |
| Tasks | "What is open?" | add, close | not inspected in detail this time |
| Hand over | "How do I pass this on?" | create, download, check a received one | clear; says "Read it before you send it" |
| Memory | "What does Relay know?" | add task, decision, fact; filter | clear; mixes types in one list by default |
| Guide, System | help and health | | not inspected |

Empty states were reviewed in USER_EXPERIENCE_AUDIT.md. Whether a person finds these without help: UNKNOWN.

## 7.7 Agent integration

| | Claude Code | Codex |
|---|---|---|
| Install | two `/plugin` lines, after the CLI | `relay codex-skill --write` |
| Activation | SessionStart hook + `/relay` skill | `$relay` or `/skills` |
| Agent really uses Relay | OBSERVED in 4 real headless sessions (Haiku) | **UNVERIFIED** |
| Permissions | on Windows both `Bash(relay ...)` and `PowerShell(relay ...)` must be allowed (OBSERVED) | unknown |
| Failure when `relay` missing | one clear hook error | unknown |
| Native vs skill | `/relay save` is a skill instruction, not a CLI command: it runs several commands | same skill text |

Not verified: interactive (non-headless) Claude Code; models other than Haiku and Sonnet; the Notification hook.

## Mascot (Companion)

Outside this repository and this install; the README says so. It adds identity in the README and the video. It does not
help the workflow and is not needed. It should stay out of the first-time path, as it is now.

## 9.4 Error experience

Good where tested: not initialized, PATH missing, damaged database (fixed earlier per the QA report), wrong handoff file
(fixed now). Not tested here: disk full, read-only folder, cloud-synced folder with several writers (documented as
unreliable in KNOWN_LIMITATIONS.md).
