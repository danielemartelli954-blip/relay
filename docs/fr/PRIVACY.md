# Confidentialité

> Traduction de [PRIVACY.md](../PRIVACY.md). En cas de différence, le texte anglais fait foi.

- **Réseau :** le code de Relay ne fait aucune requête. Il lance `git` uniquement pour des commandes locales en lecture seule (`ls-files`, `log`, `diff`, `rev-parse`).
- **Stockage :** `.relay/` dans le projet (ignoré par git), et une liste des chemins de projets de confiance dans `~/.relay-home/`.
- **Écritures hors de `.relay/` :** seulement à votre demande : hooks git (`--write`), `AGENTS.md` (`--write`), la skill Codex (`--write`), migrations mesh (`--write`).
- **Secrets :** `.env*` et les fichiers courants de clés et d'identifiants ne sont pas lus. Certains formats de jetons sont masqués. Ce n'est pas un détecteur de secrets.
- **Exécution :** les fichiers du projet sont lus et analysés, jamais exécutés.
- **Ce qui quitte votre ordinateur :** rien, via Relay. Ce que lit votre agent de programmation est envoyé à son fournisseur selon les conditions de ce fournisseur.
