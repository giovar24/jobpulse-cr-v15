# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-06 (firma de Amazon como `no_bloqueo` + decisión de la regla C:
> matching holístico — perfil por dominios + concepto de IA)**.

## Cómo retomar (próxima sesión)

1. **Verificar la suite antes de tocar nada**: `python -m pytest tests/ -q`
   (~10 min). Última corrida completa: **1326 passed + 2664 subtests**
   (2026-12-04). El 2026-12-05 se corrieron los archivos afectados por la vía
   alternativa (`test_matching`, `test_decisiones`, `test_viabilidad`,
   `test_via_alternativa`, `test_via_alternativa_ia`, `test_migraciones`,
   `test_pipeline_metricas`, `test_cli_sitios`, `test_cli_viabilidad`):
   **299 passed + 2421 subtests** (7 h 07 min: cada test crea una BD temporal
   con 31 migraciones). La suite completa con estos cambios está **pendiente**.
   El 2026-12-06 **no se tocó código**: solo se firmó un caso (datos), así
   que la suite sigue valiendo.
2. Después: seguir con "Pendientes en orden" de abajo (deuda del pase IA →
   Workday en 429 → taxonomía → **la capa holística (regla C)** → el 1 caso de
   educación abierto).

## Dónde estamos (una línea)

Corpus reconstruido desde cero (**697 avisos**), pipeline completo procesado
desde la UI v2. **Corrida vigente del Paso 5: `20261206_091519`** (evidencia
**TODO CUADRA**, 76 literales). **Solo queda 1 caso `educacion_no_confirmada`
** (HPE): el caso Amazon ya está **firmado `no_bloqueo`** y quedó **sin
descartar pero con ajuste 13.3 / banda `no_prioritario`** — exactamente la
política que el usuario definió: *"lo que impide el descarte es la vía por
experiencia; lo que baja el score son los otros requisitos"*. El programa
**ya resuelve por sí solo** cuándo el "equivalente" es una vía (IA +
`job_match_via_ia`, migración 031) y cuándo es otro título. **Lo que falta es
la capa holística (regla C)**: hoy el matching evalúa **requisito por
requisito** y el perfil solo aporta 4 categorías (`skill`, `language`,
`education`, `license`) + la **suma** de años; las certificaciones (4× CCNA),
la experiencia **por rol** (9.4 años de soporte TI entre 5 puestos) y los
proyectos son **invisibles** para el motor. Falta: la deuda del pase IA (P5–P9),
reintentar 5 Workday en 429, curar la taxonomía, **firmar el caso HPE** y
construir la capa holística.

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-06, cierre de sesión) |
|---|---|
| Avisos | **697** (barrido desde la UI v2: 129 sitios activos, 124 sin error) |
| Análisis | 697/697 vigentes · **2.713 requisitos** · 1 sin `codigo_canonico` (`skill:matlab`, en cola) |
| IA local | Gemma 4 E2B QAT · pase re-corrido 2026-12-05 (408 avisos, 1.630 s): 19 críticos + 8 secundarios enriquecidos. Snapshot: **541 huecos críticos**, **0 recuperables críticos**, **3 secundarios recuperables** (1 idioma, 2 salarios de Ashby); el resto es "la fuente no lo publica". `work_mode` sigue en **309 `unknown`** |
| **Corrida vigente Paso 5** | **`20261206_091519`** (697 evaluadas): 24 calificadas · 365 fuera_de_area · 47 descartadas · 148 revisar_a_mano · 113 datos_insuficientes. Cambio vs. `20261205_151141`: `educacion_no_confirmada` **2 → 1** (Amazon firmado), `educacion_no_cumple` **52 → 56**; **`descartada` no cambió** (47) — la firma no descartó nada |
| `educacion_no_confirmada` | **1 caso abierto** (`workday-TnF-Manager-Systems---Software_1214477-2` — HPE): la IA confirmó que su "or equivalent" es **OTRO TÍTULO** (puesto senior de gestión de ingeniería: 8+ años liderando equipos) → espera la **firma** de la 2ª persona |
| Firmas de educación | **23 en la BD** (22 `no_bloqueo` + 1 `bloqueo_real`) · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **41 firmas** (las 18 con texto cambiado del corpus reconstruido **no aplican**: quedan ancladas a un texto que ya no existe → aviso "desconocidas" al firmar) |
| Viabilidad | `aplicar 3 · revisar 2 · no_prioritario 248 · sin_datos 32 · veto 412` (corrida `20261206_091519`) — **sin cambios**: Amazon sigue en `no_prioritario` |
| Evidencia | `PASO5_EVIDENCIA_2026-12-06.md` · verificar: **TODO CUADRA** (76 literales: 47 descartadas + 1 abierta + 23 firmas + 5 histology). Se borraron las de 2026-12-02/03/05 (solo queda la vigente) |
| BD | esquema **31** · `db check` ok · backups: `pre_relanzamiento_2026-12-03.db`, `pre_firma_16_2026-12-03.db`, `pre_030_20261205.db`, `pre_031_20261205.db`, `pre_paso5_20261205.db`, `pre_firma_amazon_20261206.db` |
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

1. **Deuda del pase IA que sigue abierta** (no se tocó el 2026-12-05):
   - **P5 · skills como frases**: 979 de 5.234 skills tienen >3 palabras y no
     son encolables en la taxonomía (`conceptos.MAX_PALABRAS_VARIANTE`).
   - **P6 · salarios basura**: `_RE_SALARIO_FALSO` solo atrapa `₡1 - ₡1`
     exacto; hay ~18 filas CRC con `salary_min < 1000` (`₡1`, `₡100`…).
   - **P8 · `languages` ya guardados**: las 2 filas con lenguajes de
     programación/lugares (`elempleo-880738`, `workday-Manufacturing-Engineer…`)
     no se re-extraen porque `languages` no está vacío; el filtro nuevo solo
     protege las filas nuevas.
   - **P9 · punto ciego de `avisos_con_campos_sin_integrar`**: puede dejar
     avisos sin re-analizar; revisar antes de confiar en el re-análisis.
2. **Re-barrido de los 5 Workday en 429** (otro día, IP fría).
3. **Taxonomía**: `taxonomy curate --apply` (reconstruye la cola; después de
   curar hay que **re-analizar los avisos que ya integraron skills** con
   `enrich requirements-source --apply`, antes del backfill y del Paso 5).
4. **El 1 `educacion_no_confirmada` que queda** (`workday-TnF-Manager-Systems---Software_1214477-2` — HPE): la IA confirmó que su "or equivalent" es **OTRO TÍTULO** (puesto senior de gestión de ingeniería: 8+ años liderando equipos de software → la vía por experiencia **no aplica**) → espera la **firma** de la 2ª persona (`jobpulse-v15 decision sign`). La hoja está en `docs/PASO5_REVISION_PENDIENTES.md`.
   **Los otros 2 ya no están**: Amazon (firmado `no_bloqueo` el 2026-12-06) y `workday-Senior-Client-Services-Executive_R2025-244318` (la IA vio vía de experiencia).
5. **La capa holística (regla C)** — decidido por el usuario el 2026-12-06: el matching debe leer **el contexto completo del CV**, no requisito por requisito. Ver el plan en "Última sesión — 2026-12-06" abajo y en `docs/PLAN_MEJORAS.md` §6.4.
6. Postulaciones: la pestaña nueva de la UI v2 está lista (tablas
   `postulacion` + `postulacion_senal`); sin datos de uso todavía.

> **Descartado (2026-12-04)**: el borrador de reglas con las etiquetas
> "Elegible por equivalencia" / "No cumple título" / "Verificar con
> reclutador" y la sección "Reglas de honestidad al redactar" **no se
> implementará**: era de una herramienta de **repostreo de CV**, no de este
> proyecto. No volver a pedir el texto truncado ni a buscar dónde encajar esas
> etiquetas.

## Última sesión — qué se hizo y por qué (2026-12-06, firma de Amazon + regla C)

| Se hizo | Por qué |
|---|---|
| **Firmado Amazon `linkedin-4492766023` como `no_bloqueo`** (hoja canónica `PASO5_FIRMA_EDUCACION.json` → 41 firmas; 23 aplicadas a la BD) | Veredicto del usuario: *"en el caso de Amazon no descarta"* → el aviso abre vía por experiencia (`«2+ years of technical support, or 2+ years of software development experience»`) → el título **no bloquea**. Criterio con las **dos citas literales** del aviso (el título y la vía) |
| **Corrida nueva del Paso 5** `20261206_091519` + evidencia + verificación + hoja de pendientes | Regla dura: cada cambio de veredicto = **corrida nueva** (nunca `UPDATE`). Resultado: `educacion_no_confirmada` **2 → 1**, `descartada` **47 → 47** (la firma no descartó nada), bandas **sin cambios**. `verificar_evidencia.py`: **TODO CUADRA** (76 literales) |
| **Amazon medido**: `revisar_a_mano` / `educacion_no_cumple`, **ajuste 13.3**, banda `no_prioritario`, resumen `deseables 25%` (faltan **Java** y **C#**) | Confirma la política del usuario al pie de la letra: *"lo que hace que no se descarte es la vía por experiencia; lo que baja el score son los otros requisitos"*. El título no bloquea, pero **el ajuste baja por lo que no cumples** (desarrollo de software) |
| **Decidida la "regla C"** (la más equilibrada) para el matching holístico: la decisión se toma con **todo el contexto de la oferta × todo el contexto del CV**, no con una frase | El usuario: *"es muy ambiguo para definir con solo 3 opciones… la opción C sería la que parece más fiable"* y *"no es que tenga una sola cosa, son varias, pueden ser muy variadas"* (Coursera + portal IBM + proyectos publicados + años de trabajo = "el equivalente") |
| **Diseñado el plan de la capa holística** (3 capas + firma): (1) perfil por **dominios** canónicos, (2) IA que lee **aviso + CV** y devuelve **conceptos** (dominio pedido, vía, nivel que declara), (3) **regla** con umbrales auditables, (4) **firma humana** solo para lo que no se puede decidir | Hoy el motor evalúa **requisito por requisito** y el perfil solo aporta 4 categorías + la **suma** de años: tus 4× **CCNA**, tus **9.4 años de soporte TI** (5 puestos) y los proyectos son **invisibles**. `total_anos ≥ 2` "cumple" por el motivo equivocado (cuenta años de recepción de materiales) |
| **Embeddings: NO se reinstalan** (el modelo primario estaba *gated* 401; el fallback solo movía el **orden**, 0 cambios de banda) | El embedding ayuda como **mapa de dominios** (sugerir "technical support" ↔ "Service Desk Analyst"), no como juez: un cosine 0.92 entre "Coursera + proyectos" y "desarrollador web" **no** significa "cumple el bachelor". Queda como **componente opcional**, solo si el mapeo por dominio deja huecos, con medición previa (`PLAN_MEJORAS.md` §6.3/§6.4) |

### El plan de la capa holística (regla C) — para la próxima tanda

**Principio**: la IA **no decide**; clasifica **conceptos**. La **regla** decide con umbrales
fijos. La **firma** humana queda solo para lo que la regla no puede resolver.

| Capa | Qué hace | Dónde |
|---|---|---|
| **1 · Perfil por dominios** | Cada hecho `experience` / `certification` / `project` / `skill` recibe un **dominio canónico** (`soporte-ti`, `service-desk`, `networking`, `web-dev`, `logistica`…) + años + evidencia. Hoy `certification`/`project`/`experience` **no tienen código canónico** y el motor **no los lee** | `candidate_profile_facts` (migración nueva) + `matching` |
| **2 · Concepto (IA)** | Lee el aviso **completo** + el CV **completo** → devuelve **conceptos**: dominio pedido, vía que abre, nivel que declara, **y si el CV cubre ese dominio** — con **cita literal** de cada afirmación | `via_alternativa.py` (extender) + `job_match_via_ia` (extender) |
| **3 · Regla** | Umbrales **fijos y auditables**: el dominio pedido debe estar cubierto **y** los años ≥ mínimo **y** el nivel declarado ≤ nivel que alcanzas. Si falta algo → `revisar_a_mano`, **nunca** `descartada` | `matching.py` |
| **4 · Firma** | Solo donde la regla no puede decidir (como hoy) | `job_match_decision` |

**Sub-capas dentro de la 1 (deterministas, empezar por aquí)**:
- **1a · Escalón 3.5 "certificación profesional superior"** (CCNA / CCNP / CCIE / CompTIA): hoy la escalera es `secundaria(1) < técnico(2) < estudiante avanzado(3) < universitaria(4) < posgrado(5)` y **una CCIE/CCNP/CCNE no cabe en ningún escalón** (no es universitaria, pero el mercado la trata casi como título) → `nivel_escala` + `concepto`
- **1b · `certification` pasa a ser comparable**: hoy es **informativa** (`cv_comparativa.py` dice "bloquean nada") → el motor no puede ver que tienes CCNA
- **1c · Experiencia por rol, no por suma**: `cumple_experience` pasa de `total_anos ≥ n` a "años **en el dominio que pide el aviso** ≥ n" → Amazon: "2+ years of technical support" → **9.4 años** ✅ (hoy "cumple" por el motivo equivocado)

**Caso de calibración real (no inventado)**: Amazon. Con la regla C debe quedar **sin descartar**
(vía por experiencia en el dominio `soporte-ti` que sí cubres) y **con ajuste bajo** (te faltan
Java/C# y el dominio `desarrollo-software`). Es el criterio de aceptación de la capa 3.

## Última sesión — qué se hizo y por qué (2026-12-05, vía alternativa por IA)

| Se hizo | Por qué |
|---|---|
| **Conectada la IA de vía alternativa al motor** (`job_match_via_ia`, migración **031**; `matching.evaluar_educacion` la consulta; `run_via_alternativa.py`; `jobpulse-v15 via list`) | El usuario pidió *"que el programa pueda resolver cuándo es uno u otro"*. El módulo `via_alternativa.py` **ya existía** (prompt, cita literal, corrección del subtipo, medición 18/18) pero **nadie lo invocaba**: estaba desconectado. Ahora la IA clasifica el texto y **el motor aplica la regla** |
| **El motor distingue vía de "otro título"** (con vía → `faltante`, el título NO bloquea; sin vía → el caso sigue abierto para la firma) | El regex `matching._tiene_alternativa` acierta igual en *"or equivalent experience"* y en *"or equivalent field of study"*: en ambos deja el caso abierto. **No puede** distinguirlos — esa era la causa de la confusión con "educación equivalente" |
| **La clasificación se guarda anclada al `text_hash`** del aviso (como la firma) | El Paso 5 tiene que ser **determinista**: si la IA se consultara en vivo, el resultado dependería del modelo disponible ese día. Si el aviso se re-raspa y su texto cambia, la clasificación deja de aplicar y el caso vuelve a quedar abierto |
| **La IA nunca descarta; la firma de la 2ª persona manda** | Regla dura del proyecto: la IA *clasifica el texto*, la *regla decide*. La clasificación se consulta **después** de `job_match_decision`, y como máximo deja de bloquear (el hueco baja el ajuste, R6) |
| **3 casos clasificados con Gemini 2.5 Flash** (1 con vía de experiencia · 2 sin vía) + **Paso 5 re-corrido** (`20261205_151141`) + evidencia + verificación | Cerrar el círculo sobre el corpus real: `educacion_no_confirmada` **3 → 2**, `educacion_no_cumple` **51 → 52**, `descartada` **47 → 47** (la IA no descartó nada) y las bandas **sin cambios**. `verificar_evidencia.py`: **TODO CUADRA** (70 literales) |
| Tests: `test_via_alternativa_ia` (nuevo, 15 tests) + los 8 archivos afectados | Fijar lo determinista: el ancla por hash, "la IA no pisa al motor", "la firma manda sobre la IA", "la IA nunca descarta" y la versión del esquema (30 → 31). **299 passed + 2421 subtests** |
| Docs: `REGLAS_NEGOCIO_EDUCACION.md` (§R6.1.0 nuevo), `ESTRUCTURA_BD.md` (031), `PIPELINE.md` (paso 6-bis), `AGENTS.md` (esquema 31 + la regla) | Lo que debe sobrevivir: **por qué** la IA es el discriminador que el regex no puede ser, y qué NO puede hacer (nunca descartar, nunca firmar) |

## Última sesión — qué se hizo y por qué (2026-12-05, IA: normalización)

| Se hizo | Por qué |
|---|---|
| **P2 · patrones de `work_mode`** (`hybrid work model`, `modelo de trabajo híbrido`, `remote with occasional office`, `on-site presence`, `requires to be on site`) | Medido en la corrida anterior: el E2B devolvía `unknown` en 322 avisos aunque el texto **sí** declaraba la modalidad. Los patrones la resuelven **sin llamar al modelo** (verificado: 0 avisos siguen `unknown` cuando un patrón dispara) |
| **P3 · `employment_type` canónico** (`_normalizar_employment_type` + migración de datos **030**) | El modelo devolvía `Full time`/`FullTime`/`Full Time`/`Part time`/`—`: cuatro grafías del mismo tipo. La migración dejó `Full-time` 404→**617**, `Part-time` 8→**11**, `Contract` 55→**56**, `—`→`NULL`. Es de **datos**, no cambia columnas |
| **P4 · filtro de `languages`** (`_limpiar_languages`) | El modelo confundía idiomas con lenguajes (`Python`, `Java`, `HTML`) y lugares (`Grecia`, `Costa Rica`). Ahora solo pasa lo que `idiomas.nombre_idioma_a_variante` reconoce y con clave canónica (`English`→`ingles`); un dict vacío **no se guarda** |
| **P7 · huella de reglas en los estancados** (`_huella_reglas`) | El archivo se anclaba solo al texto: mejorar un prompt o cambiar de modelo **no** rescataba los 425 estancados. Ahora guarda `"reglas": sha256(prompts + patrones + IA_MODEL + IA_BASE_URL)[:16]`; si no coincide (o falta, como el archivo viejo) **se ignora entero** y se reintenta |
| **`run_enriquecimiento.py --help`** ya no arranca una corrida | El script lee `sys.argv` a mano: `--help` ejecutaba el pase completo (medido: 27 min). Ahora imprime el docstring y sale |
| Pase re-corrido con caché limpia (408 avisos, **1.630 s**): 19 críticos + 8 secundarios; re-análisis 1 aviso | Medir los arreglos sobre el corpus real: `work_mode` +13, `employment_type` +8, `city` +3, `languages` +3. Snapshot: **541 críticos, 0 recuperables críticos, 3 secundarios recuperables** |
| Tests: `test_ia_enrichment` (+4 clases), `test_migraciones` y `test_pipeline_metricas` (29→30) | Fijar lo determinista: patrones nuevos, normalización de empleo, filtro de idiomas, huella de estancados y versión del esquema. **153 passed + 2470 subtests** |
| Docs: `IA_ENRIQUECIMIENTO.md` (normalización + huella), `ESTRUCTURA_BD.md` (030), `AGENTS.md` (esquema 30 + huella) | Lo que debe sobrevivir: por qué el archivo de estancados se invalida solo y qué se normaliza al guardar |
| **Paso 5 re-corrido** (`20261205_085503`, 697 avisos) + re-análisis + backfill + evidencia + verificación | Cerrar el pipeline con los campos nuevos de la IA. **Misma distribución de estados** que la corrida anterior (24 calificadas, 47 descartadas, 148 revisar, 113 insuficientes, 365 fuera de área): los campos normalizados no son entradas del matching. Solo 6 avisos movieron cobertura (lenguaje), ninguno de estado. `verificar_evidencia.py`: **TODO CUADRA** (71 literales) |

## Última sesión — qué se hizo y por qué (2026-12-04, IA)

| Se hizo | Por qué |
|---|---|
| **`region` entra en el pase crítico** (`needs_critical_enrichment` + `_WHERE_CRITICO` + prompt de ubicación) | `ia_estado.CRITICOS` ya contaba `region`, pero el extractor solo pedía la ubicación si faltaba `city` → **11 avisos con ciudad y sin provincia eran inalcanzables por código** (y el SQL de selección ni los miraba) |
| **"Hueco recuperable" se redefine** (`ia_estado._sin_dato` + `huecos_sin_dato`): 570 críticos → **3 recuperables** | El veredicto `atascado` era **permanente por construcción**: contaba como recuperable lo que la fuente no publica (324 modalidades no declaradas, 141 ubicaciones solo-país/remoto). Ahora `recuperables + sin_dato = huecos` |
| **Estancados persistentes** (`data/usuario/ia_estancados.json`, `job_id -> sha256(texto)`) | El conjunto vivía solo en memoria: cada corrida reprocesaba los mismos ~450 avisos. Se salta un aviso **solo si el texto no cambió** (si un re-barrido trae más texto, se reintenta) |
| **Caché IA: vaciarla antes de cada corrida** (`run_enriquecimiento.py` por defecto, `IA_LIMPIAR_CACHE=1` para UI/pipeline, `jobpulse-v15 ia limpiar-cache`) | Una corrida "de 33 s" hacía **0 llamadas** (todo de caché) y repetía el veredicto. La limpieza usa la implementación única `caches.limpiar_ia` (solo `[0-9a-f]{32}.json`) |
| Tests: `test_ia_enrichment` (+5), `test_ia_estado` (+`_sin_dato`), `test_ubicaciones_cr` (+2), `test_caches` (+3) | Fijar lo determinista: `region` como crítico, clasificación sin dato, persistencia por hash, interruptor de caché y el comando CLI. **144 passed** en los 5 archivos afectados |
| Docs: `IA_ENRIQUECIMIENTO.md` (estancados + caché), `PIPELINE.md` (paso 3), `AGENTS.md` (gotchas) | Lo que debe sobrevivir: por qué el pase no avanzaba y cómo se vacía la caché |

## Última sesión — qué se hizo y por qué (2026-12-04, madrugada)

| Se hizo | Por qué |
|---|---|
| **`ui_apagado.py`** (nuevo) + comando **`jobpulse-v15 ui status` / `ui stop`** | El usuario: *"cierra sesión, actualiza todo programa el equipo para que cierre todo cuando termines"* + *"también que se apague usando un comando de cli"*. Antes no había **ninguna** forma de cerrar la UI v2 desde fuera (la UI clásica tenía `confirm_exit`; la v2 no) |
| La UI v2 escribe su **seña** (`data/usuario/ui_v15.pid`) al arrancar y la **borra** al salir; vigila el aviso con un `after` de 1 s | El cierre lo hace **la propia UI** (es quien sabe cerrarse bien: suelta SQLite y borra la seña). Un `finally` garantiza que la seña no quede colgando pase lo que pase |
| El aviso de cierre se escribe en un `.tmp` y se renombra encima (`os.replace`) | El `rename` es **atómico** en Windows: la UI nunca lee una seña a medio escribir |
| Detección de proceso **sin dependencias**: `ctypes` + `OpenProcess`/`GetExitCodeProcess` y `QueryFullProcessImageNameW` | `psutil` **no está instalado** y no se puede depender de él. Además el nombre del proceso es lo que evita tocar un **PID reciclado** |
| **Falla en modo seguro**: si no se puede verificar que el PID es un proceso Python, el comando **no lo toca** | Es preferible decir "no puedo verificar" y dejar la UI abierta que matar un proceso ajeno |
| **21 tests nuevos** (`tests/test_ui_apagado.py`) + suite completa | Fijar lo determinista: la seña con BOM, la seña corrupta, el PID muerto, el PID ajeno, el aviso atómico. Suite: **1326 passed + 2664 subtests** |
| Docs: `FLUJO_CLI_VS_UI.md` §1.1 (mecanismo + trampas) · `ui_v2/README.md` (contrato) · `AGENTS.md` (gotcha Windows) | Lo que debe sobrevivir a la sesión: **por qué un archivo y no una señal** (en Windows `os.kill(SIGINT)` **mata** el proceso) |
| **Descartado**: el borrador de reglas "Reglas de honestidad al redactar" + las etiquetas "Elegible por equivalencia" / "No cumple título" / "Verificar con reclutador" | El usuario: *"descarta lo del borrador de honestidad, no se implementara, era de un repostorio de cv, asi que no tiene uso"*. Era de otra herramienta, ajena a este proyecto |
| Prueba end-to-end del ciclo completo (arrancar UI → `ui status` → `ui stop` → proceso muerto + seña borrada, exit 0) | Un comando de apagado que no se prueba es un comando que no funciona |

## Última sesión — qué se hizo y por qué (2026-12-03, tarde)

| Se hizo | Por qué |
|---|---|
| **`via_alternativa.py`** (nuevo): la IA decide si el texto abre una vía alternativa al título, con **cita literal obligatoria** | El usuario: *"esto es difícil de tomar con un set de reglas por las variantes… la IA podría resolverlo dado que posee mejor capacidad de detectar cuándo es una variante del concepto"*. Las reglas por regex aciertan **8/18**; la IA con prompt de procedimiento, **18/18** |
| Medición comparativa de **5 detectores** sobre 18 avisos reales etiquetados a mano | Saber cuál sirve: reglas 8/18 · E2B local 12/18 (395 s) · **E4B local 16/18 (520 s)** · **Gemini 2.5 Flash 18/18 (59 s)** · Gemini 3.6 Flash sin cuota |
| Probado **`gemma-4-E4B`** (el 4B sí estaba en `D:\Models\`) | El usuario lo pidió: *"¿intentas con el modelo gemma 4 4b en vez del 2b"*. Sube de 12/18 a 16/18; el 2B canónico se queda corto |
| **Ollama Cloud**: investigado a fondo y **descartado por falta de créditos** | El usuario: *"según lo que indica el sistema debería existir un api key de ollama"*. **Existe y es válida** (la del `.env` como `IA_API_KEY`): `GET /models` → 200 con 27 modelos. Pero `POST /chat` → **402 "Add usage credits"** en **58 variantes** (todos los modelos, con y sin `:cloud`, todas las gamas). El 402 es **a nivel de cuenta**: Ollama Cloud ya **no tiene tier gratuito de inferencia** (todo se cobra por token; lo único gratis es correr el modelo en tu hardware) |
| **`GEMINI_API_KEY`** queda como la externa que sí funciona | Los `pro` dan 429 (cuota) y `gemini-3.6-flash` son **20 peticiones/día**. `gemini-2.5-flash` aguanta y es la que da 18/18 |
| Dos trampas del cliente IA documentadas | (1) `max_tokens=300` **trunca** la respuesta de los modelos que razonan (Gemini 3.x) → default subido a **4000**; (2) `ia_api.CACHE_DIR` se lee **al importar**, así que `JOBPULSE_IA_CACHE` puesto después **no** desactiva la caché (falsea las mediciones) |
| **22 tests nuevos** (`tests/test_via_alternativa.py`) + suite completa | Fijar lo que SÍ es determinista: la cita tiene que ser literal, una respuesta incoherente se descarta, el subtipo se ancla a la cita, un fallo de red no rompe. Suite: **1305 passed + 2664 subtests** |
| Docs: R6.1/R6.2 en `REGLAS_NEGOCIO_EDUCACION.md` + estado de Ollama Cloud en `IA_ENRIQUECIMIENTO.md` | Lo que debe sobrevivir a la sesión: la medición de los detectores y el 402 de Ollama |

## Qué NO rehacer (ya está completo)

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
  además el **caso de calibración** de la capa holística (regla C): sin
  descartar, con ajuste bajo por los requisitos de *desarrollo de software*.
- **La decisión de la "regla C" (2026-12-06)**: el usuario descartó las
  opciones conservadoras/liberal por puras y eligió la **más equilibrada**
  (concepto + regla con umbrales + firma para lo que no se puede decidir).
  No volver a proponer "cuánto vale el equivalente" como un número global:
  **no lo hay**, y esa era la raíz de la ambigüedad.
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
