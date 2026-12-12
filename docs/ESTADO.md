# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-12 (presupuesto de 429 por sitio + cortacircuitos con rotación de
> plataforma; barrido del 2026-12-11 incompleto)**.

## Cómo retomar (próxima sesión)

1. **Probar el scraping desde cero** (decisión del usuario, 2026-12-12): es la
   validación de los cambios de esta sesión. Si el barrido **no** termina
   completo, **revertir** el commit `429 workday` de hoy y aplicar el plan
   alternativo (presupuesto total del barrido). Detalle y medición:
   `docs/bitacora/NOTA_2026-12-12_429_workday.md`.
2. **Procesar los 292 avisos nuevos** (no tienen análisis): pipeline completo
   en el orden del runbook (`docs/PIPELINE.md`) → archivar la corrida nueva del
   Paso 5 y regenerar la evidencia.
3. **Verificar la suite antes de tocar nada**: `python -m pytest tests/ -q`
   (~18 min; cada test crea una BD temporal con 35 migraciones). Última
   corrida completa: **1518 passed + 2727 subtests** (2026-12-12, 18m04s).
   `tests/test_ui_v2.py` (120) se re-corrió aparte tras el último ajuste de la
   pestaña Scraping: verde.

## Dónde estamos (una línea)

El **corpus creció a 989 avisos** pero **292 están sin procesar**: el barrido
del 2026-12-11 murió a las 2 h (timeout) con 40 de 51 sitios Workday hechos.
Esta sesión **no tocó el motor de matching**: solo el scraping (presupuesto de
429 por sitio + cortacircuitos con rotación). **Corrida vigente del Paso 5:
`20261210_230315`**, que cubre **solo los 697 avisos viejos**. **0 casos
`educacion_no_confirmada`**, **24 firmas** en la BD, **R7 cerrado** (no hay
compendio por título) y la **nota informativa de huecos** (migración 035) sigue
en **0 filas** porque se genera bajo demanda.

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-12) |
|---|---|
| Avisos | **989** = 697 (barrido del 2026-12-03) + **292 nuevos** (barrido parcial del 2026-12-11) |
| Análisis | **697/697** de los viejos · **292 sin análisis** · **2.740 requisitos** · 1 sin `codigo_canonico` (`skill:matlab`, en cola) |
| **Idiomas (P8)** | ✅ **Cerrado** (2026-12-10). La regla vive en `idiomas.contexto_idioma` / `idiomas.niveles_declarados_en_texto` + 3 patrones de `analysis.py`. No rehacer. |
| IA local | Gemma 4 E2B QAT · pase de dominios **completo 2026-12-08** sobre los 697 viejos: **688/697** con dominios (9 sin ninguno). Los 292 nuevos **no** tienen dominios (301 avisos sin `job_dominio`). |
| **Regla C (capas 1-3)** | ✅ Conectada: `dominio` 22 + `dominio_alias` 149 + `dominio_grupo` 5/17 + `profile_fact_dominio` 29 + `job_dominio` **1401**. Detalle: `PLAN_MEJORAS.md` §6.4 · `ESTRUCTURA_BD.md` §4.9 |
| **Corrida vigente Paso 5** | **`20261210_230315`** (697 evaluadas, `valida=1`): 25 calificadas · 365 fuera_de_area · **47 descartadas** · 140 revisar_a_mano · 120 datos_insuficientes |
| `educacion_no_confirmada` | **0 casos abiertos** (HPE firmado `no_bloqueo` el 2026-12-10: su «or equivalent» exige el **conocimiento** del grado, no otro título) |
| Firmas de educación | **24 en la BD** (23 `no_bloqueo` + 1 `bloqueo_real`) · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **42 firmas** (18 del corpus viejo ya no aplican: su texto cambió) |
| Evidencia | `PASO5_EVIDENCIA_2026-12-10.md` (corrida `20261210_230315`) · verificar: **TODO CUADRA** (76 literales + 24/24 firmas) |
| BD | esquema **35** (36 tablas) · `db check` ok · backups en `data/backups/` (`pre_p8_languages_20261210.db` es el más reciente) |
| Cola taxonomía | **2.313** variantes sin concepto (`taxonomy curate`, NO es bug) |
| **Vía alternativa (IA)** | `job_match_via_ia` con **3 clasificaciones** (Gemini 2.5 Flash): 1 con vía · 2 sin vía |
| **Nota de huecos críticos (035)** | Tabla `job_nota_huecos` **0 filas** (bajo demanda). `nota_huecos.py` + botón en el detalle de la vacante + `run_nota_huecos.py`. Informativa: **no toca** `job_match`, `viabilidad` ni el ATS |

## Scraping (detalle en `docs/SCRAPING.md`)

- **Funciona**: las 14 plataformas.
- **Barrido del 2026-12-11 (incompleto)**: 40/51 sitios Workday, **292 avisos
  nuevos**, murió por el timeout de la herramienta a **1 h 59 min 52 s**
  (16:41:08 → 18:41:00). No fue la suspensión del equipo (había 4 h).
- **Causa raíz medida**: el 429 se reintenta **por URL** y cada aviso es una URL
  de detalle → 6 tenants se comieron **~50 min** esperando (ing 12,8 min ·
  fourseasons 10,8 · roche 6,4 · astrazeneca 6,8 · gsknch 6,4 · accenture 6,4).
- **Arreglado (pendiente de validar)**: `WorkdayFetcher(presupuesto_429=120.0)`
  y `scraper.ejecutar_barrido(cortacircuitos_429=3)` con rotación de plataforma
  (ver `SCRAPING.md`). **Probar desde cero antes de darlo por bueno**; si falla,
  revertir.
- **Sitios que faltan por barrer**: `smithnephew`, `solenis`, `stryker`(hecho a
  medias el 12-12: 6 avisos), `syniverse`, `synnex`(abierto por el kill),
  `sysco`, `thermofisher`, `transperfect`, `transunion`, `unisys`, `workday`.
- **Salud**: 6 sitios con `review_required=1` (los que dieron 429/error).
- **No revertir**: ritmo 8 s de Workday, pausa 15 s entre sitios de la misma
  plataforma, `location=country_query` de LinkedIn, respaldo de fragmentos,
  reintentos SSL de Recruitee (mediciones en `SCRAPING.md`).

## Pendientes en orden

1. **Validar el barrido desde cero** (con los cambios de hoy). Si termina
   completo → se queda; si no → revertir y aplicar el plan alternativo.
2. **Procesar los 292 avisos nuevos**: `analisis` → `ia` → `reanalisis` →
   `backfill` → **Paso 5 (corrida nueva)** → `evidencia` + `verificar`.
   Sin dominios no hay regla C: el pase de dominios va **antes** del Paso 5.
3. **Completar el barrido de los 11 sitios** que quedaron sin hacer.
4. **P9 · punto ciego de `avisos_con_campos_sin_integrar`** (latente, 0
   activos): la SQL solo mira avisos con **0** requisitos `source_field`.
   Medido el 2026-12-09: 642 verificados a mano, 0 obsoletos. Ampliar la SQL es
   robustez, no corrección.
5. **Taxonomía**: `taxonomy curate --apply` (después hay que **re-analizar los
   avisos que ya integraron skills** con `enrich requirements-source --apply`,
   antes del backfill y del Paso 5).
6. **El truncado de 2000 chars es sistémico**: salario e idioma ya lo
   resolvieron con su `contexto_*`; **skills** y los demás campos no. Si
   aparece un caso, la solución es otro `contexto_*`.
7. **Refinamiento opcional de la capa 2**: las 9 ofertas sin dominios + los 292
   nuevos podrían clasificarse con Gemini 2.5 Flash (mejor que el E2B: 18/18 vs
   12/18 en vía alternativa) cuando haya cuota.
8. **Gemini saturado** (503 "high demand" + 429): no es un bug nuestro.
9. Postulaciones: pestaña de la UI v2 lista (`postulacion` + `postulacion_senal`),
   sin datos de uso.

## Última sesión — qué se hizo y por qué (2026-12-12: el 429 de Workday)

> Sesión empezada el 2026-12-11. El usuario preguntó por qué el barrido se
> comió 2 h y por qué «no fallaba en v1.0». Se midió, se comparó con el repo
> congelado y se acotó el daño. **No se tocó el motor de matching.**

| Se hizo | Por qué |
|---|---|
| **Medición del barrido muerto**: 16:41:08 → 18:41:00 (**1 h 59 min 52 s**), 40/51 sitios, 286 avisos (luego 292 con la run del 12-12) | Separar «murió por el timeout de la herramienta» de «murió por la suspensión del equipo»: no fue lo segundo. 6 sitios con 429 se comieron ~50 min de las 2 h. |
| **Comparación con v1.0** (`D:\Proyectos\jobpulse_cr\providers\directos\workday.py`): 0,15 s entre detalles, **sin reintentos**, `return []`/`return {}` ante 429 | La conclusión incómoda: **v1.0 también fallaba**, pero en silencio (perdía tenants enteros y avisos sin descripción). La medición del 2026-12-01 (35 de 49 en 429) **era** ese comportamiento. No es un cambio de API ni de número de sitios (los 51 `board_url` son los mismos). |
| **`WorkdayFetcher(presupuesto_429=120.0)`**: tope de segundos que un sitio puede pasar **esperando 429**; al agotarse, `WorkdayFetchError` y se pasa al siguiente | Cortar el bucle de reintentos por URL, que multiplicaba el castigo por cada aviso. **El `request_delay` sano no cuenta** (un tenant grande y sano tarda ~3 min por diseño). |
| **Reinicio por sitio**: `fetch()` envuelve a `_fetch_sitio()` y pone el contador a cero | El CLI de grupo reutiliza un solo fetcher: sin el reinicio, un tenant castigado dejaba sin presupuesto al siguiente. |
| **Cortacircuitos con rotación** (`scraper.ejecutar_barrido(cortacircuitos_429=3)`): 3 errores 429 seguidos de una plataforma → **aplaza** lo que falta al final (corren ANE/LinkedIn/ATS entre medias); si al retomar sigue castigada, **omite** los restantes sin petición (`omitido_429`) | Pedido del usuario: si la IP se castiga, cambiar de plataforma y **retomar después**. El 429 es **por IP**, así que insistir solo alarga el castigo. `pipeline` marca `scrape` con `ok=False` si hubo omitidos. |
| **Descartado: paralelizar Workday** | El cupo es por IP (medido: golpear solo `hpe` hizo 429 a `synnex`) → el paralelismo no crea cupo. Y **no hay petición única para todos los tenants**: cada uno es host + tablero distintos. |
| **Tests**: 4 nuevos en `test_workday.py` (corte por presupuesto, reinicio entre sitios, rango inválido) + 4 en `test_scraper.py` (rotación, omisión, error no-429, `0` desactiva) | Fijar el comportamiento antes de la prueba real. Suite completa: **1518 passed + 2727 subtests** (18m04s). |
| **UI v2 · pestaña Scraping**: el resumen ahora dice `N omitido(s) por 429` y la bitácora lista las plataformas aplazadas y los sitios omitidos | La UI ya heredaba el cortacircuitos (usa `ejecutar_barrido`), pero **no lo contaba**: se veía «barrido terminado» aunque faltaran sitios. `test_ui_v2.py` en verde (120). |
| **Docs**: `SCRAPING.md` (las dos reglas marcadas **NO revertir**) + nota fechada en `docs/bitacora/NOTA_2026-12-12_429_workday.md` | La próxima sesión debe saber **por qué** se acotó así y **qué** hay que validar antes de confiar en ello. |
| **Limpieza**: la run **252** (`workday-synnex`) quedó `running` por el kill → cerrada como `error` con motivo escrito | Una corrida abierta para siempre falsea el estado y la salud del sitio. |
| **Sin commit de datos ni corrida nueva del Paso 5** | No cambió ninguna regla del motor: los 292 avisos nuevos se procesan en la próxima sesión. |

## Qué NO rehacer (ya está completo)

- **El presupuesto de 429 y el cortacircuitos (2026-12-12)**: implementados con
  tests. **No re-discutir** si hay que reintentar por URL: el tope es por sitio
  y el cortacircuitos rota de plataforma. Si la prueba desde cero falla, se
  **revierte el commit completo** (no se parchea a medias).
- **No paralelizar Workday ni buscar una «petición única»**: el 429 es por IP y
  cada tenant es un host/tablero distinto. Ya está medido y escrito.
- **El compendio de conocimientos por título (decidido 2026-12-11)**: **NO se
  implementa**. Reabrirlo solo con un disparador medido: un aviso donde el hueco
  educativo sea la única diferencia entre `aplicar`/`revisar` y `no_prioritario`.
- **La firma de HPE (2026-12-10)**: `workday-TnF-Manager-Systems---Software_1214477-2`
  firmado `no_bloqueo` (id 79): el «or equivalent» exige el **conocimiento** del
  grado, no otro título. Anclada al `text_hash`: si el texto cambia, se revierte
  sola.
- **P8 · el idioma (2026-12-10)**: cerrado de punta a punta. **No volver a
  re-pasar la IA de esos 3 avisos** ni a reescribir la regla:
  `idiomas.contexto_idioma`, `idiomas.niveles_declarados_en_texto` y los 3
  patrones de `analysis.py`. `elempleo-880738` **no tiene idioma**.
- **La deuda del pase IA (P5/P6/P8/P9)**: medida y resuelta el 2026-12-10.
  - **P5**: ya lo resolvía `ats.es_frase_de_tarea` (1485 de 1492).
  - **P6 y P8**: corregidos y limpiados con la migración **034**.
  - **P9**: el punto ciego existe pero afecta a **0** avisos hoy.
- **La regla del salario de relleno (2026-12-10)**: `salario.es_salario_de_relleno`.
  **`$1` no es un dato.** No volver a discutirlo.
- **La regla C, capas 1-3 (2026-12-08)**: implementadas y medidas (`descartada
  47→47`). Falta **refinamiento** (ofertas sin dominios), no construcción.
- **Los embeddings NO se reinstalan** (2026-12-06): mapa de dominios, no juez.
- **Las firmas educativas** (24 en la BD; hoja canónica con 42): si un
  `clean_run.py SI` borra `job_match_decision`, restaurar con
  `decision sign --file docs/PASO5_FIRMA_EDUCACION.json` (aplica solo las que
  siguen vigentes por `text_hash`).
- **La vía alternativa** (R6): conectada en `job_match_via_ia` +
  `matching.evaluar_educacion` + `run_via_alternativa.py`. El regex **no**
  distingue «or equivalent experience» de «or equivalent field of study»: por
  eso existe la IA. No inventar otro clasificador.
- **La firma de Amazon (2026-12-06)**: `no_bloqueo`, sin descartar y con ajuste
  bajo. Es el **caso de calibración** de la regla C.
- **La regresión de scraping del 2026-12-01** (tests en verde).
- **ANE**: sesión guardada en `data/usuario/sesiones/ane.json`; si caduca,
  `login_ane.py --mantener-abierto` y barrer de inmediato.
- **La investigación de Ollama Cloud**: el bloqueo es de **créditos** (402), no
  de modelo. No volver a probar variantes.
- **El apagado remoto de la UI v2** (`ui_apagado.py` + `ui status`/`ui stop`):
  en Windows `os.kill(SIGINT)` **mata** el proceso; la seña en archivo es la
  única vía ordenada.
- **La limpieza de caché IA**: implementación única `caches.limpiar_ia` (solo
  `[0-9a-f]{32}.json`).
- **Las etiquetas «Elegible por equivalencia» / «No cumple título» / «Verificar
  con reclutador»** (descartadas el 2026-12-04): eran de una herramienta de
  **repostreo de CV**, ajena a este proyecto.
