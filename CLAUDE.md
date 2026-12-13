# CLAUDE.md · Monitoreo de refrigeración (prueba técnica Full Stack)

Este archivo es el contexto permanente del proyecto. Léelo completo al iniciar cada sesión y actualiza la sección «Estado actual» al cerrar cada fase. Todo lo que está aquí ya fue decidido: no lo vuelvas a preguntar ni a rediscutir salvo que el usuario lo pida o los datos reales lo contradigan.

## Qué es

Prueba técnica para el cargo de Full Stack Developer en Energetika. Es una versión reducida de una plataforma que monitorea equipos de refrigeración en locales comerciales. Enunciado completo: `docs/enunciado.md`.

Se entregan tres cosas:

1. **Detector de alarmas (script).** Lee `data/lecturas_24h.csv` (24 h, 5 equipos, una lectura cada 5 min, columnas `timestamp, equipo_id, temperatura_c, estado`) y detecta dos alarmas:
   - **Temperatura alta sostenida:** temperatura > 8 °C por más de 30 minutos continuos.
   - **Equipo sin reporte:** más de 15 minutos entre dos lecturas consecutivas del mismo equipo.
   - Salida: una línea por alarma con el formato exacto `equipo_id | tipo_alarma | inicio | duracion_min`.
   - Las reglas viven en un archivo de configuración, nunca como números dentro del motor. Agregar una regla debe ser fácil.
2. **Panel web.** Tabla con el último estado de cada equipo (equipo, última temperatura, estado, hora de la última lectura), gráfico de temperatura de las últimas 2 horas con selector de equipo y, como extra, la lista de alarmas.
3. **`NOTAS.md`** (máximo una página): decisiones y por qué, copia textual de 2 prompts reales hechos a la IA, lo más difícil y el tiempo real.

Quienes evalúan pueden no ser técnicos: el panel y los textos deben entenderse sin saber programar.

## Plazos y sesión en vivo

- **Entrega (confirmada):** **domingo 13 de diciembre de 2026 a las 22:00** (el enunciado decía «domingo 14», que en 2026 cae lunes). Meta interna: entregar el domingo antes de las 13:00.
- **Formato:** link al repositorio público https://github.com/cabarcn/prueba-energetika (revisan el historial de commits; renombrado por el usuario el 13-12-2026, el enlace antiguo `prueba-energetica` redirige).
- **Sesión en vivo por Teams (30 a 45 min):** mostrar la entrega funcionando, **agregar una regla nueva en vivo usando el asistente de IA** y 10 minutos de preguntas técnicas.
- **Tiempo máximo:** 5 horas de trabajo. El plan usa 4 h 55 min. Si se pasa, se detiene y se documenta lo pendiente.

## Estado actual

Actualiza esta sección al cerrar cada fase (usa `/cerrar-fase`).

- [x] Enunciado analizado y ambigüedades decididas (sección «Decisiones de semántica»)
- [x] Prototipo del panel: `docs/prototipo/`
- [x] Arquitectura: `docs/arquitectura.md`
- [x] Plan de desarrollo: `docs/plan.md`
- [x] Fase 0 · Preparación del repositorio y entorno (16:30–17:06, 36 min)
- [x] Fase 1 · Perfil de los datos (17:09–17:42, 33 min): `docs/perfil_datos.md`; se esperan 2 alarmas (EQ_02 temperatura alta 14:20 · 45 min; EQ_04 sin reporte 09:05 · 30 min). Decisiones 1, 6 y 10 cambiadas por el usuario
- [x] Fase 2 · Detector completo con tests (18:08–18:44, 36 min): `python -m monitoreo detectar` imprime las 2 alarmas esperadas; 100 tests; cuadraturas 2 a 5 en verde
- [x] Fase 3 · API (18:50–18:56, 6 min según el reloj del equipo): 6 endpoints con textos en lenguaje claro; cuadratura 6 en verde; 114 tests
- [x] Fase 4 · Panel (18:57–19:07, 10 min según el reloj del equipo): `web/` (index.html, app.js, estilos.css) con Chart.js por CDN (decisión del usuario, con aviso y tabla de valores si no carga); revisado a 1440 y 375 px; cuadratura 7 en verde
- [ ] Fase 5 · README, NOTAS, ensayo y entrega (02:22–02:26, 4 min): README con captura, NOTAS, prueba desde copia limpia (instala, detecta, 117 tests, panel) y ensayo «bajo 0 °C» hechos; tiempo total 253 min (el diseño previo va incluido desde las 16:30); faltan el MR final y el correo

Pendientes externos: ninguno (CSV recibido en `data/`, fecha confirmada: domingo 13 a las 22:00).

- [x] Rediseño del panel con el usuario (21:58–23:46, 108 min, fuera del plan): maqueta local `docs/maqueta/` y paso a `web/` (menú con páginas, KPI, ventanas flotantes, tablas con filtros); 117 tests en verde

**Pausa (12-12-2026 23:46, pedida por el usuario).** Punto de retorno:
- GitHub `main` = `94c3c95 feat: panel rediseñado con menú de páginas, KPI y ventanas flotantes` (MR integrado por avance rápido, autor y committer `cabarca`). Local: `main` y `desarrollo` sincronizadas, sin ramas cortas abiertas.
- Resuelto: la ruta local del prompt de la entrada 19 de `docs/prompts.md` se reemplazó por «[carpeta personal]» (decisión del usuario). Queda en el historial local de `desarrollo` (commit `42a109b`), que nunca se sube; el MR se arma con el contenido actual.
- Tiempo usado: 121 + 108 = **229 de 300 min**; quedan unos 71 para la Fase 5.
- **Al volver:** registrar el pedido y la hora de regreso, y seguir con la **Fase 5**: `README.md` (contar que el gráfico de 2 h se abre desde el minigráfico de Equipos y que el formato de consola se muestra con `detectar`), `NOTAS.md` (una página, 2 prompts reales, lo más difícil, tiempo real con el rediseño), clonar en carpeta limpia y seguir solo el README, ensayar «temperatura bajo 0 °C por más de 20 min», MR final y correo a recursos@energetika.cl antes de las 13:00 del domingo 13.

Registro de tiempo (para `NOTAS.md`):

| Sesión | Inicio | Fin | Fases | Minutos |
| --- | --- | --- | --- | --- |
| Diseño previo en claude.ai | 12-12-2026 | 12-12-2026 | análisis, skills, prototipo, arquitectura, plan | incluido en la sesión que parte a las 16:30 (dato del usuario) |
| Desarrollo 1 · Claude Code | 12-12-2026 16:30 | 12-12-2026 19:38 (pausa) | 0 (16:30–17:06) · 1 (17:09–17:42) · 2 (18:08–18:44) · 3 (18:50–18:56) · 4 (18:57–19:07) | 36 + 33 + 36 + 6 + 10 = 121 |
| Desarrollo 2 · Claude Code | 12-12-2026 21:58 (regreso) | 12-12-2026 23:46 (pausa) | rediseño del panel en maqueta y paso a `web/` | 108 |
| Subida y nombre · Claude Code | 12-12-2026 23:50 | 13-12-2026 00:10 | MR del panel, integración y nombre del repositorio (aprox., según la bitácora) | 20 |
| Desarrollo 3 · Claude Code | 13-12-2026 02:22 (regreso) | 13-12-2026 02:26 | Fase 5: README, NOTAS, prueba desde copia limpia y ensayo (según el reloj del equipo) | 4 |

## Stack (decidido)

| Pieza | Elección | Motivo |
| --- | --- | --- |
| ETL y motor | Python 3.11+ | Natural para series de tiempo; tipado con dataclasses y pydantic |
| Base de datos | SQLite en `data/monitoreo.db` | SQL real (vistas, funciones de ventana) sin instalar servidor |
| Configuración de reglas | `config/reglas.yaml` validado con pydantic | Legible por personas, con comentarios y errores claros |
| API | FastAPI + uvicorn | Contratos tipados y documentación automática en `/docs` |
| Interfaz | `web/index.html` + JS en módulos, sin compilación; Chart.js + chartjs-plugin-annotation por CDN; SVG propio para la vista del día | Se sirve desde la misma API; cero build |
| Pruebas | pytest | Fixtures escritas a mano para cada caso borde |
| Ejecución | `python -m monitoreo <comando>` | Igual en Windows, macOS y Linux (sin Makefile) |

Descartado a propósito: Laravel, React, MySQL o PostgreSQL (costo de instalación y riesgo en la demo para una prueba de 5 horas). No cambies el stack sin preguntar.

## Comandos

```bash
pip install -e .                                          # instalar
python -m monitoreo perfilar data/lecturas_24h.csv        # perfil de datos
python -m monitoreo detectar data/lecturas_24h.csv        # entregable 1 (tabla en stdout, resumen en stderr)
python -m monitoreo servir                                # entregable 2 → http://localhost:8000
pytest                                                    # pruebas
```

## Estructura del repositorio

```
monitoreo-refrigeracion/
├── CLAUDE.md  README.md  NOTAS.md  pyproject.toml
├── .claude/skills/        # skills del proyecto
├── .claude/commands/      # /agregar-regla, /cerrar-fase
├── config/reglas.yaml  config/equipos.yaml
├── data/lecturas_24h.csv  (monitoreo.db se genera)
├── monitoreo/
│   ├── __main__.py        # comandos: perfilar | detectar | servir
│   ├── config.py          # carga y valida reglas.yaml
│   ├── etl/               # extraer.py, validar.py, cargar.py
│   ├── db/                # schema.sql, repositorio.py
│   ├── motor/             # modelos.py, registro.py, motor.py
│   │   └── tipos/         # condicion_sostenida.py, sin_reporte.py
│   ├── proceso.py         # CSV → limpieza → detección → SQLite y archivos (lo reusa la API)
│   ├── salida/consola.py  salida/archivos.py
│   └── api/main.py
├── web/                   # index.html, app.js, estilos.css
├── salida/                # alarmas.csv y alarmas.json (generados)
├── docs/                  # enunciado, arquitectura, plan, prompts, prototipo, perfil_datos
└── tests/
```

## Arquitectura en breve

```
lecturas_24h.csv ─► ETL ─────────────────► SQLite ───────────► API FastAPI ─► Panel web
                     │ lecturas limpias      ▲ alarmas
                     ▼                       │
reglas.yaml ──────► Motor de reglas ─────────┘
                     └──► Salidas: consola, salida/alarmas.csv, salida/alarmas.json
```

- **Dominio sin entrada ni salida:** `motor/` recibe lecturas y devuelve alarmas; no sabe de CSV, SQL ni HTTP. Se prueba sin archivos.
- **Reglas como datos:** el motor solo conoce un registro de tipos; umbrales y duraciones vienen de `reglas.yaml`.
- **Idempotencia:** cada ejecución reemplaza lecturas y alarmas en una sola transacción; correr dos veces da lo mismo.
- **Cuadraturas:** cada etapa de datos termina con un número que debe coincidir con la anterior (tabla en `docs/plan.md`). Si no cuadra, no se avanza.
- **La API corre el proceso al iniciar** y `POST /api/procesar` lo repite, para que una regla agregada en vivo aparezca sin reiniciar.

Detalle completo (SQL, endpoints, ejemplo de respuesta, pruebas, riesgos): `docs/arquitectura.md`.

## Motor de reglas

```yaml
# config/reglas.yaml
intervalo_lectura_min: 5     # cada lectura representa 5 minutos (decisiones 1 y 6)

reglas:
  - id: temperatura_alta_sostenida
    nombre: Temperatura alta sostenida
    descripcion: Avisa si un equipo pasa más de 30 minutos seguidos sobre 8 °C.
    tipo: condicion_sostenida
    severidad: alta
    activa: true
    parametros:
      campo: temperatura_c
      operador: ">"
      valor: 8
      duracion_min: 30
      operador_duracion: ">"
      max_hueco_min: 15        # un hueco mayor corta la racha

  - id: equipo_sin_reporte
    nombre: Equipo sin reporte
    descripcion: Avisa si pasan más de 15 minutos entre dos lecturas seguidas.
    tipo: sin_reporte
    severidad: media
    activa: true
    parametros:
      brecha_max_min: 15
```

- Contrato de cada tipo: `evaluar(lecturas: list[Lectura], parametros: BaseModel, regla: Regla, contexto: Contexto) -> list[Alarma]`, con una clase interna `Parametros` (pydantic) que valida el YAML. `Contexto` lleva `fin_datos`, la última hora del archivo (decisiones 5 y 7); `regla.intervalo_lectura_min` lleva el intervalo.
- Registro: decorador `@registrar_tipo("nombre")` en `motor/registro.py`; `motor/motor.py` recorre reglas activas × equipos y ordena por `(inicio, equipo_id)`.
- Operadores: lista cerrada `>`, `>=`, `<`, `<=`, `==`, `!=` mapeada al módulo `operator`. **Nunca `eval`.**
- Configuración inválida (tipo inexistente, parámetro faltante u operador fuera de la lista): el programa se detiene con un error que nombra la regla y el campo.
- `tipo_alarma` en la salida = `id` de la regla (por ejemplo, `temperatura_alta_sostenida`), así una regla nueva se distingue sola.

Cómo se agrega una regla (ensayar los cuatro casos antes de la sesión en vivo; usar `/agregar-regla`):

| Pedido | Qué se toca |
| --- | --- |
| Temperatura bajo 0 °C por más de 20 min | Solo `reglas.yaml`: `condicion_sostenida`, `operador: "<"`, `valor: 0`, `duracion_min: 20` |
| Equipo apagado más de 60 min | Solo `reglas.yaml`: `condicion_sostenida`, `campo: estado`, `operador: "=="`, `valor: "off"` |
| Temperatura alta solo con el equipo encendido | Solo `reglas.yaml`: parámetro opcional `solo_si_estado: on` |
| Subida brusca (más de 3 °C en 10 min) | Tipo nuevo: `motor/tipos/variacion_brusca.py` + su test + entrada en `reglas.yaml` |

## Decisiones de semántica (cerradas)

1. **Duración de temperatura alta (decidida por el usuario, 12-12 17:40):** cada lectura vale su intervalo de 5 min. Inicio = primera lectura > 8 °C; duración = (última lectura seguida > 8 °C − primera) + `intervalo_lectura_min`. Hay alarma si la duración es **más de 30 min**: 6 lecturas suman 30 (sin alarma) y 7 suman 35 (alarma). Un hueco corto dentro de la racha (hasta `max_hueco_min`) **se cuenta** en el tramo. En el CSV: EQ_02, 14:20, 9 lecturas → 45 min.
2. **«Más de»:** comparación estricta en valor y duración (`>`), configurable con `operador` y `operador_duracion`. Exactamente 8,0 °C no cuenta.
3. **Hueco dentro de una racha:** una brecha mayor a `max_hueco_min` (15) corta la racha en dos.
4. **Temperatura alta con el equipo apagado:** cuenta igual; filtro opcional `solo_si_estado`.
5. **Racha abierta al final del archivo (precisada por el usuario, 12-12 18:38):** una alarma está `en_curso` solo si su última lectura es la **última hora del archivo** (`fin_datos`), no la última del equipo. Un equipo que deja de reportar mientras estaba alto tiene su alarma terminada. **Hora de término** de toda alarma de condición sostenida = inicio + duración (EQ_02: 14:20 + 45 = 15:05), es decir, la última lectura que cumple + `intervalo_lectura_min`.
6. **Sin reporte (decidida por el usuario, 12-12 17:40):** hay alarma si la diferencia entre dos lecturas seguidas es **más de 15 min**, es decir, si faltan 3 lecturas o más (2 faltantes = 15 min, sin alarma). Inicio = **primera lectura que faltó** (anterior + `intervalo_lectura_min`); duración = **tiempo sin datos** = lecturas faltantes × 5 = diferencia − `intervalo_lectura_min`. Con 3 faltantes se informan 15 min. En el CSV: EQ_04, 09:05, 6 faltantes → 30 min.
7. **Equipo que deja de reportar antes del fin del archivo:** no se reporta por defecto; con `incluir_final: true` se reporta como sin reporte `en_curso` desde la primera lectura faltante, con duración = `fin_datos` − última lectura (lecturas faltantes × 5), si faltan más de `brecha_max_min`.
8. **«Últimas 2 horas»:** se cuentan desde la última lectura del archivo, no desde el reloj (datos históricos).
9. **Zona horaria:** hora local tal como viene en el CSV, sin conversión; el panel lo indica.
10. **Nombres de equipos (decidida por el usuario):** el código es el del CSV, `EQ_01` a `EQ_05` (con guion bajo), nunca `EQ-01`. Para quien lee el panel, cada equipo tiene un nombre genérico, `Equipo 1` a `Equipo 5`, definido en `config/equipos.yaml` (no en el código). El panel muestra el nombre con el código en pequeño; la consola y los campos `equipo_id` de la API usan el código tal como viene.

Si el perfil del CSV real contradice alguna, se ajusta, se anota en `docs/arquitectura.md` y se menciona en `NOTAS.md` como «lo que me hizo repensar algo».

## Datos y ETL

- Etapas: perfilar → validar y limpiar → cargar → detectar → publicar → exponer → visualizar. Cada una con su cuadratura (`docs/plan.md`).
- Validación por fila: columnas presentes, hora legible, temperatura numérica (acepta coma decimal) entre −40 y 60 °C, estado conocido. Lo que falla va a la tabla `rechazos` con su motivo; nada se descarta en silencio.
- Estado normalizado a `on`/`off` (acepta `ON`, `On`, `1`, `true`, `encendido` y equivalentes).
- Duplicado exacto → se conserva uno; misma clave con valores distintos → se conserva el primero y se registra el conflicto.
- Antes de programar el motor se anota en `docs/perfil_datos.md` cuántas alarmas de cada tipo debería haber. El motor no está terminado hasta que coincide.
- Tablas: `ejecuciones`, `lecturas (PK equipo_id, ts)`, `rechazos`, `alarmas`; vista `v_ultimo_estado`. SQL completo en `docs/arquitectura.md`.

## API

| Ruta | Devuelve |
| --- | --- |
| `GET /api/resumen` | Veredicto en una frase, conteos y rango horario del archivo |
| `GET /api/equipos` | Último estado por equipo y su situación, con textos en lenguaje claro |
| `GET /api/lecturas?equipo=&desde=&hasta=` | Lecturas; por defecto, las últimas 2 horas |
| `GET /api/alarmas?tipo=&equipo=` | Alarmas con inicio, fin, duración y si siguen activas |
| `GET /api/reglas` | Reglas activas con nombre, descripción y parámetros |
| `POST /api/procesar` | Vuelve a correr ETL y detección; si las reglas tienen un error responde 400 con el mensaje y conserva los datos anteriores |

Situación de cada equipo (igual que el prototipo): alarma en curso → «alarma» (o «sin_reporte» si la alarma es de ese tipo); si no, sin datos al final por más de `brecha_max_min` → «sin_reporte»; si no, última lectura apagado → «apagado»; si no, «normal». Los textos usan el nombre «Equipo N». `/api/lecturas` devuelve los huecos sin rellenar y el título del gráfico. La API vive en `monitoreo/api/main.py` (`crear_app`) y `monitoreo/api/textos.py`.

## Panel (`web/`, rediseñado con el usuario en la maqueta `docs/maqueta/`, 12-12-2026)

Prototipo original: `docs/prototipo/panel.dc.html`. El diseño actual se trabajó con el usuario en una maqueta local (`docs/maqueta/`, fuera de git) y se pasó a `web/`. Menú lateral con páginas (dirección con `#/…`), fijo o reducido a íconos (alfiler al pie), y botón «Menú» en el celular:

1. **Dashboard** (`#/dashboard`): 4 KPI principales (equipos que necesitan atención, alarmas del día, tiempo en alarma, lecturas dentro del límite), 4 de apoyo (máxima, promedio, datos recibidos, tiempo encendido) y comparación de temperatura entre equipos.
2. **Equipos** (`#/equipos`): **tabla de estado** (pedida por el enunciado) con filtro por situación; el minigráfico de cada fila abre el **gráfico de 2 horas con selector de equipo** (pedido por el enunciado) en una ventana flotante. «Detalle →» abre `#/equipos/EQ_01`: 6 cifras, gráfico de ese equipo y su vista del día; «Ver en el gráfico» de una alarma la abre en ventana flotante.
3. **Alarmas** (`#/alarmas`): tabla con filtros por estado, regla y equipo; «Ver gráfico» en ventana flotante; vista del día de los 5 equipos.
4. **Reglas** (`#/reglas`): tabla de reglas activas (condición, tipo, severidad, alarmas de hoy, «Ver archivo») y 4 reglas que se pueden agregar, con su YAML en ventana flotante.
5. **Cargar archivos** (`#/cargar`): revisa un CSV o `reglas.yaml` en el navegador sin enviarlo (fila por fila, con las mismas reglas de `etl/validar.py`, y vista previa). Para usarlo se reemplaza el archivo y se pulsa «Volver a procesar» (decisión del usuario: no se suben archivos).

Estilo: fuente IBM Plex Sans; tinta `#14212B`, texto secundario `#5A6773`, fondo `#F3F5F7`, tarjetas blancas con borde `#E3E8EC` y radio 12 px, acento `#1F5F8B`. Estados: normal `#E5F3EB`/`#17663F`, alta `#FBE7E5`/`#A32A23`, sin reporte `#FFF1D6`/`#7A4E00`, apagado `#EDF0F3`/`#46525D`. El estado nunca depende solo del color. Formato es-CL: coma decimal (4,8 °C), 24 horas, duraciones «1 h 15 min». Sin términos técnicos visibles (nada de `timestamp`, `on/off`, `gap`).

## Convenciones de código

- Nombres de dominio en español (`lectura`, `alarma`, `regla`, `equipo`); términos técnicos estándar en inglés cuando corresponda.
- Type hints en todo; `dataclass` para modelos internos y pydantic para validar configuración.
- Funciones puras en `motor/` y `etl/validar.py`; la entrada y salida en adaptadores.
- Sin números mágicos en el motor: todo umbral sale de `reglas.yaml`.
- Mensajes de error que dicen qué pasó y cómo corregirlo (regla, campo o fila). Nunca silenciar excepciones.
- Tests del motor primero, con lecturas escritas a mano; un test por decisión de semántica.

## Cómo trabajar en este repo

- **Antes de cada fase:** lee su sección en `docs/plan.md`, propone los pasos y avanza en bloques pequeños.
- **Skills del proyecto:** `entrega-senior-por-fases` (método y entrega), `etl-motor-reglas-telemetria` (datos, ETL, motor, pruebas) y `dashboard-para-no-tecnicos` (panel). Úsalas según la fase.
- **Registro de prompts (obligatorio para `NOTAS.md`):** cada vez que el usuario pida una tarea nueva, agrega en `docs/prompts.md` su texto literal (sin corregir), fecha, hora y propósito, antes de empezar a trabajar.
- **Commits y MR (reglas del usuario):**
  - **Autor único: `cabarca`**, con el correo privado de GitHub `221593453+cabarcn@users.noreply.github.com` (configurado solo en este repo). **Sin líneas `Co-Authored-By` ni firmas de asistentes** en commits ni en MR.
  - En local se hacen todos los commits necesarios en la rama `desarrollo`, con Conventional Commits en español, uno por bloque (lista en `docs/plan.md`). Esta rama **nunca se sube**.
  - A GitHub se llega con **MR cortos**: un bloque revisable por MR (una fase o parte de una). Cada MR es una rama corta (`feat/...`, `docs/...`, `chore/...`) creada desde `origin/main` con **un solo commit unificado** (`git merge --squash desarrollo`), título Conventional Commits y cuerpo que resume los bloques incluidos.
  - **Integración (decidida por el usuario, 12-12 18:50):** el usuario abre y revisa el MR en GitHub, pero **no lo fusiona desde la web**. Cuando lo aprueba en el chat, Claude sube ese mismo commit a `main` por avance rápido (`git push origin <rama>:main`, nunca force push) y GitHub marca el MR como fusionado solo. Así autor y committer son siempre `cabarca` con noreply. Antes de subir, `git fetch` y verificar que `main` en GitHub no cambió; si cambió, rehacer la rama corta sobre `origin/main`.
  - Antecedente: las fusiones web de los MR #1 y #2 dejaron el Gmail del usuario en `7358f82` (committer) y `037b3a7` (autor); el usuario decidió no reescribirlos.
  - Después de integrar: `git switch main`, `git pull`, `git switch desarrollo`, `git merge main` para alinear sin perder el historial local, y se borran la rama corta local y la remota.
  - Propón el mensaje de cada commit y de cada MR, y haz cada commit y cada push solo cuando el usuario lo confirme.
- **Nada privado en GitHub:** antes de cada push, revisa lo que se sube: sin correos personales, rutas locales (`C:\Users\...`), claves, tokens, `.env`, `.venv`, bases generadas ni configuración local de Claude Code. Si aparece algo, se detiene y se avisa.
- **Al cerrar una fase:** `/cerrar-fase <n>` (tests, cuadraturas, estado, tiempo y commit).
- **Control de tiempo:** si una fase supera en 50 % su tiempo, avisa y propone recortar en este orden: filtros de alarmas, vista del día, lista de alarmas en el panel. Nunca se recorta el detector ni la tabla con el gráfico.
- **Si falta el CSV:** avanza la Fase 2 con lecturas de prueba escritas a mano en los tests, marcadas como tales; no inventes un archivo de datos.

## Qué no hacer

- No agregar frameworks de frontend, paso de compilación, Docker ni bases de datos con servidor.
- No interpolar ni rellenar lecturas faltantes.
- No escribir umbrales ni duraciones dentro del motor.
- No ampliar el alcance: sin autenticación, sin tiempo real, sin despliegue en la nube.
- No modificar `docs/enunciado.md`.

## Sesión en vivo (guion de 5 minutos)

1. El problema en una frase.
2. Panel: veredicto, alarma activa y su gráfico.
3. Consola: la misma lista de alarmas en el formato pedido.
4. Por dentro: diagrama de arquitectura y `reglas.yaml`.
5. Agregar la regla que pidan con `/agregar-regla` y `POST /api/procesar`.

Respuestas preparadas: por qué este stack, cómo escalaría a miles de equipos (ingesta por streaming, base de series de tiempo, evaluación incremental por ventana, motor sin cambios), qué haría con más tiempo y cómo lo probé.

## Documentos

| Archivo | Contenido |
| --- | --- |
| `docs/enunciado.md` | Enunciado original |
| `docs/arquitectura.md` | Arquitectura completa: stack, SQL, ETL, motor, semántica, API, pruebas, riesgos |
| `docs/plan.md` | Plan por fases con tareas, cuadraturas, prompts sugeridos y contingencias |
| `docs/prompts.md` | Bitácora de prompts reales (fuente para `NOTAS.md`) |
| `docs/prototipo/` | Prototipo del panel y cómo leerlo |
| `docs/perfil_datos.md` | Se crea en la Fase 1 |

Versiones vivas de la arquitectura y el plan: https://claude.ai/artifact/G1wuwLEKMdiUuFMZU5e5AE · prototipo interactivo: https://claude.ai/artifact/6P6VKdd49uKaWfziwdgJPA
