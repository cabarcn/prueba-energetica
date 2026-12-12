"""Tipo `sin_reporte`: un equipo pasa más de N minutos sin enviar lecturas.

Semántica (decisiones 6 y 7 de CLAUDE.md): hay alarma si la diferencia entre
dos lecturas seguidas es mayor que `brecha_max_min` (con lecturas cada 5 min,
3 faltantes o más). Inicio = primera lectura que faltó; fin = la lectura que
vuelve; duración = tiempo sin datos (lecturas faltantes × intervalo). Con
`incluir_final`, el silencio hasta el final del archivo se trata como si la
siguiente lectura llegara justo después de la última hora del archivo.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from pydantic import BaseModel, ConfigDict, Field

from monitoreo.motor.modelos import Alarma, Contexto, Lectura, Regla
from monitoreo.motor.motor import minutos
from monitoreo.motor.registro import registrar_tipo


@registrar_tipo("sin_reporte")
class SinReporte:
    class Parametros(BaseModel):
        model_config = ConfigDict(extra="forbid")

        brecha_max_min: int = Field(gt=0)
        incluir_final: bool = False

    def evaluar(
        self, lecturas: list[Lectura], parametros: BaseModel, regla: Regla, contexto: Contexto
    ) -> list[Alarma]:
        p: SinReporte.Parametros = parametros  # type: ignore[assignment]
        intervalo = timedelta(minutes=regla.intervalo_lectura_min)

        def alarma(anterior: Lectura, siguiente: datetime, en_curso: bool) -> Alarma | None:
            if minutos(anterior.ts, siguiente) <= p.brecha_max_min:
                return None
            inicio = anterior.ts + intervalo
            duracion = minutos(inicio, siguiente)
            return Alarma(
                regla_id=regla.id,
                tipo=regla.tipo,
                equipo_id=anterior.equipo_id,
                inicio=inicio,
                fin=siguiente,
                duracion_min=duracion,
                en_curso=en_curso,
                detalle={
                    "ultima_lectura": anterior.ts.isoformat(),
                    "lecturas_faltantes": duracion // regla.intervalo_lectura_min,
                },
            )

        candidatas = [alarma(a, b.ts, False) for a, b in zip(lecturas, lecturas[1:])]
        if p.incluir_final and lecturas and lecturas[-1].ts < contexto.fin_datos:
            candidatas.append(alarma(lecturas[-1], contexto.fin_datos + intervalo, True))
        return [a for a in candidatas if a is not None]
