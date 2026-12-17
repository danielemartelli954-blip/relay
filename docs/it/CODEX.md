# Codex

> Traduzione di [CODEX.md](../CODEX.md). In caso di differenze vale il testo inglese.

**Non testato in un Codex reale.** Cosa esiste:

```
relay codex-skill                    # anteprima
relay codex-skill --write            # ~/.agents/skills/project-relay/
relay codex-skill --write --project  # ./.agents/skills/project-relay/
relay agents-md                      # anteprima di un blocco per AGENTS.md; --write lo aggiunge
```

La posizione segue la [documentazione sulle skill](https://developers.openai.com/codex/skills) di OpenAI. Riavvia Codex, poi chiedigli di usare `$project-relay`.
In Relay non ci sono hook di sessione automatici per Codex. Per la coordinazione la skill chiede a Codex di eseguire `relay session start --provider codex`, di segnalare il suo stato e di chiudere la sessione; se non lo fa, Relay la mostra come stale (senza segnali) e poi unknown (sconosciuta). Se lo provi, apri una issue con quello che è successo.
