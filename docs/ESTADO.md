# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-19 (auto-resolver del CV para los huecos del perfil — sin
> preguntar por aviso; taxonomía curada 2960 → 2145; sonda Workday 19-12:
> 2/9 en 200 y barrido fallido → listado 200 ≠ detalle 429)**.

## Cómo retomar (próxima sesión)

1. **Verificar la suite** antes de tocar nada: `python -m pytest tests/ -q`
   (~13-17 min; cada test crea una BD temporal con 35 migraciones). Última
   corrida **completa**: **1603 passed + 2740 subtests** (985,90 s,
   **2026-12-19**, con el auto-resolver del CV + lector de correo + UI +
   filtro de ruido). **+16 tests** sobre la base anterior (1587). No hace
   falta re-correrla salvo que se toque código.
2. **Workday: sondear PRIMERO, no barrer a ciegas.** Sonda:
   `.\.venv\Scripts\python.exe -X utf8 tools\sonda_workday_429.py`
   - **exit 0** = IP limpia → se puede barrer.
   - **exit 2** = hay 429 → **NO** reintentar ese día; re-sondar al día
     siguiente.
   - **Medido 2026-12-19: la sonda NO garantiza el barrido.** Solo prueba el
     **listado**, y el listado responde **200** cuando los **detalles** siguen
     en **429**. Ese día dio 2/9 en 200 (`accenture`, `intel`) → barré esos dos
     y **los dos fallaron** (`presupuesto de 429 agotado (120s)`, `found=0,
     new=0`). Un 200 en la sonda significa "no reintentar está mal", **no** "el
     barrido va a pasar". Si hay que probar, probar **UN** sitio y parar ante
     `presupuesto agotado`.
   - **Nunca reintentar un sitio el mismo día que dio 429** (evidencia del
     12-15: 6 corridas en 11 min, todas «presupuesto agotado» → alargaron el
     castigo). Cadencia: Workday **cada 2-3 días, nunca semanal**.
3. **Procesar lo que traiga ese barrido**: `analisis` → `ia` → `reanalisis` →
   `backfill` → dominios → **Paso 5 (corrida nueva)** → `via` → `evidencia` +
   `verificar`.
4. **Taxonomía**: **ya curada el 2026-12-19** (`taxonomy curate --apply`:
   cola **2.960 → 2.145**). Es higiene, **no** mueve el Paso 5. Si se cura de
   nuevo, hay que re-analizar con `enrich requirements-source --apply`
   **antes** del backfill y del Paso 5.
5. **Perfil · huecos**: **6 huecos de skill** (`devops`, `ocr`, `mulesoft`,
   `refrigeracion`, `capex`, `kyc`). De ellos solo **`devops` + `ocr`** caen en
   `informatica`; `mulesoft` está en `ingenieria` → **vetado** (cerrarlo no
   mueve nada). El **auto-resolver del CV** (nuevo) ya resuelve lo que el CV
   menciona **sin preguntar**; con el CV real resuelve **0** y deja **6
   genuinos**. No preguntar por aviso.
6. **Postulaciones**: el lector por correo (IMAP/Gmail) **ya funciona** y tiene
   UI de configuración. Hay **10 señales reales** guardadas, **todas sin casar**
   con el corpus (sin `job_id`): viven en la bitácora `postulacion_senal`, no en
   el registro por vacante. Mostrar señales huérfanas = mejora pendiente.

## Dónde estamos (una línea)

El **corpus quedó en 1.149 avisos**, todos analizados y evaluados por la
corrida vigente **`20261214_151849`**; **0 casos `educacion_no_confirmada`**;
el **barrido está endurecido y con tope** (reapertura CDP, reintento único,
pasada de recuperación, Workday sin repetir detalles conocidos y **máx. 5
detalles de refresco por sitio y barrido**). El **perfil se auto-completa desde
el CV** (nuevo, sin preguntar). Lo único que falta para el próximo
procesamiento es **IP limpia** (sonda de Workday; el 19-12 seguía castigada).

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-19) |
|---|---|
| Avisos | **1.149** (barrido 2026-12-14: 689 encontrados, **77 nuevos**, 612 duplicados) · el del 19-12 fue **0** (presupuesto agotado, no tocó datos) |
| Análisis | **1.149** evaluados · **3.859 requisitos** · **4 sin `codigo_canonico`** (en cola) |
| IA (skills/idiomas) | 2 corridas de Nemotron 120B (12-14): **209 avisos enriquecidos**, 1.832 llamadas, 888.192 tokens in / 793.720 out |
| **Dominios (regla C, capa 2)** | **2.190 filas** `job_dominio` (2.119 de `gemma4-e2b-qat` + 69 de Nemotron + 2 de Gemini) · **37 avisos sin dominio** (informativo, no bloquea) |
| **Corrida vigente Paso 5** | **`20261214_151849`**: **64 calificada** · 606 fuera_de_area · 222 revisar_a_mano · 149 datos_insuficientes · **69 descartada** · 39 sin_requisitos |
| `educacion_no_confirmada` | **0 abiertos** (el caso HPE cerró con vía `experiencia` clasificada por Nemotron 120B) |
| Firmas de educación | **24 en la BD** · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **42 firmas** (18 del corpus viejo ya no aplican) |
| **Vía alternativa (IA)** | `job_match_via_ia` con **8 clasificaciones** (7 Gemini 2.5 Flash + 1 Nemotron 120B): **6 con vía** (`experiencia`) · 2 sin vía |
| **Perfil** | **87 datos** (60 skill, 9 experience, 6 certification, 5 contact, **2 area**, 2 education, 2 language, 1 summary) · áreas `informatica` + `servicio_cliente` · **6 huecos de skill** (3 en área: `devops`, `ocr`, `mulesoft` vetado) |
| **Auto-resolver del CV** | `perfil_huecos.huecos_resueltos_por_cv` + `candidate_profile.encontrar_cv` + `ProfileStore.auto_completar_desde_cv` → con el CV real: **0 resueltos, 6 genuinos** |
| **Postulaciones** | **10 señales** en `postulacion_senal` (lector IMAP/Gmail + UI de configuración): Sysco/JLL/Abbott/HP/Feuji/Empresa Confidencial/Amazon · todas **sin casar** con el corpus · el registro por vacante (`postulacion`) queda vacío |
| BD | esquema **35** (36 tablas) · sin migración nueva desde el 2026-12-14 |
| Cola taxonomía | **2.145** variantes sin concepto (**2.960 → 2.145** con `taxonomy curate --apply` el 2026-12-19; NO es bug) |
| Nota de huecos críticos (035) | Tabla `job_nota_huecos` **0 filas** (bajo demanda). Informativa: **no toca** `job_match`, `viabilidad` ni el ATS |

## Perfil: el sistema resuelve, no pregunta

> Regla del usuario (2026-12-19): **"es algo que se debería resolver con el
> sistema, no puedes preguntarme por cada aviso"**. Por eso los huecos del
> perfil se **auto-completan desde el CV** en vez de pedirlos uno por uno.

- **Auto-resolver** (`src/jobpulse_v15/perfil_huecos.py`): para cada hueco,
  busca **toda la variante** del código canónico en el texto del CV con límites
  de palabra (`\b`) y devuelve la **evidencia literal** (70 chars de contexto).
  Si el CV lo menciona → se auto-llena; si **no** → es un **hueco genuino** (y
  no se pregunta).
- **Fuente del CV**: `candidate_profile.encontrar_cv()` toma el `.txt`/`.pdf`
  más reciente de `data/usuario/cv/` (hoy: `Giovanni_Vargas_CV_Soporte_Tecnico_ES.txt`,
  4.866 chars). Un CV ilegible **no bloquea** el diálogo.
- **UI**: `tabs/perfil.py::completar_perfil()` auto-llena **primero** y
  muestra **solo los genuinos**. `ProfileStore.auto_completar_desde_cv()` →
  `{"cv", "auto", "genuinos"}`.
- **Áreas**: se quedan en `informatica` + `servicio_cliente` (decisión del
  usuario). De los 6 huecos, solo `devops` (intel) y `ocr` (Maersk) están en
  `informatica`; `mulesoft` está en `ingenieria` → **vetado** (cerrarlo no
  movería nada).
- **Verificado**: el CV real **NO** menciona `devops`/`ocr`/`mulesoft`/
  `docker`/`kubernetes`/`ci-cd`/`pipeline` (0 hits) → los huecos son
  **genuinos**, no un fallo del extractor.

## Scraping: lo que falta (2026-12-15/16/19)

- **2026-12-15** (`pipe_20261215_084602`, 708.874 ms): recuperó **un** sitio
  (`workday-goddardenterprisesltd`, 9 avisos, 0 nuevos). **8 en `error`**, 3
  omitidos por 429, **0 detalles omitidos**.
- **2026-12-16 (sonda + cadencia + tope)**: sonda **8/9 en 429** (`unisys` en
  200) → el 429 tiene **dos capas** (global por IP + umbral por tenant).
  Reglas nuevas en `docs/SCRAPING.md`: **no reintentar un sitio el mismo día**
  y cadencia **cada 2-3 días, nunca semanal**. Además
  `scraper.MAX_DETALLES_POR_BARRIDO = 5` (con tests): parte el lote de **172
  detalles que vence el 12-19** en 4 barridos (97/49/18/8).
- **2026-12-19 (sonda + barrido fallido — lección nueva)**: sonda **2/9 en
  200** (`accenture`, `intel`), 7 en 429 → exit 2. Barré los 2 y **ambos
  fallaron**: `WorkdayFetchError: presupuesto de 429 agotado (120s)`,
  `found=0, new=0` (corpus intacto). **Conclusión: la sonda solo prueba el
  LISTADO; el listado da 200 cuando los DETALLES dan 429.** Documentado en
  `docs/SCRAPING.md` (sección de la sonda).
- **Los 3 arreglos del 2026-12-14 están implementados, con tests y
  documentados** (reapertura CDP + reintento único, pasada de recuperación,
  Workday sin repetir detalles conocidos). **No volver a tocarlos**; lo que
  falta es **IP limpia**, no código.

## Pendientes en orden

1. **Suite completa** `python -m pytest tests/ -q` solo si se toca código
   (**base 1603 + 2740 subtests**, 2026-12-19).
2. **Sonda Workday** (20-12 o cuando la IP se enfríe):
   `tools\sonda_workday_429.py`. **exit 0** = barrer. **exit 2** = no barrer
   hoy, re-sondar mañana. Si hay que probar, probar **UN** sitio y parar ante
   `presupuesto agotado` (el listado da 200 y los detalles 429).
3. **Procesar lo que traiga ese barrido**: `analisis` → `ia` → `reanalisis` →
   `backfill` → dominios → **Paso 5 (corrida nueva)** → `via` → `evidencia` +
   `verificar`.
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
   podrían clasificarse con Gemini 2.5 Flash cuando haya cuota (Gemini da
   503/429 a ratos; no es un bug nuestro).
8. **Postulaciones · señales huérfanas**: las 10 señales guardadas no casan con
   ninguna vacante del corpus (`casadas: 0`), así que viven en la bitácora
   `postulacion_senal` pero **no** aparecen en el registro por vacante
   (`postulaciones list`). Mostrarlas (aunque no estén en el corpus) sería una
   mejora aparte.
9. **Postulaciones · afinar clasificación**: los avisos en español («Aplicación
   recibida») no los catchan los patrones (están en inglés) y la prioridad de
   `recruiter_contact` (60) gana a `applied` (40) cuando el cuerpo trae
   «will be in touch». Varias salieron `recruiter_contact` donde cabría
   `applied`.
10. **Regla C · matching holístico** (pendiente de implementar, ver
    `docs/PLAN_MEJORAS.md` §6.4): decisión con todo el contexto de la oferta ×
    todo el contexto del CV, no requisito por requisito.

## Última sesión — qué se hizo y por qué (2026-12-19: auto-resolver del CV + taxonomía + sonda Workday)

> Objetivo del usuario: **encontrar los mejores puestos para el perfil** (plan
> `docs/PLAN_MEJORES_PUESTOS.md`), **sin depender del 429 de Workday** y **sin
> preguntarle por cada aviso** ("es algo que se debería resolver con el
> sistema"). Esta sesión trabajó el **perfil** (auto-resolver del CV), la
> **taxonomía** (higiene) y la **sonda de Workday** (que resultó ser
> incompleta).

| Se hizo | Por qué |
|---|---|
| **Auto-resolver de huecos del CV** (`perfil_huecos.huecos_resueltos_por_cv` + `HuecoResuelto` + `_variantes_del_codigo` + `_buscar_en_cv`) — con tests | El usuario **no quiere preguntas por aviso**: si el CV menciona el hueco (evidencia literal con límites de palabra) se auto-llena; si no, es **genuino** y se muestra solo. Sin esto, el diálogo de «Completar perfil» exigía datos uno por uno. |
| **`candidate_profile.encontrar_cv(directorio)`** (+ `DIRECTORIO_CV_USUARIO`): CV más reciente de `data/usuario/cv/` | El auto-resolver necesitaba **saber** dónde está el CV sin pedirlo. Hoy hay un `.txt` real de 4.866 chars. |
| **`ProfileStore.auto_completar_desde_cv(ruta_cv=None, *, directorio_cv=None)`** → `{"cv", "auto", "genuinos"}` (CV ilegible no bloquea) — con tests | Puente entre el módulo sin Tk y la UI. |
| **UI `tabs/perfil.py::completar_perfil()` integra el auto-resolver**: auto-llena **primero** y muestra **solo los genuinos** — con tests (127 UI + 43 huecos en verde) | Mismo criterio en CLI y UI. |
| **`taxonomy curate --apply`**: cola `concepto_no_normalizado` **2.960 → 2.145** (verificado en BD que `job_requirements` 3.859 y `concepto` 775 **intactos**) | Higiene de la taxonomía: **no** mueve el Paso 5 ni toca requisitos. Es la cola de variantes sin concepto. |
| **Análisis del perfil**: perfil sano (60 skill, 2 education, 2 language con `codigo_canonico`; `area`/`certification`/`experience` no lo necesitan) · distribución viabilidad `20261214_151849`: **aplicar 5 · revisar 5 · no_prioritario 379 · sin_datos 85 · veto 675** (§6 "en el filo" ✓) | Antes de auto-completar, verificar que el perfil está sano y qué movería cerrar huecos. |
| **De los 6 huecos de skill, solo 3 cuentan**: `devops` (intel) y `ocr` (Maersk) en `informatica`; `mulesoft` en `ingenieria` → **vetado**; `refrigeracion`/`capex`/`kyc` en áreas vetadas | Cerrarlos **no** movería nada si están fuera de área. |
| **Verificado: el CV real NO menciona los 6 huecos** (0 hits en `devops`/`ocr`/`mulesoft`/`docker`/`kubernetes`/`ci-cd`/`pipeline`) → auto-resolver da **0 resueltos / 6 genuinos** | Los huecos son **genuinos**, no un fallo del extractor. El auto-resolver funciona y decide bien. |
| **Sonda Workday 19-12: 2/9 en 200** (`accenture`, `intel`), 7 en 429 → exit 2. Barré los 2 y **ambos fallaron** (`presupuesto agotado`, `found=0, new=0`) | Lección nueva: **la sonda solo prueba el LISTADO; el listado da 200 cuando los DETALLES dan 429**. Un 200 en la sonda ≠ barrido viable. Documentado en `SCRAPING.md`. |
| **Suite completa en verde** (**1603 passed + 2740 subtests**, 985,90 s) y **push a GitHub** (`1e1101d`, con los 9 archivos del auto-resolver + docs; el usuario autorizó el push al cerrar) | La verificación del repo es la suite; el push deja el trabajo remoto sin pérdida. **+16 tests** sobre la base anterior (1587). |

## Sesión anterior — qué se hizo y por qué (2026-12-17: lector de correo + UI + sonda Workday)

| Se hizo | Por qué |
|---|---|
| **Lector de postulaciones por correo (IMAP/Gmail) arreglado** (`correo_postulaciones.py`): comillas en `X-GM-RAW`, `NameError part/parte` en el cuerpo multipart y duplicación plain+html — con tests | Sin comillas Gmail devolvía `BAD Could not parse command` y no leía nada; el `NameError` reventaba con el correo real (siempre multipart). |
| **Filtro de ruido de LinkedIn** (`postulaciones.py`): descarta remitentes de difusión y frases de conexión/mensaje/"open to work"/alerta — con tests | De 33 señales, ~30 eran ruido de LinkedIn. El filtro dejó 4 reales. |
| **Estado correcto de la postulación**: «your application was sent/**completed**» → `applied` — con tests | Las confirmaciones salían `interview` porque el cuerpo trae «next steps». |
| **Dominio `myworkday.com`** agregado a `DOMINIOS_PORTAL` — con test de regresión | La confirmación de **Sysco** venía de `sysco@myworkday.com`. Destapó 6 señales de Workday más. |
| **UI para configurar el acceso al correo** (pestaña Postulaciones): `ConfigurarCorreoDialog` + botón «Configurar correo» + `store.guardar_credencial_correo` (keyring) — con tests | La credencial solo se guardaba por CLI; ahora es un flujo de la UI. |
| **10 señales reales guardadas** (Sysco `applied`, JLL, Abbott ×2, HP, Feuji ×2, Empresa Confidencial, Amazon) — todas **sin casar** | El usuario postuló a Sysco y no aparecía; al arreglar el dominio quedó. Viven en la bitácora (ver §Pendientes 8-9). |
| **Sonda Workday 429 (2026-12-17): 7/9 en 429** → **no reintentar hasta el 2026-12-19** | La IP seguía castigada; reintentar el mismo día alarga el castigo. |
| **Test frágil del keyring aislado** (`test_cli_viabilidad.py`) | Al configurar la credencial real, ese test pasó a leer el buzón de verdad (red). |

## Sesión anterior — qué se hizo y por qué (2026-12-16: plan + sonda + tope + push)

| Se hizo | Por qué |
|---|---|
| **Restaurar `docs/PLAN_MEJORES_PUESTOS.md`** (borrado en la reestructura `92d7238`) y **actualizarlo** con las mediciones 2026-12-16 — commits `dede584` + `27ab887` | Es el plan del objetivo del usuario y lo referencian `PLAN_MEJORAS` y `checkpoint_objetivos`. |
| **Sonda de IP** (`tools/sonda_workday_429.py`, nueva, solo lectura): **8/9 en 429**, `unisys` en 200 | Sin medir no se sabía si la IP seguía castigada ni que el 429 tiene **dos capas**: global por IP + umbral propio por tenant. |
| **Tope de refresco**: `scraper.MAX_DETALLES_POR_BARRIDO = 5` + `repository.list_source_job_ids_vencidos` + `site_config["max_detalles_por_barrido"]` (0 = sin tope) — con tests | El lote de **172 detalles** del 12-12 bloqueó la IP y vencen **todos juntos el 12-19**: sin tope se repetiría el bloqueo. Con tope 5 el lote baja a ~97 y se disuelve en 4 barridos. |
| **Reglas de cadencia documentadas** (`SCRAPING.md`, `PIPELINE.md`, `AGENTS.md`): **no reintentar un sitio en error el mismo día** y Workday **cada 2-3 días, nunca semanal** | Era el error conceptual: "cada 7 días" suena conservador pero sincroniza todos los vencimientos. |
| **Suite completa en verde** (**1564 passed + 2740 subtests**, 883,09 s) y **push a GitHub** (`f249822`) | La verificación del repo es la suite; el push deja el trabajo remoto sin pérdida. |

## Qué NO rehacer (ya está completo)

- **El auto-resolver del CV (2026-12-19)**: `perfil_huecos.huecos_resueltos_por_cv`,
  `candidate_profile.encontrar_cv`, `ProfileStore.auto_completar_desde_cv` y la
  integración en `tabs/perfil.py::completar_perfil()` están implementados con
  tests. **No preguntar caso por caso** por los huecos del perfil (el usuario
  pidió que el sistema lo resuelva). **No revertir** a un diálogo que pide los
  datos uno por uno.
- **La curación de taxonomía (2026-12-19)**: `taxonomy curate --apply` dejó la
  cola en **2.145** (desde 2.960). **No** re-hacer el `curate` a mano ni
  insertar conceptos por SQL. Si se cura de nuevo: re-analizar con
  `enrich requirements-source --apply` **antes** del backfill y del Paso 5.
- **La lección de la sonda (2026-12-19)**: **la sonda NO garantiza el
  barrido** (listado 200 ≠ detalle 200). Documentado en `docs/SCRAPING.md`.
  **No** confiar en un 200 de la sonda para barrer el grupo entero.
- **El lector de postulaciones por correo (2026-12-17)**: el filtro de ruido de
  LinkedIn, las comillas en `X-GM-RAW`, el arreglo del `NameError part/parte`,
  la preferencia de texto plano en multipart y el dominio `myworkday.com` están
  implementados con tests. **No revertir**.
- **La UI de configuración del correo (2026-12-17)**: `ConfigurarCorreoDialog`
  + `store.guardar_credencial_correo` + botón «Configurar correo». La
  app-password va al **keyring de Windows**, nunca al repo ni a texto plano.
- **El tope de refresco, la sonda y la cadencia (2026-12-16)**:
  `MAX_DETALLES_POR_BARRIDO = 5`, `list_source_job_ids_vencidos` y
  `tools/sonda_workday_429.py` están implementados con tests y documentados.
  **No revertir** ni "optimizar" el tope (subirlo para acabar más rápido vuelve
  a disparar el 429). **No reintentar Workday en el mismo día** que la sonda
  dio 429.
- **El plan de mejores puestos (2026-12-16)**: restaurado y actualizado.
  **No volver a borrar** `docs/PLAN_MEJORES_PUESTOS.md`.
- **El benchmark de modelos locales (2026-12-15)**: medido y documentado en
  `docs/IA_ENRIQUECIMIENTO.md` §Benchmark de modelos locales y
  `docs/REGLAS_NEGOCIO_EDUCACION.md` §R6.2.1. **No volver a descargar ni a
  medir** LFM3, LFM2.5, MiniCPM5, Nanbeige, K2 Horizon ni Nemotron 3 Nano:
  **ninguno reemplaza al E2B canónico**.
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
  **refinamiento** (37 avisos sin dominio), no construcción. **La capa
  holística (Regla C completa) sigue pendiente** (§Pendientes 10).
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
