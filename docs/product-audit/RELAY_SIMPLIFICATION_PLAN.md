# Relay: simplification plan

Principle: **make the simple path obvious; keep the powerful path available.** Nothing here removes a capability.
Items marked *proposal* change behaviour or a file format and need the owner's decision before anyone builds them.
Items already done in this audit are in [RELAY_PRODUCT_IMPROVEMENTS.md](RELAY_PRODUCT_IMPROVEMENTS.md).

## 9.1 The main path

1. Install (`install.py --add-to-path`, new terminal, `relay doctor`).
2. `relay init` in the project.
3. `relay resume` (or `/relay`): where things stand.
4. `relay save "..." --next "..."` (or `/relay save`).
5. Later, `relay resume` again.
6. `relay share --summary "..."` (or `/relay handoff`), and the receiver runs `relay check`.

This path is already the one the README, `relay --help`, the bare `relay` menu, the skill and the dashboard teach.
The work left is to make it **lossless** (items 1 to 3 below) and to make the surface around it quieter (4 to 8).

## Prioritised recommendations

**Status (second round, 2026-12-18): all eleven implemented at the owner's request**, as described in RELAY_PRODUCT_IMPROVEMENTS.md, section "Second round". For item 4 the first option was taken in a non-breaking form: `relay handoff` still writes the Markdown and also refreshes `handoff.link`.

| # | Change | Why (evidence) | Impact | Cost | Type | Priority |
|---|---|---|---|---|---|---|
| 1 | A save without `--next` keeps the previous next step (show it as "next step from c3, still open") until a task is closed or a new `--next` is given | lost 9/9 in the controlled test; the most common way to save drops the most important line | high: resume accuracy | small (services.saved_next) | proposal (behaviour) | P1 |
| 2 | Put the last save's note and next step in the SessionStart brief and in `relay brief` | the hook text the agent gets by itself has no next step; `brief` 0/1 on next step | high: the agent knows what to do without running a second command | small | proposal (output the agent reads) | P1 |
| 3 | Handoff carries the next step and failed attempts | `handoff.link` 17/22 and 20/25: never the next step, never attempts | high: handoff completeness | medium: new optional fields in format 1.x, FORMAT.md, validator.html | proposal (format) | P1 |
| 4 | Resolve the "handoff" name: make `relay handoff` write `handoff.link` and print the Markdown on request, *or* rename the Markdown command (e.g. `relay handoff --readable`) and keep `relay handoff` as an alias of `share` | the word users are taught leads to the file `relay check` cannot read | medium | small, but a CLI behaviour change | proposal | P1 |
| 5 | "Needs your attention" shows changed facts first and keeps freshly written, unconfirmed facts out of the count (or in a collapsed "not confirmed yet" group) | 1 real signal among 4 items in scenario B; grows with every fact | medium: dashboard usefulness | small (dashboard JS/API) | proposal (presentation) | P1 |
| 6 | `relay --help`: move `init` into Everyday; move `update`, `status` into Project knowledge or Setup; mark `event`, `protocol`, `demo` "for integrations" | first command listed last; overlaps | low to medium | small | UX (owner may prefer the current grouping) | P2 |
| 7 | One sentence in each overlapping command's help naming the everyday one: `checkpoint` → "Most people use relay save"; `brief`/`context` → "relay resume is the human view"; `stats` vs `status` | five overlapping groups need explanation today | low | trivial | UX | P2 |
| 8 | `relay resume`: show all current decisions up to 5, like `brief` | oldest decision (often foundational) drops out after 3 | low to medium | trivial | proposal (output) | P2 |
| 9 | `relay check` exit code: distinguish "the sender already marked this stale" (warning) from "it changed since the handoff" (problem) | exit 1 on identical code 9/9 | low | small | proposal (exit codes are an interface) | P2 |
| 10 | README: lead "Why" with the differentiator ("notes that tell you when they are out of date") and say who it is for in one line | the unique, deterministic benefit is the 3rd bullet | medium for first impression | trivial, plus it/fr/es | UX (public text: owner's call) | P2 |
| 11 | Hide type hints (`<bool>`, `<str>`) in `--help` | noise in every option table | low | small (Typer/rich setting) | UX | P3 |

## 9.2 Progressive disclosure

| Level | Commands | Where they appear |
|---|---|---|
| Everyday | `init`, `resume`, `save`, `share`, `check`, `dashboard` | README table, bare `relay`, top of `--help`, dashboard home |
| Advanced | `fact`, `confirm`, `decision`, `task`/`done`/`block`/`drop`, `attempt`/`lessons`, `search`, `history`, `digest`, `why`, `impact`, `preflight`, `brief`, `context`, `handoff`/`export`, `backup`/`restore`, `doctor`, `uninstall` | `--help` groups, "Going further" in README, CLI_REFERENCE |
| Specialist | sessions and claims, `coordination`, `recover`, `proof`, `event`, `protocol`, `demo`, `mesh`, `autopilot`, `drift`, `verify`, `stats`, `benchmark`, `support`, `config`, `agents-md`, `codex-skill` | their own docs pages; not on the first screen |

The current `--help` groups already approximate this. The gap is mostly order (item 6) and the Everyday group holding
`update`, `status` and `brief`, which a person rarely needs.

## 9.3 Onboarding

Nothing new to build. The user must learn: where to start (`relay init`), what to type (`save`, `resume`, `share`),
what Relay does (keeps notes, flags them when code changes), where the notes live (`.relay/`, git-ignored), how to get
the work back (`resume`), how to pass it on (`share`). All six are already in the README's first screens and in
`relay init`'s closing message. Do not add an onboarding wizard.

## 9.4 Errors

Keep the current one-line style ("what failed: next command"). Done in this audit: `relay check` on the wrong file.
Still worth checking with users: the hook error when `relay` is missing from PATH, which appears in the shell's own words.

## Chapter 10: complexity, per feature

| Feature | Recommendation |
|---|---|
| `save`, `resume`, `share`, `check`, `init` | Keep; make lossless (1 to 3) |
| `handoff` / `export` | Rename or realign (4) |
| `checkpoint`, `update`, `status`, `stats` | Keep; document "use save / resume instead" (7); move in `--help` (6) |
| `brief`, `context` | Keep; for agents and debugging what the agent sees |
| Coordination group | Keep; Specialist; already a separate group and doc |
| `event`, `protocol`, `demo` | Keep; mark for integrators (6) |
| `mesh`, `autopilot` | Keep as experimental; evaluate removal later only with usage evidence |
| `benchmark` | Keep; candidate to move under a developer/maintainer section later |
| Companion | Keep separate, as now |

## Expected effect, and how to check it

Re-run [controlled_experiment.py](controlled_experiment.py) after items 1 to 3: expected resume accuracy 9/9 after a
save without `--next`, and the next step present in brief and handoff. Re-run the user test after items 4 to 6:
expected fewer `relay handoff` mistakes in Task 6 and faster Task 7.
