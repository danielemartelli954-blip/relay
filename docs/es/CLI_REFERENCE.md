# Referencia de comandos

> Traducción de [CLI_REFERENCE.md](../CLI_REFERENCE.md). Si hay diferencias, vale el texto en inglés. Los nombres de comandos y opciones no se traducen; la salida y el `--help` del programa están en inglés.

Generada a partir del programa. Añade `--help` a cualquier comando.

## `relay`
Sin comando: las tareas abiertas del proyecto, los hechos por revisar, la siguiente tarea y el último checkpoint, y luego los comandos que puedes escribir a continuación. En una terminal ofrece después un menú numerado (reanudar, contexto, preflight, guardar, intento, buscar, verificar); Intro sale. En una carpeta sin datos de Relay lo dice y no crea nada. `relay --help` lista todos los comandos, por grupos (Everyday, Project knowledge, Questions about the code, Several sessions and projects, Setup and care).

Cada comando funciona desde cualquier carpeta dentro de un proyecto: Relay usa la carpeta superior más cercana que contiene `.relay/state.db`, y deja de buscar en la raíz de un repositorio Git o en tu carpeta de usuario. Una carpeta superior solo se usa si el proyecto se inicializó en este ordenador (`relay init` o `relay restore` allí): la memoria que otra persona ponga por encima de ti se ignora. Los argumentos que son archivos se leen respecto a donde estás. `relay init` se niega a crear una segunda memoria dentro de un proyecto, salvo que la carpeta sea un repositorio Git aparte.

## `relay agents-md`
Muestra una vista previa y después añade las instrucciones para Codex. El texto existente nunca se modifica.
- `--write` Añade el bloque a AGENTS.md

## `relay attempt <approach>`
Registra un enfoque que se probó, para que nadie repita un fallo conocido.
- `--outcome` failed, worked o partial (por defecto failed)
- `--lesson` Qué enseñó
- `--file` Un archivo al que afectaba; repite para más. Debe existir en el proyecto

## `relay autopilot config`
Crea .relay/config.toml si falta y muestra los ajustes en uso.

## `relay autopilot install-hooks`
Muestra una vista previa y después añade las líneas post-commit y post-merge.
- `--write` Modifica .git/hooks.
- `--remove` Quita las líneas de Relay.

## `relay autopilot logs`
Las últimas actualizaciones.
- `--tail`

## `relay autopilot run`
Vigila este proyecto (Ctrl+C para parar), o actualiza una vez.
- `--once`
- `--quiet`
- `--debounce` Por defecto: config.toml, si no 5.

## `relay autopilot status`
Si está en marcha y qué hizo por última vez.

## `relay backup`
Copia el estado, para guardarlo o llevarlo a otro equipo.
- `--output` Por defecto: .relay/backups/

## `relay benchmark [suite]`
Compara leer todos los archivos con leer el traspaso; o `relay benchmark coordination`.
- `suite` coordination: mide la capa de coordinación en un proyecto sintético
- `--quick`
- `--full`
- `--verify` Comprueba también el traspaso contra el código.
- `--report` Escribe un informe Markdown en esta ruta.
- `--trials` coordination: pruebas por caso. Por defecto: 3
- `--json` coordination: imprime las mediciones en JSON

`relay benchmark coordination` crea un proyecto sintético en una carpeta temporal, ejecuta el comando `relay` real en un proceso nuevo en cada paso, con las sesiones marcadas como simuladas, y borra la carpeta al final. Mide la detección de conflictos frente a resultados esperados fijos, las reservas en el mismo instante con la política strict, el registro de eventos con varios procesos escribiendo a la vez, el tiempo por comando y por hook, la recuperación tras un checkpoint y la detección de traspasos desfasados. No ejecuta ningún agente, no estima nada y no da una puntuación global. Unos dos minutos con 3 pruebas.

## `relay block <task_id>`
Explica por qué una tarea no puede avanzar.
- `--reason`

## `relay brief`
Un texto breve para darle a un asistente al empezar una sesión: la línea del último guardado y el siguiente paso (siempre presentes), archivos cambiados, tareas abiertas, hechos (primero los que hay que revisar), las 5 decisiones más recientes y los 3 últimos intentos fallidos. El hook SessionStart da por sí solo el nivel tiny. Para personas se lee mejor `relay resume`.
- `--level` tiny, standard o deep

## `relay check <file>`
Comprueba un traspaso recibido contra el código de aquí. No guarda nada. Lee el `.relay/handoff.link` que escribe `relay share` (o `relay handoff`); si recibe la copia Markdown, comprueba el `handoff.link` que está al lado. Sale con 1 solo si algo cambió desde que se escribió el traspaso; los hechos que el remitente ya había marcado obsoletos aparecen como líneas `note:` y no hacen fallar la comprobación.

## `relay checkpoint [note]`
Guarda una nota breve y duradera de en qué punto está el trabajo (no una transcripción): la nota, la siguiente tarea, el número de tareas abiertas y los archivos cambiados desde el checkpoint anterior. Ejecuta antes `relay update`. Sin nota, o con `--list`, muestra los 20 últimos.

## `relay codex-skill`
Muestra una vista previa y después instala o actualiza la skill de Codex.
- `--write` La instala.
- `--project` En este proyecto en lugar de en tu carpeta de usuario.
- `--force` Sustituye una versión distinta.

## `relay config <key> <value>`
Muestra o define un ajuste.

## `relay confirm <fact_id>`
Marca un hecho como revisado de nuevo.

## `relay context`

Qué recibirá la siguiente sesión, y por qué cada elemento entra o se queda fuera.

```
relay context [--level tiny|standard|deep] [--budget N] [--pin KEY] [--exclude KEY] [--clear KEY] [--json]
```

Las claves tienen la forma `fact:f1`, `task:t2`, `decision:d1`. Los hechos que hay que revisar no se pueden excluir. Los recuentos de tokens son estimaciones (caracteres / 4).

## `relay dashboard`

Abre el panel web local. Consulta [DASHBOARD.md](DASHBOARD.md).

```
relay dashboard [--port 8787] [--no-browser] [--readonly] [--project <folder>]
```

## `relay decision <title>`
Registra una decisión, por qué se tomó y qué explica.
- `--reason`
- `--alternative` Una opción descartada. Repetible.
- `--at` El código que explica: archivo:línea.
- `--commit`
- `--author`
- `--supersedes` El id de la decisión que esta sustituye.

## `relay digest`
Qué pasó en un periodo, como 1d, 7d o 30d.
- `--period`
- `--format`
- `--output`

## `relay doctor`
Comprueba la instalación y este proyecto, y dice cómo reparar los problemas.
- `--full` Comprueba también cada elemento guardado, las copias de seguridad, el traspaso y Git

### `relay support`
Un informe de diagnóstico para adjuntar a una issue de GitHub. Se muestra entero primero; no se envía a ningún sitio. Contiene versiones, sistema, cómo se instaló Relay, qué agentes ve, la salud, el tamaño y los ajustes del estado, y el resultado de `relay doctor --full`; nunca código fuente, notas del proyecto, conversaciones, variables de entorno ni credenciales. Los nombres de carpetas y tu nombre de usuario se sustituyen por `<project>`, `<home>`, `<user>`.
- `--output` Guarda el informe en este archivo (después de leerlo)
- `--yes` Guarda sin volver a mostrarlo
- `--keep-paths` Mantiene en el informe los nombres de carpetas y tu nombre de usuario

## `relay done <task_id>`
Cierra una tarea. Sin --tested se registra como no verificada.
- `--tested` Cómo comprobaste que funciona.

## `relay drift`
La documentación que nombra archivos que no existen (seguro), y las `functions()` que el código del proyecto nunca menciona (no demostrado erróneo: el nombre puede venir de una biblioteca). No puede saber si el texto sigue siendo cierto.

## `relay drop <task_id>`
Cierra una tarea que no se hará.

## `relay export`
Exporta el traspaso (igual que `handoff`, en HTML por defecto).
- `--format`
- `--output`

## `relay fact <statement>`
Anota algo sobre el proyecto, vigilando el archivo del que procede.
- `--file`
- `--start`
- `--end`

## `relay handoff`
Un traspaso legible por una persona: en qué punto está el trabajo y el siguiente paso, tareas abiertas, decisiones, hechos e intentos fallidos. Después de un guardado también actualiza `.relay/handoff.link` (el archivo que leen otro agente y `relay check`) conservando el resumen que escribió `relay share --summary`, o con la línea del último guardado si aún no existe.
- `--format`
- `--output`

## `relay history`
Qué pasó, del más antiguo al más reciente.
- `--filter` Mantiene los eventos que contienen este texto.

## `relay impact <file>`
Qué puede romperse si este archivo cambia.

## `relay init`

Si la carpeta ya contiene una memoria de Relay que no se creó en este ordenador (un clon, una descarga, un proyecto copiado o movido), Relay se niega a leerla. `relay init --trust` la acepta. Úsalo solo si el proyecto es tuyo o te fías de su procedencia.
Registra el proyecto y propone los riesgos y decisiones que encuentra en él.
- `--depth` quick, standard o deep

## `relay lessons [query]`
Qué se probó antes y qué enseñó, del más reciente, filtrado por palabras.

## `relay mesh impact <project>`
Qué cambió en un proyecto desde la base, y quién lo usa. Escribe una guía.

## `relay mesh init`
Encuentra los proyectos de esta carpeta y cómo se usan entre sí.

## `relay mesh migrate <project>`
Muestra una vista previa de los renombrados (o los aplica); lista lo que necesita a una persona.
- `--write` Modifica los archivos.

## `relay mesh status`
Qué sabe la base.

## `relay mesh sync`
Acepta el código actual como nueva base.

## `relay preflight <file-or-folder>`
Antes de un cambio importante: las decisiones vigentes que lo mencionan o apuntan a él, los intentos sobre él, las tareas abiertas sobre él, los hechos cuyas pruebas cambiaron ahí, los archivos que lo importan (Python, JavaScript, TypeScript; solo archivos sueltos) y los archivos de prueba que ejecutar. Solo lectura.
- `--json` Salida legible por un programa

## `relay restore <file>`
Vuelve a poner una copia de seguridad. La copia se comprueba primero, y el estado que sustituye (aunque esté dañado) se guarda en `.relay/backups/before-restore-*.db`.
- `--yes` Sustituye el estado actual.

## `relay resume`
Dónde se detuvo el trabajo y qué hacer después, según lo registrado: el último cambio registrado, el último guardado (su nota, siguientes pasos y pruebas notificadas), los archivos cambiados desde entonces, cada hecho por revisar con su texto (los cinco primeros), las tareas abiertas, las 5 decisiones más recientes, el último intento fallido (con `relay lessons` para los demás) y la siguiente tarea. Si ninguna tarea está lista, se muestra el siguiente paso indicado en el último guardado.

## `relay save [note]`
Guarda en qué punto está el trabajo en un solo paso: qué cambió en los archivos desde el último guardado (como `relay update`) y después un checkpoint desde el que retomará la siguiente sesión. Sin nota solo actualiza y pide una línea. Guardar otra vez la misma nota sin que haya cambiado nada no añade un checkpoint nuevo. Un guardado sin `--next` conserva el siguiente paso de un guardado anterior (y lo dice) hasta que se cierra una tarea o se da un nuevo `--next`.
- `--next` El siguiente paso; repetible
- `--test` Una prueba que ejecutaste y su resultado; repetible
- `--session` Tu id de sesión, cuando varias sesiones comparten el proyecto

## `relay search <query>`
Encuentra hechos, decisiones, tareas, eventos y símbolos que contienen todas las palabras.
- `--limit`

## `relay share`
Escribe .relay/handoff.link (formato 1.1, ver FORMAT.md): resumen, hechos, tareas abiertas, decisiones recientes, el siguiente paso del último guardado y hasta 5 intentos fallidos.
- `--summary` Qué es el proyecto y en qué punto está.
- `--format` link o svg

## `relay stats`
Tamaño de lo que guarda Relay.

## `relay status`
Recuentos de lo que sabe Relay.

## `relay task <title>`
Añade una tarea abierta.
- `--priority`
- `--file` Un archivo al que afecta. Repetible.
- `--after` El id de una tarea que debe cerrarse antes. Repetible.

## `relay uninstall`
Borra todo lo que Relay guardó en este proyecto, y sus líneas en los hooks de git. La vista previa dice cuántas copias de seguridad hay en `.relay/backups/`: cópialas a otro sitio antes si puedes necesitarlas.
- `--yes` Borra de verdad .relay/

## `relay update`
Muestra solo lo que cambió desde la última actualización.
- `--dry-run` Muestra sin guardar.
- `--since` Lista los cambios de git desde un commit, sin guardar nada.

## `relay verify`
Sale con un error si algún hecho o decisión ya no es fiable.
- `--json`
- `--full` Comprueba también las bases de datos, cada elemento guardado y el traspaso. Solo lectura; sale con 1 si falla alguna comprobación.

## `relay why <target>`
¿Por qué esta línea es así? Decisiones, historial y pruebas para archivo:línea.

## Coordinación (0.4.0)

Varias sesiones en un repositorio. Estado en `.relay/coord.db`, compartido por todos los worktrees de git. `--session` toma por defecto la variable de entorno `RELAY_SESSION`. El código de salida 3 significa que la política de coordinación rechazó la acción. Protocolo: [RELAY_COORDINATION_PROTOCOL.md](../RELAY_COORDINATION_PROTOCOL.md) (en inglés).

### `relay sessions`
Las sesiones de este proyecto con tarea, rama, worktree, alcance, estado (y de dónde procede) y reservas, y después los conflictos. El estado sale solo de los eventos: sin señal durante 30 minutos es `stale`, durante 24 horas `unknown`.
- `--all` Incluye las sesiones terminadas y las que llevan mucho tiempo en silencio
- `--provider <name>` Solo este proveedor
- `--prune` Olvida las sesiones en silencio más allá de `expire_hours` y los eventos antiguos
- `--json` Salida legible por un programa

### `relay session start|show|status|end`
- `start --provider <name> [--id <provider's id>] [--task "..."] [--scope <path or glob>]... [--simulated] [--json]` registra o refresca una sesión e imprime su id. `--simulated` marca una sesión de prueba o de demostración.
- `show <id> [--json]` trabajo declarado, reservas, checkpoints, eventos recientes y conflictos. Sin contenido de conversaciones.
- `status [<id>] [starting|active|idle|waiting_for_approval|paused] [--json]` una señal de vida, opcionalmente con un estado nuevo.
- `end [<id>] [--completed] [--by-user]` cierra la sesión y libera sus reservas.

### `relay preflight --task --scope --session`
Con `--task` o `--scope`, registra la intención de trabajo de la sesión y lista las otras sesiones activas y los solapamientos; con un único archivo existente en `--scope` ejecuta también el preflight del archivo. `relay preflight <file-or-folder>` a solas no cambia.

### `relay claim <resource>`
Dice a las otras sesiones que estás trabajando en algo. Orientativo: avisa, no bloquea archivos. Volver a reservar lo renueva.
- `--type file|directory|glob|module|api|migration|config|service|port|environment` (por defecto file)
- `--session <id>`, `--minutes <n>` (por defecto 120), `--reason "..."`, `--priority low|normal|high`
- `--accept-conflict` La toma aunque la política sea review o strict y haya solapamiento
- `--json`

### `relay release <claim_id>`
Devuelve una reserva. `--session <id>`; `--force` libera la reserva de otra sesión y la registra como anulada.

### `relay claims`
Las reservas activas. `--all` incluye las liberadas y caducadas; `--session <id>`; `--json`.

### `relay conflicts`
Los solapamientos entre sesiones activas, cada uno con tipo, gravedad, fiabilidad, pruebas y una sugerencia. `--resolve <id> --note "..."` marca uno como resuelto hasta que cambien las reservas o los alcances; `--all` muestra los resueltos; `--json`.

### Opciones de `relay checkpoint` añadidas en la 0.4.0
`--name`, `--objective`, `--done` (repetible), `--doing` (repetible), `--next` (repetible), `--test` (un resultado tal como se notificó; repetible), `--session`, `--milestone`, `--show <id>`, `--diff <a> --diff <b>`, `--export <id>` (JSON), `--delete <id> --yes`.

### `relay recover`
Un resumen de recuperación desde el último checkpoint válido (o `--from <id>`): qué registró, archivos añadidos, borrados y cambiados desde entonces, cambios sin commit, tareas abiertas, hechos por revisar, fallos anteriores, otras sesiones y conflictos, y qué es incierto. No es la conversación anterior. `--json`.

### `relay proof <task_id>`
Registra qué respalda una tarea terminada: `--criterion`, `--needs-test`, `--test "<command: result>"`, `--evidence`, `--limitation`, `--file`, `--verified-by <person>` (necesita una prueba). El estado es implemented, tested o verified según lo aportado; Relay no ejecuta pruebas. Sin opciones, lista las pruebas de la tarea.

### `relay coordination [key value]`
Muestra o cambia `policy` (advisory, review, strict), `stale_minutes`, `expire_hours`, `claim_minutes`, `event_days`.

### `relay event emit <type>` y `relay event log`
`emit` registra un evento del protocolo: `--session`, `--payload '{...}'` (objeto JSON, como máximo 8000 caracteres), `--idempotency-key`, `--source`, `--evidence`. `log` imprime los eventos en orden: `--since <seq>`, `--session`, `--follow`, `--interval`, `--json`.

### `relay protocol schemas`
Imprime los tipos de evento y los JSON Schemas; `--write <folder>` los escribe.

### `relay demo coordination`
Dos sesiones simuladas, indicadas como tales, sobre un proyecto sintético en una carpeta temporal nueva (o `--dir`, vacía o una demo anterior con `--reset`). La parte de Relay es real: registro, reservas, detección de conflictos con el grafo de imports, checkpoint, traspaso y recuperación. Nunca toca otra carpeta.
