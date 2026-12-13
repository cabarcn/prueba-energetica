"""Panel web: reglas de estilo que se pueden revisar sin navegador."""
import re
from pathlib import Path

ESTILOS = Path(__file__).resolve().parents[1] / "web" / "estilos.css"
# Situaciones que la API pone como clase en la etiqueta de cada equipo (`situacion <valor>`).
SITUACIONES = ("normal", "alarma", "sin_reporte", "apagado")


def sujetos_de_selectores(css: str) -> list[str]:
    """Último compuesto de cada selector: el elemento al que la regla le da estilo."""
    sin_comentarios = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    sujetos = []
    for selectores in re.findall(r"([^{}]+)\{", sin_comentarios):
        if selectores.strip().startswith("@"):
            continue
        for selector in selectores.split(","):
            partes = re.split(r"[\s>+~]+", selector.strip())
            if partes and partes[-1]:
                sujetos.append(partes[-1])
    return sujetos


def test_una_clase_de_situacion_no_le_da_estilo_a_otros_elementos():
    # Antes, la lista de alarmas usaba «.alarma» y estiraba la etiqueta de un equipo en alarma.
    sujetos = sujetos_de_selectores(ESTILOS.read_text(encoding="utf-8"))
    sueltas = [s for s in sujetos if s.lstrip(".") in SITUACIONES]
    assert sueltas == [], f"Reglas que afectan a cualquier elemento con la clase de una situación: {sueltas}"
