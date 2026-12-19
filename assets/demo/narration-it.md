# Video di Relay: script, storyboard e note di produzione (italiano)

Versione inglese: [narration-en.md](narration-en.md).

## Cosa esiste

| File | Durata | Sottotitoli |
|---|---|---|
| [short-demo.mp4](short-demo.mp4): Relay in 60 secondi | 1:09 | [EN](short-demo-en.srt) · [IT](short-demo-it.srt) |
| [full-walkthrough.mp4](full-walkthrough.mp4): tutorial completo | 6:39 | [EN](full-walkthrough-en.srt) · [IT](full-walkthrough-it.srt) |

Sono entrambi muti, 1280x720, montati con ffmpeg da materiale reale: output di comandi Relay eseguiti su un piccolo
progetto demo, l'output di una sessione vera di Claude Code 2.1.334 (abbreviato), screenshot della dashboard in funzione
e un'immagine della mascotte. Non sono registrazioni dello schermo dal vivo e non hanno voce. Lo script qui sotto può
essere letto come voce fuori campo. La scena con Claude Code e quelle nel terminale sono esecuzioni separate sullo stesso progetto demo, quindi l'elenco dei task cambia un poco. Nessuna sessione Codex è mostrata, perché non ne è stata eseguita nessuna.

## Video A: Relay in 60 secondi

| Tempo | Scena | Testo in sovrimpressione | Voce |
|---|---|---|---|
| 0:00 | Tre schede di sessioni | One project. Many sessions. | Un progetto, tante sessioni con l'AI, tanto contesto. |
| 0:06 | Titolo | The session ends. The context is gone. | Quando la sessione finisce, se ne va anche quello che avevi deciso e cosa dovevi fare dopo. |
| 0:12 | Titolo | Relay. Resume · Save · Hand over | Relay lo conserva. Sul tuo computer. |
| 0:18 | Terminale: `relay init` | Initialize the project once | Inizializzi il progetto una volta. |
| 0:25 | Claude Code: `/relay` | In Claude Code, type /relay | In Claude Code scrivi slash relay e l'agente riprende il progetto. |
| 0:34 | Terminale: `relay save` | Save where things stand | Prima di smettere, salvi a che punto sei, con una riga. |
| 0:42 | Terminale: `relay resume` | Resume days later | Giorni dopo riprendi: decisioni, task aperti e prossimo passo sono lì. |
| 0:51 | Panoramica dashboard | The same memory in a local dashboard | Trovi tutto anche in una dashboard locale. |
| 0:58 | Mascotte | And a 3D desktop companion (experimental) | E sta arrivando una piccola mascotte 3D. |
| 1:03 | Chiusura | github.com/danielemartelli954-blip/relay | Relay è open source. Provalo. |

## Video B: tutorial completo

| Tempo | Capitolo | Cosa si vede | Voce |
|---|---|---|---|
| 0:00 | 1. Che cos'è Relay | Titolo, le tre azioni | Relay è una memoria locale per un progetto di codice. Fa tre cose: riprendere, salvare e passare il lavoro. |
| 0:29 | | Scheda privacy | Non ha un'AI propria e non invia nulla. Le note restano in una cartella `.relay` dentro il progetto. |
| 0:45 | 2. Installazione | Comandi da scrivere | Serve Python 3.11 o più recente. Scarica `install.py`, eseguilo, apri un nuovo terminale e controlla con `relay doctor`. |
| 1:10 | 3. Inizializzazione | `relay init` | Entra nel progetto e lancia `relay init`, una volta sola. |
| 1:34 | 4. La CLI | `relay fact`, `relay brief` | Un fatto punta alle righe da cui viene: se cambiano, Relay ti chiede di ricontrollarlo. `relay brief` è la prima cosa che legge un agente. |
| 2:20 | 5. Claude Code | Sessione vera con `/relay`, i tre comandi | `/relay` per riprendere, `/relay save` per salvare, `/relay handoff` per passare il lavoro. La skill usa la stessa CLI che hai appena visto. |
| 3:12 | 6. Codex | Comandi da scrivere, con l'avvertenza | Per Codex la stessa skill si chiama `$relay`. Non è ancora stata provata in una sessione Codex vera. |
| 3:34 | 7. Resume, save, handoff | `relay save`, `relay resume`, `relay share`, `relay check` | Salvi con una riga e il prossimo passo. Resume te lo ridà. Share scrive il passaggio di consegne; chi lo riceve lo controlla sul proprio codice. |
| 5:04 | 8. Dashboard | Panoramica, task, handoff | `relay dashboard` apre una pagina locale: prossimo passo, task, decisioni e passaggi di consegne. |
| 5:47 | 9. La mascotte 3D | Immagine della mascotte | Una mascotte da desktop che reagisce agli eventi di Relay. Sperimentale, per ora solo su Windows 11, non rilasciata. Relay funziona del tutto senza. |
| 6:09 | 10. Aiuto | Documentazione e supporto | Le guide sono in `docs/`, in quattro lingue. Qualcosa non va? `relay doctor`, poi `relay support`. |
| 6:29 | Chiusura | Indirizzo del repository | Riprendi, salva, passa il lavoro. Questo è Relay. |

## Per registrare una versione dal vivo

- 1920x1080, 30 fps, un monitor, notifiche spente. Con OBS Studio basta una sorgente Cattura schermo o Cattura finestra.
- Usa un progetto usa e getta (i video usano un "bookshop" di quattro file). Mai un progetto reale, la tua cartella utente o il token nella barra degli indirizzi della dashboard.
- Font del terminale 20-24 px, 100 colonne, tema scuro. Prompt corto, così il tuo nome utente non compare.
- Scrivi il comando, premi Invio e resta fermo due secondi più del tempo che serve a leggere l'output.
- Una ripresa per capitolo. Per la dashboard nascondi la barra degli indirizzi (F11): contiene il token di accesso.
- Registra Codex solo se gira davvero. Fino ad allora resta la dicitura "non verificato".

## Montaggio

- Taglia sull'Invio; stacchi netti tra le inquadrature del terminale e dissolvenza di 300 ms tra i capitoli. Nessun altro effetto.
- Zoom al 130% sulla riga che conta (in `relay resume` è la riga `next`).
- Testi in sovrimpressione: in basso al centro, una riga, massimo otto parole, il verbo nel ciano del marchio `#22D3EE`.
- Musica facoltativa e bassa (sotto -24 LUFS), con licenza verificata prima di pubblicare.
- Non imprimere i sottotitoli: pubblica i file `.srt`. Se riregistri, risincronizzali.
