"""Operadores de comparación permitidos en reglas.yaml (lista cerrada, nunca eval)."""

from __future__ import annotations

import operator
from typing import Any, Callable, Literal

Operador = Literal[">", ">=", "<", "<=", "==", "!="]
OperadorDuracion = Literal[">", ">="]

OPERADORES: dict[str, Callable[[Any, Any], bool]] = {
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
    "==": operator.eq,
    "!=": operator.ne,
}
