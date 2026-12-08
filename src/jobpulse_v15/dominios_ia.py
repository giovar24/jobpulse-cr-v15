# -*- coding: utf-8 -*-
"""CAPA 2 DE LA REGLA C: la IA clasifica QUE DOMINIO PIDE cada oferta.

Por que existe
--------------
Regla C (decidida por el usuario el 2026-12-06; ``docs/PLAN_MEJORAS.md``
§6.4):

    "lo que busca es que el programa pueda resovler cuando es uno u otro" ...
    "se debe tomar todo el contexto de la oferta laboral con todo el contexto
    de el cv para tomar una desicion, no es solo tomar una cantidad de
    palabras que contengan el resultado ... es mas concepto que una
    informacion exacta"

El alias matching (capa 1) resuelve el caso COMUN: el aviso nombra un
dominio en la frase del requisito ("2+ years of technical support"). Pero el
texto COMPLETO de un aviso dice mas cosas de las que el extractor separó:
un aviso de "Support Engineer" puede pedir tambien scripting, networking o
seguridad, y el extractor suele mezclarlo en un solo requisito.

Por eso la IA lee el aviso COMPLETO y devuelve **CONCEPTOS**: que dominios
pide de verdad, con el mínimo de años de cada uno y la cita literal.

Que decide la IA y que NO
-------------------------
La IA **clasifica el texto**; la **regla** decide:

* NO dice si el perfil cumple (eso lo decide el motor, con los hechos).
* NO descarta ni califica ninguna vacante.
* NO decide los umbrales (0.60 / 0.80) ni las bandas.
* NO inventa: cada dominio debe tener una cita LITERAL del aviso.

Salida (JSON estricto)
----------------------
    {
      "dominios": [
        {"dominio": "soporte-ti", "minimo_anos": 2, "peso": 1.0,
         "cita": "fragmento LITERAL del aviso"},
        ...
      ],
      "motivo": "explicacion breve en español"
    }

Los dominios posibles son los de la tabla ``dominio`` (la semilla del
sistema). La IA NO puede inventar uno: si no encaja en ninguno, no lo
devuelve.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

logger = logging.getLogger("jobpulse.dominios_ia")


# --------------------------------------------------------------------------
# Esquema de la respuesta de la IA
# --------------------------------------------------------------------------

DOMINIOS_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "dominios": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "dominio": {"type": "string"},
                    "minimo_anos": {"type": "number"},
                    "peso": {"type": "number"},
                    "cita": {"type": "string"},
                },
                "required": ["dominio", "minimo_anos", "peso", "cita"],
                "additionalProperties": False,
            },
        },
        "motivo": {"type": "string"},
    },
    "required": ["dominios", "motivo"],
    "additionalProperties": False,
}


def construir_prompt(dominios_validos: Sequence[str], perfil_resumen: str = "") -> str:
    """El prompt, con la lista de dominios validos y un resumen del CV.

    El resumen del CV NO es para decidir, es para que la IA sepa que
    vocabulary existe: si el perfil tiene "Service Desk Analyst" y el aviso
    dice "customer support", la IA puede usar el alias correcto.
    """
    lista = ", ".join(dominios_validos)
    perfil = (
        "\n\nCONTEXTO DEL PERFIL (solo para saber qué vocabulario usar; NO "
        "decidas si cumple):\n%s" % perfil_resumen.strip()
        if perfil_resumen.strip()
        else ""
    )
    return """Analiza un aviso de empleo. Responde SOLO JSON, sin texto extra.

QUE TIENES QUE DECIDIR
Que ÁREA DE TRABAJO (dominio) pide de verdad este aviso, y cuántos años
pide en cada una. El dominio NO es el título del puesto: es el campo de
trabajo real.

DOMINIOS VALIDOS (usa SOLO estos códigos; si el aviso no pide ninguno, 
devuelve la lista vacía):
%s

CÓMO DECIDIR
1. Lee el aviso COMPLETO, no solo una frase. El aviso puede pedir varias
   áreas: "Support Engineer" que además pide scripting y redes.
2. Para cada área, mira QUÉ pide y CUÁNTOS AÑOS:
   - "2+ years of technical support" -> soporte-ti, minimo_anos 2
   - "3-5 years in desktop support, troubleshooting and end-user computing"
     -> soporte-ti, minimo_anos 3 (el MÍNIMO del rango)
   - "Typically 8+ years of software engineering experience, including at
     least 2-3 years leading teams" -> dos dominios: desarrollo-software
     (minimo_anos 8) Y gestion-tecnica (minimo_anos 2)
3. `peso`: 1.0 si el área es el NÚCLEO del puesto; 0.6 si es secundaria o
   "nice to have"; 0.3 si solo se menciona de pasada.
4. `cita`: un fragmento EXACTO copiado del aviso que sustenta el área y los
   años. Sin cita literal, el dato se descarta.
5. Si el aviso NO pide años, `minimo_anos` va en 0 (no inventes un mínimo).

EJEMPLOS:
- "2+ years of technical support, or 2+ years of software development
  experience" en un puesto de Support Engineer -> soporte-ti (2, peso 1.0),
  desarrollo-software (2, peso 0.6). NO "seguridad" aunque el texto mencione
  ISO 27001 de pasada.
- "5 years of experience in HRIS, HR data management" -> administracion (5,
  peso 1.0). "HRIS" NO es soporte-ti.
- "8 years of software engineering experience, including 2-3 years leading
  engineering teams" -> desarrollo-software (8, 1.0) + gestion-tecnica (2, 0.8).

REGLAS FINALES:
- No inventes dominios que no estén en la lista.
- Si dudas de un área, no la incluyas (mejor omitir que equivocar).
- El array puede estar vacío.
%s

FORMATO EXACTO:
{"dominios": [{"dominio": "soporte-ti", "minimo_anos": 2, "peso": 1.0, "cita": "2+ years of technical support"}], "motivo": "por qué, en una frase"}""" % (
        lista,
        perfil,
    )


# --------------------------------------------------------------------------
# Veredicto validado
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class DominioPedido:
    """Un dominio que el aviso pide, ya validado contra el texto."""

    dominio: str
    minimo_anos: float
    peso: float
    cita: str
    cita_literal: bool = False


@dataclass(frozen=True)
class VeredictoDominios:
    """Lo que la IA entendio del aviso."""

    dominios: tuple[DominioPedido, ...]
    motivo: str
    valido: bool = True

    @property
    def vacio(self) -> bool:
        return not self.dominios


# --------------------------------------------------------------------------
# Validacion
# --------------------------------------------------------------------------

def _numero(valor: Any, defecto: float = 0.0) -> float:
    try:
        n = float(valor)
    except (TypeError, ValueError):
        return defecto
    if n != n or n < 0:  # NaN o negativo
        return defecto
    return n


def validar_respuesta(
    datos: Any,
    texto_aviso: str,
    dominios_validos: Iterable[str],
) -> VeredictoDominios:
    """Valida la respuesta de la IA contra el texto y el catalogo.

    * Descarta los dominios que no existen en el catalogo (la IA no inventa).
    * Descarta los que NO tienen cita literal (regla dura del proyecto: todo
      requisito vigente debe llevar evidencia literal).
    * Normaliza `minimo_anos` y `peso`.
    """
    validos = {str(d).strip() for d in dominios_validos}
    if not isinstance(datos, Mapping):
        return VeredictoDominios((), "respuesta invalida", valido=False)
    lista = datos.get("dominios")
    if not isinstance(lista, list):
        return VeredictoDominios((), "sin lista de dominios", valido=False)

    texto = str(texto_aviso or "")
    encontrados: List[DominioPedido] = []
    vistos = set()
    for item in lista:
        if not isinstance(item, Mapping):
            continue
        codigo = str(item.get("dominio") or "").strip()
        if codigo not in validos or codigo in vistos:
            continue
        cita = str(item.get("cita") or "").strip()
        if not cita or cita not in texto:
            # Sin cita LITERAL el dato no es utilizable.
            continue
        vistos.add(codigo)
        encontrados.append(
            DominioPedido(
                dominio=codigo,
                minimo_anos=_numero(item.get("minimo_anos"), 0.0),
                peso=max(0.0, min(1.0, _numero(item.get("peso"), 1.0))),
                cita=cita,
                cita_literal=True,
            )
        )

    motivo = str(datos.get("motivo") or "").strip()
    return VeredictoDominios(tuple(encontrados), motivo, valido=True)


def parsear_respuesta(texto: str) -> Any:
    """Extrae el JSON de la respuesta del modelo (con o sin ```json)."""
    limpio = str(texto or "").strip()
    if limpio.startswith("```"):
        limpio = re.sub(r"^```[a-zA-Z]*\s*", "", limpio)
        limpio = re.sub(r"```\s*$", "", limpio).strip()
    try:
        return json.loads(limpio)
    except json.JSONDecodeError:
        # Ultimo recurso: el primer objeto JSON del texto.
        inicio = limpio.find("{")
        fin = limpio.rfind("}")
        if inicio >= 0 and fin > inicio:
            try:
                return json.loads(limpio[inicio : fin + 1])
            except json.JSONDecodeError:
                return None
    return None


# --------------------------------------------------------------------------
# Consulta a la IA
# --------------------------------------------------------------------------

async def consultar_dominios(
    client: Any,
    texto_aviso: str,
    dominios_validos: Sequence[str],
    *,
    perfil_resumen: str = "",
    max_tokens: int = 4000,
) -> VeredictoDominios | None:
    """Le pregunta a la IA que dominios pide el aviso.

    ``client`` es un ``IAClient``. Devuelve ``None`` si la IA no responde o su
    respuesta no es utilizable.

    ``max_tokens`` es holgado a proposito: los modelos "de razon" (p.ej.
    Gemini 3.x) gastan tokens en el razonamiento ANTES de la respuesta y, con
    un limite bajo, devuelven el JSON truncado (finish_reason="length").
    """
    if not client or not (texto_aviso or "").strip():
        return None
    prompt = construir_prompt(dominios_validos, perfil_resumen)
    try:
        datos = await client.chat_json(
            messages=[
                {"role": "system", "content": prompt},
                {
                    "role": "user",
                    "content": "TEXTO DEL AVISO:\n" + texto_aviso[:6000],
                },
            ],
            schema=DOMINIOS_SCHEMA,
            temperature=0.1,
            max_tokens=max_tokens,
        )
    except Exception as exc:  # la IA nunca debe romper el pipeline
        logger.warning("Dominios: fallo la consulta a la IA: %s", exc)
        return None
    return validar_respuesta(datos, texto_aviso, dominios_validos)


# --------------------------------------------------------------------------
# PASE: clasificar con IA los dominios que pide cada oferta
# --------------------------------------------------------------------------

def dominios_validos(connection: Any) -> list[str]:
    """Codigos de dominio activos en la BD (el catalogo que la IA puede usar)."""
    try:
        filas = connection.execute(
            "SELECT codigo FROM dominio WHERE activa = 1 ORDER BY orden, codigo"
        ).fetchall()
    except Exception:
        return []
    return [str(f["codigo"]) for f in filas]


def resumen_del_perfil(connection: Any) -> str:
    """Resumen del CV para que la IA sepa que vocabulary existe.

    NO es para decidir si cumple: es para que sepa que "Service Desk Analyst"
    es un alias de `service-desk`. Sin datos personales: solo rol y años.
    """
    try:
        filas = connection.execute(
            """
            SELECT category, value_text, numeric_value, unit
            FROM candidate_profile_facts
            WHERE category IN ('experience', 'certification', 'project')
            ORDER BY category, profile_fact_id
            """
        ).fetchall()
    except Exception:
        return ""
    lineas = []
    for f in filas:
        texto = str(f["value_text"] or "")
        if f["numeric_value"] is not None:
            texto += " (%.1f %s)" % (
                float(f["numeric_value"]),
                f["unit"] or "",
            )
        lineas.append("- %s: %s" % (f["category"], texto))
    return "\n".join(lineas)


async def clasificar_dominios(
    connection: Any,
    client: Any,
    *,
    job_ids: list[str] | None = None,
    on_event: Any = None,
    reclasificar: bool = False,
) -> dict[str, Any]:
    """Clasifica con IA los dominios que pide cada oferta.

    Guarda cada veredicto valido en ``job_dominio``. Un dominio que la IA no
    puede sostener (cita no literal, codigo inventado) NO se guarda.

    Por defecto se SALTAN las ofertas ya clasificadas (re-correr es barato);
    ``reclasificar=True`` las vuelve a consultar.

    Devuelve un resumen con los conteos.
    """
    from collections import Counter

    from jobpulse_v15 import via_alternativa

    def _log(texto: str) -> None:
        if on_event:
            try:
                on_event(texto)
            except Exception:  # el log nunca debe romper el pase
                pass

    validos = dominios_validos(connection)
    if not validos:
        return {
            "consultados": 0,
            "guardados": 0,
            "sin_veredicto": 0,
            "saltadas": 0,
            "dominios": {},
        }

    explicitos = job_ids is not None
    if job_ids is None:
        filas = connection.execute(
            "SELECT job_id FROM jobs ORDER BY job_id"
        ).fetchall()
        job_ids = [str(f["job_id"]) for f in filas]
    if not job_ids:
        return {
            "consultados": 0,
            "guardados": 0,
            "sin_veredicto": 0,
            "saltadas": 0,
            "dominios": {},
        }

    if not reclasificar and not explicitos:
        from jobpulse_v15 import dominios

        # Solo cuenta como clasificada una oferta cuya clasificacion sigue
        # VIGENTE (ancla de texto): si el aviso cambio, se vuelve a consultar
        # (si no, el motor no aplicaria sus filas viejas y nadie las
        # re-consultaria: quedarian sin dominios para siempre).
        ya_clasificadas = dominios.ofertas_clasificadas(connection)
        antes = len(job_ids)
        job_ids = [j for j in job_ids if j not in ya_clasificadas]
        saltadas = antes - len(job_ids)
        if saltadas:
            _log("Saltadas %d ofertas ya clasificadas." % saltadas)
    else:
        saltadas = 0

    modelo = getattr(client, "modelo", None)
    perfil = resumen_del_perfil(connection)
    stats: Counter[str] = Counter()
    guardados = 0
    sin_veredicto = 0

    for job_id in job_ids:
        texto = via_alternativa.texto_aviso_en_base(connection, job_id)
        if not texto.strip():
            continue
        veredicto = await consultar_dominios(
            client, texto, validos, perfil_resumen=perfil
        )
        if veredicto is None:
            sin_veredicto += 1
            _log("  %s: sin veredicto utilizable" % job_id)
            continue
        if veredicto.vacio:
            _log("  %s: la IA no vio dominios" % job_id)
            continue
        text_hash = via_alternativa.hash_texto_aviso(texto)
        for item in veredicto.dominios:
            from jobpulse_v15 import dominios as dom

            dom.guardar_dominio_oferta(
                connection,
                job_id,
                item.dominio,
                peso=item.peso,
                minimo_anos=item.minimo_anos or None,
                cita=item.cita,
                text_hash=text_hash,
                modelo=modelo,
            )
            stats[item.dominio] += 1
        guardados += 1
        if guardados % 10 == 0:
            # Commit periodico: si el proceso muere a mitad de pase, lo
            # clasificado queda (y la re-corrida lo salta).
            connection.commit()
            _log("  ... %d/%d clasificadas" % (guardados, len(job_ids)))
        _log(
            "  %s: %s"
            % (
                job_id,
                ", ".join(
                    "%s(%s)" % (d.dominio, d.minimo_anos or 0)
                    for d in veredicto.dominios
                ),
            )
        )

    connection.commit()
    # Nota: el commit es PERIODICO (cada 10 ofertas) ademas del final: un
    # pase de ~700 avisos dura horas y no se puede perder por un corte.
    return {
        "consultados": len(job_ids),
        "guardados": guardados,
        "sin_veredicto": sin_veredicto,
        "saltadas": saltadas,
        "dominios": dict(stats),
    }
