# Référence des commandes

> Traduction de [CLI_REFERENCE.md](../CLI_REFERENCE.md). En cas de différence, le texte anglais fait foi. Les noms des commandes et des options ne se traduisent pas ; la sortie et le `--help` du programme sont en anglais.

Tirée du programme. Ajoutez `--help` à n'importe quelle commande.

## `relay`
Sans commande : les tâches ouvertes du projet, les faits à revérifier, la prochaine tâche et le dernier checkpoint, puis les commandes à taper ensuite. Dans un terminal, il propose ensuite un menu numéroté (reprendre, contexte, preflight, sauvegarder, tentative, chercher, vérifier) ; Entrée quitte. Dans un dossier sans données Relay, il le dit et ne crée rien. `relay --help` liste toutes les commandes, par groupes (Everyday, Project knowledge, Questions about the code, Several sessions and projects, Setup and care).

Chaque commande fonctionne depuis n'importe quel dossier d'un projet : Relay utilise le dossier parent le plus proche qui contient `.relay/state.db`, et arrête de chercher à la racine d'un dépôt Git ou à votre dossier personnel. Un dossier parent n'est utilisé que si le projet a été initialisé sur cet ordinateur (`relay init` ou `relay restore` dans ce dossier) : une mémoire placée au-dessus de vous par quelqu'un d'autre est ignorée. Les arguments de type fichier sont lus par rapport à l'endroit où vous êtes. `relay init` refuse de créer une deuxième mémoire dans un projet, sauf si le dossier est un dépôt Git séparé.

## `relay agents-md`
Prévisualise, puis ajoute, les instructions pour Codex. Le texte existant n'est jamais modifié.
- `--write` Ajoute le bloc à AGENTS.md

## `relay attempt <approach>`
Enregistre une approche essayée, pour que personne ne répète un échec connu.
- `--outcome` failed, worked ou partial (failed par défaut)
- `--lesson` Ce qu'elle a appris
- `--file` Un fichier concerné ; répétez pour d'autres. Doit exister dans le projet

## `relay autopilot config`
Crée .relay/config.toml s'il manque et affiche les réglages utilisés.

## `relay autopilot install-hooks`
Prévisualise, puis ajoute, les lignes post-commit et post-merge.
- `--write` Modifie .git/hooks.
- `--remove` Retire les lignes de Relay.

## `relay autopilot logs`
Les dernières mises à jour.
- `--tail`

## `relay autopilot run`
Surveille ce projet (Ctrl+C pour arrêter), ou met à jour une fois.
- `--once`
- `--quiet`
- `--debounce` Par défaut : config.toml, sinon 5.

## `relay autopilot status`
Tourne-t-il, et qu'a-t-il fait en dernier.

## `relay backup`
Copie l'état, pour le garder ou le déplacer sur une autre machine.
- `--output` Par défaut : .relay/backups/

## `relay benchmark [suite]`
Compare la lecture de tous les fichiers avec la lecture de la passation ; ou `relay benchmark coordination`.
- `suite` coordination : mesure la couche de coordination sur un projet synthétique
- `--quick`
- `--full`
- `--verify` Vérifie aussi la passation par rapport au code.
- `--report` Écrit un rapport Markdown à ce chemin.
- `--trials` coordination : essais par cas. Par défaut : 3
- `--json` coordination : affiche les mesures en JSON

`relay benchmark coordination` crée un projet synthétique dans un dossier temporaire, lance la vraie commande `relay` dans un nouveau processus à chaque étape, avec des sessions marquées comme simulées, et supprime le dossier à la fin. Il mesure la détection des conflits par rapport à des résultats attendus fixes, les réservations au même instant sous la politique strict, le journal d'événements avec plusieurs écrivains simultanés, le temps par commande et par hook, la reprise après un checkpoint et la détection des passations périmées. Il ne lance aucun agent, n'estime rien et ne donne aucun score global. Environ deux minutes avec 3 essais.

## `relay block <task_id>`
Dit pourquoi une tâche ne peut pas avancer.
- `--reason`

## `relay brief`
Un court texte à donner à un assistant au début d'une session : la ligne de la dernière sauvegarde et l'étape suivante (toujours présentes), les fichiers modifiés, les tâches ouvertes, les faits (ceux à revérifier d'abord), les 5 décisions les plus récentes et les 3 dernières tentatives échouées. Le hook SessionStart donne seul le niveau tiny. Pour une personne, `relay resume` se lit mieux.
- `--level` tiny, standard ou deep

## `relay check <file>`
Vérifie une passation reçue par rapport au code d'ici. N'enregistre rien. Il lit le `.relay/handoff.link` écrit par `relay share` (ou `relay handoff`) ; avec la copie Markdown, il vérifie le `handoff.link` voisin. Il sort avec 1 seulement si quelque chose a changé depuis la passation ; les faits que l'expéditeur avait déjà marqués périmés apparaissent en lignes `note:` sans faire échouer la vérification.

## `relay checkpoint [note]`
Enregistre une note courte et durable de l'état du travail (pas une transcription) : la note, la prochaine tâche, le nombre de tâches ouvertes et les fichiers modifiés depuis le checkpoint précédent. Lance d'abord `relay update`. Sans note, ou avec `--list`, affiche les 20 derniers.

## `relay codex-skill`
Prévisualise, puis installe ou met à jour, la skill Codex.
- `--write` L'installe.
- `--project` Dans ce projet au lieu de votre dossier personnel.
- `--force` Remplace une version différente.

## `relay config <key> <value>`
Affiche ou définit un réglage.

## `relay confirm <fact_id>`
Marque un fait comme revérifié.

## `relay context`

Ce que recevra la prochaine session, et pourquoi chaque élément est inclus ou écarté.

```
relay context [--level tiny|standard|deep] [--budget N] [--pin KEY] [--exclude KEY] [--clear KEY] [--json]
```

Les clés ont la forme `fact:f1`, `task:t2`, `decision:d1`. Les faits à revérifier ne peuvent pas être exclus. Les comptes de jetons sont des estimations (caractères / 4).

## `relay dashboard`

Ouvre le tableau de bord web local. Voir [DASHBOARD.md](DASHBOARD.md).

```
relay dashboard [--port 8787] [--no-browser] [--readonly] [--project <folder>]
```

## `relay decision <title>`
Enregistre une décision, pourquoi elle a été prise et ce qu'elle explique.
- `--reason`
- `--alternative` Une option écartée. Répétable.
- `--at` Le code qu'elle explique : fichier:ligne.
- `--commit`
- `--author`
- `--supersedes` L'id de la décision que celle-ci remplace.

## `relay digest`
Ce qui s'est passé sur une période, comme 1d, 7d ou 30d.
- `--period`
- `--format`
- `--output`

## `relay doctor`
Vérifie l'installation et ce projet, et dit comment réparer les problèmes.
- `--full` Vérifie aussi chaque élément enregistré, les sauvegardes, la passation et Git

### `relay support`
Un rapport de diagnostic à joindre à une issue GitHub. Affiché en entier d'abord ; rien n'est envoyé nulle part. Il contient les versions, le système, le mode d'installation de Relay, les agents détectés, la santé, la taille et les réglages de l'état, et le résultat de `relay doctor --full` ; jamais de code source, de notes du projet, de conversations, de variables d'environnement ni d'identifiants. Les noms de dossiers et votre nom d'utilisateur sont remplacés par `<project>`, `<home>`, `<user>`.
- `--output` Enregistre le rapport dans ce fichier (après l'avoir lu)
- `--yes` Enregistre sans l'afficher de nouveau
- `--keep-paths` Garde dans le rapport les noms de dossiers et votre nom d'utilisateur

## `relay done <task_id>`
Ferme une tâche. Sans --tested, elle est enregistrée comme non vérifiée.
- `--tested` Comment vous avez vérifié qu'elle fonctionne.

## `relay drift`
La documentation qui nomme des fichiers inexistants (certain), et les `functions()` que le code du projet ne mentionne jamais (non prouvé faux : le nom peut venir d'une bibliothèque). Il ne peut pas dire si le texte est encore vrai.

## `relay drop <task_id>`
Ferme une tâche qui ne sera pas faite.

## `relay export`
Exporte la passation (comme `handoff`, en HTML par défaut).
- `--format`
- `--output`

## `relay fact <statement>`
Note quelque chose sur le projet, en surveillant le fichier d'où cela vient.
- `--file`
- `--start`
- `--end`

## `relay handoff`
Une passation lisible par une personne : où en est le travail et l'étape suivante, tâches ouvertes, décisions, faits et tentatives échouées. Après une sauvegarde, elle met aussi à jour `.relay/handoff.link` (le fichier que lisent un autre agent et `relay check`) en gardant le résumé écrit par `relay share --summary`, ou avec la ligne de la dernière sauvegarde s'il n'existe pas encore.
- `--format`
- `--output`

## `relay history`
Ce qui s'est passé, du plus ancien au plus récent.
- `--filter` Garde les événements qui contiennent ce texte.

## `relay impact <file>`
Ce qui peut casser si ce fichier change.

## `relay init`

Si le dossier contient déjà une mémoire Relay qui n'a pas été créée sur cet ordinateur (clone, téléchargement, projet copié ou déplacé), Relay refuse de la lire. `relay init --trust` l'accepte. À n'utiliser que si le projet est à vous ou si vous faites confiance à sa provenance.
Enregistre le projet et propose les risques et décisions qu'il y trouve.
- `--depth` quick, standard ou deep

## `relay lessons [query]`
Ce qui a été essayé avant et ce que cela a appris, du plus récent, filtré par mots.

## `relay mesh impact <project>`
Ce qui a changé dans un projet depuis la base, et qui l'utilise. Écrit un guide.

## `relay mesh init`
Trouve les projets de ce dossier et la façon dont ils s'utilisent entre eux.

## `relay mesh migrate <project>`
Prévisualise (ou applique) les renommages ; liste ce qui demande une personne.
- `--write` Modifie les fichiers.

## `relay mesh status`
Ce que sait la base.

## `relay mesh sync`
Accepte le code actuel comme nouvelle base.

## `relay preflight <file-or-folder>`
Avant un changement important : les décisions actuelles qui le mentionnent ou le désignent, les tentatives qui le concernent, les tâches ouvertes qui le concernent, les faits dont les preuves y ont changé, les fichiers qui l'importent (Python, JavaScript, TypeScript ; fichiers seuls uniquement) et les fichiers de test à lancer. Lecture seule.
- `--json` Sortie lisible par un programme

## `relay restore <file>`
Remet une sauvegarde en place. La sauvegarde est vérifiée d'abord, et l'état qu'elle remplace (même endommagé) est gardé dans `.relay/backups/before-restore-*.db`.
- `--yes` Remplace l'état actuel.

## `relay resume`
Où le travail s'est arrêté et quoi faire ensuite, d'après ce qui est enregistré : le dernier changement enregistré, la dernière sauvegarde (sa note, ses prochaines étapes et ses tests signalés), les fichiers modifiés depuis, chaque fait à revérifier avec son texte (les cinq premiers), les tâches ouvertes, les 5 décisions les plus récentes, la dernière tentative échouée (avec `relay lessons` pour les autres) et la prochaine tâche. Si aucune tâche n'est prête, l'étape suivante notée lors de la dernière sauvegarde est affichée.

## `relay save [note]`
Enregistre l'état du travail en une étape : ce qui a changé dans les fichiers depuis la dernière sauvegarde (comme `relay update`), puis un checkpoint d'où repartira la prochaine session. Sans note, il met seulement à jour et demande une ligne. Enregistrer de nouveau la même note sans aucun changement n'ajoute pas de nouveau checkpoint. Une sauvegarde sans `--next` garde l'étape suivante d'une sauvegarde précédente (et le dit) jusqu'à ce qu'une tâche soit fermée ou qu'un nouveau `--next` soit donné.
- `--next` La prochaine étape ; répétable
- `--test` Un test lancé et son résultat ; répétable
- `--session` Votre id de session, quand plusieurs sessions partagent le projet

## `relay search <query>`
Trouve les faits, décisions, tâches, événements et symboles qui contiennent tous les mots.
- `--limit`

## `relay share`
Écrit .relay/handoff.link (format 1.1, voir FORMAT.md) : résumé, faits, tâches ouvertes, décisions récentes, l'étape suivante de la dernière sauvegarde et jusqu'à 5 tentatives échouées.
- `--summary` Ce qu'est le projet et où il en est.
- `--format` link ou svg

## `relay stats`
Taille de ce que garde Relay.

## `relay status`
Comptes de ce que sait Relay.

## `relay task <title>`
Ajoute une tâche ouverte.
- `--priority`
- `--file` Un fichier concerné. Répétable.
- `--after` L'id d'une tâche qui doit être fermée avant. Répétable.

## `relay uninstall`
Supprime tout ce que Relay a enregistré dans ce projet, et ses lignes dans les hooks git. L'aperçu indique combien de sauvegardes contient `.relay/backups/` : copiez-les ailleurs d'abord si vous pourriez en avoir besoin.
- `--yes` Supprime vraiment .relay/

## `relay update`
Montre seulement ce qui a changé depuis la dernière mise à jour.
- `--dry-run` Montre sans enregistrer.
- `--since` Liste les changements git depuis un commit, sans rien enregistrer.

## `relay verify`
Sort avec une erreur si un fait ou une décision n'est plus fiable.
- `--json`
- `--full` Vérifie aussi les bases de données, chaque élément enregistré et la passation. Lecture seule ; sort avec 1 si une vérification échoue.

## `relay why <target>`
Pourquoi cette ligne est-elle ainsi ? Décisions, historique et tests pour fichier:ligne.

## Coordination (0.4.0)

Plusieurs sessions sur un dépôt. État dans `.relay/coord.db`, partagé par tous les worktrees git. `--session` prend par défaut la variable d'environnement `RELAY_SESSION`. Le code de sortie 3 signifie que la politique de coordination a refusé l'action. Protocole : [RELAY_COORDINATION_PROTOCOL.md](../RELAY_COORDINATION_PROTOCOL.md) (en anglais).

### `relay sessions`
Les sessions de ce projet avec tâche, branche, worktree, périmètre, statut (et sa provenance) et réservations, puis les conflits. Le statut ne vient que des événements : aucun signal pendant 30 minutes donne `stale`, pendant 24 heures `unknown`.
- `--all` Inclut les sessions terminées et celles silencieuses depuis longtemps
- `--provider <name>` Seulement ce fournisseur
- `--prune` Oublie les sessions silencieuses au-delà de `expire_hours` et les vieux événements
- `--json` Sortie lisible par un programme

### `relay session start|show|status|end`
- `start --provider <name> [--id <provider's id>] [--task "..."] [--scope <path or glob>]... [--simulated] [--json]` enregistre ou rafraîchit une session et affiche son id. `--simulated` marque une session de test ou de démonstration.
- `show <id> [--json]` travail déclaré, réservations, checkpoints, événements récents et conflits. Aucun contenu de conversation.
- `status [<id>] [starting|active|idle|waiting_for_approval|paused] [--json]` un signal de vie, éventuellement avec un nouveau statut.
- `end [<id>] [--completed] [--by-user]` termine la session et libère ses réservations.

### `relay preflight --task --scope --session`
Avec `--task` ou `--scope`, enregistre l'intention de travail de la session et liste les autres sessions actives et les chevauchements ; avec un seul fichier existant dans `--scope`, il lance aussi le preflight du fichier. `relay preflight <file-or-folder>` seul ne change pas.

### `relay claim <resource>`
Dit aux autres sessions que vous travaillez sur quelque chose. Indicatif : il avertit, il ne verrouille pas les fichiers. Réserver de nouveau renouvelle la réservation.
- `--type file|directory|glob|module|api|migration|config|service|port|environment` (file par défaut)
- `--session <id>`, `--minutes <n>` (120 par défaut), `--reason "..."`, `--priority low|normal|high`
- `--accept-conflict` La prend même quand la politique est review ou strict et qu'il y a chevauchement
- `--json`

### `relay release <claim_id>`
Rend une réservation. `--session <id>` ; `--force` libère la réservation d'une autre session et la consigne comme forcée.

### `relay claims`
Les réservations actives. `--all` inclut celles libérées et expirées ; `--session <id>` ; `--json`.

### `relay conflicts`
Les chevauchements entre sessions actives, chacun avec type, gravité, confiance, preuves et une suggestion. `--resolve <id> --note "..."` en marque un comme traité jusqu'à ce que les réservations ou périmètres changent ; `--all` montre ceux traités ; `--json`.

### Options de `relay checkpoint` ajoutées dans la 0.4.0
`--name`, `--objective`, `--done` (répétable), `--doing` (répétable), `--next` (répétable), `--test` (un résultat tel que signalé ; répétable), `--session`, `--milestone`, `--show <id>`, `--diff <a> --diff <b>`, `--export <id>` (JSON), `--delete <id> --yes`.

### `relay recover`
Un résumé de reprise depuis le dernier checkpoint valide (ou `--from <id>`) : ce qu'il a enregistré, les fichiers ajoutés, supprimés et modifiés depuis, les changements non commités, les tâches ouvertes, les faits à revérifier, les échecs passés, les autres sessions et conflits, et ce qui est incertain. Ce n'est pas la conversation précédente. `--json`.

### `relay proof <task_id>`
Enregistre ce qui appuie une tâche terminée : `--criterion`, `--needs-test`, `--test "<command: result>"`, `--evidence`, `--limitation`, `--file`, `--verified-by <person>` (exige un test). Le statut est implemented, tested ou verified selon ce qui a été fourni ; Relay ne lance aucun test. Sans option, liste les preuves de la tâche.

### `relay coordination [key value]`
Affiche ou change `policy` (advisory, review, strict), `stale_minutes`, `expire_hours`, `claim_minutes`, `event_days`.

### `relay event emit <type>` et `relay event log`
`emit` enregistre un événement du protocole : `--session`, `--payload '{...}'` (objet JSON, 8000 caractères au plus), `--idempotency-key`, `--source`, `--evidence`. `log` affiche les événements dans l'ordre : `--since <seq>`, `--session`, `--follow`, `--interval`, `--json`.

### `relay protocol schemas`
Affiche les types d'événements et les JSON Schemas ; `--write <folder>` les écrit.

### `relay demo coordination`
Deux sessions simulées, signalées comme telles, sur un projet synthétique dans un nouveau dossier temporaire (ou `--dir`, vide ou une démo précédente avec `--reset`). La partie de Relay est réelle : registre, réservations, détection des conflits avec le graphe des imports, checkpoint, passation et reprise. Il ne touche jamais un autre dossier.
