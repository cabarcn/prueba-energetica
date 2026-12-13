"""Punto de entrada: python -m monitoreo <comando>.

Comandos:
  perfilar <archivo>   perfil de calidad del CSV (Fase 1)
  detectar <archivo>   entregable 1: imprime una línea por alarma
  servir               entregable 2: API y panel en http://localhost:8000

`detectar` escribe las alarmas en la salida estándar con el formato pedido y
el resumen de calidad en la salida de errores, así
`python -m monitoreo detectar data/lecturas_24h.csv > alarmas.txt` guarda solo
la tabla de alarmas.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from monitoreo.config import RUTA_REGLAS, ErrorConfiguracion
from monitoreo.db.repositorio import RUTA_DB
from monitoreo.etl.extraer import ErrorDatos


def _ruta_corta(ruta: Path) -> str:
    """Ruta relativa a la carpeta actual, para no mostrar rutas personales en pantalla."""
    try:
        return str(ruta.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return ruta.name


def _detectar(args: argparse.Namespace) -> int:
    from monitoreo.proceso import DIR_SALIDA, procesar
    from monitoreo.salida.consola import tabla

    try:
        r = procesar(args.archivo, args.reglas, args.db, args.salida or DIR_SALIDA)
    except (ErrorConfiguracion, ErrorDatos) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    lineas = tabla(r.alarmas)
    print("\n".join(lineas))
    sys.stdout.flush()  # la tabla siempre antes que el resumen

    # Cuadratura 5: el mismo número de alarmas en los cuatro destinos.
    with r.ruta_csv.open(encoding="utf-8", newline="") as f:
        en_csv = sum(1 for _ in csv.reader(f)) - 1
    en_json = len(json.loads(r.ruta_json.read_text(encoding="utf-8"))["alarmas"])
    conteos = {"consola": len(lineas) - 1, "alarmas.csv": en_csv, "alarmas.json": en_json, "base de datos": r.alarmas_en_base}
    cuadra_salida = len(set(conteos.values())) == 1

    err = sys.stderr
    print("", file=err)
    print(f"Resumen de {r.archivo.name} (reglas versión {r.configuracion.version}):", file=err)
    for linea in r.limpieza.resumen():
        print(f"  {linea}", file=err)
    por_regla: dict[str, int] = {}
    for a in r.alarmas:
        por_regla[a.regla_id] = por_regla.get(a.regla_id, 0) + 1
    print(f"  Alarmas: {len(r.alarmas)}" + "".join(f" · {k}: {v}" for k, v in sorted(por_regla.items())), file=err)
    print("  Alarmas en cada destino: " + " · ".join(f"{k} {v}" for k, v in conteos.items())
          + f" · {'cuadra' if cuadra_salida else 'NO CUADRA'}", file=err)
    print(f"  Archivos: {_ruta_corta(r.ruta_csv)} · {_ruta_corta(r.ruta_json)}", file=err)

    if not (r.limpieza.cuadra and cuadra_salida):
        print("Error: una cuadratura no cuadra; revisa el resumen antes de usar estos resultados.", file=err)
        return 2
    return 0


def _salida_utf8() -> None:
    """Escribe en UTF-8 aunque la salida vaya a un archivo o a Git Bash en Windows (cp1252 no tiene «→»)."""
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure") and (flujo.encoding or "").lower().replace("-", "") != "utf8":
            flujo.reconfigure(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m monitoreo", description="Monitoreo de equipos de refrigeración")
    sub = parser.add_subparsers(dest="comando", required=True)

    p_perfil = sub.add_parser("perfilar", help="Perfil de calidad del CSV de lecturas")
    p_perfil.add_argument("archivo", type=Path)

    p_detectar = sub.add_parser("detectar", help="Detecta alarmas e imprime una línea por alarma")
    p_detectar.add_argument("archivo", type=Path, help="CSV de lecturas, por ejemplo data/lecturas_24h.csv")
    p_detectar.add_argument("--reglas", type=Path, default=RUTA_REGLAS, help="archivo de reglas (por defecto config/reglas.yaml)")
    p_detectar.add_argument("--db", type=Path, default=RUTA_DB, help="base SQLite (por defecto data/monitoreo.db)")
    p_detectar.add_argument("--salida", type=Path, default=None, help="carpeta de salida (por defecto salida/)")

    p_servir = sub.add_parser("servir", help="Inicia la API y el panel en http://localhost:8000")
    p_servir.add_argument("--puerto", type=int, default=8000)
    p_servir.add_argument("--host", default="127.0.0.1", help="por defecto solo este equipo (127.0.0.1)")

    args = parser.parse_args(argv)
    _salida_utf8()

    if args.comando == "perfilar":
        from monitoreo.perfil import perfilar

        return perfilar(args.archivo)
    if args.comando == "detectar":
        return _detectar(args)
    if args.comando == "servir":
        import uvicorn

        from monitoreo.api.main import app

        print(f"Panel: http://localhost:{args.puerto}  ·  Documentación de la API: http://localhost:{args.puerto}/docs")
        uvicorn.run(app, host=args.host, port=args.puerto, log_level="warning")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
