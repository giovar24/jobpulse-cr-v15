# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-20 (rotación de sitios Workday: ventana 3 días + tope 17/barrido +
> medición `detalles_pedidos`; sonda 9/9 en 200 → IP limpia; +3 avisos Intel
> sin procesar)**.

## Cómo retomar (próxima sesión)

1. **Procesar los 3 avisos Intel NUEVOS del 2026-12-20** (único pendiente
   caliente): `analisis` → `ia` → `reanalisis` → `backfill` → dominios →
   **Paso 5 (corrida nueva)** → `via` → `evidencia` + `verificar`.
   Avisos: `workday-Software-Application-Development-Engineer_JR0290000`,
   `workday-Software-Asset-Management-Analyst_JR0289754`,
   `workday-Systems-and-Solutions-Engineer_JR0289558` (intel, `city=None` =
   gotcha #10, el título no es fuente de ubicación).
2. **Suite**: última corrida **completa**: **1620 passed + 2740 subtests**
   (983,11 s, **2026-12-20**, con la rotación de Workday; **+17 tests** sobre
   la base 1603). No hace falta re-correrla salvo que se toque código.
3. **Workday: sondear PRIMERO, no barrer a ciegas.** Sonda:
   `.\.venv\Scripts\python.exe -X utf8 tools\sonda_workday_429.py`
   - **exit 0** = IP limpia → se puede barrer.
   - **exit 2** = hay 429 → **NO** reintentar ese día; re-sondar al día
     siguiente.
   - **Medido 2026-12-19: la sonda NO garantiza el barrido.** Solo prueba el
     **listado**, y el listado responde **200** cuando los **detalles** siguen
     en **429**. Si hay que probar, probar **UN** sitio y parar ante
     `presupuesto agotado`.
   - **Nunca reintentar un sitio el mismo día que dio 429** (evidencia del
     12-15: 6 corridas en 11 min, todas «presupuesto agotado» → alargaron el
     castigo). Cadencia: Workday **cada 2-3 días, nunca semanal**.
   - **2026-12-20: sonda 9/9 en 200, exit 0 — IP limpia** y el barrido de
     `workday-intel` pasó (6 encontrados, 3 nuevos). Con la rotación nueva,
     la etapa `scrape` ya reparte los 51 tenants sola (17 por sesión).
4. **Taxonomía**: **ya curada el 2026-12-19** (`taxonomy curate --apply`:
   cola **2.960 → 2.145**). Es higiene, **no** mueve el Paso 5. Si se cura de
   nuevo, hay que re-analizar con `enrich requirements-source --apply`
   **antes** del backfill y del Paso 5.
5. **Perfil · huecos**: **6 huecos de skill** (`devops`, `ocr`, `mulesoft`,
   `refrigeracion`, `capex`, `kyc`). De ellos solo **`devops` + `ocr`** caen en
   `informatica`; `mulesoft` está en `ingenieria` → **vetado** (cerrarlo no
   mueve nada). El **auto-resolver del CV** resuelve lo que el CV menciona
   **sin preguntar**; con el CV real resuelve **0** y deja **6 genuinos**.
   No preguntar por aviso.
6. **Postulaciones**: el lector por correo (IMAP/Gmail) **ya funciona** y tiene
   UI de configuración. Hay **10 señales reales** guardadas, **todas sin casar**
   con el corpus (sin `job_id`): viven en la bitácora `postulacion_senal`, no en
   el registro por vacante. Mostrar señales huérfanas = mejora pendiente.

## Dónde estamos (una línea)

El **corpus quedó en 1.152 avisos** (los 3 de Intel del 20-12 **sin procesar**;
el resto evaluado por la corrida vigente **`20261214_151849`**); **0 casos
`educacion_no_confirmada`**; el **barrido está endurecido, con tope y ahora con
rotación de Workday** (los 51 tenants se reparten en ~3 sesiones de 17 en vez
de golpear la IP de una). La **IP de Workday está limpia** (sonda 9/9 en 200 el
2026-12-20).

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-20) |
|---|---|
| Avisos | **1.152** · barrido 2026-12-20 (`workday-intel`): 6 encontrados, **3 nuevos**, 3 dup, 0 omitidos · barrido 12-14: 77 nuevos · el del 19-12 fue 0 (presupuesto agotado) |
| **Sin procesar** | **3 avisos Intel** (ver §Cómo retomar 1): entran al próximo `analisis` |
| Análisis | **1.149** evaluados · **3.859 requisitos** · **4 sin `codigo_canonico`** (en cola) |
| IA (skills/idiomas) | 2 corridas de Nemotron 120B (12-14): **209 avisos enriquecidos**, 1.832 llamadas, 888.192 tokens in / 793.720 out |
| **Dominios (regla C, capa 2)** | **2.190 filas** `job_dominio` · **37 avisos sin dominio** (informativo, no bloquea) |
| **Corrida vigente Paso 5** | **`20261214_151849`**: **64 calificada** · 606 fuera_de_area · 222 revisar_a_mano · 149 datos_insuficientes · **69 descartada** · 39 sin_requisitos (los 3 Intel aún no entran) |
| `educacion_no_confirmada` | **0 abiertos** |
| Firmas de educación | **24 en la BD** · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **42 firmas** (18 del corpus viejo ya no aplican) |
| **Vía alternativa (IA)** | `job_match_via_ia` con **8 clasificaciones**: **6 con vía** · 2 sin vía |
| **Perfil** | **87 datos** · áreas `informatica` + `servicio_cliente` · **6 huecos de skill** (3 en área) · auto-resolver del CV: **0 resueltos, 6 genuinos** |
| **Postulaciones** | **10 señales** en `postulacion_senal` · todas **sin casar** · el registro por vacante queda vacío |
| BD | esquema **35** (36 tablas) · sin migración nueva desde el 2026-12-14 |
| Cola taxonomía | **2.145** variantes sin concepto (NO es bug) |
| Nota de huecos críticos (035) | Tabla `job_nota_huecos` **0 filas** (bajo demanda). Informativa: **no toca** `job_match`, `viabilidad` ni el ATS |

## Scraping: estado y rotación (2026-12-20)

- **2026-12-20 · IP limpia + primer éxito en 6 días**: sonda **9/9 en 200**
  (exit 0) → barré **`workday-intel`** solo: **6 encontrados, 3 nuevos, 3 dup,
  0 omitidos** (un 429 transitorio en detalle que se resolvió solo).
  Corpus **1.149 → 1.152**. Confirmó que los tenants «en error» **no están
  rotos**: era la IP.
- **2026-12-20 · ROTACIÓN DE WORKDAY (nueva, NO revertir)**: un barrido ya
  **no encadena siempre los mismos 51 tenants**. `ejecutar_barrido(rotacion=True)`
  marca `aplazado_ventana` a un sitio que corrió en los últimos **3 días** y, de
  los que quedan, deja pasar solo **17** (los que **menos tiempo llevan sin
  correr**); el resto queda `aplazado_tope` **para la sesión siguiente** (no se
  pierde, se reparte). No son errores. Env: `JOBPULSE_VENTANA_WORKDAY` /
  `JOBPULSE_MAX_SITIOS_WORKDAY` (0 = off/tope). La activan la etapa `scrape`
  del pipeline y el barrido de **grupo** de la UI; la **selección explícita**
  («Ejecutar seleccionados») la tiene apagada. El **17 es inicial, NO medido**:
  se ajusta con `ResultadoSitio.detalles_pedidos` (en `pipeline_etapa`).
  Detalle y evidencia: `docs/SCRAPING.md` («Rotación de sitios Workday»).
- **2026-12-19 (lección)**: la sonda solo prueba el **LISTADO**; el listado da
  200 cuando los **detalles** dan 429. Probá siempre **UN** sitio y pará ante
  `presupuesto agotado`.
- **2026-12-16**: sonda **8/9 en 429** → el 429 tiene **dos capas** (global por
  IP + umbral por tenant). `MAX_DETALLES_POR_BARRIDO = 5` parte el lote de 172.
- **Los 3 arreglos del 2026-12-14 están implementados, con tests y
  documentados** (reapertura CDP + reintento único, pasada de recuperación,
  Workday sin repetir detalles conocidos). **No volver a tocarlos**.

## Pendientes en orden

1. **Procesar los 3 avisos Intel del 20-12** (§Cómo retomar 1): `analisis` →
   `ia` → `reanalisis` → `backfill` → dominios → **Paso 5 (corrida nueva)** →
   `via` → `evidencia` + `verificar`.
2. **Suite completa** `python -m pytest tests/ -q` solo si se toca código
   (**base 1620 + 2740 subtests**, 2026-12-20).
3. **Workday · primer barrido con rotación**: sonda primero (§Cómo retomar 3);
   si sale limpia, correr la etapa `scrape` («Procesar» o `run_full_flow.py`).
   Con la rotación solo toca **17** tenants por sesión — esperar el resultado y
   mirar `detalles_pedidos` en `pipeline etapas --json` para **ajustar el 17 con
   evidencia** (hoy es un valor inicial conservador).
4. **Perfil · cerrar los huecos genuinos sin preguntar**: los 6 huecos son
   **genuinos** (el CV no los menciona). Cerrarlos exige **dato real** del
   usuario (o aceptar que no los tiene). **No** preguntar caso por caso.
5. **P9 · punto ciego de `avisos_con_campos_sin_integrar`** (latente, 0
   activos): la SQL solo mira avisos con **0** requisitos `source_field`.
   Ampliarla es robustez, no corrección.
6. **El truncado de 2000 chars es sistémico**: salario e idioma ya lo resolvieron
   con su `contexto_*`; **skills** y los demás campos no. Si aparece un caso, la
   solución es otro `contexto_*`.
7. **Refinamiento opcional de la capa 2**: los **37 avisos sin dominio**
   podrían clasificarse con Gemini 2.5 Flash cuando haya cuota.
8. **Postulaciones · señales huérfanas**: las 10 señales no casan con ninguna
   vacante del corpus → viven en `postulacion_senal` pero no en el registro por
   vacante. Mostrarlas sería una mejora aparte.
9. **Postulaciones · afinar clasificación**: avisos en español («Aplicación
   recibida») no los catchan los patrones (están en inglés) y la prioridad de
   `recruiter_contact` (60) gana a `applied` (40).
10. **Regla C · matching holístico** (pendiente de implementar, ver
    `docs/PLAN_MEJORAS.md` §6.4): decisión con todo el contexto de la oferta ×
    todo el contexto del CV, no requisito por requisito.

## Última sesión — qué se hizo y por qué (2026-12-20: rotación de Workday + sonda limpia + 3 avisos Intel)

> Objetivo del usuario: **scrapear Workday sin volver a quemar la IP** y que el
> barrido **se pueda completar en 2 o más sesiones** sin impactar el presupuesto
> de 429. Al cerrar pidió: implementar, actualizar docs, subir a GitHub y
> apagar el equipo.

| Se hizo | Por qué |
|---|---|
| **Sonda de IP 9/9 en 200 (exit 0)** → barré **`workday-intel`**: 6 encontrados, **3 nuevos**, 3 dup, 0 omitidos (429 transitorio resuelto). Corpus **1.149 → 1.152** | IP enfriada tras 6 días. Confirmó que los tenants «en error» **no están rotos**: era la IP. Los 3 nuevos: `JR0290000` (Application Development Engineer), `JR0289754` (Asset Management Analyst), `JR0289558` (Systems and Solutions Engineer). |
| **Rotación de Workday** (`scraper._aplicar_rotacion` + `VENTANA_REPETICION_WORKDAY=3` + `MAX_SITIOS_WORKDAY_POR_BARRIDO=17` + estados `aplazado_ventana`/`aplazado_tope` + env `JOBPULSE_VENTANA_WORKDAY`/`JOBPULSE_MAX_SITIOS_WORKDAY`) — con 17 tests en `TestRotacionWorkday` | **Por qué**: el barrido del 12-12 encadenó los 51 tenants y pidió **176 detalles** → la IP quedó castigada **6+ días** (falló el 14, 15 y 19). Con ventana + tope, 51 tenants se reparten en ~3 sesiones y la IP no se golpea de una. El **17 es inicial y conservador, NO medido**: se instrumenta para ajustarlo con evidencia. |
| **`repository.ultima_ejecucion_sitio(site_id)`**: última corrida **terminada** de `source_run_sites` (UTC, ignora `running`) — con tests | Fuente de la ventana: hace falta saber **cuándo** corrió cada sitio sin migración nueva. |
| **`ResultadoSitio.detalles_pedidos` + `resumen.aplazados` + `pipeline_metricas.detalle_etapa`** (global y por sitio) — con test | **La medición que falta**: `detalles_pedidos = jobs_found − jobs_skipped − detalles_omitidos` es lo que **quema la IP**; sin él el 17 sería una suposición para siempre. |
| **Quién la activa**: `pipeline._etapa_scrape` pasa `rotacion=True`; UI v2 `ejecutar_grupo(rotacion=True)`; «Ejecutar seleccionados» queda `rotacion=False` | El camino «todos los sitios» rota; **elegir a mano un sitio se respeta** (regla general del proyecto: nada hardcodeado por encima de la elección del usuario). |
| **Docs**: `SCRAPING.md` (sección «Rotación de sitios Workday»), `PIPELINE.md` (runbook), `AGENTS.md` (regla para el agente siguiente) | Que la próxima sesión sepa que el 17 es medible, dónde ajustarlo y por qué existe. |
| **Suite completa en verde** (**1620 passed + 2740 subtests**, 983,11 s; +17 tests sobre 1603) | La verificación del repo es la suite. |

## Sesión anterior — qué se hizo y por qué (2026-12-19: auto-resolver del CV + taxonomía + sonda Workday)

| Se hizo | Por qué |
|---|---|
| **Auto-resolver de huecos del CV** (`perfil_huecos.huecos_resueltos_por_cv` + `candidate_profile.encontrar_cv` + `ProfileStore.auto_completar_desde_cv` + UI) — con tests | El usuario **no quiere preguntas por aviso**: si el CV menciona el hueco (evidencia literal) se auto-llena; si no, es **genuino** y se muestra solo. |
| **`taxonomy curate --apply`**: cola `concepto_no_normalizado` **2.960 → 2.145** | Higiene de la taxonomía: **no** mueve el Paso 5 ni toca requisitos. |
| **Verificado: el CV real NO menciona los 6 huecos** (0 hits) → auto-resolver da **0 resueltos / 6 genuinos** | Los huecos son **genuinos**, no un fallo del extractor. |
| **Sonda Workday 19-12: 2/9 en 200**, barré 2 y **ambos fallaron** (`presupuesto agotado`) | Lección: **la sonda solo prueba el LISTADO; el listado da 200 cuando los detalles dan 429**. |
| **Suite completa en verde** (**1603 passed + 2740 subtests**) y **push** (`1e1101d`) | La verificación del repo es la suite. |

## Qué NO rehacer (ya está completo)

- **La rotación de Workday (2026-12-20)**: `_aplicar_rotacion`, ventana 3
  días, tope 17, `ultima_ejecucion_sitio` y `detalles_pedidos` están
  implementados con tests y documentados. **No revertir**. **No subir el 17
  para «acabar más rápido»** (eso vuelve a disparar el 429): ajustarlo solo
  con `detalles_pedidos` medido en `pipeline_etapa`.
- **El auto-resolver del CV (2026-12-19)**: `perfil_huecos.huecos_resueltos_por_cv`,
  `candidate_profile.encontrar_cv`, `ProfileStore.auto_completar_desde_cv` y la
  integración en `tabs/perfil.py::completar_perfil()` están implementados con
  tests. **No preguntar caso por caso** por los huecos del perfil. **No
  revertir** a un diálogo que pide los datos uno por uno.
- **La curación de taxonomía (2026-12-19)**: la cola quedó en **2.145**.
  **No** re-hacer el `curate` a mano ni insertar conceptos por SQL. Si se
  cura de nuevo: re-analizar con `enrich requirements-source --apply`
  **antes** del backfill y del Paso 5.
- **La lección de la sonda (2026-12-19)**: **la sonda NO garantiza el
  barrido** (listado 200 ≠ detalle 200). **No** confiar en un 200 de la sonda
  para barrer el grupo entero.
- **El lector de postulaciones por correo (2026-12-17)**: filtro de ruido de
  LinkedIn, comillas en `X-GM-RAW`, arreglo del `NameError part/parte` y
  dominio `myworkday.com` — con tests. **No revertir**.
- **La UI de configuración del correo (2026-12-17)**: `ConfigurarCorreoDialog`
  + keyring de Windows, nunca repo ni texto plano.
- **El tope de refresco, la sonda y la cadencia (2026-12-16)**:
  `MAX_DETALLES_POR_BARRIDO = 5`, `list_source_job_ids_vencidos` y
  `tools/sonda_workday_429.py` — con tests. **No revertir** ni subir el tope.
  **No reintentar Workday en el mismo día** que la sonda dio 429.
- **El plan de mejores puestos (2026-12-16)**: restaurado y actualizado.
  **No volver a borrar** `docs/PLAN_MEJORES_PUESTOS.md`.
- **El benchmark de modelos locales (2026-12-15)**: documentado en
  `docs/IA_ENRIQUECIMIENTO.md` §Benchmark y `docs/REGLAS_NEGOCIO_EDUCACION.md`
  §R6.2.1. **No volver a descargar ni a medir** LFM3, LFM2.5, MiniCPM5,
  Nanbeige, K2 Horizon ni Nemotron 3 Nano: **ninguno reemplaza al E2B**.
- **Los 3 arreglos del barrido (2026-12-14)**: reapertura CDP + reintento
  único, pasada de recuperación, omisión del detalle de Workday. **No
  revertir** ni añadir un reintento genérico ni reintentar 429.
- **La decisión de no migrar**: el arreglo 3 se apoya en
  `source_job_memory.last_seen_at`; la rotación usa `source_run_sites` (ya
  existe). No reabrir tablas/columnas nuevas sin un caso medido.
- **La etapa `via` (2026-12-13)**: implementada, con tests y documentada.
  Usar **Gemini 2.5 Flash** (18/18 medidos); el E2B local da 12/18.
- **El barrido del 2026-12-12**: presupuesto de 429 y cortacircuitos
  **validados**. **No revertir** el reintento por URL ni el ritmo de 8 s, la
  pausa de 15 s ni el presupuesto de 120 s.
- **No paralelizar Workday ni buscar una «petición única»**: el 429 es por IP
  y cada tenant es un host distinto. Ya está medido.
- **El compendio de conocimientos por título (decidido 2026-12-11)**: **NO se
  implementa**. Reabrirlo solo con un disparador medido.
- **P8 · el idioma (2026-12-10)**: cerrado de punta a punta. **No** re-pasar
  ni reescribir la regla.
- **La regla del salario de relleno (2026-12-10)**: `salario.es_salario_de_relleno`.
  **`$1` no es un dato.**
- **La regla C, capas 1-3 (2026-12-08)**: implementadas y medidas. Falta
  **refinamiento** (37 avisos sin dominio). **La capa holística (Regla C
  completa) sigue pendiente** (§Pendientes 10).
- **Los embeddings NO se reinstalan** (2026-12-06): mapa de dominios, no juez.
- **Las firmas educativas** (24 en la BD; hoja canónica con 42): si un
  `clean_run.py SI` borra `job_match_decision`, restaurar con
  `decision sign --file docs/PASO5_FIRMA_EDUCACION.json`.
- **La firma de Amazon (2026-12-06)**: `no_bloqueo` — caso de calibración de
  la regla C.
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
  con reclutador»** (descartadas el 2026-12-04): repostreo de CV ajeno al
  proyecto.
