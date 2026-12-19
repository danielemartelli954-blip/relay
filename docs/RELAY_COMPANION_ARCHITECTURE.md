# Relay Companion — architecture of the personal-companion layer

The mascot runtime (Tauri, Three.js, state machine, snapshot bridge) is unchanged and documented in [COMPANION_ARCHITECTURE.md](COMPANION_ARCHITECTURE.md); its security model is in [COMPANION_SECURITY.md](COMPANION_SECURITY.md). This file covers only what was added on top. Nothing was rebuilt.

## Flow

```
Mascot panel / typed request
        |
  Companion Core            companion_cli.py   (relay companion ask|approve|halt|suggest|...)
        |
  Context Engine            companion_context.py   snapshot + clock + your intents (+ window title, opt-in)
        |                                          rules: route() for requests, decide() for initiative
  Action Planner            route(): a typed request -> a list of (adapter, params). No guessing, no AI.
        |
  Permission Manager        companion_core.py   ceiling 0-4, excluded categories, approval, taint
        |
  Tool Adapters             companion_actions.py   fixed list + declarative extensions
        |
  Applications              files of the project, Explorer, clipboard, git, relay CLI
```

Intent Runtime: **does not exist in Relay** (see [Discovery](RELAY_COMPANION_DISCOVERY.md)). The decision taken by default was the smaller one: a per-project list of short sentences the person wrote (`relay companion intent`), kept in the companion settings folder, not in `.relay/state.db`.

## Rules that shape the design

| Rule | How it is met |
|---|---|
| Reuse Relay memory, no duplicate | Relay data is read only through `relay companion snapshot` and the `relay` CLI. The companion adds no table and no field to `.relay/`. |
| Deterministic first | Requests are matched by rules (`route`). Initiative is a pure function (`decide`). A request no rule understands is refused, not guessed. |
| Zero AI when idle | There is no AI in the package. `companion_voice.CALLS` counts speech and language calls; a test asserts it stays at 0 across context, initiative and checks. Between commands no process of the core runs. |
| No cloud, no microservices | No network module is imported by the new files (grep, 2026-12-18). No server, no port. |
| Local state | Small JSON/JSONL files in the settings folder (`%APPDATA%\dev.relay.companion`, or `RELAY_COMPANION_HOME`): `core.json`, `audit.jsonl`, `intents.json`, `initiative.json`, `suggestions.json`, `pending.json`, `acting.json`, `stop.flag`, `drafts/`, `extensions/`. |
| Mascot unchanged | One optional `companion` object (four counts and flags, never text) is added to the snapshot; older builds ignore it. `pet/events.ts` maps it to clips. |

## Modules

| File | Role |
|---|---|
| `src/relay/companion_core.py` | settings, permission ceiling, excluded categories, hash-chained audit, stop flag, `Untrusted`, intent list, snapshot summary |
| `src/relay/companion_actions.py` | adapters, lifecycle (REQUEST, PLAN, PERMISSION, EXECUTE, VERIFY, REPORT), approvals, extension manifests |
| `src/relay/companion_context.py` | context, initiative engine (attention budget), rule router |
| `src/relay/companion_voice.py` | provider interfaces, null provider, push-to-talk state machine |
| `src/relay/companion_cli.py` | the `relay companion ...` commands, imported lazily; a failure there cannot break `relay` |
| `companion-desktop/src/pet/events.ts` | maps the `companion` summary to base clip and reactions |
| `companion-desktop/src-tauri/src/main.rs` | six more fixed quick actions in `relay_action` (argv only) |

## Known limits

- The guard rails protect against a cooperative companion and against mistakes, not against hostile code running as the same Windows user: such code can edit the settings files or call the CLI itself. See [PERMISSIONS](RELAY_COMPANION_PERMISSIONS.md).
- One project root per command; the mascot shows one project at a time.
- Windows only for actions that open things or use the clipboard; everything else is portable but untested elsewhere.
