# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-05 (IA normalizada + huella de estancados; pase IA y Paso 5
> re-corridos con evidencia verificada)**.

## Cómo retomar (próxima sesión)

1. **Verificar la suite antes de tocar nada**: `python -m pytest tests/ -q`
   (~10 min). Última corrida completa: **1326 passed + 2664 subtests**
   (2026-12-04). El 2026-12-05 se corrieron solo los 3 archivos afectados
   (`test_ia_enrichment`, `test_migraciones`, `test_pipeline_metricas`):
   **153 passed + 2470 subtests**. La suite completa con estos cambios está
   **pendiente**.
2. Después: seguir con "Pendientes en orden" de abajo (deuda del pase IA →
   Workday en 429 → taxonomía → los 3 casos de educación).

## Dónde estamos (una línea)

Corpus reconstruido desde cero (**697 avisos**), pipeline completo procesado
desde la UI v2. **Corrida vigente del Paso 5: `20261205_085503`** (evidencia
**TODO CUADRA**, 71 literales). Las firmas educativas de la 2ª persona están
aplicadas (16) y la regla de vía alternativa ya baja la compatibilidad en vez de
promoverla; además, el reconocimiento de la vía alternativa se puede hacer
**con IA** (`via_alternativa.py`, medido 18/18 con Gemini 2.5 Flash), que
resuelve el hueco que dejaban las reglas por regex (8/18). La UI v2 se puede
**apagar desde la CLI** (`jobpulse-v15 ui stop`) con cierre ordenado; el pase
de IA **ya no está ciego** (`region` entra, el veredicto separa *hueco
recuperable* de *la fuente no publica el dato*, la caché se vacía antes de cada
corrida y los estancados se persisten); y desde el **2026-12-05** lo que
devuelve el modelo se **normaliza al guardar** (`employment_type`, `languages`,
`work_mode` por patrones) y los estancados se **invalidan solos** si cambian los
prompts/patrones/modelo. Pase re-corrido: **541 huecos críticos, 0 recuperables
críticos, 3 secundarios recuperables**. Falta: la deuda del pase IA (skills
frase, salarios basura, idiomas viejos), reintentar 5 Workday en 429, curar la
taxonomía y decidir los 3 casos de educación.

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-03, cierre de sesión) |
|---|---|
| Avisos | **697** (barrido desde la UI v2: 129 sitios activos, 124 sin error) |
| Análisis | 697/697 vigentes · **2.713 requisitos** · 1 sin `codigo_canonico` (`skill:matlab`, en cola) |
| IA local | Gemma 4 E2B QAT · pase re-corrido 2026-12-05 (408 avisos, 1.630 s): 19 críticos + 8 secundarios enriquecidos. Snapshot: **541 huecos críticos**, **0 recuperables críticos**, **3 secundarios recuperables** (1 idioma, 2 salarios de Ashby); el resto es "la fuente no lo publica". `work_mode` sigue en **309 `unknown`** (las 13 mejoras salieron de los patrones nuevos + modelo) |
| **Corrida vigente Paso 5** | **`20261205_085503`** (697 evaluadas, 1.449 requisitos): 24 calificadas · 365 fuera_de_area · 47 descartadas · 148 revisar_a_mano · 113 datos_insuficientes. **Misma distribución que la anterior** (`20261203_183906`): los campos normalizados de la IA no cambian veredictos (solo 6 avisos movieron cobertura, ninguno de estado) |
| `educacion_no_confirmada` | **3 casos abiertos** (`linkedin-4492766023`, `workday-Senior-Client-Services-Executive_R2025-244318`, `workday-TnF-Manager-Systems---Software_1214477-2`) — su "or equivalent" es OTRO TÍTULO, no experiencia |
| Firmas de educación | **16 en la BD** (todas `no_bloqueo`) · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **40 firmas** (29 de 2026-11-11 + 11 de 2026-12-03) |
| Viabilidad | `aplicar 3 · revisar 2 · no_prioritario 248 · sin_datos 32 · veto 412` (corrida `20261205_085503`) |
| Evidencia | `PASO5_EVIDENCIA_2026-12-05.md` · verificar: **TODO CUADRA** (71 literales: 47 descartadas + 3 abiertas + 16 firmas + 5 histology) |
| BD | esquema **30** · `db check` ok · backups: `pre_relanzamiento_2026-12-03.db`, `pre_firma_16_2026-12-03.db`, `pre_030_20261205.db` |
| Cola taxonomía | **2.272** variantes sin concepto (se atiende con `taxonomy curate`, NO es bug) |
| **Vía alternativa (nuevo)** | `src/jobpulse_v15/via_alternativa.py` — la IA clasifica el texto (experiencia / formación / combinación) con **cita literal obligatoria**; la REGLA sigue aplicando la decisión |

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
4. **Los 3 `educacion_no_confirmada`**: decidir con el usuario si el "or
   equivalent" (otro título) bloquea o no. La hoja está en
   `docs/PASO5_REVISION_PENDIENTES.md`.
   **Dato nuevo**: el detector por IA puede revisarlos (dice que su "or
   equivalent" es **otro título** → **no hay vía**, siguen abiertos), pero la
   firma la pone **una segunda persona**, no la IA.
5. Postulaciones: la pestaña nueva de la UI v2 está lista (tablas
   `postulacion` + `postulacion_senal`); sin datos de uso todavía.

> **Descartado (2026-12-04)**: el borrador de reglas con las etiquetas
> "Elegible por equivalencia" / "No cumple título" / "Verificar con
> reclutador" y la sección "Reglas de honestidad al redactar" **no se
> implementará**: era de una herramienta de **repostreo de CV**, no de este
> proyecto. No volver a pedir el texto truncado ni a buscar dónde encajar esas
> etiquetas.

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
- **Las 16 firmas educativas**: están en la BD y en la hoja canónica. Si un
  `clean_run.py SI` borra `job_match_decision`, restaurarlas con
  `decision sign --file docs/PASO5_FIRMA_EDUCACION.json` (aplica solo las
  firmas cuyo texto siga idéntico).
- **La regla de vía alternativa**: ya está en el código
  (`matching.evaluar_educacion_con_decision`, `viabilidad.es_knockout`) y
  documentada en `docs/REGLAS_NEGOCIO_EDUCACION.md` (R6) y
  `docs/MOTOR_VIABILIDAD.md`. No volver a discutir el `no_bloqueo`: está
  firmado y medido.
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
