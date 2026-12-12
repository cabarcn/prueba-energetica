"""Carga y valida config/reglas.yaml y config/equipos.yaml.

Si la configuración tiene un error, el programa se detiene con un mensaje que
nombra la regla (o el equipo) y el campo, y dice cómo corregirlo.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from monitoreo.motor.modelos import Regla, Severidad
from monitoreo.motor.registro import cargar_tipos

RAIZ = Path(__file__).resolve().parent.parent
RUTA_REGLAS = RAIZ / "config" / "reglas.yaml"
RUTA_EQUIPOS = RAIZ / "config" / "equipos.yaml"


class ErrorConfiguracion(Exception):
    """Error en un archivo de configuración, con un mensaje listo para mostrar."""


@dataclass(frozen=True, slots=True)
class Configuracion:
    intervalo_lectura_min: int
    reglas: list[Regla]
    version: str  # hash corto de reglas.yaml, se guarda en cada ejecución


class _ReglaArchivo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    nombre: str = Field(min_length=1)
    descripcion: str = Field(min_length=1)
    tipo: str = Field(min_length=1)
    severidad: Severidad
    activa: bool = True
    parametros: dict[str, Any]


class _ArchivoReglas(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intervalo_lectura_min: int = Field(gt=0)
    reglas: list[dict[str, Any]] = Field(min_length=1)


class _ArchivoEquipos(BaseModel):
    model_config = ConfigDict(extra="forbid")

    equipos: dict[str, str] = Field(min_length=1)

    @field_validator("equipos")
    @classmethod
    def _nombres_no_vacios(cls, v: dict[str, str]) -> dict[str, str]:
        vacios = [codigo for codigo, nombre in v.items() if not str(nombre).strip()]
        if vacios:
            raise ValueError(f"el nombre no puede estar vacío para: {', '.join(vacios)}")
        return v


def _leer_yaml(ruta: Path) -> Any:
    if not ruta.is_file():
        raise ErrorConfiguracion(f"No se encontró el archivo de configuración {ruta}.")
    try:
        return yaml.safe_load(ruta.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        marca = getattr(e, "problem_mark", None)
        donde = f" (línea {marca.line + 1}, columna {marca.column + 1})" if marca else ""
        raise ErrorConfiguracion(f"{ruta.name} no es un YAML válido{donde}: revisa la sangría y los dos puntos.") from e


def _describir(error: ValidationError, prefijo: str = "") -> str:
    partes = []
    for e in error.errors():
        campo = prefijo + ".".join(str(x) for x in e["loc"])
        campo = campo.rstrip(".") or "(archivo completo)"
        mensaje = e["msg"].removeprefix("Value error, ")
        if e["type"] == "missing":
            mensaje = "falta este campo"
        elif e["type"] == "extra_forbidden":
            mensaje = "campo desconocido; revisa si está mal escrito"
        elif e["type"] in ("literal_error", "enum"):
            mensaje = "debe ser " + mensaje.removeprefix("Input should be ").replace(" or ", " o ")
        elif e["type"] in ("int_parsing", "int_type", "float_parsing", "int_from_float"):
            mensaje = "debe ser un número entero"
        elif e["type"] == "greater_than":
            mensaje = f"debe ser mayor que {e['ctx']['gt']}"
        elif e["type"] in ("string_pattern_mismatch",):
            mensaje = "solo minúsculas, números y guion bajo, empezando por una letra"
        partes.append(f"campo '{campo}': {mensaje}")
    return "; ".join(partes)


def cargar_reglas(ruta: Path = RUTA_REGLAS) -> Configuracion:
    """Lee reglas.yaml, valida cada regla contra su tipo y devuelve la configuración."""
    bruto = _leer_yaml(ruta)
    if not isinstance(bruto, dict):
        raise ErrorConfiguracion(f"{ruta.name} debe tener las claves 'intervalo_lectura_min' y 'reglas'.")
    try:
        archivo = _ArchivoReglas.model_validate(bruto)
    except ValidationError as e:
        raise ErrorConfiguracion(f"{ruta.name}: {_describir(e)}") from e

    tipos = cargar_tipos()
    reglas: list[Regla] = []
    vistos: set[str] = set()
    for n, regla_bruta in enumerate(archivo.reglas, start=1):
        nombre = f"Regla '{regla_bruta.get('id')}'" if regla_bruta.get("id") else f"Regla n° {n}"
        try:
            r = _ReglaArchivo.model_validate(regla_bruta)
        except ValidationError as e:
            raise ErrorConfiguracion(f"{nombre}: {_describir(e)}") from e
        if r.id in vistos:
            raise ErrorConfiguracion(f"{nombre}: campo 'id' repetido; cada regla necesita un id distinto.")
        vistos.add(r.id)
        if r.tipo not in tipos:
            disponibles = ", ".join(sorted(tipos)) or "ninguno"
            raise ErrorConfiguracion(
                f"{nombre}: campo 'tipo': '{r.tipo}' no existe. Tipos disponibles: {disponibles}."
            )
        try:
            parametros = tipos[r.tipo].Parametros.model_validate(r.parametros)
        except ValidationError as e:
            raise ErrorConfiguracion(f"{nombre}: {_describir(e, 'parametros.')}") from e
        reglas.append(
            Regla(
                id=r.id,
                nombre=r.nombre,
                descripcion=r.descripcion,
                tipo=r.tipo,
                severidad=r.severidad,
                activa=r.activa,
                parametros=parametros,
                intervalo_lectura_min=archivo.intervalo_lectura_min,
            )
        )

    version = hashlib.sha256(ruta.read_bytes()).hexdigest()[:12]
    return Configuracion(archivo.intervalo_lectura_min, reglas, version)


def cargar_equipos(ruta: Path = RUTA_EQUIPOS) -> dict[str, str]:
    """Lee equipos.yaml: código del CSV → nombre que ve la persona en el panel."""
    bruto = _leer_yaml(ruta)
    try:
        return _ArchivoEquipos.model_validate(bruto).equipos
    except ValidationError as e:
        raise ErrorConfiguracion(f"{ruta.name}: {_describir(e)}") from e


def nombre_equipo(codigo: str, equipos: dict[str, str]) -> str:
    """Nombre para el panel; si el equipo no está en equipos.yaml, se muestra su código."""
    return equipos.get(codigo, codigo)
