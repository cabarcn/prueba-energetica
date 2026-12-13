# Notas de la entrega

## Decisiones y por qué

- **Python + SQLite + FastAPI + HTML sin compilación.** Se instala con un `pip install` y corre igual en Windows, macOS y Linux; SQLite da SQL real (vistas, funciones de ventana) sin servidor, y la API sirve el panel. Menos piezas, menos riesgo en una prueba de 5 horas.
- **Reglas como datos.** Umbrales y duraciones viven en `config/reglas.yaml`, validado al cargar (si algo falla, el error nombra la regla y el campo). El motor solo conoce un registro de tipos (`condicion_sostenida`, `sin_reporte`): una regla nueva de un tipo existente es editar el YAML; un tipo nuevo es un archivo más con su test.
- **Cómo se cuenta el tiempo (decidido por mí, no por la IA).** Cada lectura vale 5 minutos. Temperatura alta: más de 30 min sobre 8 °C, o sea 7 lecturas seguidas o más (EQ_02: 14:20, 45 min). Sin reporte: faltan 3 lecturas o más; empieza en la primera lectura que faltó y dura el tiempo sin datos (EQ_04: 09:05, 30 min). Exactamente 8 °C no cuenta y un hueco largo corta la racha.
- **Nada se descarta en silencio.** Cada fila termina como lectura válida, rechazo con su motivo o duplicado contado, y cada etapa cuadra con la anterior (1.434 leídas = 1.434 válidas = 1.434 en la base; las mismas 2 alarmas en consola, CSV, JSON, base, API y panel).
- **Panel para quien no programa.** Diseñado y rediseñado con una maqueta antes de tocar `web/`: menú por páginas, KPI del día, tabla de estado, gráfico de 2 horas con selector en ventana flotante, alarmas como tabla filtrable y frases en lenguaje claro («Equipo 2 estuvo 45 min sobre el límite, de 14:20 a 15:05»).

## Dos prompts reales

1. Al inicio, para fijar estándar, audiencia y orden de trabajo (claude.ai):

   > necesito construir un y mas de una skill para poder entregar una solucion optima, profesional, ordenada, y por sobre todo clara. debe ser algo que no sea tan sencillo pero que cree un impacto, acompañado de un diseño super intuitivo, dinamico y considerando que las personas que lo veran, pueden ser personas que no entienden de programacion y diseño y pueden ser no tecnicas. antes de desarrollar, necesito un prototipo, la arquitectura y luego nos iremos a la programacion. considera que tambien debe ser un senior con mas de 20 años de 15 años de experiencia en todo lo anterior y en lo que ETL, DEV en BBDD entre otros

2. Corrigiendo la semántica que la IA había propuesto (contaba 40 min y 09:00 · 35 min) (Claude Code):

   > 1) deben ser sobre los 8 degC por mas de 30 minutos, que quiere decir esto, las lectura van cada 5 minutos, y cuando estas suman un total de 30 minutos con una temperatura por sobrer los >8 degC se cumple la condicion de Temperatura alta sostenida. 2) Recuerda que las lecturas van cada 5 minutos. Para que se cumpla la condición de un equipo sin reportes, debería existir una diferencia de 3 lecturas o más que sumen más de 15 minutos y no exista registro de lectura. Eso se le llama equipo sin reporte. 3) Corrige efectivamente los datos que aparezcan con EQ-medio01 a EQ-01, tal cual como vienen en el archivo CSV. Para poder tener una visual más clara, Necesito renombrar los equipos a un nombre más genérico y más entendible para que la persona que lo va a leer lo pueda comprender. Es por eso que a los equipos debes renombrarlos con un nombre generalizado.

La bitácora completa, con cada pedido y su resultado, está en `docs/prompts.md`.

## Lo más difícil

Decidir **cómo se mide el tiempo**. El enunciado dice «más de 30 minutos» y «más de 15 minutos entre lecturas», pero no dice si se cuenta la diferencia entre la primera y la última lectura o el tiempo que representa cada lectura. La IA propuso la primera opción; la cambié por la segunda porque así lo entiende quien opera los equipos. Fijé los bordes con ejemplos (6 lecturas no alarman, 7 sí; 2 faltantes no, 3 sí) y cada uno quedó como un test.

## Tiempo real

| Tramo | Minutos |
| --- | --- |
| Diseño previo en claude.ai (análisis, skills, prototipo, arquitectura, plan) y fases 0 a 4 (repositorio, datos, detector, API y panel), desde las 16:30 | 121 |
| Rediseño del panel con maqueta (fuera del plan) | 108 |
| Subida, integración y nombre del repositorio | 20 |
| Fase 5: README, NOTAS, prueba desde cero y ensayo (según el reloj del equipo) | 4 |
| **Total** | **253 (4 h 13 min)** |

El plan era 4 h 55 min. El rediseño del panel no estaba previsto y consumió casi todo el margen.
