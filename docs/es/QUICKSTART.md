# Inicio rápido

> Traducción de [QUICKSTART.md](../QUICKSTART.md). Si hay diferencias, vale el texto en inglés.

1. Instala: consulta [INSTALLATION.md](INSTALLATION.md).
2. En tu proyecto: `relay init`. Registra los archivos y propone los riesgos y las decisiones que encuentra en comentarios y registros de decisiones.
3. Anota lo que solo sabes tú:
   ```
   relay fact "The API needs the worker running" --file worker.py
   relay task "Add retries" --priority high
   relay decision "SQLite, not Postgres" --reason "single user" --alternative Postgres
   ```
4. Trabaja y después `relay save "en qué punto estás"`: lista qué cambió y qué notas revisar, y guarda un checkpoint.
   `relay confirm f1` cuando hayas revisado una nota. (`relay update` lista los cambios sin guardar un checkpoint.)
5. Siguiente sesión: `relay resume`. Los comandos funcionan desde cualquier carpeta dentro de un proyecto que hayas inicializado en este ordenador.
6. Para pasar el trabajo: `relay share --summary "..."`, envía `.relay/handoff.link`; quien lo recibe ejecuta `relay check <archivo>`.

Para quitarlo todo: `relay uninstall` (muestra lo que va a borrar), después `relay uninstall --yes`.

Los mensajes de los comandos están en inglés.
