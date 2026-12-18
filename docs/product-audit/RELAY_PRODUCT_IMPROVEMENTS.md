# Relay: improvements made during the product audit

Base: commit `b998466`. Changes are uncommitted in the working tree, for the owner to review. **First round** (sections
1 to 5 below): no feature was added and no capability changed: only output, messages, help text and documentation. The
**second round** (last section), asked for by the owner, changes behaviour, the handoff format and the help layout. First-round files: `src/relay/cli.py`,
`src/relay/reports.py`, `tests/test_release_lab.py`, `docs/CLI_REFERENCE.md`, plus this folder.

## 1. `relay resume` names each fact to check again

- **Problem.** After the code under a fact changed, resume printed `facts to check again: f2`. The reader had to run
  another command to learn what f2 says.
- **Evidence.** Controlled test, 9/9 trials (RELAY_CONTROLLED_TEST_RESULTS.md, "Stale context").
- **Change.** One line per fact, at most five, then `and N more facts to check again: relay brief`:
  `CHECK AGAIN f2 (its source changed): Session lifetime is one hour`. "Source" because the list also holds facts
  invalidated or doubted through a fact they depend on.
- **Expected effect.** The agent or person sees what may be false without a second command.
- **Verified by.** New test `test_resume_names_facts_to_check_and_points_at_failed_attempts`; experiment re-run:
  `relay resume` now flags the changed fact with its text 9/9.

## 2. `relay resume` mentions failed attempts

- **Problem.** Failed approaches recorded with `relay attempt` never appeared in resume, brief or the handoff, although
  the README promises that Relay keeps "what failed" so the next agent does not repeat it.
- **Evidence.** Controlled test: failed attempts 0/2 in resume, brief and `handoff.link` (scenarios B and C).
- **Change.** One line when failed attempts exist: `tried before: Tried celery for the worker (failed), and 1 more: relay lessons`.
  Attempts that worked or were partial are not counted.
- **Expected effect.** The next session knows a failure is on record and where to read it.
- **Verified by.** Same new test; experiment re-run: failed attempts in resume 0/2 → 1/2, overall resume coverage
  13/22 → 14/22 (B) and 13/25 → 14/25 (C).

## 3. `relay check` says which file it reads

- **Problem.** `relay handoff` writes `.relay/handoff.md`; `relay check .relay/handoff.md` answered only
  `relay: not a readable handoff: ...`. README and skill call the `relay share` file "the handoff", so the mistake is
  easy to make.
- **Evidence.** Reproduced by hand on scenario A.
- **Change.** The message now ends: `relay check reads the .relay/handoff.link file that relay share writes (relay
  handoff writes a Markdown copy for people, which cannot be checked)`. The same message reaches the dashboard's
  "check pasted text" and `relay doctor`; the exception type and exit code are unchanged.
- **Verified by.** New test `test_check_explains_which_file_it_reads`.

## 4. `relay handoff` explains itself

- **Problem.** Help said only "A readable handoff for a person"; options had no help; nothing pointed at `relay share`.
- **Change.** Help: "A Markdown or HTML handoff for a person to read. To hand work to another agent, use relay share."
  `--format` "md, html or json", `--output` "Where to write it". After writing, one line on standard error:
  "For another session or agent, and for relay check, use relay share: it writes .relay/handoff.link."
- **Verified by.** `relay handoff --help`; full test suite.

## 5. Help text for options that had none

- `relay fact --file`: "The file it comes from. Relay marks the fact CHECK AGAIN when that file (or those lines)
  change." `--start` / `--end`: first / last line, optional. This is the option that enables Relay's main advantage;
  it had no description.
- `relay task --priority`: "high, medium or low" (the only accepted values).

## 6. CLI reference

`docs/CLI_REFERENCE.md` updated for items 1 to 5 (`check`, `fact`, `handoff`, `resume`, `task`).

## Before and after (measured)

| | Before | After |
|---|---|---|
| Resume coverage, scenario A / B / C | 5/8, 13/22, 13/25 | 6/8, 14/22, 14/25 |
| Changed fact shown with its text in resume | 0/9 | 9/9 |
| Failed attempts visible in resume | 0/9 trials | 9/9 trials (newest one + pointer) |
| `relay check handoff.md` tells you what to do | no | yes |
| Options without help among `fact`, `task`, `handoff` | 6 | 0 |

Time, comprehension and assistance were not measured with people; the user test will.

## Not changed, deliberately

- README and QUICKSTART: not changed.
- **Drift introduced, to fix before committing or at the next docs pass:** `docs/it/`, `docs/fr/` and `docs/es/`
  `CLI_REFERENCE.md` still describe the old `check`, `fact`, `handoff`, `resume` and `task` text; the screenshot
  `assets/screenshots/cli-resume.png` and the demo GIF/videos show the old `facts to check again: f2` line.
- Everything in RELAY_SIMPLIFICATION_PLAN.md marked *proposal*: behaviour, file format or public text the owner should decide.

## Tests

Full suite after the changes: see RELAY_PRODUCT_AUDIT_FINAL.md, "Verification".

## Second round: the simplification plan, implemented at the owner's request

The owner asked for every proposal to be implemented ("IMPLEMENTA TUTTO"). Unlike the first round, some of these
change behaviour, the handoff format and the help layout. Nothing was removed: every command and option still exists.
Files touched: `src/relay/services.py`, `context.py`, `reports.py`, `models.py`, `cli.py`, `dashboard/api.py`,
`dashboard/static/views.js`, `docs/FORMAT.md`, `docs/validator.html`, `docs/CLI_REFERENCE.md` (and it/fr/es),
`README.md` (and it/fr/es), `CHANGELOG.md`, `tests/test_release_lab.py`.

| # | Change | Verified by |
|---|---|---|
| 1 | A save without `--next` keeps the earlier save's next step until a task is closed or a new `--next` is given. `save` prints `next step kept from c1: ...`; resume and the dashboard say `from save c1` | test `test_a_save_without_next_keeps_the_step_and_every_view_shows_it`; experiment: kept 9/9 (was lost 9/9) |
| 2 | `relay brief` (all levels, so also the SessionStart brief) starts with `last saved: ...` and `next step (...): ...`, and lists the 3 latest failed attempts with their lesson | same test; experiment: brief 8/8, 22/22, 25/25 (was 4/8, 16/22, 19/25); hook output checked by hand |
| 3 | `handoff.link` format 1.1: optional `next_steps` and `tried` (up to 5 failed attempts). FORMAT.md, validator.html and the dashboard's Hand over page updated; 1.x readers ignore unknown fields | same test; experiment: handoff 8/8, 22/22, 25/25 (was 5/8, 17/22, 20/25); Hand over page checked in a browser |
| 4 | "handoff": `relay handoff` keeps writing the Markdown for people, now with where things stand and failed attempts, and after a save also refreshes `.relay/handoff.link`. `relay check handoff.md` checks the `handoff.link` next to it. Chosen over renaming because it breaks no script and no habit. It keeps the summary an earlier `relay share --summary` wrote; the last save line is used only when there is no link yet | tests `test_handoff_refreshes_the_link_and_check_reads_it`, `test_handoff_keeps_the_summary_share_wrote` |
| 5 | Dashboard "Needs your attention": the count and the list hold changed or blocked items; notes nobody confirmed yet come after them (API order) and are one line with a link on the home page | test `test_attention_list_puts_changed_facts_before_unconfirmed_notes`; home page checked in a browser: "Needs your attention (1)", then "1 note not confirmed yet" |
| 6 | `relay --help`: Everyday is `init, resume, save, share, check, dashboard`; `update`, `status`, `brief`, `checkpoint` moved to Project knowledge; `event`, `protocol`, `demo` in "For integrations and demos" | existing help test; output read |
| 7 | One sentence naming the everyday command in `checkpoint`, `brief`, `context`, `update`, `status`/`stats`, `export` | output read |
| 8 | `relay resume` shows the 5 latest current decisions, then `and N older decisions` | test `test_resume_shows_five_decisions_and_help_hides_plain_types`; experiment: resume 16/22, 18/25 (was 14/22, 14/25) |
| 9 | `relay check`: facts the sender had already marked stale are `note:` lines and exit 0; anything changed since the handoff still exits 1. The dashboard's check page is unchanged (it lists both) | test `test_check_notes_facts_the_sender_marked_stale_without_failing`; experiment: identical code exit 0, after a receiver edit exit 1 (9/9) |
| 10 | README "Why" leads with the check-again benefit and says who Relay is for, in all four languages | read |
| 11 | `<bool>`, `<str>`, `<list[str]>` hidden in help tables; numbers and choices still shown. Guarded: if Typer changes, the help keeps its types | same test as 8 |

Not done: the screenshots, demo GIF and videos still show the old output; the pip "Uninstalling" line on a fresh
install (P3) was not investigated further. Full suite: 170 passed, 4 skipped; ruff clean; mypy no issues.
