# Relay: feature utility matrix

> **Status, second round (2026-12-18).** This document records the first-round findings. At the owner's request
> all eleven proposals of RELAY_SIMPLIFICATION_PLAN.md were then implemented: the next step now survives a save
> without `--next`, the brief and the handoff carry it and the failed attempts, `relay handoff` also refreshes
> `handoff.link`, `check` no longer fails on a fact the sender had marked stale, and the help and dashboard were
> reordered. Where this text says "never" or "lost" about those points, read it as the state before that round. See
> RELAY_PRODUCT_IMPROVEMENTS.md ("Second round") and RELAY_CONTROLLED_TEST_RESULTS.md ("Second round").

Every user-facing capability at commit `b998466`, judged by the problem it solves for the core promise ("pick up where
the last session stopped, with notes that say when they are out of date"). Frequencies are **hypotheses**: there is no
usage data. Evidence: V = verified here or by tests, O = observed in a real agent run, D = documented only.

Classes: **CORE** (needed for the main value), **IMPORTANT** (real value for a segment), **ADVANCED** (for experts; must
not get in a beginner's way), **EXPERIMENTAL** (not validated), **LOW VALUE / UNCLEAR**. No feature is proposed for
removal; removal would need the owner's approval.

| Feature | User problem | Frequency (hyp.) | Impact | Complexity to use | Discoverability | Evidence | Class | Recommendation |
|---|---|---|---|---|---|---|---|---|
| `init` | start remembering a project | once per project | high | low | high (bare `relay`, README) | V | CORE | list it first in `--help` |
| `resume` | where did we stop? | every session | high | low | high | V, O | CORE | carry the previous next step (proposal) |
| `save` | keep where things stand | end of session | high | low, but `--next` is easy to forget | high | V, O | CORE | keep the last next step when `--next` is omitted (proposal) |
| `share` + `check` | hand work over, check it on arrival | occasional | high | low | medium: the word users know is "handoff" | V, O | CORE | see naming proposal |
| Facts with source + CHECK AGAIN | notes that go stale | continuous | **high, unique** | medium (`--file`, lines) | low: it is the 3rd README bullet | V (9/9) | CORE | lead the README with it |
| `fact`, `confirm` | record and re-check knowledge | weekly | medium | medium | medium | V | CORE | help text added |
| `decision` (`--reason`, `--at`) | keep the why | weekly | medium to high | medium | high | V | CORE | resume shows only the newest 3: reconsider |
| `task`, `done`, `block`, `drop` | track open work | daily | medium | low | high | V | IMPORTANT | overlaps issue trackers; fine for solo users |
| `brief` | text for the agent | every session (via skill) | high for agents | low | low for people | V, O | CORE (agent) | lacks the next step: proposal |
| SessionStart / PreCompact hooks | context without asking | every session | high | none | invisible | O | CORE (Claude Code) | inject the next step (proposal) |
| `attempt`, `lessons` | do not repeat a failure | occasional | medium to high | medium | low: absent from resume before this audit | V | IMPORTANT | now one line in resume; add to handoff (proposal) |
| `dashboard` | see it visually, many projects | weekly | medium | low | medium | O | IMPORTANT | calm the "Needs attention" list (proposal) |
| `preflight <file>` | before a change: decisions, failures, impact | per change (agent) | medium | low for agents | low for people | V, O | IMPORTANT | |
| `update` | what changed since last time | occasional | low | low | high (Everyday group) | V | ADVANCED | move out of Everyday: `save` does it |
| `status`, `stats` | counts | rare | low | low | high | V | LOW VALUE / UNCLEAR | merge in docs: say which to use |
| `checkpoint` | structured save | rare (save covers it) | low for people | medium | medium | V | ADVANCED | say "use save" in its help |
| `handoff`, `export` | readable handoff for a person | rare | low to medium | low | **misleading name** | V | ADVANCED | messages fixed; renaming is a proposal |
| `context` | what the agent will receive, pin/exclude | rare | low to medium | medium | low | V | ADVANCED | |
| `search`, `history`, `digest` | find and review | occasional | medium | low | medium | V | IMPORTANT | |
| `why file:line` | why is this line here | occasional | medium | low | medium (README "Going further") | V | IMPORTANT | |
| `impact` | what may break | occasional | medium | low | low | V | ADVANCED | |
| `drift` | docs naming missing files | rare | low | low | low | V | ADVANCED | |
| `verify` | exit non-zero on stale facts (CI) | CI | medium for CI users | low | low | V | ADVANCED | |
| `benchmark` | sizes, coordination benchmark | rare | low | low | low | V | LOW VALUE / UNCLEAR | |
| Coordination: `sessions`, `session`, `claim(s)`, `release`, `conflicts`, `coordination`, `proof` | parallel agents | daily for segment C only | high for C, none for others | high (many concepts) | medium | V (simulated), O (2 real sessions) | ADVANCED | keep out of the beginner path (already a separate group) |
| `recover` | after a crash or compaction | rare | medium | low | low | V, O | IMPORTANT | hook already uses it |
| `event`, `protocol` | adapters, integrators | very rare | low for users | high | low | V | ADVANCED (integrators) | hide from `--help` or mark "for integrations" |
| `demo coordination` | see coordination on a toy | once | low | low | low | V | LOW VALUE / UNCLEAR | |
| `mesh` | shared code across projects | rare | medium for monorepo-ish folders | high | low | V | EXPERIMENTAL | |
| `autopilot` | keep state current by itself | unknown | unknown | medium | low | D | EXPERIMENTAL | |
| `backup`, `restore` | move or protect memory | rare | high when needed | low | medium | V | IMPORTANT | |
| `doctor` | diagnose install | when broken | high | low | high | V | CORE (support) | |
| `support` | diagnostic report for an issue | rare | medium | low | low | D | ADVANCED | |
| `config` | settings | rare | low | medium | low | D | ADVANCED | |
| `uninstall` | remove memory | rare | medium | low | medium | V | IMPORTANT | |
| `codex-skill`, `agents-md` | Codex integration | once | unknown | low | medium | D | EXPERIMENTAL | Codex never run |
| Companion (desktop mascot) | identity, ambient status | unknown | low for workflow | separate install | README section | D | EXPERIMENTAL, outside core | keep separate, as now |

## Overload

- **Overlapping commands:** save / checkpoint / update; share / handoff / export; resume / brief / context / recover;
  status / stats. Each pair needs a sentence to distinguish. None should be removed; the help should say which one to
  use first.
- **Concepts a beginner meets:** project, fact, decision, task, checkpoint, save, handoff, brief, session, claim. The
  everyday path needs four: save, resume, handoff, and (for the agent) brief.
- **Configuration needed to start:** none beyond PATH. Good.

**Core set (8):** `init`, `save`, `resume`, `share`, `check`, `brief` (agent), `doctor`, CHECK AGAIN on facts.
Everything else can stay, one level down.
