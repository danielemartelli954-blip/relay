# Codex

> Traducción de [CODEX.md](../CODEX.md). Si hay diferencias, vale el texto en inglés.

**No probado en un Codex real.** Lo que existe:

```
relay codex-skill                    # vista previa
relay codex-skill --write            # ~/.agents/skills/project-relay/
relay codex-skill --write --project  # ./.agents/skills/project-relay/
relay agents-md                      # vista previa de un bloque para AGENTS.md; --write lo añade
```

La ubicación sigue la [documentación de skills](https://developers.openai.com/codex/skills) de OpenAI. Reinicia Codex y pídele que use `$project-relay`.
Relay no tiene hooks de sesión automáticos para Codex. Para la coordinación, la skill pide a Codex que ejecute `relay session start --provider codex`, notifique su estado y cierre la sesión; si no lo hace, Relay la muestra como stale (sin señales) y después unknown (desconocida). Si lo pruebas, abre una issue con lo que ocurrió.
