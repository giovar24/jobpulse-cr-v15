# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-21 (los 3 avisos Intel procesados de punta a punta con IA local
> reinstalada; corrida vigente `20261221_121149`; .env en IA local; subobjetivo
> Workday: fórmula anti-castigo; IP Workday castigada HOY: NO barrer)**.

## Cómo retomar (próxima sesión)

1. **Workday: sondear PRIMERO, no barrer a ciegas.** Sonda:
   `.\.venv\Scripts\python.exe -X utf8 tools\sonda_workday_429.py`
   - **exit 0** = IP limpia → se puede barrer (con rotación: 17 tenants).
   - **exit 2** = hay 429 → **NO** reintentar ese día; re-sondar al día
     siguiente. **El 21-12 dio exit 2 (4/8 en 429)** → esperar.
   - La sonda solo prueba el **LISTADO** (listado 200 ≠ detalle 200): si hay
     que probar, probar **UN** sitio y parar ante `presupuesto agotado`.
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
4. **Suite**: **no corrió el 21-12 porque NO se tocó código** (solo docs,
   `.env` y corridas de datos). Base verificada **1620 passed + 2740
   subtests** (2026-12-20). Correrla solo si se toca código.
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
**IA local reinstalada y operativa** (el `.env` quedó apuntando al E2B; la
externa es por override) · **IP de Workday castigada** (sonda 21-12: 4/8 en
429) → re-sondar antes de barrer.

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-21) |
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

## IA: configuración vigente (2026-12-22)

- **Local reinstalada y operativa**: modelo QAT (3,44 GiB) en
  `D:\Models\gemma-4-E2B-it-qat-UD-Q4_K_XL` y `llama-server.exe` en
  **`D:\llama-b11662-bin-win-vulkan-x64\llama-server.exe`** (ruta canónica
  del instalador). El 2026-12-22 se **reubicó** el build que había quedado
  suelto en la raíz de `D:\` (52 archivos movidos a esa carpeta) y el `.env`
  vuelve a fijar la ruta canónica con `IA_LLAMA_SERVER`. Verificación:
  `instalar_modelo_ia.py --check` → **exit 0** + prueba de humo (arranque,
  `/health`, respuesta y apagado) OK.
- **`.env`**: `IA_PROVEEDOR=custom` · `IA_BASE_URL=http://127.0.0.1:8081/v1`
  · `IA_MODEL=gemma4-e2b-qat` · `IA_API_KEY=local` · `NVIDIA_API_KEY=…`
  **separada** (no pisa la local) · bloque NVIDIA `IA_*` comentado.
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
3. **Suite completa** solo si se toca código (base **1620 + 2740**,
   2026-12-20).
4. **Perfil · cerrar los 6 huecos genuinos con dato real** (sin preguntar
   caso por caso).
5. **P9 · punto ciego de `avisos_con_campos_sin_integrar`** (latente, 0
   activos): robustez, no corrección.
6. **El truncado de 2000 chars es sistémico**: skills y los demás campos sin
   su `contexto_*` (salario e idioma ya lo tienen).
7. **Dominios · 9 avisos sin dominio** (refinamiento opcional).
8. **Postulaciones · señales huérfanas + clasificación en español**.
9. **Regla C · matching holístico** (pendiente de implementar,
   `docs/PLAN_MEJORAS.md` §6.4).

## Última sesión — qué se hizo y por qué (2026-12-21: Intel de punta a punta + IA local reinstalada + regla de asignación IA)

> Objetivo del usuario: avanzar **sin barrido completo** (la IP de Workday
> estaba castigada) y cambiar el enriquecimiento a la **IA local**. Cierre:
> commit + push.

| Se hizo | Por qué |
|---|---|
| **Procesados los 3 avisos Intel de punta a punta** (punto 1 del ESTADO anterior): `analisis` 3/3 → `ia` → re-análisis (6 avisos) → `requirements-source` (1.971 reqs) → backfill (4 sin código, conocido) → dominios (31 guardados) → **Paso 5 corrida `20261221_121149`** → `via` (0 casos) → evidencia **exit 0** | Era el pendiente caliente. Estados: `JR0290000` y `JR0289754` → `revisar_a_mano/educacion_no_cumple` (hueco, no bloqueo); `JR0289558` → `fuera_de_area`. |
| **Reinstalada la IA local** con el instalador idempotente (modelo 3,44 GiB + llama.cpp Vulkan) | La máquina ya NO la tenía (`D:\Models` no existía; el `.env` apuntaba a NVIDIA). Trampa: el zip extrajo `llama-server.exe` en `D:\` raíz → `IA_LLAMA_SERVER=D:\llama-server.exe` (**corregido el 2026-12-22**: build reubicado en `D:\llama-b11662-bin-win-vulkan-x64\`, ver §IA vigente). |
| **`.env` cambiado a IA local** (`custom`/`8081`/`gemma4-e2b-qat`; bloque NVIDIA comentado; **`NVIDIA_API_KEY` separada** de `IA_API_KEY`) | Pedido del usuario. La key de NVIDIA en `IA_API_KEY` habría pisado la config local (la resolución es `env específico > IA_API_KEY`). |
| **Pase completo local del corpus** (47 min): 64 enriquecidos, **713 estancados**, skills 1.151/1.152 | El cambio de modelo/base URL invalida la **huella de reglas** → todo se reintenta (documentado). Los 3 Intel quedaron perfectos (San José, hybrid, skills, idioma con nivel). |
| **Regla de asignación IA documentada** en `IA_ENRIQUECIMIENTO.md` + `PIPELINE.md` + `AGENTS.md` | Decisión del usuario: **local por defecto; externa para razonamiento más avanzado; el mismo problema puede ir por una u otra** (escalar solo con medición). Ejemplo: «or equivalent» → externo. |
| **`via` pasa de Gemini a NVIDIA** en runbook/docs (Gemini sin cuota 21-12) | NVIDIA nemotron también dio 18/18 medidos y la key funciona (`NVIDIA_API_KEY`). En la corrida no se usó: 0 casos abiertos. |
| **Subobjetivo Workday escrito** en `ESTADO.md` (fórmula anti-castigo: causa → presupuesto → gate) | Pedido del usuario: decidir **antes** del barrido cuándo procede, en vez de «sondar → barrer → pagar 429». |
| **Sonda 21-12: exit 2 (4/8 en 429)** → no se barrió | Regla: NO reintentar el mismo día. Quedó el dato del **mix parcial** para el subobjetivo. |
| **Suite NO corrida** (no se tocó código) | La verificación del repo es la suite, pero solo aplica a cambios de código. |
| **Commit + push** | Cierre de sesión pedido por el usuario. |

## Sesión anterior — qué se hizo y por qué (2026-12-20: rotación de Workday + 3 avisos Intel sin procesar)

| Se hizo | Por qué |
|---|---|
| **Rotación de Workday** (ventana 3 días + tope 17/barrido + estados `aplazado_*` + env) — con 17 tests | El barrido del 12-12 golpeó la IP con 176 detalles → castigo de 6+ días. Con rotación, 51 tenants se reparten en ~3 sesiones. |
| **`ultima_ejecucion_sitio` + `ResultadoSitio.detalles_pedidos` + `resumen.aplazados`** | La medición que falta para ajustar el 17 con evidencia. |
| **Sonda 9/9 en 200 + barrido `workday-intel`** (6 encontrados, 3 nuevos = los Intel) | IP enfriada tras 6 días; confirmó que los tenants «en error» no están rotos: era la IP. |

## Qué NO rehacer (ya está completo)

- **La rotación de Workday (2026-12-20)**: `_aplicar_rotacion`, ventana 3
  días, tope 17, `ultima_ejecucion_sitio` y `detalles_pedidos` están
  implementados con tests y documentados. **No revertir**. **No subir el 17
  para «acabar más rápido»** (eso vuelve a disparar el 429): ajustarlo solo
  con `detalles_pedidos` medido en `pipeline_etapa`.
- **La IA local reinstalada (2026-12-21; ruta corregida 2026-12-22)**:
  modelo QAT en `D:\Models\…` y `llama-server.exe` en
  `D:\llama-b11662-bin-win-vulkan-x64\llama-server.exe` (vía
  `IA_LLAMA_SERVER` en `.env`). **No volver a descargar** ni extraer en la
  raíz de `D:\`; `--check` da exit 0.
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
- **El benchmark de modelos locales (2026-12-15)**: **el E2B canónico sigue
  ganando; no cambiar el modelo por defecto** ni re-descargar los GGUFs de
  `D:\Models\bench_ia`.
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
  holística sigue pendiente** (§Pendientes 9).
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
