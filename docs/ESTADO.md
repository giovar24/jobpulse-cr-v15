# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-08 (regla C conectada de punta a punta: capas 1-3 + pase IA
> completo + corrida nueva del Paso 5 medida)**.

## Cómo retomar (próxima sesión)

1. **Verificar la suite antes de tocar nada**: `python -m pytest tests/ -q`
   (~21 min; cada test crea una BD temporal con 33 migraciones). Última
   corrida completa: **1447 passed + 2689 subtests** (2026-12-08, 21m38s,
   con todas las reglas C y el ancla de texto incluidos).
2. Después: seguir con "Pendientes en orden" de abajo (firma HPE → deuda del
   pase IA → Workday 429 → taxonomía).

## Dónde estamos (una línea)

Corpus reconstruido desde cero (**697 avisos**), pipeline completo procesado
desde la UI v2. **Corrida vigente del Paso 5: `20261208_113924`** (evidencia
**TODO CUADRA**, 76 literales). **La regla C está CONECTADA y medida**: el
perfil y las ofertas hablan por **dominios** (688/697 ofertas clasificadas
por IA con cita literal), la experiencia se evalúa en el dominio que pide el
aviso (nunca la suma total) y la clasificación de la oferta está **anclada al
texto**. Criterio de aceptación cumplido: **`descartada` 47 → 47** y Amazon
**sin descartar** (puntaje 0.25). **Solo queda 1 caso
`educacion_no_confirmada`** (HPE): espera la **firma** de la 2ª persona.

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-08, cierre de sesión) |
|---|---|
| Avisos | **697** (barrido desde la UI v2: 129 sitios activos, 124 sin error) |
| Análisis | 697/697 vigentes · **2.713 requisitos** · 1 sin `codigo_canonico` (`skill:matlab`, en cola) |
| IA local | Gemma 4 E2B QAT · pase de dominios **completo 2026-12-08** (696 consultas, ~2 h): **687 guardados** + 1 ya clasificado = **688/697 ofertas** (9 sin dominios: la IA no vio ninguno). Snapshot de enriquecimiento sin cambios desde 2026-12-05: **541 huecos críticos**, **0 recuperables críticos**; `work_mode` en **309 `unknown`** |
| **Regla C (capas 1-3)** | ✅ **Conectada**: catálogo `dominio` 22 + `dominio_alias` 149 + `dominio_grupo` 5/17 + hechos `profile_fact_dominio` 29 + oferta `job_dominio` 1401 filas. Motor: requisito × dominio por **cita literal** (fallback alias, **nunca** la suma total), mínimo estricto, ancla al `text_hash`. Detalle: `PLAN_MEJORAS.md` §6.4 · `ESTRUCTURA_BD.md` §4.9 |
| **Corrida vigente Paso 5** | **`20261208_113924`** (697 evaluadas): 22 calificadas · 365 fuera_de_area · 47 descartadas · 139 revisar_a_mano · 124 datos_insuficientes. Cambio vs. `20261206_091519`: **11 cambios, todos → `datos_insuficientes`**, **`descartada` sin cambios (47)** — la experiencia ya no se cuenta por la suma global. Amazon sigue `revisar_a_mano` / puntaje 0.25 |
| `educacion_no_confirmada` | **1 caso abierto** (`workday-TnF-Manager-Systems---Software_1214477-2` — HPE): la IA confirmó que su "or equivalent" es **OTRO TÍTULO** (puesto senior de gestión de ingeniería: 8+ años liderando equipos) → espera la **firma** de la 2ª persona. Hoja: `docs/PASO5_REVISION_PENDIENTES.md` |
| Firmas de educación | **23 en la BD** (22 `no_bloqueo` + 1 `bloqueo_real`) · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **41 firmas** (las 18 con texto cambiado del corpus reconstruido **no aplican**) |
| Viabilidad | Corrida `20261208_113924`: Amazon sigue en `no_prioritario` (sin descartar, ajuste bajo) |
| Evidencia | `PASO5_EVIDENCIA_2026-12-08.md` · verificar: **TODO CUADRA** (76 literales + 23/23 firmas). Se borró la de 2026-12-06 (solo queda la vigente) |
| BD | esquema **33** · 35 tablas · `db check` ok · backups: `pre_relanzamiento_2026-12-03.db`, `pre_firma_16_2026-12-03.db`, `pre_030_20261205.db`, `pre_031_20261205.db`, `pre_paso5_20261205.db`, `pre_firma_amazon_20261206.db` |
| Cola taxonomía | **2.313** variantes sin concepto (se atiende con `taxonomy curate`, NO es bug) |
| **Vía alternativa (IA)** | `job_match_via_ia` con **3 clasificaciones** (Gemini 2.5 Flash): 1 con vía de experiencia · 2 sin vía. Correr: `run_via_alternativa.py --proveedor google --modelo gemini-2.5-flash`; ver: `jobpulse-v15 via list` |

## Scraping (detalle en `docs/SCRAPING.md`)

- **Funciona**: las 14 plataformas. El barrido del 2026-12-03 (desde la UI v2)
  dejó 697 avisos nuevos, 0 duplicados, 124/129 sitios sin error.
- **Pendiente**: **5 sitios Workday en HTTP 429** (accenture, astrazeneca,
  fourseasons, gsknch, roche) — reintentar con IP fría (otro día).
- **Salud**: 71 sitios `zero_results` · 53 `ok` (revisar los `zero_results`
  cuando se pueda).
- **No revertir**: ritmo 8 s de Workday, pausa 15 s entre sitios de la misma
  plataforma, `location=country_query` de LinkedIn, respaldo de fragmentos,
  reintentos SSL de Recruitee (mediciones en `SCRAPING.md`).

## Pendientes en orden

1. **El 1 `educacion_no_confirmada` que queda** (`workday-TnF-Manager-Systems---Software_1214477-2` — HPE): la IA confirmó que su "or equivalent" es **OTRO TÍTULO** → espera la **firma** de la 2ª persona (`jobpulse-v15 decision sign`). La hoja está en `docs/PASO5_REVISION_PENDIENTES.md`. (Los otros 2 ya no están: Amazon firmado y `workday-Senior-Client-Services-Executive` con vía de experiencia.)
2. **Deuda del pase IA que sigue abierta**:
   - **P5 · skills como frases**: 979 de 5.234 skills tienen >3 palabras y no
     son encolables en la taxonomía (`conceptos.MAX_PALABRAS_VARIANTE`).
   - **P6 · salarios basura**: `_RE_SALARIO_FALSO` solo atrapa `₡1 - ₡1`
     exacto; hay ~18 filas CRC con `salary_min < 1000` (`₡1`, `₡100`…).
   - **P8 · `languages` ya guardados**: las 2 filas con lenguajes de
     programación/lugares no se re-extraen porque `languages` no está vacío.
   - **P9 · punto ciego de `avisos_con_campos_sin_integrar`**: puede dejar
     avisos sin re-analizar; revisar antes de confiar en el re-análisis.
3. **Re-barrido de los 5 Workday en 429** (otro día, IP fría).
4. **Taxonomía**: `taxonomy curate --apply` (reconstruye la cola; después de
   curar hay que **re-analizar los avisos que ya integraron skills** con
   `enrich requirements-source --apply`, antes del backfill y del Paso 5).
5. **Refinamiento opcional de la capa 2**: las **9 ofertas sin dominios** (la
   IA no vio ninguno: `elempleo-879538`, `procomer-5630`, 3 `workday-*` HR,
   `workday-Payroll-Implementation…`, `workday-Sr-Packaging-Engineer`,
   `workday-Supervisor-de-Produccion-T2`, `recruitee-transperfect-2754024`)
   podrían re-consultarse con **Gemini 2.5 Flash** (mejor en medición que el
   E2B: 18/18 vs 12/18 en vía alternativa) cuando haya cuota —
   `run_dominios.py --job <id> --proveedor google --modelo gemini-2.5-flash
   --confirmar-externo`. Opcional: reclasificar los ~688 con Gemini para
   comparar calidades (E2B sobre-clasifica con pesos bajos: inocuo).
6. **Gemini saturado hoy** (503 "high demand" + 429): no es un bug nuestro;
   reintentar otro día.
7. Postulaciones: la pestaña nueva de la UI v2 está lista (tablas
   `postulacion` + `postulacion_senal`); sin datos de uso todavía.

> **Descartado (2026-12-04)**: el borrador de reglas con las etiquetas
> "Elegible por equivalencia" / "No cumple título" / "Verificar con
> reclutador" y la sección "Reglas de honestidad al redactar" **no se
> implementará**: era de una herramienta de **repostreo de CV**, no de este
> proyecto. No volver a pedir el texto truncado ni a buscar dónde encajar esas
> etiquetas.

## Última sesión — qué se hizo y por qué (2026-12-08, regla C de punta a punta)

| Se hizo | Por qué |
|---|---|
| **Capas 1-3 de la regla C conectadas al motor** (migraciones **032/033**, esquema **33**, 35 tablas): catálogo `dominio` + alias + **grupos ponderados** + hechos `profile_fact_dominio` + oferta `job_dominio`; `matching` empareja cada requisito con los dominios **cuya cita casa con su evidencia** | Decisión del usuario 2026-12-06 (opción C): *"la decisión se toma con todo el contexto de la oferta × todo el contexto del CV"*. Los grupos existen porque medido **sin ellos** el motor degradaba 15 avisos (2 degradaciones): el mapa de dominios es más fino que el mercado |
| **Pase IA completo de dominios: 688/697 ofertas** (`run_dominios.py`, E2B local, ~2 h, commit cada 10) | La IA **clasifica** qué dominio pide cada aviso (con años + peso + **cita literal**); la **regla** decide; la IA **nunca descarta**. Gemini saturado (503+429) → E2B local (citas 100% literales en medición; sobre-clasifica con pesos bajos, inocuo) |
| **Tres bugs medidos y corregidos**: (a) `normalizar` no plegaba acentos → *"atención al cliente"* nunca casaba con el alias; (b) el hecho `total` del perfil se asignaba a dominios (arrastraba `administracion` por *"administración de Active Directory"*); (c) `dominios_del_aviso` era código muerto (0 llamadores, su docstring advertía que el fallback era ruidoso) | (a) 161 → 152 requisitos de experiencia sin dominio resueltos solo por el pliegue; (b) la suma global no es un puesto; (c) trampa para el futuro: hacía exactamente lo que la regla C corrige |
| **Ancla de texto en `job_dominio`** (hallazgo de la sesión): `dominios_de_oferta` solo aplica filas cuyo sha256 casa con el texto **actual** del aviso, y `ofertas_clasificadas` hace que el pase **re-consulte** los avisos re-raspados | Mismo criterio que la firma y la vía alternativa. Sin el salto corregido, un aviso con texto cambiado quedaba **ni aplicado ni re-consultado**: sin dominios para siempre. Verificado contra la BD real: **181/181 hashes** casan |
| **Corrida nueva del Paso 5** `20261208_113924` + evidencia + verificación + hoja de pendientes | Regla dura: cada cambio de regla = **corrida nueva** (nunca `UPDATE`). **Criterio de aceptación cumplido**: `descartada` **47 → 47** (cero descartes nuevos) y Amazon **sin descartar** (`revisar_a_mano`, puntaje 0.25). Los **11 cambios** son todos `→ datos_insuficientes`: su experiencia ahora se evalúa en el dominio pedido y la suma global ya no infla la cobertura. `verificar_evidencia.py`: **TODO CUADRA** (76 literales + 23/23 firmas) |
| Tests: `test_dominios.py` (44) + `test_dominios_ia.py` (26) + tanda focal **183 passed** + suite completa **1441 passed + 2689 subtests** (previa al ancla) | Fijar lo determinista: resolver por alias con acentos, asignación del perfil (sin `total`), ancla de texto (vigente/cambiado/sin hash), salto del pase con re-consulta, mínimo estricto y la regla "la IA nunca descarta" |
| Docs: `AGENTS.md` (esquema 33, núcleo con `dominios.py`/`dominios_ia.py`, sección Regla C), `PIPELINE.md` (**paso 6-ter**), `ESTRUCTURA_BD.md` (§4.9 + §5 instantánea nueva), `PLAN_MEJORAS.md` (§6.4 estado + medición) · bitácora: sesiones 12-03→12-06 archivadas en `docs/bitacora/HANDOFF_SESION_2026-12-03_2026-12-06.md` | Lo que debe sobrevivir: **por qué** cada capa existe, dónde se mide y qué NO rehacer. `ESTADO.md` se reescribe entero (regla del archivo); la historia queda en la bitácora |

### La regla C queda así (resumen para la próxima sesión)

- **Capa 1 (regla, determinista)**: `dominios.py` — alias con plegado de
  acentos, grupos con peso, años por dominio en el perfil
  (`jobpulse-v15 dominio list/asignar`). Hechos sin dominio → el motor
  conserva el comportamiento anterior (**nunca se pierde información**).
- **Capa 2 (IA, clasifica)**: `dominios_ia.py` + `run_dominios.py` →
  `job_dominio` anclado al `text_hash`. **Ya clasificado se salta**;
  `--reclasificar` lo vuelve a consultar; un aviso con texto cambiado se
  re-consulta **solo**.
- **Capa 3 (regla, decide)**: `matching.dominios_item_requisito` — el
  dominio aplica a un requisito si su **cita** casa con la **evidencia**;
  si no, alias sobre la evidencia; **nunca** la suma total. Años en el
  dominio < mínimo → `faltante`/`no_verificable` (baja el ajuste, **jamás
  `descartada`**).
- **Capa 4 (firma)**: solo lo que la regla no puede decidir (hoy: el caso
  HPE).

## Qué NO rehacer (ya está completo)

- **La regla C, capas 1-3 (2026-12-08)**: implementadas, medidas y
  commiteadas (`3046788`). No volver a construir el catálogo de dominios,
  el resolver de alias, la clasificación IA ni el emparejamiento por cita.
  Lo que falta es **refinamiento** (9 ofertas sin dominios, posible
  comparación con Gemini), no construcción. Plan y estado:
  `PLAN_MEJORAS.md` §6.4.
- **La medición de la regla C**: criterio de aceptación **cumplido**
  (`descartada 47→47`, Amazon sin descartar con puntaje 0.25). No repetir
  la corrida "para confirmar": está en `ESTRUCTURA_BD.md` §5 y en la
  evidencia `PASO5_EVIDENCIA_2026-12-08.md`.
- **Los tres bugs de la capa 1** (acentos, hecho `total`, código muerto):
  corregidos con tests. Si un alias "no casa", mirar `normalizar` y
  `_plegar_acentos` antes de culpar al resolver.
- **La limpieza + barrido + pipeline desde la UI v2** (2026-12-03): hechos de
  punta a punta sobre los 697 avisos. No repetir salvo que se scrapeen avisos
  nuevos (solo los pasos sobre lo nuevo).
- **Las firmas educativas** (23 en la BD; hoja canónica con 41): están en la BD
  y en `docs/PASO5_FIRMA_EDUCACION.json`. Si un `clean_run.py SI` borra
  `job_match_decision`, restaurarlas con `decision sign --file
  docs/PASO5_FIRMA_EDUCACION.json` (aplica solo las firmas cuyo texto siga
  idéntico: las 18 del corpus viejo ya **no aplican** porque el texto cambió).
- **La regla de vía alternativa**: ya está en el código
  (`matching.evaluar_educacion_con_decision`, `viabilidad.es_knockout`) y
  documentada en `docs/REGLAS_NEGOCIO_EDUCACION.md` (R6) y
  `docs/MOTOR_VIABILIDAD.md`. No volver a discutir el `no_bloqueo`: está
  firmado y medido.
- **La vía alternativa clasificada por IA (2026-12-05)**: ya está CONECTADA
  (`job_match_via_ia` + `matching.evaluar_educacion` + `run_via_alternativa.py`).
  No volver a "descubrir" que el regex no distingue "or equivalent experience"
  de "or equivalent field of study": **medido**, y por eso existe la IA. No
  volver a inventar un clasificador de "equivalencia" propio: el discriminador
  es `via_alternativa.py`, con su prompt y su validación de cita literal.
- **La firma de Amazon (2026-12-06)**: ya está en la BD y en la hoja canónica
  (41 firmas). **No volver a discutir** si ese caso descarta: el veredicto es
  `no_bloqueo` y el criterio está escrito con las dos citas literales. Es
  además el **caso de calibración** de la regla C: sin descartar, con ajuste
  bajo por los requisitos de *desarrollo de software*.
- **La decisión de la "regla C" (2026-12-06)**: el usuario descartó las
  opciones conservadoras/liberal por puras y eligió la **más equilibrada**
  (concepto + regla con umbrales + firma para lo que no se puede decidir).
  No volver a proponer "cuánto vale el equivalente" como un número global:
  **no lo hay**, y esa era la raíz de la ambigüedad.
- **Los embeddings NO se reinstalan** (decisión 2026-12-06): sirven como
  mapa de dominios, no como juez (`PLAN_MEJORAS.md` §6.3).
- **La regresión de scraping del 2026-12-01** (tests en verde).
- **ANE**: sesión restaurada y guardada (`data/usuario/sesiones/ane.json`); si
  vuelve a caducar, `login_ane.py --mantener-abierto` y barrer de inmediato.
- **La investigación de Ollama Cloud**: ya se sabe que la clave existe y es
  válida, y que el bloqueo es de **créditos**, no de modelo. No volver a
  probar 58 variantes; solo avisar al usuario si compra créditos o subscribe
  (`ollama.com/plans`: Pro $20/mes = $60 de créditos).
- **El benchmark del detector de vía alternativa**: está en
  `docs/REGLAS_NEGOCIO_EDUCACION.md` §R6.2 con la verdad de referencia. Para
  volver a medir, cambiar el prompt o el modelo y reetiquetar solo los casos
  que cambien.
- **Las etiquetas "Elegible por equivalencia" / "No cumple título" /
  "Verificar con reclutador"** (descartadas el 2026-12-04): eran de una
  herramienta de **repostreo de CV**, ajena a este proyecto. No hay que
  implementarlas ni preguntar por la sección truncada.
- **El apagado remoto de la UI v2** (`ui_apagado.py` + `ui status` / `ui stop`):
  ya está implementado, probado end-to-end y documentado. No rehacer el
  mecanismo ni volver a preguntarse si conviene una señal: en Windows
  `os.kill(SIGINT)` **mata** el proceso y la seña en archivo es la única vía
  de cierre ordenado.
- **El pase de IA destrabado (2026-12-04)**: `region` ya es crítico en el
  extractor y en el SQL; el veredicto cuenta solo huecos recuperables
  (`_sin_dato`); los estancados se persisten por hash de texto. No volver a
  "arreglar" el `atascado` contando huecos que la fuente no publica: el
  snapshot ya separa `huecos_recuperables` de `huecos_sin_dato`.
- **La normalización de lo que devuelve la IA (2026-12-05)**: `employment_type`
  (mapa canónico + migración **030**), `languages` (solo idiomas de la
  taxonomía) y `work_mode` por patrones literales. No volver a guardar la
  respuesta del modelo tal cual; si se añade un patrón o se cambia un prompt,
  la huella de `ia_estancados.json` invalida el archivo sola (no borrarlo a
  mano).
- **La limpieza de caché IA**: implementación única `caches.limpiar_ia`
  (solo `[0-9a-f]{32}.json`), expuesta en `jobpulse-v15 ia limpiar-cache` y
  en `run_enriquecimiento.py`. No duplicar el borrado ni usar `*.json` a
  secas (borraría archivos ajenos del usuario).
