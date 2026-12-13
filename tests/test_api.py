"""API: endpoints, textos en lenguaje claro y cuadratura 6 (API = consola = base)."""

from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from monitoreo.api.main import crear_app
from monitoreo.proceso import procesar
from monitoreo.salida.consola import tabla

RAIZ = Path(__file__).resolve().parent.parent
CSV_REAL = RAIZ / "data" / "lecturas_24h.csv"
REGLAS = RAIZ / "config" / "reglas.yaml"


def cliente(tmp_path: Path, archivo: Path = CSV_REAL, reglas: Path = REGLAS) -> TestClient:
    app = crear_app(archivo=archivo, ruta_reglas=reglas, ruta_db=tmp_path / "monitoreo.db",
                    dir_salida=tmp_path / "salida", dir_web=tmp_path / "sin_web")
    return TestClient(app)


@pytest.fixture
def api(tmp_path):
    with cliente(tmp_path) as c:
        yield c


# --- Resumen -------------------------------------------------------------------


def test_resumen_del_csv_real(api):
    r = api.get("/api/resumen").json()
    assert r["veredicto"] == {"nivel": "normal", "titulo": "Los 5 equipos funcionan con normalidad",
                              "texto": "Hoy se detectaron 2 alarmas y todas están cerradas."}
    assert [c["valor"] for c in r["cifras"]] == ["2", "2 de 5", "1 h 15 min"]
    assert r["rango_texto"] == "11-12-2026, de 00:00 a 23:55" and r["ultima_lectura_texto"] == "23:55"
    assert r["conteos"]["alarmas"] == 2 and r["conteos"]["lecturas"] == 1434
    assert r["conteos"]["alarmas_por_tipo"] == {"equipo_sin_reporte": 1, "temperatura_alta_sostenida": 1}


# --- Equipos (cuadratura 6: igual a la vista v_ultimo_estado) ------------------


def test_equipos_igual_a_la_vista_ultimo_estado(api, tmp_path):
    equipos = api.get("/api/equipos").json()
    con = sqlite3.connect(tmp_path / "monitoreo.db")
    vista = con.execute("SELECT equipo_id, ts, temperatura_c, estado FROM v_ultimo_estado ORDER BY equipo_id").fetchall()
    assert [(e["equipo_id"], e["ultima_lectura"], e["temperatura_c"], e["estado"]) for e in equipos] == vista
    assert [e["nombre"] for e in equipos] == [f"Equipo {i}" for i in range(1, 6)]


def test_equipos_textos_en_lenguaje_claro(api):
    eq = {e["equipo_id"]: e for e in api.get("/api/equipos").json()}
    assert eq["EQ_02"]["situacion"] == "normal" and eq["EQ_02"]["situacion_texto"] == "Normal"
    assert eq["EQ_02"]["detalle"] == "1 alarma hoy a las 14:20, ya cerrada"
    assert eq["EQ_04"]["detalle"] == "1 alarma hoy a las 09:05, ya cerrada"
    assert eq["EQ_01"]["detalle"] == "Sin alarmas hoy" and eq["EQ_01"]["ahora"] is None
    assert eq["EQ_03"]["temperatura_texto"] == "5,2 °C" and eq["EQ_03"]["estado_texto"] == "Encendido"
    assert eq["EQ_03"]["hora"] == "23:55"


# --- Lecturas ------------------------------------------------------------------


def test_lecturas_por_defecto_son_las_ultimas_2_horas(api):
    r = api.get("/api/lecturas", params={"equipo": "EQ_02"}).json()
    assert (r["desde"], r["hasta"]) == ("2026-12-11T21:55:00", "2026-12-11T23:55:00")
    assert len(r["lecturas"]) == 25 and r["huecos"] == [] and r["alarmas"] == []
    assert r["titulo"] == "Equipo 2 no tuvo alarmas entre las 21:55 y las 23:55"


def test_lecturas_muestran_huecos_sin_rellenar(api):
    r = api.get("/api/lecturas", params={"equipo": "EQ_04", "desde": "2026-12-11T08:30:00", "hasta": "2026-12-11T10:00:00"}).json()
    assert r["huecos"] == [{"desde": "2026-12-11T09:05:00", "hasta": "2026-12-11T09:35:00", "lecturas_faltantes": 6}]
    assert len(r["lecturas"]) == 13  # 19 posibles menos 6 faltantes; nada se interpola
    assert r["titulo"] == "Equipo 4 tuvo 1 alarma entre las 08:30 y las 10:00"


def test_lecturas_equipo_inexistente_o_faltante(api):
    r = api.get("/api/lecturas", params={"equipo": "EQ_99"})
    assert r.status_code == 404 and "EQ_99" in r.json()["detail"] and "EQ_01" in r.json()["detail"]
    assert api.get("/api/lecturas").status_code == 422


# --- Alarmas (cuadratura 6: igual a la consola) ---------------------------------


def test_alarmas_igual_a_la_consola(api, tmp_path):
    r = api.get("/api/alarmas").json()
    consola = tabla(procesar(CSV_REAL, ruta_db=tmp_path / "otra.db", dir_salida=tmp_path / "otra").alarmas)
    assert r["total"] == len(consola) - 1 == 2
    assert r["consola"] == consola
    assert [a["frase"] for a in r["alarmas"]] == [
        "Equipo 4 no envió lecturas durante 30 min, de 09:05 a 09:35",
        "Equipo 2 estuvo 45 min sobre 8 °C, de 14:20 a 15:05",
    ]
    temp = r["alarmas"][1]
    assert (temp["nombre_regla"], temp["severidad"], temp["duracion_texto"], temp["en_curso"]) == (
        "Temperatura alta sostenida", "alta", "45 min", False)


def test_alarmas_filtradas(api):
    r = api.get("/api/alarmas", params={"tipo": "temperatura_alta_sostenida"}).json()
    assert r["total"] == 1 and r["alarmas"][0]["equipo_id"] == "EQ_02"
    assert r["por_tipo"] == {"equipo_sin_reporte": 1, "temperatura_alta_sostenida": 1}  # conteo total para los filtros
    assert api.get("/api/alarmas", params={"equipo": "EQ_01"}).json()["total"] == 0


# --- Reglas ----------------------------------------------------------------------


def test_reglas_con_resumen_y_yaml(api):
    reglas = api.get("/api/reglas").json()
    assert [r["id"] for r in reglas] == ["temperatura_alta_sostenida", "equipo_sin_reporte"]
    assert reglas[0]["chips"] == ["Temperatura: sobre 8 °C", "Duración: más de 30 min"]
    assert reglas[1]["chips"] == ["Sin lecturas: más de 15 min"]
    bloque = yaml.safe_load(reglas[0]["yaml"])[0]
    assert bloque["parametros"]["valor"] == 8 and bloque["parametros"]["operador"] == ">"


# --- Procesar en vivo --------------------------------------------------------------


NUEVA_REGLA = """
  - id: temperatura_sobre_5
    nombre: Temperatura sobre 5 °C
    descripcion: Avisa si un equipo pasa más de 20 minutos seguidos sobre 5 °C.
    tipo: condicion_sostenida
    severidad: baja
    parametros:
      campo: temperatura_c
      operador: ">"
      valor: 5
      duracion_min: 20
      max_hueco_min: 15
"""


def test_regla_agregada_en_vivo_aparece_sin_reiniciar(tmp_path):
    reglas = tmp_path / "reglas.yaml"
    shutil.copy(REGLAS, reglas)
    with cliente(tmp_path, reglas=reglas) as api:
        assert api.get("/api/alarmas").json()["total"] == 2
        reglas.write_text(reglas.read_text(encoding="utf-8") + NUEVA_REGLA, encoding="utf-8")
        r = api.post("/api/procesar")
        assert r.status_code == 200
        alarmas = api.get("/api/alarmas").json()
        esperado = procesar(CSV_REAL, reglas, tmp_path / "control.db", tmp_path / "control").alarmas
        assert alarmas["total"] == len(esperado) > 2  # API = consola con la regla nueva
        assert "temperatura_sobre_5" in alarmas["por_tipo"]
        assert any(r["id"] == "temperatura_sobre_5" for r in api.get("/api/reglas").json())


def test_procesar_con_reglas_invalidas_conserva_los_datos(tmp_path):
    reglas = tmp_path / "reglas.yaml"
    shutil.copy(REGLAS, reglas)
    with cliente(tmp_path, reglas=reglas) as api:
        reglas.write_text(reglas.read_text(encoding="utf-8").replace("tipo: sin_reporte", "tipo: sinreporte"), encoding="utf-8")
        r = api.post("/api/procesar")
        assert r.status_code == 400
        assert "Regla 'equipo_sin_reporte': campo 'tipo'" in r.json()["detail"]
        assert api.get("/api/alarmas").json()["total"] == 2  # el panel sigue mostrando lo anterior


def test_inicio_con_reglas_invalidas_responde_503_con_el_motivo(tmp_path):
    reglas = tmp_path / "reglas.yaml"
    reglas.write_text(REGLAS.read_text(encoding="utf-8").replace("severidad: alta", "severidad: urgente"), encoding="utf-8")
    with cliente(tmp_path, reglas=reglas) as api:
        r = api.get("/api/resumen")
        assert r.status_code == 503 and "campo 'severidad'" in r.json()["detail"]


# --- Situaciones que el CSV real no tiene (datos escritos a mano) ------------------


def csv_de_prueba(tmp_path: Path) -> Path:
    """Una hora de datos: EQ_02 termina alto, EQ_03 deja de reportar, EQ_04 termina apagado."""
    lineas = ["timestamp,equipo_id,temperatura_c,estado"]
    inicio = datetime(2026, 12, 11, 0, 0)
    for i in range(13):  # 00:00 a 01:00
        ts = (inicio + timedelta(minutes=5 * i)).strftime("%Y-%m-%d %H:%M:%S")
        lineas.append(f"{ts},EQ_01,4.0,on")
        lineas.append(f"{ts},EQ_02,{9.5 if i >= 5 else 4.0},on")  # alto desde 00:25
        if i <= 6:
            lineas.append(f"{ts},EQ_03,4.0,on")  # última lectura 00:30
        lineas.append(f"{ts},EQ_04,4.0,{'off' if i == 12 else 'on'}")
    ruta = tmp_path / "prueba.csv"
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ruta


def test_situaciones_en_curso_sin_reporte_y_apagado(tmp_path):
    with cliente(tmp_path, archivo=csv_de_prueba(tmp_path)) as api:
        eq = {e["equipo_id"]: e for e in api.get("/api/equipos").json()}
        resumen = api.get("/api/resumen").json()
    assert (eq["EQ_01"]["situacion"], eq["EQ_02"]["situacion"], eq["EQ_03"]["situacion"], eq["EQ_04"]["situacion"]) == (
        "normal", "alarma", "sin_reporte", "apagado")
    assert eq["EQ_02"]["situacion_texto"] == "Temperatura alta sostenida"
    assert eq["EQ_02"]["detalle"] == "Sobre 8 °C desde las 00:25 (40 min)"
    assert eq["EQ_02"]["ahora"] == "Equipo 2 lleva 40 min sobre 8 °C, desde las 00:25"
    assert eq["EQ_03"]["detalle"] == "Sin lecturas desde las 00:30"
    assert eq["EQ_04"]["situacion_texto"] == "Apagado" and eq["EQ_04"]["ahora"] is None
    assert resumen["veredicto"]["nivel"] == "atencion"
    assert resumen["veredicto"]["titulo"] == "2 equipos necesitan atención ahora"
    assert resumen["veredicto"]["texto"] == (
        "Equipo 2 lleva 40 min sobre 8 °C, desde las 00:25. Equipo 3 no envía lecturas desde las 00:30. "
        "Los otros 2 equipos funcionan con normalidad ahora."
    )


def test_lecturas_de_equipo_que_dejo_de_reportar_lo_dicen_en_el_titulo(tmp_path):
    with cliente(tmp_path, archivo=csv_de_prueba(tmp_path)) as api:
        r = api.get("/api/lecturas", params={"equipo": "EQ_03"}).json()
        normal = api.get("/api/lecturas", params={"equipo": "EQ_01"}).json()
    assert r["titulo"] == "Equipo 3 no envía lecturas desde las 00:30"
    assert normal["titulo"].startswith("Equipo 1 no tuvo alarmas")


def test_raiz_sin_panel_indica_la_documentacion(api):
    assert api.get("/").json()["documentacion"] == "/docs"
    assert api.get("/docs").status_code == 200


def test_el_panel_se_sirve_desde_la_misma_api(tmp_path):
    app = crear_app(archivo=CSV_REAL, ruta_db=tmp_path / "monitoreo.db", dir_salida=tmp_path / "salida")
    with TestClient(app) as c:
        pagina = c.get("/")
        assert pagina.status_code == 200 and "Panel de refrigeración" in pagina.text
        assert c.get("/app.js").status_code == 200 and c.get("/estilos.css").status_code == 200
        assert c.get("/api/resumen").status_code == 200  # las rutas de la API siguen por delante del panel
