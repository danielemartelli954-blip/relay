# System inventory

2026-12-19. Tree: branch `consolidation` (worktree), built from `main` 6a8fe8e (Relay 0.6.0), plus draft PR #3
(`companion`, merged with no conflicts) and the Work Exchange, which existed only as uncommitted changes in a separate
worktree (`work-exchange`, 17 files changed and 9 new paths, last edited 2026-12-18). Three files had real conflicts:
`.gitignore`, the command registration in `cli.py` and the dashboard `VIEWS` table. All three were resolved by keeping both sides.

Status words are the ones the consolidation spec defines. **How verified** says what was actually run.

| Feature | Main files | Status | How verified (this consolidation) |
|---|---|---|---|
| Project memory (facts, decisions, tasks, attempts, lessons, checkpoints) | `engine.py`, `models.py`, `services.py`, `cli.py` | IMPLEMENTED | Full suite, clean wheel install, `relay init` / `resume` in a fresh project |
| Save / resume / share / check / handoff | `cli.py`, `services.py`, `protocol.py` | IMPLEMENTED | Suite; Phase 4 live tests (0.5.0); not repeated by hand here |
| Coordination (sessions, claims, conflicts, recover) | `coord.py`, `cli_coord.py` | IMPLEMENTED | Suite |
| Dashboard | `dashboard/` | IMPLEMENTED | All 19 pages of the browser test rendered in headless Chrome, including the two new ones (Work between tools, Companion) |
| Work Exchange store, schema, lifecycle | `work/store.py`, `work/schema.py` | IMPLEMENTED | Suite + manual runs with the installed wheel |
| Universal Work Inbox | `relay work list`, dashboard "Work between tools" | IMPLEMENTED | CLI and browser render |
| Result Package (claims vs observed) | `work/store.py` (`submit_result`, `_observe`) | IMPLEMENTED | Real Claude Code run: claimed `greet.py`, observed `greet.py (new)` |
| MCP server `relay mcp` | `work/mcp.py` | IMPLEMENTED | Raw stdio session (initialize, tools/list, tools/call); real Claude Code 2.1.352 session |
| Provider adapters (detection, status) | `work/providers.py` | IMPLEMENTED | Suite (not run by hand here) |
| Context resolver for packages | `work/context.py` | IMPLEMENTED | Suite |
| Browser bridge (native messaging host) | `work/bridge.py` | IMPLEMENTED | Framed native messages to `serve()`: pairing, capture, dedupe, unknown project, unknown request |
| Browser extension "Send to Relay" | `extension/` | UNKNOWN | Not loaded in a real browser; host registration (HKCU) not run |
| A2A | — | UNSUPPORTED (not implemented, on purpose) | `docs/integrations/A2A.md` says so; no code claims it |
| Companion CLI, permissions, audit chain, stop flag | `companion*.py` | IMPLEMENTED | Suite (`tests/companion`) |
| Companion desktop app (Tauri, 3D mascot) | `companion-desktop/` | PARTIALLY IMPLEMENTED / desktop runtime UNKNOWN | TypeScript typecheck + vite build + 12 logic tests pass; the Rust/Tauri binary was **not** built (no Rust toolchain here) |
| Tutor (rule-based) | `companion_tutor.py`, `companion_learning.py` | PARTIALLY IMPLEMENTED | Real CLI turns: local lesson, error explanation, honest "no provider" answers; see [TUTOR_AUDIT.md](TUTOR_AUDIT.md) |
| Learning memory | `companion_learning.py` | IMPLEMENTED | show / forget run for real; suite covers correct / off / block |
| Instant Access (context labels, envelope) | `instant_access.py` | IMPLEMENTED | Suite |
| Voice | `companion_voice.py` | PLACEHOLDER | Null provider only; the microphone is never opened |
| Multimodal (screenshots, documents) | — | not implemented | No image or document parsing exists; nothing claims it |
| Mesh, autopilot, insights, knowledge graph, replay | `mesh.py`, `autopilot.py`, `reports.py` | IMPLEMENTED | Suite only; not re-verified by hand |

Duplications found and what happened to each: [ARCHITECTURE_AUDIT.md](ARCHITECTURE_AUDIT.md).
