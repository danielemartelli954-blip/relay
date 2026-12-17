# Codex

> Traduction de [CODEX.md](../CODEX.md). En cas de différence, le texte anglais fait foi.

**Non testé dans un vrai Codex.** Ce qui existe :

```
relay codex-skill                    # aperçu
relay codex-skill --write            # ~/.agents/skills/project-relay/
relay codex-skill --write --project  # ./.agents/skills/project-relay/
relay agents-md                      # aperçu d'un bloc AGENTS.md ; --write l'ajoute
```

L'emplacement suit la [documentation des skills](https://developers.openai.com/codex/skills) d'OpenAI. Redémarrez Codex, puis demandez-lui d'utiliser `$project-relay`.
Relay n'a pas de hooks de session automatiques pour Codex. Pour la coordination, la skill demande à Codex de lancer `relay session start --provider codex`, de signaler son statut et de terminer la session ; s'il ne le fait pas, Relay l'affiche comme stale (sans signal), puis unknown (inconnue). Si vous l'essayez, ouvrez une issue avec ce qui s'est passé.
