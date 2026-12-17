# Piattaforme supportate e compatibilità

> Traduzione di [SUPPORTED_PLATFORMS.md](../SUPPORTED_PLATFORMS.md). In caso di differenze vale il testo inglese.

Ogni riga dice come lo si sa. **Testato** vuol dire un'esecuzione reale del flusso di lavoro su quella piattaforma durante il lavoro per questa versione
(indicata sotto). **CI** vuol dire che i test automatici girano lì a ogni push, ma nessuno ha usato Relay lì a mano.
**Supportato** vuol dire che dovrebbe funzionare ed è coperto da test che non dipendono dalla piattaforma. **Sperimentale** vuol dire
che funziona nelle prove fatte ma ha lacune note. **Non verificato** vuol dire che nessuno l'ha eseguito. Niente è indicato come supportato
senza una di queste prove.

Stato al 2026-12-16, Relay 0.4.0 più le modifiche non ancora rilasciate in CHANGELOG.md.

## Sistemi operativi e Python

| Piattaforma | Installazione (install.py, pipx, uv) | Suite di test | Usato a mano | Stato |
|---|---|---|---|---|
| Windows 11, Python 3.13 | CI e a mano | CI (3.11, 3.13) e in locale | sì: ogni flusso qui sotto, sessioni reali di Claude Code | **Testato** |
| Windows, Python 3.11 | CI | CI | no | Supportato |
| macOS 15 (runner Intel), Python 3.11 / 3.13 | CI | CI | no | Solo CI |
| macOS su Apple silicon | no | no (non in CI) | no | Non verificato |
| Ubuntu (runner più recente), Python 3.11 / 3.13 | CI | CI | no | Solo CI |
| Altre distribuzioni Linux, Alpine (musl) | no | no | no | Non verificato; i pacchetti di tree-sitter potrebbero richiedere un compilatore |
| Python 3.10 o precedenti | rifiutato da install.py con una spiegazione | n/d | n/d | Non supportato |
| Python 3.14 | no | no | no | Non verificato |

## Agenti

| Integrazione | Prove | Stato |
|---|---|---|
| Plugin per Claude Code (hook: SessionStart, UserPromptSubmit, Stop, PreCompact, SessionEnd) | Sessioni reali headless di Claude Code 2.1.334 su Windows: ripresa, salvataggio, due sessioni attive sullo stesso file, `/compact` e recupero ([BENCHMARK.md](../BENCHMARK.md)) | **Testato** su Windows |
| Skill per Claude Code (`/relay`) | Stesse prove: la skill è stata caricata e seguita per riprendere e salvare | **Testato** su Windows |
| Hook Notification di Claude Code (richiesta di permesso) | Non scatta in modalità headless; coperto solo da dati simulati nei test | Non verificato |
| Hook PreToolUse di Claude Code (politica strict) | Solo dati simulati nei test | Sperimentale |
| Skill per Codex e blocco AGENTS.md | Installati e visti in anteprima da comandi e test; mai eseguiti in una sessione reale di Codex | **Non verificato** |
| Altri agenti (adattatori in examples/adapters) | Esempi con test su dati simulati | Sperimentale |

## Repository e progetti

Tutte le righe qui sotto sono coperte da `tests/test_release_lab.py`, che costruisce il progetto e usa la vera riga di comando; girano in CI su tutti e tre i sistemi.

| Caso | Cosa si controlla | Stato |
|---|---|---|
| Repository Git | init, update, fatti messi in dubbio quando il codice cambia | Supportato |
| Cartella senza Git | stesso flusso, storia dalle istantanee di Relay | Supportato |
| Cambio di branch | i fatti messi in dubbio su un branch tornano validi quando si torna indietro | Supportato |
| Worktree Git collegati | ogni worktree ha la sua memoria; la coordinazione è condivisa | Supportato |
| Monorepo con pacchetti annidati (TS, Python, Go) | init, import seguiti tra pacchetti | Supportato |
| Albero sintetico di 1.500 file; copia di 2.316 file della libreria standard di Python (misurata) | init e update; tempi in [BENCHMARK.md](../BENCHMARK.md) | Supportato |
| Unicode e spazi nei nomi di cartelle e file | con e senza git | Supportato |
| Nomi di file di 120 caratteri | | Supportato; i percorsi Windows oltre 260 caratteri non sono testati |
| File oltre 500 KB e file binari | saltati, mai bloccanti | Supportato |
| File di segreti (.env, chiavi, credenziali) | mai letti né salvati | Supportato (in base al nome del file; non analizza il contenuto) |
| Link simbolici che escono dal progetto | non seguiti | Supportato: testato in CI su tutti e tre i sistemi (in locale su Windows il test viene saltato senza il diritto di creare link simbolici) |
| Più processi relay insieme | 12 scritture simultanee, nulla perso | Supportato |
| Scrittura interrotta, database danneggiato | annullata; danno segnalato; il ripristino conserva la copia danneggiata | Supportato |
| Unità di rete, cartelle sincronizzate nel cloud (OneDrive, Dropbox) | il blocco di SQLite lì è inaffidabile | Non verificato; da evitare |

## Componenti

| Componente | Distribuito in | Richiede | Stato |
|---|---|---|---|
| Nucleo di Relay (CLI, memoria, handoff, preflight, coordinazione) | il pacchetto `project-relay` | Python 3.11+, git facoltativo | Alpha, testato |
| Dashboard (`relay dashboard`) | lo stesso pacchetto; server HTTP della libreria standard, nessuna dipendenza in più | un browser; nessun account, nessuna rete | Alpha, coperta da test unitari, di API e con browser headless |
| Plugin e skill per Claude Code | questo repository (`hooks/`, `skills/`, `.claude-plugin/`) | Claude Code | Alpha, testato su Windows |
| Skill per Codex | il pacchetto (`relay codex-skill`) | Codex | Non verificato |
| Companion (mascotte desktop) | un progetto separato, non in questo pacchetto | nulla nel nucleo di Relay dipende da esso | Non sottoposto ad audit qui |
