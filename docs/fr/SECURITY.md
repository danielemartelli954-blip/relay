# Sécurité

> Traduction de [SECURITY.md](../../SECURITY.md). En cas de différence, le texte anglais fait foi.

Relay tourne en local, ne fait aucune requête réseau et n'exécute jamais le code du projet. Il traite les fichiers du projet et les
passations reçues comme des données. Le tableau de bord local n'écoute que sur 127.0.0.1 et exige un jeton différent à chaque lancement.

Il ignore les fichiers qui contiennent souvent des secrets (d'après leur nom) et masque certains formats de jetons. Ce n'est pas un détecteur de secrets :
lisez une passation avant de la partager.

Ce qui a été examiné, ce qui a été corrigé et les risques qui restent : [SECURITY_AUDIT.md](../SECURITY_AUDIT.md) (en anglais).

## Versions prises en charge

Tant que Relay est en alpha, seule la dernière version sur `main` reçoit des correctifs.

## Signaler un problème

Utilisez le signalement privé de vulnérabilités de GitHub sur ce dépôt (onglet Security, « Report a vulnerability »).
N'ouvrez pas d'issue publique avec les détails.
