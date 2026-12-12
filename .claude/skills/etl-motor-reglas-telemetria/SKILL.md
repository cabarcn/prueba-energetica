---
name: etl-motor-reglas-telemetria
description: ETL, modelado de base de datos y motor de reglas configurable para detectar alarmas en series de tiempo de sensores, IoT o telemetría, con semántica de tiempo documentada y tests de casos borde.
---

# ETL y motor de reglas para series de tiempo

Criterio de un ingeniero de datos senior: los datos reales siempre traen sorpresas, la semántica del tiempo se decide por escrito y las reglas son datos, no código.

## 1. Perfila antes de diseñar

Por cada archivo de entrada, reporta:

- Filas, columnas y tipos; rango temporal.
- Entidades distintas y lecturas por entidad, comparadas con las esperadas (duración ÷ intervalo nominal).
- Nulos por columna; duplicados exactos y por clave (entidad + timestamp).
- Filas fuera de orden; valores fuera de rango físico plausible.
- Formatos mixtos: coma decimal, `ON`/`on`/`1`/`true`, zonas horarias.
- Huecos mayores al intervalo nominal.

Usa un script corto (pandas o SQL). Su resultado orienta las decisiones y va resumido en la documentación.

## 2. Pipeline ETL

Extraer → Validar → Transformar → Cargar → Detectar → Publicar. Cada etapa es una función testeable por separado.

- Validación con reglas explícitas. Las filas inválidas no se borran en silencio: van a `rechazos` con su motivo.
- Normalización: timestamps a ISO 8601 (decide y documenta la zona horaria; si no viene, trátala como hora local del dato, sin convertir), estado a un dominio cerrado (`on`/`off`), temperatura a número decimal.
- Duplicados: si son idénticos, queda uno; si chocan (misma clave, distinto valor), conserva el primero y registra el conflicto.
- Orden: ordena siempre por (entidad, timestamp) antes de detectar.
- Idempotencia: correr dos veces produce el mismo resultado (vaciar y cargar, o upsert por clave).

## 3. Modelo de datos

SQLite por defecto en pruebas y PoC (sin instalación y con SQL real); PostgreSQL o MySQL cuando hay concurrencia o volumen.

- `equipos(equipo_id PK, nombre, ubicacion)`: metadatos opcionales.
- `lecturas(equipo_id, ts, temperatura_c, estado, PRIMARY KEY(equipo_id, ts))` más un índice por `ts`.
- `rechazos(fila, motivo, contenido)`.
- `alarmas(id, regla_id, equipo_id, tipo, inicio, fin, duracion_min, en_curso, detalle_json, ejecucion_id)`.
- `ejecuciones(id, iniciada, archivo, filas_leidas, filas_validas, filas_rechazadas, version_reglas)`.

Vistas útiles:

- Último estado: `ROW_NUMBER() OVER (PARTITION BY equipo_id ORDER BY ts DESC) = 1`.
- Huecos: `LAG(ts) OVER (PARTITION BY equipo_id ORDER BY ts)` y diferencia en minutos.

Usa SQL para las consultas de lectura y deja la detección en el motor, para que las reglas se puedan extender.

## 4. Motor de reglas declarativo

Las reglas viven en un archivo (`reglas.yaml` o `.json`) que se valida al cargar. Cada regla tiene `id`, `nombre` (en lenguaje claro), `descripcion` (para la interfaz), `tipo`, `parametros`, `severidad` y `activa`.

El motor mantiene un registro de tipos. Cada tipo cumple un contrato único:

```python
evaluar(lecturas_de_un_equipo, parametros, contexto) -> list[Alarma]
```

Tipos base que cubren la mayoría de los casos:

- `condicion_sostenida`: campo, operador, valor y duración mínima (con su propio operador `>` o `>=`). Cubre temperatura alta, temperatura baja y equipo apagado por mucho tiempo.
- `sin_reporte`: brecha máxima entre lecturas consecutivas.
- Extensiones habituales: `variacion_brusca` (delta dentro de una ventana), `conteo_en_ventana` (N eventos en X minutos), `combinada` (condiciones con AND).

Agregar una regla de un tipo existente equivale a editar el archivo. Agregar un tipo nuevo equivale a crear un archivo con `@registrar_tipo("nombre")` más su test; el motor no se toca.

Valida la configuración: que el tipo exista, que los parámetros requeridos estén y tengan el tipo correcto, y que los operadores pertenezcan a una lista cerrada (`>`, `>=`, `<`, `<=`, `==`, `!=`) mapeada a funciones. Nunca uses `eval`. Si algo falla, el error dice qué regla y qué campo.

## 5. Semántica del tiempo (decide y documenta siempre)

- Duración de una condición sostenida: elige entre `ts_ultima_que_cumple − ts_primera_que_cumple` (observada y conservadora) y muestras × intervalo. Por defecto, la observada, declarando su efecto: con lecturas cada 5 minutos, 7 lecturas seguidas suman 30 minutos.
- Estricto o inclusivo: «más de 30» es `>`; «al menos 30» es `>=`. El operador va en la configuración.
- Un hueco mayor que la tolerancia rompe la continuidad: sin datos no se puede afirmar que la condición siguió.
- Alarma abierta al final del archivo: se reporta con `en_curso = true` y duración hasta la última lectura.
- Brecha: inicio = última lectura antes del hueco; duración = diferencia completa.
- Bordes: decide si reportas el silencio final (una entidad que deja de reportar antes del fin del dataset). Hazlo opcional con un parámetro.
- Referencia de «últimas N horas»: la última lectura del dataset, no el reloj, cuando los datos son históricos.

## 6. Salidas

- Consola con el formato exacto pedido (por ejemplo, `equipo_id | tipo_alarma | inicio | duracion_min`), alineada y ordenada por inicio.
- Además, un archivo JSON o CSV para la interfaz y la tabla en la base de datos.
- Resumen final: lecturas leídas, válidas y rechazadas, y alarmas por tipo.

## 7. Pruebas

pytest con fixtures mínimas construidas a mano, un caso por borde:

- racha exactamente en el umbral (sin alarma) y una por encima (con alarma);
- racha cortada por un hueco;
- racha abierta al final del archivo;
- brecha de exactamente 15 minutos (sin alarma) y de 20 (con alarma);
- datos desordenados y duplicados;
- regla nueva agregada solo por configuración.

Un test de integración corre el pipeline completo sobre el archivo real y fija el número de alarmas esperado, después de verificarlas a mano.

## 8. Estructura sugerida (Python)

```
app/
  etl/      extraer.py, validar.py, cargar.py
  motor/    modelos.py, registro.py, motor.py
  motor/tipos/  condicion_sostenida.py, sin_reporte.py
  api/      main.py
  db/       schema.sql, vistas.sql
config/reglas.yaml
tests/
```

Dependencias mínimas: pandas o el módulo `csv` estándar, pydantic (validación de configuración), PyYAML, FastAPI con uvicorn si hay API, y pytest.
