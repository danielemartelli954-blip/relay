# Privacidad

> Traducción de [PRIVACY.md](../PRIVACY.md). Si hay diferencias, vale el texto en inglés.

- **Red:** el código de Relay no hace peticiones. Ejecuta `git` solo para comandos locales de solo lectura (`ls-files`, `log`, `diff`, `rev-parse`).
- **Almacenamiento:** `.relay/` en el proyecto (ignorada por git) y una lista de rutas de proyectos de confianza en `~/.relay-home/`.
- **Escrituras fuera de `.relay/`:** solo cuando lo pides: hooks de git (`--write`), `AGENTS.md` (`--write`), la skill de Codex (`--write`), migraciones de mesh (`--write`).
- **Secretos:** `.env*` y los archivos habituales de claves y credenciales no se leen. Algunos formatos de token se enmascaran. No es un detector de secretos.
- **Ejecución:** los archivos del proyecto se leen y analizan, nunca se ejecutan.
- **Qué sale de tu equipo:** nada, a través de Relay. Lo que lee tu agente de programación se envía a su proveedor según las condiciones de ese proveedor.
