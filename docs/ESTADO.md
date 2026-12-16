# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-16 (mediciones del plan de mejores puestos, sonda 429 de Workday,
> tope de refresco de detalles y push a GitHub; el 2026-12-15: benchmark de
> modelos locales — el Gemma 4 E2B canónico sigue ganando; se descartaron 6
> candidatos recientes)**.

## Cómo retomar (próxima sesión)

1. **Verificar la suite** antes de tocar nada: `python -m pytest tests/ -q`
   (~15 min; cada test crea una BD temporal con 35 migraciones). Última
   corrida **completa**: **1564 passed + 2740 subtests** (883,09 s,
   2026-12-16, con los cambios del tope). No hace falta re-correrla salvo que
   se toque código.
2. **Re-barrer los 9 sitios Workday que siguen en `error`** (ver §Scraping):
   sondear PRIMERO con `.\.venv\Scripts\python.exe -X utf8 tools\sonda_workday_429.py` — medido
   2026-12-16: **8/9 siguen en 429** y `unisys` ya responde **200** (ese se
   puede barrer solo). Si la sonda da 429, **no reintentar el mismo día**
   (el 2026-12-15 hubo 6 corridas de un sitio en 11 min, todas «presupuesto
   agotado» → alargaron el castigo): esperar 1-2 días o cambiar de IP.
   Cadencia: Workday **cada 2-3 días, nunca semanal** (la ventana corre desde
   el último detalle: 172 vencen el 12-19 y un barrido semanal los pediría
   todos de golpe; hay **tope de 5 por sitio** para partirlos).
3. **Procesar lo que traiga ese barrido**: `analisis` → `ia` → `reanalisis` →
   `backfill` → dominios → **Paso 5 (corrida nueva)** → `via` → `evidencia` +
   `verificar`.
4. **Taxonomía**: `taxonomy curate --apply` (después hay que re-analizar con
   `enrich requirements-source --apply` **antes** del backfill y del Paso 5).
5. **Postulaciones**: la pestaña de la UI v2 (`postulacion` +
   `postulacion_senal`) está lista pero sin datos de uso.

## Dónde estamos (una línea)

El **corpus quedó en 1.149 avisos**, todos analizados y evaluados por la
corrida vigente **`20261214_151849`**; queda **0 casos
`educacion_no_confirmada`** (el último, HPE, se cerró con la vía
clasificada por Nemotron) y el **barrido está endurecido y con tope** (reapertura
CDP, reintento único, pasada de recuperación, Workday sin repetir detalles
conocidos y **máx. 5 detalles de refresco por sitio y barrido**). Lo único
que falta para el próximo procesamiento es **IP limpia** (sonda de Workday).

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-14/16) |
|---|---|
| Avisos | **1.149** (barrido 2026-12-14: 689 encontrados, **77 nuevos**, 612 duplicados) |
| Análisis | **1.149** evaluados · **3.807 requisitos** · **4 sin `codigo_canonico`** (en cola) |
| IA (skills/idiomas) | 2 corridas de Nemotron 120B (12-14): **209 avisos enriquecidos**, 1.832 llamadas, 888.192 tokens in / 793.720 out |
| **Dominios (regla C, capa 2)** | **2.190 filas** `job_dominio` (2.119 de `gemma4-e2b-qat` + 69 de Nemotron + 2 de Gemini) · **37 avisos sin dominio** (informativo, no bloquea) |
| **Corrida vigente Paso 5** | **`20261214_151849`**: **64 calificada** · 606 fuera_de_area · 222 revisar_a_mano · 149 datos_insuficientes · **69 descartada** · 39 sin_requisitos |
| `educacion_no_confirmada` | **0 abiertos** (el caso HPE cerró con vía `experiencia` clasificada por Nemotron 120B) |
| Firmas de educación | **24 en la BD** · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **42 firmas** (18 del corpus viejo ya no aplican) |
| **Vía alternativa (IA)** | `job_match_via_ia` con **8 clasificaciones** (7 Gemini 2.5 Flash + 1 Nemotron 120B): **6 con vía** (`experiencia`) · 2 sin vía |
| BD | esquema **35** (36 tablas) · sin migración nueva desde el 2026-12-14 |
| Cola taxonomía | **2.891** variantes sin concepto (`taxonomy curate`, NO es bug) |
| Nota de huecos críticos (035) | Tabla `job_nota_huecos` **0 filas** (bajo demanda). Informativa: **no toca** `job_match`, `viabilidad` ni el ATS |

## Scraping: lo que falta (2026-12-15/16)

El barrido Workday del 2026-12-15 (`pipe_20261215_084602`, 708.874 ms) recuperó
**un solo sitio**: `workday-goddardenterprisesltd` (9 avisos, 0 nuevos, 9
duplicados). **8 sitios en `error`** (la IP sigue castigada por el 429 de
Workday) y **3 omitidos por 429** (`roche`, `safeguardglobal`, `unisys`).
**0 detalles omitidos** (la ventana de 7 días ya no aplicaba: los avisos
conocidos son más viejos).

**2026-12-16 (sonda + cadencia + tope de refresco):** la sonda
`.\.venv\Scripts\python.exe -X utf8 tools\sonda_workday_429.py` (1 petición de listado por
tablero, solo lectura) dio **8/9 en 429** y `unisys` en **200** → el 429
tiene **dos capas** (global por IP + umbral propio por tenant). Reglas
nuevas en `docs/SCRAPING.md`: **no reintentar un sitio el mismo día**
(evidencia: 6 corridas en 11 min el 12-15, todas «presupuesto agotado») y
cadencia **cada 2-3 días, nunca semanal**. Además,
`scraper.MAX_DETALLES_POR_BARRIDO = 5` (con tests): parte el lote de **172
detalles que vence el 12-19** en 4 barridos (97/49/18/8) en vez de pedirlos
de golpe.

**Los 3 arreglos del barrido del 2026-12-14 están implementados, con tests y
documentados** (`docs/SCRAPING.md`): reapertura CDP + reintento único por
muerte del navegador, pasada de recuperación, y Workday sin repetir el detalle
de avisos conocidos. **No volver a tocarlos**; lo que falta es **IP limpia**,
no código.

## Pendientes en orden

1. **Suite completa** `python -m pytest tests/ -q` solo si se toca código.
2. **Re-barrer los sitios Workday en `error`** cuando la IP no esté castigada:
   sonda `tools\sonda_workday_429.py` (**exit 0** = limpio; hoy 8 en 429 y
   `unisys` libre). Nunca el mismo día; cadencia cada 2-3 días.
3. **Procesar lo que traiga ese barrido**: `analisis` → `ia` → `reanalisis` →
   `backfill` → dominios → **Paso 5 (corrida nueva)** → `via` → `evidencia` +
   `verificar`.
4. **Taxonomía**: `taxonomy curate --apply` (re-analizar después).
5. **P9 · punto ciego de `avisos_con_campos_sin_integrar`** (latente, 0
   activos): la SQL solo mira avisos con **0** requisitos `source_field`.
   Ampliarla es robustez, no corrección.
6. **El truncado de 2000 chars es sistémico**: salario e idioma ya lo resolvieron
   con su `contexto_*`; **skills** y los demás campos no. Si aparece un caso, la
   solución es otro `contexto_*`.
7. **Refinamiento opcional de la capa 2**: los **37 avisos sin dominio**
   podrían clasificarse con Gemini 2.5 Flash cuando haya cuota (Gemini da
   503/429 a ratos; no es un bug nuestro).
8. **Postulaciones**: pestaña de la UI v2 lista (`postulacion` +
   `postulacion_senal`), sin datos de uso.

## Última sesión — qué se hizo y por qué (2026-12-16: plan + sonda + tope + push)

> Objetivo del usuario: **encontrar los mejores puestos para el perfil
> cargado** (plan `docs/PLAN_MEJORES_PUESTOS.md`). El plan se restauró,
> se actualizó con mediciones y se implementó lo acordado para desbloquear
> el paso 1 (Workday bloqueado por 429 de IP).

| Se hizo | Por qué |
|---|---|
| **Restaurar `docs/PLAN_MEJORES_PUESTOS.md`** (borrado en la reestructura `92d7238`) y **actualizarlo** con las mediciones 2026-12-16 (§2.2 + tabla S1–S8) — commits `dede584` + `27ab887` | Es el plan del objetivo del usuario y lo referencian `PLAN_MEJORAS` y `checkpoint_objetivos`: sin él la sesión no sabía qué hacer ni medir. |
| **Sonda de IP** (`tools/sonda_workday_429.py`, nueva, solo lectura): **8/9 tableros en 429**, `unisys` en 200 | Sin medir no se sabía si la IP seguía castigada (lo estaba) ni que el 429 tiene **dos capas**: global por IP + umbral propio por tenant (por eso 1 sitio puede estar en `error` días mientras el resto va `ok`). |
| **Tope de refresco**: `scraper.MAX_DETALLES_POR_BARRIDO = 5` + `repository.list_source_job_ids_vencidos` (del más viejo al más nuevo) + `site_config["max_detalles_por_barrido"]` (0 = sin tope) — con tests | El lote de **172 detalles** del 12-12 bloqueó la IP y esos 172 vencen **todos juntos el 12-19**: sin tope se repetiría el bloqueo. Con tope 5 el lote baja a ~97 y se disuelve en 4 barridos (97/49/18/8); los avisos **nuevos** no entran en el tope (no se recorta la captura). |
| **Reglas de cadencia documentadas** (`SCRAPING.md`, `PIPELINE.md`, `AGENTS.md`): **no reintentar un sitio en error el mismo día** (6 corridas en 11 min el 12-15, todas «presupuesto agotado» → alargaron el castigo) y Workday **cada 2-3 días, nunca semanal** (la ventana corre desde el último detalle: un barrido semanal **alinea** los 172 relojes = el patrón que bloqueó) | Era el error conceptual: "cada 7 días" suena conservador pero es justamente lo que sincroniza todos los vencimientos. |
| **Suite completa en verde** (**1564 passed + 2740 subtests**, 883,09 s) y **push a GitHub** (`f249822`, con `dede584` y `27ab887`; el usuario autorizó el push al cerrar) | La verificación del repo es la suite; el push deja el trabajo remoto sin pérdida. |

## Qué NO rehacer (ya está completo)

- **El tope de refresco, la sonda y la cadencia (2026-12-16)**:
  `MAX_DETALLES_POR_BARRIDO = 5`, `list_source_job_ids_vencidos` y
  `tools/sonda_workday_429.py` están implementados con tests y documentados.
  **No revertir** ni "optimizar" el tope (por ejemplo subirlo para acabar más
  rápido: eso vuelve a disparar el 429). **No reintentar Workday en el mismo
  día** que la sonda dio 429.
- **El plan de mejores puestos (2026-12-16)**: restaurado y actualizado.
  **No volver a borrar** `docs/PLAN_MEJORES_PUESTOS.md`; su contenido vive en
  los docs del proyecto, no en una carpeta de pruebas.
- **El benchmark de modelos locales (2026-12-15)**: medido y documentado en
  `docs/IA_ENRIQUECIMIENTO.md` §Benchmark de modelos locales y
  `docs/REGLAS_NEGOCIO_EDUCACION.md` §R6.2.1. **No volver a descargar ni a
  medir** LFM3, LFM2.5, MiniCPM5, Nanbeige, K2 Horizon ni Nemotron 3 Nano:
  **ninguno reemplaza al E2B canónico**. Los GGUFs siguen en
  `D:\Models\bench_ia` por si hay que re-medir algo puntual.
- **Los 3 arreglos del barrido (2026-12-14)**: implementados, con tests y
  documentados. **No revertir** la reapertura CDP, el reintento único por
  muerte de navegador, la pasada de recuperación ni la omisión del detalle de
  Workday. **No** añadir un reintento genérico ni reintentar 429.
- **La decisión de no migrar**: el arreglo 3 se apoya en
  `source_job_memory.last_seen_at`; no reabrir la idea de una tabla/columna
  nueva sin un caso medido. El tope de refresco tampoco necesita migración.
- **La etapa `via` (2026-12-13)**: implementada, con tests y documentada. **No**
  volver a clasificar a mano los casos abiertos: corre en el pipeline (o
  `run_via_alternativa.py` si es un caso suelto). Usar **Gemini 2.5 Flash**
  (18/18 medidos); el E2B local da 12/18 y no alcanza.
- **El barrido del 2026-12-12**: el presupuesto de 429 y el cortacircuitos
  **validados** (129/129, sin timeout). **No revertir** ni re-discutir el
  reintento por URL ni el ritmo de 8 s de Workday, la pausa de 15 s entre
  sitios de la misma plataforma ni el presupuesto de 120 s.
- **No paralelizar Workday ni buscar una «petición única»**: el 429 es por IP y
  cada tenant es un host/tablero distinto. Ya está medido (y el 2026-12-16 se
  sumó la segunda capa: umbral por tenant).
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
  **refinamiento** (37 avisos sin dominio), no construcción.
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
