# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-11 (nota informativa de huecos críticos: combinación A + C de R7,
> migración 035)**.

## Cómo retomar (próxima sesión)

1. **Verificar la suite antes de tocar nada**: `python -m pytest tests/ -q`
   (~13 min; cada test crea una BD temporal con 35 migraciones). Última
   corrida completa: **1511 passed + 2727 subtests** (2026-12-11, 13m08s,
   con la nota de huecos críticos — migración 035).
2. Después: seguir con "Pendientes en orden" de abajo (P9 → Workday 429 →
   taxonomía).

## Dónde estamos (una línea)

Corpus reconstruido desde cero (**697 avisos**), pipeline completo procesado
desde la UI v2. **Corrida vigente del Paso 5: `20261210_230315`** (evidencia
**TODO CUADRA**, 76 literales + **24/24 firmas**). **P8 cerrado** (idioma).
**0 casos `educacion_no_confirmada`**: el último (HPE) se firmó `no_bloqueo`
el 2026-12-10 → el hueco educativo queda `faltante` y la vacante **no** se
descarta. **R7 cerrado (2026-12-11): no se implementa el compendio de
conocimientos por título**; el equivalente se evalúa por los **dominios del
aviso** y el título solo es un **prior** (§R7 · `PLAN_MEJORAS.md` §6.5).
Sobre ese cierre se añadió la **nota informativa de huecos críticos**
(combinación A + C, migración 035): la **regla** calcula el hueco, la IA solo
lo **explica** con cita literal, y **no toca** `job_match`, `viabilidad` ni el
ranking ATS (§R7.1 · `ESTRUCTURA_BD.md` §4.14).

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-11) |
|---|---|
| Avisos | **697** (barrido desde la UI v2: 129 sitios activos, 124 sin error) |
| Análisis | 697/697 vigentes · **2.740 requisitos** (antes 2.713) · 1 sin `codigo_canonico` (`skill:matlab`, en cola) |
| **Idiomas (P8)** | ✅ **Cerrado**: los 3 avisos reprocesados. El extractor recorta la descripción a **2000 chars** y la sección de requisitos va al **final** → la mención del idioma caía fuera (medido: el «C1» de Indeed en la posición 2292 de 5191; el «English and Spanish» del Workday en la 5940 de 7595). Solución: `idiomas.contexto_idioma()` (el fragmento alrededor de la mención, como `salario.contexto_salario()`). El **nivel** lo decide el **texto**, no el modelo (`idiomas.niveles_declarados_en_texto`): el E2B local **inventaba** «B2» donde el texto no dice nivel. |
| **Regla de idioma (motor)** | ✅ Corregido el bug del **stem**: `\b(…|communicat|…)\b` **no** casaba con «communicate» (el `\b` final exige palabra completa) → el aviso de Workday quedaba **sin requisito de idioma**. Medido sobre los 697 avisos: **4 requisitos ganados, 0 perdidos, 0 degradaciones** de `required` → `ambiguous`, y **39** que pasaron de `ambiguous` a `required`. |
| IA local | Gemma 4 E2B QAT · pase de dominios **completo 2026-12-08** (696 consultas, ~2 h): **687 guardados** + 1 ya clasificado = **688/697 ofertas** (9 sin dominios: la IA no vio ninguno). |
| **Regla C (capas 1-3)** | ✅ **Conectada**: catálogo `dominio` 22 + `dominio_alias` 149 + `dominio_grupo` 5/17 + hechos `profile_fact_dominio` 29 + oferta `job_dominio` 1401 filas. Motor: requisito × dominio por **cita literal** (fallback alias, **nunca** la suma total), mínimo estricto, ancla al `text_hash`. Detalle: `PLAN_MEJORAS.md` §6.4 · `ESTRUCTURA_BD.md` §4.9 |
| **Corrida vigente Paso 5** | **`20261210_230315`** (697 evaluadas): **25 calificadas** · 365 fuera_de_area · **47 descartadas** · 140 revisar_a_mano · 120 datos_insuficientes. Cambio vs. `20261210_220813`: **1 aviso** (HPE, `educacion_no_confirmada` → `educacion_no_cumple`), **`descartada` 47 → 47**, 0 cambios de puntaje. |
| `educacion_no_confirmada` | **0 casos abiertos** (HPE firmado `no_bloqueo` el 2026-12-10: su «or equivalent» abre vías no universitarias → el hueco queda `faltante`, la vacante NO se descarta). **R7 cerrado (2026-12-11)**: el compendio por título **no se implementa**; el equivalente se evalúa por dominios del aviso (§R7 · `PLAN_MEJORAS.md` §6.5). |
| Firmas de educación | **24 en la BD** (23 `no_bloqueo` + 1 `bloqueo_real`) · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **42 firmas** (18 del corpus viejo ya no aplican: su texto cambió) |
| Viabilidad | Corrida `20261210_230315`: Amazon sigue en `no_prioritario` (sin descartar, ajuste bajo) |
| Evidencia | `PASO5_EVIDENCIA_2026-12-10.md` (corrida `20261210_230315`) · verificar: **TODO CUADRA** (76 literales + **24/24 firmas**). Se sobrescribió la del mismo día (solo queda la vigente) |
| BD | esquema **35** (36 tablas, 46 índices — **migración 035**: `job_nota_huecos`, la nota informativa de huecos críticos) · `db check` ok · backups: `pre_relanzamiento_2026-12-03.db`, `pre_firma_16_2026-12-03.db`, `pre_030_20261205.db`, `pre_031_20261205.db`, `pre_paso5_20261205.db`, `pre_firma_amazon_20261206.db`, `pre_p6_p8_20261210.db`, `pre_p8_languages_20261210.db` |
| Cola taxonomía | **2.313** variantes sin concepto (se atiende con `taxonomy curate`, NO es bug) |
| **Vía alternativa (IA)** | `job_match_via_ia` con **3 clasificaciones** (Gemini 2.5 Flash): 1 con vía de experiencia · 2 sin vía. Correr: `run_via_alternativa.py --proveedor google --modelo gemini-2.5-flash`; ver: `jobpulse-v15 via list` |
| **Nota de huecos críticos (035)** | **NUEVA (2026-12-11)**: tabla `job_nota_huecos` + módulo `nota_huecos.py` + botón en el detalle de la vacante (UI v2) + script `run_nota_huecos.py`. **Informativa, no vinculante**: la regla calcula los huecos (dominios del aviso vs. perfil), la IA solo redacta con cita literal; ancla doble `text_hash` + `perfil_hash`. `job_nota_huecos` = 0 filas hasta que alguien pulse «Generar nota (IA)». |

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

1. **P9 · punto ciego de `avisos_con_campos_sin_integrar`** (latente, **0
   activos**): la SQL solo revisa los avisos con **0** requisitos
   `source_field`, así que los que ya tienen alguno nunca se verifican.
   Medido el 2026-12-09: los 642 verificados uno por uno, **0 con análisis
   obsoleto** (el dato está correcto). El riesgo es para futuros scrapes:
   conviene ampliar la SQL.
2. **Re-barrido de los 5 Workday en 429** (otro día, IP fría).
3. **Taxonomía**: `taxonomy curate --apply` (reconstruye la cola; después de
   curar hay que **re-analizar los avisos que ya integraron skills** con
   `enrich requirements-source --apply`, antes del backfill y del Paso 5).
4. **El truncado de 2000 chars es un patrón sistémico**: el **salario** y el
   **idioma** ya lo resolvieron con su `contexto_*`. **Skills** y los demás
   campos siguen viendo solo el recorte: si aparece un caso, la solución es
   otro `contexto_*` (no un parche por aviso).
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

> **Cerrado (2026-12-11)**: el **compendio de conocimientos por título** ya no
> es un pendiente; se decidió **no implementarlo** (§R7). Ver «Qué NO rehacer».

> **Descartado (2026-12-04)**: el borrador de reglas con las etiquetas
> "Elegible por equivalencia" / "No cumple título" / "Verificar con
> reclutador" y la sección "Reglas de honestidad al redactar" **no se
> implementará**: era de una herramienta de **repostreo de CV**, no de este
> proyecto. No volver a pedir el texto truncado ni a buscar dónde encajar esas
> etiquetas.

## Última sesión — qué se hizo y por qué (2026-12-11, 2ª parte: nota de huecos críticos)

> Cerrado R7 (no compendio), el usuario pidió la combinación **A + C**: no hay
> compendio por título, pero sí una **nota informativa** que le diga a la
> persona qué conocimiento puede faltarle. Decidido: **bajo demanda**, con el
> **proveedor configurado en la UI**, visible en el **detalle de la vacante**.

| Se hizo | Por qué |
|---|---|
| **Migración 035** (`035_job_nota_huecos.sql`): tabla `job_nota_huecos` (job_id PK, `text_hash`, `perfil_hash`, `modelo`, `fecha`, `estado`, `resumen`, `notas_json`) + índice por fecha | Guardar la nota por aviso con **ancla doble**: si cambia el texto del aviso **o** el contenido del perfil, la nota es obsoleta y se regenera. |
| **Módulo único `nota_huecos.py`**: `calcular_huecos` (regla, reutiliza `dominios.anios_por_dominio` / `anios_por_grupo` / `hechos_por_dominio`), `validar_informe` (cita literal obligatoria), `_nota_de_regla` (respaldo determinista), `generar_nota` | La **regla** calcula el hueco; la IA **solo redacta**. Sin cita literal el ítem de la IA se descarta y queda la nota de respaldo: **ningún hueco se pierde** y la IA no inventa. |
| **UI v2**: sección «Conocimientos críticos a revisar» en el detalle de la vacante, badges CRÍTICO/SECUNDARIO, citas, pie «informativa: no cambia el veredicto», botón «Generar nota (IA)» en hilo con `ia_servidor.asegurar_servidor` + confirmación de privacidad si el proveedor es externo | Que la persona vea el hueco **en contexto** y no como un veredicto. Reutiliza el mismo flujo de IA de las otras pestañas (no se arranca nada local si el endpoint es externo). |
| **Bug latente corregido en el detalle de Vacantes**: `seccion()` creaba el marco y lo devolvía **sin `pack`** → todo el panel de detalle estaba creado pero **invisible** | Al añadir la sección nueva se detectó que las secciones existentes tampoco se veían. Una línea (`marco.pack(fill="x")`) las hace visibles todas. |
| **Script `run_nota_huecos.py`** (`--job`, `--listar`, `--forzar`, `--confirmar-externo`) + documentación en `PIPELINE.md` | Equivalente de CLI/pruebas del botón de la UI; misma implementación, sin duplicar lógica. |
| **`clean_run.py`**: añadidas `job_match_via_ia`, `job_dominio` y `job_nota_huecos` a `TABLES_TO_CLEAR` | Borran `jobs` con `foreign_keys = OFF`: esas tres tablas cuelgan de `jobs` y quedaban **huérfanas** (rompían `db check`). Las dos primeras ya faltaban desde las migraciones 031/032. |
| **BD real migrada a 35** (`run_nota_huecos.py --listar` la inicializa; la UI y el CLI también migran al abrir) | `db check` ok, 0 violaciones FK, `job_nota_huecos` = 0 filas hasta generar la primera nota. |
| **Tests**: `tests/test_nota_huecos.py` (16: regla, citas, respaldo, vigencia por aviso/perfil, **aislamiento de `job_match`**, cobertura sin mínimo de años), 2 nuevos en `test_ui_v2.py` (secciones empaquetadas + placeholder informativo), aserciones de versión **34 → 35** en `test_migraciones.py` y `test_pipeline_metricas.py` | Fijar que la nota **no cambia ningún veredicto** y que el detalle se ve. |
| **Sin corrida nueva del Paso 5 ni pase de 697 llamadas** | La nota es informativa: no cambia reglas del motor. Se genera por aviso, bajo demanda. |

## Última sesión — qué se hizo y por qué (2026-12-11: R7, el compendio por título)

> La pregunta de negocio que quedó abierta al firmar HPE era **qué contiene
> cada grado**. Se decidió **no construir el compendio** y cerrar R7.

| Se hizo | Por qué |
|---|---|
| **R7 cerrado: NO se implementa el compendio por título** (`REGLAS_NEGOCIO_EDUCACION.md` §R7 + `PLAN_MEJORAS.md` §6.5) | El compendio por título es el artefacto equivocado: el título no determina el conocimiento (mismo nombre, planes distintos), el espacio es ilimitado (título × institución × versión × énfasis) y la persona no necesita el grado completo sino lo que **ese aviso** pide. |
| **El "compendio por empleo" ya existe**: capa 2 (`job_dominio` con cita literal, **688/697** avisos) + capa 3 (`matching.dominios_item_requisito`) | Reutilizar lo construido en vez de una taxonomía paralela: el título queda como **prior** y la suficiencia se decide con la **evidencia del perfil** por dominio. |
| **Solo docs: sin migración ni corrida del Paso 5** | No cambia ninguna regla del motor. El hueco educativo sigue `faltante` (penaliza el ajuste) y el **campo del título** se sigue cerrando con la **firma** de la 2ª persona. |
| **Disparador para reabrirlo, medido**: un aviso donde el hueco educativo sea la **única diferencia** entre `aplicar`/`revisar` y `no_prioritario` | Evita reabrir la discusión por inercia; si algún día se justifica, será un mapa `título → dominios` (familia, sobre los 22 dominios), no una enciclopedia. |

## Última sesión — qué se hizo y por qué (2026-12-10, 4ª parte: la firma de HPE)

> El único caso `educacion_no_confirmada` que quedaba era HPE
> (`workday-TnF-Manager-Systems---Software_1214477-2`). La IA ya había
> clasificado su «or equivalent» como **otro título** (`hay_via=0`), así que
> el caso seguía abierto esperando a la 2ª persona. El usuario dio el
> veredicto: **`no_bloqueo`**, con un criterio distinto del que aplica a la
> vía por experiencia.

| Se hizo | Por qué |
|---|---|
| **Firma `no_bloqueo` de HPE** (tabla `job_match_decision`, id 79, `text_hash` `0c5d99…`), con el criterio: el «or equivalent» **no** exige otro título, exige el **conocimiento** que aporta el grado (teórico vía certificaciones / práctico vía experiencia) | Es la decisión del usuario y es coherente con la regla: un título no es la única forma de tener ese conocimiento. La firma **no** pisa un veredicto del motor: solo aplica donde el motor no pudo decidir. Queda **anclada al texto**: si el aviso se re-raspa y cambia, vuelve a abrirse. |
| **`decisiones.py`: `fecha` por decisión** (opcional; manda sobre la de la hoja) + 2 tests · suite completa **1493 passed + 2724 subtests** (12m53s) | La hoja canónica acumula firmas de **varias sesiones** y el `--file` aplicaba la `fecha` de la hoja a todas: la firma de hoy habría quedado fechada **2026-12-06**. El defecto era de auditoría, no de matching. |
| **Corrida NUEVA del Paso 5 `20261210_230315`** (nunca `UPDATE`) | Regla del proyecto. Resultado: **1 solo aviso cambió** (HPE: `educacion_no_confirmada` → `educacion_no_cumple`), **`descartada` 47 → 47**, **0 cambios de puntaje** (el requisito ya contaba como no cubierto, solo cambió de `nc` a `faltante`). |
| **Evidencia + verificación + hoja de revisión regeneradas**: `PASO5_EVIDENCIA_2026-12-10.md`, `verificar_evidencia.py` **EXIT=0** (76 literales + **24/24 firmas**), `PASO5_REVISION_PENDIENTES.md` con **0 casos** | La evidencia tiene que reflejar la corrida vigente; con 0 casos abiertos la hoja de revisión queda vacía (es el primer estado sin pendientes educativos). |
| Docs: `ESTADO.md`, `REGLAS_NEGOCIO_EDUCACION.md` **§R7**, `PLAN_MEJORAS.md` **§6.5**, hoja canónica con **42 firmas** | Lo que debe sobrevivir: **por qué** el "or equivalent" se firma `no_bloqueo` y **qué pregunta de negocio** quedaba abierta (el compendio por título; **cerrada el 2026-12-11**), para que la próxima sesión no la confunda con un bug ni la re-discuta. |

## Última sesión — qué se hizo y por qué (2026-12-10, 3ª parte: P8, el idioma)

> Esta sesión retomó el pendiente **P8**: los 3 avisos con `languages`
> contaminado (limpieza de datos ya hecha por la migración 034) **seguían
> sin requisito de idioma**, porque el dato real nunca se había extraído.
> El camino fue: descubrir **por qué** el pase noextraía nada → corregir →
> re-pasar → pipeline completo → evidencia.

| Se hizo | Por qué |
|---|---|
| **El pase dirigido no extraía nada: la descripción se recorta a 2000 chars** y la sección de requisitos va al **final**. Medido: el «C1» de Indeed está en la posición **2292 de 5191**; el «English and Spanish» del Workday en la **5940 de 7595**. `elempleo-880738` (286 chars) **no menciona ningún idioma**: es un «sin dato» real, no un fallo. | La causa de fondo era el **truncado**, no el prompt. Es **el mismo problema del salario**, que ya tenía su solución (`salario.contexto_salario()`). Por eso la solución es la misma, no un parche: `idiomas.contexto_idioma()` manda el **fragmento alrededor de la mención** (±400 chars, hasta 3 fragmentos) en lugar del texto recortado. El prompt **solo** se dispara si el texto menciona un idioma de verdad → el aviso sin idioma no gasta llamada. |
| **El modelo local INVENTA el nivel del idioma** (medido: con «Ability to communicate effectively in English and Spanish», que no dice ningún nivel, devolvió `{"ingles": "B2", "espanol": "B2"}`) | Un nivel inventado se convierte en un requisito **con nivel** contra el perfil y puede descalificar a quien sí cumple. La regla es **determinista** (`idiomas.niveles_declarados_en_texto`): el nivel del modelo **solo se conserva si el TEXTO lo declara**; si el texto declara otro, **gana el texto**; si no declara ninguno, el aviso pide el idioma **sin nivel** (`""`); con un rango («C1-C2») gana el **más bajo** (el mínimo exigible). **La IA clasifica; la regla decide.** |
| **Bug del motor: `\b(…|communicat|…)\b` NO casa con «communicate»** (el `\b` final exige una palabra COMPLETA) → el aviso de Workday («Ability to communicate effectively in English and Spanish») quedaba **sin requisito de idioma** | Se listan las formas reales (`communicat(?:e|es|ed|ing|ion|ive)?`). Al arreglarlo, el fix casi **empeoraba** las cosas: «communicate»/«speak» como actividad ("Communication with partners") y la palabra suelta «language» ("speaking 25+ languages", "send us your CV **in English**") dejaban la categoría **ambigua** y degradaban requisitos `required` legítimos. Por eso hay **tres refinamientos** (cue que solo cuenta con un idioma · idioma concreto vs. palabra genérica · nombres mal escritos como «Portuguese» y «français»). |
| **Medición sobre los 697 avisos antes de tocar la BD**: **4 requisitos ganados, 0 perdidos, 0 degradaciones** (`required` → `ambiguous`) y **39 que pasaron de `ambiguous` a `required`** | No aplicar un fix al corpus sin medirlo primero: el objetivo era **ganar** requisitos de idioma, no perderlos. Los 39 «mejoras» eran requisitos legítimos que una frase de la empresa degradaba. |
| **El pase dirigido real** (`tools\pase_ia_dirigido.py`) sobre los 3 avisos: Indeed → `{"ingles": "C1"}` · Workday → `{"ingles": "", "espanol": ""}` · Elempleo → nada | Elempleo **no tiene idioma**: su texto no lo menciona. Forzar un idioma ahí sería inventar un requisito. |
| **Pipeline completo**: re-análisis (697) → backfill (1 sin código, `skill:matlab`) → **Paso 5 NUEVO `20261210_220813`** → evidencia → verificación (**TODO CUADRA**) → hoja de revisión | El orden del `PIPELINE.md` es **no negociable** y cada cambio de regla = **corrida nueva** (nunca `UPDATE`). |
| **El resultado del Paso 5**: **4 avisos cambiaron** (3 `datos_insuficientes` → **`calificada`**, 1 → `revisar_a_mano`), **`descartada` 47 → 47** (el criterio de aceptación se mantiene), 18 con el mismo estado y distinto puntaje | Los 3 que se calificaron recuperaron cobertura al quedar el idioma como requisito **cubierto**. **Ningún aviso nuevo fue descartado**: la corrección del idioma no descalifica a nadie. |
| **Los requisitos de idioma del corpus**: `required` (regla) 56 → **62**, `ambiguous` (`source_field`) 70 → **19** | Los 51 `source_field` ambiguos se resolvieron (el texto dio el nivel, o la regla cubre el idioma). |
| **Tests**: `test_ia_enrichment.py` (+8), `test_analysis.py` (+3), `test_idiomas.py` · suite completa **1491 passed + 2724 subtests** (11m04s) | Fijar lo determinista: el fragmento llega al prompt, el nivel inventado se descarta, el del texto gana, el rango toma el mínimo, «communicate» con idioma **sí** es requisito, «communication» sin idioma **no** deja duda, la empresa no es un requisito, y el CV no es un requisito. |
| Docs: `IA_ENRIQUECIMIENTO.md` (§idioma), `ESTRUCTURA_BD.md` (§4.12/§4.13 + §5 regenerado), `AGENTS.md` (gotchas 19-21) | Lo que debe sobrevivir: **por qué** el truncado rompe la extracción, **por qué** el nivel lo decide el texto, y **por qué** un `\b` final no casa con un stem. |

### Las reglas del idioma (resumen para la próxima sesión)

| Regla | Dónde | Qué resuelve |
|---|---|---|
| `idiomas.contexto_idioma(*textos)` | `idiomas.py` | El modelo ve el **fragmento alrededor de la mención**, no los 2000 primeros chars. Devuelve `None` si no hay idioma → no se gasta la llamada. |
| `idiomas.niveles_declarados_en_texto(*textos)` | `idiomas.py` | Los niveles que el **texto** declara de verdad. La regla **determinista** del nivel. |
| `idiomas.nivel_mas_bajo(niveles)` | `idiomas.py` | El mínimo exigible («C1-C2» → «C1»). |
| `ia_enrichment._limpiar_languages(valor, *textos)` | `ia_enrichment.py` | Aplica la regla: el nivel del modelo solo se conserva si el texto lo dice. |
| `analysis._LANGUAGE_CUE` / `_LANGUAGE_CUE_CON_IDIOMA` / `_IDIOMA_CONCRETO` | `analysis.py` | Las tres reglas del extractor de reglas: cue fuerte, cue que solo cuenta **con** un idioma, e idioma **concreto** (no la palabra genérica «language»). |

- **El truncado de 2000 chars es un patrón sistémico**, no un caso: el
  salario y el idioma ya lo resolvieron con su `contexto_*`. **Skills** y los
  demás campos siguen sin resolverlo.
- **La IA clasifica; la regla decide.** No volver a guardar la respuesta del
  modelo tal cual (niveles inventados, «Python» como idioma, «Grecia» como
  idioma).
- **Un `\b` al final de un grupo NO casa con un stem**: `\b(…|communicat|…)\b`
  no matchea «communicate».

## Qué NO rehacer (ya está completo)

- **El compendio de conocimientos por título (decidido 2026-12-11)**: **NO se
  implementa**. No crear una tabla/enciclopedia de "qué contiene cada grado"
  ni curar planes de estudio: el equivalente se evalúa por los **dominios que
  pide el aviso** (capa 2, cita literal) contra la **evidencia del perfil**
  (capas 1-3), y el **campo del título** se cierra con la firma de la 2ª
  persona. Reabrirlo solo con un disparador **medido**: un aviso donde el
  hueco educativo sea la única diferencia entre `aplicar`/`revisar` y
  `no_prioritario`.

- **La firma de HPE (2026-12-10)**: `workday-TnF-Manager-Systems---Software_1214477-2`
  está firmado **`no_bloqueo`** en `job_match_decision` (id 79) y en la hoja
  canónica (42 firmas). **No volver a discutir** si ese «or equivalent» exige
  título: la decisión es que exige el **conocimiento** del grado, no otro
  título. Tampoco hay que "re-firmar" el caso: quedó con
  `revisar_a_mano / educacion_no_cumple` (hueco `faltante`, sin descartar).
  Si se re-raspa el aviso y su texto cambia, la firma se revierte sola y hay
  que volver a firmarlo (el ancla es el `text_hash`).

- **P8 · los 3 avisos con `languages` contaminado** (2026-12-10): **cerrado
  de punta a punta**. La migración 034 limpió el campo; esta sesión
  **extrajo el dato real**, corrigió el extractor de reglas y cerró el
  pipeline. **No volver a re-pasar la IA de estos 3 avisos** ni a reescribir
  la regla: vive en `idiomas.contexto_idioma` /
  `idiomas.niveles_declarados_en_texto` y en los tres patrones de
  `analysis.py`. `elempleo-880738` **no tiene idioma** y no debe tenerlo.
- **La deuda del pase IA (P5/P6/P8/P9)**: medida y resuelta el 2026-12-10.
  - **P5**: ya lo resolvía `ats.es_frase_de_tarea` (1485 de 1492). **No
    volver a "filtrar frases"**: ya se filtran. Los 7 que quedan en la cola
    son candidatos legítimos de taxonomía.
  - **P6 y P8**: corregidos en el código **y** limpiados con la migración
    **034**. No volver a borrar datos a mano ni a reescribir la regla: vive
    en `salario.es_salario_de_relleno` y `ia_enrichment._languages_utiles`.
  - **P9**: el punto ciego **existe** (la SQL solo mira avisos con 0
    requisitos `source_field`), pero hoy afecta a **0** avisos. Ampliar la
    SQL es una mejora de robustez, no una corrección de datos.
- **La regla del salario de relleno (2026-12-10)**: ampliada y verificada
  (montos sueltos, corte por moneda, "Sin dato" en la UI, campo que no tapa
  la descripción). **No volver a discutir** si `$1` es un dato: **no lo es**.
  La regla vive en `salario.es_salario_de_relleno`; el detalle está en
  `IA_ENRIQUECIMIENTO.md` y `ESTRUCTURA_BD.md` §4.11.
- **La regla C, capas 1-3 (2026-12-08)**: implementadas, medidas y
  commiteadas (`3046788`). No volver a construir el catálogo de dominios,
  el resolver de alias, la clasificación IA ni el emparejamiento por cita.
  Lo que falta es **refinamiento** (9 ofertas sin dominios, posible
  comparación con Gemini), no construcción. Plan y estado:
  `PLAN_MEJORAS.md` §6.4.
- **La medición de la regla C**: criterio de aceptación **cumplido**
  (`descartada 47→47`, Amazon sin descartar con puntaje 0.25) y **reconfirmado**
  en la corrida `20261210_220813` (`descartada` 47 → 47). No repetir la
  corrida "para confirmar": está en `ESTRUCTURA_BD.md` §5 y en la evidencia
  `PASO5_EVIDENCIA_2026-12-10.md`.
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
  taxonomía **y** con el nivel que el texto declara) y `work_mode` por
  patrones literales. No volver a guardar la respuesta del modelo tal cual;
  si se añade un patrón o se cambia un prompt, la huella de
  `ia_estancados.json` invalida el archivo sola (no borrarlo a mano).
- **La limpieza de caché IA**: implementación única `caches.limpiar_ia`
  (solo `[0-9a-f]{32}.json`), expuesta en `jobpulse-v15 ia limpiar-cache` y
  en `run_enriquecimiento.py`. No duplicar el borrado ni usar `*.json` a
  secas (borraría archivos ajenos del usuario).
