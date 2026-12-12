"""Textos en lenguaje claro para el panel (formato es-CL), sin términos técnicos.

Funciones puras: reciben datos ya calculados por el motor y los convierten en
frases. Si se agrega una regla nueva, sus frases salen de sus parámetros.
"""

from __future__ import annotations

from datetime import datetime

from monitoreo.motor.modelos import Regla

PALABRAS_OPERADOR = {">": "sobre", ">=": "en o sobre", "<": "bajo", "<=": "en o bajo", "==": "en", "!=": "distinto de"}
PALABRAS_DURACION = {">": "más de", ">=": "al menos"}
ESTADOS = {"on": "Encendido", "off": "Apagado"}


def hora(ts: datetime) -> str:
    return ts.strftime("%H:%M")


def temperatura(valor: float) -> str:
    return f"{valor:.1f}".replace(".", ",") + " °C"


def numero(valor: float) -> str:
    return f"{valor:g}".replace(".", ",")


def duracion(minutos: int) -> str:
    horas, resto = divmod(int(minutos), 60)
    if horas and resto:
        return f"{horas} h {resto} min"
    return f"{horas} h" if horas else f"{resto} min"


def mayuscula(texto: str) -> str:
    """Primera letra en mayúscula sin tocar el resto (capitalize() cambiaría «°C» por «°c»)."""
    return texto[:1].upper() + texto[1:]


def estado(valor: str) -> str:
    return ESTADOS.get(valor, valor)


def condicion(regla: Regla) -> str:
    """«sobre 8 °C», «bajo 0 °C», «apagado»…, según los parámetros de la regla."""
    p = regla.parametros
    if regla.tipo != "condicion_sostenida":
        return regla.nombre.lower()
    if p.campo == "estado":
        valor = estado(str(p.valor)).lower()
        return valor if p.operador == "==" else f"no {valor}"
    return f"{PALABRAS_OPERADOR[p.operador]} {numero(float(p.valor))} °C"


def frase_alarma(regla: Regla | None, nombre_equipo: str, inicio: datetime, fin: datetime, minutos: int, en_curso: bool) -> str:
    """Una oración por alarma, como en el prototipo aprobado."""
    if regla is not None and regla.tipo == "sin_reporte":
        if en_curso:
            return f"{nombre_equipo} no envía lecturas desde las {hora(inicio)} ({duracion(minutos)})"
        return f"{nombre_equipo} no envió lecturas durante {duracion(minutos)}, de {hora(inicio)} a {hora(fin)}"
    que = condicion(regla) if regla is not None else "en alarma"
    if en_curso:
        return f"{nombre_equipo} lleva {duracion(minutos)} {que}, desde las {hora(inicio)}"
    return f"{nombre_equipo} estuvo {duracion(minutos)} {que}, de {hora(inicio)} a {hora(fin)}"


def chips_regla(regla: Regla) -> list[str]:
    """Resumen de una regla en pocas palabras, para la sección «Reglas que vigilan los equipos»."""
    p = regla.parametros
    if regla.tipo == "condicion_sostenida":
        sujeto = "Estado" if p.campo == "estado" else "Temperatura"
        chips = [f"{sujeto}: {condicion(regla)}",
                 f"Duración: {PALABRAS_DURACION[p.operador_duracion]} {duracion(p.duracion_min)}"]
        if p.solo_si_estado:
            chips.append(f"Solo con el equipo {estado(p.solo_si_estado).lower()}")
        return chips
    if regla.tipo == "sin_reporte":
        chips = [f"Sin lecturas: más de {duracion(p.brecha_max_min)}"]
        if p.incluir_final:
            chips.append("Incluye el silencio al final del día")
        return chips
    return [f"Tipo: {regla.tipo}"]
