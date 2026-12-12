"""Tipo `condicion_sostenida`: un campo cumple una condición durante más de N minutos.

Cubre temperatura alta, temperatura baja y equipo apagado por mucho tiempo.

Semántica (decisiones 1 a 5 de CLAUDE.md): cada lectura vale
`intervalo_lectura_min`. Una racha son lecturas seguidas que cumplen; un hueco
de hasta `max_hueco_min` se cuenta dentro de la racha y uno mayor la corta.
Inicio = primera lectura que cumple; fin = última que cumple + intervalo;
duración = fin − inicio. En curso si la racha llega a la última hora del archivo.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator

from monitoreo.motor.modelos import Alarma, Contexto, Estado, Lectura, Regla
from monitoreo.motor.motor import minutos
from monitoreo.motor.operadores import OPERADORES, Operador, OperadorDuracion
from monitoreo.motor.registro import registrar_tipo


@registrar_tipo("condicion_sostenida")
class CondicionSostenida:
    class Parametros(BaseModel):
        model_config = ConfigDict(extra="forbid")

        campo: Literal["temperatura_c", "estado"]
        operador: Operador
        valor: float | str
        duracion_min: int = Field(gt=0)
        operador_duracion: OperadorDuracion = ">"
        max_hueco_min: int = Field(gt=0)
        solo_si_estado: Estado | None = None

        @field_validator("solo_si_estado", mode="before")
        @classmethod
        def _estado_sin_comillas(cls, v: Any) -> Any:
            # En YAML, `on` y `off` sin comillas se leen como verdadero y falso.
            return {True: "on", False: "off"}.get(v, v) if isinstance(v, bool) else v

        @field_validator("valor", mode="before")
        @classmethod
        def _valor_sin_comillas(cls, v: Any, info: ValidationInfo) -> Any:
            if isinstance(v, bool):
                if info.data.get("campo") == "estado":
                    return "on" if v else "off"
                raise ValueError("valor no puede ser verdadero/falso; usa un número")
            return v

        @model_validator(mode="after")
        def _valor_segun_campo(self) -> "CondicionSostenida.Parametros":
            if self.campo == "temperatura_c" and not isinstance(self.valor, (int, float)):
                raise ValueError(f"con campo temperatura_c, valor debe ser un número (vino {self.valor!r})")
            if self.campo == "estado":
                if self.valor not in ("on", "off"):
                    raise ValueError(f"con campo estado, valor debe ser 'on' u 'off' (vino {self.valor!r})")
                if self.operador not in ("==", "!="):
                    raise ValueError(f"con campo estado, operador debe ser '==' o '!=' (vino {self.operador!r})")
            return self

    def evaluar(
        self, lecturas: list[Lectura], parametros: BaseModel, regla: Regla, contexto: Contexto
    ) -> list[Alarma]:
        p: CondicionSostenida.Parametros = parametros  # type: ignore[assignment]
        intervalo = timedelta(minutes=regla.intervalo_lectura_min)
        comparar = OPERADORES[p.operador]
        dura_lo_suficiente = OPERADORES[p.operador_duracion]

        def cumple(lectura: Lectura) -> bool:
            if p.solo_si_estado is not None and lectura.estado != p.solo_si_estado:
                return False
            return comparar(getattr(lectura, p.campo), p.valor)

        rachas: list[list[Lectura]] = []
        actual: list[Lectura] = []
        for lectura in lecturas:
            if not cumple(lectura):
                if actual:
                    rachas.append(actual)
                actual = []
                continue
            if actual and minutos(actual[-1].ts, lectura.ts) > p.max_hueco_min:
                rachas.append(actual)
                actual = []
            actual.append(lectura)
        if actual:
            rachas.append(actual)

        alarmas = []
        for racha in rachas:
            inicio, fin = racha[0].ts, racha[-1].ts + intervalo
            duracion = minutos(inicio, fin)
            if not dura_lo_suficiente(duracion, p.duracion_min):
                continue
            detalle: dict[str, Any] = {"lecturas": len(racha), "condicion": f"{p.campo} {p.operador} {p.valor}"}
            if p.campo == "temperatura_c":
                valores = [l.temperatura_c for l in racha]
                detalle |= {"valor_max": max(valores), "valor_min": min(valores)}
            alarmas.append(
                Alarma(
                    regla_id=regla.id,
                    tipo=regla.tipo,
                    equipo_id=racha[0].equipo_id,
                    inicio=inicio,
                    fin=fin,
                    duracion_min=duracion,
                    en_curso=racha[-1].ts >= contexto.fin_datos,
                    detalle=detalle,
                )
            )
        return alarmas
