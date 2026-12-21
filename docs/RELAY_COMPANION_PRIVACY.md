# Relay Companion — privacy

Written for the build as it is on 2026-12-18. For the mascot runtime see [COMPANION_SECURITY.md](COMPANION_SECURITY.md); Relay itself: [PRIVACY.md](PRIVACY.md).

## What the companion reads

| Input | When | Notes |
|---|---|---|
| Relay snapshot of the current project | each check or panel refresh | counts, event types, task titles (first 120 characters), no notes, payloads or paths |
| The clock | each check | for quiet hours and cooldowns |
| Your intent list | when you ask or check | text you typed yourself |
| Title of the active window | **only if** you set `relay companion option window_title true` (default off) | Windows only; the title is held in memory for that call, never stored or logged |
| Files you ask it to open or copy | per request | inside the project only |

## What it never does

- No screenshots, no screen or audio recording, no keystroke capture.
- No microphone unless voice is enabled **and** you hold push-to-talk; it closes on release or after 30 seconds; no audio is saved. In this build there is no recorder and no speech provider, so the microphone is never opened at all.
- No telemetry, no analytics, no crash reports, no update check, no network connection from the companion modules (verified by search of their imports; mascot runtime: see COMPANION_SECURITY).
- No reading of conversation content of any agent.
- Content from outside (web, email, documents) is treated as data; it cannot give the companion instructions (see [PERMISSIONS](RELAY_COMPANION_PERMISSIONS.md)).

## What it stores, and where

Only in the settings folder `%APPDATA%\dev.relay.companion` (or `RELAY_COMPANION_HOME`): settings, your intents, the audit log (no file contents, no clipboard text, no window titles), pending approvals, suggestion state, drafts you asked for, installed extension manifests. Notes you ask it to create go in your project under `.relay/companion-notes/`.

Remove everything: `relay companion uninstall` forgets the app and its settings folder; it never touches `.relay/` or project files. Notes and drafts you created stay until you delete them.

## If you later connect a speech or language provider

None ships. The interface records only provider name and whether it is local. A cloud provider would send audio or text outside your computer; that must be your explicit choice, and this document must be updated before it is offered.

## Limits

- Anything running as your Windows user can read these files.
- The audit log is plain text.
- "No telemetry" is a statement about this code; I did not inspect the traffic of your machine while it ran.
