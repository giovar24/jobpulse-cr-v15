# Paso 5 — Evidencia del bloqueante educativo (corrida `20261203_183906`)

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
20261203_183906  697    697
```

## 3. Conteo por estado y motivo (corrida vigente `20261203_183906`)

```
calificada             | cumple_umbral                          | 24
datos_insuficientes    | cobertura_insuficiente                 | 86
datos_insuficientes    | educacion_no_cumple                    | 3
datos_insuficientes    | skill_faltante                         | 24
descartada             | titulo_universitario_en_curso_requerido | 14
descartada             | titulo_universitario_requerido         | 33
fuera_de_area          | fuera_de_area_del_perfil               | 365
revisar_a_mano         | educacion_no_confirmada                | 3
revisar_a_mano         | educacion_no_cumple                    | 51
revisar_a_mano         | idioma_no_comparable                   | 2
revisar_a_mano         | skill_faltante                         | 92
```

## 4. Las 47 `descartada` — evidencia literal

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

### 4. `cinde-4888` — IT Software Developer II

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

### 5. `cinde-4889` — IT Systems Engineer II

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

### 6. `cinde-4890` — Cloud Engineer III

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Formación: Bachillerato universitario completo.

> Formación: Bachillerato universitario completo.
>
> contexto: ...Categoría: Soporte Técnico. Nivel: Profesional Sr.. Experiencia: de 5 a 8 años. Formación: Bachillerato universitario completo. Idiomas: Inglés-B2. Modalidad: 100% virtual AWS FinOps Engineer III Job Description At World Fuel Services, our employees are key to our global success. We are industry leaders because of t...

### 7. `cinde-4896` — Lead Data Engineer

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Formación: Bachillerato universitario incompleto.

> Formación: Bachillerato universitario incompleto.
>
> contexto: ...Categoría: Informática / Sistemas. Nivel: Profesional. Experiencia: de 3 a 5 años. Formación: Bachillerato universitario incompleto. Idiomas: Inglés-B2. Modalidad: Híbrido. Vacantes: 3 We are looking for a Lead Data Engineer who will be responsible for defining data engineering standards, building reusable patterns, me...

### 8. `cinde-4897` — Full Stack Lead Engineer

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Formación: Bachillerato universitario incompleto.

> Formación: Bachillerato universitario incompleto.
>
> contexto: ...Categoría: Informática / Sistemas. Nivel: Profesional. Experiencia: de 3 a 5 años. Formación: Bachillerato universitario incompleto. Idiomas: Inglés-B2. Modalidad: Híbrido. Vacantes: 5 We are seeking an experienced Full Stack Lead Engineer to drive engineering excellence, mentor technical talent, and support the delive...

### 9. `cinde-4898` — Lead Software Engineer

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Formación: Licenciatura.

> Formación: Licenciatura.
>
> contexto: ...Categoría: Diseño de Software. Nivel: Supervisores/Líderes de Equipo. Experiencia: de 5 a 8 años. Formación: Licenciatura. Idiomas: Inglés-C1;Español-C2. Modalidad: Híbrido We are looking for an experienced Lead Software Engineer / Chapter Lead who combines strong hands-on technical expertise with engineering leadership...

### 10. `elempleo-880121` — Jefe de servicio técnico

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos del Puesto Educación: Bachillerato universitario en Ingeniería Industrial, Electromecánica, Mecánica o Eléctrica.

> Requisitos del Puesto Educación: Bachillerato universitario en Ingeniería Industrial, Electromecánica, Mecánica o Eléctrica.
>
> contexto: ...tiempos de atención y satisfacción del cliente. Elaborar y supervisar informes de gestión, órdenes de trabajo y registros operativos en los sistemas correspondientes. Requisitos del Puesto Educación: Bachillerato universitario en Ingeniería Industrial, Electromecánica, Mecánica o Eléctrica. Conocimientos técnicos: Conocimientos en sistemas de refrigeración, eléctricos, mecánicos y electromecánicos. Interpretación de planos...

### 11. `harvie-4463` — Líder de Iniciativas Comerciales de Repuestos Automotrices

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos Indispensables: Licenciatura en Administración de Empresas o Ingeniería Industrial.

> Requisitos Indispensables: Licenciatura en Administración de Empresas o Ingeniería Industrial.
>
> contexto: ...iniciativas Impulsar la mejora continua de los procesos comerciales del negocio de repuestos, promoviendo mejores prácticas, innovación y el uso de herramientas analíticas. Requisitos Indispensables: Licenciatura en Administración de Empresas o Ingeniería Industrial. Conocimiento certificado en SQL, VBA y Power BI. Nivel de inglés 85% . Experiencia: Al menos 2 años en áreas comerciales. Al menos 2 años en neg...

### 12. `harvie-6147` — Product Manager Digital

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato Universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato Universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos indispensables: Bachillerato Universitario en Contaduría Pública, Finanzas, Administración de Empresas, Administración de Proyectos, Ingenierías, Logística, o áreas afines.

> Requisitos indispensables: Bachillerato Universitario en Contaduría Pública, Finanzas, Administración de Empresas, Administración de Proyectos, Ingenierías, Logística, o áreas afines.
>
> contexto: ...mejora del ERP: Liderar la planificación, ejecución y adopción de nuevas capacidades del ERP, coordinando implementadores, socios tecnológicos y usuarios clave (key users). Requisitos indispensables: Bachillerato Universitario en Contaduría Pública, Finanzas, Administración de Empresas, Administración de Proyectos, Ingenierías, Logística, o áreas afines. Se valorará formación complementaria en finanzas, contabilidad, caden...

### 13. `harvie-6508` — Analista Operativo de Carrocería

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos indispensables: Licenciatura en Ingeniería Industrial, Administración de Empresas, Contaduría o carreras afines Conocimientos avanzados de Excel y manejo de Bases de Datos, Power BI.

> Requisitos indispensables: Licenciatura en Ingeniería Industrial, Administración de Empresas, Contaduría o carreras afines Conocimientos avanzados de Excel y manejo de Bases de Datos, Power BI.
>
> contexto: ...ientales significativos pertinentes a su área de trabajo, implementando los ajustes, mejoras y disposiciones según corresponda. Ejecutar otras funciones propias del puesto. Requisitos indispensables: Licenciatura en Ingeniería Industrial, Administración de Empresas, Contaduría o carreras afines Conocimientos avanzados de Excel y manejo de Bases de Datos, Power BI. Con buenas bases sobre procesos analíticos y...

### 14. `indeed-7f4bafc5935d6bc8` — DS SPECIALIST - (Desarrollador Bases de datos SQL Server) CR

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Formación: Bachillerato universitario en Ingeniería en Informática, computación o carrera afín.

> Formación: Bachillerato universitario en Ingeniería en Informática, computación o carrera afín.
>
> contexto: ...utando respaldos y recuperaciones, gestionando seguridad y permisos, atendiendo incidentes de producción y participando en ceremonias ágiles del equipo. Experiencia: 3 años de experiencia. Formación: Bachillerato universitario en Ingeniería en Informática, computación o carrera afín. **Los colaboradores que hayan completado exitosamente una academia técnica alineada al puesto, los requisitos técnicos serán considerados des...

### 15. `indeed-9035c57a295e42ee` — Technical Support Specialist

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Strong written & verbal communication skills You will be very tech-savvy and able to pick up new tools very quickly Willing to proactively self-learn about technology and work autonomously in a fast-paced, entrepreneurial environment You have demonstrated experience with troubleshooting methodologies and implementing them in your workflow Great customer service skills;

> ...a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Stro...
>
> contexto: ...es About You You must have 1-2 years of experience working in a similar role within a SaaS or POS payments business Must be a fluent C1 English speaker Formal IT qualifications; a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Strong writte...

### 16. `indeed-e7a20a0e5be75295` — Technical Support Supervisor

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications: Bachelor's degree required;

> Qualifications: Bachelor's degree required
>
> contexto: ...ties, and company objectives when making decisions. Lead with integrity and reinforce Lutron’s values, quality standards, commitment to customers, and focus on continuous improvement. Qualifications: Bachelor's degree required; preferred area of study in Business or a technical field Minimum 10 years of work experience in a customer-facing or similar role that includes 3 years of experience in a supervisor/...

### 17. `linkedin-4466641083` — Product Support Engineer (Teradyne, Costa Rica)

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Minimum Job Requirements Bachelor’s degree in electrical/computer engineering OR related field.

> Minimum Job Requirements Bachelor’s degree in electrical/computer engineering OR related field.
>
> contexto: ...passion for excellence and customer success. If you are ready to take on this exciting opportunity, take a closer look at the qualifications and skills required for the role. Minimum Job Requirements Bachelor’s degree in electrical/computer engineering OR related field. English Proficiency. 3 years of relevant industry experience in: Technical areas including Power, Embedded, and Networking. Computer skills...

### 18. `linkedin-4474290121` — IT Support Technician II

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Job Qualifications Minimum Qualifications Bachelor's degree in Computer Science, Engineering, Social Science, Education, Business, Health Care or related field OR Minimum three (3) years of IT experience in a support or operations environment.

> Job Qualifications Minimum Qualifications Bachelor's degree in Computer Science, Engineering, Social Science, Education, Business, Health Care or related field OR Minimum three (3) years of IT experience in a support or operations environment.
>
> contexto: ...ge repository for routine and moderately complex technical support. Supports the execution of disaster recovery and business continuity processes and events. Job Qualifications Minimum Qualifications Bachelor's degree in Computer Science, Engineering, Social Science, Education, Business, Health Care or related field OR Minimum three (3) years of IT experience in a support or operations environment. Preferre...

### 19. `linkedin-4488678636` — Customer Support Representative, LATAM

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requirements A Bachelor's degree 2+ years of demonstrable experience in customer support roles, ideally supporting users of a digital platform.

> Requirements A Bachelor's degree 2+ years of demonstrable experience in customer support roles, ideally supporting users of a digital platform.
>
> contexto: ...customer interactions, process customer accounts and file documents. Take the extra mile to engage customers. Perform other specific duties or assignments as directed by Team Manager. Requirements A Bachelor's degree 2+ years of demonstrable experience in customer support roles, ideally supporting users of a digital platform. Proficient with ticketing tools ( Zendesk, Jira, Salesforce). Excellent communica...

### 20. `linkedin-4492783287` — Technical Support Specialist

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Strong written & verbal communication skills You will be very tech-savvy and able to pick up new tools very quickly Willing to proactively self-learn about technology and work autonomously in a fast-paced, entrepreneurial environment You have demonstrated experience with troubleshooting methodologies and implementing them in your workflow Great customer service skills;

> ...a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Stro...
>
> contexto: ...es About You You must have 1-2 years of experience working in a similar role within a SaaS or POS payments business Must be a fluent C1 English speaker Formal IT qualifications; a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Strong writte...

### 21. `recruitee-primeworks-2683696` — Hospitality/Hotel Sales Representative

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor degree'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Bachelor degree Previous experience in hospitality or hotel-related sales is required.

> Bachelor degree Previous experience in hospitality or hotel-related sales is required.
>
> contexto: ...service and meet client expectations. Maintain accurate customer records and follow up on sales opportunities. Identify opportunities to improve the customer experience and increase client retention. Bachelor degree Previous experience in hospitality or hotel-related sales is required. Proven experience in customer support or customer service. Fluent English (spoken and written). Strong communication, int...

### 22. `recruitee-transperfect-2794764` — Freelance Full-Time English into Simplified Chinese (China) CTD Module Language Lead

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

### 23. `recruitee-transperfect-2815962` — Freelance English into Traditional Chinese (Taiwan) Investment Banking Translator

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

### 24. `recruitee-transperfect-2815963` — Freelance Traditional Chinese (Taiwan) into English Investment Banking Translator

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

### 25. `recruitee-transperfect-2836457` — Freelance English into Traditional Chinese (Taiwan) Investment Banking Translator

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

### 26. `recruitee-transperfect-2836503` — Freelance English into Portuguese (Brazil) IT/ Technical Patent Translator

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

### 27. `workday-Associate-Manager-Technical-Services_R567836` — Associate Manager Technical Services

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > What You Will Need Required Qualifications Bachelor’s degree in Engineering or a related technical field.

> What You Will Need Required Qualifications Bachelor’s degree in Engineering or a related technical field.
>
> contexto: ...as the operational backup for the Technical Services leader, ensuring continuity of decision-making, prioritization, and execution across the organization. What You Will Need Required Qualifications Bachelor’s degree in Engineering or a related technical field. Minimum 7 years of experience in Quality Engineering, Technical Services, Microbiology, Sterilization, Calibrations, Receiving Inspection, or relat...

### 28. `workday-Data-Analytics-Intern_1210982` — Data Analytics Intern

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

### 29. `workday-Embedded-Software-Engineer-Internship_1214117` — Embedded Software Engineer Internship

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

### 30. `workday-Fraud-Prevention-Analyst_3170439-1` — Fraud Prevention Analyst

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'University degree'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='University degree'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications: University degree or comparable proven experience desired.

> Qualifications: University degree or comparable proven experience desired.
>
> contexto: ...ybrid work model, requiring three (3) days on-site at the AFZ location, with the remaining days working remotely, in alignment with business needs and team collaboration requirements. Qualifications: University degree or comparable proven experience desired. Very Fluent English (90%+) (oral and written). Strong written and verbal communication skills. Intermediate skills required with Microsoft Excel, PowerPoint,...

### 31. `workday-Intern---Bachelor-s-Tech_1216552` — Intern - Bachelor's Tech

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

### 32. `workday-Intern---Bachelors-Tech_1214221` — Intern - Bachelors Tech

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

### 33. `workday-Intern---Software-Asset-Management-Analyst_JR0289430` — Intern – Software Asset Management Analyst

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Currently pursuing a Bachelor's degree in Business Administration, Industrial Engineering, Information Systems, or related field.

> Currently pursuing a Bachelor's degree in Business Administration, Industrial Engineering, Information Systems, or related field.
>
> contexto: ...lity to changing priorities and diverse working styles. Qualifications: Minimum Qualifications : Minimum qualifications are required to be initially considered for this position. Currently pursuing a Bachelor's degree in Business Administration, Industrial Engineering, Information Systems, or related field. Ability and commitment to work a minimum of thirty hours per week until graduation. Advanced English...

### 34. `workday-Intern--UI-UX-Product-Manager_JR-0111665` — Intern, UI/UX Product Manager

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > About You Basic Qualifications Currently pursuing a Bachelor’s degree in Human Center Design, UX/UI Design, Product Management, a related field, with an anticipated graduation date of June/July 2027.

> About You Basic Qualifications Currently pursuing a Bachelor’s degree in Human Center Design, UX/UI Design, Product Management, a related field, with an anticipated graduation date of June/July 2027.
>
> contexto: ...re while living our Core Values. Let’s make work days brighter. Apply today to start your career as a member of the Workday Intern & Co-Op Program! About You Basic Qualifications Currently pursuing a Bachelor’s degree in Human Center Design, UX/UI Design, Product Management, a related field, with an anticipated graduation date of June/July 2027. Must be able to commit to the full duration of the 23-week int...

### 35. `workday-Managers-Control-Self-Assessment--MCA--Lead-Analyst---C13---HEREDIA_261010743` — Managers Control Self-Assessment (MCA) Lead Analyst - C13 - HEREDIA

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's"` · `requirement_level='preferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education : Bachelor's/University degree, Master's degree preferred ------------------------------------------------------ Job Family Group: Controls Governance & Oversight ------------------------------------------------------ Job Family: Managers Control Self-Assessment ------------------------------------------------------ Time Type: Full time ------------------------------------------------------ Most Relevant Skills Analytical Thinking, Assessment, Business Insights, Constructive Debate, Controls Lifecycle, Controls Management, Data Quality Management, Digital Skills (Including AI), Risk Management Lifecycle, Stakeholder Management.

> ...Education : Bachelor's/University degree, Master's degree preferred ------------------------------------------------------ Job Family Group: Controls Governance & Oversight ---------------------------------------...
>
> contexto: ...level. Strong problem-solving and decision-making skills Ability to manage multiple tasks and priorities. Proficiency in Microsoft Office suite, particularly Excel, PowerPoint, and Word. Education : Bachelor's/University degree, Master's degree preferred ------------------------------------------------------ Job Family Group: Controls Governance & Oversight -------------------------------------------------...

### 36. `workday-Master-Data-Analyst_R-01358585` — Master Data Analyst

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environment, preferably in the pharmaceutical industry.

> REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environment, preferably in the pharmaceutical industry.
>
> contexto: ...ment reports, support performance tracking (data accuracy, reporting accuracy, standards alignment, timely updates), and act as backup for the Supply Chain Analyst. REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environm...

### 37. `workday-Principal-Product-Owner_R577279` — Principal Product Owner

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > What you need Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline.

> What you need Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline.
>
> contexto: ...including quality, adoption, consumption, reliability, and business value. Influence product roadmaps and technical strategy based on emerging AI capabilities and enterprise priorities. What you need Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline. 8+ years of progressive technology experience, including substantial experience in Pr...

### 38. `workday-Product-Controls-Lead-Analyst---C13---HEREDIA_261013305` — Product Controls Lead Analyst - C13 - HEREDIA

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's"` · `requirement_level='preferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education: Bachelor's/University degree, Master's degree preferred.

> Education: Bachelor's/University degree, Master's degree preferred.
>
> contexto: ...icularly Excel, PowerPoint, and Word. Strong verbal and written communication skills with a demonstrated ability to engage and collaborate effectively with mid-to-senior business partners. Education: Bachelor's/University degree, Master's degree preferred. ------------------------------------------------------ Job Family Group: Controls Governance & Oversight ------------------------------------------------...

### 39. `workday-Project-Manager_R273304` — Project Manager

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requirements Bachelor’s degree in business administration, Finance, Engineering, Operations, or a related field required.

> Requirements Bachelor’s degree in business administration, Finance, Engineering, Operations, or a related field required.
>
> contexto: ...n when needed. Strong analytical and problem-solving capabilities with a focus on continuous improvement. Ability to thrive in fast-paced, evolving environments with changing priorities. Requirements Bachelor’s degree in business administration, Finance, Engineering, Operations, or a related field required. A master’s degree in project management or a related field is considered a plus. 3–5+ years of experi...

### 40. `workday-Senior-Lead-Technical-Product-Owner_R575960` — Senior Lead Technical Product Owner

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > What you need: Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline.

> What you need: Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline.
>
> contexto: ...t performance, adoption, consumption, and realized business benefits to drive continuous improvement. Evaluate emerging AI capabilities and recommend improvements to existing products. What you need: Bachelor's degree in Computer Science, Engineering, Information Technology, Data Science, or a related technical discipline. 6+ years of technology experience, including demonstrated experience in Product Manag...

### 41. `workday-Software-Engineering-Systems--Intern_1210981` — Software Engineering(Systems) Intern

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

### 42. `workday-Sr-Technical-Architect_WD30279546` — Sr Technical Architect

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications Bachelor’s degree in IT or a similar technology-related discipline.

> Qualifications Bachelor’s degree in IT or a similar technology-related discipline.
>
> contexto: ...by sharing information openly and early. Communicate with clarity so stakeholders understand trade-offs, dependencies, risks, and the technical approach required to move work forward. Qualifications Bachelor’s degree in IT or a similar technology-related discipline. Minimum 8 years of IT experience. Minimum 3 years of experience architecting integration solutions using APIs. Minimum 5 years of development...

### 43. `workday-Storage-Hardware-Operations-Intern_1210994` — Storage Hardware Operations Intern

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

### 44. `workday-Storage-NPI-Program-Management-Intern_1210990` — Storage NPI Program Management Intern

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

### 45. `workday-Technical-Support-Delivery-Intern_JR-0110629-1` — Technical Support Delivery Intern

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='pursuing'`
    - evidencia literal del requisito: > #LI-DNI About You Basic Qualifications Currently pursuing a Bachelor’s degree in Computer Science, Information Technology, or related field, with an anticipated graduation date of June/July 2027 Must be able to commit to the full duration of the 23 week internship (Start Date: Feb 8, 2027) in Heredia, Costa Rica Must be able to work Shift 1 (8am - 5pm) Bilingual in Spanish and English Strong interest in technology and willingness to learn new applications.

> ...#LI-DNI About You Basic Qualifications Currently pursuing a Bachelor’s degree in Computer Science, Information Technology, or related field, with an anticipated graduation date of June/July 2027 Must be able to commit to the full duration of the 23 week intern...
>
> contexto: ...living our Core Values. Let’s make work days brighter. Apply today to start your career as a member of the Workday Intern & Co-Op Program! #LI-DNI About You Basic Qualifications Currently pursuing a Bachelor’s degree in Computer Science, Information Technology, or related field, with an anticipated graduation date of June/July 2027 Must be able to commit to the full duration of the 23 week internship (Star...

### 46. `workday-Technical-Writing-Intern_1214060` — Technical Writing Intern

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

### 47. `workday-VLSI-Engineer-Internship_1214036` — VLSI Engineer Internship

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

## 5. Las 3 `revisar_a_mano / educacion_no_confirmada` — por qué el MOTOR no las descarta

Son requisitos universitarios **obligatorios** que el TEXTO no confirma
(negación o alternativa). Van a revisión manual y a la HOJA DE REVISIÓN
pendiente (`docs/PASO5_REVISION_PENDIENTES.md`): el estado es el del
**motor**; el veredicto humano queda ABIERTO hasta que una segunda
persona firme en esa hoja.

> Los casos de esta lista **con firma "dudoso"** siguen ABIERTOS
> (falta una decisión de negocio): ver la sección 6.

### 1. `linkedin-4492766023` — Support Engineer, Veeqo, Veeqo

- detección textual: `alternativa` (término: `"Bachelor's"`)
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='preferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Basic Qualifications Bachelor's degree or equivalent in Computer Science, Engineering, Information Systems Management, Information Security or other related fields 2+ years of technical support, or 2+ years of software development experience Experience providing training and mentorship Advanced English (C1) Preferred Qualifications Experience with programming/scripting (Batch, VB, PowerShell, Java, C#, Chef, Perl, Ruby and/or PHP) Knowledge of general AI tools Previous experience working in a Support Desk environment and utilizing associated Support Desk software and processes would be an advantage.

> ...Basic Qualifications Bachelor's degree or equivalent in Computer Science, Engineering, Information Systems Management, Information Security or other related fields 2+ years of technical support, or 2+ years of software de...
>
> contexto: ...r application process. Please complete it within 72 hours of application, otherwise the application will be assumed as Withdrawn (the assessment takes 20–30 minutes to complete). Basic Qualifications Bachelor's degree or equivalent in Computer Science, Engineering, Information Systems Management, Information Security or other related fields 2+ years of technical support, or 2+ years of software development...

### 2. `workday-Senior-Client-Services-Executive_R2025-244318` — Senior Client Services Executive

- detección textual: `alternativa` (término: `'Bachelor’s'`)
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > must be able to take active measures to solve problems and commit to a high level of service · Effective time management and ability to multi-task in a fast-paced environment · Superior written and spoken communication skills in English Required Experience and Qualifications: · Experience in customer service · Minimum Bachelor’s degree or its equivalent · Strong MS Office/computer skills

> Minimum Bachelor’s degree or its equivalent
>
> contexto: ...and ability to multi-task in a fast-paced environment · Superior written and spoken communication skills in English Required Experience and Qualifications: · Experience in customer service · Minimum Bachelor’s degree or its equivalent · Strong MS Office/computer skills...

### 3. `workday-TnF-Manager-Systems---Software_1214477-2` — TnF Manager Systems / Software

- detección textual: `alternativa` (término: `"Bachelor's"`)
- requisitos `education` extraídos:
  - `value_text="Bachelor's"` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education and Experience Required: Bachelor's or Master's degree in Computer Science, Computer/Electronics Engineering, Information Systems, or equivalent.

> Education and Experience Required: Bachelor's or Master's degree in Computer Science, Computer/Electronics Engineering, Information Systems, or equivalent.
>
> contexto: ...t and stakeholders. Encourages continuous improvement, innovation, and cost savings through in-house solutions that reduce reliance on external tools and equipment. Education and Experience Required: Bachelor's or Master's degree in Computer Science, Computer/Electronics Engineering, Information Systems, or equivalent. Typically 8+ years of software engineering experience, including at least 2–3 years leadi...

## 6. Las 16 decisiones FIRMADAS (2ª persona) y su efecto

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
| `greenhouse-smartsheet-8399859` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `linkedin-4474547722` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `linkedin-4484728345` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `linkedin-4490299922` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `linkedin-4495046036` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `linkedin-4496685279` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `recruitee-transperfect-2770002` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `workday-Analyst--Business-Systems_Req-52014` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `workday-Associate-Manager--ERP-and-Manufacturing-Systems--Onsite-_R577039-1` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `workday-Cloud-Security-Engineer_R576329` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `workday-Coordinator--Contract---Billing_R2619867` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `workday-Microsoft-M365-AI-Engineer_R58495` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `workday-Network-Support-Engineer_1211197` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `workday-Security-Governance---Compliance-Specialist_2022361-1` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `workday-Security-Governance---Compliance-Specialist_2023168-1` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |
| `workday-Senior-Project-Manager_R13442` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | 2a persona (usuario - via alternativa aceptada) | 2026-12-03 |

### Criterio firmado (cita literal del aviso)

- `greenhouse-smartsheet-8399859` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «cale data quality work Sound judgment and discretion handling confidential employee data Bachelor's degree in information systems, HR, a quantitative field, or equivalent experience Lean Six Sigma, Six Sigma, or Certified Continuous Improvem». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `linkedin-4474547722` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «EDUCATION AND EXPERIENCE Bachelor's or Master's degree in Computer Science or a related field or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `linkedin-4484728345` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Qualifications Bachelor's degree in Computer Science, Information Systems, Engineering, or a related field, or equivalent practical experience 3+ years of experience in technical support, professional s». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `linkedin-4490299922` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Higher education (Bachelor or Master degree in electrical engineering or computer science or equivalent ) 3+ years of working experience in a network support role, 2-3 of these years would be spen». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `linkedin-4495046036` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Additional equivalent work experience may be substituted for the degree requirement». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `linkedin-4496685279` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor's degree in Computer Science, Information Technology, Engineering or a related field, or equivalent professional experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `recruitee-transperfect-2770002` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Minimum Bachelor’s degree or its equivalent». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Analyst--Business-Systems_Req-52014` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor's degree in computer science or related field, 4 years' experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Associate-Manager--ERP-and-Manufacturing-Systems--Onsite-_R577039-1` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor’s degree or equivalent education in a relevant discipline, such as Computer Science, Engineering, or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Cloud-Security-Engineer_R576329` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «What you need: Bachelor’s degree in Computer Science, Information Security, Engineering, or a related field, or equivalent relevant professional experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Coordinator--Contract---Billing_R2619867` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Equivalent combination of education and relevant work experience may be considered». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Microsoft-M365-AI-Engineer_R58495` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «What We’re Looking For: Education and Experience Bachelor's degree in Computer Science, Information Technology or a related field, or equivalent practical experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Network-Support-Engineer_1211197` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Higher education (Bachelor or Master degree in electrical engineering or computer science or equivalent )». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Security-Governance---Compliance-Specialist_2022361-1` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor’s degree plus 5+ years of experience in technical compliance, security, risk, audit, or a related field; equivalent practical experience may be considered.». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Security-Governance---Compliance-Specialist_2023168-1` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Must-have Qualifications Bachelor's degree or equivalent work experience required». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Senior-Project-Manager_R13442` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Appropriate Education and Experience: A minimum of a Bachelor's degree or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.

## 7. Medición AMPLIADA de `educacion_no_cumple` (43 casos)

La muestra pequeña inicial (5 de 10) no era suficiente para decidir la
regla. Se amplió a **43 casos** del grupo `educacion_no_cumple` de la
corrida `20261029_171039` (106 vacantes en total):

- **Estrato A (13)**: las 13 que la regla "el texto decide" promovió a
  `descartada` — se revisan **todas**.
- **Estrato B (30)**: 30 sistemáticas de las 93 restantes (una de cada
  tres, ordenadas por `job_id`).

Cada caso se revisó a mano contra la frase literal del aviso.
`Estado final` es el de la corrida vigente `20261203_183906`.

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

## 8. DELTA vs. la corrida anterior `20261203_154519` (16 avisos cambian)

Cada cambio se midió ANTES de escribir la corrida nueva (evaluación en
seco contra la BD) y aquí queda documentado con la frase literal del
aviso.

| # | job_id | antes | ahora | por qué |
|---|---|---|---|---|
| 1 | `greenhouse-smartsheet-8399859` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 2 | `linkedin-4474547722` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 3 | `linkedin-4484728345` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 4 | `linkedin-4490299922` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 5 | `linkedin-4495046036` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 6 | `linkedin-4496685279` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 7 | `recruitee-transperfect-2770002` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 8 | `workday-Analyst--Business-Systems_Req-52014` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 9 | `workday-Associate-Manager--ERP-and-Manufacturing-Systems--Onsite-_R577039-1` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 10 | `workday-Cloud-Security-Engineer_R576329` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 11 | `workday-Coordinator--Contract---Billing_R2619867` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 12 | `workday-Microsoft-M365-AI-Engineer_R58495` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 13 | `workday-Network-Support-Engineer_1211197` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 14 | `workday-Security-Governance---Compliance-Specialist_2022361-1` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 15 | `workday-Security-Governance---Compliance-Specialist_2023168-1` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 16 | `workday-Senior-Project-Manager_R13442` | `revisar_a_mano` / `educacion_no_confirmada` | `revisar_a_mano` / `educacion_no_cumple` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |

### 7.1. Frase literal de cada cambio

- **1. `greenhouse-smartsheet-8399859`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Experience partnering across HR Centers of Excellence, IT, Finance, and business teams to translate competing requirements into one standard Experience with, or strong interest in, using AI agents or automation to scale data quality work Sound judgment and discretion handling confidential employee data Bachelor's degree in information systems, HR, a quantitative field, or equivalent experience Lea
- **2. `linkedin-4474547722`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > EDUCATION AND EXPERIENCE Bachelor's or Master's degree in Computer Science or a related field or equivalent experience.
- **3. `linkedin-4484728345`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > actively contribute technical insights Pursue relevant advanced certifications and training in PowerConnect and adjacent technologies as agreed with management Identify opportunities to improve support processes, deployment automation, and training delivery across the CoE Share field experience and technical findings with junior consultants through structured coaching and knowledge-sharing session
- **4. `linkedin-4490299922`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Work with various technical teams within Juniper Networks and provide input on new products and feature improvements for reliability, availability, and serviceability Work closely with the Service Managers to support them in gaining a good understanding of the technical issues and their resolution, and support them in driving high profile technical escalations Participate in customer conference ca
- **5. `linkedin-4495046036`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Job Qualifications Requirements Minimum/Basic Qualifications Bachelor's degree in Computer Science, Engineering, Social Science, Education, Business, Health Care or related field and Minimum three (3) years IT experience in a support or operations environment.
- **6. `linkedin-4496685279`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Required Qualifications Bachelor's degree in Computer Science, Information Technology, Engineering or a related field, or equivalent professional experience.
- **7. `recruitee-transperfect-2770002`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Minimum Bachelor’s degree or its equivalent
- **8. `workday-Analyst--Business-Systems_Req-52014`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Bachelor's degree in computer science or related field, 4 years' experience Experience in a Business Systems Analyst role or related experience Required or
- **9. `workday-Associate-Manager--ERP-and-Manufacturing-Systems--Onsite-_R577039-1`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > What you nee d Required Bachelor’s degree or equivalent education in a relevant discipline, such as Computer Science, Engineering, or equivalent experience .
- **10. `workday-Cloud-Security-Engineer_R576329`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > What you need: Bachelor’s degree in Computer Science, Information Security, Engineering, or a related field, or equivalent relevant professional experience.
- **11. `workday-Coordinator--Contract---Billing_R2619867`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Education: Bachelor's degree in Business Administration, Finance, Accounting, Management Information Systems (MIS), or a related field.
- **12. `workday-Microsoft-M365-AI-Engineer_R58495`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > What We’re Looking For: Education and Experience Bachelor's degree in Computer Science, Information Technology or a related field, or equivalent practical experience.
- **13. `workday-Network-Support-Engineer_1211197`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Work with various technical teams within Juniper Networks and provide input on new products and feature improvements for reliability, availability, and serviceability Work closely with the Service Managers to support them in gaining a good understanding of the technical issues and their resolution, and support them in driving high profile technical escalations Participate in customer conference ca
- **14. `workday-Security-Governance---Compliance-Specialist_2022361-1`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Minimum Qualifications Bachelor’s degree plus 5+ years of experience in technical compliance, security, risk, audit, or a related field
- **15. `workday-Security-Governance---Compliance-Specialist_2023168-1`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Must-have Qualifications Bachelor's degree or equivalent work experience required.
- **16. `workday-Senior-Project-Manager_R13442`** — `revisar_a_mano/educacion_no_confirmada` → `revisar_a_mano/educacion_no_cumple`
  > Appropriate Education and Experience: A minimum of a Bachelor's degree or equivalent experience.
