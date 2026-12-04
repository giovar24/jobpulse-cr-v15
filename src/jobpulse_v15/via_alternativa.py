# -*- coding: utf-8 -*-
"""Via ALTERNATIVA al titulo universitario, reconocida por la IA.

Por que la IA y no un conjunto de reglas
----------------------------------------
La forma de la frase varia MUCHISIMO. Medido en el corpus real (697 avisos,
2026-12-03), el mismo concepto aparece asi:

    "Bachelor's degree or equivalent experience"
    "BA/BS degree or an equivalent combination of education and experience"
    "Degree or technical diploma in Information Technology, or equivalent practical experience"
    "Associate's degree in a relevant field is strongly preferred or equivalent"
    "Bachelor's Degree (preferred) or equivalent work experience in Human Resources"
    "Additional equivalent work experience may be substituted for the degree requirement"
    "Equivalent combination of education and relevant work experience may be considered"
    "Bachiller en Educacion Media o titulo equivalente, titulo tecnico"
    "puede considerarse experiencia equivalente excepcional y demostrable"
    "3+ years of relevant professional experience in Accounts Payable may be considered in lieu of a degree"

Una lista de frases literales siempre deja huecos (y hay falsos positivos:
"or equivalent field of study" NO abre via: sigue exigiendo un titulo).
La IA reconoce el CONCEPTO en cualquier redaccion, que es justo lo que una
regla no puede hacer.

Que decide la IA y que NO
-------------------------
La IA decide **solo una cosa**: si el texto ofrece una SEGUNDA via para
calificar que NO es un titulo universitario (y cual es, con la cita
literal). NO decide:

* si el perfil cumple esa via (eso lo decide el motor, con los hechos);
* si el titulo bloquea (eso lo decide la REGLA y, en el borde, la firma de la
  segunda persona);
* los umbrales (0.60 / 0.80) ni las bandas.

Es decir: la IA **clasifica el texto**; la REGLA sigue aplicando la decision.
Por eso su salida es siempre una cita literal verificable.

Salida (JSON estricto)
----------------------
    {
      "titulo_universitario_exigido": true|false,
      "via_alternativa": true|false,
      "tipo_via": "experiencia" | "formacion" | "combinacion" | "ninguna",
      "cita": "fragmento LITERAL del aviso que abre la via (o '' si no hay)",
      "motivo": "explicacion breve en español"
    }

Reglas del prompt (las que separan los casos difficultes)
----------------------------------------------------------
* "Bachelor's degree or equivalent field of study" -> NO es via (sigue
  exigiendo un titulo).
* "Bachelor's or Master's degree" -> NO es via (enumeracion de titulos).
* "High School Diploma or equivalent" -> no es un titulo universitario: el
  motor ni lo mira.
* "Bachelor's degree or equivalent experience" -> SI es via de EXPERIENCIA.
* "Degree or technical diploma in IT" -> via de FORMACION (el titulo tecnico
  es una credencial, no un titulo universitario).
* "Bachelor's degree, or 5 years of relevant experience" -> SI es via.
* "or equivalent certifications" -> via de FORMACION.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Any, Dict, Optional

logger = logging.getLogger("jobpulse.via_alt")

# --------------------------------------------------------------------------
# Esquema de la respuesta de la IA
# --------------------------------------------------------------------------
VIA_ALTERNATIVA_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "titulo_universitario_exigido": {"type": "boolean"},
        "obligatoriedad": {
            "type": "string",
            "enum": ["exigido", "preferido", "ninguno"],
        },
        "via_alternativa": {"type": "boolean"},
        "tipo_via": {
            "type": "string",
            "enum": ["experiencia", "formacion", "combinacion", "ninguna"],
        },
        "cita": {"type": "string"},
        "motivo": {"type": "string"},
    },
    "required": [
        "titulo_universitario_exigido",
        "obligatoriedad",
        "via_alternativa",
        "tipo_via",
        "cita",
        "motivo",
    ],
    "additionalProperties": False,
}

# --------------------------------------------------------------------------
# Prompt
# --------------------------------------------------------------------------
VIA_ALTERNATIVA_PROMPT = """Analiza un aviso de empleo. Responde SOLO JSON, sin texto extra.

QUE TIENES QUE DECIDIR
El aviso pide un TÍTULO UNIVERSITARIO y, junto a ese título, OFRECE UNA SEGUNDA
VÍA para calificar que NO es un título universitario.

PASO 1 — ¿APARECE un título universitario en el aviso?
Títulos universitarios: bachelor, bachelor's, BA, BS, BBA, undergraduate degree,
college degree, university degree, licenciatura, grado universitario, bachelor Title,
bachiller universitario, bachelor of arts/science.
NO son títulos universitarios: high school diploma, HS diploma, H.S. Diploma, GED,
secundaria, bachillerato en educación media, técnico, technical diploma, associate
degree (ciclo corto, NO universitario), certificado.

PASO 2 — ¿Ese título es EXIGIDO o solo PREFERIDO?
- "exigido": está en Required/Minimum Qualifications, o el texto dice "required",
  "is required", "se requiere", "requisito".
- "preferido": está en Preferred Qualifications, o dice "preferred", "deseable",
  "is a plus", "nice to have", "strongly preferred".
- "ninguno": el título solo se MENCiona, sin exigirlo ni preferirlo; o no hay
  título en absoluto.

PASO 3 — ¿La alternativa que el aviso ofrece es OTRO TÍTULO o una VÍA NO UNIVERSITARIA?
Esta es la decisión clave. Lee QUÉ es lo que sigue al título:
  - OTRO TÍTULO o un CAMPO del mismo título -> NO hay vía. Ejemplos: "or an
    equivalent degree", "or equivalent field of study", "or a related field",
    "or in Computer Science", "BS/MS in ... or equivalent", "Bachelor's or
    Master's degree", "A Degree in Translation, Linguistics, or Language Studies
    or an equivalent degree". Todos estos SIGUEN exigiendo un título.
  - EXPERIENCIA (años, "experience", "working experience", "practical experience",
    "professional experience", "work experience", "relevant experience",
    "experiencia equivalente") -> SÍ, tipo "experiencia".
  - CREDENCIAL no universitaria (certificación, certification, certificate,
    coursework, créditos, technical diploma, certificado) -> SÍ, tipo "formacion".
  - MEZCLA explícita de estudios y experiencia ("combination of education and
    experience", "combinación de estudios y experiencia") -> SÍ, tipo "combinacion".
  - NADA -> NO hay vía.

EJEMPLOS RESUELTOS (mismo orden que los pasos):
1) "Bachelor's degree or equivalent experience" -> exigido, via=true, experiencia.
2) "BA/BS degree or an equivalent combination of education and experience is required"
   -> exigido, via=true, combinacion.
3) "Bachelor's degree in engineering, Science, or equivalent field of study"
   -> exigido, via=FALSE (la alternativa es un campo del mismo título).
4) "A Degree in Translation, Linguistics, or Language Studies or an equivalent degree
   that includes significant translation training" -> exigido, via=FALSE.
5) "BS/MS in Systems Analysis and Development, Computer Science, Computer Engineering
   or equivalent" (bajo "Preferred Experience") -> preferido, via=FALSE.
6) "Preferred Qualifications: Bachelor's degree in computer science or equivalent"
   -> preferido, via=true, experiencia ("or equivalent" a secas = experiencia).
7) "Associate's degree in a relevant field is strongly preferred or equivalent
   experience" -> preferido, via=true, experiencia.
8) "High School Diploma or equivalent" -> ninguno, via=FALSE (no es título universitario).
9) "1+ years of Technical or Customer support experience, or equivalent" (sin título)
   -> ninguno, via=FALSE.
10) "Bachiller en Educación Media o título equivalente, título técnico" -> ninguno,
    via=true, formacion (el título técnico es una credencial no universitaria).

REGLAS FINALES:
- "or equivalent" SOLO, sin decir qué, cuenta como vía de EXPERIENCIA.
- Si el aviso NO pide título universitario -> via_alternativa=false.
- La "cita" es un fragmento EXACTO copiado del texto (con la parte del título Y
  la de la alternativa). Si no hay vía, cita="".
- Si dudas, responde via_alternativa=false.

FORMATO EXACTO (6 campos):
{"titulo_universitario_exigido": true, "obligatoriedad": "exigido", "via_alternativa": true, "tipo_via": "experiencia", "cita": "fragmento literal exacto", "motivo": "por qué, en una frase"}"""


@dataclass(frozen=True)
class VeredictoVia:
    """Lo que la IA entendio del texto, ya validado."""

    titulo_exigido: bool
    hay_via: bool
    tipo_via: str  # experiencia | formacion | combinacion | ninguna
    cita: str
    motivo: str
    # La cita es LITERAL del texto (verificado al guardar).
    cita_literal: bool = False
    # "exigido" | "preferido" | "ninguno": como presenta el aviso el titulo.
    obligatoriedad: str = "ninguno"

    @property
    def es_experiencia(self) -> bool:
        return self.hay_via and self.tipo_via == "experiencia"

    @property
    def es_combinacion(self) -> bool:
        return self.hay_via and self.tipo_via == "combinacion"

    @property
    def es_formacion(self) -> bool:
        return self.hay_via and self.tipo_via == "formacion"


# --------------------------------------------------------------------------
# Comprobacion DETERMINISTA del tipo declarado por la IA
# --------------------------------------------------------------------------
# El modelo puede clasificar mal el subtipo ("combinacion" cuando es
# "experiencia"). El subtipo NO decide el veredicto (la via es via), asi que
# se CORRIGE con marcas literales de la propia cita: si la cita dice
# "combination of education and experience" es combinacion; si dice
# "equivalent experience" es experiencia. La IA aporta el CONCEPTO; el
# subtipo se ancla a la evidencia.
_MARCA_COMBINACION = re.compile(
    r"combinaci[óo]n|combination|combo|mix(?:ed)?\b|mezcla", re.IGNORECASE
)
_MARCA_EXPERIENCIA = re.compile(
    r"experienc\w*|working experience|work experience|practical|"
    r"professional experience|relevant experience|\b\d+\s*\+?\s*(?:years?|a[ñn]os?|anos?)",
    re.IGNORECASE,
)
_MARCA_FORMACION = re.compile(
    r"certific\w*|certificate|coursework|cr[ée]ditos?|credits?|"
    r"diplom\w*|t[ée]cnico|technical|capacitaci[óo]n|formaci[óo]n|training",
    re.IGNORECASE,
)


def _corregir_tipo(declarado: str, cita: str) -> str:
    """Corrige el subtipo declarado por la IA con las marcas de la cita.

    Precedencia: combinacion > experiencia > formacion. Si la cita no dice
    nada, se respeta lo que declaro la IA (si no, "ninguna").
    """
    cita = cita or ""
    if not cita.strip():
        return declarado if declarado != "ninguna" else "ninguna"
    if _MARCA_COMBINACION.search(cita):
        return "combinacion"
    if _MARCA_EXPERIENCIA.search(cita):
        return "experiencia"
    if _MARCA_FORMACION.search(cita):
        return "formacion"
    return declarado if declarado != "ninguna" else "ninguna"


# --------------------------------------------------------------------------
# Validacion de la respuesta de la IA
# --------------------------------------------------------------------------
def _normalizar_tipo(valor: Any) -> str:
    texto = str(valor or "").strip().casefold()
    if texto in ("experiencia", "experience"):
        return "experiencia"
    if texto in ("formacion", "formación", "formacion_tecnica", "certificacion"):
        return "formacion"
    if texto in ("combinacion", "combinación"):
        return "combinacion"
    return "ninguna"


def _normalizar_obligatoriedad(valor: Any) -> str:
    texto = str(valor or "").strip().casefold()
    if texto in ("exigido", "requerido", "obligatorio", "required", "exigente"):
        return "exigido"
    if texto in ("preferido", "preferencia", "preferred", "deseable", "opcional"):
        return "preferido"
    return "ninguno"


def validar_respuesta(datos: Any, texto_aviso: str) -> VeredictoVia | None:
    """Valida la respuesta de la IA y comprueba que la cita sea LITERAL.

    Devuelve ``None`` si la respuesta no es utilizable (campo faltante, tipo
    desconocido, o cita que NO aparece en el texto: una cita inventada
    invalida todo el veredicto).
    """
    if not isinstance(datos, dict):
        return None
    if "via_alternativa" not in datos:
        return None
    try:
        hay_via = bool(datos.get("via_alternativa"))
    except Exception:
        return None
    titulo = bool(datos.get("titulo_universitario_exigido"))
    tipo = _normalizar_tipo(datos.get("tipo_via"))
    oblig = _normalizar_obligatoriedad(datos.get("obligatoriedad"))
    cita = str(datos.get("cita") or "").strip()
    motivo = str(datos.get("motivo") or "").strip()

    if not hay_via:
        # Una via declarada pero con tipo "ninguna" es incoherente: la IA se
        # equivoco al marcar el booleano -> se descarta el veredicto.
        if tipo != "ninguna":
            tipo = "ninguna"
        cita = ""
        return VeredictoVia(titulo, False, "ninguna", "", motivo, True, oblig)

    if tipo == "ninguna":
        return None  # incoherente: hay_via=true sin tipo
    if not cita:
        return None  # sin cita no hay evidencia auditable
    # La cita tiene que ser LITERAL: si no, el veredicto no se usa.
    literal = cita in (texto_aviso or "")
    if not literal:
        # Se intenta una version normalizada (espacios) antes de descartar.
        plano = " ".join((texto_aviso or "").split())
        plano_cita = " ".join(cita.split())
        literal = plano_cita in plano
    if not literal:
        logger.info("Via alternativa: cita no literal, veredicto descartado")
        return None
    # El subtipo se ancla a la evidencia (la IA lo declara, la cita manda).
    tipo = _corregir_tipo(tipo, cita)
    return VeredictoVia(titulo, True, tipo, cita, motivo, True, oblig)


# --------------------------------------------------------------------------
# Llamada a la IA
# --------------------------------------------------------------------------
async def consultar_via_alternativa(
    client: Any,
    texto_aviso: str,
    *,
    max_tokens: int = 4000,
) -> VeredictoVia | None:
    """Le pregunta a la IA si el texto abre una via alternativa al titulo.

    ``client`` es un ``IAClient``. Devuelve ``None`` si la IA no responde o
    su respuesta no es utilizable (queda para revision manual).

    ``max_tokens`` es holgado a proposito: los modelos "de razon" (p.ej.
    Gemini 3.x) gastan tokens en el razonamiento ANTES de la respuesta y,
    con un limite bajo, devuelven el JSON truncado (finish_reason="length").
    """
    if not client or not (texto_aviso or "").strip():
        return None
    try:
        datos = await client.chat_json(
            messages=[
                {"role": "system", "content": VIA_ALTERNATIVA_PROMPT},
                {
                    "role": "user",
                    "content": "TEXTO DEL AVISO:\n" + texto_aviso[:6000],
                },
            ],
            schema=VIA_ALTERNATIVA_SCHEMA,
            temperature=0.1,
            max_tokens=max_tokens,
        )
    except Exception as exc:  # la IA nunca debe romper el pipeline
        logger.warning("Via alternativa: fallo la consulta a la IA: %s", exc)
        return None
    return validar_respuesta(datos, texto_aviso)
