# Architecture audit

## The real architecture

```
            person ──────────────┬──────────────────────┬────────────────────┐
                                 │                      │                    │
   relay CLI (cli.py)     dashboard (127.0.0.1)   Companion app (Tauri)   browser extension
        │                        │                 └─ relay companion …        │ native messaging
        │                        │                        │                    ▼
        ├── engine / services ───┤             companion_tutor ──┐       work/bridge.py
        │   (.relay/state.db,    │             companion_actions │             │
        │    one per project)    │             (ceiling, audit,  │             │
        ├── coord (sessions,     │              stop flag)       │             │
        │   claims, events)      │                               ▼             ▼
        └── relay work ──────────┴────────────► Work Exchange store (RELAY_HOME/work) ◄── relay mcp ◄── Claude Code,
                                                 packages, results, events.jsonl                      Codex, Gemini CLI…
```

- **Project memory** belongs to one project: `.relay/state.db`, with a trust gate (`foreign()`) for memory copied from another computer.
- **The Work Exchange** belongs to the computer: `RELAY_HOME/work`, because a package captured from a chat may not have a project yet.
- **Companion state** belongs to the person: `RELAY_COMPANION_HOME` (APPDATA by default). That covers permissions, the audit chain, learning memory and declared providers.

## Overlaps and what was done

| Overlap | Finding | Action |
|---|---|---|
| Two Work Package systems | `companion_exchange.py` kept its own packages and results under `<project>/.relay/exchange/` (8-hex ids, its own JSON). Its docstring said "Relay has no Work Exchange yet". Tutor packages never appeared in `relay work`, the dashboard or MCP. | **Fixed.** The tutor writes ordinary Work Packages to the one store. Sending records the person's approval, the store snapshots and compares files, and a person accepts the result. `companion_exchange` keeps only what is its own: declared providers, the stop-aware run and the plain-language reading of a result. |
| Two provider registries | `work/providers.py` detects known tools and reports how each is connected. `companion_exchange.providers()` holds programs *the person declared*, with an exact command line, that Relay may run. | **Kept, documented.** They answer different questions ("how is Codex connected?" and "which program may the tutor run?"). Merging them would give `relay work` the ability to run programs, which it deliberately does not have. Listed as a known issue to revisit. |
| Two routers | `relay work suggest` and `companion_exchange.choose`. Both are deterministic, and they work over the two different registries above. | Kept, for the same reason. |
| Four context builders | `context.py` (session brief), `work/context.py` (notes for one package), `instant_access.gather` (what is on screen, with labels), `companion_context` (initiative rules). | **Kept.** Each has a different input and audience, and they share the same engine reads. Merging them would only be cosmetic. |
| Three event logs | coordination events in `state.db`, `work/events.jsonl`, the companion audit chain | Kept. They cover different domains: agents in a project, packages, and the companion's own actions with a hash chain. The companion app reads the first two. |

## Interfaces

- Records crossing a boundary are pydantic models with a schema name and a semver (`relay.work-package`, `relay.result-package`). JSON Schemas are in `docs/protocol/`. A newer minor version is read; a newer major is refused with a message.
- Errors: `ValueError` with a sentence for the person, mapped to exit 1 by the CLI wrapper, and to `isError` by MCP. No silent `except` was found in the Work Exchange.
- One known silent catch remains: `companion.py` hides an import error in `companion_cli` so that `relay` keeps working. A broken companion then shows as missing subcommands, not an error. It is listed in the known issues.

## Dependencies

Runtime: typer, rich, pydantic, psutil. All four were already declared, and no dependency was added. Companion front end: three, @tauri-apps/api (pinned by `package-lock.json`). No circular imports showed up: mypy and the import-time profile both run clean.
