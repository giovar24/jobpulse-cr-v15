# Handoff — Sesión 2026-12-02 (reset + relanzamiento limpio del corpus)

## TL;DR

Se cumplió el pedido del usuario: **limpiar el corpus y relanzar el scraping en
limpio desde la UI v2, con las correcciones implementadas**. El barrido limpio
fue el mejor de la historia del repo: **558 avisos, 121/129 sitios sin error**
(antes: 265 avisos, 84/129). El pipeline completo corrió hasta el final:
análisis → IA local → re-análisis → backfill → **Paso 5 corrida
`20261202_110516`** → evidencia generada y verificada (**TODO CUADRA**, 71
verificaciones literales). El usuario sospechó que las correcciones habían
roto el scraping ya resuelto: la auditoría con git + datos demostró lo
contrario (ver "Auditoría" abajo). Nota permanente creada:
**`docs/SCRAPING_ESTADO.md`** (leer al iniciar cada sesión).

## Lo hecho en orden

1. **Diagnóstico del 429 de Workday (mediciones reales, ver nota)**: el
   limitador es por IP, global entre tenants, no depende del User-Agent;
   aguanta ráfagas de ~10-16 peticiones y castiga con bloques de minutos.
   El listing NO trae descripción: los detalles son obligatorios.
2. **Correcciones implementadas + tests** (commit `a96aad6`):
   - `workday.py`: `request_delay=8.0`, 5 reintentos con `Retry-After` y
     retroceso 20·2^n, pausa entre páginas del listing.
   - `linkedin.py`: `location` por `country_query` (nombre de país) en vez de
     `site.country` (`CR`, código ISO, que devuelve 0 tarjetas) + respaldo por
     fragmentos `seeMoreJobPostings` cuando el listado da 429/vacío.
   - `recruitee.py`: reintentos ante SSL transitorio y 429.
   - `scraper.py`: pausa 15 s entre sitios seguidos de la misma plataforma
     (`PAUSA_MISMA_PLATAFORMA`).
   - `site_config` de los 51 sitios Workday normalizado a `pages: 1`.
3. **Nota de estado**: `docs/SCRAPING_ESTADO.md` — qué funciona, qué no,
   mediciones del 429, qué NO revertir. Enlazada en `AGENTS.md` (regla 2 de
   "Al iniciar sesión").
4. **Limpieza y relanzamiento**: backup
   `data\backups\pre_relanzamiento_2026-12-01.db` → `clean_run.py SI` →
   `db check` OK → barrido completo desde la **UI v2** (script
   `run_scrape_ui.py` que dispara `ejecutar_grupo` en la pestaña Scraping).
   Duración 2 h 04 min (07:22-09:26).
5. **Pipeline completo** sobre el corpus nuevo (558 avisos):
   - análisis por reglas: 558/558, 2.343 requisitos, 1 sin código (cola);
   - IA local (`gemma4-e2b-qat`): ciclo 1 = 447 avisos, 0 failed; skills 445,
     languages 435; re-análisis: 514 avisos actualizados;
   - `requirements-source --apply` + `requirements-canonico --apply`
     (quedó 1 requisito sin código: `skill:matlab`, en cola de taxonomía);
   - **Paso 5**: corrida **`20261202_110516`**, 558 evaluadas → 18 calificadas,
     276 fuera_de_area, 46 descartadas (educación), 138 revisar_a_mano,
     80 datos_insuficientes, **20 `educacion_no_confirmada`**;
   - evidencia `docs/PASO5_EVIDENCIA_2026-12-02.md` +
     `verificar_evidencia.py` → **TODO CUADRA** (71 literales).
6. **Auditoría pedida por el usuario** ("lo rompiste"): con `git diff` se
   probó que `elempleo/ane/indeed/browser_manager/ingestion/sesion_navegador`
   tienen CERO cambios y que los selectores/backoff de LinkedIn del
   2026-11-05 siguen intactos; la comparación de calidad de datos nuevo vs
   respaldo dio igual o mejor en todo (Workday desc media 4.598 vs 3.958,
   0 avisos con descripción recortada). Tests de scraping: **172 passed**.

## Decisiones

- El ritmo lento de Workday (8 s + reintentos) es el precio de sacar 204
  avisos: un barrido completo tarda ~2 h. NO bajarlo sin releer la nota.
- `PAUSA_MISMA_PLATAFORMA = 15 s` en el barrido (el 429 es global por IP).
- La nota `docs/SCRAPING_ESTADO.md` es la fuente de verdad del scraping y se
  actualiza cuando se toca un scraper (regla nueva en AGENTS.md).

## Estado del corpus (fin de sesión)

- jobs **558** (workday 204, harvie 154, linkedin 60, elempleo 50, indeed 30,
  greenhouse 15, recruitee 14, cinde 13, workable 7, ashby 6, successfactors 4,
  procomer 1); 0 avisos sin análisis; work_mode sin NULL.
- Corrida vigente Paso 5: **`20261202_110516`**. Evidencia verificada.
- `db check`: ok, 0 violaciones FK. Backup previo a la limpieza:
  `data\backups\pre_relanzamiento_2026-12-01.db`.
- IA: Smart App Control ya desactivado; llama-server funciona (build 11662).

## Cómo retomar

1. Leer `docs/SCRAPING_ESTADO.md` y el handoff más reciente.
2. **Firmar los 20 `educacion_no_confirmada`** con la 2a persona
   (`generar_revision_pendientes.py` aún no se corrió en esta sesión;
   correrlo, revisar, y `decision sign` con la hoja firmada). Ver
   `docs/PASO5_REVISION_PENDIENTES.md`.
3. Los 7 Workday en error (abb, accenture, astrazeneca, gsknch, ing, roche,
   safeguardglobal) y ANE (login) se recuperan re-barrido selectivo desde la
   UI cuando la IP esté fría.
4. La cola de taxonomía (1.818 variantes sin concepto, 1 requisito
   `skill:matlab`) se atiende con `taxonomy curate`.

## Archivos clave

- `docs/SCRAPING_ESTADO.md` (NUEVA, leer), `AGENTS.md` (regla de lectura).
- `src/jobpulse_v15/workday.py`, `linkedin.py`, `recruitee.py`, `scraper.py`.
- `data/backups/pre_relanzamiento_2026-12-01.db` (corpus anterior completo).
- `C:\Users\giova\AppData\Local\Temp\opencode\run_scrape_ui.py` (dispara el
  barrido desde la UI real), `scrape_ui.log` (bitácora).

## Pendiente inmediato

1. `generar_revision_pendientes.py` + firma de los 20 casos de educación.
2. Re-barrido selectivo de los 7 Workday en error + ANE (con sesión).
3. Commitear el handoff de esta sesión (hecho junto a este archivo).
