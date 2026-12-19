# Seguridad

> Traducción de [SECURITY.md](../../SECURITY.md). Si hay diferencias, vale el texto en inglés.

Relay funciona en local, no hace peticiones de red y nunca ejecuta el código del proyecto. Trata los archivos del proyecto y los
traspasos recibidos como datos. El panel local solo escucha en 127.0.0.1 y necesita un token distinto en cada arranque.

Omite los archivos que suelen contener secretos (por su nombre) y enmascara algunos formatos de token. No es un detector de secretos:
lee un traspaso antes de compartirlo.

Qué se revisó, qué se corrigió y qué riesgos quedan: [SECURITY_AUDIT.md](../SECURITY_AUDIT.md) (en inglés).

## Versiones compatibles

Mientras Relay esté en alfa, solo la última versión en `main` recibe correcciones.

## Informar de un problema

Usa el informe privado de vulnerabilidades de GitHub en este repositorio (pestaña Security, "Report a vulnerability").
No abras una issue pública con los detalles.
