# Relay Companion — usability test protocol (not yet run)

**Status: designed only.** No participant has been contacted and no result exists. Whoever runs this must recruit people themselves; nothing here may be presented as a finding until sessions have been held and recorded.

## Goal

Find out whether a developer who uses an AI coding agent understands the companion, trusts its permission model, and finds its suggestions useful rather than annoying, within the first week.

## Participants

5–8 people who use a coding agent at least weekly on a Windows machine. Mix of solo and team work. Consent in writing; they may stop at any moment; no personal data beyond a first name or code (P1..P8).

## Setup per participant

- Install from the user guide on their own machine, on a real project of theirs (they choose; a copy is fine).
- Ceiling left at the default (2). Window title and voice off.
- Observer sees the participant's screen with their agreement; no recording of the screen unless they agree; no audio kept unless they agree.

## Tasks (30–40 minutes, think aloud)

1. Install and start the companion; say in your own words what it shows.
2. Ask for the status of the project; ask for the next task.
3. Try to copy a text with the companion. (Expected: refused at level 2.) Without help, find out why and decide whether to raise the ceiling.
4. Raise the ceiling to 3 if you want; create a note; open a folder.
5. Ask for a checkpoint; find and approve the waiting action; then reject another.
6. Start a long request and press the stop button; check that it stopped and read the audit log.
7. Work normally for one week with the companion running; a short diary entry per day.

## Measures

| Measure | How |
|---|---|
| Task success without help (tasks 1–6) | observer notes: done / done with hint / not done |
| Time to first understanding of the permission message | stopwatch on task 3 |
| Trust | 1–5 after tasks: "I know what it can and cannot do" and "I could stop it at any time" |
| Suggestions | per day: shown, accepted, dismissed (from the audit log `suggestion*` lines, with consent) |
| Annoyance | diary: "interrupted me at a bad time" yes/no, free text |
| Would keep using | yes/no and why, at day 7 |

## Pre-set thresholds (decide before the first session, then do not move them)

- At least 5 of 8 complete tasks 1, 2 and 5 without help.
- Suggestion acceptance below 20% or "bad time" reports above 1 per day for 3 participants: lower the attention budget or turn that suggestion kind off by default.
- Anyone who cannot explain how to stop an action: redesign the stop control.

## Reporting rules

Report counts with the group size (for example "4 of 6"), not percentages of small groups. Quote participants only with consent. State every deviation from this protocol. Do not generalise beyond these people.
