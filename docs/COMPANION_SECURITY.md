# Relay Companion: security and privacy

This is a review of the code on the `companion` branch by its author. It is not an external audit.

## What the app reads

- The size and modification time of the Relay database files of the one selected project.
- The output of `relay companion snapshot --json`: project name, counts of sessions and tasks,
  titles of current and high-priority tasks, event types and sequence numbers.
- The global cursor position, while the mascot is visible, for eye tracking and click-through.
  It is kept in memory for the current frame and not stored.
- Its own `settings.json`.

## What the app can run

- `relay` with a fixed set of argument vectors: snapshot, the quick-panel actions (resume, status,
  update, handoff, checkpoint with the note the user typed) and `relay dashboard`. No shell is
  involved and the webview cannot choose the program or add arbitrary subcommands.
- The `relay` executable is `relay` from PATH, unless `relay_bin` in the settings or the
  `RELAY_BIN` environment variable names another one. Anyone who can edit those can choose what
  runs, as with any PATH lookup.

## What it does not do

No screen capture, no keyboard logging (one global hotkey, `Ctrl+Alt+R`, is registered), no
microphone, no conversation reading, no telemetry, no AI API, no listening socket. The app has no
networking code of its own and its content security policy limits the webviews to bundled assets
and Tauri IPC. WebView2 itself is a Microsoft component with its own update behavior.

## Dashboard additions

- `GET /api/companion` and `/companion-viewer/*` sit behind the dashboard's existing per-run token
  and Host check. Viewer files are looked up in a fixed list; request paths are not joined to the
  file system. Covered by `tests/companion/test_snapshot.py`.
- `companion_start` and `companion_stop` go through the existing `/api/action` route (same origin
  check, refused in `--readonly` mode). Start runs only the executable previously registered with
  `relay companion install`.

## Known limits

- `relay companion stop` identifies the app by process name/path and terminates it.
- The trace log used for testing is written only when `RELAY_COMPANION_TRACE` is set.
- The executable is not code-signed.

## User controls

Hide, pause reactions, do not disturb, disable speech bubbles, click-through, quit (tray and
panel); `relay companion uninstall` removes the registration and settings and never touches
`.relay/`.
