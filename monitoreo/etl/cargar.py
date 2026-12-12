"""Cargar: escribe la ejecución, las lecturas limpias, los rechazos y las alarmas en SQLite.

Todo ocurre en una sola transacción y reemplaza lecturas, rechazos y alarmas
anteriores, así que correr el proceso dos veces da el mismo resultado. La tabla
`ejecuciones` es un historial y conserva cada corrida.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from monitoreo.etl.validar import ResultadoLimpieza
from monitoreo.motor.modelos import Alarma


def cargar(
    conexion: sqlite3.Connection,
    resultado: ResultadoLimpieza,
    archivo: Path,
    version_reglas: str,
    alarmas: list[Alarma] | None = None,
) -> int:
    """Carga lecturas, rechazos y alarmas en una transacción y devuelve el id de la ejecución."""
    with conexion:  # una transacción: todo o nada
        cursor = conexion.execute(
            "INSERT INTO ejecuciones (iniciada, archivo, filas_leidas, filas_validas, filas_rechazadas, "
            "duplicados, hash_reglas) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                datetime.now().isoformat(timespec="seconds"),
                archivo.name,
                resultado.filas_leidas,
                len(resultado.lecturas),
                len(resultado.rechazos),
                resultado.duplicados_exactos,
                version_reglas,
            ),
        )
        ejecucion_id = cursor.lastrowid
        conexion.execute("DELETE FROM alarmas")
        conexion.execute("DELETE FROM rechazos")
        conexion.execute("DELETE FROM lecturas")
        conexion.executemany(
            "INSERT INTO lecturas (equipo_id, ts, temperatura_c, estado) VALUES (?, ?, ?, ?)",
            [(l.equipo_id, l.ts.isoformat(), l.temperatura_c, l.estado) for l in resultado.lecturas],
        )
        conexion.executemany(
            "INSERT INTO rechazos (ejecucion_id, fila, motivo, contenido) VALUES (?, ?, ?, ?)",
            [(ejecucion_id, r.fila, r.motivo, r.contenido) for r in resultado.rechazos],
        )
        conexion.executemany(
            "INSERT INTO alarmas (ejecucion_id, regla_id, tipo, equipo_id, inicio, fin, duracion_min, en_curso, detalle) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (ejecucion_id, a.regla_id, a.tipo, a.equipo_id, a.inicio.isoformat(), a.fin.isoformat(),
                 a.duracion_min, int(a.en_curso), json.dumps(a.detalle, ensure_ascii=False))
                for a in alarmas or []
            ],
        )
    return ejecucion_id
