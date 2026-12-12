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

---

## Candidatos para `NOTAS.md`

- **Prompt 2:** muestra cómo se fija el contexto, la audiencia y el orden de trabajo antes de escribir código.
- **Un prompt de la Fase 2** (por ejemplo, el de `condicion_sostenida` con tests primero): muestra cómo se fijan restricciones técnicas y se exige verificar.
- Anotar también un caso en que se corrigió o se rechazó algo que propuso la IA.
