# Dashboard

A local web view over the same `.relay/` state the command line uses. No account, no cloud, no extra dependencies, nothing loaded from the internet.

```
relay dashboard                     # opens the browser
relay dashboard --no-browser        # only prints the address
relay dashboard --readonly          # shows, changes nothing
relay dashboard --port 0            # any free port (default 8787)
relay dashboard --project <folder>  # also show an initialized project
```

Stop it with Ctrl+C. It lists the projects initialized on this computer (`relay init`).

The sidebar shows the everyday pages first (Where things stand, Tasks, Hand over, Memory), then All projects (Projects, Needs attention), More (Activity, Decisions, Lessons and saves, What the agent reads, Live sessions, Replay, Knowledge graph, Mesh, Insights; folded until opened) and Help (Guide, System). The first page opens with the next step, the last save and a short "How Relay works" you can hide.

## Pages
| Page | What it does |
|---|---|
| Needs attention | Facts whose source changed or is gone, decisions whose code changed, blocked tasks, tasks closed without a check, projects the hooks do not trust; each says why. Also unverified (inferred) facts, conflicts (a task waiting for a dropped task, a decision replaced by a missing id, two current decisions with the same title), failed autopilot updates, received handoffs not yet imported, and documentation drift after "Scan docs for drift". Confirm, Review, Resolve, Open project, Dismiss (hidden only while the same reason holds, never deleted; "Show dismissed" restores) |
| Knowledge graph | Facts, current decisions, open tasks and attempts linked to the files they point at; click or press Enter on a node to see its links (also listed as text) |
| Replay | Step through Relay's recorded events oldest first, or play them, with running counts. It replays the record, not the code |
| Where things stand | What needs your attention first (stale facts, changed decision code, blocked or untested tasks, received handoffs), then open tasks, facts to check and file updates; the events chart (24h, 7d, 30d), projects and recent activity. Project count and autopilot appear only when they say something |
| Projects | Filter, sort, pin, grid or list. Each project has tabs: overview (verify and drift, update), architecture (folders, symbols, impact), activity, memory, tasks, decisions, handoffs, configuration (view only) |
| Memory | Facts, decisions and tasks with provenance; confirm, edit (the source stays, the old wording goes to Activity) or retire facts; add facts, decisions, tasks; close, block, drop tasks |
| Tasks | Every project's tasks: open, blocked, done without a check, closed; close, block, drop, add |
| Decisions | Every project's decisions, current or replaced, with reasons, rejected options and code; add |
| Lessons | Attempts (what was tried, outcome, lesson), checkpoints, and a Preflight form: decisions, past failures, open tasks, stale evidence, importers and tests for a file (same as `relay preflight`) |
| Insights | Per-project counts from memory: facts checked and with a source, tasks done with a check, median open-task age, decisions replaced, attempts by outcome, checkpoints, handoffs. No scores or estimates |
| Mesh | For a folder with `relay mesh init`: which project uses which symbols of another, as a graph and a table, from the saved baseline |
| System | `relay doctor` checks, integrations (Claude Code, Codex skill, AGENTS.md block, Git hooks), autopilot state, settings and log, storage and backups. View only |
| Work between tools | Work packages from every tool, by state (incoming, ready, in progress, blocked, review needed, completed, failed), with their results and the files Relay saw change. Approve an incoming package, accept or send back a result: only a person, and not in `--readonly` mode. Copy command gives the matching `relay work` line |
| Companion | The optional desktop mascot (experimental): whether it runs, where its settings live (home folder shown as `~`), and a viewer for its 3D model. Settings are changed in the app or with `relay companion` |
| Activity | Filter by text, project, category and dates. This is Relay's event history, not Git's |
| Guide | Every part of the Relay skill in order: installing, connecting the agent, init, resume, save, handoff, picking up, preflight, code questions, several sessions, recovery, proof and the rules. Each step says what to say to the agent, the commands it runs (with Copy buttons), what you will see and where to look in the dashboard. Progress for the current project comes from its stored state; the page runs no command and works with no project |
| Sessions | Sessions on the current project from `.relay/coord.db`: provider, task, branch, worktree, declared scope, claims, status with its source (stale or unknown when silent), conflicts with evidence and suggestion, and the coordination log. Release a claim (logged as an override), mark a conflict handled, mark a session ended (recorded as done by a person) |
| Hand over | Create, inspect, download; check a pasted or chosen `handoff.link` against the project; keep it in `.relay/received/`; import its open tasks and decisions after a preview (facts are never imported: they were checked against the sender's copy); history |
| What the agent reads | The exact `relay brief` text, what was left out and why, pin/exclude (these change `relay brief`), token budget (estimate; it shapes this preview and `relay context --budget` only, not `relay brief` or the hooks), differences from the last brief given |

Ctrl+K searches facts, decisions, tasks, events and symbols. Theme: system, light or dark.

A link can choose the project: `#/lessons?project=<id>`; `?theme=dark` forces a theme.

![Where things stand](../assets/screenshots/dashboard-overview-dark.png)
![Needs attention](../assets/screenshots/dashboard-inbox-dark.png)
![Lessons and preflight](../assets/screenshots/dashboard-lessons-light.png)
![Insights](../assets/screenshots/dashboard-insights-dark.png)
![Mesh](../assets/screenshots/dashboard-mesh-dark.png)
![Knowledge graph](../assets/screenshots/dashboard-knowledge-dark.png)
![Replay](../assets/screenshots/dashboard-replay-light.png)
![Hand over](../assets/screenshots/dashboard-handoffs-dark.png)
![System](../assets/screenshots/dashboard-system-light.png)
![Memory](../assets/screenshots/dashboard-memory-dark.png)
![What the agent reads](../assets/screenshots/dashboard-context-light.png)
![Work between tools](../assets/screenshots/dashboard-work-dark.png)
![Companion](../assets/screenshots/dashboard-companion-light.png)

The screenshots come from a demo project made for the purpose and filled with real `relay` commands, including three work packages and one result submitted over Relay's MCP tools; `tools/make_screens.py` rebuilds them, in a temporary folder, and refuses to save a page that shows a local path or user name.

## Security
- Listens on `127.0.0.1` only. There is no option to expose it.
- Each run makes a random token; the printed address exchanges it for an `HttpOnly`, `SameSite=Strict` cookie. Anyone who gets the address while it runs can use the dashboard.
- Requests with another `Host` are refused (DNS rebinding). Writes also need a matching `Origin` and a custom header. No CORS headers.
- The browser never sends file paths to choose a project, only an id from the trusted list. Static files come from a fixed list.
- Project text is rendered as text, never as HTML; Content Security Policy allows only the dashboard's own files.
- Only a fixed set of actions exists. No shell, no project code execution. Received handoffs are compared, never imported.
- Secret masking is a short pattern list, not a scanner: do not treat the pages as safe to share.

## Not built yet
Starting or stopping autopilot and Git hooks from the browser (on purpose: the dashboard starts no background process and writes no hooks; use `relay autopilot run` and `relay autopilot install-hooks`), custom chart intervals beyond 24h/7d/30d, editing tasks or decisions in place (close, block, drop and replace instead), benchmarks.

## Tests
`tests/test_dashboard.py` and `tests/test_relay3.py` cover the server and API: loopback, token and cookie, Host, Origin and header checks, CSP, read-only, ids instead of paths, path traversal in preflight, secret masking, dismiss keeping data, and that every change made here is seen by the CLI. Static checks: no `innerHTML` or `eval` in the frontend, every form control labelled, reduced motion and visible focus in the CSS. `tests/test_browser.py` opens all 15 pages in headless Chrome, Chromium or Edge against real API data (skipped when none is installed). There has been no full accessibility audit with assistive technology.
