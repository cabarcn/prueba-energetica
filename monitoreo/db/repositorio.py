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
