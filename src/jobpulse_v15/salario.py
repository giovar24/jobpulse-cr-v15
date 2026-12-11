# -*- coding: utf-8 -*-
"""Señal de SALARIO declarada en el texto de un aviso.

FUENTE ÚNICA de la regla "este aviso declara su compensacion": la usan

- el extractor con IA (:mod:`jobpulse_v15.ia_enrichment`) para decidir si
  dispara el prompt de salario, y
- el contador de huecos (:mod:`jobpulse_v15.ia_estado`) para saber si el
  salario sigue pendiente.

Ambas usan EXACTAMENTE la misma regla: si no, el panel diria "pendiente"
mientras el extractor no trabaja, o al reves.

POR QUE EXISTE (bug corregido el 2026-11-01)
--------------------------------------------
El prompt de salario solo se disparaba si el aviso traia el campo
``salary_raw`` de la FUENTE. Las APIs de empleo casi nunca lo traen: en la
corrida por la UI del 2026-11-01, **0 de 354** avisos lo traian, y por eso
``salary_min`` quedo en 0 % ... aunque 14 avisos SI declaran la
compensacion en el texto ("Estimated base salary: $19,984,600 CRC annually",
"Compensation is of 420,000 colones per month", "Hourly Rate: $10 to $23
USD per hour"). La puerta era el bug: no faltaba el dato.

LA REGLA
--------
Un aviso declara salario si en la MISMA frase (a menos de 80 caracteres, sin
cruzar un punto) hay

1. una MARCA literal de compensacion ("compensation", "salary", "salario",
   "remuneracion", "wage", "hourly rate", "pay range", "base pay",
   "stipend", "honorarios", "sueldo"), y
2. una CIFRA con moneda ("$20,000", "₡ 625000", "420,000 colones",
   "USD 1,400").

Las tres condiciones juntas (marca + cifra + moneda) evitan los falsos
positivos que la version anterior (marca + moneda, en cualquier punto del
aviso) dejaba pasar:

- "Compensation: Paid in USD" / "Compensation & Benefits USD" (sin cifra),
- "your proposed ... hourly rate in USD" (le pide la tarifa al CANDIDATO),
- "raised $26 million in Series B financing" junto a un "salary" lejano
  (cifra de funding, no del puesto).

Cual de las cifras es el salario lo juzga el modelo; aqui solo se decide si
el aviso MERECE pasar por el prompt.
"""
from __future__ import annotations

import re
import sqlite3
import unicodedata
from typing import Optional

# ─── La lista (fuente unica) ───

PALABRAS_SALARIO = (
    "compensation",
    "compensacion",
    "salary",
    "salaries",
    "salario",
    "remuneración",
    "earn",
    "wage",
    "wages",
    "hourly rate",
    "pay rate",
    "pay range",
    "salary range",
    "base pay",
    "stipend",
    "honorarios",
    "sueldo",
)

MARCAS_MONEDA = (
    "$",
    "₡",
    "€",
    "usd",
    "crc",
    "colones",
    "dólares",
)

# Variantes acentuadas admitidas al comparar (tolerancia a como lo escribe
# cada tablero: "remuneracion" / "remuneración", "dolares" / "dólares").
_VARIANTES = {
    "a": "aáäâà",
    "e": "eéëêè",
    "i": "iíïîì",
    "o": "oóöôò",
    "u": "uúüûù",
    "n": "nñ",
}


def _patron_tolerante(palabra: str) -> str:
    """Regex que acepta la palabra con o sin acento ("dolares"/"dólares")."""
    partes: list[str] = []
    for caracter in palabra.casefold():
        descompuesto = unicodedata.normalize("NFKD", caracter)
        if len(descompuesto) > 1:
            # letra acentuada: se admiten TODAS sus variantes ("o", "ó", ...)
            base = descompuesto[0]
            partes.append(f"[{_VARIANTES.get(base, base)}]")
        elif caracter in _VARIANTES:
            partes.append(f"[{_VARIANTES[caracter]}]")
        else:
            partes.append(re.escape(caracter))
    return "".join(partes)


def _prefijo_ascii(palabra: str, minimo: int = 4) -> str:
    """Prefijo sin acento de la palabra ("remuneración" -> "remuneraci").

    El SQL no puede normalizar acentos: el fragmento se corta ANTES de la
    letra acentuada para que '%remuneraci%' cubra las dos escrituras. Si
    el prefijo queda muy corto ("dólares" -> "d") se usa la palabra entera
    sin acento y el fragmento extra "%lares%" cubre la version acentuada.
    """
    salida: list[str] = []
    for caracter in palabra.casefold():
        if len(unicodedata.normalize("NFKD", caracter)) > 1:
            break
        salida.append(caracter)
    prefijo = "".join(salida)
    if len(prefijo) < minimo:
        descompuesto = unicodedata.normalize("NFKD", palabra)
        return "".join(
            caracter for caracter in descompuesto if not unicodedata.combining(caracter)
        ).casefold()
    return prefijo


_RE_SALARIO = re.compile(
    r"\b(?:" + "|".join(_patron_tolerante(p) for p in PALABRAS_SALARIO) + r")\b",
    re.IGNORECASE,
)
# Una CIFRA con moneda pegada ("$20,000", "₡ 625000", "420,000 colones",
# "USD 1,400"). Un numero suelto no cuenta: "20,000 restaurant owners" o
# "we've raised $26 million" no son el salario del puesto.
_RE_MONTO = re.compile(
    r"(?:["
    + re.escape("".join(m for m in MARCAS_MONEDA if not m.isalpha()))
    + r"]\s*\d[\d.,]*"
    r"|\d[\d.,]*\s*(?:" + "|".join(_patron_tolerante(m) for m in MARCAS_MONEDA if m.isalpha()) + r")\b"
    r"|\b(?:" + "|".join(_patron_tolerante(m) for m in ("usd", "crc")) + r")\b\s*\d[\d.,]*)",
    re.IGNORECASE,
)

# Distancia maxima entre la marca de salario y la cifra: la misma frase.
# "estimated base salary for this role is $19,984,600 CRC annually" = 40
# chars; "Salary: ₡ 625000" = 8. Cruzar un punto (o 80 chars) separa dos
# frases distintas ("Competitive salary. We raised $200 million.").
VENTANA_MONTO = 80

# Fragmentos SQL equivalentes a las listas de arriba.
_FRAGMENTOS_SALARIO_SQL = tuple(
    f"%{_prefijo_ascii(palabra)}%" for palabra in PALABRAS_SALARIO
)
# Fragmentos SQL equivalentes a las listas de arriba. OJO: no se anade un
# fragmento "lares" (suena a "dolares" acentuado) porque tambien aparece
# dentro de "salaries" y de "salary certificates": dos avisos sin cifra
# (el de Abbott con "base pay is N/A" y una licitacion de consultoria con
# "honorarios") contaban como si declararan salario.

# El MISMO regex de Python, usado por la funcion RE() que se registra en la
# conexion SQLite (ver ``registrar_funciones``): asi el panel de la UI y el
# extractor NO pueden discrepar. Con LIKE habia diferencias ("%earn%"
# encuentra "learning", "%pay%" encuentra "payroll").
_PATRON_SALARIO_Y_MONTO = (
    r"(?:" + _RE_SALARIO.pattern + r")[^.]{0," + str(VENTANA_MONTO) + r"}?(?:"
    + _RE_MONTO.pattern + r")"
    r"|(?:" + _RE_MONTO.pattern + r")[^.]{0," + str(VENTANA_MONTO) + r"}?(?:"
    + _RE_SALARIO.pattern + r")"
)
# Nombre historico (lo usaban los tests y el predicado SQL): mismo patron.
_PATRON_SALARIO_Y_MONEDA = _PATRON_SALARIO_Y_MONTO

_RE_SALARIO_Y_MONTO = re.compile(_PATRON_SALARIO_Y_MONTO, re.IGNORECASE)


def _re_sql(patron: str | None, valor: str | None) -> int:
    """Implementacion de la funcion SQLite RE(patron, texto)."""
    if not patron or valor is None:
        return 0
    try:
        return 1 if re.search(patron, str(valor), re.IGNORECASE) else 0
    except re.error:
        return 0


def _es_relleno_sql(valor: Optional[str]) -> int:
    """Implementacion de la funcion SQLite ES_RELLENO_SALARIO(texto).

    1 si el texto es un salario de RELLENO ("₡1 - ₡1", "$1"): un marcador
    de posicion, no una compensacion. Llama a la MISMA funcion que el
    Python, para que el SQL y el extractor no puedan discrepar.
    """
    return 1 if es_salario_de_relleno(valor) else 0


def registrar_funciones(con: sqlite3.Connection) -> None:
    """Registra RE(patron, texto) y ES_RELLENO_SALARIO(texto) en SQLite.

    Sin estas funciones, los predicados SQL del panel no se pueden ejecutar.
    Las registra ``ia_estado`` en su conexion.
    """
    con.create_function("RE", 2, _re_sql, deterministic=True)
    con.create_function(
        "ES_RELLENO_SALARIO", 1, _es_relleno_sql, deterministic=True
    )


def declara_salario(*textos: Optional[str]) -> bool:
    """True si el aviso DECLARA su compensacion (marca + cifra + moneda).

    Acepta varios textos (descripcion, requisitos) y basta con que uno de
    ellos declare el salario.
    """
    for texto in textos:
        if not texto:
            continue
        if _RE_SALARIO_Y_MONTO.search(texto):
            return True
    return False


def _cifras_declaradas(texto: str):
    """Cifras monetarias cuya frase SI declara salario (yield del match)."""
    for cifra in _RE_MONTO.finditer(texto):
        inicio = max(0, cifra.start() - VENTANA_MONTO)
        fin = min(len(texto), cifra.end() + VENTANA_MONTO)
        if _RE_SALARIO_Y_MONTO.search(texto[inicio:fin]) is None:
            continue
        yield cifra


def contexto_salario(
    *textos: Optional[str], ventana: int = 700, max_fragmentos: int = 2
) -> Optional[str]:
    """Fragmento(s) del texto alrededor de la CIFRA del salario.

    El modelo local ve una ventana corta: si la seccion de compensacion
    esta al final de un aviso largo (caso tipico: va despues de "What You
    Will Do"), mandarle solo los primeros 2000 caracteres perderia el
    dato. Aqui se recorta el texto alrededor de la CIFRA (no de la palabra
    "salary"): una marca sin cifra cercana no es un dato y no debe gastar
    uno de los dos fragmentos.

    Antes se centraba en la palabra: en un aviso con "salary" en una frase
    de relleno los dos fragmentos se gastaban ahi y el modelo nunca veia la
    cifra real ("The estimated base salary for this role is $19,984,600 CRC
    annually" se quedo sin extraer en la corrida del 2026-11-01).
    """
    fragmentos: list[str] = []
    for texto in textos:
        if not texto:
            continue
        for cifra in _cifras_declaradas(texto):
            inicio = max(0, cifra.start() - ventana // 2)
            fin = min(len(texto), cifra.end() + ventana)
            fragmento = " ".join(texto[inicio:fin].split())
            if fragmento and fragmento not in fragmentos:
                fragmentos.append(fragmento)
            if len(fragmentos) >= max_fragmentos:
                return "\n...\n".join(fragmentos)
    return "\n...\n".join(fragmentos) if fragmentos else None


def predicado_sql_hueco() -> str:
    """SQL: el aviso TODAVIA no tiene salario y su texto declara uno.

    Es la condicion de "hueco pendiente" que usa ``ia_estado`` (el panel
    de la UI) y la del extractor: misma regla, mismo regex (la funcion RE
    la registra ``ia_estado`` en su conexion SQLite).

    El campo de la fuente solo cuenta si NO es relleno: "₡1 - ₡1" no es un
    dato (decision del usuario 2026-12-10), asi que no genera un hueco
    pendiente. Lo que SI lo genera es el TEXTO: el caso real es que la
    persona no supo poner el salario en la casilla y lo dejo en la
    descripcion ("El salario es de $20,000 USD anuales"). Por eso las dos
    ramas van con OR: el campo real O la declaracion en el texto.
    """
    return (
        "salary_min IS NULL AND ("
        "(TRIM(COALESCE(salary_raw,'')) <> '' AND NOT ES_RELLENO_SALARIO(salary_raw))"
        f" OR RE('{_PATRON_SALARIO_Y_MONEDA}', "
        "COALESCE(description_raw,'') || ' ' || COALESCE(requirements_raw,''))"
        ")"
    )


# ─── El salario de RELLENO (no es un dato) ───
#
# ANE publica el rango "₡1 - ₡1" en casi todos sus avisos: es un MARCADOR
# de posicion, no una compensacion. Antes el contador (``ia_estado``) lo
# sabia (``_RE_SALARIO_FALSO``) pero el EXTRACTOR no: como ``salary_raw``
# era truthy, se consultaba al modelo, que respondia ``salary_min=1`` y el
# valor basura quedaba guardado en ``jobs.salary_min`` (18 avisos de ANE
# medidos en la BD real el 2026-12-09; la migracion 034 los limpio).
#
# La regla vive AQUI (modulo de la fuente unica del salario) para que el
# contador y el extractor no puedan discrepar: el mismo patron decide en los
# dos lados.
#
# Que se considera relleno: un rango en colones/dolares/euros cuyo MINIMO
# es un numero de un digito (o de menos de tres cifras). "₡1 - ₡1",
# "₡111 - ₡111" y "₡1 - ₡2" son relleno. "₡1000 - ₡2000" NO lo es: son
# mil colones, una cifra real (aunque modesta).
_RE_RANGO_RELLENO = re.compile(
    r"^[₡$€]?\s*(\d{1,3})\s*[-–—]\s*[₡$€]?\s*(\d{1,3})\s*$"
)

# Un MONTO SUELTO (sin rango) tambien puede ser un marcador: "$1", "€5",
# "₡111". Nadie cobra 1 colon al mes, asi que la cifra es un "no dato"
# disfrazado. Mismo corte que el rango: 1-3 digitos.
#
# El "mil" de Elempleo ("¢ 250 mil", "¢ 550 a 650 mil") NO entra aqui: son
# 250.000-650.000 colones, un salario REAL. Por eso el patron exige que el
# texto sea SOLO la cifra con su moneda: si hay palabras ("mil", "por mes",
# "USD") el monto no se interpreta como relleno.
#
# OJO con el DOLAR/EURO: "$15" puede ser una tarifa POR HORA real (medido
# el 2026-12-10: el caso de Workable "Earn $15 USD per hour" llega por la
# DESCRIPCION, no por el campo, pero una fuente podria escribirlo en la
# casilla). Por eso en dolares/euros SOLO se descarta un monto de 1 DIGITO
# ("$1", "€9"); en colones (₡) el corte es de 3, porque 111 colones no es
# un salario en ninguna moneda.
_RE_MONTO_RELLENO = re.compile(r"^([₡$€])\s*(\d{1,3})\s*$")

#: Maximo de digitos que se considera relleno, por moneda (inclusive).
#: El fallback (1) es el mas conservador: ante una moneda desconocida se
#: descarta solo un monto de un digito, que es inequivocamente un marcador.
_MAX_DIGITOS_RELLENO = {"₡": 3, "$": 1, "€": 1}


def es_salario_de_relleno(salary_raw: Optional[str]) -> bool:
    """True si el ``salary_raw`` es un MARCADOR, no una compensacion real.

    "₡1 - ₡1" (y sus variantes "₡111 - ₡111", "₡1 - ₡2") no son un dato:
    ningun puesto paga 1 colon. El valor no debe extraerse ni guardarse.

    Tampoco lo es un MONTO SUELTO ("$1", "€5", "₡111"): es el mismo
    marcador, solo que sin el rango. La persona que publico el aviso no
    quiso o no supo poner el salario (medido el 2026-12-10).

    OJO: 4+ cifras SI son reales ("₡1000 - ₡2000", "₡50000 - ₡50000"), y los
    formatos con palabras tampoco ("¢ 250 mil" son 250.000 colones reales).
    En dolares y euros el corte es mas bajo (1 digito) porque "$15" puede
    ser una tarifa por hora legitima.
    """
    if not salary_raw:
        return False
    texto = str(salary_raw).strip()

    match = _RE_RANGO_RELLENO.match(texto)
    if match is not None:
        # Ambas cifras del rango son de tres cifras o menos: relleno.
        return len(match.group(1)) <= 3 and len(match.group(2)) <= 3

    # MONTO SUELTO: moneda + cifras y nada mas.
    match = _RE_MONTO_RELLENO.match(texto)
    if match is not None:
        moneda, cifras = match.group(1), match.group(2)
        return len(cifras) <= _MAX_DIGITOS_RELLENO.get(moneda, 1)

    return False
