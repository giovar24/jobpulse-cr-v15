# -*- coding: utf-8 -*-
"""Mapea una competencia redactada al concepto canonico de la taxonomia.

Por que existe
--------------
El extractor (reglas o IA) devuelve las competencias **tal como estan
escritas** en el CV: "Active Directory Administration", "SAP Reporting (basic
functional use)", "Ticketing & Case Documentation". La taxonomia, en cambio,
guarda **conceptos atomicos**: ``active-directory``, ``sap``,
``incident-response``.

``conceptos.resolver`` solo acepta tres formas: variante exacta, la variante
con guiones/espacios alternados, o un codigo canonico que ya exista. Con solo
eso, **0 de las 44 skills** que la IA extrajo de un CV real fueron
resolubles (medido 2026-11-26) -> el motor las ignoraba TODAS en silencio
(trampa #1 de ``AGENTS.md``).

Este modulo es la capa que falta: **texto -> concepto**, con estrategias de
confianza decreciente. No decide nada de negocio: solo propone el codigo
canonico de un concepto que YA existe en la taxonomia. Si no encuentra
uno, devuelve ``None`` y el hecho queda sin resolver (se encola), que es el
comportamiento correcto: **no inventar conceptos**.

Estrategias (de mayor a menor confianza)
-----------------------------------------
1. ``EXACTA``   la variante coincide con una de la taxonomia.
2. ``SLUG``     difiere solo en guiones/espacios/guiones bajos.
3. ``CODIGO``   el texto ES un codigo canonico activo.
4. ``SUFIJO``   sobra un rol/calificador al final ("... Administration",
   "... Support", "... Reporting", "... Management"): se prueba la base.
5. ``SUBCADENA`` el texto CONTIENE una variante conocida como bloque.
6. ``ALIAS``    pares curados para los casos que no se derivan.

Los pesos de ``SUFIJO``/``SUBCADENA`` se exponen en ``ESTRATEGIAS`` para que
la UI pueda explicar POR QUE se propuso cada codigo (trazabilidad).
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from jobpulse_v15 import conceptos

#: Un "rol" o calificador que cuelga del final del concepto y no aporta
#: identidad. Se prueban de mas largo a mas corto para no cortar de mas.
SUFIJOS_ROL: tuple[str, ...] = (
    "administration",
    "administracion",
    "management",
    "manejo",
    "administration and support",
    "support",
    "soporte",
    "reporting",
    "reportes",
    "reporting tools",
    "coordinacion",
    "coordination",
    "monitoring",
    "monitoreo",
    "handling",
    "handling cases",
    "documentation",
    "documentacion",
    "validation",
    "validacion",
    "verification",
    "verificacion",
    "review",
    "revision",
    "analysis",
    "analisis",
    "troubleshooting",
    "resolucion de problemas",
    "implementation",
    "implementacion",
    "deployment",
    "despliegue",
    "configuration",
    "configuracion",
    "operation",
    "operacion",
    "operations",
    "estrategia",
    "strategy",
    "basics",
    "basico",
    "basica",
    "advanced",
    "avanzado",
    "avanzada",
    "professional",
    "professional level",
    "functional use",
    "and support",
    "awareness",
    "compliance",
    "case management",
)

#: Conectores que se eliminan al comparar ( "& ", " y ", " - ", ", ").
#: El "&" va PRIMERO y con espacios: "SLA & Incident Management" ->
#: "sla incident management" -> coincide con el alias "sla and incident
#: management" solo si ademas se unifica "and"/"&" (ver _normaliza).
CONECTORES = (" & ", " y ", " with ", " and ", " - ", " – ", " — ", ", ")

#: Parentesis: "(basic functional use)", "(>85%)", "(IAM)".
_PARENES = re.compile(r"\([^)]*\)")
#: ">85%", "85%", "+506": se quitan los signos para que el numero no rompa
#: la comparacion por palabra ("kpi quality score performance 85").
_SIGNO_PORCENT = re.compile(r"[%><+]+")
_NO_ALFA = re.compile(r"[^a-z0-9áéíóúñü+#. ]+")
_ESPACIOS = re.compile(r"\s+")


def _normaliza(texto: str) -> str:
    """Minusculas, sin parentesis, sin conectores, sin puntuacion."""
    t = _PARENES.sub(" ", (texto or "").lower())
    # "&" y "and" se unifican ANTES de quitar conectores: asi "sla and
    # incident management" y "sla & incident management" dan lo mismo.
    t = t.replace(" & ", " and ")
    for con in CONECTORES:
        t = t.replace(con, " ")
    t = _NO_ALFA.sub(" ", t)
    t = _ESPACIOS.sub(" ", t).strip()
    # El porcentaje va al final ("performance 85"): se deja como numero.
    t = _SIGNO_PORCENT.sub("", t)
    return _ESPACIOS.sub(" ", t).strip()


def _slug(texto: str) -> str:
    """Slug estable (guiones) para comparar con los codigos canonicos."""
    t = _normaliza(texto)
    t = t.replace(" ", "-")
    return t


def _formas_alias(texto: str) -> tuple[str, ...]:
    """Formas bajo las que se busca un texto en ``ALIAS``.

    ``_normaliza`` quita conectores ("and"/"&") y parentesis, y conserva los
    puntos (los necesita para variantes como ``.net`` o ``node.js``). Eso
    deja dos trampas que este helper cierra:

    - las claves de ``ALIAS`` escritas "naturales" ("Lifecycle & Leasing
      Controls") NO coinciden con el texto ya normalizado si se comparan en
      crudo: hay que normalizarlas igual que el texto;
    - "U.S. Banking..." se normaliza a ``u.s. banking...``, no a
      ``u s banking...``: se anade la forma sin puntos.
    """
    base = _normaliza(texto)
    formas = [base]
    sin_puntos = _ESPACIOS.sub(" ", base.replace(".", " ")).strip()
    if sin_puntos and sin_puntos != base:
        formas.append(sin_puntos)
    return tuple(formas)


@dataclass(frozen=True)
class Propuesta:
    """Un codigo canonico propuesto para un texto, con su confianza."""

    codigo_canonico: str
    estrategia: str
    #: 0..1 — cuanto confia la estrategia. Para que la UI pueda exigir
    #: confirmacion en las propuestas debiles.
    confianza: float
    #: Que parte del texto original produjo el codigo (para explicar).
    evidencia: str


#: Alias curados: texto normalizado -> codigo canonico. Se aplican SOLO si
#: la taxonomia tiene ese codigo activo (se verifica al usar).
ALIAS: dict[str, str] = {
    # Servicio de escritorio y gestion de incidentes.
    "ticketing and case documentation": "incident-response",
    "ticketing case documentation": "incident-response",
    "incident management": "incident-response",
    "sla and incident management": "incident-response",
    "end user support tier 1": "soporte-tecnico",
    "enterprise it support": "soporte-tecnico",
    "customer guidance and workflow troubleshooting": "troubleshooting",
    # Identidad y accesos.
    "identity and access management iam": "gestion-identidades",
    "identity and access management": "gestion-identidades",
    "access and permissions management": "gestion-identidades",
    "user provisioning and access governance": "gestion-identidades",
    # Nube y escritorio.
    "cloud based platform support": "cloud",
    "saas application support": "cloud",
    "pos system support": "pos",
    # Analitica y_oficina.
    "advanced excel reporting": "excel",
    "sap reporting basic functional use": "sap",
    "sql querying transaction validation": "sql",
    "production monitoring": "observability",
    # Comunicacion y trabajo en equipo.
    "cross functional communication": "comunicacion",
    "cross department coordination": "comunicacion",
    "enterprise account coordination": "comunicacion",
    # Operaciones y logistica. 'supply-chain' NO existe en la taxonomia
    # (verificado 2026-11-26: 0 variantes): se usa 'inventarios' y
    # 'sistemas-operativos', que si existen.
    "inventory and materials control": "inventarios",
    "logistics coordination": "inventarios",
    "shipment tracking": "inventarios",
    # Cuando el codigo no exista en la taxonomia, el alias se descarta.
    "financial transaction analysis": "analisis-de-datos",
    "data accuracy and risk mitigation": "analisis-de-datos",
    "cmdb data reconciliation": "data-validation",
    "it asset management validation": "activos-fijos",
    "contract compliance review": "compliance",
    "lifecycle and leasing controls": "controles-internos",
    "financial cross verification": "data-validation",
    "u s banking compliance awareness": "regulatory-compliance",
    "secure identity verification": "security",
    "fraud sensitivity and risk escalation": "security",
    "crm documentation and case management": "crm",
    "kpi and quality score performance 85": "metricas",
    "kpi and quality score performance": "metricas",
    "escalation management": "gestion-tickets",
    "sla and incident management": "incident-response",
    "saas and fintech application support": "cloud",
    "english fluency professional level": "comunicacion",
    "english fluency": "comunicacion",
    "high volume call handling": "atencion-al-cliente",
    "financial services customer support": "atencion-al-cliente",
    "u s client support experience": "atencion-al-cliente",
    "end user support": "soporte-tecnico",
    "sql querying": "sql",
    "it security policy compliance": "security",
    "it asset coordination": "activos-fijos",
    # El AS400 no tiene concepto propio; la competencia es la gestion de
    # accesos (el sistema no cambia la funcion).
    "sap and as400 access management": "gestion-identidades",
    "documentation verification": "documentation",
    "process discipline": "procedimientos-operativos",
    "banking environment support": "soporte-tecnico",
    "active directory administration": "active-directory",
    "microsoft 365 administration": "microsoft-365",
    "windows server troubleshooting": "windows",
    "google workspace": "google-workspace",
}

#: ``ALIAS`` con las claves **normalizadas** (las mismas formas que produce
#: ``_formas_alias`` sobre el texto). Es el mapa que consulta el mapeador: si
#: se comparara la clave cruda contra el texto ya normalizado, toda clave
#: escrita con "and"/"&" o con palabras entre parentesis seria **inalcanzable**
#: (medido 2026-11-27: 14 de 49 lo eran). ``setdefault`` porque dos claves
#: pueden normalizar a la misma forma (mismo codigo, no hay conflicto).
ALIAS_NORMALIZADO: dict[str, str] = {}
for _clave_alias, _codigo_alias in ALIAS.items():
    for _forma_alias in _formas_alias(_clave_alias):
        ALIAS_NORMALIZADO.setdefault(_forma_alias, _codigo_alias)

#: Alias CURADOS: solo valen si el codigo existe en la taxonomia activa
#: (se verifica al usar). Son la capa para los casos que no se derivan por
#: regla (sin regla, sin codigo: el hecho queda sin resolver).
class MapeadorConceptos:
    """Mapea texto -> codigo canonico usando la taxonomia ACTIVA de la BD.

    Se construye una vez por conexion (carga el mapa de variantes) y se
    reutiliza para todos los hechos: por eso es barato.

    ``resolver`` sigue siendo el punto UNICO que decide; este modulo solo
    PROPONE un codigo y ``resolver`` lo confirma (o lo rechaza).
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        mapa = conceptos.mapa_conceptos(connection)
        self._por_variante: dict[tuple[str, str], str] = dict(mapa)
        # Indice inverso: variante normalizada -> codigo. La primera variante
        # gana (son equivalentes por codigo).
        self._variantes_norm: dict[tuple[str, str], str] = {}
        for (categoria, variante), codigo in mapa.items():
            clave = (categoria, _normaliza(variante))
            if clave and clave not in self._variantes_norm:
                self._variantes_norm[clave] = codigo
        # Codigos canonicos activos por categoria.
        self._codigos: dict[str, set[str]] = {}
        for (categoria, _variante), codigo in mapa.items():
            if codigo:
                self._codigos.setdefault(categoria, set()).add(codigo)
        # Variantes ordenadas por longitud (las mas largas primero) para
        # la busqueda por subcadena: "sql server" gana sobre "sql".
        self._variantes_por_cat: dict[str, list[tuple[str, str]]] = {}
        for (categoria, variante), codigo in mapa.items():
            self._variantes_por_cat.setdefault(categoria, []).append(
                (variante, codigo)
            )
        for categoria in self._variantes_por_cat:
            self._variantes_por_cat[categoria].sort(
                key=lambda par: len(par[0]), reverse=True
            )

    # -- estrategias ------------------------------------------------------

    def _ex(self, categoria: str, texto: str) -> Propuesta | None:
        codigo = self._por_variante.get((categoria, texto))
        if codigo:
            return Propuesta(codigo, "EXACTA", 1.0, texto)
        return None

    def _slug(self, categoria: str, texto: str) -> Propuesta | None:
        codigo = self._por_variante.get((categoria, texto.replace("-", " ")))
        if codigo:
            return Propuesta(codigo, "SLUG", 0.98, texto.replace("-", " "))
        codigo = self._por_variante.get((categoria, texto.replace(" ", "-")))
        if codigo:
            return Propuesta(codigo, "SLUG", 0.98, texto.replace(" ", "-"))
        return None

    def _codigo(self, categoria: str, texto: str) -> Propuesta | None:
        codigo = self._codigos.get(categoria, set())
        if texto in codigo:
            return Propuesta(texto, "CODIGO", 1.0, texto)
        return None

    def _sufijo(self, categoria: str, texto: str) -> Propuesta | None:
        """Quita un rol/calificador final y prueba la base.

        "active directory administration" -> "active directory" -> OK.
        """
        base = texto
        for sufijo in SUFIJOS_ROL:
            if base.endswith(" " + sufijo):
                base = base[: -(len(sufijo) + 1)].strip()
                codigo = self._por_variante.get((categoria, base))
                if codigo:
                    return Propuesta(codigo, "SUFIJO", 0.9, base)
                codigo = self._variantes_norm.get((categoria, _normaliza(base)))
                if codigo:
                    return Propuesta(codigo, "SUFIJO", 0.85, base)
        return None

    def _subcadena(self, categoria: str, texto: str) -> Propuesta | None:
        """El texto CONTIENE una variante conocida como bloque.

        "sap reporting basic functional use" -> "sap".

        Filtros (sin ellos el mapeo era incorrecto):
        - la variante debe ocupar una palabra COMPLETA del texto (no puede
          ser un fragmento: "access" dentro de "ms access" no vale);
        - una variante de UNA sola palabra solo vale si no es parte de otra
          variante mas larga de la taxonomia: "access" es parte de
          "ms access" -> se rechaza (si no, "Access & Permissions
          Management" se mapearia a ms-access en vez de a identidades).
        - se prefiere la variante mas larga, pero solo entre las que
          pasan los filtros.
        """
        palabras = texto.split()
        if len(palabras) < 2:
            return None
        for variante, codigo in self._variantes_por_cat.get(categoria, []):
            vnorm = _normaliza(variante)
            if len(vnorm) < 3:
                continue
            # La variante debe aparecer como PALABRA(s) completa(s).
            if f" {vnorm} " not in f" {texto} ":
                continue
            # Una variante de una sola palabra no puede ser parte de otra
            # variante mas larga ("access" dentro de "ms access").
            if " " not in vnorm and any(
                " " in otra and vnorm in otra
                for otra, _cod in self._variantes_por_cat.get(categoria, [])
            ):
                continue
            return Propuesta(codigo, "SUBCADENA", 0.75, variante)
        return None

    def _alias(self, categoria: str, texto: str) -> Propuesta | None:
        codigos = self._codigos.get(categoria, set())
        for forma in _formas_alias(texto):
            codigo = ALIAS_NORMALIZADO.get(forma)
            if codigo and codigo in codigos:
                return Propuesta(codigo, "ALIAS", 0.7, forma)
        return None

    # -- API --------------------------------------------------------------

    def propone(self, categoria: str, texto: str) -> Propuesta | None:
        """Propone el codigo canonico de un texto (o ``None``).

        ``categoria`` debe ser una de ``conceptos.CATEGORIAS_PERFIL_CONCEPTO``.
        """
        if categoria not in conceptos.CATEGORIAS_PERFIL_CONCEPTO:
            return None
        texto = _normaliza(texto)
        if not texto:
            return None
        for estrategia in (
            self._ex,
            self._slug,
            self._codigo,
            self._sufijo,
            self._alias,
            self._subcadena,
        ):
            propuesta = estrategia(categoria, texto)
            if propuesta is not None:
                return propuesta
        return None

    def propone_fact(self, fact: Mapping[str, Any]) -> Propuesta | None:
        """Propone el codigo de un fact, probando ``value_text`` y ``value_code``."""
        categoria = str(fact.get("category") or "")
        for campo in ("value_text", "value_code"):
            valor = fact.get(campo)
            if not valor:
                continue
            propuesta = self.propone(categoria, str(valor))
            if propuesta is not None:
                return propuesta
        return None


def resuelve_texto(
    connection: sqlite3.Connection,
    categoria: str,
    texto: str,
) -> tuple[str | None, str | None, float]:
    """Atajo: ``(codigo_canonico, estrategia, confianza)`` o ``(None, None, 0)``.

    Confirma la propuesta con ``conceptos.resolver`` (el punto unico): si el
    codigo propuesto no resuelve, devuelve ``None``. Nunca inventa.
    """
    mapeador = MapeadorConceptos(connection)
    propuesta = mapeador.propone(categoria, texto)
    if propuesta is None:
        return None, None, 0.0
    resueltos, _sin = conceptos.resolver(
        connection,
        [{"category": categoria, "value_code": propuesta.codigo_canonico}],
    )
    codigo = resueltos[0].get("codigo_canonico") if resueltos else None
    if not codigo:
        return None, None, 0.0
    return str(codigo), propuesta.estrategia, propuesta.confianza


def resuelve_fact(
    mapeador: MapeadorConceptos,
    fact: Mapping[str, Any],
) -> tuple[str | None, str | None, float]:
    """Resuelve el codigo canonico de un fact (implementacion unica).

    Primero intenta el ``value_code`` tal cual (puede ser el codigo que
    propuso la IA); si no, usa el mapeador (sufijo/subcadena/alias).
    En ambos casos ``conceptos.resolver`` CONFIRMA: es el punto unico.

    La usan la extraccion del perfil (``extraccion_perfil``) y la
    comparativa de motores (``cv_comparativa``): sin esto la comparativa
    mediria un post-proceso distinto al de produccion y **subestimaria** la
    resolubilidad (los alias y las estrategias del mapeador no contarian).
    """
    categoria = str(fact.get("category") or "")
    if categoria not in conceptos.CATEGORIAS_PERFIL_CONCEPTO:
        return None, None, 0.0

    resueltos, _sin = conceptos.resolver(mapeador.connection, [dict(fact)])
    codigo = resueltos[0].get("codigo_canonico") if resueltos else None
    if codigo:
        return str(codigo), "DIRECTO", 1.0

    propuesta = mapeador.propone_fact(fact)
    if propuesta is None:
        return None, None, 0.0
    resueltos, _sin = conceptos.resolver(
        mapeador.connection,
        [{"category": categoria, "value_code": propuesta.codigo_canonico}],
    )
    confirmado = resueltos[0].get("codigo_canonico") if resueltos else None
    if not confirmado:
        return None, None, 0.0
    return str(confirmado), propuesta.estrategia, propuesta.confianza
