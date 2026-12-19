# Plan — encontrar los mejores puestos para el perfil cargado

> Creado **2026-11-26** · actualizado **2026-12-16** (§2.2 + tabla S1–S8).
> Este es el **plan operativo** de la meta general
> («encontrar los mejores puestos para el perfil cargado»); el backlog de
> *código* sigue en `docs/PLAN_MEJORAS.md`. Cada paso lleva su comando y cada
> **objetivo secundario (S1–S8)** su criterio de cierre verificable, para que
> una sesión que se quede sin tokens pueda retomar sin re-descubrir nada.
> El estado base de este plan se mide con
> `python tools\checkpoint_objetivos.py` (solo lectura).

> **Requisito de diseño (2026-11-26)** — todo lo que este plan pide
> implementar debe ser **una sola implementación general**, expuesta como
> **flujo en la UI v2**, no como scripts CLI sueltos. Vale para **cualquier
> perfil cargado**: los huecos y las preguntas se **calculan de forma
> determinista desde la BD** (lo que el corpus pide vs. lo que el perfil
> registra); no los redacta la IA sesión a sesión. Los comandos CLI de este
> documento quedan como **verificación/desarrollo**, no como vía principal.

---

## 1. Objetivo general y cómo se mide

**Objetivo**: que `viabilidad top` / la UI v2 devuelvan una lista corta de
vacantes que el usuario **quiera aplicar de verdad**, con ajuste alto,
requisitos cubiertos y datos frescos.

**Se cumple cuando** (todas juntas):

1. El perfil refleja lo que el usuario **realmente** tiene (skills, idiomas,
   licencia, educación, áreas) y todo hecho relevante tiene `codigo_canonico`.
2. El corpus está fresco (sin vacantes vencidas mostrándose, fuentes
   re-scrapeadas, ubicación normalizada).
3. Hay una **corrida nueva** del Paso 5 con evidencia verificada
   (`verificar_evidencia.py` → exit 0).
4. La banda `aplicar`/`revisar` creció de forma honesta (no por aflojar
   umbrales — están congelados) y `no_prioritario` bajó.
5. El usuario registra sus postulaciones (hoy: **0**), para que el sistema
   empiece a tener retroalimentación real.

---

## 2. Estado base — medido 2026-11-26 (corrida `20261111_074200`)

Reproducir con `.\.venv\Scripts\python.exe -X utf8 tools\checkpoint_objetivos.py`
y `… -m jobpulse_v15 viabilidad top --limit 1` (clave `bandas`).

| Dimensión | Valor base |
|---|---|
| Paso 5 (corrida vigente) | revisar_a_mano **385** · calificada **202** · descartada 101 · datos_insuficientes 36 · sin_requisitos 11 |
| Bandas de viabilidad | aplicar **4** · revisar **16** · no_prioritario **600** · veto **101** · sin_datos 15 |
| Perfil | 48 facts · skill 23 (todos con código) · education 2 · language 2 · **áreas 0** · **licencias 0** |
| Perfil sin código | 21 facts (9 experience, 6 certification, 5 contact, 1 summary) → **no leídos por el motor** (solo lee skill/language/education/license) |
| Cobertura de skills | 283 evaluables en corpus · **11 en perfil** · 272 ausentes |
| Top skills ausentes | python(31), frenteos(25), troubleshooting(24), apertura-caja(23), analisis-de-datos(22), facturacion(22), power-bi(20), atencion-al-cliente(19), aws(17), cobro(17) |
| Vetos de educación | 101 = 78 `titulo_universitario_requerido` + 23 `titulo_universitario_en_curso_requerido` (el perfil NO tiene título universitario) |
| Licencia de conducir | 68 avisos la piden (14 `required`) · taxonomía ya tiene `licencia-conducir` · perfil: 0 |
| Corpus | 736 jobs · **27 vencidos** · 166 sin ciudad · 87 loc sin normalizar |
| Fuentes | LinkedIn **1** aviso · Indeed 30 · Procomer 1 (colapso de LinkedIn sin explicar) |
| Análisis | obsoletos **0** · requisitos sin código **0** · analysis_missing 1 · extract-pending 0 |
| Evidencia Paso 5 | **al día** (corrida `20261111_074200`, doc `PASO5_EVIDENCIA_2026-11-11.md`) |
| Postulaciones | **0** |
| Salud sitios | needs_review 0 · cola taxonomía 1150 (ruido de baja frecuencia, no bloquea) |

### 2.1 Estado medido 2026-11-29 (corrida `20261129_205406`)

| Dimensión | Valor |
|---|---|
| Corpus | **753** jobs (Indeed +17) · 32 vencidos · 167 sin ciudad · 90 loc sin normalizar (todas país/remoto) |
| Análisis | 752 vigentes · **0 obsoletos** · **0 requisitos sin código** (3011) · `analysis_missing` 1 = el aviso descartado por país |
| IA | 17/17 nuevos enriquecidos con el modelo local (skills 17, languages 17, work_mode 10, employment_type 17) |
| Paso 5 | corrida **nueva** `20261129_205406`, **filtro por área activo**: fuera_de_area 448 · revisar_a_mano 126 · datos_insuficientes 108 · descartada 45 · calificada 21 · sin_requisitos 4 |
| Evidencia | `docs/PASO5_EVIDENCIA_2026-11-29.md` · `verificar_evidencia.py` **exit 0** (84 verificaciones, 29/29 firmas) |
| Bandas (filtro por área) | aplicar **2** · revisar **9** · no_prioritario **206** · sin_datos 42 · veto 493 |
| Bandas (corpus completo, solo lectura) | aplicar **8** · revisar **16** · no_prioritario **497** · sin_datos 128 · veto 103 |
| Perfil | 87 facts · skill 60 · áreas 2 · education 2 · language 2 · licencias 0 · 242 descartes «no aplica» |
| Postulaciones | 0 |

> **Lectura**: el filtro por área (las 2 áreas marcadas) es lo que baja
> `aplicar+revisar` de 20 a 11: deja fuera 448 avisos de áreas que el titular
> no marcó. Las bandas de «corpus completo» están a título informativo para
> comparar con la base de §2. **Decisión 2026-11-29**: el criterio de S6 se
> re-basa al alcance declarado (≥ 10 con filtro), porque la base se midió sin
> filtro y no es comparable.

### 2.2 Estado medido 2026-12-16 (corrida `20261214_151849`)

Todas las cifras salen de mediciones **solo lectura** del día
(`tools\checkpoint_objetivos.py`, `viabilidad top --limit 1`,
`perfil_preguntas.py`, `location normalize` en simulación, `taxonomy curate`
en simulación, `verificar_evidencia.py` y `analysis extract-pending --dry-run`).

| Dimensión | Valor |
|---|---|
| Paso 5 (corrida vigente) | `20261214_151849`: fuera_de_area **606** · revisar_a_mano 222 · datos_insuficientes 149 · descartada 69 · calificada **64** · sin_requisitos 39 |
| Bandas de viabilidad (filtro por área) | aplicar **5** · revisar **5** · no_prioritario 379 · sin_datos 85 · **veto 675** |
| Perfil | 87 facts · skill 60 (**0 sin código**) · áreas **2** (informatica, servicio_cliente) · education 2 · language 2 · **licencias 0** · 242 descartes «no aplica» |
| Huecos de perfil abiertos | **6** (nuevos desde 2026-11-27, al crecer el corpus): devops, ocr, refrigeracion, capex, kyc, mulesoft — todos `ambiguous`/`inferred` |
| Cobertura de skills | **238** evaluables · 50 en perfil · **188 ausentes** (top: python 50, mantenimiento 35, facturacion 28, power-bi 28, azure 26) |
| Corpus | **1.149** jobs · **270 vencidos** · 219 sin ciudad · 104 loc sin normalizar |
| Ubicación | `location normalize` (simulación): **0 actualizaciones** → las 104 son país/remoto, no hay ciudad que resolver (S3 ✅) |
| Análisis | extract-pending **0** · obsoletos **0** (260 candidatos de la SQL, **0 reales** tras `cuenta_analisis_obsoletos` en seco) · requisitos vigentes **3.807** (**4 sin código** en cola) |
| Evidencia | `verificar_evidencia.py` → **exit 0**, «TODO CUADRA»: 98 verificaciones literales (69 descartadas + 24 firmas + 5 promovidas) |
| Taxonomía | cola **2.960**; `taxonomy curate --apply` la dejaría en **2.145** (852 ruido · 37 códigos nuevos · 1.767 actualizados) → después re-analizar |
| Fuentes | **LinkedIn 88** (recuperado) · Indeed 52 · Workday 301 · ANE 334 · Harvie 182 · Elempleo 129 |
| Salud sitios | **9 Workday en `error`** (IP castigada: accenture, astrazeneca, fourseasons, gsknch, ing, intel, roche, safeguardglobal, unisys) · sonda 2026-12-16 (`tools\sonda_workday_429.py`, 1 petición por tablero): **8 en 429** y `unisys` ya responde **200** · 78 `needs_review` |
| Postulaciones | **0** |
| BD | esquema **35** · `db check` ok · integridad ok · 0 FK |

> **Lectura**: S6 está **en el filo** (5+5 = **10**, el mínimo exacto del
> criterio) y `veto` subió a **675** (606 son `fuera_de_area`: con solo 2
> áreas marcadas, el filtro descarta la mayor parte del corpus **antes** de
> puntuarla). Las palancas honestas para crecer son: marcar más **áreas** del
> perfil y cerrar los **6 huecos** — no tocar umbrales (congelados).

---

## 3. Fase A — Completar el perfil (prioridad 1)

**Por qué primero**: el motor ignora en silencio lo que el perfil no tiene;
con 11 de 283 skills, `skill_faltante` = 306 y la banda `aplicar` está en 4.

**Principio**: el flujo es **agnóstico del titular** y **se implementa una
sola vez, expuesto en la UI v2**. No asume qué tiene la persona: los huecos
se **calculan de forma determinista** comparando lo que el **corpus** pide
(requisitos evaluables con `codigo_canonico`) contra lo que el **perfil**
registra, por categoría que el motor lee (`skill`, `language`, `education`,
`license`) + el catálogo de áreas + los hechos sin código.

> **Estado de implementación (2026-11-26)**: ✅ **implementado**.
> La lógica vive en el paquete, en `src/jobpulse_v15/perfil_huecos.py`
> (implementación única, sin Tk, como `analysis_flow`); la UI v2 la expone en
> la pestaña **Perfil** con el botón **«Completar perfil…»**
> (`ui_v2/dialogs.py::CompletarPerfilDialog` + `ui_v2/tabs/perfil.py`).
> `tools/perfil_preguntas.py` quedó como **envoltorio de verificación** de esa
> misma implementación (no hay dos copias de la lógica).
>
> **Estado de implementación (2026-11-26, turno 2)**: ✅ **implementado**
> además el flujo **«Extraer de CV…»** (`ui_v2/tabs/perfil.py::extraer_de_cv`),
> que es la **vía principal** para llenar el perfil: extrae las competencias
> del CV con **reglas + IA** (local o externa), las resuelve al **código
> canónico** de la taxonomía y abre un diálogo de revisión (`ExtraccionPerfilDialog`)
> donde el titular marca solo las que realmente tiene. Cadena única:
> `extraccion_perfil.extrae_perfil` → reglas (`candidate_profile`) → IA con
> **vocabulario canónico** en el prompt (`cv_ia` + `vocabulario`) → mapeo
> heurístico (`mapeo_conceptos`) → **`conceptos.resolver` confirma** (punto único).
> Nada se escribe sin revisión humana.
>
> **Estado de implementación (2026-11-27)**: ✅ **S1 cerrado**. El flujo tiene
> ahora un tercer estado además de «lo tengo» y «sin marcar»: **«no aplica»**
> (migración **029**, tabla `profile_hole_decision`). Antes el diálogo
> prometía «lo que no marques no se vuelve a preguntar» y era **falso**: los
> huecos se recalculan y no había forma de registrar un descarte, así que el
> flujo no podía terminar nunca. Ahora el botón **«No aplica (visibles)»**
> registra los huecos revisados (con confirmación); no son hechos (el motor
> sigue sin verlos), solo dejan de preguntarse. `Marcar visibles` pasa a
> afectar **solo a lo visible** (antes marcaba todo el corpus aunque hubiera
> filtro). Medido: perfil **87 facts** · skill **60** (0 sin código) ·
> areas **2** · **242 huecos descartados** · `tools\perfil_preguntas.py` →
> «El perfil ya cubre todo lo que el corpus pide» (exit 0).
>
> **Estado de implementación (2026-12-19)**: ✅ **auto-resolver desde el
> CV**. El usuario pidió **no preguntar por aviso** («es algo que se debería
> resolver con el sistema»), así que el flujo ahora **auto-llena primero** y
> **solo pregunta por lo genuino**:
> - `perfil_huecos.huecos_resueltos_por_cv(con, cv_text)` →
>   `(resueltos, genuinos)` (solo lectura, determinista): para cada hueco
>   busca **toda la variante** del código canónico en el CV con límites de
>   palabra (`\b`) y devuelve la **evidencia literal** (70 chars de contexto).
> - `candidate_profile.encontrar_cv(directorio)` → el CV más reciente de
>   `data/usuario/cv/` (auto-descubrimiento; `None` si no hay).
> - `ProfileStore.auto_completar_desde_cv(ruta_cv=None, *, directorio_cv=None)`
>   → `{"cv", "auto", "genuinos"}`; guarda los resueltos con
>   `value_code` = código canónico (visible para el motor del Paso 5) y un
>   CV ilegible **no bloquea** el flujo.
> - `PerfilTab.completar_perfil()` integra el auto-resolver y muestra **solo
>   los genuinos**.
>
> **Medido con el CV real** (`Giovanni_Vargas_CV_Soporte_Tecnico_ES.txt`):
> **0 resueltos / 6 genuinos** → el CV **no** menciona `devops`/`ocr`/
> `mulesoft`/`docker`/`kubernetes`/`ci-cd`/`pipeline`. Los 6 huecos son
> **genuinos** (no un fallo del extractor) y de ellos solo `devops` (intel) y
> `ocr` (Maersk) caen en `informatica` (`mulesoft` está en `ingenieria` →
> **vetado**). Tests: `tests/test_perfil_huecos.py` (**43**, con
> `TestAutoResolverDesdeCV`, `TestEncontrarCV`, `TestAutoCompletarDesdeCV`).

| # | Paso (flujo en la UI v2) | Cómo | Verificación |
|---|---|---|---|
| A0 | **Extraer de CV…**: la IA (o las reglas) leen el CV, propone cada competencia **con su código canónico** (vocabulario del corpus en el prompt), y el titular marca las que tiene | ✅ `PerfilTab.extraer_de_cv()` → `ProfileStore.extraer_perfil()` → `extraccion_perfil.extrae_perfil()` → `ExtraccionPerfilDialog` | `tests/test_extraccion_perfil.py` (27 tests, IA simulada) + `tests/test_ui_v2.py` (flujo completo) |
| A1 | Pestaña **Perfil** → «Completar perfil…»: **primero auto-llena desde el CV** lo que ya cubre (sin preguntar) y **luego** lista, por categoría, lo que el corpus pide y el perfil no tiene (**ordenado por afinidad con el perfil**, no por volumen), el catálogo de áreas y los hechos sin `codigo_canonico` | ✅ `PerfilTab.completar_perfil()` → `ProfileStore.auto_completar_desde_cv()` + `ProfileStore.huecos()` → `CompletarPerfilDialog` | la lista sale de la BD; 0 datos hardcodeados (`tests/test_perfil_huecos.py`, **43** tests) |
| A2 | El titular confirma **en ese mismo flujo**: skills reales, idiomas + nivel CEFR, licencia + tipo, educación (regla O6.5), áreas | ✅ casillas en el diálogo + «Marcar visibles» / filtro por código | `tools\checkpoint_objetivos.py` → «en perfil» sube; `areas`/`licencias` > 0 |
| A3 | Al guardar, el flujo resuelve `codigo_canonico` (misma implementación que `enrich profile-canonico`) | ✅ `Repository.save_candidate_profile_facts` → `conceptos.resolver` (con fallback: un `value_code` que **ya es** código canónico se resuelve a sí mismo) | 0 facts de categorías motor sin código |
| A4 | **NO** ejecutar el Paso 5 aún: primero Fase B (si no, hay que repetir la corrida) | — | — |

> La **educación** (O6.5) y las **áreas** son decisiones del titular con
> reglas propias (≥80 % de créditos documentados; marcar áreas *reduce* el
> corpus evaluado — hoy 0 = se evalúa todo). Los hechos de categorías que el
> motor **no** lee (experience/certification/contact/summary) no bloquean
> nada: dejarlos así salvo que otra categoría pase a leerse.

### 3.1 Dónde se ejecuta cada fase en la UI (la UI es la vía principal)

| Fase | UI v2 |
|---|---|
| A — perfil | pestaña **Perfil** → botón **«Completar perfil…»** (✅ implementado 2026-11-26) |
| B — corpus | pestaña **Scraping**: «Ejecutar grupo» (scrape) |
| B/C — análisis, IA, re-análisis, backfill, Paso 5, evidencia | pestaña **Scraping**: «Procesar» / «Enriquecer IA» · pestaña **Vacantes**: «Ejecutar Paso 5» + evidencia |
| D — postulaciones | **sin UI hoy** (solo CLI): única parte que falta exponer |
| revisión de resultados | pestaña **Vacantes**: bandas, viabilidad, faltantes |

Los comandos de las tablas siguientes son la **verificación** equivalente
(para scripts y sesiones); la ejecución diaria del usuario es la UI.

## 4. Fase B — Corpus fresco y limpio (prioridad 2)

| # | Paso | Comando |
|---|---|---|
| B0 | Backup (barato, antes de tocar datos) | `& $py -X utf8 -m jobpulse_v15 backup --output data\backups\plan-mejores-puestos.db` |
| B1 | **Re-scrape LinkedIn** (colapsado a 1 aviso) e Indeed. Si el scraper es de navegador, CDP primero: `python -c "from jobpulse_v15.browser_manager import asegurar_brave; asegurar_brave(9222)"`. | `& $py -X utf8 run_full_flow.py --only-scrape --pages 1` (o `-m jobpulse_v15 scrape <plataforma> --site <id>`) |
| B2 | Análisis de lo nuevo (idempotente) | `& $py -X utf8 -m jobpulse_v15 analysis extract-pending --limit 500` |
| B3 | Enriquecimiento IA + integración de campos estructurados + backfill (orden obligatorio: 3 → 4 → 5) | `& $py -X utf8 run_enriquecimiento.py` · `… enrich requirements-source --apply` · `… enrich requirements-canonico --apply` |
| B4 | Normalizar ubicación. **Hallazgo 2026-11-27**: los 87 «sin normalizar» son país/remoto — 36 `Costa Rica` · 29 `Remote` · 15 `Costa Rica (multi-loc)` · 4 `Virtual` · 2 `LifeSync Amphenol Costa Rica` · 1 `Costa Rica, Costa Rica` → **no hay ciudad que resolver**. El criterio se reformuló (S3): 0 ubicaciones con ciudad normalizable sin normalizar | `& $py -X utf8 -m jobpulse_v15 location normalize [--apply]` |
| B5 | Revisar los **27 vencidos**: decidir si se ocultan (ver E4) y los 19 grupos de duplicados (`quality report`) → dedupe **manual**, nunca automerge | `& $py -X utf8 -m jobpulse_v15 quality report` |

> **Estado 2026-11-29**: B0 ✅ (3 backups) · B1 🟡 (Indeed **17 nuevos**;
> LinkedIn bloqueado por el rediseño del listado, ver S2) · B2 ✅ · B3 ✅ (pase
> IA local solo sobre los 17 nuevos: 17/17, re-análisis 13 actualizados, 60 sin
> cambio) · B4 ✅ (los 90 son país/remoto) · B5 ⬜ (32 vencidos, 19 grupos de
> duplicados: revisión manual pendiente).

## 5. Fase C — Corrida nueva del Paso 5 + evidencia (prioridad 3)

**Nunca** un `UPDATE` de la corrida anterior: siempre corrida nueva.

| # | Paso | Comando |
|---|---|---|
| C1 | Ensayo (no escribe) | `& $py -X utf8 run_paso5.py --dry` |
| C2 | Corrida real (por defecto evalúa solo las áreas del perfil; `--evaluar-todo` si se marcó alguna) | `& $py -X utf8 run_paso5.py` |
| C3 | Evidencia + verificación (**exit 0 = todo cuadra**) | `& $py -X utf8 generar_evidencia_paso5.py` · `& $py -X utf8 verificar_evidencia.py` |
| C4 | Hoja de firma si queda algún `educacion_no_confirmada` (hoy: 0 abiertos) | `& $py -X utf8 generar_revision_pendientes.py` |
| C5 | Comparar contra §2: bandas y estados | `tools\checkpoint_objetivos.py` · `… viabilidad top --limit 1` |

> **Estado 2026-11-29**: ✅ C1–C4 hechos. Corrida `20261129_205406` (752
> evaluadas, filtro por área activo), evidencia en
> `docs/PASO5_EVIDENCIA_2026-11-29.md`, `verificar_evidencia.py` **exit 0** y
> hoja de firma con **0 casos abiertos**. Hallazgo: con el filtro por área,
> 3 firmas `bloqueo_real` caen en `fuera_de_area` (el aviso no se evalúa); el
> verificador ahora lo trata como «firma no aplicable», no como fallo.

## 6. Fase D — Registro de postulaciones (prioridad 4)

Sin registro no hay retroalimentación ni historial de qué se aplicó.

| # | Paso | Comando |
|---|---|---|
| D1 | Importar señales históricas (correo 90 días / Workday) | `& $py -X utf8 -m jobpulse_v15 postulaciones correo --dias 90 --apply` · `… postulaciones workday --apply` |
| D2 | A partir de ahí, registrar **cada** postulación que el usuario haga desde la lista de `aplicar`/`revisar` | `… postulaciones list` (verificación: deja de ser 0) |

## 7. Fase E — Decisiones que solo puede tomar el usuario

Ninguna bloquea las fases A–D; todas quedan **pendientes de decisión**
registrada en el handoff.

| # | Decisión | Dónde se documenta |
|---|---|---|
| E1 | **O6.5**: ¿el usuario está en realidad estudiando con ≥80 % de créditos? (A3 depende de esto) | `docs/REGLAS_NEGOCIO_EDUCACION.md` |
| E2 | **O6.4**: slugs ES/EN de conceptos — ¿se hace o se cierra? | `docs/PLAN_MEJORAS.md` §6 |
| E3 | **Ola 6.1**: RAG consultivo + carta de presentación — ¿se arranca? | `docs/PLAN_MEJORAS.md` §6.1 |
| E4 | **O8.2 / O10**: ocultar vencidas y recurrentes/aplicadas (`solo_vigentes`); hoy los 27 vencidos siguen en la lista | `docs/PLAN_MEJORAS.md` |

---

## 8. Objetivos secundarios (checkpoints S1–S8)

**Regla de uso**: cada sesión nueva corre `tools\checkpoint_objetivos.py`,
compara con §2 y retoma **el primero de la tabla que esté ⬜**. Si un paso no
se pudo cerrar, se anota *por qué* en el handoff (no se salta en silencio).

| ID | Objetivo secundario | Criterio de cierre | Verificación (una sola línea) | Estado |
|---|---|---|---|---|
| **S1** | Perfil completo y honesto | El flujo «Completar perfil» (UI) no muestra preguntas pendientes (o solo las que el titular decidió no aplicar); 0 facts de categorías motor sin código | UI → **Perfil** (o `… tools\perfil_preguntas.py` como sustituto) + `… tools\checkpoint_objetivos.py` | 🟡 2026-12-16: 0 facts sin código ✓, pero el corpus creció y dejó **6 huecos nuevos** (devops, ocr, refrigeracion, capex, kyc, mulesoft); licencias sigue en 0 |
| **S2** | Corpus fresco | LinkedIn e Indeed re-scrapeados (LinkedIn > 1 aviso) | `… -X utf8 tools\estado_bd.py` (recuento por plataforma) | 🟡 2026-12-16: LinkedIn **88** ✓ e Indeed 52 ✓; ahora el bloqueo es **Workday: 9 sitios en `error`**. Sonda `tools\sonda_workday_429.py` → **8 en 429**, `unisys` ya responde 200 (ese se puede barrer solo). Reglas: **no reintentar el mismo día**, cadencia **cada 2-3 días** (nunca semanal). Ver `docs/SCRAPING.md` §Rate limit de Workday |
| **S3** | Ubicación normalizada | 0 ubicaciones **con ciudad normalizable** sin normalizar; las restantes son país/remoto (no hay ciudad que resolver; **104** el 2026-12-16) | `… -m jobpulse_v15 location normalize` (simulación) + `… -X utf8 tools\checkpoint_objetivos.py` | ✅ 2026-12-16 (`location normalize` simulado: **0 actualizaciones**; las 104 son país/remoto) |
| **S4** | Análisis al día | `analysis_missing` = 0 **en vacantes no excluidas** (`extract-pending` sin `--include-manually-skipped` = 0), obsoletos = 0, extract-pending = 0 | `quality report` + `… analysis extract-pending --dry-run` + `tools\estado_bd.py` | ✅ 2026-12-16 (extract-pending 0 · obsoletos **0 reales** de 260 candidatos SQL · 4 requisitos sin código = cola de taxonomía, no bloquea) |
| **S5** | Corrida nueva con evidencia | `corrida_id` ≠ `20261111_074200`, estados suman el total evaluable, `verificar_evidencia.py` exit 0 | `tools\checkpoint_objetivos.py` + `… verificar_evidencia.py` | ✅ 2026-12-16 (`20261214_151849`; evidencia `PASO5_EVIDENCIA_2026-12-14.md` → **exit 0**, «TODO CUADRA» con 98 verificaciones literales) |
| **S6** | Mejores puestos visibles | **Re-basado 2026-11-29 al alcance declarado**: con el filtro por área del perfil, `aplicar`+`revisar` ≥ 10 y `no_prioritario` < 600, **sin tocar umbrales** | `… -m jobpulse_v15 viabilidad top --limit 1` | 🟡 2026-12-16: **en el filo** — aplicar 5 + revisar 5 = **10 ≥ 10** ✓ · no_prioritario 379 < 600 ✓ · pero `veto` = **675** (606 `fuera_de_area` por solo 2 áreas marcadas) |
| **S7** | Postulaciones registradas | `postulaciones` > 0 | `… -m jobpulse_v15 postulaciones list` | ⬜ (0 el 2026-12-16; la pestaña de la UI v2 está implementada y testeada, falta usarla) |
| **S8** | Decisiones E1–E4 cerradas o explícitamente diferidas | Cada decisión con veredicto escrito en el handoff/PLAN_MEJORAS | `grep` de la decisión en `docs/` | ⬜ |

---

## 9. Protocolo de reanudación (sesión nueva, tokens limitados)

1. Leer el **handoff más reciente** `docs/bitacora/HANDOFF_SESION_*.md` (pendiente inmediato; la bitácora quedó en `bitacora/` desde la reestructura del 2026-12-14).
2. Leer **este plan**: §2 (base) y §8 (tabla de estados).
3. Correr:
   ```powershell
   $py = ".\.venv\Scripts\python.exe"
   & $py -X utf8 tools\checkpoint_objetivos.py
   & $py -X utf8 tools\perfil_preguntas.py --top 15
   & $py -X utf8 -m jobpulse_v15 viabilidad top --limit 1
   ```
   (mediciones **solo lectura**. El **camino del usuario** es la UI v2:
   Perfil → Scraping → Vacantes; el botón **«Completar perfil…»** de la
   pestaña Perfil es el flujo real — `perfil_preguntas.py` es solo su
   envoltorio de verificación.)
4. Comparar con §2 → actualizar la columna **Estado** de S1–S8 → retomar el
   primer ⬜ (si la Fase A está a medias, seguir ahí; no saltar a C).
5. Duda de regla → `docs/REGLAS_NEGOCIO_EDUCACION.md` y `AGENTS.md`.
6. Al cerrar sesión: handoff nuevo + **commit** (no push sin confirmación).

---

## 10. Reglas duras que este plan no toca

- Umbrales del Paso 5 **congelados** (0.60 / 0.80): el crecimiento de
  `aplicar` viene de **datos**, no de aflojar.
- Estados solo con **corrida nueva** (nunca `UPDATE`).
- Hechos de perfil solo si son **reales** (nada hardcodeado, perfil = facts
  en BD) y con `codigo_canonico` (sin él, el motor lo ignora en silencio).
- Educación: nunca descartar por falta de información; «en curso» exige
  ≥80 % documentado; `educacion_no_confirmada` solo lo firma una segunda
  persona.
- Dedupe conservador: nunca borrar ni fusionar automáticamente.
- Backup antes de operaciones sobre el corpus; BD no está en git;
  **no pushear sin confirmación del usuario**.
- Dos Pythons: app/CLI → `.\.venv\Scripts\python.exe -X utf8` ·
  tests → `python -m pytest tests/ -q` (python del sistema).
