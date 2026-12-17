<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/relay-logo-dark.svg">
    <img alt="Relay" src="assets/branding/relay-logo-light.svg" width="236">
  </picture>
</p>

<h3 align="center">No vuelvas a perder el contexto. No vuelvas a empezar de cero.</h3>

<p align="center"><a href="README.md">English</a> · <a href="README.it.md">Italiano</a> · <a href="README.fr.md">Français</a> · <b>Español</b></p>

<p align="center">Relay guarda en tu equipo lo que has aprendido de un proyecto: qué cambió, qué se decidió y qué queda por hacer.<br>
Tu próxima sesión con un asistente de programación lee un resumen breve en lugar de redescubrirlo todo.</p>

<p align="center">
  <img alt="Licencia: MIT" src="https://img.shields.io/badge/license-MIT-22D3EE">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3B82F6">
  <img alt="Local, sin API de IA" src="https://img.shields.io/badge/local-no%20AI%20API-64748B">
  <img alt="Estado: versión preliminar" src="https://img.shields.io/badge/status-pre--release-F2B45A">
</p>

> Traducción del [README en inglés](README.md), que es la referencia: si los dos textos no coinciden, vale el inglés.

<p align="center"><a href="#instalación"><b>Empezar</b></a> · <a href="assets/demo/short-demo.mp4"><b>Ver la demo</b></a> · <a href="docs/es/CLI_REFERENCE.md"><b>Referencia de comandos</b></a></p>

```
py install.py --add-to-path        # Windows   (python3 install.py --add-to-path en macOS y Linux)
relay init                         # en tu proyecto, desde una terminal nueva
```

<p align="center"><img alt="Relay registra un proyecto, lista los cambios y escribe un resumen para la siguiente sesión" src="assets/demo/relay-demo.gif" width="800"><br>
<sub>Inicializa una vez. Sigue los cambios. Continúa después. Salida real de los comandos, sobre un pequeño proyecto de demostración.</sub></p>

<p align="center"><a href="assets/demo/short-demo.mp4"><img alt="Ver la demo de un minuto" src="assets/demo/video-thumbnail.png" width="420"></a><br>
<sub><a href="assets/demo/short-demo.mp4">Demo de un minuto</a> · <a href="assets/demo/full-walkthrough.mp4">Recorrido completo: todos los comandos</a> (animado, con música, sin voz; en inglés)</sub></p>

## El problema

Abres una sesión nueva y vuelves a explicar el proyecto. Los archivos se vuelven a leer. El motivo de una decisión se ha perdido,
y también el punto en que se detuvo el trabajo. Pasarle el trabajo a un compañero o a otro agente significa escribirlo todo a mano.

| Sin Relay | Con Relay |
|---|---|
| Volver a explicar el proyecto | `relay resume` muestra dónde se detuvo el trabajo |
| Perder dónde estabas | `relay save "..."` registra qué cambió y en qué punto estás |
| Adivinar qué cambió | `relay update` lista los cambios |
| Las decisiones se quedan en chats antiguos | `relay why archivo:línea` muestra el motivo registrado |
| Escribir los traspasos a mano | `relay share` escribe uno y `relay check` lo comprueba |

Relay no elimina la necesidad de leer código. Reduce el tiempo dedicado a releer lo mismo.

## Cómo funciona

<p align="center"><img alt="El motor de Relay lee tu proyecto en tu equipo y guarda el estado en .relay; tu agente usa la línea de comandos" src="assets/diagrams/architecture.svg" width="620"></p>

El motor funciona en local y compara la huella (hash) del contenido de los archivos. No contiene ninguna IA: es tu agente quien razona y registra lo que aprende.
Cuando cambia el archivo del que procede una nota, la nota se marca **CHECK AGAIN** (revisar de nuevo) hasta que alguien la confirme.

## Funciones

**Memoria del proyecto**: `init` `update` `fact` `confirm` `decision` `task` `block` `done` `drop`
Las notas conservan su archivo de origen. Una tarea cerrada sin `--tested` se registra como no verificada. Una decisión puede sustituir a otra anterior.

**Continuidad entre sesiones**: `resume` `save` `brief` `share` `handoff` `export` `check`
Un único archivo pequeño, `.relay/handoff.link` ([formato abierto](docs/FORMAT.md), en inglés), que quien lo recibe comprueba contra su propio código.

**Preguntas sobre el código**: `why` `impact` `drift` `verify` `search`
`why` nunca inventa un motivo. `impact` sigue los imports estáticos en Python, JavaScript, TypeScript, Go, Rust y Java.

**Varios proyectos**: `mesh init` `mesh impact` `mesh migrate`
Muestra quién usa lo que cambiaste (Python y JavaScript/TypeScript). Las migraciones se previsualizan y solo se aplican con `--write`. [Más](docs/MESH.md) (en inglés)

**Autopilot**: `autopilot run` `autopilot install-hooks`
Mantiene el estado al día. Sin IA, sin red, sin ejecutar pruebas. [Más](docs/AUTOPILOT.md) (en inglés)

**Visión general y mantenimiento**: `digest` `history` `status` `stats` `benchmark` `doctor` `backup` `restore`

**Varias sesiones a la vez**: `sessions` `session` `claim` `release` `conflicts` `recover` `proof` `event`
Varios agentes de IA, un único estado del proyecto compartido. Cada sesión declara su tarea y su alcance; Relay muestra quién trabaja en qué,
avisa cuando se solapan archivos, imports o recursos compartidos, con las pruebas, y por defecto nunca bloquea archivos.
El estado procede solo de los eventos notificados: una sesión silenciosa está "stale" (sin señales), no "terminada". [Protocolo](docs/RELAY_COORDINATION_PROTOCOL.md) · [Qué admite cada agente](docs/AGENT_CAPABILITIES.md) (en inglés)

<details><summary>Más capturas de pantalla</summary>

![Primera auditoría](assets/screenshots/initial-audit.png)
![Traspaso, comprobación y reanudación](assets/screenshots/handoff.png)
![Impacto entre proyectos](assets/screenshots/mesh-impact.png)
![Digest](assets/screenshots/project-digest.png)

</details>

## Instalación

Relay **todavía no está en PyPI**. Necesitas Python 3.11 o posterior; git es opcional.

| | Windows (PowerShell) | macOS y Linux |
|---|---|---|
| Descargar el instalador | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` |
| Instalar | `py install.py --add-to-path` | `python3 install.py --add-to-path` |
| Comprobar, en una terminal nueva | `relay doctor` | `relay doctor` |

En una copia de este repositorio, sáltate la primera línea. El instalador usa pipx o uv si los tienes, nunca necesita permisos de administrador
y explica qué hacer cuando algo falla. Todos los problemas de instalación conocidos con su solución, los comandos de pipx y uv, la actualización y la desinstalación:
[docs/es/INSTALLATION.md](docs/es/INSTALLATION.md).

## Inicio rápido

```
relay init                 # registrar el proyecto
relay task "Handle unknown items" --priority high
relay save "Cart done"     # tras un rato de trabajo: qué cambió y en qué punto estás
relay resume               # siguiente sesión: dónde estábamos
relay share --summary "Where the project stands"
```

Guía de cinco minutos: [docs/es/QUICKSTART.md](docs/es/QUICKSTART.md).

## Panel (dashboard)

`relay dashboard` abre una vista web local de la misma memoria. Solo escucha en `127.0.0.1`, con un token distinto en cada arranque, y no carga nada de internet. Consulta [docs/es/DASHBOARD.md](docs/es/DASHBOARD.md).

- **Relay Inbox:** lo que necesita a una persona, cada elemento con su motivo: hechos cambiados o sin verificar, decisiones cuyo código cambió, conflictos, tareas bloqueadas o sin comprobar, actualizaciones automáticas fallidas, traspasos recibidos y documentación desalineada bajo petición.
- **Memory, Tasks, Decisions:** con sus fuentes y pruebas; confirmar, editar o retirar hechos; cerrar, bloquear o abandonar tareas.
- **Knowledge graph y Mesh:** la memoria enlazada con los archivos, y qué proyecto usa cuál.
- **Lessons y preflight:** lo que ya se intentó, los puntos de guardado (checkpoints) y lo que conviene saber antes de modificar un archivo.
- **Sessions:** sesiones activas y terminadas con su tarea, alcance, reservas (claims) y estado real, conflictos con pruebas y el registro de coordinación; liberar una reserva, marcar un conflicto como resuelto o una sesión como terminada.
- **Guide:** cada parte de la skill de Relay paso a paso, qué decirle a tu agente y qué ejecuta, con el progreso de este proyecto leído de sus datos.
- **Context Inspector, Handoffs, Replay, Insights, System:** el siguiente resumen exacto, traspasos para crear, comprobar, conservar e importar, el historial registrado paso a paso, recuentos honestos y `relay doctor` con las integraciones.

La interfaz del panel y los mensajes de los comandos están en inglés.

Antes de un cambio y entre sesiones:

```
relay                         # en qué punto está el proyecto; en una terminal, un menú de siguientes pasos
relay preflight shop/cart.py  # decisiones, fallos anteriores, quién importa el archivo y qué pruebas
relay attempt "Prices as floats" --lesson "totals drifted by a cent" --file shop/cart.py
relay save "Totals settled, receipts next"
```

Tres acciones cubren casi todos los días: **reanudar** (`relay resume`), **guardar** (`relay save "..."`) y **pasar el trabajo** (`relay share --summary "..."`). Los comandos funcionan desde cualquier carpeta dentro de un proyecto que hayas inicializado en este ordenador. `relay --help` lista el resto, por grupos.

Con más de una sesión en el proyecto:

```
relay session start --provider codex --task "Show expiry in /me" --scope api/users.py
relay preflight --session <id> --task "Show expiry in /me" --scope api/users.py  # solapamientos con otras sesiones
relay claim api/users.py --session <id> --reason "uses refresh()"
relay sessions                # quién trabaja en qué, y dónde se solapan
relay recover                 # tras un fallo o una compactación: qué se sabe, qué cambió, qué es incierto
relay demo coordination       # dos sesiones simuladas sobre un proyecto sintético
```

<p align="center"><img alt="Vista general del panel de Relay con gráfico de actividad e inbox" src="assets/screenshots/dashboard-overview-dark.png" width="800"></p>

## Agentes

| | Claude Code | Codex | Cualquier terminal |
|---|---|---|---|
| Comandos de la CLI | Probados | No probados | Probados en Windows |
| Skill | Probada en sesiones reales headless: reanudar, guardar, pasar el trabajo | No probada | n/a |
| Inicio y fin de sesión automáticos | Probados | No disponibles | n/a |
| Coordinación de sesiones (estado, checkpoint antes de compactar, reservas) | Ejecutada en sesiones reales headless (Claude Code 2.1.334); el hook de espera de aprobación no está verificado | Solo mediante la skill y la CLI; no probada | Probada |

"No probado" significa exactamente eso: la skill de Codex se instala donde indica la documentación de OpenAI, pero nunca se ha ejecutado dentro de Codex.
Detalles: [Claude Code](docs/es/CLAUDE_CODE.md) · [Codex](docs/es/CODEX.md) · [estado de cada función](docs/PUBLIC_FEATURE_AUDIT.md) (en inglés)

## Privacidad

Relay no hace peticiones de red y no tiene cuentas. El estado se queda en `.relay/`, que git ignora por defecto.
Nunca ejecuta el código de tu proyecto y nunca hace commit ni push. Omite los archivos que suelen contener secretos y enmascara algunos formatos de token;
no es un detector de secretos, así que lee un traspaso antes de compartirlo. Tu agente de programación tiene su propia política de datos. [Detalles](docs/es/PRIVACY.md)

## Benchmark

`relay benchmark` compara tamaños aproximados de texto, y lo dice. En un proyecto diminuto el traspaso es más grande que el código.
Una prueba en una sesión real, una ejecución por lado, usó menos tokens de entrada con un traspaso; es demasiado poco para prometer ahorros.
Cifras, advertencias y cómo repetirlo: [docs/BENCHMARK.md](docs/BENCHMARK.md) (en inglés).

## Hoja de ruta

- **Hecho:** memoria, traspasos, comprobaciones, mesh, autopilot, plugin para Claude Code, panel, coordinación de sesiones.
- **Siguiente:** una prueba real con Codex, uso manual en macOS y Linux, publicación en PyPI con Trusted Publishing, un benchmark con varias tareas y ejecuciones. [Detalles](docs/RELAY_3_ROADMAP.md) (en inglés)
- **Quizá:** más lenguajes en mesh, comparar dos traspasos.

## Documentación

En español: [Inicio rápido](docs/es/QUICKSTART.md) · [Instalación](docs/es/INSTALLATION.md) · [Referencia de comandos](docs/es/CLI_REFERENCE.md) · [Panel](docs/es/DASHBOARD.md) ·
[Claude Code](docs/es/CLAUDE_CODE.md) · [Codex](docs/es/CODEX.md) · [Solución de problemas](docs/es/TROUBLESHOOTING.md) · [Actualización](docs/es/UPGRADING.md) ·
[Plataformas compatibles](docs/es/SUPPORTED_PLATFORMS.md) · [Limitaciones conocidas](docs/es/KNOWN_LIMITATIONS.md) · [Privacidad](docs/es/PRIVACY.md) · [Seguridad](docs/es/SECURITY.md)

En inglés: [Features](docs/FEATURES.md) · [Release audit](docs/PUBLIC_RELEASE_AUDIT.md) · [Real agent tests](docs/REAL_AGENT_TEST_RESULTS.md) · [Workflow validation](docs/USER_WORKFLOW_VALIDATION.md) · [Security audit](docs/SECURITY_AUDIT.md) · [Changelog](CHANGELOG.md)

## Contribuir

Los informes de errores de proyectos reales son lo más útil ahora mismo. Consulta [CONTRIBUTING.md](CONTRIBUTING.md) (en inglés) y [la política de seguridad](docs/es/SECURITY.md).

## Licencia

[MIT](LICENSE)

---

**Pruébalo en un proyecto que ya tengas.** Si te ahorra una explicación, una estrella ayuda a que otros lo encuentren; si te estorba, una issue ayuda todavía más.
