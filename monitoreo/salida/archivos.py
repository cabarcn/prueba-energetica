"""Archivos de salida para la interfaz y para revisar: salida/alarmas.csv y salida/alarmas.json."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

from monitoreo.motor.modelos import Alarma, Regla
from monitoreo.salida.consola import FORMATO_HORA

COLUMNAS_CSV = ("equipo_id", "tipo_alarma", "inicio", "fin", "duracion_min", "en_curso")


def escribir_csv(alarmas: list[Alarma], ruta: Path) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow(COLUMNAS_CSV)
        for a in alarmas:
            escritor.writerow((a.equipo_id, a.regla_id, a.inicio.strftime(FORMATO_HORA), a.fin.strftime(FORMATO_HORA),
                               a.duracion_min, "si" if a.en_curso else "no"))
    return ruta


def escribir_json(alarmas: list[Alarma], reglas: dict[str, Regla], ruta: Path, archivo: Path, version_reglas: str) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    contenido = {
        "generado": datetime.now().isoformat(timespec="seconds"),
        "archivo": archivo.name,
        "version_reglas": version_reglas,
        "total": len(alarmas),
        "alarmas": [
            {
                "equipo_id": a.equipo_id,
                "tipo_alarma": a.regla_id,
                "nombre": reglas[a.regla_id].nombre if a.regla_id in reglas else a.regla_id,
                "severidad": reglas[a.regla_id].severidad if a.regla_id in reglas else None,
                "inicio": a.inicio.isoformat(),
                "fin": a.fin.isoformat(),
                "duracion_min": a.duracion_min,
                "en_curso": a.en_curso,
                "detalle": a.detalle,
            }
            for a in alarmas
        ],
    }
    ruta.write_text(json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ruta
