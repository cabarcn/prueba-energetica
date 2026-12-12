"""Validar y transformar: funciones puras, sin archivos ni base de datos.

Cada fila termina en una de tres salidas, y ninguna se descarta en silencio:
lectura válida, rechazo con su motivo, o duplicado exacto descartado (contado).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from monitoreo.etl.extraer import COLUMNAS, FilaCruda
from monitoreo.motor.modelos import Estado, Lectura

# Rango físico plausible para un equipo de refrigeración (no es una regla de alarma).
TEMPERATURA_MIN_C = -40.0
TEMPERATURA_MAX_C = 60.0

FORMATOS_HORA = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M")

# Formatos aceptados (CLAUDE.md, «Datos y ETL»); se comparan sin mayúsculas ni espacios.
# Cualquier otro texto se rechaza como «estado desconocido»: el programa no adivina.
ESTADOS: dict[str, Estado] = {
    **dict.fromkeys(("on", "1", "true", "encendido"), "on"),
    **dict.fromkeys(("off", "0", "false", "apagado"), "off"),
}


@dataclass(frozen=True, slots=True)
class Rechazo:
    fila: int
    motivo: str
    contenido: str


@dataclass(slots=True)
class ResultadoLimpieza:
    filas_leidas: int
    lecturas: list[Lectura]  # ordenadas por (equipo_id, ts), sin duplicados
    rechazos: list[Rechazo]
    duplicados_exactos: int
    normalizaciones: dict[str, int] = field(default_factory=dict)

    @property
    def cuadra(self) -> bool:
        """Cuadratura 2: leídas = válidas + rechazadas + duplicadas descartadas."""
        return self.filas_leidas == len(self.lecturas) + len(self.rechazos) + self.duplicados_exactos

    def resumen(self) -> list[str]:
        lineas = [
            f"Filas leídas: {self.filas_leidas}",
            f"Lecturas válidas: {len(self.lecturas)}",
            f"Filas rechazadas: {len(self.rechazos)}",
            f"Duplicados exactos descartados: {self.duplicados_exactos}",
        ]
        for motivo, n in sorted(self._motivos().items()):
            lineas.append(f"  · {motivo}: {n}")
        for que, n in sorted(self.normalizaciones.items()):
            lineas.append(f"Normalizado {que}: {n}")
        lineas.append(f"Cuadratura (leídas = válidas + rechazadas + duplicadas): {'cuadra' if self.cuadra else 'NO CUADRA'}")
        return lineas

    def _motivos(self) -> dict[str, int]:
        conteo: dict[str, int] = {}
        for r in self.rechazos:
            clave = r.motivo.split(":")[0]
            conteo[clave] = conteo.get(clave, 0) + 1
        return conteo


def leer_hora(texto: str) -> datetime | None:
    for formato in FORMATOS_HORA:
        try:
            return datetime.strptime(texto.strip(), formato)
        except ValueError:
            continue
    return None


def validar_fila(fila: FilaCruda) -> Lectura | Rechazo:
    """Convierte una fila cruda en lectura o en rechazo con un motivo claro."""
    if fila.valores is None:
        return Rechazo(fila.n, "número de columnas distinto al encabezado", fila.contenido)
    v = {c: fila.valores[c].strip() for c in COLUMNAS}
    vacias = [c for c in COLUMNAS if not v[c]]
    if vacias:
        return Rechazo(fila.n, f"columna vacía: {', '.join(vacias)}", fila.contenido)

    ts = leer_hora(v["timestamp"])
    if ts is None:
        return Rechazo(fila.n, f"hora inválida: {v['timestamp']!r}", fila.contenido)

    try:
        temperatura = float(v["temperatura_c"].replace(",", "."))
    except ValueError:
        return Rechazo(fila.n, f"temperatura no numérica: {v['temperatura_c']!r}", fila.contenido)
    if not TEMPERATURA_MIN_C <= temperatura <= TEMPERATURA_MAX_C:
        return Rechazo(
            fila.n,
            f"temperatura fuera de rango ({TEMPERATURA_MIN_C:g} a {TEMPERATURA_MAX_C:g} °C): {temperatura:g}",
            fila.contenido,
        )

    estado = ESTADOS.get(v["estado"].lower())
    if estado is None:
        return Rechazo(fila.n, f"estado desconocido: {v['estado']!r}", fila.contenido)

    return Lectura(equipo_id=v["equipo_id"], ts=ts, temperatura_c=temperatura, estado=estado)


def limpiar(filas: list[FilaCruda]) -> ResultadoLimpieza:
    """Valida, resuelve duplicados por (equipo_id, ts) y ordena por equipo y hora.

    Duplicado exacto: se conserva uno y se cuenta. Misma clave con valores
    distintos: se conserva el primero y el otro va a rechazos como conflicto.
    """
    rechazos: list[Rechazo] = []
    normalizaciones: dict[str, int] = {}
    por_clave: dict[tuple[str, datetime], tuple[int, Lectura]] = {}
    duplicados = 0

    for fila in filas:
        resultado = validar_fila(fila)
        if isinstance(resultado, Rechazo):
            rechazos.append(resultado)
            continue
        assert fila.valores is not None
        if "," in fila.valores["temperatura_c"]:
            normalizaciones["coma decimal"] = normalizaciones.get("coma decimal", 0) + 1
        if fila.valores["estado"].strip() != resultado.estado:
            normalizaciones["estado"] = normalizaciones.get("estado", 0) + 1

        clave = (resultado.equipo_id, resultado.ts)
        if clave not in por_clave:
            por_clave[clave] = (fila.n, resultado)
        elif por_clave[clave][1] == resultado:
            duplicados += 1
        else:
            primera = por_clave[clave][0]
            rechazos.append(
                Rechazo(
                    fila.n,
                    f"conflicto: misma hora y equipo que la fila {primera} con otros valores; se conservó la fila {primera}",
                    fila.contenido,
                )
            )

    lecturas = sorted((l for _, l in por_clave.values()), key=lambda l: (l.equipo_id, l.ts))
    return ResultadoLimpieza(len(filas), lecturas, rechazos, duplicados, normalizaciones)


def por_equipo(lecturas: list[Lectura]) -> dict[str, list[Lectura]]:
    """Agrupa lecturas ya ordenadas por equipo, conservando el orden por hora."""
    grupos: dict[str, list[Lectura]] = {}
    for l in lecturas:
        grupos.setdefault(l.equipo_id, []).append(l)
    return grupos
