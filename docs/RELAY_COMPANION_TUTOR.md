# Relay Companion - Universal Tutor

> **Status: experimental, not released.** The Companion lives on the `companion` branch and is not part of any Relay release.

Status: **prototype for internal testing**. Written 2026-12-18 after building and running it on one Windows 11 machine.
Nothing here was committed or published. No person other than the author has used it.

## What it is

One conversation layer, `relay companion tutor`, on top of the companion core and Instant Access that already existed.
It does not replace the mascot, the launcher or the permission model; it reuses them.

| Spec role | What exists | Where |
|---|---|---|
| Teacher | A built-in 5-lesson Python course with a check after each lesson, hints, resume, remembered gaps | `companion_learning.py`, `companion_tutor.py` |
| Explainer | Ten common Python errors explained locally from text; anything else goes to a provider if one is on | `companion_tutor.explain_error` |
| Guide | Routed to a provider with a step-by-step instruction (what, why, expected result, how to verify). Nothing local | `_PROMPT_HEAD["guide"]` |
| Build with me | Idea -> four requirement questions -> a Work Package -> preview -> approval -> send -> Result Package -> plain explanation -> optional linked review package | `companion_exchange.py`, `provider.send` action |
| Think with me | Routed to a provider with a critique instruction. Nothing local | `_PROMPT_HEAD["think"]` |

## The modules of the spec, mapped to the real code

| Spec module | Real code |
|---|---|
| Companion UI | existing mascot and launcher; `panel.ts` falls back to the tutor when no rule and no provider took a request |
| Tutor Conversation Manager | `companion_tutor.respond` |
| Intent Classifier | `companion_tutor.classify` (regular expressions; no model) |
| Context Resolver | `companion_tutor.resolve` on top of `instant_access.gather` |
| Learning Memory | `companion_learning.py`, file `learning.json` in the settings folder |
| Provider Router | `companion_exchange.choose` (deterministic) + `companion_tutor.decide_provider` |
| Relay Work Exchange | the one store in `relay/work/store.py` (under RELAY_HOME); `companion_exchange.py` only declares providers, runs them on an approved package and reads the result |
| Result Interpreter | `companion_exchange.interpret`, `review_package` |
| Event Listener | `companion_tutor.explain_activity` reads the sessions agents declared to Relay's coordination layer |
| Permissions Manager | existing ceiling, audit chain, taint, approvals, stop flag; `provider.send` is level 4 |
| Voice Interface | the existing null-provider interface; nothing new |

## Work Exchange (updated in the 0.6 consolidation)

When the tutor was first written, the Work Exchange lived in an unpublished worktree, so the tutor kept its own small
package files under `<project>/.relay/exchange/`. The consolidation merged both and removed that second store: a package
the tutor prepares is now an ordinary Work Package (source `companion`, status `incoming`). It shows in `relay work list`,
in the dashboard's "Work between tools" page and over MCP (`relay mcp`), a person approves it there or when sending it
from the companion, and only a person accepts the result. Files written by the old version under `.relay/exchange/` are
no longer read; that format never shipped in a release. See `docs/consolidation/WORK_EXCHANGE_AUDIT.md`.

## Decisions taken by default

- **Learning memory is not in `.relay/state.db`.** The spec says to reuse Relay's memory. The database is shared with real projects through an
  editable install, and a schema change would migrate them. Learning belongs to the person, not to a project, so it is a JSON file in the
  settings folder. This is a deviation from the spec, on purpose.
- **No provider ships and none is on.** Claude is reachable only through the existing `ai_provider claude` option (the `agent.claude` action,
  no tools). Other assistants are declared by the person with `tutor providers add NAME --caps ... -- COMMAND ARGS`; the request goes on
  standard input, never inside the command; shells and script hosts are refused.
- **Routing**: capabilities, then availability, then the person's choice (`--provider`, or `providers prefer`), then local before remote,
  then name. The answer always says why a provider was chosen or skipped. A given input always gives the same choice (tested).
- **Sending is level 4 and always waits for approval**, even when the person raised the ceiling to 4.

## Privacy, as built

- `tutor ask` without `--yes` only shows what would leave; `tutor package ID` lists every item with its source and size; a provider marked
  `--local` is reported as not leaving the computer. Passing `--yes` in the same command skips the pause, by the person's choice. The approval
  list (`relay companion pending`) shows the package id and the provider, **not the content**: run `tutor package ID` first.
- The window title and the clipboard stay off until the person turns them on; the clipboard is read once, when `--clipboard` is given.
- Selected or pasted text is wrapped as untrusted data, flagged for injection phrases, and a plan that used it needs approval at level 2 and above.
- No screenshots, no microphone, no telemetry, no network library in the new modules (a test checks the imports).
- The learning file holds topic, level, goal, lessons done, wrong-answer counts. It can be shown, corrected, forgotten, blocked per topic, or switched off.

## Honest limits

- **Relay does not sandbox a provider.** A declared provider such as `claude -p` with tools can change any file that the person's account can
  change. Relay gates the *sending*, runs it in the project folder, and records which files changed according to `git status`. It does not
  prevent the changes. `git status` sees nothing in a folder that is not a git repository.
- **Relay never sees whether tests ran.** `observed.tests_run` is always `null`; the interpreter says so and labels a provider's claim
  ("tutti i test passano") as a claim.
- A "second opinion" is a new work package linked to the first (`parent`). It is not sent anywhere until the person sends it.
- Local teaching covers one subject, Python basics. The tutor is **universal in design, not in local knowledge**: other subjects need a provider.
- Screenshots (OCR or vision) are not implemented; only text of an error can be explained.
- Event listening is limited to the sessions agents declare. Relay cannot see what Claude Code or Codex do inside their own tools.
- Voice: no real speech provider exists; the microphone is never opened.
- Level 3 (several providers at once) is not implemented. Latency and token measurements for the tutor were not taken.

## Acceptance tests of the spec

Results of 2026-12-18. "Fake" means a stand-in program that records its input and answers; it proves Relay's handling, not any real AI.

| # | Test | Result |
|---|---|---|
| 1 | General request in any domain | **Prototype.** Local only for Python and common errors; anything else needs a provider and no real provider was called |
| 2 | Learn Python from zero, first lesson, comprehension check | **Implemented and tested** (local, no provider) |
| 3 | Continuity, only relevant memory | **Implemented and tested**: resumes at lesson 2 and does not mention an unrelated stored topic |
| 4 | Explain an error from a screenshot | **Partially**: pasted error text, ten known errors, locally. Screenshots **not implemented** |
| 5 | Build a feature, Work Package to an available provider | **Implemented and tested with a fake provider.** Not run against Claude Code or Codex |
| 6 | Result Package explained, with tests really run | **Implemented and tested with a fake.** The explanation separates what Relay observed from what the provider claimed. Relay cannot observe tests, so it never says they ran |
| 7 | Second opinion from Codex | **Linked package implemented and tested.** Codex is not installed here and was not used |
| 8 | Provider offline | **Implemented and tested**: the reason is stated, local functions remain, the mascot is untouched |
| 9 | Permission on file-changing operations | **Implemented and tested**: refused below level 4, waits for approval, stop flag respected. See the sandbox limit above |
| 10 | No graphic or performance regression | whole `pytest` run and `npm test` pass, `tsc` clean, build compiled (counts in the final message). **FPS and CPU were not re-measured** |

Live check: the same commands the panel runs (`ia ask`, then `tutor ask`) were run against the user's editable install with a scratch
settings folder: lesson, short reply read as its answer, build package with no provider. **The panel was not clicked by hand in this build.**

## Commands

```
relay companion tutor ask -- "voglio imparare Python da zero"      # a turn; add --yes to send what the preview showed
relay companion tutor answer python-basics "6"
relay companion tutor memory show | forget [TOPIC] | correct TOPIC FIELD VALUE | block TOPIC | switch on|off
relay companion tutor providers list | add NAME --caps code,files -- COMMAND | remove | switch NAME on|off | prefer NAME
relay companion tutor package ID [--provider NAME]
relay companion tutor send ID --provider NAME                       # level 4: then relay companion approve ACTION_ID
relay companion tutor results | result ID | second-opinion ID [--provider NAME]
relay companion tutor activity | status
```
