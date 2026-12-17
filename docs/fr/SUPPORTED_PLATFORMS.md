# Plateformes prises en charge et compatibilité

> Traduction de [SUPPORTED_PLATFORMS.md](../SUPPORTED_PLATFORMS.md). En cas de différence, le texte anglais fait foi.

Chaque ligne dit comment on le sait. **Testé** signifie une vraie exécution du flux de travail sur cette plateforme pendant le travail de cette version
(précisée ci-dessous). **CI** signifie que les tests automatiques y tournent à chaque push, mais que personne n'y a utilisé Relay à la main.
**Pris en charge** signifie que cela devrait fonctionner et que c'est couvert par des tests qui ne dépendent pas de la plateforme. **Expérimental** signifie
que cela fonctionne dans nos essais mais présente des lacunes connues. **Non vérifié** signifie que personne ne l'a lancé. Rien n'est indiqué comme pris en charge
sans l'une de ces preuves.

État au 2026-12-16, Relay 0.4.0 plus les changements non publiés de CHANGELOG.md.

## Systèmes d'exploitation et Python

| Plateforme | Installation (install.py, pipx, uv) | Suite de tests | Utilisé à la main | Statut |
|---|---|---|---|---|
| Windows 11, Python 3.13 | CI et à la main | CI (3.11, 3.13) et en local | oui : chaque flux ci-dessous, vraies sessions Claude Code | **Testé** |
| Windows, Python 3.11 | CI | CI | non | Pris en charge |
| macOS 15 (runner Intel), Python 3.11 / 3.13 | CI | CI | non | CI seulement |
| macOS sur Apple silicon | non | non (pas dans la CI) | non | Non vérifié |
| Ubuntu (runner le plus récent), Python 3.11 / 3.13 | CI | CI | non | CI seulement |
| Autres distributions Linux, Alpine (musl) | non | non | non | Non vérifié ; les paquets tree-sitter peuvent demander un compilateur |
| Python 3.10 ou plus ancien | refusé par install.py avec une explication | s.o. | s.o. | Non pris en charge |
| Python 3.14 | non | non | non | Non vérifié |

## Agents

| Intégration | Preuves | Statut |
|---|---|---|
| Plugin Claude Code (hooks : SessionStart, UserPromptSubmit, Stop, PreCompact, SessionEnd) | Vraies sessions headless de Claude Code 2.1.334 sous Windows : reprise, sauvegarde, deux sessions actives sur un même fichier, `/compact` et reprise ([BENCHMARK.md](../BENCHMARK.md)) | **Testé** sous Windows |
| Skill Claude Code (`/relay`) | Mêmes essais : la skill a été chargée et suivie pour reprendre et sauvegarder | **Testé** sous Windows |
| Hook Notification de Claude Code (demande de permission) | Ne se déclenche pas en mode headless ; couvert seulement par des données simulées dans les tests | Non vérifié |
| Hook PreToolUse de Claude Code (politique strict) | Données simulées dans les tests seulement | Expérimental |
| Skill Codex et bloc AGENTS.md | Installés et prévisualisés par des commandes et des tests ; jamais lancés dans une vraie session Codex | **Non vérifié** |
| Autres agents (adaptateurs dans examples/adapters) | Exemples avec tests sur données simulées | Expérimental |

## Dépôts et projets

Toutes les lignes ci-dessous sont couvertes par `tests/test_release_lab.py`, qui construit le projet et pilote la vraie ligne de commande ; elles tournent en CI sur les trois systèmes.

| Cas | Ce qui est vérifié | Statut |
|---|---|---|
| Dépôt Git | init, update, faits mis en doute quand le code change | Pris en charge |
| Dossier sans Git | même flux, historique tiré des instantanés de Relay | Pris en charge |
| Changement de branche | les faits mis en doute sur une branche redeviennent valides au retour | Pris en charge |
| Worktrees Git liés | chaque worktree garde sa propre mémoire ; la coordination est partagée | Pris en charge |
| Monorepo avec paquets imbriqués (TS, Python, Go) | init, imports suivis entre paquets | Pris en charge |
| Arbre synthétique de 1 500 fichiers ; copie de 2 316 fichiers de la bibliothèque standard Python (mesurée) | init et update ; temps dans [BENCHMARK.md](../BENCHMARK.md) | Pris en charge |
| Unicode et espaces dans les noms de dossiers et de fichiers | avec et sans git | Pris en charge |
| Noms de fichiers de 120 caractères | | Pris en charge ; les chemins Windows de plus de 260 caractères ne sont pas testés |
| Fichiers de plus de 500 Ko et fichiers binaires | ignorés, jamais bloquants | Pris en charge |
| Fichiers de secrets (.env, clés, identifiants) | jamais lus ni stockés | Pris en charge (d'après le nom de fichier ; pas d'analyse du contenu) |
| Liens symboliques sortant du projet | non suivis | Pris en charge : testé en CI sur les trois systèmes (en local sous Windows, le test est ignoré sans le droit de créer des liens symboliques) |
| Plusieurs processus relay en même temps | 12 écritures simultanées, rien de perdu | Pris en charge |
| Écriture interrompue, base de données endommagée | annulée ; dommage signalé ; la restauration garde la copie endommagée | Pris en charge |
| Lecteurs réseau, dossiers synchronisés dans le cloud (OneDrive, Dropbox) | le verrouillage SQLite y est peu fiable | Non vérifié ; à éviter |

## Composants

| Composant | Livré dans | Nécessite | Statut |
|---|---|---|---|
| Cœur de Relay (CLI, mémoire, passations, preflight, coordination) | le paquet `project-relay` | Python 3.11+, git facultatif | Alpha, testé |
| Tableau de bord (`relay dashboard`) | le même paquet ; serveur HTTP de la bibliothèque standard, aucune dépendance en plus | un navigateur ; pas de compte, pas de réseau | Alpha, couvert par des tests unitaires, d'API et en navigateur headless |
| Plugin et skill Claude Code | ce dépôt (`hooks/`, `skills/`, `.claude-plugin/`) | Claude Code | Alpha, testé sous Windows |
| Skill Codex | le paquet (`relay codex-skill`) | Codex | Non vérifié |
| Companion (mascotte de bureau) | un projet séparé, pas dans ce paquet | rien dans le cœur de Relay n'en dépend | Non audité ici |
