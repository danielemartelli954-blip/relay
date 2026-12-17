# Claude Code

> Traducción de [CLAUDE_CODE.md](../CLAUDE_CODE.md). Si hay diferencias, vale el texto en inglés.

Instala primero la CLI ([INSTALLATION.md](INSTALLATION.md)) y después añade este repositorio como marketplace de plugins:

```
/plugin marketplace add danielemartelli954-blip/relay
/plugin install relay@relay
```

Verificado: estos dos pasos instalan el plugin desde GitHub (Claude Code 2.1.334, 17 de diciembre de 2026). Desde una copia local, usa su ruta en lugar del nombre del repositorio.

- `/relay` o "retomemos": la skill ejecuta `relay resume`. "Guarda dónde estamos": registra lo nuevo y termina con `relay save "..."`. "Prepara un traspaso": `relay share --summary "..."`.
- Inicio de sesión: un resumen breve, solo en proyectos donde ejecutaste `relay init` en este equipo.
- Fin de sesión: el estado se actualiza. Ninguno de los dos hooks llama a un modelo por su cuenta.
- Coordinación: los hooks también registran la sesión con el `session_id` de Claude Code, la marcan activa (`UserPromptSubmit`), inactiva (`Stop`) o esperando aprobación (`Notification`, peticiones de permiso), guardan un checkpoint antes de compactar (`PreCompact`) e imprimen el resumen de recuperación justo después, y cierran la sesión en `SessionEnd`. Al empezar se muestran las otras sesiones activas y los solapamientos. Consulta [AGENT_CAPABILITIES.md](../AGENT_CAPABILITIES.md) (en inglés).

El plugin ejecuta `relay hook` al inicio de la sesión, en cada mensaje, en cada Stop, antes de compactar y al final de la sesión, así que `relay` debe estar en tu PATH. Si no está, Claude Code muestra un único error de hook al iniciar la sesión (el texto viene de tu shell); los demás hooks terminan en silencio, así que no se repite en cada turno. Ejecuta `relay doctor` en una terminal para ver por qué.

Si en Windows permites los comandos de Relay sin confirmación en los permisos de Claude Code, permite las dos formas: `Bash(relay *)`
y `PowerShell(relay *)`. Donde falta Git Bash, Claude Code ejecuta los comandos con su herramienta PowerShell, y una regla para
una herramienta no cubre la otra (visto en una sesión real).

Fuera de proyectos de confianza e inicializados, los hooks terminan enseguida, sin cargar Relay (unos 0,17 s por hook en el equipo de pruebas). Dentro de uno, cada hook tarda unos 0,7 s, casi todo en que Python cargue Relay. Claude Code da a todos los hooks `SessionEnd` juntos 1,5 s, así que en un proyecto grande la actualización final puede quedar cortada: la recupera el inicio de la siguiente sesión, o `relay update`.

Ejecutado en sesiones reales headless de Claude Code 2.1.334 en Windows: reanudar, guardar, dos sesiones activas sobre un mismo archivo, `/compact` con checkpoint y resumen de recuperación, `relay` ausente ([BENCHMARK.md](../BENCHMARK.md), [REAL_AGENT_TEST_RESULTS.md](../REAL_AGENT_TEST_RESULTS.md), en inglés). No verificado en una sesión real: el hook de espera de aprobación (`Notification` no se dispara en `claude -p`).

### Opcional: impedir cambios en archivos reservados

Solo con `relay coordination policy strict`. Añade al `.claude/settings.json` de tu proyecto:

```json
{ "hooks": { "PreToolUse": [ { "matcher": "Edit|Write",
  "hooks": [ { "type": "command", "command": "relay hook pre-tool-use" } ] } ] } }
```

Entonces se rechaza un cambio en un archivo que otra sesión activa en la misma copia de trabajo ha reservado (claim), indicando la reserva y cómo liberarla. Con las demás políticas el hook no hace nada.
