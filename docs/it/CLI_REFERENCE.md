# Riferimento dei comandi

> Traduzione di [CLI_REFERENCE.md](../CLI_REFERENCE.md). In caso di differenze vale il testo inglese. Nomi di comandi e opzioni non si traducono; l'output e il `--help` del programma sono in inglese.

Ricavato dal programma. Aggiungi `--help` a qualsiasi comando.

## `relay`
Senza comando: i task aperti del progetto, i fatti da ricontrollare, il prossimo task e l'ultimo checkpoint, poi i comandi da scrivere dopo. In un terminale offre poi un menu numerato (riprendi, contesto, preflight, salva, tentativo, cerca, verifica); Invio esce. In una cartella senza dati di Relay lo dice e non crea nulla. `relay --help` elenca tutti i comandi, divisi in gruppi (Everyday, Project knowledge, Questions about the code, Several sessions and projects, Setup and care).

Ogni comando funziona da qualunque cartella dentro un progetto: Relay usa la cartella superiore più vicina che contiene `.relay/state.db`, e smette di cercare alla radice di un repository Git o alla tua cartella utente. Gli argomenti che sono file vengono letti rispetto a dove ti trovi. `relay init` si rifiuta di creare una seconda memoria dentro un progetto, a meno che la cartella sia un repository Git separato. Una cartella superiore viene usata solo se il progetto è stato inizializzato su questo computer (`relay init` o `relay restore` lì): la memoria messa sopra di te da qualcun altro viene ignorata.

## `relay agents-md`
Mostra in anteprima e poi aggiunge le istruzioni per Codex. Il testo esistente non viene mai modificato.
- `--write` Aggiunge il blocco ad AGENTS.md

## `relay attempt <approach>`
Registra un approccio tentato, così nessuno ripete un fallimento noto.
- `--outcome` failed, worked o partial (predefinito failed)
- `--lesson` Cosa ha insegnato
- `--file` Un file che riguardava; ripeti per altri. Deve esistere nel progetto

## `relay autopilot config`
Crea .relay/config.toml se manca e mostra le impostazioni in uso.

## `relay autopilot install-hooks`
Mostra in anteprima e poi aggiunge le righe post-commit e post-merge.
- `--write` Modifica .git/hooks.
- `--remove` Toglie le righe di Relay.

## `relay autopilot logs`
Gli ultimi aggiornamenti.
- `--tail`

## `relay autopilot run`
Segue questo progetto (Ctrl+C per fermare), oppure aggiorna una volta.
- `--once`
- `--quiet`
- `--debounce` Predefinito: config.toml, altrimenti 5.

## `relay autopilot status`
È in esecuzione, e cosa ha fatto l'ultima volta.

## `relay backup`
Copia lo stato, per conservarlo o spostarlo su un altro computer.
- `--output` Predefinito: .relay/backups/

## `relay benchmark [suite]`
Confronta la lettura di tutti i file con la lettura dell'handoff; oppure `relay benchmark coordination`.
- `suite` coordination: misura il livello di coordinazione su un progetto sintetico
- `--quick`
- `--full`
- `--verify` Controlla anche l'handoff rispetto al codice.
- `--report` Scrive un rapporto Markdown in questo percorso.
- `--trials` coordination: prove per ogni caso. Predefinito: 3
- `--json` coordination: stampa le misure in JSON

`relay benchmark coordination` crea un progetto sintetico in una cartella temporanea, esegue il vero comando `relay` in un nuovo processo per ogni passo, con sessioni marcate come simulate, e alla fine elimina la cartella. Misura il rilevamento dei conflitti rispetto a risultati attesi fissi, i claim nello stesso istante con la politica strict, il registro degli eventi con più processi che scrivono, il tempo per comando e per hook, il recupero dopo un checkpoint e il rilevamento di handoff superati. Non esegue nessun agente, non stima nulla e non dà un punteggio complessivo. Circa due minuti con 3 prove.

## `relay block <task_id>`
Spiega perché un task non può andare avanti.
- `--reason`

## `relay brief`
Un breve testo da dare a un assistente all'inizio di una sessione: la riga dell'ultimo salvataggio e il passo successivo (sempre presenti), file cambiati, task aperti, fatti (prima quelli da ricontrollare), le 5 decisioni più recenti e gli ultimi 3 tentativi falliti. L'hook SessionStart dà da solo il livello tiny. Per le persone si legge meglio `relay resume`.
- `--level` tiny, standard o deep

## `relay check <file>`
Controlla un handoff ricevuto rispetto al codice di qui. Non salva nulla. Legge il `.relay/handoff.link` scritto da `relay share` (o da `relay handoff`); se riceve la copia Markdown, controlla il `handoff.link` accanto. Esce con 1 solo se qualcosa è cambiato da quando l'handoff è stato scritto; i fatti che il mittente aveva già marcato obsoleti compaiono come righe `note:` e non fanno fallire il controllo.

## `relay checkpoint [note]`
Salva una nota breve e duratura di a che punto è il lavoro (non una trascrizione): la nota, il prossimo task, il numero di task aperti e i file cambiati dal checkpoint precedente. Esegue prima `relay update`. Senza nota, o con `--list`, mostra gli ultimi 20.

## `relay codex-skill`
Mostra in anteprima e poi installa o aggiorna la skill per Codex.
- `--write` La installa.
- `--project` In questo progetto invece che nella tua cartella utente.
- `--force` Sostituisce una versione diversa.

## `relay config <key> <value>`
Mostra o imposta un'impostazione.

## `relay confirm <fact_id>`
Segna un fatto come ricontrollato.

## `relay context`

Cosa riceverà la prossima sessione, e perché ogni elemento è incluso o escluso.

```
relay context [--level tiny|standard|deep] [--budget N] [--pin KEY] [--exclude KEY] [--clear KEY] [--json]
```

Le chiavi hanno la forma `fact:f1`, `task:t2`, `decision:d1`. I fatti da ricontrollare non si possono escludere. I conteggi dei token sono stime (caratteri / 4).

## `relay dashboard`

Apre la dashboard web locale. Vedi [DASHBOARD.md](DASHBOARD.md).

```
relay dashboard [--port 8787] [--no-browser] [--readonly] [--project <folder>]
```

## `relay decision <title>`
Registra una decisione, perché è stata presa e cosa spiega.
- `--reason`
- `--alternative` Un'opzione scartata. Ripetibile.
- `--at` Il codice che spiega: file:riga.
- `--commit`
- `--author`
- `--supersedes` L'id della decisione che questa sostituisce.

## `relay digest`
Cosa è successo in un periodo, come 1d, 7d o 30d.
- `--period`
- `--format`
- `--output`

## `relay doctor`
Controlla l'installazione e questo progetto, e dice come riparare i problemi.
- `--full` Controlla anche ogni elemento salvato, i backup, l'handoff e Git

### `relay support`
Un rapporto diagnostico da allegare a una issue su GitHub. Viene mostrato prima per intero; non viene inviato da nessuna parte. Contiene versioni, sistema, come è stato installato Relay, quali agenti vede, salute, dimensione e impostazioni dello stato, e il risultato di `relay doctor --full`; mai codice sorgente, note del progetto, conversazioni, variabili d'ambiente o credenziali. I nomi delle cartelle e il tuo nome utente vengono sostituiti con `<project>`, `<home>`, `<user>`.
- `--output` Salva il rapporto in questo file (dopo che l'hai letto)
- `--yes` Salva senza mostrarlo di nuovo
- `--keep-paths` Lascia nel rapporto i nomi delle cartelle e il tuo nome utente

## `relay done <task_id>`
Chiude un task. Senza --tested viene registrato come non verificato.
- `--tested` Come hai verificato che funziona.

## `relay drift`
Documentazione che nomina file che non esistono (certo), e `functions()` che il codice del progetto non nomina mai (non dimostrato sbagliato: il nome può venire da una libreria). Non può dire se il testo è ancora vero.

## `relay drop <task_id>`
Chiude un task che non verrà fatto.

## `relay export`
Esporta l'handoff (come `handoff`, in HTML per impostazione predefinita).
- `--format`
- `--output`

## `relay fact <statement>`
Annota qualcosa sul progetto, seguendo il file da cui viene.
- `--file`
- `--start`
- `--end`

## `relay handoff`
Un handoff leggibile da una persona: a che punto è il lavoro e il passo successivo, task aperti, decisioni, fatti e tentativi falliti. Dopo un salvataggio aggiorna anche `.relay/handoff.link` (il file che leggono un altro agente e `relay check`) mantenendo il riassunto scritto da `relay share --summary`, o con la riga dell'ultimo salvataggio se il file non c'è ancora.
- `--format`
- `--output`

## `relay history`
Cosa è successo, dal più vecchio.
- `--filter` Tiene gli eventi che contengono questo testo.

## `relay impact <file>`
Cosa potrebbe rompersi se questo file cambia.

## `relay init`

Se la cartella contiene già una memoria Relay non creata su questo computer (un clone, un download, un progetto copiato o spostato), Relay si rifiuta di leggerla. `relay init --trust` la accetta. Usalo solo se il progetto è tuo o ti fidi di dove arriva.
Registra il progetto e propone i rischi e le decisioni che vi trova.
- `--depth` quick, standard o deep

## `relay lessons [query]`
Cosa è stato tentato prima e cosa ha insegnato, dal più recente, filtrato per parole.

## `relay mesh impact <project>`
Cosa è cambiato in un progetto rispetto alla base, e chi lo usa. Scrive una guida.

## `relay mesh init`
Trova i progetti in questa cartella e come si usano tra loro.

## `relay mesh migrate <project>`
Mostra in anteprima (o applica) le rinomine; elenca ciò che richiede una persona.
- `--write` Modifica i file.

## `relay mesh status`
Cosa sa la base.

## `relay mesh sync`
Accetta il codice attuale come nuova base.

## `relay preflight <file-or-folder>`
Prima di una modifica importante: le decisioni attuali che lo nominano o vi puntano, i tentativi su di esso, i task aperti su di esso, i fatti le cui prove lì sono cambiate, i file che lo importano (Python, JavaScript, TypeScript; solo file singoli) e i file di test da eseguire. Solo lettura.
- `--json` Output leggibile da un programma

## `relay restore <file>`
Rimette al suo posto un backup. Il backup viene controllato prima, e lo stato che sostituisce (anche se danneggiato) viene conservato in `.relay/backups/before-restore-*.db`.
- `--yes` Sostituisce lo stato attuale.

## `relay resume`
Dove si è fermato il lavoro e cosa fare dopo, da ciò che è registrato: l'ultima modifica registrata, l'ultimo salvataggio (nota, passi successivi e test riportati), i file cambiati da allora, ogni fatto da ricontrollare con il suo testo (i primi cinque), i task aperti, le 5 decisioni più recenti, l'ultimo tentativo fallito (con `relay lessons` per gli altri) e il prossimo task. Se nessun task è pronto, viene mostrato il passo successivo indicato nell'ultimo salvataggio.

## `relay save [note]`
Salva a che punto è il lavoro in un solo passo: cosa è cambiato nei file dall'ultimo salvataggio (come `relay update`), poi un checkpoint da cui ripartirà la prossima sessione. Senza nota aggiorna soltanto e chiede una riga. Salvare di nuovo la stessa nota senza che sia cambiato nulla non aggiunge un nuovo checkpoint. Un salvataggio senza `--next` conserva il passo successivo di un salvataggio precedente (e lo dice) finché non si chiude un task o si dà un nuovo `--next`.
- `--next` Il passo successivo; ripetibile
- `--test` Un test che hai eseguito e il suo risultato; ripetibile
- `--session` Il tuo id di sessione, quando più sessioni condividono il progetto

## `relay search <query>`
Trova fatti, decisioni, task, eventi e simboli che contengono tutte le parole.
- `--limit`

## `relay share`
Scrive .relay/handoff.link (formato 1.1, vedi FORMAT.md): riassunto, fatti, task aperti, decisioni recenti, il passo successivo dell'ultimo salvataggio e fino a 5 tentativi falliti.
- `--summary` Cos'è il progetto e a che punto è.
- `--format` link o svg

## `relay stats`
Dimensione di ciò che Relay conserva.

## `relay status`
Conteggi di ciò che Relay sa.

## `relay task <title>`
Aggiunge un task aperto.
- `--priority`
- `--file` Un file che riguarda. Ripetibile.
- `--after` L'id di un task che deve chiudersi prima. Ripetibile.

## `relay uninstall`
Elimina tutto ciò che Relay ha salvato in questo progetto, e le sue righe negli hook di git. L'anteprima dice quanti backup contiene `.relay/backups/`: copiali altrove prima, se potrebbero servirti.
- `--yes` Elimina davvero .relay/

## `relay update`
Mostra solo cosa è cambiato dall'ultimo aggiornamento.
- `--dry-run` Mostra senza salvare.
- `--since` Elenca le modifiche git da un commit, senza salvare nulla.

## `relay verify`
Esce con un errore se un fatto o una decisione non è più affidabile.
- `--json`
- `--full` Controlla anche i database, ogni elemento salvato e l'handoff. Solo lettura; esce con 1 se un controllo fallisce.

## `relay why <target>`
Perché questa riga è così? Decisioni, storia e test per file:riga.

## Coordinazione (0.4.0)

Più sessioni su un repository. Stato in `.relay/coord.db`, condiviso da tutti i worktree git. `--session` usa per impostazione predefinita la variabile d'ambiente `RELAY_SESSION`. Il codice di uscita 3 vuol dire che la politica di coordinazione ha rifiutato l'azione. Protocollo: [RELAY_COORDINATION_PROTOCOL.md](../RELAY_COORDINATION_PROTOCOL.md) (in inglese).

### `relay sessions`
Le sessioni su questo progetto con compito, branch, worktree, ambito, stato (e da dove viene) e claim, poi i conflitti. Lo stato viene solo dagli eventi: nessun segnale per 30 minuti è `stale`, per 24 ore `unknown`.
- `--all` Include le sessioni terminate e quelle silenziose da tempo
- `--provider <name>` Solo questo fornitore
- `--prune` Dimentica le sessioni silenziose oltre `expire_hours` e gli eventi vecchi
- `--json` Output leggibile da un programma

### `relay session start|show|status|end`
- `start --provider <name> [--id <provider's id>] [--task "..."] [--scope <path or glob>]... [--simulated] [--json]` registra o aggiorna una sessione e ne stampa l'id. `--simulated` marca una sessione di prova o dimostrativa.
- `show <id> [--json]` lavoro dichiarato, claim, checkpoint, eventi recenti e conflitti. Nessun contenuto delle conversazioni.
- `status [<id>] [starting|active|idle|waiting_for_approval|paused] [--json]` un segnale di vita, facoltativamente con un nuovo stato.
- `end [<id>] [--completed] [--by-user]` chiude la sessione e rilascia i suoi claim.

### `relay preflight --task --scope --session`
Con `--task` o `--scope`, registra l'intenzione di lavoro della sessione ed elenca le altre sessioni attive e le sovrapposizioni; con un solo file esistente in `--scope` esegue anche il preflight del file. `relay preflight <file-or-folder>` da solo non cambia.

### `relay claim <resource>`
Dice alle altre sessioni che stai lavorando su qualcosa. È un avviso: avverte, non blocca i file. Ripetere il claim lo rinnova.
- `--type file|directory|glob|module|api|migration|config|service|port|environment` (predefinito file)
- `--session <id>`, `--minutes <n>` (predefinito 120), `--reason "..."`, `--priority low|normal|high`
- `--accept-conflict` Lo prende anche quando la politica è review o strict e c'è sovrapposizione
- `--json`

### `relay release <claim_id>`
Restituisce un claim. `--session <id>`; `--force` rilascia il claim di un'altra sessione e lo registra come forzato.

### `relay claims`
I claim attivi. `--all` include quelli rilasciati e scaduti; `--session <id>`; `--json`.

### `relay conflicts`
Le sovrapposizioni tra sessioni attive, ognuna con tipo, gravità, affidabilità, prove e un suggerimento. `--resolve <id> --note "..."` ne segna una come gestita finché claim o ambiti non cambiano; `--all` mostra quelle gestite; `--json`.

### Opzioni di `relay checkpoint` aggiunte nella 0.4.0
`--name`, `--objective`, `--done` (ripetibile), `--doing` (ripetibile), `--next` (ripetibile), `--test` (un risultato come riportato; ripetibile), `--session`, `--milestone`, `--show <id>`, `--diff <a> --diff <b>`, `--export <id>` (JSON), `--delete <id> --yes`.

### `relay recover`
Un riassunto di recupero dall'ultimo checkpoint valido (o `--from <id>`): cosa ha registrato, file aggiunti, eliminati e cambiati da allora, modifiche non committate, task aperti, fatti da ricontrollare, fallimenti passati, altre sessioni e conflitti, e cosa è incerto. Non è la conversazione precedente. `--json`.

### `relay proof <task_id>`
Registra cosa sostiene un task finito: `--criterion`, `--needs-test`, `--test "<command: result>"`, `--evidence`, `--limitation`, `--file`, `--verified-by <person>` (richiede un test). Lo stato è implemented, tested o verified in base a ciò che è stato fornito; Relay non esegue test. Senza opzioni, elenca le prove del task.

### `relay coordination [key value]`
Mostra o cambia `policy` (advisory, review, strict), `stale_minutes`, `expire_hours`, `claim_minutes`, `event_days`.

### `relay event emit <type>` e `relay event log`
`emit` registra un evento del protocollo: `--session`, `--payload '{...}'` (oggetto JSON, al massimo 8000 caratteri), `--idempotency-key`, `--source`, `--evidence`. `log` stampa gli eventi in ordine: `--since <seq>`, `--session`, `--follow`, `--interval`, `--json`.

### `relay protocol schemas`
Stampa i tipi di evento e gli JSON Schema; `--write <folder>` li scrive.

### `relay demo coordination`
Due sessioni simulate, indicate come tali, su un progetto sintetico in una nuova cartella temporanea (o `--dir`, vuota o una demo precedente con `--reset`). La parte di Relay è reale: registro, claim, rilevamento dei conflitti con il grafo degli import, checkpoint, handoff e recupero. Non tocca mai un'altra cartella.
