# Handoff — Sesión 2026-11-26 (turno 2)

**TL;DR**: continuación del turno 1 (flujo «Completar perfil»). Este turno
implementó la **extracción automática de las skills del titular desde su CV**
—la pieza que faltaba para que el perfil dejara de estar corto— y midió
**local vs Gemini** con el mapeo al vocabulario canónico aplicado a ambos.

Lo que quedó **funcionando end-to-end**:

| Pieza | Estado |
|---|---|
| Extracción CV → skills (reglas + IA) | ✅ `extraccion_perfil.extrae_perfil` |
| Vocabulario canónico en el prompt de la IA | ✅ `vocabulario.py` + `cv_ia.py` |
| Mapeo texto→concepto (heurístico, curado) | ✅ `mapeo_conceptos.py` (40/44 → luego la IA lo mejoró) |
| Flujo en la **UI v2** («Extraer de CV…» + diálogo de revisión) | ✅ `tabs/perfil.py` + `dialogs.py` |
| Orden del inventario por **afinidad** con el perfil (no por volumen) | ✅ `perfil_huecos.py` |
| Comparativa local vs Gemini | ✅ `cv_comparativa.py` — **Gemini gana en cobertura** |

**NO pusheado** (falta confirmación del usuario). **Commiteado**: ver §5.

---

## 1. Lo hecho

### 1.1 El cuello de botella real: el mapeo, no la extracción

El matching ya implementaba el criterio pedido (**puntaje = cubiertos/evaluables**,
no "cumple todo"): no se tocaron umbrales (0.60/0.80 congelados).

Lo que faltaba de verdad: las skills del CV y las del corpus **no hablan el
mismo idioma** ("customer support" vs "Atención al cliente"). La solución
elegida **no es traducir**: el **código canónico es el puente**.

### 1.2 Módulos nuevos

| Archivo | Qué es |
|---|---|
| `src/jobpulse_v15/mapeo_conceptos.py` | Texto redactado → código canónico. Estrategias: `EXACTA` → `SLUG` → `CODIGO` → `SUFIJO` → `ALIAS` → `SUBCADENA`, con `Propuesta(codigo, estrategia, confianza, evidencia)`. **Nunca inventa**: si no resuelve, devuelve `None`. |
| `src/jobpulse_v15/vocabulario.py` | Carga el vocabulario canónico desde `concepto` (filtro opcional por códigos **en uso** por el corpus) y lo formatea para el prompt: `codigo (variante1, variante2)`. |
| `src/jobpulse_v15/extraccion_perfil.py` | **Implementación única** de «extraer las skills del usuario». Cadena: reglas → IA (con vocabulario) → mapeo → `conceptos.resolver` (el punto único que confirma). Devuelve `PropuestaPerfil` **sin escribir en la BD**. |
| `src/jobpulse_v15/cv_comparativa.py` | Arnés de comparativa de motores: mide **cobertura** (cuánto se detecta) **y resolubilidad** (cuánto puede leer el motor de verdad). |
| `tests/test_extraccion_perfil.py` | 27 tests (IA simulada, sin red). |

### 1.3 La IA local: dos llamadas, no una

El prompt con el vocabulario (3 345 tokens) + el CV entero (4 000 tokens)
**no cabía** en el contexto del E2B local: truncaba la respuesta a mitad del
array de `educacion` (JSON IMPARSEABLE). La solución fue **dividir**:

1. **Llamada 1 — DATOS**: el CV entero, **sin** vocabulario.
2. **Llamada 2 — HABILIDADES**: solo las secciones de competencias
   (`_recorta_habilidades`, tope 9 000 chars) **con** el vocabulario.

La 2ª llamada es la **fuente de verdad** para habilidades (trae el código);
la 1ª solo aporta texto.

### 1.4 Bugs REALES encontrados y corregidos

| Bug | Síntoma | Corrección |
|---|---|---|
| `perfil["habilidades"]` en vez de `perfil["cv"]["habilidades"]` | `KeyError` silencioso en la fusión | `cv_ia.py`: la lista destino es `perfil["cv"]["habilidades"]` |
| `except Exception: pass` en la 2ª llamada | El fallo se escondía (la IA no devolvía códigos y nadie lo sabía) | El motivo queda **visible** en `perfil["_avisos"]` |
| `by_codigo` vs `por_codigo` | `NameError` → **0 hechos** de la IA, el perfil salía vacío | `extraccion_perfil._fusiona` |
| `_habilidades` convertía `42` en `"42"` | Basura del modelo se colaba como competencia | `cv_ia._habilidades`: escalares no-textuales se descartan |
| `_subcadena` mapeaba "access" → `ms-access` | "Access & Permissions Management" iba a la competencia equivocada | Filtro: una variante de **una sola palabra** no vale si es parte de otra más larga |
| Gemini truncaba el JSON a mitad | `finish_reason=length`, 1 332 tokens útiles de 8 000 | **El "thinking" de Gemini se descuenta del mismo presupuesto**: `max_tokens` por proveedor (`_max_tokens_para`, 16 000 para Google) |
| `IA_BASE_URL` del `.env` secuestraba el proveedor externo | Elegir "google" acababa hablando con el servidor local | `ia_api`: `config > env(solo custom) > preset` |

### 1.5 UI v2 — el flujo

Botón **«Extraer de CV…»** en la pestaña **Perfil** (ahora es la vía
principal; «Completar perfil…» queda como complemento):

```
extraer_de_cv()  →  ProfileStore.extraer_perfil()  →  extraccion_perfil.extrae_perfil()
                  →  ExtraccionPerfilDialog  (revisión: marca lo que tienes)
                  →  ProfileStore.save_many()  →  Repository.save_candidate_profile_facts
```

El diálogo muestra por cada hecho el **código canónico** y avisa
«sin código canónico — el motor no lo leerá». Con IA **externa** pide
confirmación de privacidad (el texto del CV sale de la máquina).

### 1.6 Los huecos: reordenados por afinidad (corrección del enfoque)

El usuario corrigió el enfoque: los huecos **no** son «skills que te
faltan» (el sistema no puede saberlo), sino **«skills que pide el corpus —
marca solo las tuyas»**. Cambios:

- **Copy**: la cabecera del diálogo ahora lo dice explícitamente.
- **Orden**: antes era por nº de avisos; ahora por **afinidad con el perfil
  ya registrado** — un código sube si aparece **junto** a alguna skill que el
  titular ya tiene (o en un área marcada). En el corpus real: 57 skills con
  afinidad 1.0 (`power-bi`, `powerpoint`, `erp`, `ms-access`…), 118 con 0
  (`apertura-caja`, `cobro` — dominios sin relación con el perfil).
- Coste: **0,13 s** sobre 736 avisos (todo en 2 consultas, sin N+1).

### 1.7 Comparativa real: local vs Gemini

Con el **mapeo al vocabulario aplicado a ambos** (sin caché), CV real
(`cv_general_actualizado.md`):

| Motor | Skills detectadas | **Resolubles** (las que el motor lee) | Duración | Tokens in/out |
|---|---|---|---|---|
| Reglas (local) | 1 | 1 | 0,0 s | 0/0 |
| **IA local** (gemma4-e2b-qat) | 58 | **30** | 512,7 s | 8 634/5 199 |
| **IA externa** (Gemini 2.5 Flash) | 111 | **55** | 105,2 s | 8 610/8 795 |
| Unión | — | **65** | — | — |

**Conclusión**: Gemini gana **en calidad, no solo en velocidad** — extrae casi
el doble de skills y casi el doble de resolubles. El local es ~5× más lento y
resuelve 25 códigos menos. **El local no se descarta** (gratis, privado,
sin cuota), pero para **calidad de mapeo** el externo es claramente superior.

Detalle importante: el local resuelve **mejor** los casos "puros de
sistemas" (`servicenow`, `endpoint-management`, `active-directory`), y
Gemini resuelve mejor los **funcionales/negocio** (`control-calidad`,
`mejora-de-procesos`, `desarrollo-software`, `azure`). **Son complementarios**.

---

## 2. Bugs de infraestructura / límites descubiertos

| Límite | Detalle |
|---|---|
| **Gemini "thinking"** | El razonamiento se descuenta del **mismo** presupuesto de salida. Con `max_tokens=8000` gastó ~6 000 en pensar y solo quedaron 1 332 para el JSON (`finish_reason=length`). Con 16 000 el JSON sale completo. **No es culpa del tamaño del prompt** (verificado con 5 variantes: el corte se mantiene ~305 tokens con prompt de 1 605 a 4 877). |
| **Ollama Cloud** | `402 Payment Required` (sin créditos) y los modelos `gemma3:*` están retirados (410). Sigue **bloqueado** la comparación contra `gemma4:31b`. |
| **Caché IA** | Separa por proveedor+modelo+hash del prompt. Al cambiar `max_tokens` la clave cambia sola; la entrada vieja de Gemini se purgó a mano. **Cuidado**: los números de una comparativa con caché NO son una medición real (salen en 0,5 s con 0 tokens). |
| **NVIDIA** | No se usa (misma bolsa de cuota que la sesión de OpenCode). La externa es **Gemini** (`GEMINI_API_KEY` en `.env`). |

---

## 3. Estado de verificación

| Suite | Resultado |
|---|---|
| `tests/test_extraccion_perfil.py` | **27 passed** |
| `tests/test_perfil_huecos.py` | **20 passed** (3 nuevos de afinidad) |
| `tests/test_cv_ia.py` | **7 passed** (2 actualizados al formato dicts de habilidades) |
| `tests/test_ui_v2.py` | **92 passed** (2 nuevos del flujo «Extraer de CV») |
| `tests/test_candidate_profile_import.py` + `test_ia_externa.py` + `test_ia_enrichment.py` | passed |
| **Suite completa** | ⚠️ **NO ejecutada** este turno (tarda 20–25 min). Baseline turno 1: 1191 passed + 2648 subtests. **Pendiente**: correrla antes de dar por cerrado el turno. |

Humo de UI: `crear_app()` → `perfil` · 631 facts crudos ✅ (sin ventana).

---

## 4. Cómo retomar (siguiente paso concreto)

1. **Correr la suite completa** (verificar que nada de lo touched rompió algo):
   `python -m pytest tests/ -q` (sistema, ~20–25 min).
2. **Guardar el perfil con la extracción** (¡OJO: escribe en la BD real!).
   - Backup primero: `.\.venv\Scripts\python.exe -X utf8 -m jobpulse_v15 backup --output data\backups\pre-extraccion-cv.db`
   - Abrir la UI v2 → pestaña **Perfil** → **«Extraer de CV…»** → elegir el CV
     → revisar → guardar. (Ojo: con IA externa pide confirmación de privacidad.)
   - Verificar: `… -X utf8 tools\estado_bd.py` → «en perfil» sube.
3. **Corregir los huecos que quedan sin código** (los ~19–56 que los motores
   devuelven sin código canónico). Son casos de **normalización**:
   `Lifecycle & Leasing Controls`, `Fraud Sensitivity & Risk Escalation`,
   `KPI & Quality Score Performance (>85%)`, `SLA & Incident Management`,
   `SaaS & Fintech Application Support`, `Escalation Management`…
   → alias curados en `mapeo_conceptos.ALIAS` (**ya se agregaron 4**:
   `escalation management` → `gestion-tickets`,
   `sla and incident management` → `incident-response`,
   `saas and fintech application support` → `cloud`,
   `kpi and quality score performance 85` → `metricas`).
   **Pendiente**: re-medir con esos alias (la última medición local ya los tenía
   pero la de Gemini en la tabla de arriba es la que vale).
4. **Fusionar los dos motores** (complementarios): `skills_complementarias()`
   ya existe en `cv_comparativa` para calcular lo que uno detecta y el otro no.
   Falta decidir si el flujo de la UI ofrece «extraer con los dos» o si queda
   como verificación.
5. **Luego sí**: Fase B (re-scrape) → Fase C (corrida nueva del Paso 5) → Fase E1
   (la decisión de educación que el usuario tiene que tomar).

---

## 5. Git

- **NO push** (falta confirmación del usuario).
- Commits de este turno:
  - `c418ed8` — `feat(perfil): extraccion de skills desde el CV (reglas + IA +
    vocabulario canonico) + comparativa local vs Gemini`
  - este handoff va dentro de ese mismo commit.

---

## 6. Archivos clave

| Archivo | Rol |
|---|---|
| `src/jobpulse_v15/extraccion_perfil.py` | **Implementación única** de la extracción (reglas+IA+mapeo+resolver) |
| `src/jobpulse_v15/mapeo_conceptos.py` | Texto → código canónico (heurística curada) |
| `src/jobpulse_v15/vocabulario.py` | Vocabulario canónico para el prompt |
| `src/jobpulse_v15/cv_ia.py` | Prompt del CV (2 llamadas), saneo, `MAX_TOKENS_CV*` |
| `src/jobpulse_v15/cv_comparativa.py` | Arnés de comparativa de motores |
| `src/jobpulse_v15/perfil_huecos.py` | Inventario del corpus + **afinidad** |
| `src/jobpulse_v15/ui_v2/tabs/perfil.py` | Botón «Extraer de CV…» + `extraer_de_cv()` |
| `src/jobpulse_v15/ui_v2/dialogs.py` | `ExtraccionPerfilDialog` (nuevo) + `CompletarPerfilDialog` (copy nuevo) |
| `src/jobpulse_v15/ui_v2/data/profile.py` | `ProfileStore.extraer_perfil()` |
| `tests/test_extraccion_perfil.py` | 27 tests nuevos |
| `docs/PLAN_MEJORES_PUESTOS.md` | Fase A actualizada (A0 = extraer de CV) |

## 7. Contexto

- Servidor IA local: `http://127.0.0.1:8081/v1`, modelo `gemma4-e2b-qat`
  (`.env`: `IA_PROVEEDOR=custom`). Arranque bajo demanda con
  `ia_servidor.asegurar_servidor()`.
- `.env`: `GEMINI_API_KEY` presente (válida) → la externa usable es **Gemini**.
- CV de prueba (el real del titular):
  `C:\Users\giova\OneDrive\Documentos\prompt para IA\cv_general_actualizado.md`
  (262 líneas, ~15 072 chars, ~80 «Competencies Demonstrated»).
- Scripts de medición en `C:\Users\giova\AppData\Local\Temp\opencode\`:
  `test_extraccion.py`, `prop_ia.py`, `probe_skills.py`, `probe_gemini*.py`,
  `cmp_gemini.py`, `cmp_fresh.py`, `afinidad.py`, `afinidad2.py`,
  `purge_cache.py`.
- Comandos: tests con `python -m pytest` (sistema); app/CLI con
  `.\.venv\Scripts\python.exe -X utf8`.
- Backup antes de cualquier escritura en la BD real:
  `… -m jobpulse_v15 backup --output data\backups\X.db`.
