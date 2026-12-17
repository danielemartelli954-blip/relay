# Installazione

> Traduzione di [INSTALLATION.md](../INSTALLATION.md). In caso di differenze vale il testo inglese. I messaggi di errore restano in inglese, come li stampano gli strumenti.

Relay è un programma a riga di comando scritto in Python. Non è ancora su PyPI; si installa da questo repository.
Ogni problema che conosciamo è elencato in [Se qualcosa va storto](#se-qualcosa-va-storto), con la soluzione.

## La via breve

Serve **Python 3.11 o più recente**. Controlla prima:

| | Windows (PowerShell) | macOS | Linux |
|---|---|---|---|
| 1. Controlla Python | `py --version` | `python3 --version` | `python3 --version` |
| 2. Scarica l'installer | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` | come su macOS |
| 3. Installa | `py install.py --add-to-path` | `python3 install.py --add-to-path` | `python3 install.py --add-to-path` |
| 4. Controlla | apri un **nuovo** terminale, poi `relay doctor` | uguale | uguale |

Se il passo 1 non funziona o mostra una versione inferiore alla 3.11, vedi [Python non viene trovato](#python-non-viene-trovato) o [Versione di Python troppo vecchia](#versione-di-python-troppo-vecchia).
Se hai già una copia del repository (un `git clone` o lo ZIP scaricato), salta il passo 2 ed esegui il passo 3 dentro quella cartella.

Poi **riavvia Claude Code o il tuo editor**, così i suoi hook trovano `relay`, e continua con [Claude Code e Codex](#claude-code-e-codex).

## Cosa fa install.py

Usa solo la libreria standard di Python, non usa mai `sudo` e installa solo per il tuo utente.

1. Controlla la versione di Python e, se è troppo vecchia, dice cosa installare.
2. Installa Relay con **pipx** se ce l'hai, altrimenti con **uv**, altrimenti in un ambiente privato; se uno fallisce prova il successivo
   (`%LOCALAPPDATA%\relay\venv` su Windows, `~/.local/share/relay/venv` altrove, collegato come `~/.local/bin/relay`).
   Scegli con `--method pipx|uv|venv`.
3. Installa dalla cartella in cui si trova quando è una copia del repository, altrimenti dall'archivio di GitHub del
   branch principale (git non serve). `--source` sceglie un'altra origine.
4. Esegue `relay --version` per provare che parte, poi ti dice se `relay` è nel PATH.
   Con `--add-to-path` aggiunge la cartella per te: il PATH utente nel registro di Windows, oppure una riga marcata in `~/.bashrc`, `~/.zshrc` o nelle impostazioni di fish.
5. Se pip fallisce, legge l'output di pip e indica la sezione corrispondente qui sotto.

`--dry-run` mostra i comandi senza eseguirli. `--uninstall` rimuove ciò che ha installato.

## Altri modi

| Strumento | Comando |
|---|---|
| pipx | `pipx install "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| uv | `uv tool install "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| Da una copia del repository | `pipx install .` oppure `uv tool install .` |
| pip semplice, dentro un ambiente virtuale gestito da te | `python -m pip install .` |

pipx e uv mettono `relay` in una loro cartella; `pipx ensurepath` o `uv tool update-shell` la aggiunge al PATH.
Non usare `sudo pip install`: vedi [Permesso negato](#permesso-negato).

Il job `install` della CI di questo repository esegue install.py con ciascuno dei suoi tre metodi, poi `relay doctor` e `relay init`, su Windows, macOS (Intel) e Ubuntu.

## Aggiornamento

Esegui di nuovo lo stesso comando di installazione (`py install.py` / `python3 install.py`, oppure `pipx install --force ...`, oppure
`uv tool install --reinstall ...`). Poi `relay --version` e `relay doctor`. La memoria dei progetti in ogni cartella `.relay/` viene conservata.

## Disinstallazione

In ogni progetto in cui vuoi rimuovere la memoria di Relay: `relay uninstall --yes`. Poi rimuovi il programma:
`py install.py --uninstall` (o `python3 install.py --uninstall`), oppure `pipx uninstall project-relay`, oppure `uv tool uninstall project-relay`.
Se hai aggiunto la cartella di Relay al PATH, rimuovi quella voce (install.py marca la sua riga con `# added by Relay's install.py`).

## Claude Code e Codex

- **Claude Code:** `/plugin marketplace add <percorso della tua copia del repository>`, poi `/plugin install relay@relay`. Dettagli: [CLAUDE_CODE.md](CLAUDE_CODE.md).
- **Codex:** `relay codex-skill --write`, poi riavvia Codex. Mai testato in un Codex reale. Dettagli: [CODEX.md](CODEX.md).
- **Poi, in un progetto:** `relay init`, e `relay dashboard` per la vista web locale. La sua pagina Guide ti accompagna in tutto.

## Se qualcosa va storto

Leggi prima le ultime righe stampate dall'installer, poi esegui `relay doctor` se `relay` parte: stampa `FIX` con il
comando che ripara ogni problema. Ogni voce qui sotto dice da dove viene il testo del messaggio: **riprodotto** (eseguito su un computer
reale mentre scrivevamo questa guida), **dal codice di pip o di Python**, oppure **descritto** (non l'abbiamo riprodotto; il sintomo è descritto).

### Python non viene trovato

- **Windows.** Scrivere `python` apre il Microsoft Store, oppure stampa un messaggio (nella tua lingua) che dice che Python non è stato trovato
  e rimanda allo Store; il codice di uscita è diverso da zero. (Riprodotto. Quel `python` è una scorciatoia di Windows, non Python.)
  Installa Python da https://www.python.org/downloads/ e spunta **Add python.exe to PATH**, oppure esegui `winget install Python.Python.3.13`.
  Poi usa `py` (il launcher di Python), che funziona anche quando `python` non funziona. Per disattivare la scorciatoia:
  Impostazioni > App > Impostazioni app avanzate > Alias di esecuzione app, disattiva `python.exe` e `python3.exe`.
- **macOS.** `python3` può proporre di installare i Command Line Tools (descritto). Accetta, oppure installa Python con `brew install python@3.13` o da python.org.
- **Linux.** Usa il gestore di pacchetti, per esempio `sudo apt install python3 python3-venv` o `sudo dnf install python3`.

### Versione di Python troppo vecchia

pip stampa (riprodotto): `ERROR: Package 'project-relay' requires a different Python: 3.10.0 not in '>=3.11'`.
install.py lo dice prima che pip parta. Installa la 3.11 o più recente accanto alla vecchia (non rimuovere il Python di sistema su Linux o macOS),
poi esegui l'installer con quella: `py -3.13 install.py`, `python3.13 install.py` oppure `python3.12 install.py`.
Se la tua distribuzione non offre un pacchetto di Python più recente, usa `uv`, che può scaricare un suo Python:
`uv tool install --python 3.13 "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"`.

### Più versioni di Python, e pip installa in quella sbagliata

Descritto. `pip install` ha funzionato ma `relay` manca, oppure parte un `relay` vecchio. `pip` può appartenere a un Python diverso da `python`.
Esegui sempre pip tramite il Python che intendi: `py -m pip ...` o `python3 -m pip ...`. install.py lo fa per te.

### externally-managed-environment

pip rifiuta con `error: externally-managed-environment` (da pip; la regola è la PEP 668) su Debian, Ubuntu, Fedora recenti e sul Python di Homebrew.
Protegge il Python del sistema. install.py non installa mai in quel Python; se l'hai visto usando pip da solo, usa invece install.py, pipx o uv.
Non passare `--break-system-packages`.

### Manca il modulo venv

Su Debian e Ubuntu il modulo venv è un pacchetto separato; il messaggio di Python dice `ensurepip is not available` (dal modulo venv di CPython)
e nomina il pacchetto. Installalo, secondo la tua versione: `sudo apt install python3-venv` o `sudo apt install python3.12-venv`.
Oppure installa pipx (`sudo apt install pipx`) ed esegui di nuovo install.py: userà pipx.

### Nessun pacchetto compatibile

pip dice `Could not find a version that satisfies` un requisito (da pip). Di solito è un Python non supportato (per esempio una 3.15 di prova)
o una piattaforma insolita. Esistono pacchetti pronti per ogni dipendenza per Python dalla 3.11 alla 3.14 su Windows (x64 e ARM64),
macOS (Intel e Apple Silicon) e Linux con glibc (x86-64 e ARM64), verificato su PyPI il 2026-12-16. Usa una di quelle versioni di Python.

### Serve un compilatore

Descritto. pip inizia a compilare una dipendenza dal sorgente e fallisce, citando `Microsoft Visual C++` su Windows o `gcc` / `cc` altrove.
Succede solo quando nessun pacchetto pronto è adatto, vedi [Nessun pacchetto compatibile](#nessun-pacchetto-compatibile). Su Alpine Linux (musl)
`watchdog` non ha un pacchetto pronto: prima `apk add build-base python3-dev`. Su macOS: `xcode-select --install`.
Su Windows, invece di installare i Build Tools, usa un Python standard da python.org.

### Permesso negato

Descritto. pip non può scrivere in una cartella di sistema. Non usare `sudo pip` né un terminale da amministratore: mescola Relay al Python del sistema
e può rompere strumenti di sistema. install.py, pipx e uv installano solo per il tuo utente. Se la tua cartella utente stessa non è scrivibile, chiedi all'amministratore,
oppure imposta `--dir` su una cartella tua.

### Ambienti conda

Descritto. Dentro un ambiente conda attivato, `python -m pip install .` funziona, ma `relay` esiste solo finché quell'ambiente è attivo,
quindi gli hook di Claude Code non lo troveranno. Preferisci install.py con un Python di python.org, oppure pipx.

### pipx rifiuta la sua cartella

Le versioni recenti di pipx si rifiutano di salvare i loro dati quando un altro account può modificare la cartella di pipx. Il messaggio inizia con
`Cannot save pipx metadata for project-relay` (visto sui runner Ubuntu e macOS di GitHub, dove la cartella di pipx è condivisa).
install.py allora prova da solo uv, poi il suo ambiente. Per sistemare pipx, segui ciò che dice il suo messaggio: togli i permessi di scrittura a gruppo e
altri sulla cartella che nomina, oppure imposta `PIPX_HOME` e `PIPX_BIN_DIR` su cartelle che solo tu puoi modificare. Oppure usa `--method venv`.

### Problemi di rete

Descritto. I messaggi contengono `CERTIFICATE_VERIFY_FAILED`, `ProxyError`, `Failed to establish a new connection` o un timeout.
- **Proxy aziendale:** impostalo prima di installare. PowerShell: `$env:HTTPS_PROXY = "http://proxy.example:8080"`. macOS e Linux: `export HTTPS_PROXY=http://proxy.example:8080`.
- **Errori di certificato** (un proxy o un antivirus che ispeziona HTTPS): chiedi al reparto IT il file del certificato radice aziendale, poi `$env:PIP_CERT = "C:\percorso\azienda.pem"` o `export PIP_CERT=/percorso/azienda.pem`. Evita di disattivare la verifica.
- **GitHub bloccato:** scarica lo ZIP del repository in un altro modo, scompattalo ed esegui install.py dentro la cartella: a quel punto serve solo pypi.org.
- **Nessuna connessione:** su un computer collegato con lo stesso sistema e la stessa versione di Python, esegui `python -m pip wheel . -w wheels` nella cartella del repository,
  copia la cartella `wheels`, poi `python -m pip install --no-index --find-links wheels project-relay` dentro un ambiente virtuale.

### git non viene trovato

pip stampa (riprodotto): `ERROR: Cannot find command 'git' - do you have 'git' installed and in your PATH?`. Hai usato un indirizzo `git+https://`.
Usa invece l'indirizzo dello ZIP (come fa install.py), oppure installa git (`winget install Git.Git`, `xcode-select --install`, `sudo apt install git`).
Relay funziona anche senza git, con meno storia.

### relay non viene trovato dopo l'installazione

- PowerShell (riprodotto) dice che il termine `relay` non è riconosciuto, con `CommandNotFoundException`. bash stampa `relay: command not found` (riprodotto); zsh e fish dicono lo stesso a modo loro.
- pip può aver avvisato che la cartella `is not on PATH` (da pip).

Causa: la cartella che contiene `relay` non è nel PATH, oppure questo terminale è stato aperto prima che il PATH cambiasse.
1. Apri un **nuovo** terminale (su Windows una nuova finestra, non una nuova scheda di una finestra aperta prima della modifica).
2. Esegui di nuovo l'installer con `--add-to-path`, oppure aggiungi tu la cartella che ha stampato:
   - PowerShell: `[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path','User') + ';<cartella>', 'User')`
   - bash: `echo 'export PATH="<cartella>:$PATH"' >> ~/.bashrc` · zsh: lo stesso con `~/.zshrc` · fish: `fish_add_path <cartella>`
3. Controlla con `relay --version`.

### Un altro relay si mette in mezzo

Descritto. `relay --version` mostra una versione più vecchia, oppure risponde un altro programma. Elenca tutte le copie: `where.exe relay` (Windows) o `which -a relay`.
Rimuovi quella vecchia (`pipx uninstall project-relay`, `uv tool uninstall project-relay`, `python -m pip uninstall project-relay`), oppure sposta la cartella di Relay più avanti nel PATH.
`relay doctor` lo segnala come `relay on PATH is this version`. install.py si rifiuta di sostituire un `~/.local/bin/relay` che non ha creato lui.

### File in uso su Windows

Descritto. Un aggiornamento fallisce con `Access is denied` su `relay.exe`: Relay è in esecuzione (una dashboard o l'hook di un agente). Ferma la dashboard (Ctrl+C), chiudi Claude Code ed esegui di nuovo l'installer.

### Disco pieno

Descritto. `No space left on device`: libera spazio. Installato con pipx su Windows, Relay con le sue dipendenze occupa 24 MB (misurato); un ambiente privato aggiunge pip, e anche la cache dei download di pip ha bisogno di spazio, quindi tieni liberi circa 100 MB.

### PowerShell blocca gli script

Descritto. L'attivazione di un ambiente virtuale con `Activate.ps1` fallisce perché l'esecuzione di script è disattivata. install.py non ha bisogno di attivazione.
Se gestisci un tuo ambiente, esegui direttamente il suo programma (`.venv\Scripts\relay.exe`), oppure consenti i tuoi script con
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### Percorsi lunghi, OneDrive o caratteri speciali nella cartella utente

Descritto. Errori su un percorso troppo lungo, file bloccati durante la sincronizzazione o caratteri che mandano in errore uno strumento. Installa in una cartella locale breve:
`py install.py --dir C:\relay\venv --add-to-path`. Evita le cartelle sincronizzate con OneDrive per l'ambiente; quella predefinita (`%LOCALAPPDATA%`) non è sincronizzata.

### Claude Code segnala un errore di hook all'avvio della sessione

Il plugin esegue `relay` all'avvio della sessione, a ogni messaggio e alla fine di ogni turno. Se Claude Code non lo trova,
mostra un solo errore di hook all'avvio della sessione, con le parole della tua shell; gli altri hook terminano in silenzio (osservato in una sessione reale).
- Chiudi completamente Claude Code e riavvialo dopo l'installazione, così legge il nuovo PATH.
- Su macOS, le app avviate dal Dock o dal Finder possono non leggere `~/.zshrc`. Avvia Claude Code da un terminale in cui `relay --version` funziona.
- In quel terminale, `relay doctor` deve mostrare `ok   relay on PATH`.

### Il plugin per Claude Code non si installa

Descritto. `/plugin marketplace add` vuole la cartella che contiene `.claude-plugin/`, indicata con il percorso completo. Dopo, `/plugin install relay@relay`.

### Gli hook non stampano nulla

Gli hook agiscono solo nei progetti inizializzati e fidati su questo computer. Esegui `relay init` nel progetto; lì `relay doctor` mostra `hooks trust this project`.

### Codex non vede la skill

Descritto; il supporto per Codex non è testato. `relay codex-skill --write` scrive `~/.agents/skills/project-relay/SKILL.md`
(o `./.agents/...` con `--project`). Riavvia Codex e chiedigli di usare `$project-relay`.

### Dashboard: la porta è occupata

Relay stampa (riprodotto, con la porta che hai chiesto e il motivo del sistema nella tua lingua): `relay: cannot listen on port 8798 (...): try relay dashboard --port 0`. Un altro programma usa la porta; `--port 0` ne sceglie una libera.

### Dashboard: non si apre nessun browser

WSL, SSH o un server senza desktop. Esegui `relay dashboard --no-browser` e apri l'indirizzo stampato in un browser sullo stesso computer.
Ascolta solo su 127.0.0.1; da un altro computer usa l'inoltro SSH: `ssh -L 8787:127.0.0.1:8787 <host>`, poi apri l'indirizzo in locale.
Se un firewall chiede di Relay, non ha bisogno di accesso alla rete.

### Dopo l'aggiornamento parte ancora una versione vecchia

`relay --version` mostra il numero vecchio: esegui di nuovo l'installer, oppure `pipx install --force ...` / `uv tool install --reinstall ...`,
poi vedi [Un altro relay si mette in mezzo](#un-altro-relay-si-mette-in-mezzo). Dopo, riavvia Claude Code.

### WSL

Descritto. Windows e WSL sono sistemi separati: se il tuo agente gira lì, installa Relay dentro WSL seguendo i passi per Linux.

### Qualcos'altro non ha funzionato

Apri una issue con: il tuo sistema e la versione di Python, le ultime 20 righe dell'output dell'installer e l'output di `relay doctor`.
Prima togli il tuo nome utente e i percorsi.
