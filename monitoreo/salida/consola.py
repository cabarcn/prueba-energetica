"""Tabla de alarmas con el formato del enunciado: `equipo_id | tipo_alarma | inicio | duracion_min`.

`tipo_alarma` es el id de la regla; `inicio` usa el mismo formato de hora del CSV.
"""

from __future__ import annotations

from monitoreo.motor.modelos import Alarma

COLUMNAS = ("equipo_id", "tipo_alarma", "inicio", "duracion_min")
FORMATO_HORA = "%Y-%m-%d %H:%M:%S"


def filas(alarmas: list[Alarma]) -> list[tuple[str, str, str, str]]:
    return [(a.equipo_id, a.regla_id, a.inicio.strftime(FORMATO_HORA), str(a.duracion_min)) for a in alarmas]


def tabla(alarmas: list[Alarma]) -> list[str]:
    """Encabezado y una línea por alarma, con columnas alineadas."""
    datos = filas(alarmas)
    anchos = [max(len(c), *(len(f[i]) for f in datos)) if datos else len(c) for i, c in enumerate(COLUMNAS)]
    lineas = [" | ".join(c.ljust(anchos[i]) for i, c in enumerate(COLUMNAS)).rstrip()]
    for f in datos:
        lineas.append(" | ".join(v.ljust(anchos[i]) for i, v in enumerate(f)).rstrip())
    return lineas
