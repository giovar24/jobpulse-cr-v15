# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-10 (el salario de rellenoAmpliado: montos sueltos, "Sin dato"
> en la UI, y el campo de la fuente NO tapa la descripción)**.

## Cómo retomar (próxima sesión)

1. **Verificar la suite antes de tocar nada**: `python -m pytest tests/ -q`
   (~13 min; cada test crea una BD temporal con 34 migraciones). Última
   corrida completa: **1476 passed + 2724 subtests** (2026-12-10, 12m53s,
   con el salario de relleno ampliado).
2. Después: seguir con "Pendientes en orden" de abajo (firma HPE → re-pase
   IA de los 3 idiomas → Workday 429 → taxonomía).

## Dónde estamos (una línea)

Corpus reconstruido desde cero (**697 avisos**), pipeline completo procesado
desde la UI v2. **Corrida vigente del Paso 5: `20261208_113924`** (evidencia
**TODO CUADRA**, 76 literales). **La regla C está CONECTADA y medida**:
`descartada` 47 → 47 y Amazon **sin descartar** (puntaje 0.25). **Solo queda
1 caso `educacion_no_confirmada`** (HPE): espera la **firma** de la 2ª
persona. Esta sesión (**2ª parte**) cerró el **salario de relleno**: montos
sueltos (`$1`) detectados, la UI los marca **"Sin dato"**, y el campo de la
fuente **no tapa** el salario real de la descripción.

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-10, cierre de sesión) |
|---|---|
| Avisos | **697** (barrido desde la UI v2: 129 sitios activos, 124 sin error) |
| Análisis | 697/697 vigentes · **2.713 requisitos** · 1 sin `codigo_canonico` (`skill:matlab`, en cola) |
| IA local | Gemma 4 E2B QAT · pase de dominios **completo 2026-12-08** (696 consultas, ~2 h): **687 guardados** + 1 ya clasificado = **688/697 ofertas** (9 sin dominios: la IA no vio ninguno). Snapshot de enriquecimiento sin cambios desde 2026-12-05: **541 huecos críticos**, **0 recuperables críticos**; `work_mode` en **309 `unknown`** |
| **Regla C (capas 1-3)** | ✅ **Conectada**: catálogo `dominio` 22 + `dominio_alias` 149 + `dominio_grupo` 5/17 + hechos `profile_fact_dominio` 29 + oferta `job_dominio` 1401 filas. Motor: requisito × dominio por **cita literal** (fallback alias, **nunca** la suma total), mínimo estricto, ancla al `text_hash`. Detalle: `PLAN_MEJORAS.md` §6.4 · `ESTRUCTURA_BD.md` §4.9 |
| **Corrida vigente Paso 5** | **`20261208_113924`** (697 evaluadas): 22 calificadas · 365 fuera_de_area · 47 descartadas · 139 revisar_a_mano · 124 datos_insuficientes. Cambio vs. `20261206_091519`: **11 cambios, todos → `datos_insuficientes`**, **`descartada` sin cambios (47)** — la experiencia ya no se cuenta por la suma global. Amazon sigue `revisar_a_mano` / puntaje 0.25. **SIN cambios en esta sesión**: la limpieza de datos basura (P6/P8) y la ampliación del salario de relleno **no tocan reglas de matching** |
| `educacion_no_confirmada` | **1 caso abierto** (`workday-TnF-Manager-Systems---Software_1214477-2` — HPE): la IA confirmó que su "or equivalent" es **OTRO TÍTULO** (puesto senior de gestión de ingeniería: 8+ años liderando equipos) → espera la **firma** de la 2ª persona. Hoja: `docs/PASO5_REVISION_PENDIENTES.md` |
| Firmas de educación | **23 en la BD** (22 `no_bloqueo` + 1 `bloqueo_real`) · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **41 firmas** (las 18 con texto cambiado del corpus reconstruido **no aplican**) |
| Viabilidad | Corrida `20261208_113924`: Amazon sigue en `no_prioritario` (sin descartar, ajuste bajo) |
| Evidencia | `PASO5_EVIDENCIA_2026-12-08.md` · verificar: **TODO CUADRA** (76 literales + 23/23 firmas). Se borró la de 2026-12-06 (solo queda la vigente) |
| BD | esquema **34** · 35 tablas · 45 índices · `db check` ok · backups: `pre_relanzamiento_2026-12-03.db`, `pre_firma_16_2026-12-03.db`, `pre_030_20261205.db`, `pre_031_20261205.db`, `pre_paso5_20261205.db`, `pre_firma_amazon_20261206.db`, **`pre_p6_p8_20261210.db`** |
| Cola taxonomía | **2.313** variantes sin concepto (se atiende con `taxonomy curate`, NO es bug) |
| **Vía alternativa (IA)** | `job_match_via_ia` con **3 clasificaciones** (Gemini 2.5 Flash): 1 con vía de experiencia · 2 sin vía. Correr: `run_via_alternativa.py --proveedor google --modelo gemini-2.5-flash`; ver: `jobpulse-v15 via list` |

## Scraping (detalle en `docs/SCRAPING.md`)

- **Funciona**: las 14 plataformas. El barrido del 2026-12-03 (desde la UI v2)
  dejó 697 avisos nuevos, 0 duplicados, 124/129 sitios sin error.
- **Pendiente**: **5 sitios Workday en HTTP 429** (accenture, astrazeneca,
  fourseasons, gsknch, roche) — reintentar con IP fría (otro día).
- **Salud**: 71 sitios `zero_results` · 53 `ok` (revisar los `zero_results`
  cuando se pueda).
- **No revertir**: ritmo 8 s de Workday, pausa 15 s entre sitios de la misma
  plataforma, `location=country_query` de LinkedIn, respaldo de fragmentos,
  reintentos SSL de Recruitee (mediciones en `SCRAPING.md`).

## Pendientes en orden

1. **El 1 `educacion_no_confirmada` que queda** (`workday-TnF-Manager-Systems---Software_1214477-2` — HPE): la IA confirmó que su "or equivalent" es **OTRO TÍTULO** → espera la **firma** de la 2ª persona (`jobpulse-v15 decision sign`). La hoja está en `docs/PASO5_REVISION_PENDIENTES.md`. (Los otros 2 ya no están: Amazon firmado y `workday-Senior-Client-Services-Executive` con vía de experiencia.)
2. **Pase IA: re-consultar los 3 avisos con `languages` contaminado**
   (P8, corregido pero **el dato real todavía no se ha extraído**):
   `elempleo-880738` (texto: "B1"), `indeed-5ed5edcc15ef36a1` (texto: "C1"),
   `workday-Manufacturing-Engineer--Orthopeadics--Grecia--Costa-Rica-_R-110515`
   (texto: "English"). Con la corrección el pase los vuelve a consultar; si
   el texto tiene nivel CEFR, el aviso gana su requisito de idioma. **No
   afecta al Paso 5 hasta que se corra el pase + re-análisis + backfill + una
   corrida nueva.**
3. **P9 · punto ciego de `avisos_con_campos_sin_integrar`** (latente, **0
   activos**): la SQL solo revisa los avisos con **0** requisitos
   `source_field`, así que los **642** que ya tienen alguno nunca se
   verifican. Medido el 2026-12-09: los 642 verificados uno por uno, **0 con
   análisis obsoleto** (el dato está correcto). El riesgo es para futuros
   scrapes: conviene ampliar la SQL.
4. **Re-barrido de los 5 Workday en 429** (otro día, IP fría).
5. **Taxonomía**: `taxonomy curate --apply` (reconstruye la cola; después de
   curar hay que **re-analizar los avisos que ya integraron skills** con
   `enrich requirements-source --apply`, antes del backfill y del Paso 5).
6. **Refinamiento opcional de la capa 2**: las **9 ofertas sin dominios** (la
   IA no vio ninguno: `elempleo-879538`, `procomer-5630`, 3 `workday-*` HR,
   `workday-Payroll-Implementation…`, `workday-Sr-Packaging-Engineer`,
   `workday-Supervisor-de-Produccion-T2`, `recruitee-transperfect-2754024`)
   podrían re-consultarse con **Gemini 2.5 Flash** (mejor en medición que el
   E2B: 18/18 vs 12/18 en vía alternativa) cuando haya cuota —
   `run_dominios.py --job <id> --proveedor google --modelo gemini-2.5-flash
   --confirmar-externo`. Opcional: reclasificar los ~688 con Gemini para
   comparar calidades (E2B sobre-clasifica con pesos bajos: inocuo).
7. **Gemini saturado hoy** (503 "high demand" + 429): no es un bug nuestro;
   reintentar otro día.
8. Postulaciones: la pestaña nueva de la UI v2 está lista (tablas
   `postulacion` + `postulacion_senal`); sin datos de uso todavía.

> **Descartado (2026-12-04)**: el borrador de reglas con las etiquetas
> "Elegible por equivalencia" / "No cumple título" / "Verificar con
> reclutador" y la sección "Reglas de honestidad al redactar" **no se
> implementará**: era de una herramienta de **repostreo de CV**, no de este
> proyecto. No volver a pedir el texto truncado ni a buscar dónde encajar esas
> etiquetas.

## Última sesión — qué se hizo y por qué (2026-12-10, 2ª parte: el salario de relleno)

> Esta sesión se abrió con la pregunta del usuario: *"si encuentra un
> salario como $1, ¿no se tomará como un salario real?"*. La respuesta
> correcta era "casi": el **rango** de relleno (`₡1 - ₡1`) ya estaba
> corregido, pero un **monto suelto** (`$1`) **no**. La sesión lo cerró, y
> de paso capturó el caso de fondo que el usuario explicó.

| Se hizo | Por qué |
|---|---|
| **El monto SUELTO de relleno ya se detecta**: `salario.es_salario_de_relleno()` reconoce `$1`, `€5`, `₡111` (no solo los rangos `X - Y`) | El usuario preguntaba justo por el `$1`. Medido en el corpus real: **ninguna** fuente emite un monto suelto (las 66 formas distintas son `₡N - ₡N` de ANE o `¢ N a N mil` de Elempleo), pero la regla debe ser correcta por si una fuente nueva lo trae. La puerta del prompt y el contador usan la **misma** función, así que no pueden discrepar |
| **El corte es POR MONEDA**: en `₡` hasta 3 cifras (`₡111` es relleno), en `$`/`€` solo **1** (`$15` **no** es relleno) | Un test lo detectó: `$15` puede ser una tarifa **por hora** real (caso Workable "Earn $15 USD per hour"). En colones 111 colones no es un salario en ninguna moneda; en dólares `$15` sí puede ser real. Sin este matiz, la regla habría matado una tarifa real |
| **El campo de la fuente NO tapa la descripción** (verificado con un test end-to-end) | El usuario explicó el caso real: *"en muchas ocasiones el salario real va en la descripción y no en el campo de salario, porque la persona que rellenó la información no supo o no pudo poner en la casilla correcta"*. La puerta del prompt es un **OR**: entra si el campo trae un dato real **o** si el TEXTO declara salario. Con `₡1 - ₡1` + "El salario es de $20,000 USD anuales" en la descripción → **el prompt se dispara y extrae la cifra real** |
| **El predicado SQL del contador usa la función `ES_RELLENO_SALARIO`** (misma regla Python) | Antes, un aviso con relleno **sin** salario en el texto contaba como "hueco pendiente" aunque no hubiera nada que extraer: el panel y el extractor no concordaban. Ahora SQL y Python coinciden (verificado caso por caso) |
| **La UI v2 muestra "Sin dato"** y el relleno **no cuenta** en el indicador "con salario" | Decisión del usuario: *"ocultarlo y marcarlo como sin dato"*. Antes la columna showed "₡1 - ₡1" (que hace pensar que el puesto paga 1 colón) y el aviso contaba como "con salario". El `salary_raw` original **se conserva** en la BD (auditoría); solo cambian la presentación y el contador |
| **Verificación contra el corpus real**: los **66** `salary_raw` distintos → **0 incoherencias** (relleno ⇒ sin cifra guardada) | Medir antes de dar por buena una regla. Confirmó que se conservan `¢ 250 mil` (250.000 colones), `₡50000 - ₡50000` (50.000 colones: un optometrista en Puntarenas, cifra real cuyo número **no aparece en el texto**, solo en el campo) y el caso `$15 USD/hora` de Workable (que llega por la descripción, `salary_raw` es `NULL`) |
| **Tests**: `test_salario.py` (+4), `test_ia_enrichment.py` (+3), `test_ui_v2.py` (+2) · suite completa **1476 passed + 2724 subtests** (12m53s) | Fijar lo determinista: el relleno se reconoce (rango y monto suelto), un rango real no, `¢ N mil` no, el SQL coincide con el Python, la UI dice "Sin dato" y el contador no lo cuenta, y el campo de relleno **no** impide extraer el salario de la descripción |
| Docs: `IA_ENRIQUECIMIENTO.md` (tabla del relleno + el caso del campo mal puesto), `ESTRUCTURA_BD.md` (§4.11), `AGENTS.md` (gotcha 18) | Lo que debe sobrevivir: **por qué** el corte es por moneda, **por qué** el campo no tapa la descripción, y qué se decidió en la UI |

### La regla del salario de relleno (resumen para la próxima sesión)

Vive en **`salario.es_salario_de_relleno(raw)`** (fuente única; la usan el
extractor **y** el contador):

| Forma | ¿Dato? | Por qué |
|---|---|---|
| `₡1 - ₡1`, `₡111 - ₡111`, `₡1 - ₡2` (rango de ≤3 cifras) | **NO** | Nadie cobra 1 colón. |
| `$1`, `€5` (monto suelto; en `₡` hasta 3 cifras, en `$`/`€` solo 1) | **NO** | El mismo marcador sin rango: la persona no puso el salario. |
| `¢ 250 mil`, `¢ 550 a 650 mil` | **SÍ** | 250.000–650.000 colones: el «mil» los salva y el patrón solo reconoce el texto **completo**. |
| `₡50000 - ₡50000` | **SÍ** | 50.000 colones (optometrista, Puntarenas): 4+ cifras, cifra real. |
| `$15`, `$15 USD` | **SÍ** | Puede ser una tarifa **por hora** real. |

- Un relleno ⇒ **no** se guarda cifra, **se conserva** el texto original, y
  la UI lo muestra como **"Sin dato"** (no cuenta como "con salario").
- El **campo no tapa la descripción**: la puerta del prompt es un OR, así
  que el salario real que está en el texto **sí** se extrae.
- No hizo falta **migración**: la migración 034 ya había limpiado los datos;
  esta vez solo se amplió la regla (verificado: 0 incoherencias).

## Qué NO rehacer (ya está completo)

- **La deuda del pase IA (P5/P6/P8/P9)**: medida y resuelta el 2026-12-10.
  - **P5**: ya lo resolvía `ats.es_frase_de_tarea` (1485 de 1492). **No
    volver a "filtrar frases"**: ya se filtran. Los 7 que quedan en la cola
    son candidatos legítimos de taxonomía.
  - **P6 y P8**: corregidos en el código **y** limpiados con la migración
    **034**. No volver a borrar datos a mano ni a reescribir la regla: vive
    en `salario.es_salario_de_relleno` y `ia_enrichment._languages_utiles`.
  - **P9**: el punto ciego **existe** (la SQL solo mira avisos con 0
    requisitos `source_field`), pero hoy afecta a **0** avisos. Ampliar la
    SQL es una mejora de robustez, no una corrección de datos.
- **La regla del salario de relleno (2026-12-10)**: ampliada y verificada
  (montos sueltos, corte por moneda, "Sin dato" en la UI, campo que no tapa
  la descripción). **No volver a discutir** si `$1` es un dato: **no lo es**.
  La regla vive en `salario.es_salario_de_relleno`; el detalle está en
  `IA_ENRIQUECIMIENTO.md` y `ESTRUCTURA_BD.md` §4.11.
- **La regla C, capas 1-3 (2026-12-08)**: implementadas, medidas y
  commiteadas (`3046788`). No volver a construir el catálogo de dominios,
  el resolver de alias, la clasificación IA ni el emparejamiento por cita.
  Lo que falta es **refinamiento** (9 ofertas sin dominios, posible
  comparación con Gemini), no construcción. Plan y estado:
  `PLAN_MEJORAS.md` §6.4.
- **La medición de la regla C**: criterio de aceptación **cumplido**
  (`descartada 47→47`, Amazon sin descartar con puntaje 0.25). No repetir
  la corrida "para confirmar": está en `ESTRUCTURA_BD.md` §5 y en la
  evidencia `PASO5_EVIDENCIA_2026-12-08.md`.
- **Los tres bugs de la capa 1** (acentos, hecho `total`, código muerto):
  corregidos con tests. Si un alias "no casa", mirar `normalizar` y
  `_plegar_acentos` antes de culpar al resolver.
- **La limpieza + barrido + pipeline desde la UI v2** (2026-12-03): hechos de
  punta a punta sobre los 697 avisos. No repetir salvo que se scrapeen avisos
  nuevos (solo los pasos sobre lo nuevo).
- **Las firmas educativas** (23 en la BD; hoja canónica con 41): están en la BD
  y en `docs/PASO5_FIRMA_EDUCACION.json`. Si un `clean_run.py SI` borra
  `job_match_decision`, restaurarlas con `decision sign --file
  docs/PASO5_FIRMA_EDUCACION.json` (aplica solo las firmas cuyo texto siga
  idéntico: las 18 del corpus viejo ya **no aplican** porque el texto cambió).
- **La regla de vía alternativa**: ya está en el código
  (`matching.evaluar_educacion_con_decision`, `viabilidad.es_knockout`) y
  documentada en `docs/REGLAS_NEGOCIO_EDUCACION.md` (R6) y
  `docs/MOTOR_VIABILIDAD.md`. No volver a discutir el `no_bloqueo`: está
  firmado y medido.
- **La vía alternativa clasificada por IA (2026-12-05)**: ya está CONECTADA
  (`job_match_via_ia` + `matching.evaluar_educacion` + `run_via_alternativa.py`).
  No volver a "descubrir" que el regex no distingue "or equivalent experience"
  de "or equivalent field of study": **medido**, y por eso existe la IA. No
  volver a inventar un clasificador de "equivalencia" propio: el discriminador
  es `via_alternativa.py`, con su prompt y su validación de cita literal.
- **La firma de Amazon (2026-12-06)**: ya está en la BD y en la hoja canónica
  (41 firmas). **No volver a discutir** si ese caso descarta: el veredicto es
  `no_bloqueo` y el criterio está escrito con las dos citas literales. Es
  además el **caso de calibración** de la regla C: sin descartar, con ajuste
  bajo por los requisitos de *desarrollo de software*.
- **La decisión de la "regla C" (2026-12-06)**: el usuario descartó las
  opciones conservadoras/liberal por puras y eligió la **más equilibrada**
  (concepto + regla con umbrales + firma para lo que no se puede decidir).
  No volver a proponer "cuánto vale el equivalente" como un número global:
  **no lo hay**, y esa era la raíz de la ambigüedad.
- **Los embeddings NO se reinstalan** (decisión 2026-12-06): sirven como
  mapa de dominios, no como juez (`PLAN_MEJORAS.md` §6.3).
- **La regresión de scraping del 2026-12-01** (tests en verde).
- **ANE**: sesión restaurada y guardada (`data/usuario/sesiones/ane.json`); si
  vuelve a caducar, `login_ane.py --mantener-abierto` y barrer de inmediato.
- **La investigación de Ollama Cloud**: ya se sabe que la clave existe y es
  válida, y que el bloqueo es de **créditos**, no de modelo. No volver a
  probar 58 variantes; solo avisar al usuario si compra créditos o subscribe
  (`ollama.com/plans`: Pro $20/mes = $60 de créditos).
- **El benchmark del detector de vía alternativa**: está en
  `docs/REGLAS_NEGOCIO_EDUCACION.md` §R6.2 con la verdad de referencia. Para
  volver a medir, cambiar el prompt o el modelo y reetiquetar solo los casos
  que cambien.
- **Las etiquetas "Elegible por equivalencia" / "No cumple título" /
  "Verificar con reclutador"** (descartadas el 2026-12-04): eran de una
  herramienta de **repostreo de CV**, ajena a este proyecto. No hay que
  implementarlas ni preguntar por la sección truncada.
- **El apagado remoto de la UI v2** (`ui_apagado.py` + `ui status` / `ui stop`):
  ya está implementado, probado end-to-end y documentado. No rehacer el
  mecanismo ni volver a preguntarse si conviene una señal: en Windows
  `os.kill(SIGINT)` **mata** el proceso y la seña en archivo es la única vía
  de cierre ordenado.
- **El pase de IA destrabado (2026-12-04)**: `region` ya es crítico en el
  extractor y en el SQL; el veredicto cuenta solo huecos recuperables
  (`_sin_dato`); los estancados se persisten por hash de texto. No volver a
  "arreglar" el `atascado` contando huecos que la fuente no publica: el
  snapshot ya separa `huecos_recuperables` de `huecos_sin_dato`.
- **La normalización de lo que devuelve la IA (2026-12-05)**: `employment_type`
  (mapa canónico + migración **030**), `languages` (solo idiomas de la
  taxonomía) y `work_mode` por patrones literales. No volver a guardar la
  respuesta del modelo tal cual; si se añade un patrón o se cambia un prompt,
  la huella de `ia_estancados.json` invalida el archivo sola (no borrarlo a
  mano).
- **La limpieza de caché IA**: implementación única `caches.limpiar_ia`
  (solo `[0-9a-f]{32}.json`), expuesta en `jobpulse-v15 ia limpiar-cache` y
  en `run_enriquecimiento.py`. No duplicar el borrado ni usar `*.json` a
  secas (borraría archivos ajenos del usuario).
