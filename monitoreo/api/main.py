"""API del panel.

Al iniciar corre el proceso completo (el mismo de `python -m monitoreo detectar`)
y después solo lee SQLite y la configuración. `POST /api/procesar` lo vuelve a
correr, así una regla agregada en vivo aparece sin reiniciar el servidor.
Documentación automática en /docs.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import asynccontextmanager, closing
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from monitoreo.api import textos
from monitoreo.config import RUTA_EQUIPOS, RUTA_REGLAS, Configuracion, ErrorConfiguracion, cargar_equipos, nombre_equipo
from monitoreo.db import repositorio as repo
from monitoreo.etl.extraer import ErrorDatos
from monitoreo.motor.modelos import Alarma, Regla
from monitoreo.proceso import DIR_SALIDA, RAIZ, procesar
from monitoreo.salida.consola import tabla

CSV_POR_DEFECTO = RAIZ / "data" / "lecturas_24h.csv"
DIR_WEB = RAIZ / "web"
VENTANA_GRAFICO = timedelta(hours=2)  # «últimas 2 horas» del enunciado (decisión 8)
SEVERIDAD = {"alta": 0, "media": 1, "baja": 2}


@dataclass
class Estado:
    archivo: Path
    ruta_reglas: Path
    ruta_db: Path | str
    dir_salida: Path
    ruta_equipos: Path
    configuracion: Configuracion | None = None
    equipos: dict[str, str] = field(default_factory=dict)
    error: str | None = None


def crear_app(
    archivo: Path = CSV_POR_DEFECTO,
    ruta_reglas: Path = RUTA_REGLAS,
    ruta_db: Path | str = repo.RUTA_DB,
    dir_salida: Path = DIR_SALIDA,
    ruta_equipos: Path = RUTA_EQUIPOS,
    dir_web: Path = DIR_WEB,
) -> FastAPI:
    estado = Estado(archivo, ruta_reglas, ruta_db, dir_salida, ruta_equipos)

    def correr_proceso() -> int:
        """Corre el proceso; si falla, conserva los datos anteriores y guarda el error."""
        resultado = procesar(estado.archivo, estado.ruta_reglas, estado.ruta_db, estado.dir_salida)
        estado.configuracion = resultado.configuracion
        estado.equipos = cargar_equipos(estado.ruta_equipos)
        estado.error = None
        return resultado.ejecucion_id

    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI):
        try:
            correr_proceso()
        except (ErrorConfiguracion, ErrorDatos) as e:
            estado.error = str(e)
        yield

    app = FastAPI(
        title="Monitoreo de refrigeración",
        description="Estado de los equipos, lecturas y alarmas detectadas con reglas configurables.",
        version="0.1.0",
        lifespan=ciclo_de_vida,
    )
    app.state.monitoreo = estado

    # --- utilidades internas -------------------------------------------------

    def listo() -> Configuracion:
        if estado.configuracion is None:
            raise HTTPException(503, detail=estado.error or "Los datos todavía no se procesaron.")
        return estado.configuracion

    def conexion() -> closing[sqlite3.Connection]:
        return closing(repo.conectar(estado.ruta_db))

    def reglas_por_id() -> dict[str, Regla]:
        return {r.id: r for r in listo().reglas}

    def nombre(codigo: str) -> str:
        return nombre_equipo(codigo, estado.equipos)

    def a_alarma(fila: sqlite3.Row) -> Alarma:
        return Alarma(
            regla_id=fila["regla_id"], tipo=fila["tipo"], equipo_id=fila["equipo_id"],
            inicio=datetime.fromisoformat(fila["inicio"]), fin=datetime.fromisoformat(fila["fin"]),
            duracion_min=fila["duracion_min"], en_curso=bool(fila["en_curso"]),
            detalle=json.loads(fila["detalle"] or "{}"),
        )

    def alarma_json(fila: sqlite3.Row) -> dict[str, Any]:
        a, reglas = a_alarma(fila), reglas_por_id()
        regla = reglas.get(a.regla_id)
        return {
            "id": fila["id"],
            "equipo_id": a.equipo_id,
            "nombre_equipo": nombre(a.equipo_id),
            "tipo_alarma": a.regla_id,
            "tipo": a.tipo,
            "nombre_regla": regla.nombre if regla else a.regla_id,
            "severidad": regla.severidad if regla else None,
            "inicio": a.inicio.isoformat(),
            "fin": a.fin.isoformat(),
            "hora_inicio": textos.hora(a.inicio),
            "hora_fin": textos.hora(a.fin),
            "duracion_min": a.duracion_min,
            "duracion_texto": textos.duracion(a.duracion_min),
            "en_curso": a.en_curso,
            "frase": textos.frase_alarma(regla, nombre(a.equipo_id), a.inicio, a.fin, a.duracion_min, a.en_curso),
            "detalle": a.detalle,
        }

    def situaciones(con: sqlite3.Connection) -> list[dict[str, Any]]:
        """Situación actual de cada equipo, con las reglas del prototipo aprobado."""
        config, reglas = listo(), reglas_por_id()
        _, fin_datos_txt = repo.rango_lecturas(con)
        fin_datos = datetime.fromisoformat(fin_datos_txt) if fin_datos_txt else None
        todas = [a_alarma(f) for f in repo.alarmas(con)]
        brechas = [r.parametros.brecha_max_min for r in config.reglas if r.activa and r.tipo == "sin_reporte"]
        intervalo = timedelta(minutes=config.intervalo_lectura_min)

        resultado = []
        for fila in repo.ultimo_estado(con):
            codigo, ultima = fila["equipo_id"], datetime.fromisoformat(fila["ts"])
            propias = [a for a in todas if a.equipo_id == codigo]
            en_curso = sorted((a for a in propias if a.en_curso),
                              key=lambda a: SEVERIDAD.get(reglas[a.regla_id].severidad if a.regla_id in reglas else "baja", 3))
            silencio = (fin_datos + intervalo - ultima).total_seconds() / 60 if fin_datos else 0
            ahora = None
            if en_curso:
                a = en_curso[0]
                regla = reglas.get(a.regla_id)
                situacion = "sin_reporte" if a.tipo == "sin_reporte" else "alarma"
                etiqueta = "Sin reporte" if situacion == "sin_reporte" else (regla.nombre if regla else a.regla_id)
                detalle = (f"Sin lecturas desde las {textos.hora(ultima)}" if situacion == "sin_reporte"
                           else f"{textos.mayuscula(textos.condicion(regla)) if regla else 'En alarma'} desde las "
                                f"{textos.hora(a.inicio)} ({textos.duracion(a.duracion_min)})")
                ahora = textos.frase_alarma(regla, nombre(codigo), a.inicio, a.fin, a.duracion_min, True)
            elif brechas and silencio > min(brechas):
                situacion, etiqueta = "sin_reporte", "Sin reporte"
                detalle = f"Sin lecturas desde las {textos.hora(ultima)}"
                ahora = f"{nombre(codigo)} no envía lecturas desde las {textos.hora(ultima)}"
            else:
                situacion, etiqueta = ("apagado", "Apagado") if fila["estado"] == "off" else ("normal", "Normal")
                if not propias:
                    detalle = "Sin alarmas hoy"
                elif len(propias) == 1:
                    detalle = f"1 alarma hoy a las {textos.hora(propias[0].inicio)}, ya cerrada"
                else:
                    detalle = f"{len(propias)} alarmas hoy, ya cerradas"
            resultado.append({
                "equipo_id": codigo,
                "nombre": nombre(codigo),
                "ultima_lectura": ultima.isoformat(),
                "hora": textos.hora(ultima),
                "temperatura_c": fila["temperatura_c"],
                "temperatura_texto": textos.temperatura(fila["temperatura_c"]),
                "estado": fila["estado"],
                "estado_texto": textos.estado(fila["estado"]),
                "situacion": situacion,
                "situacion_texto": etiqueta,
                "detalle": detalle,
                "ahora": ahora,
                "alarmas_del_dia": len(propias),
            })
        return resultado

    def resumen() -> dict[str, Any]:
        config = listo()
        with conexion() as con:
            ejecucion = repo.ultima_ejecucion(con)
            desde, hasta = repo.rango_lecturas(con)
            equipos = situaciones(con)
            todas = [a_alarma(f) for f in repo.alarmas(con)]
        atencion = [e for e in equipos if e["ahora"]]
        n = len(equipos)
        if atencion:
            titulo = "1 equipo necesita atención ahora" if len(atencion) == 1 else f"{len(atencion)} equipos necesitan atención ahora"
            otros = n - len(atencion)
            texto = ". ".join(e["ahora"] for e in atencion) + f". Los otros {otros} equipos funcionan con normalidad ahora."
        else:
            titulo = f"Los {n} equipos funcionan con normalidad"
            texto = ("Hoy no se detectaron alarmas." if not todas else
                     f"Hoy se detectaron {len(todas)} alarma{'s' if len(todas) != 1 else ''} y "
                     f"{'todas están cerradas' if len(todas) != 1 else 'ya está cerrada'}.")
        por_tipo: dict[str, int] = {}
        for a in todas:
            por_tipo[a.regla_id] = por_tipo.get(a.regla_id, 0) + 1
        con_alarma = len({a.equipo_id for a in todas})
        d, h = (datetime.fromisoformat(desde), datetime.fromisoformat(hasta)) if desde else (None, None)
        return {
            "archivo": ejecucion["archivo"] if ejecucion else None,
            "procesado": ejecucion["iniciada"] if ejecucion else None,
            "version_reglas": config.version,
            "desde": desde,
            "hasta": hasta,
            "rango_texto": f"{d:%d-%m-%Y}, de {textos.hora(d)} a {textos.hora(h)}" if d else None,
            "ultima_lectura_texto": textos.hora(h) if h else None,
            "zona_horaria": "Hora local del archivo, sin conversión de zona horaria",
            "veredicto": {"nivel": "atencion" if atencion else "normal", "titulo": titulo, "texto": texto},
            "cifras": [
                {"etiqueta": "Alarmas en el día", "valor": str(len(todas))},
                {"etiqueta": "Equipos con alguna alarma", "valor": f"{con_alarma} de {n}"},
                {"etiqueta": "Tiempo total en alarma", "valor": textos.duracion(sum(a.duracion_min for a in todas))},
            ],
            "conteos": {
                "lecturas": ejecucion["filas_validas"] if ejecucion else 0,
                "filas_leidas": ejecucion["filas_leidas"] if ejecucion else 0,
                "rechazadas": ejecucion["filas_rechazadas"] if ejecucion else 0,
                "equipos": n,
                "alarmas": len(todas),
                "alarmas_por_tipo": por_tipo,
            },
        }

    # --- endpoints -------------------------------------------------------------

    @app.get("/api/resumen", summary="Veredicto en una frase, cifras del día y rango horario del archivo")
    def get_resumen() -> dict[str, Any]:
        return resumen()

    @app.get("/api/equipos", summary="Último estado de cada equipo y su situación en lenguaje claro")
    def get_equipos() -> list[dict[str, Any]]:
        listo()
        with conexion() as con:
            return situaciones(con)

    @app.get("/api/lecturas", summary="Lecturas de un equipo; por defecto, las últimas 2 horas del archivo")
    def get_lecturas(
        equipo: str = Query(..., description="Código del equipo, por ejemplo EQ_02"),
        desde: datetime | None = Query(None, description="Hora inicial (ISO 8601); por defecto, 2 horas antes de la última lectura"),
        hasta: datetime | None = Query(None, description="Hora final (ISO 8601); por defecto, la última lectura del archivo"),
    ) -> dict[str, Any]:
        config = listo()
        with conexion() as con:
            codigos = [f["equipo_id"] for f in repo.ultimo_estado(con)]
            if equipo not in codigos:
                raise HTTPException(404, detail=f"No hay lecturas del equipo '{equipo}'. Equipos disponibles: {', '.join(codigos)}.")
            _, fin_txt = repo.rango_lecturas(con)
            fin = hasta or datetime.fromisoformat(fin_txt)
            inicio = desde or fin - VENTANA_GRAFICO
            filas = repo.lecturas_de(con, equipo, inicio.isoformat(), fin.isoformat())
            en_ventana = [a_alarma(f) for f in repo.alarmas(con, equipo_id=equipo)]
        en_ventana = [a for a in en_ventana if a.inicio <= fin and a.fin >= inicio]
        intervalo = config.intervalo_lectura_min
        lecturas = [{"ts": f["ts"], "hora": textos.hora(datetime.fromisoformat(f["ts"])), "temperatura_c": f["temperatura_c"],
                     "estado": f["estado"]} for f in filas]
        huecos = []
        for a, b in zip(lecturas, lecturas[1:]):
            ta, tb = datetime.fromisoformat(a["ts"]), datetime.fromisoformat(b["ts"])
            if (tb - ta) > timedelta(minutes=intervalo):
                huecos.append({"desde": (ta + timedelta(minutes=intervalo)).isoformat(), "hasta": b["ts"],
                               "lecturas_faltantes": int((tb - ta).total_seconds() // 60 // intervalo) - 1})
        n = len(en_ventana)
        ultima = datetime.fromisoformat(lecturas[-1]["ts"]) if lecturas else None
        # En la vista actual (sin «hasta»), un equipo que dejó de reportar se dice primero (igual en web/app.js).
        if hasta is None and n == 0 and ultima is not None and fin - ultima > timedelta(minutes=intervalo):
            titulo = f"{nombre(equipo)} no envía lecturas desde las {textos.hora(ultima)}"
        else:
            titulo = (f"{nombre(equipo)} no tuvo alarmas entre las {textos.hora(inicio)} y las {textos.hora(fin)}" if n == 0 else
                      f"{nombre(equipo)} tuvo {n} alarma{'s' if n != 1 else ''} entre las {textos.hora(inicio)} y las {textos.hora(fin)}")
        return {
            "equipo_id": equipo,
            "nombre": nombre(equipo),
            "desde": inicio.isoformat(),
            "hasta": fin.isoformat(),
            "intervalo_lectura_min": intervalo,
            "titulo": titulo,
            "lecturas": lecturas,
            "huecos": huecos,
            "alarmas": [{"tipo_alarma": a.regla_id, "inicio": a.inicio.isoformat(), "fin": a.fin.isoformat(),
                         "en_curso": a.en_curso} for a in en_ventana],
        }

    @app.get("/api/alarmas", summary="Alarmas detectadas con inicio, fin, duración, si siguen activas y una frase")
    def get_alarmas(
        tipo: str | None = Query(None, description="Id de la regla, por ejemplo temperatura_alta_sostenida"),
        equipo: str | None = Query(None, description="Código del equipo, por ejemplo EQ_02"),
    ) -> dict[str, Any]:
        listo()
        with conexion() as con:
            filas = repo.alarmas(con, tipo, equipo)
            todas = repo.alarmas(con)
        por_tipo: dict[str, int] = {}
        for f in todas:
            por_tipo[f["regla_id"]] = por_tipo.get(f["regla_id"], 0) + 1
        return {
            "total": len(filas),
            "por_tipo": por_tipo,
            "alarmas": [alarma_json(f) for f in filas],
            "consola": tabla([a_alarma(f) for f in filas]),
        }

    @app.get("/api/reglas", summary="Reglas que vigilan los equipos, con su resumen y cómo están escritas")
    def get_reglas() -> list[dict[str, Any]]:
        config = listo()
        salida = []
        for r in config.reglas:
            parametros = r.parametros.model_dump(exclude_none=True)
            bloque = {"id": r.id, "nombre": r.nombre, "descripcion": r.descripcion, "tipo": r.tipo,
                      "severidad": r.severidad, "activa": r.activa, "parametros": parametros}
            salida.append({**bloque, "chips": textos.chips_regla(r),
                           "yaml": yaml.safe_dump([bloque], allow_unicode=True, sort_keys=False)})
        return salida

    @app.post("/api/procesar", summary="Vuelve a leer el CSV y las reglas, y detecta de nuevo")
    def post_procesar() -> JSONResponse:
        try:
            ejecucion_id = correr_proceso()
        except (ErrorConfiguracion, ErrorDatos) as e:
            # Los datos anteriores siguen disponibles; el panel muestra el error.
            return JSONResponse(status_code=400, content={"detail": str(e), "datos_anteriores": estado.configuracion is not None})
        return JSONResponse({"ejecucion_id": ejecucion_id, **resumen()})

    if (dir_web / "index.html").is_file():
        app.mount("/", StaticFiles(directory=dir_web, html=True), name="panel")
    else:
        @app.get("/", include_in_schema=False)
        def inicio() -> dict[str, str]:
            return {"mensaje": "API de monitoreo funcionando. El panel se agrega en la Fase 4.", "documentacion": "/docs"}

    return app


app = crear_app()
