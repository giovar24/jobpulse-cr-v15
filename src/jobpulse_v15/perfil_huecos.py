# -*- coding: utf-8 -*-
"""Huecos del perfil: lo que el corpus pide y el perfil no registra (SIN Tk).

Implementación **única** de la detección de huecos. La usan la pestaña
**Perfil** de la UI v2 (:mod:`jobpulse_v15.ui_v2.data.profile`) y la
herramienta de verificación ``tools/perfil_preguntas.py``. No hay una segunda
copia: si cambia la regla, cambia **aquí**.

Principios
----------
- **Agnóstico del titular**: todo se deriva de la BD cargada (lo que el
  *corpus* pide vs. lo que el *perfil* registra). No asume nada sobre la
  persona; sirve para cualquier perfil y cambia solo si cambian los datos.
- **Determinista**: es una consulta, no lo redacta la IA sesión a sesión.
- **Solo lectura**: no escribe nada (ni siquiera encola conceptos).
- **Relleno una sola vez**: se recalcula en cada llamada, así que lo que ya
  quedó registrado deja de aparecer como hueco (idempotente).
"""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass, field
from typing import Mapping

# Categorías que el motor del Paso 5 lee (matching.py): sin `codigo_canonico`
# las ignora en silencio. Las demás no generan hueco porque no las evalúa.
MOTOR_CATEGORIAS: tuple[str, ...] = ("skill", "language", "education", "license")

# Categorías "cerradas": el titular elige entre las variantes de la taxonomía
# (educación = escalera; licencia = tipo de licencia), no escribe libre.
CATEGORIAS_CERRADAS: frozenset[str] = frozenset({"education", "license"})


@dataclass(frozen=True)
class Hueco:
    """Un código que el corpus exige y el perfil no registra.

    **No es una lista de "skills que te faltan"**: es el inventario de lo
    que el corpus pide, para que el titular marque SOLO lo que tiene.
    """

    categoria: str
    codigo: str
    avisos: int
    niveles: tuple[str, ...] = ()
    calificadores: tuple[str, ...] = ()
    #: Afinidad con el perfil ya registrado (0..1). 0 = sin señal.
    afinidad: float = 0.0
    #: Nº de avisos que piden este código **junto** a alguna skill que el
    #: perfil ya tiene (o en las áreas marcadas).
    avisos_afines: int = 0

    @property
    def clave(self) -> str:
        return f"{self.categoria}:{self.codigo}"


@dataclass(frozen=True)
class Opcion:
    """Variante de la taxonomía para una categoría cerrada."""

    categoria: str
    codigo: str


@dataclass(frozen=True)
class HuecoSinCanonico:
    """Hecho de categoría motor guardado SIN código: el motor lo ignora."""

    categoria: str
    value_code: str
    value_text: str


@dataclass(frozen=True)
class HuecosPerfil:
    """Resultado completo del cálculo de huecos.

    OJO con la semántica: ``faltan`` NO es "lo que te falta" (el sistema no
    sabe qué tiene la persona). Es **el inventario de lo que el corpus
    pide**, para que el titular marque SOLO lo que realmente tiene. Por eso
    el orden es por **afinidad con el perfil ya registrado** (cercanía), no
    por volumen de avisos.
    """

    faltan: tuple[Hueco, ...] = ()
    opciones: tuple[Opcion, ...] = ()
    areas_catalogo: tuple[tuple[str, str], ...] = ()
    areas_marcadas: tuple[str, ...] = ()
    sin_canonico: tuple[HuecoSinCanonico, ...] = ()
    #: ``(categoria, codigo)`` que el titular reviso y decidio NO aplicar.
    descartados: tuple[tuple[str, str], ...] = ()
    avisos_evaluables: int = 0
    avisos_con_perfil: int = 0

    @property
    def total(self) -> int:
        """Huecos de categorías motor (sin contar áreas)."""
        return len(self.faltan)

    @property
    def vacios(self) -> bool:
        """¿No queda nada por registrar?"""
        return not self.faltan and not self.sin_canonico and bool(self.areas_marcadas)

    def por_categoria(self) -> Mapping[str, tuple[Hueco, ...]]:
        """Huecos agrupados por categoría, en el orden de ``MOTOR_CATEGORIAS``."""
        agrupado: dict[str, list[Hueco]] = {c: [] for c in MOTOR_CATEGORIAS}
        for hueco in self.faltan:
            agrupado.setdefault(hueco.categoria, []).append(hueco)
        return {c: tuple(v) for c, v in agrupado.items() if v}

    def resumen_linea(self) -> str:
        """Una línea tipo ``skill 272 · language 3 · education 1``."""
        partes = [
            f"{categoria} {len(huecos)}"
            for categoria, huecos in self.por_categoria().items()
        ]
        if not partes:
            return "sin huecos de categorías motor"
        return " · ".join(partes)


# ---------------------------------------------------------------------
# consultas
# ---------------------------------------------------------------------
def _requisitos_corpus(
    con: sqlite3.Connection, categoria: str
) -> list[tuple[str, int, str | None, str | None]]:
    """``(codigo, n_avisos, niveles, calificadores)`` evaluables del corpus.

    Solo lo que el motor puede evaluar: `codigo_canonico` presente y nivel
    distinto de `preferred` (preferred no bloquea ni entra al denominador).
    """
    return con.execute(
        """
        SELECT r.codigo_canonico,
               COUNT(DISTINCT a.job_id) AS n,
               GROUP_CONCAT(DISTINCT r.requirement_level),
               GROUP_CONCAT(DISTINCT COALESCE(r.qualifier, ''))
        FROM job_requirements r
        JOIN job_analysis a ON a.analysis_id = r.analysis_id
        WHERE a.is_current = 1
          AND r.category = ?
          AND r.requirement_level != 'preferred'
          AND r.codigo_canonico IS NOT NULL
        GROUP BY r.codigo_canonico
        ORDER BY n DESC, r.codigo_canonico
        """,
        (categoria,),
    ).fetchall()


def _perfil_codigos(con: sqlite3.Connection, categoria: str) -> set[str]:
    return {
        fila[0]
        for fila in con.execute(
            "SELECT DISTINCT codigo_canonico FROM candidate_profile_facts "
            "WHERE category = ? AND codigo_canonico IS NOT NULL",
            (categoria,),
        )
    }


def _variantes(con: sqlite3.Connection, categoria: str) -> tuple[str, ...]:
    """Variantes de la taxonomía (para redactar la pregunta cerrada)."""
    return tuple(
        fila[0]
        for fila in con.execute(
            "SELECT DISTINCT variante FROM concepto "
            "WHERE categoria = ? AND activa = 1 ORDER BY variante",
            (categoria,),
        )
    )


def _codigos_perfil_todas(con: sqlite3.Connection) -> set[str]:
    """Códigos canónicos de TODAS las categorías que el motor lee."""
    return {
        fila[0]
        for fila in con.execute(
            "SELECT DISTINCT codigo_canonico FROM candidate_profile_facts "
            "WHERE codigo_canonico IS NOT NULL AND category IN "
            "('skill','language','education','license')"
        )
    }


def _areas_marcadas(con: sqlite3.Connection) -> set[str]:
    return {
        fila[0]
        for fila in con.execute(
            "SELECT value_code FROM candidate_profile_facts "
            "WHERE category = 'area'"
        )
    }


def _codigos_descartados(con: sqlite3.Connection, categoria: str) -> set[str]:
    """Codigos que el titular reviso y decidio NO aplicar («no aplica»).

    Vive en ``profile_hole_decision`` (migracion 029). La tabla puede no
    existir si la BD se abre en modo lectura sin migrar (algunos ``tools/``
    lo hacen): en ese caso no hay descartes que aplicar, no es un error.
    """
    existe = con.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' "
        "AND name = 'profile_hole_decision'"
    ).fetchone()
    if not existe:
        return set()
    return {
        fila[0]
        for fila in con.execute(
            "SELECT codigo FROM profile_hole_decision WHERE categoria = ?",
            (categoria,),
        )
    }


def _afinidad(
    con: sqlite3.Connection,
    categoria: str,
    codigos_perfil: set[str],
    areas_marcadas: set[str],
) -> dict[str, tuple[int, int]]:
    """Afinidad de cada código del corpus con el perfil ya registrado.

    Devuelve ``{codigo: (avisos_afines, avisos_totales)}``.

    "Afín" = un aviso que pide ese código Y **además** pide alguna
    competencia que el perfil ya tiene (o pertenece a un área marcada por
    el titular). Sirve para ORDENAR el inventario del corpus por
    cercanía al perfil, no para decidir si algo falta.

    Es determinista y agnóstico del titular: sale de lo que la BD tiene.
    Todo se resuelve en **dos consultas** (no una por código): el corpus
    tiene miles de requisitos y un N+1 aquí sería lento en cada apertura
    del diálogo.
    """
    if categoria not in ("skill", "language", "education", "license"):
        return {}

    # Códigos "vecinos" del perfil: las skills ya registradas.
    vecinos = sorted(
        codigo for codigo in codigos_perfil
        if _codigo_de_categoria(con, codigo) == "skill"
    )

    totales: dict[str, int] = {}
    for fila in con.execute(
        """
        SELECT r.codigo_canonico, COUNT(DISTINCT a.job_id)
        FROM job_requirements r
        JOIN job_analysis a ON a.analysis_id = r.analysis_id
        WHERE a.is_current = 1
          AND r.category = ?
          AND r.requirement_level != 'preferred'
          AND r.codigo_canonico IS NOT NULL
        GROUP BY r.codigo_canonico
        """,
        (categoria,),
    ):
        totales[fila[0]] = int(fila[1] or 0)

    if not totales:
        return {}
    if not vecinos and not areas_marcadas:
        return {codigo: (0, total) for codigo, total in totales.items()}

    # Una sola pasada: para cada par (código del hueco, skill vecina del
    # perfil) se cuentan los avisos que comparten.
    afin: dict[str, int] = {}
    if vecinos:
        marcadores = ",".join("?" * len(vecinos))
        for codigo, n in con.execute(
            f"""
            SELECT DISTINCT r1.codigo_canonico, COUNT(DISTINCT r1.job_id)
            FROM (
                SELECT a.job_id AS job_id, r.codigo_canonico AS codigo_canonico
                FROM job_requirements r
                JOIN job_analysis a ON a.analysis_id = r.analysis_id
                WHERE a.is_current = 1
                  AND r.category = ?
                  AND r.requirement_level != 'preferred'
                  AND r.codigo_canonico IS NOT NULL
            ) r1
            JOIN (
                SELECT DISTINCT a.job_id AS job_id, r.codigo_canonico AS codigo_canonico
                FROM job_requirements r
                JOIN job_analysis a ON a.analysis_id = r.analysis_id
                WHERE a.is_current = 1
                  AND r.category = 'skill'
                  AND r.requirement_level != 'preferred'
                  AND r.codigo_canonico IN ({marcadores})
            ) r2 ON r2.job_id = r1.job_id
            GROUP BY r1.codigo_canonico
            """,
            (categoria, *vecinos),
        ):
            afin[codigo] = int(n or 0)

    # Los avisos en un área marcada por el titular también son "afines".
    if areas_marcadas:
        marcadores = ",".join("?" * len(sorted(areas_marcadas)))
        for codigo, n in con.execute(
            f"""
            SELECT r.codigo_canonico, COUNT(DISTINCT a.job_id)
            FROM job_requirements r
            JOIN job_analysis a ON a.analysis_id = r.analysis_id
            JOIN job_area ja ON ja.job_id = a.job_id
            WHERE a.is_current = 1
              AND r.category = ?
              AND r.requirement_level != 'preferred'
              AND r.codigo_canonico IS NOT NULL
              AND ja.area_codigo IN ({marcadores})
            GROUP BY r.codigo_canonico
            """,
            (categoria, *sorted(areas_marcadas)),
        ):
            afin[codigo] = min(
                totales.get(codigo, 0), afin.get(codigo, 0) + int(n or 0)
            )

    return {
        codigo: (afin.get(codigo, 0), total)
        for codigo, total in totales.items()
    }


def _codigo_de_categoria(con: sqlite3.Connection, codigo: str) -> str | None:
    """Categoría de un código canónico (``None`` si no existe)."""
    fila = con.execute(
        "SELECT categoria FROM concepto WHERE codigo_canonico = ? LIMIT 1",
        (codigo,),
    ).fetchone()
    return fila[0] if fila else None


def _partir(texto: str | None) -> tuple[str, ...]:
    return tuple(sorted(x for x in (texto or "").split(",") if x))


# ---------------------------------------------------------------------
# API
# ---------------------------------------------------------------------
def calcular_huecos(con: sqlite3.Connection) -> HuecosPerfil:
    """Calcula los huecos del perfil contra el corpus de esa BD.

    ``con`` puede abrirse en modo lectura (``file:...?mode=ro``): esta
    función **nunca escribe**.
    """
    faltan: list[Hueco] = []
    opciones: list[Opcion] = []
    descartados: list[tuple[str, str]] = []

    codigos_perfil = _codigos_perfil_todas(con)
    areas_del_perfil = _areas_marcadas(con)

    for categoria in MOTOR_CATEGORIAS:
        perfil = _perfil_codigos(con, categoria)
        no_aplica = _codigos_descartados(con, categoria)
        descartados.extend((categoria, codigo) for codigo in sorted(no_aplica))
        afinidad = _afinidad(con, categoria, codigos_perfil, areas_del_perfil)
        for codigo, avisos, niveles, calificadores in _requisitos_corpus(
            con, categoria
        ):
            # Ya registrado por el titular, o revisado y descartado por el:
            # no es un hueco. (El descarte NO es un hecho: el motor sigue sin
            # verlo, pero el flujo deja de preguntarlo.)
            if codigo in perfil or codigo in no_aplica:
                continue
            afin, _total = afinidad.get(codigo, (0, avisos))
            # Afinidad normalizada: cuántos avisos comparten contexto con
            # lo que el perfil ya tiene, sobre el total de avisos que
            # piden ese código.
            peso = (afin / avisos) if avisos else 0.0
            faltan.append(
                Hueco(
                    categoria=categoria,
                    codigo=codigo,
                    avisos=int(avisos),
                    niveles=_partir(niveles),
                    calificadores=_partir(calificadores),
                    afinidad=round(peso, 4),
                    avisos_afines=int(afin),
                )
            )
        # ORDEN: primero por afinidad con el perfil (desc), luego por
        # volumen de avisos (desc). El inventario del corpus se ordena por
        # CERCANÍA al perfil, no por "lo que más falta te parece".
        faltan.sort(key=lambda h: (-h.afinidad, -h.avisos, h.codigo))
        if categoria in CATEGORIAS_CERRADAS:
            opciones.extend(
                Opcion(categoria=categoria, codigo=v)
                for v in _variantes(con, categoria)
            )

    areas_marcadas = tuple(
        fila[0]
        for fila in con.execute(
            "SELECT value_code FROM candidate_profile_facts "
            "WHERE category = 'area' ORDER BY value_code"
        )
    )
    areas_catalogo = tuple(
        (fila[0], fila[1])
        for fila in con.execute(
            "SELECT codigo, nombre FROM area WHERE activa = 1 "
            "ORDER BY orden, codigo"
        )
    )

    sin_canonico = tuple(
        HuecoSinCanonico(
            categoria=fila[0],
            value_code=fila[1] or "",
            value_text=fila[2] or "",
        )
        for fila in con.execute(
            """
            SELECT category, value_code, value_text
            FROM candidate_profile_facts
            WHERE category IN ('skill','language','education','license')
              AND codigo_canonico IS NULL
            ORDER BY category, value_code
            """
        )
    )

    avisos_evaluables = con.execute(
        """
        SELECT COUNT(DISTINCT a.job_id)
        FROM job_requirements r
        JOIN job_analysis a ON a.analysis_id = r.analysis_id
        WHERE a.is_current = 1
          AND r.category IN ('skill','language','education','license')
          AND r.requirement_level != 'preferred'
          AND r.codigo_canonico IS NOT NULL
        """
    ).fetchone()[0]

    avisos_con_perfil = con.execute(
        "SELECT COUNT(*) FROM candidate_profile_facts"
    ).fetchone()[0]

    return HuecosPerfil(
        faltan=tuple(faltan),
        opciones=tuple(opciones),
        areas_catalogo=areas_catalogo,
        areas_marcadas=areas_marcadas,
        sin_canonico=sin_canonico,
        descartados=tuple(descartados),
        avisos_evaluables=int(avisos_evaluables or 0),
        avisos_con_perfil=int(avisos_con_perfil or 0),
    )


# ---------------------------------------------------------------------
# Auto-resolucion desde el CV (el sistema NO pregunta por hueco)
# ---------------------------------------------------------------------
#: Contexto (caracteres) que se muestra alrededor de la evidencia en el CV.
CONTEXTO_EVIDENCIA = 70

#: Variante minima para buscar en el CV (evita falsos positivos de 1-2
#: letras, p. ej. un codigo corto que casaria con cualquier palabra).
LONGITUD_MINIMA_VARIANTE = 3


@dataclass(frozen=True)
class HuecoResuelto:
    """Un hueco que el CV ya cubre (evidencia literal en el texto).

    El sistema lo auto-llena SIN preguntar: si el CV menciona la
    competencia, la tiene. La ``evidencia`` es el contexto alrededor de la
    mención, para que la revision (si la hay) sea instantanea.
    """

    hueco: Hueco
    #: La variante de la taxonomía encontrada en el CV.
    variante: str
    #: Contexto literal alrededor de la mención (para revisión).
    evidencia: str


def _variantes_del_codigo(con: sqlite3.Connection, codigo: str) -> tuple[str, ...]:
    """Variantes legibles de un código canónico, de la más larga a la más corta.

    Se buscan en el CV para saber si la persona realmente menciona esa
    competencia. Las variantes muy cortas (< ``LONGITUD_MINIMA_VARIANTE``)
    se descartan: casarian con cualquier palabra.
    """
    return tuple(
        fila[0]
        for fila in con.execute(
            "SELECT DISTINCT variante FROM concepto "
            "WHERE codigo_canonico = ? AND activa = 1 "
            "ORDER BY LENGTH(variante) DESC, variante",
            (codigo,),
        )
        if fila[0] and len(fila[0].strip()) >= LONGITUD_MINIMA_VARIANTE
    )


def _buscar_en_cv(
    hueco: Hueco, cv_text: str, variantes: tuple[str, ...]
) -> tuple[str | None, str]:
    """Busca un hueco en el texto del CV.

    Usa límites de palabra (``\\b``) para evitar falsos positivos: un
    ``ocr`` no debe casar dentro de ``microscope``. Devuelve la variante
    encontrada y su contexto, o ``(None, "")`` si el CV no lo menciona.
    """
    texto = cv_text or ""
    if not texto.strip():
        return None, ""
    for variante in variantes:
        # `re.escape` porque las variantes pueden traer caracteres
        # regex (p. ej. "c++", "node.js").
        patron = re.compile(rf"\b{re.escape(variante)}\b", re.IGNORECASE)
        match = patron.search(texto)
        if match:
            inicio = max(0, match.start() - CONTEXTO_EVIDENCIA)
            fin = min(len(texto), match.end() + CONTEXTO_EVIDENCIA)
            evidencia = " ".join(texto[inicio:fin].split())
            return variante, evidencia
    return None, ""


def huecos_resueltos_por_cv(
    con: sqlite3.Connection, cv_text: str
) -> tuple[tuple[HuecoResuelto, ...], tuple[Hueco, ...]]:
    """Separa los huecos en los que el CV ya cubre y los genuinos.

    **El sistema NO pregunta por cada hueco**: si el CV menciona la
    competencia (evidencia literal con límites de palabra), se auto-llena.
    Si no la menciona, el hueco es genuino y queda abierto (sin preguntar).

    Es determinista y de solo lectura: no escribe nada en la BD. El caller
    decide qué hacer con cada lista (guardar los resueltos, mostrar los
    genuinos).

    Args:
        con: conexión a la BD (solo lectura).
        cv_text: texto completo del CV, ya leído por el caller
            (:func:`jobpulse_v15.candidate_profile.read_cv_text`).

    Returns:
        ``(resueltos, genuinos)``: los huecos que el CV cubre (con su
        evidencia) y los que siguen abiertos.
    """
    huecos = calcular_huecos(con)
    resueltos: list[HuecoResuelto] = []
    genuinos: list[Hueco] = []
    # Cache de variantes por codigo (varios huecos pueden compartir codigo
    # en categorias distintas; en la practica es 1-2 llamadas por hueco).
    cache: dict[str, tuple[str, ...]] = {}
    for hueco in huecos.faltan:
        variantes = cache.get(hueco.codigo)
        if variantes is None:
            variantes = _variantes_del_codigo(con, hueco.codigo)
            cache[hueco.codigo] = variantes
        variante, evidencia = _buscar_en_cv(hueco, cv_text, variantes)
        if variante:
            resueltos.append(
                HuecoResuelto(hueco=hueco, variante=variante, evidencia=evidencia)
            )
        else:
            genuinos.append(hueco)
    return tuple(resueltos), tuple(genuinos)
