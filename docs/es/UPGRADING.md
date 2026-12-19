# Actualizar Relay

> Traducción de [UPGRADING.md](../UPGRADING.md). Si hay diferencias, vale el texto en inglés.

Relay todavía no está en PyPI. Se actualiza ejecutando de nuevo el instalador; la memoria de cada proyecto en `.relay/` se queda donde está.

## Antes de actualizar

En cada proyecto que te importe, haz una copia de seguridad. Tarda un segundo y es la única forma de volver atrás si algo sale mal:

```
relay backup
```

Imprime la ruta de la copia (por defecto en `.relay/backups/`). Cópiala fuera del proyecto si quieres que sobreviva a `relay uninstall`.

## Actualización

Ejecuta el mismo comando con el que instalaste:

| Instalaste con | Actualiza con |
|---|---|
| `install.py` | `py install.py` (Windows) o `python3 install.py` (macOS, Linux), con una copia nueva de install.py |
| pipx | `pipx install --force "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| uv | `uv tool install --reinstall "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |

Después comprueba:

```
relay --version
relay doctor --full      # en un proyecto
```

`relay doctor` también te dice si en el PATH aparece antes una copia más antigua de `relay`.

## Qué pasa con los proyectos existentes

- El formato de los datos tiene un número de versión (`PRAGMA user_version`, ahora 1). Hasta ahora todas las versiones lo han mantenido en 1: los campos nuevos se añadieron con valores por defecto, así que un proyecto escrito por un Relay más antiguo se abre sin cambios, y no se reescribe nada hasta que ejecutas un comando que guarda.
- Si un proyecto lo escribió un Relay **más reciente** que el que usas, Relay se niega a tocarlo y dice `this state was written by a newer Relay: update Relay`. Nunca baja la versión de un archivo.
- Un Relay más antiguo que abre un proyecto escrito por uno más reciente con la misma versión de formato ignora los campos que no conoce. Comprobado con la 0.4.0 leyendo datos escritos por el código actual (consulta la comprobación de actualización en [RELEASE_CHECKLIST.md](../RELEASE_CHECKLIST.md), en inglés).
- Desde la 0.6.0, `relay share` y `relay handoff` escriben el formato de traspaso 1.1, que añade el siguiente paso y los intentos fallidos. Relay 0.5.0 sigue leyendo estos archivos e ignora los campos nuevos.
- Desde la 0.5.0, Relay solo lee la memoria de un proyecto si se creó en este ordenador. Tras copiar o mover un proyecto, o si llega en una descarga, ejecuta una vez `relay init --trust` en él.
- `.relay/coord.db` (coordinación entre sesiones activas) no guarda memoria. Si alguna versión lo cambia de forma incompatible, las notas de la versión dirán que primero cierres todas las sesiones.

## Si la actualización sale mal

1. Vuelve a la versión anterior: reinstálala con la URL de su archivo, por ejemplo
   `py install.py --source "https://github.com/danielemartelli954-blip/relay/archive/<commit>.zip"`.
2. Si los datos de un proyecto están dañados: `relay restore <copia> --yes`. La restauración siempre guarda una copia del estado que sustituye en
   `.relay/backups/before-restore-*.db`, así que no puede empeorar las cosas.
3. Si sigues atascado: `relay support` y abre una issue con el informe adjunto. Consulta [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## Notas de la versión

Todos los cambios que afectan a los datos guardados o a los comandos están en [CHANGELOG.md](../../CHANGELOG.md) (en inglés).
