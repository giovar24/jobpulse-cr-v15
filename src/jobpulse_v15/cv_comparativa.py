# -*- coding: utf-8 -*-
"""Comparativa de motores de extraccion de skills desde el CV del candidato.

Por que existe
--------------
El perfil del candidato es lo que el motor de matching lee. De un CV real
solo sale una fraccion de las skills que el corpus exige, asi que el primer
punto de comparacion entre motores es *cuanto* se extrae. Pero extraer no
basta: **el matching ignora en silencio** todo hecho sin ``codigo_canonico``
(trampa #1 de ``AGENTS.md``). Por eso la comparativa mide DOS cosas:

1. **COBERTURA**: cuantas skills/idiomas/educacion se detectan.
2. **RESOLUBILIDAD**: cuantas de esas detectadas caen en un codigo canonico
   de la taxonomia y por lo tanto el motor las puede leer de verdad.

Un motor que detecta 40 skills pero solo 4 resolubles es PEOR que uno que
detecta 15 y resuelve 13: el primero mete ruido en el perfil (y falsea los
``skill_faltante``) sin mejorar la cobertura real.

Motores comparados (todos con la MISMA entrada y el MISMO post-proceso):

===============  =========================================================
``reglas``       ``candidate_profile.extract_candidate_profile`` (local,
                 sin IA). Es lo que la UI v2 usa hoy.
``ia``           ``cv_ia.extraer_cv_ia`` con el cliente IA que se le pase
                 (local o externo). Es el mismo prompt y el mismo saneo
                 para todos los proveedores, asi que la comparativa es
                 justa: lo que cambia es el modelo, no el pipeline.
===============  =========================================================

Nada de esto escribe en la BD: la comparativa es de solo lectura sobre la
taxonomia y devuelve datos para que la UI (o un tool) los presente.
"""

from __future__ import annotations

import asyncio
import sqlite3
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence

from jobpulse_v15 import conceptos
from jobpulse_v15.candidate_profile import (
    extract_candidate_profile,
    read_cv_text,
)
from jobpulse_v15.cv_ia import extraer_cv_ia
from jobpulse_v15.profile_model import facts_desde_perfil_dict

#: Categorias que el motor de matching LEE de verdad (las demas no
#: bloquean nada: experience/certification/contact/summary son informativas).
CATEGORIAS_MOTOR = ("skill", "language", "education", "license")

#: Etiquetas legibles por categoria (para la UI y los reportes).
ETIQUETAS_CATEGORIA = {
    "skill": "skills",
    "language": "idiomas",
    "education": "educacion",
    "license": "licencias",
    "experience": "experiencia",
    "certification": "certificaciones",
    "contact": "contacto",
    "summary": "resumen",
}


@dataclass(frozen=True)
class DatoExtraido:
    """Un hecho detectado por un motor, con su resolubilidad."""

    category: str
    value_code: str
    value_text: str
    codigo_canonico: str | None
    resoluble: bool

    @property
    def categoria_motor(self) -> bool:
        """True si el motor de matching lee esta categoria."""
        return self.category in CATEGORIAS_MOTOR


@dataclass
class ResultadoMotor:
    """Lo que un motor produjo: cobertura, resolubilidad y tiempos."""

    motor: str
    etiqueta: str
    facts: list[DatoExtraido] = field(default_factory=list)
    duracion_s: float = 0.0
    llamadas: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    error: str | None = None
    avisos: list[str] = field(default_factory=list)

    # -- conteos ----------------------------------------------------------
    def por_categoria(self, categoria: str) -> list[DatoExtraido]:
        return [d for d in self.facts if d.category == categoria]

    @property
    def total_detectados(self) -> int:
        return len(self.facts)

    @property
    def total_resolubles(self) -> int:
        return sum(1 for d in self.facts if d.resoluble)

    @property
    def skills(self) -> list[DatoExtraido]:
        return self.por_categoria("skill")

    @property
    def skills_resolubles(self) -> list[DatoExtraido]:
        return [d for d in self.skills if d.resoluble]

    def resumen(self) -> dict[str, Any]:
        """Resumen numerico (lo que consume la UI y los tools)."""
        por_cat: dict[str, dict[str, int]] = {}
        for cat in CATEGORIAS_MOTOR:
            datos = self.por_categoria(cat)
            por_cat[cat] = {
                "detectados": len(datos),
                "resolubles": sum(1 for d in datos if d.resoluble),
            }
        return {
            "motor": self.motor,
            "etiqueta": self.etiqueta,
            "detectados": self.total_detectados,
            "resolubles": self.total_resolubles,
            "skills_detectadas": len(self.skills),
            "skills_resolubles": len(self.skills_resolubles),
            "por_categoria": por_cat,
            "duracion_s": round(self.duracion_s, 2),
            "llamadas": self.llamadas,
            "tokens_in": self.tokens_in,
            "tokens_out": self.tokens_out,
            "error": self.error,
        }


@dataclass
class Comparativa:
    """Resultado de comparar varios motores sobre el mismo CV."""

    cv: str
    motores: list[ResultadoMotor] = field(default_factory=list)
    #: Codigos canonicos que ALGUN motor resolvio (para el "complementario").
    codigos_union: set[str] = field(default_factory=set)

    def por_motor(self, motor: str) -> ResultadoMotor | None:
        for m in self.motores:
            if m.motor == motor:
                return m
        return None

    def resumen(self) -> dict[str, Any]:
        return {
            "motores": [m.resumen() for m in self.motores],
            "skills_union": len(self.codigos_union),
        }


# ─── Resolubilidad contra la taxonomia ───────────────────────────────────────


def _resoluble(
    connection: sqlite3.Connection,
    categoria: str,
    value_code: str,
) -> tuple[str | None, bool]:
    """Resuelve un ``value_code`` de perfil contra la taxonomia activa.

    Devuelve ``(codigo_canonico, resoluble)``.

    Reutiliza ``conceptos.resolver`` (el PUNTO UNICO de resolucion) para no
    duplicar la regla del fallback (un ``value_code`` que ya es codigo
    canonico se resuelve a si mismo).
    """
    if categoria not in CATEGORIAS_MOTOR:
        # experience/certification/... no son conceptos: no aplican.
        return None, False
    resueltos, _sin = conceptos.resolver(
        connection,
        [{"category": categoria, "value_code": value_code}],
    )
    codigo = resueltos[0].get("codigo_canonico") if resueltos else None
    return (str(codigo) if codigo else None), bool(codigo)


def _marcar_resolubles(
    connection: sqlite3.Connection,
    facts: Sequence[Mapping[str, Any]],
) -> list[DatoExtraido]:
    """Anota cada fact con su codigo canonico (si lo tiene)."""
    datos: list[DatoExtraido] = []
    for fact in facts:
        categoria = str(fact.get("category") or "")
        value_code = str(fact.get("value_code") or "")
        if not value_code:
            continue
        codigo, resoluble = _resoluble(connection, categoria, value_code)
        datos.append(
            DatoExtraido(
                category=categoria,
                value_code=value_code,
                value_text=str(fact.get("value_text") or value_code),
                codigo_canonico=codigo,
                resoluble=resoluble,
            )
        )
    return datos


# ─── Motores ──────────────────────────────────────────────────────────────────


def _motor_reglas(
    connection: sqlite3.Connection,
    ruta_cv: str,
    texto: str,
) -> ResultadoMotor:
    """Motor de REGLAS (local, sin IA): el que la UI usa hoy."""
    resultado = ResultadoMotor(motor="reglas", etiqueta="Reglas (local)")
    inicio = time.perf_counter()
    try:
        importacion = extract_candidate_profile(ruta_cv, texto=texto)
        facts = [
            {
                "category": s.category,
                "value_code": s.value_code,
                "value_text": s.value_text,
                "qualifier": s.qualifier,
                "education_status": s.education_status,
                "numeric_value": s.numeric_value,
                "unit": s.unit,
                "evidence": s.evidence,
            }
            for s in importacion.suggestions
        ]
        resultado.facts = _marcar_resolubles(connection, facts)
        resultado.avisos = list(importacion.warnings)
    except Exception as exc:  # pragma: no cover - defensivo
        resultado.error = f"{type(exc).__name__}: {exc}"
    resultado.duracion_s = time.perf_counter() - inicio
    return resultado


def _motor_ia(
    connection: sqlite3.Connection,
    texto: str,
    etiqueta: str,
    cliente_factory: Callable[[], Any],
    motor: str = "ia",
) -> ResultadoMotor:
    """Motor IA: mismo prompt, mismo saneo, distinto cliente/modelo.

    Pasa la ``connection`` para que la IA reciba el **vocabulario
    canonico** en el prompt (sin el, el modelo no puede proponer codigos y
    la comparativa mediria un pipeline distinto al de produccion).
    """
    resultado = ResultadoMotor(motor=motor, etiqueta=etiqueta)
    inicio = time.perf_counter()
    try:
        cliente = cliente_factory()
        perfil = asyncio.run(
            extraer_cv_ia(texto, cliente=cliente, connection=connection)
        )
        facts = facts_desde_perfil_dict(perfil)
        resultado.facts = _marcar_resolubles(connection, facts)
        # El cliente cuenta sus propias llamadas/tokens.
        resultado.llamadas = int(getattr(cliente, "llamadas", 0) or 0)
        resultado.tokens_in = int(getattr(cliente, "tokens_in", 0) or 0)
        resultado.tokens_out = int(getattr(cliente, "tokens_out", 0) or 0)
    except Exception as exc:
        resultado.error = f"{type(exc).__name__}: {exc}"
    resultado.duracion_s = time.perf_counter() - inicio
    return resultado


# ─── API principal ───────────────────────────────────────────────────────────


def comparar_motores(
    connection: sqlite3.Connection,
    ruta_cv: str,
    *,
    texto: str | None = None,
    motores_ia: Sequence[tuple[str, Callable[[], Any]]] = (),
) -> Comparativa:
    """Compara los motores de extraccion sobre el MISMO CV.

    Args:
        connection: conexion a la BD (solo lectura de la taxonomia).
        ruta_cv: ruta del archivo (PDF/DOCX/TXT) — se usa como nombre de
            origen y para el motor de reglas.
        texto: texto ya leido (evita releer el PDF). Si es None, se lee.
        motores_ia: pares ``(etiqueta, factory_cliente)``. Cada factory
            devuelve un ``IAClient`` con su proveedor/modelo.

    Returns:
        ``Comparativa`` con un ``ResultadoMotor`` por motor.
    """
    texto = texto if texto is not None else read_cv_text(ruta_cv)
    comparativa = Comparativa(cv=ruta_cv)

    reglas = _motor_reglas(connection, ruta_cv, texto)
    comparativa.motores.append(reglas)

    for etiqueta, factory in motores_ia:
        comparativa.motores.append(
            _motor_ia(connection, texto, etiqueta, factory)
        )

    for m in comparativa.motores:
        for d in m.facts:
            if d.resoluble and d.codigo_canonico:
                comparativa.codigos_union.add(d.codigo_canonico)
    return comparativa


def skills_complementarias(
    comparativa: Comparativa,
    motor: str,
) -> list[DatoExtraido]:
    """Datos que ``motor`` NO detecto pero otro motor si (y son resolubles).

    Sirve para el "complemento": fusionar motores sin perder nada y sin
    duplicar (el corpus gana cobertura sin que el perfil se llene de ruido).
    """
    propio = comparativa.por_motor(motor)
    if propio is None:
        return []
    ya = {(d.category, d.value_code) for d in propio.facts}
    complementarias: list[DatoExtraido] = []
    vistos: set[tuple[str, str]] = set()
    for m in comparativa.motores:
        if m.motor == motor:
            continue
        for d in m.facts:
            clave = (d.category, d.value_code)
            if clave in ya or clave in vistos:
                continue
            vistos.add(clave)
            complementarias.append(d)
    return complementarias


def formatea_comparativa(comparativa: Comparativa) -> str:
    """Reporte de texto para consola (verificacion)."""
    lineas: list[str] = []
    lineas.append(f"CV: {comparativa.cv}")
    lineas.append("")
    encabezado = (
        f"{'motor':<28} {'detectadas':>10} {'resolubles':>11} "
        f"{'dur(s)':>8} {'tokens in/out':>15}"
    )
    lineas.append(encabezado)
    lineas.append("-" * len(encabezado))
    for m in comparativa.motores:
        lineas.append(
            f"{m.etiqueta:<28} {len(m.skills):>10} {len(m.skills_resolubles):>11} "
            f"{m.duracion_s:>8.1f} {str(m.tokens_in) + '/' + str(m.tokens_out):>15}"
        )
        if m.error:
            lineas.append(f"    ERROR: {m.error}")
    lineas.append("")
    lineas.append(f"skills resolubles (union de motores): {len(comparativa.codigos_union)}")
    return "\n".join(lineas)
