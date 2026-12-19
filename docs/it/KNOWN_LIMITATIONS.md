# Limiti noti

> Traduzione di [KNOWN_LIMITATIONS.md](../KNOWN_LIMITATIONS.md). In caso di differenze vale il testo inglese.

Cosa Relay non fa, o non fa ancora bene. Ogni punto è un fatto noto sul codice attuale, non un'ipotesi.
La compatibilità per piattaforma e agente è in [SUPPORTED_PLATFORMS.md](SUPPORTED_PLATFORMS.md).

## Non verificato

- **Codex.** La skill per Codex e il blocco per AGENTS.md si installano e si vedono in anteprima correttamente, ma Relay non è mai stato usato dentro una
  sessione reale di Codex.
- **macOS e Linux a mano.** La suite di test e gli installer girano lì in CI a ogni push; nessuno ha usato Relay lì
  tutti i giorni. Apple silicon non è in CI.
- **L'hook Notification di Claude Code** (richieste di permesso): non scatta in modalità headless, quindi è stato testato solo con
  dati simulati.
- **Repository con più di circa 2.500 file**: non misurati.

## Per scelta

- Relay conserva note, non capisce il codice. Un fatto è "verificato" quando le righe a cui punta non sono cambiate, non
  quando è vero.
- La coordinazione è un avviso: i claim avvisano le altre sessioni, non bloccano i file. La politica `strict` può far rifiutare a Claude Code
  le modifiche ai file riservati tramite il suo hook PreToolUse; gli altri agenti non vengono fermati.
- Relay non esegue mai i tuoi test. `relay done --tested` e `relay proof` registrano ciò che tu o un agente dichiarate di aver eseguito.
- La memoria è per copia di lavoro: ogni worktree di Git ha la sua `.relay/`. La coordinazione è condivisa tra i worktree di uno stesso repository.
- Nulla viene sincronizzato tra computer. Sposta la memoria con `relay backup` e `relay restore`, oppure condividi un file di handoff.

## Limiti attuali

- La protezione dei segreti si basa sul nome e sulla posizione dei file (`.env`, chiavi, credenziali, kubeconfig, `.docker/config.json`, chiavi
  di service account cloud) più alcuni schemi di testo (token API comuni, token bearer, JWT, blocchi di chiavi private,
  assegnazioni tipo `PASSWORD=`); non è uno scanner di segreti. Leggi un handoff prima di condividerlo.
- I file oltre 500 KB e i file binari non vengono seguiti; i fatti non possono puntarvi. Un file seguito che supera il
  limite viene segnalato come "too large or binary to watch now" (troppo grande o binario per essere seguito) conservando l'ultimo contenuto noto, non come eliminato, e i fatti
  su di esso restano com'erano finché non si può leggerlo di nuovo.
- Simboli e import vengono analizzati per Python, JavaScript, TypeScript, Go, Rust e Java; gli altri linguaggi vengono seguiti solo come testo.
- Ogni comando avvia un processo Python, circa 0,5 s prima di qualsiasi lavoro. Dentro un progetto ogni hook di Claude Code richiede circa
  0,7 s sul computer misurato; fuori dai progetti Relay un hook termina in circa 0,17 s senza caricare Relay.
- Claude Code concede a tutti gli hook `SessionEnd` insieme 1,5 s. Su un progetto grande l'aggiornamento a fine sessione può essere
  interrotto; lo recupera l'avvio della sessione successiva o `relay update`.
- Se `relay` non è nel PATH, Claude Code mostra un solo errore di hook all'avvio della sessione, con le parole della tua shell.
- `relay init` su un progetto grande è lento la prima volta (circa 11 s per 2.300 file sul computer misurato) e tiene
  in memoria fino a 64 MB di testo sorgente mentre lavora.
- SQLite su unità di rete o cartelle sincronizzate nel cloud (OneDrive, Dropbox, iCloud) può essere inaffidabile con più processi che scrivono.
- `relay drift` elenca a parte le `functions()` che il codice non nomina mai, come "non dimostrate sbagliate": lì compare anche una funzione di libreria
  che il progetto non usa.
- La ricerca per nome di preflight è ampia per nomi di file molto corti.
- Il controllo dei tipi (mypy) riporta 61 errori, quasi tutti stringhe semplici passate dove i modelli si aspettano un insieme fisso di parole;
  i modelli le validano durante l'esecuzione.
- Non ancora su PyPI: si installa dall'archivio di GitHub (vedi [INSTALLATION.md](INSTALLATION.md)).

## Non fa parte del nucleo di Relay

- Un `relay save` senza `--next` nasconde il passo successivo precedente, perché il nuovo salvataggio non ne ha uno.
- Se `.relay/state.db` viene cancellato, `relay init` riparte da zero senza accennare alla memoria precedente. Fai copie con `relay backup`.
- Il Companion (mascotte desktop) è un progetto separato. Il nucleo di Relay non lo include e non ne ha bisogno, e non rientra nell'audit di questa versione.

Idee notate ma non realizzate: [FUTURE_IDEAS.md](../FUTURE_IDEAS.md) (in inglese).
