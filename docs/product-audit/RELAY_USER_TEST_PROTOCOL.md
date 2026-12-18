# Relay: user test protocol

A moderated test with **5 to 8 developers who have never used Relay**, to find what confuses real people. Prepared on
2026-12-18. **Not run yet.** No participant has been contacted; running the test is the owner's job. Results go in
[RELAY_USER_TEST_SCORECARD.csv](RELAY_USER_TEST_SCORECARD.csv) and the report template at the end.

Five to eight people find most qualitative problems. They do not measure adoption, and their scores are not statistics.

## Participants

Prefer people who:
- use at least one AI coding agent (Claude Code preferred: it is the verified path);
- work on real software projects;
- have not read Relay's docs or seen its CLI.

Exclude anyone who helped build Relay. Note each person's OS, shell and agent, nothing else about them.

## Consent and privacy

Read this to each participant before starting, and get a spoken or written yes:

> We are testing Relay, not you. Think aloud: say what you look for and what you expect. You can stop at any time.
> We will take written notes of times, steps and your comments. We will not record audio, video or your screen unless
> you agree now, separately. We will not collect anything from your own projects.

Do not record audio, video or screens without that separate yes. Use participant codes (P1, P2...), never names, in the
scorecard.

## Environment

Use the bundled demo, not the participant's own code (unless they choose a project they can share without confidential
data).

Before each session, on the test machine:

0. Decide which Relay version is tested and write it in the scorecard (`relay --version` and the commit). Public
   `main` at the time of writing (`b998466`) does not contain the audit's fixes; to test them, install from the
   reviewed working tree or from the commit that includes them, with `install.py --source <that folder>`.
1. Remove any earlier Relay install from PATH so the participant installs it themselves (or, for a shorter session,
   pre-install and skip Task 2; note which).
2. Create a fresh copy of the demo with history to resume from:
   ```
   git clone https://github.com/danielemartelli954-blip/relay relay-src
   cp -r relay-src/examples/demo shop-demo        # PowerShell: Copy-Item -Recurse relay-src\examples\demo shop-demo
   cd shop-demo && git init && git add -A
   git -c user.name=demo -c user.email=demo@example.invalid commit -m "Demo shop"
   ```
3. For Tasks 4 to 7, a prepared memory is needed. After the participant's own `relay init` (Task 3), the moderator runs,
   out of sight, as "the previous session":
   ```
   relay decision "Prices in cents, not floats" --reason "float rounding broke totals" --at shop/cart.py:1
   relay attempt "Tried Decimal for prices" --lesson "too slow in the cart loop" --file shop/cart.py
   relay task "Handle an empty cart in the receipt" --priority high --file shop/receipt.py
   relay fact "total() sums prices in cents" --file shop/cart.py
   relay save "Cart totals now in integer cents" --next "Add a tax line to the receipt"
   ```
   then appends a line to `shop/cart.py` so one fact is out of date. **Right before Task 7** (not earlier: a session
   silent for 30 minutes is shown as stale), it starts a second session:
   `relay session start --id demo-other --provider codex --simulated --task "Receipt layout"`.
   This setup was dry-run on 2026-12-18: every command succeeds, and `git commit` fails without the `-c user.name`
   options on a machine with no git identity.
4. Have Claude Code available if the participant uses it. Use the participant's own subscription only with their consent.
5. Give the participant only the README (GitHub page) or the website. No other docs unless they find them.

## Moderator script

Introduce (2 min), consent, then for each task: read the task card exactly, start the timer, stay silent. If the
participant is stuck for 2 minutes, ask "What are you looking for?". If stuck for 4 minutes, give the smallest hint and
count one **assist**. Stop a task at 10 minutes and mark it failed.

Never name a command before the participant does. Do not explain Relay until the debrief.

### Task cards

| # | Card (read aloud) | Success when | Watch for |
|---|---|---|---|
| 1 | "Here is a tool's page. Tell me in your own words what it does and who it is for." (1 min reading) | explanation mentions resuming AI sessions or project memory | do they mention staleness? Codex? |
| 2 | "Install it on this computer, the way the page says." | `relay doctor` (or `relay --version`) works in a terminal | PATH step, new terminal, Python version |
| 3 | "This folder is a small project. Make the tool start working on it." | `relay init` ran in `shop-demo` | where they look for the command |
| 4 | *(moderator prepares the memory)* "Imagine you worked on this yesterday and now open a new session. Find out where you left off and what to do next." | they state the next step ("tax line") and notice the out-of-date fact | `relay resume`, `/relay`, the dashboard, or reading files |
| 5 | "You are stopping for today. Save where things stand so you or someone else can continue." | a save with a note; note whether they add a next step unprompted | `save` vs `checkpoint`; `--next` |
| 6 | "A colleague will continue tomorrow. Give them what they need." | `relay share` (or `/relay handoff`) wrote `.relay/handoff.link` and they can say what file to send | `relay handoff` confusion |
| 7 | "Open the visual view. Find: the next step, open tasks, the decisions, anything to double-check, and other active sessions." | each of the five found | which page; how long; what they ignore |
| 8 | Debrief questions (below) | | |

### Debrief (Task 8)

1. In one sentence, what does Relay do?
2. What was useful?
3. What did you not understand?
4. Which step was frustrating?
5. Would you use Relay in your own work? Why or why not?
6. What would make you stop using it?
7. Rate from 1 to 5: how useful it would be for you; how likely you are to use it again.

## What to record per participant

Times per task, success (yes/no/partial), errors, assists, repeated steps, confusion moments (quote them), abandoned
tasks, spontaneous comments. Use the CSV; one row per participant.

## Scores

| Measure | Definition |
|---|---|
| Initial understanding (1-5) | 1 = wrong; 3 = "notes for AI sessions"; 5 = resume + handoff + notes flagged when code changes |
| Dashboard understood (1-5) | number of the five Task 7 items found, mapped 0-1→1, 2→2, 3→3, 4→4, 5→5 |
| Assists | hints given by the moderator, all tasks |
| Critical errors | an action that loses or corrupts memory, or a wrong belief about what was saved or sent |
| Perceived utility, reuse intent (1-5) | the participant's own ratings in the debrief |

## Indicators (computed over the sample, never as a population claim)

| Indicator | Formula |
|---|---|
| Time to First Value | minutes from Task 2 start to the end of Task 4 with the next step correctly stated |
| Resume Time | Task 4 duration |
| Resume Quality | items correctly stated in Task 4 (next step, open task, stale fact, decision) ÷ 4 |
| Save Effort | Task 5 duration and commands typed; share who added `--next` unprompted |
| Handoff Success | participants who produced `handoff.link` and named it as the file to send ÷ participants |
| User Assistance Rate | total assists ÷ (participants × 7 tasks) |
| Feature Discoverability | Task 7 items found ÷ 5, averaged |
| Operational Overhead | commands typed across Tasks 3 to 6 |
| Perceived Utility, Continued Usage Intent | median of the 1-5 ratings |

## Report template

```
# Relay user test report

Date(s), moderator, Relay version/commit, machine(s), agent(s) used.
Participants: N, codes, OS/shell/agent per participant. Recorded media: none / list with consent.

## Results per task
| Task | Success | Median time | Assists | Main confusion (quotes) |

## Indicators
(table above, with numerator and denominator)

## Problems found
| ID | Problem | Participants affected | Severity P0-P3 | Evidence (quote, task, time) | Recommendation |

## What worked

## What participants would change

## Limits
N participants; demo project; moderator effects; not representative of the market.
```
