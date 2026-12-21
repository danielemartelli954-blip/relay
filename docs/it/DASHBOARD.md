# Dashboard

> Traduzione di [DASHBOARD.md](../DASHBOARD.md). In caso di differenze vale il testo inglese. L'interfaccia della dashboard è in inglese: i nomi delle pagine e dei pulsanti restano come appaiono sullo schermo.

Una vista web locale sullo stesso stato `.relay/` usato dalla riga di comando. Nessun account, nessun cloud, nessuna dipendenza in più, nulla caricato da internet.

```
relay dashboard                     # apre il browser
relay dashboard --no-browser        # stampa solo l'indirizzo
relay dashboard --readonly          # mostra, non cambia nulla
relay dashboard --port 0            # una porta libera qualsiasi (predefinita 8787)
relay dashboard --project <cartella>  # mostra anche un progetto inizializzato
```

Si ferma con Ctrl+C. Elenca i progetti inizializzati su questo computer (`relay init`).

La barra laterale mostra prima le pagine di tutti i giorni (Where things stand, Tasks, Hand over, Memory), poi All projects (Projects, Needs attention), More (Activity, Decisions, Lessons and saves, What the agent reads, Live sessions, Replay, Knowledge graph, Mesh, Insights; chiuso finché non lo apri) e Help (Guide, System). La prima pagina si apre con il prossimo passo, l'ultimo salvataggio e un breve "How Relay works" che puoi nascondere.

## Pagine
| Pagina | Cosa fa |
|---|---|
| Needs attention | Fatti la cui fonte è cambiata o sparita, decisioni il cui codice è cambiato, task bloccati, task chiusi senza verifica, progetti di cui gli hook non si fidano; ognuno con il motivo. Anche fatti non verificati (dedotti), conflitti (un task che aspetta un task abbandonato, una decisione sostituita da un id mancante, due decisioni attuali con lo stesso titolo), aggiornamenti dell'autopilot falliti, handoff ricevuti non ancora importati e documentazione non allineata dopo "Scan docs for drift". Confirm, Review, Resolve, Open project, Dismiss (nascosto solo finché vale lo stesso motivo, mai eliminato; "Show dismissed" lo ripristina) |
| Knowledge graph | Fatti, decisioni attuali, task aperti e tentativi collegati ai file a cui puntano; clicca o premi Invio su un nodo per vederne i collegamenti (elencati anche come testo) |
| Replay | Scorri gli eventi registrati da Relay dal più vecchio, o riproducili, con i conteggi progressivi. Ripercorre il registro, non il codice |
| Where things stand | Prima ciò che richiede la tua attenzione (fatti superati, codice di decisioni cambiato, task bloccati o non testati, handoff ricevuti), poi task aperti, fatti da ricontrollare e aggiornamenti dei file; il grafico degli eventi (24h, 7g, 30g), i progetti e le attività recenti. Il numero di progetti e l'autopilot compaiono solo quando dicono qualcosa |
| Projects | Filtra, ordina, fissa, griglia o elenco. Ogni progetto ha delle schede: panoramica (verify e drift, update), architettura (cartelle, simboli, impatto), attività, memoria, task, decisioni, handoff, configurazione (sola lettura) |
| Memory | Fatti, decisioni e task con la loro provenienza; conferma, modifica (la fonte resta, la vecchia formulazione va in Activity) o ritira i fatti; aggiungi fatti, decisioni, task; chiudi, blocca, abbandona task |
| Tasks | I task di tutti i progetti: aperti, bloccati, fatti senza verifica, chiusi; chiudi, blocca, abbandona, aggiungi |
| Decisions | Le decisioni di tutti i progetti, attuali o sostituite, con motivi, opzioni scartate e codice; aggiungi |
| Lessons | Tentativi (cosa si è provato, esito, lezione), checkpoint e un modulo Preflight: decisioni, fallimenti passati, task aperti, prove superate, chi importa il file e quali test (come `relay preflight`) |
| Insights | Conteggi per progetto tratti dalla memoria: fatti verificati e con fonte, task chiusi con verifica, età mediana dei task aperti, decisioni sostituite, tentativi per esito, checkpoint, handoff. Nessun punteggio né stima |
| Mesh | Per una cartella con `relay mesh init`: quale progetto usa quali simboli di un altro, come grafo e tabella, dalla base salvata |
| System | Controlli di `relay doctor`, integrazioni (Claude Code, skill per Codex, blocco AGENTS.md, hook di Git), stato dell'autopilot, impostazioni e log, spazio e backup. Sola lettura |
| Activity | Filtra per testo, progetto, categoria e date. È la storia degli eventi di Relay, non quella di Git |
| Guide | Ogni parte della skill di Relay in ordine: installazione, collegamento dell'agente, init, ripresa, salvataggio, handoff, presa in carico, preflight, domande sul codice, più sessioni, recupero, prove e regole. Ogni passo dice cosa dire all'agente, i comandi che esegue (con pulsanti Copy), cosa vedrai e dove guardare nella dashboard. I progressi del progetto corrente vengono dai suoi dati salvati; la pagina non esegue comandi e funziona anche senza progetti |
| Sessions | Le sessioni del progetto corrente da `.relay/coord.db`: fornitore, compito, branch, worktree, ambito dichiarato, claim, stato con la sua fonte (stale o unknown quando tacciono), conflitti con prove e suggerimento, e il registro della coordinazione. Rilascia un claim (registrato come forzatura), segna un conflitto come gestito, segna una sessione come terminata (registrato come fatto da una persona) |
| Hand over | Crea, esamina, scarica; controlla un `handoff.link` incollato o scelto rispetto al progetto; conservalo in `.relay/received/`; importa i suoi task aperti e le decisioni dopo un'anteprima (i fatti non vengono mai importati: erano stati verificati sulla copia di chi li ha inviati); storico |
| What the agent reads | Il testo esatto di `relay brief`, cosa è stato escluso e perché, fissa/escludi (cambiano `relay brief`), budget di token (stima; influisce solo su questa anteprima e su `relay context --budget`, non su `relay brief` né sugli hook), differenze rispetto all'ultimo riassunto fornito |

Ctrl+K cerca fatti, decisioni, task, eventi e simboli. Tema: di sistema, chiaro o scuro.

Un link può scegliere il progetto: `#/lessons?project=<id>`; `?theme=dark` forza un tema.

![Where things stand](../../assets/screenshots/dashboard-overview-dark.png)
![Work between tools](../../assets/screenshots/dashboard-work-dark.png)
![Companion](../../assets/screenshots/dashboard-companion-light.png)
![Needs attention](../../assets/screenshots/dashboard-inbox-dark.png)
![Lessons e preflight](../../assets/screenshots/dashboard-lessons-light.png)
![Insights](../../assets/screenshots/dashboard-insights-dark.png)
![Mesh](../../assets/screenshots/dashboard-mesh-dark.png)
![Knowledge graph](../../assets/screenshots/dashboard-knowledge-dark.png)
![Replay](../../assets/screenshots/dashboard-replay-light.png)
![Hand over](../../assets/screenshots/dashboard-handoffs-dark.png)
![System](../../assets/screenshots/dashboard-system-light.png)
![Memory](../../assets/screenshots/dashboard-memory-dark.png)
![What the agent reads](../../assets/screenshots/dashboard-context-light.png)

Le schermate sono state prese da progetti locali reali creati apposta (il negozio dimostrativo, una copia del sorgente di Relay e un mesh di due progetti), riempiti con veri comandi `relay`.

## Sicurezza
- Ascolta solo su `127.0.0.1`. Non esiste un'opzione per esporla.
- Ogni avvio genera un token casuale; l'indirizzo stampato lo scambia con un cookie `HttpOnly`, `SameSite=Strict`. Chiunque ottenga l'indirizzo mentre è in esecuzione può usare la dashboard.
- Le richieste con un altro `Host` vengono rifiutate (DNS rebinding). Le scritture richiedono anche un `Origin` corrispondente e un'intestazione personalizzata. Nessuna intestazione CORS.
- Il browser non invia mai percorsi di file per scegliere un progetto, solo un id dall'elenco dei progetti fidati. I file statici provengono da un elenco fisso.
- Il testo dei progetti viene mostrato come testo, mai come HTML; la Content Security Policy consente solo i file della dashboard.
- Esiste solo un insieme fisso di azioni. Nessuna shell, nessuna esecuzione del codice del progetto. Gli handoff ricevuti vengono confrontati, mai importati automaticamente.
- Il mascheramento dei segreti è un breve elenco di schemi, non uno scanner: non considerare le pagine sicure da condividere.

## Non ancora realizzato
Avviare o fermare l'autopilot e gli hook di Git dal browser (di proposito: la dashboard non avvia processi in background e non scrive hook; usa `relay autopilot run` e `relay autopilot install-hooks`), intervalli personalizzati del grafico oltre 24h/7g/30g, modifica diretta di task o decisioni (al loro posto: chiudi, blocca, abbandona e sostituisci), benchmark.

## Test
`tests/test_dashboard.py` e `tests/test_relay3.py` coprono il server e l'API: loopback, token e cookie, controlli su Host, Origin e intestazione, CSP, sola lettura, id al posto dei percorsi, attraversamento di percorsi in preflight, mascheramento dei segreti, Dismiss che conserva i dati, e che ogni modifica fatta qui sia vista dalla CLI. Controlli statici: nessun `innerHTML` o `eval` nel frontend, ogni controllo dei moduli ha un'etichetta, movimento ridotto e focus visibile nel CSS. `tests/test_browser.py` apre tutte le 15 pagine in Chrome, Chromium o Edge headless con dati reali dell'API (saltato se nessuno è installato). Non c'è stato un audit completo di accessibilità con tecnologie assistive.
