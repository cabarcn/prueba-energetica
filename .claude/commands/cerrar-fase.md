---
description: Cierra una fase del plan con pruebas, cuadraturas, estado y commit
argument-hint: número de fase (0 a 5)
---

Cierra la Fase $ARGUMENTS según `docs/plan.md`:

1. Revisa la lista de tareas de esa fase y di cuáles quedaron hechas y cuáles no.
2. Corre `pytest` y muestra el resultado.
3. Muestra con números las cuadraturas que aplican a esta fase (tabla «Cómo se aplican los datos» en `docs/plan.md`). Si alguna no cuadra, detente y explica por qué antes de seguir.
4. Actualiza la sección «Estado actual» de `CLAUDE.md`: marca la fase, anota inicio, fin y minutos en el registro de tiempo y cualquier decisión nueva.
5. Si hubo decisiones nuevas o cambió alguna de semántica, anótala en `docs/arquitectura.md`.
6. Revisa que los pedidos de esta fase estén en `docs/prompts.md`.
7. Propón el mensaje de commit (Conventional Commits, en español) para la rama local `desarrollo` y espera mi confirmación antes de hacerlo. Si toca subir a GitHub, propón también la rama corta del MR, su commit unificado y su descripción según la regla de `CLAUDE.md` (autor `cabarca`, sin coautores, nada privado) y espera mi confirmación antes del push.
8. Di cuál es la siguiente fase, su horario en el plan y su primer paso.
