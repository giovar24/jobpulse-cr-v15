# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-23 (prueba de 2 MoE pequeños: Ling-3.0-tiny y LFM2.5-8B-A1B →
> ninguno compensa: más lentos que el E2B y peores en enr/dom; E2B sigue
> siendo el modelo por defecto)**. Antes 2026-12-22/23: benchmark de motores
> → **b13605** motor por defecto (~2,7× más rápido) + prueba E4B (solo mejora
> la vía, 2× más lento → no cambia; integrado en el instalador).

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
   hoy** (2026-12-23 tarde: solo docs y descarga de modelos, sin tocar
   código). Correrla solo si se toca código.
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
**IA local operativa con el motor b13605 y el modelo E2B canónico** (los dos
MoE recientes probados hoy quedaron descartados con medida) · **IP de Workday
castigada** (sonda 21-12: 4/8 en 429) → re-sondar antes de barrer.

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
| **Modelos candidatos** | E2B canónico (por defecto) · E4B (`--modelo e4b`) · **Ling-3.0-tiny y LFM2.5-8B-A1B descartados hoy** (10,5 GB en `D:\Models`, ver §Qué NO rehacer) |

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
  **`instalacion_ia.LLAMA_RELEASE_DEFECTO` / `LLAMA_SERVER_DEFECTO`** (el
  instalador baja `llama-b13605-bin-win-vulkan-x64.zip`, URL verificada
  HTTP 200). **b11662 queda instalado** en
  `D:\llama-b11662-bin-win-vulkan-x64\` por si hay que volver.
- **Modelo canónico sin cambios**: QAT (3,44 GiB) en
  `D:\Models\gemma-4-E2B-it-qat-UD-Q4_K_XL` (mismo GGUF en todos los
  benchmarks).
- **E4B integrado en el instalador** (2026-12-23):
  `python instalar_modelo_ia.py --modelo e4b [--check|--solo-modelo]` lo
  descarga (4,02 GB + mmproj + MTP, SHA256 fijados) a
  `D:\Models\gemma-4-E4B-it-qat-UD-Q4_K_XL\`. **No es el modelo por
  defecto**: solo mejora la vía (6,5/8 vs 4/8) pero va 2× más lento y peor
  en enr/dom → `docs/IA_ENRIQUECIMIENTO.md` §«Prueba corta E4B».
- **Dos MoE pequeños descartados** (2026-12-23, ver §Qué NO rehacer):
  Ling-3.0-tiny Q4_K_XL y LFM2.5-8B-A1B Q4_K_M quedaron en
  `D:\Models\` (10,5 GB) — **no integrados en el instalador** (no superaron).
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
  cuota desde 2026-12-21**. En la corrida del 21-12 no hizo falta: **0 casos
  abiertos**.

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

## Última sesión — qué se hizo y por qué (2026-12-23: prueba de 2 MoE pequeños)

> Objetivo del usuario: probar **Ling 3 Tiny** (su versión más reciente) y
> **LFM2.5 8B A1B** —dos modelos **MoE** (la hipótesis: activar ~1B de
> parámetros por token debería hacerlos mucho más rápidos)— y revisar si hay
> otros modelos pequeños/más recientes que valgan la pena. Cierre: commit +
> push.

| Se hizo | Por qué |
|---|---|
| **Investigación en Hugging Face** (API: `InclusionAI`/`LiquidAI`/`unsloth`, búsquedas por nombre) | Verificar **versiones reales**: en Ling **no hay tiny en 3.1/3.2** (solo flash/air de 124B) → `Ling-3.0-tiny` es la última pequeña; `LiquidAI/LFM2.5-8B-A1B-GGUF` es el oficial. Otros candidatos pequeños revisados **no caben** (Inkling-2-Mini 16,8 GB; flint-v1.1, Qwen3.8-Flash-Next, Muse-Glimmer-1.5-30B grandes). |
| **Descargados 2 GGUF Q4** (`bloomer010/Ling-3.0-tiny-GGUF` Q4_K_XL **5,34 GB**; `LiquidAI/LFM2.5-8B-A1B-GGUF` Q4_K_M **5,16 GB**) a `D:\Models\` | Pedido del usuario («ambos en Q4»). Arquitectura del Ling `BailingMoeV3` → **soportada** por b13605 (verificada en el fuente). |
| **Prueba con metodología 15-12**: motor b13605, flags canónicos, harness `bench_motores.py`, **2 corridas c/u** (puertos 8087/8088, caché aislada por corrida) | Medir en el mismo banco que E2B/E4B para poder comparar. |
| **Resultado: Ling 4,5/8 vía · 16/28 enr · 0/4 dom a 33,9 s/aviso · 42,1 s/job** (vs E2B 4,0 · 22,67 · 3,0 a 9,6 s · 9,3 s) | Peor en enr/dom y **2,6-4,5× más lento** que el E2B: la velocidad MoE no aparece. Solo en vía queda apenas por encima (4,5 vs 4,0). |
| **Resultado: LFM2.5-8B-A1B 2,5/8 vía · 5/28 enr · 0/4 dom con vacíos a 82,8 s/aviso · 178,2 s/job** (≈19× más lento que E2B) | Desastroso: emite **~25.400 tokens de salida** por corrida (vs ~1.800 del Ling) → verbosidad/bucle; los «8B con 1B activos» no se traducen en velocidad ni calidad. **Descartado.** |
| **Veredicto: NO cambia el modelo por defecto** (sigue E2B; E4B como opción) | Ninguno de los dos compensa. Tabla completa en `docs/IA_ENRIQUECIMIENTO.md` §«Prueba corta: dos MoE pequeños». |
| **Docs**: nueva sección en `IA_ENRIQUECIMIENTO.md` + reescritura de este ESTADO | Los porqués medidos viven en el doc de IA. |
| **Suite NO corrida** (no se tocó código: solo docs + descarga de modelos) | La verificación del repo es la suite, pero solo aplica a cambios de código. |

## Sesión anterior — qué se hizo y por qué (2026-12-22/23: benchmark de motores → b13605 + prueba E4B)

> Objetivo del usuario: comparar motores de inferencia locales contra la línea
> base llama.cpp b11662 en el hardware real (Ryzen 3 PRO 4350G + iGPU Radeon
> Vulkan, 16 GB, sin NVIDIA) y, con pruebas exhaustivas, quedarse con los
> mejores.

| Se hizo | Por qué |
|---|---|
| **Benchmark de 8 candidatos** (1 corrida c/u, mismo GGUF canónico, mismos flags de `ia_servidor.comando_llama()`, harness `bench_motores.py` con `JOBPULSE_IA_CACHE` aislado) | Medir en el hardware real, no en papers. Solo **b13605** y el **master `e251ff1`** sobrevivieron al tamiz. |
| **Descartados con causa medida**: KoboldCpp 1.127 (muestreo desalineado: el cliente solo manda `temperature=0.1`; dom 1/4) · Lemonade 2026.51.5 (envoltorio de b12973 sin draft MTP: 4× más lento, 0/4 dom) · Ocak 0.15.0 (falta `blk.15.attn_k_norm.weight`; detección de VRAM falla) · Imperial 0.1.0 (compilado en Vulkan sin admin, ve la iGPU, pero rechaza `gemma4`) · Magnitude (livelock Windows+Vulkan) | Ninguno externo supera a llama.cpp; cada descarte tiene su evidencia reproducible (tabla en `IA_ENRIQUECIMIENTO.md` §Benchmark de motores). |
| **Exhaustiva: 3 corridas × 2 mejores motores** (un servidor a la vez, puertos 8083/8084, caché aislada por corrida) | Evitar el ruido de la corrida 1 (frío) y de variación entre builds. Resultado: **b13605 = 4,00/8 vía · 22,67/28 enr · 3,00/4 dom**; master empatado. Ambos **~2,7× más rápidos** que b11662 (9,6 vs 25,8 s/aviso vía; 9,3 vs 28,0 s/job enr; 7,6 vs 16,2 s/aviso dom) con calidad equivalente. |
| **Build nativo del master (`GGML_NATIVE=ON`+LTO) → empatado con los oficiales** | El cálculo va a la iGPU y los oficiales ya eligen AVX2 al arrancar (`GGML_CPU_ALL_VARIANTS=ON`): compilar a mano no aporta. **No repetir.** |
| **Motor por defecto cambiado a b13605** (`.env` + `instalacion_ia.py`; URL del zip verificada 200) | Decisión del usuario con la evidencia de la exhaustiva: misma calidad, 2,7× velocidad. b11662 queda en `D:\` como rollback. |
| **Infra de builds sin Vulkan SDK ni admin** (documentada): `glslc` compilado desde shaderc + import-lib `vulkan-1.lib` generado de `System32\vulkan-1.dll` | Permite compilar llama.cpp/Imperial en esta máquina sin privilegios. Trampa: CMake espera `Vulkan_GLSLC_EXECUTABLE`. |
| **Prueba corta del E4B** (2 corridas sobre b13605, mismos flags/harness; GGUF a `D:\Models\gemma-4-E4B-…`) | Pedido del usuario: ¿más coherencia/exactitud con el modelo más grande y cuánto cuesta? Resultado: **vía 6,5/8 vs 4/8 (SÍ gana)**, pero **enr 17 vs 22,67** y **dom 1 vs 3**, y **2× más lento** → **no cambia el modelo por defecto** (la vía es externa obligatoria). Artefacto medido: `languages` falla igual en E2B y E4B (ref con acento vs código sin acento) → no cuenta. |
| **E4B integrado en el instalador** (`--modelo e4b` + `--check`, SHA256 fijados, env `IA_MODEL_DIR_E4B`, 4 tests nuevos) + **links de fuentes** (Unsloth y llama.cpp) | Pedido del usuario: que sirva para instalar modelos cuando haga falta. Verificado: `--check --modelo e4b` → exit 0 con integridad SHA256 completa. |
| **Suite completa corrida** (se tocó `instalacion_ia.py`): **1625 passed + 2740 subtests** en 794 s | Regla: suite solo al tocar código. |

## Qué NO rehacer (ya está completo)

- **La prueba de los 2 MoE (2026-12-23)**: **Ling-3.0-tiny** y
  **LFM2.5-8B-A1B** quedaron **descartados con medida** (más lentos que el
  E2B —2,6-4,5× y ~19×— y peores en enr/dom; el LFM además con respuestas
  vacías). **No re-descargar ni re-medir**; los GGUF (10,5 GB) siguen en
  `D:\Models\Ling-3.0-tiny-Q4_K_XL\` y `D:\Models\LFM2.5-8B-A1B-Q4_K_M\`
  por si acaso, y **NO** se integraron en el instalador. **No buscar más
  MoE pequeños** sin una hipótesis nueva (ya se revisó lo que había: los
  demás no caben en 16 GB). Detalle: `IA_ENRIQUECIMIENTO.md` §«Prueba
  corta: dos MoE pequeños».
- **El benchmark de motores (2026-12-22)**: **b13605 es el motor por defecto**
  (`.env` + `instalacion_ia`); la exhaustiva (3 corridas × 2 motores) cerró la
  pregunta. **No re-descargar ni re-medir** los motores candidatos, **no
  re-compilar el master** (empata: el cálculo va a la iGPU) y **no re-abrir
  Magnitude/Ocak/Imperial/Lemonade/KoboldCpp** (cada uno descartado con causa
  medida). Tablas y trampas: `docs/IA_ENRIQUECIMIENTO.md` §Benchmark de
  motores. b11662 queda en `D:\` solo como rollback. **No perseguir
  releases nuevos de llama.cpp** (cada día sale uno; b13605 ya es el
  medido y ganador).
- **La prueba corta del E4B (2026-12-23)**: **no cambiar el modelo por
  defecto** — el E4B solo mejora la vía (6,5/8 vs 4/8) y esa tarea es
  **externa obligatoria**; va 2× más lento y peor en enr/dom. **No re-medir
  ni re-descargar** el E4B (está en `D:\Models\gemma-4-E4B-…`, para uso
  puntual con el mismo `llama-server.exe`). El fallo de `languages` en el
  harness es **artefacto de la ref** (afecta igual a E2B y E4B): no «arreglar»
  el modelo por eso. Detalle: `IA_ENRIQUECIMIENTO.md` §«Prueba corta E4B».
- **El benchmark de modelos locales (2026-12-15)**: **el E2B canónico sigue
  ganando; no cambiar el modelo por defecto** ni re-descargar los GGUFs de
  `D:\Models\bench_ia`.
- **La rotación de Workday (2026-12-20)**: `_aplicar_rotacion`, ventana 3
  días, tope 17, `ultima_ejecucion_sitio` y `detalles_pedidos` están
  implementados con tests y documentados. **No revertir**. **No subir el 17
  para «acabar más rápido»** (eso vuelve a disparar el 429): ajustarlo solo
  con `detalles_pedidos` medido en `pipeline_etapa`.
- **La IA local reinstalada (2026-12-21; rutas actualizadas 2026-12-22)**:
  modelo QAT en `D:\Models\…` y `llama-server.exe` de **b13605** en
  `D:\llama-b13605-bin-win-vulkan-x64\` (vía `IA_LLAMA_SERVER` en `.env`).
  **No volver a descargar** ni extraer en la raíz de `D:\`; el instalador ya
  apunta a b13605.
- **El `.env` queda en IA LOCAL (2026-12-21)**: `custom`/`8081`/`gemma4-e2b-qat`.
  **No revertir a NVIDIA para el enriquecimiento**: la externa entra **por
  override** (`--proveedor`) y solo para tareas donde el local se queda
  corto (medición, no preferencia). Regla completa:
  `docs/IA_ENRIQUECIMIENTO.md` §«Asignación de tareas».
- **El auto-resolver del CV (2026-12-19)**: implementado con tests.
  **No preguntar caso por caso** por los huecos del perfil. **No revertir**.
- **La curación de taxonomía (2026-12-19)**: si se cura de nuevo, re-analizar
  con `enrich requirements-source --apply` **antes** del backfill y del
  Paso 5. Nunca insertar conceptos por SQL.
- **La lección de la sonda (2026-12-19)**: **la sonda NO garantiza el
  barrido** (listado 200 ≠ detalle 200).
- **El lector de postulaciones por correo + su UI de configuración
  (2026-12-17)**: filtro de ruido, `X-GM-RAW`, keyring. **No revertir**.
- **El tope de refresco, la sonda y la cadencia (2026-12-16)**:
  `MAX_DETALLES_POR_BARRIDO = 5`. **No revertir** ni subir el tope.
  **No reintentar Workday el mismo día** de un 429.
- **El plan de mejores puestos (2026-12-16)**: restaurado. **No borrar**
  `docs/PLAN_MEJORES_PUESTOS.md`.
- **Los 3 arreglos del barrido (2026-12-14)**: reapertura CDP + reintento
  único, pasada de recuperación, omisión del detalle de Workday. **No
  revertir** ni reintentar 429.
- **La decisión de no migrar**: arreglos apoyados en tablas existentes. No
  reabrir tablas/columnas nuevas sin un caso medido.
- **La etapa `via` (2026-12-13)**: implementada con tests. **Externo
  obligatorio** (E2B 12/18): hoy **NVIDIA** (`NVIDIA_API_KEY`); Gemini 18/18
  pero **sin cuota desde 2026-12-21**.
- **El pase re-enriqueció todo el corpus (2026-12-21)**: la huella de
  estancados se invalida al cambiar modelo/base URL — comportamiento
  documentado, NO un bug. La corrida siguiente vuelve a ser incremental
  (huella ya re-escrita: **713 estancados** anclados al texto).
- **El barrido del 2026-12-12**: presupuesto de 429 y cortacircuitos
  validados. **No revertir** el reintento por URL, el ritmo de 8 s, la
  pausa de 15 s ni el presupuesto de 120 s.
- **No paralelizar Workday ni buscar una «petición única»**: el 429 es por
  IP y cada tenant es un host distinto. Ya está medido.
- **El compendio de conocimientos por título (2026-12-11)**: **NO se
  implementa**. Reabrirlo solo con un disparador medido.
- **P8 · el idioma (2026-12-10)**: cerrado de punta a punta.
- **La regla del salario de relleno (2026-12-10)**:
  `salario.es_salario_de_relleno`. **`$1` no es un dato.**
- **La regla C, capas 1-3 (2026-12-08)**: implementadas y medidas. **La capa
  holística sigue pendiente** (§Pendientes 8).
- **Los embeddings NO se reinstalan** (2026-12-06): mapa de dominios, no juez.
- **Las firmas educativas** (24 en la BD; hoja canónica con 42): si un
  `clean_run.py SI` borra `job_match_decision`, restaurar con
  `decision sign --file docs/PASO5_FIRMA_EDUCACION.json`.
- **La firma de Amazon (2026-12-06)**: `no_bloqueo` — caso de calibración.
- **ANE**: sesión guardada en `data/usuario/sesiones/ane.json`; si caduca,
  `login_ane.py --mantener-abierto` y barrer de inmediato.
- **La investigación de Ollama Cloud**: el bloqueo es de **créditos** (402).
  No volver a probar variantes.
- **El apagado remoto de la UI v2** (`ui_apagado.py` + `ui status`/`ui stop`):
  la seña en archivo es la única vía ordenada en Windows.
- **La limpieza de caché IA**: implementación única `caches.limpiar_ia`.
- **Las etiquetas «Elegible por equivalencia» / «No cumple título» /
  «Verificar con reclutador»** (descartadas 2026-12-04): no reabrir.
