# PIPELINE — runbook operativo (el orden NO es negociable)

> Cómo procesar los avisos de principio a fin, con los comandos exactos y las
> comprobaciones de cada paso. Las reglas de negocio del matching viven en
> `AGENTS.md`; las del scraping en `SCRAPING.md`; el estado actual en
> `ESTADO.md`.

## Los dos Pythons (regla que más se rompe)

- **App/CLI/scripts** → venv: `.\.venv\Scripts\python.exe -X utf8 …`
- **Tests** → python del sistema: `python -m pytest tests/ -q`
  (suite completa ~20-25 min; muchos tests crean BD temporal y aplican las
  migraciones: tarda minutos, no segundos — no la cortes).
- `-X utf8` en todo comando que imprima datos de la BD.
- Tras tocar `pyproject.toml`: `.\.venv\Scripts\python.exe -m pip install -e .`

## Cadena completa (correr en orden; cada paso depende del anterior)

```powershell
$py = ".\.venv\Scripts\python.exe"

# 0. ANTES de cualquier operación destructiva: backup
& $py -X utf8 -m jobpulse_v15 backup --output data\backups\<nombre>.db

# 1. SCRAPE — desde la UI v2 (pestaña Scraping) o barrido selectivo.
#    Los tableros API no necesitan navegador; ANE/Indeed/LinkedIn/Elempleo
#    abren Brave por CDP solos (cerrar el Brave diario sin CDP antes).
& $py -X utf8 -m jobpulse_v15 scrape <plataforma> --site <id>   # CLI directa
#    (la UI usa scraper.ejecutar_barrido: misma ingestión)
#    El barrido reintenta una vez un sitio si el navegador murió y hace una
#    pasada de recuperación para los sitios en error tras
#    JOBPULSE_RECUPERACION_ESPERA segundos (default 900; 0 la desactiva).
#    Workday no vuelve a pedir el detalle de avisos vistos hace <7 días
#    (site_config["dias_detalle_conocido"]; 0 = pedir el detalle siempre) y
#    como máximo pide 5 detalles de REFRESCO por sitio y barrido
#    (site_config["max_detalles_por_barrido"]; 0 = sin tope).
#    ANTES de barrer Workday: sonda de IP
#      & $py -X utf8 tools\sonda_workday_429.py
#    exit 0 = limpia (barrer) · exit 2 = 429 → NO reintentar ese día.
#    (2026-12-25: ese 429 era un Cloudflare challenge al fingerprint del
#    cliente, NO un rate-limit; el transporte ya es curl y la sonda lo usa
#    — ver docs/SCRAPING.md «Causa raíz 2026-12-25».)
#    Cadencia Workday: cada 2-3 días, NUNCA semanal (ver docs/SCRAPING.md,
#    sección «Rate limit de Workday»).
#    ROTACIÓN de Workday (2026-12-20): la etapa `scrape` pasa
#    rotacion=True → un sitio que ya corrió en los últimos 3 días queda
#    `aplazado_ventana` y, de los que quedan, solo pasan 17 por barrido
#    (`aplazado_tope`), los que más tiempo llevan sin correr. Los aplazados
#    NO son errores: corren en la sesión siguiente. Ajuste:
#    JOBPULSE_VENTANA_WORKDAY / JOBPULSE_MAX_SITIOS_WORKDAY (0 = off/tope).
#    Ver docs/SCRAPING.md («Rotación de sitios Workday»).

# 2. ANÁLISIS por reglas (idempotente: solo lo que falta)
& $py -X utf8 -m jobpulse_v15 analysis extract-pending --limit 500

# 3. ENRIQUECIMIENTO IA — rellena jobs.skills / jobs.languages
& $py -X utf8 run_enriquecimiento.py        # IA local; externa: --confirmar-externo
#    Vacía la caché de respuestas antes de empezar; --mantener-cache la conserva.
#    Manual:  jobpulse-v15 ia estado-cache | jobpulse-v15 ia limpiar-cache

# 4. RE-ANÁLISIS integrando los campos estructurados de la IA
& $py -X utf8 -m jobpulse_v15 enrich requirements-source --apply

# 5. BACKFILL del código canónico de requisitos ya guardados
& $py -X utf8 -m jobpulse_v15 enrich requirements-canonico --apply

# 6. MATCHING — SIEMPRE corrida nueva (nunca UPDATE de la anterior)
& $py -X utf8 run_paso5.py [--dry] [--evaluar-todo]

# 6-bis. VÍA ALTERNATIVA (la etapa `via` del orquestador la corre sola)
#   La IA clasifica si el aviso abre una vía NO universitaria ("or equivalent
#   experience") o si el "equivalente" es OTRO TÍTULO (sigue exigiendo título).
#   Externo OBLIGATORIO: el E2B local se queda en 12/18 (no alcanza). Medido
#   18/18: Gemini 2.5 Flash (sin cuota desde 2026-12-21) y NVIDIA
#   nemotron-3.5-super-vl-120b → usar NVIDIA con override:
#   En el orquestador va DESPUÉS del paso 6 y, si encuentra alguna vía, corre
#   otra corrida nueva del Paso 5. Manual (equivalente):
& $py -X utf8 -m jobpulse_v15 via list        # ver los casos abiertos
& $py -X utf8 run_via_alternativa.py --proveedor nvidia --modelo nvidia/nemotron-3.5-super-vl-120b-a12b --confirmar-externo
& $py -X utf8 run_paso5.py                    # corrida nueva para aplicarla
#   La etapa `via` con proveedor EXTERNO exige confirmar_externo (la UI lo
#   pregunta; `run_full_flow.py --confirmar-externo`). Sin confirmación se
#   omite y no envía nada.

# 6-ter. DOMINIOS DE CADA OFERTA (regla C, opcional; también antes del paso 6)
#   La IA lee el aviso COMPLETO y devuelve QUÉ dominio de trabajo pide
#   (soporte-ti, desarrollo-software, logistica...) con años y cita literal.
#   El motor (capa 3) los aplica SOLO a los requisitos cuya evidencia casa
#   con la cita; si no casa, se resuelve por alias (capa 1). La IA clasifica;
#   la regla decide; la IA nunca descarta.
& $py -X utf8 -m jobpulse_v15 dominio ofertas  # ver lo clasificado
& $py -X utf8 run_dominios.py                  # local (E2B) por defecto
#    externa: --proveedor google --modelo gemini-2.5-flash --confirmar-externo
#    ya clasificadas se saltan; --reclasificar las vuelve a consultar.
#   -> guarda en `job_dominio` (anclado al text_hash); después: paso 6 nuevo.

# 6-quater. NOTA INFORMATIVA DE HUECOS CRÍTICOS (opcional, NO vinculante)
#   R7 + C: la REGLA calcula qué dominios del aviso no cubre el perfil; la IA
#   solo REDACTA la explicación con cita literal. NO toca job_match,
#   viabilidad ni el ranking ATS; se ancla a text_hash + perfil_hash.
#   En la UI v2 se genera bajo demanda en el detalle de la vacante.
& $py -X utf8 run_nota_huecos.py --listar
& $py -X utf8 run_nota_huecos.py --job <job_id>
& $py -X utf8 run_nota_huecos.py --job <job_id> --forzar   # regenerar

# 7. EVIDENCIA + verificación + hoja de revisión
& $py -X utf8 generar_evidencia_paso5.py
& $py -X utf8 verificar_evidencia.py        # exit 0 = TODO CUADRA
& $py -X utf8 generar_revision_pendientes.py
```

### Reglas del orden (por qué)

- Los scrapers **no** rellenan `skills`/`languages`: los produce el pase IA
  (paso 3). Sin el paso 3, el paso 4 no integra nada.
- `analysis_flow.extract_job_analysis` es la implementación única del
  análisis (la usan CLI, UI v2 y `run_full_flow`): no duplicar lógica.
- El Paso 5 evalúa solo las áreas marcadas en el perfil (por defecto);
  `--evaluar-todo` las ignora. Cada cambio de reglas = corrida NUEVA.
- Si se cambia un **parser**: re-barrer el sitio (`--revisitar` en ANE) y
  re-analizar; `job_analysis.text_hash` detecta el texto cambiado solo en el
  paso `reanalisis` del orquestador.
- Si se cambia la **taxonomía** (migración `02x_taxonomia_*`): re-analizar
  TODOS los avisos con `enrich requirements-source --apply` antes del
  backfill y del Paso 5.
- La **vía alternativa clasificada por IA** (etapa `via`) va **después** del
  Paso 5: la clasificación se guarda en `job_match_via_ia` y, si hay alguna
  vía, la etapa corre sola una corrida **nueva** del Paso 5. La IA nunca
  descarta una vacante y la firma de la 2ª persona manda sobre ella. Manual:
  el script `run_via_alternativa.py` y otra corrida del Paso 5.
- Los **dominios de cada oferta** (paso 6-ter, regla C) también van **antes**
  del paso 6: se guardan en `job_dominio` anclados al `text_hash` (si el aviso
  cambia, dejan de aplicar). Solo se saltan los ya clasificados (`--reclasificar`
  los reconsulta). **Primero** los dominios del PERFIL con
  `jobpulse-v15 dominio asignar` (sin eso el motor no tiene años que comparar).

## Orquestador (equivalente a los pasos 2-7)

```python
from jobpulse_v15 import pipeline
resultado = pipeline.ejecutar(repository)   # sin etapas: ("analisis","ia","reanalisis","paso5","via","evidencia")
print(pipeline.resumen_linea(resultado))
```

- Lo usan la CLI (`run_full_flow.py`) y la UI v2 (botones "Procesar" y
  "Enriquecer IA"). **No scrapea ni hace backfill** salvo que se pida
  explícito (`scrape` exige `sites=`).
- Cronometra cada etapa en `pipeline_etapa` (migración 024); consulta:
  `jobpulse-v15 pipeline etapas [--json]`. Es aditivo: si falla, la corrida
  sigue.

## Comprobaciones (¿el scrape llegó bien?)

| Comprobación | Dónde | Señal de problema |
|---|---|---|
| La vacante existe | `jobs` + `job_source_records` + `source_job_memory` | `jobs_new>0` pero no aparece |
| Tiene área | `job_area` (se clasifica al guardar) | sin fila → clasificación rota |
| Tiene análisis | `job_analysis` (`is_current=1`) + `job_requirements` | sigue en `extract-pending` |
| El matching la ve | `job_match` de la corrida vigente: `total_req>0` | 0 → requisitos sin `codigo_canonico` |
| El estado cuadra | `GROUP BY estado` = nº de jobs | no cuadra → corrida a medias |
| BD sana | `db check` | `integrity_check != ok` o FK violadas |

Un requisito sin concepto queda `codigo_canonico = NULL` a propósito y se
encola en `concepto_no_normalizado` (taxonomía incompleta, no bug). Mirar la
cola antes de culpar al motor.

## Consultas rápidas

```powershell
& $py -X utf8 -m jobpulse_v15 db check
& $py -X utf8 -m jobpulse_v15 site list --needs-review
& $py -X utf8 -m jobpulse_v15 site mark-reviewed --id <id> | --all-needs-review
& $py -X utf8 -m jobpulse_v15 taxonomy curate [--apply] [--limit N]
& $py -X utf8 -m jobpulse_v15 pipeline etapas [--limite N] [--corrida ID] [--json]
& $py -X utf8 -m jobpulse_v15 viabilidad list [--banda aplicar] | top [--limit N]
& $py -X utf8 -m jobpulse_v15 postulaciones correo --dias 90 [--apply]
& $py -X utf8 -m jobpulse_v15 postulaciones workday --apply
& $py -X utf8 -m jobpulse_v15 decision list | decision sign --file <hoja.json> [--dry-run]
& $py -X utf8 tools\estado_bd.py ; tools\progreso_enriquecimiento.py ; tools\huecos_restantes.py
& $py -X utf8 tools\esquema_bd.py            # regenerar mapa del esquema (solo lectura)
& $py -X utf8 tools\corrida_medicion.py [--sin-ia] [--db RUTA]   # ESCRIBE en la BD → respaldar antes
# Medir el efecto de una corrida (ANTES -> corrida -> DESPUES -> comparar)
& $py -X utf8 tools\estado_extraccion.py antes antes.json [--db RUTA]
& $py -X utf8 tools\comparar_extraccion.py antes.json despues.json
```

## Limpieza total (destructiva, solo con pedido explícito)

- `.\.venv\Scripts\python.exe -X utf8 clean_run.py SI`: borra TODO lo
  scrapeado (jobs, análisis, runs, `job_match`, **firmas**, `job_match_via_ia`,
  `job_dominio`, `job_nota_huecos`, `postulacion*`, `pipeline_etapa`);
  conserva perfil, sitios, taxonomías y salud.
- Después de limpiar: `init-sources` NO hace falta si los sitios siguen; los
  scrapers llenan el corpus. La firma de educación se restaura con
  `decision sign --file docs/PASO5_FIRMA_EDUCACION.json` (aplica solo las
  firmas cuyo texto siga idéntico en el corpus nuevo).
