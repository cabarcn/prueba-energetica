"""Modelos del dominio: lectura, regla y alarma."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

Estado = Literal["on", "off"]
Severidad = Literal["alta", "media", "baja"]


@dataclass(frozen=True, slots=True)
class Lectura:
    """Una lectura limpia de un equipo (hora local tal como viene en el CSV)."""

    equipo_id: str
    ts: datetime
    temperatura_c: float
    estado: Estado


@dataclass(frozen=True, slots=True)
class Regla:
    """Una regla ya validada.

    `parametros` es la instancia de la clase `Parametros` de su tipo.
    `intervalo_lectura_min` viene de la configuración global (cada lectura
    representa ese intervalo; decisiones 1 y 6 de CLAUDE.md).
    """

    id: str
    nombre: str
    descripcion: str
    tipo: str
    severidad: Severidad
    activa: bool
    parametros: BaseModel
    intervalo_lectura_min: int


@dataclass(frozen=True, slots=True)
class Contexto:
    """Datos del archivo completo que un tipo de regla puede necesitar.

    `fin_datos` es la última hora del archivo: una alarma está «en curso» solo
    si llega hasta ella (decisión 5), y sirve para el silencio final (decisión 7).
    """

    fin_datos: datetime


@dataclass(frozen=True, slots=True)
class Alarma:
    """Una alarma detectada. `tipo_alarma` en la salida es `regla_id`."""

    regla_id: str
    tipo: str
    equipo_id: str
    inicio: datetime
    fin: datetime
    duracion_min: int
    en_curso: bool = False
    detalle: dict[str, Any] = field(default_factory=dict)
