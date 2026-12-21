# Relay Instant Access: user guide

Press a key, type, get the answer, go back to work.

## Open it

Press **Ctrl+Alt+Space**. If another program already uses it, Relay picks **Ctrl+Shift+Alt+Space** or **Ctrl+Alt+Q** (it did so on the test machine). The key in use is shown in the panel's Settings, under Instant Access, where you can change it. The tray menu also has "Chiedi a Relay…". **Esc** or clicking elsewhere closes it. Ctrl+Space is not recommended: VS Code uses it for autocomplete.

## What you can type (no AI, no tokens)

| Say | Relay does |
|---|---|
| dove ero rimasto? / where did I stop / continuiamo | `relay resume` |
| prossimo passo / cosa devo fare | current and high-priority tasks |
| cosa è cambiato / what changed | last day of changes |
| cosa avevamo deciso / storico | recorded history, decisions included |
| quali problemi sono aperti | sessions, conflicts, stale notes, tasks |
| brief | the short project brief |
| prepara questo lavoro per Codex | prints the existing handoff (nothing is sent to Codex) |
| status, git, copia …, apri cartella …, apri file …, nota nome: testo, bozza …, checkpoint … | the existing quick actions |

The line under the result says which road was used, for example `CONTEXT_REQUEST · local · done · 585 ms`. "Dettagli tecnici" folds out the raw result.

## Anything else needs an AI you turn on

Without a provider Relay says so and does nothing. To let Claude answer other requests:

```powershell
relay companion option ai_provider claude
```

Each such request uses your own Claude quota (capped at 0.25 USD per call). Claude gets no tools and no file access; it receives a few lines (project, task, goal) plus what you share, and answers in text. Turn it off with `relay companion option ai_provider ""`.

## Sharing context

- **Window title** (so Relay knows you are in VS Code): `relay companion option window_title true`.
- **Clipboard**: `relay companion option clipboard true`, then tick the box in the launcher for that request. It is read once. Because it is outside text, the request waits for your **Approva** before anything is sent.
- Chips under the input show what Relay will use. Cyan = verified, dashed orange = inferred, missing = unavailable.

## Stop and approvals

**Stop** appears while a request runs and ends it. **Approva / Rifiuta** appear when a request needs you. Everything Relay did is in `relay companion audit`.

## Turn it off

Quit the Companion from the tray, or leave the app as it is: the Relay command line, dashboard, memory and sessions never depend on it. The permissions ceiling (default 2) still decides what actions may run.
