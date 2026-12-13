"""Línea de comandos: los reportes se pueden guardar en un archivo en cualquier sistema."""
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CSV_REAL = RAIZ / "data" / "lecturas_24h.csv"


def correr(*args: str) -> subprocess.CompletedProcess:
    # Simula Windows con la salida redirigida: sin UTF-8 forzado y con una codificación que no tiene «→».
    entorno = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    entorno.update(PYTHONIOENCODING="cp1252", PYTHONUTF8="0")
    return subprocess.run([sys.executable, "-m", "monitoreo", *args], capture_output=True, env=entorno, cwd=RAIZ)


def test_perfilar_con_salida_redirigida_no_se_cae():
    r = correr("perfilar", str(CSV_REAL))
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    texto = r.stdout.decode("utf-8")
    assert "EQ_04" in texto and "→" in texto


def test_detectar_con_salida_redirigida_imprime_el_formato_pedido(tmp_path):
    r = correr("detectar", str(CSV_REAL), "--db", str(tmp_path / "m.db"), "--salida", str(tmp_path / "s"))
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    assert r.stdout.decode("utf-8").splitlines()[0].startswith("equipo_id | tipo_alarma")
