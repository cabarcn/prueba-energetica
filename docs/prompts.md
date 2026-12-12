# Bitácora de prompts

Registro textual de los prompts hechos a asistentes de IA durante la prueba. Es la fuente de los 2 prompts que pide `NOTAS.md`. Se copian tal como se escribieron, sin corregir.

Formato de cada entrada: número, fecha y hora, herramienta, propósito, prompt textual y qué resultó.

---

## Diseño previo · Claude (claude.ai) · 12-12-2026

### 1. Entender el enunciado

**Propósito:** que la IA leyera el enunciado y detectara lo obligatorio, lo evaluado y lo ambiguo.

> [adjunto: ENUNCIADO.md] necesito que leas y entiendas esta evaluacion practica

**Resultado:** resumen de entregables, lo que realmente se evalúa (reglas en configuración, uso de IA, criterio ante ambigüedades), siete ambigüedades a decidir y el hallazgo de que el «domingo 14 de diciembre» no existe en 2026 (cae lunes).

### 2. Skills, prototipo y arquitectura con criterio senior

**Propósito:** definir el estándar de calidad, la audiencia no técnica y el orden de trabajo antes de programar.

> necesito construir un y mas de una skill para poder entregar una solucion optima, profesional, ordenada, y por sobre todo clara. debe ser algo que no sea tan sencillo pero que cree un impacto, acompañado de un diseño super intuitivo, dinamico y considerando que las personas que lo veran, pueden ser personas que no entienden de programacion y diseño y pueden ser no tecnicas. antes de desarrollar, necesito un prototipo, la arquitectura y luego nos iremos a la programacion. considera que tambien debe ser un senior con mas de 20 años de 15 años de experiencia en todo lo anterior y en lo que ETL, DEV en BBDD entre otros

**Resultado:** tres skills (`entrega-senior-por-fases`, `etl-motor-reglas-telemetria`, `dashboard-para-no-tecnicos`), prototipo interactivo del panel con datos simulados y documento de arquitectura (stack, SQL, ETL, motor de reglas, nueve decisiones de semántica, API, pruebas, riesgos).

### 3. Plan de trabajo

**Propósito:** ordenar el desarrollo en fases con tiempos, puntos de control y verificación de los datos.

> ahora creame un plan de trabajo de desarrollo y aplicacion de la data

**Resultado:** plan de 6 fases y 4 h 55 min, con calendario, tareas, commits, prompts sugeridos, siete etapas de datos con su cuadratura y contingencias (`docs/plan.md`).

### 4. Skills para el asistente de código

**Propósito:** llevar las skills al repositorio para que Claude Code trabaje con el mismo criterio.

> primero necesito las skill para agregarselas a la IA+

**Resultado:** carpeta `.claude/skills/` con las tres skills.

### 5. Contexto para Claude Code

**Propósito:** no repetir el contexto en cada sesión y continuar sin perder decisiones.

> ahora necesito la mayor informacion de contexto para claude code y no volver a repetir todo y continuar de la mejor manera

**Resultado:** `CLAUDE.md`, `docs/` (enunciado, arquitectura, plan, prototipo, esta bitácora) y los comandos `/agregar-regla` y `/cerrar-fase`.

---

## Desarrollo · Claude Code

(Claude Code agrega aquí cada pedido nuevo, según la instrucción de `CLAUDE.md`.)

### 6. Arranque de la Fase 0 · 12-12-2026 16:46 · Claude Code (app de escritorio)

**Propósito:** que Claude Code cargue el contexto del proyecto, registre el pedido y guíe la preparación del repositorio y del entorno antes de pasar al perfil de datos.

> Lee CLAUDE.md, docs/plan.md y docs/arquitectura.md. Estamos en la Fase 0. Registra este pedido en docs/prompts.md y guíame en la preparación del repositorio y el entorno; cuando esté listo, pasamos a la Fase 1 con data/lecturas_24h.csv.

Mensaje complementario enviado durante el mismo pedido:

> https://github.com/cabarcn/prueba-energetica.git

**Resultado:** repositorio git propio para el proyecto (antes quedaba dentro de un repo que abarcaba toda la carpeta de usuario, con riesgo de subir archivos privados), remoto `origin` apuntando a GitHub, CSV copiado a `data/` y verificado byte a byte (1.434 lecturas, no 1.440: hay huecos para la Fase 1), `.gitattributes` para no alterar el CSV en Windows y entorno `.venv` con Python 3.13.7.

### 7. Confirmaciones y regla de commits · 12-12-2026 16:57 · Claude Code (app de escritorio)

**Propósito:** cerrar los pendientes de la Fase 0 (fecha de entrega, hora de inicio, visibilidad del repo) y fijar cómo se ordena el historial que llega a GitHub.

> 1) la entrega es el domingo 13, 2) la hora de inicio fue a las 16:30, 3) el repositorio fue creado de manera publica. como regla para las commit sera la siguiente, de manera local se hacen todos los commit necesarios y al subirlo a github, sera solo 1 unificado, claro y ordenado a la llegada a github, de esa manera tendremos una rama ordenada, entendible y profesional como un senior con mas de 15 años de experiencia

**Resultado:** fecha y hora de inicio anotadas en `CLAUDE.md`; regla de commits escrita en `CLAUDE.md` y `docs/plan.md`: los commits pequeños viven en la rama local `desarrollo` (nunca se sube) y cada subida llega a `main` en GitHub como un único commit unificado (`git merge --squash`).

### 8. Autoría, MR cortos y nada privado · 12-12-2026 17:04 · Claude Code (app de escritorio)

**Propósito:** fijar quién firma los commits, cómo se integra el trabajo en GitHub y que no se publique información privada.

> el unico creador de los commits sera "cabarca" e iremos realizando mr cortos para tener un mejor control, y no puedes subir nada privado

**Resultado:** autor único `cabarca` con el correo privado de GitHub (noreply) configurado solo en este repositorio y sin líneas de coautoría; flujo de MR cortos (una rama corta por bloque con un solo commit unificado, revisada y fusionada en GitHub); revisión del repositorio en busca de datos privados antes de subir; commit inicial rehecho.

### 9. Inicio de la Fase 1 · 12-12-2026 17:09 · Claude Code (app de escritorio)

**Propósito:** perfilar el CSV real y fijar cuántas alarmas debería haber, consultando cada duda o ambigüedad en vez de suponerla.

> s, empieza fase 1. no debes alucinar si tienes dudas o existe ambigüedades, consúltamelas, yo decido

**Resultado:** comando `python -m monitoreo perfilar` (solo biblioteca estándar) y perfil del CSV real: archivo limpio, 6 lecturas faltantes en EQ_04 y 9 lecturas sobre 8 °C en EQ_02. La IA no decidió sola: presentó tres dudas al usuario antes de escribir el perfil.

### 10. Volver al enunciado antes de decidir · 12-12-2026 17:14 · Claude Code (app de escritorio)

**Propósito:** que las tres dudas del perfil (duración de EQ_02, inicio y duración de EQ_04, nombre de los equipos) se contrasten con el texto del enunciado antes de que el usuario decida.

> antes de responderte, necesito que leas el documento donde aparecen todo lo solicitado y condiciones que se deben cumplir se llama "ENUNCIADO.md" y esta en la carpeta raiz

**Resultado:** enunciado leído y contrastado; idéntico a `docs/enunciado.md`. Se presentaron las tres dudas con lo que dice el texto de cada una.

### 11. Decisiones de semántica y nombres de equipos · 12-12-2026 17:31 · Claude Code (app de escritorio)

**Propósito:** que el usuario fije cómo se cuenta el tiempo en las dos alarmas y cómo se nombran los equipos.

> 1) deben ser sobre los 8 degC por mas de 30 minutos, que quiere decir esto, las lectura
>   van cada 5 minutos, y cuando estas suman un total de 30 minutos con una temperatura por sobrer los >8 degC se cumple la condicion de Temperatura alta sostenida. 2) Recuerda que las lecturas van cada 5 minutos. Para que se cumpla la condición de un equipo sin reportes, debería existir una diferencia de 3 lecturas o más que sumen más de 15 minutos y no exista registro de lectura. Eso se le llama equipo sin reporte. 3) Corrige efectivamente los datos que aparezcan con EQ-medio01 a EQ-01, tal cual como vienen en el archivo CSV. Para poder tener una visual más clara, Necesito renombrar los equipos a un nombre más genérico y más entendible para que la persona que lo va a leer lo pueda comprender. Es por eso que a los equipos debes renombrarlos con un nombre generalizado.

**Resultado:** códigos corregidos a `EQ_01` en todos los documentos. La IA pidió confirmar cuatro bordes y el usuario decidió: 6 lecturas (30 min) no alarman, se necesitan 7; sin reporte con inicio en la primera lectura faltante y duración = tiempo sin datos (EQ_04: 09:05, 30 min; pidió reformular la pregunta y se mostró la línea de tiempo); un hueco corto dentro de una racha se cuenta en el tramo; nombres «Equipo 1» a «Equipo 5» solo en el panel, en `config/equipos.yaml`. Resultado esperado en `docs/perfil_datos.md`: 2 alarmas. **Candidato para `NOTAS.md`:** muestra cómo se corrigió la semántica que había propuesto la IA (40 → 45 min y 09:00 · 35 → 09:05 · 30).

### 12. Inicio de la Fase 2 · 12-12-2026 18:08 · Claude Code (app de escritorio)

**Propósito:** sincronizar el repositorio local con el primer MR fusionado y empezar el detector con tests.

> MR fusionado, sincroniza y empieza la fase 2

**Resultado (Fase 2 completa):** `python -m monitoreo detectar data/lecturas_24h.csv` imprime las 2 alarmas esperadas, 100 tests en verde y cuadraturas 2 a 5. Al sincronizar, la IA detectó que la fusión web de GitHub dejó el Gmail del usuario como committer de `7358f82`; el usuario decidió no reescribirlo y activar el correo privado antes de las próximas fusiones (regla anotada en `CLAUDE.md`). Bloque 2a: `pyproject.toml`, modelos, registro de tipos con los parámetros de `condicion_sostenida` y `sin_reporte`, `config.py`, `config/reglas.yaml`, `config/equipos.yaml` y 17 tests de configuración en verde.

### 13. Inicio de la Fase 3 · 12-12-2026 18:50 · Claude Code (app de escritorio)

**Propósito:** sincronizar con el MR #2 fusionado y empezar la API.

> MR fusionado, sincroniza y empieza la fase 3

**Resultado:** al sincronizar, la IA detectó que la fusión web del MR #2 dejó el Gmail del usuario como **autor** de `037b3a7`. El usuario decidió no reescribir los commits publicados y cambiar el flujo: él revisa el MR y Claude lo integra por avance rápido cuando él lo aprueba en el chat (regla en `CLAUDE.md`). Fase 3: API FastAPI con `GET /api/resumen`, `/api/equipos`, `/api/lecturas`, `/api/alarmas`, `/api/reglas` y `POST /api/procesar`, textos del prototipo con «Equipo N», 14 tests nuevos (114 en total) y cuadratura 6 comprobada en el servidor real.

### 14. Inicio de la Fase 4 · 12-12-2026 · Claude Code (app de escritorio)

**Propósito:** llevar el prototipo aprobado a `web/` conectado a la API.

> Sí, sigue con 4

**Resultado:** la IA propuso cambiar Chart.js por el SVG propio del prototipo (sin depender de internet); el usuario pidió que se lo explicara más claro y, con la explicación, **eligió mantener Chart.js** como dice `CLAUDE.md`. Para cubrir el riesgo, el panel avisa y muestra la tabla de valores si Chart.js no carga. Fase 4: panel en `web/` servido por la API, con todas las secciones del prototipo, botón «Volver a procesar» para la demo en vivo, estados de carga y error, y cuadratura 7 comprobada en el navegador (panel = API = consola).

**Decisiones del usuario durante la Fase 2** (respondidas a preguntas de la IA, no son prompts propios):

- Bloque 2b: se quitan `si`, `sí` y `no` como estados aceptados; la IA los había agregado por su cuenta y lo informó como suposición. El usuario pidió primero que se lo explicara más claro.
- Bloque 2c: la alarma de temperatura termina en inicio + duración (EQ_02: 15:05, no 15:00); «en curso» solo si la alarma llega a la última hora del archivo (el usuario pidió un ejemplo antes de decidir). Esto obligó a pasar la hora final del archivo a cada tipo de regla.

---

## Candidatos para `NOTAS.md`

- **Prompt 2:** muestra cómo se fija el contexto, la audiencia y el orden de trabajo antes de escribir código.
- **Un prompt de la Fase 2** (por ejemplo, el de `condicion_sostenida` con tests primero): muestra cómo se fijan restricciones técnicas y se exige verificar.
- Anotar también un caso en que se corrigió o se rechazó algo que propuso la IA.
