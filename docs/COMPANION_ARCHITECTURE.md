# Relay Companion: architecture

The companion is an optional desktop app. Relay does not depend on it: with the app absent or
closed, the CLI, the skills and the dashboard behave as before.

## Components

```
 Relay project (.relay/state.db, .relay/coord.db)         the only source of truth
          ^  read-only
          |
 src/relay/companion.py      `relay companion snapshot --json --since N`
          ^  stdout JSON, argv only, no shell, no socket
          |
 companion-desktop/src-tauri (Rust, Tauri 2)              windows, tray, hotkey, settings file,
          ^  Tauri IPC                                    cursor position, click-through
          |
 companion-desktop/src       (TypeScript, Three.js)
   pet/events.ts    snapshot -> base state + reactions    pure, unit tested
   pet/machine.ts   priorities, cooldowns, transitions    pure, unit tested
   pet/character.ts GLB loading, clip blending, eyes      rendering
   main.ts          the mascot window
   panel.ts         quick panel, settings, first run
          ^
          |
 assets/companion/models/relay_companion.glb              built by tools/mascot/*.py (Blender)
```

## Event flow

1. Once a second the app asks Rust for a *stamp*: the sizes and modification times of the
   project's Relay database files. No process is started.
2. When the stamp changes (or every 30 s online, 5 s offline) it runs
   `relay companion snapshot --json --since <last seq>`.
3. The snapshot holds counts, states, event *types* and a few task titles. No file contents,
   fact text or conversation text.
4. `events.ts` turns it into a looping base state (idle, working, waiting, ...) and a list of
   one-shot reactions. `machine.ts` decides which reaction may play now.
5. The first snapshot of a project, and the first one after the project's memory reappears, is a
   baseline: history is not replayed as if it had just happened.

## Event to animation

| Relay fact | Animation |
|---|---|
| session started | curious, then working |
| a session waits for approval | waiting (loop) |
| checkpoint created | happy |
| handoff created | handoff |
| resource conflict detected | attention |
| verification passed / failed | celebrate / concern |
| no active sessions | idle, then sleep if enabled |

`handoff_created` and `verification_completed` appear only when something records them in the
coordination log (an adapter, or `relay event emit`). `relay handoff` does not emit the event by
itself today. The companion does not infer events that were not recorded.

## Windows

| Window | Size | Properties |
|---|---|---|
| `pet` | 300 x 360 | transparent, undecorated, no shadow, always on top, not in the taskbar |
| `panel` | 340 x 500 | quick panel and settings, hidden until asked for, hides on blur |

Both are declared with `"create": false` and built in `setup()`, after the shared state exists: a
webview can call a command while it is still being created.

Click-through works per pixel: Rust polls the global cursor position every 50 ms, the renderer
reads the alpha under it, and the window ignores the mouse when that pixel is empty.

## Lifecycle

- Start: `relay companion start` (project = current folder), the dashboard, or the executable
  with `--project <path>`. `--hidden` starts in the tray.
- A second launch does not create a second mascot; it brings back the first.
- `Ctrl+Alt+R`, or "show" in the tray menu, turns click-through off and shows the mascot.
- Closing a window hides it. Quitting is explicit (tray menu, or `relay companion stop`).
- OS autostart is off until the user enables it in settings.

## Settings

One JSON file, `settings.json`, in the app config directory (`%APPDATA%\dev.relay.companion` on
Windows; `RELAY_COMPANION_HOME` overrides it). Nothing is stored in the project.

## Dashboard

`relay dashboard` has a Companion page: state, start and stop, and a link to the 3D viewer
(`companion-desktop/preview.html`, served from `companion-desktop/dist` when it has been built).
Appearance and behavior settings live in the app's own panel.
