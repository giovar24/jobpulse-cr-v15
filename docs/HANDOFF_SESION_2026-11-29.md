# Handoff — Sesión 2026-11-29

**TL;DR**: se retomó el plan `docs/PLAN_MEJORES_PUESTOS.md` por donde lo dejó
el 2026-11-27 (S2/S4/S5). Resultado: **S1, S3, S4, S5 y S6 cerrados**; **S2 a
medias** (Indeed ✅ 17 avisos nuevos · LinkedIn **bloqueado por un rediseño del
listado**). El corpus pasó de 736 a **753 avisos**, todos analizados, con pase
IA local y **corrida nueva del Paso 5 con evidencia verde** (`exit 0`).

| Pieza | Estado |
|---|---|
| Corpus | **753** avisos (Indeed 30 → 47) · 32 vencidos · 167 sin ciudad |
| Análisis | 752 vigentes (el 753 es el descartado por país) · **0 obsoletos** · 3011 requisitos · **0 sin código** |
| IA local | Funciona (build vulkan `D:\llama-b11662-bin-win-vulkan-x64`): 17/17 nuevos enriquecidos |
| Paso 5 | **`20261129_205406`** (nueva) · filtro por área activo · 752 evaluadas |
| Evidencia | `docs/PASO5_EVIDENCIA_2026-11-29.md` · `verificar_evidencia.py` **exit 0** |
| Suite | **1256 passed + 2648 subtests** (1532 s) |

**NO pusheado** (falta confirmación del usuario). Commiteado: ver §5.

---

## 1. Lo hecho

### 1.1 S2 · corpus fresco (🟡)

- **Indeed**: barrido directo con `scraper.ejecutar_barrido(["indeed-cr"], pages=1)`
  → 30 encontrados / **17 nuevos**. (El intento anterior había fallado por un
  bug ya corregido: `_muro_login` es `async` y se llamaba sin `await` → siempre
  «muro de login»; commit `28b7df2`.)
- **LinkedIn**: **no aporta nada** y ya no rompe. El listado público
  `/jobs/search/?…` **redirige** a `/jobs/search-results/…`; la página
  renderizada tiene **0** `div.base-card`, **0** enlaces `/jobs/view/`, **0**
  JSON-LD y clases ofuscadas (`ekfayq`…). El guest HTTP da **429 persistente
  por IP**. Detalle en `docs/SITIOS_PROBLEMATICOS.md` §3 («Rediseño del
  listado público»).
  **Mejora dejada**: `_listar_http` reintenta 429 (8/16/24 s, 3 intentos) en
  vez de abortar el barrido con 0 avisos (commit `c722ca4`, +2 tests).

### 1.2 B3 · IA local solo sobre lo nuevo

El modelo local **sí arranca** (el bloqueo de Device Guard era del build CPU;
el que usa `instalacion_ia.ruta_llama_server()` es el **vulkan**). Para no
re-enriquecer el corpus ya hecho se usó la API con `exclude_ids`:

```python
r = await iae.run_ia_enrichment(db_path=BD, limit=10_000, only_critical=False,
                               ia_client=cliente, exclude_ids=resto)
iae.reananalizar_tras_ia()   # integra skills/languages al análisis
```

Resultado: **17/17**, `fields_filled` = skills 17 · languages 17 · work_mode 10
· employment_type 17 · 0 estancados. Re-análisis: **13 actualizados**, 60 sin
cambio, 0 errores.

### 1.3 S4 · análisis al día (✅)

- `analysis extract-pending` = **0** sin el flag; con
  `--include-manually-skipped` aparece **1** (`linkedin-4476184789`, el aviso
  de Brasil descartado a mano con `skip_automatic=1`). **El criterio se
  reformuló**: el pipeline excluye por diseño las vacantes descartadas.
- Obsoletos 0 (`text_hash` sin cambios) y **0 requisitos sin
  `codigo_canonico`** de 3011.

### 1.4 S5 · corrida nueva + evidencia (✅)

- `run_paso5.py --dry` → `run_paso5.py`: corrida **`20261129_205406`**.

| Estado | n |
|---|---|
| fuera_de_area | 448 |
| revisar_a_mano | 126 |
| datos_insuficientes | 108 |
| descartada | 45 |
| calificada | 21 |
| sin_requisitos | 4 |

- `generar_evidencia_paso5.py` → `docs/PASO5_EVIDENCIA_2026-11-29.md` (2258
  líneas) · `verificar_evidencia.py` **exit 0** (84 verificaciones con frase
  literal, **29/29 firmas**).
- `generar_revision_pendientes.py` → hoja con **0 casos abiertos**.

### 1.5 Bug REAL: `fuera_de_area` vs. firma `bloqueo_real`

El verificador exigía `estado == descartada` para toda firma `bloqueo_real`.
Con el filtro por área activo, **3 avisos firmados** (Credit & Collections,
Principal Engineer Quality, Production Supervisor I) quedan `fuera_de_area`:
el aviso **no se evalúa**, así que la firma **no se aplica** y no hay
contradicción. Corrección en `evidencia.verificar_evidencia` (se trata como
«firma no aplicable») + nota en la §6 del documento generado + **2 tests**
(el de control sigue fallando si el aviso **sí** se evalúa y no se descarta).

### 1.6 S6 · re-basado al alcance declarado (✅)

Medición (solo lectura, `viabilidad.calcular_viabilidades`):

| Alcance | aplicar | revisar | no_prioritario | sin_datos | veto |
|---|---|---|---|---|---|
| **Filtro por área** (el producto) | 2 | 9 | 206 | 42 | 493 |
| Corpus completo (`evaluar_todo`) | 8 | 16 | 497 | 128 | 103 |

La base de S6 (4+16 = 20) se midió **sin** filtro. **Decisión del usuario
(2026-11-29)**: re-basar el criterio al alcance declarado
(`aplicar`+`revisar` ≥ 10 y `no_prioritario` < 600). Hoy: **11** y **206**.

---

## 2. Límites y trampas descubiertas

| Tema | Detalle |
|---|---|
| LinkedIn | Rediseño del listado: DOM por JS, clases ofuscadas, sin JSON-LD, 429 por IP. **No hay selectores nuevos que copiar**: hace falta medir con **sesión manual** en el Brave del perfil real. |
| Área `otros` | 185 avisos sin área clara (`area_regla` solo mira el título). Entran a la evaluación (no se filtran) y engordan `no_prioritario`. |
| Bandas `revisar` | La banda `revisar` **no** significa «80-85»: cualquier aviso con **≥1 obligatorio faltante** cae en `revisar` aunque su ajuste sea 26 (tope duro del motor). Por eso `aplicar+revisar` es una métrica basta. |
| IA local | El pase es **determinista y sin reintento** para avisos estancados; con `exclude_ids` se evita re-trabajo. |
| `pipeline_etapa` | La última corrida `scrape` registrada como ERROR es del intento fallido de Indeed; los barridos directos **no** dejan fila (solo `pipeline.ejecutar` instrumenta). |
| Vencidos | 32 (5 más que ayer): siguen mostrándose; decisión E4 pendiente. |

---

## 3. Estado de los objetivos (S1–S8)

| ID | Estado | Nota |
|---|---|---|
| S1 perfil completo | ✅ | 87 facts · 60 skills (0 sin código) · 2 áreas · 242 descartes «no aplica» |
| S2 corpus fresco | 🟡 | Indeed ✅ 17 nuevos · LinkedIn ⬜ bloqueado por rediseño |
| S3 ubicación normalizada | ✅ | 90 sin normalizar = país/remoto (los 3 nuevos igual) |
| S4 análisis al día | ✅ | extract-pending 0 (1 descartado excluido por diseño) · 0 obsoletos · 0 sin código |
| S5 corrida + evidencia | ✅ | `20261129_205406` · `verificar_evidencia.py` exit 0 |
| S6 mejores puestos | ✅ | re-basado: 11 ≥ 10 · no_prioritario 206 < 600 |
| S7 postulaciones | ⬜ | 0 registradas · **Fase D sin UI** |
| S8 decisiones E1–E4 | ⬜ | sin tocar |

---

## 4. Cómo retomar (siguiente paso concreto)

1. Leer este handoff + `docs/PLAN_MEJORES_PUESTOS.md` §2.1 y §8.
2. `& $py -X utf8 tools\checkpoint_objetivos.py` para confirmar que sigue
   vigente `20261129_205406` (752 filas, mismas cifras).
3. **Siguiente objetivo natural = S7 (Fase D)**: exponer las postulaciones en
   la UI v2 (hoy solo CLI: `jobpulse-v15 postulaciones …`). Antes hay que
   decidir **cuál de las tres tablas es canónica** (`postulacion`,
   `postulacion_senal`, `applications` — ver `docs/ESTRUCTURA_BD.md` §6).
4. **S2/LinkedIn** solo tiene sentido con sesión manual:
   `login` manual en Brave → medir selectores sobre la página con sesión →
   reescribir `LinkedInFetcher._a_ofertas`/`_listar_navegador` → test en
   `tests/test_linkedin.py`.

## 5. Git

| Commit | Qué |
|---|---|
| `c722ca4` | LinkedIn: reintento del listado ante 429 (8/16/24 s) |
| `d0c7de3` | `SITIOS_PROBLEMATICOS`: rediseño del listado de LinkedIn · S2 a medias |
| `1f9a7a4` | `ESTRUCTURA_BD` + plan: instantánea 2026-11-29, S4/S5 cerrados |
| `e7d6ead` | Evidencia: `fuera_de_area` no contradice `bloqueo_real` |
| (este) | Handoff + S6 re-basado |

**Sin push** (esperando confirmación).

## 6. Archivos clave

| Archivo | Qué tocar |
|---|---|
| `src/jobpulse_v15/evidencia.py` | Verificador de evidencia (firmas vs. estado) |
| `src/jobpulse_v15/linkedin.py` | `_listar_http` (429) · `_a_ofertas` (selectores a rehacer) |
| `src/jobpulse_v15/viabilidad.py` | Bandas y tope por obligatorio faltante |
| `docs/PASO5_EVIDENCIA_2026-11-29.md` | Documento generado (no editar) |
| `docs/PASO5_REVISION_PENDIENTES.md` | Hoja de firma (0 casos abiertos) |
| `docs/PLAN_MEJORES_PUESTOS.md` | §2.1 (medición de hoy) y §8 (estados) |
| `docs/ESTRUCTURA_BD.md` | §2 cadena y §5 instantánea (753 avisos) |

## 7. Contexto

- **Dos Pythons**: app con `.\.venv\Scripts\python.exe -X utf8`; tests con el
  `python` del sistema (`python -m pytest tests/ -q`, ~25 min).
- Esquema **29**, sin migraciones nuevas en esta sesión.
- Backups de la sesión: `data/backups/pre-dismiss-2026-11-27.db`,
  `pre-scrape-2026-11-27.db`, **`pre-ia-2026-11-29.db`**.
- Perfil: 87 facts · skills 46/283 del corpus · **sin título universitario** →
  45 avisos `descartada` por educación y 493 vetos de viabilidad (incluye los
  448 fuera de área).
