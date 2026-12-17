# Limites connues

> Traduction de [KNOWN_LIMITATIONS.md](../KNOWN_LIMITATIONS.md). En cas de différence, le texte anglais fait foi.

Ce que Relay ne fait pas, ou ne fait pas encore bien. Chaque point est un fait connu sur le code actuel, pas une supposition.
La compatibilité par plateforme et par agent est dans [SUPPORTED_PLATFORMS.md](SUPPORTED_PLATFORMS.md).

## Non vérifié

- **Codex.** La skill Codex et le bloc AGENTS.md s'installent et se prévisualisent correctement, mais Relay n'a jamais été utilisé dans une
  vraie session Codex.
- **macOS et Linux à la main.** La suite de tests et les installateurs y tournent en CI à chaque push ; personne n'y a utilisé Relay
  au quotidien. Apple silicon n'est pas dans la CI.
- **Le hook Notification de Claude Code** (demandes de permission) : il ne se déclenche pas en mode headless, il n'a donc été testé qu'avec
  des données simulées.
- **Les dépôts de plus d'environ 2 500 fichiers** n'ont pas été mesurés.

## Par conception

- Relay garde des notes, il ne comprend pas le code. Un fait est « vérifié » quand les lignes qu'il désigne n'ont pas changé, pas
  quand il est vrai.
- La coordination est indicative : les réservations (claims) avertissent les autres sessions, elles ne verrouillent pas les fichiers. La politique `strict` peut faire refuser à Claude Code
  les modifications des fichiers réservés via son hook PreToolUse ; les autres agents ne sont pas arrêtés.
- Relay ne lance jamais vos tests. `relay done --tested` et `relay proof` enregistrent ce que vous ou un agent dites avoir lancé.
- La mémoire est propre à chaque copie de travail : chaque worktree Git a son propre `.relay/`. La coordination est partagée entre les worktrees d'un même dépôt.
- Rien n'est synchronisé entre machines. Déplacez la mémoire avec `relay backup` et `relay restore`, ou partagez un fichier de passation.

## Limites actuelles

- La protection des secrets repose sur le nom et l'emplacement des fichiers (`.env`, clés, identifiants, kubeconfig, `.docker/config.json`, clés de
  comptes de service cloud) plus des motifs de texte (jetons d'API courants, jetons bearer, JWT, blocs de clés privées,
  affectations du type `PASSWORD=`) ; ce n'est pas un détecteur de secrets. Lisez une passation avant de la partager.
- Les fichiers de plus de 500 Ko et les fichiers binaires ne sont pas suivis ; les faits ne peuvent pas les désigner. Un fichier suivi qui dépasse la
  limite est signalé comme « too large or binary to watch now » (trop gros ou binaire pour être suivi) en gardant son dernier contenu connu, pas comme supprimé, et les faits
  qui le concernent restent tels quels jusqu'à ce qu'il puisse être relu.
- Les symboles et les imports sont analysés pour Python, JavaScript, TypeScript, Go, Rust et Java ; les autres langages sont suivis comme du texte.
- Chaque commande lance un processus Python, environ 0,5 s avant tout travail. Dans un projet, chaque hook Claude Code prend environ
  0,7 s sur la machine mesurée ; hors des projets Relay, un hook rend la main en environ 0,17 s sans charger Relay.
- Claude Code accorde 1,5 s à l'ensemble des hooks `SessionEnd`. Sur un gros projet, la mise à jour de fin de session peut être
  interrompue ; le démarrage de la session suivante ou `relay update` la rattrape.
- Si `relay` n'est pas dans le PATH, Claude Code affiche une seule erreur de hook au démarrage de la session, dans les mots de votre shell.
- `relay init` sur un gros projet est lent la première fois (environ 11 s pour 2 300 fichiers sur la machine mesurée) et garde
  jusqu'à 64 Mo de texte source en mémoire pendant son travail.
- SQLite sur des lecteurs réseau ou des dossiers synchronisés dans le cloud (OneDrive, Dropbox, iCloud) peut être peu fiable avec plusieurs écrivains.
- `relay drift` liste à part les `functions()` que le code ne mentionne jamais, comme « non prouvées fausses » : une fonction de bibliothèque
  que le projet n'utilise pas y apparaît.
- La correspondance par nom de preflight est large pour les noms de fichiers très courts.
- Le vérificateur de types (mypy) signale 61 erreurs, surtout des chaînes simples passées là où les modèles attendent un ensemble fixe de mots ;
  les modèles les valident à l'exécution.
- Pas encore sur PyPI : installation depuis l'archive GitHub (voir [INSTALLATION.md](INSTALLATION.md)).

## Hors du cœur de Relay

- Un `relay save` sans `--next` masque la prochaine étape précédente, car la nouvelle sauvegarde n'en a pas.
- Si `.relay/state.db` est supprimé, `relay init` repart de zéro sans mentionner la mémoire précédente. Faites des copies avec `relay backup`.
- Le Companion (mascotte de bureau) est un projet séparé. Le cœur de Relay ne l'inclut pas et n'en a pas besoin, et il n'est pas couvert par l'audit de cette version.

Idées repérées mais non réalisées : [FUTURE_IDEAS.md](../FUTURE_IDEAS.md) (en anglais).
