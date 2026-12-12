---
name: dashboard-para-no-tecnicos
description: Diseña dashboards operacionales que entiende alguien sin formación técnica: veredicto en una frase, semáforos con icono y texto, gráficos con límites y periodos de alarma, interacción útil y demo guiada.
---

# Dashboards para personas no técnicas

Quien mira el panel debe responder en 5 segundos: ¿está todo bien? Y si no, ¿qué, dónde y desde cuándo?

Complementa a `diseno-ux-senior` (proceso, estados y accesibilidad) y a la skill de visualización de datos (marcas, color validado y accesibilidad de gráficos). Cárgalas también si están disponibles.

## Jerarquía de la pantalla, de arriba abajo

1. **Veredicto en una frase**: «3 de 5 equipos funcionan con normalidad · 2 necesitan atención». Escrito, no solo números.
2. **Estado por entidad**: tabla o filas con semáforo (icono, palabra y color), valor actual destacado y hace cuánto se leyó.
3. **Detalle de la entidad seleccionada**: gráfico de la ventana reciente con el límite dibujado y los periodos en alarma sombreados.
4. **Historia**: vista del día (franja de calor o línea de tiempo por entidad) y lista de alarmas.
5. **Cómo funciona**: reglas activas explicadas en lenguaje claro y un glosario breve.

## Lenguaje

- Sin nombres de columnas ni jerga: «Hora de la última lectura», no `timestamp`; «Encendido» y «Apagado», no `on` y `off`; «Sin reporte desde las 14:20», no `gap`.
- Cada alarma es una oración: «EQ-03 estuvo sobre 8 °C durante 45 min (21:10 a 21:55)».
- Unidades siempre visibles (°C, min). Formato es-CL: coma decimal (4,8 °C), 24 horas (14:30) y el mes en palabras cuando ayude (12 dic).
- Distingue la hora del dato de la hora de actualización del panel.
- Duraciones humanas: «1 h 15 min», no «75».

## Color y estado

- Semáforo semántico reservado: normal (verde), atención (ámbar), crítico (rojo), sin datos (gris). Siempre con icono y palabra, nunca solo color.
- El resto de la interfaz es neutro para que el estado destaque.
- Una entidad conserva su color de serie en todos los gráficos.

## Gráficos

- Series de tiempo con línea de 2 px. El límite es una línea de referencia discontinua con su nombre y valor («Límite 8 °C»).
- Periodos en alarma sombreados suavemente. Los huecos sin datos cortan la línea y se rotulan «sin datos»; nunca se interpolan.
- El eje Y incluye el límite aunque los datos no lleguen a él.
- Tooltip en lenguaje claro, también accesible con teclado, y una tabla equivalente disponible.
- El título del gráfico dice la conclusión, no solo la variable: «EQ-03 superó el límite 1 vez en las últimas 2 horas».
- Vista del día como franja de calor (24 h × entidades): escala secuencial de un solo tono para el rango normal, color crítico solo sobre el límite, gris rayado sin datos y leyenda de escala visible.

## Interacción con propósito

- Seleccionar una entidad en la tabla actualiza el gráfico y viceversa: un solo estado de selección.
- Filtros en una sola fila, sobre lo que afectan.
- Hover o foco muestran el valor exacto. Un clic en una alarma lleva al gráfico en ese momento.
- Animaciones cortas (200 ms o menos) solo para transiciones de datos, respetando `prefers-reduced-motion`.
- Opcional de alto impacto: un reproductor del día para deslizar la hora y ver el estado de cada entidad en ese momento.

## Estados que siempre se diseñan

Sin datos; entidad que dejó de reportar; cargando (esqueleto con la forma real); error de carga con reintento; alarma en curso frente a cerrada; dataset histórico («Datos del 11-12-2025; el panel no está en vivo»).

## Demo para personas no técnicas

- Empieza por la frase de veredicto y una alarma concreta, muestra cómo se ve en el gráfico y termina con cómo se agrega una regla y aparece sola en el panel.
- Legible a 1440 px y proyectado: texto de 14 px como mínimo y cifras clave de 28 px o más.

## Checklist

- [ ] Alguien sin contexto entiende el estado general en 5 segundos.
- [ ] No hay términos técnicos visibles sin explicación.
- [ ] El estado nunca depende solo del color.
- [ ] El límite y los huecos se ven en el gráfico.
- [ ] Hay una tabla accesible equivalente al gráfico.
- [ ] Contraste AA y foco visible.
- [ ] Funciona a 1440 px y a 375 px.
