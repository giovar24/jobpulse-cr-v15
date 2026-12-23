# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-23 (búsqueda de mejora sobre el E2B: 2 MoE pequeños + Qwen3.5-9B
> + Gemma-4-12B → NINGUNO supera al E2B; el12B es inviable por VRAM; gran
> limpieza: borrados motores/modelos que ya no se usan)**. Antes
> 2026-12-22/23: benchmark de motores → **b13605** motor por defecto (~2,7×
> más rápido) + prueba E4B (solo mejora la vía, 2× más lento → no cambia;
> integrado en el instalador).

## Cómo retomar (próxima sesión)

1. **Workday: sondear PRIMERO, no barrer a ciegas.** Sonda:
   `.\.venv\Scripts\python.exe -X utf8 tools\sonda_workday_429.py`
   - **exit 0** = IP limpia → se puede barrer (con rotación: 17 tenants).
   - **exit 2** = hay 429 → **NO** reintentar ese día; re-sondar al día
     siguiente. **El 21-12 dio exit 2 (4/8 en 429)** → re-sondar antes de
     cualquier barrido (la sonda solo prueba el **LISTADO**: listado 200 ≠
     detalle 200; si hay que probar, probar **UN** sitio y parar ante
     `presupuesto agotado`).
   - **Nunca reintentar un sitio el mismo día que dio 429**. Cadencia:
     Workday **cada 2-3 días, nunca semanal**.
2. **SUBOBJETIVO (pedido del usuario 2026-12-21): encontrar una FÓRMULA que
   permita EVITAR los castigos de Workday**, de modo que el barrido de un
   tenant solo ocurra **cuando sea apropiado o necesario** — reemplazar el
   ensayo-y-error de «sondar → barrer → pagar 429» por una **regla de
   decisión previa al barrido** («¿procede barrer este tenant ahora?»). Tres
   pasos encadenados:
   1. **Causa medida** (qué dispara el 429): número de peticiones,
      tráfico/volumen de la IP, umbral por tenant, u otra cosa.
   2. **Fórmula**: con la causa, derivar **ventana/presupuesto** exacto
      (cuántos detalles/peticiones por tenant e IP, y cuánto de enfriamiento
      tras un 429) — hoy el tope 5 y la ventana 3 días son **conservadores y
      no medidos**, y la sonda solo muestrea el listado.
   3. **Gate de barrido**: aplicarla en el código para que **solo se barra
      cuando la fórmula diga que sí** (y si no, se aplazue solo, sin gastar
      una petición en averiguarlo).
    Hipótesis a discriminar (no asumir):
    - **Conteo de peticiones**: ¿el umbral es por cantidad de requests en
      ventana de tiempo? (172 detalles el 12-12, tope 5 desde el 16).
    - **Dos capas** (medido 2026-12-16: global por IP + umbral por tenant):
      confirmar cuál manda — mismo tenant desde 2 IPs / un solo tenant en
      ráfaga / varios en paralelo.
    - **Cabeceras del 429** (`Retry-After`, `X-RateLimit-*`): suelen declarar
      ventana y límite.
    - **Conteo vs. bytes**: ¿pesa el número de peticiones o el tamaño
      transferido (listado chico vs. detalle de 4-5k chars)?
    - Dato ya medido (21-12): **mix parcial 4 con 200 y 4 con 429 en la misma
      IP y al mismo tiempo** → el umbral por tenant es al menos parte de la
      causa.
    - Regla de seguridad: una hipótesis a la vez, un sitio, y parar ante
      `presupuesto agotado`. Resultado esperado: documentado en
      `docs/SCRAPING.md`.
3. **Primer barrido con rotación (cuando la IP deje de estar castigada)**:
   correr la etapa `scrape` («Procesar» o `run_full_flow.py`). Con la
   rotación solo toca **17** tenants por sesión — mirar `detalles_pedidos`
   en `pipeline etapas --json` para **ajustar el 17 con evidencia** (hoy es
   un valor inicial conservador).
4. **Suite**: **base verificada 2026-12-23: 1625 passed + 2740 subtests**
   (794 s; se tocó `instalacion_ia.py` para b13605 + E4B). **No se corrió
   en esta sesión** (solo docs + descargas, sin tocar código). Correrla solo
   si se toca código.
5. **Taxonomía**: curada el 2026-12-19 (cola quedó 2.145; hoy **2.191** por
   los requisitos nuevos del 21-12 — higiene, no mueve el Paso 5). Si se
   cura de nuevo: re-analizar con `enrich requirements-source --apply`
   **antes** del backfill y del Paso 5.
6. **Perfil · huecos**: **6 huecos de skill** (`devops`, `ocr`, `mulesoft`,
   `refrigeracion`, `capex`, `kyc`). Solo `devops` + `ocr` caen en
   `informatica`; `mulesoft` está en `ingenieria` → **vetado**. El
   auto-resolver del CV resuelve lo que el CV menciona; con el CV real
   resuelve **0** → los 6 son **genuinos** y exigen **dato real** del
   usuario. No preguntar por aviso.
7. **Postulaciones**: 10 señales reales guardadas, todas sin casar con el
   corpus (sin `job_id`): viven en la bitácora `postulacion_senal`.
   Mostrar señales huérfanas = mejora pendiente; afinar clasificación en
   español (los patrones están en inglés y `recruiter_contact` gana a
   `applied`).

## Dónde estamos (una línea)

**Corpus 1.152 avisos, TODO procesado (0 sin procesar)** por la corrida
vigente **`20261221_121149`** · **0 casos `educacion_no_confirmada`** ·
**IA local operativa con motor b13605 + modelo E2B canónico** (4 candidatos
de mejora probados hoy: ninguno lo supera) · **IP de Workday castigada**
(sonda 21-12: 4/8 en 429) → re-sondar antes de barrer.

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-21/22) |
|---|---|
| Avisos | **1.152** · barrido 2026-12-20 (`workday-intel`): 6 encontrados, 3 nuevos · **0 sin procesar** |
| Análisis | **1.152 evaluados** · **3.892 requisitos** · **4 sin `codigo_canonico`** (3 `matlab` + 1 licencia B, en cola) |
| IA (skills/idiomas) | **Pase completo local E2B 21-12** (2.822 s): 64 enriquecidos, **713 estancados** (huella invalidada por el cambio de modelo: comportamiento documentado, NO es bug) · skills **1.151/1.152** · languages **814** |
| **Dominios (regla C, capa 2)** | **2.245 filas** `job_dominio` · **9 avisos sin dominio** (antes 37; informativo, no bloquea) |
| **Corrida vigente Paso 5** | **`20261221_121149`**: **62 calificada** · 607 fuera_de_area · 224 revisar_a_mano (147 skill_faltante + 75 educacion_no_cumple + 2 idioma) · 151 datos_insuficientes · **69 descartada** · 39 sin_requisitos |
| `educacion_no_confirmada` | **0 abiertos** |
| Firmas de educación | **24 en la BD** · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **42 firmas** (18 del corpus viejo ya no aplican) |
| **Vía alternativa (IA)** | `job_match_via_ia` con **8 clasificaciones**: 6 con vía · 2 sin vía · **0 casos abiertos** tras el 21-12 |
| **Perfil** | **87 datos** · áreas `informatica` + `servicio_cliente` · **6 huecos de skill genuinos** |
| **Postulaciones** | **10 señales** en `postulacion_senal` · todas **sin casar** |
| BD | esquema **35** (36 tablas) · sin migración nueva |
| Cola taxonomía | **2.191** variantes sin concepto (NO es bug) |
| Nota de huecos críticos (035) | Tabla `job_nota_huecos` **0 filas** (bajo demanda) |
| Evidencia | `docs/PASO5_EVIDENCIA_2026-12-21.md` · `verificar_evidencia.py` **exit 0 (98 verificaciones)** · revisión: 0 casos |
| **Motor de inferencia** | **b13605** (por defecto desde 2026-12-22) · benchmark completo en `docs/IA_ENRIQUECIMIENTO.md` §Benchmark de motores |
| **Modelos en `D:\Models`** | **E2B canónico** (por defecto) · E4B (`--modelo e4b`) · **gemma-4-12B** (6,98 GB, **inviable aquí**: sin VRAM) · resto borrados hoy |

## Scraping: estado (2026-12-21)

- **21-12 · IP castigada**: sonda **4/8 en 429** (exit 2) → **NO se barrió**.
  Se trabajó lo que no depende de la red (Intel + IA local + docs). Dato
  útil para el subobjetivo: **mix parcial** (4 con 200 y 4 con 429 en la
  misma IP a la vez) → el umbral por tenant cuenta.
- **20-12 · ROTACIÓN DE WORKDAY (NO revertir)**: la etapa `scrape` reparte
  los 51 tenants en ~3 sesiones de **17** (`aplazado_ventana` /
  `aplazado_tope`, NO son errores). El **17 es inicial, NO medido**: se
  ajusta con `ResultadoSitio.detalles_pedidos` (en `pipeline_etapa`).
  Detalle: `docs/SCRAPING.md` («Rotación de sitios Workday»).
- **Lección 19-12 (NO revertir)**: la sonda NO garantiza el barrido (listado
  200 ≠ detalle 200).
- **16-12 (medido)**: el 429 tiene **dos capas** (global por IP + umbral por
  tenant). `MAX_DETALLES_POR_BARRIDO = 5`.
- **14-12**: los 3 arreglos del barrido (reapertura CDP + reintento único,
  pasada de recuperación, omisión de detalle conocido) **implementados,
  con tests; no revertir**.

## IA: configuración vigente (2026-12-23)

- **Motor por defecto = llama.cpp b13605** (decidido el 2026-12-22 tras el
  benchmark de motores): `D:\llama-b13605-bin-win-vulkan-x64\llama-server.exe`
  fijado en **`.env` (`IA_LLAMA_SERVER`)** y en
  **`instalacion_ia.LLAMA_RELEASE_DEFECTO` / `LLAMA_SERVER_DEFECTO`**.
  **b11662 YA NO EXISTE** (borrado en la limpieza del 23-12): el rollback
  sería re-descargarlo desde GitHub releases.
- **Modelo canónico = E2B QAT (3,44 GiB)** en
  `D:\Models\gemma-4-E2B-it-qat-UD-Q4_K_XL` — **confirmado otra vez el
  23-12: 4 candidatos de mejora lo superaron en 0 de 3 tareas**.
- **E4B integrado en el instalador**: `instalar_modelo_ia.py --modelo e4b`
  (SHA256 fijados) → `D:\Models\gemma-4-E4B-it-qat-UD-Q4_K_XL\`. Solo
  mejora la vía (6,5/8 vs 4/8), 2× más lento → no es el por defecto.
- **gemma-4-12B QAT q4_0 (6,98 GB)**: descargado como parámetro de
  referencia, **INViable en esta máquina** (medido: `ErrorOutOfDeviceMemory`
  con `--gpu-layers` 24/16/12/8; la iGPU de 7,7 GB no lo admite ni
  parcialmente). Para usarlo haría falta otra GPU. Detalle:
  `IA_ENRIQUECIMIENTO.md` §«Candidatos de calidad».
- **`.env`**: `IA_PROVEEDOR=custom` · `IA_BASE_URL=http://127.0.0.1:8081/v1`
  · `IA_MODEL=gemma4-e2b-qat` · `IA_API_KEY=local` · `IA_LLAMA_SERVER=` b13605
  · `NVIDIA_API_KEY=…` **separada** (no pisa la local) · bloque NVIDIA `IA_*`
  comentado.
- **Regla de asignación (decidida 2026-12-21, ver
  `docs/IA_ENRIQUECIMIENTO.md` §«Asignación de tareas»)**: **local por
  defecto** (enriquecimiento masivo, dominios); **externa con API key solo
  cuando el problema pide razonamiento más avanzado** — **no es un reparto
  rígido: el mismo problema puede ir por una u otra**; se escala al externo
  solo con una **medición** que muestre que el local se queda corto.
- **Vía alternativa = externo obligatorio** (E2B 12/18 vs 18/18): hoy se usa
  **NVIDIA nemotron** (`run_via_alternativa.py --proveedor nvidia --modelo
  nvidia/nemotron-3.5-super-vl-120b-a12b --confirmar-externo`); **Gemini sin
  cuota desde 2026-12-21**.

## Pendientes en orden

1. **Workday · re-sondar y barrer con rotación** (§Cómo retomar 1 y 3).
2. **Subobjetivo · fórmula anti-castigo** (§Cómo retomar 2): causa →
   presupuesto → gate de barrido, documentado en `docs/SCRAPING.md`.
3. **Perfil · cerrar los 6 huecos genuinos con dato real** (sin preguntar
   caso por caso).
4. **P9 · punto ciego de `avisos_con_campos_sin_integrar`** (latente, 0
   activos): robustez, no corrección.
5. **El truncado de 2000 chars es sistémico**: skills y los demás campos sin
   su `contexto_*` (salario e idioma ya lo tienen).
6. **Dominios · 9 avisos sin dominio** (refinamiento opcional).
7. **Postulaciones · señales huérfanas + clasificación en español**.
8. **Regla C · matching holístico** (pendiente de implementar,
   `docs/PLAN_MEJORAS.md` §6.4).

## Última sesión — qué se hizo y por qué (2026-12-23: búsqueda de mejora sobre el E2B + gran limpieza)

> Objetivo del usuario: encontrar un modelo **igual o mejor que el E2B en
> calidad** («los Gemma 4 son el parámetro»), primero con 2 MoE pequeños
> (Ling-3.0-tiny, LFM2.5-8B-A1B) y luego con los candidatos densos más
> capaces que caben (Qwen3.5-9B, Gemma-4-12B). Cierre: commit + push.

| Se hizo | Por qué |
|---|---|
| **Investigación en HF** (API por autor/búsqueda; tamaños por HEAD) | Verificar versiones reales: Ling **no tiene tiny en 3.1/3.2** (solo 124B) → `3.0-tiny` es la última; el GGUF oficial del LFM2.5-8B-A1B existe; de los demás pequeños (Inkling-2-Mini 16,8 GB, flint, Qwen3.8-Flash, Muse-Glimmer) **ninguno cabía**. |
| **Prueba de 2 MoE** (Q4, b13605, 2 corridas c/u, harness 15-12): **Ling 4,5/8 vía · 16/28 enr · 0/4 dom** (2,6-4,5× más lento que E2B) · **LFM2.5-8B-A1B 2,5/8 · 5/28 · 0/4 con vacíos** (~19× más lento, ~25.400 tokens de salida) | La hipótesis MoE (1B activos = rápido) **no se materializó** en este hardware. Ambos peores que E2B y más lentos → descartados. |
| **Prueba de calidad**: **Qwen3.5-9B Q4** → **2/8 vía · 18/28 enr · 0/4 dom** (3,7-9× más lento) | Peor que E2B en las 3 tareas → **descartado y borrado** (regla: «igual o mejor → conservar»). |
| **Gemma-4-12B QAT q4_0 (6,98 GB): INViable** — `ErrorOutOfDeviceMemory` con `--gpu-layers` 24/16/12/8 (incluso para un buffer de 178 KB) pese a 11,4 GB de RAM libres | El tope es de **VRAM**, no de RAM: la iGPU de 7,7 GB compartidos no admite el modelo ni parcialmente. Medido y **suspendido a pedido del usuario**. Trampa: el health check dio falso positivo y unas corridas corrieron contra un servidor muerto → su `0/28` es artefacto, no calidad. GGUF conservado (regla Gemma 4). |
| **Gran limpieza (~13 GB)**: borrados Ling + LFM + Qwen3.5-9B · motores b11662, Ocak, KoboldCpp, **Lemonade (¡con proceso vivo!)**, Magnitude, fuente+build del master, shaderc, scripts/logs de Imperial | Pedido del usuario: «elimina los motores/modelos que no usaremos; conserva solo los Gemma 4». **Queda UN motor** (b13605) y **3 Gemma 4** (E2B · E4B · 12B). |
| **Docs**: §Candidatos de calidad + §MoE en `IA_ENRIQUECIMIENTO.md` + reescritura de este ESTADO | Los porqués medidos viven en el doc de IA. |
| **Suite NO corrida** (no se tocó código) | La verificación del repo es la suite, pero solo aplica a cambios de código. |

## Sesión anterior — qué se hizo y por qué (2026-12-22/23: benchmark de motores → b13605 + prueba E4B)

> Objetivo del usuario: comparar motores de inferencia locales contra la línea
> base llama.cpp b11662 en el hardware real (Ryzen 3 PRO 4350G + iGPU Radeon
> Vulkan, 16 GB, sin NVIDIA) y, con pruebas exhaustivas, quedarse con los
> mejores.

| Se hizo | Por qué |
|---|---|
| **Benchmark de 8 candidatos** (1 corrida c/u, mismo GGUF canónico, mismos flags de `ia_servidor.comando_llama()`, harness `bench_motores.py` con `JOBPULSE_IA_CACHE` aislado) | Medir en el hardware real, no en papers. Solo **b13605** y el **master `e251ff1`** sobrevivieron al tamiz. |
| **Descartados con causa medida**: KoboldCpp 1.127 (muestreo desalineado: el cliente solo manda `temperature=0.1`; dom 1/4) · Lemonade 2026.51.5 (envoltorio de b12973 sin draft MTP: 4× más lento, 0/4 dom) · Ocak 0.15.0 (falta `blk.15.attn_k_norm.weight`) · Imperial 0.1.0 (sin `gemma4`) · Magnitude (livelock Windows+Vulkan) | Ninguno externo supera a llama.cpp; cada descarte tiene su evidencia reproducible (tabla en `IA_ENRIQUECIMIENTO.md` §Benchmark de motores). |
| **Exhaustiva: 3 corridas × 2 mejores motores** | **b13605 = 4,00/8 vía · 22,67/28 enr · 3,00/4 dom**; master empatado. Ambos **~2,7× más rápidos** que b11662 con calidad equivalente. |
| **Build nativo del master (`GGML_NATIVE=ON`+LTO) → empatado** | El cálculo va a la iGPU y los oficiales ya eligen AVX2: compilar a mano no aporta. **No repetir.** |
| **Motor por defecto cambiado a b13605** (`.env` + `instalacion_ia.py`) | Misma calidad, 2,7× velocidad. (b11662 quedó como rollback hasta la limpieza del 23-12.) |
| **Prueba corta del E4B** (2 corridas sobre b13605) | **vía 6,5/8 vs 4/8 (SÍ gana)**, pero **enr 17 vs 22,67**, **dom 1 vs 3** y **2× más lento** → no cambia el modelo por defecto (la vía es externa obligatoria). Artefacto: `languages` falla igual en E2B y E4B (ref con acento vs código sin acento). |
| **E4B integrado en el instalador** (`--modelo e4b` + `--check`, SHA256, 4 tests) + links de fuentes | Pedido del usuario. Verificado: exit 0 con integridad SHA256 completa. |
| **Suite completa**: **1625 passed + 2740 subtests** en 794 s | Regla: suite solo al tocar código. |

## Qué NO rehacer (ya está completo)

- **La búsqueda de mejora sobre el E2B (2026-12-23)**: **4 candidatos
  probados, ninguno supera al E2B** — Ling-3.0-tiny (16/28, 0/4),
  LFM2.5-8B-A1B (5/28, 0/4, ~19× más lento), Qwen3.5-9B (18/28, 0/4) y
  Gemma-4-12B (**inviable por VRAM**, medido). **No re-descargar ni re-medir
  ninguno**. Los GGUF de Ling/LFM/Qwen ya se **borraron**; el del 12B
  (6,98 GB) queda en `D:\Models\gemma-4-12B-it-qat-q4_0\` por la regla de
  conservar los Gemma 4 (si se quisiera liberar espacio, es borrarlo). Tablas:
  `IA_ENRIQUECIMIENTO.md` §«Prueba corta: dos MoE pequeños» y §«Candidatos
  de calidad». **No buscar más candidatos sin una hipótesis nueva**.
- **La limpieza del 2026-12-23**: ya **NO existen** b11662 (rollback),
  Ocak, KoboldCpp, Lemonade, Magnitude, la fuente+build del master ni
  shaderc. **No re-descargarlos** salvo que se necesiten explícitamente
  (b11662 se re-descargaría de GitHub releases; el build del master ya se
  probó que no aporta).
- **El benchmark de motores (2026-12-22)**: **b13605 es el motor por
  defecto**; la exhaustiva cerró la pregunta. **No re-compilar el master**
  ni re-abrir los motores descartados. **No perseguir releases nuevos de
  llama.cpp** (cada día sale uno; b13605 ya es el medido y ganador).
- **La prueba corta del E4B (2026-12-23)**: **no cambiar el modelo por
  defecto**. El fallo de `languages` en el harness es **artefacto de la ref**
  (afecta igual a E2B y E4B): no «arreglar» el modelo por eso.
- **El benchmark de modelos locales (2026-12-15)**: **el E2B canónico sigue
  ganando**; no re-descargar los GGUFs de `D:\Models\bench_ia`.
- **La rotación de Workday (2026-12-20)**: ventana 3 días, tope 17.
  **No revertir** ni subir el 17 sin `detalles_pedidos` medido.
- **La IA local reinstalada (2026-12-21)**: modelo QAT en `D:\Models\…` y
  `llama-server.exe` de **b13605** en `D:\llama-b13605-bin-win-vulkan-x64\`.
- **El `.env` queda en IA LOCAL (2026-12-21)**: `custom`/`8081`/`gemma4-e2b-qat`.
  **No revertir a NVIDIA para el enriquecimiento**: la externa entra **por
  override** (`--proveedor`) y solo donde el local se queda corto.
- **El auto-resolver del CV (2026-12-19)**: implementado con tests.
  **No preguntar caso por caso** por los huecos del perfil.
- **La curación de taxonomía (2026-12-19)**: si se cura de nuevo,
  re-analizar con `enrich requirements-source --apply` antes del backfill.
- **La lección de la sonda (2026-12-19)**: la sonda NO garantiza el barrido.
- **El lector de postulaciones por correo (2026-12-17)**: no revertir.
- **El tope de refresco, la sonda y la cadencia (2026-12-16)**:
  `MAX_DETALLES_POR_BARRIDO = 5`. No reintentar Workday el mismo día.
- **El plan de mejores puestos (2026-12-16)**: no borrar.
- **Los 3 arreglos del barrido (2026-12-14)**: no revertir.
- **La decisión de no migrar**: esquema 35 sin cambios; no abrir tablas
  nuevas sin un caso medido.
- **La etapa `via` (2026-12-13)**: **externo obligatorio** — hoy NVIDIA
  (`NVIDIA_API_KEY`); Gemini sin cuota desde 2026-12-21.
- **El pase re-enriqueció todo el corpus (2026-12-21)**: la huella de
  estancados se invalida al cambiar modelo/base URL — NO es un bug.
- **El barrido del 2026-12-12**: presupuesto de 429 validado; no revertir.
- **No paralelizar Workday**: el 429 es por IP. Ya está medido.
- **El compendio de conocimientos por título (2026-12-11)**: NO se implementa.
- **P8 · el idioma (2026-12-10)**: cerrado de punta a punta.
- **La regla del salario de relleno (2026-12-10)**: `$1` no es un dato.
- **La regla C, capas 1-3 (2026-12-08)**: implementadas y medidas.
- **Los embeddings NO se reinstalan** (2026-12-06): mapa de dominios, no juez.
- **Las firmas educativas** (24 en la BD; hoja canónica con 42): restaurar
  con `decision sign --file docs/PASO5_FIRMA_EDUCACION.json` si un
  `clean_run.py SI` las borra.
- **La firma de Amazon (2026-12-06)**: `no_bloqueo` — caso de calibración.
- **ANE**: sesión en `data/usuario/sesiones/ane.json`; si caduca,
  `login_ane.py --mantener-abierto` y barrer de inmediato.
- **Ollama Cloud**: bloqueo de créditos (402). No volver a probar variantes.
- **El apagado remoto de la UI v2**: la seña en archivo es la única vía.
- **La limpieza de caché IA**: implementación única `caches.limpiar_ia`.
- **Las etiquetas «Elegible por equivalencia» / «No cumple título» /
  «Verificar con reclutador»** (descartadas 2026-12-04): no reabrir.
