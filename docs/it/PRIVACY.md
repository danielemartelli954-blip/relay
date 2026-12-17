# Privacy

> Traduzione di [PRIVACY.md](../PRIVACY.md). In caso di differenze vale il testo inglese.

- **Rete:** il codice di Relay non fa richieste. Esegue `git` solo per comandi locali in sola lettura (`ls-files`, `log`, `diff`, `rev-parse`).
- **Dati salvati:** `.relay/` nel progetto (ignorata da git) e un elenco dei percorsi dei progetti fidati in `~/.relay-home/`.
- **Scritture fuori da `.relay/`:** solo quando lo chiedi: hook di git (`--write`), `AGENTS.md` (`--write`), la skill per Codex (`--write`), migrazioni mesh (`--write`).
- **Segreti:** `.env*` e i file comuni di chiavi e credenziali non vengono letti. Alcuni formati di token vengono mascherati. Non è uno scanner di segreti.
- **Esecuzione:** i file del progetto vengono letti e analizzati, mai eseguiti.
- **Cosa esce dal tuo computer:** niente, tramite Relay. Ciò che legge il tuo agente di programmazione viene inviato al suo fornitore secondo i termini di quel fornitore.
