![Relay](assets/branding/relay-logo.svg)

# Non perdere il contesto. Non ripartire da zero.

Relay tiene sul tuo computer ciò che hai capito di un progetto: cosa è cambiato, cosa è stato deciso e cosa resta da fare.
La sessione successiva legge un breve riassunto invece di riscoprire tutto. Non usa API di IA e non usa la rete.

![Demo](assets/demo/relay-demo.gif)

## Avvio rapido

Non è ancora su PyPI. Serve Python 3.11 o superiore (git non è necessario).

| | Windows (PowerShell) | macOS e Linux |
|---|---|---|
| Scarica l'installer | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` |
| Installa | `py install.py --add-to-path` | `python3 install.py --add-to-path` |
| Controlla, in un terminale nuovo | `relay doctor` | `relay doctor` |

Da una copia del repository salta la prima riga. L'installer usa pipx o uv se li hai, non chiede permessi di amministratore e, se qualcosa va storto, dice cosa fare. Tutti i problemi di installazione noti e come risolverli (in inglese): [docs/INSTALLATION.md](docs/INSTALLATION.md).

Poi, in un progetto:

```
relay init
relay task "Cosa resta da fare" --priority high
relay update
relay resume
relay share --summary "A che punto è il progetto"
```

- **Claude Code:** skill e avvio automatico, vedi [docs/CLAUDE_CODE.md](docs/CLAUDE_CODE.md).
- **Codex:** `relay codex-skill --write`. **Mai provata in un Codex vero.**
- **Limiti:** usato a mano solo su Windows; i test automatici girano anche su Linux e macOS. Il risparmio di token non è dimostrato. Vedi [l'elenco completo](docs/PUBLIC_FEATURE_AUDIT.md), [piattaforme supportate](docs/SUPPORTED_PLATFORMS.md), [limiti noti](docs/KNOWN_LIMITATIONS.md) e [test con agenti reali](docs/REAL_AGENT_TEST_RESULTS.md) (in inglese).

## Dashboard

`relay dashboard` apre nel browser una vista locale della stessa memoria. La pagina **Guide** spiega passo per passo tutta la skill (cosa dire all'agente e quali comandi esegue) e mostra i progressi del progetto letti dai suoi dati reali. Contiene anche: Inbox con ciò che va ricontrollato e perché, progetti, fatti (confermabili e modificabili), decisioni e task con le loro fonti, grafo della conoscenza, mesh, attività e replay, handoff (creati, controllati, conservati e importati), lezioni e checkpoint, il preflight prima di una modifica, statistiche, diagnostica, e il contesto esatto che riceverà la prossima sessione. Ascolta solo su `127.0.0.1`. Vedi [docs/DASHBOARD.md](docs/DASHBOARD.md) (in inglese).

Altri comandi utili:

```
relay                         # a che punto è il progetto; nel terminale, un menu dei passi successivi
relay preflight shop/cart.py  # prima di modificare un file: decisioni, tentativi falliti, chi lo importa, test
relay attempt "Prezzi in float" --lesson "il totale sballava di un centesimo" --file shop/cart.py
relay save "Totali sistemati, ora le ricevute"
```

Tre azioni coprono quasi tutto: **riprendere** (`relay resume`), **salvare** (`relay save "..."`) e **passare il lavoro** (`relay share --summary "..."`). I comandi funzionano da qualunque cartella dentro il progetto. `relay --help` elenca gli altri, divisi in gruppi.

## Più sessioni sullo stesso progetto

Più agenti IA, un solo stato del progetto. Ogni sessione (Claude Code, Codex, uno script o una persona) dichiara il suo compito e i file che toccherà; Relay mostra chi lavora su cosa e avvisa delle sovrapposizioni (stesso file, cartelle annidate, glob, import diretti, risorse condivise), con le evidenze e un suggerimento. Di default non blocca nessun file.

Lo stato di una sessione viene solo dagli eventi ricevuti: una sessione che tace è "stale" e poi "unknown", mai "finita". Funziona anche con i worktree git, che condividono lo stesso registro.

```
relay session start --provider codex --task "Scadenza in /me" --scope api/users.py
relay preflight --session <id> --task "Scadenza in /me" --scope api/users.py  # sovrapposizioni con le altre sessioni
relay claim api/users.py --session <id> --reason "usa refresh()"
relay sessions                # chi lavora su cosa, e dove si sovrappone
relay recover                 # dopo un crash o una compattazione: cosa si sa, cosa è cambiato, cosa è incerto
relay demo coordination       # due sessioni simulate su un progetto sintetico
```

- **Claude Code:** gli hook registrano la sessione, ne seguono lo stato (attiva, inattiva, in attesa di approvazione) e salvano un checkpoint prima della compattazione. Sono stati eseguiti in sessioni reali di Claude Code 2.1.334 (modalità headless); l'hook per l'attesa di approvazione non è verificato.
- **Codex:** solo tramite la skill e la riga di comando; **non verificato**.
- `relay recover` ricostruisce il quadro dai dati di Relay e dai file attuali: non è la conversazione precedente.
- Nella dashboard, la pagina Sessions mostra sessioni, claim, conflitti e registro degli eventi.

Dettagli (in inglese): [protocollo](docs/RELAY_COORDINATION_PROTOCOL.md) · [cosa supporta ogni agente](docs/AGENT_CAPABILITIES.md)

La documentazione completa è in inglese: [README](README.md).
