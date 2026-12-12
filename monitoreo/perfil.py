"""Perfil de calidad del CSV de lecturas.

Herramienta de diagnóstico de la Fase 1: no limpia ni corrige nada, solo
describe el archivo tal como viene para decidir el ETL y anticipar cuántas
alarmas debería encontrar el motor. No asume que el archivo esté limpio ni
ordenado.

Los umbrales de abajo son los del enunciado y solo sirven para anticipar
alarmas; el motor los leerá de config/reglas.yaml.

Semántica (decisiones 1 y 6 de CLAUDE.md): cada lectura vale su intervalo.
Temperatura alta: duración = (última − primera) + intervalo, contando huecos
de hasta BRECHA_MAX_MIN. Sin reporte: inicio = primera lectura faltante y
duración = tiempo sin datos = diferencia − intervalo.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

COLUMNAS_ESPERADAS = ["timestamp", "equipo_id", "temperatura_c", "estado"]
INTERVALO_NOMINAL_MIN = 5
UMBRAL_TEMPERATURA_C = 8.0
DURACION_ALARMA_MIN = 30
BRECHA_MAX_MIN = 15
RANGO_FISICO_C = (-40.0, 60.0)
FORMATOS_HORA = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M")


@dataclass
class Fila:
    n: int  # número de línea en el archivo (1 = encabezado)
    crudo: dict[str, str]
    ts: datetime | None
    temp: float | None
    estado: str


def _leer_hora(texto: str) -> datetime | None:
    for formato in FORMATOS_HORA:
        try:
            return datetime.strptime(texto.strip(), formato)
        except ValueError:
            continue
    return None


def _leer_temp(texto: str) -> float | None:
    try:
        return float(texto.strip().replace(",", "."))
    except ValueError:
        return None


def _min(td: timedelta) -> float:
    return td.total_seconds() / 60


def _fmt_min(m: float) -> str:
    return f"{m:g}"


def perfilar(archivo: Path) -> int:
    bruto = archivo.read_bytes()
    print(f"# Perfil de {archivo}")
    print(f"Bytes: {len(bruto)} · BOM UTF-8: {bruto.startswith(b'\xef\xbb\xbf')} · "
          f"CRLF: {b'\r\n' in bruto} · termina en salto: {bruto.endswith(b'\n')}")
    texto = bruto.decode("utf-8-sig")
    dialecto = csv.Sniffer().sniff(texto.splitlines()[0])
    print(f"Separador detectado: {dialecto.delimiter!r}")

    lector = csv.reader(texto.splitlines(), delimiter=dialecto.delimiter)
    encabezado = next(lector)
    print(f"Encabezado: {encabezado} · coincide con lo esperado: {encabezado == COLUMNAS_ESPERADAS}")

    filas: list[Fila] = []
    largo_raro: list[tuple[int, list[str]]] = []
    vacias: Counter[str] = Counter()
    hora_invalida: list[tuple[int, str]] = []
    temp_invalida: list[tuple[int, str]] = []
    coma_decimal = 0
    for n, valores in enumerate(lector, start=2):
        if len(valores) != len(encabezado):
            largo_raro.append((n, valores))
            continue
        crudo = dict(zip(encabezado, valores))
        for col, val in crudo.items():
            if val.strip() == "":
                vacias[col] += 1
        ts = _leer_hora(crudo["timestamp"])
        if ts is None:
            hora_invalida.append((n, crudo["timestamp"]))
        if "," in crudo["temperatura_c"]:
            coma_decimal += 1
        temp = _leer_temp(crudo["temperatura_c"])
        if temp is None:
            temp_invalida.append((n, crudo["temperatura_c"]))
        filas.append(Fila(n, crudo, ts, temp, crudo["estado"]))

    print(f"\n## Filas\nDatos (sin encabezado): {len(filas) + len(largo_raro)}")
    print(f"Con número de columnas distinto: {len(largo_raro)} {largo_raro[:5]}")
    print(f"Celdas vacías por columna: {dict(vacias) or 'ninguna'}")
    print(f"Hora ilegible: {len(hora_invalida)} {hora_invalida[:5]}")
    print(f"Temperatura no numérica: {len(temp_invalida)} {temp_invalida[:5]}")
    print(f"Temperatura con coma decimal: {coma_decimal}")
    print(f"Valores de estado (texto exacto): {dict(Counter(f.estado for f in filas))}")
    print(f"Valores de equipo_id: {dict(Counter(f.crudo['equipo_id'] for f in filas))}")
    segundos = Counter(f.ts.second for f in filas if f.ts)
    minutos_fuera = [f.n for f in filas if f.ts and f.ts.minute % INTERVALO_NOMINAL_MIN]
    print(f"Segundos distintos de 0: {sum(v for k, v in segundos.items() if k)} · "
          f"minutos fuera de la grilla de {INTERVALO_NOMINAL_MIN}: {len(minutos_fuera)} {minutos_fuera[:5]}")

    validas = [f for f in filas if f.ts and f.temp is not None]
    temps = [f.temp for f in validas]
    fuera_rango = [(f.n, f.temp) for f in validas if not RANGO_FISICO_C[0] <= f.temp <= RANGO_FISICO_C[1]]
    print(f"Temperatura mín/máx: {min(temps)} / {max(temps)} · fuera de {RANGO_FISICO_C}: {fuera_rango}")
    exactos = [(f.n, f.crudo["equipo_id"], f.crudo["timestamp"]) for f in validas if f.temp == UMBRAL_TEMPERATURA_C]
    print(f"Lecturas exactamente en {UMBRAL_TEMPERATURA_C} °C: {len(exactos)} {exactos[:10]}")

    # Duplicados
    por_clave: dict[tuple[str, datetime], list[Fila]] = defaultdict(list)
    for f in validas:
        por_clave[(f.crudo["equipo_id"], f.ts)].append(f)
    exactos_dup = conflictos = 0
    detalle_dup = []
    for clave, grupo in por_clave.items():
        if len(grupo) > 1:
            if len({(g.temp, g.estado) for g in grupo}) == 1:
                exactos_dup += len(grupo) - 1
            else:
                conflictos += 1
            detalle_dup.append((clave[0], str(clave[1]), [(g.n, g.crudo["temperatura_c"], g.estado) for g in grupo]))
    print(f"\n## Duplicados por (equipo_id, timestamp)\nExactos sobrantes: {exactos_dup} · claves en conflicto: {conflictos}")
    for d in detalle_dup[:20]:
        print(f"  {d}")

    # Orden en el archivo
    print("\n## Orden")
    global_desorden = sum(1 for a, b in zip(validas, validas[1:]) if b.ts < a.ts)
    print(f"Retrocesos de hora en el orden del archivo (todas las filas): {global_desorden}")

    rango_global = (min(f.ts for f in validas), max(f.ts for f in validas))
    print(f"Rango global: {rango_global[0]} → {rango_global[1]}")
    esperadas = int(_min(rango_global[1] - rango_global[0]) // INTERVALO_NOMINAL_MIN) + 1
    print(f"Lecturas esperadas por equipo en ese rango: {esperadas}")

    por_equipo: dict[str, list[Fila]] = defaultdict(list)
    for f in validas:
        por_equipo[f.crudo["equipo_id"]].append(f)

    print("\n## Por equipo")
    resumen_brechas: list[tuple[str, datetime, datetime, float]] = []
    resumen_rachas: list[dict] = []
    for equipo in sorted(por_equipo):
        lecturas = por_equipo[equipo]
        desorden = sum(1 for a, b in zip(lecturas, lecturas[1:]) if b.ts < a.ts)
        orden = sorted({f.ts: f for f in lecturas}.values(), key=lambda f: f.ts)
        estados = Counter(f.estado for f in lecturas)
        print(f"\n### {equipo}\nFilas: {len(lecturas)} · únicas por hora: {len(orden)} · esperadas: {esperadas} · "
              f"faltan: {esperadas - len(orden)} · retrocesos en archivo: {desorden}")
        print(f"Rango: {orden[0].ts} → {orden[-1].ts} · estados: {dict(estados)} · "
              f"temp mín/máx: {min(f.temp for f in orden)} / {max(f.temp for f in orden)}")

        difs = Counter(_min(b.ts - a.ts) for a, b in zip(orden, orden[1:]))
        print(f"Intervalos entre lecturas (min: veces): {dict(sorted(difs.items()))}")
        for a, b in zip(orden, orden[1:]):
            d = _min(b.ts - a.ts)
            if d > INTERVALO_NOMINAL_MIN:
                marca = "ALARMA sin reporte" if d > BRECHA_MAX_MIN else "hueco menor"
                print(f"  Brecha {a.ts} → {b.ts}: diferencia {_fmt_min(d)} min, "
                      f"{int(d // INTERVALO_NOMINAL_MIN) - 1} lecturas faltantes ({marca})")
                if d > BRECHA_MAX_MIN:
                    resumen_brechas.append((equipo, a.ts + timedelta(minutes=INTERVALO_NOMINAL_MIN), b.ts,
                                            d - INTERVALO_NOMINAL_MIN))
        if orden[-1].ts < rango_global[1]:
            print(f"  Deja de reportar antes del fin del archivo: última {orden[-1].ts} "
                  f"({_fmt_min(_min(rango_global[1] - orden[-1].ts))} min antes del final)")
        if orden[0].ts > rango_global[0]:
            print(f"  Empieza a reportar después del inicio del archivo: primera {orden[0].ts}")

        # Rachas sobre el umbral, sin cortar por huecos y cortando por huecos > BRECHA_MAX_MIN
        for corta in (False, True):
            rachas: list[list[Fila]] = []
            actual: list[Fila] = []
            for f in orden:
                cumple = f.temp > UMBRAL_TEMPERATURA_C
                hueco = actual and _min(f.ts - actual[-1].ts) > BRECHA_MAX_MIN
                if cumple and actual and (not corta or not hueco):
                    actual.append(f)
                elif cumple:
                    if actual:
                        rachas.append(actual)
                    actual = [f]
                else:
                    if actual:
                        rachas.append(actual)
                    actual = []
            if actual:
                rachas.append(actual)
            etiqueta = "cortando huecos >15" if corta else "sin cortar por huecos"
            for r in rachas:
                dur = _min(r[-1].ts - r[0].ts) + INTERVALO_NOMINAL_MIN
                huecos = [(_fmt_min(_min(b.ts - a.ts))) for a, b in zip(r, r[1:]) if _min(b.ts - a.ts) > INTERVALO_NOMINAL_MIN]
                abierta = r[-1] is orden[-1]
                alarma = dur > DURACION_ALARMA_MIN
                if corta:
                    resumen_rachas.append({"equipo": equipo, "inicio": r[0].ts, "fin": r[-1].ts, "dur": dur,
                                           "n": len(r), "alarma": alarma, "abierta": abierta,
                                           "estados": dict(Counter(x.estado for x in r))})
                if dur >= DURACION_ALARMA_MIN - INTERVALO_NOMINAL_MIN or not corta:
                    print(f"  Racha >{UMBRAL_TEMPERATURA_C:g} °C [{etiqueta}] {r[0].ts} → {r[-1].ts}: "
                          f"{len(r)} lecturas, duración {_fmt_min(dur)} min, máx {max(x.temp for x in r)} °C, "
                          f"estados {dict(Counter(x.estado for x in r))}, huecos internos {huecos or 'no'}"
                          f"{', ABIERTA al final' if abierta else ''}{' → ALARMA' if alarma else ''}")

    print("\n## Alarmas anticipadas (decisiones actuales de CLAUDE.md)")
    alarmas_temp = [r for r in resumen_rachas if r["alarma"]]
    print(f"Temperatura alta sostenida (> {UMBRAL_TEMPERATURA_C:g} °C, > {DURACION_ALARMA_MIN} min, "
          f"corte por huecos > {BRECHA_MAX_MIN}): {len(alarmas_temp)}")
    for r in alarmas_temp:
        print(f"  {r['equipo']} | {r['inicio']} → {r['fin']} | {_fmt_min(r['dur'])} min | {r['n']} lecturas | "
              f"estados {r['estados']}{' | EN CURSO' if r['abierta'] else ''}")
    print(f"Equipo sin reporte (> {BRECHA_MAX_MIN} min): {len(resumen_brechas)}")
    for equipo, a, b, d in resumen_brechas:
        print(f"  {equipo} | sin datos desde {a} (vuelve {b}) | {_fmt_min(d)} min")
    return 0
