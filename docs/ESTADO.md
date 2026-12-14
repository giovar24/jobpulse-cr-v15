# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-14 (3 arreglos del barrido: reapertura CDP + reintento, pasada de
> recuperación y Workday sin repetir detalles conocidos)**.

## Cómo retomar (próxima sesión)

1. **Verificar la suite** antes de tocar nada: `python -m pytest tests/ -q`
   (~13 min; cada test crea una BD temporal con 35 migraciones). Última
   corrida **completa**: **1546 passed + 2740 subtests** (792,14 s,
   2026-12-14, árbol final de esta sesión). Esta sesión también re-corrió lo
   tocado de forma dirigida: `test_scraper.py` + `test_workday.py` +
   `test_ingestion.py` + `test_scrape_dispatch.py` (**89 + 71 subtests**),
   `test_repository.py`, `test_pipeline.py` (`TestScrapeRecuperacion`) y
   `test_ui_v2.py -k scrap` (**42 + 20 subtests**).
2. **Re-barrer los 13 sitios que quedaron en `error`** (ver §Scraping): los 3
   arreglos del 2026-12-14 están hechos para esto, pero **el barrido en vivo no
   se ha corrido todavía**. Barrer solo esos sitios y comprobar en
   `pipeline_etapa`/UI el contador `detalles_omitidos` y que la pasada de
   recuperación actúa.
3. **El único caso educativo abierto** (`workday-ASIC-Verification-Manager_1218322-2`,
   HPE) sigue esperando la firma de la **segunda persona**. No lo firma el
   asistente; no se actualizan estados sin corrida nueva.
4. **Opcional**: benchmark de Nemotron sobre los 8 casos de vía ya etiquetados.
   El `.env` ya tiene un proveedor externo configurado (`IA_PROVEEDOR=nvidia` +
   `IA_API_KEY`) y `GEMINI_API_KEY`; el script de benchmark está escrito pero
   **no se corrió**. La batería original de 18 casos nunca se guardó: hay que
   reconstruirla.
5. **Taxonomía**: `taxonomy curate --apply` (después hay que re-analizar con
   `enrich requirements-source --apply` **antes** del backfill y del Paso 5).

## Dónde estamos (una línea)

El **corpus sigue en 1.072 avisos**, **todos** analizados y evaluados por la
corrida vigente **`20261213_110428`**; queda **1 caso `educacion_no_confirmada`**
(HPE) y el **barrido quedó endurecido** (2026-12-14): si Brave muere a mitad se
reabre y el sitio se reintenta una vez, los sitios en error se reintentan tras
una espera y Workday **no vuelve a pedir el detalle** de avisos ya conocidos
(la causa medida del 429 por IP).

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-13, sin cambios de datos el 2026-12-14) |
|---|---|
| Avisos | **1.072** = 697 (barrido 2026-12-03) + 286 (barrido 2026-12-11) + **89 nuevos** (barrido 2026-12-12: ANE 44 · Workday 23 · Elempleo 20 · LinkedIn 2) |
| Análisis | **1.072/1.072** · **3.698 requisitos** · **4 sin `codigo_canonico`** (`B` ×1 + `matlab` ×3, en cola) |
| IA (skills/idiomas) | Pase completo sobre los nuevos + **re-análisis** + **backfill canónico** hechos |
| **Dominios (regla C, capa 2)** | **1.053/1.072** con dominios (**2.122** filas `job_dominio`) · **19 sin dominio** (informativo, no bloquea) |
| **Corrida vigente Paso 5** | **`20261213_110428`** (1.072 evaluadas, `valida=1`): **59 calificada** · 562 fuera_de_area · 211 revisar_a_mano · 145 datos_insuficientes · **68 descartada** · 27 sin_requisitos |
| `educacion_no_confirmada` | **1 abierto**: `workday-ASIC-Verification-Manager_1218322-2` (HPE). Los otros 4 (Citi/TransPerfect) cerraron por vía `experiencia` clasificada por IA |
| Firmas de educación | **24 en la BD** (23 `no_bloqueo` + 1 `bloqueo_real`) · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **42 firmas** (18 del corpus viejo ya no aplican: su texto cambió) |
| **Vía alternativa (IA)** | `job_match_via_ia` con **8 clasificaciones** (Gemini 2.5 Flash): **5 con vía** (`experiencia`) · 3 sin vía. Ancladas al `text_hash` |
| Evidencia | `PASO5_EVIDENCIA_2026-12-13.md` (corrida `20261213_110428`) · `verificar_evidencia.py`: **TODO CUADRA** (68/68 descartadas con cita literal, 1/1 abierto, 24/24 firmas, 98 comprobaciones literales) |
| BD | esquema **35** (36 tablas) · `db check` ok (integridad + 0 FK) · backup previo al Paso 5: `data/backups/pre_paso5_20261213.db`. **Sin migración nueva el 2026-12-14** (el arreglo 3 se resolvió con `source_job_memory.last_seen_at`, no hizo falta esquema) |
| Cola taxonomía | **2.891** variantes sin concepto (`taxonomy curate`, NO es bug) |
| Nota de huecos críticos (035) | Tabla `job_nota_huecos` **0 filas** (bajo demanda). Informativa: **no toca** `job_match`, `viabilidad` ni el ATS |
| Sitios | **129** registrados: 48 `healthy` · 65 `needs_review` · 13 `error` · 3 `zero_results` · **78 con `review_required=1`** |

## Scraping robusto (2026-12-14; detalle medido en `docs/SCRAPING.md`)

Tres arreglos, decididos tras medir el barrido del 2026-12-12 (**13 errores**:
`indeed-cr` por Brave muerto + 12 Workday por presupuesto de 429; de **204**
detalles de Workday, **181 eran de avisos ya conocidos** = 90 % del tráfico):

1. **Reapertura CDP por sitio + reintento único** (`scraper._BraveDeBarrido` /
   `_ejecutar_sitio`): `cdp_vivo` antes de **cada** sitio de navegador y
   reapertura si murió; si el error es la muerte del navegador se reabre y se
   reintenta **una vez** con fetcher nuevo. Un **429 no se reintenta** (solo
   golpea más la IP). Solo se cierra el Brave que esta corrida abrió (O7.2).
2. **Pasada de recuperación** (`espera_recuperacion`): al terminar, los sitios
   en `error` se reintentan **una vez** tras una espera. Config:
   `scraper.espera_recuperacion_configurada()` ← `JOBPULSE_RECUPERACION_ESPERA`
   (default **900 s**, `0` la desactiva, tope 2 h); la usan **pipeline y UI v2**.
   La espera respeta `should_stop` en tramos de 5 s; si una plataforma vuelve a
   dar 429 en la recuperación se abandona. El resultado del reintento
   **sustituye** al anterior en el resumen.
3. **Workday sin repetir detalles conocidos**: dentro de
   `DIAS_DETALLE_CONOCIDO = 7` días (`site_config["dias_detalle_conocido"]`,
   `0` = pedir siempre) el fetcher emite una **oferta mínima del listado**
   (`sin_detalle: True`) y la ingesta **solo refresca `last_seen_at`**
   (`repository.touch_source_record`); no pisa título, descripción ni campos.
   Aplica al barrido **y** al CLI `scrape workday` (sitio y `--group`). La
   elegibilidad sale de `source_job_memory.last_seen_at` (la escribe
   `save_job`; el toque **no** la toca, así el detalle se refresca al vencer la
   ventana). Contador `detalles_omitidos` en `ResultadoSitio`/`ResumenBarrido`,
   `pipeline_etapa.detalle_json` y el log de la UI v2.
   **Coste asumido**: un cambio del tablero en un aviso conocido se ve al
   vencer la ventana (≤7 días).

## Pendientes en orden

1. **Suite completa** `python -m pytest tests/ -q` sobre el árbol final y
   actualizar el baseline de este doc.
2. **Re-barrer los 13 sitios en `error`** (solo esos; validar en vivo los 3
   arreglos: `indeed-cr` y los 12 Workday `abb`, `abbott`, `accenture`,
   `astrazeneca`, `citi`, `fourseasons`, `gsknch`, `ing`, `roche`,
   `safeguardglobal`, `stryker`, `synnex`).
3. **Procesar lo que traiga ese barrido**: `analisis` → `ia` → `reanalisis` →
   `backfill` → dominios → **Paso 5 (corrida nueva)** → `via` → `evidencia` +
   `verificar`.
4. **Firma del caso HPE** (segunda persona) o dejarlo abierto a propósito.
5. **Taxonomía**: `taxonomy curate --apply` (re-analizar después).
6. **P9 · punto ciego de `avisos_con_campos_sin_integrar`** (latente, 0
   activos): la SQL solo mira avisos con **0** requisitos `source_field`.
   Ampliarla es robustez, no corrección.
7. **El truncado de 2000 chars es sistémico**: salario e idioma ya lo resolvieron
   con su `contexto_*`; **skills** y los demás campos no. Si aparece un caso, la
   solución es otro `contexto_*`.
8. **Refinamiento opcional de la capa 2**: los 19 avisos sin dominio podrían
   clasificarse con Gemini 2.5 Flash cuando haya cuota (Gemini da 503/429 a
   ratos; no es un bug nuestro).
9. **Benchmark Nemotron** sobre los 8 casos de vía etiquetados (el `.env` ya
   tiene `IA_PROVEEDOR=nvidia` + `IA_API_KEY`; el script de benchmark está
   escrito pero no se corrió).
10. Postulaciones: pestaña de la UI v2 lista (`postulacion` + `postulacion_senal`),
    sin datos de uso.

## Última sesión — qué se hizo y por qué (2026-12-14: endurecer el barrido)

> Objetivo del usuario: hacer que el barrido deje de perder sitios por un Brave
> que se muere y por el 429 de Workday, con capacidad de revertir a `b94d123`
> si no funcionaba. Los 3 arreglos se aprobaron antes de implementarlos.

| Se hizo | Por qué |
|---|---|
| **Reapertura CDP antes de cada sitio de navegador + reintento único si el error es la muerte del navegador** (`scraper.py`) | Medido: `indeed-cr` perdió el barrido del 2026-12-12 con `connect_over_cdp: ECONNREFUSED ::1:9222`. Un error del sitio o un 429 **no** se reintenta (no golpear más la IP). |
| **Pasada de recuperación tras una espera configurable** (`scraper.ejecutar_barrido(espera_recuperacion=…)`, `JOBPULSE_RECUPERACION_ESPERA`) | Los 12 Workday en error eran IP castigada por 429; el castigo se suelta con el tiempo. La recuperación reintenta una vez, respeta `should_stop` y abandona la plataforma si el 429 sigue. |
| **Workday no vuelve a pedir el detalle de avisos conocidos** (`detalles_omitidos` → oferta mínima → `touch_source_record`) | De 204 detalles del barrido del 2026-12-12, **181 eran de avisos ya guardados** (90 % del tráfico) y ese volumen dispara el 429 por IP. El aviso se sigue viendo y refrescando; el texto se re-baja al vencer la ventana (≤7 días). |
| **Cableado completo**: `scrape_dispatch` (rama workday), `pipeline` (espera + contadores), `pipeline_metricas`, UI v2 (barrido y log), CLI `scrape workday` (sitio y `--group`) | Una sola decisión debe llegar a todos los caminos: UI, pipeline, CLI y scripts. |
| **Tests nuevos**: `test_scraper.py` (reapertura, reintento único, no-reintento de 429, recuperación, `should_stop`, abandono por 429, ventana 0/7/4000, paridad de plataformas), `test_workday.py` (detalle omitido y oferta mínima, CLI), `test_ingestion.py` (toque sin pisar campos + fallback), `test_scrape_dispatch.py`, `test_repository.py`, `test_pipeline.py` (env de la espera + etapa scrape) | Fijar el contrato antes de correr el barrido en vivo. |
| **Docs**: `SCRAPING.md` (sección fechada con los 3 arreglos y el coste asumido), `PIPELINE.md` (paso 1), `AGENTS.md` (invariantes), este `ESTADO.md` | Lo medido debe sobrevivir a la sesión. |
| **Suite completa sobre el árbol final**: **1546 passed + 2740 subtests** en 792,14 s (13:12) | Verificar los 4 archivos tocados y el cableado de pipeline/UI/CLI con el baseline más alto hasta la fecha (antes 1518 + 2727). |
| **Decisión: SIN migración 036** | La elegibilidad del arreglo 3 se resuelve con `source_job_memory.last_seen_at` (ya existe y `save_job` la mantiene fresca). No se toca el esquema ni `user_version`. |

## Qué NO rehacer (ya está completo)

- **Los 3 arreglos del barrido (2026-12-14)**: implementados, con tests y
  documentados. **No revertir** la reapertura CDP, el reintento único por
  muerte de navegador, la pasada de recuperación ni la omisión del detalle de
  Workday. **No** añadir un reintento genérico ni reintentar 429.
- **La decisión de no migrar**: el arreglo 3 se apoya en
  `source_job_memory.last_seen_at`; no reabrir la idea de una tabla/columna
  nueva sin un caso medido.
- **La etapa `via` (2026-12-13)**: implementada, con tests y documentada. **No**
  volver a clasificar a mano los casos abiertos: corre en el pipeline (o
  `run_via_alternativa.py` si es un caso suelto). Usar **Gemini 2.5 Flash**
  (18/18 medidos); el E2B local da 12/18 y no alcanza.
- **El barrido del 2026-12-12**: el presupuesto de 429 y el cortacircuitos
  **validados** (129/129, sin timeout). **No revertir** ni re-discutir el
  reintento por URL ni el ritmo de 8 s de Workday, la pausa de 15 s entre
  sitios de la misma plataforma ni el presupuesto de 120 s.
- **No paralelizar Workday ni buscar una «petición única»**: el 429 es por IP y
  cada tenant es un host/tablero distinto. Ya está medido.
- **El caso HPE abierto**: no se firma por el asistente (la firma es de una
  **segunda persona**) y no se toca el estado sin corrida nueva.
- **El compendio de conocimientos por título (decidido 2026-12-11)**: **NO se
  implementa**. Reabrirlo solo con un disparador medido.
- **P8 · el idioma (2026-12-10)**: cerrado de punta a punta. **No** re-pasar la
  IA de esos 3 avisos ni reescribir la regla (`idiomas.contexto_idioma`,
  `idiomas.niveles_declarados_en_texto`, patrones de `analysis.py`).
- **La deuda del pase IA (P5/P6/P8/P9)**: medida y resuelta el 2026-12-10
  (P6/P8 limpiados con la migración **034**).
- **La regla del salario de relleno (2026-12-10)**: `salario.es_salario_de_relleno`.
  **`$1` no es un dato.** No volver a discutirlo.
- **La regla C, capas 1-3 (2026-12-08)**: implementadas y medidas. Falta
  **refinamiento** (19 avisos sin dominio), no construcción.
- **Los embeddings NO se reinstalan** (2026-12-06): mapa de dominios, no juez.
- **Las firmas educativas** (24 en la BD; hoja canónica con 42): si un
  `clean_run.py SI` borra `job_match_decision`, restaurar con
  `decision sign --file docs/PASO5_FIRMA_EDUCACION.json`.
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
