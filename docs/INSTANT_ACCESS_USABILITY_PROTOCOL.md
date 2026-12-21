# Instant Access: user test protocol and scorecard

**Status: not run.** No participant exists and no feedback is recorded. This file is the protocol; the extension of [RELAY_COMPANION_USABILITY_PROTOCOL.md](RELAY_COMPANION_USABILITY_PROTOCOL.md).

## Participants

5 to 8 developers who use VS Code and at least one coding agent, none involved in Relay. Recruit outside the project. Windows 11, one session of 30 minutes each, screen recorded only with consent.

## Setup (identical for everyone)

Install the build, `relay init` in a prepared demo repository with two tasks and one decision recorded, window title and clipboard **off** (default). The shortcut is shown once, not explained.

## Tasks

1. Open Relay while working in VS Code. *(Time to Access: shortcut press to a focused input; observer stopwatch or the app trace.)*
2. Find out where you stopped yesterday. *(Context Reuse: did they have to type anything about the project?)*
3. Ask something that needs an AI with the provider off. *(Is the refusal understandable? Do they find how to turn it on?)*
4. Turn the provider on (facilitator allows), select an error text in the editor, copy it, ask "find the problem" with the clipboard box ticked. *(Is the approval step clear?)*
5. Press Stop during a slow request.
6. Close it and go back to the editor. *(Did the editor keep focus?)*

## Scorecard (per participant)

| Measure | How |
|---|---|
| Time to Access | seconds from the first press to typing; count of failed attempts |
| Time to First Result | seconds from Enter to a result they call usable |
| Interactions | key presses and clicks to finish each task (observer count) |
| Corrections | times they rewrote a request or undid something |
| Context typed | words about the project that they typed and Relay already knew |
| Wrong context | results built on the wrong project, app or text |
| Clarity | 1 to 5: "I understood what Relay was doing and why" |
| Trust | 1 to 5: "I would let it read my clipboard when I ask" |
| Utility | 1 to 5: "this saves me time" and "I would keep it installed": yes / no, why |

Report counts and quotes; with 5 to 8 people do not give percentages. Record failures as findings, not as user error.
