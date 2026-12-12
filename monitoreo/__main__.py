"""Punto de entrada: python -m monitoreo <comando>."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m monitoreo")
    sub = parser.add_subparsers(dest="comando", required=True)

    p_perfil = sub.add_parser("perfilar", help="Perfil de calidad del CSV de lecturas")
    p_perfil.add_argument("archivo", type=Path)

    args = parser.parse_args(argv)

    if args.comando == "perfilar":
        from monitoreo.perfil import perfilar

        return perfilar(args.archivo)
    return 1


if __name__ == "__main__":
    sys.exit(main())
