# Relay Companion — final report

> **Status: experimental, not released.** The Companion lives on the `companion` branch and is not part of any Relay release.

2026-12-18. Branch `companion` of `D:\Relay\relay-companion`. **Nothing was committed, pushed or published**, as the spec requires; all changes are uncommitted files in the working tree. `relay/`, `relay-publish/` and the backups were not touched.

## What this is, in one paragraph

The existing 3D mascot now sits on top of a small, local, deterministic companion core: a permission ceiling, an action lifecycle with an audit log and a stop button, an initiative engine with an attention budget, a personal intent list, declarative extensions and a voice interface with no provider. It adds no AI, no network and no change to `.relay/state.db`. It is a **narrower** product than the spec's headline (see "Decided by default"); it does not control the computer, browse the web or hold a conversation.

## Capabilities, by the spec's scale

**Implemented and tested** (automated tests, 173 passed / 3 skipped overall, 59 new)
- Permission levels 0–4, user-only ceiling (default 2), excluded categories (purchase, payment, finance, external message, irreversible delete, password, permission change), no action or extension can change the ceiling.
- Action lifecycle REQUEST, PLAN, PERMISSION, EXECUTE, VERIFY, REPORT, each step audited; hash-chained audit log with tamper check for edits in the middle.
- Stop button read before every step; approval and rejection of pending actions; untrusted text typed as data, plans built from it need approval above read-only.
- Path containment, never-overwrite notes, refusal to open programs and scripts.
- Declarative extensions: validation (8 refusal classes), ceiling applies, no shell.
- Initiative engine: silent first look, evidence per suggestion, 3 per hour budget, quiet hours (also empty), mute, per-kind cooldown, back-off by dismissal, switch-off after 3, deterministic.
- Deterministic router (Italian and English rules), personal intent list, push-to-talk state machine (with a fake provider), zero AI calls when idle.
- Mascot states from the companion summary (pure logic tests).

**Implemented and verified live, once** (my own runs on a throwaway project, one machine)
- `ask` for status, git, notes; checkpoint with approval; refusal of unknown requests; halt and resume; audit verify.
- The rebuilt mascot reacts to a pending approval and to the approved checkpoint, and calls initiative by itself and shows a suggestion.

**Implemented but partially tested**
- `clipboard.copy`, `folder.open`, `file.open`: refusals tested, successful opening/copying never run (it would use your clipboard and open windows).
- Active window title: returns a title (one call); the off-by-default rule is tested; nothing else.
- Panel buttons and the Rust quick actions: compile and are argument-checked in code; not clicked by hand.

**Prototype**
- Approval from the mascot panel (type the id in a text field).
- Extensions (declarative commands only).
- Auto-initiative in the app (every 5 minutes, only after the core was used).

**Designed only**
- Usability test with 5–8 people: [protocol](RELAY_COMPANION_USABILITY_PROTOCOL.md) written, **no session run, no result**.
- Speech and language provider integration: interfaces only.

**Not implemented**
- Real microphone capture, any speech-to-text, any language-model planning or conversation.
- Computer, browser and file-system control beyond the nine adapters; calendar, email, other apps.
- Summaries of diffs, running tests, code writing (Stage 3 is status, tasks, git status, evidence-based alerts and a checkpoint).
- An undo command; an installer; macOS and Linux; the new build installed over your existing app.
- Stage 6 voice as a user feature; Stage 7 beyond clipboard, open, notes and drafts.

## Decided by default (you did not choose these; change them if you disagree)

1. First release acts at levels 0–2; level 3 only through a ceiling **you** raise, with a short whitelist; level 4 only a checkpoint with per-action approval.
2. Personal intent kept in the companion's own settings folder, not in Relay's database (the relay-3 session was not consulted; `relay/` untouched).
3. Voice and language: interfaces and a null provider only; voice off by default.
4. Windows 11 only.
5. Scope narrowed away from general computer control, per [the differentiation analysis](RELAY_COMPANION_DIFFERENTIATION.md).
6. Initiative is automatic in the app only for people who have used the core, to leave everyone else's mascot exactly as before.

## Things you should know

- Your `relay` command (the venv at `%LOCALAPPDATA%\relay\venv`) is an editable install of this folder, so the new `relay companion ...` commands already exist for you; they load lazily and a failure in them cannot break `relay` (checked: `relay --help`, `relay status` exit 0).
- Your installed app `D:\Relay\Companion\relay-companion.exe` is still the earlier build. The new one is `<build-dir>\target-d\release\relay-companion.exe` (build with `npx tauri build --no-bundle`; plain `cargo build --release` gives a window without the interface).
- The settings folder now may contain `core.json`, `audit.jsonl` and friends once you use the new commands; `relay companion uninstall` removes them.
- Competitive claims are from public pages read on 2026-12-18, not tested; see [the research](RELAY_COMPANION_COMPETITIVE_RESEARCH.md). No "first" or "only" claim is made anywhere.
- The permission model is not a sandbox: [limits](RELAY_COMPANION_PERMISSIONS.md).
- Untracked `icons/android` and `icons/ios` were left alone, as before.

## Documents

[Discovery](RELAY_COMPANION_DISCOVERY.md) · [Competitive research](RELAY_COMPANION_COMPETITIVE_RESEARCH.md) · [Differentiation](RELAY_COMPANION_DIFFERENTIATION.md) · [Architecture](RELAY_COMPANION_ARCHITECTURE.md) · [Privacy](RELAY_COMPANION_PRIVACY.md) · [Permissions](RELAY_COMPANION_PERMISSIONS.md) · [Actions](RELAY_COMPANION_ACTIONS.md) · [Adapters](RELAY_COMPANION_ADAPTERS.md) · [Performance](RELAY_COMPANION_PERFORMANCE.md) · [User guide](RELAY_COMPANION_USER_GUIDE.md) · [Test results](RELAY_COMPANION_TEST_RESULTS.md) · [Usability protocol](RELAY_COMPANION_USABILITY_PROTOCOL.md)
