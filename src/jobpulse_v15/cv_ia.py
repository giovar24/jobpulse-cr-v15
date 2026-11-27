# -*- coding: utf-8 -*-
"""Capa IA para extraer el perfil (harvard-ats-v1) desde el texto de un CV.

Complementa al extractor de reglas (candidate_profile.extract_candidate_profile):
las reglas leen ofertas y de los CVs solo sacan idiomas/años; el modelo local
(Gemma, llama.cpp) entiende la estructura del CV y rellena todas las secciones.

Flujo: read_cv_text (PDF/DOCX/TXT) -> extraer_cv_ia -> dict harvard-ats-v1
       -> profile_model.facts_desde_perfil_dict -> revision UI -> import.

Principios:
  - El modelo NO inventa: solo datos presentes en el texto (null si falta).
  - La salida se sanea SIEMPRE antes de usarse (sanea_harvard).
  - Cache IA por (modelo+mensajes) en disco; misma que el enriquecimiento.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Mapping

from jobpulse_v15.ia_api import IAClient

# ─── Prompt: CV texto -> harvard-ats-v1 ──────────────────────────────────────

PROMPT_SISTEMA = (
    "Eres un extractor de datos de CVs. Recibes el texto de un CV y devuelves "
    "UNICAMENTE un JSON valido con la estructura harvard-ats-v1. Reglas: "
    "(1) NO inventes nada: si un dato no aparece en el texto, usa null o lista "
    "vacia. (2) Fechas tal cual aparecen (ej. '04/2022', '2019', 'actual'). "
    "(3) Nivel de idioma solo si el CV lo declara (CEFR: A1-C2, nativo). "
    "(4) habilidades = lista de strings cortas tal cual el CV las nombra. "
    "(5) logros = puntos de la experiencia (logros/responsabilidades). "
    "(6) certificaciones: nombre, emisor y anio si aparecen. "
    "(7) busqueda.overrides.experiencia_anios: numero total de anios de "
    "experiencia SOLO si el CV lo declara textualmente."
)

#:Instruccion EXTRA que se anade cuando se conoce el vocabulario canonico.
#:
#: Es la pieza que hace que el CV converja al MISMO codigo que los avisos
#: (que pueden estar en otro idioma). Sin esto, la IA devuelve el texto
#: literal del CV ("Active Directory Administration") y el matching no lo
#: conecta con el aviso que dice "active directory" o "Microsoft Active
#: Directory".
INSTRUCCION_VOCABULARIO = (
    "\n(8) Para cada habilidad, escribe el NOMBRE DE LA COMPETENCIA tal como "
    "aparece en el CV, pero el campo 'codigo' lleva el codigo canonico del "
    "vocabulario dado (el que esta entre parentesis, p.ej. 'active-directory'). "
    "Si la habilidad del CV corresponde a UN codigo del vocabulario, pon ese "
    "codigo en 'codigo'. Si no corresponde a ninguno, pon 'codigo': null. "
    "NO traduzcas el nombre de la habilidad: dejalo como esta escrito en el CV."
)

PROMPT_USUARIO = (
    "Convierte este CV a JSON harvard-ats-v1. Estructura exacta:\n"
    "{\n"
    '  "cv": {\n'
    '    "nombre": str|null,\n'
    '    "contacto": {"email": str|null, "telefono": str|null, '
    '"ubicacion": str|null, "linkedin": str|null, "portfolio": str|null},\n'
    '    "resumen": str|null,\n'
    '    "educacion": [{"institucion": str, "titulo": str, "campo": str|null, '
    '"inicio": str|null, "fin": str|null}],\n'
    '    "experiencia": [{"empresa": str, "puesto": str, "ubicacion": str|null, '
    '"inicio": str|null, "fin": str|null, "logros": [str]}],\n'
    '    "proyectos": [{"nombre": str, "rol": str|null, "descripcion": str|null, '
    '"enlace": str|null}],\n'
    '    "habilidades": [{"nombre": str, "codigo": str|null}],\n'
    '    "certificaciones": [{"nombre": str, "emisor": str|null, "anio": int|null}],\n'
    '    "idiomas": [{"idioma": str, "nivel": str|null}]\n'
    "  },\n"
    '  "busqueda": {"overrides": {"experiencia_anios": number|null}}\n'
    "}\n\nCV:\n<<<\n{texto}\n>>>"
)


def _mensaje(
    texto_cv: str,
    vocabulario: str | None = None,
) -> list[dict[str, str]]:
    """Arma los mensajes del prompt.

    ``vocabulario``: bloque de texto con los codigos canonicos que el
    corpus usa de verdad (``vocabulario.contexto_vocabulario``). Si se
    pasa, el modelo devuelve el codigo canonico de cada competencia y el
    CV converge al mismo espacio que los avisos — ESTO es lo que hace que
    un CV en español conecte con un aviso en ingles.
    """
    sistema = PROMPT_SISTEMA
    usuario = PROMPT_USUARIO.replace("{texto}", texto_cv)
    if vocabulario:
        sistema = sistema + INSTRUCCION_VOCABULARIO
        usuario = (
            "VOCABULARIO CANONICO (codigo: variantes que lo nombran):\n"
            f"{vocabulario}\n\n"
            + usuario
        )
    return [
        {"role": "system", "content": sistema},
        {"role": "user", "content": usuario},
    ]


# ─── Saneo de la respuesta IA ────────────────────────────────────────────────


def _str_o_none(valor: Any) -> str | None:
    if valor is None:
        return None
    texto = str(valor).strip()
    return texto or None


def _lista(valor: Any) -> list[Any]:
    """Lista de mappings/strings; un elemento suelto se envuelve."""
    if valor is None:
        return []
    if isinstance(valor, (list, tuple)):
        return list(valor)
    return [valor]


def _habilidades(cv: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Normaliza ``habilidades`` a ``[{"nombre": str, "codigo": str|None}]``.

    Acepta las DOS formas que puede devolver el modelo:
    - lista de strings ("Excel", "SAP") -> codigo None;
    - lista de dicts ({"nombre": ..., "codigo": ...}) -> con codigo.

    El codigo que trae el modelo es una PROPUESTA: se confirma luego con
    ``conceptos.resolver`` (el punto unico). Si no existe en la taxonomia,
    se descarta y la competencia queda sin codigo (no se inventa).

    Un escalar que NO es texto (p.ej. ``42``) se descarta: "42" no es una
    competencia, es basura del modelo.
    """
    salida: list[dict[str, Any]] = []
    for entrada in _lista(cv.get("habilidades")):
        if isinstance(entrada, Mapping):
            nombre = _str_o_none(entrada.get("nombre")) or _str_o_none(
                entrada.get("name")
            ) or _str_o_none(entrada.get("habilidad"))
            codigo = _str_o_none(entrada.get("codigo")) or _str_o_none(
                entrada.get("codigo_canonico")
            ) or _str_o_none(entrada.get("code"))
        elif isinstance(entrada, str):
            nombre = _str_o_none(entrada)
            codigo = None
        else:
            # Numero, bool, None: no es una competencia.
            continue
        if not nombre:
            continue
        salida.append({"nombre": nombre, "codigo": codigo})
    return salida


def sanea_harvard(respuesta: Any) -> dict[str, Any]:
    """Normaliza la respuesta del modelo a un dict harvard-ats-v1 seguro.

    Tolerante a: cv ausente, secciones como string, entradas con tipos
    mezclados, numeros como texto. Nunca lanza; lo que no se entiende se
    descarta (la revision UI es la puerta final).
    """
    if not isinstance(respuesta, Mapping):
        return {"cv": {}, "busqueda": {"overrides": {"experiencia_anios": None}}}
    cv = respuesta.get("cv")
    cv = cv if isinstance(cv, Mapping) else {}

    def _mapeos(valor: Any, *claves: str) -> list[dict[str, Any]]:
        def _campo(v: Any) -> Any:
            # Escalares -> texto (el modelo manda numeros/datos sueltos);
            # listas/dict pasan tal cual (logros puede ser lista o string).
            if v is None or isinstance(v, (list, dict)):
                return v
            texto = str(v).strip()
            return texto or None

        limpios: list[dict[str, Any]] = []
        for entrada in _lista(valor):
            if isinstance(entrada, Mapping):
                limpios.append({k: _campo(entrada.get(k)) for k in claves})
            elif isinstance(entrada, str) and entrada.strip() and claves:
                # String suelto: va al primer campo identificador de la seccion
                # (educacion->institucion, experiencia->empresa, idiomas->idioma...).
                limpios.append({
                    k: (entrada.strip() if k == claves[0] else None) for k in claves
                })
        return limpios

    contacto = cv.get("contacto")
    contacto = contacto if isinstance(contacto, Mapping) else {}

    cv_limpio: dict[str, Any] = {
        "nombre": _str_o_none(cv.get("nombre")),
        "contacto": {k: _str_o_none(contacto.get(k)) for k in
                     ("email", "telefono", "ubicacion", "linkedin", "portfolio")},
        "resumen": _str_o_none(cv.get("resumen")),
        "educacion": _mapeos(cv.get("educacion"),
                             "institucion", "titulo", "campo", "inicio", "fin"),
        "experiencia": _mapeos(cv.get("experiencia"),
                               "empresa", "puesto", "ubicacion", "inicio", "fin", "logros"),
        "proyectos": _mapeos(cv.get("proyectos"), "nombre", "rol", "descripcion", "enlace"),
        "habilidades": _habilidades(cv),
        "certificaciones": [
            {**e, "anio": int(e["anio"])} if str(e.get("anio") or "").strip().isdigit()
            else {k: v for k, v in e.items() if k != "anio"}
            for e in _mapeos(cv.get("certificaciones"), "nombre", "emisor", "anio")
        ],
        "idiomas": _mapeos(cv.get("idiomas"), "idioma", "nivel"),
    }

    overrides = respuesta.get("busqueda")
    overrides = overrides.get("overrides", {}) if isinstance(overrides, Mapping) else {}
    total = overrides.get("experiencia_anios") if isinstance(overrides, Mapping) else None
    try:
        total = float(total) if total is not None and str(total).strip() else None
    except (TypeError, ValueError):
        total = None

    return {"cv": cv_limpio, "busqueda": {"overrides": {"experiencia_anios": total}}}


# ─── Extraccion ──────────────────────────────────────────────────────────────


#: Tope de tokens de la RESPUESTA. Un CV completo (15k chars, ~80
#: competencias) necesita ~3.400 tokens de salida: con 3.000 el modelo
#: truncaba el JSON a mitad del array de educacion y la respuesta era
#: IMPARSEABLE (verificado 2026-11-26 con gemma4-e2b-qat). 8.000 deja
#: margen para CVs largos sin cortar la estructura.
MAX_TOKENS_CV = 8000

#: Tope de tokens para los proveedores que GASTAN tokens en "thinking".
#:
#: Gemini 2.5 Flash descuenta el razonamiento del MISMO presupuesto de
#: salida: con ``max_tokens=8000`` se gastó ~6.000 en pensar y solo
#: quedaron 1.332 para el JSON — el array de habilidades salia truncado a
#: mitad (``finish_reason=length``, verificado 2026-11-26). Con 16.000 el
#: mismo prompt devolvio el JSON completo. El presupuesto de salida tiene
#: que contemplation el thinking del modelo, no solo el JSON.
MAX_TOKENS_CV_THINKING = 16000

#: Timeout por defecto para la llamada de CV. El E2B local tardo ~105-250 s
#: con un CV completo (el timeout global de 120 s cortaba la llamada).
TIMEOUT_CV_S = 600.0

#: Tope de caracteres del CV que se manda en la llamada de HABILIDADES.
#:
#: Con el vocabulario canonico en el prompt (3.345 tokens) mas el CV
#: completo (4.000 tokens), el E2B local se queda sin contexto y trunca la
#: respuesta a mitad (verificado 2026-11-26). Por eso la extraccion se
#: DIVIDE en dos llamadas: datos del CV (texto entero) y habilidades
#: (solo las secciones de competencias).
MAX_CHARS_CV_HABILIDADES = 9000

#: Secciones del CV que mas aportan habilidades. Se priorizan al recortar.
_SECCIONES_HABILIDADES = (
    "competenc", "habilid", "skill", "tecnolog", "conocimiento", "herramient",
    "certific", "curso", "idioma", "lengua", "aptitud", "dominio",
)

#: Proveedores/modelos que gastan tokens en "thinking" (el razonamiento se
#: descuenta del mismo presupuesto de salida). Para ellos el tope tiene que
#: ser mayor: si no, el JSON sale truncado a mitad (verificado 2026-11-26
#: con gemini-2.5-flash: 8.000 -> 1.332 tokens utiles; 16.000 -> completo).
_PROVEEDORES_CON_THINKING = ("google",)


def _max_tokens_para(cliente: Any) -> int:
    """Presupuesto de salida segun el proveedor del cliente.

    No es un detalle estetico: con un presupuesto insuficiente el JSON
    vuelve truncado (``finish_reason=length``) y la extraccion se pierde
    entera sin avisar.
    """
    proveedor = str(getattr(cliente, "proveedor", "") or "").casefold()
    if proveedor in _PROVEEDORES_CON_THINKING:
        return MAX_TOKENS_CV_THINKING
    return MAX_TOKENS_CV


async def extraer_cv_ia(
    texto_cv: str,
    cliente: IAClient | None = None,
    *,
    max_tokens: int | None = None,
    connection: sqlite3.Connection | None = None,
    con_vocabulario: bool = True,
) -> dict[str, Any]:
    """Texto del CV -> dict harvard-ats-v1 saneado (modelo del .env).

    Async como el resto del pipeline IA (ia_enrichment); en scripts:
    asyncio.run(extraer_cv_ia(texto)).

    Args:
        texto_cv: el texto del CV.
        cliente: cliente IA a usar (por defecto, el del ``.env``).
        max_tokens: tope de tokens de la respuesta. Si es ``None`` (lo
            normal), se calcula segun el proveedor: los que gastan tokens
            en "thinking" (Gemini) necesitan un presupuesto mayor, porque
            el razonamiento se descuenta del mismo tope.
        connection: conexion a la BD. Si se pasa, el prompt incluye el
            VOCABULARIO CANONICO (los codigos que el corpus pide) para que
            el modelo devuelva codigos y no texto libre — sin esto, un CV
            en español no conecta con un aviso en ingles.
        con_vocabulario: incluir el vocabulario en el prompt (si hay
            conexion). Sin conexion no hay vocabulario: se sigue funcionando.
    """
    if not texto_cv.strip():
        raise ValueError("El texto del CV esta vacio.")
    cliente = cliente or IAClient(timeout=TIMEOUT_CV_S)
    if max_tokens is None:
        max_tokens = _max_tokens_para(cliente)
    vocabulario = None
    if connection is not None and con_vocabulario:
        from jobpulse_v15.vocabulario import contexto_vocabulario

        vocabulario = contexto_vocabulario(connection, "skill")
        if not vocabulario:
            vocabulario = None

    # ── Llamada 1: DATOS del CV (todo el texto, sin vocabulario) ────────
    # El vocabulario NO va aqui: con el CV entero + 3.345 tokens de
    # vocabulario el E2B local truncaba la respuesta (verificado
    # 2026-11-26). Ademas el modelo mas pequeno rinde mejor sin ruido.
    respuesta_datos = await cliente.chat_json(
        _mensaje(texto_cv),
        temperature=0.0,
        max_tokens=max_tokens,
    )
    perfil = sanea_harvard(respuesta_datos)

    # ── Llamada 2: HABILIDADES (con vocabulario canonico) ───────────────
    # Es la llamada que hace que el CV converja al mismo espacio que los
    # avisos (que pueden estar en otro idioma).
    if vocabulario:
        try:
            texto_skills = _recorta_habilidades(texto_cv)
            respuesta_skills = await cliente.chat_json(
                _mensaje_habilidades(texto_skills, vocabulario),
                temperature=0.0,
                max_tokens=max_tokens,
            )
            habilidades = _habilidades(
                (respuesta_skills.get("cv") or {})
                if isinstance(respuesta_skills, Mapping) else {}
            )
            if habilidades:
                # La 2a llamada (con vocabulario) es la fuente de VERDAD
                # para habilidades: trae el codigo canonico. La 1a (sin
                # vocabulario) solo aporta texto; se conserva SOLO lo que
                # la 2a no vio, para no perder competencias.
                #
                # OJO: el perfil saneado tiene la estructura harvard
                # {"cv": {...}}: las habilidades viven en perfil["cv"].
                lista_destino = perfil.setdefault("cv", {}).setdefault(
                    "habilidades", []
                )
                solo_texto = [
                    h for h in lista_destino if not h.get("codigo")
                ]
                nombres_2a = {h["nombre"].casefold() for h in habilidades}
                lista_destino[:] = habilidades
                for hab in solo_texto:
                    if hab["nombre"].casefold() not in nombres_2a:
                        lista_destino.append(hab)
        except Exception as exc:
            # Si la llamada de habilidades falla, se conserva lo de la
            # primera: no se pierde lo ya extraido. El motivo queda
            # VISIBLE (antes era un 'pass' silencioso que escondia el
            # fallo — la trampa de los errores invisibles).
            perfil.setdefault("_avisos", []).append(
                f"La llamada de habilidades con vocabulario fallo: {exc}"
            )

    return perfil


def _recorta_habilidades(texto_cv: str) -> str:
    """Recorta el CV a las secciones que aportan habilidades.

    Prioriza los bloques que mencionan competencias/habilidades/cursos y
    respeta el tope ``MAX_CHARS_CV_HABILIDADES`` para que el prompt quepa
    en el contexto del modelo local.
    """
    if len(texto_cv) <= MAX_CHARS_CV_HABILIDADES:
        return texto_cv
    lineas = texto_cv.splitlines()
    # Se conservan las lineas "interesantes" (con marca de competencia) y
    # un poco de contexto alrededor.
    seleccionadas: list[str] = []
    for i, linea in enumerate(lineas):
        baja = linea.lower()
        if any(marca in baja for marca in _SECCIONES_HABILIDADES):
            inicio = max(0, i - 6)
            fin = min(len(lineas), i + 8)
            seleccionadas.extend(lineas[inicio:fin])
    texto = "\n".join(dict.fromkeys(seleccionadas))
    if len(texto) < 200:
        # Si el recorte no servo, se manda el principio del CV.
        texto = texto_cv[:MAX_CHARS_CV_HABILIDADES]
    return texto[:MAX_CHARS_CV_HABILIDADES]


#: Prompt de la llamada de HABILIDADES (con vocabulario).
PROMPT_HABILIDADES_SISTEMA = (
    "Eres un extractor de competencias tecnicas de un CV. Recibes un CV (o la "
    "parte relevante) y un VOCABULARIO CANONICO de conceptos de empleo. "
    "Devuelves UNICAMENTE un JSON valido: "
    '{"cv": {"habilidades": [{"nombre": str, "codigo": str|null}]}}. '
    "Reglas: "
    "(1) NO inventes: solo las competencias que aparecen en el texto. "
    "(2) 'nombre' = la competencia tal como la escribe el CV (NO la traduzcas). "
    "(3) 'codigo' = el codigo canonico del vocabulario que corresponde a esa "
    "competencia, tal como aparece en la lista (p.ej. 'active-directory'). "
    "Si la competencia corresponde a VARIOS codigos, elige el mas especifico. "
    "Si no corresponde a ninguno del vocabulario, 'codigo': null. "
    "(4) incluye TANTO tecnicas como operativas/funcionales del CV (soporte, "
    "atencion al cliente, logistica, facturacion...) si el CV las menciona. "
    "(5) NO incluyas adjetivos de nivel (avanzado, basico) ni roles de puesto."
)

PROMPT_HABILIDADES_USUARIO = (
    "VOCABULARIO CANONICO (codigo: variantes que lo nombran):\n"
    "{vocabulario}\n\n"
    "CV:\n<<<\n{texto}\n>>>\n\n"
    "Devuelve SOLO el JSON con las habilidades y su codigo canonico."
)


def _mensaje_habilidades(
    texto_cv: str,
    vocabulario: str,
) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": PROMPT_HABILIDADES_SISTEMA},
        {
            "role": "user",
            "content": PROMPT_HABILIDADES_USUARIO.replace(
                "{vocabulario}", vocabulario
            ).replace("{texto}", texto_cv),
        },
    ]
