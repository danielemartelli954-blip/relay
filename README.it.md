<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/relay-logo-dark.svg">
    <img alt="Relay" src="assets/branding/relay-logo-light.svg" width="236">
  </picture>
</p>

<h3 align="center">Riparti da dove si era fermata l'ultima sessione AI.</h3>

<p align="center"><a href="README.md">English</a> · <b>Italiano</b> · <a href="README.fr.md">Français</a> · <a href="README.es.md">Español</a></p>

<p align="center">Relay è una memoria locale del progetto per Claude Code, Codex e il tuo terminale.<br>Smetti di rispiegare il progetto a ogni nuova sessione con l'AI: <b>riprendi</b>, <b>salva</b>, <b>passa il lavoro</b>.</p>

<p align="center">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-22D3EE">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3B82F6">
  <img alt="Local, no AI API" src="https://img.shields.io/badge/local-no%20AI%20API-64748B">
  <img alt="Status: alpha" src="https://img.shields.io/badge/status-alpha-F2B45A">
</p>

<p align="center"><img alt="relay init, save, resume, share" src="assets/demo/relay-demo.gif" width="800"><br><sub>Output reale dei comandi, da un piccolo progetto demo: salvare, riprendere, passare le consegne, e un compito passato a un altro strumento AI.</sub></p>

> Traduzione di [README.md](README.md), che resta il riferimento.

## Tre cose da ricordare

| | Claude Code | Terminal | Cosa ottieni |
|---|---|---|---|
| **Resume** | `/relay` | `relay resume` | dove si era fermato il lavoro, decisioni, task aperti, prossimo passo |
| **Save** | `/relay save` | `relay save "Cart done" --next "Add tests"` | cosa è cambiato e a che punto sei, pronto per la prossima volta |
| **Handoff** | `/relay handoff` | `relay share` | un file per un'altra sessione, un altro agente o un'altra persona |

L'uso quotidiano è tutto qui. Il resto è facoltativo.

## Che cos'è Relay?

Uno strumento a riga di comando che tiene le note di un progetto di codice in una cartella `.relay/` al suo interno: cosa è cambiato, cosa è stato deciso e perché, cosa non ha funzionato, cosa resta da fare. Il tuo agente AI le legge a inizio sessione e le aggiorna alla fine.

## Perché dovrei usarlo?

Per chi lavora a un progetto in tante sessioni con un agente AI, o lo passa tra agenti e persone.

- Le note puntano al codice da cui vengono. Se quel codice cambia, Relay le marca **da ricontrollare** invece di ripetere qualcosa che forse non è più vero.
- Una nuova sessione parte da un riassunto breve, senza rileggere il codice e senza richiederti tutto.
- Le decisioni conservano il motivo, così l'agente successivo sa di non disfarle.
- Puoi cambiare agente, o passare il lavoro a un collega, con un file.

## Come funziona?

<p align="center"><img alt="Relay architecture" src="assets/diagrams/architecture.svg" width="620"></p>

Relay non ha un'AI propria. Confronta gli hash dei file e tiene un piccolo database SQLite; il ragionamento lo fa il tuo agente, che chiama il comando `relay`. Nessun account, nessun server, nessuna rete.

## Come lo installo?

Serve Python 3.11 o più recente. Git è facoltativo. Relay non è ancora su PyPI.

| | Windows (PowerShell) | macOS / Linux |
|---|---|---|
| 1. Scarica l'installer | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` |
| 2. Installa | `py install.py --add-to-path` | `python3 install.py --add-to-path` |
| 3. Controlla, in un nuovo terminale | `relay doctor` | `relay doctor` |

Poi, dentro il tuo progetto:

```
relay init
relay save "First look done" --next "Fix the login test"
relay resume
```

Non servono diritti di amministratore. pipx, uv, aggiornamento, disinstallazione e problemi noti: [docs/it/INSTALLATION.md](docs/it/INSTALLATION.md). Guida da cinque minuti: [docs/it/QUICKSTART.md](docs/it/QUICKSTART.md).

## Come lo uso con Claude Code?

Prima installa Relay (sopra): il plugin usa il comando `relay`, non lo installa. Poi scrivi queste due righe in Claude Code:

```
/plugin marketplace add danielemartelli954-blip/relay
/plugin install relay@relay
```

Poi scrivi `/relay`, oppure di' "riprendiamo". `/relay save` e `/relay handoff` fanno le altre due cose. A inizio sessione l'agente riceve da solo un riassunto breve (l'ultimo salvataggio, il prossimo passo, i task aperti, le note da ricontrollare); il salvataggio avviene quando tu o l'agente eseguite save. Provato in sessioni vere di Claude Code su Windows (2.1.334 per il plugin, 2.1.352 per la Work Exchange via MCP). [Dettagli](docs/it/CLAUDE_CODE.md)

## Come lo uso con Codex?

La stessa skill, nel formato delle skill di OpenAI. Questo la scrive in `~/.agents/skills/relay/`:

```
relay codex-skill --write
```

Riavvia Codex, poi scrivi `$relay` o scegli la skill da `/skills`. Stessa CLI e stessa memoria di Claude Code.

> **Non ancora verificato.** La skill segue la documentazione di OpenAI, ma non è stata eseguita in una sessione Codex vera. Se la provi, [raccontaci com'è andata](https://github.com/danielemartelli954-blip/relay/issues). [Dettagli](docs/it/CODEX.md)

## Passare il lavoro tra strumenti AI (Work Exchange)

**Relay collega gli strumenti AI che già usi, così il lavoro passa dall'uno all'altro senza perdere il contesto.** Pensi in ChatGPT, costruisci in Claude Code, fai revisionare a Codex: una specifica, un compito o una revisione viaggia come **pacchetto di lavoro**, con obiettivo, criteri di accettazione e permessi, e torna come **risultato** che mostra cosa l'agente dice di aver fatto *e* quali file sono cambiati davvero.

```
relay work paste --project . --to claude_code    # una specifica copiata da ChatGPT
relay work open <id>                             # la approvi; una riga da dare a Claude Code
relay work show <id>                             # il risultato e i file cambiati davvero
relay work accept <id>                           # oppure: relay work rework <id> --corrections "..."
```

Solo una persona approva un pacchetto (al terminale o con il pulsante Approve della dashboard) e solo una persona ne accetta il risultato: il server MCP non ha strumenti per farlo. Il testo copiato da una chat resta marcato come dato importato, mai come tue istruzioni. Nessuna AI decide, niente lascia il computer.

| Strumento | Come si collega | Verificato |
|---|---|---|
| Claude Code | MCP (`relay mcp`), CLI, skill | **sì**, in una sessione vera |
| Codex, Gemini CLI, Cursor, Windsurf | MCP (`relay work connect <tool>`) | configurato dalla loro documentazione, non ancora provato |
| ChatGPT, Claude, Gemini, Perplexity (web) | estensione "Send to Relay", o copia e incolla | lato host provato; l'estensione non ancora in un browser vero |

<p align="center"><img alt="La pagina Work between tools della dashboard" src="assets/screenshots/dashboard-work-dark.png" width="800"></p>

[Primo pacchetto di lavoro](docs/guides/FIRST_WORK_PACKAGE.md) · [Come funziona](docs/architecture/WORK_EXCHANGE.md) · [Cosa è verificato](docs/testing/COMPATIBILITY_MATRIX.md) (in inglese)

## Com'è la dashboard?

`relay dashboard` apre la stessa memoria nel browser, solo su `127.0.0.1`: prossimo passo, task, decisioni, passaggi di consegne e cosa richiede la tua attenzione. L'interfaccia è in inglese. [Dettagli](docs/it/DASHBOARD.md)

<p align="center"><img alt="Relay dashboard" src="assets/screenshots/dashboard-overview-dark.png" width="800"></p>

<details><summary>Altri screenshot: tema chiaro, task, handoff, terminale</summary>

![Where things stand, tema chiaro](assets/screenshots/dashboard-overview-light.png)
![Tasks](assets/screenshots/dashboard-tasks-dark.png)
![Handoffs](assets/screenshots/dashboard-handoffs-dark.png)
![relay resume](assets/screenshots/cli-resume.png)
![relay save](assets/screenshots/cli-save.png)
![relay check](assets/screenshots/cli-handoff.png)

</details>

## La mascotte 3D e il tutor (sperimentali)

<img alt="Relay companion" src="assets/screenshots/mascot.png" width="150" align="right">

Un piccolo robot che sta sul desktop e reagisce a ciò che succede nel progetto: una sessione che parte, un salvataggio, un passaggio di consegne, un controllo fallito. Relay non ne ha bisogno.

È **sperimentale**. Il sorgente è in [`companion-desktop/`](companion-desktop/) (Tauri e Three.js) e non c'è un download pronto: lo compili tu, con Node.js e Rust. È stata provata solo su Windows 11 e il binario non è stato ricompilato per questa versione. I comandi `relay companion` arrivano con Relay e funzionano senza l'app: un tetto ai permessi che solo tu puoi alzare, un registro, un interruttore di stop e una pagina **Companion** nella dashboard.

**Il tutor** (`relay companion tutor ask "..."`) non ha un modello AI suo e decide con regole fisse. Risponde da solo solo dove Relay sa davvero: un corso Python integrato, con esercizi, e i messaggi d'errore comuni. Per il resto dice che serve un provider AI dichiarato da *te*, mostra cosa verrebbe inviato e non invia nulla finché non approvi. I testi sono **solo in italiano** per ora; le risposte di un provider AI vero attraverso il tutor non sono ancora state provate. [Tutor](docs/RELAY_COMPANION_TUTOR.md) · [Sicurezza](docs/COMPANION_SECURITY.md)

<br clear="right">

## Cosa funziona oggi

| Parte | Stato | Come è stato controllato |
|---|---|---|
| Memoria del progetto: save, resume, handoff, decisioni, task | stabile per l'uso quotidiano | test automatici su Windows, macOS e Linux; uso a mano su Windows |
| Dashboard | stabile | test automatici, uno dei quali apre ogni pagina in un browser vero |
| Work Exchange: pacchetti, approvazione, risultati | nuova, testata | test automatici; un giro completo con una sessione Claude Code vera |
| Server MCP (`relay mcp`) | Claude Code **verificato**; Codex, Gemini CLI, Cursor, Windsurf **non verificati** | sessione vera di Claude Code 2.1.352 |
| Estensione "Send to Relay" | lato host testato | l'estensione non ancora in un browser vero |
| Mascotte desktop | sperimentale | il front end compila e passa i test; il binario non compilato per questa versione |
| Tutor | sperimentale, solo italiano | esecuzioni reali senza provider; il percorso verso un provider vero non è testato |
| Voce, screenshot e documenti come input | non disponibili | |

Cosa ha trovato l'ultima revisione completa e cosa resta aperto: [report di consolidamento](docs/consolidation/FINAL_CONSOLIDATION_REPORT.md) · [limiti noti](docs/KNOWN_LIMITATIONS.md) (in inglese).

## I miei dati restano privati?

Restano sul tuo computer. Relay non fa richieste di rete, non ha account né telemetria. Le note stanno in `.relay/`, escluse da git per impostazione predefinita. Non esegue mai il codice del tuo progetto e non fa mai commit o push.

Salta i file che di solito contengono segreti, ma non è un secret scanner: leggi un handoff prima di condividerlo. Il tuo agente AI ha la sua policy sui dati. [Privacy](docs/it/PRIVACY.md) · [Audit di sicurezza](docs/SECURITY_AUDIT.md)

## Video

<p align="center"><a href="assets/demo/short-demo.mp4"><img alt="Video" src="assets/demo/video-thumbnail.png" width="420"></a></p>

[Demo breve](assets/demo/short-demo.mp4) (2:00) · [Tutorial completo](assets/demo/full-walkthrough.mp4) (5:10). Muti, in inglese, montati da output reale di Relay 0.6.0 su un progetto demo e da screenshot veri della dashboard; mostrano anche la Work Exchange e il tutor. Il lato dell'agente (via MCP) è descritto, non filmato. [Script e sottotitoli](assets/demo/narration-it.md), in italiano e inglese.

## Domande frequenti

**Relay è un modello AI o un chatbot?** No. È uno strumento da riga di comando con un database locale. A ragionare è il tuo agente.

**Sostituisce Claude Code o Codex?** No. Lavora accanto a loro e gli dà degli appunti da cui partire.

**Con Relay il contesto non si perde più?** No. Conserva ciò che salvi tu o l'agente. Quello che nessuno registra si perde comunque.

**Fa risparmiare token?** Non l'abbiamo misurato, quindi non lo promettiamo.

**Ho clonato un progetto che contiene già una cartella `.relay/`.** Relay non la legge finché non lo decidi tu, perché quegli appunti li ha scritti qualcun altro. Se ti fidi, esegui `relay init --trust`.

**Che differenza c'è tra `relay share` e `relay handoff`?** `share` scrive `.relay/handoff.link`, il file che leggono un'altra sessione, un altro agente o `relay check`. `handoff` scrive una copia Markdown per una persona e aggiorna lo stesso file `.link`. Per passare il lavoro vanno bene entrambi.

**Su quali sistemi?** Python 3.11+. Sviluppato e provato a mano su Windows 11; macOS e Linux girano in CI. Dettagli: [piattaforme supportate](docs/it/SUPPORTED_PLATFORMS.md).

## Per andare oltre

| Vuoi | Comando | Leggi |
|---|---|---|
| Sapere perché c'è una riga | `relay why file:line` | [CLI](docs/it/CLI_REFERENCE.md) |
| Controllare un file prima di modificarlo | `relay preflight <file>` | [Features](docs/FEATURES.md) |
| Far lavorare più agenti su un progetto | `relay sessions` | [Coordination](docs/RELAY_COORDINATION_PROTOCOL.md) |
| Vedere chi usa codice condiviso tra progetti (sperimentale) | `relay mesh impact` | [Mesh](docs/MESH.md) |
| Tenere aggiornata la memoria da sola (sperimentale) | `relay autopilot run` | [Autopilot](docs/AUTOPILOT.md) |
| Sistemare qualcosa che non va | `relay doctor` | [Troubleshooting](docs/it/TROUBLESHOOTING.md) |

`relay --help` elenca tutti i comandi, divisi in gruppi.

## Stato del progetto

Relay è in **alpha pubblica**. È provato a mano su Windows e in CI su Windows, macOS e Linux. Cosa è verificato e cosa no: [piattaforme supportate](docs/it/SUPPORTED_PLATFORMS.md), [limiti noti](docs/it/KNOWN_LIMITATIONS.md), [audit per il rilascio](docs/PUBLIC_RELEASE_AUDIT.md), [changelog](CHANGELOG.md).

## Come posso contribuire?

Provalo su un progetto che hai già e [apri una issue](https://github.com/danielemartelli954-blip/relay/issues) con quello che ti ha confuso o che si è rotto: è la cosa più utile adesso. Per il codice vedi [CONTRIBUTING.md](CONTRIBUTING.md). Per i problemi di sicurezza vedi [SECURITY.md](docs/it/SECURITY.md).

[MIT](LICENSE)
