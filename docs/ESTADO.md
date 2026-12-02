# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-02**.

## Dónde estamos (una línea)

Corpus reconstruido limpio desde la UI v2 (**558 avisos**) y procesado de
punta a punta; Paso 5 con corrida vigente verificada (TODO CUADRA); scraping
auditado y estable. Falta: firma de 2a persona de 14 casos y re-barrido
selectivo de 7 Workday + ANE.

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-02) |
|---|---|
| Avisos | **558** (workday 204, harvie 154, linkedin 60, elempleo 50, indeed 30, greenhouse 15, recruitee 14, cinde 13, workable 7, ashby 6, successfactors 4, procomer 1) |
| Análisis | 558/558 vigentes; 2.343 requisitos; 1 sin `codigo_canonico` (`skill:matlab`, en cola) |
| IA local | Gemma 4 E2B QAT funcionando (Smart App Control desactivado); 447 avisos en ciclo 1, 0 failed |
| **Corrida vigente Paso 5** | **`20261202_115023`** (558 evaluadas) |
| Resultado Paso 5 | 18 calificadas · 276 fuera_de_area · 46 descartadas · 138 revisar_a_mano · 80 datos_insuficientes |
| `educacion_no_confirmada` | **14 casos abiertos** (ver `PASO5_REVISION_PENDIENTES.md`) |
| Firmas de educación | **13 restauradas** de `PASO5_FIRMA_EDUCACION.json` (29 firmadas en total; 16 ancladas a texto viejo que ya no aplica) |
| Evidencia | `PASO5_EVIDENCIA_2026-12-02.md` · verificar: **TODO CUADRA** (78 literales, 13/13 firmas) |
| BD | esquema 29 · `db check` ok · backup previo: `data/backups/pre_relanzamiento_2026-12-01.db` |
| Cola taxonomía | 1.818 variantes sin concepto (se atiende con `taxonomy curate`, NO es bug) |

## Scraping (detalle en `docs/SCRAPING.md`)

- **Funciona**: las 14 plataformas. Barrido de referencia 2026-12-02: 121/129
  sitios sin error.
- **Pendiente**: 7 sitios Workday en error (abb, accenture, astrazeneca,
  gsknch, ing, roche, safeguardglobal — 429 tras agotar reintentos) y ANE
  (requiere `login_ane.py --mantener-abierto`). Se recuperan con re-barrido
  selectivo desde la UI cuando la IP esté fría.
- **No revertir**: ritmo 8 s de Workday, pausa 15 s entre sitios de la misma
  plataforma, `location=country_query` de LinkedIn, respaldo de fragmentos,
  reintentos SSL de Recruitee (mediciones en `SCRAPING.md`).

## Pendientes en orden

1. **Firmar los 14 `educacion_no_confirmada`** (2a persona): la hoja ya está
   en `docs/PASO5_REVISION_PENDIENTES.md`; firmar con
   `jobpulse-v15 decision sign --file <hoja.json>` y correr un Paso 5 nuevo.
2. Re-barrido selectivo de los 7 Workday en error + ANE (con sesión).
3. Taxonomía: `taxonomy curate --apply` (reconstruye la cola; después de
   curar hay que re-analizar los avisos que ya integraron skills).
4. Postulaciones: la pestaña nueva de la UI v2 está lista (tablas
   `postulacion` + `postulacion_senal`); sin datos de uso todavía.

## Qué NO rehacer (ya está completo)

- Correcciones de scraping del 2026-12-01 (tests en verde, 172 passed).
- Reseteo del corpus: hecho con `clean_run.py SI` (ampliado: borra también
  `job_match_decision`, `postulacion*` y `pipeline_etapa`).
- Cadena análisis → IA → re-análisis → backfill → Paso 5 → evidencia: hecha
  HOY. No repetirla salvo que se scrapeen avisos nuevos (en ese caso: solo
  los pasos sobre lo nuevo).
- La firma de educación NO se vuelve a crear: la hoja canónica es
  `PASO5_FIRMA_EDUCACION.json`; si la BD la pierde (p. ej. otro
  `clean_run.py SI`), restaurarla con `decision sign --file …` (aplica solo
  las firmas cuyo texto siga idéntico).
