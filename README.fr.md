<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/relay-logo-dark.svg">
    <img alt="Relay" src="assets/branding/relay-logo-light.svg" width="236">
  </picture>
</p>

<h3 align="center">Ne perdez plus jamais le contexte. Ne repartez plus jamais de zéro.</h3>

<p align="center"><a href="README.md">English</a> · <a href="README.it.md">Italiano</a> · <b>Français</b> · <a href="README.es.md">Español</a></p>

<p align="center">Relay garde sur votre machine ce que vous avez appris d'un projet : ce qui a changé, ce qui a été décidé et ce qui reste à faire.<br>
Votre prochaine session avec un assistant de programmation lit un court résumé au lieu de tout redécouvrir.</p>

<p align="center">
  <img alt="Licence : MIT" src="https://img.shields.io/badge/license-MIT-22D3EE">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3B82F6">
  <img alt="Local, sans API d'IA" src="https://img.shields.io/badge/local-no%20AI%20API-64748B">
  <img alt="Statut : préversion" src="https://img.shields.io/badge/status-pre--release-F2B45A">
</p>

> Traduction du [README en anglais](README.md), qui fait foi : si les deux textes diffèrent, c'est l'anglais qui a raison.

<p align="center"><a href="#installation"><b>Commencer</b></a> · <a href="assets/demo/short-demo.mp4"><b>Voir la démo</b></a> · <a href="docs/fr/CLI_REFERENCE.md"><b>Référence des commandes</b></a></p>

```
py install.py --add-to-path        # Windows   (python3 install.py --add-to-path sous macOS et Linux)
relay init                         # dans votre projet, depuis un nouveau terminal
```

<p align="center"><img alt="Relay enregistre un projet, liste les changements et écrit un résumé pour la session suivante" src="assets/demo/relay-demo.gif" width="800"><br>
<sub>Initialisez une fois. Suivez les changements. Reprenez plus tard. Sortie réelle des commandes, sur un petit projet de démonstration.</sub></p>

<p align="center"><a href="assets/demo/short-demo.mp4"><img alt="Voir la démo d'une minute" src="assets/demo/video-thumbnail.png" width="420"></a><br>
<sub><a href="assets/demo/short-demo.mp4">Démo d'une minute</a> · <a href="assets/demo/full-walkthrough.mp4">Visite complète : toutes les commandes</a> (animée, avec musique, sans voix ; en anglais)</sub></p>

## Le problème

Vous ouvrez une nouvelle session et vous réexpliquez le projet. Les fichiers sont relus. La raison d'un choix a disparu,
tout comme l'endroit où le travail s'était arrêté. Passer le relais à un collègue ou à un autre agent, c'est tout réécrire à la main.

| Sans Relay | Avec Relay |
|---|---|
| Réexpliquer le projet | `relay resume` montre où le travail s'est arrêté |
| Perdre où vous en étiez | `relay save "..."` enregistre ce qui a changé et où vous en êtes |
| Deviner ce qui a changé | `relay update` liste les changements |
| Les décisions restent dans de vieilles conversations | `relay why fichier:ligne` montre la raison enregistrée |
| Écrire les passations à la main | `relay share` en écrit une et `relay check` la vérifie |

Relay ne supprime pas le besoin de lire le code. Il réduit le temps passé à relire les mêmes choses.

## Fonctionnement

<p align="center"><img alt="Le moteur de Relay lit votre projet sur votre machine et stocke l'état dans .relay ; votre agent utilise la ligne de commande" src="assets/diagrams/architecture.svg" width="620"></p>

Le moteur tourne en local et compare l'empreinte (hash) du contenu des fichiers. Il ne contient aucune IA : c'est votre agent qui raisonne et enregistre ce qu'il apprend.
Quand le fichier d'où vient une note change, la note est marquée **CHECK AGAIN** (à revérifier) jusqu'à ce que quelqu'un la confirme.

## Fonctionnalités

**Mémoire du projet** : `init` `update` `fact` `confirm` `decision` `task` `block` `done` `drop`
Les notes gardent leur fichier source. Une tâche fermée sans `--tested` est enregistrée comme non vérifiée. Une décision peut en remplacer une plus ancienne.

**Continuité entre sessions** : `resume` `save` `brief` `share` `handoff` `export` `check`
Un seul petit fichier, `.relay/handoff.link` ([format ouvert](docs/FORMAT.md), en anglais), que le destinataire vérifie sur son propre code.

**Questions sur le code** : `why` `impact` `drift` `verify` `search`
`why` n'invente jamais de raison. `impact` suit les imports statiques en Python, JavaScript, TypeScript, Go, Rust et Java.

**Plusieurs projets** : `mesh init` `mesh impact` `mesh migrate`
Voyez qui utilise ce que vous avez changé (Python et JavaScript/TypeScript). Les migrations sont prévisualisées et appliquées seulement avec `--write`. [Détails](docs/MESH.md) (en anglais)

**Autopilot** : `autopilot run` `autopilot install-hooks`
Garde l'état à jour. Pas d'IA, pas de réseau, aucun test lancé. [Détails](docs/AUTOPILOT.md) (en anglais)

**Vue d'ensemble et entretien** : `digest` `history` `status` `stats` `benchmark` `doctor` `backup` `restore`

**Plusieurs sessions à la fois** : `sessions` `session` `claim` `release` `conflicts` `recover` `proof` `event`
Plusieurs agents d'IA, un seul état de projet partagé. Chaque session déclare sa tâche et son périmètre ; Relay montre qui travaille sur quoi,
signale les chevauchements de fichiers, d'imports et de ressources partagées avec les preuves, et par défaut ne verrouille jamais de fichier.
Le statut ne vient que des événements signalés : une session silencieuse est « stale » (sans signal), pas « terminée ». [Protocole](docs/RELAY_COORDINATION_PROTOCOL.md) · [Ce que chaque agent prend en charge](docs/AGENT_CAPABILITIES.md) (en anglais)

<details><summary>Autres captures d'écran</summary>

![Premier audit](assets/screenshots/initial-audit.png)
![Passation, vérification et reprise](assets/screenshots/handoff.png)
![Impact entre projets](assets/screenshots/mesh-impact.png)
![Digest](assets/screenshots/project-digest.png)

</details>

## Installation

Relay **n'est pas encore sur PyPI**. Il faut Python 3.11 ou plus récent ; git est facultatif.

| | Windows (PowerShell) | macOS et Linux |
|---|---|---|
| Récupérer l'installateur | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` |
| Installer | `py install.py --add-to-path` | `python3 install.py --add-to-path` |
| Vérifier, dans un nouveau terminal | `relay doctor` | `relay doctor` |

Dans une copie de ce dépôt, sautez la première ligne. L'installateur utilise pipx ou uv si vous les avez, ne demande jamais de droits d'administrateur
et explique quoi faire en cas d'échec. Chaque problème d'installation connu et sa solution, les commandes pipx et uv, la mise à jour et la désinstallation :
[docs/fr/INSTALLATION.md](docs/fr/INSTALLATION.md).

## Démarrage rapide

```
relay init                 # enregistrer le projet
relay task "Handle unknown items" --priority high
relay save "Cart done"     # après un peu de travail : ce qui a changé et où vous en êtes
relay resume               # session suivante : où en étions-nous
relay share --summary "Where the project stands"
```

Guide de cinq minutes : [docs/fr/QUICKSTART.md](docs/fr/QUICKSTART.md).

## Tableau de bord

`relay dashboard` ouvre une vue web locale de la même mémoire. Il n'écoute que sur `127.0.0.1`, avec un jeton différent à chaque lancement, et ne charge rien depuis internet. Voir [docs/fr/DASHBOARD.md](docs/fr/DASHBOARD.md).

- **Relay Inbox :** ce qui demande une personne, chaque élément avec sa raison : faits modifiés ou non vérifiés, décisions dont le code a changé, conflits, tâches bloquées ou non vérifiées, mises à jour automatiques échouées, passations reçues, documentation désalignée à la demande.
- **Memory, Tasks, Decisions :** avec leurs sources et preuves ; confirmer, modifier ou retirer des faits ; fermer, bloquer ou abandonner des tâches.
- **Knowledge graph et Mesh :** la mémoire reliée aux fichiers, et quel projet utilise quel autre.
- **Lessons et preflight :** ce qui a déjà été essayé, les points de sauvegarde (checkpoints) et ce qu'il faut savoir avant de modifier un fichier.
- **Sessions :** sessions actives et terminées avec leur tâche, périmètre, réservations (claims) et vrai statut, conflits avec preuves, et journal de coordination ; libérer une réservation, marquer un conflit comme traité ou une session comme terminée.
- **Guide :** chaque partie de la skill Relay pas à pas, quoi dire à votre agent et ce qu'il exécute, avec la progression de ce projet lue depuis ses données.
- **Context Inspector, Handoffs, Replay, Insights, System :** le prochain résumé exact, les passations à créer, vérifier, garder et importer, l'historique enregistré pas à pas, des comptes honnêtes, et `relay doctor` avec les intégrations.

L'interface du tableau de bord et les messages des commandes sont en anglais.

Avant un changement et entre deux sessions :

```
relay                         # où en est le projet ; dans un terminal, un menu des étapes suivantes
relay preflight shop/cart.py  # décisions, échecs passés, qui importe le fichier et quels tests
relay attempt "Prices as floats" --lesson "totals drifted by a cent" --file shop/cart.py
relay save "Totals settled, receipts next"
```

Trois actions couvrent la plupart des journées : **reprendre** (`relay resume`), **sauvegarder** (`relay save "..."`) et **passer le relais** (`relay share --summary "..."`). Les commandes fonctionnent depuis n'importe quel dossier d'un projet que vous avez initialisé sur cet ordinateur. `relay --help` liste les autres, par groupes.

Avec plus d'une session sur le projet :

```
relay session start --provider codex --task "Show expiry in /me" --scope api/users.py
relay preflight --session <id> --task "Show expiry in /me" --scope api/users.py  # chevauchements avec d'autres sessions
relay claim api/users.py --session <id> --reason "uses refresh()"
relay sessions                # qui travaille sur quoi, et où ça se chevauche
relay recover                 # après un plantage ou une compaction : ce qu'on sait, ce qui a changé, ce qui est incertain
relay demo coordination       # deux sessions simulées sur un projet synthétique
```

<p align="center"><img alt="Vue d'ensemble du tableau de bord de Relay avec graphique d'activité et inbox" src="assets/screenshots/dashboard-overview-dark.png" width="800"></p>

## Agents

| | Claude Code | Codex | N'importe quel terminal |
|---|---|---|---|
| Commandes CLI | Testées | Non testées | Testées sous Windows |
| Skill | Testée en vraies sessions headless : reprendre, sauvegarder, passer le relais | Non testée | s.o. |
| Début et fin de session automatiques | Testés | Non disponibles | s.o. |
| Coordination des sessions (statut, checkpoint avant compaction, réservations) | Exécutée en vraies sessions headless (Claude Code 2.1.334) ; le hook d'attente d'approbation n'est pas vérifié | Par la skill et la CLI seulement ; non testée | Testée |

« Non testé » veut dire exactement cela : la skill Codex s'installe là où l'indique la documentation d'OpenAI, mais n'a jamais tourné dans Codex.
Détails : [Claude Code](docs/fr/CLAUDE_CODE.md) · [Codex](docs/fr/CODEX.md) · [statut de chaque fonctionnalité](docs/PUBLIC_FEATURE_AUDIT.md) (en anglais)

## Confidentialité

Relay ne fait aucune requête réseau et n'a pas de compte. L'état reste dans `.relay/`, ignoré par git par défaut.
Il n'exécute jamais le code de votre projet et ne fait jamais de commit ni de push. Il ignore les fichiers qui contiennent souvent des secrets et masque certains formats de jetons ;
ce n'est pas un détecteur de secrets, alors lisez une passation avant de la partager. Votre agent de programmation a sa propre politique de données. [Détails](docs/fr/PRIVACY.md)

## Benchmark

`relay benchmark` compare des tailles de texte approximatives, et le dit. Sur un tout petit projet, la passation est plus grande que le code.
Un essai en session réelle, une exécution de chaque côté, a utilisé moins de jetons en entrée avec une passation ; c'est trop peu pour promettre des économies.
Chiffres, réserves et comment le refaire : [docs/BENCHMARK.md](docs/BENCHMARK.md) (en anglais).

## Feuille de route

- **Fait :** mémoire, passations, vérifications, mesh, autopilot, plugin Claude Code, tableau de bord, coordination des sessions.
- **Ensuite :** un test réel avec Codex, une utilisation à la main sous macOS et Linux, une publication sur PyPI avec Trusted Publishing, un benchmark avec plusieurs tâches et exécutions. [Détails](docs/RELAY_3_ROADMAP.md) (en anglais)
- **Peut-être :** plus de langages dans mesh, comparer deux passations.

## Documentation

En français : [Démarrage rapide](docs/fr/QUICKSTART.md) · [Installation](docs/fr/INSTALLATION.md) · [Référence des commandes](docs/fr/CLI_REFERENCE.md) · [Tableau de bord](docs/fr/DASHBOARD.md) ·
[Claude Code](docs/fr/CLAUDE_CODE.md) · [Codex](docs/fr/CODEX.md) · [Dépannage](docs/fr/TROUBLESHOOTING.md) · [Mise à jour](docs/fr/UPGRADING.md) ·
[Plateformes prises en charge](docs/fr/SUPPORTED_PLATFORMS.md) · [Limites connues](docs/fr/KNOWN_LIMITATIONS.md) · [Confidentialité](docs/fr/PRIVACY.md) · [Sécurité](docs/fr/SECURITY.md)

En anglais : [Features](docs/FEATURES.md) · [Release audit](docs/PUBLIC_RELEASE_AUDIT.md) · [Real agent tests](docs/REAL_AGENT_TEST_RESULTS.md) · [Workflow validation](docs/USER_WORKFLOW_VALIDATION.md) · [Security audit](docs/SECURITY_AUDIT.md) · [Changelog](CHANGELOG.md)

## Contribuer

Les rapports de bugs venant de vrais projets sont ce qu'il y a de plus utile en ce moment. Voir [CONTRIBUTING.md](CONTRIBUTING.md) (en anglais) et [la politique de sécurité](docs/fr/SECURITY.md).

## Licence

[MIT](LICENSE)

---

**Essayez-le sur un projet que vous avez déjà.** S'il vous épargne une explication, une étoile aide d'autres personnes à le trouver ; s'il vous gêne, une issue aide encore plus.
