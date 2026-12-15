# Release readiness: Relay 3.0 (dashboard and continuity)

Status on 2026-12-15, version 0.3.0. Not on PyPI.

## Ready
- `relay dashboard`: 18 pages (Overview, Inbox, Projects and project detail, Activity, Replay, Memory, Tasks, Decisions, Lessons, Knowledge graph, Insights with an on-demand benchmark, Mesh, Handoffs, Context Inspector, System), light and dark themes, works down to 375 px wide.
- CLI: `relay` home screen and terminal menu, `preflight`, `attempt`, `lessons`, `checkpoint`, `context`, `dashboard`. Existing commands keep their output.
- Claude Code and Codex skills describe Resume, Save and Handoff in plain language, with lessons, checkpoints and preflight.
- The wheel builds (`pip wheel .`), contains the dashboard files, installs into a clean virtual environment and serves them.
- Tests: see the test count in CHANGELOG and `pytest`; includes security, API end-to-end and a headless-browser pass over every page.

## Not verified
- Codex: never tested inside a real Codex session.
- Platforms: run on Windows only in this work (CI configuration exists for macOS and Linux but was not run here).
- Accessibility: keyboard and labels checked by tests and by hand; no screen-reader audit.
- Symlink escape test skips on Windows without the right to create symlinks.

## Known limitations
- Secret masking is a short pattern list, not a scanner.
- The System page runs `git rev-parse` to report Git hooks; Git reads the repository's config.
- Mesh data comes from `.relay-mesh/mesh.json` in a project's parent folder, outside the trusted project; it is validated and shown as text.
- Preflight matching by name is broad for very short file names.
- Autopilot and Git hooks are started from the terminal, never from the browser.

## Launch
```
pip install .
relay init          # in a project
relay               # where it stands
relay dashboard     # opens http://127.0.0.1:8787 with a one-time token
```
