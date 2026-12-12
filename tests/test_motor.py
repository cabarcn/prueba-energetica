"""Motor de reglas: un test por decisión de semántica (CLAUDE.md).

Lecturas de prueba escritas a mano: una cada 5 minutos desde una hora dada.
`None` en la serie significa «esa lectura no llegó».
"""

from __future__ import annotations

import textwrap
from datetime import datetime, timedelta
from pathlib import Path

from monitoreo.config import cargar_reglas
from monitoreo.etl.extraer import extraer
from monitoreo.etl.validar import limpiar, por_equipo
from monitoreo.motor.modelos import Alarma, Lectura, Regla
from monitoreo.motor.motor import ejecutar
from monitoreo.motor.tipos.condicion_sostenida import CondicionSostenida
from monitoreo.motor.tipos.sin_reporte import SinReporte

CSV_REAL = Path(__file__).resolve().parent.parent / "data" / "lecturas_24h.csv"
DIA = datetime(2026, 12, 11)
ALTA, NORMAL = 9.0, 4.0


def h(hhmm: str) -> datetime:
    horas, minutos = map(int, hhmm.split(":"))
    return DIA.replace(hour=horas, minute=minutos)


def serie(desde: str, valores: list, equipo: str = "EQ_01", estados: list | None = None) -> list[Lectura]:
    """Una lectura cada 5 min desde `desde`; None = lectura faltante."""
    lecturas = []
    for i, v in enumerate(valores):
        if v is None:
            continue
        estado = estados[i] if estados else "on"
        lecturas.append(Lectura(equipo, h(desde) + timedelta(minutes=5 * i), float(v), estado))
    return lecturas


def regla_temperatura(**cambios) -> Regla:
    parametros = dict(campo="temperatura_c", operador=">", valor=8, duracion_min=30, operador_duracion=">", max_hueco_min=15)
    parametros.update(cambios)
    return Regla("temperatura_alta_sostenida", "Temperatura alta sostenida", "d", "condicion_sostenida",
                 "alta", True, CondicionSostenida.Parametros(**parametros), 5)


def regla_sin_reporte(**cambios) -> Regla:
    parametros = dict(brecha_max_min=15)
    parametros.update(cambios)
    return Regla("equipo_sin_reporte", "Equipo sin reporte", "d", "sin_reporte", "media", True,
                 SinReporte.Parametros(**parametros), 5)


def detectar(lecturas: list[Lectura], *reglas: Regla, fin_datos: datetime | None = None) -> list[Alarma]:
    return ejecutar(por_equipo(sorted(lecturas, key=lambda l: (l.equipo_id, l.ts))), list(reglas), fin_datos)


def resumen(alarmas: list[Alarma]) -> list[tuple]:
    return [(a.regla_id, a.equipo_id, a.inicio.strftime("%H:%M"), a.fin.strftime("%H:%M"), a.duracion_min, a.en_curso)
            for a in alarmas]


# Para que una racha no quede «en curso» se agrega una lectura normal al final.
def con_cierre(valores: list) -> list:
    return valores + [NORMAL]


# --- Decisión 1: cada lectura vale 5 min; alarma si suma más de 30 ----------


def test_6_lecturas_altas_suman_30_min_y_no_alarman():
    assert detectar(serie("14:00", con_cierre([ALTA] * 6)), regla_temperatura()) == []


def test_7_lecturas_altas_suman_35_min_y_alarman():
    alarmas = detectar(serie("14:00", con_cierre([ALTA] * 7)), regla_temperatura())
    assert resumen(alarmas) == [("temperatura_alta_sostenida", "EQ_01", "14:00", "14:35", 35, False)]


def test_caso_eq_02_del_csv_real_9_lecturas_45_min_termina_15_05():
    valores = [4.29, 9.34, 9.15, 9.08, 8.8, 8.63, 9.03, 8.76, 9.31, 8.62, 3.76]
    alarmas = detectar(serie("14:15", valores, equipo="EQ_02"), regla_temperatura())
    assert resumen(alarmas) == [("temperatura_alta_sostenida", "EQ_02", "14:20", "15:05", 45, False)]
    assert alarmas[0].detalle["lecturas"] == 9 and alarmas[0].detalle["valor_max"] == 9.34


def test_hueco_corto_dentro_de_la_racha_se_cuenta():
    # 4 altas, falta 1, 3 altas: 14:00 a 14:35 + 5 = 40 min
    valores = [ALTA] * 4 + [None] + [ALTA] * 3
    alarmas = detectar(serie("14:00", con_cierre(valores)), regla_temperatura())
    assert resumen(alarmas) == [("temperatura_alta_sostenida", "EQ_01", "14:00", "14:40", 40, False)]


def test_dos_rachas_dan_dos_alarmas():
    valores = [ALTA] * 7 + [NORMAL] + [ALTA] * 8
    alarmas = detectar(serie("10:00", con_cierre(valores)), regla_temperatura())
    assert [(a.inicio.strftime("%H:%M"), a.duracion_min) for a in alarmas] == [("10:00", 35), ("10:40", 40)]


# --- Decisión 2: «más de» es estricto y configurable ---------------------------


def test_exactamente_8_grados_no_cuenta():
    assert detectar(serie("14:00", con_cierre([8.0] * 12)), regla_temperatura()) == []


def test_operador_de_duracion_inclusivo_hace_alarmar_con_30_min():
    alarmas = detectar(serie("14:00", con_cierre([ALTA] * 6)), regla_temperatura(operador_duracion=">="))
    assert [a.duracion_min for a in alarmas] == [30]


# --- Decisión 3: un hueco de más de 15 min corta la racha ----------------------


def test_hueco_largo_corta_la_racha_y_genera_sin_reporte():
    # 5 altas (25 min), faltan 3 (diferencia de 20 min), 5 altas (25 min)
    valores = [ALTA] * 5 + [None] * 3 + [ALTA] * 5
    alarmas = detectar(serie("14:00", con_cierre(valores)), regla_temperatura(), regla_sin_reporte())
    assert resumen(alarmas) == [("equipo_sin_reporte", "EQ_01", "14:25", "14:40", 15, False)]


# --- Decisión 4: temperatura alta con el equipo apagado cuenta igual ------------


def test_temperatura_alta_con_equipo_apagado_cuenta():
    estados = ["on", "on", "off", "off", "on", "on", "on", "on"]
    alarmas = detectar(serie("14:00", con_cierre([ALTA] * 7), estados=estados), regla_temperatura())
    assert [a.duracion_min for a in alarmas] == [35]


def test_filtro_solo_si_estado_on_corta_con_el_equipo_apagado():
    estados = ["on", "on", "off", "on", "on", "on", "on", "on"]
    regla = regla_temperatura(solo_si_estado="on")
    assert detectar(serie("14:00", con_cierre([ALTA] * 7), estados=estados), regla) == []


# --- Decisión 5: en curso solo si llega a la última hora del archivo -----------


def test_racha_abierta_al_final_del_archivo_queda_en_curso():
    alarmas = detectar(serie("23:20", [ALTA] * 8), regla_temperatura())
    assert resumen(alarmas) == [("temperatura_alta_sostenida", "EQ_01", "23:20", "00:00", 40, True)]


def test_equipo_que_deja_de_reportar_alto_no_queda_en_curso():
    # EQ_03 está alto hasta las 20:00 y no reporta más; EQ_01 reporta hasta las 23:55.
    lecturas = serie("19:25", [ALTA] * 8, equipo="EQ_03") + serie("19:25", [NORMAL] * 55, equipo="EQ_01")
    alarmas = detectar(lecturas, regla_temperatura())
    assert resumen(alarmas) == [("temperatura_alta_sostenida", "EQ_03", "19:25", "20:05", 40, False)]


# --- Decisión 6: sin reporte desde la primera lectura faltante ------------------


def test_diferencia_de_15_min_dos_faltantes_no_alarma():
    assert detectar(serie("09:00", [NORMAL, None, None, NORMAL]), regla_sin_reporte()) == []


def test_diferencia_de_20_min_tres_faltantes_alarma_con_15_min():
    alarmas = detectar(serie("09:00", [NORMAL, None, None, None, NORMAL]), regla_sin_reporte())
    assert resumen(alarmas) == [("equipo_sin_reporte", "EQ_01", "09:05", "09:20", 15, False)]
    assert alarmas[0].detalle["lecturas_faltantes"] == 3


def test_caso_eq_04_del_csv_real_09_05_30_min():
    alarmas = detectar(serie("09:00", [NORMAL] + [None] * 6 + [NORMAL], equipo="EQ_04"), regla_sin_reporte())
    assert resumen(alarmas) == [("equipo_sin_reporte", "EQ_04", "09:05", "09:35", 30, False)]


# --- Decisión 7: silencio final opcional ---------------------------------------


def test_silencio_final_no_se_reporta_por_defecto():
    lecturas = serie("20:00", [NORMAL], equipo="EQ_03") + serie("20:00", [NORMAL] * 48, equipo="EQ_01")
    assert detectar(lecturas, regla_sin_reporte()) == []


def test_silencio_final_con_incluir_final():
    # EQ_03 reporta a las 20:00 y no más; el archivo termina a las 23:55 (47 faltantes).
    lecturas = serie("20:00", [NORMAL], equipo="EQ_03") + serie("20:00", [NORMAL] * 48, equipo="EQ_01")
    alarmas = detectar(lecturas, regla_sin_reporte(incluir_final=True))
    assert resumen(alarmas) == [("equipo_sin_reporte", "EQ_03", "20:05", "00:00", 235, True)]


def test_silencio_final_de_2_faltantes_no_alarma():
    # EQ_03 reporta hasta 23:45; faltan 23:50 y 23:55 (como una diferencia de 15 min).
    lecturas = serie("23:45", [NORMAL], equipo="EQ_03") + serie("23:45", [NORMAL] * 3, equipo="EQ_01")
    assert detectar(lecturas, regla_sin_reporte(incluir_final=True)) == []


def test_silencio_final_de_3_faltantes_alarma_con_15_min():
    # EQ_03 reporta hasta 23:40; faltan 23:45, 23:50 y 23:55 (como una diferencia de 20 min).
    lecturas = serie("23:40", [NORMAL], equipo="EQ_03") + serie("23:40", [NORMAL] * 4, equipo="EQ_01")
    alarmas = detectar(lecturas, regla_sin_reporte(incluir_final=True))
    assert resumen(alarmas) == [("equipo_sin_reporte", "EQ_03", "23:45", "00:00", 15, True)]


# --- Motor: orden, reglas inactivas, datos desordenados, reglas nuevas ---------


def test_alarmas_ordenadas_por_inicio_y_equipo():
    lecturas = (serie("14:00", con_cierre([ALTA] * 7), equipo="EQ_02")
                + serie("14:00", con_cierre([ALTA] * 7), equipo="EQ_01")
                + serie("09:00", [NORMAL] + [None] * 3 + [NORMAL], equipo="EQ_05"))
    alarmas = detectar(lecturas, regla_temperatura(), regla_sin_reporte())
    assert [(a.inicio.strftime("%H:%M"), a.equipo_id) for a in alarmas] == [("09:05", "EQ_05"), ("14:00", "EQ_01"), ("14:00", "EQ_02")]


def test_regla_inactiva_no_se_evalua():
    from dataclasses import replace
    regla = replace(regla_temperatura(), activa=False)
    assert detectar(serie("14:00", con_cierre([ALTA] * 7)), regla) == []


def test_datos_desordenados_dan_el_mismo_resultado():
    lecturas = serie("14:00", con_cierre([ALTA] * 4 + [None] + [ALTA] * 3))
    en_orden = ejecutar({"EQ_01": lecturas}, [regla_temperatura()])
    desordenadas = ejecutar({"EQ_01": list(reversed(lecturas))}, [regla_temperatura()])
    assert en_orden == desordenadas and len(en_orden) == 1


def test_reglas_nuevas_solo_por_configuracion(tmp_path):
    # Los tres casos de «Cómo se agrega una regla» que no necesitan código nuevo.
    ruta = tmp_path / "reglas.yaml"
    ruta.write_text(textwrap.dedent("""
        intervalo_lectura_min: 5
        reglas:
          - id: temperatura_bajo_cero
            nombre: Temperatura bajo cero
            descripcion: Bajo 0 °C por más de 20 minutos.
            tipo: condicion_sostenida
            severidad: alta
            parametros: {campo: temperatura_c, operador: "<", valor: 0, duracion_min: 20, max_hueco_min: 15}
          - id: equipo_apagado
            nombre: Equipo apagado
            descripcion: Apagado por más de 60 minutos.
            tipo: condicion_sostenida
            severidad: media
            parametros: {campo: estado, operador: "==", valor: off, duracion_min: 60, max_hueco_min: 15}
          - id: temperatura_alta_encendido
            nombre: Temperatura alta con el equipo encendido
            descripcion: Sobre 8 °C por más de 30 minutos, solo encendido.
            tipo: condicion_sostenida
            severidad: alta
            parametros: {campo: temperatura_c, operador: ">", valor: 8, duracion_min: 30, max_hueco_min: 15, solo_si_estado: on}
    """), encoding="utf-8")
    reglas = cargar_reglas(ruta).reglas
    lecturas = (
        serie("02:00", con_cierre([-1.5] * 5), equipo="EQ_01")                           # 25 min bajo cero
        + serie("05:00", con_cierre([NORMAL] * 13), equipo="EQ_02", estados=["off"] * 13 + ["on"])  # 65 min apagado
        + serie("14:00", con_cierre([ALTA] * 7), equipo="EQ_03", estados=["off"] * 7 + ["on"])      # alto pero apagado
    )
    alarmas = detectar(lecturas, *reglas)
    assert resumen(alarmas) == [
        ("temperatura_bajo_cero", "EQ_01", "02:00", "02:25", 25, False),
        ("equipo_apagado", "EQ_02", "05:00", "06:05", 65, False),
    ]


# --- Cuadratura 4: el CSV real da exactamente lo anticipado en el perfil -------


def test_csv_real_da_las_2_alarmas_de_docs_perfil_datos():
    resultado = limpiar(extraer(CSV_REAL))
    alarmas = ejecutar(por_equipo(resultado.lecturas), cargar_reglas().reglas)
    assert resumen(alarmas) == [
        ("equipo_sin_reporte", "EQ_04", "09:05", "09:35", 30, False),
        ("temperatura_alta_sostenida", "EQ_02", "14:20", "15:05", 45, False),
    ]
