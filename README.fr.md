<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/relay-logo-dark.svg">
    <img alt="Relay" src="assets/branding/relay-logo-light.svg" width="236">
  </picture>
</p>

<h3 align="center">Reprenez là où votre dernière session IA s'est arrêtée.</h3>

<p align="center"><a href="README.md">English</a> · <a href="README.it.md">Italiano</a> · <b>Français</b> · <a href="README.es.md">Español</a></p>

<p align="center">Relay est une mémoire de projet locale pour Claude Code, Codex et votre terminal.<br>Arrêtez de réexpliquer votre projet à chaque session IA : <b>reprendre</b>, <b>sauvegarder</b>, <b>passer le relais</b>.</p>

<p align="center">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-22D3EE">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3B82F6">
  <img alt="Local, no AI API" src="https://img.shields.io/badge/local-no%20AI%20API-64748B">
  <img alt="Status: alpha" src="https://img.shields.io/badge/status-alpha-F2B45A">
</p>

<p align="center"><img alt="relay init, save, resume, share" src="assets/demo/relay-demo.gif" width="800"><br><sub>Sortie réelle des commandes, sur un petit projet de démonstration : sauvegarder, reprendre, passer la main, et une tâche confiée à un autre outil IA.</sub></p>

> Traduction de [README.md](README.md), qui reste la référence.

## Trois choses à retenir

| | Claude Code | Terminal | Ce que vous obtenez |
|---|---|---|---|
| **Resume** | `/relay` | `relay resume` | où le travail s'est arrêté, décisions, tâches ouvertes, prochaine étape |
| **Save** | `/relay save` | `relay save "Cart done" --next "Add tests"` | ce qui a changé et où vous en êtes, gardé pour la prochaine fois |
| **Handoff** | `/relay handoff` | `relay share` | un fichier pour une autre session, un autre agent ou une autre personne |

C'est tout l'usage quotidien. Le reste est facultatif.

## Qu'est-ce que Relay ?

Un outil en ligne de commande qui garde les notes d'un projet de code dans un dossier `.relay/` : ce qui a changé, ce qui a été décidé et pourquoi, ce qui a échoué, ce qui reste à faire. Votre agent IA les lit en début de session et les complète à la fin.

## Pourquoi l'utiliser ?

Pour qui travaille sur un projet au fil de nombreuses sessions avec un agent IA, ou le passe entre agents et personnes.

- Les notes pointent vers le code d'où elles viennent. Quand ce code change, Relay les marque **à revérifier**.
- Une nouvelle session part d'un résumé court, sans relire le code ni tout vous redemander.
- Les décisions gardent leur raison, l'agent suivant sait qu'il ne faut pas les défaire.
- Vous changez d'agent, ou passez le travail à un collègue, avec un fichier.

## Comment ça marche ?

<p align="center"><img alt="Relay architecture" src="assets/diagrams/architecture.svg" width="620"></p>

Relay n'a pas d'IA propre. Il compare les empreintes des fichiers et tient une petite base SQLite ; votre agent raisonne et appelle la commande `relay`. Pas de compte, pas de serveur, pas de réseau.

## Comment l'installer ?

Il faut Python 3.11 ou plus récent. Git est facultatif. Relay n'est pas encore sur PyPI.

| | Windows (PowerShell) | macOS / Linux |
|---|---|---|
| 1. Télécharger l'installeur | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` |
| 2. Installer | `py install.py --add-to-path` | `python3 install.py --add-to-path` |
| 3. Vérifier, dans un nouveau terminal | `relay doctor` | `relay doctor` |

Puis, dans votre projet :

```
relay init
relay save "First look done" --next "Fix the login test"
relay resume
```

Aucun droit administrateur requis. pipx, uv, mise à jour, désinstallation et problèmes connus : [docs/fr/INSTALLATION.md](docs/fr/INSTALLATION.md). Guide de cinq minutes : [docs/fr/QUICKSTART.md](docs/fr/QUICKSTART.md).

## Comment l'utiliser avec Claude Code ?

Installez d'abord Relay (ci-dessus) : le plugin appelle la commande `relay`, il ne l'installe pas. Puis tapez ces deux lignes dans Claude Code :

```
/plugin marketplace add danielemartelli954-blip/relay
/plugin install relay@relay
```

Puis tapez `/relay`, ou dites simplement « on reprend ». `/relay save` et `/relay handoff` font les deux autres. En début de session, l'agent reçoit de lui-même un résumé court (la dernière sauvegarde, l'étape suivante, les tâches ouvertes, les notes à revérifier) ; la sauvegarde a lieu quand vous ou l'agent lancez save. Testé dans de vraies sessions Claude Code sous Windows (2.1.334 pour le plugin, 2.1.352 pour le Work Exchange via MCP). [Détails](docs/fr/CLAUDE_CODE.md)

## Comment l'utiliser avec Codex ?

La même skill, au format des skills d'OpenAI. Ceci l'écrit dans `~/.agents/skills/relay/` :

```
relay codex-skill --write
```

Redémarrez Codex, puis tapez `$relay` ou choisissez la skill dans `/skills`. Même CLI, même mémoire que Claude Code.

> **Pas encore vérifié.** La skill suit la documentation d'OpenAI, mais n'a pas tourné dans une vraie session Codex. Si vous l'essayez, [dites-nous ce qui s'est passé](https://github.com/danielemartelli954-blip/relay/issues). [Détails](docs/fr/CODEX.md)

## Passer le travail d'un outil IA à l'autre (Work Exchange)

**Relay relie les outils IA que vous utilisez déjà, pour que le travail passe de l'un à l'autre sans perdre le contexte.** Réfléchir dans ChatGPT, construire dans Claude Code, faire relire par Codex : une spécification, une tâche ou une relecture voyage comme **paquet de travail**, avec objectif, critères d'acceptation et permissions, et revient comme **résultat** qui montre ce que l'agent dit avoir fait *et* quels fichiers ont vraiment changé.

```
relay work paste --project . --to claude_code    # une spécification copiée depuis ChatGPT
relay work open <id>                             # vous l'approuvez ; une ligne à donner à Claude Code
relay work show <id>                             # le résultat et les fichiers vraiment changés
relay work accept <id>                           # ou : relay work rework <id> --corrections "..."
```

Seule une personne approuve un paquet (au terminal ou avec le bouton Approve du tableau de bord) et seule une personne en accepte le résultat : le serveur MCP n'a aucun outil pour cela. Le texte copié d'une discussion reste marqué comme donnée importée, jamais comme vos instructions. Aucune IA ne décide, rien ne quitte l'ordinateur.

| Outil | Connexion | Vérifié |
|---|---|---|
| Claude Code | MCP (`relay mcp`), CLI, skill | **oui**, dans une vraie session |
| Codex, Gemini CLI, Cursor, Windsurf | MCP (`relay work connect <tool>`) | configuré d'après leur documentation, pas encore essayé |
| ChatGPT, Claude, Gemini, Perplexity (web) | extension « Send to Relay », ou copier-coller | côté hôte testé ; l'extension pas encore dans un vrai navigateur |

<p align="center"><img alt="La page Work between tools du tableau de bord" src="assets/screenshots/dashboard-work-dark.png" width="800"></p>

[Premier paquet de travail](docs/guides/FIRST_WORK_PACKAGE.md) · [Fonctionnement](docs/architecture/WORK_EXCHANGE.md) · [Ce qui est vérifié](docs/testing/COMPATIBILITY_MATRIX.md) (en anglais)

## À quoi ressemble le tableau de bord ?

`relay dashboard` ouvre la même mémoire dans le navigateur, sur `127.0.0.1` uniquement : prochaine étape, tâches, décisions, passations et ce qui demande votre attention. L'interface est en anglais. [Détails](docs/fr/DASHBOARD.md)

<p align="center"><img alt="Relay dashboard" src="assets/screenshots/dashboard-overview-dark.png" width="800"></p>

<details><summary>Autres captures : thème clair, tâches, passations, terminal</summary>

![Where things stand, thème clair](assets/screenshots/dashboard-overview-light.png)
![Tasks](assets/screenshots/dashboard-tasks-dark.png)
![Handoffs](assets/screenshots/dashboard-handoffs-dark.png)
![relay resume](assets/screenshots/cli-resume.png)
![relay save](assets/screenshots/cli-save.png)
![relay check](assets/screenshots/cli-handoff.png)

</details>

## Le compagnon 3D et le tuteur (expérimentaux)

<img alt="Relay companion" src="assets/screenshots/mascot.png" width="150" align="right">

Un petit robot posé sur votre bureau, qui réagit à ce qui se passe dans le projet : une session qui démarre, une sauvegarde, une passation, une vérification échouée. Relay n'en a pas besoin.

Il est **expérimental**. Les sources sont dans [`companion-desktop/`](companion-desktop/) (Tauri et Three.js) et il n'y a pas de téléchargement prêt : vous le compilez, avec Node.js et Rust. Il n'a tourné que sous Windows 11 et le binaire n'a pas été recompilé pour cette version. Les commandes `relay companion` sont livrées avec Relay et marchent sans l'application : un plafond de permissions que vous seul pouvez relever, un journal, un interrupteur d'arrêt et une page **Companion** dans le tableau de bord.

**Le tuteur** (`relay companion tutor ask "..."`) n'a pas de modèle IA à lui et décide avec des règles fixes. Il répond seul uniquement là où Relay sait vraiment : un cours Python intégré, avec exercices, et les messages d'erreur courants. Sinon il indique qu'il faut un fournisseur IA que *vous* avez déclaré, montre ce qui serait envoyé et n'envoie rien avant votre accord. Ses textes sont **en italien uniquement** pour l'instant ; les réponses d'un vrai fournisseur IA via le tuteur n'ont pas encore été testées. [Tuteur](docs/RELAY_COMPANION_TUTOR.md) · [Sécurité](docs/COMPANION_SECURITY.md)

<br clear="right">

## Ce qui marche aujourd'hui

| Partie | État | Comment c'est vérifié |
|---|---|---|
| Mémoire du projet : save, resume, passation, décisions, tâches | stable au quotidien | tests automatiques sous Windows, macOS et Linux ; utilisé à la main sous Windows |
| Tableau de bord | stable | tests automatiques, dont un qui ouvre chaque page dans un vrai navigateur |
| Work Exchange : paquets, approbation, résultats | nouveau, testé | tests automatiques ; un parcours complet avec une vraie session Claude Code |
| Serveur MCP (`relay mcp`) | Claude Code **vérifié** ; Codex, Gemini CLI, Cursor, Windsurf **non vérifiés** | vraie session Claude Code 2.1.352 |
| Extension « Send to Relay » | côté hôte testé | l'extension pas encore dans un vrai navigateur |
| Compagnon de bureau | expérimental | le front end compile et passe ses tests ; le binaire non compilé pour cette version |
| Tuteur | expérimental, italien uniquement | exécutions réelles sans fournisseur ; le chemin vers un vrai fournisseur n'est pas testé |
| Voix, captures d'écran et documents en entrée | non disponibles | |

Ce qu'a trouvé la dernière revue complète, et ce qui reste ouvert : [rapport de consolidation](docs/consolidation/FINAL_CONSOLIDATION_REPORT.md) · [limites connues](docs/KNOWN_LIMITATIONS.md) (en anglais).

## Mes données restent-elles privées ?

Elles restent sur votre ordinateur. Relay ne fait aucune requête réseau, n'a ni compte ni télémétrie. Les notes sont dans `.relay/`, ignoré par git par défaut. Il n'exécute jamais le code de votre projet et ne fait jamais de commit ni de push.

Il saute les fichiers qui contiennent d'habitude des secrets, mais ce n'est pas un détecteur de secrets : relisez une passation avant de la partager. Votre agent IA a sa propre politique de données. [Vie privée](docs/fr/PRIVACY.md) · [Audit de sécurité](docs/SECURITY_AUDIT.md)

## Vidéos

<p align="center"><a href="assets/demo/short-demo.mp4"><img alt="Video" src="assets/demo/video-thumbnail.png" width="420"></a></p>

[Démo courte](assets/demo/short-demo.mp4) (2:00) · [Tutoriel complet](assets/demo/full-walkthrough.mp4) (5:10). Muettes, en anglais, montées à partir de sorties réelles de Relay 0.6.0 sur un projet de démonstration et de vraies captures du tableau de bord ; elles montrent aussi le Work Exchange et le tuteur. Le côté de l'agent (via MCP) est décrit, pas filmé. [Scripts et sous-titres](assets/demo/narration-en.md), en anglais et en italien.

## Questions fréquentes

**Relay est-il un modèle d'IA ou un chatbot ?** Non. C'est un outil en ligne de commande avec une base de données locale. C'est votre agent qui raisonne.

**Est-ce qu'il remplace Claude Code ou Codex ?** Non. Il travaille à côté d'eux et leur donne des notes pour démarrer.

**Le contexte ne se perd-il plus jamais ?** Si. Relay garde ce que vous ou l'agent sauvegardez. Ce que personne n'enregistre est perdu.

**Est-ce que ça économise des tokens ?** Nous ne l'avons pas mesuré, donc nous ne le promettons pas.

**J'ai cloné un projet qui contient déjà un dossier `.relay/`.** Relay ne le lira pas sans votre accord, car ces notes ont été écrites par quelqu'un d'autre. Si vous leur faites confiance, lancez `relay init --trust`.

**Quelle différence entre `relay share` et `relay handoff` ?** `share` écrit `.relay/handoff.link`, le fichier que lisent une autre session, un autre agent ou `relay check`. `handoff` écrit une copie Markdown pour une personne et met à jour le même fichier `.link`. Pour passer le travail, les deux conviennent.

**Quels systèmes ?** Python 3.11+. Développé et testé à la main sous Windows 11 ; macOS et Linux passent en CI. Détails : [plateformes prises en charge](docs/fr/SUPPORTED_PLATFORMS.md).

## Aller plus loin

| Vous voulez | Commande | À lire |
|---|---|---|
| Savoir pourquoi une ligne est là | `relay why file:line` | [CLI](docs/fr/CLI_REFERENCE.md) |
| Vérifier un fichier avant de le modifier | `relay preflight <file>` | [Features](docs/FEATURES.md) |
| Faire travailler plusieurs agents | `relay sessions` | [Coordination](docs/RELAY_COORDINATION_PROTOCOL.md) |
| Voir qui utilise du code partagé (expérimental) | `relay mesh impact` | [Mesh](docs/MESH.md) |
| Garder la mémoire à jour toute seule (expérimental) | `relay autopilot run` | [Autopilot](docs/AUTOPILOT.md) |
| Réparer ce qui ne marche pas | `relay doctor` | [Troubleshooting](docs/fr/TROUBLESHOOTING.md) |

`relay --help` liste toutes les commandes, par groupes.

## État du projet

Relay est en **alpha publique**. Testé à la main sous Windows, et en CI sous Windows, macOS et Linux. Ce qui est vérifié et ce qui ne l'est pas : [plateformes](docs/fr/SUPPORTED_PLATFORMS.md), [limites connues](docs/fr/KNOWN_LIMITATIONS.md), [audit de publication](docs/PUBLIC_RELEASE_AUDIT.md), [changelog](CHANGELOG.md).

## Comment contribuer ?

Essayez-le sur un projet existant et [ouvrez une issue](https://github.com/danielemartelli954-blip/relay/issues) avec ce qui vous a gêné ou a cassé : c'est le plus utile aujourd'hui. Pour le code, voir [CONTRIBUTING.md](CONTRIBUTING.md). Pour la sécurité, voir [SECURITY.md](docs/fr/SECURITY.md).

[MIT](LICENSE)
