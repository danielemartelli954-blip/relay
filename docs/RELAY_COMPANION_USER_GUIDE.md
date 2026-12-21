# Relay Companion — user guide (personal-companion layer)

> **Status: experimental, not released.** The Companion lives on the `companion` branch and is not part of any Relay release.

Needs the companion installed ([COMPANION_INSTALLATION.md](COMPANION_INSTALLATION.md)). Windows 11 is the only tested platform. All commands run inside a project folder (or pass `--root`).

## First minutes

```powershell
relay companion permissions        # your ceiling (default 2: observe, suggest, prepare)
relay companion ask "status"       # sessions, conflicts, stale facts, open tasks
relay companion ask "cosa devo fare"
relay companion intent "finish the login page"     # what you want from this project
relay companion intent             # list; `intent --done ID` to close one
```

## Letting it do small things

By default it cannot execute anything. To allow low-risk actions **you** raise the ceiling:

```powershell
relay companion ceiling 3
relay companion ask "nota idee: provare il nuovo flusso"   # new note in .relay/companion-notes
relay companion ask "apri cartella docs"
relay companion ask "copia questo testo"                   # overwrites your clipboard
```

Level 4 (a checkpoint) always waits for you:

```powershell
relay companion ceiling 4
relay companion ask "checkpoint login quasi finito"   # -> waiting, prints an id
relay companion pending
relay companion approve <id>      # or: relay companion reject <id>
```

The mascot panel has the same buttons: *Cosa aspetta*, *Suggerimenti*, *Ferma azioni*, *Riprendi azioni*, *Approva*, *Rifiuta* (type the id in the text field under the buttons).

## The stop button

`relay companion halt` (panel: *Ferma azioni*). Nothing new starts and a running plan stops before its next step. `relay companion resume` undoes it. `relay companion stop` is a different command: it closes the mascot app.

## Suggestions

```powershell
relay companion suggest            # one pass, with the evidence for each suggestion
relay companion answer <id> --accept     # or without --accept to dismiss
relay companion mute 120           # nothing for two hours
relay companion option quiet_from 22:00
relay companion option quiet_to 08:00
relay companion option max_per_hour 3
```

At most 3 suggestions an hour, none in quiet hours, one per kind per half hour. Each dismissal doubles the wait for that kind; three in a row switch it off until you accept one. Suggestions appear only when something **changed** (more conflicts, a session waiting for approval, a new stale fact, a failed verification, a new high-priority task); opening the app never replays the past.

## What it did

```powershell
relay companion audit              # recent actions
relay companion audit --verify     # was the log edited?
```

## Settings and extensions

```powershell
relay companion option window_title true      # let it see the title of the active window (off by default)
relay companion option voice true             # no speech provider ships; this alone opens nothing
relay companion extension my-tool.json        # install a declarative extension (see ADAPTERS)
relay companion extension                     # list every action
```

## When it says no

- "needs level N but your ceiling is M": raise it yourself if you want that.
- "No rule matches and no language model is configured": it only understands the typed rules in [ADAPTERS](RELAY_COMPANION_ADAPTERS.md). It will not guess.
- It will never buy, pay, message other people, delete irreversibly, handle passwords or change its own permissions.

Privacy: [RELAY_COMPANION_PRIVACY.md](RELAY_COMPANION_PRIVACY.md). Limits of the permission model: [RELAY_COMPANION_PERMISSIONS.md](RELAY_COMPANION_PERMISSIONS.md).
