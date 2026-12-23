# Enriquecimiento IA (O1) — operación y configuración

Cómo funciona el enriquecimiento de ofertas con IA (local llama.cpp **o**
externa: Ollama, LM Studio, gateways cloud) y cómo operarlo/depurarlo. Todo
configurable desde `.env` (sin tocar código).

## Arquitectura

```
BD jobs ──> ia_enrichment.run_ia_enrichment ──> IAClient (OpenAI-compat)
                                               ├─> llama-server local (8081)
                                               └─> proveedor externo (Ollama Cloud,
                                                   LM Studio, OpenRouter, Gemini…)
```

- Campos **críticos**: `city`, `region`, `work_mode`, `date_published`.
- Campos **secundarios**: `employment_type`, `salary_*`, `skills`, `languages`.
- Guardado selectivo: solo se escriben las columnas que la IA realmente
  tocó (nunca se sobre-escriben skills/languages existentes).
- **Normalización al guardar (2026-12-05)**: lo que devuelve el modelo no se
  guarda tal cual. `work_mode` se resuelve antes por patrones literales (ver
  `_PATRONES_WORK_MODE`); `employment_type` pasa por
  `_normalizar_employment_type` (`Full time`/`FullTime`/`Full Time` →
  `Full-time`, `—` → no se guarda); `languages` pasa por `_limpiar_languages`
  (solo idiomas que la taxonomía reconoce, con clave canónica: se descartan
  `Python`, `HTML`, `Grecia`…).

### Asignación de tareas: local por defecto, externa si el razonamiento lo pide (decidido 2026-12-21)

Regla de decisión del usuario: **la IA local (Gemma 4 E2B QAT) es la
predeterminada para la mayor parte del enriquecimiento** — pase completo de
campos, dominios, y en general todo lo que el E2B resuelve bien (medido:
**26/28** enriquecimiento, **4/4** dominios en el benchmark 2026-12-15).

**La IA externa (con API key propia) es para lo que necesita un razonamiento
más avanzado de lo que el modelo local da.** No es un reparto rígido por
tarea: **el mismo problema puede ser evaluado por uno u otro** — se empieza
por el local y, si el local no resuelve (o la medición muestra que se queda
corto), se escala al externo. Ejemplo real: el local no resuelve bien los
casos **«or equivalent»** (vía alternativa), que exigen distinguir si la
frase abre una vía por experiencia o pide OTRO título.

| Tarea | Local E2B | Externo medido | Hoy se usa |
|---|---|---|---|
| Enriquecimiento (skills/idiomas/campos) | 26/28 | — | **local** |
| Dominios (capa 2) | 4/4 | — | **local** |
| Vía alternativa (R6, «or equivalent») | **12/18** | NVIDIA/Gemini **18/18** | **externo** (razonamiento avanzado) |

- Criterio de escalamiento: **una medición** que muestre que el local se
  queda corto en esa tarea (no la preferencia ni la comodidad). Si el local
  resuelve, queda local.
- La vía alternativa se corre a mano con override de proveedor:
  `run_via_alternativa.py --proveedor nvidia --modelo
  nvidia/nemotron-3.5-super-vl-120b-a12b --confirmar-externo` (Gemini
  quedó sin cuota el 2026-12-21; el E2B no alcanza para esta tarea).
- La key del externo vive en **`NVIDIA_API_KEY`** (o la del proveedor que
  toque), **NO** en `IA_API_KEY`: esa es la genérica y aquí vale `local`
  para el endpoint local.
- **Por qué no «usar el externo para todo»**: el externo cobra por token y
  el texto de los avisos sale de la máquina (aviso + confirmación
  obligatoria); el local es gratis, privado y ya está medido para el pase
  masivo. **Por qué no «usar el local para todo»**: en vía alternativa
  falla 6 de 18 casos (razonamiento insuficiente para la cita literal).
- Si una tarea nueva empatada o superada por un externo, esta tabla se
  amplía **con la medición** que lo justifique, no por preferencia.

### Dos puertas que miran el DATO, no el campo (corregido el 2026-12-10)

Ambas reglas viven en el código como **fuente única**, y las usan el
extractor **y** el contador de huecos (`ia_estado`), para que no puedan
discrepar:

| Puerta | Regla | Qué evita |
|---|---|---|
| **Salario** | `salario.es_salario_de_relleno(raw)` | El rango de relleno de ANE (`₡1 - ₡1`, `₡111 - ₡111`, `₡1 - ₡2`) **no** dispara el prompt: el modelo respondía `salary_min=1` y la basura quedaba guardada (18 avisos medidos). Un rango real (`₡852950 - ₡1758295`) sí se extrae. |
| **Idiomas** | `ia_enrichment._languages_utiles(languages)` | La puerta mira si hay un **IDIOMA REAL**, no si el campo está lleno: un `languages` con lenguajes de programación (`Python`, `Java`) o con **lugares** (`grecia`, `costa rica`) no es un dato de idioma, y el motor lo ignoraba en silencio. Con la puerta vieja («if not languages») 3 avisos quedaron sin requisito de idioma **para siempre**, aunque su texto dijera «English B2». |

> El predicado SQL del contador usa la función SQLite `ES_IDIOMA`, que
> llama a la **misma** función canónica que el Python
> (`idiomas.nombre_idioma_a_variante`): ANE escribe «español» con acento y
> la variante canónica es «espanol». Medido: SQL y Python coinciden en los
> 697 avisos.

Los datos basura que ya estaban guardados se limpiaron con la migración
**034** (`docs/ESTRUCTURA_BD.md` §4.10).

### El salario de relleno: qué es y qué no (decidido el 2026-12-10)

El usuario expliqué el caso real: **en muchos anuncios la persona que
llenó el formulario no quiso o no supo poner el salario**, y el tablero
guardó un `1`. Ese `1` no es una compensación: es un **"no dato" disfrazado
de dato**.

| Lo que escribió la persona | Es un dato? | Por qué |
|---|---|---|
| `₡1 - ₡1`, `₡111 - ₡111`, `₡1 - ₡2` | **NO** (relleno) | Un rango de ≤3 cifras en colones. Nadie cobra 1 colón. |
| `$1`, `€5` (monto suelto) | **NO** (relleno) | El mismo marcador, sin el rango. La regla cierra el hueco por si una fuente nueva lo trae. |
| `¢ 250 mil`, `¢ 550 a 650 mil` | **SÍ** | 250.000–650.000 colones: la palabra «mil» los salva y el patrón solo reconoce el texto **completo**. |
| `₡50000 - ₡50000` | **SÍ** | 50.000 colones (optometrista en Puntarenas): 4+ cifras, cifra real. **El número no aparece en el texto**, solo en el campo de la fuente, así que la regla no puede ser «todo bajo 1000 es basura». |
| `$15`, `$15 USD` | **SÍ** | Puede ser una tarifa **por hora** real (caso Workable medido). Por eso en dólares/euros el corte es de **1 dígito** (`$1` sí es relleno; `$15` no). |

**Lo que se hace con un relleno**: no se guarda cifra (`salary_min` queda
`NULL`), se conserva el texto original de la fuente, y la UI v2 lo muestra
como **"Sin dato"** y **no lo cuenta** en el indicador "con salario"
(decisión del usuario 2026-12-10: *ocultarlo y marcarlo como sin dato*).

**Lo importante: el campo NO tapa la descripción.** La puerta del prompt es
un **OR**: entra si el campo de la fuente trae un dato real **o** si el
**texto** declara el salario. Ese es el caso real que describía el usuario
— la casilla mal puesta, el Salary real en la descripción:

```python
if job.get("salary_min") is None and (
    (job.get("salary_raw") and not es_salario_de_relleno(job.get("salary_raw")))
    or declara_salario(job.get("description_raw"), job.get("requirements_raw"))
):
```

Medido: con el campo en `₡1 - ₡1` y «El salario es de $20,000 USD
anuales» en la descripción, el prompt **se dispara** y extrae la cifra
real. El predicado SQL del contador (`salario.predicado_sql_hueco()`)
aplica la misma regla con la función SQLite `ES_RELLENO_SALARIO` (que
llama a la **misma** función Python): un aviso con relleno y **sin**
salario en el texto **no** es un hueco pendiente.

> **Medición del corpus real** (2026-12-10): los 66 `salary_raw` distintos
> del corpus se clasifican sin **0 incoherencias** (relleno ⇒ sin cifra
> guardada, y viceversa). El caso `$15 USD/hora` de Workable llega por la
> **descripción** (`salary_raw` es `NULL`), así que la regla del campo no
> lo toca.

### El idioma: el modelo ve el FRAGMENTO, no el aviso truncado (2026-12-10)

El extractor recorta la descripción a los **2000 primeros caracteres**
(`ia_enrichment.full_text`). La sección de requisitos de un aviso largo va
al **final**, así que la mención del idioma caía **fuera** del recorte:

| Aviso | Longitud | Dónde está el idioma | Resultado |
|---|---|---|---|
| `indeed-5ed5edcc15ef36a1` | 5.191 chars | «C1» en la posición **2292** | fuera |
| `workday-Manufacturing-Engineer--Orthopeadics--Grecia--Costa-Rica-_R-110515` | 7.595 chars | «English and Spanish» en la **5940** | fuera |
| `elempleo-880738` | 286 chars | **no menciona ningún idioma** | (sin dato real) |

Es **el mismo problema y la misma solución** que el del salario: por eso
existe `idiomas.contexto_idioma()`, que recorta el **fragmento alrededor de
la mención del idioma** (±400 chars, hasta 3 fragmentos) y lo manda en
lugar del texto truncado. El prompt de idiomas se dispara **solo** si el
texto menciona un idioma de verdad (`idiomas.contexto_idioma` devuelve
`None` si no hay ninguno) → el aviso sin idioma no gasta una llamada.

### El NIVEL del idioma: lo decide el TEXTO, no el modelo (2026-12-10)

El modelo local **INVENTA niveles**: con el texto «Ability to communicate
effectively in English and Spanish» (que no dice ningún nivel) devolvió
`{"ingles": "B2", "espanol": "B2"}`. Un nivel inventado se convierte en un
requisito **con nivel** contra el perfil y puede descalificar a quien sí
cumple.

La regla es determinista (`idiomas.niveles_declarados_en_texto`): el nivel
del modelo **solo se conserva si el TEXTO lo declara** (código CEFR o
palabra de nivel: «fluent», «avanzado», «nativo»…). Si el texto declara un
nivel **distinto** del que dijo el modelo, **gana el texto** (es la verdad);
si el texto no declara ninguno, el aviso pide el idioma **sin nivel** y se
guarda así (`""`). Con un rango («C1-C2») se toma el **más bajo**: el
requisito real es el mínimo exigible.

| Texto | Modelo dijo | Se guarda |
|---|---|---|
| «Excellent English skills (at least C1…)» | `{"ingles": "C1"}` | `{"ingles": "C1"}` |
| «Excellent English skills (at least C1…)» | `{"ingles": "B2"}` | `{"ingles": "C1"}` (gana el texto) |
| «Ability to communicate… in English and Spanish» | `{"ingles": "B2", "espanol": "B2"}` | `{"ingles": "", "espanol": ""}` |
| «English C1-C2 required» | `{"ingles": "C2"}` | `{"ingles": "C1"}` (el mínimo) |
| «Fluent English required» | `{"ingles": "B2"}` | `{"ingles": "C1"}` («fluent» = C1) |

> **El truncado de 2000 chars es un patrón sistémico**: el salario ya lo
> resolvió con `salario.contexto_salario()`. **Skills** y los demás campos
> siguen viendo solo el recorte: si aparece un caso similar, la solución es
> la misma (un `contexto_*` que recorta el fragmento alrededor de la
> mención), no un parche por aviso.

## Arranque del servidor

| Modo | Qué hacer |
|---|---|
| Bajo demanda (O7.3, recomendado) | La UI lo gestiona: el botón **"Enriquecer"** y el pase IA de CV arrancan el servidor si hace falta y lo APAGAN al terminar (solo el proceso que ellos abrieron; si ya estaba arriba, no se toca). `run_enriquecimiento.py` hace lo mismo. El launcher `jobpulse-v15.bat` ya NO pre-arranca la IA. |
| Manual | `ia-server.bat` o `python start_ia_server.py` (verifica/arranca/espera el modelo). El comando replica el build Vulkan del usuario (`D:\llama-b11662-bin-win-vulkan-x64`, modelo `D:\Models\gemma-4-E2B-it-qat-UD-Q4_K_XL`, 8k ctx + MTP draft). Log: `data/ia_server.log`. |
| **Servidor externo** | Ponga `IA_BASE_URL` del `.env` a la URL remota (p. ej. `http://192.168.1.10:8081/v1`). El preflight lo detecta como no-local y **no** intenta arrancar nada local. |

Verificación rápida:
```powershell
python start_ia_server.py --check     # exit 0 = arriba / 1 = apagado
```

## IA externa: Ollama, LM Studio y cloud gratis

La IA local (Gemma/llama.cpp) y la IA externa usan **el mismo cliente y el
mismo pase**: no hay dos implementaciones. Lo único que cambia es el
proveedor del `.env`.

### Proveedores (presets)

| `IA_PROVEEDOR` | Qué es | `IA_BASE_URL` por defecto | API key |
|---|---|---|---|
| `custom` | llama.cpp / vLLM / cualquier OpenAI-compatible | (la del `.env`) | no hace falta |
| `ollama` | **Ollama Cloud** (cuenta gratis en la nube) | `https://ollama.com/v1` | `OLLAMA_API_KEY` (opcional) |
| `ollama-local` | Ollama instalado en esta máquina | `http://localhost:11434/v1` | no |
| `lmstudio` | LM Studio (servidor local) | `http://localhost:1234/v1` | no |
| `openrouter` | OpenRouter | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` |
| `nvidia` | NVIDIA NIM | `https://integrate.api.nvidia.com/v1` | `NVIDIA_API_KEY` |
| `google` | Google Gemini | `https://generativelanguage.googleapis.com/v1beta/openai/` | `GEMINI_API_KEY` |

La lista vive en `ia_api.PRESETS` (fuente única): las dos UIs la muestran y
la guardan en el `.env`.

### NVIDIA NIM (medido 2026-12-14)

- **Endpoint y key OK**: `GET https://integrate.api.nvidia.com/v1/models`
  → **200** con **33** modelos; la key del `.env` (`IA_API_KEY`) autentica.
- **`nvidia/nemotron-3.5-super-vl-120b-a12b` responde 200 en los tres modos
  de respuesta** (sin `response_format`, `json_object` y `json_schema`
  estricto) y devuelve JSON válido. Es un modelo que **razona**: gasta
  261-572 tokens de razonamiento antes de responder (ver
  `completion_tokens_details.reasoning_tokens`) → con `max_tokens` justo el
  JSON sale truncado (misma trampa medida en Gemini 3.x).
- **El preset apuntaba a un modelo RETIRADO**: `openai/gpt-oss-20b` devolvía
  **`410 Gone`** ("end of life on 2026-11-18"). Lo arregló el preset →
  nemotron (2026-12-14).
- **`IA_MODEL` del `.env` ahora también manda en el camino CLI/pipeline**
  (orden `config > env > preset`); antes solo mandaba con `proveedor=custom`,
  así que `get_ia_client()` → `IAClient()` **ignoraba** el modelo elegido y
  usaba el del preset. La UI v2 ya pasaba `config["modelo"]` (por eso allí
  sí mandaba). Un modelo equivocado falla **ruidoso**: 404/410 →
  `IAModeloError` con el detalle del servidor.
- **`IA_BASE_URL` sigue restringido a `custom`** (la trampa medida el
  2026-11-26 no se reabrió): un proveedor explícito usa su preset aunque el
  `.env` apunte a otra URL.
- **`max_tokens` holgado en TODOS los call sites (medido 2026-12-14)**: la
  primera corrida real falló masivamente porque nemotron gasta 261-572 tokens
  en razonar y los topes bajos dejaban `content=null` (`finish_reason=length`).
  Topes corregidos: preflight 20 → **4000** (`MAX_TOKENS_PREFLIGHT`),
  `_extract_field` 300 (y los explícitos 150/200/600) → **4000** por
  defecto, prueba de conexión de la UI v2 50 → **4000**. Además `achat`
  detecta `content=null` y lanza `IAError` claro (antes reventaba en
  `_json_de_texto(None)` con `expected string or bytes-like object` y el
  preflight lo traducía como "el proveedor no responde"). Un tope alto **NO
  cuesta más**: es un tope, no un consumo.
- **Los avisos que fallaron por truncado NO se estancan para siempre**: la
  huella de `data/usuario/ia_estancados.json` guarda `job_id -> text_hash`
  **sin** distinguir el motivo, así que tras corregir un bug de tope hay que
  **retirar el archivo** (respaldándolo) o esos avisos se saltan en las
  corridas siguientes aunque el texto no cambie.

### Ejemplo: Ollama Cloud (acceso gratis)

```env
IA_PROVEEDOR=ollama
IA_BASE_URL=https://ollama.com/v1
IA_MODEL=<modelo del endpoint>     # o "auto" si el proveedor lo resuelve
OLLAMA_API_KEY=...                 # si la cuenta lo exige
```

### Ollama Cloud en la práctica (medido 2026-11-08)

- **"Gratis" son créditos, no tokens**: pay as you go = $0 de cuota pero se
  paga **por token** (comprar créditos); Pro $20/mes = $60 de créditos, Max
  $100 = $300. Los tokens se miden en **$ a la tasa del modelo**
  (ollama.com/pricing). Sin saldo, las llamadas se rechazan.
- **Medido 2026-12-03: la clave existe y es válida, pero la cuenta está SIN
  CREDITO → `402 Payment Required` en TODAS las inferencias.** No es un
  problema del modelo ni de la clave:
  - la clave (`IA_API_KEY` del `.env`, 57 chars) **autentica bien**:
    `GET /v1/models` → **200**, 27 modelos visibles;
  - `POST /v1/chat/completions` → **402** ("Add usage credits or subscribe")
    para **58 variantes** probadas: todos los modelos visibles, con y sin
    sufijo `:cloud`, de todas las gamas (`beam`, `nemotron-3-super`,
    `gemma4:31b`, `glm-5.4`, `kimi-k3.1-pro`, `mistral-large-4`…). El 402 es
    **a nivel de cuenta**, no de modelo: **ya no existe tier gratuito de
    inferencia** en Ollama Cloud (ver `ollama.com/pricing`: "Pay as you go —
    pay per token for every cloud model"; lo único gratis es correr el modelo
    **en tu propio hardware**).
  - → **Ollama Cloud está BLOQUEADO mientras no haya créditos.** Ya estaba
    anotado igual el 2026-11-26 (`docs/bitacora/HANDOFF_SESION_2026-11-26_turno2.md`,
    §2 "Ollama Cloud → 402 Payment Required (sin créditos)").
  - **Consecuencia para este repo**: la alternativa de pago es **Google
    Gemini** (`GEMINI_API_KEY` en el `.env`), que sí responde. Sus límites
    free tier se miden por día: `gemini-2.5-flash` aguanta; `gemini-3.6-flash`
    son **20 peticiones/día** (se agota rápido) y los `pro` dan 429.
- **No escribas `IA_MODEL=auto`**: `auto` coge el **primer** modelo de
  `GET /models` (en la cuenta medida era `gpt-oss:120b`). En la UI v2 el campo
  "Modelo:" es un **desplegable** y "Listar modelos" lo rellena con los del
  endpoint.
- **Medido sobre 736 avisos** (mismo corpus y código, pipeline completo):

  | | Nube `gemma4:31b` | Local `gemma4-e2b-qat` |
  |---|---|---|
  | Tiempo del pase IA | 8,2 min | 81,3 min |
  | Coste | 6,7% del free usage | $0 |
  | Campos / requisitos | 1335 / 1948 | **2288 / 2879** |
  | Paso 5 (calificada / sin_requisitos) | 132 / 121 | **220 / 11** |

  La **local gana en calidad de dato**, la nube en velocidad. La caché de IA
  separa por **proveedor+modelo** (`ia_api._cache_key`) → comparar es seguro.

### Qué cambia al usar un proveedor externo

1. **No se arranca nada local**: `ia_servidor.asegurar_servidor()` devuelve
   `None` si el endpoint no es de esta máquina (antes fallaba con
   *"Servidor EXTERNO no responde"* porque buscaba `/health`).
2. **Degradación del formato de respuesta**: muchos OpenAI-compatible no
   aceptan `response_format: json_schema` estricto (→ HTTP 400). El cliente
   degrada solo: `json_schema` → `json_object` → sin `response_format`
   (el prompt ya pide JSON). Un 429/404 **no** degrada: son errores reales.
3. **Preflight con el mensaje correcto**: si no responde, el error dice qué
   revisar (URL, modelo, API key) en vez de "arranca llama-server".
4. **Privacidad**: el texto de los avisos (descripción, requisitos y perfil)
   **sale de la máquina**. Por eso:
   - la UI pide confirmación antes de enrichcer con IA no local
     (botón "Enriquecer" y "Flujo completo");
   - el CLI pide confirmación por consola (`--confirmar-externo` la omite
     para corridas no interactivas);
   - el pase deja el aviso en el log de la corrida.

### Límites (opt-in y ajustables)

| Variable | Qué limita | Vacío |
|---|---|---|
| `IA_MAX_LLAMADAS` | llamadas HTTP por corrida | sin tope |
| `IA_RPM` | requests por minuto | sin rate limit |
| `IA_MAX_VACANTES` | **avisos a enriquecer por corrida** | sin tope (todo lo pendiente) |

Ningún límite tiene valor fijo: el usuario los sube o los baja cuando
quiere (Configuración → IA externa, en ambas UIs, o editando el `.env`).
`IA_MAX_VACANTES=0` también significa "sin tope".

## Ejecutar el pase

```powershell
python run_enriquecimiento.py
python run_enriquecimiento.py --solo-criticos   # sin campos secundarios
```
El script hace **preflight** (aborta de inmediato con error claro si el
servidor está apagado — antes esto se traducía en más de 150 fallos falso),
luego pases de críticos en ciclos (para hasta cuando deja de avanzar) y
finalmente un pase completo con secundarios.

### Avisos estancados: no se reintentan (2026-11-08)

El modelo es **determinista a temp 0.1**: un aviso al que el modelo no le
puede extraer el campo devuelve SIEMPRE lo mismo. Reintentarlo en el siguiente
ciclo es trabajo tirado (en la corrida local, el ciclo 3 reintentó **433
avisos y llenó 0**).

- `run_ia_enrichment(..., exclude_ids=...)` salta esos ids **antes de elegir
  lote** → ni una llamada de IA.
- `run_ia_enrichment` devuelve **`ids_estancados`**: los avisos que no
  rindieron (`failed` = el modelo no halló el campo; `skipped` = devolvió lo
  que ya estaba).
- `pase_completo` los acumula y los excluye del **siguiente ciclo y del pase
  completo** (no se reintentan ni ahí).
- **Persistencia (2026-12-04)**: al terminar, `pase_completo` guarda
  `job_id -> sha256(descripción + requisitos)` en
  `data/usuario/ia_estancados.json` (ignorado por git;
  `JOBPULSE_IA_ESTANCADOS` permite otra ruta). La corrida siguiente los salta
  **solo si el texto no cambió**: un re-barrido que trae más texto cambia el
  hash y el aviso se reintenta. Un aviso enriquecido sale del archivo. Antes
  el conjunto vivía solo en memoria y cada corrida reprocesaba los mismos
  ~450 avisos.
- **Huella de reglas (2026-12-05)**: el archivo guarda además
  `"reglas": sha256(prompts + patrones + IA_MODEL + IA_BASE_URL)[:16]`. Si
  cambia un prompt, un patrón de modalidad o el modelo, la huella no cuadra y
  **el archivo entero se ignora** → los avisos se reintentan con la regla
  nueva. Sin esto, mejorar un prompt no servía de nada: los 425 estancados
  seguían excluidos aunque su texto no hubiera cambiado. Un archivo viejo sin
  `"reglas"` también se ignora.

### Otro pase con IA: la VÍA ALTERNATIVA al título (2026-12-05)

El pase de enriquecimiento rellena **campos del aviso**. Hay un segundo uso
de la IA, en el **Paso 5**: clasificar si el texto del aviso abre una **segunda
vía de calificar** que no es un título universitario ("or equivalent
experience") o si el "equivalente" es **otro título** ("or equivalent field of
study", que sigue exigiendo título).

**Por qué la IA y no más regex**: el regex del motor acierta en las dos
redacciones y no puede distinguirlas (medido: **8/18** en la batería real;
Gemini 2.5 Flash **18/18**). El detalle y la medición están en
`docs/REGLAS_NEGOCIO_EDUCACION.md` §R6.1–R6.2.

**Ya es una etapa del orquestador (`via`)**, después del Paso 5: clasifica los
casos abiertos y, si encuentra alguna vía, corre sola una corrida nueva del
Paso 5. Con proveedor externo exige `confirmar_externo=True` (la UI lo
pregunta; sin confirmación se omite y no envía nada). El script manual sigue
existiendo y hace lo mismo:

```powershell
# Ver los casos abiertos y su clasificación
.\.venv\Scripts\python.exe -X utf8 -m jobpulse_v15 via list

# Clasificarlos (usar Gemini 2.5 Flash: el E2B local se queda en 12/18)
.\.venv\Scripts\python.exe -X utf8 run_via_alternativa.py --proveedor google --modelo gemini-2.5-flash --confirmar-externo

# Después: CORRIDA NUEVA del Paso 5 (la clasificación no cambia estados en sitio)
.\.venv\Scripts\python.exe -X utf8 run_paso5.py
```

- La clasificación se guarda en **`job_match_via_ia`** (migración **031**),
  anclada al **sha256 del texto** del aviso: si el aviso se re-raspa y su texto
  cambia, deja de aplicar y el caso vuelve a quedar abierto.
- **La IA nunca descarta una vacante** y **nunca firma**: como máximo deja de
  BLOQUEAR (el requisito queda `faltante` y el hueco baja el ajuste). La firma
  de la segunda persona (`jobpulse-v15 decision sign`) manda sobre ella.
- El modelo usado queda guardado en la fila (`modelo`) para que la decisión sea
  auditable.

### Caché de respuestas: vaciarla antes de una corrida

`data/usuario/ia_cache/` guarda una respuesta por petición
(`ia_api.CACHE_DIR`, `JOBPULSE_IA_CACHE` para aislarla). Como el modelo es
determinista, una corrida que solo lee caché hace **0 llamadas** y repite el
mismo resultado: parece "atascada" sin serlo.

- `python run_enriquecimiento.py` **vacía la caché antes de cada corrida**;
  `--mantener-cache` la conserva.
- `IA_LIMPIAR_CACHE=1` en `.env` hace que la **UI v2 y el pipeline** también
  la vacíen (sin la variable, la conservan).
- Manual: `jobpulse-v15 ia estado-cache` / `jobpulse-v15 ia limpiar-cache`.
- Solo se borran los archivos `[0-9a-f]{32}.json` (la implementación única
  vive en `caches.limpiar_ia`); cualquier otro archivo de la carpeta se
  respeta.

### El consumo real queda guardado (2026-11-08)

`IAClient.tokens_in/out` vivían solo en memoria y se perdían al terminar el
pase. Ahora:

- `pase_completo` usa **un único cliente** para todo el pase (los tokens se
  acumulan), lo **cierra al terminar** y devuelve
  `resumen["uso"] = {llamadas, tokens_in, tokens_out}`.
- `pipeline_metricas.detalle_etapa("ia")` guarda ese `uso` en
  `pipeline_etapa.detalle_json` → se consulta con
  `jobpulse-v15 pipeline etapas --json` (clave `uso`).
- Ejemplo medido (25 avisos, IA local, caché nueva): **123 llamadas**,
  **52 827 tokens in / 3 901 tokens out**.

## Configuración .env

```
IA_PROVEEDOR=custom
IA_BASE_URL=http://127.0.0.1:8081/v1
IA_MODEL=gemma4-e2b-qat
IA_API_KEY=...            # llama.cpp acepta cualquier valor

# IA externa (alternativas a la local): Ollama Cloud, Ollama local,
# LM Studio, OpenRouter, NVIDIA, Gemini o cualquier OpenAI-compatible.
# IA_PROVEEDOR=ollama
# IA_BASE_URL=https://ollama.com/v1
# IA_MODEL=gpt-oss:120b
# OLLAMA_API_KEY=...

# Límites (opt-in, vacío = sin tope):
# IA_MAX_LLAMADAS=
# IA_RPM=
# IA_MAX_VACANTES=

# Vaciar la caché de respuestas ANTES de cada corrida (UI v2 y pipeline).
# El script run_enriquecimiento.py ya lo hace por su cuenta.
# IA_LIMPIAR_CACHE=1
```

Variables de rutas (compartidas por `start_ia_server.py` y el instalador):

```
IA_MODEL_DIR=D:\Models\gemma-4-E2B-it-qat-UD-Q4_K_XL
IA_LLAMA_SERVER=D:\llama-b11662-bin-win-vulkan-x64\llama-server.exe
IA_LLAMA_RELEASE=...       # opcional: URL del zip de otro build/etiqueta
```

## Instalación en equipo nuevo (requisitos mínimos)

Un solo comando instala y verifica todo. Es idempotente: re-ejecutarlo
reanuda descargas donde quedaron.

```powershell
instalar-modelo-ia.bat                 # instala lo que falte (E2B canónico)
instalar-modelo-ia.bat --check         # solo verifica (modelo + llama-server)
python instalar_modelo_ia.py --solo-modelo   # solo los 3 GGUF
python instalar_modelo_ia.py --solo-llama    # solo llama.cpp
python instalar_modelo_ia.py --modelo e4b --solo-modelo   # E4B alternativo
python instalar_modelo_ia.py --check --modelo e4b         # verifica el E4B
```

Qué instala, en orden:

| Paso | Qué | Fuente |
|---|---|---|
| 1 | `huggingface_hub` (descarga con reanudación) | pip (`pip install -e .[ia]` lo declara) |
| 2 | Modelo **Gemma 4 E2B QAT**: main (2.62 GB) + mmproj BF16 (987 MB) + MTP draft Q4_0 (59 MB) | **Unsloth** `unsloth/gemma-4-E2B-it-qat-GGUF` (hashes SHA256 fijados en `src/jobpulse_v15/instalacion_ia.py` y verificados con `--check`) |
| 2b | (opcional) Modelo **Gemma 4 E4B QAT** con `--modelo e4b`: main (4.02 GB) + mmproj (992 MB) + MTP Q4_0 (60 MB) | **Unsloth** `unsloth/gemma-4-E4B-it-qat-GGUF` (mismo mecanismo; ver §Prueba corta E4B) |
| 3 | `llama-server.exe` build Vulkan (solo si no existe) | release de `ggml-org/llama.cpp` |

**Fuentes para instalar otros modelos o builds** (si algún día hace falta
cambiar de modelo o de motor):

- Modelos GGUF (Unsloth en Hugging Face): <https://huggingface.co/unsloth>
  — p. ej. `gemma-4-E2B-it-qat-GGUF` y `gemma-4-E4B-it-qat-GGUF`; guía de
  Gemma 4 con llama.cpp: <https://unsloth.ai/docs/models/gemma-4>
- Motor llama.cpp (builds oficiales, Vulkan/Windows):
  <https://github.com/ggml-org/llama.cpp> — releases:
  <https://github.com/ggml-org/llama.cpp/releases>
- Para añadir un modelo nuevo al instalador: agregar sus archivos + SHA256 en
  `src/jobpulse_v15/instalacion_ia.py` (`ARCHIVOS_MODELO`) y apuntar el repo.

Requisitos mínimos para correr: Windows x64, GPU con Vulkan y **≥ 4 GB de
VRAM libres** (o CPU: corre, mucho más lento), **~5 GB de disco** (E2B) o
**~6 GB** (E4B) y Python 3.11+ con `pip install -e .[ia]`. Tras instalar,
arrancar con `ia-server.bat` (verifica, carga el modelo y espera health en el
8081).

## Extraccion de perfil desde CV (capa IA, O6.2)

`src/jobpulse_v15/cv_ia.py`: convierte el texto de un CV (PDF/DOCX/TXT via
`read_cv_text`) en un perfil **harvard-ats-v1** usando el modelo del `.env`.
El extractor de reglas (`candidate_profile.py`) queda para ofertas; para CVs
solo sacaba idiomas/anios.

Flujo completo probado (2026-10-25, 2 motores x 4 formatos):

```
read_cv_text -> extraer_cv_ia (IAClient del .env) -> sanea_harvard
             -> facts_desde_perfil_dict (profile_model) -> dialogo revision UI
             -> import_candidate_profile_facts (import revertible)
```

- **Agnostico al motor**: mismo codigo con Gemma local (`IA_PROVEEDOR=custom`,
  puerto 8081) y Gemini (`IA_PROVEEDOR=google` + `GEMINI_API_KEY`, modelo
  explicito porque `IA_MODEL` del .env es el local). Ambos extrajeron 39 facts
  identicos en estructura (39 = 5 contact + 1 summary + 3 education + 7
  experience + 19 skill + 2 certification + 2 language).
- **El modelo no inventa**: prompt exige solo datos presentes (null si falta);
  `sanea_harvard` normaliza tipos sin lanzar (la revision UI es la puerta final).
- **Caché IA**: re-corridas del mismo CV responden instantaneo (0.0s) — no
  confundir con lentitud/exito real en benchmarks.
- Dedupe: los slugs dependen del idioma/nombre del CV (ES vs EN generan codes
  distintos para el mismo hecho). El diff vs BD marca "nuevo" y el usuario
  decide en el dialogo (dedupe conservador, sin automerge).
- El import es **revertible**: probado import 26 nuevos + 13 updates y
  `revert_last_candidate_profile_import` restauro la BD exactamente (48 facts).

## Modelo local: Gemma 4 E2B QAT (A/B 2026-10-25)

**Canónico desde el 2026-10-25.** Qwen 3.5 2B quedó descartado como modelo de
enriquecimiento:

| Métrica | **Gemma 4 E2B QAT** | Qwen 3.5 2B |
|---|---|---|
| Pase completo (175 jobs) | **10.3 min** (618s) | ~67 min |
| A/B 5 jobs crudos, misma caché vacía | **50.9s / 11 campos llenados** | 90.0s / 2 campos |
| Resultado del pase | skills 100%, languages 97.7% | languages quedaba en 23% |

Config del servidor (comando vivo en `start_ia_server.py`): modelo
`gemma-4-E2B-it-qat-UD-Q4_K_XL.gguf` + mmproj + **MTP draft** (`--spec-type
draft-mtp`, decoding especulativo), **8k ctx** (suficiente: el pipeline trunca
a ~1.2k tokens de entrada + 600 de salida), KV q8_0, `--metrics`.

Lecciones operativas del A/B:

- **La caché en disco falsea benchmarks**: Qwen "respondió" en 3.1s pegando a
  entradas del pase anterior. Todo benchmark debe aislar caché con
  `JOBPULSE_IA_CACHE` — `tools/comparar_ia.py` ya lo hace.
- **Contexto**: 8k es el punto dulce para este pipeline (4k alcanzaría; 16k era
  desperdicio de VRAM de KV). Subir a 16k solo si O6 manda CVs completos.
- **Flanco conocido**: si el modelo lista >10 skills el JSON se trunca a los
  600 tokens de `max_tokens` (falla tras 3 reintentos). Si reaparece a menudo,
  subir skills a 900.

Resultado del pase con Gemma (2026-10-25): skills 15→**0**, languages
135→**4**, city 28→24, region 14→13. Quedan 23 `work_mode='unknown'` (el texto
no menciona modalidad — honesto) y 82 salary sin texto en la fuente (no
extraíble). Los 24 sin city son en su mayoría postings "Virtual/Remote" o de
LATAM genérico — ver `tools/huecos_restantes.py`.

## Benchmark de modelos locales (2026-12-15) — **el E2B canónico sigue ganando**

Comparación medida en esta máquina (Windows x64, 16 GB RAM, AMD Radeon
integrada 8 GB, llama.cpp Vulkan) sobre las **tres tareas donde el proyecto usa
la IA**: vía alternativa (R6), enriquecimiento de campos y clasificación de
dominios (regla C, capa 2).

**Método** (reproducible, sin tocar la BD real): la BD se abre en modo
**solo lectura** (`mode=ro`), los campos extraíbles se vacían **solo en
memoria** y se comparan contra lo ya guardado; la caché de IA se aísla con
`JOBPULSE_IA_CACHE` **antes** de importar `ia_api` (si no, se falsea la
medición). 8 casos de vía (los de `job_match_via_ia`), 4 avisos de
enriquecimiento y 4 de dominios.

### Vía alternativa (8 casos etiquetados) — acierto = `hay_via` **y** `tipo_via`

| Modelo | Tamaño (Q4) | Aciertos | `hay_via` OK | Sin veredicto | s/aviso |
|---|---:|---:|---:|---:|---:|
| Gemma 4 E2B QAT (canónico) | 2,44 GB | 3/8 | 3/8 | 0 | 26,1 |
| Gemma 4 E4B QAT | 3,93 GB | 6/8 | 6/8 | 0 | 36,0 |
| LFM3 1.7B | 1,10 GB | 2/8 | 2/8 | 6 | 10,2 |
| LFM2.5 2.6B | 1,67 GB | 5/8 | 5/8 | 0 | 24,9 |
| MiniCPM5 2B | 1,56 GB | 4/8 | 4/8 | 0 | 16,3 |
| Nanbeige4.2 3B | 2,57 GB | 6/8 | 6/8 | 0 | 55,0 |
| K2 Horizon 3.7B | 3,16 GB | 6/8 | 6/8 | 0 | 30,0 |
| NVIDIA Nemotron 3 Nano 4B | 2,84 GB | 6/8 | **7/8** | 1 | 24,4 |

### Enriquecimiento (4 avisos, 24 llamadas/modelo) — aciertos exactos por campo

| Modelo | s/job | city | region | work_mode | employment | salary | skills | languages | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gemma 4 E2B QAT | 29,6 | 4/4 | 4/4 | 3/4 | 3/4 | 4/4 | 4/4 | 4/4 | **26/28** |
| Gemma 4 E4B QAT | 44,5 | 2/4 | 4/4 | 3/4 | 2/4 | 3/4 | 4/4 | 4/4 | 22/28 |
| LFM3 1.7B | 20,0 | 3/4 | 4/4 | 2/4 | 2/4 | 1/4 | 4/4 | 4/4 | 20/28 |
| LFM2.5 2.6B | 33,9 | 3/4 | 4/4 | 4/4 | 2/4 | 2/4 | 4/4 | 4/4 | 23/28 |
| MiniCPM5 2B | 25,5 | 3/4 | 4/4 | 3/4 | 2/4 | 3/4 | 1/4 | 0/4 | 16/28 |
| Nanbeige4.2 3B | 96,5 | 3/4 | 3/4 | 3/4 | 2/4 | 2/4 | 4/4 | 4/4 | 21/28 |
| K2 Horizon 3.7B | 45,1 | 3/4 | 4/4 | 3/4 | 2/4 | 4/4 | 4/4 | 3/4 | 23/28 |
| NVIDIA Nemotron 3 Nano 4B | 49,2 | 3/4 | 4/4 | 3/4 | 2/4 | 3/4 | 1/4 | 4/4 | 20/28 |

### Dominios (4 avisos, referencia `gemma4-e2b-qat`)

| Modelo | Exactos | Vacíos | s/aviso |
|---|---:|---:|---:|
| Gemma 4 E2B QAT | **4/4** | 0 | 45,7 |
| Gemma 4 E4B QAT | 3/4 | 0 | 63,2 |
| LFM3 1.7B | 0/4 | 4 | 17,6 |
| LFM2.5 2.6B | 0/4 | 1 | 34,7 |
| MiniCPM5 2B | 2/4 | 1 | 26,5 |
| Nanbeige4.2 3B | 1/4 | 0 | 129,9 |
| K2 Horizon 3.7B | 0/4 | 1 | 50,4 |
| NVIDIA Nemotron 3 Nano 4B | 1/4 | 2 | 40,9 |

### Conclusiones (medidas, no opiniones)

1. **Ningún modelo nuevo supera al E2B canónico en el conjunto de tareas.**
   E2B gana en dominios (4/4) y enriquecimiento (26/28), que es donde más se
   usa la IA en el pipeline. **No cambiar el canónico.**
2. **En vía alternativa no hay salto de calidad bajando de 4B**: los que
   igualan al E4B (Nanbeige, K2, Nemotron Nano) pesan 2,6–3,2 GB y tardan más.
3. **Nemotron 3 Nano 4B** es el que más se acerca en `hay_via` (7/8) y pesa
   menos que el E4B, pero falla en el subtipo de vía y en dominios → **no sirve
   como sustituto directo**.
4. **LFM3 1.7B es el más rápido (10 s/aviso) pero NO es utilizable**: alucina
   la frase del ejemplo del prompt («Bachelor's degree or equivalent
   experience») en avisos que no la traen; al no ser literal, el veredicto se
   descarta (6 de 8 sin veredicto).
5. **El punto débil común de la familia ≤4B** es confundir el «or equivalent»
   (vía de experiencia) con «otro título» (no vía): E2B, MiniCPM5, LFM2.5,
   Nanbeige y K2 fallan en algún caso de ese par.
6. **Los modelos de 3–4B duplican o triplican el tiempo** del E2B (que corre el
   pase completo de 736 avisos en ~81 min) sin mejorar el resultado.

### Trampas del arranque (medidas, no repetir)

- **Los modelos con razonamiento hay que apagarlos**, o se comen el timeout:
  - LFM2.5 abre `<think>` siempre (su plantilla no tiene interruptor) →
    `--reasoning-budget 0` lo cierra de inmediato (sin eso: 2.600 tokens por
    aviso y timeout a los 300 s).
  - MiniCPM5 y Nanbeige4.2 → `--chat-template-kwargs '{"enable_thinking": false}'`.
  - K2 Horizon → `--reasoning-effort low` (su plantilla solo admite
    `high`/`medium`/`low`).
  - El resto → `--reasoning off` + `{"enable_thinking": false}` (Gemma 4).
- **`llama-server` b11662 + prompt largo + `json_schema` → HTTP 500**
  («Unexpected empty grammar stack … <SPECIAL_62>») con Nemotron 3 Nano: el
  `IAClient` solo degrada el modo de respuesta ante 400/422, así que el 500 se
  propaga y el veredicto se pierde. **Medido: con el build b13335 el mismo
  modelo responde bien.** El cliente no necesita cambios; lo que hace falta es
  un `llama-server` más reciente.
- **LFM3 no existe en b11662**: «unknown model architecture: 'lfm3'» → hace
  falta b13335 (o posterior).
- Los GGUF de los candidatos se probaron en `D:\Models\bench_ia` (fuera del
  repo): LFM3-1.7B 1,10 GB · MiniCPM5-2B 1,56 GB · LFM2.5-2.6B 1,67 GB ·
  Nanbeige4.2-3B 2,57 GB · Nemotron-3-Nano-4B 2,84 GB · K2-Horizon 3,16 GB.

## Benchmark de motores de inferencia (2026-12-22) — **b13605 gana en velocidad**

Mismo método que el benchmark de modelos (BD solo lectura, `JOBPULSE_IA_CACHE`
aislado antes de importar `ia_api`, 3 tareas, harness `bench_motores.py`), pero
**mismo modelo canónico en todos los motores** (`gemma-4-E2B-it-qat-UD-Q4_K_XL`,
mismos flags canónicos de `ia_servidor.comando_llama()`: MTP draft, flash-attn,
KV q8_0, ctx 8192). La pregunta era si **otro motor** mejora rendimiento o
calidad sobre la línea base **llama.cpp b11662**.

### Tamiz (1 corrida por candidato)

| Motor | vía | s/aviso | enr | s/job | dom | s/aviso | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---|
| **llama.cpp b13605** | **4/8** | 12,9 | 22/28 | 13,3 | 3/4 | 9,2 | **líder** |
| llama.cpp master `e251ff1` (native+LTO) | 3/8 | 12,5 | 21/28 | 13,4 | 3/4 | 8,9 | empate con el líder |
| llama.cpp b11662 (línea base) | 3/8 | 25,8 | 23/28 | 28,0 | 3/4 | 16,2 | referencia |
| KoboldCpp 1.127 | 3/8 | 15,8 | 25/28 | 15,9 | 1/4 | 11,0 | descartado (muestreo desalineado + dom peor) |
| Lemonade 2026.51.5 | 6/8 | 48,9 | 18/28 | 152,8 | 0/4 | 69,8 | descartado (lento; enr/dom peores) |
| Ocak 0.15.0 | — | — | — | — | — | — | descartado (`gemma4` incompleto: falta `blk.15.attn_k_norm`) |
| Imperial 0.1.0 | — | — | — | — | — | — | descartado (sin `gemma4`: solo llama/qwen/gemma2-3/phi3) |
| Magnitude | — | — | — | — | — | — | descartado (livelock Windows+Vulkan) |

### Exhaustiva (3 corridas por motor, los 2 mejores)

| Motor | vía (rango) | s/aviso | enr (rango) | s/job | dom | s/aviso |
|---|---:|---:|---:|---:|---:|---:|
| llama.cpp b13605 | **4,00/8** (4-4-4) | 9,6 ±1,0 | **22,67/28** (22-23) | 9,3 ±2,2 | 3,00/4 | 7,6 ±0,9 |
| llama.cpp master `e251ff1` | 4,00/8 (3-5-4) | 9,7 ±1,0 | 22,00/28 (21-23) | 9,4 ±2,3 | 3,00/4 | 7,8 ±0,8 |
| b11662 (base, del 15-12) | 3/8 | 25,8 | 23/28 | 28,0 | 3/4 | 16,2 |

### Conclusiones (medidas)

1. **El ganador es la velocidad, no la calidad**: b13605 y el master van
   **~2,7× más rápido** que b11662 en las tres tareas (9,6 vs 25,8 · 9,3 vs
   28,0 · 7,6 vs 16,2) con calidad equivalente (vía 4,00 vs 3; enr 22,7 vs 23;
   dom 3 vs 3 — todas dentro del ruido).
2. **b13605 y el master compilado empatan**: media idéntica en vía y dom y
   rangos solapados en enr. El build propio con `GGML_NATIVE=ON`+LTO **no
   aporta**: el cálculo va a la iGPU y los oficiales ya eligen AVX2 al arrancar
   (`GGML_CPU_ALL_VARIANTS=ON`).
3. **Ningún motor externo supera a llama.cpp**: KoboldCpp no expone
   `top_p/top_k/min_p` por CLI (el cliente solo manda `temperature=0.1` →
   corre con sus defaults) y peorea en dominios; Lemonade (envoltorio de
   b12973) va 4× más lento y reserva `--model-draft` (sin MTP).
4. **Cambio aplicado**: el motor por defecto pasó a **b13605**
   (`instalacion_ia.LLAMA_RELEASE_DEFECTO`/`LLAMA_SERVER_DEFECTO` + `IA_LLAMA_SERVER`
   en `.env`); b11662 queda instalado en `D:\` por si hay que volver.

### Prueba corta: E4B sobre b13605 (2026-12-23) — **solo compra razonamiento**

El usuario preguntó si el modelo más grande (E4B, 4,02 GB) da **más
coherencia/exactitud y cuánto cuesta de tiempo**. Descargado de nuevo
(`unsloth/gemma-4-E4B-it-qat-GGUF`: `UD-Q4_K_XL` + `mmproj-BF16` +
`MTP/mtp-…-Q4_0`, en `D:\Models\gemma-4-E4B-it-qat-UD-Q4_K_XL\`) y medido
con el **mismo motor b13605, mismos flags canónicos y mismo harness**
(2 corridas; el E2B de referencia es la media de 3 de la exhaustiva):

| Tarea | E2B (b13605) | E4B (b13605) | ¿Gana el E4B? |
|---|---:|---:|---|
| **Vía** (8 casos) | 4,00/8 · 9,6 s/aviso | **6,5/8** (7 y 6) · 20,5–24,5 s | **SÍ: +63 % aciertos** |
| **Enriquecimiento** (28 campos) | **22,67/28** · 9,3 s/job | 17/28 · 21,5–34,1 s/job | No |
| **Dominios** (4 avisos) | **3,00/4** · 7,6 s/aviso | 1/4 · 12,3–16,7 s/aviso | No (muestra chica) |

- **El coste es ~2× el tiempo** en las tres tareas → el E4B en b13605 cuesta
  **lo mismo que costaba el E2B en b11662** (20,5 vs 25,8 · 21,5 vs 28,0 ·
  12,3 vs 16,2): el speedup del motor nuevo se lo come el modelo más grande.
- **Desglose del enr (dos fallos son de la referencia, no del modelo)**:
  `languages` da **0/4 para E2B y E4B por igual** (la ref guarda la clave
  `inglés` **con acento** y el código devuelve `ingles`; y `español: nativo`
  devuelve `None` en ambos) y `city` falla igual en los dos (`El Tejar` vs
  `El Guarco`). **No cuentan**: la diferencia real del E4B es `skills`
  **0/4 vs 3,3/4** (listas más verbosas que no casan con la ref) y `work_mode`
  **2/4 vs 3,7/4** (a veces omite el campo).
- **Vía**: coherente con lo histórico (15-12: E4B 6/8 vs E2B 3/8; 03-12:
  E4B 16/18 vs E2B 12/18). Error estable del E4B: positivo falso en
  `linkedin-4492766023`.
- **Veredicto: NO cambiar el modelo por defecto.** El E4B solo mejora la
  **vía**, que en este proyecto es **externo obligatorio** (NVIDIA 18/18);
  enriquecimiento y dominios (el grueso del pase masivo) van **mejor y al
  doble de velocidad** con el E2B. El E4B quedó **integrado en el instalador**
  (2026-12-23): `instalar_modelo_ia.py --modelo e4b [--check|--solo-modelo]`
  lo descarga con SHA256 verificados a `D:\Models\gemma-4-E4B-…`; arranca con
  el mismo `llama-server.exe` cambiando `-m`/`--model-draft`/`--alias`.
- Trampa medida al servirlo desde PowerShell: `Start-Process` (PS 5.1) se
  come las comillas internas de `--chat-template-kwargs '{"enable_thinking":false}'`
  → usar la env **`LLAMA_ARG_CHAT_TEMPLATE_KWARGS`** (la app no tiene este
  problema: `comando_llama()` pasa la lista por Python).

### Prueba corta: dos MoE pequeños (2026-12-23) — **la velocidad MoE no compensa**

El usuario pidió probar dos **MoE** recientes (la hipótesis: al activar ~1B de
parámetros por token deberían ser mucho más rápidos que un denso del mismo
tamaño). Medidos con el **mismo motor b13605, mismos flags canónicos y mismo
harness** (2 corridas c/u; la referencia E2B es la media de 3 de la
exhaustiva):

| Modelo (Q4) | vía (8 casos) | s/aviso | enr (28 campos) | s/job | dom (4 avisos) | s/aviso |
|---|---:|---:|---:|---:|---:|---:|
| **Ling-3.0-tiny** Q4_K_XL · 5,34 GB | 4,5/8 (5 y 4) | 33,9 | 16/28 | 42,1 | **0/4** | 19,6 |
| **LFM2.5-8B-A1B** Q4_K_M · 5,16 GB | 2,5/8 (3 y 2; 1 sin veredicto) | 82,8 | **5/28** | **178,2** | 0/4 (2-3 vacíos) | 101,6 |
| E2B canónico (ref) | 4,00/8 | 9,6 | **22,67/28** | 9,3 | **3,00/4** | 7,6 |
| E4B (ref) | **6,5/8** | ~22 | 17/28 | ~20-34 | 1/4 | ~14 |

- **Ling-3.0-tiny** (repo `bloomer010/Ling-3.0-tiny-GGUF`; arquitectura
  `BailingMoeV3` → soportada por b13605): en **vía** queda apenas por encima
  del E2B (4,5 vs 4,0) pero en **enriquecimiento** y **dominios** queda muy
  por debajo (16/28 y 0/4 vs 22,67/28 y 3/4), y va **2,6-4,5× más lento**
  que el E2B en las tres tareas. **No compensa.**
- **LFM2.5-8B-A1B** (`LiquidAI/LFM2.5-8B-A1B-GGUF`, oficial): desastroso en
  todo — **5/28** en enr, **0/4** en dom con respuestas **vacías**, 2,5/8 en
  vía, y **~19× más lento** que el E2B en enr (178 vs 9,3 s/job). Emite
  **~25.400 tokens de salida** por corrida frente a ~1.800 del Ling (respuesta
  verbosa/bucle): la promesa "8B con 1B activos" no se traduce en nada
  medible aquí. **Descartado.**
- **Conclusión: no cambiar el modelo por defecto.** En este hardware la
  velocidad de un MoE **no** aparece (los expertos se benefician de tamaños
  grandes con offload parcial; a 5 GB el cuello es el resto del pipeline). Se
  mantienen E2B (por defecto) y E4B (opción `--modelo e4b`).
- Fuentes consultadas (2026-12-23): en Ling **no hay tiny en 3.1/3.2** (solo
  flash/air de 124B) → 3.0-tiny es la última pequeña; en LiquidAI el
  "8B-A1B" es el único de su familia que cabe. Los demás candidatos
  pequeños revisados (Inkling-2-Mini 16,8 GB, flint-v1.1, Qwen3.8-Flash-Next,
  Muse-Glimmer-1.5-30B) **no caben en 16 GB**.
- **Limpieza posterior (2026-12-23, pedido del usuario)**: sus GGUF se
  **borraron** (10,5 GB liberados); también se eliminaron el resto de
  motores/modelos que ya no se usan — b11662 (rollback), Ocak, KoboldCpp,
  Lemonade (proceso vivo incluido), Magnitude, la fuente+build del master y
  shaderc. **Queda un solo motor** (`D:\llama-b13605-…`) y, como modelos,
  **solo los Gemma 4** (E2B · E4B · 12B) más los candidatos que superen al
  E2B en medición.

### Candidatos de calidad: Qwen3.5-9B y Gemma-4-12B (2026-12-23) — **ninguno supera al E2B**

Tras el resultado de los MoE, el usuario pidió buscar **calidad superior**
(no velocidad) dentro de lo que quepa en 16 GB. Revisados los candidatos
recientes (Qwen3.5, Nemotron-3.5-Decision-8B, Granite-4.2-8b, MiniCPM5-15B),
se descargaron y midieron los dos más capaces con la metodología 15-12
(mismo motor b13605, mismos flags, harness, 2 corridas):

| Tarea | E2B (parámetro) | Qwen3.5-9B Q4 (5,68 GB) | Gemma-4-12B QAT (6,98 GB) |
|---|---:|---:|---:|
| Vía (8 casos) | 4,00/8 · 9,6 s | 2/8 (3 sin veredicto) · 41,7–53,2 s | **no corrió** |
| Enriquecimiento (28) | 22,67/28 · 9,3 s/job | 18/28 · 34,6–83,4 s/job | **no corrió** |
| Dominios (4) | 3,00/4 · 7,6 s | 0/4 (2 vacíos) · 22,5–29,9 s | **no corrió** |

- **Qwen3.5-9B: descartado y borrado** — peor que el E2B en las tres
  tareas (18/28 vs 22,67 en enr; 0/4 vs 3 en dom; 2/8 vs 4 en vía, con 3
  «sin veredicto») y 3,7–9× más lento. No cumple «igual o mejor → conservar».
- **Gemma-4-12B QAT q4_0: INViable en este hardware (medido y suspendido)**.
  Con `--gpu-layers` 24/16/12/8 el servidor falla al cargar con
  **`vk::Device::allocateMemory: ErrorOutOfDeviceMemory`** (incluso para un
  buffer de 178 KB): la iGPU Radeon de 7,7 GB compartidos no admite el modelo
  ni parcialmente, pese a tener RAM libre (11,4 GB medida) — el tope es de la
  memoria de vídeo, no de la RAM. **Ojo con el falso positivo**: en el primer
  intento el script dio `/health OK` y las corridas corrieron contra un
  servidor muerto → `0/28` es **artefacto de red, NO calidad del modelo**.
  El GGUF (6,98 GB) queda en `D:\Models\gemma-4-12B-it-qat-q4_0\` por la
  regla de conservar los Gemma 4; para usarlo haría falta otra máquina con
  más VRAM.
- **Conclusión: el E2B canónico sigue siendo el modelo por defecto** — ni
  los MoE pequeños, ni los densos de 9B, ni el 12B lo superan (este último
  por hardware).

### Trampas del arranque de motores (medidas, no repetir)

- **`glslc` sin Vulkan SDK ni admin**: se compila `shaderc` desde fuente
  (target **`glslc_exe`**, no `glslc` que es la librería) y el import-lib de
  Vulkan se genera con `dumpbin /exports` + `lib /def` (llama.cpp **sí**
  linkea `vulkan-1.lib`; Imperial solo hace `find_package`).
- **Imperial**: la CLI usa subcomandos (`imperial serve <model>`), no
  `--serve`; y rechaza `gemma4` (confirmado en su web: solo llama, qwen2/3,
  qwen2moe/3moe, olmoe, gemma2, gemma3, phi3).
- **La corrida 1 de cada motor es más lenta** (shaders y página en frío):
  comparar siempre corridas ≥2, o promediar 3.
- **Un motor que responde distinto no es más lento "per se"**: los tokens de
  salida cambian entre builds (en la primera medición del master la calidad
  varió un 10 % sin cambio de velocidad) → por eso la exhaustiva son 3
  corridas.

## Depuración (guía rápida)

| Síntoma | Causa | Solución |
|---|---|---|
| `servidor no responde` en preflight | llama-server apagado | `python start_ia_server.py` o arrancarlo a mano |
| `No se pudo parsear JSON ... Unterminated string` | modelo verboso + `max_tokens` bajo | skills ahora pide 600; si vuelve a pasar, sube tokens o cambia a un modelo mayor |
| `work_mode` queda `unknown` para siempre | el texto de la oferta no menciona modalidad | correcto: se registra `unknown` de verdad (la IA dice 'unknown'), no reintenta al infinito |
| jobs con `skills='null'` en BD | bug viejo del guardado (GET) | ya corregido + script `limpiar_null.py` |

## Estado tras los fixes

- Preflight de servidor antes de cada pase (`verificar_servidor_ia`).
- Reintentos por campo: 3 intentos con backoff (1s, 2s).
- `only_critical=False` ahora SÍ incluye jobs que solo le faltan campos
  secundarios (antes el filtro descartaba y el pase completo era imposible).
- Guardado dinámico: UPDATE solo de columnas tocadas; corregidos los bugs
  que seteaban `salary_max`/`salary_currency`/`salary_period` a NULL.
- Tests: `tests/test_ia_enrichment.py` (11 tests con IA simulada).
