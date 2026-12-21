# Panel (dashboard)

> Traducción de [DASHBOARD.md](../DASHBOARD.md). Si hay diferencias, vale el texto en inglés. La interfaz del panel está en inglés: los nombres de páginas y botones se mantienen como aparecen en pantalla.

Una vista web local sobre el mismo estado `.relay/` que usa la línea de comandos. Sin cuenta, sin nube, sin dependencias adicionales, sin cargar nada de internet.

```
relay dashboard                     # abre el navegador
relay dashboard --no-browser        # solo imprime la dirección
relay dashboard --readonly          # muestra, no cambia nada
relay dashboard --port 0            # cualquier puerto libre (por defecto 8787)
relay dashboard --project <carpeta>  # muestra también un proyecto inicializado
```

Se detiene con Ctrl+C. Lista los proyectos inicializados en este equipo (`relay init`).

La barra lateral muestra primero las páginas del día a día (Where things stand, Tasks, Hand over, Memory), después All projects (Projects, Needs attention), More (Activity, Decisions, Lessons and saves, What the agent reads, Live sessions, Replay, Knowledge graph, Mesh, Insights; plegado hasta que lo abres) y Help (Guide, System). La primera página se abre con el siguiente paso, el último guardado y un breve "How Relay works" que puedes ocultar.

## Páginas
| Página | Qué hace |
|---|---|
| Needs attention | Hechos cuya fuente cambió o desapareció, decisiones cuyo código cambió, tareas bloqueadas, tareas cerradas sin comprobación, proyectos en los que los hooks no confían; cada uno con su motivo. También hechos sin verificar (deducidos), conflictos (una tarea que espera a otra abandonada, una decisión sustituida por un id que falta, dos decisiones vigentes con el mismo título), actualizaciones del autopilot fallidas, traspasos recibidos aún no importados y documentación desalineada tras "Scan docs for drift". Confirm, Review, Resolve, Open project, Dismiss (oculto solo mientras siga el mismo motivo, nunca se borra; "Show dismissed" lo recupera) |
| Knowledge graph | Hechos, decisiones vigentes, tareas abiertas e intentos enlazados con los archivos a los que apuntan; haz clic o pulsa Intro en un nodo para ver sus enlaces (también listados como texto) |
| Replay | Recorre los eventos registrados por Relay del más antiguo al más reciente, o reprodúcelos, con recuentos acumulados. Reproduce el registro, no el código |
| Where things stand | Primero lo que necesita tu atención (hechos desfasados, código de decisiones cambiado, tareas bloqueadas o sin probar, traspasos recibidos), después tareas abiertas, hechos por revisar y actualizaciones de archivos; el gráfico de eventos (24 h, 7 d, 30 d), los proyectos y la actividad reciente. El número de proyectos y el autopilot solo aparecen cuando dicen algo |
| Projects | Filtrar, ordenar, fijar, cuadrícula o lista. Cada proyecto tiene pestañas: resumen (verify y drift, update), arquitectura (carpetas, símbolos, impacto), actividad, memoria, tareas, decisiones, traspasos, configuración (solo lectura) |
| Memory | Hechos, decisiones y tareas con su procedencia; confirmar, editar (la fuente se mantiene, la redacción antigua pasa a Activity) o retirar hechos; añadir hechos, decisiones, tareas; cerrar, bloquear, abandonar tareas |
| Tasks | Las tareas de todos los proyectos: abiertas, bloqueadas, hechas sin comprobación, cerradas; cerrar, bloquear, abandonar, añadir |
| Decisions | Las decisiones de todos los proyectos, vigentes o sustituidas, con motivos, opciones descartadas y código; añadir |
| Lessons | Intentos (qué se probó, resultado, lección), checkpoints y un formulario Preflight: decisiones, fallos anteriores, tareas abiertas, pruebas desfasadas, quién importa el archivo y qué pruebas (igual que `relay preflight`) |
| Insights | Recuentos por proyecto sacados de la memoria: hechos comprobados y con fuente, tareas hechas con comprobación, antigüedad mediana de las tareas abiertas, decisiones sustituidas, intentos por resultado, checkpoints, traspasos. Sin puntuaciones ni estimaciones |
| Mesh | Para una carpeta con `relay mesh init`: qué proyecto usa qué símbolos de otro, como grafo y tabla, desde la base guardada |
| System | Comprobaciones de `relay doctor`, integraciones (Claude Code, skill de Codex, bloque de AGENTS.md, hooks de Git), estado del autopilot, ajustes y registro, almacenamiento y copias de seguridad. Solo lectura |
| Activity | Filtrar por texto, proyecto, categoría y fechas. Es el historial de eventos de Relay, no el de Git |
| Guide | Cada parte de la skill de Relay en orden: instalación, conexión del agente, init, reanudar, guardar, traspaso, recoger el trabajo, preflight, preguntas sobre el código, varias sesiones, recuperación, pruebas y reglas. Cada paso dice qué decirle al agente, los comandos que ejecuta (con botones Copy), qué verás y dónde mirar en el panel. El progreso del proyecto actual sale de sus datos guardados; la página no ejecuta ningún comando y funciona sin proyectos |
| Sessions | Las sesiones del proyecto actual desde `.relay/coord.db`: proveedor, tarea, rama, worktree, alcance declarado, reservas, estado con su fuente (stale o unknown cuando no dan señales), conflictos con pruebas y sugerencia, y el registro de coordinación. Liberar una reserva (registrado como anulación), marcar un conflicto como resuelto, marcar una sesión como terminada (registrado como hecho por una persona) |
| Hand over | Crear, examinar, descargar; comprobar un `handoff.link` pegado o elegido contra el proyecto; guardarlo en `.relay/received/`; importar sus tareas abiertas y decisiones tras una vista previa (los hechos nunca se importan: se comprobaron contra la copia de quien los envió); historial |
| What the agent reads | El texto exacto de `relay brief`, qué se dejó fuera y por qué, fijar/excluir (cambian `relay brief`), presupuesto de tokens (estimación; solo afecta a esta vista previa y a `relay context --budget`, no a `relay brief` ni a los hooks), diferencias con el último resumen entregado |

Ctrl+K busca en hechos, decisiones, tareas, eventos y símbolos. Tema: del sistema, claro u oscuro.

Un enlace puede elegir el proyecto: `#/lessons?project=<id>`; `?theme=dark` fuerza un tema.

![Where things stand](../../assets/screenshots/dashboard-overview-dark.png)
![Work between tools](../../assets/screenshots/dashboard-work-dark.png)
![Companion](../../assets/screenshots/dashboard-companion-light.png)
![Needs attention](../../assets/screenshots/dashboard-inbox-dark.png)
![Lessons y preflight](../../assets/screenshots/dashboard-lessons-light.png)
![Insights](../../assets/screenshots/dashboard-insights-dark.png)
![Mesh](../../assets/screenshots/dashboard-mesh-dark.png)
![Knowledge graph](../../assets/screenshots/dashboard-knowledge-dark.png)
![Replay](../../assets/screenshots/dashboard-replay-light.png)
![Hand over](../../assets/screenshots/dashboard-handoffs-dark.png)
![System](../../assets/screenshots/dashboard-system-light.png)
![Memory](../../assets/screenshots/dashboard-memory-dark.png)
![What the agent reads](../../assets/screenshots/dashboard-context-light.png)

Las capturas proceden de proyectos locales reales creados para ello (la tienda de demostración, una copia del código fuente de Relay y un mesh de dos proyectos), rellenados con comandos `relay` reales.

## Seguridad
- Solo escucha en `127.0.0.1`. No hay ninguna opción para exponerlo.
- Cada arranque crea un token aleatorio; la dirección impresa lo cambia por una cookie `HttpOnly`, `SameSite=Strict`. Cualquiera que obtenga la dirección mientras está en marcha puede usar el panel.
- Las peticiones con otro `Host` se rechazan (DNS rebinding). Las escrituras necesitan además un `Origin` coincidente y una cabecera personalizada. Sin cabeceras CORS.
- El navegador nunca envía rutas de archivo para elegir un proyecto, solo un id de la lista de confianza. Los archivos estáticos salen de una lista fija.
- El texto de los proyectos se muestra como texto, nunca como HTML; la Content Security Policy solo permite los archivos del propio panel.
- Solo existe un conjunto fijo de acciones. Sin shell, sin ejecutar código del proyecto. Los traspasos recibidos se comparan, nunca se importan sin más.
- El enmascarado de secretos es una lista corta de patrones, no un detector: no des por hecho que las páginas son seguras para compartir.

## Aún no construido
Iniciar o detener el autopilot y los hooks de Git desde el navegador (a propósito: el panel no inicia procesos en segundo plano ni escribe hooks; usa `relay autopilot run` y `relay autopilot install-hooks`), intervalos de gráfico personalizados más allá de 24 h/7 d/30 d, editar tareas o decisiones en el sitio (en su lugar: cerrar, bloquear, abandonar y sustituir), benchmarks.

## Pruebas
`tests/test_dashboard.py` y `tests/test_relay3.py` cubren el servidor y la API: loopback, token y cookie, comprobaciones de Host, Origin y cabecera, CSP, solo lectura, ids en lugar de rutas, recorrido de rutas en preflight, enmascarado de secretos, Dismiss que conserva los datos, y que la CLI ve cada cambio hecho aquí. Comprobaciones estáticas: sin `innerHTML` ni `eval` en el frontend, cada control de formulario tiene etiqueta, movimiento reducido y foco visible en el CSS. `tests/test_browser.py` abre las 15 páginas en Chrome, Chromium o Edge headless con datos reales de la API (se omite si no hay ninguno instalado). No ha habido una auditoría completa de accesibilidad con tecnologías de asistencia.
