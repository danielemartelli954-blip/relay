# Tableau de bord

> Traduction de [DASHBOARD.md](../DASHBOARD.md). En cas de différence, le texte anglais fait foi. L'interface du tableau de bord est en anglais : les noms des pages et des boutons restent tels qu'ils apparaissent à l'écran.

Une vue web locale sur le même état `.relay/` que celui de la ligne de commande. Pas de compte, pas de cloud, aucune dépendance en plus, rien de chargé depuis internet.

```
relay dashboard                     # ouvre le navigateur
relay dashboard --no-browser        # affiche seulement l'adresse
relay dashboard --readonly          # montre, ne change rien
relay dashboard --port 0            # n'importe quel port libre (8787 par défaut)
relay dashboard --project <dossier>  # affiche aussi un projet initialisé
```

Arrêtez-le avec Ctrl+C. Il liste les projets initialisés sur cet ordinateur (`relay init`).

La barre latérale affiche d'abord les pages du quotidien (Where things stand, Tasks, Hand over, Memory), puis All projects (Projects, Needs attention), More (Activity, Decisions, Lessons and saves, What the agent reads, Live sessions, Replay, Knowledge graph, Mesh, Insights ; replié jusqu'à ouverture) et Help (Guide, System). La première page s'ouvre sur la prochaine étape, la dernière sauvegarde et un court « How Relay works » que vous pouvez masquer.

## Pages
| Page | Ce qu'elle fait |
|---|---|
| Needs attention | Faits dont la source a changé ou a disparu, décisions dont le code a changé, tâches bloquées, tâches fermées sans vérification, projets auxquels les hooks ne font pas confiance ; chacun avec sa raison. Aussi les faits non vérifiés (déduits), les conflits (une tâche qui attend une tâche abandonnée, une décision remplacée par un id manquant, deux décisions actuelles de même titre), les mises à jour autopilot échouées, les passations reçues pas encore importées et la documentation désalignée après « Scan docs for drift ». Confirm, Review, Resolve, Open project, Dismiss (masqué seulement tant que la même raison tient, jamais supprimé ; « Show dismissed » le rétablit) |
| Knowledge graph | Faits, décisions actuelles, tâches ouvertes et tentatives reliés aux fichiers qu'ils désignent ; cliquez ou appuyez sur Entrée sur un nœud pour voir ses liens (aussi listés en texte) |
| Replay | Parcourez les événements enregistrés par Relay du plus ancien au plus récent, ou faites-les défiler, avec des comptes cumulés. Il rejoue l'historique, pas le code |
| Where things stand | D'abord ce qui demande votre attention (faits périmés, code de décisions modifié, tâches bloquées ou non testées, passations reçues), puis tâches ouvertes, faits à revérifier et mises à jour de fichiers ; le graphique des événements (24 h, 7 j, 30 j), les projets et l'activité récente. Le nombre de projets et l'autopilot n'apparaissent que s'ils disent quelque chose |
| Projects | Filtrer, trier, épingler, grille ou liste. Chaque projet a des onglets : vue d'ensemble (verify et drift, update), architecture (dossiers, symboles, impact), activité, mémoire, tâches, décisions, passations, configuration (lecture seule) |
| Memory | Faits, décisions et tâches avec leur provenance ; confirmer, modifier (la source reste, l'ancienne formulation va dans Activity) ou retirer des faits ; ajouter faits, décisions, tâches ; fermer, bloquer, abandonner des tâches |
| Tasks | Les tâches de tous les projets : ouvertes, bloquées, faites sans vérification, fermées ; fermer, bloquer, abandonner, ajouter |
| Decisions | Les décisions de tous les projets, actuelles ou remplacées, avec raisons, options écartées et code ; ajouter |
| Lessons | Tentatives (ce qui a été essayé, résultat, leçon), checkpoints, et un formulaire Preflight : décisions, échecs passés, tâches ouvertes, preuves périmées, qui importe le fichier et quels tests (comme `relay preflight`) |
| Insights | Comptes par projet tirés de la mémoire : faits vérifiés et avec source, tâches faites avec vérification, âge médian des tâches ouvertes, décisions remplacées, tentatives par résultat, checkpoints, passations. Ni scores ni estimations |
| Mesh | Pour un dossier avec `relay mesh init` : quel projet utilise quels symboles d'un autre, en graphe et en tableau, depuis la base enregistrée |
| System | Vérifications de `relay doctor`, intégrations (Claude Code, skill Codex, bloc AGENTS.md, hooks Git), état de l'autopilot, réglages et journal, stockage et sauvegardes. Lecture seule |
| Activity | Filtrer par texte, projet, catégorie et dates. C'est l'historique des événements de Relay, pas celui de Git |
| Guide | Chaque partie de la skill Relay dans l'ordre : installation, connexion de l'agent, init, reprise, sauvegarde, passation, prise de relais, preflight, questions sur le code, plusieurs sessions, reprise après incident, preuves et règles. Chaque étape dit quoi dire à l'agent, les commandes qu'il lance (avec boutons Copy), ce que vous verrez et où regarder dans le tableau de bord. La progression du projet courant vient de ses données enregistrées ; la page ne lance aucune commande et fonctionne sans projet |
| Sessions | Les sessions du projet courant depuis `.relay/coord.db` : fournisseur, tâche, branche, worktree, périmètre déclaré, réservations, statut avec sa source (stale ou unknown quand elles se taisent), conflits avec preuves et suggestion, et le journal de coordination. Libérer une réservation (consigné comme forçage), marquer un conflit comme traité, marquer une session comme terminée (consigné comme fait par une personne) |
| Hand over | Créer, examiner, télécharger ; vérifier un `handoff.link` collé ou choisi par rapport au projet ; le garder dans `.relay/received/` ; importer ses tâches ouvertes et ses décisions après un aperçu (les faits ne sont jamais importés : ils ont été vérifiés sur la copie de l'expéditeur) ; historique |
| What the agent reads | Le texte exact de `relay brief`, ce qui a été écarté et pourquoi, épingler/exclure (cela change `relay brief`), budget de jetons (estimation ; il ne façonne que cet aperçu et `relay context --budget`, pas `relay brief` ni les hooks), différences avec le dernier résumé fourni |

Ctrl+K cherche dans les faits, décisions, tâches, événements et symboles. Thème : système, clair ou sombre.

Un lien peut choisir le projet : `#/lessons?project=<id>` ; `?theme=dark` force un thème.

![Where things stand](../../assets/screenshots/dashboard-overview-dark.png)
![Work between tools](../../assets/screenshots/dashboard-work-dark.png)
![Companion](../../assets/screenshots/dashboard-companion-light.png)
![Needs attention](../../assets/screenshots/dashboard-inbox-dark.png)
![Lessons et preflight](../../assets/screenshots/dashboard-lessons-light.png)
![Insights](../../assets/screenshots/dashboard-insights-dark.png)
![Mesh](../../assets/screenshots/dashboard-mesh-dark.png)
![Knowledge graph](../../assets/screenshots/dashboard-knowledge-dark.png)
![Replay](../../assets/screenshots/dashboard-replay-light.png)
![Hand over](../../assets/screenshots/dashboard-handoffs-dark.png)
![System](../../assets/screenshots/dashboard-system-light.png)
![Memory](../../assets/screenshots/dashboard-memory-dark.png)
![What the agent reads](../../assets/screenshots/dashboard-context-light.png)

Les captures viennent de vrais projets locaux créés pour l'occasion (la boutique de démonstration, une copie du code source de Relay et un mesh de deux projets), remplis avec de vraies commandes `relay`.

## Sécurité
- N'écoute que sur `127.0.0.1`. Il n'existe aucune option pour l'exposer.
- Chaque lancement crée un jeton aléatoire ; l'adresse affichée l'échange contre un cookie `HttpOnly`, `SameSite=Strict`. Quiconque obtient l'adresse pendant qu'il tourne peut utiliser le tableau de bord.
- Les requêtes avec un autre `Host` sont refusées (DNS rebinding). Les écritures exigent aussi un `Origin` correspondant et un en-tête personnalisé. Pas d'en-têtes CORS.
- Le navigateur n'envoie jamais de chemins de fichiers pour choisir un projet, seulement un id de la liste de confiance. Les fichiers statiques viennent d'une liste fixe.
- Le texte des projets est affiché comme du texte, jamais comme du HTML ; la Content Security Policy n'autorise que les fichiers du tableau de bord.
- Seul un ensemble fixe d'actions existe. Pas de shell, aucune exécution du code du projet. Les passations reçues sont comparées, jamais importées d'office.
- Le masquage des secrets est une courte liste de motifs, pas un détecteur : ne considérez pas les pages comme sûres à partager.

## Pas encore réalisé
Démarrer ou arrêter l'autopilot et les hooks Git depuis le navigateur (volontairement : le tableau de bord ne lance aucun processus en arrière-plan et n'écrit aucun hook ; utilisez `relay autopilot run` et `relay autopilot install-hooks`), des intervalles de graphique personnalisés au-delà de 24 h/7 j/30 j, la modification directe des tâches ou décisions (à la place : fermer, bloquer, abandonner et remplacer), les benchmarks.

## Tests
`tests/test_dashboard.py` et `tests/test_relay3.py` couvrent le serveur et l'API : loopback, jeton et cookie, vérifications de Host, d'Origin et d'en-tête, CSP, lecture seule, ids au lieu de chemins, traversée de chemins dans preflight, masquage des secrets, Dismiss qui garde les données, et que chaque changement fait ici est vu par la CLI. Vérifications statiques : pas d'`innerHTML` ni d'`eval` dans le frontend, chaque contrôle de formulaire a une étiquette, mouvement réduit et focus visible dans le CSS. `tests/test_browser.py` ouvre les 15 pages dans Chrome, Chromium ou Edge headless avec de vraies données d'API (ignoré si aucun n'est installé). Il n'y a pas eu d'audit d'accessibilité complet avec des technologies d'assistance.
