# Aggiornare Relay

> Traduzione di [UPGRADING.md](../UPGRADING.md). In caso di differenze vale il testo inglese.

Relay non è ancora su PyPI. Si aggiorna eseguendo di nuovo l'installer; la memoria di ogni progetto in `.relay/` resta dov'è.

## Prima di aggiornare

In ogni progetto che ti interessa, fai un backup. Richiede un secondo ed è l'unico modo per tornare indietro se qualcosa va storto:

```
relay backup
```

Stampa il percorso della copia (per impostazione predefinita in `.relay/backups/`). Copiala fuori dal progetto se vuoi che sopravviva a `relay uninstall`.

## Aggiornamento

Esegui lo stesso comando con cui hai installato:

| Hai installato con | Aggiorna con |
|---|---|
| `install.py` | `py install.py` (Windows) o `python3 install.py` (macOS, Linux), con una copia nuova di install.py |
| pipx | `pipx install --force "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| uv | `uv tool install --reinstall "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |

Poi controlla:

```
relay --version
relay doctor --full      # in un progetto
```

`relay doctor` ti dice anche se nel PATH viene prima una copia più vecchia di `relay`.

## Cosa succede ai progetti esistenti

- Il formato dei dati ha un numero di versione (`PRAGMA user_version`, oggi 1). Finora ogni versione l'ha lasciato a 1: i nuovi campi sono stati aggiunti con valori predefiniti, quindi un progetto scritto da un Relay più vecchio si apre senza modifiche, e nulla viene riscritto finché non esegui un comando che salva.
- Se un progetto è stato scritto da un Relay **più recente** di quello che usi, Relay si rifiuta di toccarlo e scrive `this state was written by a newer Relay: update Relay`. Non riporta mai un file a una versione precedente.
- Un Relay più vecchio che apre un progetto scritto da uno più recente con la stessa versione di formato ignora i campi che non conosce. Verificato con la 0.4.0 che legge dati scritti dal codice attuale (vedi il controllo di aggiornamento in [RELEASE_CHECKLIST.md](../RELEASE_CHECKLIST.md), in inglese).
- Dalla 0.6.0 `relay share` e `relay handoff` scrivono il formato di consegna 1.1, che aggiunge il prossimo passo e i tentativi falliti. Relay 0.5.0 legge ancora questi file e ignora i campi nuovi.
- Dalla 0.5.0 Relay legge la memoria di un progetto solo se è stata creata su questo computer. Dopo aver copiato o spostato un progetto, o se arriva con un download, esegui una volta `relay init --trust` lì dentro.
- `.relay/coord.db` (coordinazione tra sessioni attive) non contiene memoria. Se una versione dovesse cambiarlo in modo incompatibile, le note di rilascio diranno di chiudere prima tutte le sessioni.

## Se l'aggiornamento va storto

1. Torna alla versione precedente: reinstallala con l'URL del suo archivio, per esempio
   `py install.py --source "https://github.com/danielemartelli954-blip/relay/archive/<commit>.zip"`.
2. Se i dati di un progetto sono danneggiati: `relay restore <backup> --yes`. Il ripristino conserva sempre una copia dello stato che sostituisce in
   `.relay/backups/before-restore-*.db`, quindi non può peggiorare le cose.
3. Se sei ancora bloccato: `relay support`, poi apri una issue allegando il rapporto. Vedi [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## Note di rilascio

Ogni modifica che riguarda i dati salvati o i comandi è elencata in [CHANGELOG.md](../../CHANGELOG.md) (in inglese).
