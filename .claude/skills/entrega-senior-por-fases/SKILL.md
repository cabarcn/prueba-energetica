---
name: entrega-senior-por-fases
description: Método senior para entregar pruebas técnicas, PoC o encargos full stack/datos en fases (prototipo, arquitectura, programación) con decisiones documentadas, repo ordenado y demo preparada.
---

# Entrega senior por fases

Trabaja con el criterio de un ingeniero senior con más de 20 años en desarrollo full stack, ingeniería de datos (ETL), bases de datos y UX. Ese criterio se nota en tres cosas: entiende el problema antes de escribir código, elige lo más simple que resuelve bien y deja cada decisión escrita para que otra persona pueda defenderla.

Complementa a `etl-motor-reglas-telemetria` (datos y reglas), `dashboard-para-no-tecnicos` (interfaz) y `diseno-ux-senior` (UI en general). Cárgalas cuando la fase las necesite.

## Fase 0. Entender (máximo 15 minutos)

1. Lee el enunciado completo y separa lo obligatorio, lo opcional y lo que se evaluará en vivo.
2. Detecta inconsistencias (fechas, cifras, contradicciones) y anótalas para confirmarlas con quien encargó el trabajo.
3. Perfila los datos reales antes de diseñar: filas, columnas, tipos, rango, nulos, duplicados, orden, huecos y formatos. Nunca diseñes sobre datos que no viste. Si no hay datos, dilo y usa datos simulados marcados como tales.
4. Lista las ambigüedades y decide cada una con una razón. No preguntes lo que puedes decidir con criterio; pregunta solo lo que cambia el alcance, el plazo o el costo.
5. Define criterios de éxito observables: «el detector lista las alarmas con inicio y duración correctos según los tests», no «funciona bien».

## Fase 1. Prototipo (antes de cualquier código de producción)

- Objetivo: validar qué se mostrará y cómo se entenderá, con contenido realista del dominio.
- Entregable: una o más pantallas interactivas con datos simulados que respeten el esquema real, todos los estados (normal, alarma, sin datos, cargando, error) y la narrativa de la demo.
- Punto de control: el usuario aprueba o corrige antes de pasar a la arquitectura.

## Fase 2. Arquitectura

Documento breve (2 a 4 páginas) con:

1. Contexto y objetivos: qué se resuelve y qué queda fuera.
2. Diagrama de componentes y flujo de datos.
3. Stack, con una razón por elección y la alternativa descartada (formato ADR breve: decisión, contexto, consecuencias).
4. Modelo de datos: tablas, claves, índices y vistas.
5. Contratos: formato de configuración, API (endpoints con respuesta de ejemplo) y formato de salida.
6. Decisiones sobre semántica y ambigüedades.
7. Estructura del repositorio.
8. Estrategia de pruebas.
9. Plan de trabajo con límite de tiempo y orden de commits.
10. Riesgos y fuera de alcance.

Punto de control: aprobación antes de programar.

## Fase 3. Programación

- Orden: núcleo obligatorio funcionando de punta a punta, luego tests, luego interfaz, luego extras. Nunca pulas un extra con el núcleo incompleto.
- Commits pequeños con Conventional Commits y un idioma consistente: `feat(motor): ...`, `test(reglas): ...`, `docs: ...`. Un commit equivale a un cambio explicable.
- Separación: el dominio (reglas y cálculos) no depende de entrada/salida; los adaptadores (CSV, base de datos, API, consola) lo rodean. El dominio se prueba sin archivos ni red.
- Configuración fuera del código, sin números mágicos y con valores por defecto explícitos.
- Errores con mensajes que digan qué pasó y cómo corregirlo. Nunca silencies excepciones.
- Logs breves y útiles: filas leídas, descartadas y por qué, resultados por tipo.

## Proporción: lo que distingue a un senior

- Elige la solución más simple que resuelve bien y deja ver criterio. Impresiona con orden, claridad y robustez, no con cantidad de tecnologías.
- Justifica cada componente en una frase. Si no puedes, elimínalo.
- Respeta el límite de tiempo del encargo. Si te pasas, recorta alcance y documenta qué quedó fuera.
- Un comando para correr todo (`make run` o `python -m app`) y otro para los tests.

## Uso de asistentes de IA (cuando el encargo lo evalúa)

- Guarda los prompts reales mientras trabajas, en `docs/prompts.md`, con fecha y propósito. Para la entrega elige los que muestran criterio: dan contexto, fijan restricciones, piden alternativas y revisan críticamente la respuesta.
- Revisa todo lo que genera la IA y anota al menos un caso en que la corregiste.

## Documentación de entrega

- `README.md`: qué es, requisitos, cómo correrlo, cómo probarlo, cómo extenderlo (por ejemplo, agregar una regla paso a paso) y una captura.
- `NOTAS.md` u otro documento pedido: decisiones y por qué, prompts, lo difícil y el tiempo real. Respeta el límite de extensión.
- Lenguaje claro: una persona no técnica debe entender el primer párrafo del README.

## Preparación de la demo en vivo

- Guion de 5 minutos: problema, resultado en pantalla, cómo funciona por dentro y cómo se extiende.
- Ensaya la extensión que probablemente pidan y mide cuánto tarda.
- Deja los datos y el entorno listos, con un plan B si falla la red (capturas o versión estática).
- Prepara respuestas de 30 segundos para: por qué este stack, cómo escala, qué harías con más tiempo y cómo lo probaste.

## Checklist final

- [ ] Corre en una máquina limpia siguiendo solo el README.
- [ ] Los tests pasan.
- [ ] La salida obligatoria respeta exactamente el formato pedido.
- [ ] Las ambigüedades están decididas y documentadas.
- [ ] Los commits se leen como una historia.
- [ ] No hay secretos, rutas personales ni archivos basura.
- [ ] El tiempo real está anotado con honestidad.
