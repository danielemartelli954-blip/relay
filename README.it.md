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
- **Limiti:** i test automatici passano su Windows, macOS e Linux, ma l'uso reale è stato provato solo su Windows; il risparmio di token non è dimostrato. Vedi [l'elenco completo](docs/PUBLIC_FEATURE_AUDIT.md).

La documentazione completa è in inglese: [README](README.md).
