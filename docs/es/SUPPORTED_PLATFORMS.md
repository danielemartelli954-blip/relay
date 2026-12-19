# Plataformas compatibles y compatibilidad

> Traducción de [SUPPORTED_PLATFORMS.md](../SUPPORTED_PLATFORMS.md). Si hay diferencias, vale el texto en inglés.

Cada fila dice cómo se sabe. **Probado** significa una ejecución real del flujo de trabajo en esa plataforma durante el trabajo de esta versión
(indicada abajo). **CI** significa que las pruebas automáticas se ejecutan allí en cada push, pero nadie ha usado Relay allí a mano.
**Compatible** significa que debería funcionar y está cubierto por pruebas que no dependen de la plataforma. **Experimental** significa
que funciona en las pruebas que hicimos pero tiene carencias conocidas. **No verificado** significa que nadie lo ha ejecutado. Nada se indica como compatible
sin una de estas pruebas.

Estado a 2026-12-16, Relay 0.4.0 más los cambios no publicados de CHANGELOG.md.

## Sistemas operativos y Python

| Plataforma | Instalación (install.py, pipx, uv) | Batería de pruebas | Usado a mano | Estado |
|---|---|---|---|---|
| Windows 11, Python 3.13 | CI y a mano | CI (3.11, 3.13) y en local | sí: cada flujo de abajo, sesiones reales de Claude Code | **Probado** |
| Windows, Python 3.11 | CI | CI | no | Compatible |
| macOS 15 (runner Intel), Python 3.11 / 3.13 | CI | CI | no | Solo CI |
| macOS en Apple silicon | no | no (no está en CI) | no | No verificado |
| Ubuntu (runner más reciente), Python 3.11 / 3.13 | CI | CI | no | Solo CI |
| Otras distribuciones Linux, Alpine (musl) | no | no | no | No verificado; los paquetes de tree-sitter pueden necesitar un compilador |
| Python 3.10 o anterior | rechazado por install.py con una explicación | n/a | n/a | No compatible |
| Python 3.14 | no | no | no | No verificado |

## Agentes

| Integración | Pruebas | Estado |
|---|---|---|
| Plugin para Claude Code (hooks: SessionStart, UserPromptSubmit, Stop, PreCompact, SessionEnd) | Sesiones reales headless de Claude Code 2.1.334 en Windows: reanudar, guardar, dos sesiones activas sobre un mismo archivo, `/compact` y recuperación ([BENCHMARK.md](../BENCHMARK.md)) | **Probado** en Windows |
| Skill para Claude Code (`/relay`) | Las mismas pruebas: la skill se cargó y se siguió para reanudar y guardar | **Probado** en Windows |
| Hook Notification de Claude Code (petición de permiso) | No se dispara en modo headless; cubierto solo con datos simulados en las pruebas | No verificado |
| Hook PreToolUse de Claude Code (política strict) | Solo datos simulados en las pruebas | Experimental |
| Skill para Codex y bloque de AGENTS.md | Instalados y previsualizados por comandos y pruebas; nunca ejecutados en una sesión real de Codex | **No verificado** |
| Otros agentes (adaptadores en examples/adapters) | Ejemplos con pruebas sobre datos simulados | Experimental |

## Repositorios y proyectos

Todas las filas siguientes están cubiertas por `tests/test_release_lab.py`, que construye el proyecto y usa la línea de comandos real; se ejecutan en CI en los tres sistemas.

| Caso | Qué se comprueba | Estado |
|---|---|---|
| Repositorio Git | init, update, hechos puestos en duda cuando cambia el código | Compatible |
| Carpeta sin Git | mismo flujo, historial a partir de las instantáneas de Relay | Compatible |
| Cambio de rama | los hechos puestos en duda en una rama vuelven a valer al regresar | Compatible |
| Worktrees de Git enlazados | cada worktree conserva su propia memoria; la coordinación se comparte | Compatible |
| Monorepo con paquetes anidados (TS, Python, Go) | init, imports seguidos entre paquetes | Compatible |
| Árbol sintético de 1.500 archivos; copia de 2.316 archivos de la biblioteca estándar de Python (medida) | init y update; tiempos en [BENCHMARK.md](../BENCHMARK.md) | Compatible |
| Unicode y espacios en nombres de carpetas y archivos | con y sin git | Compatible |
| Nombres de archivo de 120 caracteres | | Compatible; las rutas de Windows de más de 260 caracteres no están probadas |
| Archivos de más de 500 KB y binarios | omitidos, nunca bloquean | Compatible |
| Archivos de secretos (.env, claves, credenciales) | nunca se leen ni se guardan | Compatible (por nombre de archivo; no analiza el contenido) |
| Enlaces simbólicos que salen del proyecto | no se siguen | Compatible: probado en CI en los tres sistemas (en local en Windows la prueba se omite sin el permiso para crear enlaces simbólicos) |
| Varios procesos relay a la vez | 12 escrituras simultáneas, no se pierde nada | Compatible |
| Escritura interrumpida, base de datos dañada | se deshace; se informa del daño; la restauración conserva la copia dañada | Compatible |
| Unidades de red, carpetas sincronizadas en la nube (OneDrive, Dropbox) | el bloqueo de SQLite allí no es fiable | No verificado; evitar |

## Componentes

| Componente | Se distribuye en | Necesita | Estado |
|---|---|---|---|
| Núcleo de Relay (CLI, memoria, traspasos, preflight, coordinación) | el paquete `project-relay` | Python 3.11+, git opcional | Alfa, probado |
| Panel (`relay dashboard`) | el mismo paquete; servidor HTTP de la biblioteca estándar, sin dependencias adicionales | un navegador; sin cuenta, sin red | Alfa, cubierto por pruebas unitarias, de API y con navegador headless |
| Plugin y skill para Claude Code | este repositorio (`hooks/`, `skills/`, `.claude-plugin/`) | Claude Code | Alfa, probado en Windows |
| Skill para Codex | el paquete (`relay codex-skill`) | Codex | No verificado |
| Companion (mascota de escritorio) | un proyecto aparte, no está en este paquete | nada en el núcleo de Relay depende de él | No auditado aquí |
