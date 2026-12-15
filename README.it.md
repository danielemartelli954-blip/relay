![Relay](assets/branding/relay-logo.svg)

# Non perdere il contesto. Non ripartire da zero.

Relay tiene sul tuo computer ciò che hai capito di un progetto: cosa è cambiato, cosa è stato deciso e cosa resta da fare.
La sessione successiva legge un breve riassunto invece di riscoprire tutto. Non usa API di IA e non usa la rete.

![Demo](assets/demo/relay-demo.gif)

## Avvio rapido

Non è ancora su PyPI. Serve Python 3.11 o superiore. Da una copia del repository:

```
pip install .
relay init
relay task "Cosa resta da fare" --priority high
relay update
relay resume
relay share --summary "A che punto è il progetto"
```

- **Claude Code:** skill e avvio automatico, vedi [docs/CLAUDE_CODE.md](docs/CLAUDE_CODE.md).
- **Codex:** `relay codex-skill --write`. **Mai provata in un Codex vero.**
- **Limiti:** provato solo su Windows; il risparmio di token non è dimostrato. Vedi [l'elenco completo](docs/PUBLIC_FEATURE_AUDIT.md).

## Dashboard

`relay dashboard` apre nel browser una vista locale della stessa memoria: Inbox con ciò che va ricontrollato e perché, progetti, fatti (confermabili e modificabili), decisioni e task con le loro fonti, grafo della conoscenza, mesh, attività e replay, handoff (creati, controllati, conservati e importati), lezioni e checkpoint, il preflight prima di una modifica, statistiche, diagnostica, e il contesto esatto che riceverà la prossima sessione. Ascolta solo su `127.0.0.1`. Vedi [docs/DASHBOARD.md](docs/DASHBOARD.md) (in inglese).

Altri comandi utili:

```
relay                         # a che punto è il progetto; nel terminale, un menu dei passi successivi
relay preflight shop/cart.py  # prima di modificare un file: decisioni, tentativi falliti, chi lo importa, test
relay attempt "Prezzi in float" --lesson "il totale sballava di un centesimo" --file shop/cart.py
relay checkpoint "Totali sistemati, ora le ricevute"
```

La documentazione completa è in inglese: [README](README.md).
