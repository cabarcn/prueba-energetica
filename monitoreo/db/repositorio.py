"""Conexión a SQLite y consultas de lectura que usan la API y las pruebas."""

from __future__ import annotations

import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
RUTA_DB = RAIZ / "data" / "monitoreo.db"
ESQUEMA = Path(__file__).with_name("schema.sql")


def conectar(ruta: Path | str = RUTA_DB) -> sqlite3.Connection:
    """Abre la base (la crea si no existe) y aplica el esquema."""
    if str(ruta) != ":memory:":
        Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    conexion = sqlite3.connect(ruta)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    conexion.executescript(ESQUEMA.read_text(encoding="utf-8"))
    return conexion


def contar(conexion: sqlite3.Connection, tabla: str) -> int:
    if tabla not in {"ejecuciones", "lecturas", "rechazos", "alarmas"}:
        raise ValueError(f"Tabla desconocida: {tabla}")
    return conexion.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]


def ultimo_estado(conexion: sqlite3.Connection) -> list[sqlite3.Row]:
    return conexion.execute("SELECT * FROM v_ultimo_estado ORDER BY equipo_id").fetchall()


def ultima_ejecucion(conexion: sqlite3.Connection) -> sqlite3.Row | None:
    return conexion.execute("SELECT * FROM ejecuciones ORDER BY id DESC LIMIT 1").fetchone()


def rango_lecturas(conexion: sqlite3.Connection) -> tuple[str | None, str | None]:
    fila = conexion.execute("SELECT MIN(ts), MAX(ts) FROM lecturas").fetchone()
    return fila[0], fila[1]


def lecturas_de(conexion: sqlite3.Connection, equipo_id: str, desde: str, hasta: str) -> list[sqlite3.Row]:
    return conexion.execute(
        "SELECT ts, temperatura_c, estado FROM lecturas WHERE equipo_id = ? AND ts BETWEEN ? AND ? ORDER BY ts",
        (equipo_id, desde, hasta),
    ).fetchall()


def alarmas(conexion: sqlite3.Connection, regla_id: str | None = None, equipo_id: str | None = None) -> list[sqlite3.Row]:
    condiciones, valores = [], []
    if regla_id:
        condiciones.append("regla_id = ?")
        valores.append(regla_id)
    if equipo_id:
        condiciones.append("equipo_id = ?")
        valores.append(equipo_id)
    donde = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
    return conexion.execute(f"SELECT * FROM alarmas {donde} ORDER BY inicio, equipo_id, regla_id", valores).fetchall()
