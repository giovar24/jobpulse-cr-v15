# -*- coding: utf-8 -*-
"""Extraccion del perfil del candidato: reglas + IA + mapeo al vocabulario.

Es la IMPLEMENTACION UNICA de "extraer las skills del usuario" (Fase A del
plan "mejores puestos"). La usan:

- la **UI v2** (pestana Perfil): boton "Extraer de CV";
- ``tools/perfil_preguntas.py`` y el resto de verificacion.

Cadena (en este orden, porque cada paso mejora al siguiente):

1. **REGLAS** (``candidate_profile.extract_candidate_profile``): local,
   instantaneo. Saca lo que las reglasvenue (idiomas, anos, alguna skill).
2. **IA** (``cv_ia.extraer_cv_ia``) con el **vocabulario canonico** en el
   prompt: la IA devuelve cada competencia con su codigo canonico, asi el
   CV converge al mismo espacio que los avisos (que pueden estar en otro
   idioma).
3. **MAPEO** (``mapeo_conceptos.MapeadorConceptos``): para lo que la IA
   dejo sin codigo, se propone uno por reglas (sufijo, subcadena, alias).
4. **RESOLVER** (``conceptos.resolver``): el punto UNICO que confirma el
   codigo. Si no resuelve, el hecho queda SIN codigo — nunca se inventa.

Ninguna de las etapas escribe en la BD: este modulo devuelve una propuesta
que la UI revisa antes de guardar (el usuario decide que es real).
"""

from __future__ import annotations

import asyncio
import sqlite3
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence

from jobpulse_v15.candidate_profile import (
    extract_candidate_profile,
    read_cv_text,
)
from jobpulse_v15.cv_ia import extraer_cv_ia
from jobpulse_v15.mapeo_conceptos import MapeadorConceptos, resuelve_fact
from jobpulse_v15.profile_model import facts_desde_perfil_dict

#: Categorias que el motor de matching LEE.
CATEGORIAS_MOTOR = ("skill", "language", "education", "license")


@dataclass
class HechoPropuesto:
    """Un hecho del perfil propuesto, listo para que el usuario lo confirme."""

    category: str
    value_code: str
    value_text: str
    codigo_canonico: str | None
    #: De donde salio: "reglas" | "ia" | "ia+mapeo".
    origen: str
    #: 0..1 — confianza de la propuesta.
    confianza: float
    qualifier: str | None = None
    education_status: str | None = None
    numeric_value: float | None = None
    unit: str | None = None
    evidence: str = ""

    @property
    def categoria_motor(self) -> bool:
        return self.category in CATEGORIAS_MOTOR

    @property
    def util_para_el_motor(self) -> bool:
        """True si el motor lo va a LEER (categoria motor + codigo).

        Un hecho sin codigo canonico NO lo lee el matching (trampa #1 de
        ``AGENTS.md``): por eso la UI debe avisar de estos.
        """
        return self.categoria_motor and bool(self.codigo_canonico)

    def como_fact(self) -> dict[str, Any]:
        """El fact listo para ``Repository.save_candidate_profile_facts``.

        IMPORTANTE: cuando hay ``codigo_canonico``, va en ``value_code``
        (igual que hacen los facts de la IA). El repositorio re-resuelve
        **solo** ``value_code`` con ``conceptos.resolver``; si se guardara el
        slug del texto ("lifecycle-leasing-controls"), el mapeo
        (alias/sufijo/subcadena) se perderia y el hecho quedaria SIN codigo
        (invisible para el motor). ``value_text`` conserva el texto legible.

        Se exceptua ``education``: su identidad es el titulo (``value_code``
        = slug del titulo) y su codigo canonico es el NIVEL; cambiarlo por el
        nivel duplicaria hechos de educacion distintos.
        """
        value_code = self.value_code
        if self.codigo_canonico and self.category != "education":
            value_code = self.codigo_canonico
        fact: dict[str, Any] = {
            "category": self.category,
            "value_code": value_code,
            "value_text": self.value_text,
        }
        if self.qualifier:
            fact["qualifier"] = self.qualifier
        if self.education_status:
            fact["education_status"] = self.education_status
        if self.numeric_value is not None:
            fact["numeric_value"] = self.numeric_value
        if self.unit:
            fact["unit"] = self.unit
        # OJO: `evidence` NO se guarda. `save_candidate_profile_facts` solo
        # acepta las columnas de `candidate_profile_facts` y rechaza claves
        # desconocidas (la tabla no tiene columna de evidencia): incluirla
        # hacia fallar el guardado del dialogo. La evidencia se muestra en la
        # revision (HechoPropuesto.evidence), que es donde sirve.
        return fact


@dataclass
class PropuestaPerfil:
    """Resultado de la extraccion: hechos + avisos + metricas."""

    fuente: str
    hechos: list[HechoPropuesto] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    #: Metricas por motor (para la comparativa y el log).
    metricas: dict[str, Any] = field(default_factory=dict)

    @property
    def skills(self) -> list[HechoPropuesto]:
        return [h for h in self.hechos if h.category == "skill"]

    @property
    def skills_utiles(self) -> list[HechoPropuesto]:
        """Skills que el motor va a leer de verdad (con codigo)."""
        return [h for h in self.skills if h.util_para_el_motor]

    @property
    def sin_codigo(self) -> list[HechoPropuesto]:
        """Hechos de categoria motor que NO tienen codigo (invisibles)."""
        return [h for h in self.hechos
                if h.categoria_motor and not h.codigo_canonico]

    def resumen(self) -> dict[str, Any]:
        return {
            "fuente": self.fuente,
            "total": len(self.hechos),
            "skills": len(self.skills),
            "skills_utiles": len(self.skills_utiles),
            "sin_codigo": len(self.sin_codigo),
            "metricas": self.metricas,
        }


def _a_hecho(
    fact: Mapping[str, Any],
    *,
    origen: str,
    confianza: float,
    codigo: str | None,
) -> HechoPropuesto:
    return HechoPropuesto(
        category=str(fact.get("category") or ""),
        value_code=str(fact.get("value_code") or ""),
        value_text=str(fact.get("value_text") or ""),
        codigo_canonico=codigo,
        origen=origen,
        confianza=confianza,
        qualifier=fact.get("qualifier"),
        education_status=fact.get("education_status"),
        numeric_value=fact.get("numeric_value"),
        unit=fact.get("unit"),
        evidence=str(fact.get("evidence") or ""),
    )


def _fusiona(
    base: list[HechoPropuesto],
    nuevos: Sequence[HechoPropuesto],
) -> list[HechoPropuesto]:
    """Une dos listas de hechos sin duplicar.

    Reglas (en orden):
    1. Si la misma ``(categoria, value_text)`` aparece en ambos, gana el
       que tenga codigo; si ambos lo tienen, gana el de mayor confianza.
    2. Si DOS hechos de la misma categoria resuelven al MISMO
       ``codigo_canonico``, se queda UNO (el de mayor confianza): "Excel" y
       "Advanced Excel Reporting" son la misma competencia para el motor
       (mismo codigo) — guardarlos dos veces seria ruido en el perfil.
    """
    por_clave: dict[tuple[str, str], HechoPropuesto] = {}
    for hecho in list(base) + list(nuevos):
        clave = (hecho.category, hecho.value_text.casefold())
        previo = por_clave.get(clave)
        if previo is None:
            por_clave[clave] = hecho
            continue
        if hecho.codigo_canonico and not previo.codigo_canonico:
            por_clave[clave] = hecho
        elif hecho.codigo_canonico and previo.codigo_canonico:
            if hecho.confianza > previo.confianza:
                por_clave[clave] = hecho

    # Deduplicacion por codigo canonico (dentro de la misma categoria).
    por_codigo: dict[tuple[str, str], HechoPropuesto] = {}
    sin_codigo: list[HechoPropuesto] = []
    for hecho in por_clave.values():
        if not hecho.codigo_canonico:
            sin_codigo.append(hecho)
            continue
        clave = (hecho.category, hecho.codigo_canonico)
        previo = por_codigo.get(clave)
        if previo is None:
            por_codigo[clave] = hecho
        elif hecho.confianza > previo.confianza:
            por_codigo[clave] = hecho
    return list(por_codigo.values()) + sin_codigo


def extrae_perfil(
    connection: sqlite3.Connection,
    ruta_cv: str,
    *,
    texto: str | None = None,
    cliente_factory: Callable[[], Any] | None = None,
    usar_ia: bool = True,
    max_tokens: int = 8000,
) -> PropuestaPerfil:
    """Extrae los hechos del perfil de un CV (reglas + IA + mapeo).

    Args:
        connection: conexion a la BD (solo LECTURA de la taxonomia).
        ruta_cv: ruta del CV (PDF/DOCX/TXT/MD).
        texto: texto ya leido (evita releer el PDF).
        cliente_factory: fabrica del cliente IA. ``None`` -> el del ``.env``.
        usar_ia: si es False, solo reglas (rapido, sin IA).
        max_tokens: tope de tokens de la respuesta de la IA.

    Returns:
        ``PropuestaPerfil`` con los hechos propuestos (sin escribir nada).
    """
    texto = texto if texto is not None else read_cv_text(ruta_cv)
    propuesta = PropuestaPerfil(fuente=ruta_cv)
    mapeador = MapeadorConceptos(connection)

    # ── 1. REGLAS ────────────────────────────────────────────────────────
    try:
        importacion = extract_candidate_profile(ruta_cv, texto=texto)
        hechos_reglas = []
        for sugerencia in importacion.suggestions:
            fact = {
                "category": sugerencia.category,
                "value_code": sugerencia.value_code,
                "value_text": sugerencia.value_text,
                "qualifier": sugerencia.qualifier,
                "education_status": sugerencia.education_status,
                "numeric_value": sugerencia.numeric_value,
                "unit": sugerencia.unit,
                "evidence": sugerencia.evidence,
            }
            codigo, estrategia, confianza = _resuelve(mapeador, fact)
            hechos_reglas.append(_a_hecho(
                fact, origen="reglas", confianza=confianza, codigo=codigo
            ))
        propuesta.hechos = hechos_reglas
        propuesta.avisos.extend(importacion.warnings)
    except Exception as exc:
        propuesta.avisos.append(f"Extraccion por reglas fallo: {exc}")

    propuesta.metricas["reglas"] = {
        "hechos": len(propuesta.hechos),
        "skills": len(propuesta.skills),
    }

    if not usar_ia:
        return propuesta

    # ── 2. IA (con vocabulario canonico) ─────────────────────────────────
    try:
        from jobpulse_v15.ia_api import IAClient

        cliente = cliente_factory() if cliente_factory else IAClient(timeout=600)
        perfil = asyncio.run(extraer_cv_ia(
            texto,
            cliente=cliente,
            max_tokens=max_tokens,
            connection=connection,
        ))
        hechos_ia = facts_desde_perfil_dict(perfil)
        propuesta_ia: list[HechoPropuesto] = []
        for fact in hechos_ia:
            codigo, estrategia, confianza = _resuelve(mapeador, fact)
            origen = "ia" if estrategia in ("EXACTA", "SLUG", "CODIGO") else "ia+mapeo"
            # La IA con vocabulario ya trae el codigo en value_code: si el
            # resolver lo confirma, la confianza es alta.
            if estrategia in ("EXACTA", "SLUG", "CODIGO"):
                confianza = max(confianza, 0.95)
            propuesta_ia.append(_a_hecho(
                fact, origen=origen, confianza=confianza, codigo=codigo
            ))
        propuesta.hechos = _fusiona(propuesta.hechos, propuesta_ia)
        propuesta.metricas["ia"] = {
            "hechos": len(hechos_ia),
            "skills": sum(1 for f in hechos_ia if f.get("category") == "skill"),
            "llamadas": int(getattr(cliente, "llamadas", 0) or 0),
            "tokens_in": int(getattr(cliente, "tokens_in", 0) or 0),
            "tokens_out": int(getattr(cliente, "tokens_out", 0) or 0),
        }
    except Exception as exc:
        propuesta.avisos.append(f"Extraccion por IA fallo: {exc}")
        propuesta.metricas["ia"] = {"error": str(exc)}

    return propuesta


def _resuelve(
    mapeador: MapeadorConceptos,
    fact: Mapping[str, Any],
) -> tuple[str | None, str | None, float]:
    """Resuelve el codigo canonico de un fact.

    Delega en ``mapeo_conceptos.resuelve_fact`` (implementacion unica, la
    misma que usa la comparativa de motores).
    """
    return resuelve_fact(mapeador, fact)
