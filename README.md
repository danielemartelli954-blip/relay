<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/relay-logo-dark.svg">
    <img alt="Relay" src="assets/branding/relay-logo-light.svg" width="236">
  </picture>
</p>

<h3 align="center">Never lose context. Never start from zero.</h3>

<p align="center"><b>English</b> · <a href="README.it.md">Italiano</a> · <a href="README.fr.md">Français</a> · <a href="README.es.md">Español</a></p>

<p align="center">Relay keeps what you learned about a project on your machine: what changed, what was decided and what is left to do.<br>
Your next AI coding session reads a short brief instead of rediscovering everything.</p>

<p align="center">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-22D3EE">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3B82F6">
  <img alt="Local, no AI API" src="https://img.shields.io/badge/local-no%20AI%20API-64748B">
  <img alt="Status: pre-release" src="https://img.shields.io/badge/status-pre--release-F2B45A">
</p>

<p align="center"><a href="#installation"><b>Get started</b></a> · <a href="assets/demo/short-demo.mp4"><b>Watch the demo</b></a> · <a href="docs/CLI_REFERENCE.md"><b>CLI reference</b></a></p>

```
py install.py --add-to-path        # Windows   (python3 install.py --add-to-path on macOS and Linux)
relay init                         # in your project, from a new terminal
```

<p align="center"><img alt="Relay recording a project, listing changes and writing a brief for the next session" src="assets/demo/relay-demo.gif" width="800"><br>
<sub>Initialize once. Track changes. Continue later. Real command output, rendered from a small demo project.</sub></p>

<p align="center"><a href="assets/demo/short-demo.mp4"><img alt="Play the one-minute demo" src="assets/demo/video-thumbnail.png" width="420"></a><br>
<sub><a href="assets/demo/short-demo.mp4">One-minute demo</a> · <a href="assets/demo/full-walkthrough.mp4">Full walkthrough: every command</a> (animated, music, no voice)</sub></p>

## The problem

You start a new session and explain the project again. Files get read again. Why something was done is gone,
and so is the point where work stopped. Handing over to a colleague or to another agent means writing it all by hand.

| Without Relay | With Relay |
|---|---|
| Explain the project again | `relay resume` shows where work stopped |
| Lose where you were | `relay save "..."` records what changed and where things stand |
| Guess what changed | `relay update` lists what changed |
| Decisions live in old chats | `relay why file:line` shows the recorded reason |
| Write handoffs by hand | `relay share` writes one, and `relay check` tests it |

Relay does not remove the need to read code. It cuts down on reading the same things again.

## How it works

<p align="center"><img alt="Your project is read by the Relay engine on your machine, which stores state in .relay; your coding agent calls the CLI" src="assets/diagrams/architecture.svg" width="620"></p>

The engine runs locally and compares content hashes. It has no AI of its own: your agent does the reasoning and records what it learns.
When a file behind a note changes, the note is marked **CHECK AGAIN** until someone confirms it.

## Features

**Project memory** — `init` `update` `fact` `confirm` `decision` `task` `block` `done` `drop`
Notes keep their source file. Tasks closed without `--tested` are recorded as unverified. A decision can replace an older one.

**Session continuity** — `resume` `save` `brief` `share` `handoff` `export` `check`
One small file, `.relay/handoff.link` ([open format](docs/FORMAT.md)), that the receiver verifies against their own code.

**Code questions** — `why` `impact` `drift` `verify` `search`
`why` never invents a reason. `impact` follows static imports in Python, JavaScript, TypeScript, Go, Rust and Java.

**Several projects** — `mesh init` `mesh impact` `mesh migrate`
See who uses what you changed (Python and JavaScript/TypeScript). Migrations are previewed, applied only with `--write`. [More](docs/MESH.md)

**Autopilot** — `autopilot run` `autopilot install-hooks`
Keeps the state current. No AI, no network, no tests run. [More](docs/AUTOPILOT.md)

**Insight and care** — `digest` `history` `status` `stats` `benchmark` `doctor` `backup` `restore`

**Several sessions at once** — `sessions` `session` `claim` `release` `conflicts` `recover` `proof` `event`
Multiple AI agents. One shared project state. Each session declares its task and scope; Relay shows who is working on what,
warns about overlapping files, imports and shared resources with the evidence, and never locks files by default.
Status comes only from reported events: a silent session is "stale", not "finished". [Protocol](docs/RELAY_COORDINATION_PROTOCOL.md) · [What each agent supports](docs/AGENT_CAPABILITIES.md)

<details><summary>More screenshots</summary>

![First audit](assets/screenshots/initial-audit.png)
![Handoff, check and resume](assets/screenshots/handoff.png)
![Cross-project impact](assets/screenshots/mesh-impact.png)
![Digest](assets/screenshots/project-digest.png)

</details>

## Installation

Relay is **not on PyPI yet**. You need Python 3.11 or newer; git is optional.

| | Windows (PowerShell) | macOS and Linux |
|---|---|---|
| Get the installer | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` |
| Install | `py install.py --add-to-path` | `python3 install.py --add-to-path` |
| Check, in a new terminal | `relay doctor` | `relay doctor` |

In a copy of this repository, skip the first line. The installer uses pipx or uv if you have them, never needs administrator rights,
and explains what to do when something fails. Every known installation problem and its fix, pipx and uv commands, updating and uninstalling:
[docs/INSTALLATION.md](docs/INSTALLATION.md).

## Quick start

```
relay init                 # record the project
relay task "Handle unknown items" --priority high
relay save "Cart done"     # after some work: what changed, and where things stand
relay resume               # next session: where were we
relay share --summary "Where the project stands"
```

Five-minute guide: [docs/QUICKSTART.md](docs/QUICKSTART.md).

## Dashboard

`relay dashboard` opens a local web view of the same memory. It listens on `127.0.0.1` only, with a token per run, and loads nothing from the internet. See [docs/DASHBOARD.md](docs/DASHBOARD.md).

- **Relay Inbox:** what needs a person, each with the reason: changed or unverified facts, decisions whose code changed, conflicts, blocked or unchecked tasks, failed automatic updates, received handoffs, documentation drift on demand.
- **Memory, Tasks, Decisions:** with their sources and evidence; confirm, edit or retire facts; close, block or drop tasks.
- **Knowledge graph and Mesh:** memory linked to files, and which project uses which.
- **Lessons and preflight:** what was tried before, checkpoints, and what to know before changing a file.
- **Sessions:** live and ended sessions with their task, scope, claims and true status, conflicts with evidence, and the coordination log; release a claim, mark a conflict handled or a session ended.
- **Guide:** every part of the Relay skill step by step, what to say to your agent and what it runs, with this project's progress read from its stored state.
- **Context Inspector, Handoffs, Replay, Insights, System:** the exact next brief, handoffs to create, check, keep and import, the recorded history step by step, honest counts, and `relay doctor` with integrations.

Before a change and between sessions:

```
relay                         # where the project stands; in a terminal, a menu of next steps
relay preflight shop/cart.py  # decisions, past failures, importers and tests for a file
relay attempt "Prices as floats" --lesson "totals drifted by a cent" --file shop/cart.py
relay save "Totals settled, receipts next"
```

Three things cover most days: **resume** (`relay resume`), **save** (`relay save "..."`) and **hand over** (`relay share --summary "..."`). Commands work from any folder inside a project you set up on this computer. `relay --help` lists the rest in groups.

With more than one session on the project:

```
relay session start --provider codex --task "Show expiry in /me" --scope api/users.py
relay preflight --session <id> --task "Show expiry in /me" --scope api/users.py  # overlaps with other sessions
relay claim api/users.py --session <id> --reason "uses refresh()"
relay sessions                # who is working on what, and where they overlap
relay recover                 # after a crash or a compaction: what is known, what changed, what is uncertain
relay demo coordination       # two simulated sessions on a synthetic project
```

<p align="center"><img alt="Relay dashboard overview with activity chart and inbox" src="assets/screenshots/dashboard-overview-dark.png" width="800"></p>

## Agents

| | Claude Code | Codex | Any terminal |
|---|---|---|---|
| CLI commands | Tested | Not tested | Tested on Windows |
| Skill | Tested in real headless sessions: resume, save, hand over | Not tested | n/a |
| Automatic start and end of session | Tested | Not available | n/a |
| Session coordination (status, checkpoint before compaction, claims) | Run in real headless sessions (Claude Code 2.1.334); the waiting-for-approval hook is not verified | Through the skill and CLI only; not tested | Tested |

"Not tested" means exactly that: the Codex skill installs where OpenAI's documentation says, but has never run inside Codex.
Details: [Claude Code](docs/CLAUDE_CODE.md) · [Codex](docs/CODEX.md) · [every feature's status](docs/PUBLIC_FEATURE_AUDIT.md)

## Privacy

Relay makes no network requests and has no account. State stays in `.relay/`, which is git-ignored by default.
It never runs your project's code and never commits or pushes. It skips files that usually hold secrets and masks some token patterns;
it is not a secret scanner, so read a handoff before sharing it. Your coding agent has its own data policy. [Details](docs/PRIVACY.md)

## Benchmark

`relay benchmark` compares rough text sizes and says so. On a tiny project the handoff is bigger than the code.
One real-session trial, one run per side, used fewer input tokens with a handoff; that is too little to promise savings.
Numbers, caveats and how to repeat it: [docs/BENCHMARK.md](docs/BENCHMARK.md).

## Roadmap

- **Done:** memory, handoffs, checks, mesh, autopilot, Claude Code plugin, dashboard, session coordination.
- **Next:** a live Codex test, use on macOS and Linux by hand, a PyPI release with Trusted Publishing, a benchmark with several tasks and runs. [Details](docs/RELAY_3_ROADMAP.md)
- **Maybe:** more languages in mesh, comparing two handoffs.

## Documentation

[Quick start](docs/QUICKSTART.md) · [Installation](docs/INSTALLATION.md) · [Features](docs/FEATURES.md) · [CLI](docs/CLI_REFERENCE.md) ·
[Troubleshooting](docs/TROUBLESHOOTING.md) · [Upgrading](docs/UPGRADING.md) · [Supported platforms](docs/SUPPORTED_PLATFORMS.md) ·
[Known limitations](docs/KNOWN_LIMITATIONS.md) · [Release audit](docs/PUBLIC_RELEASE_AUDIT.md) · [Real agent tests](docs/REAL_AGENT_TEST_RESULTS.md) · [Workflow validation](docs/USER_WORKFLOW_VALIDATION.md) · [Security audit](docs/SECURITY_AUDIT.md) · [Changelog](CHANGELOG.md)

Translations: [Italiano](README.it.md) · [Français](README.fr.md) · [Español](README.es.md), and the user guides in [docs/it](docs/it/), [docs/fr](docs/fr/), [docs/es](docs/es/). English is the reference.

## Contributing

Bug reports from real projects are the most useful thing right now. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)

---

**Try it on a project you already have.** If it saves you an explanation, a star helps others find it; if it gets in the way, an issue helps more.
