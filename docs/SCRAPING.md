# Scraping: cómo funciona cada fuente y qué hacer cuando falla

> Guía técnica de las fuentes: cómo funciona cada una, errores comunes con su
> solución exacta y procedimientos de recuperación. Fusiona la antigua
> `SITIOS_PROBLEMATICOS.md` y `SCRAPING_ESTADO.md`.
> **Última medición real: 2026-12-24** (Workday: sonda de los 8 crónicos
> **6/8 en 429** y, el MISMO día y misma IP, `workday-intel` (healthy)
> respondió **200** → el 429 es **por tenant**; la capa global por IP está
> fría. NO se barrió Workday ese día. Barrido de los otros 78 sitios: 23,7
> min, 380 avisos, **126 nuevos, 0 errores**; ANE con sesión caducada →
> re-login → 120. Lección del 19-12 sigue vigente: la sonda solo prueba el
> listado; listado 200 ≠ detalle 200). Si tocas un scraper, actualiza aquí.

---

## Arquitectura común a los 4

Todos usan **Playwright sobre CDP conectado a TU Brave real** (no abren un
navegador aparte), de modo que las cookies/sesiones que ya tienes en Brave se
reutilizan.

```
┌──────────────┐  CDP :9222  ┌──────────────────┐
│  Fetcher     │────────────▶│  Brave (perfil    │
│  (v1_5)      │  WebSocket  │  real del usuario)│──▶ sitio web
└──────────────┘             └──────────────────┘
```

> **LinkedIn es la excepción (O13 · Ola 3.1):** su listado público se puede
> pedir por **HTTP simple** (sin navegador). El scraper usa HTTP primero y el
> navegador (Brave/CDP) como refuerzo que fusiona resultados y aporta cookies.
> Elempleo también es "navegador primero", pero su listado se puede pedir por
> HTTP (se usa para investigar, no en producción).

### El estado `requiere_login` (O13 · Ola 3.3)

Un sitio que da 0 avisos **porque pide iniciar sesión** no está roto: es otra
cosa. Antes caía en `zero_results` y llenaba la racha de "sitio muerto"
(3 corridas con 0 avisos → `review_required=1`) que el usuario tenía que
revisar sin saber que lo que faltaba era la sesión.

| Pieza | Valor |
|---|---|
| Salud del sitio (`source_sites.health_status`) | `requiere_login` |
| Estado de la corrida (`source_run_sites.status`) | `requires_login` |
| Racha de ceros (`consecutive_zero_runs`) | **NO** cuenta este estado |
| `review_required` | **sí** (el usuario tiene que iniciar sesión) |
| `site mark-reviewed` | Lo reconoce, pero la salud sigue diciendo `requiere_login` |
| UI v2 | La fila de la sonda muestra 🔑; el barrido lista los sitios que piden login |

En código: `jobpulse_v15.requiere_login.RequiereLoginError` (la lanzan ANE,
LinkedIn y Elempleo) → `ingestion.py` la traduce a `requires_login` →
`repository.record_site_result(status=…)` actualiza la salud.

### Requisito previo (el más importante)

Brave debe estar corriendo con **depuración remota en el puerto 9222** y con el
**perfil real**:

```
"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
    --remote-debugging-port=9222
    --user-data-dir="C:\Users\giova\AppData\Local\BraveSoftware\Brave-Browser\User Data"
```

**⚠️ Error de configuración histórico:** `--user-data-dir` debe apuntar a la
**raíz** `User Data`, **NO** a `User Data\Default`. Si apuntas a `Default`,
Chromium crea un perfil NUEVO y vacío dentro de ese directorio: Brave se abre
"como si fuera la primera vez" (sin marcadores, sin sesiones) y el login
siempre falla. Este bug estuvo en `jobpulse-v15.bat` y se corrigió.
**2026-10-27: el MISMO bug se encontró vivo en `BraveManager._get_user_data_dir()`**
(la ruta genérica que usan el botón "Login manual" de Configuración y el CLI
`login`); lo enmascaraba `login_ane.py` — teclea credenciales frescas y ANE
"funciona" — pero con ese perfil Indeed/LinkedIn nunca veían las sesiones
reales. **CORREGIDO el mismo día (O7.1)**: `--user-data-dir` a la raíz +
`--profile-directory={perfil}`.

**Verificar que CDP está vivo:**

```powershell
curl.exe -s http://127.0.0.1:9222/json/version
# Debe responder JSON con "Browser": "Chrome/..."
```

**Error típico si no está vivo:** `BrowserType.connect_over_cdp: connect
ECONNREFUSED 127.0.0.1:9222` → el barrido termina en `error`. Solución: lanzar
Brave con el comando de arriba (o usar el launcher `jobpulse-v15.bat`).
Nota: **desde O7.2 (2026-10-27) el barrido de la UI abre Brave solo** y lo
cierra al terminar (solo si ella lo abrió). Si tu Brave diario corre SIN CDP,
la app no puede abrir el puerto: ciérralo del todo y reintenta. CINDE/Procomer
(API) siempre corren — sus "0 nuevas" son idempotencia normal, no un fallo.

---

## 1) ANE (ane.cr) — sitio estatal, ASP.NET MVC

### Cómo funciona

| Aspecto | Detalle |
|---|---|
| URL base | `https://www.ane.cr` |
| Tipo | Sesión obligatoria (listado y detalles piden login) |
| Login | Usuario/contraseña en `/Cuenta/Login` |
| Credenciales guardadas | `data/empresas/credenciales.json` → clave `"ane"` |
| Verificación de sesión | Visita `/Puesto` y busca enlaces `Puesto/Detalles` |
| Detalles | Se piden por **HTTP** (`context.request.get`) reutilizando cookies del navegador |
| Sesión guardada | `data/usuario/sesiones/ane.json` (cookie de sesión, ver abajo) |

Flujo del fetcher (`src/jobpulse_v15/ane.py`):

1. `connect_over_cdp(port)`
2. `_asegurar_sesion(ctx)`: abre `/Puesto`; si el HTML **no** contiene
   `Puesto/Detalles` → tries restaurar la sesión guardada (ver "la cookie de
   sesión") y, si tampoco, **omite el barrido** con estado `requires_login`
   (log: `ANE: sin sesión de detalle; barrido omitido.`; la corrida queda
   `requires_login`, NO es error).
3. Extrae el listado de vacantes (config del sitio: `search_text` y `pages`).
4. Cada detalle se descarga con `requiere_sesion=True`; si el HTML muestra
   `loginForm` o `Cuenta/RegistroUsuario` → error `sesión ANE caducada`.

### La cookie de ANE es de SESIÓN (medido 2026-11-06)

ANE usa `ASP.NET_SessionId`, que es una **cookie de sesión** (`expires = -1`).
Chromium **no** escribe las cookies de sesión en disco al salir: da igual que
el cierre sea **ordenado** (`Browser.close` por CDP, el arreglo de O12 · 1.5).

| Situación | Resultado |
|---|---|
| Login → raspar con el mismo Brave vivo | ✅ funciona (24 avisos medidos) |
| Login → cerrar Brave (ordenado) → reabrir → raspar | ❌ "sin sesión de detalle" (la cookie se perdió) |
| Login → **guardar la sesión** → cerrar → reabrir → raspar | ✅ funciona (ver abajo) |

**El arreglo (O13):** `jobpulse_v15.sesion_navegador` guarda las cookies del
sitio tras un login exitoso en `data/usuario/sesiones/ane.json` (**fuera del
repo**: `data/usuario/` está gitignoreado; es un token de sesión, un secret).
Cuando el scraper detecta que falta la sesión, restaura esas cookies en el
contexto del navegador y vuelve a comprobar. Si la sesión del servidor caducó,
el archivo se borra (no se reintenta para siempre).

Verificación en vivo (2026-11-06): login → 24 avisos; cerrar Brave → reabrir →
raspar → **24 avisos restaurando la sesión** (antes: `requires_login`, 0).

### Errores comunes y soluciones

| Síntoma | Causa | Solución |
|---|---|---|
| `sin sesión de detalle; barrido omitido` | Cookies de ANE vencidas o perfil equivocado | Re-login (ver procedimiento abajo) |
| `sesión ANE caducada (redirige a login)` | La sesión venció a mitad del barrido | Re-login y repetir |
| `connect ECONNREFUSED` | Brave sin CDP | Lanzar Brave con `--remote-debugging-port=9222` |
| `zero_results` en corrida | Sesión OK pero la búsqueda (`search_text` en site_config) no devuelve nada | Ajustar `search_text` en Administrar fuentes (ej: "Soporte" → "Soporte") o revisar el sitio a mano |
| Jobs con descripción muy corta (30–100 chars) | La descripción real está tras el detalle paginado y no se alcanzó a recuperar | Re-barrido tras re-login; el enriquecimiento IA no inventa descripciones |

### Procedimiento de re-login de ANE

**Opción automática (credenciales guardadas, `auto_login=true`):** ejecutar el
script de login contra CDP — completa usuario/contraseña en `/Cuenta/Login`
y verifica el resultado:

```
python <raíz del proyecto>/login_ane.py --mantener-abierto   # imprime "LOGIN ANE: OK"
```

`--mantener-abierto` deja el Brave vivo: la cookie está en la instancia con la
que vas a raspar (es el flujo que evita el "sin sesión de detalle"). El login
**guarda además la sesión** en `data/usuario/sesiones/ane.json`, así que
también funciona aunque cierres y reabras Brave (ver "la cookie de ANE es de
SESIÓN").

Sin ese flag, el script cierra Brave de forma **ordenada** (`Browser.close` por
CDP, O12 · 1.5): el perfil se vuelca bien (lo que el antiguo
`terminate()`/`kill()` no lograba), pero la cookie de sesión de ANE se pierde
igualmente — por eso la sesión se guarda aparte.

Después de un login OK, reejecutar el barrido:

```
python run_scrapes.py ane     # en el barrido del 2026-10-24 devolvió 120 ofertas
```

**Opción manual:** abrir `https://www.ane.cr/Cuenta/Login` en tu Brave,
loguearte, y volver a ejecutar el barrido. La cookie queda en el perfil y el
siguiente barrido la reutiliza.

**Datos de sesión válidos** (para verificar a mano): entrar a
`https://www.ane.cr/Puesto` con tu Brave; si ves la tabla de vacantes con
enlaces a `/Puesto/Detalles/...`, hay sesión.

---

## 2) Indeed (cr.indeed.com) — SPA con overlays agresivos

### Cómo funciona

| Aspecto | Detalle |
|---|---|
| URL base | `https://cr.indeed.com/jobs` |
| Tipo | SPA (web components); listado por JS, detalles vía RPC |
| Login | **SSO Google** (sin contraseña propia): credencial `sso=google`, usuario `giovar24@gmail.com` |
| Verificación de sesión | `_hay_sesion()`: busca "Cerrar sesión"/`/settings` |
| Muro de login | `_muro_login()`: redirección a `/login` o authwall |
| Descripciones | POST a `/rpc/jobdescs` **por lotes** usando la sesión del navegador |

Flujo del fetcher (`src/jobpulse_v15/indeed.py`):

1. `goto cr.indeed.com/jobs?q=<search_text>&l=<location>`
2. **`_cerrar_popups(page)`** (nuevo): cierra overlays que interceptan clics.
3. Extrae tarjetas con `_JS_EXTRACT_JOBS` (y fallback `_JS_EXTRACT_JOBS_FALLBACK`).
4. Pagina hasta `pages` con el botón `a[data-testid='pagination-page-next']`.
5. `_enrich_descriptions()`: POST `/rpc/jobdescs` en lotes para traer la
   descripción completa de cada `jk`.

### El problema más frecuente: el popup de alertas de empleo

Indeed muestra un popup (`DesktopSERPJobAlertPopup`, dentro de un elemento
`<ifl-portal>`) con el email del usuario prellenado para "crear alerta de
empleo". Ese overlay **intercepta los pointer events** y hace que el click en
la paginación falle con:

```
ElementHandle.click: Timeout 30000ms exceeded.
<input type="email" ... id="DesktopSERPJobAlertPopup-email" ...>
  from <ifl-portal> subtree intercepts pointer events
```

**La versión anterior (v1.4) NO tenía manejo de este popup** (su
`next_btn.click()` era idéntico). Solución implementada en v1_5
(`_cerrar_popups`), que se ejecuta tras cada `goto` y antes de cada click de
paginación:

1. Tecla `Escape`.
2. Click en botones de cierre conocidos: `button[aria-label='Close']`,
   `button[aria-label='Cerrar']`, `button[data-testid='alerts-popup-close-button']`,
   `[data-testid='modal-close-button']`, `button[data-testid='serp_close_button']`.
3. Último recurso: `document.querySelectorAll('ifl-portal').forEach(el => el.remove())`
   — retira la capa de overlays de Indeed (solo contiene modales; no rompe el listado).
4. Si aun así el click falla: reintento con `page.evaluate("el => el.click()")`
   (click JS directo, inmune a overlays).

### Errores comunes y soluciones

| Síntoma | Causa | Solución |
|---|---|---|
| Timeout en click + "intercepts pointer events" | Popup de alertas | Ya resuelto con `_cerrar_popups`; si vuelve a aparecer, agregar el nuevo selector a `_POPUP_SELECTORES` |
| Muro de login al extraer 0 tarjetas | Sin sesión en Brave | SSO Google manual: abrir `cr.indeed.com` y loguearse con Google en tu Brave; el barrido reutiliza la sesión |
| `found 0 cards` sin muro de login | Indeed cambió su DOM | Revisar `_JS_EXTRACT_JOBS` y `_JS_EXTRACT_JOBS_FALLBACK` (selectores de tarjetas) |
| Descripciones vacías | `/rpc/jobdescs` rechazó el lote (sesión/cookies) | Revisar log `Indeed rpc/jobdescs no disponible`; re-login o fetch HTTP por vacante como fallback |

---

## 3) LinkedIn (linkedin.com) — el más hostil a automatización

### Cómo funciona (reescrito 2026-11-06 · O13 · Ola 3.1)

| Aspecto | Detalle |
|---|---|
| URL base (listado) | `https://www.linkedin.com/jobs/search/?keywords=…&location=…` |
| Tipo | **Listado público por HTTP simple** + refuerzo por navegador |
| Login | **Opcional**: con sesión hay más resultados y menos rate-limit; el login automático dispara CAPTCHA/2FA |
| Muro de login | El navegador sin sesión recibe **authwall**; por eso el listado se pide por HTTP |
| Detalles | Endpoint público **`jobs-guest`**: `https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/<job_id>` |

**Qué cambió (el motivo de los 0 avisos):** el listado que funciona es
`/jobs/search/` (no `/jobs/search-results/`, que responde **999**) y sus
tarjetas son `div.base-card` con `data-entity-urn="urn:li:jobPosting:<id>"`,
`h3.base-search-card__title`, `h4.base-search-card__subtitle`,
`span.job-search-card__location`, `time.job-search-card__listdate` y
`a.base-card__full-link`. Los selectores que se usaban antes
(`[data-occludable-job-id]`, `li[data-job-id]`, `div[data-job-id]`,
`.job-card-container`) **NO existen** en el HTML actual → 0 avisos.

Flujo del fetcher (`src/jobpulse_v15/linkedin.py`):

1. `_listar_http`: pide el listado por HTTP y lo parsea con BeautifulSoup
   (`div.base-card`). El JSON-LD `ItemList` es el **respaldo** (si el DOM
   cambia, el JSON-LD todavía trae título, empresa y ubicación).
2. `_listar_navegador`: si hay CDP, se conecta y fusiona lo que trae
   (más resultados + cookies). Si el navegador recibe **authwall**, se marca
   `requires_login` (no es un error).
3. `_fetch_details_guest`: descripción por el endpoint público `jobs-guest`.
4. Si el guest no responde, `_fetch_details_http` con las cookies del navegador.

**Medición en vivo (2026-11-05/06): 60 avisos** (antes 0), con título,
empresa, ubicación, fecha y descripción.

### S2 RESUELTA (2026-12-01): la causa de los 0 avisos era `location=CR`

**Historia:** el 2026-11-29 se midió "0 tarjetas, DOM ofuscado, JSON-LD
desaparecido" y se concluyó que el listado público había dejado de ser fuente
estable (S2). **Esa conclusión era incorrecta**: la sonda de 2026-12-01 volvió
a medir y el listado `/jobs/search/` responde **200 con `div.base-card`
normales**. La diferencia: la sesión de 2026-11-29 buscaba con
`location=CR` (el **código ISO** que guarda `source_sites.country`), y
`location=CR` **no devuelve ningún resultado** (la página carga vacía, sin
tarjetas que parsear — de ahí el falso "DOM roto").

**Arreglo (en `linkedin.py`):** la búsqueda usa
`site_config["country_query"]` (nombre del país, igual que los demás
fetchers) con respaldo `"Costa Rica"`. Medido: `location=CR` → 0 tarjetas;
`location=Costa Rica` → 60 avisos. **S2 cerrada el 2026-12-02.**

**Además, respaldo por fragmentos (2026-12-01):** si el listado viene vacío
(429 que no cede), el fetcher pide el MISMO listado al endpoint de
fragmentos `jobs-guest/jobs/api/seeMoreJobPostings/search` (10 avisos por
petición, `start` de 10 en 10, mismo parser de tarjetas). Con el bloqueo por
IP de verdad también cae: es respaldo, no magia.

**Advertencia vigente:** el navegador **con sesión** recibe la SPA nueva
(`/jobs/search-results/`, clases ofuscadas tipo `gbakvb`) y ahí
`div.base-card` no existe → el refuerzo por navegador devuelve 0 tarjetas
aunque haya 99+ resultados. El camino bueno sigue siendo el listado público
por HTTP; la sesión solo aporta cookies para los detalles.

### Rate limit del endpoint `jobs-guest` (medido 2026-11-05)

| Espera entre peticiones | Resultado |
|---|---|
| 0 s | 10 peticiones OK y luego **429** (a partir de la #11) |
| **1,5 s** | **19 OK / 0 429** |

Por eso `request_delay` = **1,5 s** por defecto y, ante un 429, se espera y se
reintenta (8 s, luego 16 s, hasta 3 intentos: `_listar_http`). Con un 429 **no**
se prueba enseguida la otra URL: sería el doble de tráfico y otro 429.

**Medido 2026-11-29:** el 429 puede ser **por IP y persistente** (no se
recupera esperando 24 s). En ese caso la caché no ayuda: la corrida debe
seguir sin LinkedIn (el fetcher ya no aborta) o usar una sesión manual.

### Errores comunes y soluciones

| Síntoma | Causa | Solución |
|---|---|---|
| `authwall detectado. Se necesita sesión` | LinkedIn redirige a login | Login manual en tu Brave (linkedin.com), luego re-ejecutar barrido |
| Descripciones cortas/ausentes | `jobs-guest` rate-limited (HTTP 429) | El scraper ya espera 1,5 s y reintenta; si persiste, esperar minutos y re-ejecutar |
| 429 / "Too many requests" | Demasiados detalles seguidos | `request_delay` en `site_config` (0–10 s) o menos `pages` |
| El listado devuelve 999 | Se usó `/jobs/search-results/` | Usar `/jobs/search/` (el que usa `_url_listado`) |
| 0 avisos | Selectores desactualizados | `div.base-card` + `data-entity-urn` (ver arriba) |
| 0 avisos sin error y el listado redirige a `/jobs/search-results/` | **Rediseño del listado (2026-11-29)**: DOM ofuscado y renderizado por JS, sin JSON-LD | Ver «Rediseño del listado público»; RESUELTO (2026-12-01): era `location=CR` (código ISO, 0 resultados), no un cambio de DOM → ya corregido con `country_query`; ver §S2 RESUELTA |

---

## 4) Elempleo (elempleo.com/cr) — menú lateral que no es el listado

### Cómo funciona (reescrito 2026-11-06 · O13 · Ola 3.2)

| Aspecto | Detalle |
|---|---|
| URL base | `https://www.elempleo.com/cr/ofertas-empleo/` |
| Tipo | Listado + **una navegación por oferta** (el detalle) |
| Login | No hace falta para listar; el botón "Inicia sesión" del encabezado NO es un muro |
| Límite | `site_config["max_ofertas"]` (sin tope por defecto): cada oferta abre su ficha |

**Los 3 bugs reales que daban 0 avisos (verificados 2026-11-05):**

1. **Falso muro de login**: el encabezado de elempleo.com **siempre** trae el
   enlace "Inicia sesión" (es el botón de entrar). La detección `_es_login_wall`
   lo tomaba por un muro y cortaba el barrido en la página 1. Ahora un muro
   real es un **formulario de acceso** (`input[type=password]`,
   `form[action*='iniciar-sesion']`, URL `/iniciar-sesion`), y si hay
   `.result-item` en la página **no** hay muro.
2. **`.ee_list-item` NO son las ofertas**: es el **menú lateral** ("Todos los
   anuncios de empleo", filtros...). Las ofertas siguen en **`.result-item`**
   con `.js-area-bind.area-bind` dentro.
3. **El filtro de país miraba el cantón**: la ubicación del aviso es "San José"
   y el país ("Costa Rica") va aparte → se descartaban **todas** las ofertas.
   Ahora `_pasa_filtro_pais` mira título + empresa + ubicación + país.

Además: la empresa ya no viene en `datalayertag` sino en `.js-offer-company`;
la descripción se lee de `.description-block` y los requisitos de las etiquetas
`.requirements-content li .info-tag-not-select` (el aviso no tiene sección
"Requisitos"); la ciudad de la ficha es `.js-offer-city`.

**Medición en vivo (2026-11-05): 3 avisos** (antes 0) con descripción,
empresa, ubicación y fecha.

### Errores comunes y soluciones

| Síntoma | Causa | Solución |
|---|---|---|
| 0 avisos y el log dice "login-wall detectado" | Falso positivo del botón del encabezado | Ya corregido: solo un formulario de acceso es muro |
| 0 avisos y el log dice "sin tarjetas" | Se buscaron `.ee_list-item` (menú lateral) | Ya corregido: `.result-item` + `.js-area-bind.area-bind` |
| 0 avisos y no hay error | El filtro de país descartó todo (ubicación = cantón) | Ya corregido: se mira también el país |
| El barrido tarda mucho | Cada oferta abre su ficha | `site_config["max_ofertas"]` (ej: 20) |
| Faltan requisitos | El aviso no tiene sección "Requisitos" | Se leen las etiquetas `.requirements-content` |

---

## Checklist de diagnóstico rápido (los 4 sitios)

1. **¿Brave vive con CDP?** → `curl http://127.0.0.1:9222/json/version`
2. **¿Es el perfil real?** → si Brave se ve vacío, el launcher (o
   `BraveManager`) apunta a `User Data\Default` (mal) en vez de `User Data`
   (bien).
3. **¿Hay sesión en el sitio?** → abrir el sitio en tu Brave y verificar a mano.
4. **¿Qué dijo la última corrida?** → tabla `source_run_sites` en la BD
   (`status`, `error_message`).
5. **¿El sitio cambió su DOM?** → abrir el sitio con "Inspeccionar" y comparar
   los selectores del fetcher.

## Rate limit de Workday (medido 2026-12-01/02) — el 429 es GLOBAL por IP

> **CORRECCIÓN DE CAUSA RAÍZ (medido 2026-12-25 — leer ANTES que todo lo
> demás de esta sección): el 429 NO es un rate-limit, es un Cloudflare
> managed challenge al FINGERPRINT TLS/HTTP del cliente.** Ver
> «Causa raíz 2026-12-25» más abajo; lo que sigue (presupuestos, ventanas,
> topes) se mantiene como **freno de ritmo**, no como descripción del
> límite.

### Causa raíz 2026-12-25: el 429 es un challenge de Cloudflare, no un cupo

**Medido hoy, misma IP, mismos minutos, mismo endpoint, mismo body, misma
User-Agent — variando SOLO el cliente HTTP:**

| Cliente | `hpe` | `synnex` | `intel` |
|---|---|---|---|
| **urllib** (el fetcher actual) | **429 challenge** (16:39 y 16:46) | **429 challenge** (16:39) → **200** (16:46) | 200 |
| **curl.exe** (`-d @archivo`, headers idénticos a urllib) | **200** (76 avisos) | 200 | 200 |

Evidencia de las cabeceras (sonda con `--cabeceras`, nueva):

- El 429 trae `cf-mitigated: challenge`, `server: cloudflare`,
  `content-type: text/html` (página HTML de ~28 KB con
  `server-timing: chlray`) y **NO trae `Retry-After` ni `X-RateLimit-*`** →
  por eso el «honrar Retry-After» del fetcher nunca honró nada: no hay
  ventana declarada que honrar.
- El 200 trae `content-type: application/json` y cookie `PLAY_SESSION` de la
  app Workday (Play) → llegó al backend, no solo al CDN.
- **curl con los MISMOS headers de urllib sigue en 200** → el
  discriminante NO son los headers: está en la pila TLS/HTTP (JA3/ALPN/
  comportamiento de conexión), que es lo que puntúa el WAF.
- Mismo hallazgo público reproducible: `career-ops` #7182 y #7785 (Node
  `fetch`/undici recibe el challenge; `curl` y `node:https` pasan, desde la
  misma máquina, IP y minuto; cambiar de IP no ayuda; es determinista por
  cliente, no por ritmo).

**Qué explica y qué corrige de lo medido antes:**

- **Es adaptativo, no un castigo de días**: `synnex` pasó de 429 a 200 con
  el MISMO urllib en 7 minutos → el score del WAF se decae solo. Los
  «bloqueos de 6 días» (12-12 → 12-19) eran re-probes hechos a un score
  todavía elevado **con un cliente de riesgo alto**: cada reintento con
  backoff volvía a sumar peticiones de riesgo y **un challenge no se pasa
  esperando 20-120 s** (la ventana de decaimiento es de minutos).
- **La «segunda capa por tenant» (medida 2026-12-16)** no es un cupo por
  tenant: son configuraciones WAF **distintas por tenant** (algunos zonas
  desafían a este cliente y otras no) más el score adaptativo. Un tenant
  tranquilo «pasa» porque su zona lo deja, no porque tenga cupo.
- **La correlación con el volumen sigue siendo cierta, pero como
  elevación de score**, no como cuenta: 172 detalles en el 12-12 quemaron
  la IP porque el ritmo + el fingerprint la mantuvieron en zona de
  challenge; el tope de 5 y la ventana de 3 días siguen siendo frenos de
  ritmo válidos (y baratos), solo que **no describen el mecanismo**.
- **La lección «listado 200 ≠ detalle 429» (2026-12-19) se midió con
  urllib**: con transporte curl habría que re-verificarla (pendiente).

**Medidas tomadas (2026-12-25):**

1. **Transporte curl** en `WorkdayFetcher._request_json` (listado y
   detalle): `workday.pedir_cxs()` intenta `curl.exe` (cero dependencias
   nuevas; Windows 10+ lo trae) y **cae a urllib solo si curl no está
   instalado**. Un challenge no se pasa esperando, pero SÍ se pasa con otro
   cliente: cambiar el transporte ataca la causa, no el síntoma.
2. **Detección explícita del challenge**: `workday.es_challenge()`
   (cabecera `cf-mitigated: challenge`) → **error inmediato SIN reintentos**
   (mensaje que contiene «429» para que el cortacircuitos de plataforma lo
   siga contando). El backoff + `presupuesto_429` queda SOLO para un 429
   sin challenge (rate-limit «de verdad», no observado hasta hoy).
3. **La sonda usa el MISMO transporte** que el fetcher
   (`tools/sonda_workday_429.py` → `pedir_cxs`): así «exit 0» significa
   «el fetcher va a pasar», no «urllib pasó una vez».

**Validación en vivo (2026-12-25, tras implementar):** sonda con el
transporte curl → **`accenture`, `ing` y `roche` en 200, exit 0** —
`roche` estaba en `error` **desde el 12-03 y NUNCA había respondido 200**
(se asumía «bloqueo persistente del tenant»; era el cliente). Tests:
`tests/test_workday.py` 49 passed (6 nuevos: challenge sin reintento,
curl primero, parseo de salida de curl, `es_challenge`).

**Pendientes de medir (NO asumir):**

- ¿El transporte curl también es desafiado a ritmo alto? (Primer barrido
  con curl: mirar si aparece `cf-mitigated` y cuántos `detalles_pedidos`
  aguanta.) Si aparece, el siguiente paso es el navegador CDP (Brave) como
  transporte, no subir topes.
- ~~¿Sigue valiendo «listado 200 ≠ detalle 429» con curl?~~ **Respuesta
  parcial 2026-12-25**: con score bajo, la MISMA URL de detalle devolvió
  **200 con ambos transportes** (cuerpo idéntico de 9.430 bytes) → el
  split del 12-19 era urllib **con score elevado**, no algo propio del
  endpoint de detalle. Falta confirmarlo durante un barrido real con curl.
- El 500 `{"errorCode":"HTTP_500"}` que dio curl en la primera prueba era
  **un artefacto de PowerShell** (comió las comillas del JSON pasado con
  `-d '{...}'`): pasar el body con `-d @archivo` o stdin. **No es un
  estado de Workday; no perseguirlo.**

| Prueba | Resultado |
|---|---|
| Mismo endpoint a 1 s | ráfagas de **10-16 OK** y luego bloques sostenidos de 429 (minutos) |
| 15 detalles distintos a 2 s | 10/15 OK |
| Cambiar el User-Agent (JobPulse vs navegador) | **sin diferencia** — el límite mira el ritmo, no el cliente |
| Golpear solo `hpe` | `synnex` (otro tenant) también responde 429 → **el cupo es por IP** |
| El listing `POST /jobs` | NO trae descripción → los detalles son obligatorios |

**Arreglo (2026-12-01, NO revertir):** `request_delay=8.0` entre detalles,
5 reintentos con `Retry-After` y retroceso 20·2^n (tope 120 s), pausa entre
páginas del listing, `PAUSA_MISMA_PLATAFORMA=15 s` en `scraper.py` entre
sitios seguidos de la misma plataforma, y `pages: 1` en el site_config de los
51 sitios Workday. Coste: un barrido completo tarda ~2 h, pero sacó
**204 avisos de 51 sitios** (antes: 14 avisos y 35 sitios en error).

**Presupuesto de 429 por sitio (2026-12-11, NO revertir):** el 429 se reintenta
**por URL**, y cada aviso es una URL de detalle → un tenant castigado
reintentaba el 429 en **cada uno** de sus avisos, con tramos de hasta 380 s
(5 × 120 s). Medido en el barrido del 2026-12-11: `ing` 12,8 min, `fourseasons`
10,8 min y `roche` 6,4 min **solo esperando**, sin guardar nada; el barrido
murió a las 1 h 59 min 52 s (16:41:08 → 18:41:00) con 40 de 51 sitios hechos.

`WorkdayFetcher(presupuesto_429=120.0)` acota el **tiempo que un sitio puede
pasar esperando 429** (el `request_delay` sano NO cuenta: un tenant grande y
sano con 20 avisos ya tarda ~3 min y no se debe cortar). Al agotarse, el sitio
se marca `error` y se pasa al siguiente; el contador **se reinicia en cada
`fetch()`** porque el CLI de grupo reutiliza un solo fetcher para todos los
sitios. `0` desactiva el tope. Medido: el corte ocurre en la 1.ª o 2.ª espera
(20 s y 40 s), nunca en el 3.º reintento.

**Cortacircuitos con rotación de plataforma (2026-12-12, NO revertir):** el 429
castiga la **IP**, así que insistir en la misma plataforma solo **alarga el
castigo**. `scraper.ejecutar_barrido(cortacircuitos_429=3)`:

1. cuenta los `error` cuyo mensaje contiene `429` **por plataforma** (un
   resultado normal pone el contador a cero);
2. al llegar al umbral, **aplaza** los sitios que faltan de esa plataforma al
   **final del plan** — el barrido sigue con las demás (ANE, LinkedIn, ATS…)
   mientras la IP se enfría;
3. al retomarlos, si vuelve a encadenar el umbral, **omite** los restantes sin
   hacer la petición: estado `omitido_429` y `resumen.omitidos_429`;
4. `pipeline` marca la etapa `scrape` con `ok=False` si hubo `omitido_429`
   (no se finge un barrido completo).

Estados nuevos: `aplazado_429` (solo evento de progreso + `resumen.aplazadas`)
y `omitido_429` (fila en el resumen). `cortacircuitos_429=0` lo desactiva.
**Alcance**: aplica a `ejecutar_barrido` (pipeline `run_full_flow.py`, UI v2);
el bucle de `scrape workday --group` de la CLI tiene su propio recorrido y **no**
lo aplica.

**Tres arreglos del 2026-12-14 (barrido de 129 sitios, 116 ok / 13 error):**
el barrido del 2026-12-12 dejó `indeed-cr` en error por un Brave que se murió a
mitad (`BrowserType.connect_over_cdp: connect ECONNREFUSED ::1:9222`) y 12
sitios Workday en error por el presupuesto de 429 agotado. Medido en la BD: de
los **204 detalles** de Workday pedidos ese día, **181 eran de avisos ya
conocidos** (90 % del tráfico de detalles → el 429 por IP).

1. **Reconexión CDP por sitio + un reintento**
   (`scraper._BraveDeBarrido` / `_ejecutar_sitio`, NO revertir):
   `cdp_vivo(port)` se comprueba **antes de cada sitio de navegador**; si el
   navegador murió, se reabre (`asegurar_brave`) y se sigue. Si el error de un
   sitio de navegador contiene una señal de navegador caído (`ECONNREFUSED`,
   `connect_over_cdp`, `Target closed`, `Browser has been closed`, `websocket`)
   se reabre y se **reintenta UNA vez** con un fetcher nuevo. Un 429 o un error
   del tablero **no** se reintenta (solo golpearía más la IP). El reintento
   crea una segunda fila `source_run_sites` (la primera queda con el error).
   Solo se cierra el Brave que esta corrida abrió (O7.2 se mantiene).
2. **Pasada de recuperación** (`ejecutar_barrido(espera_recuperacion=…)`, NO
   revertir): al terminar el barrido, si quedaron sitios en `error` (de
   plataformas no abandonadas por 429), se espera `espera_recuperacion` s
   (`scraper.espera_recuperacion_configurada`, `JOBPULSE_RECUPERACION_ESPERA`:
   default **900 s** en el pipeline y la UI v2, `0` la desactiva; la espera
   respeta `should_stop` en tramos de 5 s) y se
   reintentan **una vez**. Si en la recuperación una plataforma vuelve a dar
   429, se **abandona** y no se reintentan los demás sitios de esa plataforma.
   El resultado del reintento **sustituye** al anterior en el resumen.
3. **Workday no vuelve a pedir el detalle de avisos conocidos**
   (`WorkdayFetcher.fetch(..., detalles_omitidos=…)` +
   `scraper.detalles_conocidos_workday` + `ingestion` → `touch_source_record`,
   NO revertir): dentro de `DIAS_DETALLE_CONOCIDO = 7` días
   (`site_config["dias_detalle_conocido"]`; `0` = pedir el detalle siempre) el
   aviso se emite como **oferta mínima del listado** (`sin_detalle: True`, sin
   descripción) y la ingesta **solo refresca `last_seen_at`** en
   `job_source_records` y `jobs`. No pisa título, descripción ni ningún campo, y
   **no toca `source_job_memory.last_seen_at`** (esa es la marca de "detalle
   bajado recientemente" que decide la omisión; `touch_source_record` la deja
   intacta, así el aviso se refresca de verdad al vencer la ventana). Si el
   registro de origen no existe, se guarda la oferta mínima igual. Contador
   `detalles_omitidos` en `ResultadoSitio`/`ResumenBarrido`, en
   `pipeline_etapa.detalle_json` y en el log de la UI v2. También aplica al CLI
   `scrape workday` (sitio y `--group`).
   **Coste asumido**: un aviso conocido puede cambiar en el tablero (texto
   nuevo, cierre) y no se enterará hasta que venza la ventana (≤7 días). El
   ahorro medido es ~90 % de los detalles → el 429 por IP deja de dispararse.

**Dos capas de 429, sonda y cadencia (medido 2026-12-16 — NO revertir):**

- **El 429 tiene DOS capas.** (a) *Global por IP*, ya medida el 2026-12-01
  (golpear solo `hpe` hacía responder 429 a `synnex`). (b) *Umbral propio por
  tenant*: la sonda del 2026-12-16 hizo **1 petición por tablero desde la
  misma IP** y 8 de 9 respondieron 429 mientras `unisys` respondió **200** →
  un tablero tranquilo no alcanza su cupo aunque la IP esté castigada con
  otros. Por eso un sitio puede estar en `error` días mientras el resto sigue
  `ok` (histórico en la BD: ~35 tableros nunca fallaron, `goddard` se
  recuperó solo al día siguiente). ~~`roche` en `error` desde el 12-03 =
  bloqueo persistente del tenant~~ **desmentido 2026-12-25**: con transporte
  curl `roche` respondió **200** a la primera — no era el tenant, era el
  cliente (ver «Causa raíz 2026-12-25»).
- **24-12 (medido): el umbral por tenant manda cuando la capa global está
  fría.** Sonda de los 8 crónicos en `error`: **6/8 en 429** (solo accenture
  y unisys 200) y, **el mismo día y desde la misma IP**,
  `workday-intel` (healthy) respondió **200**. Consecuencia operativa: los
  43 tenants healthy son barrables aun con los crónicos castigados — pero la
  **rotación** del barrido elegiría a los crónicos primero (son los que más
  tiempo llevan sin correr) y el cortacircuitos aplazaría a todos → para
  barrer solo healthy haría falta **lista explícita** (la selección manual
  respeta la elección). Ese día NO se barrió Workday (regla: exit 2 de la
  sonda = no reintentar; los crónicos llevan 3+ días en 429: 21-12 y 24-12).
- **Sonda antes de barrer**: `.\.venv\Scripts\python.exe -X utf8 tools\sonda_workday_429.py`
  (solo lectura; 1 petición de listado por sitio; `--todos` para todos los
  tableros, `--sitio <id>` para uno; `--cabeceras` vuelca todas las
  cabeceras). **La sonda usa el MISMO transporte que el fetcher** (curl vía
  `pedir_cxs`, 2026-12-25): **exit 0** = «el fetcher va a pasar» → se puede
  barrer; **exit 2** = hay 429 → no reintentar hoy (el veredicto distingue
  challenge `cf-mitigated` de rate-limit declarado).
  **La sonda NO garantiza que el barrido funcione (medido 2026-12-19, NO
  revertir): la sonda solo prueba el LISTADO, y el LISTADO da 200 cuando los
  DETALLES siguen en 429.** La sonda de hoy dio 2/9 sitios en 200 (accenture,
  intel) → barré esos dos y **los dos fallaron**: `presupuesto de 429 agotado
  (120s)`, `found=0, new=0` (corpus intacto). Es decir, el listado responde
  200 y el detalle de cada aviso responde 429; el presupuesto se agota en la
  1.ª o 2.ª espera y el sitio queda en `error`. **Regla: un 200 en la sonda
  significa "no reintentar está mal", no "el barrido va a pasar".** Si la
  sonda da parcial, se puede probar **UN** sitio (no el grupo entero) y, si
  da `presupuesto agotado`, se para: no reintentar ese día (ver arriba).
  El corpus **no** se daña con un barrido fallido (`found=0, new=0`), pero
  **sí** gasta el presupuesto de la IP y añade una fila `error` a cada sitio.
  **Matiz 2026-12-25**: ese split del 12-19 se midió con **urllib**; la
  misma URL de detalle con score bajo devolvió **200 con urllib y con
  curl** (cuerpo idéntico de 9.430 bytes) → el split era urllib **con score
  elevado** (challenge adaptativo), no algo propio del endpoint de detalle.
  Falta confirmarlo durante un barrido real con curl (pendiente en «Causa
  raíz 2026-12-25»).
- **Nunca reintentar un sitio en error el mismo día.** Evidencia: el
  2026-12-15 hubo **6 corridas de un solo sitio en 11 minutos** (runs
  513–518), todas con `presupuesto de 429 agotado (120s)` → cada reintento
  manda más peticiones a un tenant ya castigado y **alarga la ventana**.
  Recuperación observada: 1-2 días (o cambiar de IP). Cambiar el
  User-Agent **no** ayuda (medido 2026-12-01: el límite mira el ritmo).
- **Cadencia: cada 2-3 días, NO una vez por semana.** La ventana de 7 días
  corre desde el **último detalle**, no desde el último barrido: un barrido
  semanal hace que **todo venza a la vez** (el lote del 12-12 son 172
  detalles que vencen todos juntos el 12-19) = el patrón que bloqueó la IP.
  Con barridos cada 2-3 días los relojes se desincronizan (~40-100 detalles
  por barrido en vez de ~230). Datos por día: 12-03 **44** (limpio) · 12-11
  **46** · **12-12 172 (bloqueo)** · 12-14 30 · 12-15 9.
- **Tope de refresco por sitio (`scraper.MAX_DETALLES_POR_BARRIDO = 5`)**:
  además de la ventana, un barrido pide como máximo **5 detalles de
  refresco por sitio** (los vencidos **más viejos**; el resto se emite como
  oferta mínima y queda para el siguiente barrido, sin pisar el texto
  guardado). Ajuste por sitio: `site_config["max_detalles_por_barrido"]`
  (**0 = sin tope**, para una revisión a fondo). Los avisos **nuevos** no
  entran en el tope (no están en `source_job_memory`), así la captura de
  puestos nuevos no se recorta. Efecto medido: el lote del 12-19 baja de
  **172 a ~97** en el primer barrido y se disuelve en 4 (97/49/18/8).
  Implementación: `scraper.detalles_conocidos_workday` +
  `repository.list_source_job_ids_vencidos` (ordenado del más viejo al más
  nuevo). Aplica al barrido (`pipeline`/UI) **y** al CLI `scrape workday`.

**Rotación de sitios Workday (2026-12-20 — NO revertir):** hasta aquí cada
barrido encadenaba **los mismos 51 tenants**, y cuando la IP estaba castigada
los mismos 8-9 caían siempre (accenture, astrazeneca, fourseasons, gsknch, ing,
roche, safeguardglobal, unisys). Medido el 2026-12-20: **no estaban rotos** —
`workday-intel` (que venía en `error` desde el 12-15) pasó **solo** con 3 avisos
nuevos una vez enfriada la IP. El problema era golpear siempre el mismo conjunto.
Ahora un sitio **ya ejecutado no vuelve a correr en la ventana** y, de los que
quedan, pasan solo los primeros `MAX_SITIOS_WORKDAY_POR_BARRIDO` (los que **menos
tiempo llevan sin correr**): el resto queda **aplasado para la sesión siguiente**
(no se pierde, se reparte).

| Pieza | Valor | Qué hace |
|---|---|---|
| `scraper.VENTANA_REPETICION_WORKDAY` | **3** | Días durante los que un sitio Workday que ya corrió se salta (`JOBPULSE_VENTANA_WORKDAY`, `0` = off). Es la cadencia ya documentada: cada 2-3 días. |
| `scraper.MAX_SITIOS_WORKDAY_POR_BARRIDO` | **17** | Tope de sitios Workday por barrido (`JOBPULSE_MAX_SITIOS_WORKDAY`, `0` = sin tope). 51 tenants → ~3 sesiones. |
| Estados nuevos | `aplazado_ventana`, `aplazado_tope` | **No son errores**: no suman en `ResumenBarrido.errores`, sí en `resumen.aplazados` y en `pipeline_etapa.detalle_json.por_sitio`. |
| Fuente de la fecha | `repository.ultima_ejecucion_sitio` | Última corrida **terminada** de `source_run_sites` (`COALESCE(finished_at, started_at)`, en **UTC**, como `CURRENT_TIMESTAMP`). Las colgadas en `running` no cuentan. |

- **Alcance**: solo `platform_id = "workday"` (única con 429 por IP medido);
  el resto de plataformas pasa tal cual y en su orden original.
- **Quién la activa**: `ejecutar_barrido(rotacion=True)` → la etapa `scrape`
  del pipeline (`run_full_flow.py`, «Procesar») y el barrido de **grupo** de la
  UI v2 (`ejecutar_grupo`). La **selección explícita** de la UI («Ejecutar
  seleccionados») y los tests la tienen **apagada por defecto**: elegir a mano
  un sitio respeta la elección.
- **El tope elige por antigüedad**: sin corrida = primero, después el que más
  tiempo lleva sin correr. Así cada tenant se refresca a ritmo parejo en vez de
  que siempre pasen los mismos.
- **`ResultadoSitio.detalles_pedidos` (medición)**: detalles **bajados de
  verdad** = `jobs_found − jobs_skipped − detalles_omitidos` (solo Workday; en
  el resto queda 0). Es la magnitud que quema la IP y con la que hay que
  **ajustar el 17**: el valor es **inicial y conservador, no un límite medido**
  (aún no hay ni un barrido completo limpio desde que existen los topes de
  detalles). Sale en `pipeline_etapa.detalle_json` (`detalles_pedidos` global y
  por sitio) → `jobpulse-v15 pipeline etapas --json`.
- **Medida previa (por qué 17 y no otro número)**: 12-12 = **176 detalles** en
  un barrido → castigo de 6+ días (falló el 14, 15 y 19); 12-14 = 30 detalles
  (ventana de 7 días) pero sobre la IP todavía castigada. **No hay un umbral
  limpio en la BD**: por eso se instrumenta `detalles_pedidos` y se ajusta con
  evidencia, no con suposición.

**Recruitee:** falla a ratos con `SSL: CERTIFICATE_VERIFY_FAILED` (cadena
incompleta del balanceador); al reintentar responde 200. Tiene reintentos
(3 intentos, retroceso 3·2^n) y 429 honra `Retry-After`. **No marcar el sitio
como roto por un fallo SSL aislado.**

## Estado del barrido de referencia (2026-12-02, tras recuperación)

Corpus final del día: **681 avisos**. El barrido limpio completo (129 sitios,
07:22-09:26) dio 121/129 sin error y 558 avisos; el re-barrido selectivo de
los 8 sitios fallidos (13:01-14:05) sumó **123 avisos más**:

| Fuente | Avisos | Notas |
|---|---|---|
| Workday | **207** | 51 sitios; re-intento recuperó astrazeneca e ing |
| **ANE** | **120** | `login_ane.py --mantener-abierto` + barrer de inmediato: **funciona siempre** (sesión guardada en `data/usuario/sesiones/ane.json`) |
| Harvie | 154 | API |
| LinkedIn | **60** | S2 resuelta (ver arriba) |
| Elempleo | 50 | CDP |
| Indeed | 30 | CDP + popup de alertas resuelto |
| Greenhouse | 15 | ATS |
| Recruitee | **14** | con reintentos SSL |
| Cinde / Workable / Ashby / SuccessFactors / Procomer | 13 / 7 / 6 / 4 / 1 | API/ATS |

**Quedan en 429 (reintentar otro día, IP fría):** accenture, fourseasons,
roche, safeguardglobal. `workday-abb` está sano con 0 vacantes CR ahora
(`zero_results`, no es error).

## Bugs sistémicos corregidos en este ciclo (memoria)

1. **`cli.py` sin guard `if __name__ == "__main__"`** → `python -m
   jobpulse_v15.cli <cualquier comando>` no hacía NADA (exit 0, sin salida).
2. **`.env` no cargado en `run_ia_enrichment`** → "IA no configurada:
   base_url requerido" al llamar el enriquecimiento desde UI/scripts.
   Ahora `load_dotenv()` corre dentro de la función.
3. **Launcher con ruta de Brave equivocada** (exe en `AppData\Local` cuando la
   instalación real está en `C:\Program Files\...`) y perfil apuntando a
   `User Data\Default`.
4. **Popups de Indeed** interceptando paginación (ver sección 2).
5. **LinkedIn con selectores muertos** (ver sección 3) → 0 avisos.
6. **Elempleo con un falso muro de login** (ver sección 4) → 0 avisos.
7. **La cookie de ANE es de sesión y Chromium no la persiste** (ver sección
   1) → la sesión se guarda aparte en `data/usuario/sesiones/`.
