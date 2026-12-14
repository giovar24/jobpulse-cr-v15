# Paso 5 — HOJA DE REVISIÓN PENDIENTE (corrida `20261213_110428`)

> Documento GENERADO por `generar_revision_pendientes.py` — los textos
> son **literales de la BD**; el veredicto es el de la **segunda
> persona** que firmó la tabla de decisiones del Paso 7
> (`job_match_decision`).
> Estado de estos casos: **ABIERTOS** (el motor no pudo decidirlos).

## Para quién es este documento

Esta hoja lista los casos que el MOTOR no pudo decidir (quedan en
`revisar_a_mano / educacion_no_confirmada`). La revisión previa de estos
casos la hizo **el autor de la regla**, por eso su veredicto ("ninguna
bloquea") se **descarta**: no es una segunda opinión.

Quien firma lo registra en la tabla `job_match_decision` (Paso 7), que
queda anclada al **sha256 del texto exacto que leyó**: si el aviso se vuelve
a raspar y su texto cambia, la firma deja de aplicar y el caso vuelve a
esta hoja. Un veredicto "dudoso" NO cierra el caso: sigue abierto hasta
que se decida la cuestión de NEGOCIO que lo bloquea (con una fuente).

## Estado de la revisión

| casos abiertos | con firma | firmados "dudoso" (siguen abiertos) | sin firma |
|---|---|---|---|
| 1 | 0 | 0 | 1 |

## Casos a revisar (1)

Columnas de la tabla de firmas: `veredicto` (bloqueo real / no bloqueo /
dudoso), `criterio que lo justifica`, `revisor`, `fecha`.

### 1. `workday-ASIC-Verification-Manager_1218322-2` — ASIC Verification Manager

| veredicto | criterio | revisor | fecha |
|---|---|---|---|
|   |   |   |   |

**Texto 1 (verbatim):**

> on of VLSI programs. Involved in hiring VLSI engineers for the team. Ownership for setting & measuring performance plans, coaching, career development, and total rewards administration to create a high performance team. Recognizes team accomplishments, focuses on team morale and owns team's organizational health. Education and Experience Required: Bachelor's or Master's degree in Electrical Engineering, Computer engineering or equivalent Advanced university degree preferred Typically 8 or more years of related work experience, including 0 -2 years of people management experience. Knowledge and Skills: Strong leadership skills, including coaching, team-building, and conflict resolution. Advanced project management skills including time and risk management, resource prioritization, and project structuring. Strong analytical and problem solving skills. Expert level knowledge of architecture and logic design, design verification through software developed for component and system simulation, and building physical implementations through development of multidimensional designs involving the layout of complex integrated circuits. Mastery in executive written and verbal communication skills; mastery in English and local language. Accessibility HPE is committed to creating an inclusive and accessible workplace and encourages applications from all qualified individuals, including those with disabilities. If you believe you require accommodation during any stage of the application or interview process, please submit your request by completing o

**Requisito(s) `education` extraído(s) por el extractor** — la
citas son literales del texto de la oferta:

- `value_text="Bachelor's"` · `requirement_level='ambiguous'` · evidencia: > Education and Experience Required: Bachelor's or Master's degree in Electrical Engineering, Computer engineering or equivalent Advanced university degree preferred Typically 8 or more years of related work experience, including 0 -2 years of people management experience.

---
