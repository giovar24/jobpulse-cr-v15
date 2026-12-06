# Paso 5 — HOJA DE REVISIÓN PENDIENTE (corrida `20261206_091519`)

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

### 1. `workday-TnF-Manager-Systems---Software_1214477-2` — TnF Manager Systems / Software

| veredicto | criterio | revisor | fecha |
|---|---|---|---|
|   |   |   |   |

**Texto 1 (verbatim):**

> nd infrastructure procurement, vendor coordination, and resource justification. Reports project status, risks, and business impact to senior management and stakeholders. Encourages continuous improvement, innovation, and cost savings through in-house solutions that reduce reliance on external tools and equipment. Education and Experience Required: Bachelor's or Master's degree in Computer Science, Computer/Electronics Engineering, Information Systems, or equivalent. Typically 8+ years of software engineering experience, including at least 2–3 years leading or managing engineering teams. English communication skills Knowledge and Skills: Proven experience leading software engineering teams and delivering complex tools, a

**Texto 2 (verbatim):**

> t environments. Experience with project and portfolio management, including prioritization, planning, and risk management. Strong people leadership skills: coaching, performance management, conflict resolution, and team building. Strong analytical, problem-solving, and decision-making skills. Excellent written and verbal communication skills, with mastery of English and the local language. Able to present technical strategy, project status, and resource needs to senior leadership and negotiate options with them. Accessibility HPE is committed to creating an inclusive and accessible workplace and encourages applications from all qualified individuals, including those with disabilities. If you belie

**Requisito(s) `education` extraído(s) por el extractor** — la
citas son literales del texto de la oferta:

- `value_text="Bachelor's"` · `requirement_level='required'` · evidencia: > Education and Experience Required: Bachelor's or Master's degree in Computer Science, Computer/Electronics Engineering, Information Systems, or equivalent.

---
