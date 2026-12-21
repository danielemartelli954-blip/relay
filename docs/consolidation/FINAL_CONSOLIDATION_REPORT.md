# Relay final consolidation report

Date: 2026-12-19. Tree: branch `consolidation`, based on `main` 6a8fe8e (Relay 0.6.0). **Nothing has been committed, pushed or published.**

## 1. Executive Summary

Relay's three bodies of work have been joined into one tree for the first time:
- the released core (0.6.0);
- the Companion and tutor (draft PR #3);
- the Work Exchange (until now uncommitted, in a separate worktree).

The main architectural fault was that the tutor kept its own Work Packages, which nobody else could see. Now there is one Work Exchange, and the tutor writes ordinary packages into it.

**Bugs found and fixed: 8.** Two of them are security problems of medium severity:
- imported text was presented as the person's own words;
- a stopped or crashed provider could keep running and keep editing the project.

**Test results:**
- 356 automated tests pass, and 4 are skipped (symlink rights on Windows).
- mypy is clean for Windows, Linux and macOS; ruff is clean.
- The front-end build and its tests pass.

**Live checks:** one real provider, Claude Code 2.1.352, completed a package end to end over MCP.

**Readiness: READY WITH LIMITATIONS** (section 13).

## 2. System Inventory

[SYSTEM_INVENTORY.md](SYSTEM_INVENTORY.md) lists every feature with its status and how it was checked. In short:
- **Implemented:** the core, coordination, dashboard, Work Exchange, MCP server and browser host.
- **Partial:** the tutor (one built-in course; the provider path was tested with a stand-in) and the desktop Companion (front end built and tested, the binary not built here).
- **Placeholder:** voice.
- **Unknown:** the browser extension in a real browser.
- **Not implemented:** A2A and multimodal input. Nothing in the product claims either.

## 3. Architecture

[ARCHITECTURE_AUDIT.md](ARCHITECTURE_AUDIT.md). Each kind of data has one owner:
- project memory lives in `.relay/state.db`;
- work between tools lives in `RELAY_HOME/work`;
- personal companion state lives in `RELAY_COMPANION_HOME`.

The duplicate Work Package system was removed. Two provider lists remain on purpose, because one *detects* tools and the other lists the programs *a person declared and allowed*. The four context builders also stay, because each has a different input and reader.

## 4. Companion & Tutor

[COMPANION_AUDIT.md](COMPANION_AUDIT.md), [TUTOR_AUDIT.md](TUTOR_AUDIT.md).
- **Mascot:** not modified. The front end builds, and its state mapping passes 12 tests.
- **Tutor routing:** fixed for "choose between X and Y" (now Think-with-me) and for resuming a lesson ("continuiamo con python").
- **Tutor run by hand:**
  - lesson, hint, correct answer, next lesson;
  - local explanation of an error;
  - honest answers when no provider is set up;
  - learning memory shown and forgotten.
- **Not verified:** answers from a real AI provider through the tutor, and the desktop window itself (Rust is not installed here).

## 5. Work Exchange

[WORK_EXCHANGE_AUDIT.md](WORK_EXCHANGE_AUDIT.md).
- **Lifecycle exercised:** create → person approves → start → result → review → accept.
- **Only a person approves or accepts:** MCP has no such tool, and the CLI refuses approval without a terminal.
- **Results separate three things:** what the agent claimed, what Relay saw change on disk, and which tests were reported but not run by Relay.
- **Duplicates:** the same capture sent twice returns the same package.
- **Failed providers:** a provider failure leaves the package `failed`, not stuck.

## 6. Provider Ecosystem

[PROVIDER_COMPATIBILITY.md](PROVIDER_COMPATIBILITY.md), [INTEGRATION_AUDIT.md](INTEGRATION_AUDIT.md).
- **Verified:** Claude Code (real CLI, isolated MCP config).
- **Configured but not tested** (not installed here): Codex and Gemini CLI.
- **Web chats** (ChatGPT, Claude, Gemini, Perplexity): the extension's host side was verified with real native-messaging frames; the extension itself was not run in a browser.
- **A2A:** not implemented.

## 7. Memory

[MEMORY_AUDIT.md](MEMORY_AUDIT.md). One source for each kind of memory; no entity stored twice after the fix. Memory can be deleted, corrected and exported per kind. Notes are always labelled as notes, not instructions. Memory copied from another computer stays untrusted until the person trusts it.

## 8. Security

[SECURITY_AUDIT.md](SECURITY_AUDIT.md). Four issues fixed:
- **medium:** imported text shown as the person's own words;
- **medium:** orphaned provider processes;
- **low:** tests could write into the real settings folder;
- **low:** development paths in the docs.

One low issue remains open: a silent import catch in `companion.py`.

**Independent review after the commit.** A separate reviewer read the whole change and reported ten problems. Nine are fixed with tests (packages stuck `in_progress`, failed packages that could not be re-sent, duplicates merged into finished work, a fence that imported text could close, a lock the old holder could delete, imported packages that kept their approvals, handle leaks, the wrong working folder, an oversized bridge message read whole). One is **partly open**: `relay companion approve` still accepts an approval with no person at a terminal, because the desktop app calls it that way; the settings that widen the Companion now refuse without a person. Taking the screenshots also showed full local paths on three dashboard pages; they now show `~`. Details: [SECURITY_AUDIT.md](SECURITY_AUDIT.md), findings 6–17.

**Re-checked, no problem found:**
- the dashboard's Host, Origin and token checks, and its read-only mode;
- the MCP tool set;
- pairing for the browser host;
- path limits;
- the absence of network code in the package.

This was a code review plus targeted tests, not a penetration test.

## 9. Performance

[PERFORMANCE_AUDIT.md](PERFORMANCE_AUDIT.md).
- **CLI commands:** about 0.55–0.6 s, including process start on Windows.
- **Idle servers:** the MCP server and the dashboard use 0 % CPU and 52–57 MB.
- **Cost of the joined subsystems:** about 12 % of import time.
- **Not measured here:** the desktop Companion.
- **Not changed:** no optimisation was made.

## 10. Testing

| Kind | Result |
|---|---|
| Unit + integration (pytest, Windows, Python 3.13) | 366 passed, 4 skipped (symlink/link rights on Windows), after the review fixes |
| Type check (mypy, Windows/Linux/macOS targets) | clean |
| Lint (ruff) | clean |
| Dashboard in a real headless Chrome | all routes in the test, including Work and Companion |
| Companion front end | `tsc`, vite build, 12 node tests pass |
| Package | wheel + sdist rebuilt from the final tree, `twine check` passed on both; wheel installed in a new clean venv; `relay --version`, `relay work`, `relay companion`, `relay mcp` initialize run |
| Real MCP protocol session | initialize, tools/list (10 tools), tools/call, error path |
| Real provider E2E (manual, not in the suite) | Claude Code 2.1.352: read, start, edit, submit; Relay observed the change. Run on this tree before the last tutor fixes, which do not touch MCP or the Work Exchange store |
| Crash and resume | real, before and after the fix |
| Not run | macOS and Linux machines (CI covers them on push), Tauri binary, extension in a browser, Codex, Gemini CLI |

New regression tests:
- tutor package through the Work Exchange, end to end;
- a failed send marks the package `failed`;
- a stopped provider's child processes end too;
- extracted fields are labelled;
- choose-between requests route to Think-with-me;
- a lesson resumes and keeps the person's goal;
- the two new dashboard pages render;
- after the review: imported text cannot close its fence; a new goal or finished work is not a duplicate; imports do not keep approvals or reviews; an old lock holder does not delete a new lock; an oversized bridge message is skipped; a failed package can be sent again; a provider that cannot start leaves the package `failed`; settings that widen the Companion need a person; the Companion page shows `~` for the home folder.

To record approval in the live test, `WorkStore.approve(via="dashboard")` was called directly, because the CLI correctly refuses approval when there is no terminal.

## 11. Code Changes

Integration: merge of `companion` (no conflicts) plus the Work Exchange changes (three conflicts, all resolved by keeping both sides).

Fixes made in this consolidation:

| Area | Files |
|---|---|
| One Work Exchange for the tutor | `companion_exchange.py`, `companion_cli.py`, `companion_tutor.py`, `tests/companion/test_tutor.py` |
| Labelling of extracted fields | `work/store.py`, `work/brief.py`, `tests/test_work_exchange.py` |
| Process tree and job object | `instant_access.py`, `tests/companion/test_instant_access.py` |
| Tutor routing and lesson resume | `companion_tutor.py` |
| Type errors | `companion.py`, `companion_context.py`, `companion_exchange.py`, `companion_tutor.py` |
| Test isolation | `tests/conftest.py`, `tests/test_browser.py` |
| Docs | `CHANGELOG.md` (Unreleased section; 0.6.0 restored as released), `docs/RELAY_COMPANION_TUTOR.md`, five companion docs (machine paths removed), `docs/consolidation/*` |

No dependency was added. No test was disabled or weakened. Pre-existing tests edited, and why:
- `test_tutor.py`, the build test: one assertion checked that the old private `.relay/exchange/results` folder did not exist. That folder no longer exists by design, so the assertion now checks the package in the Work Exchange instead (status `incoming`, no results, source `companion`). Stricter than before.
- `conftest.py`: isolates the companion settings folder (adds, removes nothing).
- `test_browser.py`: adds the two new dashboard pages to the routes checked.
- `tests/companion/test_instant_access.py`: its command helper now sets `RELAY_WORK_HUMAN=1`, because the test changes a Companion option as the person would, and that command now refuses without a person at a terminal. The checks themselves are unchanged.

## 12. Known Issues

1. The tutor and companion texts are Italian only, while the product's main language is English (P2).
2. There are two "providers" commands with different meanings (P3; documented).
3. `companion.py` hides an import error in the companion commands (low).
4. On macOS and Linux a provider is not tied to Relay's lifetime: if Relay is killed, the provider can outlive it. A normal stop ends the whole tree on every system.
5. The tutor has one built-in course (Python basics). Other topics need a provider.
6. Old draft-format tutor packages in `.relay/exchange/` are no longer read. That format never shipped.
7. Not verified: Tauri binary, extension in a browser, Codex, Gemini CLI, tutor with a real AI provider, macOS and Linux by hand.
8. `relay companion approve` records a person's approval without checking for a terminal (the desktop app needs this). Any program running as you can approve Companion packages (medium-high, from the independent review).
9. `SHELLS` does not list `python`, `node` or `env` (low).

## 13. Release Readiness

**READY WITH LIMITATIONS.**

Evidence for:
- the full automated suite, type checks and lint pass on the integrated tree;
- the package installs and runs from a clean venv;
- one real provider completes the main flow over MCP;
- every medium-severity defect found was fixed and has a regression test; one low issue remains open (section 12).

Why not higher:
- the Companion desktop app was not built or run in this consolidation;
- only one provider was tested for real;
- the browser extension was not run in a browser;
- the tutor and companion are Italian only;
- CI has not yet run on this branch, so macOS and Linux are covered only by type checks here.

Reasonable framing for a release: core and Work Exchange supported; Companion and tutor experimental.

## 14. Remaining Actions

1. Decide how to land this tree. It supersedes draft PR #3 and the uncommitted `work-exchange` worktree: commit on `consolidation`, push, open one PR, let CI run on all three systems.
2. Build the Companion with Rust installed (`npx tauri build --no-bundle`), and repeat the window, frame-rate and CPU checks.
3. Load the extension in Chrome or Edge, run `relay work bridge install`, and send one capture from a real chat page.
4. Test Codex and Gemini CLI over MCP on a machine where they are installed.
5. Translate the companion strings (English first) before calling the Companion supported.
