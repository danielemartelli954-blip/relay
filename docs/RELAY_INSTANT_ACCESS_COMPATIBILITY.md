# Relay Instant Access: compatibility

| Area | Effect of Instant Access | Evidence |
|---|---|---|
| `relay` CLI and `.relay/` data | none changed; read-only commands only (`resume`, `brief`, `digest`, `history`, `handoff`, `status`) | `pytest` full suite, see report |
| Dashboard, Memory, Sessions, Mesh, Autopilot, Hooks, Skills | untouched | same suite |
| Mascot | unchanged runtime and animations; one listener and five existing clips (`curious`, `thinking`, `happy`, `concern`, `attention`) | `tsc` clean, `npm test` 12 passed, live trace |
| Existing Companion core | same lifecycle and ceiling; two new options (`clipboard`, `ai_provider`) default off; old settings files stay valid | `test_core.py` 59 passed unchanged |
| Settings and audit | no migration; new keys are optional | |
| Installed app `relay-companion.exe` registered on the test machine | **not replaced**. The new build is `<build-dir>\target-ia\release\relay-companion.exe` | |
| Disabling the launcher | quit the app, or unregister by using another key; nothing else depends on it. A setting that turns the launcher off without quitting is **not implemented** | |
| Platforms | Windows 11 only tested. Foreground-window capture is Windows code (`#[cfg(windows)]`); other platforms compile it as "unavailable". Not built or run elsewhere | |
| Providers | Claude through the `claude` command (version 2.1.352 here). Codex: not installed, **not integrated** | |
| Versions | Python 3.13, Node 26, Tauri 2, global-hotkey 0.8.0 | |
