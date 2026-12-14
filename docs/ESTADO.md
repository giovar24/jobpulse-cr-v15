# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-14 (barrido completo 129/129 sitios, 89 avisos nuevos procesados,
> Paso 5 sobre las 1.072 y etapa `via` conectada al pipeline)**.

## Cómo retomar (próxima sesión)

1. **Verificar la suite** antes de tocar nada: `python -m pytest tests/ -q`
   (~18–20 min; cada test crea una BD temporal con 35 migraciones). Última
   corrida **completa**: **1518 passed + 2727 subtests** (2026-12-12). Esta
   sesión solo re-corrió lo tocado: `test_pipeline.py` +
   `test_pipeline_metricas.py` + `test_ui_v2.py::TestScrapingTab` (**62**) y
   `test_via_alternativa.py` (**22 + 12 subtests**).
2. **Terminar los 13 sitios que quedaron en `error`** (ver §Scraping): no es un
   bug del motor, es IP castigada por 429 + un Brave que se murió en
   `indeed-cr`. Re-barrer solo esos sitios.
3. **El único caso educativo abierto** (`workday-ASIC-Verification-Manager_1218322-2`,
   HPE) sigue esperando la firma de la **segunda persona**. No lo firma el
   asistente; no se actualizan estados sin corrida nueva.
4. **Opcional**: benchmark de Nemotron sobre los 8 casos de vía ya etiquetados
   (requiere `NVIDIA_API_KEY` en `.env`; hoy **no** está). La batería original
   de 18 casos nunca se guardó, así que habría que reconstruirla.
5. **Taxonomía**: `taxonomy curate --apply` (después hay que re-analizar con
   `enrich requirements-source --apply` **antes** del backfill y del Paso 5).

## Dónde estamos (una línea)

El **corpus llegó a 1.072 avisos**, **todos** analizados y evaluados por la
corrida vigente **`20261213_110428`**; queda **1 caso `educacion_no_confirmada`**
(HPE, «or equivalent Advanced university degree» = otro título) y la **vía
alternativa ya es una etapa automática del pipeline** (`via`), no un paso
manual: clasifica los casos abiertos, y si encuentra vía corre sola otra corrida
nueva del Paso 5.

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-13) |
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
| BD | esquema **35** (36 tablas) · `db check` ok (integridad + 0 FK) · backup previo al Paso 5: `data/backups/pre_paso5_20261213.db` |
| Cola taxonomía | **2.891** variantes sin concepto (`taxonomy curate`, NO es bug) |
| Nota de huecos críticos (035) | Tabla `job_nota_huecos` **0 filas** (bajo demanda). Informativa: **no toca** `job_match`, `viabilidad` ni el ATS |
| Sitios | **129** registrados: 48 `healthy` · 65 `needs_review` · 13 `error` · 3 `zero_results` · **78 con `review_required=1`** |

## Pipeline: la etapa `via` (nueva, 2026-12-13)

`ETAPAS = ("scrape","analisis","ia","reanalisis","backfill","paso5","via","evidencia")`
y el default sin `etapas` = `("analisis","ia","reanalisis","paso5","via","evidencia")`.

- Clasifica con IA los casos **abiertos** de educación (`educacion_no_confirmada`)
  y guarda el veredicto en `job_match_via_ia` (anclado al `text_hash`).
- Con proveedor **externo** exige `confirmar_externo=True`; sin él la etapa se
  **omite** y no envía nada (privacidad).
- Si encontró **alguna vía**, corre **otra corrida nueva** del Paso 5 (nunca
  `UPDATE` de la anterior).
- La **firma de la 2ª persona manda** sobre la IA y la IA **nunca descarta** una
  vacante: con vía el requisito queda `faltante` (baja el ajuste, no bloquea).
- Entradas: `pipeline.ejecutar(...)`, UI v2 (botón **Procesar**, que ya pasa
  `confirmar_externo`) y `run_full_flow.py --confirmar-externo`.
- Manual (equivalente, para casos sueltos): `run_via_alternativa.py --proveedor
  google --modelo gemini-2.5-flash` → después corrida nueva del Paso 5.

## Scraping (detalle en `docs/SCRAPING.md`)

- **Barrido del 2026-12-12: 129/129 sitios** (116 ok, 13 error) · **89 avisos
  nuevos**. El presupuesto de 429 por sitio + el cortacircuitos **funcionaron**:
  el barrido **ya no muere por timeout** (la validación pendiente del 2026-12-12
  queda hecha; **no** hay que revertir).
- **Los 13 en `error`** (pendientes de re-barrer):
  `indeed-cr` (Brave/CDP se murió a media corrida) + 12 Workday castigados por
  429: `abb`, `abbott`, `accenture`, `astrazeneca`, `citi`, `fourseasons`,
  `gsknch`, `ing`, `roche`, `safeguardglobal`, `stryker`, `synnex` (el
  cortacircuitos los rotó y al retomarlos seguían castigados).
- **Salud**: 78 sitios con `review_required=1` (65 `needs_review` + 13 `error`);
  Workable 41 · Workday 22 · Greenhouse 6 · Lever 3 · Ashby 3 · SuccessFactors 2
  · Indeed CR 1. No se desactiva solo: `site mark-reviewed --id <id>`.
- **No revertir**: ritmo 8 s de Workday, pausa 15 s entre sitios de la misma
  plataforma, `location=country_query` de LinkedIn, respaldo de fragmentos,
  reintentos SSL de Recruitee, presupuesto de 429 y rotación (mediciones en
  `SCRAPING.md`).

## Pendientes en orden

1. **Re-barrer los 13 sitios en `error`** (solo esos; `scrape workday --site …`
   y `login_ane.py --mantener-abierto` no hace falta: ANE fue 44/44).
2. **Procesar lo que traiga ese barrido**: `analisis` → `ia` → `reanalisis` →
   `backfill` → dominios → **Paso 5 (corrida nueva)** → `via` → `evidencia` +
   `verificar`.
3. **Firma del caso HPE** (segunda persona) o dejarlo abierto a propósito.
4. **Suite completa** `python -m pytest tests/ -q` y actualizar el baseline.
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
9. **Benchmark Nemotron** sobre los 8 casos de vía etiquetados (necesita
   `NVIDIA_API_KEY`; el preset `nvidia` existe con `openai/gpt-oss-20b`).
10. Postulaciones: pestaña de la UI v2 lista (`postulacion` + `postulacion_senal`),
    sin datos de uso.

## Última sesión — qué se hizo y por qué (2026-12-13/14: cerrar el barrido y automatizar la vía)

> Objetivo del usuario: procesar **solo los avisos nuevos** (no re-analizar el
> corpus viejo) y que el «or equivalent» deje de necesitar trabajo caso por caso.

| Se hizo | Por qué |
|---|---|
| **Barrido completo 129/129**: 116 ok, 13 error → **89 avisos nuevos** (ANE 44 · Workday 23 · Elempleo 20 · LinkedIn 2) | Cerrar el barrido pendiente del 2026-12-12 con el presupuesto de 429 y el cortacircuitos ya instalados. |
| **Procesar solo lo nuevo**: análisis de los pendientes, pase IA, re-análisis y backfill canónico → **1.072/1.072** analizados | Pedido explícito: no re-analizar los 697 viejos (ya estaban cerrados). El re-análisis por `text_hash` solo toca lo que cambió. |
| **Dominios de los nuevos** → **1.053/1.072** (19 sin dominio) | La capa 2 de la regla C necesita `job_dominio`; los 19 restantes son informativos y no bloquean el Paso 5. |
| **Vía alternativa de los 5 casos abiertos** (Gemini 2.5 Flash) → **5/5 guardados**: 4 `experiencia` · 1 `sin_via` (HPE) | El regex no distingue «or equivalent experience» de «or equivalent field of study»; la IA sí. Los 4 con vía pasan a `faltante` (no descartan) y el de HPE sigue abierto por regla. |
| **Paso 5 nueva corrida `20261213_110428`** sobre las 1.072 | Toda regla nueva = corrida nueva; nunca `UPDATE` de la anterior. Medido antes en seco: 4 avisos cambian (`educacion_no_confirmada` → `educacion_no_cumple`), **0 cambios de banda**. |
| **Evidencia regenerada + verificada** (`PASO5_EVIDENCIA_2026-12-13.md`) | Dejar trazable que cada `descartada` tiene su cita literal y que las 24 firmas siguen vigentes por `text_hash`. |
| **Etapa `via` en `pipeline.py` + `pipeline_metricas.py`** (contadores y orden), UI v2 **Procesar** la incluye y pasa `confirmar_externo`, `run_full_flow.py --confirmar-externo` | Pedido del usuario: **cero trabajo manual** para el «or equivalent». Si hay vía, la etapa re-lanza el Paso 5 sola. |
| **`run_via_alternativa.py` ya no arranca `llama-server` con proveedor externo** | Arrancaba el modelo local aunque la clasificación fuera a Gemini (desperdicio de RAM y confusión de proveedor). |
| **Tests**: 3 nuevos de `via` en `test_pipeline.py`, contadores/orden en `test_pipeline_metricas.py`, `TestScrapingTab` con `via` | Fijar el contrato de la etapa (omisión sin confirmación, re-corrida con vía) antes de confiar en ella. |
| **Docs**: `PIPELINE.md` (orden de etapas), `IA_ENRIQUECIMIENTO.md`, `REGLAS_NEGOCIO_EDUCACION.md` §R6.1.0, `FLUJO_CLI_VS_UI.md`, `AGENTS.md` | La vía dejó de ser un paso manual: el runbook y las reglas debían decirlo. |
| **`db check`** tras el Paso 5: integridad ok, 0 FK, esquema 35 | Confirmar que la corrida y las 8 clasificaciones no dejaron la BD inconsistente. |

## Qué NO rehacer (ya está completo)

- **La etapa `via` (2026-12-13)**: implementada, con tests y documentada. **No**
  volver a clasificar a mano los casos abiertos: corre en el pipeline (o
  `run_via_alternativa.py` si es un caso suelto). Usar **Gemini 2.5 Flash**
  (18/18 medidos); el E2B local da 12/18 y no alcanza.
- **El barrido del 2026-12-12**: el presupuesto de 429 y el cortacircuitos
  **validados** (129/129, sin timeout). **No revertir** ni re-discutir el
  reintento por URL.
- **No paralelizar Workday ni buscar una «petición única»**: el 429 es por IP y
  cada tenant es un host/tablero distinto. Ya está medido.
- **El caso HPE abierto**: no se firma por el asistente (la firma es de una
  **segunda persona**) y no se toca el estado sin corrida nueva.
- **El compendio de conocimientos por título (decidido 2026-12-11)**: **NO se
  implementa**. Reabrirlo solo con un disparador medido.
- **La firma de HPE del 2026-12-10** (`workday-TnF-Manager-Systems---Software_1214477-2`,
  id 79, `no_bloqueo`): su «or equivalent» exige el **conocimiento** del grado.
  Anclada al `text_hash`: si el texto cambia, se revierte sola.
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
