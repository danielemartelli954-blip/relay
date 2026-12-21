<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/relay-logo-dark.svg">
    <img alt="Relay" src="assets/branding/relay-logo-light.svg" width="236">
  </picture>
</p>

<h3 align="center">Pick up where your last AI session stopped.</h3>

<p align="center"><b>English</b> · <a href="README.it.md">Italiano</a> · <a href="README.fr.md">Français</a> · <a href="README.es.md">Español</a></p>

<p align="center">Relay is a local project memory for Claude Code, Codex and your terminal.<br>Stop explaining your project again in every new AI session: <b>resume</b>, <b>save</b>, <b>hand over</b>.</p>

<p align="center">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-22D3EE">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3B82F6">
  <img alt="Local, no AI API" src="https://img.shields.io/badge/local-no%20AI%20API-64748B">
  <img alt="Status: alpha" src="https://img.shields.io/badge/status-alpha-F2B45A">
</p>

<p align="center"><img alt="relay init, save, resume, share" src="assets/demo/relay-demo.gif" width="800"><br><sub>Real command output, from a small demo project: save, resume, hand over, and a task handed to another AI tool.</sub></p>

## Three things to remember

| | Claude Code | Terminal | What you get |
|---|---|---|---|
| **Resume** | `/relay` | `relay resume` | where work stopped, decisions, open tasks, the next step |
| **Save** | `/relay save` | `relay save "Cart done" --next "Add tests"` | what changed and where things stand, kept for next time |
| **Handoff** | `/relay handoff` | `relay share` | one file for another session, agent or person |

That is the whole daily workflow. Everything else is optional.

## What is Relay?

A command-line tool that keeps notes about a code project in a `.relay/` folder inside it: what changed, what was decided and why, what failed, what is left to do. Your AI agent reads those notes at the start of a session and adds to them at the end.

## Why should I use it?

For developers who work on one project across many AI coding sessions, or hand it between agents and people.

- Notes point at the code they came from. When that code changes, Relay marks the note **check again** instead of repeating something that may no longer be true.
- A new session starts from a short brief instead of re-reading the codebase and asking you again.
- Decisions keep their reason, so the next agent knows not to undo them.
- You can switch agent, or hand the work to a colleague, with one file.

## How does it work?

<p align="center"><img alt="Relay architecture" src="assets/diagrams/architecture.svg" width="620"></p>

Relay has no AI of its own. It compares file hashes and keeps a small SQLite database; your agent does the reasoning and calls the `relay` command. No account, no server, no network.

## How do I install it?

You need Python 3.11 or newer. Git is optional. Relay is not on PyPI yet.

| | Windows (PowerShell) | macOS / Linux |
|---|---|---|
| 1. Get the installer | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` |
| 2. Install | `py install.py --add-to-path` | `python3 install.py --add-to-path` |
| 3. Check, in a new terminal | `relay doctor` | `relay doctor` |

Then, inside your project:

```
relay init
relay save "First look done" --next "Fix the login test"
relay resume
```

No administrator rights needed. pipx, uv, updating, uninstalling and known problems: [docs/INSTALLATION.md](docs/INSTALLATION.md). Five-minute guide: [docs/QUICKSTART.md](docs/QUICKSTART.md).

## How do I use it with Claude Code?

Install Relay first (above): the plugin calls the `relay` command, it does not install it. Then type these two lines in Claude Code:

```
/plugin marketplace add danielemartelli954-blip/relay
/plugin install relay@relay
```

Then type `/relay`, or just say "let's pick up". `/relay save` and `/relay handoff` do the other two. The agent gets a short brief at the start of each session by itself (the last save, the next step, open tasks, notes to check again); saving happens when you or the agent run save. Tested in real Claude Code sessions on Windows (2.1.334 for the plugin, 2.1.352 for the Work Exchange over MCP). [Details](docs/CLAUDE_CODE.md)

## How do I use it with Codex?

The same skill, in OpenAI's skills format. This writes it to `~/.agents/skills/relay/`:

```
relay codex-skill --write
```

Restart Codex, then type `$relay` or pick the skill from `/skills`. Same CLI, same memory as Claude Code.

> **Not verified yet.** The skill follows OpenAI's documentation, but it has not been run inside a real Codex session. If you try it, [tell us what happened](https://github.com/danielemartelli954-blip/relay/issues). [Details](docs/CODEX.md)

## Move work between AI tools (Work Exchange)

**Relay connects the AI tools you already use, so your work can move between them without losing context.** Think in ChatGPT, build in Claude Code, review with Codex: a spec, a task or a review travels as a **work package** with its goal, acceptance criteria and permissions, and comes back as a **result** that shows what the agent says it did *and* which files really changed. You approve before an agent starts, and you decide when it is done.

```
relay work paste --project . --to claude_code    # a spec you copied from ChatGPT
relay work open <id>                             # approve it; one line to give Claude Code
relay work show <id>                             # its result, and the files that really changed
relay work review <id> --to chatgpt              # optional second opinion
relay work accept <id>                           # or: relay work rework <id> --corrections "..."
```

| Tool | How it connects | Verified |
|---|---|---|
| Claude Code | MCP (`relay mcp`), CLI, skill | **yes**, in a real session |
| Codex, Gemini CLI, Cursor, Windsurf | MCP (`relay work connect <tool>`) | configured from their docs, not run yet |
| ChatGPT, Claude, Gemini, Perplexity (web) | "Send to Relay" browser extension, or copy and paste | extension host tested; popup not yet run in a real browser |

No AI decides anything, nothing leaves your computer, no provider login is stored. Only a person approves a package (at a terminal or with the dashboard's Approve button) and only a person accepts its result: the MCP server has no tool for either. Text copied from a chat stays marked as imported data, never as your instructions.

<p align="center"><img alt="The Work between tools page of the dashboard" src="assets/screenshots/dashboard-work-dark.png" width="800"></p>

<details><summary>The same in a terminal</summary>

![relay work create, list and show](assets/screenshots/cli-work-exchange.png)

</details>

[First work package](docs/guides/FIRST_WORK_PACKAGE.md) · [How it works](docs/architecture/WORK_EXCHANGE.md) · [What is verified](docs/testing/COMPATIBILITY_MATRIX.md)

## What does the dashboard look like?

`relay dashboard` opens the same memory in your browser, on `127.0.0.1` only: next step, tasks, decisions, handoffs, work between tools, and what needs your attention. Light and dark themes. [Details](docs/DASHBOARD.md)

<p align="center"><img alt="Relay dashboard" src="assets/screenshots/dashboard-overview-dark.png" width="800"></p>

<details><summary>More screenshots: light theme, tasks, handoffs, terminal</summary>

![Where things stand, light theme](assets/screenshots/dashboard-overview-light.png)
![Tasks](assets/screenshots/dashboard-tasks-dark.png)
![Handoffs](assets/screenshots/dashboard-handoffs-dark.png)
![Work between tools, light theme](assets/screenshots/dashboard-work-light.png)
![relay resume](assets/screenshots/cli-resume.png)
![relay save](assets/screenshots/cli-save.png)
![relay check](assets/screenshots/cli-handoff.png)

</details>

## The 3D desktop companion and the tutor (experimental)

<img alt="Relay companion" src="assets/screenshots/mascot.png" width="150" align="right">

A small robot that sits on your desktop and reacts to what happens in your project: a session starting, a save, a handoff, a failed check. Relay does not need it.

It is **experimental**. The source is in [`companion-desktop/`](companion-desktop/) (Tauri and Three.js) and there is no ready-made download: you build it yourself, with Node.js and Rust. It has been run on Windows 11 only, and the desktop binary was not built again for this version. The `relay companion` commands come with Relay and work without the app: a permission ceiling that only you can raise, an audit log, a stop switch, and a **Companion** page in the dashboard.

**The tutor** (`relay companion tutor ask "..."`) has no AI model of its own and picks what to do with fixed rules. It answers by itself only where Relay really knows: one built-in Python course, with exercises, and common error messages. For anything else it says that it needs an AI provider *you* declared, shows what would be sent, and sends nothing until you approve; that work then goes through the Work Exchange like any other package. Its texts are **Italian only** for now, and answers from a real AI provider through the tutor have not been tested yet. [Tutor](docs/RELAY_COMPANION_TUTOR.md) · [Companion security](docs/COMPANION_SECURITY.md)

<br clear="right">

<details><summary>Screenshots: the tutor in a terminal, the Companion page</summary>

![relay companion tutor ask, explaining an error without an AI provider](assets/screenshots/cli-tutor.png)
![The Companion page of the dashboard](assets/screenshots/dashboard-companion-light.png)

</details>

## What works today

| Part | Status | How it was checked |
|---|---|---|
| Project memory: save, resume, hand over, decisions, tasks | stable for daily use | automated tests on Windows, macOS and Linux; used by hand on Windows |
| Dashboard | stable | automated tests, including one that renders every page in a real browser |
| Work Exchange: packages, approval, results | new, tested | automated tests; one full run with a real Claude Code session |
| MCP server (`relay mcp`) | Claude Code **verified**; Codex, Gemini CLI, Cursor, Windsurf **not verified** | real Claude Code 2.1.352 session |
| "Send to Relay" browser extension | host side tested | the extension itself has not been run in a real browser yet |
| Desktop companion | experimental | front end builds and passes its tests; the desktop binary was not built for this version |
| Tutor | experimental, Italian only | real CLI runs without a provider; the path to a real AI provider is not tested |
| Voice, screenshots and documents as input | not available | |

Everything found in the last full review, and what is still open: [consolidation report](docs/consolidation/FINAL_CONSOLIDATION_REPORT.md) · [known limitations](docs/KNOWN_LIMITATIONS.md).

## Is my data private?

It stays on your computer. Relay makes no network requests and has no account or telemetry. Notes live in `.relay/`, git-ignored by default. It never runs your project's code and never commits or pushes.

It skips files that usually hold secrets, but it is not a secret scanner: read a handoff before you share it. Your AI agent has its own data policy. [Privacy](docs/PRIVACY.md) · [Security audit](docs/SECURITY_AUDIT.md)

## Videos

<p align="center"><a href="assets/demo/short-demo.mp4"><img alt="Video" src="assets/demo/video-thumbnail.png" width="420"></a></p>

[Short demo](assets/demo/short-demo.mp4) (2:00) · [Complete tutorial](assets/demo/full-walkthrough.mp4) (5:10). Silent, assembled from real output of Relay 0.6.0 run on a demo project, with real dashboard screenshots; they include the Work Exchange and the tutor. The agent's side of a package (over MCP) is described, not filmed. [Scripts and subtitles](assets/demo/narration-en.md), in English and Italian.

## FAQ

**Is Relay an AI model or a chatbot?** No. It is a command-line tool and a local database. Your agent does the thinking.

**Does it replace Claude Code or Codex?** No. It works next to them and gives them notes to start from.

**Does it stop context from ever being lost?** No. It keeps what you or the agent save. What nobody records is still lost.

**Will it save tokens?** We have not measured that, so we do not claim it.

**I cloned a project that already has a `.relay/` folder.** Relay will not read it until you say so, because those notes were written by someone else. If you trust them, run `relay init --trust`.

**What is the difference between `relay share` and `relay handoff`?** `share` writes `.relay/handoff.link`, the file another session, agent or `relay check` reads. `handoff` writes a Markdown copy for a person, and refreshes the same `.link` file. To hand over, either is fine.

**Which systems?** Python 3.11+. Developed and tested by hand on Windows 11; macOS and Linux run in CI. Details: [supported platforms](docs/SUPPORTED_PLATFORMS.md).

## Going further

| You want to | Command | Read |
|---|---|---|
| Know why a line is there | `relay why file:line` | [CLI](docs/CLI_REFERENCE.md) |
| Check a file before changing it | `relay preflight <file>` | [Features](docs/FEATURES.md) |
| Run several agents on one project | `relay sessions` | [Coordination](docs/RELAY_COORDINATION_PROTOCOL.md) |
| See who uses code shared between projects (experimental) | `relay mesh impact` | [Mesh](docs/MESH.md) |
| Keep the memory updated by itself (experimental) | `relay autopilot run` | [Autopilot](docs/AUTOPILOT.md) |
| Hand work between AI tools | `relay work` | [Work Exchange](docs/architecture/WORK_EXCHANGE.md) |
| Ask the tutor (experimental, Italian) | `relay companion tutor ask "..."` | [Tutor](docs/RELAY_COMPANION_TUTOR.md) |
| Fix something that is not working | `relay doctor` | [Troubleshooting](docs/TROUBLESHOOTING.md) |

`relay --help` lists every command, in groups.

## Project status

Relay is in **public alpha**. It is tested by hand on Windows, and in CI on Windows, macOS and Linux. The Work Exchange and the Companion are newer than the last release, 0.6.0: see "Unreleased" in the changelog. What is verified and what is not: [supported platforms](docs/SUPPORTED_PLATFORMS.md), [known limitations](docs/KNOWN_LIMITATIONS.md), [release audit](docs/PUBLIC_RELEASE_AUDIT.md), [changelog](CHANGELOG.md).

## How can I contribute?

Try it on a project you already have and [open an issue](https://github.com/danielemartelli954-blip/relay/issues) with what confused you or broke: that is the most useful thing right now. For code, see [CONTRIBUTING.md](CONTRIBUTING.md). For security problems, see [SECURITY.md](SECURITY.md).

[MIT](LICENSE)
