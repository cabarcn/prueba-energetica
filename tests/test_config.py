"""Carga y validación de config/reglas.yaml y config/equipos.yaml."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from monitoreo.config import ErrorConfiguracion, cargar_equipos, cargar_reglas, nombre_equipo

REGLA_TEMPERATURA = """
  - id: temperatura_alta_sostenida
    nombre: Temperatura alta sostenida
    descripcion: Avisa si un equipo pasa más de 30 minutos seguidos sobre 8 °C.
    tipo: condicion_sostenida
    severidad: alta
    parametros:
      campo: temperatura_c
      operador: ">"
      valor: 8
      duracion_min: 30
      max_hueco_min: 15
"""


def escribir(tmp_path: Path, contenido: str, nombre: str = "reglas.yaml") -> Path:
    ruta = tmp_path / nombre
    ruta.write_text(textwrap.dedent(contenido), encoding="utf-8")
    return ruta


def reglas_con(tmp_path: Path, bloque: str) -> Path:
    return escribir(tmp_path, "intervalo_lectura_min: 5\nreglas:\n" + bloque)


def error_de(ruta: Path) -> str:
    with pytest.raises(ErrorConfiguracion) as e:
        cargar_reglas(ruta)
    return str(e.value)


# --- Archivos reales del repositorio ---------------------------------------


def test_reglas_del_repositorio_cargan_las_dos_reglas_pedidas():
    config = cargar_reglas()
    assert config.intervalo_lectura_min == 5
    assert [r.id for r in config.reglas] == ["temperatura_alta_sostenida", "equipo_sin_reporte"]
    temp, sin_reporte = config.reglas
    assert temp.tipo == "condicion_sostenida" and temp.activa
    assert temp.parametros.campo == "temperatura_c"
    assert temp.parametros.operador == ">" and temp.parametros.valor == 8
    assert temp.parametros.duracion_min == 30 and temp.parametros.operador_duracion == ">"
    assert temp.parametros.max_hueco_min == 15
    assert sin_reporte.tipo == "sin_reporte" and sin_reporte.parametros.brecha_max_min == 15
    assert sin_reporte.parametros.incluir_final is False
    assert all(r.intervalo_lectura_min == 5 for r in config.reglas)
    assert len(config.version) == 12


def test_equipos_del_repositorio_tienen_nombre_generico():
    equipos = cargar_equipos()
    assert equipos == {f"EQ_0{i}": f"Equipo {i}" for i in range(1, 6)}
    assert nombre_equipo("EQ_03", equipos) == "Equipo 3"
    assert nombre_equipo("EQ_99", equipos) == "EQ_99"  # sin nombre: se muestra el código


# --- Errores que nombran la regla y el campo --------------------------------


def test_tipo_inexistente(tmp_path):
    msg = error_de(reglas_con(tmp_path, REGLA_TEMPERATURA.replace("condicion_sostenida", "subida_magica")))
    assert "Regla 'temperatura_alta_sostenida'" in msg
    assert "campo 'tipo'" in msg and "subida_magica" in msg
    assert "condicion_sostenida" in msg and "sin_reporte" in msg  # sugiere los disponibles


def test_parametro_faltante(tmp_path):
    msg = error_de(reglas_con(tmp_path, REGLA_TEMPERATURA.replace("      duracion_min: 30\n", "")))
    assert "Regla 'temperatura_alta_sostenida'" in msg
    assert "campo 'parametros.duracion_min': falta este campo" in msg


def test_operador_fuera_de_la_lista(tmp_path):
    msg = error_de(reglas_con(tmp_path, REGLA_TEMPERATURA.replace('operador: ">"', 'operador: "=>"')))
    assert "Regla 'temperatura_alta_sostenida'" in msg and "campo 'parametros.operador'" in msg


def test_parametro_mal_escrito(tmp_path):
    msg = error_de(reglas_con(tmp_path, REGLA_TEMPERATURA.replace("max_hueco_min", "max_hueco_minutos")))
    assert "campo 'parametros.max_hueco_minutos': campo desconocido" in msg


def test_campo_base_faltante(tmp_path):
    msg = error_de(reglas_con(tmp_path, REGLA_TEMPERATURA.replace("    severidad: alta\n", "")))
    assert "Regla 'temperatura_alta_sostenida'" in msg and "campo 'severidad': falta este campo" in msg


def test_regla_sin_id_se_nombra_por_posicion(tmp_path):
    msg = error_de(reglas_con(tmp_path, REGLA_TEMPERATURA.replace("  - id: temperatura_alta_sostenida\n    ", "  - ")))
    assert "Regla n° 1" in msg and "campo 'id'" in msg


def test_id_repetido(tmp_path):
    msg = error_de(reglas_con(tmp_path, REGLA_TEMPERATURA + REGLA_TEMPERATURA))
    assert "campo 'id' repetido" in msg


def test_temperatura_con_valor_no_numerico(tmp_path):
    msg = error_de(reglas_con(tmp_path, REGLA_TEMPERATURA.replace("valor: 8", "valor: alto")))
    assert "campo 'parametros" in msg and "debe ser un número" in msg


def test_duracion_cero(tmp_path):
    msg = error_de(reglas_con(tmp_path, REGLA_TEMPERATURA.replace("duracion_min: 30", "duracion_min: 0")))
    assert "campo 'parametros.duracion_min'" in msg


def test_falta_intervalo_de_lectura(tmp_path):
    msg = error_de(escribir(tmp_path, "reglas:\n" + REGLA_TEMPERATURA))
    assert "campo 'intervalo_lectura_min': falta este campo" in msg


def test_yaml_mal_formado(tmp_path):
    msg = error_de(escribir(tmp_path, "intervalo_lectura_min: 5\nreglas:\n  - id: x\n   nombre: [sin cerrar\n"))
    assert "no es un YAML válido" in msg and "línea" in msg


def test_archivo_inexistente(tmp_path):
    msg = error_de(tmp_path / "no_existe.yaml")
    assert "No se encontró" in msg


# --- Estado on/off sin comillas (YAML los lee como verdadero/falso) ---------


def test_estado_on_off_sin_comillas_se_acepta(tmp_path):
    bloque = """
  - id: equipo_apagado
    nombre: Equipo apagado
    descripcion: Avisa si un equipo pasa más de 60 minutos apagado.
    tipo: condicion_sostenida
    severidad: media
    parametros:
      campo: estado
      operador: "=="
      valor: off
      duracion_min: 60
      max_hueco_min: 15
""" + REGLA_TEMPERATURA.replace("temperatura_alta_sostenida", "temperatura_alta_encendido").replace(
        "      max_hueco_min: 15\n", "      max_hueco_min: 15\n      solo_si_estado: on\n"
    )
    apagado, encendido = cargar_reglas(reglas_con(tmp_path, bloque)).reglas
    assert apagado.parametros.valor == "off"
    assert encendido.parametros.solo_si_estado == "on"


def test_estado_con_operador_de_orden(tmp_path):
    bloque = (
        REGLA_TEMPERATURA.replace("campo: temperatura_c", "campo: estado")
        .replace("valor: 8", 'valor: "off"')
    )
    msg = error_de(reglas_con(tmp_path, bloque))
    assert "operador debe ser '==' o '!='" in msg


# --- equipos.yaml ------------------------------------------------------------


def test_equipo_con_nombre_vacio(tmp_path):
    ruta = escribir(tmp_path, 'equipos:\n  EQ_01: Equipo 1\n  EQ_02: ""\n', "equipos.yaml")
    with pytest.raises(ErrorConfiguracion) as e:
        cargar_equipos(ruta)
    assert "EQ_02" in str(e.value)
