# Démarrage rapide

> Traduction de [QUICKSTART.md](../QUICKSTART.md). En cas de différence, le texte anglais fait foi.

1. Installez : voir [INSTALLATION.md](INSTALLATION.md).
2. Dans votre projet : `relay init`. Il enregistre les fichiers et propose les risques et les décisions qu'il trouve dans les commentaires et les registres de décisions.
3. Notez ce que vous seul savez :
   ```
   relay fact "The API needs the worker running" --file worker.py
   relay task "Add retries" --priority high
   relay decision "SQLite, not Postgres" --reason "single user" --alternative Postgres
   ```
4. Travaillez, puis `relay save "où vous en êtes"` : il liste ce qui a changé et les notes à revérifier, et enregistre un checkpoint.
   `relay confirm f1` une fois une note revérifiée. (`relay update` liste les changements sans enregistrer de checkpoint.)
5. Session suivante : `relay resume`. Les commandes fonctionnent depuis n'importe quel dossier d'un projet que vous avez initialisé sur cet ordinateur.
6. Pour passer le relais : `relay share --summary "..."`, envoyez `.relay/handoff.link` ; le destinataire lance `relay check <fichier>`.

Pour tout supprimer : `relay uninstall` (montre ce qui sera supprimé), puis `relay uninstall --yes`.

Les messages des commandes sont en anglais.
