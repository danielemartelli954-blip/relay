<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/relay-logo-dark.svg">
    <img alt="Relay" src="assets/branding/relay-logo-light.svg" width="236">
  </picture>
</p>

<h3 align="center">Non perdere mai il contesto. Non ripartire mai da zero.</h3>

<p align="center"><a href="README.md">English</a> · <b>Italiano</b> · <a href="README.fr.md">Français</a> · <a href="README.es.md">Español</a></p>

<p align="center">Relay conserva sul tuo computer quello che hai capito di un progetto: cosa è cambiato, cosa è stato deciso e cosa resta da fare.<br>
La prossima sessione con il tuo assistente di programmazione legge un breve riassunto invece di riscoprire tutto.</p>

<p align="center">
  <img alt="Licenza: MIT" src="https://img.shields.io/badge/license-MIT-22D3EE">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3B82F6">
  <img alt="Locale, nessuna API di IA" src="https://img.shields.io/badge/local-no%20AI%20API-64748B">
  <img alt="Stato: pre-release" src="https://img.shields.io/badge/status-pre--release-F2B45A">
</p>

> Traduzione del [README in inglese](README.md), che resta il riferimento: se i due testi non coincidono, vale quello inglese.

<p align="center"><a href="#installazione"><b>Inizia</b></a> · <a href="assets/demo/short-demo.mp4"><b>Guarda la demo</b></a> · <a href="docs/it/CLI_REFERENCE.md"><b>Riferimento dei comandi</b></a></p>

```
py install.py --add-to-path        # Windows   (python3 install.py --add-to-path su macOS e Linux)
relay init                         # nel tuo progetto, da un nuovo terminale
```

<p align="center"><img alt="Relay registra un progetto, elenca le modifiche e scrive un riassunto per la sessione successiva" src="assets/demo/relay-demo.gif" width="800"><br>
<sub>Inizializza una volta. Segui le modifiche. Riprendi dopo. Output reale dei comandi, su un piccolo progetto dimostrativo.</sub></p>

<p align="center"><a href="assets/demo/short-demo.mp4"><img alt="Guarda la demo di un minuto" src="assets/demo/video-thumbnail.png" width="420"></a><br>
<sub><a href="assets/demo/short-demo.mp4">Demo di un minuto</a> · <a href="assets/demo/full-walkthrough.mp4">Panoramica completa: tutti i comandi</a> (animata, con musica, senza voce; in inglese)</sub></p>

## Il problema

Apri una nuova sessione e spieghi di nuovo il progetto. I file vengono riletti. Il motivo di una scelta è andato perso,
e con lui il punto in cui il lavoro si era fermato. Passare il lavoro a un collega o a un altro agente vuol dire riscrivere tutto a mano.

| Senza Relay | Con Relay |
|---|---|
| Rispieghi il progetto | `relay resume` mostra dove il lavoro si era fermato |
| Perdi il punto in cui eri | `relay save "..."` registra cosa è cambiato e a che punto sei |
| Indovini cosa è cambiato | `relay update` elenca le modifiche |
| Le decisioni restano in vecchie chat | `relay why file:riga` mostra il motivo registrato |
| Scrivi i passaggi di consegne a mano | `relay share` ne scrive uno e `relay check` lo verifica |

Relay non elimina la necessità di leggere il codice. Riduce il tempo passato a rileggere le stesse cose.

## Come funziona

<p align="center"><img alt="Il motore di Relay legge il progetto sul tuo computer e salva lo stato in .relay; il tuo agente usa la riga di comando" src="assets/diagrams/architecture.svg" width="620"></p>

Il motore gira in locale e confronta l'impronta (hash) del contenuto dei file. Non contiene nessuna IA: è il tuo agente a ragionare e a registrare ciò che impara.
Quando cambia il file da cui viene una nota, la nota viene segnata **CHECK AGAIN** (da ricontrollare) finché qualcuno non la conferma.

## Funzioni

**Memoria del progetto**: `init` `update` `fact` `confirm` `decision` `task` `block` `done` `drop`
Le note conservano il file da cui vengono. Un task chiuso senza `--tested` viene registrato come non verificato. Una decisione può sostituirne una precedente.

**Continuità tra sessioni**: `resume` `save` `brief` `share` `handoff` `export` `check`
Un unico file piccolo, `.relay/handoff.link` ([formato aperto](docs/FORMAT.md), in inglese), che chi lo riceve verifica sul proprio codice.

**Domande sul codice**: `why` `impact` `drift` `verify` `search`
`why` non inventa mai un motivo. `impact` segue gli import statici in Python, JavaScript, TypeScript, Go, Rust e Java.

**Più progetti**: `mesh init` `mesh impact` `mesh migrate`
Mostra chi usa ciò che hai cambiato (Python e JavaScript/TypeScript). Le migrazioni si vedono in anteprima e si applicano solo con `--write`. [Dettagli](docs/MESH.md) (in inglese)

**Autopilot**: `autopilot run` `autopilot install-hooks`
Tiene aggiornato lo stato. Nessuna IA, nessuna rete, nessun test eseguito. [Dettagli](docs/AUTOPILOT.md) (in inglese)

**Panoramica e manutenzione**: `digest` `history` `status` `stats` `benchmark` `doctor` `backup` `restore`

**Più sessioni insieme**: `sessions` `session` `claim` `release` `conflicts` `recover` `proof` `event`
Più agenti di IA, un unico stato del progetto condiviso. Ogni sessione dichiara il suo compito e i file su cui lavora; Relay mostra chi lavora su cosa,
avvisa quando file, import o risorse condivise si sovrappongono, con le prove, e per impostazione predefinita non blocca mai i file.
Lo stato viene solo dagli eventi segnalati: una sessione silenziosa è "stale" (senza segnali), non "finita". [Protocollo](docs/RELAY_COORDINATION_PROTOCOL.md) · [Cosa supporta ogni agente](docs/AGENT_CAPABILITIES.md) (in inglese)

<details><summary>Altre schermate</summary>

![Primo audit](assets/screenshots/initial-audit.png)
![Handoff, controllo e ripresa](assets/screenshots/handoff.png)
![Impatto tra progetti](assets/screenshots/mesh-impact.png)
![Digest](assets/screenshots/project-digest.png)

</details>

## Installazione

Relay **non è ancora su PyPI**. Serve Python 3.11 o più recente; git è facoltativo.

| | Windows (PowerShell) | macOS e Linux |
|---|---|---|
| Scarica l'installer | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` |
| Installa | `py install.py --add-to-path` | `python3 install.py --add-to-path` |
| Controlla, in un nuovo terminale | `relay doctor` | `relay doctor` |

Se hai una copia di questo repository, salta la prima riga. L'installer usa pipx o uv se li hai, non chiede mai i diritti di amministratore
e spiega cosa fare quando qualcosa non va. Tutti i problemi di installazione noti con la soluzione, i comandi per pipx e uv, aggiornamento e disinstallazione:
[docs/it/INSTALLATION.md](docs/it/INSTALLATION.md).

## Avvio rapido

```
relay init                 # registra il progetto
relay task "Handle unknown items" --priority high
relay save "Cart done"     # dopo un po' di lavoro: cosa è cambiato e a che punto sei
relay resume               # sessione successiva: dove eravamo
relay share --summary "Where the project stands"
```

Guida di cinque minuti: [docs/it/QUICKSTART.md](docs/it/QUICKSTART.md).

## Dashboard

`relay dashboard` apre una vista web locale della stessa memoria. Ascolta solo su `127.0.0.1`, con un token diverso a ogni avvio, e non carica nulla da internet. Vedi [docs/it/DASHBOARD.md](docs/it/DASHBOARD.md).

- **Relay Inbox:** ciò che richiede una persona, ognuno con il motivo: fatti cambiati o non verificati, decisioni il cui codice è cambiato, conflitti, task bloccati o non controllati, aggiornamenti automatici falliti, handoff ricevuti, documentazione non allineata su richiesta.
- **Memory, Tasks, Decisions:** con fonti e prove; conferma, modifica o ritira i fatti; chiudi, blocca o abbandona i task.
- **Knowledge graph e Mesh:** la memoria collegata ai file, e quale progetto usa quale.
- **Lessons e preflight:** cosa è già stato tentato, i checkpoint e cosa sapere prima di modificare un file.
- **Sessions:** sessioni attive e terminate con compito, file, claim e stato reale, conflitti con le prove e registro della coordinazione; rilascia un claim, segna un conflitto come gestito o una sessione come terminata.
- **Guide:** ogni parte della skill di Relay passo per passo, cosa dire all'agente e quali comandi esegue, con i progressi di questo progetto letti dai suoi dati.
- **Context Inspector, Handoffs, Replay, Insights, System:** il prossimo riassunto esatto, handoff da creare, controllare, conservare e importare, la storia registrata passo per passo, conteggi onesti e `relay doctor` con le integrazioni.

L'interfaccia della dashboard e i messaggi dei comandi sono in inglese.

Prima di una modifica e tra una sessione e l'altra:

```
relay                         # a che punto è il progetto; nel terminale, un menu dei passi successivi
relay preflight shop/cart.py  # decisioni, tentativi falliti, chi importa il file e quali test
relay attempt "Prices as floats" --lesson "totals drifted by a cent" --file shop/cart.py
relay save "Totals settled, receipts next"
```

Tre azioni coprono quasi tutte le giornate: **riprendere** (`relay resume`), **salvare** (`relay save "..."`) e **passare il lavoro** (`relay share --summary "..."`). I comandi funzionano da qualsiasi cartella dentro un progetto che hai inizializzato su questo computer. `relay --help` elenca gli altri, divisi in gruppi.

Con più di una sessione sul progetto:

```
relay session start --provider codex --task "Show expiry in /me" --scope api/users.py
relay preflight --session <id> --task "Show expiry in /me" --scope api/users.py  # sovrapposizioni con altre sessioni
relay claim api/users.py --session <id> --reason "uses refresh()"
relay sessions                # chi lavora su cosa, e dove si sovrappone
relay recover                 # dopo un crash o una compattazione: cosa si sa, cosa è cambiato, cosa è incerto
relay demo coordination       # due sessioni simulate su un progetto sintetico
```

<p align="center"><img alt="Panoramica della dashboard di Relay con grafico delle attività e inbox" src="assets/screenshots/dashboard-overview-dark.png" width="800"></p>

## Agenti

| | Claude Code | Codex | Qualsiasi terminale |
|---|---|---|---|
| Comandi della CLI | Testati | Non testati | Testati su Windows |
| Skill | Testata in sessioni reali headless: riprendere, salvare, passare il lavoro | Non testata | n/d |
| Avvio e fine sessione automatici | Testati | Non disponibili | n/d |
| Coordinazione tra sessioni (stato, checkpoint prima della compattazione, claim) | Eseguita in sessioni reali headless (Claude Code 2.1.334); l'hook di attesa approvazione non è verificato | Solo tramite skill e CLI; non testata | Testata |

"Non testato" vuol dire esattamente questo: la skill per Codex si installa dove indica la documentazione di OpenAI, ma non è mai stata eseguita dentro Codex.
Dettagli: [Claude Code](docs/it/CLAUDE_CODE.md) · [Codex](docs/it/CODEX.md) · [stato di ogni funzione](docs/PUBLIC_FEATURE_AUDIT.md) (in inglese)

## Privacy

Relay non fa richieste di rete e non ha account. Lo stato resta in `.relay/`, che git ignora per impostazione predefinita.
Non esegue mai il codice del tuo progetto e non fa mai commit o push. Salta i file che di solito contengono segreti e maschera alcuni formati di token;
non è uno scanner di segreti, quindi leggi un handoff prima di condividerlo. Il tuo agente di programmazione ha una sua politica sui dati. [Dettagli](docs/it/PRIVACY.md)

## Benchmark

`relay benchmark` confronta dimensioni approssimative del testo e lo dichiara. Su un progetto minuscolo l'handoff è più grande del codice.
Una prova in una sessione reale, una esecuzione per lato, ha usato meno token in ingresso con un handoff; è troppo poco per promettere risparmi.
Numeri, avvertenze e come ripeterlo: [docs/BENCHMARK.md](docs/BENCHMARK.md) (in inglese).

## Prossimi passi

- **Fatto:** memoria, handoff, controlli, mesh, autopilot, plugin per Claude Code, dashboard, coordinazione tra sessioni.
- **Prossimo:** un test dal vivo con Codex, uso a mano su macOS e Linux, rilascio su PyPI con Trusted Publishing, un benchmark con più compiti ed esecuzioni. [Dettagli](docs/RELAY_3_ROADMAP.md) (in inglese)
- **Forse:** più linguaggi in mesh, confronto tra due handoff.

## Documentazione

In italiano: [Avvio rapido](docs/it/QUICKSTART.md) · [Installazione](docs/it/INSTALLATION.md) · [Riferimento dei comandi](docs/it/CLI_REFERENCE.md) · [Dashboard](docs/it/DASHBOARD.md) ·
[Claude Code](docs/it/CLAUDE_CODE.md) · [Codex](docs/it/CODEX.md) · [Risoluzione dei problemi](docs/it/TROUBLESHOOTING.md) · [Aggiornamento](docs/it/UPGRADING.md) ·
[Piattaforme supportate](docs/it/SUPPORTED_PLATFORMS.md) · [Limiti noti](docs/it/KNOWN_LIMITATIONS.md) · [Privacy](docs/it/PRIVACY.md) · [Sicurezza](docs/it/SECURITY.md)

In inglese: [Features](docs/FEATURES.md) · [Release audit](docs/PUBLIC_RELEASE_AUDIT.md) · [Real agent tests](docs/REAL_AGENT_TEST_RESULTS.md) · [Workflow validation](docs/USER_WORKFLOW_VALIDATION.md) · [Security audit](docs/SECURITY_AUDIT.md) · [Changelog](CHANGELOG.md)

## Contribuire

Le segnalazioni di bug da progetti reali sono la cosa più utile in questo momento. Vedi [CONTRIBUTING.md](CONTRIBUTING.md) (in inglese) e [la politica di sicurezza](docs/it/SECURITY.md).

## Licenza

[MIT](LICENSE)

---

**Provalo su un progetto che hai già.** Se ti risparmia una spiegazione, una stella aiuta altri a trovarlo; se ti intralcia, una issue aiuta ancora di più.
