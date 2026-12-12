# Perfil de los datos · `data/lecturas_24h.csv`

Generado con `python -m monitoreo perfilar data/lecturas_24h.csv` el 12-12-2026 y revisado a mano. Es la referencia contra la que se valida el motor: **el detector no está terminado hasta que encuentra exactamente las alarmas de la última sección.**

## Resumen

El archivo está limpio en formato. Lo único anómalo es un hueco de 6 lecturas en un equipo y un episodio de temperatura alta en otro.

| Medida | Valor |
| --- | --- |
| Filas de datos (sin encabezado) | 1.434 |
| Encabezado | `timestamp,equipo_id,temperatura_c,estado` (el esperado) |
| Separador · codificación · fin de línea | coma · UTF-8 sin BOM · CRLF |
| Rango horario | 2026-12-11 00:00:00 → 2026-12-11 23:55:00 (hora local, sin zona) |
| Lecturas esperadas | 5 equipos × 288 = 1.440 |
| Lecturas faltantes | 6, todas de EQ_04 (1.440 − 6 = 1.434 ✓) |
| Celdas vacías · horas ilegibles · temperaturas no numéricas | 0 · 0 · 0 |
| Coma decimal | 0 (todas con punto) |
| Duplicados exactos · claves en conflicto | 0 · 0 |
| Filas fuera de orden | 0 (ordenado por hora y, dentro de cada hora, por equipo) |
| Horas fuera de la grilla de 5 min o con segundos | 0 |
| Temperatura mínima · máxima | 2,40 °C · 9,34 °C (todas dentro de −40 a 60 °C) |
| Lecturas exactamente en 8,0 °C | 0 |
| Valores de estado | `on` 1.419 · `off` 15 (solo minúsculas) |
| Códigos de equipo | `EQ_01` a `EQ_05` (con guion bajo) |

## Por equipo

| Equipo | Nombre en el panel | Lecturas | Faltan | Temp. mín · máx | Lecturas `off` | Observación |
| --- | --- | --- | --- | --- | --- | --- |
| EQ_01 | Equipo 1 | 288 | 0 | 2,40 · 3,92 °C | 5 | Normal |
| EQ_02 | Equipo 2 | 288 | 0 | 3,64 · 9,34 °C | 1 | 9 lecturas seguidas sobre 8 °C |
| EQ_03 | Equipo 3 | 288 | 0 | 4,61 · 5,91 °C | 2 | Normal |
| EQ_04 | Equipo 4 | 282 | 6 | 3,09 · 4,40 °C | 3 | Sin datos de 09:05 a 09:30 |
| EQ_05 | Equipo 5 | 288 | 0 | 4,00 · 5,34 °C | 4 | Normal |

Las 15 lecturas `off` están aisladas (ninguna seguida de otra `off`) y ninguna cae dentro del episodio de temperatura alta. Ningún equipo empieza tarde ni deja de reportar antes del final del archivo.

## Revisión a mano

**EQ_02, temperatura alta.** De 14:15 (4,29 °C) salta a 14:20 (9,34 °C) y se mantiene sobre 8 °C en 9 lecturas seguidas: 9,34 · 9,15 · 9,08 · 8,80 · 8,63 · 9,03 · 8,76 · 9,31 · 8,62. A las 15:05 baja a 3,76 °C. No hay huecos dentro del episodio, todas las lecturas son `on` y el mínimo del episodio (8,62 °C) queda lejos del límite, así que no depende de cómo se trate un valor justo en 8 °C.

**EQ_04, sin reporte.** Lecturas a las 08:55 y 09:00; las siguientes seis (09:05, 09:10, 09:15, 09:20, 09:25, 09:30) no están; vuelve a las 09:35 y sigue normal. Diferencia entre lecturas: 35 min.

**Resto.** Fuera de EQ_02 ninguna lectura pasa de 5,91 °C, y fuera de EQ_04 todos los intervalos son de 5 min exactos.

## Contraste con las decisiones de semántica

| Decisión (`CLAUDE.md`) | ¿Aparece en el CSV real? | Efecto |
| --- | --- | --- |
| 1. Duración = lecturas × 5 min; alarma si es más de 30 | Sí, EQ_02 | 9 lecturas → 45 min |
| 2. «Más de» estricto | No hay valores en 8,0 °C ni rachas de 6 lecturas | Solo en tests |
| 3. Hueco de más de 15 min corta la racha | No | Solo en tests |
| 4. Temperatura alta con equipo apagado cuenta | No (el episodio es todo `on`) | Solo en tests |
| 5. Racha abierta al final | No | Solo en tests |
| 6. Sin reporte: inicio en la primera lectura faltante, duración = tiempo sin datos | Sí, EQ_04 | inicio 09:05, 30 min |
| 7. Silencio final no se reporta | No (todos reportan hasta 23:55) | Solo en tests |
| 8. «Últimas 2 horas» desde la última lectura | Sí | 21:55 a 23:55 |
| 9. Hora local sin conversión | Sí (sin zona horaria) | Sin cambios |
| 10. Código `EQ_01`, nombre «Equipo 1» en el panel | Sí | `config/equipos.yaml` |

Las decisiones 1, 6 y 10 cambiaron en esta fase por decisión del usuario, al contrastar el perfil con el enunciado. Antes se usaba la duración observada (40 min para EQ_02) y el inicio en la última lectura antes del hueco (09:00 y 35 min para EQ_04). Va a `NOTAS.md` como «lo que me hizo repensar algo».

## Alarmas esperadas (cuadratura 4)

Con `config/reglas.yaml` tal como lo define `CLAUDE.md`, el detector debe imprimir **exactamente 2 alarmas**:

```
equipo_id | tipo_alarma                | inicio              | duracion_min
EQ_04     | equipo_sin_reporte         | 2026-12-11 09:05:00 | 30
EQ_02     | temperatura_alta_sostenida | 2026-12-11 14:20:00 | 45
```

| Regla | Cantidad | Equipo | Inicio | Duración | En curso |
| --- | --- | --- | --- | --- | --- |
| `temperatura_alta_sostenida` | 1 | EQ_02 | 14:20 | 45 min | No |
| `equipo_sin_reporte` | 1 | EQ_04 | 09:05 | 30 min | No |

Cuadratura 1: 1.440 esperadas − 6 faltantes = 1.434 leídas ✓.
