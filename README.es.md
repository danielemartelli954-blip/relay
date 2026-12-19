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

<p align="center"><img alt="relay init, save, resume, share" src="assets/demo/relay-demo.gif" width="800"><br><sub>Salida real de los comandos, en un pequeño proyecto de demostración.</sub></p>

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

Luego escribe `/relay`, o di "sigamos". `/relay save` y `/relay handoff` hacen las otras dos cosas. Al empezar cada sesión el agente recibe solo un resumen corto (el último guardado, el siguiente paso, las tareas abiertas, las notas por revisar); se guarda cuando tú o el agente ejecutáis save. Probado en sesiones reales de Claude Code 2.1.334 en Windows. [Detalles](docs/es/CLAUDE_CODE.md)

## ¿Cómo lo uso con Codex?

La misma skill, en el formato de skills de OpenAI. Esto la escribe en `~/.agents/skills/relay/`:

```
relay codex-skill --write
```

Reinicia Codex y escribe `$relay` o elige la skill en `/skills`. Misma CLI, misma memoria que Claude Code.

> **Aún sin verificar.** La skill sigue la documentación de OpenAI, pero no se ha ejecutado en una sesión real de Codex. Si la pruebas, [cuéntanos qué pasó](https://github.com/danielemartelli954-blip/relay/issues). [Detalles](docs/es/CODEX.md)

## ¿Cómo es el panel?

`relay dashboard` abre la misma memoria en el navegador, solo en `127.0.0.1`: siguiente paso, tareas, decisiones, traspasos y lo que necesita tu atención. La interfaz está en inglés. [Detalles](docs/es/DASHBOARD.md)

<p align="center"><img alt="Relay dashboard" src="assets/screenshots/dashboard-overview-dark.png" width="800"></p>

<details><summary>Más capturas: tareas, traspasos, terminal</summary>

![Tasks](assets/screenshots/dashboard-tasks-dark.png)
![Handoffs](assets/screenshots/dashboard-handoffs-dark.png)
![relay resume](assets/screenshots/cli-resume.png)
![relay save](assets/screenshots/cli-save.png)
![relay check](assets/screenshots/cli-handoff.png)

</details>

## La mascota 3D

<img alt="Relay companion" src="assets/screenshots/mascot.png" width="150" align="right">

Un pequeño robot que se queda en tu escritorio y reacciona a lo que pasa en el proyecto: una sesión que empieza, un guardado, un traspaso, una comprobación fallida.

Es **experimental y aún no está publicada**: se compila desde el código fuente, solo se ha probado en Windows 11 y no forma parte de este repositorio ni de esta instalación. Relay no la necesita.

<br clear="right">

## ¿Mis datos son privados?

Se quedan en tu ordenador. Relay no hace peticiones de red y no tiene cuenta ni telemetría. Las notas viven en `.relay/`, ignorada por git por defecto. Nunca ejecuta el código de tu proyecto y nunca hace commit ni push.

Salta los archivos que suelen contener secretos, pero no es un detector de secretos: lee un traspaso antes de compartirlo. Tu agente de IA tiene su propia política de datos. [Privacidad](docs/es/PRIVACY.md) · [Auditoría de seguridad](docs/SECURITY_AUDIT.md)

## Vídeos

<p align="center"><a href="assets/demo/short-demo.mp4"><img alt="Video" src="assets/demo/video-thumbnail.png" width="420"></a></p>

[Relay en 60 segundos](assets/demo/short-demo.mp4) (1:09) · [Tutorial completo](assets/demo/full-walkthrough.mp4) (6:39). Sin sonido, en inglés, montados con salida real de una versión 0.5.0 anterior: algunas líneas de `resume` y `save` hoy son distintas. [Guiones y subtítulos](assets/demo/narration-en.md), en inglés e italiano.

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
