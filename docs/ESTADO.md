# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-03 (cierre de sesión)**.

## Cómo retomar (próxima sesión — seguir con las pruebas)

1. **Suite completa de pytest** (`python -m pytest tests/ -q`, ~20-25 min):
   tras los cambios de scraping del 2026-12-01/02 solo se corrieron los
   archivos tocados (172 passed); la suite completa no se ha vuelto a correr.
   Si algo falla, la causa más probable está en `docs/SCRAPING.md`
   (correcciones con tests propios: test_linkedin 27, test_workday,
   test_recruitee, test_scraper).
2. Después de la suite: seguir con "Pendientes en orden" de abajo
   (firma de los 14 casos → re-barrido 4 Workday → taxonomía).

## Dónde estamos (una línea)

Corpus reconstruido limpio desde la UI v2 y recuperado el re-barrido selectivo
(**681 avisos**); ANE funcionando de nuevo (120 avisos tras login); pipeline
procesado de punta a punta con corrida vigente verificada (TODO CUADRA). Falta:
firma de 2a persona de los casos abiertos y re-barrido de 4 Workday (IP fría).

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-02, cierre de sesión) |
|---|---|
| Avisos | **681** (workday 207, harvie 154, **ane 120**, linkedin 60, elempleo 50, indeed 30, greenhouse 15, recruitee 14, cinde 13, workable 7, ashby 6, successfactors 4, procomer 1) |
| Análisis | 681/681 vigentes; 2.644 requisitos; 1 sin `codigo_canonico` (`skill:matlab`, en cola) |
| IA local | Gemma 4 E2B QAT funcionando (Smart App Control desactivado) |
| **Corrida vigente Paso 5** | **`20261202_150735`** (681 evaluadas): 25 calificadas · 347 fuera_de_area · 49 descartadas · 145 revisar_a_mano · 115 datos_insuficientes |
| `educacion_no_confirmada` | **14 casos abiertos** (hoja en `PASO5_REVISION_PENDIENTES.md`) |
| Firmas de educación | **13 restauradas** de `PASO5_FIRMA_EDUCACION.json` (29 firmadas en total; 16 ancladas a texto viejo que ya no aplica) |
| Evidencia | `PASO5_EVIDENCIA_2026-12-02.md` · verificar: **TODO CUADRA** (81 literales, 13/13 firmas) |
| BD | esquema 29 · `db check` ok · backup previo: `data/backups/pre_relanzamiento_2026-12-01.db` |
| Cola taxonomía | 2.162 variantes sin concepto (se atiende con `taxonomy curate`, NO es bug) |

## Scraping (detalle en `docs/SCRAPING.md`)

- **Funciona**: las 14 plataformas. ANE recuperado (120 avisos; el flujo
  `login_ane.py --mantener-abierto` + barrer de inmediato es fiable).
- **Pendiente**: 4 sitios Workday en 429 (accenture, fourseasons, roche,
  safeguardglobal) — reintentar con la IP fría (otro día).
- **No revertir**: ritmo 8 s de Workday, pausa 15 s entre sitios de la misma
  plataforma, `location=country_query` de LinkedIn, respaldo de fragmentos,
  reintentos SSL de Recruitee (mediciones en `SCRAPING.md`).

## Pendientes en orden

1. **Firmar los 14 `educacion_no_confirmada`** (2a persona): la hoja está en
   `docs/PASO5_REVISION_PENDIENTES.md`; firmar con
   `jobpulse-v15 decision sign --file <hoja.json>` y correr un Paso 5 nuevo.
2. Re-barrido de los 4 Workday en 429 (otro día, IP fría).
3. Taxonomía: `taxonomy curate --apply` (reconstruye la cola; después de
   curar hay que re-analizar los avisos que ya integraron skills).
4. Postulaciones: la pestaña nueva de la UI v2 está lista (tablas
   `postulacion` + `postulacion_senal`); sin datos de uso todavía.

## Última sesión — qué se hizo y por qué (2026-12-02)

| Se hizo | Por qué |
|---|---|
| Limpieza total (`clean_run.py SI`) + respaldo previo | Pedido del usuario: relanzar el corpus en limpio con los scrapers corregidos |
| Correcciones de scraping (Workday 429, LinkedIn `location`, Recruitee SSL, pausa entre sitios) | Barrido previo: 44 errores y LinkedIn=0; mediciones en `SCRAPING.md` |
| Re-barrido de los sitios fallidos desde la UI v2 | Recuperar ANE (120 avisos) y 3 Workday; los 4 restantes siguen en 429 por IP |
| Restauración de 13 firmas de educación | `clean_run` borra `job_match_decision`; la hoja canónica sobrevive en `docs/` y re-aplica solo firmas con texto idéntico |
| Documentación reestructurada | Sesiones perdían tiempo buscando estado y repetían pasos completos |

## Qué NO rehacer (ya está completo)

- Correcciones de scraping del 2026-12-01 (tests en verde, 172 passed).
- Reseteo del corpus: hecho con `clean_run.py SI` (ampliado: borra también
  `job_match_decision`, `postulacion*` y `pipeline_etapa`).
- Cadena completa sobre los 681 avisos (análisis → IA → re-análisis →
  backfill → Paso 5 → evidencia): hecha HOY dos veces (558 y 681). No
  repetirla salvo que se scrapeen avisos nuevos (solo los pasos sobre lo
  nuevo).
- ANE: sesión restaurada y guardada (`data/usuario/sesiones/ane.json`); si
  vuelve a caducar, `login_ane.py --mantener-abierto`.
- La firma de educación NO se vuelve a crear: la hoja canónica es
  `PASO5_FIRMA_EDUCACION.json`; si la BD la pierde (p. ej. otro
  `clean_run.py SI`), restaurarla con `decision sign --file …` (aplica solo
  las firmas cuyo texto siga idéntico).
