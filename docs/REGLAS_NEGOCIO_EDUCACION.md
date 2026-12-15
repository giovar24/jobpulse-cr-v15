# Reglas de NEGOCIO — el nivel educativo (Paso 5 · `educacion`)

> **Qué es esto**: las reglas de negocio que el motor del Paso 5 **no puede
> deducir del texto** y que, por lo tanto, decide una **segunda persona** (la
> firma vive en `job_match_decision`, se aplica en `docs/PASO5_FIRMA_EDUCACION.json`
> y se lee en `docs/PASO5_REVISION_PENDIENTES.md`).
>
> **Regla de oro**: una regla de negocio se escribe **con su fuente**. Si no hay
> fuente, el caso queda `dudoso` y abierto (no se decide "a criterio").

---

## 1. La escalera de niveles educativos

Orden **de mayor a menor** (decidido por el usuario el **2026-11-08**):

```
posgrado
  > título universitario
      > estudiante sin graduar pero con la mayoría de los créditos completados (80 % o más)
          > diploma técnico
              > bachillerato de secundaria
```

En el motor (`src/jobpulse_v15/matching.py`) esos escalones son los
`NIVEL_*`: `1` secundaria · `2` superior de ciclo corto · **`3` estudiante
avanzado** · `4` universitario · `5` posgrado (el escalón 3 es el punto de la
§4 y llegó con la migración **028**).

### Fuente de la escalera

| Fuente | Qué aporta | Enlace |
|---|---|---|
| **U.S. Department of State — InfoUSA, "Structure of U.S. Education"** | La estructura del sistema educativo de EE. UU.: *"a four-stage higher education degree system (associate, bachelor's, master's, doctorate) plus various non-degree certificates and diplomas"* y *"Completion of each level or stage is a prerequisite for access to the next"* | <https://usinfo.state.gov/infousa/education/overview/edlite-structure-us.html> (copia vigente: <https://usinfo.org/enus/education/overview/edlite-structure-us1.html>) |
| **ISCED 2011 (UNESCO), nivel 4 "partial level completion"** | Un avance parcial **no confiere título**: es una subcategoría de nivel, no una cualificación → por eso "80 % de un bachelor" NO es un título universitario | citado en el propio código (`matching.py`, comentario de `_PATRON_ESTUDIOS_PARCIALES`) |
| **CONESUP (Costa Rica)** | Entidad que acredita las instituciones de educación superior del país: un título de una entidad acreditada es una **titulación** de educación superior | criterio del usuario (2026-11-08); la fuente documental del CONESUP **no** se usó (no había ninguna a mano) |

### Por qué la referencia es el sistema de EE. UU. y no el de CONESUP

Decisión del usuario (**2026-11-08**): *"casi todo lo que hay en CR se basa en
políticas de EE. UU. […] lo cual sirve también para las empresas
multinacionales"*. En la práctica:

1. **Los avisos son de léxico estadounidense**: los portales que scrapea el repo
   (Workday, LinkedIn, Indeed) publican en inglés con la nomenclatura de EE. UU.
   ("Associate's degree", "Bachelor's degree", "Master's degree", "X % of
   completeness of a bachelor's degree program"). Sin una referencia de EE. UU.
   no hay forma de traducir "Associate's degree" a un nivel.
2. **Las empresas multinacionales** (Sysco, Abbott, Intel, Kimberly-Clark…)
   redactan y traducen sus avisos con esa misma nomenclatura.
3. La escalera de EE. UU. (associate < bachelor's < master's < doctorate) es
   **compatible** con la de CR: el "diploma técnico" CR equivale al *associate
   degree* (2 años, educación superior) y el "bachillerato de secundaria" CR
   equivale al *high school diploma*.

**Regla de acreditación (usuario, 2026-11-08)**: *"solo una titulación por una
entidad acreditada por el CONESUP cuenta como título académico superior"*. Es
un **criterio de curación del perfil** (qué hecho educativo merece qué código
canónico), no una comparación del matching: el motor compara **niveles**, y el
nivel de un hecho lo declara el código canónico curado.

### 1.1 Qué dice la tabla y qué NO dice (2026-11-10)

La tabla de EE. UU. es una escalera de **4 etapas de TÍTULO**
(associate < bachelor's < master's < doctorate) con la regla *"completion of
each level or stage is a prerequisite for access to the next"*. Leída al pie:

1. **El associate NO es un bachelor**: es el título de ciclo corto (2 años). El
   "diploma técnico" CR es su equivalente.
2. **El prerrequisito es una ETAPA COMPLETADA**: para entrar al bachelor hay
   que haber **completado** el associate. Quien está en el bachelor **ya tiene
   el associate** (de ahí que el escalón "estudiante avanzado" esté **por
   encima** del ciclo corto y no sea un ciclo corto disfrazado).
3. **La tabla no dice que el avance parcial equivalga a un título**: el
   avance parcial del bachelor no confiere título (ISCED 2011) → por eso el
   escalón 3 es propio.
4. **Lo que la tabla NO autoriza**: tratar "bachelor en curso" como
   "associate en curso". El `nominal − 1` que el motor usaba hasta el
   2026-11-10 **suponía** esa equivalencia sin que la fuente la dijera: un
   associate en curso **no** confiere el associate.

Efectivo de cada programa en curso (`matching.nivel_efectivo_fact`):

| Programa que se cursa | Títulos ya completados (por el prerrequisito) | Escalón efectivo |
|---|---|---|
| associate (ciclo corto) en curso | — | **1** (secundaria): no confiere el associate |
| bachelor (universitario) en curso | associate | **3** (estudiante avanzado) **solo con el 80 %+ documentado**; sin el dato, nada |
| master (posgrado) en curso | bachelor | **4** (universitario): el bachelor está terminado |

---

## 2. Qué significa cada escalón en la práctica

| Escalón | En los avisos (léxico de EE. UU.) | En CR | Dónde vive en el código |
|---|---|---|---|
| Posgrado | master's, MBA, doctorate, PhD | posgrado | `educacion-posgrado` |
| Título universitario | bachelor's degree, university degree, four-year college degree, "licenciatura" | bachillerato universitario / licenciatura | `educacion-universitaria` |
| Estudiante avanzado (80 %+) | "X % of completeness of a bachelor's degree program" | estudiante avanzado con la mayoría de los créditos | escalón `3` (`nivel_escala`); requiere un hecho `pursuing` **con el 80 %+ documentado** (§4, §4.1) |
| Diploma técnico | associate's degree, two-year college degree, technical degree, "técnico superior" | diploma técnico / técnico superior | `educacion-tecnica` |
| Bachillerato de secundaria | high school diploma, secondary education | bachillerato en educación media (MEP) | `educacion-secundaria` |

---

## 3. Reglas que se aplican

### R1 · Un requisito se cumple si el nivel del perfil ≥ el nivel del aviso

Es la comparación base del motor (`matching._evaluar_educacion`). Con la
escalera de la §1:

- aviso que pide *associate* (2) → cumple quien tiene diplomado técnico (2) o
  más;
- aviso que pide *bachelor* (3) → **no** cumple quien solo tiene diplomado
  técnico (2).

### R2 · El estudiante avanzado NO es un titulado

*"Hay empresas que permiten a estudiantes avanzados laborar, pero no les pegan
igual que a una persona titulada: lo hacen por conveniencia de la misma
empresa (menor pago), no porque el perfil califique"* (usuario, 2026-11-08).

Consecuencias:

1. Un aviso que exige **título universitario** NO lo cumple quien está en el
   escalón "estudiante avanzado" (aunque tenga el 99 % de los créditos): el
   aviso no dice "o estudios avanzados", dice "degree".
2. Un aviso que acepta explícitamente el avance parcial ("80 % of completeness
   of a bachelor's degree program") SÍ lo cumple el escalón "estudiante
   avanzado" — y solo ese escalón: un diplomado técnico está **por debajo**.

### R3 · "Preferred" no bloquea

Un requisito `preferred` nunca bloquea y no cuenta en el denominador (ya está
en el motor; regla dura del repo).

### R4 · El motor no decide lo que el texto no confirma

`descartada` solo si el texto **confirma** el título obligatorio **sin negación
y sin alternativa**; ante la duda → `revisar_a_mano / educacion_no_confirmada`
y lo decide una segunda persona (la firma). **Una firma nunca pisa un veredicto
del motor**: solo cierra los casos que el motor dejó abiertos.

### R5 · El campo del título importa (limitación conocida)

El motor **no** modela el *campo* del título ("in business, Finance" vs. un
diplomado en Electrónica). Cuando el nivel se cumple pero el campo no, el caso
lo cierra la **firma** de la segunda persona, no el motor.

### R6 · La vía alternativa (decidida 2026-12-03)

> *"Si el puesto pide un perfil específico (por ejemplo Bachelor's degree)
> debería bajar su compatibilidad con el CV cargado, **a menos que el mismo
> puesto dé una salida** como 'or equivalent experience' o cosas similares."*
> — usuario, 2026-12-03

Qué significa en el motor:

1. **El hueco educativo ya baja la compatibilidad.** El perfil del usuario
   llega al escalón 2 (*técnico*); un aviso que pide *bachelor* (4) deja la
   categoría `education` sin cubrir, y eso se descuenta del **ajuste técnico**
   (peso 0.25). Medido en el corpus: si el título se diera por cumplido, esos
   avisos subirían entre **31 y 71 puntos** de ajuste.
2. **La vía alternativa abre otra puerta → el título NO bloquea.** Cuando el
   texto ofrece la *experiencia* como alternativa ("or equivalent experience",
   "or equivalent practical/professional/work experience", "equivalent work
   experience may be substituted for the degree requirement", "equivalent
   combination of education and relevant work experience may be considered"),
   la segunda persona firma **`no_bloqueo`**: el requisito queda **faltante**
   (`educacion_no_cumple`) y la vacante **no** se descarta.
3. **Un hueco con vía alternativa NO es un *knockout*.** En el motor de
   viabilidad, un `required` faltante normalmente *promueve* la banda a
   `revisar` (tope duro: nunca `aplicar`). Un hueco educativo con vía
   alternativa **no** activa ese tope: la banda la decide el score. Así, un
   puesto que pide más perfil del que se tiene **baja** de prioridad en vez de
   subirla. Implementado en `viabilidad.py`: `DesgloseRequisito.con_alternativa`
   + `es_knockout`, y `Viabilidad.huecos_con_alternativa` (se informa aparte de
   `faltantes_obligatorios`).
4. **"or equivalent" SIN nombrar experiencia NO es una vía de experiencia.**
   Cuando el "equivalente" es **otro título** ("Bachelor's degree or equivalent
   in Computer Science", "Minimum Bachelor's degree or its equivalent",
   "Bachelor's or Master's degree ... or equivalent"), el caso **queda abierto**
   (`educacion_no_confirmada`) para revisión manual: no se firma a ciegas.
   **Desde el 2026-12-05** el programa **distingue los dos casos por sí solo**
   con la IA (ver §R6.1.0): clasifica el texto y, si ve una vía de experiencia,
   el título deja de bloquear; si ve que es otro título, el caso sigue abierto
   para la firma de la segunda persona.

**Medición (corpus de 697 avisos, 2026-12-03).** Los 19 casos de
`educacion_no_confirmada` se clasificaron uno por uno leyendo el texto:

| Grupo | N.º | Veredicto |
|---|---|---|
| El texto nombra la **experiencia** como vía alternativa | **16** | `no_bloqueo` (firmado) |
| El "or equivalent" es **otro título** (sin vía de experiencia) | **3** | queda abierto |

Después de firmar los 16: `educacion_no_confirmada` = **3**,
`educacion_no_cumple` = **51**, y las bandas de viabilidad no cambiaron
(`aplicar 3 · revisar 2 · no_prioritario 250 · sin_datos 30 · veto 412`): los
6 avisos con requisito `required` **bajaron** de `revisar` a `no_prioritario`
(antes los promovía el tope de obligatorios).

### R6.1 · Reconocer la vía alternativa con IA, no con una lista de frases

#### R6.1.0 · ESTADO: la IA YA ESTÁ CONECTADA al motor (2026-12-05)

> **Lo que pedía el usuario**: *"lo que busco es que el programa pueda resolver
> cuándo es uno u otro"* (2026-12-05). Esto ya está implementado.

**El problema medido que faltaba resolver.** El regex del motor
(`matching._tiene_alternativa`) acierta en *"or equivalent experience"* **y en**
*"or equivalent field of study"*: en los dos casos devuelve `confirmada=False`
y deja el caso ABIERTO (`educacion_no_confirmada`). **El regex no puede
distinguir una vía de experiencia de un título equivalente** — de ahí la
confusión con "educación equivalente".

**Lo que se hizo** (migración **031**, tabla `job_match_via_ia`):

1. El módulo `via_alternativa.py` (que ya existía con su prompt, su validación
   de cita literal y su corrección determinista del subtipo) **estaba
   desconectado**: nada lo invocaba. Ahora:
2. **Un pase clasifica** con la IA los avisos que el motor dejó abiertos
   (`run_via_alternativa.py` / `jobpulse-v15 via list` para inspeccionar).
   La clasificación se guarda en `job_match_via_ia`, anclada al **sha256 del
   texto** del aviso (como la firma): si el aviso se re-raspa y su texto cambia,
   deja de aplicar y el caso vuelve a quedar abierto.
3. **El motor la aplica** en `matching.evaluar_educacion`:
   - **"hay vía"** (experiencia / formación / combinación) → el requisito queda
     **`faltante`** (`educacion_no_cumple`): el título **NO bloquea** y el hueco
     **baja** el ajuste (R6, puntos 2 y 3). En viabilidad cuenta como
     `huecos_con_alternativa` → **NO** activa el tope de banda.
   - **"sin vía"** (el "equivalente" es otro título) → el caso **sigue ABIERTO**
     esperando la firma de la segunda persona.
4. **La IA NUNCA descarta una vacante**, y **la firma de la segunda persona
   MANDA** sobre la clasificación de la IA (`job_match_decision` se consulta
   primero). La IA solo *clasifica el texto*; la regla *decide*.

**Medición real (corpus de 697 avisos, 2026-12-05 → 2026-12-06).** Los 3 casos abiertos se
clasificaron con **Gemini 2.5 Flash** (18/18 en la batería de §R6.2; el local
E2B se queda en 12/18 y **no** alcanza):

| Aviso | Cita literal de la IA | Vía | Resultado |
|---|---|---|---|
| `workday-Senior-Client-Services-Executive_R2025-244318` | «Minimum Bachelor’s degree or its equivalent» | **experiencia** | `educacion_no_cumple` (ya no bloquea) |
| `linkedin-4492766023` (Amazon) | — | **ninguna** | **firmado `no_bloqueo` el 2026-12-06** (ver abajo) |
| `workday-TnF-Manager-Systems---Software_1214477-2` | — | **ninguna** | sigue abierto (firma) |

Corrida `20261205_151141`: `educacion_no_confirmada` **3 → 2**,
`educacion_no_cumple` **51 → 52**, `descartada` **47 → 47** (la IA no descartó
nada) y las bandas **no cambiaron** (`aplicar 3 · revisar 2 · no_prioritario
248 · sin_datos 32 · veto 412`).

### R6.1.1 · El caso Amazon: la vía evita el descarte, el resto baja el score (2026-12-06)

**Veredicto de la segunda persona: `no_bloqueo`.** Firma en
`docs/PASO5_FIRMA_EDUCACION.json` (41 firmas) y en `job_match_decision`.

El criterio (con las **dos** citas literales del aviso) es:

> El aviso abre una via alternativa NO universitaria al titulo:
> «2+ years of technical support, or 2+ years of software development experience».
> El titulo aparece como «Bachelor's degree or equivalent in Computer Science,
> Engineering, Information Systems Management, Information Security or other
> related fields».

**Lo que esta regla deja claro** (y que aplica a TODO caso con vía):

| Efecto | Quién lo decide |
|---|---|
| **No se descarta** la vacante | La **vía** que abre el aviso (experiencia / formación / combinación) |
| **El hueco educativo sigue bajando el ajuste** | La regla R6 (el requisito queda `faltante`, nunca `cumple`) |
| **Los OTROS requisitos que no cumples siguen bajando el score** | El matching, requisito por requisito (skills, idiomas, años) |

**Medición del caso** (corrida `20261206_091519`): `revisar_a_mano` /
`educacion_no_cumple`, **ajuste 13.3**, banda `no_prioritario`, resumen
`deseables 25%` (faltan **Java** y **C#**: el puesto es de **desarrollo de
software**, no de *tech support* puro). `descartada` **47 → 47**: la firma
**no descartó nada**.

> **Por qué importa este caso**: es el **criterio de aceptación** de la capa
> holística (la "regla C" del matching: la decisión se toma con **todo el
> contexto de la oferta × todo el contexto del CV**, no con una frase). Con la
> capa holística, Amazon debe quedar **igual**: sin descartar (la vía por
> experiencia en el dominio `soporte-ti` que sí se cubre) y con **ajuste bajo**
> (el dominio `desarrollo-software` no se cubre).

**Cómo se usa:**

La vía está integrada como **etapa `via`** de `pipeline.ejecutar`: va después
del Paso 5, clasifica los casos abiertos y, si encuentra alguna vía, corre sola
una corrida nueva del Paso 5. Con proveedor externo exige
`confirmar_externo=True` (la UI lo pregunta). Manual (equivalente):

```powershell
# 1) Ver los casos abiertos y su clasificacion
.\.venv\Scripts\python.exe -X utf8 -m jobpulse_v15 via list

# 2) Clasificarlos con la IA (Gemini 2.5 Flash: 18/18 medidos)
.\.venv\Scripts\python.exe -X utf8 run_via_alternativa.py --proveedor google --modelo gemini-2.5-flash --confirmar-externo

# 3) Corrida NUEVA del Paso 5 (la clasificación NO cambia estados en sitio)
.\.venv\Scripts\python.exe -X utf8 run_paso5.py
```

**Sobre la calidad del modelo.** La clasificación depende del modelo: E2B local
12/18, E4B local 16/18, Gemini 2.5 Flash 18/18. La tabla guarda **qué modelo**
produjo cada veredicto (`modelo`) para que la decisión sea auditable. Si el
modelo no está disponible, el pase no guarda nada y los casos **siguen
abiertos** (el motor funciona igual, con el regex).



El punto 4 de R6 es el difícil: **"or equivalent" cambia de significado según
lo que siga**, y el corpus real usa el concepto de **formas muy distintas**:

```
"Bachelor's degree or equivalent experience"
"BA/BS degree or an equivalent combination of education and experience is required"
"Degree or technical diploma in Information Technology, or equivalent practical experience"
"Associate's degree in a relevant field is strongly preferred or equivalent experience"
"Preferred Qualifications: Bachelor's degree in computer science or equivalent"
"Additional equivalent work experience may be substituted for the degree requirement"
"Candidates MUST fulfil any ONE of: A Degree in Translation ... ; 5 years of
 translation experience and no college degree"
"Bachiller en Educación Media o título equivalente, título técnico"
"puede considerarse experiencia equivalente excepcional y demostrable"
```

Medido en el corpus: **58 frases distintas** con "equivalen…". Una lista de
frases literales deja huecos por todos lados (las reglas por regex aciertan
**8/18** en la batería de §R6.2). Por eso el reconocimiento de la vía
alternativa **se delega en la IA**: es un problema de *reconocer una variante
de un concepto*, no de *casar una cadena*.

**Qué decide la IA y qué NO** (`src/jobpulse_v15/via_alternativa.py`):

| | Lo decide la IA | Lo decide la REGLA |
|---|---|---|
| ¿El texto pide título universitario? | sí (lee el texto) | — |
| ¿La alternativa es otro título o una vía no universitaria? | sí | — |
| ¿El perfil cumple esa vía? | **no** | sí (hechos del perfil) |
| ¿El título bloquea? | **no** | sí (y, en el borde, la firma) |
| Umbrales y bandas | **no** | sí (0.60 / 0.80) |

Es decir: **la IA clasifica el texto; la regla sigue aplicando la decisión.**
Por eso su salida es siempre una **cita literal** del aviso, que se valida
contra el texto antes de usarse (`validar_respuesta`): una cita inventada
invalida el veredicto entero.

**La salida** (JSON estricto):

```json
{"titulo_universitario_exigido": true, "obligatoriedad": "exigido",
 "via_alternativa": true, "tipo_via": "experiencia",
 "cita": "fragmento literal exacto", "motivo": "por qué"}
```

- `tipo_via` ∈ `experiencia` | `formacion` | `combinacion` | `ninguna`.
- `obligatoriedad` ∈ `exigido` | `preferido` | `ninguno` (R3: "preferred" no
  bloquea).
- El **subtipo se ancla a la evidencia**: si la IA dice `combinacion` pero la
  cita dice "equivalent experience", manda la cita (`_corregir_tipo`).
- La IA **nunca** firma: una firma educativa la pone una **segunda persona**.

### R6.2 · Medición de los detectores (batería real, 2026-12-03)

18 avisos **reales** del corpus, etiquetados a mano leyendo el texto. La
verdad de referencia sigue la regla de negocio: hay vía = el aviso ofrece una
segunda vía de calificar que **no** es un título universitario.

| Detector | Aciertos | Tiempo | Notas |
|---|---|---|---|
| **Reglas por regex** (motor actual, `matching._ALTERNATIVA`) | **8/18** | ~0 s | Falla en las variantes no literales |
| Local `gemma4-e2b-qat` (2B, el modelo canónico) | **12/18** | 395 s | 21,9 s/aviso |
| Local `gemma4-e4b-qat` (4B, `D:\Models\gemma-4-E4B-it-qat-UD-Q4_K_XL`) | **16/18** | 520 s | 28,9 s/aviso |
| **Gemini 2.5 Flash** (`GEMINI_API_KEY`) | **18/18** | 59–72 s | **4,0 s/aviso** |
| Gemini 3.6 Flash | 3/18 | — | **cuota agotada** (20 peticiones/día) |
| Ollama Cloud `gemma4:31b` | — | — | **`402 Payment Required`** (cuenta sin créditos) |

**Conclusión medida:** la IA externa (Gemini 2.5 Flash) es **la mejor opción**
para esta tarea: 18/18 y **13× más rápida** que el 4B local. El 4B local
(16/18) es la mejor opción **sin salir de la máquina**; el 2B canónico se
queda en 12/18 y **no** alcanza para cerrar los 3 casos abiertos con
confianza.

### R6.2.1 · Repetido sobre los 8 casos REALES que sí tienen etiqueta guardada (2026-12-15)

La batería de 18 avisos de arriba **nunca se guardó en disco** (solo quedó el
número medido). Lo que sí quedó en la BD son **8 clasificaciones reales** en
`job_match_via_ia` (7 de Gemini 2.5 Flash + 1 de Nemotron 120B), que se
usaron como referencia para comparar modelos locales. Tabla completa,
método y conclusiones en `docs/IA_ENRIQUECIMIENTO.md` §Benchmark de modelos
locales.

| Modelo local | Aciertos (vía + subtipo) | `hay_via` OK | Sin veredicto | s/aviso |
|---|---:|---:|---:|---:|
| Gemma 4 E2B QAT (canónico) | 3/8 | 3/8 | 0 | 26,1 |
| Gemma 4 E4B QAT | 6/8 | 6/8 | 0 | 36,0 |
| LFM3 1.7B | 2/8 | 2/8 | 6 | 10,2 |
| LFM2.5 2.6B | 5/8 | 5/8 | 0 | 24,9 |
| MiniCPM5 2B | 4/8 | 4/8 | 0 | 16,3 |
| Nanbeige4.2 3B | 6/8 | 6/8 | 0 | 55,0 |
| K2 Horizon 3.7B | 6/8 | 6/8 | 0 | 30,0 |
| NVIDIA Nemotron 3 Nano 4B | 6/8 | **7/8** | 1 | 24,4 |

**Lo que confirma y lo que corrige:**

- **Confirma** el orden de §R6.2: el E4B (4B) duplica al E2B (2B) en esta
  tarea; **ningún modelo de ~2B** (LFM3, MiniCPM5, LFM2.5) llega al E4B.
- **Corrige** la expectativa de «cualquier modelo de 2B vale»: **LFM3 1.7B es
  el más rápido y el PEOR**: alucina la frase del ejemplo del prompt
  («Bachelor's degree or equivalent experience») en avisos que no la traen y la
  cita no es literal → el veredicto se descarta (6 de 8 sin veredicto).
- **El punto débil común de la familia ≤4B** es confundir el «or equivalent»
  (vía de experiencia) con «otro título» (no vía): fallan en algún caso de ese
  par E2B, MiniCPM5, LFM2.5, Nanbeige y K2.
- **Nemotron 3 Nano 4B** da el mejor `hay_via` (7/8) pero falla en el subtipo
  (1 caso: `formacion` en vez de `experiencia`) → no sustituye al E2B.
- **La decisión no cambia**: para esta tarea sigue mandando **Gemini 2.5
  Flash** (externa, 18/18 en la batería de §R6.2) y, si hay que quedarse en la
  máquina, **Gemma 4 E4B** (16/18).

**Dos trampas medidas (no repetir):**

1. **`max_tokens` holgado para los modelos que razonan.** Gemini 3.x gasta
   tokens en el razonamiento **antes** de la respuesta: con `max_tokens=300`
   devolvía el JSON truncado (`finish_reason="length"`). Con `max_tokens=4000`
   responde completo. Ya está en el default de `consultar_via_alternativa`.
2. **La caché de IA falsea las mediciones.** `ia_api.CACHE_DIR` se lee **al
   importar el módulo**: poner `JOBPULSE_IA_CACHE` en el entorno *después* no
   desactiva la caché (la corrida "0,1 s" era 18/18 **reusando** la caché de
   la corrida real). Para medir de verdad hay que fijarlo **antes** del
   import.

---

### R7 · El equivalente es el CONOCIMIENTO del grado (decidido 2026-12-10) — **CERRADO (2026-12-11): NO se implementa el compendio**

El caso HPE (`workday-TnF-Manager-Systems---Software_1214477-2`) se firmó
**`no_bloqueo`** con este criterio: la frase

> «Bachelor's or Master's degree in Computer Science, Computer/Electronics
> Engineering, Information Systems, or equivalent»

**no** exige otro título: el «or equivalent» **abre vías alternativas que no
son un grado universitario**. Lo que se exige es el **CONOCIMIENTO que aporta
ese grado** —teórico vía certificaciones o práctico vía experiencia— y hay que
evaluarlo **en cada aviso** que ofrece la alternativa: la persona debe reunir
un **compendio de conocimientos comparable** al del grado.

Consecuencia ya aplicada por la regla: el requisito educativo queda
**`faltante`** (baja el ajuste, la vacante **no** se descarta). Es el mismo
efecto que R6, pero la justificación es otra: no es que el aviso nombre una
vía concreta, es que **el título no es la única forma de tener ese
conocimiento**.

**La pregunta de negocio que quedaba abierta se resolvió el 2026-12-11: NO se
construye un compendio de conocimientos por título.** El compendio por título
es el artefacto equivocado:

- **El título no determina el conocimiento**: dos títulos con el mismo nombre
  (universidades, años y énfasis distintos) tienen planes distintos, y el
  nombre no dice qué certificaciones ni experiencia tiene la persona.
- **El espacio es ilimitado**: título × institución × versión × énfasis; nunca
  se termina de curar.
- **La persona no necesita el grado completo**: necesita lo que **ese aviso**
  pide. El "compendio mínimo por empleo" **ya existe**: es la capa 2 de la
  regla C (`job_dominio`: la IA lee el aviso completo y devuelve los dominios
  con **cita literal**; 688/697 avisos clasificados).
- El título, como mucho, es un **prior** ("un Bachelor's en CS suele cubrir
  estos dominios"), no un veredicto: la suficiencia se decide con la
  **evidencia del perfil** (certificación / proyecto / años por dominio), que
  ya está en las capas 1-3 de la regla C.
- El **campo del título** (p. ej. el aviso pide business y el perfil tiene un
  diplomado en Electrónica) el motor **no lo modela**: lo cierra la **firma**
  de la 2ª persona. Ningún compendio elimina esa firma.

Consecuencias (vigentes):

- **No** hay un "valor global" del equivalente (misma decisión que la regla C,
  §6.3/§6.4 de `PLAN_MEJORAS.md`): se resuelve **dominio por dominio** y
  **aviso por aviso**, con evidencia literal.
- **No** se crea una tabla de compendio ni se curan planes de estudio. El
  disparador para reabrirlo es **medido**: un aviso donde el hueco educativo
  sea **la única diferencia** entre `aplicar`/`revisar` y `no_prioritario`;
  entonces se evalúa un mapa `título → dominios` (familia de título, no
  universidad), no una enciclopedia.
- La firma `no_bloqueo` **no** significa "cumple": el hueco educativo **sigue
  penalizando** el ajuste (queda `faltante`).
- La firma de HPE conserva su `criterio` original (menciona el compendio como
  pendiente). La decisión de hoy **no la modifica**: el veredicto
  `no_bloqueo` y su ancla al `text_hash` siguen vigentes.

### R7.1 — La nota de huecos críticos (2026-12-11, migración 035)

Cerrar el compendio **no deja a la persona sin información**: se añade una
**nota informativa** por aviso, combinando A + C. **No es el compendio** y no
reabre R7.

| Qué | Quién | Dónde |
|---|---|---|
| Dominios que pide el aviso | IA (capa 2, cita literal) | `job_dominio` |
| Dominios que cubre el perfil | Regla (alias + grupos + años) | `profile_fact_dominio` |
| Cuáles son **huecos** | **Regla** (`nota_huecos.calcular_huecos`) | — |
| Cómo se **explican** | IA, solo redacción con cita literal | `nota_huecos.py` |
| Dónde se guarda | Upsert por aviso | `job_nota_huecos` |

Reglas duras de la nota:

- **No es un veredicto**: no toca `job_match`, `viabilidad` ni el ranking
  ATS; no descarta ni promueve bandas.
- **Cómo se decide el hueco**: con **mínimo de años** en el aviso se comparan
  los años del perfil en ese dominio (directo o por grupo, como el motor);
  **sin mínimo**, basta con que el perfil tenga **alguna evidencia** en ese
  dominio (skill, certificación, proyecto) para considerarlo cubierto — el
  aviso pide el conocimiento, no una antigüedad.
- **Ancla doble**: `text_hash` del aviso + `perfil_hash` del contenido de
  `candidate_profile_facts`. Si cambia cualquiera, la nota es **obsoleta**.
- **Sin cita literal no se guarda** el ítem de la IA; el hueco sigue visible
  con la nota de respaldo de la regla.
- **Bajo demanda** (no un pase de 697 llamadas): la UI v2 la genera al pulsar
  un botón en el detalle de la vacante; `run_nota_huecos.py` es el equivalente
  de CLI/pruebas.
- El **hueco educativo** y su firma **no cambian** por generar la nota.

---

## 4. El escalón "estudiante avanzado" en el motor — **HECHO (migración 028, 2026-11-10)**

La escalera del motor ya tiene **cinco** escalones:

| orden | escalón | `nivel_escala.codigo` |
|---|---|---|
| 1 | bachillerato de secundaria | `secundaria` |
| 2 | diploma técnico (ciclo corto) | `tecnico` |
| 3 | estudiante avanzado (80 %+) | `estudiante_avanzado` |
| 4 | título universitario | `universitaria` |
| 5 | posgrado | `posgrado` |

Cómo lo aplica el motor (`matching.py`):

1. **El estado cuenta**: un hecho `pursuing` no confiere el título que estudia
   → su nivel **efectivo** lo dice la tabla de EE. UU. (§1.1), no una resta:
   - `educacion-universitaria` (bachelor) en curso → **3** (estudiante
     avanzado) **solo si documenta el 80 %+ de los créditos**; sin el dato no
     se puede afirmar (nivel `None`).
   - `educacion-tecnica` (associate) en curso → **1** (secundaria): no
     confiere el associate.
   - `educacion-posgrado` (master) en curso → **4** (universitario): el
     bachelor es el prerrequisito y está terminado.
   - `completed` conserva el nivel nominal.
2. **El aviso con "X % de completitud"** declara el escalón 3 (si pide 80 % o
   más) o el escalón 2 (si pide menos), nunca el 4
   (`nivel_efectivo_requisito` + `porcentaje_estudios_parciales`).
3. **Las vías académicas** ("or coursework/studies toward a university
   degree") declaran el escalón 3: están disponibles para el estudiante
   avanzado, no solo para el titulado.
4. **Un requisito de estudiante activo** ("currently pursuing a Bachelor's
   degree") sigue comparando el nivel **nominal** del programa que se cursa
   (`estado_educacion_en_curso`): pregunta qué se estudia, no si el título
   está terminado.
5. **Posgrado en curso** (nivel 5) confiere el **título universitario** (4):
   el bachelor es el requisito de entrada del programa, y no depende del
   avance.

### 4.1 El 80 % es un UMBRAL EXIGIDO, no supuesto (2026-11-10)

Decisión del usuario, coherente con la referencia de EE. UU.: cuando un
puesto pide "estudiante avanzado", **se da por hecho que la persona tiene la
mayor parte de la carrera finalizada: 80 % o más de los créditos**. El motor
lo **exige en las dos direcciones**:

| Lado | Regla | Implementación |
|---|---|---|
| **El aviso** | "X % completeness of a bachelor's degree program" con X ≥ 80 → escalón 3 (estudiante avanzado); con X < 80 → escalón 2 (por debajo del avanzado) | `porcentaje_estudios_parciales` + `nivel_efectivo_requisito` |
| **El perfil** | Un hecho `pursuing` de nivel universitario **solo** alcanza el escalón 3 si declara el 80 %+; sin ese dato **no** se da por hecho (nivel `None`) | `porcentaje_avance_fact` + `nivel_efectivo_fact` |

Dónde se registra el avance del perfil (`porcentaje_avance_fact`): en el
texto libre del hecho (`qualifier`, `notes` o `value_text`, p. ej. "80 % de
créditos completados") **o** en `numeric_value` con `unit` de porcentaje
(`80` + `%`). En la UI v2 el campo **"Nivel / calificador"** de un dato de
categoría *Educación* sirve para anotarlo; en la UI clásica el campo
equivalente es **"Campo"** (queda en `notes`).

Sin ese dato, un `pursuing` **no** alcanza el escalón 3 y el perfil queda
**no verificable** en esa dimensión (nunca se descarta por falta de
información). Es la traducción literal de "no se da por hecho": el motor no
afirma lo que el perfil no dice.

Migración de datos: `src/jobpulse_v15/migrations/028_estudiante_avanzado.sql`
(inserta el escalón 3 y corre universitario 3→4 y posgrado 4→5). Esquema
**28**.

**Medición obligatoria en copia (2026-11-10, 735 avisos)** — código anterior
vs migración 028, mismo corpus:

| Dimensión | Cambios |
|---|---|
| Paso 5 (`job_match`): estado, motivo, puntaje, cobertura | **0** |
| Paso 5: conteos internos | **1** aviso (Abbott): `faltantes` 8→9, `nc` 2→1 (el requisito del 80 % pasa de `no_confirmado` a `faltante`, que es lo correcto: el perfil no tiene el hecho "en curso") |
| Viabilidad: bandas | **1** aviso (Abbott): `no_prioritario` → `revisar`, mismo ajuste (27,5). Es el **tope duro** documentado: ≥1 requisito `required` faltante ⇒ banda máxima `revisar` |
| Vetos | **0** nuevos |

Los dos cambios caen en el **mismo caso abierto** (Abbott) y son
consecuencia directa de la regla, no un efecto colateral: el aviso pide el
escalón 3, el perfil solo alcanza el 2, y por eso el requisito queda
`faltante` (no bloqueante, porque el texto ofrece la vía "or other
technical/scientific experience"). El caso sigue **abierto** (`dudoso`)
porque falta el dato del perfil (§5.2).

**Medición del umbral del 80 % (2026-11-10, copia, 735 avisos)** — regla del
§4.1 (avance exigido en aviso y perfil) contra el corpus real:

| Dimensión | Cambios |
|---|---|
| Paso 5: estado, motivo, puntaje, cobertura, conteos | **0** |
| Viabilidad: banda, ajuste, veto | **0** |

**0 cambios**, y es lo esperado: el perfil **no tiene** ningún hecho
`pursuing` (sus 2 hechos educativos son `completed`), así que el umbral
nuevo no tiene sobre qué actuar; y el único aviso con avance parcial
(Abbott) ya pedía 80 % → escalón 3, igual que antes. La regla queda
**sin efecto sobre el corpus actual** y solo gobierna los casos futuros en
que se registre un `pursuing` (que es exactamente el caso abierto de
Abbott: si se registra con 80 %+ de créditos, el motor lo cierra como
*cumple*).

**Medición de la corrección de la §1.1 (2026-11-10, copia, 735 avisos)** —
el `nominal − 1` (que suponía "associate en curso" para un bachelor en curso)
sustituido por la tabla de EE. UU.:

| Dimensión | Cambios |
|---|---|
| Paso 5: estado, motivo, puntaje, cobertura, conteos | **0** |
| Viabilidad: banda, ajuste, veto | **0** |

**0 cambios** otra vez, por el mismo motivo: sin hechos `pursuing` en el
perfil, ningún nivel efectivo cambia. La diferencia es de **principio**: el
nivel de un estudiante en curso ya no se deduce de una resta, sino de lo que
la tabla dice que el programa presupone.

Plan original (histórico): escalón nuevo por migración de datos + medición
en copia antes de tocar la BD real (ver `docs/PLAN_MEJORAS.md` §6.2).

---

## 5. Los dos casos queabraron esta regla (2026-11-08)

| Caso | Aviso (cita literal) | Escalón que pide | Perfil | Veredicto firmado | Efecto |
|---|---|---|---|---|---|
| `workday-Credit---Collections-Specialist--2_R232432` (Sysco) | «Required Associate’s or bachelor’s degree in business, Finance, or a related field» | `associate` (2) + `bachelor` (3) | diplomado técnico (2) **en Electrónica** (el aviso pide business/Finance) | **`bloqueo_real`** | `descartada` (R5: el nivel se cumple, el campo no) |
| `workday-Production-Supervisor-I_31163511` (Abbott) | «80% completeness of a bachelor’s degree program from a four-year college or university» | estudiante avanzado (3) | diplomado técnico (2), sin hechos "en curso" | **`bloqueo_real`** (re-firmado el 2026-11-11) | `descartada`: la regla ya estaba decidida y el motor ya la aplicó (el requisito del 80 % quedó `faltante`); la firma solo cerraba el caso |

Las dos firmas están en `docs/PASO5_FIRMA_EDUCACION.json`, ancladas al sha256
del texto exacto que se leyó (si el aviso se re-raspa y su texto cambia, la
firma deja de aplicar y el caso vuelve a la hoja).

> **Convención de citas**: en el `criterio` de cada firma, lo que va entre
> comillas angulares `«...»` es **siempre una cita literal del aviso**. Los
> nombres de escalones o de reglas van entre comillas simples (`'...'`).
> `decision sign` lo comprueba al firmar (rechaza la firma y avisa) y
> `verificar_evidencia.py` lo comprueba al verificar.

### 5.1 Aplicación en la BD real (2026-11-08)

| paso | resultado |
|---|---|
| backup | `data/backups/pre_regla_educacion_20261108_213631.db` |
| `decision sign --dry-run` | 29 decisiones · **texto_igual 29** · texto_cambiado 0 |
| `decision sign` | 29 aplicadas (upsert: Sysco y Abbott **actualizan** su fila; el mismo texto firmado dos veces → manda la segunda firma) |
| `run_paso5.py` | corrida **`20261108_214123`** (735 avisos evaluados) |
| `generar_evidencia_paso5.py` | 1689 líneas · descartada 100 · no_confirmada 1 |
| `verificar_evidencia.py` | **TODO CUADRA: 140 verificaciones con frase LITERAL** (29/29 firmas: cita literal + efecto) |
| `generar_revision_pendientes.py` | **1 caso abierto** (Abbott) |
| `db check` | esquema **27** · `integrity_check` ok · **0 violaciones FK** |

**El único cambio de estado en los 735 avisos** (diff de la corrida anterior
`20261108_175932` contra la vigente `20261108_214123`):

```
workday-Credit---Collections-Specialist--2_R232432
   antes: revisar_a_mano / educacion_no_confirmada
   ahora: descartada     / titulo_universitario_requerido
```

Abbott (`workday-Production-Supervisor-I_31163511`) sigue **abierto** en
`revisar_a_mano / educacion_no_confirmada`: la regla ya está decidida, lo que
falta es el **dato** del perfil.

### 5.2 Qué haría falta para cerrar Abbott (RESUELTO el 2026-11-11)

El aviso pide «80% completeness of a bachelor's degree program» → el escalón
"estudiante avanzado" (= 80 %+ de los créditos, §4.1). Para que el perfil lo
alcanzaba hacía falta **un hecho educativo en el perfil**:

- `education_status = 'pursuing'`,
- `codigo_canonico` de la licenciatura **en curso** (hoy el perfil no tiene
  ninguno: sus 2 hechos educativos son `completed`),
- y el avance (**80 %+ de los créditos**) registrado en el `qualifier` (o en
  las `notes`) del hecho, o en `numeric_value` + `unit = '%'`.

Con ese hecho, el motor lo cerraba como **cumple** (escalón 3 = escalón que
pide el aviso). Sin él, el perfil solo llegaba al escalón "diploma técnico" y
correspondía firmarlo `bloqueo_real` (la escalera de la §1 lo dice: el escalón
"estudiante avanzado" está **por encima** del diploma técnico).

> Nota: el motor ya tiene el escalón "estudiante avanzado" (migración 028,
> 2026-11-10) **y exige el 80 %**: un `pursuing` en `educacion-universitaria`
> cuenta como escalón 3 **solo** si documenta el avance → ver §4, §4.1 y
> `docs/PLAN_MEJORAS.md` §6.2.

**Cómo se cerró (2026-11-11)**: el perfil registra el escalón 2 (diploma
técnico / associate, completo) y **ningún** hecho `pursuing` → **no alcanza**
el escalón 3. El motor ya lo había dicho: el requisito del 80 % quedó
`faltante`. La regla estaba decidida y aplicada, así que lo que faltaba era el
**veredicto de la segunda persona**, no un dato: se re-firmó como
`bloqueo_real` (criterio con la cita literal del aviso + la escalera) y Abbott
pasó a `descartada`. La firma queda **anclada al sha256 del texto**: si el
perfil registra más adelante esa licenciatura en curso con su avance, la firma
deja de aplicar y el caso vuelve a abrirse solo.

---

## 6. Fuentes (todas)

| # | Fuente | Tipo | Qué sustenta |
|---|---|---|---|
| 1 | U.S. Department of State — InfoUSA, *Structure of U.S. Education* — <https://usinfo.state.gov/infousa/education/overview/edlite-structure-us.html> (copia: <https://usinfo.org/enus/education/overview/edlite-structure-us1.html>) | Documental, pública | La escalera de la §1 (associate < bachelor's < master's < doctorate; "completion of each level is a prerequisite for the next") y el mapeo de la terminología de los avisos |
| 2 | UNESCO, **ISCED 2011**, nivel *"partial level completion"* | Normativa internacional | Un avance parcial (X %) **no confiere título**: el escalón "estudiante avanzado" está por debajo del título universitario (R2) |
| 3 | **CONESUP** (Consejo Superior de Educación Superior, Costa Rica) | Entidad acreditadora | Criterio de curación: solo una titulación de una entidad acreditada es título académico superior (§1) — *fuente documental no aportada; el criterio quedó como regla del usuario* |
| 4 | **Usuario (Giovanni Vargas)**, 2026-11-08 | Decisión de negocio | La escalera (§1), el criterio de acreditación (§1), R2 ("el estudiante avanzado no es igual a un titulado"), la referencia de EE. UU. y el veredicto `bloqueo_real` del caso Sysco |
| 5 | `src/jobpulse_v15/matching.py` (comentarios de `_PATRON_ESTUDIOS_PARCIALES` y `_VIA_ACADEMICA_NIVEL`) | Código del repo | El precedente interno: el avance parcial es un nivel, no una cualificación; las vías alternativas declaran su nivel |
| 6 | `docs/PLAN_MEJORAS.md` §5.7 | Bitácora del repo | La decisión de separar el firmante del autor de la regla (el sesgo) |

> **Pendiente de fuente**: si alguna vez se quiere una fuente documental del
> CONESUP (p. ej. el registro de instituciones acreditadas y el catálogo de
> títulos), se añade aquí y se cita en las firmas afectadas.
