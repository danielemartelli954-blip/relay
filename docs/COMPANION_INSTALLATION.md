# Relay Companion: install, run, test, remove

There is no installer and no published binary yet. The app is built from source.

## Requirements

- Relay from this branch (`pip install -e .`), Python 3.11+
- Node 20+ and Rust stable
- Windows: WebView2 and the Visual Studio C++ build tools. macOS and Linux: the usual
  [Tauri 2 prerequisites](https://v2.tauri.app/start/prerequisites/) (not tested, see below)

## Development mode

```sh
cd companion-desktop
npm ci
npm run tauri dev -- -- -- --project /path/to/a/relay/project
```

## Release build and daily use

```sh
cd companion-desktop
npm ci
npm run tauri build -- --no-bundle
relay companion install <path to the built relay-companion executable>
cd /path/to/a/relay/project
relay companion start
```

Other commands: `relay companion status`, `stop`, `doctor`, `uninstall`. `relay dashboard` has a
Companion page. If the mascot is hidden or unreachable: `Ctrl+Alt+R` or the tray icon.

## Uninstall

```sh
relay companion stop
relay companion uninstall
```

Then delete the built executable. If OS autostart was enabled, turn it off in the settings first.
Project memory in `.relay/` is never touched.

## Regenerating the 3D model

With Blender 5.3 as a Python module (`pip install bpy==5.3.1`, Python 3.13):

```sh
python tools/mascot/generate_character.py
```

## Automated tests

```sh
python -m pytest tests/companion
cd companion-desktop && npm test
```

## Measurements

Release build, Windows 11, Ryzen 7 5700X3D, Radeon RX 580, balanced quality, 45 s per state,
whole process tree including WebView2 (8 processes). One run on one machine.

| State | CPU, % of one core | CPU, % of the 16-thread total | Private memory | GPU 3D engine |
|---|---|---|---|---|
| Idle, visible | 9.9 | 0.6 | 238 MB | ~1.0% |
| Reacting to events | 7.1 | 0.4 | 281 MB | ~0.9% |
| Hidden | 2.4 | 0.1 | 278 MB | ~0.8% |

Startup, from `relay companion start` (Python startup included) to the model on screen: 1.1-1.4 s
over 8 launches. Frame rate was not measured.

## Manual test process

### Windows

Checked on Windows 11 on 2026-12-16, one monitor:

- [x] mascot renders with a transparent background over another window
- [x] stays topmost; empty pixels are click-through, the body is not
- [x] drag moves it; position survives a restart
- [x] single click waves and opens the quick panel; a checkpoint saved from the panel reaches Relay
- [x] right click opens the native menu; `Ctrl+Alt+R` brings back a hidden mascot
- [x] reacts to real events: session start, waiting, checkpoint, claim conflict
- [x] reacts to `handoff_created` and passed and failed `verification_completed` recorded with `relay event emit`
- [x] missing `relay` binary is reported as offline; reconnecting does not replay old events

- [x] the first-run welcome appears with empty settings
- [x] `relay companion uninstall` leaves the project's `.relay/` databases byte-identical

Not checked yet:

- [ ] double click (opens the dashboard)
- [ ] each item of the tray menu, clicked by hand
- [ ] enabling OS autostart and rebooting
- [ ] two monitors, unplugging a monitor, display scaling other than the test machine's
- [ ] desktop wandering, quiet hours, sleep after inactivity, over a long session
- [ ] behavior next to full-screen apps and games
- [ ] a machine without WebGL

### macOS (never run)

Build; check transparency, window level above normal windows, menu bar icon, Retina rendering,
drag, `Ctrl+Alt+R`, autostart. Transparent windows may need Tauri's `macOSPrivateApi`.

### Linux (never run)

Build; on X11 check transparency with a compositor, always-on-top, drag, tray. On Wayland expect
global cursor position, always-on-top and self-positioning to be unavailable or
compositor-dependent.
