# -*- coding: utf-8 -*-
"""Nota informativa de HUECOS CRITICOS por aviso (combinacion A + C de R7).

QUE ES
------
R7 (cerrado el 2026-12-11) decidio que NO se construye un compendio de
conocimientos por titulo: el "equivalente" se evalua por los DOMINIOS que pide
cada aviso (capa 2 de la regla C). Esta pieza anade la parte HUMANA: una nota
que le dice a la persona **que conocimiento puede faltarle y por que**, sin
decidir nada.

QUE NO HACE (reglas duras)
--------------------------
* **No es un veredicto**: nada de esta nota entra en `job_match`, en
  `viabilidad` ni en el ranking ATS. No descarta, no califica, no cambia
  bandas ni umbrales.
* **La regla calcula el hueco**: son los dominios de `job_dominio` (vigentes
  por `text_hash`) que el perfil NO cubre segun `profile_fact_dominio`
  (directo o por grupo, con el minimo de anos que leyo la IA). La IA **solo
  redacta** la explicacion.
* **Sin cita literal no se guarda**: igual que en `dominios_ia`, cada item
  necesita un fragmento EXACTO del aviso.
* **Ancla doble**: `text_hash` del aviso + `perfil_hash` de los hechos del
  perfil. Si cambia cualquiera, la nota es OBSOLETA y se regenera.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date
from typing import Any, Mapping, Sequence

from jobpulse_v15 import dominios as dom
from jobpulse_v15.dominios_ia import parsear_respuesta

ESTADO_OK = "ok"
ESTADO_SIN_HUECOS = "sin_huecos"
ESTADO_SIN_DATOS = "sin_datos"

CRITICO = "critico"
SECUNDARIO = "secundario"

#: Estados de vigencia de una nota guardada.
VIGENTE = "vigente"
OBSOLETA = "obsoleta"
SIN_NOTA = "sin_nota"

TEXTO_VENTANA = 400
MAX_CONTEXTO = 6000


# --------------------------------------------------------------------------
# Huella del perfil y calculo determinista de los huecos
# --------------------------------------------------------------------------

def perfil_hash(connection: Any) -> str:
    """sha256 del CONTENIDO de los hechos del perfil (no solo de sus ids).

    Asi, anadir o editar una certificacion invalida la nota vieja aunque el
    `profile_fact_id` no cambie.
    """
    filas = connection.execute(
        """
        SELECT category, value_code, value_text, qualifier,
               numeric_value, unit
        FROM candidate_profile_facts
        ORDER BY category, value_code, value_text, numeric_value, unit
        """
    ).fetchall()
    payload = [
        {
            "category": f["category"],
            "value_code": f["value_code"],
            "value_text": f["value_text"],
            "qualifier": f["qualifier"],
            "numeric_value": f["numeric_value"],
            "unit": f["unit"],
        }
        for f in filas
    ]
    texto = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _miembros(grupo: Mapping[str, Any]) -> dict[str, float]:
    """Miembros de un grupo, venga de la tabla o de la semilla del codigo."""
    if "miembros" in grupo:
        return {str(d): float(p) for d, p in (grupo.get("miembros") or {}).items()}
    miembros = {str(d): 1.0 for d in grupo.get("primarios", [])}
    for par in grupo.get("secundarios", []):
        if isinstance(par, (tuple, list)) and len(par) == 2:
            miembros[str(par[0])] = float(par[1])
    return miembros


def _anios_utiles(
    dominio: str,
    anios: Mapping[str, float],
    anios_grupo: Mapping[str, float],
    grupos_de: Mapping[str, Sequence[str]],
) -> float:
    """Anos del perfil que cubren el dominio: el directo o el de su grupo.

    Mismo criterio que `matching.EvaluadorPaso5._anos_en_dominios`: el maximo
    gana (soporte-ti + service-desk cuentan juntos en `soporte-usuario`).
    """
    mejor = float(anios.get(dominio, 0.0))
    for grupo in grupos_de.get(dominio, ()):
        mejor = max(mejor, float(anios_grupo.get(grupo, 0.0)))
    return mejor


def _evidencia_legible(hechos: Sequence[Mapping[str, Any]]) -> list[str]:
    salida: list[str] = []
    for hecho in hechos:
        valor = str(hecho.get("value_text") or hecho.get("value_code") or "").strip()
        categoria = str(hecho.get("category") or "").strip()
        if not valor:
            continue
        anos = hecho.get("anos")
        if anos:
            salida.append("%s: %s (%g años)" % (categoria, valor, float(anos)))
        else:
            salida.append("%s: %s" % (categoria, valor))
        if len(salida) >= 5:
            break
    return salida


def calcular_huecos(connection: Any, job_id: str) -> dict[str, Any]:
    """Huecos del aviso segun la REGLA (sin IA).

    Devuelve el estado y la lista de dominios que el aviso pide y el perfil no
    cubre, con su evidencia y su criticidad. Es la base que la IA solo
    explica; nunca la sustituye.
    """
    job_id = str(job_id)
    pedidos = dom.dominios_de_oferta(connection).get(job_id) or []
    if not pedidos:
        return {
            "estado": ESTADO_SIN_DATOS,
            "huecos": [],
            "dominios": 0,
            "resumen": "El aviso no tiene dominios clasificados todavía.",
        }

    anios = dom.anios_por_dominio(connection)
    grupos = dom.cargar_grupos(connection)
    anios_grupo = dom.anios_por_grupo(anios, grupos)
    grupos_de: dict[str, list[str]] = {}
    for codigo, grupo in grupos.items():
        for miembro in _miembros(grupo):
            grupos_de.setdefault(miembro, []).append(str(codigo))
    hechos_por_dominio = dom.hechos_por_dominio(connection)

    huecos: list[dict[str, Any]] = []
    for item in pedidos:
        dominio = str(item.get("dominio") or "").strip()
        if not dominio:
            continue
        minimo = item.get("minimo_anos")
        utiles = _anios_utiles(dominio, anios, anios_grupo, grupos_de)
        hechos = hechos_por_dominio.get(dominio) or []

        if minimo is not None and float(minimo) > 0:
            if utiles >= float(minimo):
                continue
            if utiles > 0:
                tipo = "parcial"
            elif hechos:
                tipo = "evidencia_sin_anos"
            else:
                tipo = "sin_evidencia"
        else:
            # SIN minimo de anos: basta con tener ALGO en ese dominio (una
            # certificacion, un proyecto, una skill) para considerarlo cubierto
            # — el aviso pide el CONOCIMIENTO, no una antiguedad. Marcarlo como
            # hueco seria un falso positivo.
            if utiles > 0 or hechos:
                continue
            tipo = "sin_evidencia"

        peso = float(item.get("peso") or 0.0)
        huecos.append(
            {
                "dominio": dominio,
                "peso": peso,
                "criticidad": CRITICO if peso >= 1.0 else SECUNDARIO,
                "minimo_anos": (float(minimo) if minimo else None),
                "anios_perfil": round(utiles, 2),
                "tipo_hueco": tipo,
                "cita_aviso": str(item.get("cita") or "").strip(),
                "evidencia_perfil": _evidencia_legible(hechos),
            }
        )

    huecos.sort(key=lambda h: (h["criticidad"] != CRITICO, -h["peso"], h["dominio"]))
    if not huecos:
        return {
            "estado": ESTADO_SIN_HUECOS,
            "huecos": [],
            "dominios": len(pedidos),
            "resumen": "El perfil cubre los dominios que pide el aviso.",
        }
    criticos = sum(1 for h in huecos if h["criticidad"] == CRITICO)
    return {
        "estado": ESTADO_OK,
        "huecos": huecos,
        "dominios": len(pedidos),
        "resumen": (
            "%d conocimiento(s) del aviso sin evidencia suficiente en el "
            "perfil (%d crítico(s))." % (len(huecos), criticos)
        ),
    }


# --------------------------------------------------------------------------
# La IA: solo redacta la explicacion
# --------------------------------------------------------------------------

NOTA_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "resumen": {"type": "string"},
        "notas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "dominio": {"type": "string"},
                    "texto": {"type": "string"},
                    "cita_aviso": {"type": "string"},
                    "como_cubrirlo": {"type": "string"},
                },
                "required": ["dominio", "texto", "cita_aviso"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["resumen", "notas"],
    "additionalProperties": False,
}


def construir_prompt(
    huecos: Sequence[Mapping[str, Any]], perfil_resumen: str = ""
) -> str:
    """Prompt de redaccion: la lista de huecos la da la REGLA, no el modelo."""
    lineas = []
    for h in huecos:
        evidencias = "; ".join(h.get("evidencia_perfil") or []) or "ninguna"
        minimo = h.get("minimo_anos")
        lineas.append(
            "- dominio: %s | criticidad: %s | minimo del aviso: %s | "
            "años en el perfil: %g | evidencia del perfil: %s | cita: «%s»"
            % (
                h.get("dominio"),
                h.get("criticidad"),
                ("%g años" % float(minimo)) if minimo else "sin mínimo",
                float(h.get("anios_perfil") or 0.0),
                evidencias,
                h.get("cita_aviso") or "",
            )
        )
    perfil = (
        "\n\nCONTEXTO DEL PERFIL (solo para no inventar; NO decidas si cumple):\n%s"
        % perfil_resumen.strip()
        if (perfil_resumen or "").strip()
        else ""
    )
    return """Eres un asistente que explica HUECOS DE CONOCIMIENTO de una
vacante. Responde SOLO JSON, sin texto extra.

QUE HACES
Redactas una nota breve (1-3 frases) por cada hueco de la lista. El hueco YA
lo calculo una regla: NO lo cambies, NO añadas dominios y NO quites ninguno.

HUECOS CALCULADOS POR LA REGLA:
%s
%s

REGLAS DURAS
1. Una nota por cada `dominio` de la lista; no inventes otros.
2. `cita_aviso` debe ser un fragmento LITERAL del aviso (usa la cita dada o
   una más amplia del contexto). Sin cita literal, la nota se descarta.
3. Si `criticidad` es `secundario`, dilo: "se menciona, pero no es
   obligatorio".
4. No inventes datos del perfil. Si no hay evidencia, dilo ("el perfil no
   registra...").
5. PROHIBIDO decidir: no escribas "cumples", "no cumples", "apto",
   "descartado", ni puntajes. Solo explica qué conocimiento puede faltar.
6. `como_cubrirlo`: una de `certificación`, `proyecto`, `experiencia`,
   `formación` (o "" si no aplica).

FORMATO (JSON):
{"resumen": "una frase", "notas": [{"dominio": "...", "texto": "...",
 "cita_aviso": "...", "como_cubrirlo": "..."}]}
""" % ("\n".join(lineas), perfil)


def _contexto(texto: str, huecos: Sequence[Mapping[str, Any]]) -> str:
    """Ventanas alrededor de las citas (evita el truncado de los 2000 chars)."""
    fragmentos: list[str] = []
    vistos: list[tuple[int, int]] = []
    for h in huecos:
        cita = str(h.get("cita_aviso") or "").strip()
        if not cita:
            continue
        inicio = texto.find(cita)
        if inicio < 0:
            continue
        desde = max(0, inicio - TEXTO_VENTANA)
        hasta = min(len(texto), inicio + len(cita) + TEXTO_VENTANA)
        if any(desde >= a and hasta <= b for a, b in vistos):
            continue
        vistos.append((desde, hasta))
        fragmentos.append(texto[desde:hasta])
    if not fragmentos:
        fragmentos = [texto[:MAX_CONTEXTO]]
    return "\n\n[...]\n\n".join(fragmentos)[:MAX_CONTEXTO]


async def consultar_nota(
    client: Any,
    texto_aviso: str,
    huecos: Sequence[Mapping[str, Any]],
    *,
    perfil_resumen: str = "",
    max_tokens: int = 4000,
) -> Any:
    """Pide a la IA la redaccion de la nota. Devuelve el JSON o None."""
    if not client or not huecos:
        return None
    prompt = construir_prompt(huecos, perfil_resumen)
    contexto = _contexto(texto_aviso, huecos)
    try:
        datos = await client.chat_json(
            messages=[
                {"role": "system", "content": prompt},
                {
                    "role": "user",
                    "content": "CONTEXTO DEL AVISO (fragmentos literales):\n"
                    + contexto,
                },
            ],
            schema=NOTA_SCHEMA,
            temperature=0.1,
            max_tokens=max_tokens,
        )
    except Exception:  # la IA nunca debe romper la UI/CLI
        return None
    return parsear_respuesta(datos) if isinstance(datos, str) else datos


def validar_informe(
    datos: Any,
    texto_aviso: str,
    huecos: Sequence[Mapping[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    """Valida la respuesta: dominios de la lista y cita LITERAL obligatoria.

    Devuelve `(resumen, notas)`. Un item sin cita literal se descarta (pero el
    hueco sigue visible por la nota de respaldo de la regla).
    """
    if not isinstance(datos, Mapping):
        return "", []
    permitidos = {str(h["dominio"]): h for h in huecos}
    texto = str(texto_aviso or "")
    notas: list[dict[str, Any]] = []
    vistos: set[str] = set()
    for item in datos.get("notas") or []:
        if not isinstance(item, Mapping):
            continue
        dominio = str(item.get("dominio") or "").strip()
        if dominio not in permitidos or dominio in vistos:
            continue
        cuerpo = str(item.get("texto") or "").strip()
        if not cuerpo:
            continue
        cita = str(item.get("cita_aviso") or "").strip()
        # Regla dura: la nota de la IA SOLO se guarda con una cita LITERAL.
        # Si no la trae (o la inventó), se descarta y `_completar` deja la
        # nota de respaldo de la regla (con la cita validada en job_dominio).
        if not cita or cita not in texto:
            continue
        vistos.add(dominio)
        notas.append(
            {
                "dominio": dominio,
                "criticidad": permitidos[dominio]["criticidad"],
                "tipo_hueco": permitidos[dominio]["tipo_hueco"],
                "minimo_anos": permitidos[dominio]["minimo_anos"],
                "anios_perfil": permitidos[dominio]["anios_perfil"],
                "cita_aviso": cita,
                "evidencia_perfil": permitidos[dominio]["evidencia_perfil"],
                "texto": cuerpo,
                "como_cubrirlo": str(item.get("como_cubrirlo") or "").strip()[:120],
                "origen": "ia",
            }
        )
    resumen = str(datos.get("resumen") or "").strip()
    return resumen, notas


def _nota_de_regla(hueco: Mapping[str, Any]) -> dict[str, Any]:
    """Respaldo determinista si la IA omite un hueco (nunca se pierde)."""
    minimo = hueco.get("minimo_anos")
    if hueco.get("tipo_hueco") == "parcial":
        detalle = "el perfil registra %g años y el aviso pide %g" % (
            float(hueco.get("anios_perfil") or 0.0),
            float(minimo or 0.0),
        )
    elif hueco.get("tipo_hueco") == "evidencia_sin_anos":
        detalle = "hay evidencia en el perfil, pero sin años documentados"
    else:
        detalle = "el perfil no registra evidencia de este dominio"
    if hueco.get("criticidad") == CRITICO:
        cierre = "Es un conocimiento que el aviso pide como obligatorio."
    else:
        cierre = "Se menciona, pero no es obligatorio."
    return {
        "dominio": hueco["dominio"],
        "criticidad": hueco["criticidad"],
        "tipo_hueco": hueco["tipo_hueco"],
        "minimo_anos": hueco["minimo_anos"],
        "anios_perfil": hueco["anios_perfil"],
        "cita_aviso": hueco.get("cita_aviso") or "",
        "evidencia_perfil": hueco.get("evidencia_perfil") or [],
        "texto": "Puede faltar %s: %s. %s" % (hueco["dominio"], detalle, cierre),
        "como_cubrirlo": "",
        "origen": "regla",
    }


def _completar(notas: list[dict[str, Any]], huecos: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    explicados = {n["dominio"] for n in notas}
    for hueco in huecos:
        if hueco["dominio"] not in explicados:
            notas.append(_nota_de_regla(hueco))
    orden = {str(h["dominio"]): i for i, h in enumerate(huecos)}
    notas.sort(key=lambda n: orden.get(n["dominio"], 999))
    return notas


# --------------------------------------------------------------------------
# Persistencia y vigencia
# --------------------------------------------------------------------------

def _filas_a_dict(fila: Any) -> dict[str, Any] | None:
    if fila is None:
        return None
    notas = fila["notas_json"] if "notas_json" in fila.keys() else "[]"
    try:
        lista = json.loads(notas or "[]")
    except (TypeError, json.JSONDecodeError):
        lista = []
    return {
        "job_id": fila["job_id"],
        "text_hash": fila["text_hash"],
        "perfil_hash": fila["perfil_hash"],
        "modelo": fila["modelo"],
        "fecha": fila["fecha"],
        "estado": fila["estado"],
        "resumen": fila["resumen"],
        "notas": lista,
    }


def nota_guardada(connection: Any, job_id: str) -> dict[str, Any] | None:
    fila = connection.execute(
        "SELECT * FROM job_nota_huecos WHERE job_id = ?", (str(job_id),)
    ).fetchone()
    return _filas_a_dict(fila)


def estado_vigencia(connection: Any, job_id: str) -> dict[str, Any]:
    """Dice si la nota guardada sigue vigente (aviso + perfil sin cambios)."""
    from jobpulse_v15 import via_alternativa

    nota = nota_guardada(connection, job_id)
    if nota is None:
        return {"estado": SIN_NOTA, "nota": None, "motivo": "sin nota"}
    texto = via_alternativa.texto_aviso_en_base(connection, str(job_id))
    hash_actual = (
        via_alternativa.hash_texto_aviso(texto) if texto.strip() else ""
    )
    if hash_actual != nota["text_hash"]:
        return {
            "estado": OBSOLETA,
            "nota": nota,
            "motivo": "cambió el texto del aviso",
        }
    if perfil_hash(connection) != nota["perfil_hash"]:
        return {
            "estado": OBSOLETA,
            "nota": nota,
            "motivo": "cambió el perfil",
        }
    return {"estado": VIGENTE, "nota": nota, "motivo": ""}


def guardar_nota(
    connection: Any,
    job_id: str,
    *,
    text_hash: str,
    perfil_hash_actual: str,
    modelo: str | None,
    estado: str,
    resumen: str,
    notas: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Upsert de la nota vigente del aviso (una fila por aviso)."""
    if estado not in (ESTADO_OK, ESTADO_SIN_HUECOS, ESTADO_SIN_DATOS):
        raise ValueError("estado de nota inválido: %s" % estado)
    fecha = date.today().isoformat()
    connection.execute(
        """
        INSERT INTO job_nota_huecos
            (job_id, text_hash, perfil_hash, modelo, fecha, estado,
             resumen, notas_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(job_id) DO UPDATE SET
            text_hash = excluded.text_hash,
            perfil_hash = excluded.perfil_hash,
            modelo = excluded.modelo,
            fecha = excluded.fecha,
            estado = excluded.estado,
            resumen = excluded.resumen,
            notas_json = excluded.notas_json
        """,
        (
            str(job_id),
            text_hash or "",
            perfil_hash_actual,
            modelo,
            fecha,
            estado,
            resumen or "",
            json.dumps(list(notas), ensure_ascii=False),
        ),
    )
    connection.commit()
    return nota_guardada(connection, job_id) or {}


async def generar_nota(
    connection: Any,
    client: Any,
    job_id: str,
) -> dict[str, Any]:
    """Genera (o regenera) la nota del aviso. Nunca toca el veredicto."""
    from jobpulse_v15 import dominios_ia, via_alternativa

    job_id = str(job_id)
    texto = via_alternativa.texto_aviso_en_base(connection, job_id)
    ph = perfil_hash(connection)
    if not texto.strip():
        return guardar_nota(
            connection,
            job_id,
            text_hash="",
            perfil_hash_actual=ph,
            modelo=None,
            estado=ESTADO_SIN_DATOS,
            resumen="El aviso no tiene texto guardado.",
            notas=[],
        )

    text_hash = via_alternativa.hash_texto_aviso(texto)
    base = calcular_huecos(connection, job_id)
    if base["estado"] != ESTADO_OK:
        return guardar_nota(
            connection,
            job_id,
            text_hash=text_hash,
            perfil_hash_actual=ph,
            modelo=None,
            estado=base["estado"],
            resumen=base["resumen"],
            notas=[],
        )

    datos = await consultar_nota(
        client,
        texto,
        base["huecos"],
        perfil_resumen=dominios_ia.resumen_del_perfil(connection),
    )
    resumen, notas = validar_informe(datos, texto, base["huecos"])
    notas = _completar(notas, base["huecos"])
    return guardar_nota(
        connection,
        job_id,
        text_hash=text_hash,
        perfil_hash_actual=ph,
        modelo=getattr(client, "modelo", None),
        estado=ESTADO_OK,
        resumen=resumen or base["resumen"],
        notas=notas,
    )
