# Estado del scraping — QUÉ FUNCIONA Y QUÉ NO

> **LEER AL INICIAR CADA SESIÓN** (antes de tocar scrapers, `site_config` o el
> barrido). Esta nota existe para no borrar ni dañar lo que ya funciona.
> Si algo cambia, ACTUALIZAR esta nota al final de la sesión. Fecha de la
> última medición real: **2026-12-02** (barrido limpio completo).

## Veredicto por plataforma (medido 2026-12-02)

Barrido limpio completo (129 sitios desde la UI v2): **121/129 sin error,
558 avisos nuevos, 7 errores** (todos Workday) + ANE en `requires_login`.
Por plataforma: workday **204**, harvie 154, linkedin **60**, elempleo 50,
indeed 30, greenhouse 15, recruitee **14**, cinde 13, workable 7, ashby 6,
successfactors 4, procomer 1.

| Plataforma | Estado | Notas |
|---|---|---|
| cinde, procomer | ✅ OK | API pública (GraphQL/REST), sin navegador. |
| greenhouse, ashby, workable, lever, successfactors | ✅ OK | Tableros ATS; los 429/errores viejos eran del rate-limit global del barrido. |
| harvie | ✅ OK | 154 avisos en el barrido limpio del 2026-12-02. |
| elempleo | ✅ OK | CDP + selectores `.result-item` (ver AGENTS.md). |
| indeed | ✅ OK (con Brave) | 30 avisos; necesita Brave bajo CDP y cerrar el Brave diario sin CDP. |
| linkedin | ✅ OK (arreglado 2026-12-01) | **60 avisos**. Ver correcciones abajo: la causa del 0 avisos era `location=CR` (código ISO) y no el 429. |
| workday | ⚠️ LENTO pero funcional | **204 avisos de 51 sitios** con el ritmo nuevo (8 s + reintentos); 7 sitios siguen en error. Tarda ~2 h. |
| recruitee | ✅ OK (con reintentos) | SSL transitorio (`CERTIFICATE_VERIFY_FAILED`) a ratos; al reintentar responde 200. Ya tiene reintentos. 14 avisos. |
| ane | 🔑 requiere login | Cookie de sesión caducada → `login_ane.py --mantener-abierto` y barrer de inmediato. NO es un sitio roto. |

## Correcciones del 2026-12-01 — NO REVERTIR

1. **`linkedin.py` — la búsqueda va por NOMBRE de país, no por código ISO.**
   El sitio guarda `country='CR'`; `location=CR` devuelve **0 tarjetas**,
   `location=Costa Rica` devuelve 60. Ahora usa
   `site_config["country_query"]` (igual que los demás fetchers). Test:
   `test_la_busqueda_usa_el_nombre_del_pais_no_el_codigo_iso`.
2. **`linkedin.py` — respaldo por fragmentos.** Si el listado `/jobs/search/`
   da 429/vacío, se pide el MISMO listado a `seeMoreJobPostings` (10 avisos por
   petición). Es respaldo, no magia: con bloqueo de IP real también cae.
3. **`workday.py` — ritmo y reintentos.** `request_delay=8.0` (el limitador NO
   depende del User-Agent; probé UA de navegador con 1,5/4/8/12 s), 5
   reintentos con `Retry-After` y retroceso 20·2^n (tope 120 s), pausa entre
   páginas del listing. Test: `test_un_429_se_espera_y_se_reintenta`.
4. **`recruitee.py` — reintentos** para fallos transitorios de red/SSL (3
   intentos, retroceso 3·2^n) y para 429 (honra `Retry-After`).
   Tests: `test_un_fallo_transitorio_se_reintenta_y_no_derrumba_el_sitio`,
   `test_un_429_se_espera_y_se_reintenta`.
5. **`scraper.py` — pausa entre sitios de la misma plataforma**
   (`PAUSA_MISMA_PLATAFORMA = 15.0`): el 429 es GLOBAL (por IP), compartido
   entre tenants; la pausa reparte las peticiones. Test:
   `test_pausa_entre_sitios_de_la_misma_plataforma`.
6. **`site_config` de los 51 sitios Workday normalizado a `pages: 1`** para
   capar el volumen de detalles (cada página = 20 detalles).

## Mediciones reales del 429 de Workday (2026-12-01)

- Mismo endpoint a 1 s: ráfagas de **10-16 OK** y luego bloques sostenidos de
  429 que duran minutos (cupo que se agota y se rellena lento).
- 15 detalles distintos a 2 s: 10/15 OK. A 4 s con UA de navegador: 11/12 OK.
- **El límite es por IP**: golpeando solo `hpe`, `synnex` también devolvía 429.
- Cambiar el User-Agent NO ayuda (UA JobPulse vs UA de navegador, mismas tasas).
- El listing (`POST /jobs`) NO trae descripción: los detalles son obligatorios,
  no hay forma de saltárselos.
- Coste medido con el ritmo nuevo: ~20 ofertas por sitio en 2-9 min → barrido
  completo de 51 tenants ≈ **2 horas** (el 2026-12-02 el barrido completo de
  129 sitios duró 2 h 04 min y sacó 204 avisos de Workday; quedaron 7 sitios
  en error: abb, accenture, astrazeneca, gsknch, ing, roche, safeguardglobal —
  los que más tiempo estuvieron esperando retrocesos de 120 s).

## Límites conocidos (no arreglar a ciegas)

- **LinkedIn con sesión** recibe la SPA nueva (`/jobs/search-results/`, clases
  ofuscadas `gbakvb`): `div.base-card` NO existe ahí y el refuerzo por
  navegador devuelve 0. El camino bueno es el listado público por HTTP +
  fragmentos.
- **LinkedIn 429 por IP**: ~10 peticiones seguidas y castigo; afecta también a
  los fragmentos. `request_delay=1.5` por defecto.
- **ANE** republica avisos con IDs nuevos (duplicates); re-visitar con
  `--revisitar` cuando se cambie el parser.
- **Recruitee transperfect** trae ~800 ofertas globales; el filtro
  `country_query=Costa Rica` deja las de CR.

## Cómo comprobar el estado sin re-rascar

```powershell
$py = ".\.venv\Scripts\python.exe"
# errores por plataforma en las últimas corridas
& $py -X utf8 -m jobpulse_v15 site list --needs-review
# salud e integridad
& $py -X utf8 -m jobpulse_v15 db check
# conteo por plataforma en el corpus
& $py -X utf8 -c "import sqlite3; c=sqlite3.connect(r'data/jobpulse_v15.db'); [print(r) for r in c.execute(\"SELECT platform_id, COUNT(*) FROM source_sites s JOIN jobs j ON j.job_id LIKE s.site_id||'-%' GROUP BY 1\")]"
```

Tests que protegen las correcciones: `tests/test_linkedin.py` (27),
`tests/test_workday.py`, `tests/test_recruitee.py`, `tests/test_scraper.py`.
Al tocar cualquiera de esos módulos, correr esos tests ANTES de pushear.
