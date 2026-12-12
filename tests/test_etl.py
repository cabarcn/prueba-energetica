"""ETL: extraer, validar, limpiar y cargar.

Las filas de prueba están escritas a mano; el último bloque usa el CSV real.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from monitoreo.db.repositorio import conectar, contar, ultimo_estado
from monitoreo.etl.cargar import cargar
from monitoreo.etl.extraer import ErrorDatos, FilaCruda, extraer
from monitoreo.etl.validar import Rechazo, limpiar, validar_fila
from monitoreo.motor.modelos import Lectura

CSV_REAL = Path(__file__).resolve().parent.parent / "data" / "lecturas_24h.csv"


def fila(ts="2026-12-11 10:00:00", equipo="EQ_01", temp="4.5", estado="on", n=2) -> FilaCruda:
    valores = {"timestamp": ts, "equipo_id": equipo, "temperatura_c": temp, "estado": estado}
    return FilaCruda(n, valores, ",".join(valores.values()))


def escribir_csv(tmp_path: Path, contenido: str, nombre="lecturas.csv", bom=False) -> Path:
    ruta = tmp_path / nombre
    ruta.write_bytes((b"\xef\xbb\xbf" if bom else b"") + contenido.encode("utf-8"))
    return ruta


# --- Validar una fila ---------------------------------------------------------


def test_fila_valida():
    assert validar_fila(fila()) == Lectura("EQ_01", datetime(2026, 12, 11, 10, 0), 4.5, "on")


def test_coma_decimal():
    assert validar_fila(fila(temp="4,8")).temperatura_c == 4.8


@pytest.mark.parametrize("texto", ["on", "ON", "On", " on ", "1", "true", "TRUE", "encendido", "Encendido"])
def test_estado_encendido_en_varios_formatos(texto):
    assert validar_fila(fila(estado=texto)).estado == "on"


@pytest.mark.parametrize("texto", ["off", "OFF", "Off", "0", "false", "apagado", "APAGADO"])
def test_estado_apagado_en_varios_formatos(texto):
    assert validar_fila(fila(estado=texto)).estado == "off"


@pytest.mark.parametrize("texto", ["quizás", "si", "sí", "no", "SI", "encendid0"])
def test_estado_desconocido(texto):
    r = validar_fila(fila(estado=texto))
    assert isinstance(r, Rechazo) and r.motivo == f"estado desconocido: {texto!r}"


@pytest.mark.parametrize("ts", ["11-12-2026 10:00", "2026-12-11 25:00:00", "ayer", "2026-13-01 10:00:00"])
def test_hora_invalida(ts):
    r = validar_fila(fila(ts=ts))
    assert isinstance(r, Rechazo) and r.motivo.startswith("hora inválida")


@pytest.mark.parametrize("ts", ["2026-12-11T10:00:00", "2026-12-11 10:00", "2026-12-11T10:00"])
def test_hora_en_otros_formatos_iso(ts):
    assert validar_fila(fila(ts=ts)).ts == datetime(2026, 12, 11, 10, 0)


def test_temperatura_no_numerica():
    r = validar_fila(fila(temp="alta"))
    assert isinstance(r, Rechazo) and r.motivo.startswith("temperatura no numérica")


@pytest.mark.parametrize("temp", ["-40.1", "60.5", "999"])
def test_temperatura_fuera_de_rango(temp):
    r = validar_fila(fila(temp=temp))
    assert isinstance(r, Rechazo) and r.motivo.startswith("temperatura fuera de rango")


def test_bordes_del_rango_son_validos():
    assert validar_fila(fila(temp="-40")).temperatura_c == -40
    assert validar_fila(fila(temp="60")).temperatura_c == 60


def test_columna_vacia():
    r = validar_fila(fila(temp="  "))
    assert isinstance(r, Rechazo) and r.motivo == "columna vacía: temperatura_c"


def test_columnas_de_mas_o_de_menos():
    r = validar_fila(FilaCruda(7, None, "2026-12-11 10:00:00,EQ_01,4.5"))
    assert isinstance(r, Rechazo) and r.fila == 7 and "número de columnas" in r.motivo


def test_codigo_de_equipo_se_conserva_tal_cual():
    assert validar_fila(fila(equipo=" EQ_03 ")).equipo_id == "EQ_03"


# --- Limpiar: duplicados, conflictos y orden -----------------------------------


def test_duplicado_exacto_se_conserva_uno_y_se_cuenta():
    r = limpiar([fila(n=2), fila(n=3)])
    assert len(r.lecturas) == 1 and r.duplicados_exactos == 1 and r.rechazos == []
    assert r.cuadra


def test_duplicado_con_otro_formato_igual_es_exacto():
    r = limpiar([fila(temp="4.5", estado="on", n=2), fila(temp="4,5", estado="ON", n=3)])
    assert r.duplicados_exactos == 1 and r.rechazos == []


def test_conflicto_conserva_la_primera_y_registra_la_otra():
    r = limpiar([fila(temp="4.5", n=2), fila(temp="9.9", n=3)])
    assert [l.temperatura_c for l in r.lecturas] == [4.5]
    assert len(r.rechazos) == 1 and r.rechazos[0].fila == 3
    assert "conflicto" in r.rechazos[0].motivo and "fila 2" in r.rechazos[0].motivo
    assert r.cuadra


def test_filas_desordenadas_quedan_ordenadas_por_equipo_y_hora():
    filas = [
        fila(ts="2026-12-11 10:10:00", equipo="EQ_02", n=2),
        fila(ts="2026-12-11 10:00:00", equipo="EQ_01", n=3),
        fila(ts="2026-12-11 10:05:00", equipo="EQ_02", n=4),
        fila(ts="2026-12-11 09:55:00", equipo="EQ_01", n=5),
    ]
    r = limpiar(filas)
    assert [(l.equipo_id, l.ts.strftime("%H:%M")) for l in r.lecturas] == [
        ("EQ_01", "09:55"), ("EQ_01", "10:00"), ("EQ_02", "10:05"), ("EQ_02", "10:10"),
    ]


def test_cuadratura_con_todo_mezclado():
    filas = [fila(n=2), fila(n=3), fila(temp="9.9", n=4), fila(ts="mal", n=5),
             fila(ts="2026-12-11 10:05:00", n=6), FilaCruda(7, None, "a,b")]
    r = limpiar(filas)
    assert (r.filas_leidas, len(r.lecturas), len(r.rechazos), r.duplicados_exactos) == (6, 2, 3, 1)
    assert r.cuadra
    assert any("Cuadratura" in l and "cuadra" in l for l in r.resumen())


# --- Extraer ------------------------------------------------------------------


def test_extraer_acepta_bom_crlf_y_punto_y_coma(tmp_path):
    ruta = escribir_csv(
        tmp_path, "timestamp;equipo_id;temperatura_c;estado\r\n2026-12-11 10:00:00;EQ_01;4,8;ON\r\n\r\n", bom=True
    )
    filas = extraer(ruta)
    assert len(filas) == 1  # la línea en blanco no cuenta
    assert validar_fila(filas[0]) == Lectura("EQ_01", datetime(2026, 12, 11, 10, 0), 4.8, "on")


def test_extraer_busca_columnas_por_nombre(tmp_path):
    ruta = escribir_csv(tmp_path, "Estado,Equipo_ID,timestamp,temperatura_c\noff,EQ_02,2026-12-11 10:00:00,3.1\n")
    assert validar_fila(extraer(ruta)[0]) == Lectura("EQ_02", datetime(2026, 12, 11, 10, 0), 3.1, "off")


def test_extraer_numera_filas_como_en_el_archivo(tmp_path):
    ruta = escribir_csv(tmp_path, "timestamp,equipo_id,temperatura_c,estado\n2026-12-11 10:00:00,EQ_01,4\nx,y,z,w\n")
    filas = extraer(ruta)
    assert [f.n for f in filas] == [2, 3] and filas[0].valores is None


def test_extraer_sin_columnas_requeridas(tmp_path):
    ruta = escribir_csv(tmp_path, "hora,equipo,temp\n")
    with pytest.raises(ErrorDatos, match="faltan las columnas timestamp, equipo_id, temperatura_c, estado"):
        extraer(ruta)


def test_extraer_archivo_inexistente(tmp_path):
    with pytest.raises(ErrorDatos, match="No se encontró"):
        extraer(tmp_path / "no_existe.csv")


# --- Cargar en SQLite ---------------------------------------------------------


def test_carga_en_una_transaccion_e_idempotente(tmp_path):
    ruta_db = tmp_path / "prueba.db"
    resultado = limpiar([fila(n=2), fila(ts="2026-12-11 10:05:00", n=3), fila(ts="mal", n=4)])
    for _ in range(2):
        with conectar(ruta_db) as con:
            cargar(con, resultado, Path("lecturas.csv"), "abc123")
    con = conectar(ruta_db)
    assert contar(con, "lecturas") == 2  # correr dos veces no duplica
    assert contar(con, "rechazos") == 1
    assert contar(con, "ejecuciones") == 2  # el historial sí guarda cada corrida
    fila_ejec = con.execute("SELECT * FROM ejecuciones ORDER BY id DESC").fetchone()
    assert (fila_ejec["filas_leidas"], fila_ejec["filas_validas"], fila_ejec["filas_rechazadas"]) == (3, 2, 1)
    assert fila_ejec["hash_reglas"] == "abc123"


def test_vista_ultimo_estado():
    con = conectar(":memory:")
    resultado = limpiar([
        fila(ts="2026-12-11 10:00:00", temp="4.0", n=2),
        fila(ts="2026-12-11 10:05:00", temp="5.0", estado="off", n=3),
        fila(ts="2026-12-11 10:00:00", equipo="EQ_02", temp="6.0", n=4),
    ])
    cargar(con, resultado, Path("x.csv"), "v")
    filas = [tuple(r) for r in ultimo_estado(con)]
    assert filas == [("EQ_01", "2026-12-11T10:05:00", 5.0, "off"), ("EQ_02", "2026-12-11T10:00:00", 6.0, "on")]


# --- Integración con el CSV real (números de docs/perfil_datos.md) ------------


def test_csv_real_cuadraturas_2_y_3():
    resultado = limpiar(extraer(CSV_REAL))
    assert resultado.filas_leidas == 1434
    assert len(resultado.lecturas) == 1434 and resultado.rechazos == [] and resultado.duplicados_exactos == 0
    assert resultado.cuadra  # cuadratura 2
    con = conectar(":memory:")
    cargar(con, resultado, CSV_REAL, "v")
    assert contar(con, "lecturas") == len(resultado.lecturas)  # cuadratura 3
    por_equipo = dict(con.execute("SELECT equipo_id, COUNT(*) FROM lecturas GROUP BY equipo_id").fetchall())
    assert por_equipo == {"EQ_01": 288, "EQ_02": 288, "EQ_03": 288, "EQ_04": 282, "EQ_05": 288}
    ultimos = ultimo_estado(con)
    assert len(ultimos) == 5 and {r["ts"] for r in ultimos} == {"2026-12-11T23:55:00"}
