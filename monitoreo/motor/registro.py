"""Registro de tipos de regla.

Cada tipo vive en su propio archivo dentro de `monitoreo/motor/tipos/`, se
registra con `@registrar_tipo("nombre")` y declara una clase interna
`Parametros` (pydantic) que valida sus parámetros del YAML. Agregar un tipo
nuevo no toca el motor.
"""

from __future__ import annotations

from typing import ClassVar, Protocol

from pydantic import BaseModel

from monitoreo.motor.modelos import Alarma, Contexto, Lectura, Regla


class TipoRegla(Protocol):
    Parametros: ClassVar[type[BaseModel]]

    def evaluar(
        self, lecturas: list[Lectura], parametros: BaseModel, regla: Regla, contexto: Contexto
    ) -> list[Alarma]: ...


TIPOS: dict[str, type[TipoRegla]] = {}


def registrar_tipo(nombre: str):
    """Decorador que agrega una clase de tipo de regla al registro."""

    def decorar(clase: type[TipoRegla]) -> type[TipoRegla]:
        if nombre in TIPOS:
            raise ValueError(f"El tipo de regla '{nombre}' ya está registrado por {TIPOS[nombre].__name__}.")
        if not hasattr(clase, "Parametros"):
            raise TypeError(f"El tipo de regla '{nombre}' debe declarar una clase interna Parametros.")
        TIPOS[nombre] = clase
        return clase

    return decorar


def cargar_tipos() -> dict[str, type[TipoRegla]]:
    """Importa todos los módulos de `motor/tipos/` para que se registren."""
    import importlib
    import pkgutil

    from monitoreo.motor import tipos

    for modulo in pkgutil.iter_modules(tipos.__path__):
        importlib.import_module(f"{tipos.__name__}.{modulo.name}")
    return TIPOS
