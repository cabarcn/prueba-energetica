"""Salida del detector: formato de consola, archivos y cuadratura 5."""

from __future__ import annotations

import csv
import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest

from monitoreo.__main__ import main
from monitoreo.motor.modelos import Alarma
from monitoreo.proceso import procesar
from monitoreo.salida.consola import tabla

RAIZ = Path(__file__).resolve().parent.parent
CSV_REAL = RAIZ / "data" / "lecturas_24h.csv"

ESPERADO = [
    "equipo_id | tipo_alarma                | inicio              | duracion_min",
    "EQ_04     | equipo_sin_reporte         | 2026-12-11 09:05:00 | 30",
    "EQ_02     | temperatura_alta_sostenida | 2026-12-11 14:20:00 | 45",
]


@pytest.fixture
def rutas(tmp_path: Path) -> dict[str, Path]:
    return {"db": tmp_path / "monitoreo.db", "salida": tmp_path / "salida"}


def test_tabla_con_el_formato_del_enunciado():
    alarmas = [Alarma("equipo_sin_reporte", "sin_reporte", "EQ_04", datetime(2026, 12, 11, 9, 5),
                      datetime(2026, 12, 11, 9, 35), 30)]
    assert tabla(alarmas) == [
        "equipo_id | tipo_alarma        | inicio              | duracion_min",
        "EQ_04     | equipo_sin_reporte | 2026-12-11 09:05:00 | 30",
    ]


def test_tabla_sin_alarmas_solo_tiene_encabezado():
    assert tabla([]) == ["equipo_id | tipo_alarma | inicio | duracion_min"]


def test_comando_detectar_con_el_csv_real(rutas, capsys):
    codigo = main(["detectar", str(CSV_REAL), "--db", str(rutas["db"]), "--salida", str(rutas["salida"])])
    salida = capsys.readouterr()
    assert codigo == 0
    assert salida.out.splitlines() == ESPERADO  # la salida estándar es solo la tabla
    assert "Filas leídas: 1434" in salida.err
    assert "consola 2 · alarmas.csv 2 · alarmas.json 2 · base de datos 2 · cuadra" in salida.err


def test_cuadratura_5_mismo_numero_en_los_cuatro_destinos(rutas):
    r = procesar(CSV_REAL, ruta_db=rutas["db"], dir_salida=rutas["salida"])
    with r.ruta_csv.open(encoding="utf-8", newline="") as f:
        filas_csv = list(csv.DictReader(f))
    datos_json = json.loads(r.ruta_json.read_text(encoding="utf-8"))
    con = sqlite3.connect(rutas["db"])
    filas_db = con.execute("SELECT equipo_id, regla_id, inicio, fin, duracion_min, en_curso FROM alarmas ORDER BY inicio").fetchall()

    assert len(r.alarmas) == len(filas_csv) == datos_json["total"] == len(datos_json["alarmas"]) == len(filas_db) == 2
    assert [(f["equipo_id"], f["tipo_alarma"], f["inicio"], f["fin"], f["duracion_min"], f["en_curso"]) for f in filas_csv] == [
        ("EQ_04", "equipo_sin_reporte", "2026-12-11 09:05:00", "2026-12-11 09:35:00", "30", "no"),
        ("EQ_02", "temperatura_alta_sostenida", "2026-12-11 14:20:00", "2026-12-11 15:05:00", "45", "no"),
    ]
    assert filas_db == [
        ("EQ_04", "equipo_sin_reporte", "2026-12-11T09:05:00", "2026-12-11T09:35:00", 30, 0),
        ("EQ_02", "temperatura_alta_sostenida", "2026-12-11T14:20:00", "2026-12-11T15:05:00", 45, 0),
    ]
    primera = datos_json["alarmas"][1]
    assert primera["nombre"] == "Temperatura alta sostenida" and primera["severidad"] == "alta"
    assert primera["detalle"]["valor_max"] == 9.34


def test_correr_dos_veces_da_lo_mismo(rutas):
    primera = procesar(CSV_REAL, ruta_db=rutas["db"], dir_salida=rutas["salida"])
    segunda = procesar(CSV_REAL, ruta_db=rutas["db"], dir_salida=rutas["salida"])
    assert primera.alarmas == segunda.alarmas and segunda.alarmas_en_base == 2
    assert segunda.ejecucion_id == primera.ejecucion_id + 1


def test_reglas_invalidas_no_tocan_la_base(rutas, tmp_path, capsys):
    procesar(CSV_REAL, ruta_db=rutas["db"], dir_salida=rutas["salida"])
    malas = tmp_path / "reglas.yaml"
    malas.write_text((RAIZ / "config" / "reglas.yaml").read_text(encoding="utf-8").replace("tipo: sin_reporte", "tipo: sinreporte"),
                     encoding="utf-8")
    codigo = main(["detectar", str(CSV_REAL), "--reglas", str(malas), "--db", str(rutas["db"]), "--salida", str(rutas["salida"])])
    err = capsys.readouterr().err
    assert codigo == 1
    assert "Error: Regla 'equipo_sin_reporte': campo 'tipo': 'sinreporte' no existe" in err
    con = sqlite3.connect(rutas["db"])
    assert con.execute("SELECT COUNT(*) FROM ejecuciones").fetchone()[0] == 1  # la corrida fallida no se registró
    assert con.execute("SELECT COUNT(*) FROM alarmas").fetchone()[0] == 2


def test_archivo_inexistente_da_error_claro(rutas, tmp_path, capsys):
    codigo = main(["detectar", str(tmp_path / "no_existe.csv"), "--db", str(rutas["db"]), "--salida", str(rutas["salida"])])
    assert codigo == 1 and "Error: No se encontró el archivo de lecturas" in capsys.readouterr().err
