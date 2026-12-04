# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-03 (cierre de sesión)**.

## Cómo retomar (próxima sesión)

1. **Verificar la suite antes de tocar nada**: `python -m pytest tests/ -q`
   (~12 min). Última corrida completa: **1283 passed + 2652 subtests**
   (2026-12-03, tras el cambio de banda de viabilidad).
2. Después: seguir con "Pendientes en orden" de abajo (IA atascada →
   Workday en 429 → taxonomía).

## Dónde estamos (una línea)

Corpus reconstruido desde cero (**697 avisos**), pipeline completo procesado
desde la UI v2 con corrida vigente **`20261203_183906`** (evidencia **TODO
CUADRA**, 71 literales). Las firmas educativas de la 2ª persona están aplicadas
(16) y la regla de vía alternativa ya baja la compatibilidad en vez de
promoverla. Falta: destrabar el pase de IA atascado, reintentar 5 Workday en
429 y curar la taxonomía.

## Estado del corpus y del pipeline

| Pieza | Estado (2026-12-03, cierre de sesión) |
|---|---|
| Avisos | **697** (barrido desde la UI v2: 129 sitios activos, 124 sin error) |
| Análisis | 697/697 vigentes · **2.708 requisitos** · 1 sin `codigo_canonico` (`skill:matlab`, en cola) |
| IA local | Gemma 4 E2B QAT · el pase **queda ATASCADO**: 546 campos críticos pendientes (0 extractos en el último ciclo) |
| **Corrida vigente Paso 5** | **`20261203_183906`** (697 evaluadas, 1.448 requisitos): 24 calificadas · 365 fuera_de_area · 47 descartadas · 148 revisar_a_mano · 113 datos_insuficientes |
| `educacion_no_confirmada` | **3 casos abiertos** (`linkedin-4492766023`, `workday-Senior-Client-Services-Executive_R2025-244318`, `workday-TnF-Manager-Systems---Software_1214477-2`) — su "or equivalent" es OTRO TÍTULO, no experiencia |
| Firmas de educación | **16 en la BD** (todas `no_bloqueo`) · hoja canónica `PASO5_FIRMA_EDUCACION.json` con **40 firmas** (29 de 2026-11-11 + 11 de 2026-12-03) |
| Viabilidad | `aplicar 3 · revisar 2 · no_prioritario 250 · sin_datos 30 · veto 412` |
| Evidencia | `PASO5_EVIDENCIA_2026-12-03.md` · verificar: **TODO CUADRA** (71 literales: 47 descartadas + 3 abiertas + 16 firmas + 5 histology) |
| BD | esquema 29 · `db check` ok · backups: `pre_relanzamiento_2026-12-03.db`, `pre_firma_16_2026-12-03.db` |
| Cola taxonomía | **2.272** variantes sin concepto (se atiende con `taxonomy curate`, NO es bug) |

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

1. **Destrabar el pase de IA** (546 campos críticos): el modelo no extrae
   ninguno en el último ciclo (0 de 410 + 0 de 38). Opciones: revisar los
   `skill`/`language` que no estructuran (los 546 son `city`, `region`,
   `work_mode`, `date_published`, `employment_type`, `salary`), o aceptar que
   el modelo local no sirve para esos campos y ajustar el pase. La caché en
   disco (`data/usuario/ia_cache/`, 8.140 entradas) ya está completa para lo
   que sí se extrajo.
2. **Re-barrido de los 5 Workday en 429** (otro día, IP fría).
3. **Taxonomía**: `taxonomy curate --apply` (reconstruye la cola; después de
   curar hay que **re-analizar los avisos que ya integraron skills** con
   `enrich requirements-source --apply`, antes del backfill y del Paso 5).
4. **Los 3 `educacion_no_confirmada`**: decidir con el usuario si el "or
   equivalent" (otro título) bloquea o no. La hoja está en
   `docs/PASO5_REVISION_PENDIENTES.md`.
5. Postulaciones: la pestaña nueva de la UI v2 está lista (tablas
   `postulacion` + `postulacion_senal`); sin datos de uso todavía.

## Última sesión — qué se hizo y por qué (2026-12-03)

| Se hizo | Por qué |
|---|---|
| Limpieza total (`clean_run.py SI`) con 1 solo backup conservado (28 → 1) | Pedido del usuario: relanzar el corpus en limpio sin borrar lo que el programa necesita (perfil, sitios, taxonomías) |
| Barrido de 129 sitios **desde la UI v2** (botón «Ejecutar grupo» → "Todos") | El usuario pidió que el re-scraping corra desde la UI, no por CLI: 697 avisos, 0 duplicados, 5 Workday en 429 |
| Pipeline completo **desde la UI v2** (botón «Procesar») | Mismo requisito: el pipeline debe correr desde la UI. Corrida `20261203_154519` → evidencia OK |
| Regla R6 de vía alternativa en `matching.py` + `viabilidad.py` | El usuario: *"si el puesto pide un perfil específico debería bajar su compatibilidad, **a menos que** el puesto dé una salida como 'or equivalent experience'"*. Antes, un `required` faltante **promovía** la banda a `revisar` (subía); ahora el hueco educativo con vía alternativa **no** activa el tope: la banda la decide el score |
| Clasificación caso por caso de los 19 `educacion_no_confirmada` | Mi propuesta anterior (`no_bloqueo` para los 19) era incorrecta según la regla del usuario: **3** de ellos ofrecen otro título, no experiencia |
| Firmadas **16** decisiones `no_bloqueo` (5 ya estaban en la hoja canónica con texto idéntico; 11 nuevas) | La 2ª persona acepta la vía de experiencia. Las 3 restantes quedan abiertas |
| Hoja canónica `PASO5_FIRMA_EDUCACION.json`: 29 → 40 firmas | Registro durable de lo firmado; se restaura sola si `clean_run` borra la tabla |
| Nueva corrida de Paso 5 `20261203_183906` + evidencia regenerada | Las firmas solo aplican con una corrida **nueva** (nunca `UPDATE` de la anterior) |
| 3 tests nuevos en `tests/test_viabilidad.py` + suite completa | Fijar la regla nueva: el hueco con vía alternativa no promueve la banda, pero **sí** baja el score. Suite: **1283 passed + 2652 subtests** |
| Fila "Huecos con vía alternativa" en la UI v2 (pestaña Vacantes) + columna en el CSV | El usuario tiene que **ver** por qué un aviso quedó con hueco educativo sin que sea un faltante obligatorio (antes solo veía "Faltantes obligatorios: —" y no sabía por qué bajaba el score) |

## Qué NO rehacer (ya está completo)

- **La limpieza + barrido + pipeline desde la UI v2** (2026-12-03): hechos de
  punta a punta sobre los 697 avisos. No repetir salvo que se scrapeen avisos
  nuevos (solo los pasos sobre lo nuevo).
- **Las 16 firmas educativas**: están en la BD y en la hoja canónica. Si un
  `clean_run.py SI` borra `job_match_decision`, restaurarlas con
  `decision sign --file docs/PASO5_FIRMA_EDUCACION.json` (aplica solo las
  firmas cuyo texto siga idéntico).
- **La regla de vía alternativa**: ya está en el código
  (`matching.evaluar_educacion_con_decision`, `viabilidad.es_knockout`) y
  documentada en `docs/REGLAS_NEGOCIO_EDUCACION.md` (R6) y
  `docs/MOTOR_VIABILIDAD.md`. No volver a discutir el `no_bloqueo`: está
  firmado y medido.
- **La regresión de scraping del 2026-12-01** (tests en verde).
- **ANE**: sesión restaurada y guardada (`data/usuario/sesiones/ane.json`); si
  vuelve a caducar, `login_ane.py --mantener-abierto` y barrer de inmediato.
