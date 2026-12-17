# Solución de problemas

> Traducción de [TROUBLESHOOTING.md](../TROUBLESHOOTING.md). Si hay diferencias, vale el texto en inglés.

Empieza con `relay doctor` (en un proyecto: `relay doctor --full`). Cada problema que encuentra viene con el comando que lo
arregla. Los problemas de instalación (Python, pip, PATH, proxies, Claude Code que no encuentra relay y más) tienen cada uno una sección en
[INSTALLATION.md](INSTALLATION.md#si-algo-sale-mal).

## Mensajes

Los mensajes siguen en inglés, tal como los imprime Relay.

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| `relay` not found | el programa no está en el PATH, o la terminal se abrió antes de instalar | abre una terminal nueva; después consulta INSTALLATION.md |
| `not initialized: run relay init` | ni esta carpeta ni ninguna carpeta superior hasta la raíz de Git tiene `.relay/` | `relay init` en la raíz del proyecto |
| `There is Relay memory in ..., but it was not set up on this machine, so it was ignored` | una carpeta superior tiene un `.relay/` que no se creó ni se restauró en este ordenador; Relay no lo lee ni escribe en él | si no es tuyo, `relay init` aquí. Si es tuyo y te fías, ejecuta relay desde esa carpeta |
| `... is already a Relay project and this folder is inside it` | se ejecutó `relay init` en una subcarpeta de un proyecto | nada que hacer: los comandos ejecutados desde aquí usan ese proyecto. Un repositorio Git aparte dentro puede tener el suyo |
| `too large or binary to watch now (not deleted; last known content kept)` | un archivo seguido superó 500 KB o pasó a ser binario | no se pierde nada; los hechos sobre él se vuelven a comprobar cuando se pueda leer |
| Claude Code: un error de hook al iniciar la sesión que menciona `relay` | `relay` no está en el PATH que ve Claude Code | ejecuta `relay doctor` en una terminal; vuelve a abrir Claude Code después de instalar |
| `already initialized: run update` | init ya se había ejecutado; no cambió nada | `relay update` |
| `the state is damaged` | `.relay/state.db` no se puede leer | `relay restore <copia> --yes` (el archivo dañado se guarda en `.relay/backups/`), o `relay uninstall --yes` y después `relay init` |
| `cannot use the state right now` | otro proceso relay está escribiendo | inténtalo de nuevo; si se repite, comprueba que ningún proceso relay esté atascado |
| `this state was written by a newer Relay` | el proyecto se usó con una versión más reciente | actualiza Relay ([UPGRADING.md](UPGRADING.md)) |
| `not a readable project file` | el archivo está fuera del proyecto, es un secreto, es binario, supera 500 KB o no existe | haz que el hecho apunte a un archivo fuente dentro del proyecto |
| `which session?` | un comando de coordinación necesita un id de sesión | pasa `--session <id>` (lo imprimen `relay session start` y el hook de Claude Code) o define `RELAY_SESSION` |
| `the coordination state is damaged` | `.relay/coord.db` no se puede leer; solo guarda la coordinación en curso | cierra todas las sesiones, aparta `.relay/coord.db` y vuelve a ejecutar el comando |

## Situaciones

**Tras cambiar de rama, hay hechos "por revisar".** Relay pone en duda un hecho cuando cambian las líneas que sigue. Cuando
vuelves y ejecutas `relay update`, los hechos cuyo código está exactamente como antes vuelven a ser válidos. Si el código cambió de verdad, léelo
y ejecuta `relay confirm <id>`, o retira el hecho.

**Los hooks de Claude Code no imprimen nada.** Los hooks solo hablan en proyectos inicializados en este equipo. Ejecuta `relay init` (o
`relay restore`) en el proyecto y comprueba `relay doctor`: "hooks trust this project". Comprueba también que Claude Code se
abrió después de instalar Relay, para que vea `relay` en el PATH.

**El agente no usa Relay cuando le pides que retome.** El hook SessionStart se lo indica; si aun así lee primero los archivos,
pídele "usa la skill relay para retomar", o escribe `/relay`.

**Una restauración salió mal.** Cada restauración guarda el estado que sustituyó en `.relay/backups/before-restore-*.db`.
Restaura ese archivo para volver atrás.

**Algo se interrumpió (fallo, corte de luz, proceso terminado).** Relay guarda en transacciones: una escritura interrumpida se
deshace la próxima vez que se abre el estado. `relay verify --full` confirma que el estado está íntegro; `relay recover` muestra
qué cambió desde el último checkpoint.

**`relay init` es lento.** Lee y analiza cada archivo fuente una vez; unos 11 s para 2.300 archivos en el equipo medido.
Los comandos posteriores solo miran lo que cambió.

**Demasiados resultados de `drift`.** Los archivos que faltan se listan primero y son seguros. La segunda lista, las funciones que el código nunca
menciona, incluye funciones de biblioteca que tu proyecto no usa: compruébalas a mano.

## Pedir ayuda

1. `relay support` muestra un informe de diagnóstico: versiones, sistema, cómo se instaló Relay, qué agentes ve, la
   salud y el tamaño del estado. No contiene código fuente, notas del proyecto, conversaciones, variables de entorno ni
   credenciales, y sustituye los nombres de carpetas y tu nombre de usuario por marcadores. No se guarda ni se envía nada.
2. Si te parece bien: `relay support --output relay-report.md --yes`.
3. Abre una issue en https://github.com/danielemartelli954-blip/relay/issues y adjunta el archivo.

Problemas de seguridad: no abras una issue pública; consulta [SECURITY.md](SECURITY.md).
