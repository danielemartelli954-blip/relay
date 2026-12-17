# Avvio rapido

> Traduzione di [QUICKSTART.md](../QUICKSTART.md). In caso di differenze vale il testo inglese.

1. Installa: vedi [INSTALLATION.md](INSTALLATION.md).
2. Nel tuo progetto: `relay init`. Registra i file e propone i rischi e le decisioni che trova nei commenti e nei registri delle decisioni.
3. Annota ciò che sai solo tu:
   ```
   relay fact "The API needs the worker running" --file worker.py
   relay task "Add retries" --priority high
   relay decision "SQLite, not Postgres" --reason "single user" --alternative Postgres
   ```
4. Lavora, poi `relay save "a che punto sei"`: elenca cosa è cambiato e quali note ricontrollare, e salva un checkpoint.
   `relay confirm f1` dopo aver ricontrollato una nota. (`relay update` elenca le modifiche senza salvare un checkpoint.)
5. Sessione successiva: `relay resume`. I comandi funzionano da qualsiasi cartella dentro un progetto che hai inizializzato su questo computer.
6. Per passare il lavoro: `relay share --summary "..."`, invia `.relay/handoff.link`; chi lo riceve esegue `relay check <file>`.

Per rimuovere tutto: `relay uninstall` (mostra cosa eliminerà), poi `relay uninstall --yes`.

I messaggi dei comandi sono in inglese.
