# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-25 (causa raíz del 429 de Workday MEDIDA: no es rate-limit, es un
> Cloudflare challenge al fingerprint del cliente → transporte curl + gate de
> challenge implementados; sonda con el mismo transporte; validado en vivo
> (roche/accenture/ing → 200); suite 1631 passed + 2740 subtests)**.

## Cómo retomar (próxima sesión)

1. **Workday · PRIMER barrido con transporte curl** (el paso que falta para
   cerrar el subobjetivo): la sonda con curl ya da **exit 0** (25-12:
   accenture, ing, roche → 200; `roche` nunca había pasado). Barrer con la
   rotación normal (o lista explícita si se quiere un grupo concreto) y
   anotar: `cf-mitigated` en algún sitio (¿curl también es desafiado a
   ritmo alto?) y `detalles_pedidos` en `pipeline etapas --json` (¿sigue
   valiendo el tope 17?). Prudencia: probar **UN** sitio primero, no el
   grupo entero. Detalle: `docs/SCRAPING.md` §«Causa raíz 2026-12-25»
   (pendientes de medir).
2. **Subobjetivo · fórmula anti-castigo (pedido 2026-12-21): RESUELTO** —
   la causa raíz está medida (challenge de Cloudflare, no cupo; ver
   §Última sesión). La regla de decisión vigente: **sonda con el MISMO
   transporte que el fetcher** (`sonda_workday_429.py`, exit 0 = barrer) y,
   en el barrido, un 429 con `cf-mitigated` = falla YA sin reintentos.
   No hay «fórmula de peticiones/ventana» que descubrir: no existe cupo
   declarado (sin `Retry-After` ni `X-RateLimit-*`).
3. **Firma del caso abierto**: `linkedin-4502477901` (único
   `educacion_no_confirmada`; NVIDIA no dio veredicto: el razonador agotó
   `max_tokens=4000` — trampa ya documentada de los modelos que razonan).
   Opciones: reintentar la clasificación (puede fallar igual: mismo prompt y
   texto) o **firma de 2ª persona** (el flujo normal para lo indecidible).
4. **Dominios de los 246 nuevos** (opcional, local E2B, ~10-15 min):
   `run_dominios.py`. Sin ellos el motor usa el alias (capa 1); no bloquea
   el Paso 5.
5. **Suite**: **corrida HOY (25-12): 1631 passed + 2740 subtests (815 s)**
   — código tocado (transporte Workday). No hace falta re-correrla si la
   próxima sesión no toca código.
6. **Perfil · huecos**: **6 huecos de skill genuinos** (`devops`, `ocr`,
   `mulesoft`, `refrigeracion`, `capex`, `kyc`) — sin cambio hoy. El
   auto-resolver del CV resuelve lo que el CV menciona (con el CV real
   resuelve 0 → exigen dato real del usuario).
7. **Postulaciones**: 10 señales reales sin casar con el corpus (sin
   `job_id`) — sin cambio hoy.

## Dónde estamos (una línea)

**Corpus 1.398 avisos, TODO procesado** por la corrida vigente
**`20261224_213613`** · **1 caso `educacion_no_confirmada`** (pendiente
firma) · **el 429 de Workday es un Cloudflare challenge al fingerprint del
cliente (NO rate-limit) → transporte curl implementado y validado** ·
`posting_language` 98,9 % completo (detección determinista automática
al guardar, sin IA).

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-25) |
|---|---|
| Avisos | **1.398** · último barrido 24-12: 78 sitios (23,7 min, **0 errores**) → **126 nuevos** + ANE **120** (re-login) · **hoy NO se barrió** (día de diagnóstico) |
| Análisis | **1.398 evaluados** · **4.432 requisitos** · **5 sin `codigo_canonico`** (3 `matlab` + licencias `A3` y `B`, en cola) |
| IA (skills/idiomas) | **Pase completo local E2B 24-12** (1.910,5 s): crítico **248/257 (96,5 %)** · completo 17/47 · **718 campos llenados** · **839 llamadas, 0 errores** · estancados **789→1.010** · skills **1.397/1.398** · languages **866** |
| **Idioma del aviso** | **987 es · 388 en · 21 mixed · 2 undetermined (98,9 %)** · el detector determinista corre **al guardar** (`save_job` → `detectar_idioma_del_aviso`, sin IA) · la regla del idioma base ya aplica en `matching.requisitos_efectivos` (requisito **implícito al evaluar**, no se guarda en `job_requirements`) |
| **Dominios (regla C, capa 2)** | 2.245 filas · **los 246 nuevos SIN dominio** (informativo, no bloquea) |
| **Corrida vigente Paso 5** | **`20261224_213613`**: **96 calificada** · 726 fuera_de_area · 268 revisar_a_mano (176 skill_faltante + 89 educacion_no_cumple + 2 idioma + **1 educacion_no_confirmada**) · 169 datos_insuficientes · **79 descartada** · 60 sin_requisitos |
| `educacion_no_confirmada` | **1 abierto**: `linkedin-4502477901` |
| Firmas de educación | **24 en la BD** · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **42** (18 del corpus viejo no aplican) |
| **Vía alternativa (IA)** | **12 clasificaciones** (8 del 21-12 + 4 del 24-12, todas `experiencia`) · la corrida `213613` ya las aplicó (no_confirmada 5→1; descartada 79 sin cambio = «no bloquea» ≠ «cumple») |
| **Perfil** | **87 datos** · áreas `informatica` + `servicio_cliente` · 6 huecos genuinos |
| **Postulaciones** | **10 señales** en `postulacion_senal` · todas sin casar |
| BD | esquema **35** · `db check` OK · sin migración nueva |
| Cola taxonomía | **2.399** variantes sin concepto (+208 por los nuevos; NO es bug) |
| Evidencia | `docs/PASO5_EVIDENCIA_2026-12-24.md` · `verificar_evidencia.py` **exit 0 (109 verificaciones)** · revisión: 1 caso |
| **Motor de inferencia** | **b13605** (por defecto) · E2B canónico · E4B en instalador · 12B inviable por VRAM |
| **Suite** | **1631 passed + 2740 subtests (815 s, 25-12)** — transporte Workday cubierto |

## Scraping: estado (2026-12-25)

- **25-12 · CAUSA RAÍZ DEL 429 MEDIDA (leer `docs/SCRAPING.md` §«Causa
  raíz 2026-12-25»)**: el 429 **NO es rate-limit ni cupo por tenant** — es
  un **Cloudflare managed challenge al fingerprint TLS/HTTP del cliente**
  (`cf-mitigated: challenge`, HTML, **sin `Retry-After` ni
  `X-RateLimit-*`**). Prueba lado a lado, misma IP/minuto/body/UA:
  **curl.exe → 200 · urllib → 429**. Es adaptativo (synnex 429→200 en
  7 min). **Medida tomada**: transporte **curl** en
  `WorkdayFetcher._request_json` (`workday.pedir_cxs`, fallback urllib),
  **gate de challenge sin reintentos**, sonda con el mismo transporte.
  Validado en vivo: sonda curl → accenture/ing/**roche** en 200 (roche en
  error desde el 12-03, nunca había pasado).
- **25-12 · detalle dual**: la MISMA URL de detalle con score bajo devolvió
  **200 con urllib y con curl** (cuerpo idéntico de 9.430 bytes) → el
  split «listado 200 ≠ detalle 429» del 12-19 era urllib con score
  elevado, no algo propio del endpoint.
- **24-12 · barrido de los otros 78 sitios**: 23,7 min · 380 encontrados ·
  **126 nuevos** · **0 errores** (`pipe_20261224_124103`). ANE entró
  `requires_login` (sesión caducada) → `login_ane.py --mantener-abierto` →
  **120 nuevos** y sitio `healthy` de nuevo. El exit 1 de PowerShell al
  final del barrido es un artefacto del stderr (`2>&1 | Tee-Object`), no un
  fallo real (el resumen del pipeline manda).
- **20-12 · ROTACIÓN de Workday (NO revertir)**: 17 tenants por sesión
  (`aplazado_ventana` / `aplazado_tope` NO son errores). El 17 sigue sin
  medirse contra `detalles_pedidos` (sin barrido Workday desde entonces).
- **16-12 (medido)**: `MAX_DETALLES_POR_BARRIDO = 5` (freno de ritmo; la
  «ventana de 3 días» y el tope siguen vigentes, pero ya NO describen el
  mecanismo: no hay cupo).
- **14-12**: los 3 arreglos del barrido (reapertura CDP + reintento único,
  pasada de recuperación, omisión de detalle conocido) implementados con
  tests; no revertir.

## IA: configuración vigente (2026-12-24)

- **Motor por defecto = llama.cpp b13605** (`IA_LLAMA_SERVER` en `.env`):
  `D:\llama-b13605-bin-win-vulkan-x64\llama-server.exe`. **b11662 NO existe**
  (borrado 23-12).
- **Modelo canónico = E2B QAT** en `D:\Models\gemma-4-E2B-it-qat-UD-Q4_K_XL`
  — reconfirmado con datos frescos (24-12): estable, sin degradación en 30
  min de llamadas continuas.
- **E4B** en el instalador (`--modelo e4b`): solo mejora la vía (6,5/8 vs
  4/8), 2× más lento → no es el por defecto. **gemma-4-12B**: inviable por
  VRAM.
- **`.env`**: `IA_PROVEEDOR=custom` · `IA_BASE_URL=http://127.0.0.1:8081/v1`
  · `IA_MODEL=gemma4-e2b-qat` · `IA_API_KEY=local` · `NVIDIA_API_KEY`
  separada (vía alternativa). **No revertir a externo para el
  enriquecimiento**: la externa entra por override y solo donde el local se
  queda corto.
- **Regla de asignación (21-12)**: **local por defecto** (enriquecimiento
  masivo, dominios); **externa** solo con medición que muestre que el local
  se queda corto. **Vía alternativa = externo obligatorio** (E2B 12/18):
  hoy **NVIDIA nemotron**; Gemini sin cuota desde 21-12.
- **Medición fresca (24-12)**: pase completo local = **1.910,5 s** · carga
  del modelo 17 s · **839 llamadas, 0 errores HTTP** · ritmo plano
  **~26 llamadas/min (~2,3 s/llamada)** · ciclo crítico 1: 257 avisos →
  **248 enriquecidos (96,5 %)** · **ciclo 2 no gasta llamadas** (los
  `unknown` irresolubles pasan a estancados sin reconsultar; 64 lotes
  planificados en 1,2 s) · completo: 47 avisos → 17 enriquecidos ·
  **718 campos**: skills 246, employment_type 200, salary 101, languages
  52, work_mode 66, city 46, region 7 · estancados **789→1.010** ·
  re-análisis: 147 actualizados, 0 errores. Los 30 `failed` del completo
  son sobre todo salario (falta de dato real, no fallo del modelo).

## Pendientes en orden

1. **Workday · PRIMER barrido con curl** (probar UN sitio primero; anotar
   `cf-mitigated` y `detalles_pedidos`) — §Cómo retomar 1.
2. **Firma de `linkedin-4502477901`** (2ª persona) — §Cómo retomar 3.
3. **Dominios de los 246 nuevos** (opcional, local).
4. **Perfil · cerrar los 6 huecos genuinos con dato real.**
5. **P9 · punto ciego de `avisos_con_campos_sin_integrar`** (latente).
6. **El truncado de 2000 chars es sistémico**: skills y demás campos sin su
   `contexto_*` (salario e idioma ya lo tienen).
7. **Postulaciones · señales huérfanas + clasificación en español.**
8. **Regla C · matching holístico** (pendiente de implementar,
   `docs/PLAN_MEJORAS.md` §6.4).

## Última sesión — qué se hizo y por qué (2026-12-25: causa raíz del 429 + transporte curl)

> Objetivo del usuario: encontrar el motivo real del castigo de Workday
> (subobjetivo del 2026-12-21: reemplazar «sondar → barrer → pagar 429» por
> una regla de decisión) y tomar medidas. Cierre: commit (sin push sin
> confirmación).

| Se hizo | Por qué |
|---|---|
| **Sonda inicial (exit 2)** | 5/8 crónicos en 429 con urllib → no barrer; además análisis histórico SIN red (429 por día y por tenant en la BD). |
| **Prueba lado a lado urllib vs curl** | Para aislar la variable: misma IP, minuto, body y UA contra hpe/synnex/intel → **curl 200 · urllib 429 challenge** en el mismo tenant en segundos. Causa raíz: **Cloudflare managed challenge al fingerprint TLS/HTTP**, no rate-limit (cabeceras `cf-mitigated: challenge`, sin `Retry-After`). |
| **Transporte curl en `workday.py`** | Un challenge no se pasa esperando ni reintentando con el mismo cliente → `pedir_cxs()` usa `curl.exe` (fallback urllib solo si curl falta) y `_request_json` **falla YA** ante un challenge (mensaje con «429» para el cortacircuitos). El backoff/`presupuesto_429` queda SOLO para un 429 sin challenge (no observado). |
| **Sonda con el mismo transporte** | Para que «exit 0» signifique «el fetcher va a pasar», no «urllib pasó una vez». Veredicto distingue challenge vs rate-limit. |
| **Validación en vivo** | Sonda curl → **accenture, ing, roche en 200, exit 0** — `roche` estaba en `error` desde el 12-03 y **nunca** había respondido 200 (era el cliente, no el tenant). Detalle dual: misma URL de detalle → 200 con ambos transportes (cuerpo idéntico). |
| **Tests** | `tests/test_workday.py` **49 passed** (6 nuevos: challenge sin reintento, curl primero, parseo de salida, `es_challenge`) + **suite completa 1631 passed + 2740 subtests (815 s)**. |
| **Docs**: SCRAPING (§Causa raíz), AGENTS, PIPELINE | Los porqués medidos sobreviven a la sesión: tabla lado a lado, evidencia de cabeceras, pendientes de medir, desmentido del «bloqueo persistente de roche» y de la «fórmula de peticiones/ventana». |

## Qué NO rehacer (ya está completo)

- **La causa raíz del 429 (25-12)**: está MEDIDA y documentada
  (`SCRAPING.md` §«Causa raíz 2026-12-25»). **No volver a buscar «la
  fórmula de peticiones/ventana»** (no hay cupo declarado) ni a culpar «la
  IP castigada» / «el tenant bloqueado» sin mirar `cf-mitigated`. **No
  rehacer los experimentos urllib vs curl.**
- **No reintentar los crónicos con urllib**: el transporte por defecto ya
  es curl; la sonda manda (exit 0 = barrer).
- **La medición de IA local con datos frescos (24-12)**: E2B+b13605 estable
  (839 llamadas/0 errores, 96,5 %). **No re-benchmarkear** ni cambiar modelo
  ni motor.
- **La verificación del idioma del aviso (24-12)**: detección determinista
  al guardar + regla del idioma base en `requisitos_efectivos` ya
  funcionan. El 61,9 % de `languages` es **por diseño** (la IA no inventa
  idiomas que el aviso no pide): **no "arreglarlo"**.
- **Los 4 vía del 24-12**: guardados en `job_match_via_ia` (anclados al
  `text_hash`) y aplicados por la corrida `213613`. Re-clasificar solo con
  conciencia (`--reclasificar`).
- **La búsqueda de mejora sobre el E2B (23-12)**: 4 candidatos probados,
  ninguno lo supera (Ling, LFM2.5-8B, Qwen3.5-9B, 12B inviable). **No
  re-descargar ni re-medir**; no buscar más candidatos sin hipótesis nueva.
- **El benchmark de motores (22-12)**: b13605 es el por defecto. No
  re-compilar el master ni perseguir releases nuevos de llama.cpp.
- **La prueba corta del E4B (23-12)**: no cambiar el modelo por defecto (el
  fallo de `languages` en el harness es artefacto de la ref).
- **La limpieza del 23-12**: NO existen b11662, Ocak, KoboldCpp, Lemonade,
  Magnitude, fuente+build del master ni shaderc. No re-descargarlos salvo
  necesidad explícita.
- **La rotación de Workday (20-12)**: ventana 3 días, tope 17. No revertir
  ni subir el 17 sin `detalles_pedidos` medido.
- **El `.env` queda en IA local (21-12)**: `custom`/`8081`/`gemma4-e2b-qat`.
  No revertir a NVIDIA para el enriquecimiento (override solamente).
- **El auto-resolver del CV (19-12)**: no volver a preguntar huecos caso por
  caso.
- **La curación de taxonomía (19-12)**: si se cura de nuevo, re-analizar con
  `enrich requirements-source --apply` antes del backfill y del Paso 5.
- **La lección de la sonda (19-12)**: listado 200 ≠ detalle 200 — matizada
  el 25-12 (era urllib con score elevado); mantener la prudencia de probar
  UN sitio antes del grupo.
- **El lector de postulaciones por correo (17-12)**: no revertir.
- **El tope de refresco, la sonda y la cadencia (16-12)**:
  `MAX_DETALLES_POR_BARRIDO = 5`. No reintentar Workday el mismo día que
  da 429.
- **El plan de mejores puestos (16-12)**: no borrar.
- **Los 3 arreglos del barrido (14-12)**: no revertir.
- **La decisión de no migrar**: esquema 35 sin cambios; no abrir tablas
  nuevas sin caso medido.
- **La etapa `via` (13-12)**: externo obligatorio — hoy NVIDIA; Gemini sin
  cuota desde 21-12.
- **El pase re-enriqueció todo el corpus (21-12)**: la huella de estancados
  se invalida al cambiar modelo/base URL — NO es un bug.
- **El barrido del 12-12**: presupuesto de 429 validado; no revertir.
- **No paralelizar Workday**: sigue siendo una sola IP y el ritmo eleva el
  score. Ya está medido.
- **El compendio de conocimientos por título (11-12)**: NO se implementa.
- **P8 · el idioma (10-12)**: cerrado de punta a punta.
- **La regla del salario de relleno (10-12)**: `$1` no es un dato.
- **La regla C, capas 1-3 (08-12)**: implementadas y medidas.
- **Los embeddings NO se reinstalan (06-12)**: mapa de dominios, no juez.
- **Las firmas educativas** (24 en la BD; hoja canónica con 42): restaurar
  con `decision sign --file docs/PASO5_FIRMA_EDUCACION.json` si un
  `clean_run.py SI` las borra.
- **La firma de Amazon (06-12)**: `no_bloqueo` — caso de calibración.
- **ANE**: sesión en `data/usuario/sesiones/ane.json`; si caduca,
  `login_ane.py --mantener-abierto` y barrer de inmediato.
- **Ollama Cloud**: bloqueo de créditos (402). No volver a probar variantes.
- **El apagado remoto de la UI v2**: la seña en archivo es la única vía.
- **La limpieza de caché IA**: implementación única `caches.limpiar_ia`.
- **Las etiquetas «Elegible por equivalencia» / «No cumple título» /
  «Verificar con reclutador»** (04-12): descartadas, no reabrir.
