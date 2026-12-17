# Installation

> Traduction de [INSTALLATION.md](../INSTALLATION.md). En cas de différence, le texte anglais fait foi. Les messages d'erreur restent en anglais, tels que les outils les affichent.

Relay est un programme en ligne de commande écrit en Python. Il n'est pas encore sur PyPI ; on l'installe depuis ce dépôt.
Chaque problème connu figure dans [Si quelque chose ne va pas](#si-quelque-chose-ne-va-pas), avec sa solution.

## La voie rapide

Il faut **Python 3.11 ou plus récent**. Vérifiez d'abord :

| | Windows (PowerShell) | macOS | Linux |
|---|---|---|---|
| 1. Vérifier Python | `py --version` | `python3 --version` | `python3 --version` |
| 2. Récupérer l'installateur | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` | comme sous macOS |
| 3. Installer | `py install.py --add-to-path` | `python3 install.py --add-to-path` | `python3 install.py --add-to-path` |
| 4. Vérifier | ouvrez un **nouveau** terminal, puis `relay doctor` | idem | idem |

Si l'étape 1 échoue ou affiche une version inférieure à 3.11, voir [Python est introuvable](#python-est-introuvable) ou [Python est trop ancien](#python-est-trop-ancien).
Si vous avez déjà une copie du dépôt (un `git clone` ou le ZIP téléchargé), sautez l'étape 2 et lancez l'étape 3 dans ce dossier.

Puis **redémarrez Claude Code ou votre éditeur**, pour que ses hooks trouvent `relay`, et continuez avec [Claude Code et Codex](#claude-code-et-codex).

## Ce que fait install.py

Il n'utilise que la bibliothèque standard de Python, n'utilise jamais `sudo` et installe pour votre utilisateur seulement.

1. Vérifie la version de Python et dit quoi installer si elle est trop ancienne.
2. Installe Relay avec **pipx** si vous l'avez, sinon avec **uv**, sinon dans un environnement privé ; si l'un échoue, il essaie le suivant
   (`%LOCALAPPDATA%\relay\venv` sous Windows, `~/.local/share/relay/venv` ailleurs, lié comme `~/.local/bin/relay`).
   Choisissez avec `--method pipx|uv|venv`.
3. Installe depuis le dossier où il se trouve quand c'est une copie du dépôt, sinon depuis l'archive GitHub de la
   branche principale (git n'est pas nécessaire). `--source` choisit une autre origine.
4. Lance `relay --version` pour prouver qu'il démarre, puis vous dit si `relay` est dans le PATH.
   Avec `--add-to-path`, il ajoute le dossier pour vous : le PATH utilisateur dans le registre Windows, ou une ligne marquée dans `~/.bashrc`, `~/.zshrc` ou les réglages de fish.
5. Si pip échoue, il lit la sortie de pip et renvoie à la section correspondante ci-dessous.

`--dry-run` montre les commandes sans les lancer. `--uninstall` supprime ce qu'il a installé.

## Autres méthodes

| Outil | Commande |
|---|---|
| pipx | `pipx install "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| uv | `uv tool install "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| Depuis une copie du dépôt | `pipx install .` ou `uv tool install .` |
| pip seul, dans un environnement virtuel que vous gérez | `python -m pip install .` |

pipx et uv mettent `relay` dans leur propre dossier ; `pipx ensurepath` ou `uv tool update-shell` l'ajoute au PATH.
N'utilisez pas `sudo pip install` : voir [Droits insuffisants](#droits-insuffisants).

Le job `install` de la CI de ce dépôt lance install.py avec chacune de ses trois méthodes, puis `relay doctor` et `relay init`, sous Windows, macOS (Intel) et Ubuntu.

## Mise à jour

Relancez la même commande d'installation (`py install.py` / `python3 install.py`, ou `pipx install --force ...`, ou
`uv tool install --reinstall ...`). Puis `relay --version` et `relay doctor`. La mémoire des projets dans chaque dossier `.relay/` est conservée.

## Désinstallation

Dans chaque projet où vous voulez supprimer la mémoire de Relay : `relay uninstall --yes`. Puis supprimez le programme :
`py install.py --uninstall` (ou `python3 install.py --uninstall`), ou `pipx uninstall project-relay`, ou `uv tool uninstall project-relay`.
Si vous avez ajouté le dossier de Relay au PATH, retirez cette entrée (install.py marque sa ligne avec `# added by Relay's install.py`).

## Claude Code et Codex

- **Claude Code :** `/plugin marketplace add <chemin de votre copie du dépôt>`, puis `/plugin install relay@relay`. Détails : [CLAUDE_CODE.md](CLAUDE_CODE.md).
- **Codex :** `relay codex-skill --write`, puis redémarrez Codex. Jamais testé dans un vrai Codex. Détails : [CODEX.md](CODEX.md).
- **Ensuite, dans un projet :** `relay init`, et `relay dashboard` pour la vue web locale. Sa page Guide vous accompagne pas à pas.

## Si quelque chose ne va pas

Lisez d'abord les dernières lignes affichées par l'installateur, puis lancez `relay doctor` si `relay` démarre : il affiche `FIX` avec la
commande qui répare chaque problème. Chaque entrée ci-dessous dit d'où vient le texte du message : **reproduit** (lancé sur une vraie
machine pendant la rédaction de ce guide), **tiré du code de pip ou de Python**, ou **décrit** (nous ne l'avons pas reproduit ; le symptôme est décrit).

### Python est introuvable

- **Windows.** Taper `python` ouvre le Microsoft Store, ou affiche un message (dans votre langue) disant que Python est introuvable
  et renvoyant au Store ; le code de sortie n'est pas nul. (Reproduit. Ce `python` est un raccourci de Windows, pas Python.)
  Installez Python depuis https://www.python.org/downloads/ en cochant **Add python.exe to PATH**, ou lancez `winget install Python.Python.3.13`.
  Utilisez ensuite `py` (le lanceur Python), qui fonctionne même quand `python` ne fonctionne pas. Pour faire taire le raccourci :
  Paramètres > Applications > Paramètres avancés des applications > Alias d'exécution d'application, désactivez `python.exe` et `python3.exe`.
- **macOS.** `python3` peut proposer d'installer les Command Line Tools (décrit). Acceptez, ou installez Python avec `brew install python@3.13` ou depuis python.org.
- **Linux.** Utilisez votre gestionnaire de paquets, par exemple `sudo apt install python3 python3-venv` ou `sudo dnf install python3`.

### Python est trop ancien

pip affiche (reproduit) : `ERROR: Package 'project-relay' requires a different Python: 3.10.0 not in '>=3.11'`.
install.py le dit avant que pip ne démarre. Installez la 3.11 ou plus récente à côté de l'ancienne (ne supprimez pas le Python du système sous Linux ou macOS),
puis lancez l'installateur avec celle-ci : `py -3.13 install.py`, `python3.13 install.py` ou `python3.12 install.py`.
Si votre distribution ne propose pas de paquet Python plus récent, utilisez `uv`, qui peut récupérer son propre Python :
`uv tool install --python 3.13 "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"`.

### Plusieurs Python, et pip installe dans le mauvais

Décrit. `pip install` a fonctionné mais `relay` manque, ou un vieux `relay` se lance. `pip` peut appartenir à un autre Python que `python`.
Lancez toujours pip via le Python voulu : `py -m pip ...` ou `python3 -m pip ...`. install.py le fait pour vous.

### externally-managed-environment

pip refuse avec `error: externally-managed-environment` (de pip ; la règle est la PEP 668) sur les Debian, Ubuntu, Fedora récents et le Python de Homebrew.
Cela protège le Python du système. install.py n'installe jamais dans ce Python ; si vous l'avez vu en utilisant pip vous-même, utilisez plutôt install.py, pipx ou uv.
Ne passez pas `--break-system-packages`.

### Pas de module venv

Sous Debian et Ubuntu, le module venv est un paquet séparé ; le message de Python dit `ensurepip is not available` (du module venv de CPython)
et nomme le paquet. Installez-le selon votre version : `sudo apt install python3-venv` ou `sudo apt install python3.12-venv`.
Ou installez pipx (`sudo apt install pipx`) et relancez install.py : il utilisera pipx.

### Aucun paquet compatible

pip dit `Could not find a version that satisfies` une dépendance (de pip). En général un Python non pris en charge (par exemple une 3.15 de préversion)
ou une plateforme inhabituelle. Des paquets prêts à l'emploi existent pour chaque dépendance pour Python 3.11 à 3.14 sous Windows (x64 et ARM64),
macOS (Intel et Apple Silicon) et Linux avec glibc (x86-64 et ARM64), vérifié sur PyPI le 2026-12-16. Utilisez l'une de ces versions de Python.

### Un compilateur est nécessaire

Décrit. pip commence à compiler une dépendance depuis les sources et échoue, en citant `Microsoft Visual C++` sous Windows ou `gcc` / `cc` ailleurs.
Cela n'arrive que lorsqu'aucun paquet prêt ne convient, voir [Aucun paquet compatible](#aucun-paquet-compatible). Sous Alpine Linux (musl),
`watchdog` n'a pas de paquet prêt : d'abord `apk add build-base python3-dev`. Sous macOS : `xcode-select --install`.
Sous Windows, plutôt que d'installer les Build Tools, utilisez un Python standard de python.org.

### Droits insuffisants

Décrit. pip ne peut pas écrire dans un dossier système. N'utilisez ni `sudo pip` ni un terminal administrateur : cela mélange Relay au Python du système
et peut casser des outils système. install.py, pipx et uv installent pour votre utilisateur seulement. Si votre dossier personnel lui-même n'est pas modifiable, demandez à votre administrateur,
ou réglez `--dir` sur un dossier qui vous appartient.

### Environnements conda

Décrit. Dans un environnement conda activé, `python -m pip install .` fonctionne, mais `relay` n'existe que tant que cet environnement est actif,
donc les hooks de Claude Code ne le trouveront pas. Préférez install.py avec un Python de python.org, ou pipx.

### pipx refuse son dossier

Les versions récentes de pipx refusent d'enregistrer leurs données quand un autre compte peut modifier le dossier de pipx. Le message commence par
`Cannot save pipx metadata for project-relay` (vu sur les runners Ubuntu et macOS de GitHub, où le dossier de pipx est partagé).
install.py essaie alors uv, puis son propre environnement, tout seul. Pour réparer pipx, suivez ce que dit son message : retirez au groupe et aux
autres le droit d'écriture sur le dossier qu'il nomme, ou réglez `PIPX_HOME` et `PIPX_BIN_DIR` sur des dossiers que vous seul pouvez modifier. Ou utilisez `--method venv`.

### Problèmes de réseau

Décrit. Les messages contiennent `CERTIFICATE_VERIFY_FAILED`, `ProxyError`, `Failed to establish a new connection` ou un délai dépassé.
- **Proxy d'entreprise :** définissez-le avant d'installer. PowerShell : `$env:HTTPS_PROXY = "http://proxy.example:8080"`. macOS et Linux : `export HTTPS_PROXY=http://proxy.example:8080`.
- **Erreurs de certificat** (un proxy ou un antivirus qui inspecte HTTPS) : demandez au service informatique le fichier du certificat racine de l'entreprise, puis `$env:PIP_CERT = "C:\chemin\entreprise.pem"` ou `export PIP_CERT=/chemin/entreprise.pem`. Évitez de désactiver la vérification.
- **GitHub bloqué :** téléchargez le ZIP du dépôt autrement, décompressez-le et lancez install.py dans le dossier : seul pypi.org est alors nécessaire.
- **Pas d'internet du tout :** sur une machine connectée avec le même système et la même version de Python, lancez `python -m pip wheel . -w wheels` dans le dossier du dépôt,
  copiez le dossier `wheels`, puis `python -m pip install --no-index --find-links wheels project-relay` dans un environnement virtuel.

### git est introuvable

pip affiche (reproduit) : `ERROR: Cannot find command 'git' - do you have 'git' installed and in your PATH?`. Vous avez utilisé une adresse `git+https://`.
Utilisez plutôt l'adresse du ZIP (ce que fait install.py), ou installez git (`winget install Git.Git`, `xcode-select --install`, `sudo apt install git`).
Relay lui-même fonctionne sans git, avec moins d'historique.

### relay est introuvable après l'installation

- PowerShell (reproduit) indique que le terme `relay` n'est pas reconnu, avec `CommandNotFoundException`. bash affiche `relay: command not found` (reproduit) ; zsh et fish disent la même chose à leur façon.
- pip a peut-être prévenu que le dossier `is not on PATH` (de pip).

Cause : le dossier qui contient `relay` n'est pas dans le PATH, ou ce terminal a été ouvert avant le changement du PATH.
1. Ouvrez un **nouveau** terminal (sous Windows, une nouvelle fenêtre, pas un nouvel onglet d'une fenêtre ouverte avant le changement).
2. Relancez l'installateur avec `--add-to-path`, ou ajoutez vous-même le dossier qu'il a affiché :
   - PowerShell : `[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path','User') + ';<dossier>', 'User')`
   - bash : `echo 'export PATH="<dossier>:$PATH"' >> ~/.bashrc` · zsh : pareil avec `~/.zshrc` · fish : `fish_add_path <dossier>`
3. Vérifiez avec `relay --version`.

### Un autre relay passe avant

Décrit. `relay --version` affiche une version plus ancienne, ou un autre programme répond. Listez toutes les copies : `where.exe relay` (Windows) ou `which -a relay`.
Supprimez l'ancienne (`pipx uninstall project-relay`, `uv tool uninstall project-relay`, `python -m pip uninstall project-relay`), ou placez le dossier de Relay plus tôt dans le PATH.
`relay doctor` le signale comme `relay on PATH is this version`. install.py refuse de remplacer un `~/.local/bin/relay` qu'il n'a pas créé.

### Fichier en cours d'utilisation sous Windows

Décrit. Une mise à jour échoue avec `Access is denied` sur `relay.exe` : Relay tourne (un tableau de bord, ou le hook d'un agent). Arrêtez le tableau de bord (Ctrl+C), fermez Claude Code et relancez l'installateur.

### Disque plein

Décrit. `No space left on device` : libérez de la place. Installé avec pipx sous Windows, Relay et ses dépendances occupent 24 Mo (mesuré) ; un environnement privé ajoute pip, et le cache de téléchargement de pip a aussi besoin de place, gardez donc environ 100 Mo libres.

### PowerShell bloque les scripts

Décrit. L'activation d'un environnement virtuel avec `Activate.ps1` échoue car l'exécution de scripts est désactivée. install.py n'a pas besoin d'activation.
Si vous gérez votre propre environnement, lancez directement son programme (`.venv\Scripts\relay.exe`), ou autorisez vos propres scripts avec
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### Chemins longs, OneDrive ou caractères spéciaux dans le dossier utilisateur

Décrit. Erreurs de chemin trop long, fichiers verrouillés pendant la synchronisation, ou caractères qui font échouer un outil. Installez dans un dossier local court :
`py install.py --dir C:\relay\venv --add-to-path`. Évitez les dossiers synchronisés par OneDrive pour l'environnement ; celui par défaut (`%LOCALAPPDATA%`) n'est pas synchronisé.

### Claude Code signale une erreur de hook au démarrage de la session

Le plugin lance `relay` au démarrage de la session, à chaque message et à la fin de chaque tour. Si Claude Code ne le trouve pas,
il affiche une seule erreur de hook au démarrage de la session, dans les mots de votre shell ; les autres hooks se terminent en silence (observé en session réelle).
- Fermez complètement Claude Code et redémarrez-le après l'installation, pour qu'il lise le nouveau PATH.
- Sous macOS, les applications lancées depuis le Dock ou le Finder peuvent ne pas lire `~/.zshrc`. Lancez Claude Code depuis un terminal où `relay --version` fonctionne.
- Dans ce terminal, `relay doctor` doit afficher `ok   relay on PATH`.

### Le plugin Claude Code ne s'installe pas

Décrit. `/plugin marketplace add` attend le dossier qui contient `.claude-plugin/`, avec son chemin complet. Ensuite, `/plugin install relay@relay`.

### Les hooks n'affichent rien

Les hooks n'agissent que dans les projets initialisés et de confiance sur cette machine. Lancez `relay init` dans le projet ; `relay doctor` y affiche `hooks trust this project`.

### Codex ne voit pas la skill

Décrit ; la prise en charge de Codex n'est pas testée. `relay codex-skill --write` écrit `~/.agents/skills/project-relay/SKILL.md`
(ou `./.agents/...` avec `--project`). Redémarrez Codex et demandez-lui d'utiliser `$project-relay`.

### Tableau de bord : le port est occupé

Relay affiche (reproduit, avec le port demandé et la raison du système dans votre langue) : `relay: cannot listen on port 8798 (...): try relay dashboard --port 0`. Un autre programme utilise le port ; `--port 0` en choisit un libre.

### Tableau de bord : aucun navigateur ne s'ouvre

WSL, SSH ou un serveur sans bureau. Lancez `relay dashboard --no-browser` et ouvrez l'adresse affichée dans un navigateur sur la même machine.
Il n'écoute que sur 127.0.0.1 ; depuis un autre ordinateur, utilisez une redirection SSH : `ssh -L 8787:127.0.0.1:8787 <hôte>`, puis ouvrez l'adresse en local.
Si un pare-feu pose une question sur Relay, il n'a pas besoin d'accès au réseau.

### Une ancienne version tourne encore après la mise à jour

`relay --version` affiche l'ancien numéro : relancez l'installateur, ou `pipx install --force ...` / `uv tool install --reinstall ...`,
puis voir [Un autre relay passe avant](#un-autre-relay-passe-avant). Redémarrez ensuite Claude Code.

### WSL

Décrit. Windows et WSL sont des systèmes séparés : si votre agent y tourne, installez Relay dans WSL en suivant les étapes Linux.

### Autre chose a échoué

Ouvrez une issue avec : votre système et votre version de Python, les 20 dernières lignes de la sortie de l'installateur et la sortie de `relay doctor`.
Retirez-en d'abord votre nom d'utilisateur et vos chemins.
