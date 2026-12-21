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

<p align="center"><img alt="relay init, save, resume, share" src="assets/demo/relay-demo.gif" width="800"><br><sub>Real command output, from a small demo project.</sub></p>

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

Then type `/relay`, or just say "let's pick up". `/relay save` and `/relay handoff` do the other two. The agent gets a short brief at the start of each session by itself (the last save, the next step, open tasks, notes to check again); saving happens when you or the agent run save. Tested in real Claude Code 2.1.334 sessions on Windows. [Details](docs/CLAUDE_CODE.md)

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

No AI decides anything, nothing leaves your computer, no provider login is stored. The dashboard has a **Work between tools** page. [First work package](docs/guides/FIRST_WORK_PACKAGE.md) · [How it works](docs/architecture/WORK_EXCHANGE.md) · [What is verified](docs/testing/COMPATIBILITY_MATRIX.md)

## What does the dashboard look like?

`relay dashboard` opens the same memory in your browser, on `127.0.0.1` only: next step, tasks, decisions, handoffs, and what needs your attention. [Details](docs/DASHBOARD.md)

<p align="center"><img alt="Relay dashboard" src="assets/screenshots/dashboard-overview-dark.png" width="800"></p>

<details><summary>More screenshots: tasks, handoffs, terminal</summary>

![Tasks](assets/screenshots/dashboard-tasks-dark.png)
![Handoffs](assets/screenshots/dashboard-handoffs-dark.png)
![relay resume](assets/screenshots/cli-resume.png)
![relay save](assets/screenshots/cli-save.png)
![relay check](assets/screenshots/cli-handoff.png)

</details>

## The 3D desktop companion

<img alt="Relay companion" src="assets/screenshots/mascot.png" width="150" align="right">

A small robot that sits on your desktop and reacts to what happens in your project: a session starting, a save, a handoff, a failed check.

It is **experimental and not released yet**: it is built from source, has been run on Windows 11 only, and is not part of this repository or this install. Relay does not need it.

<br clear="right">

## Is my data private?

It stays on your computer. Relay makes no network requests and has no account or telemetry. Notes live in `.relay/`, git-ignored by default. It never runs your project's code and never commits or pushes.

It skips files that usually hold secrets, but it is not a secret scanner: read a handoff before you share it. Your AI agent has its own data policy. [Privacy](docs/PRIVACY.md) · [Security audit](docs/SECURITY_AUDIT.md)

## Videos

<p align="center"><a href="assets/demo/short-demo.mp4"><img alt="Video" src="assets/demo/video-thumbnail.png" width="420"></a></p>

[Relay in 60 seconds](assets/demo/short-demo.mp4) (1:09) · [Complete tutorial](assets/demo/full-walkthrough.mp4) (6:39). Silent, assembled from real output of Relay 0.5.0: a few lines of `resume` and `save` read differently now. [Scripts and subtitles](assets/demo/narration-en.md), in English and Italian.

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
| Fix something that is not working | `relay doctor` | [Troubleshooting](docs/TROUBLESHOOTING.md) |

`relay --help` lists every command, in groups.

## Project status

Relay is in **public alpha**. It is tested by hand on Windows, and in CI on Windows, macOS and Linux. What is verified and what is not: [supported platforms](docs/SUPPORTED_PLATFORMS.md), [known limitations](docs/KNOWN_LIMITATIONS.md), [release audit](docs/PUBLIC_RELEASE_AUDIT.md), [changelog](CHANGELOG.md).

## How can I contribute?

Try it on a project you already have and [open an issue](https://github.com/danielemartelli954-blip/relay/issues) with what confused you or broke: that is the most useful thing right now. For code, see [CONTRIBUTING.md](CONTRIBUTING.md). For security problems, see [SECURITY.md](SECURITY.md).

[MIT](LICENSE)
