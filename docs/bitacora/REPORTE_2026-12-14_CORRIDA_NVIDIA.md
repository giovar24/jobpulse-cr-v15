# Reporte de corrida completa — 2026-12-14 (primera corrida con NVIDIA NIM)

Corrida completa del pipeline (scrape → análisis → IA → re-análisis →
backfill → dominios → Paso 5 → vía → evidencia) con la **IA externa de
NVIDIA** (`nvidia/nemotron-3.5-super-vl-120b-a12b`) en TODAS las etapas de
IA. Este reporte documenta lo que **falló** y cómo se comportó el modelo.

## Resultado final

| Etapa | Resultado |
|---|---|
| Scrape (129 sitios, 84 min) | **119 ok / 10 error** (todos Workday `429`), **+77 avisos**, 174 detalles omitidos (ventana de detalle conocido) |
| Análisis | 77 analizados, 0 errores, 75 requisitos |
| **IA (NVIDIA)** | **OK tras 3 intentos** (ver abajo): 163 campos llenados en el intento final + 129 del intento 2 |
| Re-análisis | 46 avisos con texto nuevo (81 requisitos) |
| Backfill | 0 de 4 sin código (sin cambio) |
| Dominios (IA NVIDIA) | 98 consultados · **61 guardados** · 32 "la IA no vio dominios" · 5 sin veredicto · 1051 ya clasificados |
| Paso 5 | corrida **`20261214_151849`** (corrida nueva), 1149 evaluadas |
| Vía alternativa (IA NVIDIA) | 1 caso (HPE `ASIC-Verification-Manager_1218322-2`) → `experiencia` con cita literal → requisito `faltante` |
| Evidencia | `docs/PASO5_EVIDENCIA_2026-12-14.md` — **TODO CUADRA: 98 verificaciones con frase literal** |
| Pendientes | `docs/PASO5_REVISION_PENDIENTES.md` — **0 casos** de `educacion_no_confirmada` |
| `db check` | integrity ok · FK 0 violaciones · esquema 35 |

Estados vigentes: `fuera_de_area` 606 · `revisar_a_mano` 222 ·
`datos_insuficientes` 149 · `descartada` 69 · `calificada` 64 ·
`sin_requisitos` 39.

## Lo que falló (y quedó arreglado)

### 1. El preset de NVIDIA apuntaba a un modelo retirado (bloqueaba todo)

- `PRESETS["nvidia"].modelo_default` era `openai/gpt-oss-20b` →
  **`410 Gone`** (EOL 2026-11-18). El 410 no estaba tratado y salía como
  `KeyError: 'choices'`.
- **Arreglo**: preset → `nvidia/nemotron-3.5-super-vl-120b-a12b`;
  `_post` trata **410 como `IAModeloError`** (junto al 404); el modelo del
  `.env` (`IA_MODEL`) ahora aplica también en el camino CLI/pipeline
  (orden **`config > env > preset`**; `IA_BASE_URL` sigue restringido a
  `custom`).

### 2. Preflight de la etapa IA: `max_tokens=20` (intento 1, falló en 3 s)

- Nemotron **razona antes de responder** (261-572 tokens medidos): con
  tope 20 devuelve `content=null` (`finish_reason=length`) y el preflight
  lo traducía como *"el proveedor no responde"* con
  `expected string or bytes-like object, got 'NoneType'`.
- **Arreglo**: `MAX_TOKENS_PREFLIGHT = 4000`; `achat` detecta
  `content=null` y lanza `IAError` claro (modelo + `finish_reason` +
  `max_tokens`).

### 3. Topes bajos en los call sites de extracción (intento 2, degradado)

- `_extract_field` se llamaba con **150 / 200 / 300 / 600** tokens →
  cientos de respuestas truncadas (`employment_type`, `salary`, `skills`,
  `languages`). Solo se llenaron 129 campos y ~450 avisos quedaron
  marcados "fallidos".
- **Arreglo**: default **4000** en todos los call sites (el tope es un
  tope, no un consumo: no cuesta más) + la prueba de conexión de la UI v2
  (50 → 4000).

### 4. Estancados huérfanos

- Los avisos fallidos por truncado quedaron en
  `data/usuario/ia_estancados.json` y se habrían **saltado** en corridas
  siguientes. Se retiró el archivo a respaldo
  (`ia_estancados.bak_20261214.json`) antes del intento 3.
  **Regla**: si se corrige un bug de tope/prompt, retirar ese archivo
  (la huella no distingue el motivo del fallo).

### 5. Orden de la vía respecto al Paso 5

- `run_via_alternativa.py` clasifica y avisa *"ahora corre el Paso 5"*:
  si la evidencia se genera sin esa segunda corrida, el caso abierto
  sigue apareciendo. Se corrió `run_paso5.py` otra vez
  (`20261214_151849`) y se regeneró la evidencia → `educacion_no_confirmada`
  **1 → 0**.

## Cómo se comportó NVIDIA (medido)

| Métrica | Valor |
|---|---|
| Endpoint | `https://integrate.api.nvidia.com/v1` — **200 consistente**, 33 modelos listados |
| Modos de respuesta | Acepta `json_schema` estricto, `json_object` y sin `response_format` (sin degradación observada) |
| Latencia | **~2,1 s/llamada** (3-6 s por aviso con 1-4 campos; lotes de 3 en paralelo) |
| Llamadas (intentos 2+3) | 955 + 877 = **1832** |
| Tokens | in ~888k · out ~794k (≈500 tokens de razonamiento por llamada) |
| Duración pase completo | ~30-32 min por intento (1149 avisos) |
| Campos llenados | 129 (intento 2) + **163** (intento 3) |
| Dominios | 61/98 clasificados con dominio; 32 "la IA no vio dominios" (ofertas sin dominio en la lista canónica: RR. HH., payroll, producción…); 5 sin veredicto |
| Vía alternativa | 1/1 con **cita literal** (sin bench: Gemini 2.5 Flash sigue siendo el canónico medido 18/18) |
| Calidad de "fallidos" | Verificado en vivo: responden **`unknown` legítimo** (p. ej. `work_mode` en fichas de ANE que no declaran modalidad), no errores → se marcan estancados por diseño |

### Cobertura de campos (previo → actual, 1072 → 1149 avisos)

| Campo | Previo | Actual |
|---|---|---|
| city | 863 | 930 |
| region | 969 | 1043 |
| work_mode | 446 | 514 |
| fecha | 1072 | 1149 |
| empleo | 1054 | 1114 |
| salario | 246 | 285 |
| skills | 1071 | 1139 |
| idiomas | 792 | 804 |
| requisitos | 3698 | 3859 |

## Puntos de atención (no bloqueantes)

1. **Salud de sitios**: 10 sitios en `error` (Workday con `429` por IP;
   119 ok / 10 error vs. 13 error en la corrida previa). La ventana de
   detalle conocido (7 días) ya redujo los 429; los que quedan son
   tableros con límite más agresivo. `site list --needs-review` →
   `site mark-reviewed` cuando corresponda.
2. **La vía del caso HPE** se clasificó `experiencia` con nemotron sobre
   una frase ambigua («…or equivalent» sin nombrar experiencia). El
   efecto es `faltante` (no descarta), pero al ser nemotron **sin bench**
   en esta tarea conviene que la **2ª persona** revise el caso
   (hoy: `datos_insuficientes / educacion_no_cumple`, no está en la cola
   de `educacion_no_confirmada`).
3. **`la IA no vio dominios` (32/98)**: la mayoría son ofertas fuera de
   la lista canónica de dominios (RR. HH., payroll, mecánica). Si en el
   futuro se quiere clasificar todo, toca ampliar la taxonomía de
   dominios (decisión de negocio, no de modelo).
4. **Suite completa** re-ejecutada tras los cambios (ver cierre de
   sesión); los tests dirigidos ya estaban en verde
   (`test_ia_externa` 47, `test_ia_enrichment` 129 con subtests,
   `test_ui_v2 -k "ia or config"` 59).

## Archivos tocados en el código

- `src/jobpulse_v15/ia_api.py` — preset nvidia, 410 → `IAModeloError`,
  orden de modelo `config > env > preset`, `content=null` → `IAError`
  claro.
- `src/jobpulse_v15/ia_enrichment.py` — `MAX_TOKENS_PREFLIGHT=4000`,
  `_extract_field` default 4000 (antes 300 y llamadas con 150/200/600).
- `src/jobpulse_v15/ui_v2/tabs/configuracion.py` — prueba de conexión
  `max_tokens` 50 → 4000.
- Tests: `tests/test_ia_externa.py` (+`TestModeloDelEntorno`,
  `TestModeloNoDisponible`, `TestRespuestaVacia`),
  `tests/test_ia_enrichment.py` (tope holgado del preflight y de
  `_extract_field`).
- Docs: `docs/IA_ENRIQUECIMIENTO.md` § *NVIDIA NIM (medido 2026-12-14)*.
