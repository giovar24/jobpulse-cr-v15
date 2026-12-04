# ESTADO DEL PROYECTO (sobrescribir al cerrar cada sesión)

> Este archivo ES el estado. Se lee primero y se **reescribe completo** al
> cerrar cada sesión (no se anexan handoffs: la bitácora histórica vive en
> `docs/bitacora/` solo para arqueología). Última actualización:
> **2026-12-04 (apagado remoto de la UI v2 por CLI)**.

## Cómo retomar (próxima sesión)

1. **Verificar la suite antes de tocar nada**: `python -m pytest tests/ -q`
   (~10 min). Última corrida completa: **1326 passed + 2664 subtests**
   (2026-12-04, tras el apagado remoto de la UI v2 por CLI).
2. Después: seguir con "Pendientes en orden" de abajo (IA atascada →
   Workday en 429 → taxonomía → los 3 casos de educación).

## Dónde estamos (una línea)

Corpus reconstruido desde cero (**697 avisos**), pipeline completo procesado
desde la UI v2 con corrida vigente **`20261203_183906`** (evidencia **TODO
CUADRA**, 71 literales). Las firmas educativas de la 2ª persona están aplicadas
(16) y la regla de vía alternativa ya baja la compatibilidad en vez de
promoverla; además, el reconocimiento de la vía alternativa se puede hacer
**con IA** (`via_alternativa.py`, medido 18/18 con Gemini 2.5 Flash), que
resuelve el hueco que dejaban las reglas por regex (8/18). **Nuevo**: la UI
v2 se puede **apagar desde la CLI** (`jobpulse-v15 ui stop`) con cierre
ordenado. Falta: destrabar el pase de IA atascado, reintentar 5 Workday en
429, curar la taxonomía y decidir los 3 casos de educación.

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
| **Vía alternativa (nuevo)** | `src/jobpulse_v15/via_alternativa.py` — la IA clasifica el texto (experiencia / formación / combinación) con **cita literal obligatoria**; la REGLA sigue aplicando la decisión |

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
   **Dato nuevo**: el detector por IA puede revisarlos (dice que su "or
   equivalent" es **otro título** → **no hay vía**, siguen abiertos), pero la
   firma la pone **una segunda persona**, no la IA.
5. Postulaciones: la pestaña nueva de la UI v2 está lista (tablas
   `postulacion` + `postulacion_senal`); sin datos de uso todavía.

> **Descartado (2026-12-04)**: el borrador de reglas con las etiquetas
> "Elegible por equivalencia" / "No cumple título" / "Verificar con
> reclutador" y la sección "Reglas de honestidad al redactar" **no se
> implementará**: era de una herramienta de **repostreo de CV**, no de este
> proyecto. No volver a pedir el texto truncado ni a buscar dónde encajar esas
> etiquetas.

## Última sesión — qué se hizo y por qué (2026-12-04, madrugada)

| Se hizo | Por qué |
|---|---|
| **`ui_apagado.py`** (nuevo) + comando **`jobpulse-v15 ui status` / `ui stop`** | El usuario: *"cierra sesión, actualiza todo programa el equipo para que cierre todo cuando termines"* + *"también que se apague usando un comando de cli"*. Antes no había **ninguna** forma de cerrar la UI v2 desde fuera (la UI clásica tenía `confirm_exit`; la v2 no) |
| La UI v2 escribe su **seña** (`data/usuario/ui_v15.pid`) al arrancar y la **borra** al salir; vigila el aviso con un `after` de 1 s | El cierre lo hace **la propia UI** (es quien sabe cerrarse bien: suelta SQLite y borra la seña). Un `finally` garantiza que la seña no quede colgando pase lo que pase |
| El aviso de cierre se escribe en un `.tmp` y se renombra encima (`os.replace`) | El `rename` es **atómico** en Windows: la UI nunca lee una seña a medio escribir |
| Detección de proceso **sin dependencias**: `ctypes` + `OpenProcess`/`GetExitCodeProcess` y `QueryFullProcessImageNameW` | `psutil` **no está instalado** y no se puede depender de él. Además el nombre del proceso es lo que evita tocar un **PID reciclado** |
| **Falla en modo seguro**: si no se puede verificar que el PID es un proceso Python, el comando **no lo toca** | Es preferible decir "no puedo verificar" y dejar la UI abierta que matar un proceso ajeno |
| **21 tests nuevos** (`tests/test_ui_apagado.py`) + suite completa | Fijar lo determinista: la seña con BOM, la seña corrupta, el PID muerto, el PID ajeno, el aviso atómico. Suite: **1326 passed + 2664 subtests** |
| Docs: `FLUJO_CLI_VS_UI.md` §1.1 (mecanismo + trampas) · `ui_v2/README.md` (contrato) · `AGENTS.md` (gotcha Windows) | Lo que debe sobrevivir a la sesión: **por qué un archivo y no una señal** (en Windows `os.kill(SIGINT)` **mata** el proceso) |
| **Descartado**: el borrador de reglas "Reglas de honestidad al redactar" + las etiquetas "Elegible por equivalencia" / "No cumple título" / "Verificar con reclutador" | El usuario: *"descarta lo del borrador de honestidad, no se implementara, era de un repostorio de cv, asi que no tiene uso"*. Era de otra herramienta, ajena a este proyecto |
| Prueba end-to-end del ciclo completo (arrancar UI → `ui status` → `ui stop` → proceso muerto + seña borrada, exit 0) | Un comando de apagado que no se prueba es un comando que no funciona |

## Última sesión — qué se hizo y por qué (2026-12-03, tarde)

| Se hizo | Por qué |
|---|---|
| **`via_alternativa.py`** (nuevo): la IA decide si el texto abre una vía alternativa al título, con **cita literal obligatoria** | El usuario: *"esto es difícil de tomar con un set de reglas por las variantes… la IA podría resolverlo dado que posee mejor capacidad de detectar cuándo es una variante del concepto"*. Las reglas por regex aciertan **8/18**; la IA con prompt de procedimiento, **18/18** |
| Medición comparativa de **5 detectores** sobre 18 avisos reales etiquetados a mano | Saber cuál sirve: reglas 8/18 · E2B local 12/18 (395 s) · **E4B local 16/18 (520 s)** · **Gemini 2.5 Flash 18/18 (59 s)** · Gemini 3.6 Flash sin cuota |
| Probado **`gemma-4-E4B`** (el 4B sí estaba en `D:\Models\`) | El usuario lo pidió: *"¿intentas con el modelo gemma 4 4b en vez del 2b"*. Sube de 12/18 a 16/18; el 2B canónico se queda corto |
| **Ollama Cloud**: investigado a fondo y **descartado por falta de créditos** | El usuario: *"según lo que indica el sistema debería existir un api key de ollama"*. **Existe y es válida** (la del `.env` como `IA_API_KEY`): `GET /models` → 200 con 27 modelos. Pero `POST /chat` → **402 "Add usage credits"** en **58 variantes** (todos los modelos, con y sin `:cloud`, todas las gamas). El 402 es **a nivel de cuenta**: Ollama Cloud ya **no tiene tier gratuito de inferencia** (todo se cobra por token; lo único gratis es correr el modelo en tu hardware) |
| **`GEMINI_API_KEY`** queda como la externa que sí funciona | Los `pro` dan 429 (cuota) y `gemini-3.6-flash` son **20 peticiones/día**. `gemini-2.5-flash` aguanta y es la que da 18/18 |
| Dos trampas del cliente IA documentadas | (1) `max_tokens=300` **trunca** la respuesta de los modelos que razonan (Gemini 3.x) → default subido a **4000**; (2) `ia_api.CACHE_DIR` se lee **al importar**, así que `JOBPULSE_IA_CACHE` puesto después **no** desactiva la caché (falsea las mediciones) |
| **22 tests nuevos** (`tests/test_via_alternativa.py`) + suite completa | Fijar lo que SÍ es determinista: la cita tiene que ser literal, una respuesta incoherente se descarta, el subtipo se ancla a la cita, un fallo de red no rompe. Suite: **1305 passed + 2664 subtests** |
| Docs: R6.1/R6.2 en `REGLAS_NEGOCIO_EDUCACION.md` + estado de Ollama Cloud en `IA_ENRIQUECIMIENTO.md` | Lo que debe sobrevivir a la sesión: la medición de los detectores y el 402 de Ollama |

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
