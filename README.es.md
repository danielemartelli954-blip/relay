<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/relay-logo-dark.svg">
    <img alt="Relay" src="assets/branding/relay-logo-light.svg" width="236">
  </picture>
</p>

<h3 align="center">Sigue donde se quedó tu última sesión de IA.</h3>

<p align="center"><a href="README.md">English</a> · <a href="README.it.md">Italiano</a> · <a href="README.fr.md">Français</a> · <b>Español</b></p>

<p align="center">Relay es una memoria de proyecto local para Claude Code, Codex y tu terminal.<br>Deja de explicar tu proyecto otra vez en cada sesión con IA: <b>reanudar</b>, <b>guardar</b>, <b>pasar el trabajo</b>.</p>

<p align="center">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-22D3EE">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3B82F6">
  <img alt="Local, no AI API" src="https://img.shields.io/badge/local-no%20AI%20API-64748B">
  <img alt="Status: alpha" src="https://img.shields.io/badge/status-alpha-F2B45A">
</p>

<p align="center"><img alt="relay init, save, resume, share" src="assets/demo/relay-demo.gif" width="800"><br><sub>Salida real de los comandos, en un pequeño proyecto de demostración: guardar, retomar, traspasar, y una tarea pasada a otra herramienta de IA.</sub></p>

> Traducción de [README.md](README.md), que sigue siendo la referencia.

## Tres cosas que recordar

| | Claude Code | Terminal | Qué obtienes |
|---|---|---|---|
| **Resume** | `/relay` | `relay resume` | dónde se paró el trabajo, decisiones, tareas abiertas, el siguiente paso |
| **Save** | `/relay save` | `relay save "Cart done" --next "Add tests"` | qué cambió y en qué punto estás, guardado para la próxima vez |
| **Handoff** | `/relay handoff` | `relay share` | un archivo para otra sesión, otro agente u otra persona |

Ese es todo el uso diario. Lo demás es opcional.

## ¿Qué es Relay?

Una herramienta de línea de comandos que guarda las notas de un proyecto de código en una carpeta `.relay/`: qué cambió, qué se decidió y por qué, qué falló, qué queda por hacer. Tu agente de IA las lee al empezar la sesión y las completa al terminar.

## ¿Por qué usarlo?

Para quien trabaja en un proyecto a lo largo de muchas sesiones con un agente de IA, o lo pasa entre agentes y personas.

- Las notas apuntan al código del que salen. Si ese código cambia, Relay las marca **para revisar**.
- Una sesión nueva parte de un resumen corto, sin releer el código ni volver a preguntártelo todo.
- Las decisiones conservan su motivo, así el siguiente agente sabe que no debe deshacerlas.
- Cambias de agente, o pasas el trabajo a un compañero, con un archivo.

## ¿Cómo funciona?

<p align="center"><img alt="Relay architecture" src="assets/diagrams/architecture.svg" width="620"></p>

Relay no tiene IA propia. Compara los hashes de los archivos y mantiene una pequeña base SQLite; tu agente razona y llama al comando `relay`. Sin cuenta, sin servidor, sin red.

## ¿Cómo se instala?

Necesitas Python 3.11 o más reciente. Git es opcional. Relay todavía no está en PyPI.

| | Windows (PowerShell) | macOS / Linux |
|---|---|---|
| 1. Descarga el instalador | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` |
| 2. Instala | `py install.py --add-to-path` | `python3 install.py --add-to-path` |
| 3. Comprueba, en un terminal nuevo | `relay doctor` | `relay doctor` |

Después, dentro de tu proyecto:

```
relay init
relay save "First look done" --next "Fix the login test"
relay resume
```

No hacen falta permisos de administrador. pipx, uv, actualizar, desinstalar y problemas conocidos: [docs/es/INSTALLATION.md](docs/es/INSTALLATION.md). Guía de cinco minutos: [docs/es/QUICKSTART.md](docs/es/QUICKSTART.md).

## ¿Cómo lo uso con Claude Code?

Instala primero Relay (arriba): el plugin llama al comando `relay`, no lo instala. Después escribe estas dos líneas en Claude Code:

```
/plugin marketplace add danielemartelli954-blip/relay
/plugin install relay@relay
```

Luego escribe `/relay`, o di "sigamos". `/relay save` y `/relay handoff` hacen las otras dos cosas. Al empezar cada sesión el agente recibe solo un resumen corto (el último guardado, el siguiente paso, las tareas abiertas, las notas por revisar); se guarda cuando tú o el agente ejecutáis save. Probado en sesiones reales de Claude Code en Windows (2.1.334 para el plugin, 2.1.352 para el Work Exchange por MCP). [Detalles](docs/es/CLAUDE_CODE.md)

## ¿Cómo lo uso con Codex?

La misma skill, en el formato de skills de OpenAI. Esto la escribe en `~/.agents/skills/relay/`:

```
relay codex-skill --write
```

Reinicia Codex y escribe `$relay` o elige la skill en `/skills`. Misma CLI, misma memoria que Claude Code.

> **Aún sin verificar.** La skill sigue la documentación de OpenAI, pero no se ha ejecutado en una sesión real de Codex. Si la pruebas, [cuéntanos qué pasó](https://github.com/danielemartelli954-blip/relay/issues). [Detalles](docs/es/CODEX.md)

## Pasar trabajo entre herramientas de IA (Work Exchange)

**Relay conecta las herramientas de IA que ya usas, para que el trabajo pase de una a otra sin perder el contexto.** Piensas en ChatGPT, construyes en Claude Code, revisas con Codex: una especificación, una tarea o una revisión viaja como **paquete de trabajo**, con objetivo, criterios de aceptación y permisos, y vuelve como **resultado** que muestra lo que el agente dice que hizo *y* qué archivos cambiaron de verdad.

```
relay work paste --project . --to claude_code    # una especificación copiada de ChatGPT
relay work open <id>                             # la apruebas; una línea para dar a Claude Code
relay work show <id>                             # el resultado y los archivos que cambiaron de verdad
relay work accept <id>                           # o: relay work rework <id> --corrections "..."
```

Solo una persona aprueba un paquete (en la terminal o con el botón Approve del panel) y solo una persona acepta su resultado: el servidor MCP no tiene herramientas para eso. El texto copiado de un chat queda marcado como dato importado, nunca como tus instrucciones. Ninguna IA decide y nada sale del ordenador.

| Herramienta | Cómo se conecta | Verificado |
|---|---|---|
| Claude Code | MCP (`relay mcp`), CLI, skill | **sí**, en una sesión real |
| Codex, Gemini CLI, Cursor, Windsurf | MCP (`relay work connect <tool>`) | configurado según su documentación, aún sin probar |
| ChatGPT, Claude, Gemini, Perplexity (web) | extensión "Send to Relay", o copiar y pegar | lado host probado; la extensión aún no en un navegador real |

<p align="center"><img alt="La página Work between tools del panel" src="assets/screenshots/dashboard-work-dark.png" width="800"></p>

[Primer paquete de trabajo](docs/guides/FIRST_WORK_PACKAGE.md) · [Cómo funciona](docs/architecture/WORK_EXCHANGE.md) · [Qué está verificado](docs/testing/COMPATIBILITY_MATRIX.md) (en inglés)

## ¿Cómo es el panel?

`relay dashboard` abre la misma memoria en el navegador, solo en `127.0.0.1`: siguiente paso, tareas, decisiones, traspasos y lo que necesita tu atención. La interfaz está en inglés. [Detalles](docs/es/DASHBOARD.md)

<p align="center"><img alt="Relay dashboard" src="assets/screenshots/dashboard-overview-dark.png" width="800"></p>

<details><summary>Más capturas: tema claro, tareas, traspasos, terminal</summary>

![Where things stand, tema claro](assets/screenshots/dashboard-overview-light.png)
![Tasks](assets/screenshots/dashboard-tasks-dark.png)
![Handoffs](assets/screenshots/dashboard-handoffs-dark.png)
![relay resume](assets/screenshots/cli-resume.png)
![relay save](assets/screenshots/cli-save.png)
![relay check](assets/screenshots/cli-handoff.png)

</details>

## La mascota 3D y el tutor (experimentales)

<img alt="Relay companion" src="assets/screenshots/mascot.png" width="150" align="right">

Un pequeño robot que se queda en tu escritorio y reacciona a lo que pasa en el proyecto: una sesión que empieza, un guardado, un traspaso, una comprobación fallida. Relay no la necesita.

Es **experimental**. El código está en [`companion-desktop/`](companion-desktop/) (Tauri y Three.js) y no hay una descarga lista: la compilas tú, con Node.js y Rust. Solo se ha probado en Windows 11 y el binario no se ha vuelto a compilar para esta versión. Los comandos `relay companion` vienen con Relay y funcionan sin la app: un techo de permisos que solo tú puedes subir, un registro, un interruptor de parada y una página **Companion** en el panel.

**El tutor** (`relay companion tutor ask "..."`) no tiene un modelo de IA propio y decide con reglas fijas. Responde solo donde Relay sabe de verdad: un curso de Python integrado, con ejercicios, y los mensajes de error comunes. Para lo demás dice que necesita un proveedor de IA que *tú* declaraste, muestra lo que se enviaría y no envía nada hasta que apruebes. Sus textos están **solo en italiano** por ahora; las respuestas de un proveedor de IA real a través del tutor aún no se han probado. [Tutor](docs/RELAY_COMPANION_TUTOR.md) · [Seguridad](docs/COMPANION_SECURITY.md)

<br clear="right">

## Qué funciona hoy

| Parte | Estado | Cómo se comprobó |
|---|---|---|
| Memoria del proyecto: save, resume, traspaso, decisiones, tareas | estable para el día a día | tests automáticos en Windows, macOS y Linux; uso a mano en Windows |
| Panel | estable | tests automáticos, uno de ellos abre cada página en un navegador real |
| Work Exchange: paquetes, aprobación, resultados | nuevo, probado | tests automáticos; un recorrido completo con una sesión real de Claude Code |
| Servidor MCP (`relay mcp`) | Claude Code **verificado**; Codex, Gemini CLI, Cursor, Windsurf **sin verificar** | sesión real de Claude Code 2.1.352 |
| Extensión "Send to Relay" | lado host probado | la extensión aún no en un navegador real |
| Mascota de escritorio | experimental | el front end compila y pasa sus tests; el binario no se compiló para esta versión |
| Tutor | experimental, solo italiano | ejecuciones reales sin proveedor; el camino hacia un proveedor real no está probado |
| Voz, capturas y documentos como entrada | no disponibles | |

Lo que encontró la última revisión completa y lo que sigue abierto: [informe de consolidación](docs/consolidation/FINAL_CONSOLIDATION_REPORT.md) · [limitaciones conocidas](docs/KNOWN_LIMITATIONS.md) (en inglés).

## ¿Mis datos son privados?

Se quedan en tu ordenador. Relay no hace peticiones de red y no tiene cuenta ni telemetría. Las notas viven en `.relay/`, ignorada por git por defecto. Nunca ejecuta el código de tu proyecto y nunca hace commit ni push.

Salta los archivos que suelen contener secretos, pero no es un detector de secretos: lee un traspaso antes de compartirlo. Tu agente de IA tiene su propia política de datos. [Privacidad](docs/es/PRIVACY.md) · [Auditoría de seguridad](docs/SECURITY_AUDIT.md)

## Vídeos

<p align="center"><a href="assets/demo/short-demo.mp4"><img alt="Video" src="assets/demo/video-thumbnail.png" width="420"></a></p>

[Demo corta](assets/demo/short-demo.mp4) (2:00) · [Tutorial completo](assets/demo/full-walkthrough.mp4) (5:10). Sin sonido, en inglés, montados con salida real de Relay 0.6.0 en un proyecto de demostración y capturas reales del panel; muestran también el Work Exchange y el tutor. El lado del agente (por MCP) se describe, no se filma. [Guiones y subtítulos](assets/demo/narration-en.md), en inglés e italiano.

## Preguntas frecuentes

**¿Relay es un modelo de IA o un chatbot?** No. Es una herramienta de línea de comandos con una base de datos local. Quien razona es tu agente.

**¿Sustituye a Claude Code o a Codex?** No. Trabaja junto a ellos y les da notas de las que partir.

**¿Evita que se pierda el contexto?** No del todo. Guarda lo que guardáis tú o el agente. Lo que nadie registra se pierde igual.

**¿Ahorra tokens?** No lo hemos medido, así que no lo prometemos.

**He clonado un proyecto que ya trae una carpeta `.relay/`.** Relay no la leerá hasta que tú lo decidas, porque esas notas las escribió otra persona. Si te fías, ejecuta `relay init --trust`.

**¿Qué diferencia hay entre `relay share` y `relay handoff`?** `share` escribe `.relay/handoff.link`, el archivo que leen otra sesión, otro agente o `relay check`. `handoff` escribe una copia en Markdown para una persona y actualiza el mismo archivo `.link`. Para pasar el trabajo sirven los dos.

**¿En qué sistemas?** Python 3.11+. Desarrollado y probado a mano en Windows 11; macOS y Linux pasan por CI. Detalles: [plataformas compatibles](docs/es/SUPPORTED_PLATFORMS.md).

## Ir más allá

| Quieres | Comando | Leer |
|---|---|---|
| Saber por qué está una línea | `relay why file:line` | [CLI](docs/es/CLI_REFERENCE.md) |
| Revisar un archivo antes de cambiarlo | `relay preflight <file>` | [Features](docs/FEATURES.md) |
| Varios agentes en un proyecto | `relay sessions` | [Coordination](docs/RELAY_COORDINATION_PROTOCOL.md) |
| Ver quién usa código compartido (experimental) | `relay mesh impact` | [Mesh](docs/MESH.md) |
| Mantener la memoria al día sola (experimental) | `relay autopilot run` | [Autopilot](docs/AUTOPILOT.md) |
| Arreglar algo que no funciona | `relay doctor` | [Troubleshooting](docs/es/TROUBLESHOOTING.md) |

`relay --help` lista todos los comandos, por grupos.

## Estado del proyecto

Relay está en **alfa pública**. Probado a mano en Windows y en CI en Windows, macOS y Linux. Qué está verificado y qué no: [plataformas](docs/es/SUPPORTED_PLATFORMS.md), [límites conocidos](docs/es/KNOWN_LIMITATIONS.md), [auditoría de publicación](docs/PUBLIC_RELEASE_AUDIT.md), [changelog](CHANGELOG.md).

## ¿Cómo puedo contribuir?

Pruébalo en un proyecto que ya tengas y [abre una issue](https://github.com/danielemartelli954-blip/relay/issues) con lo que te confundió o se rompió: es lo más útil ahora mismo. Para el código, mira [CONTRIBUTING.md](CONTRIBUTING.md). Para seguridad, [SECURITY.md](docs/es/SECURITY.md).

[MIT](LICENSE)
