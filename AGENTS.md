# AGENTS.md — JobPulse CR v1.5

Orientación para agentes IA en este repo (`giovar24/jobpulse-cr-v15`; hasta el
2026-10-26 fue `v1_5/` dentro del repo `jobpulse_cr`). Solo lo **verificable y
caro de descubrir**; lo puntual vive en los handoffs.

## Al iniciar sesión

1. Lee el **estado vivo**: `docs/ESTADO.md` (corpus, corrida vigente,
   pendientes en orden, qué NO rehacer). La bitácora histórica vive en
   `docs/bitacora/` — solo para arqueología, no se lee al inicio.
2. Lee **`docs/SCRAPING.md`** si vas a tocar scrapers (qué funciona y qué no,
   correcciones medidas que NO revertir). Actualízalo si cambias algo.
3. Repo **propio e independiente**: el v1.x en `D:\Proyectos\jobpulse_cr` está
   **congelado** (solo lectura) y sus comandos (`main.py`, `unittest`,
   `tools/auditar.py`) NO aplican aquí. La rama `fork-v15` del repo viejo
   conserva una password de ANE: jamás la pushees.
4. **No pushear sin confirmación del usuario.**
5. Al cerrar sesión ("vamos a otra sesión"): **reescribir `docs/ESTADO.md`
   completo** (es el único estado vivo; NO crear handoffs nuevos) y
   **commitear**. ESTADO.md debe responder SIEMPRE tres preguntas: qué sigue
   (pendientes en orden), qué ya está terminado (qué NO rehacer) y qué se
   hizo en la última sesión **con su porqué** (tabla corta). Los porqués que
   deban sobrevivir a la sesión (mediciones, reglas, decisiones) se promueven
   al doc de referencia que les toca (`SCRAPING.md`, `PIPELINE.md`,
   `REGLAS_NEGOCIO_EDUCACION.md`, …) o, si no calzan en ninguno, a una nota
   fechada en `docs/bitacora/`.

### Mapa de docs (estructura plana: lo vivo arriba, la historia abajo)

| Documento | Qué es | Cuándo leerlo |
|---|---|---|
| `docs/ESTADO.md` | **Estado vivo** del proyecto (corpus, corrida vigente, pendientes, qué NO rehacer) | SIEMPRE al iniciar |
| `docs/SCRAPING.md` | Por plataforma: cómo funciona, soluciones medidas, qué NO revertir | Antes de tocar scrapers |
| `docs/PIPELINE.md` | Runbook: comandos en orden, comprobaciones, consultas | Antes de correr el pipeline |
| `docs/REGLAS_NEGOCIO_EDUCACION.md` | Regla del nivel educativo + **todas las fuentes** | Antes de tocar educación/matching |
| `docs/IA_ENRIQUECIMIENTO.md` | Pase IA: modelo local/externo, caché, depuración | Antes de tocar la IA |
| `docs/MOTOR_VIABILIDAD.md` | Viabilidad = ajuste técnico, no probabilidad | Antes de tocar viabilidad |
| `docs/UI_V2_ARQUITECTURA.md` | UI v2 (capas, pestañas, patrones Tk) | Antes de tocar la UI |
| `docs/FLUJO_CLI_VS_UI.md` | Qué comparten CLI y UI y qué hace cada uno | Antes de duplicar un flujo |
| `docs/ESTRUCTURA_BD.md` | Mapa del esquema (actualizar con cada migración) | Antes de tocar la BD |
| `docs/PLAN_MEJORAS.md` | Backlog por olas (§5 hechos, §6 Ola 6 diferida) | Al planear una sesión |
| `docs/PASO5_FIRMA_EDUCACION.json` | Hoja de firma canónica (42 decisiones de la 2a persona; cada una anclada a su `text_hash` y con su `fecha`) | Al restaurar/firmar educación |
| `docs/PASO5_EVIDENCIA_<fecha>.md` | Evidencia de la corrida vigente (GENERADO, no editar; se borra la vieja) | Al verificar el Paso 5 |
| `docs/PASO5_REVISION_PENDIENTES.md` | Casos `educacion_no_confirmada` abiertos (GENERADO) | Al firmar educación |
| `docs/bitacora/` | Handoffs históricos y reportes puntuales (arqueología) | Solo si algo no cuadra |

## Estructura (dónde está cada cosa)

- Paquete `src/jobpulse_v15/` (instalado con `pip install -e .`). Entrypoint en
  `pyproject.toml`: `jobpulse-v15` → `cli:main`.
  La UI (única: la v2) se lanza con `python -m jobpulse_v15.ui_v2` o
  `jobpulse-v15-v2.bat` (no tiene entrypoint en `pyproject.toml`).
- Núcleo: `pipeline.py` (orquestador), `matching.py` (Paso 5), `repository.py`
  (persistencia), `db.py` + `migrations/` (esquema), `analysis_flow.py`
  (análisis por reglas, implementación única), `perfil_huecos.py` (huecos del
  perfil vs. corpus, implementación única **sin Tk**), `dominios.py`
  (dominios del perfil y de la oferta, regla C, sin Tk) y `dominios_ia.py`
  (capa 2: la IA clasifica qué dominio pide cada aviso — la IA clasifica, la
  regla decide). `nota_huecos.py` = **nota informativa** de huecos críticos
  (R7 + C, migración 035): la regla calcula el hueco, la IA solo lo explica
  con cita literal; **nunca** toca `job_match`, `viabilidad` ni el ATS.
- Scripts de raíz = operaciones manuales del pipeline: `run_full_flow.py`,
  `run_enriquecimiento.py`, `run_paso5.py`, `run_dominios.py`,
  `run_via_alternativa.py`, `run_nota_huecos.py`, `generar_evidencia_paso5.py`,
  `verificar_evidencia.py`, `generar_revision_pendientes.py`, `clean_run.py`.
- `tools/` = estado y medición (`corrida_medicion.py` y `limpiar_null.py`
  **escriben datos** en la BD; los `estado_*`/`comparar_*` son de lectura). Ojo:
  `estado_bd.py`, `cobertura_campos.py`, `ver_sitio.py`, `limpiar_null.py` y
  `comparar_ia.py` llaman `Database.initialize()`, que **puede aplicar
  migraciones pendientes** y mover `PRAGMA user_version` (solo `estado_extraccion.py`
  abre la BD en modo lectura y salta las migraciones). `tests/`
  usa BD temporales, sin red ni credenciales.
- Dependencias solo en `pyproject.toml` (no hay `requirements.txt`); extras
  `[dev]` (pytest) y `[ia]` (openai, huggingface_hub).

## Dos Pythons (regla que más se rompe)

- **App/CLI/scripts** → venv: `.\.venv\Scripts\python.exe -X utf8 …`
- **Tests** → python del **sistema**: `python -m pytest tests/ -q`
  (pytest **no** está en el venv; suite completa ~13–20 min; baseline verificado
  2026-12-14: **1546 passed + 2740 subtests** — 792,14 s). Un archivo o un test:
  `python -m pytest tests/test_matching.py -q` /
  `python -m pytest tests/ -k <patrón> -q`.
- **No hay CI, linter, formatter ni typecheck configurados**: la verificación
  es la suite de pytest. Muchos tests crean una **BD temporal y aplican las
  migraciones** en `setUp` → la suite tarda minutos, no segundos; no la cortes
  pensando que se colgó.
- **`-X utf8` en todo comando que imprima datos de la BD**: sin él, un `\uf0b7`
  o un `\x85` en una descripción rompe la salida (los saves sí se completan).
  Para CSV por consola: `[Console]::OutputEncoding = UTF8` antes.
- El venv **no** se recrea al mover el repo: `activate`/`pip.exe` apuntan a la
  ruta vieja → usa siempre `python.exe -m pip`.
- Tras tocar `pyproject.toml`: `.\.venv\Scripts\python.exe -m pip install -e .`
  (los launchers no reinstalan deps).

## La base de datos

- `data/jobpulse_v15.db` = **corpus real del usuario**. Antes de cualquier
  operación destructiva: `… -m jobpulse_v15 backup --output data\backups\X.db`
  (usa la API de copia de SQLite, valida `integrity_check`, no sobrescribe).
- La BD **no está en git** (`data/*.db` ignorado): en un clon nuevo no hay
  corpus; `init-db` crea una base vacía, `init-sources` (o `site seed-cr`)
  registra plataformas/sitios de CR y los scrapers la llenan.
- **El CLI migra el esquema al abrir la BD** (avisa `[esquema] Se aplicaron las
  migraciones N-M (base: <ruta>)`). `backup` y `db check` **no** migran;
  `init-db` **sí** (llama `database.initialize()` y aplica las migraciones
  pendientes; su help es "Crear la base y aplicar migraciones").
- Esquema por migraciones: `src/jobpulse_v15/migrations/0NN_*.sql`. Cambio de
  esquema = **archivo nuevo**; nunca `ALTER` manual ni editar una migración ya
  aplicada. Versionado con `PRAGMA user_version` (actual: **35**).
  Al añadir una migración hay que actualizar las aserciones de versión
  hardcodeadas en `tests/test_migraciones.py` y `tests/test_pipeline_metricas.py`
  (busca la versión actual), o la suite falla.
- **…y actualizar `docs/ESTRUCTURA_BD.md`** con cada cambio de BD (mapa
  completo: 36 tablas, columnas, FK, índices y recuentos). Regenerar el
  listado con `… -X utf8 tools\esquema_bd.py` (solo lectura). Un esquema
  cambiado sin tocar ese doc deja a la siguiente sesión con el mapa viejo.
- Si una migración tiene que **recrear una tabla** (cambiar un `CHECK`), SQLite
  no lo permite con `ALTER` y `PRAGMA foreign_keys` no se puede cambiar dentro
  de una transacción: la migración gestiona su propia transacción y lo marca
  con el comentario `-- jobpulse:transaccion-propia` (ver `db.py` y la 022).
- `clean_run.py SI` = borrado total de lo scrapeado (jobs, análisis, runs,
  `job_match`); conserva perfil, sitios, taxonomías y reinicia la salud de los
  sitios. **Destructivo**: solo con pedido explícito del usuario.
- `… -m jobpulse_v15 db check` = integridad + FK (exit≠0 si falla).
- **`auditoria_db.py` quedó apuntando a la ruta vieja**
  (`D:\Proyectos\jobpulse_cr\v1_5\data\...`, repo congelado): no lo uses. Para
  el estado usa `tools/estado_bd.py` (o `db check`).

## Pipeline (el orden NO es negociable)

Los comandos exactos, las comprobaciones por etapa y las consultas rápidas
viven en **`docs/PIPELINE.md`** (runbook). Invariantes que NO ceden:

- Orden: scrape → análisis → **IA** (rellena `skills`/`languages`) →
  re-análisis → backfill canónico → **Paso 5 (corrida nueva, nunca UPDATE)**
  → **vía alternativa (IA)** → evidencia + verificación.
- `analysis_flow.extract_job_analysis` es la **implementación única** del
  análisis (la usan CLI, UI v2 y `run_full_flow`): no dupliques la lógica.
- El Paso 5 evalúa por defecto solo las áreas marcadas en el perfil
  (`--evaluar-todo` las ignora). Umbrales congelados 0.60/0.80.

### Orquestador único (O12 · Ola 2)

`src/jobpulse_v15/pipeline.py` encadena las etapas con **una sola
implementación** cada una (`scrape` → `analisis` → `ia` → `reanalisis` →
`backfill` → `paso5` → `evidencia`). Lo usan:

- la CLI: `run_full_flow.py` (ya es un envoltorio del orquestador);
- la UI v2: botones **"Procesar"** y **"Enriquecer IA"** (pestaña "Scraping");
  su **comparación con el perfil** (paso 4) es propia e informativa
  (`compare_jobs_to_candidate_profile`): el veredicto auditable es el del
  Paso 5. (La UI clásica `ui.py` se retiró el 2026-11-11.)

```python
from jobpulse_v15 import pipeline
resultado = pipeline.ejecutar(repository, etapas=("analisis", "reanalisis", "paso5"))
print(pipeline.resumen_linea(resultado))
```

Reglas: una etapa desconocida es `ValueError`; el Paso 5 es siempre **corrida
nueva**; la etapa `ia` con proveedor externo **no** arranca nada local y la
confirmación de privacidad la hace el caller (UI) antes de invocar. La etapa
`via` clasifica con IA los casos educativos abiertos; con proveedor externo
exige `confirmar_externo=True` (sin él se omite y no envía nada) y, si hay vía,
corre otra corrida nueva del Paso 5.
`pipeline.ejecutar(repository)` **sin `etapas`** usa
`("analisis","ia","reanalisis","paso5","via","evidencia")`: **no scrapea ni
hace backfill**; pásalos explícitos si los necesitas (`scrape` exige
`sites=`).

### Métricas por etapa (Ola 4.3)

`pipeline.ejecutar` cronometra **cada** etapa y deja una fila en
`pipeline_etapa` (migración 024): `corrida_id` (`pipe_<timestamp>`, **distinto**
del `corrida_id` de `job_match`), `etapa`, `ok`, `duracion_ms`, `avisos`,
`requisitos`, `errores`, `detalle_json`, `iniciado_en`, `terminado_en`.

- La instrumentación vive **solo** en `pipeline.py` (punto único) + el módulo
  `pipeline_metricas.py` (traduce cada etapa a los contadores comparables
  `avisos`/`requisitos`/`errores`).
- Es **puramente aditiva**: si falla, la corrida sigue (una métrica nunca
  rompe un pipeline). No toca `job_match`, `job_analysis` ni los umbrales.
- Consulta: `… -m jobpulse_v15 pipeline etapas [--limite N] [--corrida ID]
  [--json]`.

### Comprobar que el scrape llegó bien

La tabla de comprobaciones (vacante existe, área, análisis, matching, estados,
BD sana) vive en `docs/PIPELINE.md`. Señal clave: un requisito sin concepto
queda `codigo_canonico = NULL` **a propósito** en la cola
`concepto_no_normalizado` (taxonomía, no bug).

## Scraping y sitios

- **Los subcomandos `scrape <plataforma>` NO abren Brave**: los scrapers de
  navegador (ANE, Indeed, LinkedIn, Elempleo) reciben el `port` CDP del caller
  y el fetcher **nunca** crea un navegador. Antes de `scrape ane|linkedin|indeed`
  levanta CDP:
  `python -c "from jobpulse_v15.browser_manager import asegurar_brave; asegurar_brave(9222)"`.
  **En cambio** `scraper.ejecutar_barrido` (la etapa `scrape` del pipeline, o
  sea `run_full_flow.py`, la UI v2 y `pipeline.ejecutar`) **sí abre Brave bajo
  demanda** y lo cierra **solo si esta corrida lo abrió** (O7.2).
- **`scrape cinde` y `scrape procomer` son API pública** (GraphQL/REST): no
  necesitan Brave ni CDP. Los tableros ATS (Workday, Greenhouse, Ashby, Lever,
  Recruitee, Workable, SuccessFactors) tampoco.
- **No hay subcomando `scrape elempleo` ni `scrape harvie`**: esos fetchers
  existen en `scraper.FETCHERS` pero solo corren vía `ejecutar_barrido` (sitio
  registrado con esa plataforma), no por CLI directa.
- Brave debe usar el **perfil real**: `--user-data-dir` = raíz `User Data`
  (NUNCA `User Data\Default`) + `--profile-directory={perfil}`. Si el Brave
  diario corre sin CDP, Chromium **delega** el puerto y nada abre: ciérralo
  del todo. Puerto configurable: `BRAVE_CDP_PORT` es la única fuente
  (`browser_manager.puerto_cdp_configurado()`).
- **ANE**: sesión obligatoria. Credencial: keyring de Windows → `data/empresas/
  credenciales.json` → `.env` (`ANE_USER`/`ANE_PASSWORD`); nunca en el repo.
  ANE republica vacantes con IDs nuevos → `quality duplicates`, dedupe manual,
  **nunca** automerge.
  **Trampa 1 (verificada 2026-11-05, RESUELTA en O12 · Ola 1.5)**: antes
  `login_ane.py` cerraba el Brave que abrió con `terminate()`/`kill()` → la
  cookie de sesión **no quedaba persistida** y el barrido siguiente decía
  "ANE: sin sesión de detalle" con 0 avisos. Ahora cierra **ordenado**
  (`Browser.close` por CDP) y `--mantener-abierto` deja el navegador vivo para
  raspar de inmediato. Flujo recomendado: `login_ane.py --mantener-abierto` y
  acto seguido `scrape ane --site ane-cr` (sin cerrar el navegador).
  **Trampa 2 (verificada 2026-11-06, RESUELTA en O13 · Ola 3.4)**: la cookie de
  ANE (`ASP.NET_SessionId`) es de **sesión** (`expires = -1`): Chromium **no**
  la escribe en disco, así que al reabrir Brave se pierde (el cierre ordenado
  NO la salva). `jobpulse_v15.sesion_navegador` la guarda aparte en
  `data/usuario/sesiones/ane.json` (fuera del repo: es un secret) tras el
  login y la restaura cuando falta la sesión. Si el servidor la caducó, el
  archivo se borra.
  **Trampa 3 (verificada 2026-11-06, Ola 4.1)**: el listado de ANE solo
  muestra las vacantas **recientes** → un aviso viejo guardado con un parser
  viejo **nunca** vuelve a pasar por el listado y su texto se queda para
  siempre con los campos que el parser no leía ("Nivel académico",
  "Experiencia laboral"). Para corregirlo: `scrape ane --site ane-cr
  --revisitar` (re-baja el detalle de los avisos YA guardados por su URL; lo
  que ya no exista en la web se **omite**, no se borra). El parser de la
  ficha vive en `AneFetcher._parse_detalle` y la oferta se construye en
  `AneFetcher._oferta` (**una sola implementación** para el barrido y el
  re-barrido: si construyeran el dict por separado, el texto guardado
  diferiría y el re-análisis no detectaría el cambio).
- **Re-análisis por texto nuevo (Ola 4.1)**: `job_analysis.text_hash` es el
  sha256 de descripción + requisitos. Si el scraper trae más texto, el hash
  ya no cuadra → el aviso está obsoleto →
  `analysis_flow.avisos_con_texto_cambiado` /
  `reananalizar_texto_cambiado` (enganchado en la etapa `reanalisis` de
  `pipeline.py`). **Si cambias un parser, re-barrida y re-analiza**: si no,
  el motor evalúa el texto viejo.
- **LinkedIn**: el listado público se pide por **HTTP simple**
  (`/jobs/search/?keywords=…&location=…` → `div.base-card` + JSON-LD
  `ItemList`); `/jobs/search-results/` responde **999** y el navegador sin
  sesión recibe authwall. El navegador (CDP) queda como refuerzo que fusiona
  resultados. **Rate-limit (medido 2026-11-05)**: `jobs-guest` aguanta ~10
  peticiones seguidas y luego da **429**; con **1,5 s** entre peticiones: 19 OK
  / 0 429 → `request_delay` = 1,5 s por defecto y ante 429 se espera y se
  reintenta (sin probar la URL alternativa). Sesión: login **manual**
  (el auto-login dispara CAPTCHA/2FA).
  **Si el listado viene vacío (429 que no cede), el fetcher pide el MISMO
  listado al endpoint de fragmentos `jobs-guest/jobs/api/seeMoreJobPostings`
  (10 avisos por petición, `start` de 10 en 10, mismo parser de tarjetas).
  Medido 2026-12-01: con `/jobs/search/` en 429 el de fragmentos seguía en 200;
  con el bloqueo por IP de verdad también cae, así que es respaldo, no magia.
  Ojo: el navegador **con sesión** recibe la SPA nueva (`/jobs/search-results/`,
  clases CSS generadas tipo `gbakvb`) y ahí `div.base-card` **no** existe → el
  refuerzo por navegador devuelve 0 tarjetas aunque haya 99+ resultados.
- **Indeed**: SSO Google; el popup de alertas intercepta clics (ya resuelto en
  `_cerrar_popups`; si aparece uno nuevo, añadir su selector).
- **Selectores verificados en vivo (2026-11-05/06) —LinkedIn 60 avisos,
  Elempleo 3 avisos (antes 0 en ambos)**:
  - **LinkedIn**: `div.base-card` + `data-entity-urn="urn:li:jobPosting:<id>"`,
    `h3.base-search-card__title`, `h4.base-search-card__subtitle`,
    `span.job-search-card__location`, `time.job-search-card__listdate`,
    `a.base-card__full-link`.
  - **Elempleo**: las ofertas siguen en **`.result-item`** +
    `.js-area-bind.area-bind` (`.ee_list-item` es el MENÚ LATERAL, no el
    listado); la empresa está en `.js-offer-company` (ya no en
    `datalayertag`); el filtro de país mira **país + cantón** (la ubicación es
    el cantón: "San José"); el botón "Inicia sesión" del encabezado **NO** es
    un muro de login (solo lo es un formulario de acceso); descripción en
    `.description-block` y requisitos en las etiquetas
    `.requirements-content li .info-tag-not-select`.
    `site_config["max_ofertas"]` acota el barrido (cada oferta abre su ficha).
  Al tocar un scraper: actualizar también su test en `tests/test_<nombre>.py`.
- **Barrido robusto (2026-12-14, NO revertir)**: `scraper.ejecutar_barrido`
  1) comprueba el CDP **antes de cada sitio de navegador** y reabre Brave si
  murió, y si el error es la muerte del navegador (`ECONNREFUSED`,
  `connect_over_cdp`, `Target closed`, websocket) reintenta **una vez** con
  fetcher nuevo (un 429 **no** se reintenta); 2) hace una **pasada de
  recuperación** de los sitios en error tras `espera_recuperacion` s (el
  pipeline la fija con `JOBPULSE_RECUPERACION_ESPERA`, default 900, `0` la
  desactiva; si la plataforma vuelve a dar 429 se abandona). El Brave que ya
  estaba vivo **no** se toca ni se cierra (O7.2).
- **Workday y el detalle de avisos conocidos (2026-12-14)**: dentro de
  `DIAS_DETALLE_CONOCIDO = 7` días (`site_config["dias_detalle_conocido"]`,
  `0` = pedir el detalle siempre) el fetcher **no vuelve a pedir el detalle**
  de un aviso ya guardado: emite una oferta mínima del listado
  (`sin_detalle: True`, sin descripción) y la ingesta solo refresca
  `last_seen_at` (`repository.touch_source_record`). Medido: 181 de 204
  detalles del barrido del 2026-12-12 eran de avisos conocidos y ese volumen
  dispara el 429 por IP. **Coste asumido**: un cambio en el tablero de un
  aviso conocido se ve al vencer la ventana (≤7 días). La elegibilidad sale de
  `source_job_memory.last_seen_at` (la escribe `save_job`, **no** el toque).
- **Tope de refresco y cadencia de Workday (2026-12-16, NO revertir)**:
  además de la ventana, `scraper.MAX_DETALLES_POR_BARRIDO = 5` limita a **5**
  los detalles de refresco **por sitio y barrido** (los vencidos más viejos;
  el resto se emite como oferta mínima y queda para el siguiente). Ajuste por
  sitio: `site_config["max_detalles_por_barrido"]` (**0 = sin tope**). Los
  avisos **nuevos** no entran en el tope (no están en `source_job_memory`).
  Motivo: el lote de **172 detalles** del 12-12 bloqueó la IP y esos mismos
  172 vencen **todos juntos el 12-19** (con tope 5 baja a ~97 y se disuelve
  en 4 barridos). **Cadencia**: barrer Workday **cada
  2-3 días, nunca semanal** (la ventana corre desde el último detalle, así
  que un barrido semanal alinea todos los relojes) y **no reintentar un sitio
  en error el mismo día** (el 12-15: 6 corridas en 11 min, todas «presupuesto
  agotado» → alargaron el castigo). Sonda de IP:
  `.\.venv\Scripts\python.exe -X utf8 tools\sonda_workday_429.py` (**exit 0** = limpia).
- **El 429 de Workday NO es rate-limit: es un Cloudflare challenge al
  fingerprint del cliente (medido 2026-12-25, NO revertir)**: misma IP,
  minuto, body y UA — **curl → 200 y urllib → 429** (`cf-mitigated:
  challenge`, HTML, **sin `Retry-After` ni `X-RateLimit-*`**). Por eso el
  transporte por defecto es **curl** (`workday.pedir_cxs`, cae a urllib solo
  si curl no está) y un 429 con challenge **falla YA, sin reintentos** (el
  mensaje lleva «429» para el cortacircuitos). La sonda usa el **mismo
  transporte**: «exit 0» = «el fetcher va a pasar». Validado: `roche`
  (en error desde el 12-03, nunca había pasado) → 200. Detalle y pendientes
  de medir: `docs/SCRAPING.md` §«Causa raíz 2026-12-25». **No volver a
  culpar «la IP castigada» sin mirar `cf-mitigated`**; los topes de ritmo
  (5 detalles, ventana 3 días) siguen siendo válidos como freno.
- **Rotación de sitios Workday (2026-12-20, NO revertir)**: un barrido ya **no
  encadena siempre los mismos 51 tenants**. `scraper.ejecutar_barrido(rotacion=True)`
  (lo pasan la etapa `scrape` del pipeline y el barrido de **grupo** de la UI v2)
  marca `aplazado_ventana` a un sitio que corrió en los últimos
  `VENTANA_REPETICION_WORKDAY = 3` días y, de los que quedan, deja pasar solo
  `MAX_SITIOS_WORKDAY_POR_BARRIDO = 17` —los que **menos tiempo llevan sin
  correr**—; el resto queda `aplazado_tope` **para la sesión siguiente** (no se
  pierde, se reparte). **No son errores**: no cuentan en `ResumenBarrido.errores`.
  Env: `JOBPULSE_VENTANA_WORKDAY` / `JOBPULSE_MAX_SITIOS_WORKDAY` (0 = off/tope).
  Solo aplica a `workday`; la **selección explícita** de la UI («Ejecutar
  seleccionados») la tiene apagada, porque elegir a mano se respeta. El 17 es un
  valor **inicial conservador, NO medido**: se ajusta con
  `ResultadoSitio.detalles_pedidos` (bajados de verdad = `jobs_found −
  jobs_skipped − detalles_omitidos`), que sale en `pipeline_etapa`.
  Detalle y evidencia: `docs/SCRAPING.md` («Rotación de sitios Workday»).
- **Salud de sitios**: 3 corridas seguidas con 0 avisos → `review_required=1`
  (NO se desactiva solo). `site list --needs-review` y
  `site mark-reviewed --id <id>` (reinicia el racho). `clean_run.py` también
  reinicia la salud (si se borran las corridas, se borra su veredicto).
- **`requires_login` (O13 · Ola 3.3)**: un sitio que pide iniciar sesión NO
  está roto: salud `requiere_login` (esquema 22), corrida `requires_login`,
  **no** suma a la racha de ceros, sí queda `review_required=1` y la UI v2
  muestra 🔑. Lo lanza `jobpulse_v15.requiere_login.RequiereLoginError`.
- **Dedupe conservador**: duplicado EXACTO → `dup_of` automático; lo dudoso →
  `quality duplicates` para revisión manual. **Nunca se borra ni se funde.**
- Config declarativa en BD (`source_sites.site_config_json`), no en código.

## Matching / Paso 5 — reglas de negocio duras

Módulo: `src/jobpulse_v15/matching.py` (tests `tests/test_matching.py`).
Cada cambio de regla = **corrida NUEVA** en `job_match` (`corrida_id`, las
anteriores `valida=0`); nunca `UPDATE` in-place.

- **Umbrales congelados**: cobertura 0.60 / puntaje 0.80. No tocar sin acuerdo.
- **`preferred` NO bloquea** (no entra al denominador). Igual en el texto:
  "Preferred" no es requisito.
- **`codigo_canonico` es obligatorio** en requisitos Y en hechos del perfil: sin
  él el motor **lo ignora en silencio** (perfil invisible → todo `sin_requisitos`).
  Se resuelve **al guardar** (`conceptos.resolver`); el backfill solo rellena
  `NULL`.
  - Desde 2026-11-26, `conceptos.resolver` tiene un **fallback**: si el
    `value_code` **ya es** un código canónico activo de esa categoría, se
    resuelve a sí mismo (antes quedaba NULL → invisible). Sin él, 78 de los
    291 huecos del corpus quedaban sin código al guardarlos como hechos.
    Regla: si la taxonomía tiene una variante *distinta* con ese código, el
    código sigue activo (desactivar una variante NO desactiva el código).
- **Idioma del aviso**: el requisito de idioma es el idioma en que está escrito
  el aviso, salvo que el aviso **pida** idiomas (mandan los que pide).
  `mixed`/`undetermined` no generan requisito; el idioma del aviso solo cuenta
  si hay otros requisitos; perfil sin idiomas → `no_verificable` (nunca
  faltante). Implementación: `matching.requisitos_efectivos` + `idiomas.py`.
  `jobs.posting_language` de la fuente no se pisa (solo se rellena `undetermined`).
- **Educación**: `descartada` solo si el **texto** confirma título universitario
  obligatorio, sin negación ni alternativa; ante la duda → `revisar_a_mano`.
  **Nunca descartar por falta de información.** "bachiller" a secas = secundaria
  (CR); "bachillerato universitario"/"licenciatura" = universitario; "bachelor"
  sin "degree" cerca es el título del puesto, no un requisito; estudiante en
  curso = criterio aparte (`titulo_universitario_en_curso_requerido`).
- **`educacion_no_confirmada`**: solo la firma una **segunda persona** (el
  veredicto del autor de la regla se descarta por sesgo). La firma vive en la
  tabla **`job_match_decision`** (migración **027**, módulo canónico
  `decisiones.py`): `veredicto` ∈ `bloqueo_real` | `no_bloqueo` | `dudoso`,
  con `criterio`, `revisor`, `fecha` y **`text_hash`** (sha256 de
  `requirements_raw` + `description_raw`).
  - El motor aplica la firma **SOLO** cuando NO pudo decidir (`no_confirmado`):
    `bloqueo_real` → `bloqueante` (`descartada`), `no_bloqueo` → `faltante`
    (`revisar_a_mano / educacion_no_cumple`), `dudoso` → sin cambio (el caso
    sigue abierto). **Una firma NUNCA pisa un veredicto del motor.**
  - La firma está **anclada al texto**: si el aviso se re-raspa y su texto
    cambia, la firma deja de aplicar y el caso vuelve a
    `educacion_no_confirmada` (hay que volver a firmarlo).
  - CLI: `jobpulse-v15 decision list` / `decision sign --file <firma.json>`
    (`--dry-run` para comprobar sin escribir). La hoja firmada vive en
    `docs/PASO5_FIRMA_EDUCACION.json`.
  - **La hoja canónica acumula firmas de varias fechas**: cada decisión puede
    llevar su propio `fecha` (manda sobre el de la hoja); sin él se usa el de
    la hoja. Firmar la hoja entera es idempotente: reaplica las que siguen
    vigentes y salta las que cambiaron de texto.
  - **Convención de citas**: en el `criterio`, lo que va entre comillas
    angulares `«...»` es **siempre una cita literal del aviso**; los nombres
    de escalones o de reglas van entre comillas simples (`'...'`). `decision
    sign` rechaza la firma si una cita no es literal (y `verificar_evidencia.py`
    la comprueba al verificar).
  - **No pedir el dato caso por caso**: si la regla ya está decidida y el
    motor ya la aplicó, lo que falta es el veredicto de la segunda persona,
    no un dato del usuario. Derivar del perfil + la tabla y cerrar con la
    firma (queda anclada al texto: se revierte sola si el perfil cambia).
  - Los estados solo cambian con una **corrida nueva** de Paso 5 (nunca
    `UPDATE` de la anterior). **NO** actualizar estados antes de la firma.
  - **Vía alternativa (R6, 2026-12-03)**: si el aviso nombra la EXPERIENCIA
    como salida ("or equivalent experience" y variantes), la segunda persona
    firma `no_bloqueo` → el requisito queda **faltante** (baja el score) y la
    vacante **no** se descarta. Un hueco educativo con vía alternativa **NO es
    un knockout**: en `viabilidad.py` **no** activa el tope de banda (no
    promueve a `revisar`); la banda la decide el score
    (`DesgloseRequisito.con_alternativa` / `es_knockout`,
    `Viabilidad.huecos_con_alternativa`). "or equivalent" **sin** nombrar
    experiencia = otro título → el caso **queda abierto**.
  - **Vía alternativa CLASIFICADA POR IA (2026-12-05, migración 031)**: el
    regex no distingue "or equivalent experience" de "or equivalent field of
    study" (ambos dejan el caso abierto). Ahora la IA **clasifica el texto** y
    el motor aplica la regla: con vía (`experiencia`/`formacion`/`combinacion`)
    → el requisito queda **faltante** (el título NO bloquea, el hueco baja el
    ajuste y **no** promueve la banda); sin vía → el caso **sigue abierto**
    para la firma. La clasificación vive en **`job_match_via_ia`**, anclada al
    `text_hash` del aviso (si el texto cambia, deja de aplicar). La IA
    **nunca descarta** una vacante y la **firma de la 2ª persona manda** sobre
    ella. Clasificar: la etapa **`via` de `pipeline.ejecutar`** (o el script
    `run_via_alternativa.py`; **externo obligatorio**: el E2B local 12/18 no
    alcanza — usar **NVIDIA nemotron** (`--proveedor nvidia`) o **Gemini 2.5
    Flash** (18/18 ambos; Gemini sin cuota desde 2026-12-21)) → después
    **corrida nueva** del Paso 5 (la etapa
    `via` la hace sola si encontró alguna vía). Ver
    `docs/REGLAS_NEGOCIO_EDUCACION.md` §R6.1.0.
- **Regla de negocio del nivel educativo** (decidida y firmada 2026-11-08;
  reglas y **todas las fuentes** en `docs/REGLAS_NEGOCIO_EDUCACION.md`):
  - **Escalera** (de mayor a menor): posgrado > título universitario >
    estudiante sin graduar con **80 %+ de los créditos** > diploma técnico >
    bachillerato de secundaria.
  - **Referencia**: el sistema educativo de **EE. UU.** (U.S. Dept. of State /
    InfoUSA, *Structure of U.S. Education*) → "associate" = superior de ciclo
    corto, "bachelor" = universitario. Es la que usan los avisos y casi todo
    el mercado de CR (y las multinacionales). El CONESUP queda como **criterio
    de curación** del perfil (qué título cuenta como académico superior), sin
    fuente documental aportada.
  - **El estudiante avanzado NO es un titulado**: un aviso que exige título
    universitario no lo cumple quien está "en curso" (aunque tenga el 99 % de
    los créditos). Un aviso que acepta explícitamente el avance parcial ("X %
    of completeness of a bachelor's degree program") sí lo cumple ese escalón,
    y solo ese (un diploma técnico está por debajo).
  - **El motor no modela el campo del título**: si el nivel se cumple pero el
    campo no (p. ej. el aviso pide business/Finance y el perfil tiene un
    diplomado en Electrónica), lo cierra la **firma** de la segunda persona.
  - **El escalón "estudiante avanzado" YA EXISTE** (migración **028**,
    2026-11-10): la escalera es 1 secundaria < 2 ciclo corto < 3 estudiante
    avanzado < 4 universitario < 5 posgrado. Un hecho `pursuing` **no**
    confiere el título que estudia; su nivel efectivo lo dice la **tabla de
    EE. UU.** (§1.1 de `docs/REGLAS_NEGOCIO_EDUCACION.md`), no una resta:
    bachelor en curso → escalón 3 (**solo con el 80 %+ documentado**),
    associate en curso → escalón 1 (no confiere el associate), master en
    curso → escalón 4 (el bachelor es prerrequisito). Un aviso con "X % de
    completitud" declara el escalón 3, no el 4. **El 80 % es un umbral
    EXIGIDO** (§4.1): un `pursuing` solo alcanza el escalón 3 si documenta
    el avance (`matching.porcentaje_avance_fact` lee
    `qualifier`/`notes`/`value_text` o `numeric_value` + `unit='%'`), y un
    aviso que pida menos del 80 % queda en el escalón 2. Mediciones en
    copia: 0 cambios de estado en el Paso 5; el único aviso afectado es el
    caso abierto de Abbott (su requisito del 80 % pasa de `no_confirmado` a
    `faltante` y su banda se topa en `revisar`). Ver
    `docs/PLAN_MEJORAS.md` §6.2.
- **Regla C · matching holístico (DECIDIDO 2026-12-06)**: la decisión se toma
  con **todo el contexto de la oferta × todo el contexto del CV**, no
  requisito por requisito ni con una frase. *"El equivalente" no tiene un
  valor global*: es un **concepto** (puede ser experiencia, formación no
  universitaria —Certificación, diplomado—, una combinación, o un conjunto:
  cursos + proyectos publicados + años de trabajo). Diseño de 3 capas +
  firma: **(1)** perfil por **dominios** canónicos (`soporte-ti`,
  `service-desk`, `networking`, `web-dev`…), **(2)** IA que lee aviso **y**
  CV y devuelve **conceptos** con cita literal, **(3)** **regla** con
  umbrales auditables, **(4)** **firma** solo para lo que no se puede
  decidir. La IA **no decide**: clasifica. **Embeddings NO se reinstalan**
  (§6.3 de `PLAN_MEJORAS`): sirven como mapa de dominios, no como juez.
  Plan completo: `docs/PLAN_MEJORAS.md` §6.4.
  - **Gotcha medido**: `matching.cumple_experience` hoy compara
    `total_anos >= minimum` → cuenta años de *recepción de materiales* como
    *soporte técnico*; las certificaciones (`certification`) y los proyectos
    (`project`) **no tienen código canónico** y el motor **no los lee**.
- **Viabilidad ≠ contratación**: `viabilidad.py` dice si el perfil **cumple lo
  que pide el aviso** (ajuste técnico 0-100 + banda). **Ser rechazado NO
  significa que el perfil no califique**: el reclutador decide por presupuesto,
  timing, competencia, sesgos y azar → los rechazos **nunca** son etiqueta de
  aptitud ni reentrenan pesos. Bandas: `aplicar ≥85`, `revisar 80-85`,
  `no_prioritario <80`, `sin_datos`, `veto`. Tope duro: ≥1 requisito
  `required` faltante ⇒ banda máxima `revisar`.
- El **ranking ATS** (score 0-100) es un ranking, no una calificación: no toca
  los umbrales del Paso 5.
- **Privacidad**: del correo/portal solo derivados mínimos (estado, fecha,
  remitente, asunto, referencia). **El cuerpo del mensaje nunca se guarda**.

## Gotchas de código (los que cuestan horas)

1. **Requirements sin `codigo_canonico` se ignoran en silencio** → la vacante
   cae en `sin_requisitos` sin avisar. Antes de culpar al motor: mira la cola
   `concepto_no_normalizado`.
2. **La cola de la taxonomía se filtra y se reconstruye** (Ola 4.2): solo
   entran variantes ENCOLABLES (`conceptos.es_variante_encolable`: ni
   actividad, ni palabra vacía, ni sector, ni frase de más de 3 palabras) y
   `jobpulse-v15 taxonomy curate --apply` la reconstruye desde
   `jobs.skills`/`jobs.languages` (`veces` = nº de **avisos** que la piden).
   Curar la taxonomía = **migración de datos** nueva (`02x_taxonomia_*`),
   nunca `UPDATE` a mano. **Para medir la demanda usa
   `taxonomia.demanda_corpus`**, no el `veces` de la cola (se reescribe en
   cada curación). Estado verificado **2026-12-13** (`docs/ESTADO.md` manda):
   corpus **1.072 avisos**, 3.698 requisitos (4 sin código), cola **2.891**,
   **1 caso abierto** de `educacion_no_confirmada`, **24 firmas** en la BD
   (42 en la hoja canónica: 18 del corpus viejo ya no aplican),
   corrida vigente `20261213_110428`.
3. **Nunca insertar requisitos por SQL directo**: `job_requirements` tiene
   `analysis_id` (FK a `job_analysis`), no `job_id`. Usa `Repository.save_analysis`.
4. `jobs.posting_language` es NOT NULL (tests: `undetermined`); `mixed` es
   válido. `concepto` no tiene `nombre`: es `codigo_canonico` + `variante`.
5. `jobs.requirements_raw` es NULL en casi todos los Workday: el texto real
   está en `description_raw` (~4–5k chars) → buscar en ambos.
6. **El score sin imputación es degenerado**: una vacante con 1 solo requisito
   cubierto saca 100. Viabilidad y ranking ATS hacen **dos pasadas** (pesos
   fijos + imputación del promedio del corpus).
7. `Database.connection()` es un context manager y `EvaluadorPaso5` carga los
   datos **al construirse** → conexión viva durante toda la evaluación y
   evaluador **nuevo** por evaluación. En Windows, cerrar la conexión **antes**
   de borrar el temporal (`PermissionError` si no).
8. **Caché IA en disco** (`data/usuario/ia_cache/`): falsea benchmarks →
   aísla con `JOBPULSE_IA_CACHE`. `failed` en el pase IA **no** es error de
   red (cuenta "no mencionado"); los errores reales avisan
   "IA extract {campo} fallo tras 3 intentos".
   **Avisos estancados (2026-11-08)**: el modelo es determinista a temp 0.1 →
   un aviso al que no le puede extraer el campo **no se reintenta** en el
   siguiente ciclo ni en el pase completo (`run_ia_enrichment(exclude_ids=…)`
   y `ids_estancados`). El consumo real (llamadas + tokens) queda en
   `pipeline_etapa.detalle_json` → clave `uso` (`jobpulse-v15 pipeline etapas
   --json`): `pase_completo` usa un único cliente y lo cierra al terminar.
9. `job_field_status` **no** tiene categoría `salary` (el estado del salario se
   mira en `jobs.salary_min`; la regla de "declara salario" vive en `salario.py`).
10. El **TÍTULO** de un aviso no es fuente de ubicación; el catálogo Workday
    devuelve el título entero como ciudad (no hacerlo).
11. Tk: fuentes con espacio van **entre llaves** (`{Segoe UI} 10`); nunca
    mezcles `pack` y `grid` en el mismo padre; un widget sin gestor queda
    invisible (1x1); el callback de `yscrollcommand` solo actualiza el
    scrollbar (tocar el canvas ahí = reentrada infinita).
12. En tests: `with patch(...) as m` deja `m` **sin definir** fuera del bloque
    → guarda el mock en otra variable. Los tests del cliente IA deben parchear
    `jobpulse_v15.ui_v2.tabs.configuracion.asegurar_servidor` (si no, arranca
    el llama-server real en plena suite → saturación de RAM).
13. `with ... as X` borra el nombre al salir del bloque (comportamiento de
    Python, no de Tk).
14. Retención: la política vive en `ui_config.json` y la aplica la UI v2
    (merge en `ui_v2/data/retencion.py`); la retención **oculta, nunca borra**.
15. La etapa `reanalisis` del pipeline rehace **dos** grupos: los avisos que
    **nunca** integraron `jobs.skills`/idiomas (`avisos_con_campos_sin_integrar`)
    y los que cambiaron de TEXTO (`avisos_con_texto_cambiado`). Tras cambiar
    la **taxonomía** (una migración `02x_taxonomia_*`), los avisos que ya la
    integraron tienen un análisis **obsoleto** (les faltan requisitos): hay que
    re-analizarlos TODOS con `enrich requirements-source --apply` antes del
    backfill y del Paso 5.
16. **Los tests NO deben depender del `.env` real**: `jobpulse_v15.cli` hace
    `load_dotenv()` **al importarse**, así que cualquier test que importe el
    CLI carga el `.env` del desarrollador en `os.environ` de toda la sesión de
    pytest (p. ej. `IA_BASE_URL=https://ollama.com/v1` → la tarjeta "IA local"
    de la UI v2 se pinta como "IA externa" y fallan 2 tests). Por eso
    `tests/test_ui_v2.py::TestConfiguracionTab` fija la IA local en `setUp`
    (y restaura al final). Regla: si un test depende del entorno, que lo
    **fije** en `setUp`; no confiar en el `.env` del usuario.
17. **El extractor y el contador de huecos usan la MISMA regla** (corregido
    el 2026-12-10). Dos casos medidos:
    - **Salario**: el rango de relleno de ANE (`₡1 - ₡1`, `₡111 - ₡111`,
      `₡1 - ₡2`) **no** dispara el prompt (el modelo respondía
      `salary_min=1` y guardaba la basura: 18 avisos). Regla:
      `salario.es_salario_de_relleno(raw)`. Un rango real
      (`₡852950 - ₡1758295`) sí se extrae.
    - **Idiomas**: la puerta mira si hay un **IDIOMA REAL**, no si el campo
      está lleno. Un `languages` con lenguajes de programación (`Python`,
      `Java`) o con **lugares** (`grecia`, `costa rica`) no es un dato de
      idioma y el motor lo ignora en silencio. Regla:
      `ia_enrichment._languages_utiles(languages)`; el predicado SQL usa la
      función SQLite `ES_IDIOMA` (misma función canónica que el Python:
      `idiomas.nombre_idioma_a_variante`, que ignora acentos y lo que va
      entre paréntesis).
    - Lo que ya estaba guardado se limpió con la migración **034**; la
      regla **preventiva** vive en el código (no volver a hacer el borrado
      a mano).
18. **El SALARIO DE RELLENO es un "no dato" disfrazado (decidido el
    2026-12-10)**. La persona que llenó el formulario muchas veces **no
    quiso o no supo poner el salario**, y el tablero guardó un `1`. La
    regla vive en `salario.es_salario_de_relleno(raw)`:
    - **Relleno**: un rango de ≤3 cifras (`₡1 - ₡1`, `₡111 - ₡111`) **o** un
      MONTO SUELTO (`$1`, `€5`; en `₡` hasta 3 cifras, en `$`/`€` solo 1
      porque `$15` puede ser una tarifa **por hora** real).
    - **Real**: 4+ cifras (`₡50000 - ₡50000` = 50.000 colones, un optometrista
      en Puntarenas; el número **no aparece en el texto**, solo en el campo),
      y todo lo que tiene palabras (`¢ 250 mil` = 250.000 colones).
    - **El campo NO tapa la descripción**: la puerta del prompt es un **OR**
      (campo real **o** texto que declara salario), porque el caso real es
      la casilla mal puesta y el salario TRUE en la descripción. El
      predicado SQL (`salario.predicado_sql_hueco()`) usa la función
      `ES_RELLENO_SALARIO` (misma regla Python) para que un relleno **sin**
      texto con salario no cuente como hueco pendiente.
    - **En la UI v2** el relleno se muestra como **"Sin dato"** y **no**
      cuenta en el indicador "con salario" (`ui_v2/data/jobs.py`).
    - Medido: los 66 `salary_raw` distintos del corpus → **0 incoherencias**
      (relleno ⇒ sin cifra guardada).
19. **El extractor recorta la descripción a 2000 caracteres, y la sección de
    requisitos va AL FINAL** (corregido el 2026-12-10 para el idioma). El
    modelo ve `full_text`, no el aviso completo → la mención del idioma
    caía fuera del recorte y el aviso se quedaba sin requisito **para
    siempre** (medido: el «C1» de Indeed en la posición 2292 de 5191; el
    «English and Spanish» del Workday en la 5940 de 7595).
    - La solución es la **misma del salario**: un `contexto_*` que recorta el
      fragmento alrededor de la mención (`idiomas.contexto_idioma()`,
      `salario.contexto_salario()`). **No** parchar aviso por aviso.
    - **El patrón es sistémico**: skills y los demás campos siguen viendo
      solo el recorte. Si aparece un caso así, la respuesta es otro
      `contexto_*`, no un caso especial.
20. **El NIVEL de un idioma lo decide el TEXTO, no el modelo** (2026-12-10).
    El E2B local **INVENTA niveles**: con «Ability to communicate
    effectively in English and Spanish» (que no dice ningún nivel) devolvió
    `{"ingles": "B2", "espanol": "B2"}`. Un nivel inventado se vuelve un
    requisito **con nivel** contra el perfil y puede descalificar a quien sí
    cumple.
    - Regla determinista: `idiomas.niveles_declarados_en_texto` — el nivel
      del modelo **solo se conserva si el TEXTO lo declara**; si el texto
      declara otro, **gana el texto**; si no declara ninguno, el aviso pide
      el idioma **sin nivel** (`""`); con un rango («C1-C2») gana el **más
      bajo** (el mínimo exigible).
    - La IA **clasifica**; la regla **decide**. No volver a guardar la
      respuesta del modelo tal cual.
21. **Un patrón con `\b` al final NO casa con un stem**
    (`analysis._LANGUAGE_CUE`, corregido el 2026-12-10). `\b(…|communicat|…)\b`
    NO matchea «communicate»: el `\b` final exige una palabra COMPLETA. El
    aviso de Workday («Ability to communicate effectively in English and
    Spanish») se quedaba **sin requisito de idioma**. Se listan las formas
    reales (`communicat(?:e|es|ed|ing|ion|ive)?`).
    - Y al revés: una palabra que solo cuenta **con** un idioma
      («communicate», «speak», «knowledge of») NO puede dejar la categoría
      ambigua por sí sola: «Communication with partners» es una ACTIVIDAD.
      Si lo dejara, un «Proficiency in English is required» legítimo se
      degradaba a `ambiguous` y el motor perdía el carácter obligatorio.
    - Igual con la palabra suelta «language»: «people from 80+ countries,
      speaking 25+ languages» habla de la EMPRESA, no del puesto; y «send
      us your CV **in English**» habla del CURRÍCULUM. Sin una **señal de
      requisito** (cue + nivel), el nombre de un idioma solo **no** deja
      duda.
    - Los nombres mal escritos tampoco casaban: «Portuguese» (falta la «e»
      final) y «francais»/«français» (la «c» va antes de la «a»).

## IA: local o externa (Ollama, LM Studio, cloud)

- Modelo local canónico: **Gemma 4 E2B QAT** (GGUF en `D:\Models\…`, llama.cpp
  en `D:\llama-…\llama-server.exe`, puerto 8081). Instalador idempotente:
  `.\instalar-modelo-ia.bat` (`--check` solo verifica).
  **También hay `gemma-4-E4B` en `D:\Models\gemma-4-E4B-it-qat-UD-Q4_K_XL\`
  (3,93 GB)**: para tareas de razonamiento da **16/18** donde el E2B da
  **12/18** (medido 2026-12-03, ~29 s/aviso). Se arranca con el mismo
  `llama-server.exe` cambiando `-m`/`--alias`/`--port`.
- **Benchmark de 8 modelos locales (2026-12-15): el E2B canónico sigue
  ganando** → **no cambiar el modelo por defecto**. Medido en vía
  alternativa (8 casos etiquetados) + enriquecimiento (4 avisos) + dominios
  (4 avisos): E2B **3/8** vía · **26/28** enriquecimiento · **4/4** dominios;
  E4B 6/8 · 22/28 · 3/4; y los candidatos recientes (LFM3-1.7B, LFM2.5-2.6B,
  MiniCPM5-2B, Nanbeige4.2-3B, K2-Horizon-3.7B, Nemotron-3-Nano-4B) **ninguno
  lo supera**. Tablas y causas en `docs/IA_ENRIQUECIMIENTO.md` §Benchmark de
  modelos locales y `docs/REGLAS_NEGOCIO_EDUCACION.md` §R6.2.1.
  **No volver a descargar ni medir esos modelos** (los GGUFs quedaron en
  `D:\Models\bench_ia` por si acaso).
- La IA **no se pre-arranca**: la UI y `run_enriquecimiento.py` la levantan bajo
  demanda y la apagan al terminar (solo el proceso que ellos abrieron).
- **La IA externa es una alternativa de primera clase** (mismo cliente
  OpenAI-compatible, mismo enriquecimiento, mismas tareas futuras):
  `IA_PROVEEDOR`/`IA_BASE_URL`/`IA_MODEL` viven en `.env` (nunca en el repo).
  Presets (`ia_api.PRESETS`, fuente única; las dos UIs los muestran):
  `ollama` = **Ollama Cloud** (`https://ollama.com/v1`), `ollama-local` = Ollama
  en esta máquina (`http://localhost:11434/v1`), `lmstudio` = LM Studio
  (`http://localhost:1234/v1`), más `openrouter`, `nvidia`, `google` y `custom`
  (cualquier OpenAI-compatible).
- Con endpoint externo **no se arranca nada local** (`ia_servidor.asegurar_servidor`
  devuelve `None`) y el cliente degrada `json_schema` → `json_object` → sin
  `response_format` cuando el proveedor rechaza el modo estricto.
- **Privacidad**: con IA no local el TEXTO de los avisos sale de la máquina →
  aviso + confirmación obligatoria (UI v2) / `--confirmar-externo` — flag de
  `run_enriquecimiento.py`, **no** del CLI `jobpulse_v15`.
- Límites **opt-in y ajustables**: `IA_MAX_LLAMADAS`/`IA_RPM`/`IA_MAX_VACANTES`
  (avisos por corrida; vacío = **sin tope**, no hay valores fijos).
- **Elegir modelo en la UI v2**: el campo "Modelo:" es un **combobox editable**
  y el botón **"Listar modelos" lo RELLENA** (lista la del endpoint
  configurado; vale para todos los proveedores). `IA_MODEL=auto` coge el
  **primer** modelo de la lista → casi siempre `gpt-oss:120b`: usa el
  desplegable y escribe el modelo explícito.
- **Nube vs local (medido 2026-11-07/08, mismo corpus de 736 avisos)**:
  Ollama Cloud `gemma4:31b` = **8,2 min**, **6,7% del free usage**, 1335
  campos, 1948 reqs, 132 calificadas, **121 sin_requisitos**; local
  `gemma4-e2b-qat` = **81,3 min**, **$0**, **2288 campos**, 2879 reqs,
  **220 calificadas**, **11 sin_requisitos**. La local gana en datos, la nube
  en velocidad. La caché de IA separa por **proveedor+modelo**
  (`ia_api._cache_key`) → comparar es seguro.
- **Ollama Cloud: la clave EXISTE y es VÁLIDA, pero la cuenta está SIN
  CRÉDITO → `402 Payment Required`** (medido 2026-12-03: `GET /v1/models` →
  200 con 27 modelos; `POST /v1/chat` → 402 en **58 variantes**, todos los
  modelos con y sin `:cloud`). **No es un problema del modelo**: Ollama Cloud
  ya **no tiene tier gratuito de inferencia** (todo se cobra por token; lo
  único gratis es correr el modelo en tu hardware — ver `ollama.com/pricing`).
  Plan Pro $20/mes = $60 de créditos; Max $100 = $300. **No re-probar modelos
  para "ver si alguno es gratis"**: el 402 es a nivel de cuenta.
  → La externa que **sí funciona** es **Google Gemini** (`GEMINI_API_KEY`):
  `gemini-2.5-flash` aguanta; los `pro` dan 429 (cuota) y `gemini-3.6-flash`
  son **20 peticiones/día**. `gemini-2.5-pro`/`gemini-3-pro-preview` dan 404
  (retirados del endpoint OpenAI-compatible).
- **Dos trampas del cliente IA (medidas 2026-12-03)**:
  1. **`max_tokens` holgado para los modelos que razonan**: Gemini 3.x gasta
     tokens en el razonamiento ANTES de la respuesta y con `max_tokens=300`
     devolvía el JSON truncado (`finish_reason="length"`). Con **4000**
     responde completo.
  2. **La caché se lee AL IMPORTAR**: `ia_api.CACHE_DIR` es constante de
     módulo, así que poner `JOBPULSE_IA_CACHE` en el entorno **después** del
     import **no** desactiva la caché → una corrida "0,1 s" es 18/18
     **reusando** caché, no una medición real. Para medir, fijarlo **antes**
     del import.
- **Caché: vaciarla antes de una corrida (2026-12-04)**:
  `run_enriquecimiento.py` la vacía por su cuenta (`--mantener-cache` la
  conserva); `IA_LIMPIAR_CACHE=1` hace lo mismo en la UI v2 y el pipeline.
  Manual: `jobpulse-v15 ia estado-cache` / `ia limpiar-cache`. Solo se borran
  los `[0-9a-f]{32}.json` (implementación única: `caches.limpiar_ia`).
- **Estancados persistentes (2026-12-04)**: `pase_completo` guarda
  `job_id -> sha256(texto)` en `data/usuario/ia_estancados.json`; la corrida
  siguiente salta esos avisos **solo si el texto no cambió**. Sin esto, cada
  corrida reprocesaba los mismos ~450 avisos.
  **Huella de reglas (2026-12-05)**: el archivo guarda
  `"reglas": sha256(prompts + patrones + IA_MODEL + IA_BASE_URL)[:16]`; si
  cambia un prompt, un patrón o el modelo, **se ignora entero** y los avisos
  se reintentan. Un archivo sin `"reglas"` también se ignora.
- **Vía alternativa (R6) reconocida con IA**: `src/jobpulse_v15/via_alternativa.py`
  — la IA clasifica si el texto abre una vía alternativa al título
  (`experiencia`/`formacion`/`combinacion`) y **debe devolver una cita
  LITERAL** (si no, el veredicto se descarta). Medido 2026-12-03 sobre 18
  avisos reales: reglas por regex **8/18** · E2B local **12/18** · E4B local
  **16/18** · **Gemini 2.5 Flash 18/18 (4 s/aviso)**. La IA **clasifica el
  texto**; la **regla** sigue aplicando la decisión y la **firma** es siempre
  de una **segunda persona**.
- **Vía alternativa CONECTADA al motor (2026-12-05, migración 031)**: la
  clasificación se guarda en **`job_match_via_ia`**, anclada al `text_hash` del
  aviso (como la firma: si el texto cambia, deja de aplicar). Con vía →
  el requisito queda **`faltante`** (el título NO bloquea, el hueco baja el
  ajuste y **no** promueve la banda); sin vía → el caso **sigue abierto**
  para la firma. La firma de la 2ª persona se consulta **primero** y **manda**
  sobre la IA. Clasificar: `run_via_alternativa.py --proveedor google --modelo
  gemini-2.5-flash`; ver: `jobpulse-v15 via list`; después, **corrida nueva**
  del Paso 5. Ver `docs/REGLAS_NEGOCIO_EDUCACION.md` §R6.1.0.
- **"No bloquea" ≠ "cumple" (caso Amazon, 2026-12-06)**: la firma
  `no_bloqueo` significa **que la vacante NO se descarta**, porque el aviso
  abre una vía por experiencia («2+ years of technical support, or 2+ years of
  software development experience»). El **hueco educativo sigue bajando el
  ajuste** y **los otros requisitos que no cumples siguen bajando el score**
  (a Amazon le faltan Java/C# → ajuste **13.3**, banda `no_prioritario`).
  Medido: `descartada` **47 → 47** al firmar. **Caso de calibración** de la
  capa holística (abajo).
- **REGLA C · matching holístico (DECIDIDO 2026-12-06, pendiente de
  implementar)**: la decisión se toma con **todo el contexto de la oferta ×
  todo el contexto del CV**, no requisito por requisito ni con una frase.
  *"El equivalente" no tiene un valor global*: es un **concepto** (puede ser
  experiencia, formación no universitaria —Certificación, diplomado—, una
  combinación, o un conjunto: cursos + proyectos publicados + años de
  trabajo). Diseño de 3 capas + firma: **(1)** perfil por **dominios**
  canónicos (`soporte-ti`, `service-desk`, `networking`, `web-dev`…),
  **(2)** IA que lee aviso **y** CV y devuelve **conceptos** con cita
  literal, **(3)** **regla** con umbrales auditables, **(4)** **firma**
  solo para lo que no se puede decidir. La IA **no decide**: clasifica.
  **Embeddings NO se reinstalan** (§6.3 de `PLAN_MEJORAS`): sirven como mapa
  de dominios, no como juez. Plan completo: `docs/PLAN_MEJORAS.md` §6.4.
  **Gotcha medido**: `matching.cumple_experience` hoy compara
  `total_anos >= minimum` → cuenta años de *recepción de materiales* como
  *soporte técnico*; las certificaciones (`certification`) y los proyectos
  (`project`) **no tienen código canónico** y el motor **no los lee**.

## UI

- **UI v2** (`ui_v2/`, plana y modular) es la **única** interfaz gráfica: la
  UI clásica (`ui.py`) y sus módulos (`ui_perfil.py`, `configuration_window.py`,
  `cv2profile.py`, `cv_analysis.py`) se retiraron el 2026-11-11. Capas =
  **módulos planos** (`theme`, `widgets`, `dialogs`, `i18n`, `configuracion`)
  + `data/` (stores sin Tk) + `tabs/`.
  **Agregar una pestaña = módulo nuevo + 1 línea en `PESTANIAS`** (`ui_v2/app.py`).
  Humo sin ventana:
  `python -X utf8 -c "from jobpulse_v15.ui_v2.app import crear_app; r,s=crear_app(); [r.update() for _ in range(20)]; t=s.pestana_activa(); t.refresh(); print(t.key, len(t._widgets['tabla'].get_children())); r.destroy()"`
- **Cerrar la UI v2 desde la CLI** (2026-12-04): `jobpulse-v15 ui status` /
  `jobpulse-v15 ui stop`. El mecanismo es una **seña en archivo**
  (`data/usuario/ui_v15.pid`), **no una señal**: en Windows
  `os.kill(pid, SIGINT)` **mata** el proceso (`TerminateProcess`) y dejaría
  SQLite bloqueado + la seña colgando. La UI **vigila** la seña (`after` de
  1 s) y se cierra sola al ver `parar: true`; la borra al salir.
  Implementación: `src/jobpulse_v15/ui_apagado.py` + `ui_v2/app.py`.
  Trampas medidas (Windows): `os.kill(pid, 0)` **no** es un probe fiable
  (lanza `SystemError`) → se usa `ctypes`+`OpenProcess`; el nombre del
  proceso (para no tocar un PID reciclado) se lee con
  `QueryFullProcessImageNameW` (`psutil` **no** está instalado y no se puede
  depender de él); la seña se escribe sin BOM (PowerShell 5.1 escribe con
  BOM → `json.loads` fallaba) y el aviso se renombra con `os.replace`
  (atómico). Si no se puede verificar que el PID es Python, **no se toca**
  (falla en modo seguro). Detalle: `docs/FLUJO_CLI_VS_UI.md` §1.1.

### Flujo «Completar perfil» (pestaña Perfil)

- **Una sola implementación**: `src/jobpulse_v15/perfil_huecos.py`
  (`calcular_huecos`, **sin Tk**, solo lectura). La usan la UI v2
  (`ProfileStore.huecos()` → `PerfilTab.completar_perfil()` →
  `ui_v2/dialogs.py::CompletarPerfilDialog`) y el envoltorio de verificación
  `tools/perfil_preguntas.py`. **No duplicar la lógica.**
- **Agnóstico del titular**: los huecos se derivan de la BD (lo que el corpus
  pide con `codigo_canonico` vs. lo que el perfil registra), solo en las
  categorías que el motor lee (`skill`, `language`, `education`, `license`) +
  áreas + hechos sin código. Nada hardcodeado.
- **Relleno una sola vez**: se recalcula en cada llamada → lo ya registrado
  deja de aparecer. Abrir el diálogo dos veces no pregunta lo mismo.
- **Auto-resolver desde el CV (2026-12-19, NO revertir)**: el usuario **no
  quiere preguntas por aviso** («es algo que se debería resolver con el
  sistema»). `PerfilTab.completar_perfil()` llama **primero**
  `ProfileStore.auto_completar_desde_cv()` →
  `perfil_huecos.huecos_resueltos_por_cv(con, cv_text)` busca **toda la
  variante** del código canónico en el CV con límites de palabra y devuelve la
  **evidencia literal**; lo que el CV menciona se **auto-llena solo**, y el
  diálogo muestra **solo los genuinos**. El CV se auto-descubre con
  `candidate_profile.encontrar_cv()` (más reciente de `data/usuario/cv/`);
  un CV ilegible **no bloquea**. **No** volver a un diálogo que pide los
  datos uno por uno.
- El perfil es **singleton**: cargar datos de otra persona = **reemplazar**
  (`Repository.clear_candidate_profile_facts()`; `ProfileStore.reemplazar()`).
- Al guardar, `Repository.save_candidate_profile_facts` resuelve
  `codigo_canonico` con `conceptos.resolver`. Desde 2026-11-26, un
  `value_code` que **ya es** un código canónico se resuelve a sí mismo
  (fallback); sin él, 78 de 291 huecos quedaban en NULL (invisibles).

## Reglas del proyecto (no negociables)

- **General, no "para mí"**: nada del usuario hardcodeado; perfil = facts en BD,
  filtros = `site_config` declarativo, credenciales = Credential Manager.
- **Esquema solo con migraciones**; **secretos y datos personales nunca al
  repo** (`.env`, `data/usuario/`, `data/empresas/`, CVs `*.pdf/docx/doc` están
  gitignoreados **a propósito** — no "arreglar" el `.gitignore`).
- **Cada fetcher nuevo** lleva test en `tests/test_<nombre>.py`.
- Todo requisito vigente debe llevar `evidence` literal (trazable al texto).
- La ausencia de salario NO es un error del extractor (~1–2 % de avisos lo
  declara): es falta de dato real.

## Comandos de consulta

Todos los comandos (pipeline, consultas, herramientas de medición) viven en
**`docs/PIPELINE.md`** — fuente única, no duplicar aquí.
