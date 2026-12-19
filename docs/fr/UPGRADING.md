# Mettre à jour Relay

> Traduction de [UPGRADING.md](../UPGRADING.md). En cas de différence, le texte anglais fait foi.

Relay n'est pas encore sur PyPI. On le met à jour en relançant l'installateur ; la mémoire de chaque projet dans `.relay/` reste en place.

## Avant la mise à jour

Dans chaque projet qui compte pour vous, faites une sauvegarde. Cela prend une seconde et c'est le seul moyen de revenir en arrière en cas de problème :

```
relay backup
```

Il affiche le chemin de la copie (par défaut dans `.relay/backups/`). Copiez-la hors du projet si vous voulez qu'elle survive à `relay uninstall`.

## Mise à jour

Lancez la même commande que pour l'installation :

| Installé avec | Mettre à jour avec |
|---|---|
| `install.py` | `py install.py` (Windows) ou `python3 install.py` (macOS, Linux), avec une copie récente d'install.py |
| pipx | `pipx install --force "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| uv | `uv tool install --reinstall "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |

Puis vérifiez :

```
relay --version
relay doctor --full      # dans un projet
```

`relay doctor` vous dit aussi si une copie plus ancienne de `relay` passe en premier dans le PATH.

## Ce qui arrive aux projets existants

- Le format des données a un numéro de version (`PRAGMA user_version`, actuellement 1). Toutes les versions jusqu'ici l'ont gardé à 1 : les nouveaux champs ont été ajoutés avec des valeurs par défaut, donc un projet écrit par un Relay plus ancien s'ouvre sans changement, et rien n'est réécrit avant que vous lanciez une commande qui enregistre.
- Si un projet a été écrit par un Relay **plus récent** que le vôtre, Relay refuse d'y toucher et affiche `this state was written by a newer Relay: update Relay`. Il ne rétrograde jamais un fichier.
- Un Relay plus ancien qui ouvre un projet écrit par un plus récent avec la même version de format ignore les champs qu'il ne connaît pas. Vérifié avec la 0.4.0 lisant des données écrites par le code actuel (voir la vérification de mise à jour dans [RELEASE_CHECKLIST.md](../RELEASE_CHECKLIST.md), en anglais).
- Depuis la 0.6.0, `relay share` et `relay handoff` écrivent le format de passation 1.1, qui ajoute l'étape suivante et les tentatives échouées. Relay 0.5.0 lit toujours ces fichiers et ignore les nouveaux champs.
- Depuis la 0.5.0, Relay ne lit la mémoire d'un projet que si elle a été créée sur cet ordinateur. Après avoir copié ou déplacé un projet, ou s'il arrive par téléchargement, lancez une fois `relay init --trust` dedans.
- `.relay/coord.db` (coordination entre sessions actives) ne contient pas de mémoire. Si une version le change un jour de façon incompatible, les notes de version diront d'arrêter d'abord toutes les sessions.

## Si la mise à jour se passe mal

1. Revenez à la version précédente : réinstallez-la avec l'URL de son archive, par exemple
   `py install.py --source "https://github.com/danielemartelli954-blip/relay/archive/<commit>.zip"`.
2. Si les données d'un projet sont endommagées : `relay restore <sauvegarde> --yes`. La restauration garde toujours une copie de l'état qu'elle remplace dans
   `.relay/backups/before-restore-*.db`, elle ne peut donc pas empirer les choses.
3. Toujours bloqué : `relay support`, puis ouvrez une issue avec le rapport joint. Voir [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## Notes de version

Chaque changement qui touche les données enregistrées ou les commandes figure dans [CHANGELOG.md](../../CHANGELOG.md) (en anglais).
