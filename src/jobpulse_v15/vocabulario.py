# -*- coding: utf-8 -*-
"""Vocabulario canonico de la taxonomia, para usarlo como contexto de la IA.

Por que existe
--------------
El aviso y el CV pueden describir la MISMA competencia con palabras
distintas y en distinto idioma:

===============  ==========================  ======================
aviso (inglés)   CV (español)                codigo canonico
===============  ==========================  ======================
"customer        "Atención al cliente"       atencion-al-cliente
 support"                                        (atencion-al-cliente)
"data analysis"  "Análisis de datos"         analisis-de-datos
"configuration"  "Configuración"             configuracion
===============  ==========================  ======================

No hace falta traducir nada: el matching compara CODIGOS, no cadenas. Lo
que hace falta es que la extraccion del CV llegue al mismo codigo. Para
eso, la IA necesita saber QUE CONCEPTOS existen y con QUE nombres se
llaman (en ambos idiomas, tal como estan en la taxonomia).

Este modulo construye ese contexto: los codigos canonicos con sus
variantes reales, agrupados por categoria. Es de SOLO LECTURA sobre la
tabla ``concepto``.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Iterable, Sequence

from jobpulse_v15 import conceptos

#: Cuantas variantes se muestran por codigo (las mas cortas y representativas).
MAX_VARIANTES_POR_CODIGO = 4


@dataclass
class Vocabulario:
    """Vocabulario canonico de una categoria, listo para el prompt."""

    categoria: str
    #: codigo -> variantes (las que la taxonomia conoce de verdad).
    codigos: dict[str, list[str]] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return len(self.codigos)

    def para_prompt(self, *, maximo: int | None = None, por_linea: int = 4) -> str:
        """El bloque de texto que se mete en el prompt.

        Formato: ``codigo: variante1 | variante2 | ...`` — una linea por
        codigo, agrupando en ``por_linea`` codigos por linea para que el
        prompt no quede gigante.
        """
        codigos = sorted(self.codigos)
        if maximo is not None:
            codigos = codigos[:maximo]
        lineas: list[str] = []
        for i in range(0, len(codigos), por_linea):
            grupo = codigos[i: i + por_linea]
            partes = []
            for codigo in grupo:
                variantes = self.codigos[codigo]
                texto = codigo
                if variantes:
                    texto = f"{codigo} ({', '.join(variantes)})"
                partes.append(texto)
            lineas.append("; ".join(partes))
        return "\n".join(lineas)


def carga_vocabulario(
    connection: sqlite3.Connection,
    categoria: str,
    *,
    solo_codigos_en_uso: bool = False,
) -> Vocabulario:
    """Carga el vocabulario canonico de una categoria.

    Args:
        categoria: "skill" | "language" | "education" | "license".
        solo_codigos_en_uso: si es True, incluye solo los codigos que el
            CORPUS realmente pide (los que un aviso puede requerir). Sin
            esto, el prompt seria enormous (775 conceptos) y el modelo se
            perderia; con esto son los ~283 que el corpus usa de verdad.

    Returns:
        ``Vocabulario`` con ``codigo -> variantes``.
    """
    variantes_por_codigo: dict[str, list[str]] = {}
    try:
        filas = connection.execute(
            """
            SELECT variante, codigo_canonico
            FROM concepto
            WHERE categoria = ? AND activa = 1 AND codigo_canonico IS NOT NULL
            """,
            (categoria,),
        ).fetchall()
    except sqlite3.OperationalError:
        return Vocabulario(categoria=categoria)

    for variante, codigo in filas:
        if not codigo:
            continue
        lista = variantes_por_codigo.setdefault(codigo, [])
        if variante and variante not in lista:
            lista.append(variante)

    if solo_codigos_en_uso:
        en_uso = _codigos_en_uso(connection, categoria)
        if en_uso:
            variantes_por_codigo = {
                codigo: vars_
                for codigo, vars_ in variantes_por_codigo.items()
                if codigo in en_uso
            }

    # Variantes mas cortas primero: son las mas representativas ("sap" antes
    # que "sap reporting tools").
    for codigo, vars_ in variantes_por_codigo.items():
        vars_.sort(key=lambda v: (len(v), v))

    return Vocabulario(categoria=categoria, codigos=variantes_por_codigo)


def _codigos_en_uso(connection: sqlite3.Connection, categoria: str) -> set[str]:
    """Codigos canonicos que el CORPUS pide de verdad (requisitos vigentes).

    Se leen de ``job_requirements`` (los requisitos que el motor evalua).
    Si la consulta falla (BD minima en tests), se devuelve vacio y el
    llamador usa la taxonomia completa.
    """
    try:
        filas = connection.execute(
            """
            SELECT DISTINCT codigo_canonico
            FROM job_requirements
            WHERE category = ? AND codigo_canonico IS NOT NULL
            """,
            (categoria,),
        ).fetchall()
    except sqlite3.OperationalError:
        return set()
    return {str(f[0]) for f in filas if f[0]}


def contexto_vocabulario(
    connection: sqlite3.Connection,
    categoria: str,
    *,
    maximo: int | None = None,
    solo_codigos_en_uso: bool = True,
) -> str:
    """Bloque de texto con el vocabulario, listo para pegar en un prompt."""
    vocabulario = carga_vocabulario(
        connection, categoria, solo_codigos_en_uso=solo_codigos_en_uso
    )
    if not vocabulario.total:
        return ""
    return vocabulario.para_prompt(maximo=maximo)
