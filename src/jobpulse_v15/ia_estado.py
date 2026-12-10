# -*- coding: utf-8 -*-
"""Estado del enriquecimiento IA — parte del flujo para determinar éxito/fallo.

Uso (flujo/UI):
    antes = snapshot_enriquecimiento()
    r = await pase_completo()
    despues = snapshot_enriquecimiento()
    veredicto = evaluar_ia(antes, despues, r)   # -> {"estado": ...}

Estados posibles:
    ``completado``  progresó y no quedan huecos recuperables críticos
    ``parcial``     progresó pero quedan huecos (no es fallo)
    ``atascado``    no progresó habiendo trabajo pendiente  -> FALLO
    ``fallido``     ``pase_completo`` devolvió ``error``    -> FALLO
    ``sin_trabajo`` nada que enriquecer (BD limpia o todo lleno)

El criterio de "progresó" es la suma de campos llenados entre dos snapshots,
por eso ``pase_completo`` devuelve stats pero NUNCA se fía solo: la BD manda.
"""
from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from jobpulse_v15 import idiomas, ubicaciones_cr
from jobpulse_v15.salario import (
    es_salario_de_relleno as _es_salario_de_relleno,
    predicado_sql_hueco as _predicado_sql_salario,
    registrar_funciones as _registrar_funciones,
)

BD = Path(__file__).resolve().parents[2] / "data" / "jobpulse_v15.db"

# Campos que el pase CRÍTICO debe llenar (city/region/work_mode/date_published)
CRITICOS = {
    "city": "city IS NULL OR TRIM(COALESCE(city,''))=''",
    "region": "region IS NULL OR TRIM(COALESCE(region,''))=''",
    "work_mode": "work_mode IS NULL OR work_mode='unknown'",
    "date_published": "date_published IS NULL",
}
# Campos del pase COMPLETO (secundarios)
#
# `languages` cuenta como hueco si esta VACIO **o si no contiene ningun
# idioma real**: un campo lleno de lenguajes de programacion ("Python",
# "Java") o de lugares ("grecia", "costa rica") no es un dato de idioma
# (el motor lo ignora en silencio). Medido 2026-12-09: 3 avisos con
# `languages` contaminado quedaban sin requisito de idioma para siempre.
#
# La comparacion la hace la funcion `ES_IDIOMA` (registrada en la conexion),
# que llama a la MISMA funcion canonica que el Python
# (`idiomas.nombre_idioma_a_variante`): asi el SQL y el extractor no pueden
# discrepar sobre que es un idioma (ANE escribe "español" con acento; la
# variante canonica es "espanol").
SECUNDARIOS = {
    "employment_type": "employment_type IS NULL OR TRIM(COALESCE(employment_type,''))=''",
    "skills": "skills IS NULL OR skills='' OR skills='[]'",
    "languages": (
        "languages IS NULL OR languages='' OR languages='{}' "
        "OR NOT EXISTS ("
        "  SELECT 1 FROM json_each(jobs.languages) AS je "
        "  WHERE ES_IDIOMA(je.key)"
        ")"
    ),
    # El salario sigue pendiente si no se extrajo Y el texto DECLARA uno.
    # La regla es la MISMA que usa el extractor (jobpulse_v15.salario): antes
    # solo miraba `salary_raw`, que las APIs de empleo casi nunca traen
    # (0 de 354 avisos) -> el panel daba 0 pendientes y el prompt nunca
    # disparaba, aunque 14 avisos declararan su compensacion.
    "salary": _predicado_sql_salario(),
}
# Descripción basura: la IA no puede extraer nada de eso (no es fallo de la IA)
BASURA = "LENGTH(COALESCE(description_raw,'')) < 200"
_MIN_DESCRIPCION = 200

# Señales de que el TEXTO sí trae el dato (aunque el modelo no lo haya sacado).
# Son deliberadamente conservadoras: marcan "sin dato" lo que la fuente no
# publica, no lo que el modelo no supo leer.
_RE_FECHA = re.compile(
    r"\b(?:19|20)\d{2}-\d{2}-\d{2}\b"
    r"|\b\d{1,2}\s+de\s+[a-záéíóúñ]+\s+de\s+(?:19|20)\d{2}\b"
    r"|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
    r"\s+\d{1,2},?\s+(?:19|20)\d{2}\b",
    re.IGNORECASE,
)
_RE_EMPLEO = re.compile(
    r"\b(?:full[-\s]?time|part[-\s]?time|contract|internship|freelance"
    r"|tiempo\s+completo|medio\s+tiempo|contrato|pasant[ií]a)\b",
    re.IGNORECASE,
)
_RE_CEFR = re.compile(r"\b[ABC][12]\b")


def _texto(fila: Mapping[str, Any], *campos: str) -> str:
    return " ".join(str(fila.get(campo) or "") for campo in campos)


def _es_basura(fila: Mapping[str, Any]) -> bool:
    return len(str(fila.get("description_raw") or "")) < _MIN_DESCRIPCION


def _sin_dato(campo: str, fila: Mapping[str, Any]) -> bool:
    """True si el hueco NO se puede llenar con el texto del aviso.

    El contador anterior solo excluía descripciones basura y por eso daba
    546 críticos "recuperables" aunque 307 fueran avisos que no declaran la
    modalidad y 146 ubicaciones sin cantón. Aquí se separa lo que la FUENTE
    no publica de lo que el modelo todavía no ha sacado.
    """
    if _es_basura(fila):
        return True
    if campo == "city":
        return not ubicaciones_cr.nombra_canton(fila.get("location_raw"))
    if campo == "region":
        return not (
            ubicaciones_cr.provincias_posibles(fila.get("location_raw"))
            or ubicaciones_cr.provincias_posibles(fila.get("city"))
        )
    if campo == "work_mode":
        # La regla determinista es la única declaración inequívoca: si no
        # aparece, el "unknown" del modelo es correcto (la fuente no la dice).
        from jobpulse_v15.ia_enrichment import work_mode_por_patrones

        return work_mode_por_patrones(
            fila.get("description_raw"),
            fila.get("requirements_raw"),
            fila.get("title"),
        ) is None
    if campo == "date_published":
        return not _RE_FECHA.search(
            _texto(fila, "description_raw", "requirements_raw", "title")
        )
    if campo == "employment_type":
        return not _RE_EMPLEO.search(
            _texto(fila, "description_raw", "requirements_raw", "title")
        )
    if campo == "languages":
        return not _RE_CEFR.search(
            _texto(fila, "description_raw", "requirements_raw")
        )
    if campo == "salary":
        # El salario de RELLENO ("₡1 - ₡1" de ANE) no es un dato: es un
        # marcador. La regla vive en `salario.es_salario_de_relleno` (fuente
        # unica) y la usa TAMBIEN el extractor: asi el contador no puede
        # decir "sin dato" mientras el extractor guarda basura.
        return _es_salario_de_relleno(fila.get("salary_raw"))
    return False


def _es_idioma_sql(nombre: Any) -> int:
    """Implementacion de la funcion SQLite ES_IDIOMA(nombre).

    1 si el nombre es un idioma RECONOCIDO por la taxonomia (la MISMA
    funcion canonica que usa el Python: ``idiomas.nombre_idioma_a_variante``).
    Sirve para que el predicado SQL de ``languages`` y el extractor no puedan
    discrepar: ANE escribe "español" con acento y la variante canonica es
    "espanol"; comparar las claves en crudo marcaria 693 avisos como huecos.
    """
    if nombre is None:
        return 0
    return 1 if idiomas.nombre_idioma_a_variante(str(nombre)) else 0


def _connect(bd: Path | None = None) -> sqlite3.Connection:
    ruta = Path(bd) if bd is not None else BD
    con = sqlite3.connect(str(ruta))
    con.row_factory = sqlite3.Row
    # RE(patron, texto): el MISMO regex que usa el extractor de salario, para
    # que el panel y el extractor no puedan discrepar sobre que avisos
    # declaran su compensacion.
    _registrar_funciones(con)
    # ES_IDIOMA(nombre): la MISMA regla canonica de idioma que el Python.
    con.create_function("ES_IDIOMA", 1, _es_idioma_sql, deterministic=True)
    return con


_COLUMNAS_HUECOS = (
    "job_id, title, city, region, location_raw, work_mode, date_published, "
    "employment_type, skills, languages, salary_min, salary_raw, "
    "description_raw, requirements_raw"
)


def snapshot_enriquecimiento(bd: Path | None = None) -> Dict[str, Any]:
    """Estado de los huecos de la BD en este momento.

    Devuelve ``huecos`` (todos los pendientes), ``huecos_recuperables``
    (los que el TEXTO del aviso puede llenar) y ``huecos_sin_dato`` (lo que
    la fuente no publica: país/remoto sin cantón, modalidad no declarada,
    etc.). El veredicto de la IA usa los recuperables: un hueco sin dato no
    es un fallo del pase.

    ``bd`` permite medir OTRA base (la UI v2 lo usa para medir la BD que
    tiene abierta); por defecto, la del proyecto.
    """
    ruta = Path(bd) if bd is not None else BD
    if not ruta.exists():
        return {
            "existe_bd": False,
            "total": 0,
            "huecos": {},
            "huecos_recuperables": {},
            "huecos_sin_dato": {},
        }

    con = _connect(ruta)
    try:
        total = int(con.execute("SELECT COUNT(*) FROM jobs").fetchone()[0])
        analizados = int(
            con.execute("SELECT COUNT(*) FROM job_analysis").fetchone()[0]
        )
        requisitos = int(
            con.execute("SELECT COUNT(*) FROM job_requirements").fetchone()[0]
        )

        huecos: Dict[str, int] = {}
        huecos_rec: Dict[str, int] = {}
        huecos_sin: Dict[str, int] = {}
        for nombre, where in {**CRITICOS, **SECUNDARIOS}.items():
            filas = [
                dict(fila)
                for fila in con.execute(
                    f"SELECT {_COLUMNAS_HUECOS} FROM jobs WHERE {where}"
                ).fetchall()
            ]
            huecos[nombre] = len(filas)
            recuperables = sum(1 for fila in filas if not _sin_dato(nombre, fila))
            huecos_rec[nombre] = recuperables
            huecos_sin[nombre] = len(filas) - recuperables

        fam_cr = {k: huecos[k] for k in CRITICOS}
        fam_sec = {k: huecos[k] for k in SECUNDARIOS}
        return {
            "existe_bd": True,
            "ts": time.time(),
            "total": total,
            "analizados": analizados,
            "requisitos": requisitos,
            "huecos": huecos,                       # todos los jobs
            "huecos_recuperables": huecos_rec,      # el TEXTO trae el dato
            "huecos_sin_dato": huecos_sin,          # la fuente no lo publica
            "huecos_criticos": sum(fam_cr.values()),
            "huecos_secundarios": sum(fam_sec.values()),
            "criticos_pendientes_rec": sum(huecos_rec[k] for k in CRITICOS),
            "secundarios_pendientes_rec": sum(huecos_rec[k] for k in SECUNDARIOS),
            "sin_dato_criticos": sum(huecos_sin[k] for k in CRITICOS),
            "sin_dato_secundarios": sum(huecos_sin[k] for k in SECUNDARIOS),
        }
    finally:
        con.close()


def avance(antes: Mapping[str, Any], despues: Mapping[str, Any]) -> Dict[str, int]:
    """Campos llenados entre dos snapshots (positivo = progresó)."""
    if not antes.get("existe_bd") or not despues.get("existe_bd"):
        return {"campos_llenados": 0, "por_campo": {}}

    por_campo: Dict[str, int] = {}
    for campo in set(antes.get("huecos", {})) | set(despues.get("huecos", {})):
        delta = antes.get("huecos", {}).get(campo, 0) - despues.get("huecos", {}).get(campo, 0)
        if delta > 0:  # solo campos que se LLENARON; una regresión no es avance
            por_campo[campo] = delta
    return {
        "campos_llenados": sum(por_campo.values()),
        "jobs_nuevos": max(0, despues.get("total", 0) - antes.get("total", 0)),
        "por_campo": por_campo,
    }


def evaluar_ia(
    antes: Mapping[str, Any],
    despues: Mapping[str, Any],
    resultado: Optional[Mapping[str, Any]],
    *,
    umbral_progreso: int = 1,
) -> Dict[str, Any]:
    """Determina si el enriquecimiento tuvo éxito, a partir de la BD.

    ``resultado`` es lo que devolvió ``pase_completo()`` (o ``None`` si no
    corrió). La BD es la fuente de verdad: ``resultado`` solo aporta el
    ``error`` explícito y las stats de ciclos.
    """
    resultado = dict(resultado or {})
    av = avance(antes, despues)

    if "error" in resultado:
        estado = "fallido"
        motivo = str(resultado["error"])
    elif not despues.get("existe_bd") or despues.get("total", 0) == 0:
        estado = "sin_trabajo"
        motivo = "No hay jobs en la BD (el scrape no trajo nada)."
    elif av["campos_llenados"] < umbral_progreso:
        pend = despues.get("criticos_pendientes_rec", 0) + despues.get(
            "secundarios_pendientes_rec", 0
        )
        if pend == 0:
            estado = "completado"
            motivo = "No quedaban huecos recuperables; nada que enriquecer."
        else:
            estado = "atascado"
            motivo = (
                f"Sin progreso ({av['campos_llenados']} campos) con "
                f"{pend} huecos recuperables pendientes."
            )
    elif despues.get("criticos_pendientes_rec", 0) == 0:
        estado = "completado"
        motivo = (
            f"Críticos completos; {av['campos_llenados']} campos llenados "
            f"(quedan {despues.get('secundarios_pendientes_rec', 0)} secundarios)."
        )
    else:
        estado = "parcial"
        motivo = (
            f"{av['campos_llenados']} campos llenados pero quedan "
            f"{despues.get('criticos_pendientes_rec', 0)} críticos recuperables."
        )

    return {
        "estado": estado,
        "ok": estado in ("completado", "parcial", "sin_trabajo"),
        "motivo": motivo,
        "avance": av,
        "antes": dict(antes),
        "despues": dict(despues),
        "stats_ia": {
            "ciclos": resultado.get("ciclos"),
            "completo": resultado.get("completo"),
            "error": resultado.get("error"),
        },
    }


def resumen_linea(v: Mapping[str, Any]) -> str:
    """Una línea legible para log/consola."""
    d = v.get("despues", {})
    av = v.get("avance", {})
    icono = {
        "completado": "OK",
        "parcial": "PARCIAL",
        "atascado": "FALLO",
        "fallido": "FALLO",
        "sin_trabajo": "VACIO",
    }.get(v.get("estado", "?"), "?")
    return (
        f"[{icono}] {v.get('estado')}: {v.get('motivo')} "
        f"| jobs={d.get('total', 0)} llenados={av.get('campos_llenados', 0)} "
        f"| críticos_pend={d.get('criticos_pendientes_rec', 0)} "
        f"| secundarios_pend={d.get('secundarios_pendientes_rec', 0)}"
    )


if __name__ == "__main__":
    import json

    sys_out = __import__("sys")
    sys_out.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(json.dumps(snapshot_enriquecimiento(), indent=2, ensure_ascii=False))
