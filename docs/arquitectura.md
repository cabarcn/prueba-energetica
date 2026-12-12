# Arquitectura del detector de alarmas y panel de refrigeración

Versión viva y editable: https://claude.ai/artifact/G1wuwLEKMdiUuFMZU5e5AE · 12-12-2026

## Objetivo y alcance

La solución lee el archivo de 24 horas, detecta alarmas con reglas escritas en un archivo de configuración y las muestra en un panel que entiende una persona sin formación técnica. Todo corre en local, con Python y sin instalar servidores de base de datos.

| Entregable | Qué resuelve | Cómo se usa |
| --- | --- | --- |
| Detector de alarmas | Imprime una línea por alarma: `equipo_id \| tipo_alarma \| inicio \| duracion_min` | `python -m monitoreo detectar data/lecturas_24h.csv` |
| Panel web | Estado actual por equipo, gráfico de 2 horas con selector, vista del día, alarmas y reglas | `python -m monitoreo servir` y abrir `http://localhost:8000` |
| `NOTAS.md` | Decisiones, 2 prompts reales, lo más difícil y el tiempo real | Raíz del repositorio, una página |

Principios que guían cada decisión:

- **Reglas como datos.** Una regla nueva de un tipo existente se agrega solo en `config/reglas.yaml`; un tipo nuevo es un archivo nuevo con su test, y el motor no se toca.
- **Dominio sin entrada ni salida.** El motor recibe lecturas y devuelve alarmas; no sabe de CSV, base de datos ni HTTP, por eso se prueba sin archivos.
- **Un comando por tarea.** Perfilar, detectar, servir y probar tienen un comando cada uno.
- **Lenguaje claro.** El panel habla de equipos, horas y temperaturas, nunca de columnas.
- **Proporción.** El núcleo obligatorio va primero y los extras solo cuando el núcleo pasa sus tests, dentro de las 5 horas.

Queda fuera de alcance: autenticación, datos en tiempo real, varios archivos de entrada y despliegue en la nube.

## Vista general

Las reglas entran como datos: el motor no cambia al sumar una regla.

```
┌──────────────────┐     ┌────────────────────┐     ┌────────────────────┐     ┌──────────────────┐
│ lecturas_24h.csv │ ──► │ ETL                │ ──► │ SQLite             │ ──► │ API FastAPI      │
│ 24 h · 5 equipos │     │ extrae y valida    │     │ lecturas, alarmas, │     │ /api/equipos     │
│ cada 5 min       │     │ ordena, deduplica  │  ┌► │ rechazos,          │     │ /api/lecturas    │
└──────────────────┘     │ rechazos c/ motivo │  │  │ ejecuciones        │     │ /api/alarmas     │
                         └─────────┬──────────┘  │  └────────────────────┘     │ /api/reglas      │
                                   │ lecturas    │ alarmas                     └────────┬─────────┘
                                   ▼ limpias     │                                      │ JSON
┌──────────────────┐     ┌────────────────────┐  │  ┌────────────────────┐     ┌────────▼─────────┐
│ reglas.yaml      │ ──► │ Motor de reglas    │ ─┘  │ Salidas            │     │ Panel web        │
│ reglas como datos│     │ registro de tipos  │ ──► │ consola (formato   │     │ veredicto, tabla │
│ umbral, duración │     │ condicion_sostenida│     │ pedido), alarmas.  │     │ gráfico 2 h, día │
│ prioridad        │     │ sin_reporte        │     │ csv y .json        │     │ alarmas y reglas │
└──────────────────┘     └────────────────────┘     └────────────────────┘     └──────────────────┘
```

El ETL y el motor se prueban sin la API, y la API solo lee la base: el detector funciona aunque el panel no esté corriendo.

## Stack y decisiones

Python con SQLite y FastAPI cubre el ETL, la base de datos y la API con el menor costo de instalación, y deja la demo a un comando de distancia.

| Decisión | Elegido | Por qué | Alternativa descartada |
| --- | --- | --- | --- |
| Lenguaje del ETL y del motor | Python 3.11+ | Ecosistema natural para series de tiempo, tipado con dataclasses y pydantic, pruebas simples con pytest | Node: viable, pero suma poco para procesar datos |
| Base de datos | SQLite en `data/monitoreo.db` | SQL real (vistas, funciones de ventana, índices) sin servidor; el archivo viaja con el repo | MySQL o PostgreSQL: requieren servidor y solo se justifican con concurrencia o volumen |
| Configuración de reglas | YAML validado con pydantic | Legible por personas, admite comentarios y da errores que nombran la regla y el campo | JSON: sin comentarios; reglas en código: incumple el enunciado |
| API | FastAPI con uvicorn | Contratos tipados, documentación automática en `/docs` y poco código | Flask: más manual; sin backend: se pierde la parte full stack |
| Interfaz | Un `index.html` con JavaScript en módulos, Chart.js con su plugin de anotaciones y SVG propio para la vista del día | Sin paso de compilación; el panel se sirve desde la misma API | React con Vite: mejor para un producto que crece, pero suma compilación y dependencias a una prueba de 3 a 5 horas |
| Ejecución | `python -m monitoreo <comando>` | Funciona igual en Windows, macOS y Linux | Makefile: no viene en Windows por defecto |

Si la empresa usa otro stack, el motor y el modelo de datos se trasladan tal cual: solo cambian los adaptadores.

## Modelo de datos

Cuatro tablas y una vista bastan: las lecturas limpias, las filas rechazadas con su motivo, cada ejecución del proceso y las alarmas que produjo. Cada ejecución reemplaza las lecturas y alarmas anteriores en una sola transacción, así que correr el proceso dos veces da el mismo resultado.

```sql
CREATE TABLE ejecuciones (
  id               INTEGER PRIMARY KEY,
  iniciada         TEXT    NOT NULL,          -- ISO 8601
  archivo          TEXT    NOT NULL,
  filas_leidas     INTEGER NOT NULL,
  filas_validas    INTEGER NOT NULL,
  filas_rechazadas INTEGER NOT NULL,
  duplicados       INTEGER NOT NULL,           -- duplicados exactos descartados
  hash_reglas      TEXT    NOT NULL           -- versión de reglas.yaml usada
);

CREATE TABLE lecturas (
  equipo_id     TEXT NOT NULL,
  ts            TEXT NOT NULL,                -- hora local del dato, ISO 8601
  temperatura_c REAL NOT NULL,
  estado        TEXT NOT NULL CHECK (estado IN ('on', 'off')),
  PRIMARY KEY (equipo_id, ts)
);
CREATE INDEX ix_lecturas_ts ON lecturas (ts);

CREATE TABLE rechazos (
  id           INTEGER PRIMARY KEY,
  ejecucion_id INTEGER NOT NULL REFERENCES ejecuciones (id),
  fila         INTEGER NOT NULL,
  motivo       TEXT    NOT NULL,
  contenido    TEXT    NOT NULL
);

CREATE TABLE alarmas (
  id           INTEGER PRIMARY KEY,
  ejecucion_id INTEGER NOT NULL REFERENCES ejecuciones (id),
  regla_id     TEXT    NOT NULL,
  tipo         TEXT    NOT NULL,
  equipo_id    TEXT    NOT NULL,
  inicio       TEXT    NOT NULL,
  fin          TEXT    NOT NULL,
  duracion_min INTEGER NOT NULL,
  en_curso     INTEGER NOT NULL DEFAULT 0,
  detalle      TEXT                          -- JSON: valores observados
);
CREATE INDEX ix_alarmas_equipo ON alarmas (equipo_id, inicio);

CREATE VIEW v_ultimo_estado AS
SELECT equipo_id, ts, temperatura_c, estado
FROM (
  SELECT l.*, ROW_NUMBER() OVER (PARTITION BY equipo_id ORDER BY ts DESC) AS rn
  FROM lecturas l
)
WHERE rn = 1;
```

El esquema real está en `monitoreo/db/schema.sql` (con `IF NOT EXISTS`). Cada ejecución reemplaza lecturas, rechazos y alarmas; `ejecuciones` conserva el historial de corridas. La clave primaria `(equipo_id, ts)` impide duplicados en la base. La detección vive en el motor y no en SQL, para que las reglas se puedan extender sin escribir consultas nuevas.

## Pipeline ETL y calidad de datos

El proceso tiene seis etapas, cada una es una función con su propio test y ninguna fila inválida se descarta en silencio. El primer paso, apenas llegue el archivo real, es perfilarlo con `python -m monitoreo perfilar`.

1. **Extraer.** Lee el CSV en UTF-8 aceptando BOM y detecta el separador.
2. **Validar.** Revisa fila por fila las cuatro columnas, que la hora se pueda leer, que la temperatura sea un número (acepta coma decimal) y esté en un rango físico plausible, y que el estado sea uno conocido. Lo que falla va a `rechazos` con su motivo.
3. **Transformar.** Normaliza el estado a `on` u `off`, ordena por equipo y hora y resuelve duplicados.
4. **Cargar.** Escribe lecturas y ejecución en SQLite dentro de una sola transacción.
5. **Detectar.** El motor evalúa cada regla activa sobre las lecturas de cada equipo.
6. **Publicar.** Imprime la tabla pedida en consola, escribe `salida/alarmas.csv` y `salida/alarmas.json` y guarda las alarmas en la base.

| Situación en el archivo | Qué hace el ETL |
| --- | --- |
| Fila con columnas faltantes o vacías | Rechazo con motivo «columna vacía» |
| Hora que no se puede leer | Rechazo con motivo «hora inválida» |
| Temperatura con coma decimal | Se convierte a número |
| Temperatura no numérica o fuera de −40 a 60 °C | Rechazo con motivo |
| Estado `ON`, `On`, `1`, `true` o `encendido` | Se normaliza a `on` (y sus equivalentes a `off`) |
| Duplicado exacto (mismo equipo, hora y valores) | Se conserva uno y se cuenta |
| Misma hora y equipo con valores distintos | Se conserva el primero y se registra el conflicto |
| Filas fuera de orden | Se ordenan antes de detectar |

Al terminar, el proceso imprime un resumen de calidad: filas leídas, válidas, rechazadas, duplicadas y alarmas por tipo. Los rangos y formatos exactos se ajustan cuando se perfile el CSV real.

## Motor de reglas

Las dos alarmas pedidas son instancias de dos tipos genéricos, `condicion_sostenida` y `sin_reporte`, que leen sus números desde `config/reglas.yaml`. El motor solo conoce un registro de tipos; no contiene umbrales ni duraciones.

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

Cada tipo cumple un contrato único y se registra con un decorador:

```python
# monitoreo/motor/registro.py
TIPOS: dict[str, type["TipoRegla"]] = {}

def registrar_tipo(nombre: str):
    def decorar(clase):
        TIPOS[nombre] = clase
        return clase
    return decorar

class TipoRegla(Protocol):
    Parametros: type[BaseModel]   # valida los parámetros del YAML
    def evaluar(self, lecturas: list[Lectura], p: BaseModel, regla: Regla, contexto: Contexto) -> list[Alarma]: ...

# Contexto(fin_datos): última hora del archivo, para «en curso» y el silencio final

# monitoreo/motor/motor.py
def ejecutar(lecturas_por_equipo: dict[str, list[Lectura]], reglas: list[Regla]) -> list[Alarma]:
    alarmas = []
    for regla in (r for r in reglas if r.activa):
        tipo = TIPOS[regla.tipo]()
        for lecturas in lecturas_por_equipo.values():
            alarmas += tipo.evaluar(lecturas, regla.parametros, regla, contexto)
    return sorted(alarmas, key=lambda a: (a.inicio, a.equipo_id))
```

Los operadores son una lista cerrada (`>`, `>=`, `<`, `<=`, `==`, `!=`) asociada a funciones de `operator`; nunca se usa `eval`. Si el YAML trae un tipo inexistente o un parámetro mal escrito, el programa se detiene con un mensaje que nombra la regla y el campo.

### Cómo se agrega una regla

| Pedido | Qué se toca | Ejemplo |
| --- | --- | --- |
| Regla de un tipo existente | Solo `reglas.yaml` | Temperatura bajo 0 °C por más de 20 min: `condicion_sostenida` con `operador: "<"`, `valor: 0`, `duracion_min: 20` |
| Equipo apagado mucho tiempo | Solo `reglas.yaml` | `condicion_sostenida` con `campo: estado`, `operador: "=="`, `valor: "off"`, `duracion_min: 60` |
| Condición con filtro | Solo `reglas.yaml` | Temperatura alta solo con el equipo encendido: parámetro opcional `solo_si_estado: on` |
| Tipo nuevo | Un archivo en `monitoreo/motor/tipos/`, su test y la entrada en `reglas.yaml` | Subida brusca: más de 3 °C en 10 minutos (`variacion_brusca`) |

Para la sesión en vivo conviene ensayar los cuatro casos y dejar una plantilla de tipo nuevo con su test vacío, lista para completar.

## Semántica del tiempo

El enunciado deja nueve casos abiertos; cada uno tiene una decisión, su razón y, cuando conviene, un parámetro para cambiarla sin tocar código.

| Caso | Decisión | Por qué |
| --- | --- | --- |
| Duración de la temperatura alta | Cada lectura vale su intervalo de 5 min: inicio = primera lectura sobre 8 °C; duración = (última − primera) + 5. Un hueco corto dentro de la racha se cuenta en el tramo | Decidido por el usuario. 6 lecturas seguidas suman 30 min (sin alarma) y 7 suman 35 (alarma). EQ_02: 9 lecturas → 45 min |
| «Más de» | Comparación estricta en el valor y en la duración, configurable con `operador` y `operador_duracion` | Es lo literal del enunciado |
| Hueco dentro de una racha alta | Si la brecha supera 15 min, la racha se corta en dos | Sin datos no se puede afirmar que la temperatura siguió alta |
| Temperatura alta con el equipo apagado | Cuenta igual; filtro opcional `solo_si_estado` | El producto se calienta aunque el equipo esté apagado |
| Racha abierta al final del archivo | En curso solo si la racha llega a la última hora del archivo; si el equipo dejó de reportar antes, la alarma queda terminada. Fin = inicio + duración (EQ_02: 15:05) | Decidido por el usuario. Sin datos no se afirma que el problema siga |
| Inicio y duración de «equipo sin reporte» | Alarma si la diferencia entre lecturas supera 15 min (3 o más lecturas faltantes). Inicio = primera lectura que faltó; duración = tiempo sin datos (faltantes × 5) | Decidido por el usuario. EQ_04: faltan 09:05 a 09:30 → inicio 09:05, 30 min. Con 3 faltantes se informan 15 min |
| Equipo que deja de reportar antes del fin del archivo | No se reporta por defecto; con `incluir_final: true`, sin reporte en curso desde la primera lectura faltante hasta el final del archivo | La regla habla de dos lecturas consecutivas |
| Referencia de «últimas 2 horas» | La última lectura del archivo, no el reloj | Los datos son históricos |
| Zona horaria | Hora local tal como viene, sin conversión; el panel lo indica | El CSV no trae zona horaria |
| Nombres de equipos | Código `EQ_01` a `EQ_05` tal como viene; nombre `Equipo 1` a `Equipo 5` en `config/equipos.yaml`, usado solo en el panel | Decidido por el usuario: claro para quien no es técnico sin perder la trazabilidad con el CSV |

## API y panel

La API corre el proceso completo al iniciar y expone cinco lecturas y una acción; el panel solo consume JSON y no repite la lógica del motor. `POST /api/procesar` vuelve a correr ETL y detección, así una regla agregada en vivo aparece en el panel sin reiniciar el servidor.

| Método y ruta | Devuelve | Lo usa |
| --- | --- | --- |
| `GET /api/resumen` | Veredicto en una frase, conteo de alarmas, rango horario del archivo | Encabezado y veredicto |
| `GET /api/equipos` | Último estado por equipo (vista `v_ultimo_estado`) y su situación | Tabla de estado actual |
| `GET /api/lecturas?equipo=EQ_03&desde=&hasta=` | Lecturas del equipo; por defecto las últimas 2 horas | Gráfico con selector |
| `GET /api/alarmas?tipo=&equipo=` | Alarmas con inicio, fin, duración y si siguen activas | Lista de alarmas y vista del día |
| `GET /api/reglas` | Reglas activas con nombre, descripción y parámetros | Panel de reglas |
| `POST /api/procesar` | Resumen de la nueva ejecución | Demo en vivo |

Ejemplo de respuesta de `GET /api/equipos` (valores ilustrativos):

```json
[
  {
    "equipo_id": "EQ_03",
    "ultima_lectura": "2025-12-11T23:55:00",
    "temperatura_c": 9.8,
    "estado": "on",
    "situacion": "temperatura_alta",
    "detalle": "Sobre 8 °C desde las 23:15 (40 min)",
    "alarmas_del_dia": 1
  }
]
```

El panel sigue el prototipo: veredicto en una frase, tabla de estado con selección compartida con el gráfico, gráfico de 2 horas con límite y periodos en alarma, vista del día de los 5 equipos, lista de alarmas con filtro y panel de reglas generado desde la configuración. Los textos de la interfaz salen de la API en lenguaje claro; los formatos siguen es-CL (coma decimal, 24 horas).

## Pruebas

Cada decisión de semántica tiene un test unitario con lecturas escritas a mano, y un test de integración fija el resultado sobre el archivo real después de revisarlo a mano. Los tests del motor no tocan disco ni red.

| Caso | Lecturas de entrada | Resultado esperado |
| --- | --- | --- |
| Racha justo en el umbral | 6 lecturas seguidas sobre 8 °C (30 min) | Sin alarma |
| Racha sobre el umbral | 7 lecturas seguidas sobre 8 °C (35 min) | 1 alarma de 35 min |
| Hueco corto dentro de la racha | 4 lecturas altas, 1 faltante, 3 lecturas altas | 1 alarma de 40 min (el hueco se cuenta) |
| Exactamente 8 °C | Lecturas de 8,0 °C durante 1 hora | Sin alarma |
| Racha cortada por un hueco | 5 lecturas altas, hueco de 20 min, 5 lecturas altas | Sin alarma de temperatura y 1 de sin reporte |
| Racha abierta al final | Lecturas altas hasta la última del archivo | 1 alarma en curso |
| Brecha justo en el umbral | Dos lecturas separadas por 15 min (2 faltantes) | Sin alarma |
| Brecha sobre el umbral | Dos lecturas separadas por 20 min (3 faltantes) | 1 alarma de 15 min con inicio en la primera lectura faltante |
| Datos desordenados y duplicados | Las mismas lecturas mezcladas y repetidas | El mismo resultado que en orden |
| Regla nueva solo por configuración | `reglas.yaml` de prueba con temperatura bajo 0 °C | El motor la detecta sin cambios de código |
| Configuración inválida | Tipo inexistente u operador fuera de la lista | Error que nombra la regla y el campo |
| Archivo real | `data/lecturas_24h.csv` | El número de alarmas verificado a mano |

## Riesgos y pendientes

| Riesgo | Efecto | Mitigación |
| --- | --- | --- |
| El CSV trae separador, decimales o estados distintos a los supuestos | El ETL rechaza filas o falla | Perfilar primero; validación tolerante y rechazos visibles en el resumen |
| La fecha de entrega es ambigua: en 2026 el 14 de diciembre cae lunes | Entregar fuera de plazo | Resuelto: confirmada para el domingo 13 a las 22:00 |
| Pasar de las 5 horas | Se lee como mala gestión del alcance | Núcleo primero; extras recortables |
| Falla en la demo por Teams, red o puerto ocupado | Mala primera impresión | Ensayo completo; capturas de respaldo; el detector corre sin la API |
| La regla pedida en vivo es de un tipo nuevo | Presión de tiempo frente al evaluador | Tipos base flexibles y plantilla de tipo nuevo con su test listos |
