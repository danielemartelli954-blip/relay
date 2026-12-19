# Claude Code

> Traduzione di [CLAUDE_CODE.md](../CLAUDE_CODE.md). In caso di differenze vale il testo inglese.

Installa prima la CLI ([INSTALLATION.md](INSTALLATION.md)), poi aggiungi questo repository come marketplace di plugin:

```
/plugin marketplace add danielemartelli954-blip/relay
/plugin install relay@relay
```

Verificato: questi due passi installano il plugin da GitHub (Claude Code 2.1.334, 17 dicembre 2026). Da una copia locale, usa il suo percorso al posto del nome del repository.

- `/relay` oppure "riprendiamo": la skill esegue `relay resume`. "Salva a che punto siamo": registra ciò che è nuovo e termina con `relay save "..."`. "Prepara un handoff": `relay share --summary "..."`.
- Inizio sessione: un breve riassunto, solo nei progetti in cui hai eseguito `relay init` su questo computer.
- Fine sessione: lo stato viene aggiornato. Nessuno dei due hook chiama un modello di sua iniziativa.
- Coordinazione: gli hook registrano anche la sessione con il `session_id` di Claude Code, la segnano attiva (`UserPromptSubmit`), inattiva (`Stop`) o in attesa di approvazione (`Notification`, richieste di permesso), salvano un checkpoint prima della compattazione (`PreCompact`) e stampano il riassunto di recupero subito dopo, e chiudono la sessione a `SessionEnd`. All'avvio vengono mostrate le altre sessioni attive e le sovrapposizioni. Vedi [AGENT_CAPABILITIES.md](../AGENT_CAPABILITIES.md) (in inglese).

Il plugin esegue `relay hook` a inizio sessione, a ogni messaggio, a ogni Stop, prima della compattazione e a fine sessione, quindi `relay` deve essere nel PATH. Se non c'è, Claude Code mostra un solo errore di hook all'avvio della sessione (il testo viene dalla tua shell); gli altri hook terminano in silenzio, quindi l'errore non si ripete a ogni turno. Esegui `relay doctor` in un terminale per capire il motivo.

Se su Windows consenti i comandi di Relay senza richiesta di conferma nei permessi di Claude Code, consenti entrambe le forme: `Bash(relay *)`
e `PowerShell(relay *)`. Dove manca Git Bash, Claude Code esegue i comandi con il suo strumento PowerShell, e una regola per
uno strumento non vale per l'altro (osservato in una sessione reale).

Fuori dai progetti fidati e inizializzati gli hook terminano subito, senza caricare Relay (circa 0,17 s per hook sul computer di prova). Dentro un progetto ogni hook richiede circa 0,7 s, quasi tutti spesi da Python per caricare Relay. Claude Code concede a tutti gli hook `SessionEnd` insieme 1,5 s, quindi su un progetto grande l'aggiornamento finale può essere interrotto: lo recupera l'avvio della sessione successiva, oppure `relay update`.

Eseguito in sessioni reali headless di Claude Code 2.1.334 su Windows: ripresa, salvataggio, due sessioni attive sullo stesso file, `/compact` con checkpoint e riassunto di recupero, `relay` mancante ([BENCHMARK.md](../BENCHMARK.md), [REAL_AGENT_TEST_RESULTS.md](../REAL_AGENT_TEST_RESULTS.md), in inglese). Non verificato in una sessione reale: l'hook di attesa approvazione (`Notification` non scatta in `claude -p`).

### Facoltativo: impedire le modifiche ai file riservati

Solo con `relay coordination policy strict`. Aggiungi al file `.claude/settings.json` del progetto:

```json
{ "hooks": { "PreToolUse": [ { "matcher": "Edit|Write",
  "hooks": [ { "type": "command", "command": "relay hook pre-tool-use" } ] } ] } }
```

Una modifica a un file che un'altra sessione attiva nella stessa copia di lavoro ha riservato (claim) viene allora rifiutata, con il claim e il modo per rilasciarlo. Con le altre politiche l'hook non fa nulla.
