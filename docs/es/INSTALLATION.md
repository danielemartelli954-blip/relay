# Instalación

> Traducción de [INSTALLATION.md](../INSTALLATION.md). Si hay diferencias, vale el texto en inglés. Los mensajes de error siguen en inglés, tal como los imprimen las herramientas.

Relay es un programa de línea de comandos escrito en Python. Todavía no está en PyPI; se instala desde este repositorio.
Cada problema que conocemos está en [Si algo sale mal](#si-algo-sale-mal), con su solución.

## La vía rápida

Necesitas **Python 3.11 o posterior**. Compruébalo primero:

| | Windows (PowerShell) | macOS | Linux |
|---|---|---|---|
| 1. Comprobar Python | `py --version` | `python3 --version` | `python3 --version` |
| 2. Descargar el instalador | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` | igual que en macOS |
| 3. Instalar | `py install.py --add-to-path` | `python3 install.py --add-to-path` | `python3 install.py --add-to-path` |
| 4. Comprobar | abre una terminal **nueva** y ejecuta `relay doctor` | igual | igual |

Si el paso 1 falla o muestra una versión inferior a la 3.11, consulta [No se encuentra Python](#no-se-encuentra-python) o [Python es demasiado antiguo](#python-es-demasiado-antiguo).
Si ya tienes una copia del repositorio (un `git clone` o el ZIP descargado), sáltate el paso 2 y ejecuta el paso 3 dentro de esa carpeta.

Después **reinicia Claude Code o tu editor**, para que sus hooks encuentren `relay`, y sigue con [Claude Code y Codex](#claude-code-y-codex).

## Qué hace install.py

Solo usa la biblioteca estándar de Python, nunca usa `sudo` e instala solo para tu usuario.

1. Comprueba la versión de Python y, si es demasiado antigua, dice qué instalar.
2. Instala Relay con **pipx** si lo tienes, si no con **uv**, si no en un entorno privado; si uno falla prueba el siguiente
   (`%LOCALAPPDATA%\relay\venv` en Windows, `~/.local/share/relay/venv` en los demás, enlazado como `~/.local/bin/relay`).
   Elige con `--method pipx|uv|venv`.
3. Instala desde la carpeta en la que está cuando es una copia del repositorio; si no, desde el archivo de GitHub de la
   rama principal (no hace falta git). `--source` elige otra cosa.
4. Ejecuta `relay --version` para demostrar que arranca y luego te dice si `relay` está en el PATH.
   Con `--add-to-path` añade la carpeta por ti: el PATH de usuario en el registro de Windows, o una línea marcada en `~/.bashrc`, `~/.zshrc` o la configuración de fish.
5. Si pip falla, lee la salida de pip y te remite a la sección correspondiente de abajo.

`--dry-run` muestra los comandos sin ejecutarlos. `--uninstall` quita lo que instaló.

## Otras formas

| Herramienta | Comando |
|---|---|
| pipx | `pipx install "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| uv | `uv tool install "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| Desde una copia del repositorio | `pipx install .` o `uv tool install .` |
| pip a secas, dentro de un entorno virtual que gestionas tú | `python -m pip install .` |

pipx y uv ponen `relay` en su propia carpeta; `pipx ensurepath` o `uv tool update-shell` la añade al PATH.
No uses `sudo pip install`: consulta [Permiso denegado](#permiso-denegado).

El job `install` de la CI de este repositorio ejecuta install.py con cada uno de sus tres métodos, y después `relay doctor` y `relay init`, en Windows, macOS (Intel) y Ubuntu.

## Actualización

Ejecuta de nuevo el mismo comando de instalación (`py install.py` / `python3 install.py`, o `pipx install --force ...`, o
`uv tool install --reinstall ...`). Después `relay --version` y `relay doctor`. La memoria de los proyectos en cada carpeta `.relay/` se conserva.

## Desinstalación

En cada proyecto donde quieras quitar la memoria de Relay: `relay uninstall --yes`. Después quita el programa:
`py install.py --uninstall` (o `python3 install.py --uninstall`), o `pipx uninstall project-relay`, o `uv tool uninstall project-relay`.
Si añadiste la carpeta de Relay al PATH, quita esa entrada (install.py marca su línea con `# added by Relay's install.py`).

## Claude Code y Codex

- **Claude Code:** `/plugin marketplace add <ruta de tu copia del repositorio>` y después `/plugin install relay@relay`. Detalles: [CLAUDE_CODE.md](CLAUDE_CODE.md).
- **Codex:** `relay codex-skill --write` y reinicia Codex. Nunca probado en un Codex real. Detalles: [CODEX.md](CODEX.md).
- **Después, en un proyecto:** `relay init`, y `relay dashboard` para la vista web local. Su página Guide te guía en todo.

## Si algo sale mal

Lee primero las últimas líneas que imprimió el instalador y luego ejecuta `relay doctor` si `relay` llega a arrancar: imprime `FIX` con el
comando que arregla cada problema. Cada entrada de abajo dice de dónde sale el texto del mensaje: **reproducido** (ejecutado en un equipo
real mientras se escribía esta guía), **del código de pip o de Python**, o **descrito** (no lo reprodujimos; se describe el síntoma).

### No se encuentra Python

- **Windows.** Escribir `python` abre la Microsoft Store, o imprime un mensaje (en tu idioma) que dice que no se encontró Python
  y remite a la Store; el código de salida no es cero. (Reproducido. Ese `python` es un acceso directo de Windows, no Python.)
  Instala Python desde https://www.python.org/downloads/ y marca **Add python.exe to PATH**, o ejecuta `winget install Python.Python.3.13`.
  Después usa `py` (el lanzador de Python), que funciona incluso cuando `python` no. Para silenciar el acceso directo:
  Configuración > Aplicaciones > Configuración avanzada de aplicaciones > Alias de ejecución de aplicaciones, desactiva `python.exe` y `python3.exe`.
- **macOS.** `python3` puede ofrecer instalar las Command Line Tools (descrito). Acepta, o instala Python con `brew install python@3.13` o desde python.org.
- **Linux.** Usa tu gestor de paquetes, por ejemplo `sudo apt install python3 python3-venv` o `sudo dnf install python3`.

### Python es demasiado antiguo

pip imprime (reproducido): `ERROR: Package 'project-relay' requires a different Python: 3.10.0 not in '>=3.11'`.
install.py lo dice antes de que arranque pip. Instala la 3.11 o posterior junto a la antigua (no quites el Python del sistema en Linux o macOS)
y ejecuta el instalador con ella: `py -3.13 install.py`, `python3.13 install.py` o `python3.12 install.py`.
Si tu distribución no ofrece un paquete de Python más reciente, usa `uv`, que puede descargar su propio Python:
`uv tool install --python 3.13 "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"`.

### Varios Python, y pip instala en el equivocado

Descrito. `pip install` funcionó pero falta `relay`, o se ejecuta un `relay` antiguo. `pip` puede pertenecer a un Python distinto de `python`.
Ejecuta siempre pip a través del Python que quieres: `py -m pip ...` o `python3 -m pip ...`. install.py lo hace por ti.

### externally-managed-environment

pip se niega con `error: externally-managed-environment` (de pip; la regla es la PEP 668) en Debian, Ubuntu y Fedora recientes y en el Python de Homebrew.
Protege el Python del propio sistema. install.py nunca instala en ese Python; si lo viste usando pip por tu cuenta, usa en su lugar install.py, pipx o uv.
No pases `--break-system-packages`.

### Falta el módulo venv

En Debian y Ubuntu el módulo venv es un paquete aparte; el mensaje de Python dice `ensurepip is not available` (del módulo venv de CPython)
y nombra el paquete. Instálalo según tu versión: `sudo apt install python3-venv` o `sudo apt install python3.12-venv`.
O instala pipx (`sudo apt install pipx`) y vuelve a ejecutar install.py: usará pipx.

### No hay paquete compatible

pip dice `Could not find a version that satisfies` un requisito (de pip). Suele ser un Python no compatible (por ejemplo una 3.15 preliminar)
o una plataforma poco habitual. Hay paquetes listos para cada dependencia para Python 3.11 a 3.14 en Windows (x64 y ARM64),
macOS (Intel y Apple Silicon) y Linux con glibc (x86-64 y ARM64), comprobado en PyPI el 2026-12-16. Usa una de esas versiones de Python.

### Hace falta un compilador

Descrito. pip empieza a compilar una dependencia desde el código fuente y falla, mencionando `Microsoft Visual C++` en Windows o `gcc` / `cc` en otros sistemas.
Solo ocurre cuando ningún paquete listo encaja; consulta [No hay paquete compatible](#no-hay-paquete-compatible). En Alpine Linux (musl),
`watchdog` no tiene paquete listo: primero `apk add build-base python3-dev`. En macOS: `xcode-select --install`.
En Windows, en lugar de instalar las Build Tools, usa un Python estándar de python.org.

### Permiso denegado

Descrito. pip no puede escribir en una carpeta del sistema. No uses `sudo pip` ni una terminal de administrador: mezcla Relay con el Python del sistema
y puede romper herramientas del sistema. install.py, pipx y uv instalan solo para tu usuario. Si tu propia carpeta de usuario no admite escritura, pregunta a tu administrador
o indica con `--dir` una carpeta tuya.

### Entornos conda

Descrito. Dentro de un entorno conda activado, `python -m pip install .` funciona, pero `relay` solo existe mientras ese entorno esté activo,
así que los hooks de Claude Code no lo encontrarán. Mejor usa install.py con un Python de python.org, o pipx.

### pipx rechaza su carpeta

Las versiones recientes de pipx se niegan a guardar sus datos cuando otra cuenta puede modificar la carpeta de pipx. El mensaje empieza por
`Cannot save pipx metadata for project-relay` (visto en los runners de Ubuntu y macOS de GitHub, donde la carpeta de pipx es compartida).
install.py prueba entonces uv y después su propio entorno, por sí solo. Para arreglar pipx, sigue lo que dice su mensaje: quita al grupo y a los
demás el permiso de escritura sobre la carpeta que nombra, o define `PIPX_HOME` y `PIPX_BIN_DIR` con carpetas que solo tú puedas modificar. O usa `--method venv`.

### Problemas de red

Descrito. Los mensajes contienen `CERTIFICATE_VERIFY_FAILED`, `ProxyError`, `Failed to establish a new connection` o un tiempo de espera agotado.
- **Proxy de empresa:** defínelo antes de instalar. PowerShell: `$env:HTTPS_PROXY = "http://proxy.example:8080"`. macOS y Linux: `export HTTPS_PROXY=http://proxy.example:8080`.
- **Errores de certificado** (un proxy o un antivirus que inspecciona HTTPS): pide a informática el archivo del certificado raíz de la empresa y después `$env:PIP_CERT = "C:\ruta\empresa.pem"` o `export PIP_CERT=/ruta/empresa.pem`. Evita desactivar la verificación.
- **GitHub bloqueado:** descarga el ZIP del repositorio de otra forma, descomprímelo y ejecuta install.py dentro de la carpeta: entonces solo hace falta pypi.org.
- **Sin internet:** en un equipo conectado con el mismo sistema y la misma versión de Python, ejecuta `python -m pip wheel . -w wheels` en la carpeta del repositorio,
  copia la carpeta `wheels` y luego `python -m pip install --no-index --find-links wheels project-relay` dentro de un entorno virtual.

### No se encuentra git

pip imprime (reproducido): `ERROR: Cannot find command 'git' - do you have 'git' installed and in your PATH?`. Usaste una dirección `git+https://`.
Usa en su lugar la dirección del ZIP (lo que hace install.py), o instala git (`winget install Git.Git`, `xcode-select --install`, `sudo apt install git`).
Relay funciona sin git, con menos historial.

### No se encuentra relay después de instalar

- PowerShell (reproducido) indica que el término `relay` no se reconoce, con `CommandNotFoundException`. bash imprime `relay: command not found` (reproducido); zsh y fish dicen lo mismo a su manera.
- pip puede haber avisado de que la carpeta `is not on PATH` (de pip).

Causa: la carpeta que contiene `relay` no está en el PATH, o esta terminal se abrió antes de que cambiara el PATH.
1. Abre una terminal **nueva** (en Windows, una ventana nueva, no una pestaña nueva de una ventana abierta antes del cambio).
2. Ejecuta de nuevo el instalador con `--add-to-path`, o añade tú la carpeta que imprimió:
   - PowerShell: `[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path','User') + ';<carpeta>', 'User')`
   - bash: `echo 'export PATH="<carpeta>:$PATH"' >> ~/.bashrc` · zsh: lo mismo con `~/.zshrc` · fish: `fish_add_path <carpeta>`
3. Comprueba con `relay --version`.

### Otro relay se interpone

Descrito. `relay --version` muestra una versión más antigua, o responde otro programa. Lista todas las copias: `where.exe relay` (Windows) o `which -a relay`.
Quita la antigua (`pipx uninstall project-relay`, `uv tool uninstall project-relay`, `python -m pip uninstall project-relay`), o pon la carpeta de Relay antes en el PATH.
`relay doctor` lo indica como `relay on PATH is this version`. install.py se niega a sustituir un `~/.local/bin/relay` que no creó él.

### Archivo en uso en Windows

Descrito. Una actualización falla con `Access is denied` sobre `relay.exe`: Relay está en marcha (un panel, o el hook de un agente). Detén el panel (Ctrl+C), cierra Claude Code y vuelve a ejecutar el instalador.

### Disco lleno

Descrito. `No space left on device`: libera espacio. Instalado con pipx en Windows, Relay y sus dependencias ocupan 24 MB (medido); un entorno privado añade pip, y la caché de descargas de pip también necesita espacio, así que deja unos 100 MB libres.

### PowerShell bloquea los scripts

Descrito. Activar un entorno virtual con `Activate.ps1` falla porque la ejecución de scripts está desactivada. install.py no necesita activación.
Si gestionas tu propio entorno, ejecuta directamente su programa (`.venv\Scripts\relay.exe`), o permite tus propios scripts con
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### Rutas largas, OneDrive o caracteres especiales en la carpeta de usuario

Descrito. Errores por una ruta demasiado larga, archivos bloqueados durante la sincronización o caracteres que rompen una herramienta. Instala en una carpeta local corta:
`py install.py --dir C:\relay\venv --add-to-path`. Evita las carpetas sincronizadas con OneDrive para el entorno; la predeterminada (`%LOCALAPPDATA%`) no se sincroniza.

### Claude Code informa de un error de hook al iniciar la sesión

El plugin ejecuta `relay` al iniciar la sesión, en cada mensaje y al final de cada turno. Si Claude Code no lo encuentra,
muestra un único error de hook al iniciar la sesión, con las palabras de tu shell; los demás hooks terminan en silencio (visto en una sesión real).
- Cierra Claude Code por completo y vuelve a abrirlo después de instalar, para que lea el nuevo PATH.
- En macOS, las aplicaciones abiertas desde el Dock o el Finder pueden no leer `~/.zshrc`. Abre Claude Code desde una terminal donde `relay --version` funcione.
- En esa terminal, `relay doctor` debe mostrar `ok   relay on PATH`.

### El plugin de Claude Code no se instala

Descrito. `/plugin marketplace add` necesita la carpeta que contiene `.claude-plugin/`, con su ruta completa. Después, `/plugin install relay@relay`.

### Los hooks no imprimen nada

Los hooks solo actúan en proyectos inicializados y de confianza en este equipo. Ejecuta `relay init` en el proyecto; `relay doctor` muestra allí `hooks trust this project`.

### Codex no ve la skill

Descrito; la compatibilidad con Codex no está probada. `relay codex-skill --write` escribe `~/.agents/skills/project-relay/SKILL.md`
(o `./.agents/...` con `--project`). Reinicia Codex y pídele que use `$project-relay`.

### Panel: el puerto está ocupado

Relay imprime (reproducido, con el puerto que pediste y el motivo del sistema en tu idioma): `relay: cannot listen on port 8798 (...): try relay dashboard --port 0`. Otro programa usa el puerto; `--port 0` elige uno libre.

### Panel: no se abre ningún navegador

WSL, SSH o un servidor sin escritorio. Ejecuta `relay dashboard --no-browser` y abre la dirección impresa en un navegador del mismo equipo.
Solo escucha en 127.0.0.1; desde otro equipo usa el reenvío de SSH: `ssh -L 8787:127.0.0.1:8787 <host>` y abre la dirección en local.
Si un cortafuegos pregunta por Relay, no necesita acceso a la red.

### Tras actualizar sigue arrancando una versión antigua

`relay --version` muestra el número antiguo: ejecuta de nuevo el instalador, o `pipx install --force ...` / `uv tool install --reinstall ...`,
y consulta [Otro relay se interpone](#otro-relay-se-interpone). Después reinicia Claude Code.

### WSL

Descrito. Windows y WSL son sistemas separados: si tu agente funciona allí, instala Relay dentro de WSL con los pasos de Linux.

### Otra cosa falló

Abre una issue con: tu sistema y tu versión de Python, las últimas 20 líneas de la salida del instalador y la salida de `relay doctor`.
Quita antes tu nombre de usuario y tus rutas.
