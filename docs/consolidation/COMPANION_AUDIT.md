# Companion and mascot audit (consolidation)

The earlier, detailed audit is [../COMPANION_AUDIT.md](../COMPANION_AUDIT.md), with performance in
[../RELAY_COMPANION_PERFORMANCE.md](../RELAY_COMPANION_PERFORMANCE.md). This page covers only what the consolidation changed or checked.

## Preserved

The mascot model, its animations, the materials and the rendering were not touched. No file under `companion-desktop/src/pet/`,
`assets/companion/` or `tools/mascot/` was modified.

## Checked here

| Item | Result |
|---|---|
| Front end typecheck + build (`npm ci`, `npm run build`) | Pass (tsc, vite 8; largest chunk is the character, 639 kB / 161 kB gzip) |
| State machine and event mapping (`npm test`, 12 tests) | Pass: the first snapshot replays nothing; only new events map to clips; "concern" only when an event says it failed; quiet hours |
| Visual state follows real state | By design, the app polls `relay companion snapshot`, a read-only summary built from coordination events, sessions, tasks and facts. States come from those events only; the tests above check the mapping |
| Dashboard page "Companion" | Renders in headless Chrome (test added) |
| Desktop binary (Tauri/Rust) | **Not built.** There is no Rust toolchain on this machine, so window behaviour, tray, frame rate, CPU and RAM of the app were **not** measured here. The earlier measurements are in RELAY_COMPANION_PERFORMANCE.md (2026-12-18, not repeated) |

## Changed

- The companion's work packages now go to the one Work Exchange ([WORK_EXCHANGE_AUDIT.md](WORK_EXCHANGE_AUDIT.md)).
- The provider runner ends a provider's whole process tree when stopped. On Windows it ties the provider to Relay's lifetime ([RESILIENCE_AUDIT.md](RESILIENCE_AUDIT.md)).
- Type errors in `companion.py`, `companion_context.py`, `companion_exchange.py` and `companion_tutor.py` fixed (mypy was failing).
- Public docs no longer name folders on the development machine.

## Accessibility

Not re-audited by hand. The Companion is optional: every function it offers also exists as a `relay companion …` command and in the dashboard, so it can be used without the mascot.
