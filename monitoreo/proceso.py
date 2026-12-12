"""Proceso completo: CSV → limpieza → detección → SQLite y archivos de salida.

Lo usan el comando `detectar` y, en la Fase 3, la API (al iniciar y en
`POST /api/procesar`), así ambos dan siempre el mismo resultado.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from monitoreo.config import RUTA_REGLAS, Configuracion, cargar_reglas
from monitoreo.db.repositorio import RUTA_DB, conectar, contar
from monitoreo.etl.cargar import cargar
from monitoreo.etl.extraer import extraer
from monitoreo.etl.validar import ResultadoLimpieza, limpiar, por_equipo
from monitoreo.motor.modelos import Alarma
from monitoreo.motor.motor import ejecutar
from monitoreo.salida.archivos import escribir_csv, escribir_json

RAIZ = Path(__file__).resolve().parent.parent
DIR_SALIDA = RAIZ / "salida"


@dataclass(slots=True)
class ResultadoProceso:
    archivo: Path
    configuracion: Configuracion
    limpieza: ResultadoLimpieza
    alarmas: list[Alarma]
    ejecucion_id: int
    alarmas_en_base: int
    ruta_csv: Path
    ruta_json: Path


def procesar(
    archivo: Path,
    ruta_reglas: Path = RUTA_REGLAS,
    ruta_db: Path | str = RUTA_DB,
    dir_salida: Path = DIR_SALIDA,
) -> ResultadoProceso:
    """Corre todo el proceso. Lanza ErrorConfiguracion o ErrorDatos si algo impide seguir."""
    configuracion = cargar_reglas(ruta_reglas)  # primero: si las reglas están mal, no se toca la base
    limpieza = limpiar(extraer(archivo))
    alarmas = ejecutar(por_equipo(limpieza.lecturas), configuracion.reglas)

    conexion = conectar(ruta_db)
    try:
        ejecucion_id = cargar(conexion, limpieza, archivo, configuracion.version, alarmas)
        alarmas_en_base = contar(conexion, "alarmas")
    finally:
        conexion.close()

    nombres = {r.id: r for r in configuracion.reglas}
    ruta_csv = escribir_csv(alarmas, dir_salida / "alarmas.csv")
    ruta_json = escribir_json(alarmas, nombres, dir_salida / "alarmas.json", archivo, configuracion.version)
    return ResultadoProceso(archivo, configuracion, limpieza, alarmas, ejecucion_id, alarmas_en_base, ruta_csv, ruta_json)
