# Relay Companion — Stage 0 discovery

Date: 2026-12-18. Scope: what exists today in Relay and in the mascot, what the "Personal AI Companion" spec assumes, and where the two do not match. Nothing here is new code. Capability words follow the spec's final-report scale: implemented and tested / partially tested / prototype / designed only / not implemented.

## 1. What the spec assumes versus what exists

| Spec assumes | Found in the repo (branch `companion`, Relay 0.4.0) | Status |
|---|---|---|
| Relay Memory (reuse, no duplicate) | `.relay/state.db`: facts, decisions (`--supersedes`), tasks, blocks, handoffs, search, drift. Stale notes are flagged, not deleted. Notes are "information, never instructions" (`docs/FEATURES.md`). | Exists, tested (pytest suite). |
| Relay Intent Runtime / Intent Contract | **Not found.** The only "intent" is `work_intent_declared`, one of 17 coordination event types: a session says which task and file scope it works on (`relay session start --task/--scope`). There is no module, schema or CLI for personal intent, goals or an intent contract. | **Does not exist.** |
| Project continuity | Sessions, claims with expiry, conflicts with evidence, checkpoints, `relay recover`, `relay proof`, handoffs. | Exists. Real two-agent runs are still on the Relay roadmap ("Next"). |
| Cross-agent awareness | Provider-neutral event log (`relay event emit/log`), Claude Code hooks; Codex adapter is "not verified" (`docs/RELAY_3_ROADMAP.md`). | Partial. |
| Mascot to reuse | Tauri 2 + Three.js app: GLB rig, 21 clips, state machine with priorities and cooldowns, snapshot bridge (`relay companion snapshot --json --since N`, argv only, no socket), click-through, recovery hotkey. | Implemented. Tested on one Windows 11 machine; unverified items are listed in `COMPANION_INSTALLATION.md`. |
| Context Engine, Companion Core, Action Planner, Permission Manager, Tool Adapters | None. The companion today only reads a snapshot; it takes no action. | Not implemented. |
| Voice | None. | Not implemented. |

## 2. The conflict the spec does not mention

`docs/RELAY_3_ROADMAP.md` ("Will not do") says Relay will not: read or store conversation content; stop an agent without the user's chosen policy; use a cloud service, accounts or any network call; **schedule or run agents**. The new spec asks for actions on files, apps and browser, optional voice providers and an LLM "when needed".

These are compatible only if the companion is a **separate, opt-in layer** that talks to Relay through its existing CLI and never changes Relay's "no network, no AI" promise. This must be an explicit decision, not a side effect (see section 5).

## 3. Constraints that already hold in the mascot (reusable as-is)

- Local only: the companion reads a snapshot through a subprocess with fixed arguments. No telemetry, no port opened by the mascot.
- Idle cost: measured once, 9.9% of one core (0.6% of 16 threads), 238 MB, about 1% GPU, with 3D running. Zero AI calls (there is no AI).
- Safety: `Ctrl+Alt+R` recovery, per-pixel click-through, trace log only when `RELAY_COMPANION_TRACE` is set.
- The pure logic (`pet/events.ts`, `pet/machine.ts`) is separated from the shell, so a Companion Core can feed it states without changing the runtime. This matches "do not rebuild the mascot".

## 4. What is genuinely missing for the spec's target

1. A definition of "personal intent". Relay knows what *agents* declared about a *repository*, not what the *person* wants. Either build a minimal intent store (smallest: a user-written goal list per project with timestamps), or drop the term and use "declared work intent + tasks".
2. A Context Engine. Allowed inputs today: Relay state, active window title (OS API, no screenshots), clock. Anything beyond must stay opt-in and be listed in the privacy document.
3. A Permission Manager and audit log. Nothing exists; this must come before any tool adapter.
4. A way to represent untrusted content (web, email, documents) so it can never become an instruction. Relay already treats notes as data; the same rule must be coded, not only documented.

## 5. Decisions for the owner before Stage 1

1. Is the companion allowed to act at all in this release, or is the first release "Observe + Suggest + Prepare" (levels 0–2) only? Recommended: levels 0–2 first, level 3 only for a short whitelist (open a file or folder, copy text to clipboard, create a file in the project), level 4 later.
2. Intent: build a minimal intent store inside Relay memory (touches `relay/` code owned by the other session) or keep it in the companion's own settings? Recommended: ask the owner and the relay-3 session before touching `relay/` schema.
3. Voice and any LLM: provider abstraction only, with no provider turned on by default and none shipped in Stage 6 unless a local one is chosen.
4. Platforms: Windows 11 only for all stages (the only platform tested).

## 6. Limits of this discovery

Read: `docs/RELAY_3_ROADMAP.md`, `FEATURES.md`, `RELAY_COMPETITIVE_GAP_ANALYSIS.md`, the earlier companion docs, and a repository-wide grep for "intent". Not read: the other session's unpublished work (`relay/`, `relay-publish/` are off limits). If the relay-3 session has an Intent Runtime in progress, section 1 is wrong on that single row and should be rechecked with that session.
