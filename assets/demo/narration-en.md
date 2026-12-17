# Relay videos: script, storyboard and production notes (English)

Italian version: [narration-it.md](narration-it.md).

## What exists

| File | Length | Subtitles |
|---|---|---|
| [short-demo.mp4](short-demo.mp4): Relay in 60 seconds | 1:09 | [EN](short-demo-en.srt) · [IT](short-demo-it.srt) |
| [full-walkthrough.mp4](full-walkthrough.mp4): complete tutorial | 6:39 | [EN](full-walkthrough-en.srt) · [IT](full-walkthrough-it.srt) |

Both are silent, 1280x720, assembled with ffmpeg from real material: output of Relay commands run on a small demo
project, the output of a real Claude Code 2.1.334 session (abridged), screenshots of the running dashboard and an image
of the companion. They are not live screen recordings and have no voice-over. The script below can be read as one.
The Claude Code scene and the terminal scenes are separate runs on the same demo project, so the task list differs slightly between them.
No Codex session is shown, because none has been run.

## Video A: Relay in 60 seconds

| Time | Scene | On-screen text | Voice-over |
|---|---|---|---|
| 0:00 | Three session cards | One project. Many sessions. | One project, many AI sessions, lots of context. |
| 0:06 | Title | The session ends. The context is gone. | When the session ends, what you decided and what was next goes with it. |
| 0:12 | Title | Relay. Resume · Save · Hand over | Relay keeps it. On your machine. |
| 0:18 | Terminal: `relay init` | Initialize the project once | Initialize your project once. |
| 0:25 | Claude Code: `/relay` | In Claude Code, type /relay | In Claude Code, type slash relay and the agent picks up the project. |
| 0:34 | Terminal: `relay save` | Save where things stand | Before you stop, save where things stand, in one line. |
| 0:42 | Terminal: `relay resume` | Resume days later | Days later, resume: decisions, open tasks and the next step are there. |
| 0:51 | Dashboard overview | The same memory in a local dashboard | It is all in a local dashboard too. |
| 0:58 | Companion | And a 3D desktop companion (experimental) | And a small 3D companion is on its way. |
| 1:03 | Closing | github.com/danielemartelli954-blip/relay | Relay is open source. Try it. |

## Video B: complete tutorial

| Time | Chapter | Shown | Voice-over |
|---|---|---|---|
| 0:00 | 1. What Relay is | Title, the three actions | Relay is a local memory for a code project. It does three things: resume, save and hand over. |
| 0:29 | | Privacy card | It has no AI of its own and sends nothing anywhere. Notes stay in a `.relay` folder inside your project. |
| 0:45 | 2. Installation | Commands to type | You need Python 3.11 or newer. Download `install.py`, run it, open a new terminal and check with `relay doctor`. |
| 1:10 | 3. Initialization | `relay init` | Go into your project and run `relay init`, once. |
| 1:34 | 4. The CLI | `relay fact`, `relay brief` | A fact points at the lines it comes from: if they change, Relay asks you to check it again. `relay brief` is what an agent reads first. |
| 2:20 | 5. Claude Code | Real `/relay` session, the three commands | Type `/relay` to pick up, `/relay save` to save, `/relay handoff` to hand over. The skill runs the same CLI you just saw. |
| 3:12 | 6. Codex | Commands to type, with the warning | For Codex the same skill is called `$relay`. It has not been run in a real Codex session yet. |
| 3:34 | 7. Resume, save, handoff | `relay save`, `relay resume`, `relay share`, `relay check` | Save with one line and a next step. Resume shows it back. Share writes the handoff; the receiver checks it against their own code. |
| 5:04 | 8. Dashboard | Overview, tasks, handoffs | `relay dashboard` opens a local page: next step, tasks, decisions and handoffs. |
| 5:47 | 9. The 3D companion | Companion image | A desktop mascot that reacts to Relay events. Experimental, Windows 11 only so far, not released. Relay works fully without it. |
| 6:09 | 10. Help | Docs and support | Guides are in `docs/`, in four languages. Something broken? `relay doctor`, then `relay support`. |
| 6:29 | Closing | Repository address | Resume, save, hand over. That's Relay. |

## Recording a live version

- 1920x1080, 30 fps, one monitor, notifications off. OBS Studio: a Display Capture or Window Capture source is enough.
- Use a throwaway project (the videos use a four-file "bookshop"). Never record a real project, your home folder or a token in the dashboard address bar.
- Terminal font 20 to 24 px, 100 columns, dark theme. Set a short prompt so your user name is not on screen.
- Type the command, press Enter, then hold still for two seconds longer than it takes to read the output.
- Record each chapter as its own take. For the dashboard, hide the address bar (F11): it contains the access token.
- Record Codex only if it really runs. Keep the "not verified" wording until then.

## Editing

- Cut on the Enter key; use hard cuts between terminal shots and a 300 ms cross-fade between chapters. No other effects.
- Zoom to 130% on the one line that matters (the `next` line in `relay resume` is the payoff).
- Overlay text: bottom centre, one line, at most eight words, the verb in the brand cyan `#22D3EE`.
- Music optional and quiet (under -24 LUFS), license checked before publishing.
- Burn in nothing: publish the `.srt` files so viewers choose the language. Re-time them if you re-record.
