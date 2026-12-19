# Claude Code

> Traduction de [CLAUDE_CODE.md](../CLAUDE_CODE.md). En cas de différence, le texte anglais fait foi.

Installez d'abord la CLI ([INSTALLATION.md](INSTALLATION.md)), puis ajoutez ce dépôt comme marketplace de plugins :

```
/plugin marketplace add danielemartelli954-blip/relay
/plugin install relay@relay
```

Vérifié : ces deux étapes installent le plugin depuis GitHub (Claude Code 2.1.334, 17 décembre 2026). Depuis une copie locale, mettez son chemin à la place du nom du dépôt.

- `/relay` ou « on reprend » : la skill lance `relay resume`. « Sauvegarde où on en est » : elle enregistre ce qui est nouveau et termine par `relay save "..."`. « Prépare une passation » : `relay share --summary "..."`.
- Début de session : un court résumé, seulement dans les projets où vous avez lancé `relay init` sur cette machine.
- Fin de session : l'état est mis à jour. Aucun des deux hooks n'appelle un modèle de lui-même.
- Coordination : les hooks enregistrent aussi la session sous le `session_id` de Claude Code, la marquent active (`UserPromptSubmit`), inactive (`Stop`) ou en attente d'approbation (`Notification`, demandes de permission), enregistrent un checkpoint avant la compaction (`PreCompact`) et affichent le résumé de reprise juste après, et terminent la session à `SessionEnd`. Les autres sessions actives et les chevauchements sont affichés au démarrage. Voir [AGENT_CAPABILITIES.md](../AGENT_CAPABILITIES.md) (en anglais).

Le plugin lance `relay hook` au début de la session, à chaque message, à chaque Stop, avant la compaction et à la fin de la session : `relay` doit donc être dans votre PATH. Sinon, Claude Code affiche une seule erreur de hook au démarrage de la session (son texte vient de votre shell) ; les autres hooks se terminent en silence, l'erreur ne se répète donc pas à chaque tour. Lancez `relay doctor` dans un terminal pour savoir pourquoi.

Si, sous Windows, vous autorisez les commandes Relay sans confirmation dans les permissions de Claude Code, autorisez les deux formes : `Bash(relay *)`
et `PowerShell(relay *)`. Là où Git Bash manque, Claude Code lance les commandes avec son outil PowerShell, et une règle pour
un outil ne couvre pas l'autre (observé en session réelle).

Hors des projets de confiance et initialisés, les hooks rendent la main tout de suite, sans charger Relay (environ 0,17 s par hook sur la machine de test). Dans un projet, chaque hook prend environ 0,7 s, surtout pour que Python charge Relay. Claude Code accorde 1,5 s à l'ensemble des hooks `SessionEnd`, donc sur un gros projet la mise à jour finale peut être interrompue : le démarrage de la session suivante, ou `relay update`, la rattrape.

Exécuté en vraies sessions headless de Claude Code 2.1.334 sous Windows : reprise, sauvegarde, deux sessions actives sur un même fichier, `/compact` avec checkpoint et résumé de reprise, `relay` absent ([BENCHMARK.md](../BENCHMARK.md), [REAL_AGENT_TEST_RESULTS.md](../REAL_AGENT_TEST_RESULTS.md), en anglais). Non vérifié en session réelle : le hook d'attente d'approbation (`Notification` ne se déclenche pas dans `claude -p`).

### Facultatif : refuser les modifications des fichiers réservés

Seulement avec `relay coordination policy strict`. Ajoutez au `.claude/settings.json` de votre projet :

```json
{ "hooks": { "PreToolUse": [ { "matcher": "Edit|Write",
  "hooks": [ { "type": "command", "command": "relay hook pre-tool-use" } ] } ] } }
```

Une modification d'un fichier qu'une autre session active dans la même copie de travail a réservé (claim) est alors refusée, avec la réservation et la façon de la libérer. Avec les autres politiques, le hook ne fait rien.
