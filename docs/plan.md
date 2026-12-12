# Plan de desarrollo y aplicación de los datos

Versión viva y editable (pestaña «Plan de desarrollo»): https://claude.ai/artifact/G1wuwLEKMdiUuFMZU5e5AE

El trabajo suma 4 h 55 min en dos sesiones. El sábado 12 queda listo el detector con sus tests; el domingo 13, el panel, la documentación y la entrega antes de las 13:00, con nueve horas de margen sobre el plazo de las 22:00. Las horas son de Chile y suponen que el CSV está disponible al empezar; si llega después, el calendario se corre en bloque.

## Calendario

| Día | Horario | Fase | Duración | Punto de control al terminar |
| --- | --- | --- | --- | --- |
| Sábado 12 | 17:00–17:15 | 0 · Preparación (repo y entorno) | 15 min | Primer commit unificado en GitHub |
| Sábado 12 | 17:15–17:35 | 1 · Datos (perfil del CSV) | 20 min | **CSV perfilado y alarmas esperadas anotadas** |
| Sábado 12 | 17:45–20:10 | 2 · Detector (ETL y motor) | 2 h 25 min | **Detector listo, tests en verde** |
| Domingo 13 | 10:00–10:30 | 3 · API (endpoints JSON) | 30 min | Conteos de la API = consola |
| Domingo 13 | 10:30–11:30 | 4 · Panel (desde el prototipo) | 1 h | **Panel cuadra con la consola** |
| Domingo 13 | 11:30–13:00 | 5 · Cierre (README, NOTAS, envío) | 25 min y margen | **Entrega enviada antes de 13:00** |

Ninguna fase empieza sin que la anterior haya pasado su punto de control.

## Cómo se aplican los datos

Los datos pasan por siete etapas y cada una termina con una cuadratura: un número que debe coincidir con la etapa anterior. Si una cuadratura falla, no se avanza a la siguiente etapa.

| Etapa | Entra | Qué se hace con los datos | Sale | Cuadratura |
| --- | --- | --- | --- | --- |
| 1. Perfilar | `lecturas_24h.csv` | Cuenta filas por equipo, rango horario, nulos, duplicados, formatos de estado y decimales, huecos y rachas sobre 8 °C | `docs/perfil_datos.md` | Filas esperadas = 5 equipos × 288 lecturas = 1.440, menos los huecos encontrados |
| 2. Validar y limpiar | Filas crudas | Revisa cada fila, normaliza estado y decimales, ordena por equipo y hora, resuelve duplicados | Lecturas limpias y rechazos con motivo | Leídas = válidas + rechazadas + duplicadas descartadas |
| 3. Cargar | Lecturas limpias | Las escribe en SQLite en una sola transacción | Tablas `lecturas` y `ejecuciones` | `COUNT(*)` de `lecturas` = válidas; correr dos veces no duplica |
| 4. Detectar | Lecturas por equipo y `reglas.yaml` | Evalúa cada regla activa sobre cada equipo | Lista de alarmas | Coincide con las alarmas que anticipó el perfil, revisadas a mano |
| 5. Publicar | Alarmas | Las imprime con el formato pedido y las guarda en archivos y en la base | Consola, `salida/alarmas.csv`, `salida/alarmas.json`, tabla `alarmas` | Mismo número de alarmas en los cuatro destinos |
| 6. Exponer | SQLite | La API arma respuestas con textos en lenguaje claro | JSON por endpoint | Conteos de `/api/alarmas` = consola; `/api/equipos` = vista `v_ultimo_estado` |
| 7. Visualizar | JSON de la API | El panel muestra veredicto, tabla, gráfico, vista del día, alarmas y reglas | Panel en `localhost:8000` | Lo que muestra el panel = lo que imprime la consola |

La regla de oro: antes de escribir el motor se anota cuántas alarmas debería haber según el perfil. El motor no se da por terminado hasta que coincide.

## Fase 0 · Preparación (sábado 17:00–17:15)

Deja listo el lugar de trabajo para que cada paso quede registrado desde el primer minuto.

- [x] Responder el correo para confirmar fecha y hora de entrega (domingo 13 a las 22:00)
- [x] Crear el repositorio público en GitHub con `.gitignore` de Python y un README mínimo
- [x] Crear el entorno virtual con Python 3.11 o superior (`.venv`, Python 3.13.7)
- [x] Copiar `lecturas_24h.csv` a `data/`
- [x] Crear `docs/prompts.md` y anotar desde aquí cada prompt con hora y propósito
- [x] Anotar la hora de inicio para el tiempo real de `NOTAS.md` (12-12-2026 16:30)
- [x] Rama local `desarrollo` y commit inicial en `main` de GitHub (base para los MR)

**Regla de commits:** autor único `cabarca`, sin coautores. Los commits de cada bloque se hacen en la rama local `desarrollo`, que no se sube. A GitHub se llega con MR cortos: una rama corta por bloque con un solo commit unificado (`git merge --squash desarrollo`), que el usuario revisa y fusiona. Antes de cada push se revisa que no vaya nada privado. Detalle en `CLAUDE.md`.

**Listo cuando:** el primer commit unificado está en GitHub. **Commit:** `chore: estructura inicial del repositorio`

## Fase 1 · Perfil de los datos (sábado 17:15–17:35)

Convierte el archivo en números conocidos y fija cuántas alarmas debería encontrar el motor.

- [x] Escribir y correr el perfilado: filas por equipo, rango horario, nulos, duplicados por equipo y hora, formatos de estado y decimales, brechas mayores a 5 y a 15 minutos, rachas sobre 8 °C con su duración
- [x] Revisar a mano dos o tres casos de cada alarma esperada
- [x] Contrastar el perfil con las nueve decisiones de semántica y ajustar las que el dato contradiga (el usuario cambió la 1 y la 6 y agregó la 10)
- [x] Escribir `docs/perfil_datos.md` con el número esperado de alarmas por tipo

**Listo cuando:** se sabe cuántas alarmas de cada tipo hay, antes de programar el motor. **Commit:** `docs: perfil de datos y decisiones de semántica`

Prompt para el asistente:

> Tengo un CSV de lecturas de refrigeración con columnas timestamp, equipo_id, temperatura_c y estado: 5 equipos, una lectura cada 5 minutos durante 24 horas. Escribe un script de perfilado en Python que reporte por equipo: filas, rango horario, nulos, duplicados por (equipo_id, timestamp), formatos distintos de estado y de decimales, brechas mayores a 5 y a 15 minutos, y rachas sobre 8 °C con su inicio y duración. No asumas que el archivo está limpio ni ordenado.

## Fase 2 · Detector completo (sábado 17:45–20:10)

Entrega el primer punto del enunciado de punta a punta: del CSV a la consola, con tests. Son 2 h 25 min en cuatro bloques, con una pausa de 10 minutos antes de empezar.

**2a. Esqueleto y reglas (30 min)**

- [x] `pyproject.toml`, paquete `monitoreo` y comando `python -m monitoreo`
- [x] Modelos `Lectura`, `Regla` y `Alarma` en `motor/modelos.py`
- [x] `config.py`: carga `reglas.yaml` y lo valida con pydantic
- [x] `config/reglas.yaml` con las dos reglas pedidas
- [x] Test: una configuración inválida da un error que nombra la regla y el campo

**2b. ETL y SQLite (40 min)**

- [x] `etl/extraer.py`, `etl/validar.py` y `etl/cargar.py`
- [x] `db/schema.sql` con tablas, índices y la vista `v_ultimo_estado`
- [x] Resumen de calidad al final del proceso
- [x] Tests de validación: coma decimal, estado en varios formatos, hora inválida, duplicados
- [x] Cuadraturas 2 y 3 en verde

**2c. Motor y tipos de regla (60 min)**

- [x] `motor/registro.py` con `@registrar_tipo` y `motor/motor.py`
- [x] Tests de los casos borde primero, después el código
- [x] `tipos/condicion_sostenida.py` y `tipos/sin_reporte.py`
- [x] Cuadratura 4: las alarmas coinciden con las anotadas en el perfil

**2d. Salida (15 min)**

- [x] Comando `detectar` con la tabla alineada `equipo_id | tipo_alarma | inicio | duracion_min`
- [x] `salida/alarmas.csv` y `salida/alarmas.json`
- [x] Cuadratura 5 en verde

**Listo cuando:** `python -m monitoreo detectar data/lecturas_24h.csv` imprime las alarmas esperadas y `pytest` pasa completo. Antes de cerrar el día, subida a GitHub como un commit unificado.

**Commits locales:** `feat: estructura y validación de reglas.yaml` · `feat(etl): validación, rechazos y carga en SQLite` · `feat(motor): condicion_sostenida y sin_reporte` · `test(motor): casos borde de tiempo` · `feat(salida): formato pedido en consola y archivos`

Prompt para el asistente (bloque 2c):

> Implementa el tipo de regla condicion_sostenida en monitoreo/motor/tipos/, con el contrato evaluar(lecturas, parametros, regla) -> list[Alarma] y registrado con @registrar_tipo. Reglas: cada lectura vale intervalo_lectura_min (5); inicio = primera lectura que cumple la condición; duración = (última lectura seguida que la cumple − primera) + intervalo; un hueco hasta max_hueco_min se cuenta en el tramo y uno mayor corta la racha; una racha abierta al final se marca en_curso. Los operadores salen de una lista cerrada con el módulo operator, nunca eval. Escribe primero los tests (6 lecturas = 30 min no alarma, 7 = 35 sí, una lectura faltante dentro de la racha se cuenta, un hueco de 20 min corta la racha, una racha al final queda en curso) y después el código.

## Fase 3 · API (domingo 10:00–10:30)

Expone los datos en JSON con textos listos para mostrar, sin repetir lógica del motor.

- [x] `api/main.py` con FastAPI: el proceso completo corre al iniciar
- [x] `GET /api/resumen`, `/api/equipos`, `/api/lecturas`, `/api/alarmas` y `/api/reglas`
- [x] `POST /api/procesar` para volver a correr ETL y detección sin reiniciar
- [x] Comando `python -m monitoreo servir`
- [x] Cuadratura 6 en verde, revisada desde `/docs`

**Listo cuando:** cada endpoint responde y sus conteos coinciden con la consola. **Commit:** `feat(api): endpoints de resumen, equipos, lecturas, alarmas y reglas`

## Fase 4 · Panel (domingo 10:30–11:30)

Lleva el prototipo aprobado a `web/` y lo conecta a la API.

- [x] `web/index.html`, `app.js` y `estilos.css`, servidos por la API
- [x] Veredicto, tabla de estado y gráfico de 2 horas con selección compartida
- [x] Gráfico con Chart.js: línea de 8 °C, periodos en alarma sombreados y cortes donde faltan datos
- [x] Lista de alarmas y panel de reglas desde la API
- [x] Vista del día y filtros de alarmas (recortables si falta tiempo)
- [x] Estados de carga y de error; revisión a 1440 y a 375 píxeles
- [x] Cuadratura 7 en verde

**Listo cuando:** lo que muestra el panel coincide con lo que imprime la consola. **Commit:** `feat(web): panel con tabla, gráfico, vista del día y alarmas`

Prompt para el asistente:

> Convierte el prototipo del panel (docs/prototipo/panel.dc.html; ver docs/prototipo/LEEME.md) en web/index.html, app.js y estilos.css, sin frameworks ni paso de compilación. Consume GET /api/resumen, /api/equipos, /api/lecturas, /api/alarmas y /api/reglas. Mantén textos, colores y estados del prototipo. Usa Chart.js con chartjs-plugin-annotation para la línea de 8 °C y los periodos en alarma, y corta la línea donde no hay datos. Al elegir un equipo en la tabla se actualiza el gráfico, y viceversa.

## Fase 5 · Cierre y entrega (domingo 11:30–13:00)

Deja la entrega lista para que otra persona la ejecute sin ayuda y la envía con margen.

- [ ] `README.md`: qué es, requisitos, comandos, cómo agregar una regla paso a paso y una captura del panel
- [ ] `NOTAS.md` en una página: decisiones y por qué, dos prompts reales de `docs/prompts.md`, lo más difícil y el tiempo real
- [ ] Clonar el repositorio en una carpeta limpia y seguir solo el README
- [ ] Ensayo: agregar «temperatura bajo 0 °C por más de 20 minutos» en `reglas.yaml` y medir cuánto tarda
- [ ] Subida final (un commit unificado) y correo a recursos@energetika.cl con el enlace al repositorio

**Listo cuando:** el correo salió antes de las 13:00. **Commit:** `docs: README y NOTAS`

## Sesión en vivo

La sesión dura de 30 a 45 minutos y pide tres cosas: mostrar la entrega funcionando, agregar una regla con el asistente de IA y responder preguntas técnicas. El guion cubre la primera en 5 minutos para dejar tiempo a las otras dos.

1. **El problema en una frase:** miles de equipos, lecturas cada pocos minutos y alarmas que se agregan sin tocar el motor.
2. **El panel:** el veredicto, la alarma activa y cómo se ve en el gráfico.
3. **La consola:** la misma lista de alarmas en el formato pedido.
4. **Por dentro:** el diagrama de arquitectura y `reglas.yaml`.
5. **La extensión:** agregar la regla que pidan y procesar de nuevo.

Preparación, 30 minutos antes:

- [ ] Servidor corriendo, panel abierto y consola lista en la carpeta del repositorio
- [ ] Asistente de IA abierto sobre el repositorio, con el contexto del proyecto cargado
- [ ] Los cuatro casos de «Cómo se agrega una regla» ensayados al menos una vez
- [ ] Plantilla de tipo nuevo con su test vacío, lista para completar
- [ ] Capturas del panel y de la consola por si falla la conexión
- [ ] Respuestas de 30 segundos: por qué este stack, cómo escalaría a miles de equipos, qué haría con más tiempo y cómo lo probé

## Si algo se sale del plan

Lo obligatorio se protege primero: el detector y la tabla con el gráfico. Lo opcional se recorta en este orden: filtros de alarmas, vista del día y, al final, la lista de alarmas en el panel.

| Si pasa esto | Se hace esto |
| --- | --- |
| El CSV no llega hoy | Se avanza la Fase 2 con lecturas de prueba escritas a mano y se perfila apenas llegue |
| El perfil muestra formatos inesperados | Se ajusta `validar.py` y se anota el hallazgo en `NOTAS.md` como «lo que me hizo repensar algo» |
| Las alarmas del motor no cuadran con el perfil | Se revisa primero la decisión de semántica y después el código |
| A las 4 h 30 min de trabajo el panel no está completo | Se recorta lo opcional y se entrega tabla, gráfico y consola |
| Se pasan las 5 horas | Se detiene, se entrega lo que hay y se documenta en `NOTAS.md` lo pendiente |
| El plazo confirmado es el lunes 14 | Se mantiene el calendario y el margen se usa para ensayar la sesión en vivo |
