# Sicurezza

> Traduzione di [SECURITY.md](../../SECURITY.md). In caso di differenze vale il testo inglese.

Relay gira in locale, non fa richieste di rete e non esegue mai il codice del progetto. Tratta i file del progetto e gli
handoff ricevuti come dati. La dashboard locale ascolta solo su 127.0.0.1 e richiede un token diverso a ogni avvio.

Salta i file che di solito contengono segreti (in base al nome) e maschera alcuni formati di token. Non è uno scanner di segreti:
leggi un handoff prima di condividerlo.

Cosa è stato esaminato, cosa è stato corretto e quali rischi restano: [SECURITY_AUDIT.md](../SECURITY_AUDIT.md) (in inglese).

## Versioni supportate

Finché Relay è in alpha, solo l'ultima versione su `main` riceve correzioni.

## Segnalare un problema

Usa la segnalazione privata delle vulnerabilità di GitHub su questo repository (scheda Security, "Report a vulnerability").
Non aprire una issue pubblica con i dettagli.
