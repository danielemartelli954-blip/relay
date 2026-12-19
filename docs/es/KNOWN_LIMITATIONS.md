# Limitaciones conocidas

> Traducción de [KNOWN_LIMITATIONS.md](../KNOWN_LIMITATIONS.md). Si hay diferencias, vale el texto en inglés.

Lo que Relay no hace, o todavía no hace bien. Cada punto es un hecho conocido sobre el código actual, no una suposición.
La compatibilidad por plataforma y agente está en [SUPPORTED_PLATFORMS.md](SUPPORTED_PLATFORMS.md).

## No verificado

- **Codex.** La skill de Codex y el bloque de AGENTS.md se instalan y se previsualizan correctamente, pero Relay nunca se ha usado dentro de una
  sesión real de Codex.
- **macOS y Linux a mano.** La batería de pruebas y los instaladores se ejecutan allí en CI en cada push; nadie ha usado Relay allí
  en el día a día. Apple silicon no está en la CI.
- **El hook Notification de Claude Code** (peticiones de permiso): no se dispara en modo headless, así que solo se probó con
  datos simulados.
- **Repositorios de más de unos 2.500 archivos**: no se han medido.

## Por diseño

- Relay guarda notas, no entiende el código. Un hecho está "comprobado" cuando las líneas a las que apunta no han cambiado, no
  cuando es verdad.
- La coordinación es orientativa: las reservas (claims) avisan a las otras sesiones, no bloquean archivos. La política `strict` puede hacer que Claude Code
  rechace cambios en archivos reservados mediante su hook PreToolUse; a los demás agentes no se les detiene.
- Relay nunca ejecuta tus pruebas. `relay done --tested` y `relay proof` registran lo que tú o un agente decís que se ejecutó.
- La memoria es por copia de trabajo: cada worktree de Git tiene su propia `.relay/`. La coordinación se comparte entre los worktrees de un mismo repositorio.
- Nada se sincroniza entre equipos. Mueve la memoria con `relay backup` y `relay restore`, o comparte un archivo de traspaso.

## Límites actuales

- La protección de secretos se basa en el nombre y la ubicación de los archivos (`.env`, claves, credenciales, kubeconfig, `.docker/config.json`, claves de
  cuentas de servicio en la nube) más patrones de texto (tokens de API habituales, tokens bearer, JWT, bloques de claves privadas,
  asignaciones del tipo `PASSWORD=`); no es un detector de secretos. Lee un traspaso antes de compartirlo.
- Los archivos de más de 500 KB y los binarios no se siguen; los hechos no pueden apuntar a ellos. Un archivo seguido que supera el
  límite se indica como "too large or binary to watch now" (demasiado grande o binario para seguirlo) conservando su último contenido conocido, no como borrado, y los hechos
  sobre él se quedan como estaban hasta que se pueda volver a leer.
- Los símbolos e imports se analizan para Python, JavaScript, TypeScript, Go, Rust y Java; los demás lenguajes se siguen solo como texto.
- Cada comando arranca un proceso de Python, unos 0,5 s antes de hacer nada. Dentro de un proyecto cada hook de Claude Code tarda unos
  0,7 s en el equipo medido; fuera de proyectos de Relay un hook termina en unos 0,17 s sin cargar Relay.
- Claude Code da a todos los hooks `SessionEnd` juntos 1,5 s. En un proyecto grande la actualización al final de la sesión puede quedar
  cortada; la recupera el inicio de la siguiente sesión o `relay update`.
- Si `relay` no está en el PATH, Claude Code muestra un único error de hook al iniciar la sesión, con las palabras de tu shell.
- `relay init` en un proyecto grande es lento la primera vez (unos 11 s para 2.300 archivos en el equipo medido) y mantiene
  hasta 64 MB de texto fuente en memoria mientras trabaja.
- SQLite en unidades de red o carpetas sincronizadas en la nube (OneDrive, Dropbox, iCloud) puede no ser fiable con varios procesos escribiendo.
- `relay drift` lista aparte las `functions()` que el código nunca menciona, como "no demostradas erróneas": ahí aparece una función de biblioteca
  que el proyecto no usa.
- La coincidencia por nombre de preflight es amplia con nombres de archivo muy cortos.
- El comprobador de tipos (mypy) informa de 61 errores, casi todos cadenas simples pasadas donde los modelos esperan un conjunto fijo de palabras;
  los modelos las validan en tiempo de ejecución.
- Todavía no está en PyPI: se instala desde el archivo de GitHub (consulta [INSTALLATION.md](INSTALLATION.md)).

## Fuera del núcleo de Relay

- Un `relay save` sin `--next` oculta el paso siguiente anterior, porque el nuevo guardado no tiene ninguno.
- Si se borra `.relay/state.db`, `relay init` empieza de cero sin mencionar la memoria anterior. Haz copias con `relay backup`.
- El Companion (mascota de escritorio) es un proyecto aparte. El núcleo de Relay no lo incluye ni lo necesita, y no está cubierto por la auditoría de esta versión.

Ideas detectadas pero no construidas: [FUTURE_IDEAS.md](../FUTURE_IDEAS.md) (en inglés).
