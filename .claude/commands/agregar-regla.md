---
description: Agrega una regla de alarma nueva sin modificar el motor
argument-hint: la regla en lenguaje natural, por ejemplo "temperatura bajo 0 °C por más de 20 minutos"
---

Agrega esta regla de alarma: $ARGUMENTS

Antes de empezar, registra este pedido en `docs/prompts.md` (texto literal, fecha, hora y propósito).

1. Lee `config/reglas.yaml` y los tipos disponibles en `monitoreo/motor/tipos/`.
2. Decide si la regla cabe en un tipo existente y explícalo en una línea.
3. Si cabe en un tipo existente:
   - Agrega la entrada en `config/reglas.yaml` con `id` en snake_case, `nombre` y `descripcion` en lenguaje claro, `severidad`, `activa: true` y sus `parametros`.
   - No toques el motor ni los tipos.
4. Si no cabe:
   - Escribe primero `tests/test_<tipo>.py` con al menos un caso que alarma, uno que no alarma y un caso borde.
   - Crea `monitoreo/motor/tipos/<tipo>.py` con `@registrar_tipo("<tipo>")`, su clase `Parametros` (pydantic) y `evaluar(lecturas, parametros, regla, contexto)`.
   - Agrega la entrada en `config/reglas.yaml`.
5. Agrega un test que cargue la regla desde configuración y verifique que el motor la detecta.
6. Corre `pytest` y `python -m monitoreo detectar data/lecturas_24h.csv`; muestra cuántas alarmas nuevas aparecen y una de ejemplo.
7. Si el servidor está corriendo, llama `POST /api/procesar` para que la regla aparezca en el panel.
8. Resume en tres líneas: qué archivos cambiaron, cuántas alarmas detecta y el mensaje de commit propuesto (`feat(reglas): ...`). Espera mi confirmación antes de hacer el commit (autor `cabarca`, sin coautores; rama local `desarrollo`).

Restricciones: sin números dentro del motor, operadores solo de la lista cerrada, nunca `eval`, y respetar las decisiones de semántica de `CLAUDE.md`.
