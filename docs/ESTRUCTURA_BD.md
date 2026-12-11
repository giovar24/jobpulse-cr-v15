# Estructura de la BD — `jobpulse_v15`

> Creado **2026-11-26** a partir de `data/jobpulse_v15.db` (esquema **31**;
> actualizado a **35** el 2026-12-11 con la migración 035, la **nota
> informativa de huecos críticos** — combinación A + C de R7: no es un
> compendio por título ni un veredicto).
>
> **⚠️ Regla de mantenimiento**: este documento describe el **esquema**.
> **Hay que actualizarlo con cada migración nueva**
> (`src/jobpulse_v15/migrations/0NN_*.sql` → `PRAGMA user_version`). Un
> esquema cambiado sin actualizar este doc deja a la siguiente sesión con el
> mapa viejo.
>
> Para regenerar el listado de tablas/columnas/índices (solo lectura):
> `.\.venv\Scripts\python.exe -X utf8 tools\esquema_bd.py`
>
> Los **recuentos de filas** son una instantánea con fecha (§5): cambian en
> cada corrida. La **estructura** (§4) solo cambia con migraciones.

---

## 1. Resumen

| | |
|---|---|
| Archivo | `data/jobpulse_v15.db` (no está en git) |
| Esquema (`PRAGMA user_version`) | **35** |
| Tablas | **36** |
| Índices | **46** |
| Vistas / triggers | 0 / 0 |

---

## 2. Cadena de flujo (por claves foráneas)

```
source_platforms (14)
   └─ source_sites (129)
         ├─ source_runs (129) ── source_run_sites (129)
         ├─ source_job_memory (697)          ← memoria de dedupe
         └─ job_source_records (697)         ← crudo por sitio
                ↓
             jobs (697)  ◄── job_manual_overrides (0)
          ↙        ↓         ↘
   job_area(697)  user_job_state(8)   job_analysis (697, is_current)
   area(20)←area_regla(51)                 │
                                    ↙               ↘
                       job_requirements(2723)   job_field_status(3485)
                                    ↑
                 concepto(775) ↔ concepto_no_normalizado(2313)
                 nivel_escala(12)

candidate_profile_facts (87) ──┬─ profile_fact_dominio (29)  ← hechos por dominio
   candidate_profile_imports(2)│
   candidate_profile_import_snapshots(0)
                               ├─→ job_match (3485 = 5 corridas × 697)
                               │        ├─ job_match_decision (24)  ← firmas 2ª persona
                               │        ├─ job_match_via_ia (3)     ← clasificación IA
                               │        └─ (job_nota_huecos)       ← nota informativa (no vinculante)
                               └─→ (viabilidad se calcula al vuelo, sin tabla)

dominio (22) ──┬─ dominio_alias (149)              ← catálogo + alias (regla C)
               ├─ dominio_grupo (5) ── dominio_grupo_miembro (17)
               ├─ profile_fact_dominio (29)        ← lado del PERFIL
               └─ job_dominio (72+)                ← lado de la OFERTA (IA)

postulacion(0) · postulacion_senal(0) · applications(0)   ← Fase D, vacías
pipeline_etapa (13)                                        ← métricas por etapa
```

---

## 3. Capas

| # | Capa | Tablas | Qué guarda |
|---|---|---|---|
| 1 | **Fuentes / scraping** | `source_platforms` · `source_sites` · `source_runs` · `source_run_sites` · `source_job_memory` · `job_source_records` | Plataformas, sitios registrados, corridas de scrape, memoria de dedupe y crudo |
| 2 | **Corpus** | `jobs` · `job_area` · `area` · `area_regla` | El aviso crudo + su clasificación de área |
| 3 | **Análisis** | `job_analysis` · `job_requirements` · `job_field_status` | Análisis vigente, requisitos extraídos, estado por campo del pase IA |
| 4 | **Taxonomía** | `concepto` · `concepto_no_normalizado` · `nivel_escala` | Variantes → código canónico + cola de pendientes + escalas ordenadas |
| 5 | **Perfil** | `candidate_profile_facts` · `candidate_profile_imports` · `candidate_profile_import_snapshots` · `profile_fact_dominio` | Hechos del candidato (singleton) e importaciones de CV + `profile_hole_decision` (huecos «no aplica») + años por dominio |
| 6 | **Matching (Paso 5)** | `job_match` · `job_match_decision` · `job_match_via_ia` · `job_dominio` · `job_nota_huecos` | Corridas del matching + firmas de la 2ª persona + clasificación de la vía alternativa por IA + dominios que pide cada oferta (IA, regla C) + **nota informativa** de huecos críticos (no vinculante) |
| 7 | **Postulaciones** | `postulacion` · `postulacion_senal` · `applications` | Estado de postulación, señales derivadas, aplicaciones (⚠️ 3 tablas, ver §6) |
| 8 | **Estado / métricas** | `user_job_state` · `pipeline_etapa` · `job_manual_overrides` | Descartes manuales, métricas por etapa, sobrescrituras |
| 9 | **Dominios (regla C)** | `dominio` · `dominio_alias` · `dominio_grupo` · `dominio_grupo_miembro` | Catálogo de dominios canónicos, alias de resolución, grupos de mercado con peso |

---

## 4. Estructura por tabla

> Convención: `[PK]` clave primaria · `NOT NULL` · `DEFAULT=…` ·
> `FK → tabla.col`.

### 4.1 Fuentes / scraping

**`source_platforms`** (8 col) — plataformas.
`platform_id` PK · `name` NN · `provider_type` NN (`browser`/`api`/`rss`) ·
`default_language` · `default_config_json` NN `DEFAULT='{}'` · `enabled` NN
`DEFAULT=1` · `created_at` NN · `updated_at` NN.

**`source_sites`** (14 col) — sitios registrados. FK → `source_platforms.platform_id`.
`site_id` PK · `platform_id` NN · `site_name` NN · `company_name` · `base_url` NN ·
`country` · `enabled` NN `DEFAULT=1` · `run_groups_json` NN `DEFAULT='[]'` ·
`site_config_json` NN `DEFAULT='{}'` · `health_status` NN `DEFAULT='unknown'` ·
`consecutive_zero_runs` NN `DEFAULT=0` · `review_required` NN `DEFAULT=0` ·
`created_at` NN · `updated_at` NN.

**`source_runs`** (6 col) — corridas de scrape.
`run_id` PK · `started_at` NN · `finished_at` · `status` NN `DEFAULT='running'` ·
`run_kind` NN `DEFAULT='full'` · `summary`.

**`source_run_sites`** (11 col) — resultado por sitio en cada corrida.
FK → `source_sites.site_id`, `source_runs.run_id` (CASCADE).
`(run_id, site_id)` PK · `status` NN `DEFAULT='running'` · `jobs_found` NN ·
`jobs_valid` NN · `jobs_new` NN · `jobs_duplicate` NN · `error_message` ·
`review_required` NN `DEFAULT=0` · `started_at` NN · `finished_at`.

**`source_job_memory`** (6 col) — visto previo por (sitio, aviso fuente).
FK → `source_sites.site_id`.
`(site_id, source_job_id)` PK · `first_seen_at` NN · `last_seen_at` NN ·
`last_detail_fetch_at` · `content_hash`.

**`job_source_records`** (10 col) — registro crudo del aviso en su sitio.
FK → `jobs.job_id` (CASCADE), `source_sites.site_id`.
`(site_id, source_job_id)` PK · `job_id` NN · `source_url` · `raw_payload_json` ·
`source_updated_at` · `first_seen_at` NN · `last_seen_at` NN ·
`last_detail_fetch_at` · `content_hash`.

### 4.2 Corpus

**`jobs`** (27 col) — el aviso (sin FK; raíz del corpus).
`job_id` PK · `title` NN · `company` · `location_raw` · `country` · `region` ·
`city` · `work_mode` · `employment_type` · `schedule` ·
`posting_language` NN `DEFAULT='undetermined'` ·
`posting_language_origin` NN `DEFAULT='unknown'` ·
`date_published` · `expires_at` · `salary_raw` · `salary_min` · `salary_max` ·
`salary_currency` · `salary_period` · `description_raw` · `requirements_raw` ·
`first_seen_at` NN · `last_seen_at` NN · `updated_at` NN ·
`skills` · `languages` · `dup_of`.

> **`employment_type` canónico (migración 030, 2026-12-05)**: la migración
> normaliza las grafías que dejó el modelo (`Full time`/`FullTime`/`Full Time`
> → `Full-time`, `Part time`/`PartTime` → `Part-time`, `Contractor`/`Freelance`
> → `Contract`, `—`/`-` → `NULL`). Es de **datos**: no cambia columnas. Las
> filas nuevas las normaliza `ia_enrichment._normalizar_employment_type`.

**`job_area`** (5 col) — clasificación del aviso por área.
FK → `area.area_codigo` (CASCADE), `jobs.job_id` (CASCADE).
`(job_id, area_codigo)` PK · `confianza` NN `DEFAULT='titulo'` · `evidencia` ·
`clasificado_at` NN.

**`area`** (5 col) — catálogo de áreas.
`codigo` PK · `nombre` NN · `descripcion` · `orden` NN `DEFAULT=0` ·
`activa` NN `DEFAULT=1`.

**`area_regla`** (6 col) — reglas de clasificación. FK → `area.area_codigo` (CASCADE).
`regla_id` PK · `area_codigo` NN · `patron` NN · `fuente` NN `DEFAULT='titulo'` ·
`prioridad` NN `DEFAULT=0` · `activa` NN `DEFAULT=1`.

### 4.3 Análisis

**`job_analysis`** (10 col) — análisis vigente del aviso.
FK → `jobs.job_id` (CASCADE), `source_sites.source_site_id`.
`analysis_id` PK · `job_id` NN · `text_hash` NN · `extractor_version` NN ·
`analysis_status` NN · `is_current` NN `DEFAULT=1` · `analyzed_at` NN ·
`error_message` · `source_site_id` · `source_config_hash`.

**`job_requirements`** (16 col) — requisitos extraídos.
FK → `job_analysis.analysis_id` (CASCADE).
`requirement_id` PK · `analysis_id` NN · `category` NN · `value_code` ·
`value_text` NN · `qualifier` · `requirement_level` NN · `education_status` ·
`minimum` · `maximum` · `unit` · `evidence` · `origin` NN · `confidence` ·
`created_at` NN · `codigo_canonico`.

**`job_field_status`** (4 col) — estado por categoría del pase IA.
FK → `job_analysis.analysis_id` (CASCADE).
`(analysis_id, category)` PK · `field_status` NN · `checked_at` NN.

### 4.4 Taxonomía

**`concepto`** (7 col) — variante → código canónico.
`(categoria, variante)` PK · `codigo_canonico` NN · `origen` NN ·
`nivel_orden` · `activa` NN `DEFAULT=1` · `tipo` NN `DEFAULT='existencia'`.

**`concepto_no_normalizado`** (5 col) — cola de variantes sin resolver.
`(categoria, texto, origen)` PK · `veces` NN `DEFAULT=1` ·
`codigo_canonico_sugerido`.

**`nivel_escala`** (3 col, 12 filas) — escalas ordenadas (educación, idioma…).
`(categoria, codigo)` PK · `orden` NN.
> **Escala de educación ×2 (migración 032, 2026-12-07)**: los `orden` se
> duplicaron para poder insertar el escalón intermedio
> `certificacion_profesional` (7): `secundaria 2 < tecnico 4 <
> estudiante_avanzado 6 < certificacion_profesional 7 < universitaria 8 <
> posgrado 10`. Idiomas sin cambios (A1=1 … C2=6).

### 4.5 Perfil del candidato

**`candidate_profile_facts`** (14 col) — hechos del perfil (singleton).
FK → `candidate_profile_imports.source_import_id` (SET NULL).
`profile_fact_id` PK · `category` NN · `value_code` NN · `value_text` NN ·
`qualifier` · `education_status` · `numeric_value` · `unit` · `notes` ·
`created_at` NN · `updated_at` NN · `origin` NN `DEFAULT='manual'` ·
`source_import_id` · `codigo_canonico`.

**`candidate_profile_imports`** (3 col) — importaciones de CV.
`profile_import_id` PK · `source_name` NN · `imported_at` NN.

**`candidate_profile_import_snapshots`** (12 col) — estado previo antes de importar.
FK → `candidate_profile_imports.profile_import_id` (CASCADE).
`(profile_import_id, category, value_code)` PK · `was_present` NN ·
`value_text` · `qualifier` · `education_status` · `numeric_value` · `unit` ·
`notes` · `previous_origin` · `previous_source_import_id`.

**`profile_hole_decision`** (4 col, migración 029) — huecos del perfil que el
titular revisó y decidió **no aplicar** («no tengo licencia», «no hablo
portugués»…). **No son hechos**: el motor sigue sin verlos (honesto); solo
evitan que el flujo «Completar perfil» vuelva a preguntarlos.
`(categoria, codigo)` PK · `nota` · `decidido_en` NN. `categoria` con CHECK en
`skill`/`language`/`education`/`license` (las únicas que el motor lee).
`clear_candidate_profile_facts` (reemplazar perfil) borra también estas filas.

**`profile_fact_dominio`** (5 col, migración 032) — lado del **perfil** de la
regla C: a qué **dominio** corresponde cada hecho y con cuántos años.
FK → `dominio.dominio` (CASCADE) y → `candidate_profile_facts.profile_fact_id`
(CASCADE).
`(profile_fact_id, dominio)` PK · `anos` · `confianza` NN `DEFAULT=1.0` ·
`fuente` NN `DEFAULT='regla'`. Índices `idx_pfd_dominio`, `idx_pfd_anos`.
Se llena con `jobpulse-v15 dominio asignar` (alias determinista, sin IA).

### 4.6 Matching (Paso 5)

**`job_match`** (16 col) — resultado por (aviso, corrida).
FK → `jobs.job_id` (CASCADE).
`(job_id, corrida_id)` PK · `estado` NN · `puntaje` · `cubiertos` · `faltantes` ·
`motivo` · `cobertura` · `evaluado_at` NN `DEFAULT=datetime('now')` ·
`cubiertos_count` · `faltantes_count` · `no_v_count` · `nc_count` ·
`total_req` · `evaluables` · `valida` NN `DEFAULT=1`.

**`job_match_decision`** (9 col) — firmas de la 2ª persona.
FK → `jobs.job_id` (CASCADE).
`id` PK · `job_id` NN · `dimension` NN · `veredicto` NN · `criterio` NN ·
`revisor` NN · `fecha` NN · `text_hash` NN · `corrida_id`.

**`job_match_via_ia`** (13 col) — clasificación de la **vía alternativa** por IA.
FK → `jobs.job_id` (CASCADE).
`id` PK · `job_id` NN · `dimension` NN · `hay_via` NN · `tipo_via` NN ·
`titulo_exigido` NN · `obligatoriedad` NN · `cita` NN `DEFAULT=''` ·
`motivo` NN `DEFAULT=''` · `text_hash` NN · `modelo` · `fecha` NN ·
`corrida_id`.
> **Migración 031 (2026-12-05)**: la IA **clasifica el texto** (¿el aviso abre
> una segunda vía no universitaria?); la **regla** decide (con vía → el título
> no bloquea; sin vía → el caso sigue abierto para la firma). Se ancla al
> `text_hash` como la firma: si el texto del aviso cambia, deja de aplicar.
> La IA **nunca** descarta una vacante. Detalle en
> `docs/REGLAS_NEGOCIO_EDUCACION.md` §R6.1.0.

**`job_dominio`** (8 col, migración 032) — lado de la **oferta** de la regla C:
qué **dominio** de trabajo pide cada aviso, con cita literal.
FK → `dominio.dominio` (CASCADE) y → `jobs.job_id` (CASCADE).
`(job_id, dominio)` PK · `peso` NN `DEFAULT=1.0` · `minimo_anos` ·
`cita` NN `DEFAULT=''` · `text_hash` NN · `modelo` · `fecha` NN
`DEFAULT=date('now')`. Índice `idx_job_dominio_dominio`.
Lo llena `python run_dominios.py` (IA, capa 2) y lo aplica la **regla**
(capa 3) en la siguiente corrida del Paso 5. **Anclado al `text_hash`** como
la firma: si el texto cambia, deja de aplicar. La IA **clasifica**; la regla
decide; la IA nunca descarta.

### 4.7 Postulaciones

**`postulacion`** (5 col). FK → `jobs.job_id` (CASCADE).
`job_id` PK · `estado` NN · `portal` NN `DEFAULT=''` · `ultima_fecha` NN `DEFAULT=''` ·
`actualizado_en` NN.

**`postulacion_senal`** (12 col) — señales derivadas (correo/Workday).
FK → `jobs.job_id` (SET NULL).
`senal_id` PK · `job_id` · `portal` NN `DEFAULT='otro'` · `source_job_id` NN ·
`source_url` NN · `estado` NN · `fecha` NN `DEFAULT=''` · `remitente` NN ·
`asunto` NN · `titulo` NN · `empresa` NN · `detectado_en` NN.

**`applications`** (8 col) — ¿aplicaciones legacy?
`application_id` PK · `job_id` NN · `application_status` NN · `applied_at` ·
`next_action_at` · `notes` · `created_at` NN · `updated_at` NN. **Sin FK.**

### 4.8 Estado / métricas / overrides

**`user_job_state`** (9 col) — estado manual del usuario por aviso.
`job_id` PK · `title_snapshot` NN · `company_snapshot` · `source_url_snapshot` ·
`user_status` NN · `skip_automatic` NN `DEFAULT=1` · `notes` ·
`created_at` NN · `updated_at` NN. **Sin FK.**

**`pipeline_etapa`** (11 col) — métricas por etapa de `pipeline.ejecutar`.
`id` PK · `corrida_id` NN · `etapa` NN · `ok` NN · `duracion_ms` NN ·
`avisos` NN `DEFAULT=0` · `requisitos` NN `DEFAULT=0` · `errores` NN `DEFAULT=0` ·
`detalle_json` · `iniciado_en` NN · `terminado_en` NN. **Sin FK.**

**`job_manual_overrides`** (5 col) — sobrescrituras manuales de campo.
FK → `jobs.job_id` (CASCADE).
`(job_id, field_name)` PK · `source_value_json` NN · `override_value_json` NN ·
`updated_at` NN.

### 4.9 Catálogo de dominios (regla C, migraciones 032/033)

> Regla C (`docs/PLAN_MEJORAS.md` §6.4): la decisión se toma con todo el
> contexto de la oferta × todo el contexto del CV. La **IA clasifica** qué
> dominio pide cada aviso; la **regla** decide con umbrales auditables; la
> **firma** queda para lo que no se puede decidir.

**`dominio`** (6 col) — dominios canónicos (`soporte-ti`, `service-desk`,
`networking`, `web-dev`, `logistica`…). 22 filas.
`codigo` PK · `nombre` NN · `descripcion` · `categoria` NN
`DEFAULT='tecnico'` · `orden` NN `DEFAULT=0` · `activa` NN `DEFAULT=1`.

**`dominio_alias`** (3 col, 149 filas) — resolución determinista texto →
dominio (capa 1). `alias` + `dominio` PK (FK → `dominio` CASCADE) ·
`peso` NN `DEFAULT=1.0`. Un alias más largo gana (más específico).
Índice `idx_dominio_alias_dominio`.

**`dominio_grupo`** (3 col, 5 filas) + **`dominio_grupo_miembro`** (3 col,
17 filas, migración 033) — grupos de mercado con peso: el mapa de dominios
es más fino que el mercado (`soporte-ti` + `service-desk` + `atencion-cliente`
= «atencion de usuario»). `grupo` + `dominio` PK · `peso` NN `DEFAULT=1.0`
(FKs → `dominio` y `dominio_grupo`, CASCADE). Índice `idx_dgm_dominio`.
Sin grupos, el motor degradaba avisos (medido: 15 cambios, 2 degradaciones).

### 4.10 Migración 034 — limpieza de datos basura (no cambia el esquema)

> Es una migración de **DATOS**: borra lo que unos extractores antiguos
> dejaron guardado y que el motor leía como si fuera un dato real. El
> esquema (tablas, columnas) no cambia: por eso §4 no cambia.

**Qué borra**:

| Campo | Qué era | Por qué |
|---|---|---|
| `jobs.salary_min` / `salary_max` | El rango de relleno de ANE (`₡1 - ₡1`, `₡111 - ₡111`, `₡1 - ₡2`) traducido a `1` / `111` | No es una compensación, es un marcador de posición. El **contador** ya lo sabía (`ia_estado._RE_SALARIO_FALSO`); el **extractor** no, y por eso guardaba la basura (18 avisos medidos). |
| `jobs.languages` | `languages` contaminado: lenguajes de programación (`Python`, `Java`, `JavaScript`, `HTML`, `CSS`) y **lugares** (`grecia`, `costa rica`, `American English`) | El motor ignora en silencio lo que no es un idioma: el aviso quedaba **sin requisito de idioma** para siempre, aunque su texto dijera «English B2». 3 avisos medidos. |

**Qué NO borra**: un idioma real (`ingles`, `español` — con o sin acento),
un rango con 4+ cifras (`₡1000 - ₡2000`), ni un `salary_raw` real
(`Earn $15 USD per hour` de Workable: son 15 USD la hora, un dato TRUE).

**Las reglas Preventivas viven en el código** (esta migración solo limpia
lo que ya estaba):

| Regla | Dónde | La usan |
|---|---|---|
| `salario.es_salario_de_relleno(raw)` | `salario.py` | el extractor (`ia_enrichment`) **y** el contador (`ia_estado`) |
| `ia_enrichment._languages_utiles(languages)` | `ia_enrichment.py` | la puerta del extractor **y** el selector del pase |
| `ia_estado._es_idioma_sql(nombre)` | `ia_estado.py` | el predicado SQL de `SECUNDARIOS['languages']` (función SQLite `ES_IDIOMA`) |

> La función SQLite `ES_IDIOMA` usa la **misma** función canónica que el
> Python (`idiomas.nombre_idioma_a_variante`): el contador y el extractor no
> pueden discrepar sobre qué es un idioma (ANE escribe «español» con
> acento; la variante canónica es «espanol»).

### 4.11 Ampliación de la regla del salario de relleno (2026-12-10)

> **No es una migración**: no cambia ni el esquema ni los datos. Es la
> ampliación de la **regla** que la migración 034 aplicó a los datos que ya
> estaban. La BD real quedó coherente sin tocar una fila (verificado: los
> 66 `salary_raw` distintos del corpus → **0 incoherencias**, relleno ⇒ sin
> cifra guardada).

**Qué cambió** en `salario.es_salario_de_relleno(raw)`:

| Forma | Antes | Ahora | Por qué |
|---|---|---|---|
| `₡1 - ₡1`, `₡111 - ₡111` (rango de ≤3 cifras) | relleno | relleno | Sin cambio: nadie cobra 1 colón. |
| `$1`, `€5` (monto **suelto**) | **no** detectado | **relleno** | El usuario explained el caso real: la persona que llenó el formulario no quiso o no supo poner el salario y el tablero guardó un `1`. El corpus real no tiene ningún `$1` suelto, pero la regla debe ser correcta por si una fuente nueva lo trae. |
| `$15`, `$15 USD` | — | **real** | Puede ser una tarifa **por hora** legítima (caso Workable). Por eso en `$`/`€` el corte es de **1 dígito**; en `₡` es de 3 (111 colones no es un salario en ninguna moneda). |
| `¢ 250 mil`, `₡50000 - ₡50000` | real | real | Sin cambio: 250.000 colones y 50.000 colones son cifras **reales** (el número de los 50.000 no aparece en el texto, solo en el campo de la fuente). |

**El campo NO tapa la descripción** (lo importante): la puerta del prompt
del extractor es un **OR** — entra si el campo de la fuente trae un dato
real **o** si el **texto** declara el salario. Ese es el caso real que
describió el usuario (la casilla mal puesta y el salario TRUE en la
descripción). El predicado SQL del contador
(`salario.predicado_sql_hueco()`) aplica la misma regla con la función
SQLite **`ES_RELLENO_SALARIO`** (que llama a la **misma** función Python):
un aviso con relleno y **sin** salario en el texto **no** cuenta como hueco
pendiente.

**En la UI v2** (`ui_v2/data/jobs.py`): el relleno se muestra como
**"Sin dato"** y **no** cuenta en el indicador "con salario" (decisión del
usuario 2026-12-10: *ocultarlo y marcarlo como sin dato*). El
`salary_raw` original **se conserva** en la BD (auditoría); solo la
presentación y el contador lo tratan como "no dato".

### 4.12 El idioma: fragmento de contexto y nivel determinista (2026-12-10)

> **No es una migración**: no cambia ni el esquema ni los datos. Es el
> complemento de §4.10 (P8): la migración 034 limpió el campo
> `jobs.languages` contaminado, pero el **dato real** (qué idioma pide el
> aviso y con qué nivel) seguía sin extraerse, y el aviso quedaba **sin
> requisito de idioma para siempre**.

**Por qué el dato no salía**: el extractor recorta la descripción a los
**2000 primeros caracteres** (`ia_enrichment.full_text`) y la sección de
requisitos de un aviso largo va al **final**:

| Aviso | Longitud | Dónde está el idioma | En el recorte? |
|---|---|---|---|
| `indeed-5ed5edcc15ef36a1` | 5.191 chars | «C1» en la posición **2292** | **NO** |
| `workday-Manufacturing-Engineer--Orthopeadics--Grecia--Costa-Rica-_R-110515` | 7.595 chars | «English and Spanish» en la **5940** | **NO** |
| `elempleo-880738` | 286 chars | **no menciona ningún idioma** | (sin dato real) |

**Las reglas (fuente única, en `idiomas.py`)**:

| Regla | Dónde | Qué hace |
|---|---|---|
| `idiomas.contexto_idioma(*textos)` | `idiomas.py` | Recorta el **fragmento alrededor de la mención del idioma** (±400 chars, hasta 3 fragmentos) y lo manda al prompt en lugar del texto truncado. Devuelve `None` si el texto no menciona ningún idioma → el aviso **no gasta** una llamada. Es la **misma solución** que `salario.contexto_salario()`. |
| `idiomas.niveles_declarados_en_texto(*textos)` | `idiomas.py` | Los niveles que el **texto** declara de verdad (código CEFR o palabra: «fluent», «avanzado», «nativo»). Es la regla **determinista** del nivel. |
| `idiomas.nivel_mas_bajo(niveles)` | `idiomas.py` | El mínimo exigible de un conjunto («C1-C2» → «C1»). |
| `ia_enrichment._limpiar_languages(valor, *textos)` | `ia_enrichment.py` | Aplica la regla: el nivel del modelo **solo se conserva si el texto lo declara**; si el texto declara otro, **gana el texto**; si no declara ninguno, el aviso pide el idioma **sin nivel** (`""`). |

**Por qué el nivel lo decide el texto**: el modelo local **INVENTA niveles**
(medido el 2026-12-10: con «Ability to communicate effectively in English and
Spanish», que no dice ningún nivel, devolvió `{"ingles": "B2", "espanol":
"B2"}`). Un nivel inventado se convierte en un requisito **con nivel** contra
el perfil y puede descalificar a quien sí cumple. **La IA clasifica; la
regla decide.**

**El dato que quedó guardado** (tras el pase dirigido + re-análisis):

| Aviso | `jobs.languages` | Requisitos de idioma (origen `rule`, evidencia literal) |
|---|---|---|
| `indeed-5ed5edcc15ef36a1` | `{"ingles": "C1"}` | English **C1**, `required` |
| `workday-Manufacturing-Engineer--Orthopeadics--Grecia--Costa-Rica-_R-110515` | `{"ingles": "", "espanol": ""}` | English + Spanish, `inferred` (el texto no declara nivel) |
| `elempleo-880738` | `NULL` | (su texto no menciona ningún idioma: sin dato real) |

### 4.13 El extractor de reglas: el idioma (2026-12-10)

> **No es una migración**: es una corrección del **extractor de reglas**
> (`analysis.py`), que es parte del análisis vigente de los avisos.

**El bug del stem**: `_LANGUAGE_CUE` era `\b(…|communicat|…)\b` y el `\b`
final exige una palabra **COMPLETA** → **«communicate» NO casaba**. El
aviso de Workday («Ability to communicate effectively in English and
Spanish») se quedaba **sin requisito de idioma**. Ahora se listan las
formas reales (`communicat(?:e|es|ed|ing|ion|ive)?`).

**Los tres refinamientos** (para que el fix no degrade lo que ya funcionaba):

| Regla | Qué evita |
|---|---|
| Una palabra que solo cuenta **con** un idioma («communicate», «speak», «knowledge of») **no** deja la categoría ambigua por sí sola | «Communication with partners» es una ACTIVIDAD. Si dejara duda, un «Proficiency in English is required» legítimo se degradaba a `ambiguous` y el motor perdía el carácter obligatorio. |
| La palabra suelta «language» **no** cuenta como idioma concreto | «people from 80+ countries, speaking 25+ languages» habla de la **EMPRESA**; «send us your CV **in English**» habla del **CURRÍCULUM**. Sin una **señal de requisito** (cue + nivel), el nombre de un idioma solo **no** deja duda. |
| Los nombres mal escritos casan | «Portuguese» (falta la «e» final) y «francais»/«français» (la «c» va antes de la «a») no casaban: «Fluent Portuguese required» daba `not_mentioned` en vez de `unknown`. |

**Medición sobre el corpus (697 avisos)**: **4 requisitos ganados, 0
perdidos, 0 degradaciones** de `required` → `ambiguous`, y **39
requisitos** que pasaron de `ambiguous` a `required` (eran requisitos
legítimos que una frase de la empresa degradaba).

> La estructura de la BD **no cambia** con este fix: lo que cambia es el
> **contenido** de `job_requirements` (nuevas filas, evidencia literal) y
> el **nivel** de algunas ya existentes. Por eso el §5 se regenera con
> `tools\esquema_bd.py`.

### 4.14 Nota informativa de huecos críticos (migración 035, 2026-12-11)

> **No es un veredicto.** Es la combinación **A + C** de R7
> (`docs/REGLAS_NEGOCIO_EDUCACION.md` §R7): R7 decidió que **no** se
> construye un compendio de conocimientos por título; el «equivalente» se
> evalúa por los **dominios** que pide cada aviso (regla C). Esta nota añade
> la parte humana: **qué conocimiento puede faltarle a la persona y por qué**,
> sin cambiar `job_match`, `viabilidad` ni el ranking ATS.

**`job_nota_huecos`** (9 col) — una nota vigente por aviso (upsert).
FK → `jobs.job_id` (CASCADE).
`job_id` PK · `text_hash` NN · `perfil_hash` NN · `modelo` · `fecha` NN ·
`estado` NN CHECK (`ok` / `sin_huecos` / `sin_datos`) · `resumen` NN
`DEFAULT=''` · `notas_json` NN `DEFAULT='[]'`. Índice
`idx_job_nota_huecos_fecha`.

| Pieza | Quién decide | Dónde |
|---|---|---|
| Qué dominios pide el aviso | IA (capa 2), anclada a `text_hash` | `job_dominio` |
| Qué dominios cubre el perfil | Regla (alias + grupos + años) | `profile_fact_dominio` |
| Qué es un **hueco** | **Regla** (`nota_huecos.calcular_huecos`) | `dominio`, `profile_fact_dominio` |
| Cómo se **explica** el hueco | IA, solo redacción con **cita literal** | `nota_huecos.py` |
| Qué se guarda | Upsert en `job_nota_huecos` | esta tabla |

- **Cobertura** (`nota_huecos.calcular_huecos`): con `minimo_anos` en el aviso
  se comparan los años del perfil en ese dominio (directo o por grupo, igual
  que `matching._anos_en_dominios`); **sin mínimo**, cualquier evidencia del
  perfil en ese dominio (skill, certificación, proyecto) lo cubre.
- **Ancla doble**: `text_hash` (texto del aviso) + `perfil_hash` (sha256 del
  **contenido** de `candidate_profile_facts`). Si cambia cualquiera, la nota
  es **obsoleta** y se regenera; una certificación nueva puede cerrar un
  hueco.
- **Sin cita literal no se guarda** el ítem de la IA; el hueco sigue visible
  con una **nota de respaldo de la regla** (nunca se pierde el dato
  determinista).
- **Bajo demanda**: la UI v2 la genera al pulsar «Generar nota (IA)» en el
  detalle de la vacante; la caché evita repetir la llamada si el aviso y el
  perfil no cambiaron. Script equivalente: `run_nota_huecos.py`.

---

## 5. Instantánea de datos — **2026-12-10** (corrida `20261210_220813`)

> Los recuentos cambian en cada corrida; reproduce con
> `tools\esquema_bd.py` y `tools\checkpoint_objetivos.py`.

**Tablas (filas)**: `applications` 0 · `area` 20 · `area_regla` 51 ·
`candidate_profile_facts` 87 · `candidate_profile_import_snapshots` 0 ·
`candidate_profile_imports` 2 · `concepto` 775 · `concepto_no_normalizado` 2313 ·
`dominio` 22 · `dominio_alias` 149 · `dominio_grupo` 5 ·
`dominio_grupo_miembro` 17 · `job_analysis` 697 · `job_area` 697 ·
`job_dominio` 1401 · `job_field_status` 3485 · `job_manual_overrides` 0 ·
`job_match` 5576 · `job_match_decision` 24 · `job_match_via_ia` 3 ·
`job_nota_huecos` 0 (tabla nueva de la 035; se llena bajo demanda) ·
`job_requirements` 2740 · `job_source_records` 697 · `jobs` 697 ·
`nivel_escala` 12 · `pipeline_etapa` 13 · `postulacion` 0 ·
`postulacion_senal` 0 · `profile_fact_dominio` 29 ·
`profile_hole_decision` 242 · `source_job_memory` 697 ·
`source_platforms` 14 · `source_run_sites` 129 · `source_runs` 129 ·
`source_sites` 129 · `user_job_state` 8.

**Corpus (`jobs`, 697)**: corpus reconstruido desde cero (barrido desde la
UI v2). Requisitos: **2740** (1 sin `codigo_canonico`: `skill:matlab`, en cola).

**Taxonomía**: `concepto` — 775 variantes; cola
`concepto_no_normalizado` 2313.

**Matching**: **8 corridas**, solo `20261210_230315` con `valida=1` (697 filas).
Vigente, **con el filtro por área del perfil activo** (`informatica`,
`servicio_cliente`) y **con la regla C conectada** (experiencia evaluada por
DOMINIO, no por la suma total): `fuera_de_area` 365 · `revisar_a_mano` 140 ·
`datos_insuficientes` 120 · `descartada` 47 · `calificada` 25.

**Cambio vs `20261210_220813`** (la corrida con el requisito de idioma
corregido — §4.12/§4.13): **1 solo aviso cambió** y **0 avisos nuevos en
`descartada`** (47 → 47):
- `workday-TnF-Manager-Systems---Software_1214477-2` (HPE):
  `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  (puntaje 0.29 → 0.29; el requisito ya contaba como no cubierto y solo pasó
  de `nc` a `faltante` al firmarse `no_bloqueo`).
- 0 avisos cambiaron de puntaje sin cambiar de estado.

**Vía alternativa clasificada por IA** (`job_match_via_ia`, 3 filas): 1 con
vía de experiencia · 2 sin vía (Amazon firmado `no_bloqueo`) → **0**
`educacion_no_confirmada` abiertos (HPE firmado `no_bloqueo` el 2026-12-10).
**Firmas** (`job_match_decision`, 24 filas): 23 `no_bloqueo` + 1
`bloqueo_real`; la hoja canónica `docs/PASO5_FIRMA_EDUCACION.json` tiene 42
(las 18 del corpus viejo **no aplican**: su texto cambió). Cada decisión
lleva su propio `fecha` (la hoja acumula firmas de varias sesiones).
Evidencia de la corrida: `docs/PASO5_EVIDENCIA_2026-12-10.md` —
**TODO CUADRA** (76 verificaciones con frase literal + 24/24 firmas).

**Requisitos de idioma (corpus)**: `required` (regla) 62 · `preferred` 23 ·
`inferred` (regla) 129 · `inferred` (`source_field`) 515 · `ambiguous`
(regla) 73 · `ambiguous` (`source_field`) 19. Antes del fix: `required` 56 y
`ambiguous source_field` 70 → los **51** `source_field` ambiguos se
resolvieron (o el texto dio el nivel, o la regla lo cubre).

**Dominios (regla C)**: **688 de 697 ofertas clasificadas** por IA
(`job_dominio`, 1401 filas; 1399 con `gemma4-e2b-qat` local + 2 de Amazon
con `gemini-2.5-flash`); 9 ofertas sin dominios (la IA no vio ninguno).
Más pedidos: `atencion-cliente` 276 · `soporte-ti` 211 · `ventas` 135 ·
`administracion` 121 · `logistica` 119 · `desarrollo-software` 105.
Lado del perfil: `profile_fact_dominio` 29 (asignados con
`jobpulse-v15 dominio asignar`, determinista).

**Perfil (87 facts)**: skill **60** (0 sin código) · areas **2**
(`informatica`, `servicio_cliente`) · education 2 · language 2; los hechos de
categorías que el motor no lee (experience 9 / certification 6 / contact 5 /
summary 1) siguen sin código a propósito. Cobertura de skills del corpus:
**46 de 283**. `profile_hole_decision`: **242 filas** (1 licencia + 3 idiomas +
1 educación + 237 skills que el CV no menciona): el titular las revisó y
confirmó «no aplica».

**Huecos del pase IA** (medido el 2026-12-10, tras la migración 034):
`salary` 23 huecos (**2 recuperables**, 21 «sin dato»: son los rellenos de
ANE, que ya no se guardan) · `languages` 12 huecos (2 recuperables, 10 «sin
dato») · `skills` 1 (0 recuperables) · `employment_type` 10 (0 recuperables).
Críticos: `city` 148 · `region` 84 · `work_mode` 309 (los 3 con **0
recuperables**: son avisos que la fuente no publica) · `date_published` 0.

> Antes de la migración 034 el contador decía `salary` 4 huecos y
> `languages` 0: la basura estaba **guardada** y el contador la daba por
> buena. Ahora contador y extractor dicen lo mismo.
>
> **Los 3 avisos de P8 se reprocesaron** (2026-12-10) con el pase dirigido
> (`tools\pase_ia_dirigido.py`): 2 recuperaron su idioma real (Indeed C1,
> Workday inglés+español) y 1 (`elempleo-880738`) confirmó que **su texto
> no menciona ningún idioma** → sigue sin requisito, y es un «sin dato»
> real, no un fallo.

**Fuentes**: 14 plataformas (4 `browser`: ane, elempleo, indeed, linkedin ·
9 `api`: ashby, cinde, greenhouse, harvie, lever, procomer, recruitee, workable,
workday · 1 `rss`: successfactors). 129 sitios — workday 51 · workable 46 ·
greenhouse 8 · ashby 7 · successfactors 4 · recruitee 3 · lever 3 ·
+1 cada uno (procomer, linkedin, indeed, harvie, elempleo, cinde, ane).
`review_required` = 0 en todos.

**Pipeline**: `pipeline_etapa` — analisis 3 · backfill 2 · evidencia 2 ·
ia 2 · paso5 2 · reanalisis 2 (el Paso 5 corrito con `run_paso5.py` no
escribe `pipeline_etapa`: solo lo hace `pipeline.ejecutar`).

**Estado usuario**: `user_job_state` 8, todas `dismissed`.

---

## 6. Deudas / alertas detectadas en el análisis

1. **Tres tablas de postulaciones, todas en 0** — `postulacion`,
   `postulacion_senal`, `applications`. Falta decidir cuál es **canónica**
   antes de la Fase D del plan (hoy `applications` ni siquiera tiene FK).
2. **`area_regla` solo por `titulo`** — 185 vacantes cayeron en `otros`.
3. **`requirements_raw` en 186/753** — buscar requisitos solo ahí pierde
   datos; el texto real está en `description_raw` (752).
4. **`user_job_state` = 8 `dismissed`** — el usuario solo descartó 8 avisos.
5. **`pipeline_etapa`**: `scrape` solo 1 corrida; `ia` solo 2.
6. **Hechos de perfil sin `codigo_canonico`** — 21 (experience 9 /
   certification 6 / contact 5 / summary 1): existen pero el motor no los lee
   (solo lee skill/language/education/license; `area` se usa por `value_code`).

---

## 7. Tablas que toca el flujo «mejores puestos»

| Fase | Tablas |
|---|---|
| A - perfil | `candidate_profile_facts`, `profile_hole_decision`, `concepto`, `area` (flujo «Completar perfil», UI v2) |
| B — corpus | `source_*`, `jobs`, `job_area`, `job_analysis`, `job_requirements`, `job_field_status`, `concepto_no_normalizado` |
| C — Paso 5 | `job_match`, `job_match_decision`, `job_analysis`, `job_requirements` |
| D — postulaciones | `postulacion`, `postulacion_senal`, `applications` (vacías) |
| Revisión | (viabilidad se calcula al vuelo, sin tabla) |

---

## 8. Cómo actualizar este documento

1. **Con cada migración nueva** (`0NN_*.sql` + `PRAGMA user_version`):
   - regenerar el listado: `… -X utf8 tools\esquema_bd.py`;
   - revisar §4 (estructura) y §2 (cadena FK) y corregir lo que cambió;
   - actualizar el **número de esquema** de §1.
2. **Con cada corrida relevante**: actualizar §5 (instantánea) o marcarla
   como obsoleta; los recuentos no bloquean nada, pero una instantánea vieja
   engaña.
3. **Al detectar una deuda nueva**: añadirla a §6.
4. Si una tabla **se crea/borra/cambia de columnas** y este doc no se toca,
   se considera el cambio **incompleto**.
