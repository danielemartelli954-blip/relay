# Risoluzione dei problemi

> Traduzione di [TROUBLESHOOTING.md](../TROUBLESHOOTING.md). In caso di differenze vale il testo inglese.

Inizia con `relay doctor` (in un progetto: `relay doctor --full`). Ogni problema che trova è accompagnato dal comando che lo
risolve. I problemi di installazione (Python, pip, PATH, proxy, Claude Code che non trova relay e altro) hanno ciascuno una sezione in
[INSTALLATION.md](INSTALLATION.md#se-qualcosa-va-storto).

## Messaggi

I messaggi restano in inglese, come li stampa Relay.

| Messaggio | Cosa significa | Cosa fare |
|---|---|---|
| `relay` not found | il programma non è nel PATH, oppure il terminale è stato aperto prima dell'installazione | apri un nuovo terminale; poi vedi INSTALLATION.md |
| `not initialized: run relay init` | né questa cartella né le cartelle superiori fino alla radice di Git hanno `.relay/` | `relay init` nella radice del progetto |
| `There is Relay memory in ..., but it was not set up on this machine, so it was ignored` | una cartella superiore ha una `.relay/` che non è stata creata né ripristinata su questo computer; Relay non la legge e non ci scrive | se non è tua, `relay init` qui. Se è tua e ti fidi, esegui relay da quella cartella |
| `... is already a Relay project and this folder is inside it` | `relay init` è stato eseguito in una sottocartella di un progetto | niente da fare: i comandi eseguiti da qui usano quel progetto. Un repository Git separato al suo interno può averne uno suo |
| `too large or binary to watch now (not deleted; last known content kept)` | un file seguito ha superato 500 KB o è diventato binario | non si perde nulla; i fatti su di esso vengono ricontrollati quando torna leggibile |
| Claude Code: un errore di hook all'avvio della sessione che nomina `relay` | `relay` non è nel PATH visto da Claude Code | esegui `relay doctor` in un terminale; riapri Claude Code dopo l'installazione |
| `already initialized: run update` | init era già stato eseguito; non è cambiato nulla | `relay update` |
| `the state is damaged` | `.relay/state.db` non si può leggere | `relay restore <backup> --yes` (il file danneggiato viene conservato in `.relay/backups/`), oppure `relay uninstall --yes` e poi `relay init` |
| `cannot use the state right now` | un altro processo relay sta scrivendo | riprova; se si ripete, controlla che nessun processo relay sia bloccato |
| `this state was written by a newer Relay` | il progetto è stato usato con una versione più recente | aggiorna Relay ([UPGRADING.md](UPGRADING.md)) |
| `not a readable project file` | il file è fuori dal progetto, è un segreto, è binario, supera 500 KB o non esiste | fai puntare il fatto a un file sorgente dentro il progetto |
| `which session?` | un comando di coordinazione ha bisogno dell'id di sessione | passa `--session <id>` (lo stampano `relay session start` e l'hook di Claude Code) oppure imposta `RELAY_SESSION` |
| `the coordination state is damaged` | `.relay/coord.db` non si può leggere; contiene solo la coordinazione in corso | chiudi tutte le sessioni, sposta da parte `.relay/coord.db`, esegui di nuovo il comando |

## Situazioni

**Dopo un cambio di branch i fatti risultano "da ricontrollare".** Relay mette in dubbio un fatto quando le righe che segue cambiano. Quando
torni indietro ed esegui `relay update`, i fatti il cui codice è esattamente come prima tornano validi. Se il codice è davvero cambiato, leggilo
ed esegui `relay confirm <id>`, oppure ritira il fatto.

**Gli hook di Claude Code non stampano nulla.** Gli hook parlano solo nei progetti inizializzati su questo computer. Esegui `relay init` (o
`relay restore`) nel progetto e controlla `relay doctor`: "hooks trust this project". Controlla anche che Claude Code sia stato
aperto dopo l'installazione di Relay, così vede `relay` nel PATH.

**L'agente non usa Relay quando gli chiedi di riprendere.** L'hook SessionStart glielo dice; se legge comunque prima i file,
chiedi "usa la skill relay per riprendere", oppure scrivi `/relay`.

**Un ripristino è andato male.** Ogni ripristino conserva lo stato che ha sostituito in `.relay/backups/before-restore-*.db`.
Ripristina quel file per tornare indietro.

**Qualcosa si è interrotto (crash, mancanza di corrente, processo terminato).** Relay salva in transazioni: una scrittura interrotta viene
annullata alla successiva apertura dello stato. `relay verify --full` conferma che lo stato è integro; `relay recover` mostra
cosa è cambiato dall'ultimo checkpoint.

**`relay init` è lento.** Legge e analizza ogni file sorgente una volta; circa 11 s per 2.300 file sul computer misurato.
I comandi successivi guardano solo ciò che è cambiato.

**Troppi risultati da `drift`.** I file mancanti vengono elencati per primi e sono certi. Il secondo elenco, le funzioni che il codice non
nomina mai, include funzioni di libreria che il tuo progetto non usa: controllale a mano.

## Chiedere aiuto

1. `relay support` mostra un rapporto diagnostico: versioni, sistema, come è stato installato Relay, quali agenti vede, la
   salute e la dimensione dello stato. Non contiene codice sorgente, note del progetto, conversazioni, variabili d'ambiente o
   credenziali, e sostituisce i nomi delle cartelle e il tuo nome utente con dei segnaposto. Nulla viene salvato o inviato.
2. Se ti va bene: `relay support --output relay-report.md --yes`.
3. Apri una issue su https://github.com/danielemartelli954-blip/relay/issues e allega il file.

Problemi di sicurezza: non aprire una issue pubblica; vedi [SECURITY.md](SECURITY.md).
