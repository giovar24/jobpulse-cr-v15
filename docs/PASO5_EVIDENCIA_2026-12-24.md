# Paso 5 — Evidencia del bloqueante educativo (corrida `20261224_213613`)

> Documento GENERADO por `generar_evidencia_paso5.py` (no editado a mano).
> Todo el texto citado es **literal** de `jobs.requirements_raw` +
> `jobs.description_raw`. Regla: `descartada` solo si el TEXTO confirma un
> título universitario **obligatorio**, **sin negación y sin alternativa**;
> si el texto no lo confirma → `revisar_a_mano` (`educacion_no_confirmada`).

## 1. Criterio aplicado

- **La obligatoriedad la decide el TEXTO**, no solo `requirement_level`:
  si la cláusula exige el título ("Required Qualifications", "Minimum
  Qualifications", "Basic Qualifications", "must have", "degree or
  above", "Requisitos", "Job Requirements:", "Role Requirements",
  "Further requirements", "What you need to bring", "Education &
  Experience", "Formación:") bloquea aunque el extractor lo marque
  `ambiguous`/`inferred`. Si el texto solo lo prefiere ("Preferred") NO
  bloquea.
- **Negación** → no se descarta ("No university degree required.").
- **Alternativa** → no se descarta ("or equivalent experience", "Associate's
  or bachelor's degree", "or advanced university studies", "alternatively,
  3+ years of relevant professional experience").
- **Excepción**: "or equivalent field of study / discipline / degree" NO es
  una vía alternativa: sigue exigiendo un título universitario.
- **Alcance por grupo**: la negación, el suavizador y la obligatoriedad se
  aplican al **grupo** de títulos unidos por enumeración, no a la cláusula
  completa. Así "Bachelor's/University degree, Master's degree preferred"
  EXIGE el bachelor's (la coma corta el alcance del "preferred") pero
  "Bachelor's or Master's degree preferred" NO exige ninguno de los dos.
- **Estudiante activo** ("currently pursuing", "must be enrolled", "active
  university student") es un criterio DISTINTO del título completado →
  motivo `titulo_universitario_en_curso_requerido`.
- **Semántica de la AUSENCIA del fact `pursuing`** (decidida 2026-10-29):
  - el perfil registra hechos educativos y NINGUNO dice `pursuing` → se
    sabe que la persona NO está registrada como estudiante activo →
    **no cumple** → la vacante se descarta con el motivo
    `titulo_universitario_en_curso_requerido`;
  - el perfil NO registra NINGÚN hecho educativo → la dimensión educativa
    **no es verificable** → nunca se descarta por falta de información: la
    vacante va a `revisar_a_mano` con el motivo
    `educacion_no_verificable`.

### 1.1. Mecánicas GENERALES (decididas 2026-10-30)

Las reglas son **generales**: el nivel lo declara el TEXTO de la oferta y
el perfil se compara contra ese nivel. Nada depende de quién sea la
persona: si cambia el perfil (sus hechos educativos), cambian los
resultados sin tocar el código.

- **M1 — El nivel lo declara el TEXTO, no el código canónico.** La escalera
  es general (tipo ISCED): 1 secundaria · 2 superior de ciclo corto ·
  3 universitario · 4 posgrado. El ancla es la evidencia literal del
  requisito (`job_requirements.evidence`) y gana la frase más larga que
  cubre al término: "Two year college degree" → 2 (aunque dentro diga
  "college degree"), "Bachelor's degree" → 3, "Master's degree" → 4,
  "Associate's degree" → 2, "High School Diploma" → 1. Un aviso del
  extranjero se lee con SU vocabulario (no hay equivalencias por país).
- **M2 — Una vía alternativa ACADÉMICA está o no DISPONIBLE** para el
  perfil: se compara el nivel que declara la vía con el nivel de estudios
  del perfil. "or advanced university studies" → posgrado (4);
  "or advanced/university coursework" → universitario (3);
  "or technical degree" / "or associate's degree" → ciclo corto (2).
  Si hay una vía disponible → no bloquea; si TODAS las vías son de nivel
  superior al del perfil → la vía no rescata y el título principal sigue
  exigiéndose → `descartada`. Las vías por **experiencia** ("or
  equivalent experience") NO son evaluables → nunca confirman un
  descarte (conservador).
- **M3 — Estudios universitarios PARCIALES** ("80% completeness of a
  bachelor's degree program") = nivel 3 **sin título**: lo cumplen el
  título universitario o los estudios universitarios en curso. Un
  porcentaje de completitud no confiere título (ISCED 2011:
  "partial level completion" es subcategoría de nivel, no cualificación).
- **M4 — Sin lógica por país:** el perfil y las vacantes se comparan en la
  misma escalera; el nivel vive en `candidate_profile_facts` + `concepto`
  (datos), nunca en el código.

**Fuentes de las 3 decisiones de negocio** (generales, no de Costa Rica):

1. `"or advanced university studies"` (posgrado) solo desbloquea a quien
   tiene estudios universitarios: ISCED 2011/OECD — los programas de
   posgrado *require at least two years at ISCED level 6 prior to
   entrance (although most require a four-year Bachelor's degree)*; la
   UCR/SEP exige títulos previos para admitir en posgrado.
2. `"two year college degree"` / `"associate degree"` = nivel 2: ISCED
   2011/OECD — *Programmes classified at ISCED level 5 may be referred to
   in many ways: higher technical education, community college education,
   technician or advanced/higher vocational training, **associate degree**,
   bac+2*; el bachelor es el nivel 6.
3. `"X % de un bachelor's degree program"` = estudios parciales: ISCED
   2011 — *individual credits awarded for successful completion of
   individual courses are not considered as qualifications*.

## 2. Trazabilidad de corridas (`job_match`)

```
corrida          filas  valida=1
20261203_154519  697    0
20261203_183906  697    0
20261205_085503  697    0
20261205_151141  697    0
20261206_091519  697    0
20261208_113924  697    0
20261210_220813  697    0
20261210_230315  697    0
20261213_100334  1072   0
20261213_110428  1072   0
20261214_151815  1149   0
20261214_151849  1149   0
20261221_121149  1152   0
20261224_212402  1398   0
20261224_213613  1398   1398
```

## 3. Conteo por estado y motivo (corrida vigente `20261224_213613`)

```
calificada             | cumple_umbral                          | 96
datos_insuficientes    | cobertura_insuficiente                 | 125
datos_insuficientes    | educacion_no_cumple                    | 9
datos_insuficientes    | skill_faltante                         | 35
descartada             | titulo_universitario_en_curso_requerido | 15
descartada             | titulo_universitario_requerido         | 64
fuera_de_area          | fuera_de_area_del_perfil               | 726
revisar_a_mano         | educacion_no_confirmada                | 1
revisar_a_mano         | educacion_no_cumple                    | 89
revisar_a_mano         | idioma_no_comparable                   | 2
revisar_a_mano         | skill_faltante                         | 176
sin_requisitos         | sin_requisitos_mapeados                | 60
```

## 4. Las 79 `descartada` — evidencia literal

### 1. `ane-123574` — Optometrista para El Roble de Puntarenas

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura (Requerido).

> Nivel académico: Licenciatura (Requerido).
>
> contexto: ...ptometristas.. Habilidades importantes a tener en cuenta: Adaptabilidad, Comunicación asertiva, Gestión de los recursos, Orientación a la calidad, Profesionalismo, Trabajo en equipo. Nivel académico: Licenciatura (Requerido). Experiencia laboral: De 2 a menos de 5 años (Requerido) 1 | El pago es semanal | Ocupación: Optometrista | Horario: Tiempo completo (Jornada diurna) | Tipo de contratación: Cualquiera...

### 2. `ane-123591` — Médico Especialista en Ginecología y Obstetricia

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos académicos y profesionales -Licenciatura en Medicina y especialidad en Ginecología y Obstetricia.
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura.

> Requisitos académicos y profesionales -Licenciatura en Medicina y especialidad en Ginecología y Obstetricia.
>
> contexto: ...Requisitos académicos y profesionales -Licenciatura en Medicina y especialidad en Ginecología y Obstetricia. -Contar con carnet vigente del Colegio de Médicos y Cirujanos. -Interés genuino en desarrollarse y adquirir conocimientos en el área de Medici...

### 3. `ane-123678` — Concurso Mixto N°286-2026 Coordinación de Diseño del Censo Nacional de Población y Vivienda

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Licenciatura en Estadística (entre sus atinencias Maestría en Demografía), Sociología o Economía y sus atinencias.
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura (Requerido).

> Nivel académico: Licenciatura (Requerido).
>
> contexto: ...Licenciatura en Estadística (entre sus atinencias Maestría en Demografía), Sociología o Economía y sus atinencias. Paquetes de cómputo (Windows, Word, Excel, Power Point. Project Management, y otros).Cursos varia...

### 4. `ane-124078` — Profesional en Psicología con especialidad en atención en violencia de género

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > • Licenciatura en Psicología.
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura (Requerido).

> Nivel académico: Licenciatura (Requerido).
>
> contexto: ...• Licenciatura en Psicología. • Incorporación al Colegio Profesional de Psicólogos de Costa Rica. • Estar al día con las obligaciones colegiales. • De 5 a 10 años de incorporación profesional. • Tres años (mínimo)...

### 5. `ane-124086` — Pedimentador/a Tramitador/a Aduanero/a

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachiller universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato Universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Formación académica Bachillerato Universitario en Aduanas, Comercio Internacional, Logística o carreras afines.

> Nivel académico: Bachiller universitario (Requerido).
>
> contexto: ...Autonomía, Comunicación asertiva, Desarrollo de relaciones, Disposición, Enfoque a resultados, Gestión de los recursos, Orientación a la calidad, Profesionalismo, Trabajo en equipo. Nivel académico: Bachiller universitario (Requerido). Experiencia laboral: De 1 a menos de 2 años (Requerido). Estudio técnico: Técnico universitario (Requerido) • Revisión y validación documental: Analizar y verificar la consistencia técni...

### 6. `ane-124154` — Coordinador del Proceso de Atención al Turista

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Grado universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Grado universitario'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > • Grado universitario superior al mínimo requerido (Bachillerato o Licenciatura Universitaria en Turismo, Gestión Ambiental o afines) • Credencial vigente de Guía de Turismo del ICT (Local, General o Naturaleza) • Cursos adicionales comprobados en calidad turística, interpretación ambiental, liderazgo o análisis de datos (Excel) • Experiencia adicional comprobada en atención turística u operación de visitación • Experiencia específica comprobada en supervisión o coordinación directa de equipos de trabajo • Dominio del idioma inglés verificado mediante certificación o prueba oral/escrita: Nivel B2 o Nivel C1/C2 superior • Deseable manejo funcional comprobado de un tercer idioma de relevancia turística.

> Grado universitario superior al mínimo requerido (Bachillerato o Licenciatura Universitaria en Turismo, Gestión Ambiental o afines)
>
> contexto: ...• Grado universitario superior al mínimo requerido (Bachillerato o Licenciatura Universitaria en Turismo, Gestión Ambiental o afines) • Credencial vigente de Guía de Turismo del ICT (Local, General o Naturaleza) • Cursos...

### 7. `ane-124164` — Persona Profesional Experta 1 Unidad de Atención en Violencia Central Oriente

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > • Licenciatura en una carrera atinente con la especialidad del puesto.
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura (Requerido).

> Nivel académico: Licenciatura (Requerido).
>
> contexto: ...• Licenciatura en una carrera atinente con la especialidad del puesto. • Dos años de experiencia en labores profesionales relacionadas con la clase de puesto, cargo o su formación profesional. • Incorporado(a) al c...

### 8. `ane-124195` — IMAS- Profesional en Derecho Tributario

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Licenciatura en Derecho, preferiblemente con especialidad en Derecho Tributario.
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura (Requerido).

> Nivel académico: Licenciatura (Requerido).
>
> contexto: ...Licenciatura en Derecho, preferiblemente con especialidad en Derecho Tributario. Dos años experiencia en labores profesionales relacionadas con el puesto, con la especialidad de éste o bien con su formación profe...

### 9. `ane-124240` — Contador Privado

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura (Requerido).

> Nivel académico: Licenciatura (Requerido).
>
> contexto: ...sarrollo de relaciones, Disposición, Enfoque a resultados, Gestión de los recursos, Liderazgo, Orientación a la calidad, Profesionalismo, Resolución de conflictos, Trabajo en equipo. Nivel académico: Licenciatura (Requerido). Experiencia laboral: De 2 a menos de 5 años Contabilidades diversas | Salario Mínimo Ministerio de Trabajo | Ocupación: Contador privado | Horario: Otro (Jornada diurna) | Tipo de contra...

### 10. `ane-124766` — GERENTE DE OPERACIONES

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura (Requerido).

> Nivel académico: Licenciatura (Requerido).
>
> contexto: ...sarrollo de relaciones, Disposición, Enfoque a resultados, Gestión de los recursos, Liderazgo, Orientación a la calidad, Profesionalismo, Resolución de conflictos, Trabajo en equipo. Nivel académico: Licenciatura (Requerido). Experiencia laboral: 10 años y más (Requerido). Estudio técnico: Técnico universitario (Requerido) Amplia experiencia y demostrable en el puesto, mínimo 10 años. Conocimiento en retail y...

### 11. `ane-124771` — Profesional “Gestor o gestora de Proyecto Plan Regulador”.

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Licenciatura universitaria: en Arquitectura, Ingeniería (Civil, Topográfica o afín), Geografía, Planificación, Urbanismo, Diseño Urbano, Ciencias Sociales y Económicas, Derecho urbano o municipal, ingenierías ambientales, administración pública o de proyectos, Ordenamiento Territorial o carrera afín al objeto del puesto.
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura (Requerido).

> Nivel académico: Licenciatura (Requerido).
>
> contexto: ...Licenciatura universitaria: en Arquitectura, Ingeniería (Civil, Topográfica o afín), Geografía, Planificación, Urbanismo, Diseño Urbano, Ciencias Sociales y Económicas, Derecho urbano o municipal, ingenierías amb...

### 12. `cinde-4888` — IT Software Developer II

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Formación: Bachillerato universitario completo.
  - `value_text="Bachelor's degree"` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > What We're Looking For Required Qualifications Bachelor's degree in Computer Science, Software Engineering, Information Technology, or a related field, or equivalent practical experience.

> Formación: Bachillerato universitario completo.
>
> contexto: ...Categoría: Desarrollo Web. Nivel: Profesional. Experiencia: de 3 a 5 años. Formación: Bachillerato universitario completo. Idiomas: Inglés-B2. Modalidad: 100% virtual Software Engineer – Platform Automation & Integrations Location: San José, Costa Rica (Hybrid) About the Role We are looking for a highly motivat...

### 13. `cinde-4889` — IT Systems Engineer II

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education: Bachelor’s degree in Computer Science, Information Technology, or a related field.
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Formación: Bachillerato universitario completo.

> Formación: Bachillerato universitario completo.
>
> contexto: ...Categoría: Soporte Técnico. Nivel: Profesional. Experiencia: de 3 a 5 años. Formación: Bachillerato universitario completo. Idiomas: Inglés-B2. Modalidad: 100% virtual IT SYSTEMS ENGINEER II JOB DESCRIPTION – APPSTERS World Fuel is a global energy management and solutions provider delivering fuel, logistics, and...

### 14. `cinde-4890` — Cloud Engineer III

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Formación: Bachillerato universitario completo.

> Formación: Bachillerato universitario completo.
>
> contexto: ...Categoría: Soporte Técnico. Nivel: Profesional Sr.. Experiencia: de 5 a 8 años. Formación: Bachillerato universitario completo. Idiomas: Inglés-B2. Modalidad: 100% virtual AWS FinOps Engineer III Job Description At World Fuel Services, our employees are key to our global success. We are industry leaders because of t...

### 15. `cinde-4896` — Lead Data Engineer

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Formación: Bachillerato universitario incompleto.

> Formación: Bachillerato universitario incompleto.
>
> contexto: ...Categoría: Informática / Sistemas. Nivel: Profesional. Experiencia: de 3 a 5 años. Formación: Bachillerato universitario incompleto. Idiomas: Inglés-B2. Modalidad: Híbrido. Vacantes: 3 We are looking for a Lead Data Engineer who will be responsible for defining data engineering standards, building reusable patterns, me...

### 16. `cinde-4897` — Full Stack Lead Engineer

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Formación: Bachillerato universitario incompleto.

> Formación: Bachillerato universitario incompleto.
>
> contexto: ...Categoría: Informática / Sistemas. Nivel: Profesional. Experiencia: de 3 a 5 años. Formación: Bachillerato universitario incompleto. Idiomas: Inglés-B2. Modalidad: Híbrido. Vacantes: 5 We are seeking an experienced Full Stack Lead Engineer to drive engineering excellence, mentor technical talent, and support the delive...

### 17. `cinde-4898` — Lead Software Engineer

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Formación: Licenciatura.

> Formación: Licenciatura.
>
> contexto: ...Categoría: Diseño de Software. Nivel: Supervisores/Líderes de Equipo. Experiencia: de 5 a 8 años. Formación: Licenciatura. Idiomas: Inglés-C1;Español-C2. Modalidad: Híbrido We are looking for an experienced Lead Software Engineer / Chapter Lead who combines strong hands-on technical expertise with engineering leadership...

### 18. `elempleo-880121` — Jefe de servicio técnico

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos del Puesto Educación: Bachillerato universitario en Ingeniería Industrial, Electromecánica, Mecánica o Eléctrica.

> Requisitos del Puesto Educación: Bachillerato universitario en Ingeniería Industrial, Electromecánica, Mecánica o Eléctrica.
>
> contexto: ...tiempos de atención y satisfacción del cliente. Elaborar y supervisar informes de gestión, órdenes de trabajo y registros operativos en los sistemas correspondientes. Requisitos del Puesto Educación: Bachillerato universitario en Ingeniería Industrial, Electromecánica, Mecánica o Eléctrica. Conocimientos técnicos: Conocimientos en sistemas de refrigeración, eléctricos, mecánicos y electromecánicos. Interpretación de planos...

### 19. `elempleo-880871` — Contador (a) 2

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > ?Revisar y analizar las cuentas contables correspondientes a impuestos y sus auxiliares, así como las obligaciones tributarias establecidas por el Ministerio de Hacienda Requisitos: Licenciatura en Contaduría o carrera afín.

> ?Revisar y analizar las cuentas contables correspondientes a impuestos y sus auxiliares, así como las obligaciones tributarias establecidas por el Ministerio de Hacienda Requisitos: Licenciatura en Contaduría o carrera afín.
>
> contexto: ...ones respectivas. ?Revisar y analizar las cuentas contables correspondientes a impuestos y sus auxiliares, así como las obligaciones tributarias establecidas por el Ministerio de Hacienda Requisitos: Licenciatura en Contaduría o carrera afín. Incorporado al Colegio de Contadores Privados. Mínimo 3 años de experiencia en el área respectiva. Dominio de las NIC y NIIF e impuestos. Actualización en Normativa Cont...

### 20. `elempleo-880912` — Facilities  specialist ii

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requirements: Education: Bachelor's degree in business administration, Industrial Engineering or related field.

> Requirements: Education: Bachelor's degree in business administration, Industrial Engineering or related field.
>
> contexto: ...canico; electromecanico; mantenimiento industrial; CAPA; aire comprimido On-site Position, La Lima Free Zone Park, Cartago. Permanent Contract – Administrative Work Schedule. Requirements: Education: Bachelor's degree in business administration, Industrial Engineering or related field. Experience: 5 years of experience in general services coordination, facilities management, or similar roles, preferably in...

### 21. `elempleo-880933` — Analista de exportación e importación

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Modalidad de trabajo: Presencial (Cartago) | Jornada: Tiempo completo | Nivel educativo requerido: Licenciatura.

> Modalidad de trabajo: Presencial (Cartago) | Jornada: Tiempo completo | Nivel educativo requerido: Licenciatura.
>
> contexto: ...Administración de Empresas Modalidad de trabajo: Presencial (Cartago) | Jornada: Tiempo completo | Nivel educativo requerido: Licenciatura. Descripción General Empresa reconocida busca un profesional altamente motivado y organizado para unirse a nuestro equipo en un papel clave relacionado con la gestión de exportaciones e importaciones...

### 22. `elempleo-881103` — Contador junior | inventarios

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato Universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato Universitario'` · `requirement_level='inferred'` · `education_status='completed'`
    - evidencia literal del requisito: > Requisitos Formación académica: Técnico Medio en Contabilidad o Bachillerato Universitario en Contaduría, finalizado o avanzado.

> Requisitos Formación académica: Técnico Medio en Contabilidad o Bachillerato Universitario en Contaduría, finalizado o avanzado.
>
> contexto: ...Analizar inconsistencias contables y gestionar su resolución. Dar seguimiento a procesos de consignación y movimientos de mercadería. ? Requisitos Formación académica: Técnico Medio en Contabilidad o Bachillerato Universitario en Contaduría, finalizado o avanzado. Experiencia: Mínimo 2 años en contabilidad general, preferiblemente con experiencia en inventarios. Conocimiento de NIIF, especialmente NIC 2 (Inventarios). Mane...

### 23. `elempleo-881107` — Supervisor (a) logístico temporal

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos: Bachillerato universitario en Ingeniería Industrial o en Ingeniería en Producción Industrial o en Ingeniería en Procesos o en Administración de Empresas o Administración de Negocios o alguna otra carrera a fin al puesto desempeñado.

> Requisitos: Bachillerato universitario en Ingeniería Industrial o en Ingeniería en Producción Industrial o en Ingeniería en Procesos o en Administración de Empresas o Administración de Negocios o alguna otra carrera a fin al puesto desempeñado.
>
> contexto: ...upervisar los procesos o las funciones del personal en el proceso correspondiente dentro de la Gerencia Logística, para el cumplimiento de los indicadores establecidos y alcance de metas. Requisitos: Bachillerato universitario en Ingeniería Industrial o en Ingeniería en Producción Industrial o en Ingeniería en Procesos o en Administración de Empresas o Administración de Negocios o alguna otra carrera a fin al puesto desemp...

### 24. `elempleo-881144` — Gestor(a) de procesos

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos Indispensables: Título de Bachillerato universitario en Ingeniería Industrial.

> Requisitos Indispensables: Título de Bachillerato universitario en Ingeniería Industrial.
>
> contexto: ...Otros programas educativos Misión del Puesto: Ejecutar labores de Ingeniería y Mejoramiento de Procesos. Requisitos Indispensables: Título de Bachillerato universitario en Ingeniería Industrial. Conocimiento Intermedio en la aplicación de paquetes office Dominio básico del paquete Power BI y Power Apps. Certificación Green Belt. Disponibilidad para realizar giras en...

### 25. `elempleo-881163` — Asesor de admisiones-uam

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato Universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato Universitario'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos: - Estudiante avanzado de Bachillerato Universitario en administración, publicidad, Ingeniería industrial o carrera afín.

> Requisitos: - Estudiante avanzado de Bachillerato Universitario en administración, publicidad, Ingeniería industrial o carrera afín.
>
> contexto: ...eras y servicios de la Universidad, además de realizar proceso de matrícula y gestión de base de datos, asegurando el cumplimiento de políticas y metas definidas. Requisitos: - Estudiante avanzado de Bachillerato Universitario en administración, publicidad, Ingeniería industrial o carrera afín. - 1 año de experiencia en puestos relacionados a ventas. - Conocimiento de uso de herramientas ofimáticas (Word, Excel, entre otra...

### 26. `harvie-4463` — Líder de Iniciativas Comerciales de Repuestos Automotrices

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos Indispensables: Licenciatura en Administración de Empresas o Ingeniería Industrial.

> Requisitos Indispensables: Licenciatura en Administración de Empresas o Ingeniería Industrial.
>
> contexto: ...iniciativas Impulsar la mejora continua de los procesos comerciales del negocio de repuestos, promoviendo mejores prácticas, innovación y el uso de herramientas analíticas. Requisitos Indispensables: Licenciatura en Administración de Empresas o Ingeniería Industrial. Conocimiento certificado en SQL, VBA y Power BI. Nivel de inglés 85% . Experiencia: Al menos 2 años en áreas comerciales. Al menos 2 años en neg...

### 27. `harvie-6147` — Product Manager Digital

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato Universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato Universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos indispensables: Bachillerato Universitario en Contaduría Pública, Finanzas, Administración de Empresas, Administración de Proyectos, Ingenierías, Logística, o áreas afines.

> Requisitos indispensables: Bachillerato Universitario en Contaduría Pública, Finanzas, Administración de Empresas, Administración de Proyectos, Ingenierías, Logística, o áreas afines.
>
> contexto: ...mejora del ERP: Liderar la planificación, ejecución y adopción de nuevas capacidades del ERP, coordinando implementadores, socios tecnológicos y usuarios clave (key users). Requisitos indispensables: Bachillerato Universitario en Contaduría Pública, Finanzas, Administración de Empresas, Administración de Proyectos, Ingenierías, Logística, o áreas afines. Se valorará formación complementaria en finanzas, contabilidad, caden...

### 28. `harvie-6508` — Analista Operativo de Carrocería

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos indispensables: Licenciatura en Ingeniería Industrial, Administración de Empresas, Contaduría o carreras afines Conocimientos avanzados de Excel y manejo de Bases de Datos, Power BI.

> Requisitos indispensables: Licenciatura en Ingeniería Industrial, Administración de Empresas, Contaduría o carreras afines Conocimientos avanzados de Excel y manejo de Bases de Datos, Power BI.
>
> contexto: ...ientales significativos pertinentes a su área de trabajo, implementando los ajustes, mejoras y disposiciones según corresponda. Ejecutar otras funciones propias del puesto. Requisitos indispensables: Licenciatura en Ingeniería Industrial, Administración de Empresas, Contaduría o carreras afines Conocimientos avanzados de Excel y manejo de Bases de Datos, Power BI. Con buenas bases sobre procesos analíticos y...

### 29. `indeed-7d351fab6528182c` — Senior Technical Support Engineer

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=False · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Mentors and guides junior technical support engineers May lead smaller projects or project teams Your background: This role requires mid to senior-level related professional experience in and may require a Bachelor’s or Master’s degree in Computer Science or related fields Expected to be the go-to person for day-to-day tasks and questions within and outside specialty, acting as a general knowledge resource for peers.

> ...s and guides junior technical support engineers May lead smaller projects or project teams Your background: This role requires mid to senior-level related professional experience in and may require a Bachelor’s or Master’s degree in Computer Science or related fields Expected to be the go-to person for day-to-day tasks and questions within and outside specialty, acting as a general knowledge resou...
>
> contexto: ...s and guides junior technical support engineers May lead smaller projects or project teams Your background: This role requires mid to senior-level related professional experience in and may require a Bachelor’s or Master’s degree in Computer Science or related fields Expected to be the go-to person for day-to-day tasks and questions within and outside specialty, acting as a general knowledge resource for pe...

### 30. `indeed-7f4bafc5935d6bc8` — DS SPECIALIST - (Desarrollador Bases de datos SQL Server) CR

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Formación: Bachillerato universitario en Ingeniería en Informática, computación o carrera afín.

> Formación: Bachillerato universitario en Ingeniería en Informática, computación o carrera afín.
>
> contexto: ...utando respaldos y recuperaciones, gestionando seguridad y permisos, atendiendo incidentes de producción y participando en ceremonias ágiles del equipo. Experiencia: 3 años de experiencia. Formación: Bachillerato universitario en Ingeniería en Informática, computación o carrera afín. **Los colaboradores que hayan completado exitosamente una academia técnica alineada al puesto, los requisitos técnicos serán considerados des...

### 31. `indeed-9035c57a295e42ee` — Technical Support Specialist

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Strong written & verbal communication skills You will be very tech-savvy and able to pick up new tools very quickly Willing to proactively self-learn about technology and work autonomously in a fast-paced, entrepreneurial environment You have demonstrated experience with troubleshooting methodologies and implementing them in your workflow Great customer service skills;

> ...a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Stro...
>
> contexto: ...es About You You must have 1-2 years of experience working in a similar role within a SaaS or POS payments business Must be a fluent C1 English speaker Formal IT qualifications; a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Strong writte...

### 32. `indeed-cb48f74088f3fa2a` — Administrador de Base de Datos

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato Universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato Universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos: Bachillerato Universitario en informática, ingeniería de sistemas, computación o en una carrera afín con el cargo.

> Requisitos: Bachillerato Universitario en informática, ingeniería de sistemas, computación o en una carrera afín con el cargo.
>
> contexto: ...fesionales relacionadas con la creación, administración, mantenimiento, control, disponibilidad y mejora continua de las bases de datos de la cooperativa, brindando soporte especializado. Requisitos: Bachillerato Universitario en informática, ingeniería de sistemas, computación o en una carrera afín con el cargo. Preferiblemente con formación comprobable en administración de bases de datos, respaldo y restauración, monitor...

### 33. `indeed-e7a20a0e5be75295` — Technical Support Supervisor

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications: Bachelor's degree required;

> Qualifications: Bachelor's degree required
>
> contexto: ...ties, and company objectives when making decisions. Lead with integrity and reinforce Lutron’s values, quality standards, commitment to customers, and focus on continuous improvement. Qualifications: Bachelor's degree required; preferred area of study in Business or a technical field Minimum 10 years of work experience in a customer-facing or similar role that includes 3 years of experience in a supervisor/...

### 34. `linkedin-4466641083` — Product Support Engineer (Teradyne, Costa Rica)

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Minimum Job Requirements Bachelor’s degree in electrical/computer engineering OR related field.

> Minimum Job Requirements Bachelor’s degree in electrical/computer engineering OR related field.
>
> contexto: ...passion for excellence and customer success. If you are ready to take on this exciting opportunity, take a closer look at the qualifications and skills required for the role. Minimum Job Requirements Bachelor’s degree in electrical/computer engineering OR related field. English Proficiency. 3 years of relevant industry experience in: Technical areas including Power, Embedded, and Networking. Computer skills...

### 35. `linkedin-4474290121` — IT Support Technician II

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Job Qualifications Minimum Qualifications Bachelor's degree in Computer Science, Engineering, Social Science, Education, Business, Health Care or related field OR Minimum three (3) years of IT experience in a support or operations environment.

> Job Qualifications Minimum Qualifications Bachelor's degree in Computer Science, Engineering, Social Science, Education, Business, Health Care or related field OR Minimum three (3) years of IT experience in a support or operations environment.
>
> contexto: ...ge repository for routine and moderately complex technical support. Supports the execution of disaster recovery and business continuity processes and events. Job Qualifications Minimum Qualifications Bachelor's degree in Computer Science, Engineering, Social Science, Education, Business, Health Care or related field OR Minimum three (3) years of IT experience in a support or operations environment. Preferre...

### 36. `linkedin-4488678636` — Customer Support Representative, LATAM

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requirements A Bachelor's degree 2+ years of demonstrable experience in customer support roles, ideally supporting users of a digital platform.

> Requirements A Bachelor's degree 2+ years of demonstrable experience in customer support roles, ideally supporting users of a digital platform.
>
> contexto: ...customer interactions, process customer accounts and file documents. Take the extra mile to engage customers. Perform other specific duties or assignments as directed by Team Manager. Requirements A Bachelor's degree 2+ years of demonstrable experience in customer support roles, ideally supporting users of a digital platform. Proficient with ticketing tools ( Zendesk, Jira, Salesforce). Excellent communica...

### 37. `linkedin-4492783287` — Technical Support Specialist

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Strong written & verbal communication skills You will be very tech-savvy and able to pick up new tools very quickly Willing to proactively self-learn about technology and work autonomously in a fast-paced, entrepreneurial environment You have demonstrated experience with troubleshooting methodologies and implementing them in your workflow Great customer service skills;

> ...a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Stro...
>
> contexto: ...es About You You must have 1-2 years of experience working in a similar role within a SaaS or POS payments business Must be a fluent C1 English speaker Formal IT qualifications; a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Strong writte...

### 38. `linkedin-4499875750` — L3 Support

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications Bachelor’s degree in computer science or related field Familiar with Linux: command line, standard file editing/searching/manipulation, shell scripting, etc.

> Qualifications Bachelor’s degree in computer science or related field Familiar with Linux: command line, standard file editing/searching/manipulation, shell scripting, etc.
>
> contexto: ...Troubleshooting trading and market data production issues. Recommending and implementing infrastructure improvements. Ability to multitask and troubleshoot L3 Support during NY hours. Qualifications Bachelor’s degree in computer science or related field Familiar with Linux: command line, standard file editing/searching/manipulation, shell scripting, etc. Working knowledge of relational databases and SQL: u...

### 39. `linkedin-4502262606` — Senior Associate, Support Engineer

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications High Priority: Bachelor's degree in Systems Engineering, Computer Engineering, Software Engineering, Computer Science, Information Technology, or related fields.

> Qualifications High Priority: Bachelor's degree in Systems Engineering, Computer Engineering, Software Engineering, Computer Science, Information Technology, or related fields.
>
> contexto: ...Architecture and Mentoring: Design improvements in reliability and scalability. Define standards, document decisions, and guide senior engineers through complex changes. Qualifications High Priority: Bachelor's degree in Systems Engineering, Computer Engineering, Software Engineering, Computer Science, Information Technology, or related fields. B2+ English Level or higher. SQL / SQL Server: Advanced SQL que...

### 40. `linkedin-4504196101` — DCS Support Engineer

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > For This Role, You Will Need: Bachelor's degree in engineering, including Mechanical, Electrical, Electromechanical, Mechatronics, Chemical Engineering, or a related field.

> For This Role, You Will Need: Bachelor's degree in engineering, including Mechanical, Electrical, Electromechanical, Mechatronics, Chemical Engineering, or a related field.
>
> contexto: ...get work done. You provide timely and helpful information to individuals across the organization. You take personal responsibility for decisions, actions, and failures. For This Role, You Will Need: Bachelor's degree in engineering, including Mechanical, Electrical, Electromechanical, Mechatronics, Chemical Engineering, or a related field. The position requires an advanced level of English B2+ (additional...

### 41. `linkedin-4505120211` — Senior Technical Support Engineer

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=False · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Mentors and guides junior technical support engineers May lead smaller projects or project teams Your Background This role requires mid to senior-level related professional experience in and may require a Bachelor’s or Master’s degree in Computer Science or related fields Expected to be the go-to person for day-to-day tasks and questions within and outside specialty, acting as a general knowledge resource for peers.

> ...rs and guides junior technical support engineers May lead smaller projects or project teams Your Background This role requires mid to senior-level related professional experience in and may require a Bachelor’s or Master’s degree in Computer Science or related fields Expected to be the go-to person for day-to-day tasks and questions within and outside specialty, acting as a general knowledge resou...
>
> contexto: ...rs and guides junior technical support engineers May lead smaller projects or project teams Your Background This role requires mid to senior-level related professional experience in and may require a Bachelor’s or Master’s degree in Computer Science or related fields Expected to be the go-to person for day-to-day tasks and questions within and outside specialty, acting as a general knowledge resource for pe...

### 42. `recruitee-primeworks-2683696` — Hospitality/Hotel Sales Representative

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor degree'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Bachelor degree Previous experience in hospitality or hotel-related sales is required.

> Bachelor degree Previous experience in hospitality or hotel-related sales is required.
>
> contexto: ...service and meet client expectations. Maintain accurate customer records and follow up on sales opportunities. Identify opportunities to improve the customer experience and increase client retention. Bachelor degree Previous experience in hospitality or hotel-related sales is required. Proven experience in customer support or customer service. Fluent English (spoken and written). Strong communication, int...

### 43. `recruitee-transperfect-2794764` — Freelance Full-Time English into Simplified Chinese (China) CTD Module Language Lead

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'college degree'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Have 2 years of professional translation experience plus a college degree;
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Have 5 years of professional translation experience without a college degree;
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > 2 years of translation experience and a college degree;
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > 5 years of translation experience and no college degree;

> 2 years of translation experience and a college degree
>
> contexto: ...in Translation, Linguistics, Language Studies, or an equivalent program with significant translation training from a recognized university; Have 2 years of professional translation experience plus a college degree; Have 5 years of professional translation experience without a college degree; OR Possess a translation competence certificate issued by an appropriate government authority. Preferred Experience Acad...

### 44. `recruitee-transperfect-2815962` — Freelance English into Traditional Chinese (Taiwan) Investment Banking Translator

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'college degree'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > 2 years of translation experience and a college degree;
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > 5 years of translation experience and no college degree;

> 2 years of translation experience and a college degree
>
> contexto: ...on, Linguistics, or Language Studies or an equivalent degree that includes significant translation training, from a recognized institution of higher education; 2 years of translation experience and a college degree; 5 years of translation experience and no college degree; or A certificate of competence in translation awarded by an appropriate government body....

### 45. `recruitee-transperfect-2815963` — Freelance Traditional Chinese (Taiwan) into English Investment Banking Translator

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'college degree'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > 2 years of translation experience and a college degree;
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > 5 years of translation experience and no college degree;

> 2 years of translation experience and a college degree
>
> contexto: ...on, Linguistics, or Language Studies or an equivalent degree that includes significant translation training, from a recognized institution of higher education; 2 years of translation experience and a college degree; 5 years of translation experience and no college degree; or A certificate of competence in translation awarded by an appropriate government body....

### 46. `recruitee-transperfect-2836457` — Freelance English into Traditional Chinese (Taiwan) Investment Banking Translator

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'college degree'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > 2 years of translation experience and a college degree;
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > 5 years of translation experience and no college degree;

> 2 years of translation experience and a college degree
>
> contexto: ...on, Linguistics, or Language Studies or an equivalent degree that includes significant translation training, from a recognized institution of higher education; 2 years of translation experience and a college degree; 5 years of translation experience and no college degree; or A certificate of competence in translation awarded by an appropriate government body....

### 47. `recruitee-transperfect-2836503` — Freelance English into Portuguese (Brazil) IT/ Technical Patent Translator

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'college degree'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > 2 years of translation experience and a college degree;
  - `value_text='college degree'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > 5 years of translation experience and no college degree;

> 2 years of translation experience and a college degree
>
> contexto: ...on, Linguistics, or Language Studies or an equivalent degree that includes significant translation training, from a recognized institution of higher education; 2 years of translation experience and a college degree; 5 years of translation experience and no college degree; or A certificate of competence in translation awarded by an appropriate government body....

### 48. `workday-Associate-Manager--Facilities--Onsite-_R575308` — Associate Manager, Facilities (Onsite)

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Prepare and presentfacility performance, compliance, project, and costreportstoleadership, including capital expenditures, operating expenses, and infrastructureassessments What you need: • Bachelor’s degree in Engineering, Facilities Management, Architecture, or a related technical field.

> Bachelor’s degree in Engineering, Facilities Management, Architecture, or a related technical field.
>
> contexto: ...l growth. Prepare and presentfacility performance, compliance, project, and costreportstoleadership, including capital expenditures, operating expenses, and infrastructureassessments What you need: • Bachelor’s degree in Engineering, Facilities Management, Architecture, or a related technical field. • Minimum 8 years of experience managing facilities, infrastructure, building systems, or engineering operati...

### 49. `workday-Associate-Manager-Technical-Services_R567836` — Associate Manager Technical Services

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > What You Will Need Required Qualifications Bachelor’s degree in Engineering or a related technical field.

> What You Will Need Required Qualifications Bachelor’s degree in Engineering or a related technical field.
>
> contexto: ...as the operational backup for the Technical Services leader, ensuring continuity of decision-making, prioritization, and execution across the organization. What You Will Need Required Qualifications Bachelor’s degree in Engineering or a related technical field. Minimum 7 years of experience in Quality Engineering, Technical Services, Microbiology, Sterilization, Calibrations, Receiving Inspection, or relat...

### 50. `workday-Data-Analytics-Intern_1210982` — Data Analytics Intern

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Management Level Definition: Responsibilities: Develop interactive dashboards using Power BI, Tableau, or similar visualization platforms Create clear visualizations that communicate trends, anomalies, and key performance indicators Collaborate with stakeholders to understand reporting requirements Design executive-ready reports with an emphasis on usability and clarity Improve existing dashboards by enhancing performance and user experience Develop Python or R scripts to automate repetitive analysis and reporting tasks Build scheduled reporting processes Assist with exploratory data analysis to identify patterns and opportunities Implement automated data validation and exception reporting Support predictive analytics and machine learning projects where appropriate Design, develop, and maintain ETL/ELT data pipelines Acquire, clean, transform, and validate structured and semi-structured datasets Build automated workflows for recurring data processing tasks Develop reusable data models and standardized datasets for analytics Optimize SQL queries and data extraction processes for performance Assist in integrating data from APIs, databases, flat files, and cloud storage Monitor pipeline health and troubleshoot data quality issues Document datasets, schemas, and engineering processes Education & Experience: Currently pursuing a Bachelor's degree in Engineering, Computer Science, Information Technology, or a related technical field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Knowledge & Skills: Experience with: Python or R, SQL and Microsoft Excel Familiarity with: Relational databases, Git or other version control systems, Data cleaning and transformation techniques Strong analytical and problem-solving abilities Curiosity to learn new technologies quickly Ability to explain technical concepts to non-technical audiences Excellent written and verbal communication Attention to detail Self-motivated with strong organizational skills Ability to work independently and within cross-functional teams Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.

> Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
>
> contexto: ...up opportunities with HPE. Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field. Assists in various tasks aligned with their field of study, including research, collaboration on team initiatives and projects, problem-solving, and creative thinking...

### 51. `workday-Data-Scientist_1214769-2` — Data Scientist

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > What you need to bring: Bachelor’s degree in Data Science, Statistics, Mathematics, Computer Science, Operations Research, Engineering, Analytics, or a related quantitative discipline.

> What you need to bring: Bachelor’s degree in Data Science, Statistics, Mathematics, Computer Science, Operations Research, Engineering, Analytics, or a related quantitative discipline.
>
> contexto: ...ence solutions to business challenges. Communicates findings, recommendations, and insights to technical and business audiences through reports, dashboards, and presentations. What you need to bring: Bachelor’s degree in Data Science, Statistics, Mathematics, Computer Science, Operations Research, Engineering, Analytics, or a related quantitative discipline. Experience with analytics, reporting, business in...

### 52. `workday-Embedded-Software-Engineer-Internship_1214117` — Embedded Software Engineer Internship

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='ambiguous'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.

> Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
>
> contexto: ...up opportunities with HPE. Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field. Assists in various tasks aligned with their field of study, including research, collaboration on team initiatives and projects, problem-solving, and creative thinking...

### 53. `workday-Employee-Relations-Lead-Investigator---VP_261006541` — Employee Relations Lead Investigator - VP

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelors'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='University degree'` · `requirement_level='preferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications: 6-10 years of experience Education: Bachelors/University degree, Master’s degree preferred This job description provides a high-level review of the types of work performed.
  - `value_text='University degree'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Responsibilities: Investigate HR related concerns raised through the Ethics Office and other channels, primarily relating to allegations of discrimination, harassment and retaliation Determine appropriate resolution of all allegations and findings, including assessing severity of substantiated findings in accordance with policies and procedures Communicate findings as appropriate to management, HR, and reporting parties Partner with internal stakeholders including HR Business Partners, Legal HR, Compliance, Citi Security and Investigative Services Effectively manage caseload of investigations to meet expected timeframes for completion Summarize findings of investigations in Reports of Investigation (ROIs) that are accurate, clearly written, and thorough Provide regular and ad-hoc updates on the status and trending outcome of investigations to management and stakeholders Appropriately assess risk, demonstrating consideration for Citi's reputation and safeguarding the company, including applying sound ethical judgment, escalating, managing and reporting issues timely and appropriately Qualifications: 6 – 10+ years of experience, with a focus in Human Resources and/or Employee Relations investigations required Strong knowledge of end-to-end investigation process and protocols Knowledge of employment policies, practices, and employment laws and regulations Excellent English verbal communication and English writing skills Self-motivated and with excellent attention to detail and accuracy Strong analytical and organizational skills Consistent demonstration of ownership and accountability (driven to “do the right thing”) Ability to work well in a fast-paced, collaborative, intense environment, and across multiple time zones Education: Bachelors/University degree This job description provides a high-level review of the types of work performed.

> Qualifications: 6-10 years of experience Education: Bachelors/University degree, Master’s degree preferred This job description provides a high-level review of the types of work performed.
>
> contexto: ...ical judgment regarding personal behavior, conduct and business practices, and escalating, managing and reporting control issues with transparency. Qualifications: 6-10 years of experience Education: Bachelors/University degree, Master’s degree preferred This job description provides a high-level review of the types of work performed. Other job-related duties may be assigned as required. The VP Employee Re...

### 54. `workday-Finish-Product-Network-Planner--DRP-_J-020525` — Finished Product Network Planner (DRP)

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Minimum Qualifications Bachelor’s degree in Supply Chain, Industrial Engineering, Business, Operations Management, or related field.

> Minimum Qualifications Bachelor’s degree in Supply Chain, Industrial Engineering, Business, Operations Management, or related field.
>
> contexto: ...ur office in AFZ, Heredia on Mondays, Wednesdays, and Thursdays. Please note that there may be occasions where additional office days are required, due specific business needs. Minimum Qualifications Bachelor’s degree in Supply Chain, Industrial Engineering, Business, Operations Management, or related field. 3+ years of experience in supply chain, inventory planning, network planning, or distribution planni...

### 55. `workday-Fraud-Prevention-Analyst_3170439-1` — Fraud Prevention Analyst

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'University degree'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='University degree'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications: University degree or comparable proven experience desired.

> Qualifications: University degree or comparable proven experience desired.
>
> contexto: ...ybrid work model, requiring three (3) days on-site at the AFZ location, with the remaining days working remotely, in alignment with business needs and team collaboration requirements. Qualifications: University degree or comparable proven experience desired. Very Fluent English (90%+) (oral and written). Strong written and verbal communication skills. Intermediate skills required with Microsoft Excel, PowerPoint,...

### 56. `workday-Intern---Bachelor-s-Tech_1216552` — Intern - Bachelor's Tech

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in Engineering, Computer Science, Information Technology, or a related technical field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Education & Experience: Currently pursuing a Bachelor's degree in Engineering, Computer Science, Information Technology, or a related technical field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.
  - `value_text="Bachelor's"` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Intern - Bachelor's Tech This role has been designed as 'Hybrid' with a requirement that you will work on average 2 days per week from an HPE office.

> Job Description: Job Family Definition: Students of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in Engineering, Computer Science, Information Technology, or a related technical field.
>
> contexto: ...l embrace you. Open up opportunities with HPE. Job Description: Job Family Definition: Students of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in Engineering, Computer Science, Information Technology, or a related technical field. Assists in various tasks aligned with their field of study, including research, collaboratio...

### 57. `workday-Intern---Bachelors-Tech_1214079` — Intern - Bachelors Tech

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Education & Experience: Currently pursuing a Bachelor's degree in Engineering, Computer Science, Information Technology, or a related technical field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.

> Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
>
> contexto: ...up opportunities with HPE. Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field. Assists in various tasks aligned with their field of study, including research, collaboration on team initiatives and projects, problem-solving, and creative thinking...

### 58. `workday-Intern---Bachelors-Tech_1214221` — Intern - Bachelors Tech

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Education & Experience: Currently pursuing a Bachelor's degree in Engineering, Computer Science, Information Technology, or a related technical field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.

> Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
>
> contexto: ...up opportunities with HPE. Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field. Assists in various tasks aligned with their field of study, including research, collaboration on team initiatives and projects, problem-solving, and creative thinking...

### 59. `workday-Intern---Software-Asset-Management-Analyst_JR0289430` — Intern – Software Asset Management Analyst

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Currently pursuing a Bachelor's degree in Business Administration, Industrial Engineering, Information Systems, or related field.

> Currently pursuing a Bachelor's degree in Business Administration, Industrial Engineering, Information Systems, or related field.
>
> contexto: ...lity to changing priorities and diverse working styles. Qualifications: Minimum Qualifications : Minimum qualifications are required to be initially considered for this position. Currently pursuing a Bachelor's degree in Business Administration, Industrial Engineering, Information Systems, or related field. Ability and commitment to work a minimum of thirty hours per week until graduation. Advanced English...

### 60. `workday-Intern--UI-UX-Product-Manager_JR-0111665` — Intern, UI/UX Product Manager

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > About You Basic Qualifications Currently pursuing a Bachelor’s degree in Human Center Design, UX/UI Design, Product Management, a related field, with an anticipated graduation date of June/July 2027.

> About You Basic Qualifications Currently pursuing a Bachelor’s degree in Human Center Design, UX/UI Design, Product Management, a related field, with an anticipated graduation date of June/July 2027.
>
> contexto: ...re while living our Core Values. Let’s make work days brighter. Apply today to start your career as a member of the Workday Intern & Co-Op Program! About You Basic Qualifications Currently pursuing a Bachelor’s degree in Human Center Design, UX/UI Design, Product Management, a related field, with an anticipated graduation date of June/July 2027. Must be able to commit to the full duration of the 23-week int...

### 61. `workday-Lead-Delivery-Project-Manager_1218723-2` — Lead Delivery Project Manager

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'university degree'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='university degree'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education and Experience Required First-level university degree in Computer Science or Information Technology.

> Education and Experience Required First-level university degree in Computer Science or Information Technology.
>
> contexto: ...icates team sizes greater than 40 people. Mentor project team members and provide performance input and development recommendations for key contributors. Education and Experience Required First-level university degree in Computer Science or Information Technology. 10 years of experience in project management, software development, infrastructure deployment, or a similar role in the technology industry. PMP certifi...

### 62. `workday-Managers-Control-Self-Assessment--MCA--Lead-Analyst---C13---HEREDIA_261010743` — Managers Control Self-Assessment (MCA) Lead Analyst - C13 - HEREDIA

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's"` · `requirement_level='preferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education : Bachelor's/University degree, Master's degree preferred ------------------------------------------------------ Job Family Group: Controls Governance & Oversight ------------------------------------------------------ Job Family: Managers Control Self-Assessment ------------------------------------------------------ Time Type: Full time ------------------------------------------------------ Most Relevant Skills Analytical Thinking, Assessment, Business Insights, Constructive Debate, Controls Lifecycle, Controls Management, Data Quality Management, Digital Skills (Including AI), Risk Management Lifecycle, Stakeholder Management.

> ...Education : Bachelor's/University degree, Master's degree preferred ------------------------------------------------------ Job Family Group: Controls Governance & Oversight ---------------------------------------...
>
> contexto: ...level. Strong problem-solving and decision-making skills Ability to manage multiple tasks and priorities. Proficiency in Microsoft Office suite, particularly Excel, PowerPoint, and Word. Education : Bachelor's/University degree, Master's degree preferred ------------------------------------------------------ Job Family Group: Controls Governance & Oversight -------------------------------------------------...

### 63. `workday-Managers-Control-Self-Assessment--MCA--Lead-Analyst---C13---HEREDIA_261012481` — Managers Control Self-Assessment (MCA) Lead Analyst - C13 - HEREDIA

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's"` · `requirement_level='preferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education: Bachelor's/University degree, Master's degree preferred.

> Education: Bachelor's/University degree, Master's degree preferred.
>
> contexto: ...icularly Excel, PowerPoint, and Word. Strong verbal and written communication skills with a demonstrated ability to engage and collaborate effectively with mid-to-senior business partners. Education: Bachelor's/University degree, Master's degree preferred. ------------------------------------------------------ Job Family Group: Controls Governance & Oversight ------------------------------------------------...

### 64. `workday-Master-Data-Analyst_R-01358585` — Master Data Analyst

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environment, preferably in the pharmaceutical industry.

> REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environment, preferably in the pharmaceutical industry.
>
> contexto: ...ment reports, support performance tracking (data accuracy, reporting accuracy, standards alignment, timely updates), and act as backup for the Supply Chain Analyst. REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environm...

### 65. `workday-Material-Master-Data-Analyst_R-01377215` — Material Master Data Analyst II

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environment, preferably in the pharmaceutical industry.

> REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environment, preferably in the pharmaceutical industry.
>
> contexto: ...ment reports, support performance tracking (data accuracy, reporting accuracy, standards alignment, timely updates), and act as backup for the Supply Chain Analyst. REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environm...

### 66. `workday-Onboarding-and-Technology-Operations-Lead_261012199` — Onboarding and Technology Operations Lead

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications Bachelor’s degree in Creative Technology, Digital Media, Computer Information Systems, Graphic Design, Business Operations, or related field.

> Qualifications Bachelor’s degree in Creative Technology, Digital Media, Computer Information Systems, Graphic Design, Business Operations, or related field.
>
> contexto: ...dhering to Policy, applying sound ethical judgment regarding personal behavior, conduct and business practices, and escalating, managing and reporting control issues with transparency. Qualifications Bachelor’s degree in Creative Technology, Digital Media, Computer Information Systems, Graphic Design, Business Operations, or related field. 6-10 years of experience in Operations, Workforce Enablement, Creati...

### 67. `workday-Principal-Product-Owner_R577279` — Principal Product Owner

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > What you need Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline.

> What you need Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline.
>
> contexto: ...including quality, adoption, consumption, reliability, and business value. Influence product roadmaps and technical strategy based on emerging AI capabilities and enterprise priorities. What you need Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline. 8+ years of progressive technology experience, including substantial experience in Pr...

### 68. `workday-Product-Controls-Lead-Analyst---C13---HEREDIA_261013305` — Product Controls Lead Analyst - C13 - HEREDIA

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's"` · `requirement_level='preferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education: Bachelor's/University degree, Master's degree preferred.

> Education: Bachelor's/University degree, Master's degree preferred.
>
> contexto: ...icularly Excel, PowerPoint, and Word. Strong verbal and written communication skills with a demonstrated ability to engage and collaborate effectively with mid-to-senior business partners. Education: Bachelor's/University degree, Master's degree preferred. ------------------------------------------------------ Job Family Group: Controls Governance & Oversight ------------------------------------------------...

### 69. `workday-Product-Controls-Lead-Analyst---C13---HEREDIA_261015882-1` — Product Controls Lead Analyst - C13 - HEREDIA

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's"` · `requirement_level='preferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education: Bachelor's/University degree, Master's degree preferred.

> Education: Bachelor's/University degree, Master's degree preferred.
>
> contexto: ...process anomalies, and suggest fixes. Strong verbal and written communication skills with a demonstrated ability to engage and collaborate effectively with mid-to-senior business partners. Education: Bachelor's/University degree, Master's degree preferred. ------------------------------------------------------ Job Family Group: Controls Governance & Oversight ------------------------------------------------...

### 70. `workday-Project-Manager_R273304` — Project Manager

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requirements Bachelor’s degree in business administration, Finance, Engineering, Operations, or a related field required.

> Requirements Bachelor’s degree in business administration, Finance, Engineering, Operations, or a related field required.
>
> contexto: ...n when needed. Strong analytical and problem-solving capabilities with a focus on continuous improvement. Ability to thrive in fast-paced, evolving environments with changing priorities. Requirements Bachelor’s degree in business administration, Finance, Engineering, Operations, or a related field required. A master’s degree in project management or a related field is considered a plus. 3–5+ years of experi...

### 71. `workday-Revenue-Analyst_JR-0111980-1` — Revenue Analyst

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > About You Required Qualifications: 3+ years of related experience in finance or accounting Bachelor’s degree in accounting, finance, or a related field Basic understanding of GAAP principles and their application to financial reporting Other Qualifications: Experience applying the ASC 606 revenue recognition framework to customer contracts Experience preparing and presenting analysis to cross-functional partners Experience with finance operations and reporting in the SaaS/technology industry Experience with an ERP or revenue system (e.g., Workday, Oracle, NetSuite) Proficiency with Excel and experience working with large datasets Ability to adapt to rapid business and organizational change.

> ...About You Required Qualifications: 3+ years of related experience in finance or accounting Bachelor’s degree in accounting, finance, or a related field Basic understanding of GAAP principles and their application to financial reporting Other Qualifications: Experience applying the ASC 606 r...
>
> contexto: ...management promptly. Respond to external auditor requests and work to close audit items in a timely manner. About You Required Qualifications: 3+ years of related experience in finance or accounting Bachelor’s degree in accounting, finance, or a related field Basic understanding of GAAP principles and their application to financial reporting Other Qualifications: Experience applying the ASC 606 revenue rec...

### 72. `workday-Senior-Lead-Technical-Product-Owner_R575960` — Senior Lead Technical Product Owner

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > What you need: Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline.

> What you need: Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline.
>
> contexto: ...t performance, adoption, consumption, and realized business benefits to drive continuous improvement. Evaluate emerging AI capabilities and recommend improvements to existing products. What you need: Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline. 6+ years of technology experience, including demonstrated experience in Product Manag...

### 73. `workday-Software-Engineering-Systems--Intern_1210981` — Software Engineering(Systems) Intern

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Education & Experience: Currently pursuing a Bachelor's degree in Engineering, Computer Science, Information Technology, or a related technical field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.

> Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
>
> contexto: ...up opportunities with HPE. Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field. Assists in various tasks aligned with their field of study, including research, collaboration on team initiatives and projects, problem-solving, and creative thinking...

### 74. `workday-Sr-Technical-Architect_WD30279546` — Sr Technical Architect

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications Bachelor’s degree in IT or a similar technology-related discipline.

> Qualifications Bachelor’s degree in IT or a similar technology-related discipline.
>
> contexto: ...by sharing information openly and early. Communicate with clarity so stakeholders understand trade-offs, dependencies, risks, and the technical approach required to move work forward. Qualifications Bachelor’s degree in IT or a similar technology-related discipline. Minimum 8 years of IT experience. Minimum 3 years of experience architecting integration solutions using APIs. Minimum 5 years of development...

### 75. `workday-Storage-Hardware-Operations-Intern_1210994` — Storage Hardware Operations Intern

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.
  - `value_text="Bachelor's degree"` · `requirement_level='required'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Education and Experience Required Currently pursuing a Bachelor's degree in Engineering, Supply Chain, Information Systems, Data Analytics, Business, Computer Science, or a related field.

> Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
>
> contexto: ...up opportunities with HPE. Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field. Assists in various tasks aligned with their field of study, including research, collaboration on team initiatives and projects, problem-solving, and creative thinking...

### 76. `workday-Storage-NPI-Program-Management-Intern_1210990` — Storage NPI Program Management Intern

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Education & Experience: Currently pursuing a Bachelor's degree in Engineering, Computer Science, Information Technology, or a related technical field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.

> Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
>
> contexto: ...up opportunities with HPE. Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field. Assists in various tasks aligned with their field of study, including research, collaboration on team initiatives and projects, problem-solving, and creative thinking...

### 77. `workday-Technical-Support-Delivery-Intern_JR-0110629-1` — Technical Support Delivery Intern

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='pursuing'`
    - evidencia literal del requisito: > #LI-DNI About You Basic Qualifications Currently pursuing a Bachelor’s degree in Computer Science, Information Technology, or related field, with an anticipated graduation date of June/July 2027 Must be able to commit to the full duration of the 23 week internship (Start Date: Feb 8, 2027) in Heredia, Costa Rica Must be able to work Shift 1 (8am - 5pm) Bilingual in Spanish and English Strong interest in technology and willingness to learn new applications.

> ...#LI-DNI About You Basic Qualifications Currently pursuing a Bachelor’s degree in Computer Science, Information Technology, or related field, with an anticipated graduation date of June/July 2027 Must be able to commit to the full duration of the 23 week intern...
>
> contexto: ...living our Core Values. Let’s make work days brighter. Apply today to start your career as a member of the Workday Intern & Co-Op Program! #LI-DNI About You Basic Qualifications Currently pursuing a Bachelor’s degree in Computer Science, Information Technology, or related field, with an anticipated graduation date of June/July 2027 Must be able to commit to the full duration of the 23 week internship (Star...

### 78. `workday-Technical-Writing-Intern_1214060` — Technical Writing Intern

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Education & Experience: Currently pursuing a Bachelor's degree in Engineering, Computer Science, Information Technology, or a related technical field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.

> Job Description: Job Family Definition: Students of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
>
> contexto: ...l embrace you. Open up opportunities with HPE. Job Description: Job Family Definition: Students of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field. Assists in various tasks aligned with their field of study, including research, collaboration on team initiatives and projects, problem-solving, and creative thinking...

### 79. `workday-VLSI-Engineer-Internship_1214036` — VLSI Engineer Internship

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Education & Experience: Currently pursuing a Bachelor's degree in Electric / Electronic Engineering, Familiarity with programming languages or technical tools relevant to the role.
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.

> Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
>
> contexto: ...up opportunities with HPE. Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field. Assists in various tasks aligned with their field of study, including research, collaboration on team initiatives and projects, problem-solving, and creative thinking...

## 5. Las 1 `revisar_a_mano / educacion_no_confirmada` — por qué el MOTOR no las descarta

Son requisitos universitarios **obligatorios** que el TEXTO no confirma
(negación o alternativa). Van a revisión manual y a la HOJA DE REVISIÓN
pendiente (`docs/PASO5_REVISION_PENDIENTES.md`): el estado es el del
**motor**; el veredicto humano queda ABIERTO hasta que una segunda
persona firme en esa hoja.

> Los casos de esta lista **con firma "dudoso"** siguen ABIERTOS
> (falta una decisión de negocio): ver la sección 6.

### 1. `linkedin-4502477901` — Applications Support Senior Analyst Assistant Vice President

- detección textual: `alternativa` (término: `'Bachelor’s'`)
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education: Bachelor’s/University degree or equivalent experience.

> Education: Bachelor’s/University degree or equivalent experience.
>
> contexto: .... Ability to plan and organize workload. Consistently demonstrates clear and concise written and verbal communication skills. Ability to communicate appropriately to relevant stakeholders. Education: Bachelor’s/University degree or equivalent experience. This job description provides a high-level review of the types of work performed. Other job-related duties may be assigned as required. -------------------...

## 6. Las 24 decisiones FIRMADAS (2ª persona) y su efecto

El motor NO puede decidir, por sí solo, si un título universitario
**bloquea** o no (la regla es conservadora: `descartada` solo si el texto
confirma el título obligatorio SIN negación y SIN alternativa). Cuando el
texto deja una vía alternativa, el caso queda en `revisar_a_mano /
educacion_no_confirmada` y espera el veredicto de una **segunda persona**
(la revisión previa la hizo el autor de la regla → se descarta por sesgo).

Cada decisión está anclada al **sha256 del texto exacto que se leyó**: si el
aviso se vuelve a raspar y su texto cambia, la firma deja de aplicar y el
caso vuelve a `educacion_no_confirmada`.

> **`fuera_de_area`**: si el aviso queda fuera de las áreas marcadas en el
> perfil, el filtro por área lo saca de la evaluación y la firma **no llega a
> aplicarse**. Ese estado no contradice el veredicto firmado: dice que el
> aviso no entra en el alcance de esta corrida.

| aviso | veredicto | efecto en la corrida | revisor | fecha |
|---|---|---|---|---|
| `greenhouse-smartsheet-8399859` | `no_bloqueo` | `datos_insuficientes` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `linkedin-4474547722` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `linkedin-4484728345` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `linkedin-4490299922` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `linkedin-4492766023` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `linkedin-4495046036` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `linkedin-4496685279` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `recruitee-transperfect-2770002` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `workday-Accounts-Payable-Representative_J-020440` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-12-06 |
| `workday-Analyst--Business-Systems_Req-52014` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `workday-Associate-Manager--ERP-and-Manufacturing-Systems--Onsite-_R577039-1` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `workday-Buyer-Planner-Sr_31163601` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-12-06 |
| `workday-Cloud-Security-Engineer_R576329` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `workday-Coordinator--Contract---Billing_R2619867` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `workday-Credit---Collections-Specialist--2_R232432` | `bloqueo_real` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-12-06 |
| `workday-HR-Operations-Support-Lead-Analyst_25848722` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-12-06 |
| `workday-Microsoft-M365-AI-Engineer_R58495` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `workday-Network-Support-Engineer_1211197` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `workday-Security-Governance---Compliance-Specialist_2022361-1` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `workday-Security-Governance---Compliance-Specialist_2023168-1` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `workday-Senior-Client-Services-Executive_R2025-244318` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `workday-Senior-Project-Manager_R13442` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-06 |
| `workday-Senior-Specialist--Technical-Training_R576356` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-12-06 |
| `workday-TnF-Manager-Systems---Software_1214477-2` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-12-10 |

### Criterio firmado (cita literal del aviso)

- `greenhouse-smartsheet-8399859` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «cale data quality work Sound judgment and discretion handling confidential employee data Bachelor's degree in information systems, HR, a quantitative field, or equivalent experience Lean Six Sigma, Six Sigma, or Certified Continuous Improvem». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `linkedin-4474547722` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «EDUCATION AND EXPERIENCE Bachelor's or Master's degree in Computer Science or a related field or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `linkedin-4484728345` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Qualifications Bachelor's degree in Computer Science, Information Systems, Engineering, or a related field, or equivalent practical experience 3+ years of experience in technical support, professional s». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `linkedin-4490299922` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Higher education (Bachelor or Master degree in electrical engineering or computer science or equivalent ) 3+ years of working experience in a network support role, 2-3 of these years would be spen». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `linkedin-4492766023` (no_bloqueo): El aviso abre una via alternativa NO universitaria al titulo: «2+ years of technical support, or 2+ years of software development experience». El titulo aparece como «Bachelor's degree or equivalent in Computer Science, Engineering, Information Systems Management, Information Security or other related fields». La via por EXPERIENCIA es lo que impide el descarte; los OTROS requisitos que no cumplo (desarrollo de software) siguen bajando el ajuste. Regla R6 de docs/REGLAS_NEGOCIO_EDUCACION.md: el requisito educativo NO bloquea, pero el hueco permanece y penaliza el score.
- `linkedin-4495046036` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Additional equivalent work experience may be substituted for the degree requirement». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `linkedin-4496685279` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor's degree in Computer Science, Information Technology, Engineering or a related field, or equivalent professional experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `recruitee-transperfect-2770002` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Minimum Bachelor’s degree or its equivalent». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Accounts-Payable-Representative_J-020440` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «alternatively, 3+ years of relevant professional experience in Accounts Payable or Accounting may be considered in lieu of a degree». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Analyst--Business-Systems_Req-52014` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor's degree in computer science or related field, 4 years' experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Associate-Manager--ERP-and-Manufacturing-Systems--Onsite-_R577039-1` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor’s degree or equivalent education in a relevant discipline, such as Computer Science, Engineering, or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Buyer-Planner-Sr_31163601` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor Degree, engineering, science or closely related discipline is desired, or equivalent technical». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Cloud-Security-Engineer_R576329` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «What you need: Bachelor’s degree in Computer Science, Information Security, Engineering, or a related field, or equivalent relevant professional experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Coordinator--Contract---Billing_R2619867` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Equivalent combination of education and relevant work experience may be considered». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Credit---Collections-Specialist--2_R232432` (bloqueo_real): El aviso pide «Required Associate’s or bachelor’s degree in business, Finance, or a related field». REGLA DE NEGOCIO (decidida el 2026-11-08; escalera de niveles y fuentes en docs/REGLAS_NEGOCIO_EDUCACION.md): el aviso ofrece DOS vias alternativas y la permisiva es «Associate’s» = titulo academico superior de ciclo corto (escalera: posgrado > titulo universitario > estudiante sin graduar con 80% o mas de creditos > diploma tecnico > bachillerato de secundaria; fuente: U.S. Department of State - InfoUSA, Structure of U.S. Education, usinfo.state.gov/infousa/education/overview/edlite-structure-us.html). El perfil SI tiene ese nivel (Diplomado en Electronica, INTEC) pero NO en el campo que pide el aviso (Electronica, no business/Finance): el NIVEL se cumple, el CAMPO no -> el requisito no se cumple -> BLOQUEO REAL -> la vacante se descarta.
- `workday-HR-Operations-Support-Lead-Analyst_25848722` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Education: Bachelor’s degree/University degree or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Microsoft-M365-AI-Engineer_R58495` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «What We’re Looking For: Education and Experience Bachelor's degree in Computer Science, Information Technology or a related field, or equivalent practical experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Network-Support-Engineer_1211197` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Higher education (Bachelor or Master degree in electrical engineering or computer science or equivalent )». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Security-Governance---Compliance-Specialist_2022361-1` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor’s degree plus 5+ years of experience in technical compliance, security, risk, audit, or a related field; equivalent practical experience may be considered.». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Security-Governance---Compliance-Specialist_2023168-1` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Must-have Qualifications Bachelor's degree or equivalent work experience required». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Senior-Client-Services-Executive_R2025-244318` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Minimum Bachelor’s degree or its equivalent». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Senior-Project-Manager_R13442` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Appropriate Education and Experience: A minimum of a Bachelor's degree or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Senior-Specialist--Technical-Training_R576356` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor’s degree in Business, Education, Human Resources, or related field (or equivalent experience)». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-TnF-Manager-Systems---Software_1214477-2` (no_bloqueo): El texto exige «Bachelor's or Master's degree in Computer Science, Computer/Electronics Engineering, Information Systems, or equivalent»; el «or equivalent» NO exige otro titulo: abre vias alternativas que no son un grado universitario. El equivalente es el CONOCIMIENTO que aporta ese grado (teorico via certificaciones o practico via experiencia), y hay que evaluarlo en cada aviso que ofrece la alternativa: la persona debe reunir un compendio de conocimientos comparable al del grado. Queda pendiente definir que contiene cada grado (compendio por titulo) para decidir caso por caso. El requisito educativo no bloquea -> 'no_bloqueo'.

## 7. Medición AMPLIADA de `educacion_no_cumple` (43 casos)

La muestra pequeña inicial (5 de 10) no era suficiente para decidir la
regla. Se amplió a **43 casos** del grupo `educacion_no_cumple` de la
corrida `20261029_171039` (106 vacantes en total):

- **Estrato A (13)**: las 13 que la regla "el texto decide" promovió a
  `descartada` — se revisan **todas**.
- **Estrato B (30)**: 30 sistemáticas de las 93 restantes (una de cada
  tres, ordenadas por `job_id`).

Cada caso se revisó a mano contra la frase literal del aviso.
`Estado final` es el de la corrida vigente `20261224_213613`.

| # | job_id | veredicto manual | por qué | estado final | motivo final |
|---|---|---|---|---|---|
| A1 | `cinde-4901` | BLOQUEO | ESSENCIAL QUALIFICATIONS + Bachelor's degree | fuera_de_area | `fuera_de_area_del_perfil` |
| A2 | `workday-Accounts-Payable-Representative_J-020440` | NO BLOQUEO | via alternativa: 'alternatively, 3+ years of relevant professional experience' | fuera_de_area | `fuera_de_area_del_perfil` |
| A3 | `workday-Business-Analyst--Contract-Pricing-and-Accuracy_R265403` | BLOQUEO | QUALIFICATIONS AND SKILLS + Bachelor's degree | purgado | purgado |
| A4 | `workday-Continuous-Improvement-Intern_J-020427` | BLOQUEO | estudiante activo: 'Currently pursuing a Bachelor's' | purgado | purgado |
| A5 | `workday-Contract-Administrator--Internship-_1213007` | BLOQUEO | estudiante activo: 'University students actively enrolled' | fuera_de_area | `fuera_de_area_del_perfil` |
| A6 | `workday-Contracts-Negotiator_JR-0110562` | BLOQUEO | Basic Qualifications + Bachelor's Degree or above | purgado | purgado |
| A7 | `workday-Director--Corporate-Accounting_JR-0111126` | BLOQUEO | Required Qualifications: Bachelor's degree ... required | purgado | purgado |
| A8 | `workday-Product-Portfolio-Intern_J-020242` | BLOQUEO | estudiante activo: 'Must be enrolled as a full-time student' | purgado | purgado |
| A9 | `workday-Senior-Analyst--Finance--Internal-Auditor-_Req-51202-1` | BLOQUEO | What you'll need (Required): Bachelor's Degree ... is required | purgado | purgado |
| A10 | `workday-Senior-Director--Quality-Engineering_Req-50066` | BLOQUEO | What you'll need (Required): Bachelor's Degree | fuera_de_area | `fuera_de_area_del_perfil` |
| A11 | `workday-Service-Delivery-Manager_R77891-2` | BLOQUEO | Qualifications Required Qualifications Bachelor's degree | purgado | purgado |
| A12 | `workday-Sr-Technical-Architect_WD30279546` | BLOQUEO | Qualifications + Bachelor's degree | descartada | `titulo_universitario_requerido` |
| A13 | `workday-Tax-Audit-Senior-Specialist_888004-1` | BLOQUEO | To succeed in this role, you will need the following qualifications: | purgado | purgado |
| B1 | `cinde-4887` | BLOQUEO | estudiante activo: 'Bachillerato universitario incompleto' | purgado | purgado |
| B2 | `cinde-4892` | BLOQUEO | Job Requirements: Active university student + Currently pursuing | fuera_de_area | `fuera_de_area_del_perfil` |
| B3 | `cinde-4898` | BLOQUEO | Formacion: Licenciatura | descartada | `titulo_universitario_requerido` |
| B4 | `workable-valatam-A30B8CD1CD` | NO BLOQUEO | 'Bachelor's or Associate's degree preferred' | fuera_de_area | `fuera_de_area_del_perfil` |
| B5 | `workday-Analista-de-CPFR_887589` | BLOQUEO | Licenciatura o bachillerato universitario (ambos son=title universit.) | purgado | purgado |
| B6 | `workday-Applications-Support-Sr-Analyst_26963530` | NO BLOQUEO | or equivalent experience | purgado | purgado |
| B7 | `workday-Audience-Management_26999789` | NO BLOQUEO | or equivalent experience | purgado | purgado |
| B8 | `workday-Commercial-Support-Specialist_202609-124777` | NO BLOQUEO | 'Bachelor's or Master's degree preferred' | purgado | purgado |
| B9 | `workday-Content-Review-Operations-Specialist_202610-127168` | NO BLOQUEO | or equivalent experience | purgado | purgado |
| B10 | `workday-Data-Governance-Foundation-Lead-Analyst_26983548` | BLOQUEO | Education: Bachelor's/University degree (el 'preferred' es del Master's) | purgado | purgado |
| B11 | `workday-Datacenter-Engineer--L3-ERT_1212933-2` | NO BLOQUEO | or equivalent (sin calificar) -> conservador | purgado | purgado |
| B12 | `workday-Digital-Campaign-Delivery-Associate_202609-122817` | BLOQUEO | Further requirements + Bachelor's degree | purgado | purgado |
| B13 | `workday-Director--Manufacturing-Engineering_REQ-2026-18566` | BLOQUEO | Education & Experience + discipline required | purgado | purgado |
| B14 | `workday-Document-Control-Intern_1210991` | BLOQUEO | estudiante activo: 'pursuing diplomas or degrees' | fuera_de_area | `fuera_de_area_del_perfil` |
| B15 | `workday-Escalation-Engineer_1212930-2` | BLOQUEO | What you need to bring: + Bachelor's degree | purgado | purgado |
| B16 | `workday-HR-Generalist-Senior---Global-Discipline-Delivery_261004191` | NO BLOQUEO | or equivalent experience | purgado | purgado |
| B17 | `workday-Ingeniero-Principal-de-OpEx_20188241` | NO BLOQUEO | preferred Bachelor's degree / or equivalent work experience | purgado | purgado |
| B18 | `workday-Intern---Bachelors-Tech_1214077` | BLOQUEO | estudiante activo: 'actively enrolled ... pursuing a Bachelor's degree' | purgado | purgado |
| B19 | `workday-Lead-Mobile-Application-Engineer--NET-MAUI-_R18405` | NO BLOQUEO | or equivalent practical experience | purgado | purgado |
| B20 | `workday-Network-Support-Engineer_1211197` | NO BLOQUEO | or equivalent | revisar_a_mano | `educacion_no_cumple` |
| B21 | `workday-Principal-Engineer--Quality_Req-51750` | NO BLOQUEO | or equivalent | purgado | purgado |
| B22 | `workday-Programmatic-Media-Associate---Citi-Commerce_261002988` | NO BLOQUEO | or equivalent experience | fuera_de_area | `fuera_de_area_del_perfil` |
| B23 | `workday-Regulatory-Specialist-Diagnostics_202610-126607` | NO BLOQUEO | or equivalent experience | purgado | purgado |
| B24 | `workday-Sales-Commercial-Manager_R-257732` | BLOQUEO | Role Requirements + Bachelor's degree | purgado | purgado |
| B25 | `workday-Senior-Data-Scientist---ML-Engineering---MLOps_202609-123431` | NO BLOQUEO | 'Who You Are' es ambiguo -> se deja en revision | purgado | purgado |
| B26 | `workday-Software-Engineering-Systems--Intern_1210981` | BLOQUEO | estudiante activo: 'Education & Experience: Currently pursuing' | descartada | `titulo_universitario_en_curso_requerido` |
| B27 | `workday-Sr-Customer-Service-Representative_R-01366409` | NO BLOQUEO | 'preferred but not essential' | purgado | purgado |
| B28 | `workday-Strategy---Business-Operations-Head---CAMCAR_R-255612` | BLOQUEO | Role Requirements Education + Bachelor's Degree | purgado | purgado |
| B29 | `workday-Switching-Technical-Support-Engineer-Intern---Switching-Support---EX-Products_1214133` | BLOQUEO | estudiante activo: 'Education and Experience Currently pursuing' | purgado | purgado |
| B30 | `workday-Technical-Project-Manager---HiredScore_JR-0108592-1` | NO BLOQUEO | Preferred Qualifications + Bachelor's degree | purgado | purgado |

> 31 de los 43 avisos de la muestra ya NO están en la BD actual (purgados por una limpieza posterior): se listan con `purgado` y no entran en el cómputo.

**Resultado: 7 de 12 verificables coinciden con el veredicto manual.**

- Estrato A: 12 de 13 eran bloqueos reales; **1 falso descarte**
  (`workday-Accounts-Payable-Representative_J-020440`: "… and 1+ year of
  relevant experience; **alternatively, 3+ years of relevant professional
  experience**") → corregido por la regla.
- Estrato B: 14 de 30 eran bloqueos reales que el motor NO detectaba
  (falsos negativos) → promovidos con frase literal.
- Proporción de bloqueos reales en la muestra: **26 de 43 (60%)**; la
  muestra inicial daba 5 de 10 (50%%). La proporción **se mantiene o
  sube** → la regla NO estaba sobreajustada.
- La regla nueva acierta en **7 de 12** casos verificables: donde el
  texto obliga descarta y donde el texto no obliga deja la vacante para
  revisión.

### 6.1. Frase literal de cada caso

- **A1 `cinde-4901`** — ESSENCIAL QUALIFICATIONS + Bachelor's degree
  > Formación: Bachillerato universitario completo.
- **A2 `workday-Accounts-Payable-Representative_J-020440`** — via alternativa: 'alternatively, 3+ years of relevant professional experience'
  > Minimum Qualifications Bachelor’s degree coursework in Accounting, Finance, Business Administration, or a related discipline and 1+ year of relevant experience
- **A3 `workday-Business-Analyst--Contract-Pricing-and-Accuracy_R265403`** — QUALIFICATIONS AND SKILLS + Bachelor's degree
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **A4 `workday-Continuous-Improvement-Intern_J-020427`** — estudiante activo: 'Currently pursuing a Bachelor's'
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **A5 `workday-Contract-Administrator--Internship-_1213007`** — estudiante activo: 'University students actively enrolled'
  > Job Description: Job Family Definition: Students pursuing a Bachelor's degree in Business Administration, Industrial Engineering, Finance, Accounting or related fields.
- **A6 `workday-Contracts-Negotiator_JR-0110562`** — Basic Qualifications + Bachelor's Degree or above
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **A7 `workday-Director--Corporate-Accounting_JR-0111126`** — Required Qualifications: Bachelor's degree ... required
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **A8 `workday-Product-Portfolio-Intern_J-020242`** — estudiante activo: 'Must be enrolled as a full-time student'
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **A9 `workday-Senior-Analyst--Finance--Internal-Auditor-_Req-51202-1`** — What you'll need (Required): Bachelor's Degree ... is required
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **A10 `workday-Senior-Director--Quality-Engineering_Req-50066`** — What you'll need (Required): Bachelor's Degree
  > ...What you'll need (Required): Bachelor's Degree in related field with at least 10 years experience in engineering and leadership positions in the medical device industry Experience in Quality Engineering, Quality Management, and/o...
- **A11 `workday-Service-Delivery-Manager_R77891-2`** — Qualifications Required Qualifications Bachelor's degree
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **A12 `workday-Sr-Technical-Architect_WD30279546`** — Qualifications + Bachelor's degree
  > Qualifications Bachelor’s degree in IT or a similar technology-related discipline.
- **A13 `workday-Tax-Audit-Senior-Specialist_888004-1`** — To succeed in this role, you will need the following qualifications:
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B1 `cinde-4887`** — estudiante activo: 'Bachillerato universitario incompleto'
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B2 `cinde-4892`** — Job Requirements: Active university student + Currently pursuing
  > Formación: Bachillerato universitario incompleto.
- **B3 `cinde-4898`** — Formacion: Licenciatura
  > Formación: Licenciatura.
- **B4 `workable-valatam-A30B8CD1CD`** — 'Bachelor's or Associate's degree preferred'
  > - Bachelor’s or Associate’s degree preferred.
- **B5 `workday-Analista-de-CPFR_887589`** — Licenciatura o bachillerato universitario (ambos son=title universit.)
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B6 `workday-Applications-Support-Sr-Analyst_26963530`** — or equivalent experience
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B7 `workday-Audience-Management_26999789`** — or equivalent experience
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B8 `workday-Commercial-Support-Specialist_202609-124777`** — 'Bachelor's or Master's degree preferred'
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B9 `workday-Content-Review-Operations-Specialist_202610-127168`** — or equivalent experience
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B10 `workday-Data-Governance-Foundation-Lead-Analyst_26983548`** — Education: Bachelor's/University degree (el 'preferred' es del Master's)
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B11 `workday-Datacenter-Engineer--L3-ERT_1212933-2`** — or equivalent (sin calificar) -> conservador
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B12 `workday-Digital-Campaign-Delivery-Associate_202609-122817`** — Further requirements + Bachelor's degree
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B13 `workday-Director--Manufacturing-Engineering_REQ-2026-18566`** — Education & Experience + discipline required
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B14 `workday-Document-Control-Intern_1210991`** — estudiante activo: 'pursuing diplomas or degrees'
  > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
- **B15 `workday-Escalation-Engineer_1212930-2`** — What you need to bring: + Bachelor's degree
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B16 `workday-HR-Generalist-Senior---Global-Discipline-Delivery_261004191`** — or equivalent experience
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B17 `workday-Ingeniero-Principal-de-OpEx_20188241`** — preferred Bachelor's degree / or equivalent work experience
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B18 `workday-Intern---Bachelors-Tech_1214077`** — estudiante activo: 'actively enrolled ... pursuing a Bachelor's degree'
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B19 `workday-Lead-Mobile-Application-Engineer--NET-MAUI-_R18405`** — or equivalent practical experience
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B20 `workday-Network-Support-Engineer_1211197`** — or equivalent
  > ...able tools is an essential element of the role Develop a "Can-Do" attitude and suggest ways to improve the team performance and increase customer's satisfaction Basic Qualifications Higher education (Bachelor or Master degree in electrical engineering or computer science or equivalent ) 3+ years of working experience in a network support role, 2-3 of these years would be spent supporting large IP ...
- **B21 `workday-Principal-Engineer--Quality_Req-51750`** — or equivalent
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B22 `workday-Programmatic-Media-Associate---Citi-Commerce_261002988`** — or equivalent experience
  > ...ng and delivery aligned to campaign goals Experience providing clear, timely campaign reporting and issue resolutions Experience documenting operational playbooks and trafficking standards Education: Bachelors/University degree or equivalent experience (Highly preferred bachelor’s degree in Business, Marketing, or related field) This job description provides a high-level review of the types of wor...
- **B23 `workday-Regulatory-Specialist-Diagnostics_202610-126607`** — or equivalent experience
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B24 `workday-Sales-Commercial-Manager_R-257732`** — Role Requirements + Bachelor's degree
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B25 `workday-Senior-Data-Scientist---ML-Engineering---MLOps_202609-123431`** — 'Who You Are' es ambiguo -> se deja en revision
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B26 `workday-Software-Engineering-Systems--Intern_1210981`** — estudiante activo: 'Education & Experience: Currently pursuing'
  > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
- **B27 `workday-Sr-Customer-Service-Representative_R-01366409`** — 'preferred but not essential'
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B28 `workday-Strategy---Business-Operations-Head---CAMCAR_R-255612`** — Role Requirements Education + Bachelor's Degree
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B29 `workday-Switching-Technical-Support-Engineer-Intern---Switching-Support---EX-Products_1214133`** — estudiante activo: 'Education and Experience Currently pursuing'
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B30 `workday-Technical-Project-Manager---HiredScore_JR-0108592-1`** — Preferred Qualifications + Bachelor's degree
  > (purgado en la limpieza 2026-10-31: sin frase verificable)

## 8. DELTA vs. la corrida anterior `20261224_212402` (4 avisos cambian)

Cada cambio se midió ANTES de escribir la corrida nueva (evaluación en
seco contra la BD) y aquí queda documentado con la frase literal del
aviso.

| # | job_id | antes | ahora | por qué |
|---|---|---|---|---|
| 1 | `indeed-49bb2a09aa00a16f` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 2 | `indeed-b9bba52c3198b9aa` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 3 | `linkedin-4502996967` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 4 | `linkedin-4503714608` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |

### 7.1. Frase literal de cada cambio

- **1. `indeed-49bb2a09aa00a16f`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > What you'll be working on: Handle complex web support cases for enterprise and sales-assisted accounts Lead and participate in client calls with Tier 1 accounts independently Collaborate with GTM team (Sales, CSM) on escalated enterprise issues Identify, document, and escalate product bugs and feature requests to engineering and product team Investigate and troubleshoot technical issues related to
- **2. `indeed-b9bba52c3198b9aa`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Qualifications Required/minimum qualifications Bachelor's Degree in Computer Science, Information Technology (IT), or related field AND 1+ year(s) of technical support, technical consulting experience, or information technology experience OR equivalent experience.
- **3. `linkedin-4502996967`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > What You Need Bachelor’s degree in Cybersecurity, Information Technology, Computer Science, Information Systems, or a related field, or equivalent relevant experience.
- **4. `linkedin-4503714608`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Additional Or Preferred Qualifications Bachelor's Degree in Computer Science, Information Technology, or related field AND 5+ years of technical support, technical consulting experience, or information technology experience OR equivalent experience.
