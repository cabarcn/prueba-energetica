# Notas de la entrega

## Decisiones y por qué

- **Stack:** Python + FastAPI + SQLite + HTML/JS sin compilación. Se instala con un `pip install`, corre igual en cualquier sistema y SQLite da SQL real sin servidor: menos piezas y menos riesgo en una prueba corta.
- **Estructura y separación de la lógica:** `etl/` lee y valida el CSV (cada fila mala queda con su motivo); `motor/` recibe lecturas y devuelve alarmas, sin saber de archivos, SQL ni HTTP; `db/`, `salida/` y `api/` son adaptadores alrededor. El panel (`web/`) solo muestra lo que entrega la API.
- **Base de datos:** SQLite con lecturas, rechazos, alarmas y ejecuciones; cada corrida reemplaza todo en una transacción, así correr dos veces da lo mismo.
- **Reglas como datos:** umbrales y duraciones viven en `config/reglas.yaml`, validado al cargar. El motor solo conoce tipos de regla (`condicion_sostenida`, `sin_reporte`): una regla nueva es editar el YAML y un tipo nuevo es un archivo más con su test.

## Dos prompts reales (copia textual)

1. > [adjunto: ENUNCIADO.md] necesito que leas y entiendas esta evaluacion practica

2. > 1) deben ser sobre los 8 degC por mas de 30 minutos, que quiere decir esto, las lectura van cada 5 minutos, y cuando estas suman un total de 30 minutos con una temperatura por sobrer los >8 degC se cumple la condicion de Temperatura alta sostenida. 2) Recuerda que las lecturas van cada 5 minutos. Para que se cumpla la condición de un equipo sin reportes, debería existir una diferencia de 3 lecturas o más que sumen más de 15 minutos y no exista registro de lectura. Eso se le llama equipo sin reporte. 3) Corrige efectivamente los datos que aparezcan con EQ-medio01 a EQ-01, tal cual como vienen en el archivo CSV. Para poder tener una visual más clara, Necesito renombrar los equipos a un nombre más genérico y más entendible para que la persona que lo va a leer lo pueda comprender. Es por eso que a los equipos debes renombrarlos con un nombre generalizado.

El primero abrió el trabajo; con el segundo corregí lo que había propuesto la IA. La bitácora completa está en `docs/prompts.md`.

## Lo más difícil

Decidir cómo se mide el tiempo. La IA propuso restar la primera lectura de la última (EQ_02: 40 min; EQ_04: desde las 09:00, 35 min). Lo cambié: cada lectura vale 5 minutos, hay alarma con 7 lecturas seguidas sobre 8 °C (EQ_02: 14:20, 45 min) y «sin reporte» cuenta el tiempo sin datos desde la primera lectura que faltó (EQ_04: 09:05, 30 min). Cada borde quedó como un test.

## Tiempo real

4 h 13 min (253 min): análisis, diseño y fases 0 a 4 (121), rediseño del panel (108), subida (20) y cierre (4).
