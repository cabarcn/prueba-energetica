"""Motor: recorre reglas activas × equipos y devuelve las alarmas ordenadas.

No sabe de CSV, SQL ni HTTP, y no contiene umbrales: todo sale de la regla.
"""

from __future__ import annotations

from datetime import datetime

from monitoreo.motor.modelos import Alarma, Contexto, Lectura, Regla
from monitoreo.motor.registro import cargar_tipos


def ejecutar(
    lecturas_por_equipo: dict[str, list[Lectura]],
    reglas: list[Regla],
    fin_datos: datetime | None = None,
) -> list[Alarma]:
    """Evalúa cada regla activa sobre las lecturas de cada equipo.

    `fin_datos` es la última hora del archivo; si no se indica, se toma la
    lectura más reciente de todos los equipos.
    """
    series = {equipo: sorted(lecturas, key=lambda l: l.ts) for equipo, lecturas in lecturas_por_equipo.items() if lecturas}
    if not series:
        return []
    contexto = Contexto(fin_datos or max(s[-1].ts for s in series.values()))

    tipos = cargar_tipos()
    alarmas: list[Alarma] = []
    for regla in reglas:
        if not regla.activa:
            continue
        tipo = tipos[regla.tipo]()
        for equipo in sorted(series):
            alarmas.extend(tipo.evaluar(series[equipo], regla.parametros, regla, contexto))
    return sorted(alarmas, key=lambda a: (a.inicio, a.equipo_id, a.regla_id))


def minutos(desde: datetime, hasta: datetime) -> int:
    """Minutos enteros entre dos horas (las lecturas vienen en minutos exactos)."""
    return round((hasta - desde).total_seconds() / 60)
