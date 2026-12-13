# Monitoreo de refrigeración

Detector de alarmas configurable y panel web para equipos de refrigeración. Lee un día de lecturas (`data/lecturas_24h.csv`: 5 equipos, una lectura cada 5 minutos), encuentra **temperaturas altas sostenidas** y **equipos que dejan de reportar**, y lo muestra en un panel que se entiende sin saber programar.

![Panel: Dashboard con los indicadores del día](docs/captura-panel.png)

## Requisitos

- Python 3.11 o superior.
- Conexión a internet al abrir el panel: el gráfico (Chart.js) y la fuente se descargan de la red. Sin conexión, el panel lo avisa y muestra los valores en una tabla.

## Instalación

```bash
git clone https://github.com/cabarcn/prueba-energetika.git
cd prueba-energetika
python -m venv .venv
# Windows: .venv\Scripts\activate     ·     macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

## Uso

| Qué | Comando |
| --- | --- |
| Detectar alarmas (entregable 1) | `python -m monitoreo detectar data/lecturas_24h.csv` |
| Abrir el panel (entregable 2) | `python -m monitoreo servir` y abrir http://localhost:8000 |
| Ver el perfil de los datos | `python -m monitoreo perfilar data/lecturas_24h.csv` |
| Correr las pruebas | `pytest` |

Salida del detector con el formato pedido (el resumen va aparte, en la salida de errores):

```
equipo_id | tipo_alarma                | inicio              | duracion_min
EQ_04     | equipo_sin_reporte         | 2026-12-11 09:05:00 | 30
EQ_02     | temperatura_alta_sostenida | 2026-12-11 14:20:00 | 45
```

También escribe `salida/alarmas.csv`, `salida/alarmas.json` y la base `data/monitoreo.db` (SQLite). Ejecutarlo dos veces da el mismo resultado.

## Si algo falla

| Problema | Qué hacer |
| --- | --- |
| `python` no existe | En Windows prueba `py`; en macOS y Linux, `python3`. |
| PowerShell no deja activar el entorno («la ejecución de scripts está deshabilitada») | Ejecuta `Set-ExecutionPolicy -Scope Process RemoteSigned` y vuelve a activar, o no actives y usa `.venv\Scripts\python -m monitoreo …` directamente. |
| El puerto 8000 está ocupado | `python -m monitoreo servir --puerto 8001` y abre http://localhost:8001 |
| Detener el panel | `Ctrl + C` en la terminal donde corre. |
| El gráfico no aparece | Falta conexión a internet (Chart.js se descarga de la red); el panel lo avisa y muestra los valores en una tabla. |

## Qué hay en el panel

| Página | Contenido |
| --- | --- |
| **Dashboard** | Indicadores del día: equipos que necesitan atención, alarmas, tiempo en alarma, lecturas dentro del límite, temperaturas, datos recibidos y tiempo encendido. |
| **Equipos** | **Tabla con el último estado de cada equipo** (temperatura, estado, hora de la última lectura). Al tocar el minigráfico de una fila se abre el **gráfico de las últimas 2 horas con selector de equipo**. «Detalle →» abre las cifras y el gráfico de cada equipo. |
| **Alarmas** | Lista de alarmas con filtros por estado, regla y equipo; cada una se ve en el gráfico. |
| **Reglas** | Reglas activas, cómo están escritas y reglas que se pueden agregar. |
| **Cargar archivos** | Revisa un CSV o un `reglas.yaml` antes de usarlo (filas válidas, errores con su motivo, vista previa). No sube archivos. |

El botón **«Volver a procesar»** vuelve a leer el archivo y las reglas sin reiniciar el servidor.

## Cómo agregar una regla

Las reglas viven en `config/reglas.yaml`; el programa no tiene umbrales escritos en el código. Ejemplo: avisar si un equipo pasa más de 20 minutos bajo 0 °C.

1. Agregar al final de `config/reglas.yaml`:

   ```yaml
     - id: temperatura_bajo_cero
       nombre: Temperatura bajo 0 °C
       descripcion: Avisa si un equipo pasa más de 20 minutos seguidos bajo 0 °C.
       tipo: condicion_sostenida
       severidad: media
       activa: true
       parametros:
         campo: temperatura_c
         operador: "<"
         valor: 0
         duracion_min: 20
         operador_duracion: ">"
         max_hueco_min: 15
   ```

2. Pulsar «Volver a procesar» en el panel (o correr `detectar`). La regla aparece en Reglas y sus alarmas en Alarmas y en la consola.

Si la regla tiene un error (tipo inexistente, parámetro faltante, operador no permitido), el programa dice qué regla y qué campo, y el panel conserva los datos anteriores. Hay dos tipos: `condicion_sostenida` (un valor cumple una condición más de cierto tiempo) y `sin_reporte` (demasiado tiempo entre lecturas). Un tipo nuevo se agrega como un archivo en `monitoreo/motor/tipos/` con su test, sin tocar el motor.

## Cómo se cuentan las alarmas

- **Temperatura alta sostenida:** cada lectura vale 5 minutos; hay alarma si las lecturas seguidas sobre 8 °C suman **más de 30 minutos** (7 o más lecturas). Exactamente 8 °C no cuenta.
- **Equipo sin reporte:** hay alarma si faltan **3 lecturas o más** seguidas (más de 15 minutos sin datos). La alarma empieza en la primera lectura que faltó y dura el tiempo sin datos.

Todas las decisiones, con su porqué, están en `CLAUDE.md` («Decisiones de semántica») y `docs/arquitectura.md`.

## Estructura

```
config/          reglas.yaml y nombres de los equipos
data/            lecturas de entrada (y la base SQLite generada)
monitoreo/       etl/ (lectura y validación) · motor/ (reglas) · api/ · salida/ · db/
web/             panel (HTML, CSS y JavaScript, sin compilación)
tests/           pruebas con casos límite escritos a mano
docs/            enunciado, arquitectura, plan, perfil de datos y bitácora de prompts
```

Más contexto: `NOTAS.md` (decisiones, prompts y tiempo) y `docs/`.
