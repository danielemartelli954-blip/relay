# Dépannage

> Traduction de [TROUBLESHOOTING.md](../TROUBLESHOOTING.md). En cas de différence, le texte anglais fait foi.

Commencez par `relay doctor` (dans un projet : `relay doctor --full`). Chaque problème trouvé est accompagné de la commande qui le
corrige. Les problèmes d'installation (Python, pip, PATH, proxys, Claude Code qui ne trouve pas relay, etc.) ont chacun une section dans
[INSTALLATION.md](INSTALLATION.md#si-quelque-chose-ne-va-pas).

## Messages

Les messages restent en anglais, tels que Relay les affiche.

| Message | Ce que cela signifie | Que faire |
|---|---|---|
| `relay` not found | le programme n'est pas dans le PATH, ou le terminal a été ouvert avant l'installation | ouvrez un nouveau terminal ; puis voir INSTALLATION.md |
| `not initialized: run relay init` | ni ce dossier ni aucun dossier parent jusqu'à la racine Git n'a de `.relay/` | `relay init` à la racine du projet |
| `There is Relay memory in ..., but it was not set up on this machine, so it was ignored` | un dossier parent contient un `.relay/` qui n'a été ni créé ni restauré sur cet ordinateur ; Relay ne le lit pas et n'y écrit pas | s'il n'est pas à vous, `relay init` ici. S'il est à vous et que vous lui faites confiance, lancez relay depuis ce dossier |
| `... is already a Relay project and this folder is inside it` | `relay init` a été lancé dans un sous-dossier d'un projet | rien à faire : les commandes lancées d'ici utilisent ce projet. Un dépôt Git séparé à l'intérieur peut avoir le sien |
| `too large or binary to watch now (not deleted; last known content kept)` | un fichier suivi a dépassé 500 Ko ou est devenu binaire | rien n'est perdu ; les faits qui le concernent sont revérifiés dès qu'il redevient lisible |
| Claude Code : une erreur de hook au démarrage de la session qui mentionne `relay` | `relay` n'est pas dans le PATH que voit Claude Code | lancez `relay doctor` dans un terminal ; rouvrez Claude Code après l'installation |
| `already initialized: run update` | init a déjà été lancé ; rien n'a changé | `relay update` |
| `the state is damaged` | `.relay/state.db` ne peut pas être lu | `relay restore <sauvegarde> --yes` (le fichier endommagé est gardé dans `.relay/backups/`), ou `relay uninstall --yes` puis `relay init` |
| `cannot use the state right now` | un autre processus relay est en train d'écrire | réessayez ; si cela se répète, vérifiez qu'aucun processus relay n'est bloqué |
| `this state was written by a newer Relay` | le projet a été utilisé avec une version plus récente | mettez Relay à jour ([UPGRADING.md](UPGRADING.md)) |
| `not a readable project file` | le fichier est hors du projet, est un secret, est binaire, dépasse 500 Ko ou n'existe pas | faites pointer le fait vers un fichier source du projet |
| `which session?` | une commande de coordination a besoin d'un identifiant de session | passez `--session <id>` (affiché par `relay session start` et par le hook Claude Code) ou définissez `RELAY_SESSION` |
| `the coordination state is damaged` | `.relay/coord.db` ne peut pas être lu ; il ne contient que la coordination en cours | arrêtez toutes les sessions, mettez `.relay/coord.db` de côté, relancez la commande |

## Situations

**Des faits apparaissent « à vérifier » après un changement de branche.** Relay met en doute un fait quand les lignes qu'il suit changent. Quand
vous revenez et lancez `relay update`, les faits dont le code est exactement comme avant redeviennent valides. Si le code a vraiment changé, lisez-le
et lancez `relay confirm <id>`, ou retirez le fait.

**Les hooks Claude Code n'affichent rien.** Les hooks ne parlent que dans les projets initialisés sur cette machine. Lancez `relay init` (ou
`relay restore`) dans le projet, et vérifiez `relay doctor` : « hooks trust this project ». Vérifiez aussi que Claude Code a été
ouvert après l'installation de Relay, pour qu'il voie `relay` dans le PATH.

**L'agent n'utilise pas Relay quand on lui demande de reprendre.** Le hook SessionStart le lui indique ; s'il lit quand même d'abord les fichiers,
demandez « utilise la skill relay pour reprendre », ou tapez `/relay`.

**Une restauration s'est mal passée.** Chaque restauration garde l'état qu'elle a remplacé dans `.relay/backups/before-restore-*.db`.
Restaurez ce fichier pour revenir en arrière.

**Quelque chose a été interrompu (plantage, coupure de courant, processus tué).** Relay enregistre par transactions : une écriture interrompue est
annulée à la prochaine ouverture de l'état. `relay verify --full` confirme que l'état est intact ; `relay recover` montre
ce qui a changé depuis le dernier checkpoint.

**`relay init` est lent.** Il lit et analyse chaque fichier source une fois ; environ 11 s pour 2 300 fichiers sur la machine mesurée.
Les commandes suivantes ne regardent que ce qui a changé.

**Trop de résultats `drift`.** Les fichiers manquants sont listés en premier et sont certains. La seconde liste, les fonctions que le code ne
mentionne jamais, inclut des fonctions de bibliothèque que votre projet n'utilise pas : vérifiez-les à la main.

## Demander de l'aide

1. `relay support` affiche un rapport de diagnostic : versions, système, mode d'installation de Relay, agents détectés, santé
   et taille de l'état. Il ne contient ni code source, ni notes du projet, ni conversations, ni variables d'environnement, ni
   identifiants, et remplace les noms de dossiers et votre nom d'utilisateur par des valeurs génériques. Rien n'est enregistré ni envoyé.
2. S'il vous convient : `relay support --output relay-report.md --yes`.
3. Ouvrez une issue sur https://github.com/danielemartelli954-blip/relay/issues et joignez le fichier.

Problèmes de sécurité : n'ouvrez pas d'issue publique ; voir [SECURITY.md](SECURITY.md).
