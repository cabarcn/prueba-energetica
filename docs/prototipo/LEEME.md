# Prototipo del panel

`panel.dc.html` es el prototipo interactivo aprobado, hecho con datos simulados (EQ-01 a EQ-05). Versión navegable: https://claude.ai/artifact/6P6VKdd49uKaWfziwdgJPA

Es una referencia de diseño, no código para copiar tal cual: está escrito en un formato de componente de diseño, no en HTML plano. Para llevarlo a `web/`:

## Cómo leer el archivo

- **Marcado (`<x-dc>` … `</x-dc>`):** es la estructura visual. Equivale a `web/index.html`.
  - `{{nombre}}` es un valor que calcula el script (por ejemplo, `{{vTitle}}` es la frase del veredicto).
  - `<sc-for list="{{rows}}" as="r">` repite su contenido por cada elemento (filas de la tabla, alarmas, celdas de la vista del día).
  - `<sc-if value="{{isData}}">` muestra su contenido solo si la condición es verdadera (estados de carga, error, tooltip).
  - `onClick="{{pick}}"` conecta un evento con una función del script.
- **Estilos:** van en línea en cada elemento; los colores y medidas están en `CLAUDE.md` (sección «Panel») para pasarlos a `web/estilos.css` como variables CSS.
- **Script (`class Component extends DCLogic`):** es JavaScript normal.
  - `datos()` **genera datos simulados** y detecta alarmas con la misma lógica que tendrá el motor. En `web/app.js` esto se reemplaza por llamadas a la API; no se copia.
  - `renderVals()` arma todo lo que se muestra: filas de la tabla, frase del veredicto, coordenadas del gráfico SVG, celdas de la vista del día, oraciones de las alarmas. Sirve como guía de los textos y formatos.
  - Funciones útiles para reutilizar: `hh()` (minutos → «14:05»), `tc()` (4.8 → «4,8 °C»), `du()` (75 → «1 h 15 min»), `trazo()` (línea cortada donde faltan lecturas).

## Qué conservar al pasarlo a `web/`

- Orden de secciones, textos y tono (oraciones en lenguaje claro).
- Selección compartida entre la tabla y el gráfico.
- Línea «Límite 8 °C», periodos en alarma sombreados y cortes «Sin datos» en el gráfico (en producción con Chart.js y chartjs-plugin-annotation).
- Vista del día con sus cinco clases de color y leyenda.
- Botones «Ver en el gráfico», «Ver como texto», «Ver valores en tabla» y «Ver cómo está escrita».
- Estados de carga y error.

## Diferencias esperadas

- En el prototipo, la consola muestra el tipo del motor (`temperatura_alta`); el detector real imprime el `id` de la regla (`temperatura_alta_sostenida`).
- Los equipos, horas y alarmas cambiarán con los datos reales.
