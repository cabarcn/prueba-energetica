"""Extraer: lee el CSV tal como viene, sin interpretar valores.

Acepta UTF-8 con o sin BOM, fin de línea LF o CRLF y separador coma o punto y
coma. Las columnas se buscan por nombre, así que el orden no importa.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

COLUMNAS = ("timestamp", "equipo_id", "temperatura_c", "estado")
SEPARADORES = ",;"


class ErrorDatos(Exception):
    """El archivo no se puede procesar (no existe o le faltan columnas)."""


@dataclass(frozen=True, slots=True)
class FilaCruda:
    """Una fila del archivo con sus textos originales.

    `n` es el número de línea en el archivo (el encabezado es la línea 1).
    `valores` es None si la fila no tiene el mismo número de columnas que el
    encabezado; `contenido` siempre guarda la línea original para el rechazo.
    """

    n: int
    valores: dict[str, str] | None
    contenido: str


def extraer(ruta: Path) -> list[FilaCruda]:
    if not ruta.is_file():
        raise ErrorDatos(f"No se encontró el archivo de lecturas {ruta}.")
    texto = ruta.read_bytes().decode("utf-8-sig")
    lineas = texto.splitlines()
    if not lineas:
        raise ErrorDatos(f"{ruta.name} está vacío.")

    separador = max(SEPARADORES, key=lineas[0].count)
    encabezado = [c.strip().lower() for c in next(csv.reader([lineas[0]], delimiter=separador))]
    faltan = [c for c in COLUMNAS if c not in encabezado]
    if faltan:
        raise ErrorDatos(
            f"{ruta.name}: faltan las columnas {', '.join(faltan)} en el encabezado "
            f"(se leyó: {', '.join(encabezado)}). Se esperan: {', '.join(COLUMNAS)}."
        )

    filas: list[FilaCruda] = []
    for n, linea in enumerate(lineas[1:], start=2):
        if not linea.strip():
            continue  # línea en blanco: no es una lectura
        celdas = next(csv.reader([linea], delimiter=separador))
        valores = dict(zip(encabezado, celdas)) if len(celdas) == len(encabezado) else None
        filas.append(FilaCruda(n, valores, linea))
    return filas
