# Prueba tecnica - Full Stack Developer

## Contexto

Trabajamos monitoreando miles de equipos de refrigeracion distribuidos en locales
comerciales. Cada equipo reporta lecturas a la plataforma cada pocos minutos:
temperatura, estado on/off, etc. La plataforma tiene que:

- Mostrar el estado actual de los equipos en un dashboard.
- Detectar condiciones anomalas (alarmas) y listarlas.
- Permitir agregar reglas nuevas sin tocar el motor.

Esta prueba es una version muy reducida de ese problema.

## Que te entregamos

- Un archivo `lecturas_24h.csv` con 24 horas de lecturas de 5 equipos, una lectura
  cada 5 minutos (unas 1.440 filas).

  Columnas: `timestamp, equipo_id, temperatura_c, estado`

## Que te pedimos entregar

### 1. Detector de alarmas (script)

Un script en el lenguaje que prefieras (Python, Node, Go, lo que uses mejor) que
lea el CSV y detecte **estas 2 alarmas**:

- **Temperatura alta sostenida:** temperatura > 8 degC por mas de 30 minutos
  continuos.
- **Equipo sin reporte:** diferencia entre dos lecturas consecutivas del mismo
  equipo mayor a 15 minutos.

El script debe imprimir (por consola o por archivo) una lista con una linea por
alarma:

```
equipo_id | tipo_alarma | inicio | duracion_min
```

**Las reglas deben estar definidas en un archivo de configuracion o estructura
similar**, no hardcodeadas con numeros magicos dentro del codigo del motor. Si
manana agregamos una regla nueva, debe ser facil.

### 2. Dashboard web

Una pagina HTML (puede ser un solo archivo autoconenido, o un mini proyecto con
backend si prefieres). Debe mostrar:

- Una **tabla** con el ultimo estado conocido de cada uno de los 5 equipos
  (equipo_id, ultima temperatura, estado, hora de la ultima lectura).
- Un **grafico** de temperatura de las ultimas 2 horas para el equipo que elijas
  (o un selector, si quieres hacerlo lindo). Cualquier libreria sirve: Chart.js,
  Recharts, plotly, lo que sea.
- Opcional: una lista con las alarmas detectadas en el punto 1.

Que se vea bien no es obligatorio, pero se nota.

### 3. `NOTAS.md`

Un archivo markdown de **maximo 1 pagina** con:

- Que decisiones tomaste y por que (stack, estructura, base de datos si la usas,
  como separaste la logica).
- **Pantallazo o copia textual de 2 prompts reales** que le hiciste a tu
  asistente de IA (Claude Code, Codex, Cursor, Copilot, el que uses). Queremos
  ver como lo usas.
- Que fue lo mas dificil o lo que te hizo repensar algo.
- Tiempo real que te tomo esta prueba.

## Tiempo estimado

Entre **3 y 5 horas**. No pretendemos que te consuma el fin de semana entero. Si
estas por sobre las 5 horas, para y entrega lo que tengas.

## Formato de entrega

Un **zip** o un **link a repositorio** (GitHub, GitLab, lo que uses). Si es
repositorio publico mejor, para poder mirar el commit history.

Enviar antes del **domingo 14 de diciembre a las 22:00 hrs** a:
**recursos@energetika.cl**

## Que viene despues

El lunes 15 te citamos a una sesion por Teams de **30 a 45 minutos** donde:

- Nos muestras tu entrega corriendo.
- Te pedimos **agregar una regla mas en vivo** usando tu asistente de IA.
- 10 minutos de preguntas sobre decisiones tecnicas.

## Reglas simples

- Lenguaje libre.
- Librerias libres.
- Puedes usar todos los asistentes de IA que quieras. **De hecho queremos verlo.**
- Si te traba algo, dejalo documentado en `NOTAS.md` y entrega lo que avanzaste;
  preferimos eso antes que no entregar nada.

Cualquier duda, responde este mail.

Exitos.
