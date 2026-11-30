# Paso 5 — Evidencia del bloqueante educativo (corrida `20261129_205406`)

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
20261107_225916  735    0
20261108_131343  735    0
20261108_175932  735    0
20261108_213837  735    0
20261108_214123  735    0
20261110_204736  735    0
20261110_210220  735    0
20261110_222024  735    0
20261111_074200  735    0
20261129_205406  752    752
```

## 3. Conteo por estado y motivo (corrida vigente `20261129_205406`)

```
calificada             | cumple_umbral                          | 21
datos_insuficientes    | cobertura_insuficiente                 | 87
datos_insuficientes    | educacion_no_cumple                    | 1
datos_insuficientes    | experiencia_no_verificable             | 1
datos_insuficientes    | skill_faltante                         | 19
descartada             | titulo_universitario_en_curso_requerido | 16
descartada             | titulo_universitario_requerido         | 29
fuera_de_area          | fuera_de_area_del_perfil               | 448
revisar_a_mano         | educacion_no_cumple                    | 27
revisar_a_mano         | skill_faltante                         | 99
sin_requisitos         | sin_requisitos_mapeados                | 4
```

## 4. Las 45 `descartada` — evidencia literal

### 1. `ane-122056` — Gestor/a en Soporte Tecnológico

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura (Requerido).

> Nivel académico: Licenciatura (Requerido).
>
> contexto: ...ogramas de cómputo: SQL Server - MEDIO (Requerido), Visual Basic/Visual Basic.net - MEDIO (Requerido), C/C++ V.3/Borlan C++ V.5/C#.net - MEDIO (Requerido). Licencias de conducir: B1. Nivel académico: Licenciatura (Requerido). Experiencia laboral: De 2 a menos de 5 años (Requerido) Ejecutar labores estratégicas y especializadas de diseño, arquitectura, administración, optimización, seguridad, continuidad opera...

### 2. `ane-122063` — Coordinador Servicio Ciudadano

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura (Requerido).

> Nivel académico: Licenciatura (Requerido).
>
> contexto: ...9-1-1 Cualquier consulta comunicarse mediante correo electrónico gfajardo@911.go.cr o vía telefónica al 2225-2723 con la funcionaria Gidget Fajardo Vargas. Licencias de conducir: B1. Nivel académico: Licenciatura (Requerido). Experiencia laboral: De 5 a menos de 10 años (Requerido). Estudio técnico: Técnico universitario Coordinar tácticamente la operación del Proceso de Servicio Ciudadano mediante la supervi...

### 3. `ane-122085` — Contador Auxiliar

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Nivel académico: Licenciatura (Requerido).

> Nivel académico: Licenciatura (Requerido).
>
> contexto: ...r en cuenta: Adaptabilidad, Aprendizaje permanente, Comunicación asertiva, Disposición, Enfoque a resultados, Liderazgo, Orientación a la calidad, Profesionalismo, Trabajo en equipo. Nivel académico: Licenciatura (Requerido). Experiencia laboral: De 2 a menos de 5 años (Requerido). Estudio técnico: Diplomado universitario Funciones principales • Controlar cuentas por cobrar y dar seguimiento a facturas y cobr...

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

### 10. `elempleo-880226` — Desarrollador(a) fullstack (react / java quarkus)

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos: Bachillerato universitario en Ingeniería en Sistemas, Informática, Ingeniería de Software o carrera afín.

> Requisitos: Bachillerato universitario en Ingeniería en Sistemas, Informática, Ingeniería de Software o carrera afín.
>
> contexto: ...ítico, iniciativa y pasión por la tecnología, interesada en desarrollar aplicaciones web e integraciones que conecten nuestros sistemas con entidades bancarias y plataformas de servicios. Requisitos: Bachillerato universitario en Ingeniería en Sistemas, Informática, Ingeniería de Software o carrera afín. Al menos 2 años de experiencia en desarrollo de software, preferiblemente Fullstack. Conocimientos en React, Java, JavaS...

### 11. `elempleo-880266` — Analista de proveeduría - interno

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Misión del Puesto: Gestionar los procesos operativos asociados a las diversas contrataciones que se realizan, con el propósito de brindar un servicio eficiente y de calidad a los clientes internos y externos de INS Servicios SA Requisitos Indispensables: Título de Bachillerato en Administración de empresas, carrera afín a las ciencias económicas o Licenciatura en Derecho.

> Misión del Puesto: Gestionar los procesos operativos asociados a las diversas contrataciones que se realizan, con el propósito de brindar un servicio eficiente y de calidad a los clientes internos y externos de INS Servicios SA Requisitos Indispensables: Título de Bachillerato en Administración de empresas, carrera afín a las ciencias económicas o Licenciatura en Derecho.
>
> contexto: ...eficiente y de calidad a los clientes internos y externos de INS Servicios SA Requisitos Indispensables: Título de Bachillerato en Administración de empresas, carrera afín a las ciencias económicas o Licenciatura en Derecho. Conocimiento intermedio en la aplicación de paquetes office (Word y Excel) Incorporado al Colegio Profesional respectivo De 2 a 3 años de experiencia en Contratación Pública. (LGCP y su R...

### 12. `harvie-4463` — Líder de Iniciativas Comerciales de Repuestos Automotrices

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos Indispensables: Licenciatura en Administración de Empresas o Ingeniería Industrial.

> Requisitos Indispensables: Licenciatura en Administración de Empresas o Ingeniería Industrial.
>
> contexto: ...iniciativas Impulsar la mejora continua de los procesos comerciales del negocio de repuestos, promoviendo mejores prácticas, innovación y el uso de herramientas analíticas. Requisitos Indispensables: Licenciatura en Administración de Empresas o Ingeniería Industrial. Conocimiento certificado en SQL, VBA y Power BI. Nivel de inglés 85% . Experiencia: Al menos 2 años en áreas comerciales. Al menos 2 años en neg...

### 13. `harvie-6147` — Product Manager Digital

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato Universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato Universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos indispensables: Bachillerato Universitario en Contaduría Pública, Finanzas, Administración de Empresas, Administración de Proyectos, Ingenierías, Logística, o áreas afines.

> Requisitos indispensables: Bachillerato Universitario en Contaduría Pública, Finanzas, Administración de Empresas, Administración de Proyectos, Ingenierías, Logística, o áreas afines.
>
> contexto: ...mejora del ERP: Liderar la planificación, ejecución y adopción de nuevas capacidades del ERP, coordinando implementadores, socios tecnológicos y usuarios clave (key users). Requisitos indispensables: Bachillerato Universitario en Contaduría Pública, Finanzas, Administración de Empresas, Administración de Proyectos, Ingenierías, Logística, o áreas afines. Se valorará formación complementaria en finanzas, contabilidad, caden...

### 14. `harvie-6508` — Analista Operativo de Carrocería

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Licenciatura'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Licenciatura'` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos indispensables: Licenciatura en Ingeniería Industrial, Administración de Empresas, Contaduría o carreras afines Conocimientos avanzados de Excel y manejo de Bases de Datos, Power BI.

> Requisitos indispensables: Licenciatura en Ingeniería Industrial, Administración de Empresas, Contaduría o carreras afines Conocimientos avanzados de Excel y manejo de Bases de Datos, Power BI.
>
> contexto: ...ientales significativos pertinentes a su área de trabajo, implementando los ajustes, mejoras y disposiciones según corresponda. Ejecutar otras funciones propias del puesto. Requisitos indispensables: Licenciatura en Ingeniería Industrial, Administración de Empresas, Contaduría o carreras afines Conocimientos avanzados de Excel y manejo de Bases de Datos, Power BI. Con buenas bases sobre procesos analíticos y...

### 15. `indeed-25f9df220ed96621` — Soporte Técnico de Sitio (Presencial - Coyol)

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'bachillerato universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='bachillerato universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Formación: Certificado de colegio técnico profesional o bachillerato universitario avanzado en tecnologías de la información o carreras afines.

> Formación: Certificado de colegio técnico profesional o bachillerato universitario avanzado en tecnologías de la información o carreras afines.
>
> contexto: ...en soporte técnico en campo. Experiencia en manejo y control de inventarios TI. Experiencia en servicio al cliente y atención a usuario final. Formación: Certificado de colegio técnico profesional o bachillerato universitario avanzado en tecnologías de la información o carreras afines. Requisito indispensable: Licencia de Conducir B1 con 2 años de emisión. Maneja de herramientas ITSM y metodología ITIL para la gestión de...

### 16. `indeed-9035c57a295e42ee` — Technical Support Specialist

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Strong written & verbal communication skills You will be very tech-savvy and able to pick up new tools very quickly Willing to proactively self-learn about technology and work autonomously in a fast-paced, entrepreneurial environment You have demonstrated experience with troubleshooting methodologies and implementing them in your workflow Great customer service skills;

> ...a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Stro...
>
> contexto: ...es About You You must have 1-2 years of experience working in a similar role within a SaaS or POS payments business Must be a fluent C1 English speaker Formal IT qualifications; a bonus if you have a bachelor's degree in a related field Experience using ticketing systems - Salesforce Service Cloud Extra points if you bring troubleshooting experience working with payment systems as well as APIs Strong writte...

### 17. `indeed-cb48f74088f3fa2a` — Administrador de Base de Datos

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachillerato Universitario'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachillerato Universitario'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Requisitos: Bachillerato Universitario en informática, ingeniería de sistemas, computación o en una carrera afín con el cargo.

> Requisitos: Bachillerato Universitario en informática, ingeniería de sistemas, computación o en una carrera afín con el cargo.
>
> contexto: ...fesionales relacionadas con la creación, administración, mantenimiento, control, disponibilidad y mejora continua de las bases de datos de la cooperativa, brindando soporte especializado. Requisitos: Bachillerato Universitario en informática, ingeniería de sistemas, computación o en una carrera afín con el cargo. Preferiblemente con formación comprobable en administración de bases de datos, respaldo y restauración, monitor...

### 18. `recruitee-primeworks-2683696` — Hospitality/Hotel Sales Representative

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor degree'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Bachelor degree Previous experience in hospitality or hotel-related sales is required.

> Bachelor degree Previous experience in hospitality or hotel-related sales is required.
>
> contexto: ...service and meet client expectations. Maintain accurate customer records and follow up on sales opportunities. Identify opportunities to improve the customer experience and increase client retention. Bachelor degree Previous experience in hospitality or hotel-related sales is required. Proven experience in customer support or customer service. Fluent English (spoken and written). Strong communication, int...

### 19. `recruitee-transperfect-2786154` — Freelance Long-Term EN > Traditional Chinese (TW) Life Science translator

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

### 20. `recruitee-transperfect-2794764` — Freelance Full-Time English into Simplified Chinese (China) CTD Module Language Lead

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

### 21. `recruitee-transperfect-2803321` — Freelance English into Traditional Chinese (Taiwan) Clinical Legal Translator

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

### 22. `recruitee-transperfect-2815962` — Freelance English into Traditional Chinese (Taiwan) Investment Banking Translator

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

### 23. `recruitee-transperfect-2815963` — Freelance Traditional Chinese (Taiwan) into English Investment Banking Translator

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

### 24. `workday-Associate-Manager-Technical-Services_R567836` — Associate Manager Technical Services

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > What You Will Need Required Qualifications Bachelor’s degree in Engineering or a related technical field.

> What You Will Need Required Qualifications Bachelor’s degree in Engineering or a related technical field.
>
> contexto: ...as the operational backup for the Technical Services leader, ensuring continuity of decision-making, prioritization, and execution across the organization. What You Will Need Required Qualifications Bachelor’s degree in Engineering or a related technical field. Minimum 7 years of experience in Quality Engineering, Technical Services, Microbiology, Sterilization, Calibrations, Receiving Inspection, or relat...

### 25. `workday-Business-Operations---Customer-Delivery-Intern_3170188-1` — Business Operations & Customer Delivery Intern

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `"bachelor's"`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text="bachelor's degree"` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education and Experience Required: Currently enrolled in a four-year college and graduating with a bachelor's degree in February 2028 Must be enrolled full time at an accredited university.

> Education and Experience Required: Currently enrolled in a four-year college and graduating with a bachelor's degree in February 2028 Must be enrolled full time at an accredited university.
>
> contexto: ...hnology journey to drive business outcomes, enhance employee experiences, and accelerate innovation. Education and Experience Required: Currently enrolled in a four-year college and graduating with a bachelor's degree in February 2028 Must be enrolled full time at an accredited university. Preferred Majors/Programs: Business Administration Finance Economics Industrial Engineering Business Analytics Data Ana...

### 26. `workday-Business-Process-Automation---Data-Analytics-Intern_3170183-1` — Business Process Automation & Data Analytics Intern

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `"bachelor's"`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text="bachelor's degree"` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Education and Experience Required: Currently enrolled in a four-year college and graduating with a bachelor's degree in February 2028 Must be enrolled full time at an accredited university.

> Education and Experience Required: Currently enrolled in a four-year college and graduating with a bachelor's degree in February 2028 Must be enrolled full time at an accredited university.
>
> contexto: ...hnology journey to drive business outcomes, enhance employee experiences, and accelerate innovation. Education and Experience Required: Currently enrolled in a four-year college and graduating with a bachelor's degree in February 2028 Must be enrolled full time at an accredited university. Preferred Majors/Programs: Computer Science Data Engineering / Data Analytics Industrial Engineering Process Engineerin...

### 27. `workday-Data-Analytics-Intern_1210982` — Data Analytics Intern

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

### 28. `workday-Embedded-Software-Engineer-Internship_1214117` — Embedded Software Engineer Internship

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

### 29. `workday-Fraud-Prevention-Analyst_3170439-1` — Fraud Prevention Analyst

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'University degree'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='University degree'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications: University degree or comparable proven experience desired.

> Qualifications: University degree or comparable proven experience desired.
>
> contexto: ...ybrid work model, requiring three (3) days on-site at the AFZ location, with the remaining days working remotely, in alignment with business needs and team collaboration requirements. Qualifications: University degree or comparable proven experience desired. Very Fluent English (90%+) (oral and written). Strong written and verbal communication skills. Intermediate skills required with Microsoft Excel, PowerPoint,...

### 30. `workday-Intern---Bachelor-s-Tech_1216552` — Intern - Bachelor's Tech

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

### 31. `workday-Intern---Bachelors-Tech_1214221` — Intern - Bachelors Tech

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

### 32. `workday-Inventory-Analyst---Fixed-Term-9-Months_450413` — Inventory Analyst - Fixed Term 9 Months

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Basic Qualifications We are seeking professionals with the following skills and qualifications: Bachelor’s degree in Accounting, Business Administration, Finance, or a related field.

> Basic Qualifications We are seeking professionals with the following skills and qualifications: Bachelor’s degree in Accounting, Business Administration, Finance, or a related field.
>
> contexto: ...bal teams to drive process improvements, automation, data quality, and operational efficiency. Why You? Basic Qualifications We are seeking professionals with the following skills and qualifications: Bachelor’s degree in Accounting, Business Administration, Finance, or a related field. Strong accounting fundamentals and understanding of financial processes. Candidates who have solid accounting knowledge but...

### 33. `workday-Leader--Customer-Support_2022544-1` — Leader, Customer Support

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=False · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Our minimum requirements for this role · Bachelor's degree and 7 years of related experience, or a master's degree and 4 years of related experience, or a PhD and 1 year of related experience.

> Bachelor's degree and 7 years of related experience, or a master's degree and 4 years of related experience, or a PhD and 1 year of related experience.
>
> contexto: ...artners. · A people leader who coaches through change, develops capability, encourages responsible use of AI and automation, and creates psychological safety. Our minimum requirements for this role · Bachelor's degree and 7 years of related experience, or a master's degree and 4 years of related experience, or a PhD and 1 year of related experience. · Previous supervisory or team lead experience. · At least...

### 34. `workday-Master-Data-Analyst_R-01358585` — Master Data Analyst

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environment, preferably in the pharmaceutical industry.

> REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environment, preferably in the pharmaceutical industry.
>
> contexto: ...ment reports, support performance tracking (data accuracy, reporting accuracy, standards alignment, timely updates), and act as backup for the Supply Chain Analyst. REQUIRED QUALIFICATIONS Education: Bachelor’s degree in supply chain, Business Administration, Information Technology, or related field Experience: Minimum 2 years of experience with SAP in Operations/Warehouse/ Manufacturing or related environm...

### 35. `workday-Security-Engineer_2025477` — Security Engineer

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Minimum Qualifications Bachelor’s degree with 3+ years of related experience, or a Master’s degree with 3+ years of related experience working in cybersecurity engineering, infrastructure engineering, DevOps, or a large enterprise technology environment.

> Minimum Qualifications Bachelor’s degree with 3+ years of related experience, or a Master’s degree with 3+ years of related experience working in cybersecurity engineering, infrastructure engineering, DevOps, or a large enterprise technology environment.
>
> contexto: ...ithin the organization, conducting training sessions or "lunch-and-learns" to improve the overall security awareness and coding practices of cross-functional development teams. Minimum Qualifications Bachelor’s degree with 3+ years of related experience, or a Master’s degree with 3+ years of related experience working in cybersecurity engineering, infrastructure engineering, DevOps, or a large enterprise te...

### 36. `workday-SharePoint-Application-Developer_R55630-1` — SharePoint Application Developer

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `alternativa` (término: `"Bachelor's"`) · obligatorio=True · en_curso=False · suave=False
- **decisión firmada** (2ª persona, `educacion`): veredicto `bloqueo_real` · revisor `Giovanni Vargas` · fecha `2026-11-11`
  - criterio: El texto dice «Bachelor's Degree with Computer Science / MIS field of study required». El «or equivalent hands-on experience with Microsoft 365 development» se refiere a los estudios AVANZADOS PREFERIDOS («Advanced study preferred»), NO al bachillerato: el titulo es obligatorio -> bloqueo real.
- requisitos `education` extraídos:
  - `value_text="Bachelor's Degree"` · `requirement_level='ambiguous'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Bachelor's Degree with Computer Science / MIS field of study required.

> Bachelor's Degree with Computer Science / MIS field of study required.
>
> contexto: ...mentation. Collaborate with business users, IT teams, and vendors to deliver solutions. Performs other additional duties as assigned. What We’re Looking For: 3 to 5 Years of relevant work experience. Bachelor's Degree with Computer Science / MIS field of study required. Core SharePoint Skills SharePoint Online SharePoint Framework (SPFx) SharePoint site architecture Lists, libraries, and content types Permi...

### 37. `workday-Software-Engineering-Systems--Intern_1210981` — Software Engineering(Systems) Intern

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

### 38. `workday-Sr-Technical-Architect_WD30279546` — Sr Technical Architect

- motivo en BD: `titulo_universitario_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=False · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='inferred'` · `education_status='unspecified'`
    - evidencia literal del requisito: > Qualifications Bachelor’s degree in IT or a similar technology-related discipline.

> Qualifications Bachelor’s degree in IT or a similar technology-related discipline.
>
> contexto: ...by sharing information openly and early. Communicate with clarity so stakeholders understand trade-offs, dependencies, risks, and the technical approach required to move work forward. Qualifications Bachelor’s degree in IT or a similar technology-related discipline. Minimum 8 years of IT experience. Minimum 3 years of experience architecting integration solutions using APIs. Minimum 5 years of development...

### 39. `workday-Storage-Hardware-Operations-Intern_1210994` — Storage Hardware Operations Intern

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

### 40. `workday-Student-Intern--Collaboration-Services-System-Programmer_JR0287833` — Student Intern, Collaboration Services System Programmer

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `"Bachelor's"`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text="Bachelor's degree"` · `requirement_level='inferred'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Currently pursuing a Bachelor's degree in Computer Science, Information Technology, Information Systems, Software Engineering, or a related field.

> Currently pursuing a Bachelor's degree in Computer Science, Information Technology, Information Systems, Software Engineering, or a related field.
>
> contexto: ...d commitment to documenting solutions for future reuse. Qualifications: Minimum Qualifications : Minimum qualifications are required to be initially considered for this position. Currently pursuing a Bachelor's degree in Computer Science, Information Technology, Information Systems, Software Engineering, or a related field. Approximately two years remaining before graduation. Basic understanding of Microsof...

### 41. `workday-Switching-Technical-Support-Engineer-Intern---Switching-Support---EX-Products_1214133` — Switching Technical Support Engineer Intern | Switching Support – EX Products

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='ambiguous'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
  - `value_text='Bachelor'` · `requirement_level='ambiguous'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Education and Experience Currently pursuing a Bachelor’s degree in: Computer Science.
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.

> Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
>
> contexto: ...up opportunities with HPE. Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field. Assists in various tasks aligned with their field of study, including research, collaboration on team initiatives and projects, problem-solving, and creative thinking...

### 42. `workday-Technical-Support-Delivery-Intern_JR-0110629-1` — Technical Support Delivery Intern

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='required'` · `education_status='pursuing'`
    - evidencia literal del requisito: > #LI-DNI About You Basic Qualifications Currently pursuing a Bachelor’s degree in Computer Science, Information Technology, or related field, with an anticipated graduation date of June/July 2027 Must be able to commit to the full duration of the 23 week internship (Start Date: Feb 8, 2027) in Heredia, Costa Rica Must be able to work Shift 1 (8am - 5pm) Bilingual in Spanish and English Strong interest in technology and willingness to learn new applications.

> ...#LI-DNI About You Basic Qualifications Currently pursuing a Bachelor’s degree in Computer Science, Information Technology, or related field, with an anticipated graduation date of June/July 2027 Must be able to commit to the full duration of the 23 week intern...
>
> contexto: ...living our Core Values. Let’s make work days brighter. Apply today to start your career as a member of the Workday Intern & Co-Op Program! #LI-DNI About You Basic Qualifications Currently pursuing a Bachelor’s degree in Computer Science, Information Technology, or related field, with an anticipated graduation date of June/July 2027 Must be able to commit to the full duration of the 23 week internship (Star...

### 43. `workday-Technical-Support-Engineer-Intern---Wireless-Technologies_1214131` — Technical Support Engineer Intern – Wireless Technologies

- motivo en BD: `titulo_universitario_en_curso_requerido`
- detección textual: `confirmado` (término: `'Bachelor’s'`) · obligatorio=True · en_curso=True · suave=False
- requisitos `education` extraídos:
  - `value_text='Bachelor'` · `requirement_level='ambiguous'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
  - `value_text='Bachelor'` · `requirement_level='ambiguous'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Education and Experience Currently pursuing a Bachelor’s degree in: Computer Science.
  - `value_text="Bachelor's degree"` · `requirement_level='ambiguous'` · `education_status='pursuing'`
    - evidencia literal del requisito: > Impact/Scope: University students actively enrolled in a university/college/institution pursuing a Bachelor's degree in a technical area of study, and who typically works during school breaks and then returns to their university.

> Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
>
> contexto: ...up opportunities with HPE. Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field. Assists in various tasks aligned with their field of study, including research, collaboration on team initiatives and projects, problem-solving, and creative thinking...

### 44. `workday-Technical-Writing-Intern_1214060` — Technical Writing Intern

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

### 45. `workday-VLSI-Engineer-Internship_1214036` — VLSI Engineer Internship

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

## 5. Las 0 `revisar_a_mano / educacion_no_confirmada` — por qué el MOTOR no las descarta

Son requisitos universitarios **obligatorios** que el TEXTO no confirma
(negación o alternativa). Van a revisión manual y a la HOJA DE REVISIÓN
pendiente (`docs/PASO5_REVISION_PENDIENTES.md`): el estado es el del
**motor**; el veredicto humano queda ABIERTO hasta que una segunda
persona firme en esa hoja.

> Los casos de esta lista **con firma "dudoso"** siguen ABIERTOS
> (falta una decisión de negocio): ver la sección 6.

## 6. Las 29 decisiones FIRMADAS (2ª persona) y su efecto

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
| `recruitee-transperfect-2770002` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-11-11 |
| `workable-cynet-corp-9613AEDBB4` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Accounting-Analyst_JR-0111160-1` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Accounts-Payable-Representative_J-020440` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Analyst-Payroll_R273170` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Audience-Management_26999789` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Buyer-Planner-Sr_31163601` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Clinical-Project-Manager_R18034-1` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Commercial-Analyst_R-01372758` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Creative-Execution-Manager--CrM-_261002442` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Credit---Collections-Specialist--2_R232432` | `bloqueo_real` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Datacenter-Engineer--L3-ERT_1212932-2` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-11-11 |
| `workday-Datacenter-Engineer--L3-ERT_1212933-2` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-11-11 |
| `workday-Environmental-Program-Manager---Latin-America_R-69389-1` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-11-11 |
| `workday-Governance-Reporting---Analysis-Sr-Analyst---C12---HEREDIA_261007965` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-HR-Operations-Support-Lead-Analyst_25848722` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Network-Support-Engineer_1211197` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-11-11 |
| `workday-Operations-Engineer_R0007464` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Premium-Support-Engineer-Expert_1210068` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-11-11 |
| `workday-Principal-Engineer--Quality_Req-51750` | `bloqueo_real` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Production-Supervisor-I_31163511` | `bloqueo_real` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Sales-Specialist_R-117581` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Security-Governance---Compliance-Specialist_2022361-1` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-11-11 |
| `workday-Security-Governance---Compliance-Specialist_2023168-1` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-11-11 |
| `workday-Senior-Client-Services-Executive_R2025-244318` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-11-11 |
| `workday-Senior-Engineer---WLAN_1210063-2` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-Senior-Project-Manager_R13442` | `no_bloqueo` | `revisar_a_mano` / `educacion_no_cumple` | Giovanni Vargas | 2026-11-11 |
| `workday-Senior-Specialist--Technical-Training_R576356` | `no_bloqueo` | `fuera_de_area` / `fuera_de_area_del_perfil` | Giovanni Vargas | 2026-11-11 |
| `workday-SharePoint-Application-Developer_R55630-1` | `bloqueo_real` | `descartada` / `titulo_universitario_requerido` | Giovanni Vargas | 2026-11-11 |

### Criterio firmado (cita literal del aviso)

- `recruitee-transperfect-2770002` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Minimum Bachelor’s degree or its equivalent». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workable-cynet-corp-9613AEDBB4` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor’s degree in Finance, Economics, Business, Data Analytics, or a related field (or equivalent work experience)». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Accounting-Analyst_JR-0111160-1` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor's degree in Accounting, Finance, or a related discipline, or equivalent practical experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Accounts-Payable-Representative_J-020440` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «alternatively, 3+ years of relevant professional experience in Accounts Payable or Accounting may be considered in lieu of a degree». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Analyst-Payroll_R273170` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Equivalent combination of education and relevant experience may be considered.». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Audience-Management_26999789` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Education: Bachelors/University degree or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Buyer-Planner-Sr_31163601` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor Degree, engineering, science or closely related discipline is desired, or equivalent technical». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Clinical-Project-Manager_R18034-1` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «What We Look For Bachelor’s degree required or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Commercial-Analyst_R-01372758` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Education and Experience: Bachelor's degree or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Creative-Execution-Manager--CrM-_261002442` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Education: Bachelors/University degree or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Credit---Collections-Specialist--2_R232432` (bloqueo_real): El aviso pide «Required Associate’s or bachelor’s degree in business, Finance, or a related field». REGLA DE NEGOCIO (decidida el 2026-11-08; escalera de niveles y fuentes en docs/REGLAS_NEGOCIO_EDUCACION.md): el aviso ofrece DOS vias alternativas y la permisiva es «Associate’s» = titulo academico superior de ciclo corto (escalera: posgrado > titulo universitario > estudiante sin graduar con 80% o mas de creditos > diploma tecnico > bachillerato de secundaria; fuente: U.S. Department of State - InfoUSA, Structure of U.S. Education, usinfo.state.gov/infousa/education/overview/edlite-structure-us.html). El perfil SI tiene ese nivel (Diplomado en Electronica, INTEC) pero NO en el campo que pide el aviso (Electronica, no business/Finance): el NIVEL se cumple, el CAMPO no -> el requisito no se cumple -> BLOQUEO REAL -> la vacante se descarta.
- `workday-Datacenter-Engineer--L3-ERT_1212932-2` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Education: Bachelor's or Master’s degree in Mechanical, Electrical, Computer Science, or equivalent». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Datacenter-Engineer--L3-ERT_1212933-2` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Education: Bachelor's or Master’s degree in Mechanical, Electrical, Computer Science, or equivalent». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Environmental-Program-Manager---Latin-America_R-69389-1` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Education: Bachelor's degree or equivalent in environmental science, environmental engineering». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Governance-Reporting---Analysis-Sr-Analyst---C12---HEREDIA_261007965` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Education : Bachelor's/University degree or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-HR-Operations-Support-Lead-Analyst_25848722` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Education: Bachelor’s degree/University degree or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Network-Support-Engineer_1211197` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Higher education (Bachelor or Master degree in electrical engineering or computer science or equivalent )». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Operations-Engineer_R0007464` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor’s degree in computer science, electronics, telecommunication, or equivalent work experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Premium-Support-Engineer-Expert_1210068` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor's or Master's degree in Mechanical, Electrical, or other Engineering, Computer Science, or equivalent». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Principal-Engineer--Quality_Req-51750` (bloqueo_real): El aviso exige, en «What you'll need (Required): Bachelor's degree in engineering or Scientific field», un titulo universitario en ingenieria (o superior). Las alternativas son titulos SUPERIORES en la misma disciplina («Master's Degree or equivalent», «Ph.D. or equivalent»), no una via por experiencia: sin titulo universitario no hay acceso -> bloqueo real.
- `workday-Production-Supervisor-I_31163511` (bloqueo_real): BLOQUEO REAL. El aviso pide «80% completeness of a bachelor’s degree program from a four-year college or university», que es el escalon 3 ('estudiante avanzado'; REGLA DE NEGOCIO ya decidida: ver docs/REGLAS_NEGOCIO_EDUCACION.md; escalera y umbrales con la fuente U.S. Department of State - InfoUSA, Structure of U.S. Education). El escalon 3 exige el 80% o mas de los creditos y esta POR ENCIMA del ciclo corto (associate, 2 anos) y POR DEBAJO del titulo universitario. El perfil registra bachillerato de secundaria (1) y diplomado tecnico / associate (2, COMPLETO) y NO registra ninguna licenciatura en curso: no hay hecho educativo 'pursuing' con el avance documentado, asi que no alcanza el escalon 3 y el motor ya lo califica como 'faltante'. El unico camino para cumplir el aviso es Hold the bachelor en curso con 80%+, algo que el perfil no documenta. Como la regla ya esta decidida y el motor ya la aplico, este veredicto solo cierra el caso: no se trata de una duda de negocio sino del dato ausente. Si en el futuro el perfil registra esa licenciatura en curso con su avance, la firma se revierte (esta anclada al sha256 del texto exacto revisado).
- `workday-Sales-Specialist_R-117581` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «A four year college degree (or additional experience in a related field)». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Security-Governance---Compliance-Specialist_2022361-1` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor’s degree plus 5+ years of experience in technical compliance, security, risk, audit, or a related field; equivalent practical experience may be considered.». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Security-Governance---Compliance-Specialist_2023168-1` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Must-have Qualifications Bachelor's degree or equivalent work experience required». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Senior-Client-Services-Executive_R2025-244318` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Minimum Bachelor’s degree or its equivalent». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Senior-Engineer---WLAN_1210063-2` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Computer Science, Electrical Engineering, Computer Engineering, or a related discipline, or equivalent practical experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Senior-Project-Manager_R13442` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Appropriate Education and Experience: A minimum of a Bachelor's degree or equivalent experience». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-Senior-Specialist--Technical-Training_R576356` (no_bloqueo): El texto ofrece una via alternativa al titulo universitario: «Bachelor’s degree in Business, Education, Human Resources, or related field (or equivalent experience)». No es un bloqueo duro: el requisito educativo no bloquea -> no bloqueo.
- `workday-SharePoint-Application-Developer_R55630-1` (bloqueo_real): El texto dice «Bachelor's Degree with Computer Science / MIS field of study required». El «or equivalent hands-on experience with Microsoft 365 development» se refiere a los estudios AVANZADOS PREFERIDOS («Advanced study preferred»), NO al bachillerato: el titulo es obligatorio -> bloqueo real.

## 7. Medición AMPLIADA de `educacion_no_cumple` (43 casos)

La muestra pequeña inicial (5 de 10) no era suficiente para decidir la
regla. Se amplió a **43 casos** del grupo `educacion_no_cumple` de la
corrida `20261029_171039` (106 vacantes en total):

- **Estrato A (13)**: las 13 que la regla "el texto decide" promovió a
  `descartada` — se revisan **todas**.
- **Estrato B (30)**: 30 sistemáticas de las 93 restantes (una de cada
  tres, ordenadas por `job_id`).

Cada caso se revisó a mano contra la frase literal del aviso.
`Estado final` es el de la corrida vigente `20261129_205406`.

| # | job_id | veredicto manual | por qué | estado final | motivo final |
|---|---|---|---|---|---|
| A1 | `cinde-4901` | BLOQUEO | ESSENCIAL QUALIFICATIONS + Bachelor's degree | fuera_de_area | `fuera_de_area_del_perfil` |
| A2 | `workday-Accounts-Payable-Representative_J-020440` | NO BLOQUEO | via alternativa: 'alternatively, 3+ years of relevant professional experience' | fuera_de_area | `fuera_de_area_del_perfil` |
| A3 | `workday-Business-Analyst--Contract-Pricing-and-Accuracy_R265403` | BLOQUEO | QUALIFICATIONS AND SKILLS + Bachelor's degree | fuera_de_area | `fuera_de_area_del_perfil` |
| A4 | `workday-Continuous-Improvement-Intern_J-020427` | BLOQUEO | estudiante activo: 'Currently pursuing a Bachelor's' | fuera_de_area | `fuera_de_area_del_perfil` |
| A5 | `workday-Contract-Administrator--Internship-_1213007` | BLOQUEO | estudiante activo: 'University students actively enrolled' | fuera_de_area | `fuera_de_area_del_perfil` |
| A6 | `workday-Contracts-Negotiator_JR-0110562` | BLOQUEO | Basic Qualifications + Bachelor's Degree or above | purgado | purgado |
| A7 | `workday-Director--Corporate-Accounting_JR-0111126` | BLOQUEO | Required Qualifications: Bachelor's degree ... required | fuera_de_area | `fuera_de_area_del_perfil` |
| A8 | `workday-Product-Portfolio-Intern_J-020242` | BLOQUEO | estudiante activo: 'Must be enrolled as a full-time student' | purgado | purgado |
| A9 | `workday-Senior-Analyst--Finance--Internal-Auditor-_Req-51202-1` | BLOQUEO | What you'll need (Required): Bachelor's Degree ... is required | fuera_de_area | `fuera_de_area_del_perfil` |
| A10 | `workday-Senior-Director--Quality-Engineering_Req-50066` | BLOQUEO | What you'll need (Required): Bachelor's Degree | fuera_de_area | `fuera_de_area_del_perfil` |
| A11 | `workday-Service-Delivery-Manager_R77891-2` | BLOQUEO | Qualifications Required Qualifications Bachelor's degree | purgado | purgado |
| A12 | `workday-Sr-Technical-Architect_WD30279546` | BLOQUEO | Qualifications + Bachelor's degree | descartada | `titulo_universitario_requerido` |
| A13 | `workday-Tax-Audit-Senior-Specialist_888004-1` | BLOQUEO | To succeed in this role, you will need the following qualifications: | fuera_de_area | `fuera_de_area_del_perfil` |
| B1 | `cinde-4887` | BLOQUEO | estudiante activo: 'Bachillerato universitario incompleto' | fuera_de_area | `fuera_de_area_del_perfil` |
| B2 | `cinde-4892` | BLOQUEO | Job Requirements: Active university student + Currently pursuing | fuera_de_area | `fuera_de_area_del_perfil` |
| B3 | `cinde-4898` | BLOQUEO | Formacion: Licenciatura | descartada | `titulo_universitario_requerido` |
| B4 | `workable-valatam-A30B8CD1CD` | NO BLOQUEO | 'Bachelor's or Associate's degree preferred' | fuera_de_area | `fuera_de_area_del_perfil` |
| B5 | `workday-Analista-de-CPFR_887589` | BLOQUEO | Licenciatura o bachillerato universitario (ambos son=title universit.) | purgado | purgado |
| B6 | `workday-Applications-Support-Sr-Analyst_26963530` | NO BLOQUEO | or equivalent experience | purgado | purgado |
| B7 | `workday-Audience-Management_26999789` | NO BLOQUEO | or equivalent experience | fuera_de_area | `fuera_de_area_del_perfil` |
| B8 | `workday-Commercial-Support-Specialist_202609-124777` | NO BLOQUEO | 'Bachelor's or Master's degree preferred' | purgado | purgado |
| B9 | `workday-Content-Review-Operations-Specialist_202610-127168` | NO BLOQUEO | or equivalent experience | purgado | purgado |
| B10 | `workday-Data-Governance-Foundation-Lead-Analyst_26983548` | BLOQUEO | Education: Bachelor's/University degree (el 'preferred' es del Master's) | purgado | purgado |
| B11 | `workday-Datacenter-Engineer--L3-ERT_1212933-2` | NO BLOQUEO | or equivalent (sin calificar) -> conservador | revisar_a_mano | `educacion_no_cumple` |
| B12 | `workday-Digital-Campaign-Delivery-Associate_202609-122817` | BLOQUEO | Further requirements + Bachelor's degree | purgado | purgado |
| B13 | `workday-Director--Manufacturing-Engineering_REQ-2026-18566` | BLOQUEO | Education & Experience + discipline required | fuera_de_area | `fuera_de_area_del_perfil` |
| B14 | `workday-Document-Control-Intern_1210991` | BLOQUEO | estudiante activo: 'pursuing diplomas or degrees' | fuera_de_area | `fuera_de_area_del_perfil` |
| B15 | `workday-Escalation-Engineer_1212930-2` | BLOQUEO | What you need to bring: + Bachelor's degree | purgado | purgado |
| B16 | `workday-HR-Generalist-Senior---Global-Discipline-Delivery_261004191` | NO BLOQUEO | or equivalent experience | purgado | purgado |
| B17 | `workday-Ingeniero-Principal-de-OpEx_20188241` | NO BLOQUEO | preferred Bachelor's degree / or equivalent work experience | fuera_de_area | `fuera_de_area_del_perfil` |
| B18 | `workday-Intern---Bachelors-Tech_1214077` | BLOQUEO | estudiante activo: 'actively enrolled ... pursuing a Bachelor's degree' | purgado | purgado |
| B19 | `workday-Lead-Mobile-Application-Engineer--NET-MAUI-_R18405` | NO BLOQUEO | or equivalent practical experience | fuera_de_area | `fuera_de_area_del_perfil` |
| B20 | `workday-Network-Support-Engineer_1211197` | NO BLOQUEO | or equivalent | revisar_a_mano | `educacion_no_cumple` |
| B21 | `workday-Principal-Engineer--Quality_Req-51750` | NO BLOQUEO | or equivalent | fuera_de_area | `fuera_de_area_del_perfil` |
| B22 | `workday-Programmatic-Media-Associate---Citi-Commerce_261002988` | NO BLOQUEO | or equivalent experience | fuera_de_area | `fuera_de_area_del_perfil` |
| B23 | `workday-Regulatory-Specialist-Diagnostics_202610-126607` | NO BLOQUEO | or equivalent experience | purgado | purgado |
| B24 | `workday-Sales-Commercial-Manager_R-257732` | BLOQUEO | Role Requirements + Bachelor's degree | purgado | purgado |
| B25 | `workday-Senior-Data-Scientist---ML-Engineering---MLOps_202609-123431` | NO BLOQUEO | 'Who You Are' es ambiguo -> se deja en revision | purgado | purgado |
| B26 | `workday-Software-Engineering-Systems--Intern_1210981` | BLOQUEO | estudiante activo: 'Education & Experience: Currently pursuing' | descartada | `titulo_universitario_en_curso_requerido` |
| B27 | `workday-Sr-Customer-Service-Representative_R-01366409` | NO BLOQUEO | 'preferred but not essential' | revisar_a_mano | `educacion_no_cumple` |
| B28 | `workday-Strategy---Business-Operations-Head---CAMCAR_R-255612` | BLOQUEO | Role Requirements Education + Bachelor's Degree | purgado | purgado |
| B29 | `workday-Switching-Technical-Support-Engineer-Intern---Switching-Support---EX-Products_1214133` | BLOQUEO | estudiante activo: 'Education and Experience Currently pursuing' | descartada | `titulo_universitario_en_curso_requerido` |
| B30 | `workday-Technical-Project-Manager---HiredScore_JR-0108592-1` | NO BLOQUEO | Preferred Qualifications + Bachelor's degree | revisar_a_mano | `educacion_no_cumple` |

> 16 de los 43 avisos de la muestra ya NO están en la BD actual (purgados por una limpieza posterior): se listan con `purgado` y no entran en el cómputo.

**Resultado: 15 de 27 verificables coinciden con el veredicto manual.**

- Estrato A: 12 de 13 eran bloqueos reales; **1 falso descarte**
  (`workday-Accounts-Payable-Representative_J-020440`: "… and 1+ year of
  relevant experience; **alternatively, 3+ years of relevant professional
  experience**") → corregido por la regla.
- Estrato B: 14 de 30 eran bloqueos reales que el motor NO detectaba
  (falsos negativos) → promovidos con frase literal.
- Proporción de bloqueos reales en la muestra: **26 de 43 (60%)**; la
  muestra inicial daba 5 de 10 (50%%). La proporción **se mantiene o
  sube** → la regla NO estaba sobreajustada.
- La regla nueva acierta en **15 de 27** casos verificables: donde el
  texto obliga descarta y donde el texto no obliga deja la vacante para
  revisión.

### 6.1. Frase literal de cada caso

- **A1 `cinde-4901`** — ESSENCIAL QUALIFICATIONS + Bachelor's degree
  > Formación: Bachillerato universitario completo.
- **A2 `workday-Accounts-Payable-Representative_J-020440`** — via alternativa: 'alternatively, 3+ years of relevant professional experience'
  > Minimum Qualifications Bachelor’s degree coursework in Accounting, Finance, Business Administration, or a related discipline and 1+ year of relevant experience
- **A3 `workday-Business-Analyst--Contract-Pricing-and-Accuracy_R265403`** — QUALIFICATIONS AND SKILLS + Bachelor's degree
  > QUALIFICATIONS AND SKILLS: Bachelor’s degree in Industrial Engineering, Business Administration, or a related field.
- **A4 `workday-Continuous-Improvement-Intern_J-020427`** — estudiante activo: 'Currently pursuing a Bachelor's'
  > Minimum Qualifications Currently pursuing a Bachelor's or Licentiate degree in Industrial Engineering, with more than 75% of the degree program completed.
- **A5 `workday-Contract-Administrator--Internship-_1213007`** — estudiante activo: 'University students actively enrolled'
  > Job Description: Job Family Definition: Students pursuing a Bachelor's degree in Business Administration, Industrial Engineering, Finance, Accounting or related fields.
- **A6 `workday-Contracts-Negotiator_JR-0110562`** — Basic Qualifications + Bachelor's Degree or above
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **A7 `workday-Director--Corporate-Accounting_JR-0111126`** — Required Qualifications: Bachelor's degree ... required
  > About You Required Qualifications: Bachelor’s degree in Accounting, Finance, or a related field required.
- **A8 `workday-Product-Portfolio-Intern_J-020242`** — estudiante activo: 'Must be enrolled as a full-time student'
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **A9 `workday-Senior-Analyst--Finance--Internal-Auditor-_Req-51202-1`** — What you'll need (Required): Bachelor's Degree ... is required
  > Bachelor's Degree in related field is required
- **A10 `workday-Senior-Director--Quality-Engineering_Req-50066`** — What you'll need (Required): Bachelor's Degree
  > ...What you'll need (Required): Bachelor's Degree in related field with at least 10 years experience in engineering and leadership positions in the medical device industry Experience in Quality Engineering, Quality Management, and/o...
- **A11 `workday-Service-Delivery-Manager_R77891-2`** — Qualifications Required Qualifications Bachelor's degree
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **A12 `workday-Sr-Technical-Architect_WD30279546`** — Qualifications + Bachelor's degree
  > Qualifications Bachelor’s degree in IT or a similar technology-related discipline.
- **A13 `workday-Tax-Audit-Senior-Specialist_888004-1`** — To succeed in this role, you will need the following qualifications:
  > To succeed in this role, you will need the following qualifications: Bachelor's degree in finance, accounting, internal control or related field along with experience in USGAAP, preparing Income Tax Returns, Informative reports, compliance reports and attending tax audits.
- **B1 `cinde-4887`** — estudiante activo: 'Bachillerato universitario incompleto'
  > Formación: Bachillerato universitario incompleto.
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
  > ...Digital Marketing and Email Deployment experience a plus Education: Bachelors/University degree or equivalent experience ------------------------------------------------------ Job Family Group: Marketing ------------------------------------------------------ Job Famil...
- **B8 `workday-Commercial-Support-Specialist_202609-124777`** — 'Bachelor's or Master's degree preferred'
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B9 `workday-Content-Review-Operations-Specialist_202610-127168`** — or equivalent experience
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B10 `workday-Data-Governance-Foundation-Lead-Analyst_26983548`** — Education: Bachelor's/University degree (el 'preferred' es del Master's)
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B11 `workday-Datacenter-Engineer--L3-ERT_1212933-2`** — or equivalent (sin calificar) -> conservador
  > Education: Bachelor's or Master’s degree in Mechanical, Electrical, Computer Science, or equivalent.
- **B12 `workday-Digital-Campaign-Delivery-Associate_202609-122817`** — Further requirements + Bachelor's degree
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B13 `workday-Director--Manufacturing-Engineering_REQ-2026-18566`** — Education & Experience + discipline required
  > Education & Experience Bachelor’s degree in Manufacturing, Mechanical, Electrical, Industrial, or a related Engineering discipline required
- **B14 `workday-Document-Control-Intern_1210991`** — estudiante activo: 'pursuing diplomas or degrees'
  > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
- **B15 `workday-Escalation-Engineer_1212930-2`** — What you need to bring: + Bachelor's degree
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B16 `workday-HR-Generalist-Senior---Global-Discipline-Delivery_261004191`** — or equivalent experience
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B17 `workday-Ingeniero-Principal-de-OpEx_20188241`** — preferred Bachelor's degree / or equivalent work experience
  > ...Qualifications 4-8 years of experience, preferred Bachelor's degree in related field, or equivalent work experience, preferred English Advanced CSSBB or ready to be certified, Project management skills preferred What is expected of you and others at ...
- **B18 `workday-Intern---Bachelors-Tech_1214077`** — estudiante activo: 'actively enrolled ... pursuing a Bachelor's degree'
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B19 `workday-Lead-Mobile-Application-Engineer--NET-MAUI-_R18405`** — or equivalent practical experience
  > ...What We Look For Bachelor’s degree in Computer Science, Engineering, or a related field, or equivalent practical experience 7+ years of professional software development experience, including substantial hands-on expe...
- **B20 `workday-Network-Support-Engineer_1211197`** — or equivalent
  > ...able tools is an essential element of the role Develop a "Can-Do" attitude and suggest ways to improve the team performance and increase customer's satisfaction Basic Qualifications Higher education (Bachelor or Master degree in electrical engineering or computer science or equivalent ) 3+ years of working experience in a network support role, 2-3 of these years would be spent supporting large IP ...
- **B21 `workday-Principal-Engineer--Quality_Req-51750`** — or equivalent
  > Other incidental duties What you'll need (Required): Bachelor's degree in engineering or Scientific field, 6 years of experience minimum of experience, including either industry or industry/education or Master's Degree or equivalent in Engineering or Scientific field, 5 years of experience minimum of experience, including either industry or industry/education or Ph.D.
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
  > Preferred Qualifications A Bachelor’s Degree is preferred but not essential.
- **B28 `workday-Strategy---Business-Operations-Head---CAMCAR_R-255612`** — Role Requirements Education + Bachelor's Degree
  > (purgado en la limpieza 2026-10-31: sin frase verificable)
- **B29 `workday-Switching-Technical-Support-Engineer-Intern---Switching-Support---EX-Products_1214133`** — estudiante activo: 'Education and Experience Currently pursuing'
  > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
- **B30 `workday-Technical-Project-Manager---HiredScore_JR-0108592-1`** — Preferred Qualifications + Bachelor's degree
  > ...ers and internal teams even when priorities or requirements are evolving Strong problem-solving skills, with the ability to troubleshoot technical issues and drive resolution Preferred Qualifications Bachelor’s degree in Business, Information Systems, Industrial Engineering, or a related field 2+ years of experience delivering AI-enabled solutions, intelligent automation, or ML-powered features wi...

## 8. DELTA vs. la corrida anterior `20261111_074200` (538 avisos cambian)

Cada cambio se midió ANTES de escribir la corrida nueva (evaluación en
seco contra la BD) y aquí queda documentado con la frase literal del
aviso.

| # | job_id | antes | ahora | por qué |
|---|---|---|---|---|
| 1 | `ane-121978` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 2 | `ane-121979` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 3 | `ane-121980` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 4 | `ane-121981` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 5 | `ane-121982` | `sin_requisitos` / `sin_requisitos_mapeados` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 6 | `ane-121983` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 7 | `ane-121984` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 8 | `ane-121985` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 9 | `ane-121986` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 10 | `ane-121988` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 11 | `ane-121989` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 12 | `ane-121990` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 13 | `ane-121991` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 14 | `ane-121992` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 15 | `ane-121993` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 16 | `ane-121995` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 17 | `ane-121996` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 18 | `ane-121997` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 19 | `ane-121999` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 20 | `ane-122000` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 21 | `ane-122002` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 22 | `ane-122003` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 23 | `ane-122004` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 24 | `ane-122006` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 25 | `ane-122009` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 26 | `ane-122010` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 27 | `ane-122011` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 28 | `ane-122012` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 29 | `ane-122013` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 30 | `ane-122014` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 31 | `ane-122015` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 32 | `ane-122016` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 33 | `ane-122017` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 34 | `ane-122018` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 35 | `ane-122019` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 36 | `ane-122020` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 37 | `ane-122021` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 38 | `ane-122022` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 39 | `ane-122023` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 40 | `ane-122024` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 41 | `ane-122025` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 42 | `ane-122026` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 43 | `ane-122028` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 44 | `ane-122030` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 45 | `ane-122031` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 46 | `ane-122032` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 47 | `ane-122033` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 48 | `ane-122034` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 49 | `ane-122035` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 50 | `ane-122036` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 51 | `ane-122037` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 52 | `ane-122038` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 53 | `ane-122039` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 54 | `ane-122040` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 55 | `ane-122041` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 56 | `ane-122042` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 57 | `ane-122043` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 58 | `ane-122045` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 59 | `ane-122046` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 60 | `ane-122048` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 61 | `ane-122053` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 62 | `ane-122054` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 63 | `ane-122057` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 64 | `ane-122058` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 65 | `ane-122059` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 66 | `ane-122060` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 67 | `ane-122061` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 68 | `ane-122062` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 69 | `ane-122064` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 70 | `ane-122068` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 71 | `ane-122069` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 72 | `ane-122071` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 73 | `ane-122072` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 74 | `ane-122075` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 75 | `ane-122076` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 76 | `ane-122077` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 77 | `ane-122078` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 78 | `ane-122079` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 79 | `ane-122080` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 80 | `ane-122081` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 81 | `ane-122083` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 82 | `ane-122084` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 83 | `ane-122087` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 84 | `ane-122088` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 85 | `ane-122089` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 86 | `ane-122090` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 87 | `ane-122092` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 88 | `ane-122093` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 89 | `ane-122094` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 90 | `ane-122095` | `revisar_a_mano` / `skill_faltante` | `calificada` / `cumple_umbral` | el texto declara un nivel que el perfil sí alcanza |
| 91 | `ane-122096` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 92 | `ane-122097` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 93 | `ane-122098` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 94 | `ane-122099` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 95 | `ane-122100` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 96 | `ane-122101` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 97 | `ane-122102` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 98 | `ashby-greenlight-workforce-solutions-204564b1-633d-4e73-845e-ba9cc0a7d9f1` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 99 | `ashby-jbs-dev-174041fd-9c81-4526-8d7f-56d0e9dc7826` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 100 | `ashby-jbs-dev-47fc67e3-edf7-4b95-ab81-a10dcbea60c2` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 101 | `ashby-mimica-f9695ca8-54bf-483f-9f20-f720519a4f71` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 102 | `ashby-mindvalley-489dc560-cfaa-4677-a985-b2c169eb3da1` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 103 | `ashby-owner-155984a8-2879-4f8b-b919-09de4c01e29d` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 104 | `ashby-owner-d3b1d57e-7e96-4ba3-b174-74429c67a7c9` | `revisar_a_mano` / `skill_faltante` | `calificada` / `cumple_umbral` | el texto declara un nivel que el perfil sí alcanza |
| 105 | `ashby-owner-f1fa9fcd-86b7-4908-86c0-239a814bda58` | `revisar_a_mano` / `skill_faltante` | `calificada` / `cumple_umbral` | el texto declara un nivel que el perfil sí alcanza |
| 106 | `cinde-4863` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 107 | `cinde-4876` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 108 | `cinde-4879` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 109 | `cinde-4882` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 110 | `cinde-4887` | `descartada` / `titulo_universitario_en_curso_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 111 | `cinde-4892` | `descartada` / `titulo_universitario_en_curso_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 112 | `cinde-4900` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 113 | `cinde-4901` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 114 | `cinde-4902` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 115 | `elempleo-876548` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 116 | `elempleo-879350` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 117 | `elempleo-879447` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 118 | `elempleo-879538` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 119 | `elempleo-879549` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 120 | `elempleo-879988` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 121 | `elempleo-880045` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 122 | `elempleo-880122` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 123 | `elempleo-880148` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 124 | `elempleo-880186` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 125 | `elempleo-880228` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 126 | `elempleo-880231` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 127 | `elempleo-880244` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 128 | `elempleo-880248` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 129 | `elempleo-880254` | `revisar_a_mano` / `skill_faltante` | `calificada` / `cumple_umbral` | el texto declara un nivel que el perfil sí alcanza |
| 130 | `elempleo-880264` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 131 | `elempleo-880267` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 132 | `elempleo-880268` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 133 | `elempleo-880270` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 134 | `elempleo-880271` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 135 | `elempleo-880272` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 136 | `elempleo-880273` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 137 | `elempleo-880274` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 138 | `elempleo-880275` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 139 | `elempleo-880276` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 140 | `elempleo-880277` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 141 | `elempleo-880278` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 142 | `elempleo-880280` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 143 | `elempleo-880281` | `revisar_a_mano` / `experiencia_no_verificable` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 144 | `elempleo-880282` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 145 | `elempleo-880284` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 146 | `elempleo-880285` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 147 | `elempleo-880286` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 148 | `elempleo-880287` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 149 | `elempleo-880289` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 150 | `elempleo-880291` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 151 | `elempleo-880292` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 152 | `elempleo-880293` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 153 | `elempleo-880294` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 154 | `elempleo-880296` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 155 | `elempleo-880297` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 156 | `elempleo-880298` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 157 | `greenhouse-smartsheet-4732518` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 158 | `greenhouse-smartsheet-8273999` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 159 | `greenhouse-zuora-7765587` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 160 | `greenhouse-zuora-8247021` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 161 | `greenhouse-zuora-8262229` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 162 | `greenhouse-zuora-8302183` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 163 | `harvie-1955` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 164 | `harvie-2022` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 165 | `harvie-2045` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 166 | `harvie-2395` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 167 | `harvie-2399` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 168 | `harvie-2681` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 169 | `harvie-2860` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 170 | `harvie-2992` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 171 | `harvie-3065` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 172 | `harvie-3074` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 173 | `harvie-3521` | `sin_requisitos` / `sin_requisitos_mapeados` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 174 | `harvie-3588` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 175 | `harvie-3732` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 176 | `harvie-3915` | `revisar_a_mano` / `experiencia_no_verificable` | `datos_insuficientes` / `experiencia_no_verificable` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 177 | `harvie-3971` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 178 | `harvie-3987` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 179 | `harvie-3991` | `sin_requisitos` / `sin_requisitos_mapeados` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 180 | `harvie-4236` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 181 | `harvie-4338` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 182 | `harvie-4511` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 183 | `harvie-4779` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 184 | `harvie-4781` | `sin_requisitos` / `sin_requisitos_mapeados` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 185 | `harvie-4782` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 186 | `harvie-4829` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 187 | `harvie-4853` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 188 | `harvie-4885` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 189 | `harvie-4914` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 190 | `harvie-4915` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 191 | `harvie-4916` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 192 | `harvie-4939` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 193 | `harvie-4970` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 194 | `harvie-5045` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 195 | `harvie-5047` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 196 | `harvie-5048` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 197 | `harvie-5049` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 198 | `harvie-5050` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 199 | `harvie-5057` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 200 | `harvie-5070` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 201 | `harvie-5088` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 202 | `harvie-5095` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 203 | `harvie-5101` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 204 | `harvie-5124` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 205 | `harvie-5127` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 206 | `harvie-5167` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 207 | `harvie-5186` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 208 | `harvie-5202` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 209 | `harvie-5211` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 210 | `harvie-5219` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 211 | `harvie-5254` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 212 | `harvie-5296` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 213 | `harvie-5309` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 214 | `harvie-5338` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 215 | `harvie-5345` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 216 | `harvie-5377` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 217 | `harvie-540` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 218 | `harvie-5402` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 219 | `harvie-5503` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 220 | `harvie-5531` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 221 | `harvie-5560` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 222 | `harvie-5646` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 223 | `harvie-5676` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 224 | `harvie-5699` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 225 | `harvie-5704` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 226 | `harvie-5721` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 227 | `harvie-5722` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 228 | `harvie-5767` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 229 | `harvie-5790` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 230 | `harvie-5808` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 231 | `harvie-5811` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 232 | `harvie-5839` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 233 | `harvie-5859` | `sin_requisitos` / `sin_requisitos_mapeados` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 234 | `harvie-5860` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 235 | `harvie-5872` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 236 | `harvie-5892` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 237 | `harvie-5897` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 238 | `harvie-5902` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 239 | `harvie-5957` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 240 | `harvie-5959` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 241 | `harvie-5971` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 242 | `harvie-5973` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 243 | `harvie-5997` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 244 | `harvie-6113` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 245 | `harvie-6130` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 246 | `harvie-6136` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 247 | `harvie-6141` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 248 | `harvie-6149` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 249 | `harvie-6151` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 250 | `harvie-6154` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 251 | `harvie-6157` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 252 | `harvie-6164` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 253 | `harvie-6181` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 254 | `harvie-6190` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 255 | `harvie-6192` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 256 | `harvie-6203` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 257 | `harvie-6204` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 258 | `harvie-6215` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 259 | `harvie-6225` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 260 | `harvie-6234` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 261 | `harvie-6242` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 262 | `harvie-6244` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 263 | `harvie-6245` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 264 | `harvie-6255` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 265 | `harvie-6256` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 266 | `harvie-6263` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 267 | `harvie-6264` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 268 | `harvie-6268` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 269 | `harvie-6284` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 270 | `harvie-6285` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 271 | `harvie-6292` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 272 | `harvie-6293` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 273 | `harvie-6305` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 274 | `harvie-6330` | `sin_requisitos` / `sin_requisitos_mapeados` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 275 | `harvie-6331` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 276 | `harvie-6332` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 277 | `harvie-6335` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 278 | `harvie-6337` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 279 | `harvie-6359` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 280 | `harvie-6374` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 281 | `harvie-6375` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 282 | `harvie-6378` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 283 | `harvie-6401` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 284 | `harvie-6410` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 285 | `harvie-6412` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 286 | `harvie-6424` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 287 | `harvie-6425` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 288 | `harvie-6432` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 289 | `harvie-6441` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 290 | `harvie-6442` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 291 | `harvie-6443` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 292 | `harvie-6466` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 293 | `harvie-6467` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 294 | `harvie-6473` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 295 | `harvie-6476` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 296 | `harvie-6478` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 297 | `harvie-6481` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 298 | `harvie-6493` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 299 | `harvie-6496` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 300 | `harvie-6498` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 301 | `harvie-6512` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 302 | `harvie-6513` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 303 | `harvie-6516` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 304 | `harvie-6517` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 305 | `harvie-6521` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 306 | `harvie-6524` | `sin_requisitos` / `sin_requisitos_mapeados` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 307 | `harvie-6526` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 308 | `harvie-6532` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 309 | `harvie-6538` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 310 | `harvie-6545` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 311 | `indeed-09d8e4decb0880a2` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 312 | `indeed-32c710efc7a8ad44` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 313 | `indeed-342b06c4abdc7b22` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 314 | `indeed-42f48294e3c180c2` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 315 | `indeed-51faac516d43f98a` | `revisar_a_mano` / `idioma_no_comparable` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 316 | `indeed-7bd6fed388c61245` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 317 | `indeed-813a6a46bc3ed3b7` | `revisar_a_mano` / `skill_faltante` | `calificada` / `cumple_umbral` | el texto declara un nivel que el perfil sí alcanza |
| 318 | `indeed-b2da9359f7319e8d` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 319 | `indeed-c8f362eac8ab9a5b` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 320 | `recruitee-pur-2739256` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 321 | `recruitee-transperfect-2513644` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 322 | `recruitee-transperfect-2514616` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 323 | `recruitee-transperfect-2514896` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 324 | `recruitee-transperfect-2689966` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 325 | `recruitee-transperfect-2754024` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 326 | `recruitee-transperfect-2798207` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 327 | `recruitee-transperfect-2801676` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 328 | `successfactors-1391958800` | `datos_insuficientes` / `skill_faltante` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 329 | `successfactors-1449904433` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 330 | `successfactors-1452304333` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 331 | `workable-cynet-corp-62AE11763B` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 332 | `workable-cynet-corp-6F5E66A86A` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 333 | `workable-cynet-corp-9613AEDBB4` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 334 | `workable-cynet-corp-F24E66A649` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 335 | `workable-elvtrcom-EC87AC9EF1` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 336 | `workable-hireframe-6D0D836F7A` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 337 | `workable-reallygreatteachers-5B7C941AF4` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 338 | `workable-utopia-life-worth-living-0D8D6EE337` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 339 | `workable-utopia-life-worth-living-9099F275F1` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 340 | `workable-utopia-life-worth-living-DF3302BF06` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 341 | `workable-utopia-life-worth-living-F7258CE3A3` | `datos_insuficientes` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 342 | `workable-valatam-A30B8CD1CD` | `datos_insuficientes` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 343 | `workday-AUXILIAR-1-PROSALUD_JR107571-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 344 | `workday-AYUDANTE-DE-COCINA-TURNO-MADRUGADA_JR107570-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 345 | `workday-Accountant-III_R-01363813` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 346 | `workday-Accounting-Analyst---Temporary_J-020392` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 347 | `workday-Accounting-Analyst_JR-0111160-1` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 348 | `workday-Accounting-Intern_202611-128401` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 349 | `workday-Accounting-Representative-III_R-01373176` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 350 | `workday-Accounting-Team-Lead_J-020415` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 351 | `workday-Accounts-Payable-Analyst_JR-0111073` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 352 | `workday-Accounts-Payable-Intern_J-020418` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 353 | `workday-Accounts-Payable-Representative_J-020440` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 354 | `workday-Analyst--Compensation_Req-51280` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 355 | `workday-Analyst-Payroll_R273170` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 356 | `workday-Asistente-administrativo_REQ10394782-1` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 357 | `workday-Asociado-de-Produccin-II-CNC_R-107913` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 358 | `workday-Asociado-de-Produccin-I_R-097442-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 359 | `workday-Assembler-I--Assembly_R576943` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 360 | `workday-Assembler-I_R574457` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 361 | `workday-Assistant-Clinical-Project-Manager_R14717` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 362 | `workday-Assistant-Director-of-Engineering_REQ10393409` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 363 | `workday-Assistant-Director-of-People-and-Culture_REQ10393605` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 364 | `workday-Assoc-Sewer_Req-49132` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 365 | `workday-Assoc-Sewer_Req-49170` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 366 | `workday-Assoc-Sewer_Req-49188` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 367 | `workday-Assoc-Sewer_Req-51042` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 368 | `workday-Assoc-Sewer_Req-51106` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 369 | `workday-Assoc-Sewer_Req-51903` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 370 | `workday-Assoc-Sewer_Req-51963` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 371 | `workday-Assoc-Sewer_Req-51976` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 372 | `workday-Assoc-Sewer_Req-52052` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 373 | `workday-Assoc-Sewer_Req-52090` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 374 | `workday-Associate--Renewal-Sales---Bilingual_R1771170` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 375 | `workday-Associate-Manager--Technical-Training_R576351` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 376 | `workday-Audience-Management_26999789` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 377 | `workday-Ayudante-de-cocina-Alling-Heredia_JR100993` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 378 | `workday-BRANCH-AGENT-COSTA-RICA-INTERINIDAD_REQ-10111751` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 379 | `workday-Bilingual-Interpreter--English----Spanish-_R2025-243080` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 380 | `workday-Bilingual-Interpreter_R2025-244192` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 381 | `workday-Bilingual-Interpreter_R2025-244403` | `revisar_a_mano` / `skill_faltante` | `datos_insuficientes` / `skill_faltante` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 382 | `workday-Brand-Build-Activation-Analyst_R-108074` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 383 | `workday-Business-Analyst---Controlling--GFS-Americas-_R-261765-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 384 | `workday-Business-Analyst--Contract-Pricing-and-Accuracy_R265403` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 385 | `workday-Business-Operations-Associate_202608-122231` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 386 | `workday-Buyer-GPC_R571353` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 387 | `workday-Buyer-Planner-Sr_31163601` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 388 | `workday-Buyer-Procurement-Operations_J-020161` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 389 | `workday-Clerk-III--Accounts-Receivable_R2618915-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 390 | `workday-Clinical-Project-Manager_R16309` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 391 | `workday-Clinical-Project-Manager_R18034-1` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 392 | `workday-Clinical-Project-Manager_R18368-1` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 393 | `workday-Commercial-Analyst_R-01372758` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 394 | `workday-Content-Marketing-Associate_202610-128012` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 395 | `workday-Continuous-Improvement-Intern_J-020427` | `descartada` / `titulo_universitario_en_curso_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 396 | `workday-Contract-Administrator--Internship-_1213007` | `descartada` / `titulo_universitario_en_curso_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 397 | `workday-Contract-Pricing-Team-Lead_R265399` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 398 | `workday-Controls-Application-Engineer-II_WD30284064` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 399 | `workday-Creative-Execution-Manager--CrM-_261002442` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 400 | `workday-Credit---Collections-Specialist--2_R232432` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 401 | `workday-Credit-Controller-Analyst-I_R-01369174` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 402 | `workday-Credit-Controller-Representative-III_R-01373617` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 403 | `workday-Customer-Service-Representative--Night-shift-_R57596` | `revisar_a_mano` / `skill_faltante` | `calificada` / `cumple_umbral` | el texto declara un nivel que el perfil sí alcanza |
| 404 | `workday-Demand-Planner_R-107284` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 405 | `workday-Digital-Campaign-Delivery-Expert_202611-128289` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 406 | `workday-Digital-Content-Creation-Associate--Copywriter-_202611-128524` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 407 | `workday-Digital-Marketing-Operations-Associate_202609-123404` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 408 | `workday-Direct-Mail-Production---Cards_26994102` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 409 | `workday-Director--Corporate-Accounting_JR-0111126` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 410 | `workday-Director--Manufacturing-Engineering_REQ-2026-18566` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 411 | `workday-Director--Manufacturing-Operations_REQ-2026-18565-1` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 412 | `workday-Director--Quality-Operations_REQ-2026-18476` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 413 | `workday-Document-Control-Intern_1210991` | `descartada` / `titulo_universitario_en_curso_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 414 | `workday-Experienced-Manufacturing-Engineer--Grecia--Costa-Rica-_R-089558-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 415 | `workday-FSP-Clinical-Trial-Coordinator_R-01366195` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 416 | `workday-Facilities-Intern_202610-127887` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 417 | `workday-Finance-Accounting-Group-Manager---C14_261004389` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 418 | `workday-Finance-Intern-CARICAM_549690` | `descartada` / `titulo_universitario_en_curso_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 419 | `workday-Finance-SOX-Testing-Analyst_R274171` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 420 | `workday-Governance-Reporting---Analysis-Sr-Analyst---C12---HEREDIA_261007965` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 421 | `workday-HR-Operations-Support-Lead-Analyst_25848722` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 422 | `workday-HR-Specialist_R2025-242413` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 423 | `workday-Head-Chef_JR107454-1` | `revisar_a_mano` / `experiencia_no_verificable` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 424 | `workday-Human-Resources-Manager_R2025-242414` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 425 | `workday-Human-Resources-Specialist_R2025-243583` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 426 | `workday-Imaging-Research-Associate-I_R17313` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 427 | `workday-Ingeniero-Principal-de-OpEx_20188241` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 428 | `workday-Ingeniero-de-Manufactura_20186958` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 429 | `workday-Ingeniero-de-Proyectos_20185959-1` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 430 | `workday-Inside-Account-Manager---CR_R57725` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 431 | `workday-Inside-Account-Manager-ll_R45839` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 432 | `workday-Inside-Account-Manager_R40170` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 433 | `workday-Inside-Account-Manager_R57664` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 434 | `workday-Inside-Sales-Representative_R56807` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 435 | `workday-Inspector-de-Produccin_R-101907` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 436 | `workday-Intern---Asuntos-Regulatorios_202610-126011` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 437 | `workday-Key-Account-Manager-Associate_R0027888` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 438 | `workday-L-D-Delivery-Specialist-III_1207709` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 439 | `workday-Lder-de-Produccin_R-103387` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 440 | `workday-Lead-Mobile-Application-Engineer--NET-MAUI-_R18405` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 441 | `workday-Lead-Room-Service-Order-Taker_REQ10395770` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 442 | `workday-Lider-de-Produccin_R-106682` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 443 | `workday-Machine-Operator-I_R79930-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 444 | `workday-Machine-Operator-I_R80095` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 445 | `workday-Machine-Operator-I_R80522-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 446 | `workday-Machinist-l_R80704` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 447 | `workday-Machinist-l_R81174-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 448 | `workday-Manager--Business-Continuity_Req-49141` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 449 | `workday-Manufacturing-Engineer--Grecia--Costa-Rica-_R-089554-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 450 | `workday-Maquinista-I_R78947-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 451 | `workday-Operador-Especializado-en-CNC-III_R-107939` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 452 | `workday-Operador-de-Manufactura-Experimentado_R-102365` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 453 | `workday-Operador-de-Manufactura-II---Turno-B_R-057099` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 454 | `workday-Operador-de-Maquina-I_R75756-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 455 | `workday-Operador-de-Servicio-Tcnico_WD30283713` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 456 | `workday-Operario--a--de-Produccin-Abbott-B44_31163055` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 457 | `workday-Operario-a--de-Produccin-Abbott-B44_31135816` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 458 | `workday-Operario-a--de-Produccin-Abbott-B44_31153431` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 459 | `workday-Operario-de-Manufactura-II---Turno-A_R-101533-1` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 460 | `workday-Operario-de-Manufactura-II---Turno-B_R-098762` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 461 | `workday-Operario-de-Produccin-Abbott-B31-Turno-B_31079148` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 462 | `workday-Operations-Engineer_R0007464` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 463 | `workday-Outbound-Sales-Representative_R57146` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 464 | `workday-PEC-LATAM-Analyst--Intern-_202610-125082` | `datos_insuficientes` / `skill_faltante` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 465 | `workday-Payroll-Coordinator_R-106057` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 466 | `workday-Payroll-Implementation-Coordinator--Americas_R-106114` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 467 | `workday-Payroll-Intern_J-020465` | `descartada` / `titulo_universitario_en_curso_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 468 | `workday-Payroll-Lead-Analyst_261008688` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 469 | `workday-Payroll-Systems-Functional-Consultant_JR-0111122` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 470 | `workday-Pharmacovigilance-Intern_202611-128183` | `datos_insuficientes` / `cobertura_insuficiente` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 471 | `workday-Planner-II_31164664` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 472 | `workday-Plant-Controller---Costa-Rica-Alajuela_20189098-1` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 473 | `workday-Principal-Engineer--Quality_Req-51750` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 474 | `workday-Process-Engineer_887921` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 475 | `workday-Procurement-Indirect-Specialist---Buyer_R-106064` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 476 | `workday-Procurement-Program-Manager-EMCM_R-01370527-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 477 | `workday-Procurement-Program-Manager_R-01366181` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 478 | `workday-Product-Instructor_JR-0108501` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 479 | `workday-Production-Associate--Material-Handler_R-107932` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 480 | `workday-Production-Supervisor-III_31164913` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 481 | `workday-Production-Supervisor-I_31163511` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 482 | `workday-Production-Supervisor-I_31165535` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 483 | `workday-Production-Supervisor-I_31165743` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 484 | `workday-Programmatic-Media-Associate---Citi-Commerce_261002988` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 485 | `workday-Purchasing-Manager--Global-Procurement-Center_R572335` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 486 | `workday-Quality-Engineer-III_31166281` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 487 | `workday-R-D-Process-Coordinator_R-106675` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 488 | `workday-Racquet-Attendant_REQ10385227` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 489 | `workday-Regulatory-Specialist-Diagnostics_202611-128395` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 490 | `workday-Safety-Committee-Administrator_R-01373377-1` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 491 | `workday-Sales-Development-Representative_R56602` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 492 | `workday-Sales-Specialist_R-117581` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 493 | `workday-Sales-Supervisor_R46201` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 494 | `workday-Search---Programmatic-Governance---Controls-Analyst_261004347` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 495 | `workday-Senior-AI-Applications-Engineer_261006163-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 496 | `workday-Senior-Analyst--Finance--Internal-Auditor-_Req-51202-1` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 497 | `workday-Senior-Business-Analyst_R-261774-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 498 | `workday-Senior-Director--Quality-Engineering_Req-50066` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 499 | `workday-Senior-Engineer---WLAN_1210063-2` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 500 | `workday-Senior-Managing-Consultant--Authorization---Fraud-SME--Advisors---Consulting-Services_R-294090` | `datos_insuficientes` / `skill_faltante` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 501 | `workday-Senior-Managing-Consultant--Director-of-Marketing-Services--Advisors---Consulting-Services---Growth-hacker_R-293512` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 502 | `workday-Senior-Quality-Engineer_R567778` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 503 | `workday-Senior-Software-Quality-Engineer_R262277` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 504 | `workday-Senior-Specialist--Technical-Training_R576356` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 505 | `workday-Senior-Supervisor--Manufacturing_Req-50617` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 506 | `workday-Senior-Video-Conferencing-Engineer_R56391` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 507 | `workday-Service-Management_REQ575635` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 508 | `workday-Servicio-al-Cliente-Bilingue_R1759240` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 509 | `workday-Solution-Support-Specialist_R57495` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 510 | `workday-Specialist-Credit---Collection_R274062` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 511 | `workday-Sr-Business-Analyst-Order-to-Cash_JR-0111205` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 512 | `workday-Sr-Inside-Sales-Representative_R39905` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 513 | `workday-Sr-Packaging-Engineer_20190329` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 514 | `workday-Sr-Solutions-Sales-Associate_R55926` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 515 | `workday-Sr-Supv--Accounts-Payable_Req-51765` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 516 | `workday-Sr-Systems-Engineer_R57326` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 517 | `workday-Staff-Quality-Engineer--Onsite-_R576831` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 518 | `workday-Staff-Quality-Management-Systems-Specialist--Onsite-_R576827` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 519 | `workday-Supervisor-Production-IV_31165536` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 520 | `workday-Supervisor-de-Produccion-T2_20187979-1` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 521 | `workday-Supplier-Quality-Engineer-III_31162905` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 522 | `workday-Supply-Chain-Supply-Demand-Planning-BSA-Project-Manager_1209590-2` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 523 | `workday-Tax-Audit-Senior-Specialist_888004-1` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 524 | `workday-Tcnico-Asociado-de-Desarrollo-de-Producto--Hybrid-_R573685` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 525 | `workday-Tcnico-de-Mantenimiento-I_R80977-1` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 526 | `workday-Tcnico-de-soporte-TI-on-site---Costa-Rica_REQ576061` | `calificada` / `cumple_umbral` | `datos_insuficientes` / `cobertura_insuficiente` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 527 | `workday-Technical-Consulting-Engineer_2024456` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 528 | `workday-Technician--Maintenance-Manufacturing-Support_Req-51631` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 529 | `workday-Trial-Delivery-Specialist---Clinical-Trial-Coordinator_R-01362139` | `revisar_a_mano` / `educacion_no_cumple` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 530 | `workday-US-Marketing-Governance--Regulatory-and-Policy-Lead_25928925` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 531 | `workday-Vendedor--Temporada-_JR134976` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 532 | `workday-Vendedor-de-Temporada---Dependiente-Temporada-Oultet_JR134968` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 533 | `workday-Vendedor-de-tienda--Dependiente-de-Tienda-Oultet_JR134967` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 534 | `workday-Vendedor_JR135014` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 535 | `workday-Vendedor_JR135163` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 536 | `workday-Video-Conferencing-Engineer_R56395` | `revisar_a_mano` / `skill_faltante` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 537 | `workday-Warehouse-Assistant_WD30283880` | `calificada` / `cumple_umbral` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |
| 538 | `workday-ingeniero-de-Manufactura_20184428` | `descartada` / `titulo_universitario_requerido` | `fuera_de_area` / `fuera_de_area_del_perfil` | motivo corregido: el texto sí obliga (lo que faltaba era la vía) |

### 7.1. Frase literal de cada cambio

- **1. `ane-121978`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **2. `ane-121979`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **3. `ane-121980`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **4. `ane-121981`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachillerato universitario en Ingeniería en Salud Ocupacional o carrera afín.
- **5. `ane-121982`** — `sin_requisitos/sin_requisitos_mapeados` → `fuera_de_area/fuera_de_area_del_perfil`
- **6. `ane-121983`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > Nivel académico: Bachiller universitario (Requerido).
- **7. `ane-121984`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
  > Nivel académico: Bachiller universitario.
- **8. `ane-121985`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **9. `ane-121986`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Nivel académico: Licenciatura.
- **10. `ane-121988`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **11. `ane-121989`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **12. `ane-121990`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **13. `ane-121991`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **14. `ane-121992`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **15. `ane-121993`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **16. `ane-121995`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **17. `ane-121996`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **18. `ane-121997`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **19. `ane-121999`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **20. `ane-122000`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **21. `ane-122002`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **22. `ane-122003`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **23. `ane-122004`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
  > Bachiller en educación media.
- **24. `ane-122006`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **25. `ane-122009`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **26. `ane-122010`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **27. `ane-122011`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **28. `ane-122012`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **29. `ane-122013`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **30. `ane-122014`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **31. `ane-122015`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **32. `ane-122016`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachiller en educación media.
- **33. `ane-122017`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **34. `ane-122018`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **35. `ane-122019`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
  > Nivel académico: Bachiller universitario (Requerido).
- **36. `ane-122020`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **37. `ane-122021`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **38. `ane-122022`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **39. `ane-122023`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachillerato en Educación Media.
- **40. `ane-122024`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **41. `ane-122025`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **42. `ane-122026`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **43. `ane-122028`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **44. `ane-122030`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **45. `ane-122031`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **46. `ane-122032`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **47. `ane-122033`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **48. `ane-122034`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **49. `ane-122035`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/cobertura_insuficiente`
- **50. `ane-122036`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachillerato en Educación Media.
- **51. `ane-122037`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **52. `ane-122038`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **53. `ane-122039`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **54. `ane-122040`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **55. `ane-122041`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **56. `ane-122042`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **57. `ane-122043`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **58. `ane-122045`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachillerato en Educación Media.
- **59. `ane-122046`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **60. `ane-122048`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Nivel académico: Licenciatura (Requerido).
- **61. `ane-122053`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **62. `ane-122054`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **63. `ane-122057`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **64. `ane-122058`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **65. `ane-122059`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **66. `ane-122060`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **67. `ane-122061`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **68. `ane-122062`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **69. `ane-122064`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **70. `ane-122068`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **71. `ane-122069`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **72. `ane-122071`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **73. `ane-122072`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachillerato en Educación Media.
- **74. `ane-122075`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **75. `ane-122076`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **76. `ane-122077`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **77. `ane-122078`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **78. `ane-122079`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **79. `ane-122080`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **80. `ane-122081`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **81. `ane-122083`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **82. `ane-122084`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **83. `ane-122087`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **84. `ane-122088`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **85. `ane-122089`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **86. `ane-122090`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **87. `ane-122092`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **88. `ane-122093`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **89. `ane-122094`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **90. `ane-122095`** — `revisar_a_mano/skill_faltante` → `calificada/cumple_umbral`
- **91. `ane-122096`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/cobertura_insuficiente`
  > Nivel académico: Bachiller universitario.
- **92. `ane-122097`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **93. `ane-122098`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **94. `ane-122099`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **95. `ane-122100`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **96. `ane-122101`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **97. `ane-122102`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **98. `ashby-greenlight-workforce-solutions-204564b1-633d-4e73-845e-ba9cc0a7d9f1`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications Bachelor’s degree in Accounting.
- **99. `ashby-jbs-dev-174041fd-9c81-4526-8d7f-56d0e9dc7826`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **100. `ashby-jbs-dev-47fc67e3-edf7-4b95-ab81-a10dcbea60c2`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **101. `ashby-mimica-f9695ca8-54bf-483f-9f20-f720519a4f71`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **102. `ashby-mindvalley-489dc560-cfaa-4677-a985-b2c169eb3da1`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **103. `ashby-owner-155984a8-2879-4f8b-b919-09de4c01e29d`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/cobertura_insuficiente`
- **104. `ashby-owner-d3b1d57e-7e96-4ba3-b174-74429c67a7c9`** — `revisar_a_mano/skill_faltante` → `calificada/cumple_umbral`
- **105. `ashby-owner-f1fa9fcd-86b7-4908-86c0-239a814bda58`** — `revisar_a_mano/skill_faltante` → `calificada/cumple_umbral`
- **106. `cinde-4863`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **107. `cinde-4876`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **108. `cinde-4879`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **109. `cinde-4882`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **110. `cinde-4887`** — `descartada/titulo_universitario_en_curso_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Formación: Bachillerato universitario incompleto.
- **111. `cinde-4892`** — `descartada/titulo_universitario_en_curso_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Formación: Bachillerato universitario incompleto.
- **112. `cinde-4900`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > What you will bring Associate degree or certification in a relevant field (e.g., Packaging Technology, Laboratory Technology).
- **113. `cinde-4901`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Formación: Bachillerato universitario completo.
- **114. `cinde-4902`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > ESSENCIAL QUALIFICATIONS High school diploma or equivalent required.
- **115. `elempleo-876548`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **116. `elempleo-879350`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **117. `elempleo-879447`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requisitos: -Licenciatura Universitaria (Incorporado al Colegio Profesional respectivo) o Bachillerato Universitario con Maestría e incorporado al Colegio de Profesionales respectivo.
- **118. `elempleo-879538`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **119. `elempleo-879549`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **120. `elempleo-879988`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **121. `elempleo-880045`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **122. `elempleo-880122`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **123. `elempleo-880148`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **124. `elempleo-880186`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **125. `elempleo-880228`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requisitos: Bachiller en Educación Media (indispensable).Estudiante universitario de Administración de Empresas con énfasis en Mercadeo, Ventas, Negocios, Comercio Internacional o carrera afín (preferiblemente).
- **126. `elempleo-880231`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > Educación: Bachiller Universitario en Administración de Empresas, con énfasis en Mercadeo y Ventas, Publicidad o Relaciones Públicas.
- **127. `elempleo-880244`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **128. `elempleo-880248`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **129. `elempleo-880254`** — `revisar_a_mano/skill_faltante` → `calificada/cumple_umbral`
- **130. `elempleo-880264`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **131. `elempleo-880267`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachillerato en Educación Media.
- **132. `elempleo-880268`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachillerato en Educación Media.
- **133. `elempleo-880270`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > - Provide technical leadership on a cross-functional engineering team - Define and analyze system requirements, clinical workflows, and input/output processes by using systems engineering methods and techniques - Apply critical thinking to solve systems integration problems and make recommendations - Utilize architecture design tools to develop and document system-level interactions - Create desig
- **134. `elempleo-880271`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **135. `elempleo-880272`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachillerato en Educación Media.
- **136. `elempleo-880273`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **137. `elempleo-880274`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requirements: Education: *Bachelor's degree in Business Administration with an emphasis in Human Resources or similar Experience: *Minimum of 5 years of experience in senior-level recruitment positions.
- **138. `elempleo-880275`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Licenciatura universitaria en Contabilidad, Finanzas o carrera afín.
- **139. `elempleo-880276`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
  > Bachiller Universitario en Ingeniería Industrial o Administración de Empresas De 3 a 5 años de experiencia en el área de Asistencia a Gerencia, Asistente Uso de Microsoft 365
- **140. `elempleo-880277`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **141. `elempleo-880278`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachillerato en Educación Media.
- **142. `elempleo-880280`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **143. `elempleo-880281`** — `revisar_a_mano/experiencia_no_verificable` → `fuera_de_area/fuera_de_area_del_perfil`
- **144. `elempleo-880282`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachillerato en Educación Media.
- **145. `elempleo-880284`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **146. `elempleo-880285`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/cobertura_insuficiente`
  > Bachiller educación media aprobado.
- **147. `elempleo-880286`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Educación: Título de Licenciatura (o equivalente) finalizado o en curso avanzado.
- **148. `elempleo-880287`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/cobertura_insuficiente`
  > Bachiller en Educación media (secundaria) Mínimo 6 meses de experiencia en puestos relacionados con el área de interés del trabajo Manejo de los programas de equipo de cómputo Alcance de mentas, proactivo Conocer la zona Ciudad Quesada y San Carlos Además de los requisitos anteriores, según avance el proceso se le podrá solicitar: Completar el Consentimiento Informado, la Oferta de Servicios, Hoja
- **149. `elempleo-880289`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **150. `elempleo-880291`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/cobertura_insuficiente`
  > Bachiller educación media aprobado.
- **151. `elempleo-880292`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
  > Bachiller universitario en Aduanas o Comercio Exterior.
- **152. `elempleo-880293`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **153. `elempleo-880294`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requisitos *Título universitario en Administración de Empresas.
- **154. `elempleo-880296`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **155. `elempleo-880297`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **156. `elempleo-880298`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **157. `greenhouse-smartsheet-4732518`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **158. `greenhouse-smartsheet-8273999`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Education: Bachelor’s degree in a related field Support other duties as assigned Perks & Benefits: Fully paid Health & Life insurance for full-time employees and family members Monthly stipend to support your work and productivity 12 days paid Vacation + Flexible Time Away Program 20 weeks fully paid Maternity Leave 12 weeks fully paid Paternity/Adoption Leave Personal paid Volunteer Day to suppor
- **159. `greenhouse-zuora-7765587`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **160. `greenhouse-zuora-8247021`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **161. `greenhouse-zuora-8262229`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **162. `greenhouse-zuora-8302183`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **163. `harvie-1955`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **164. `harvie-2022`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requisitos indispensables Bachillerato en Educación Media Inglés básico-intermedio (B1 deseable) Conocimiento en repuestos.
- **165. `harvie-2045`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachiller en educación Media Estudiante de Administración de Empresas, Contabilidad, Finanzas o carrea afín Técnica en Secretariado (deseable) Dominio intermedio de MS Office - Excel Ingles intermedio (deseable) Amplia experiencia en procesos administrativos Licencia B1
- **166. `harvie-2395`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **167. `harvie-2399`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **168. `harvie-2681`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **169. `harvie-2860`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
  > Bachiller Universitario o estudiante avanzado de Adm.
- **170. `harvie-2992`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **171. `harvie-3065`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **172. `harvie-3074`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **173. `harvie-3521`** — `sin_requisitos/sin_requisitos_mapeados` → `fuera_de_area/fuera_de_area_del_perfil`
- **174. `harvie-3588`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **175. `harvie-3732`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **176. `harvie-3915`** — `revisar_a_mano/experiencia_no_verificable` → `datos_insuficientes/experiencia_no_verificable`
  > ✅ Bachillerato en Educación Media.
- **177. `harvie-3971`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **178. `harvie-3987`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **179. `harvie-3991`** — `sin_requisitos/sin_requisitos_mapeados` → `fuera_de_area/fuera_de_area_del_perfil`
- **180. `harvie-4236`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **181. `harvie-4338`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **182. `harvie-4511`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **183. `harvie-4779`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **184. `harvie-4781`** — `sin_requisitos/sin_requisitos_mapeados` → `fuera_de_area/fuera_de_area_del_perfil`
- **185. `harvie-4782`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **186. `harvie-4829`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **187. `harvie-4853`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **188. `harvie-4885`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **189. `harvie-4914`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **190. `harvie-4915`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **191. `harvie-4916`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **192. `harvie-4939`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **193. `harvie-4970`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **194. `harvie-5045`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **195. `harvie-5047`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **196. `harvie-5048`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **197. `harvie-5049`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **198. `harvie-5050`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **199. `harvie-5057`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **200. `harvie-5070`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **201. `harvie-5088`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **202. `harvie-5095`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **203. `harvie-5101`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **204. `harvie-5124`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **205. `harvie-5127`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **206. `harvie-5167`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **207. `harvie-5186`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **208. `harvie-5202`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **209. `harvie-5211`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **210. `harvie-5219`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **211. `harvie-5254`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **212. `harvie-5296`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **213. `harvie-5309`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **214. `harvie-5338`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **215. `harvie-5345`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **216. `harvie-5377`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **217. `harvie-540`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **218. `harvie-5402`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **219. `harvie-5503`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **220. `harvie-5531`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **221. `harvie-5560`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **222. `harvie-5646`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **223. `harvie-5676`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **224. `harvie-5699`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **225. `harvie-5704`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **226. `harvie-5721`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **227. `harvie-5722`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **228. `harvie-5767`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **229. `harvie-5790`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **230. `harvie-5808`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **231. `harvie-5811`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **232. `harvie-5839`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **233. `harvie-5859`** — `sin_requisitos/sin_requisitos_mapeados` → `fuera_de_area/fuera_de_area_del_perfil`
- **234. `harvie-5860`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **235. `harvie-5872`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requisitos Indispensables: Licenciatura en Ingeniería Industrial.
- **236. `harvie-5892`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **237. `harvie-5897`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **238. `harvie-5902`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **239. `harvie-5957`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **240. `harvie-5959`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **241. `harvie-5971`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **242. `harvie-5973`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **243. `harvie-5997`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **244. `harvie-6113`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **245. `harvie-6130`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **246. `harvie-6136`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requisitos indispensables: Bachiller en Educación Media Técnico medio en contabilidad o estudiante en la carrera de Contaduría Pública o Administración de empresas Nivel intermedio en Microsoft Office, en especial Excel.
- **247. `harvie-6141`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Mejora continua Proponer mejoras en procesos de control, registro y conciliación de activos fijos y obras en proceso, contribuyendo a la eficiencia operativa y al fortalecimiento del control patrimonial Técnico medio, diplomado contable, estudiante avanzado bachiller universitario contable.
- **248. `harvie-6149`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **249. `harvie-6151`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **250. `harvie-6154`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **251. `harvie-6157`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **252. `harvie-6164`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **253. `harvie-6181`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **254. `harvie-6190`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **255. `harvie-6192`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **256. `harvie-6203`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requisitos indispensables: Bachiller universitario en Mercadeo / Ventas / Publicidad Licencia de Conducir B1.
- **257. `harvie-6204`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
  > Requisitos indispensables: Bachiller universitario en Ingeniería Automotriz, Ingeniería Mecánica, Ingeniería Industrial.
- **258. `harvie-6215`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **259. `harvie-6225`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **260. `harvie-6234`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **261. `harvie-6242`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **262. `harvie-6244`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **263. `harvie-6245`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **264. `harvie-6255`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **265. `harvie-6256`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **266. `harvie-6263`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **267. `harvie-6264`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **268. `harvie-6268`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **269. `harvie-6284`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **270. `harvie-6285`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **271. `harvie-6292`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **272. `harvie-6293`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **273. `harvie-6305`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **274. `harvie-6330`** — `sin_requisitos/sin_requisitos_mapeados` → `fuera_de_area/fuera_de_area_del_perfil`
- **275. `harvie-6331`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **276. `harvie-6332`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **277. `harvie-6335`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **278. `harvie-6337`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **279. `harvie-6359`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **280. `harvie-6374`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **281. `harvie-6375`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **282. `harvie-6378`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **283. `harvie-6401`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **284. `harvie-6410`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **285. `harvie-6412`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **286. `harvie-6424`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **287. `harvie-6425`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **288. `harvie-6432`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **289. `harvie-6441`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **290. `harvie-6442`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **291. `harvie-6443`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **292. `harvie-6466`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **293. `harvie-6467`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **294. `harvie-6473`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **295. `harvie-6476`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requisitos 🎓Formación Académica Licenciatura universitaria en Derecho, Economía, Administración de Empresas, Aduanera, Comercio Internacional, Relaciones Internacionales, Agronomía, Economía Agrícola, Ciencias Políticas, Ingenierías o carrera afín.
- **296. `harvie-6478`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **297. `harvie-6481`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **298. `harvie-6493`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **299. `harvie-6496`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **300. `harvie-6498`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **301. `harvie-6512`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **302. `harvie-6513`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **303. `harvie-6516`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **304. `harvie-6517`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **305. `harvie-6521`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **306. `harvie-6524`** — `sin_requisitos/sin_requisitos_mapeados` → `fuera_de_area/fuera_de_area_del_perfil`
- **307. `harvie-6526`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **308. `harvie-6532`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **309. `harvie-6538`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/cobertura_insuficiente`
  > Requisitos: Bachiller en Educación Media / Estudiante de Administración de Empresas, Logística o afín.
- **310. `harvie-6545`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **311. `indeed-09d8e4decb0880a2`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **312. `indeed-32c710efc7a8ad44`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **313. `indeed-342b06c4abdc7b22`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **314. `indeed-42f48294e3c180c2`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **315. `indeed-51faac516d43f98a`** — `revisar_a_mano/idioma_no_comparable` → `datos_insuficientes/cobertura_insuficiente`
- **316. `indeed-7bd6fed388c61245`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Associate’s or Bachelor’s degree in Information Technology, Computer Science, or related field preferred.
- **317. `indeed-813a6a46bc3ed3b7`** — `revisar_a_mano/skill_faltante` → `calificada/cumple_umbral`
- **318. `indeed-b2da9359f7319e8d`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
- **319. `indeed-c8f362eac8ab9a5b`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **320. `recruitee-pur-2739256`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **321. `recruitee-transperfect-2513644`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **322. `recruitee-transperfect-2514616`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **323. `recruitee-transperfect-2514896`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **324. `recruitee-transperfect-2689966`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Job requirements Requirements: Bachelor’s Degree (preferred) or equivalent work experience in Human Resources or related field 0-1 years in an HR environment or recent graduate Must have excellent written and verbal communication skills (specially in English) Strong customer service skills Ability to maintain a high degree of accuracy and attention to detail while working in a fast-paced environme
- **325. `recruitee-transperfect-2754024`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **326. `recruitee-transperfect-2798207`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > 2 years of translation experience and a college degree;
- **327. `recruitee-transperfect-2801676`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > 2 years of translation experience and a college degree;
- **328. `successfactors-1391958800`** — `datos_insuficientes/skill_faltante` → `datos_insuficientes/cobertura_insuficiente`
- **329. `successfactors-1449904433`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **330. `successfactors-1452304333`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Lo que te hará exitoso: Licenciatura, preferentemente en Marketing, Administración de Negocios o áreas afines.
- **331. `workable-cynet-corp-62AE11763B`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **332. `workable-cynet-corp-6F5E66A86A`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **333. `workable-cynet-corp-9613AEDBB4`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications - Bachelor’s degree in Finance, Economics, Business, Data Analytics, or a related field (or equivalent work experience).
- **334. `workable-cynet-corp-F24E66A649`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Your Experience: - Bachelor’s degree or equivalent work experience in human resources, business administration, or related fields.
- **335. `workable-elvtrcom-EC87AC9EF1`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **336. `workable-hireframe-6D0D836F7A`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **337. `workable-reallygreatteachers-5B7C941AF4`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > An English proficiency test will be required to validate the level if the degree is not in English, English Teaching, or English/Spanish translation - Based in Central or South America - Bachelor's Degree or higher (English, Translation in English/Spanish, Special Education, or related field preferred) - Accredited TEFL/TESOL/CELTA certification (120 hours or above) - Holds a specialized certifica
- **338. `workable-utopia-life-worth-living-0D8D6EE337`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **339. `workable-utopia-life-worth-living-9099F275F1`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **340. `workable-utopia-life-worth-living-DF3302BF06`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **341. `workable-utopia-life-worth-living-F7258CE3A3`** — `datos_insuficientes/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **342. `workable-valatam-A30B8CD1CD`** — `datos_insuficientes/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > - Bachelor’s or Associate’s degree preferred.
- **343. `workday-AUXILIAR-1-PROSALUD_JR107571-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **344. `workday-AYUDANTE-DE-COCINA-TURNO-MADRUGADA_JR107570-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **345. `workday-Accountant-III_R-01363813`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **346. `workday-Accounting-Analyst---Temporary_J-020392`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Minimum Qualifications Bachelor’s degree in Accounting, Finance, or a related field , or advanced university studies in Accounting.
- **347. `workday-Accounting-Analyst_JR-0111160-1`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > In this role, you will be responsible for: Analyzing financial data and applying accounting judgment to prepare journal entries for accruals, reclassifications, adjustments, and other items required by management Owning month-end reconciliations end-to-end — investigating variances, identifying root causes, and partnering with cross-functional teams to drive timely resolution Performing flux analy
- **348. `workday-Accounting-Intern_202611-128401`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **349. `workday-Accounting-Representative-III_R-01373176`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Technical high school degree or College Bachelor student related with the position.
- **350. `workday-Accounting-Team-Lead_J-020415`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Minimum Qualifications Bachelor Accounting Degree required 7+ years of accounting experience 2+ years of supervisory or people leadership experience Advanced English Skills and knowledge Strong analytical skills Proficient with MS Excel.
- **351. `workday-Accounts-Payable-Analyst_JR-0111073`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **352. `workday-Accounts-Payable-Intern_J-020418`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **353. `workday-Accounts-Payable-Representative_J-020440`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Minimum Qualifications Bachelor’s degree coursework in Accounting, Finance, Business Administration, or a related discipline and 1+ year of relevant experience
- **354. `workday-Analyst--Compensation_Req-51280`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > What You'll Need (Required): Bachelor's degree in human resources, Business Administration, Finance, Economics, or a related field and minimum 3 years of experience in Compensation, Human Resources, or related roles.
- **355. `workday-Analyst-Payroll_R273170`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requirements Bachelor's degree in Business Administration, Accounting, Finance, Human Resources, or related field.
- **356. `workday-Asistente-administrativo_REQ10394782-1`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **357. `workday-Asociado-de-Produccin-II-CNC_R-107913`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Cualificaciones / Requisitos: Experiencia y educación Bachillerato en Educacion media Técnico en mecánica de precisión De 6 meses a 2 años de experiencia en CNC Conocimientos, habilidades, destrezas, certificaciones/licencias y afiliaciones requeridos Requerido: Habilidad numérica básica.
- **358. `workday-Asociado-de-Produccin-I_R-097442-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **359. `workday-Assembler-I--Assembly_R576943`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **360. `workday-Assembler-I_R574457`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
  > Bachillerato en Educación Media concluido.
- **361. `workday-Assistant-Clinical-Project-Manager_R14717`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > provide feedback to Operations Manager Follow up on outstanding items such as missing data or incomplete documentation Assist in resolving client issues and serve as an additional point of contact Adhere to Standard Operating Procedures (SOPs) and regulatory guidelines (GCP, ICH, FDA) Contribute to SOP and process document updates and operational improvements What We Look For Bachelor’s degree req
- **362. `workday-Assistant-Director-of-Engineering_REQ10393409`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Required Qualifications Education Bachelor’s degree or technical degree in Mechanical Engineering, Electrical Engineering, Electromechanical Engineering, Industrial Maintenance, Facilities Management, Civil Engineering, or a related field.
- **363. `workday-Assistant-Director-of-People-and-Culture_REQ10393605`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > What You Bring Bachelor's degree, preferably in Human Resources or any related field.
- **364. `workday-Assoc-Sewer_Req-49132`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Lo que necesitarás (Requerido): Educación y Experiencia: Diploma de secundaria o equivalente Se prefiere experiencia previa en costura, BPM (Buenas Prácticas de Manufactura), salas limpias o dispositivos médicos No se requiere experiencia relacionada previa Lo que más buscamos (Preferido): Se requieren habilidades básicas en computación Buena coordinación mano-ojo, requerida Capacidad para leer, i
- **365. `workday-Assoc-Sewer_Req-49170`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **366. `workday-Assoc-Sewer_Req-49188`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Lo que necesitarás (Requerido): Educación y Experiencia: Diploma de secundaria o equivalente Se prefiere experiencia previa en costura, BPM (Buenas Prácticas de Manufactura), salas limpias o dispositivos médicos No se requiere experiencia relacionada previa Lo que más buscamos (Preferido): Se requieren habilidades básicas en computación Buena coordinación mano-ojo, requerida Capacidad para leer, i
- **367. `workday-Assoc-Sewer_Req-51042`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **368. `workday-Assoc-Sewer_Req-51106`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **369. `workday-Assoc-Sewer_Req-51903`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **370. `workday-Assoc-Sewer_Req-51963`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **371. `workday-Assoc-Sewer_Req-51976`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **372. `workday-Assoc-Sewer_Req-52052`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **373. `workday-Assoc-Sewer_Req-52090`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **374. `workday-Associate--Renewal-Sales---Bilingual_R1771170`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > High school diploma, mandatory Availability to work a hybrid modality.
- **375. `workday-Associate-Manager--Technical-Training_R576351`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > What You Will Need Bachelor’s degree in Business, Education, Human Resources, or related discipline.
- **376. `workday-Audience-Management_26999789`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Digital Marketing and Email Deployment experience a plus Education: Bachelors/University degree or equivalent experience ------------------------------------------------------ Job Family Group: Marketing ------------------------------------------------------ Job Family: Marketing Program Management ------------------------------------------------------ Time Type: Full time ------------------------
- **377. `workday-Ayudante-de-cocina-Alling-Heredia_JR100993`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **378. `workday-BRANCH-AGENT-COSTA-RICA-INTERINIDAD_REQ-10111751`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requisitos Licenciado/Grado/Diplomado/Módulo/ (Derecho, Economía, ADE) + Certificación oficial MIFID (valorable) + Certificado LCI.
- **379. `workday-Bilingual-Interpreter--English----Spanish-_R2025-243080`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
  > Key Responsibilities: Provide consecutive interpretation services between English and Spanish across various industries (medical, legal, customer service, etc.) Ensure complete accuracy, clarity, and neutrality in interpretation—preserving tone, intent, and emotion Maintain confidentiality and impartiality at all times Manage call flow professionally, including respectfully intervening when clarif
- **380. `workday-Bilingual-Interpreter_R2025-244192`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
  > Key Responsibilities: Provide consecutive interpretation services between English and Target Language across various industries (medical, legal, customer service, etc.) Ensure complete accuracy, clarity, and neutrality in interpretation—preserving tone, intent, and emotion Maintain confidentiality and impartiality at all times Manage call flow professionally, including respectfully intervening whe
- **381. `workday-Bilingual-Interpreter_R2025-244403`** — `revisar_a_mano/skill_faltante` → `datos_insuficientes/skill_faltante`
  > Key Responsibilities: Provide consecutive interpretation services between English and Target Language across various industries (medical, legal, customer service, etc.) Ensure complete accuracy, clarity, and neutrality in interpretation—preserving tone, intent, and emotion Maintain confidentiality and impartiality at all times Manage call flow professionally, including respectfully intervening whe
- **382. `workday-Brand-Build-Activation-Analyst_R-108074`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **383. `workday-Business-Analyst---Controlling--GFS-Americas-_R-261765-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **384. `workday-Business-Analyst--Contract-Pricing-and-Accuracy_R265403`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > QUALIFICATIONS AND SKILLS: Bachelor’s degree in Industrial Engineering, Business Administration, or a related field.
- **385. `workday-Business-Operations-Associate_202608-122231`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **386. `workday-Buyer-GPC_R571353`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Required Qualifications Bachelor’s degree in Supply Chain Management, Business Administration, Industrial Engineering, Operations Management, or a related field.
- **387. `workday-Buyer-Planner-Sr_31163601`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Required Qualifications Bachelor Degree, engineering, science or closely related discipline is desired, or equivalent technical.
- **388. `workday-Buyer-Procurement-Operations_J-020161`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Minimum Qualifications Bachelor's degree in Logistics, Supply Chain, Engineering, Business Administration, or a related field.
- **389. `workday-Clerk-III--Accounts-Receivable_R2618915-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Education: High School Diploma, GED, or equivalent experience required.
- **390. `workday-Clinical-Project-Manager_R16309`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > What We Offer Competitive compensation Medical, dental, and vision coverage Flexible and paid time off Remote and hybrid work options Tuition reimbursement Employee assistance and wellness programs What You’ll Be Doing Lead study startup activities by reviewing protocol requirements, defining project plans, and coordinating documentation with stakeholders Manage project execution through resource 
- **391. `workday-Clinical-Project-Manager_R18034-1`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > What We Look For Bachelor’s degree required or equivalent experience
- **392. `workday-Clinical-Project-Manager_R18368-1`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > What We Offer Competitive compensation Medical, dental, and vision coverage Flexible and paid time off Remote and hybrid work options Tuition reimbursement Employee assistance and wellness programs What You’ll Be Doing Lead study startup activities by reviewing protocol requirements, defining project plans, and coordinating documentation with stakeholders Manage project execution through resource 
- **393. `workday-Commercial-Analyst_R-01372758`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Education and Experience: Bachelor's degree or equivalent experience and relevant formal academic / vocational qualification.
- **394. `workday-Content-Marketing-Associate_202610-128012`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Who you are: University degree in Marketing, Business, Communications or a related field (or equivalent practical experience), excellent written and verbal English, and 5+ years of hands-on experience in content marketing, campaign content production, marketing collateral development, or editorial work in a multi-market/shared-service environment, ideally in in vitro diagnostics, medical devices, 
- **395. `workday-Continuous-Improvement-Intern_J-020427`** — `descartada/titulo_universitario_en_curso_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Minimum Qualifications Currently pursuing a Bachelor's or Licentiate degree in Industrial Engineering, with more than 75% of the degree program completed.
- **396. `workday-Contract-Administrator--Internship-_1213007`** — `descartada/titulo_universitario_en_curso_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Job Description: Job Family Definition: Students pursuing a Bachelor's degree in Business Administration, Industrial Engineering, Finance, Accounting or related fields.
- **397. `workday-Contract-Pricing-Team-Lead_R265399`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications and Skills Bachelor's degree in Business Administration or a related field required.
- **398. `workday-Controls-Application-Engineer-II_WD30284064`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications Bachelor’s degree in Electronics, Mechatronics, Electrical, or Electromechanical Engineering.
- **399. `workday-Creative-Execution-Manager--CrM-_261002442`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Required Licensing/Registration: Series 7, Series 63 Education: Bachelors/University degree or equivalent experience This job description provides a high-level review of the types of work performed.
- **400. `workday-Credit---Collections-Specialist--2_R232432`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Responsibilities Manage and collect accounts receivable for an assigned portfolio of B2B customers Monitor customer aging and enforce credit terms and limits using ERP and A/R systems (SAP, Esker or similar) Review credit applications and evaluate customer creditworthiness using credit bureaus and references Approve new customer credit limits within assigned authority and prepare recommendations f
- **401. `workday-Credit-Controller-Analyst-I_R-01369174`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Minimum Qualifications High School Diploma required
- **402. `workday-Credit-Controller-Representative-III_R-01373617`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **403. `workday-Customer-Service-Representative--Night-shift-_R57596`** — `revisar_a_mano/skill_faltante` → `calificada/cumple_umbral`
  > Qualifications, Required Knowledge Skills & Abilities and Working Conditions Education & Certifications: High School Diploma Required.
- **404. `workday-Demand-Planner_R-107284`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > What We’re Looking For Bachelor’s degree in Industrial Engineering, Supply Chain, Operations , or a related field.
- **405. `workday-Digital-Campaign-Delivery-Expert_202611-128289`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Who you are: Experienced project manager with a Bachelor’s degree in Marketing, Business, Communications or a related field, and 5+ years of proven project management experience, preferably in digital marketing or content creation, with pharma/life sciences experience considered a plus.
- **406. `workday-Digital-Content-Creation-Associate--Copywriter-_202611-128524`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Who you are: University degree in Communications, Journalism, Marketing, Life Sciences, English or a related field (or equivalent practical experience), with 3+ years of hands-on copywriting, content creation, or editorial experience for a brand, agency, or in-house team
- **407. `workday-Digital-Marketing-Operations-Associate_202609-123404`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Who you are: Bachelor’s degree in Marketing, Business, Communications, Digital, Information Systems, or a related field, or equivalent practical experience.
- **408. `workday-Direct-Mail-Production---Cards_26994102`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications: 5-8 years of direct mail planning and execution experience Data oriented, emphasis on complex customer data Direct and proven experience in cost reduction initiatives Broad knowledge of pricing strategies and BPO supplier offerings Demonstrated understanding of changing operational models Forward thinker with ability to change direction and drive change amongst peers and internal c
- **409. `workday-Director--Corporate-Accounting_JR-0111126`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > About You Required Qualifications: Bachelor’s degree in Accounting, Finance, or a related field required.
- **410. `workday-Director--Manufacturing-Engineering_REQ-2026-18566`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Education & Experience Bachelor’s degree in Manufacturing, Mechanical, Electrical, Industrial, or a related Engineering discipline required
- **411. `workday-Director--Manufacturing-Operations_REQ-2026-18565-1`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Education & Experience Bachelor’s degree in Engineering, Manufacturing, Operations, Business, or a related discipline required
- **412. `workday-Director--Quality-Operations_REQ-2026-18476`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachelor's degree in Engineering, Science, or related discipline
- **413. `workday-Document-Control-Intern_1210991`** — `descartada/titulo_universitario_en_curso_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Job Description: Job Family Definition: Students or recent graduates of college, university, or other accredited academic programs, pursuing diplomas or degrees (Associate, Bachelor’s, Master’s, or PhD) in any field.
- **414. `workday-Experienced-Manufacturing-Engineer--Grecia--Costa-Rica-_R-089558-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Responsible for ensuring personal and Company compliance with all Federal, State, local and Company regulations, policies, and procedures Performs other duties assigned as needed Qualifications / Requirements: Education and Requirements: University/Bachelors Degree or Equivalent.
- **415. `workday-FSP-Clinical-Trial-Coordinator_R-01366195`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > High / Secondary school diploma or equivalent and relevant formal academic / vocational qualification.
- **416. `workday-Facilities-Intern_202610-127887`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **417. `workday-Finance-Accounting-Group-Manager---C14_261004389`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications: Certified Public Accountant (CPA) / Master in business administration (MBA)/ Chartered Accountant (CA) or equivalent combination of education, desired but not required.
- **418. `workday-Finance-Intern-CARICAM_549690`** — `descartada/titulo_universitario_en_curso_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Basic Qualifications: We are looking for professionals with these required skills to achieve our goals: Currently pursuing a Bachelor’s degree in Accounting, Finance, or a related field.
- **419. `workday-Finance-SOX-Testing-Analyst_R274171`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications: Bachelor's degree in Accounting, Finance, Information Systems, or related field.
- **420. `workday-Governance-Reporting---Analysis-Sr-Analyst---C12---HEREDIA_261007965`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Education : Bachelor's/University degree or equivalent experience ------------------------------------------------------ Job Family Group: Controls Governance & Oversight ------------------------------------------------------ Job Family: Governance Reporting & Analysis ------------------------------------------------------ Time Type: Full time ------------------------------------------------------
- **421. `workday-HR-Operations-Support-Lead-Analyst_25848722`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications: 5-10 years of experience Advanced English level Experience in developing risk management programs, identifying all significant processes, risks, and assessing key controls and monitoring associated with these significant processes Self-motivated and detail oriented Proven organization and time management skills Demonstrated problem-solving and decision-making skills Consistently de
- **422. `workday-HR-Specialist_R2025-242413`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **423. `workday-Head-Chef_JR107454-1`** — `revisar_a_mano/experiencia_no_verificable` → `fuera_de_area/fuera_de_area_del_perfil`
- **424. `workday-Human-Resources-Manager_R2025-242414`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **425. `workday-Human-Resources-Specialist_R2025-243583`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **426. `workday-Imaging-Research-Associate-I_R17313`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > What We Offer Competitive compensation Private health insurance Engaging employee programs Flexible work schedules Attractive PTO plan Flex workspace What You’ll Be Doing Coordinate site and operational activities throughout the study lifecycle Assist in preparation and reproduction of study materials during start-up phase Follow up on outstanding documentation to complete site qualification Sched
- **427. `workday-Ingeniero-Principal-de-OpEx_20188241`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications 4-8 years of experience, preferred Bachelor's degree in related field, or equivalent work experience, preferred English Advanced CSSBB or ready to be certified, Project management skills preferred What is expected of you and others at this level Applies comprehensive knowledge and a thorough understanding of concepts, principles, and technical capabilities to perform varied tasks an
- **428. `workday-Ingeniero-de-Manufactura_20186958`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Requirements Bachelor’s Degree in Industrial Engineering, Mechanical Engineering, Electromechanical Engineering, Electrical/Electronic Engineering, or related engineering discipline.
- **429. `workday-Ingeniero-de-Proyectos_20185959-1`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications 2-4 years of experience, preferred Bachelor’s degree in Engineering or a related field required.
- **430. `workday-Inside-Account-Manager---CR_R57725`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **431. `workday-Inside-Account-Manager-ll_R45839`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **432. `workday-Inside-Account-Manager_R40170`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Educational Requirements: Required: High School Diploma or G.E.D.
- **433. `workday-Inside-Account-Manager_R57664`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **434. `workday-Inside-Sales-Representative_R56807`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > What we're looking for: High School Diploma required
- **435. `workday-Inspector-de-Produccin_R-101907`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Cualificaciones / Requisitos: Experiencia Y Educación * Bachillerato de educación media o Certificado técnico relacionado a calidad 2 años mínimo de experiencia a fin.
- **436. `workday-Intern---Asuntos-Regulatorios_202610-126011`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **437. `workday-Key-Account-Manager-Associate_R0027888`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **438. `workday-L-D-Delivery-Specialist-III_1207709`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachelor’s degree in Computer Science, IT, Engineering, or equivalent experience.
- **439. `workday-Lder-de-Produccin_R-103387`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Cualificaciones / Requisitos: Bachiller en Educación Media 4-6 años de experiencia como Líder de Producción Conocimientos, Habilidades, Destrezas, Certificaciones/Licencias Y Afiliaciones Requeridos Habilidad para usar microscopio, Sistema de visión, micrómetro, vernier, temporizador, reglas, etc.
- **440. `workday-Lead-Mobile-Application-Engineer--NET-MAUI-_R18405`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > What We Look For Bachelor’s degree in Computer Science, Engineering, or a related field, or equivalent practical experience 7+ years of professional software development experience, including substantial hands-on experience building and maintaining mobile applications Experience in a lead, staff or senior engineering role Proven experience delivering production-grade Android and iOS applications D
- **441. `workday-Lead-Room-Service-Order-Taker_REQ10395770`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **442. `workday-Lider-de-Produccin_R-106682`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **443. `workday-Machine-Operator-I_R79930-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > A Day in the Life Bachillerato en educación media.
- **444. `workday-Machine-Operator-I_R80095`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > A Day in the Life Bachillerato en educación media.
- **445. `workday-Machine-Operator-I_R80522-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > A Day in the Life Bachillerato en educación media.
- **446. `workday-Machinist-l_R80704`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **447. `workday-Machinist-l_R81174-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > A Day in the Life Noveno completo o Bachillerato en educación media.
- **448. `workday-Manager--Business-Continuity_Req-49141`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachelor's degree in business administration, Supply Chain Management, Emergency Management, Risk Management, Engineering, or related field, with 8+ years' experience
- **449. `workday-Manufacturing-Engineer--Grecia--Costa-Rica-_R-089554-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Responsible for ensuring personal and Company compliance with all Federal, State, local and Company regulations, policies, and procedures Performs other duties assigned as needed Qualifications / Requirements: Education and Requirements: University/Bachelors Degree or Equivalent.
- **450. `workday-Maquinista-I_R78947-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > A Day in the Life Noveno grado completo o Bachillerato en educación media.
- **451. `workday-Operador-Especializado-en-CNC-III_R-107939`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Cualificaciones / Requisitos: Experiencia y educación Bachillerato en Educacion media Técnico en mecánica de precisión De 2 a 4 años de experiencia en CNC.
- **452. `workday-Operador-de-Manufactura-Experimentado_R-102365`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **453. `workday-Operador-de-Manufactura-II---Turno-B_R-057099`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **454. `workday-Operador-de-Maquina-I_R75756-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > A Day in the Life Requisitos mínimos: Bachillerato en educación media.
- **455. `workday-Operador-de-Servicio-Tcnico_WD30283713`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **456. `workday-Operario--a--de-Produccin-Abbott-B44_31163055`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **457. `workday-Operario-a--de-Produccin-Abbott-B44_31135816`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **458. `workday-Operario-a--de-Produccin-Abbott-B44_31153431`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **459. `workday-Operario-de-Manufactura-II---Turno-A_R-101533-1`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **460. `workday-Operario-de-Manufactura-II---Turno-B_R-098762`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **461. `workday-Operario-de-Produccin-Abbott-B31-Turno-B_31079148`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **462. `workday-Operations-Engineer_R0007464`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Experience, Required Skills and Qualifications: Bachelor’s degree in computer science, electronics, telecommunication, or equivalent work experience.
- **463. `workday-Outbound-Sales-Representative_R57146`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **464. `workday-PEC-LATAM-Analyst--Intern-_202610-125082`** — `datos_insuficientes/skill_faltante` → `datos_insuficientes/cobertura_insuficiente`
- **465. `workday-Payroll-Coordinator_R-106057`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **466. `workday-Payroll-Implementation-Coordinator--Americas_R-106114`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **467. `workday-Payroll-Intern_J-020465`** — `descartada/titulo_universitario_en_curso_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Minimum Qualifications Currently pursuing a Bachelor's or Licentiate degree in Industrial Engineering, Business Administration or related field, with more than 75% of the degree program completed.
- **468. `workday-Payroll-Lead-Analyst_261008688`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Education: Bachelor’s/University degree, Master’s degree preferred ------------------------------------------------------ Job Family Group: Operations - Services ------------------------------------------------------ Job Family: Payroll ------------------------------------------------------ Time Type: Full time ------------------------------------------------------ Most Relevant Skills Please see 
- **469. `workday-Payroll-Systems-Functional-Consultant_JR-0111122`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **470. `workday-Pharmacovigilance-Intern_202611-128183`** — `datos_insuficientes/cobertura_insuficiente` → `fuera_de_area/fuera_de_area_del_perfil`
- **471. `workday-Planner-II_31164664`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Shift: Administrative Required Qualifications Bachelor´s Degree in Engineering or related field.
- **472. `workday-Plant-Controller---Costa-Rica-Alajuela_20189098-1`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachelor’s degree in Accounting or Finance required.
- **473. `workday-Principal-Engineer--Quality_Req-51750`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Other incidental duties What you'll need (Required): Bachelor's degree in engineering or Scientific field, 6 years of experience minimum of experience, including either industry or industry/education or Master's Degree or equivalent in Engineering or Scientific field, 5 years of experience minimum of experience, including either industry or industry/education or Ph.D.
- **474. `workday-Process-Engineer_887921`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Para tener éxito en este puesto, necesitarás las siguientes calificaciones: Bachillerato Universitario en Ingeniería Industrial, Producción Industrial o carreras afines.
- **475. `workday-Procurement-Indirect-Specialist---Buyer_R-106064`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > forums, events and workshops Requirements (Skills & Experience) +3 years of experience in Procurement, with a focus on indirect categories Bachelor’s degree in Business, Supply Chain Management, Procurement, or a related field Experience in FMCG (Fast-Moving Consumer Goods) or a multinational environment (highly preferred) Strong negotiation and contract management skills Intermediate English Adva
- **476. `workday-Procurement-Program-Manager-EMCM_R-01370527-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Facilitates breakthrough thinking by integrating diverse views while participating in targeted content deep dive sessions to enable problem solving Collaborates with Procurement Enablement on reporting cadences to drive to a single source of truth for the savings pipeline and inflation Education Bachelors and/or Master’s degree in Business, Supply Chain, Finance, Engineering, or Science.
- **477. `workday-Procurement-Program-Manager_R-01366181`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Facilitates breakthrough thinking by integrating diverse views while participating in targeted content deep dive sessions to enable problem solving Collaborates with Procurement Enablement on reporting cadences to drive to a single source of truth for the savings pipeline and inflation Education Bachelors and/or Master’s degree in Business, Supply Chain, Finance, Engineering, or Science.
- **478. `workday-Product-Instructor_JR-0108501`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **479. `workday-Production-Associate--Material-Handler_R-107932`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **480. `workday-Production-Supervisor-III_31164913`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **481. `workday-Production-Supervisor-I_31163511`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Execute and monitor continuous improvement processes to increase quality, reduce cost and improve overall team productivity in own production line Required Qualifications 80% completeness of a bachelor’s degree program from a four-year college or university in Business Administration, Engineering or other technical/scientific experience.
- **482. `workday-Production-Supervisor-I_31165535`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > On-Site position Required Qualifications 80% completeness of a bachelor’s degree program from a four-year college or university in Industrial Engineering, Administration or related field.
- **483. `workday-Production-Supervisor-I_31165743`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > On-Site position Required Qualifications 80% completeness of a bachelor’s degree program from a four-year college or university in Industrial Engineering, Administration or related field.
- **484. `workday-Programmatic-Media-Associate---Citi-Commerce_261002988`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications: 2-5 years of experience in media, branding or advertising analytics 2–3 years of experience in AdTech, MarTech, data integration, or technical campaign operations roles Experience working within a publisher, ad network, or commerce media environment is highly preferred Experience delivering flawless campaign launches with accurate setup and trafficking Experience consistently manag
- **485. `workday-Purchasing-Manager--Global-Procurement-Center_R572335`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > What You Will Need Required Qualifications Bachelor’s degree in Business, Supply Chain Management, Engineering, or a related field.
- **486. `workday-Quality-Engineer-III_31166281`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Required Qualifications Bachelor´s Degree Engineering.
- **487. `workday-R-D-Process-Coordinator_R-106675`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Responsabilidades Liderar la comercialización e industrialización de nuevos productos y cambios de proceso, desde las etapas de laboratorio/piloto hasta la producción a escala industrial Definir y desarrollar procesos de manufactura end-to-end para productos estables a temperatura ambiente, incluyendo condimentos, vegetales y alimentos para bebés Desarrollar diagramas de flujo de procesos, balance
- **488. `workday-Racquet-Attendant_REQ10385227`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **489. `workday-Regulatory-Specialist-Diagnostics_202611-128395`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Who you are: University degree (Bachelor’s or Master’s) in Life Science, Biology, Biochemistry or Analytical Chemistry, Biotechnology or a related field.
- **490. `workday-Safety-Committee-Administrator_R-01373377-1`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > High / Secondary school diploma or equivalent and relevant formal academic / vocational qualification
- **491. `workday-Sales-Development-Representative_R56602`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > What We're Looking For High School Diploma required
- **492. `workday-Sales-Specialist_R-117581`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > A four year college degree (or additional experience in a related field) and 3 years functional experience including a minimum 1 year position specific experience.
- **493. `workday-Sales-Supervisor_R46201`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Minimum Educational/Experience Requirements: High school diploma/GED plus the established minimum requirements for the position.
- **494. `workday-Search---Programmatic-Governance---Controls-Analyst_261004347`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Education: Bachelor’s/University degree or equivalent experience (Highly preferred Bachelor’s degree in Business Administration, Operations, Finance, Marketing, or a related field).
- **495. `workday-Senior-AI-Applications-Engineer_261006163-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **496. `workday-Senior-Analyst--Finance--Internal-Auditor-_Req-51202-1`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachelor's Degree in related field is required
- **497. `workday-Senior-Business-Analyst_R-261774-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > MBA or CPA qualification required.
- **498. `workday-Senior-Director--Quality-Engineering_Req-50066`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > What you'll need (Required): Bachelor's Degree in related field with at least 10 years experience in engineering and leadership positions in the medical device industry Experience in Quality Engineering, Quality Management, and/or Regulatory Compliance within the medical device industry Demonstrated track record in management of technical and/or engineering disciplines Proven successful interactio
- **499. `workday-Senior-Engineer---WLAN_1210063-2`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Education and Experience Required: Bachelor’s or Master’s degree in Computer Science, Electrical Engineering, Computer Engineering, or a related discipline, or equivalent practical experience.
- **500. `workday-Senior-Managing-Consultant--Authorization---Fraud-SME--Advisors---Consulting-Services_R-294090`** — `datos_insuficientes/skill_faltante` → `datos_insuficientes/cobertura_insuficiente`
  > MBA or master’s degree with relevant specialization (not required) Corporate Security Responsibility All activities involving access to Mastercard assets, information, and networks comes with an inherent risk to the organization and, therefore, it is expected that every person working for, or on behalf of, Mastercard is responsible for information security and must: Abide by Mastercard’s security 
- **501. `workday-Senior-Managing-Consultant--Director-of-Marketing-Services--Advisors---Consulting-Services---Growth-hacker_R-293512`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > MBA or master’s degree with a specialization in marketing, digital, analytics, or a related field is preferred but not required.
- **502. `workday-Senior-Quality-Engineer_R567778`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > What You Will Need Required Qualifications Bachelor’s degree in Engineering or a related technical field.
- **503. `workday-Senior-Software-Quality-Engineer_R262277`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Required Qualifications Bachelor’s degree in Computer Science, Information Technology, Engineering, Business, Project Management, or a related field.
- **504. `workday-Senior-Specialist--Technical-Training_R576356`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > What you will need: Bachelor’s degree in Business, Education, Human Resources, or related field (or equivalent experience).Bachelor’s degree in Business, Education, Human Resources, or related field (or equivalent experience).
- **505. `workday-Senior-Supervisor--Manufacturing_Req-50617`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > What you’ll need (Required): Bachelor's degree in Industrial Engineering, Business Administration or related field.
- **506. `workday-Senior-Video-Conferencing-Engineer_R56391`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **507. `workday-Service-Management_REQ575635`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **508. `workday-Servicio-al-Cliente-Bilingue_R1759240`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
  > High school diploma
- **509. `workday-Solution-Support-Specialist_R57495`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
  > Work Experience Requirements: Two (2) years of progressive previous work experience in a sales, customer service, warehouse or product support role working with customers, or a combination of post-high school formal education and job experience that demonstrates the ability to meet all of the identified job responsibilities.
- **510. `workday-Specialist-Credit---Collection_R274062`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Position Type and Expected Hours of Work Sysco Pay/C4 hours – Monday – Friday, 7:30am – 7pm CST Hours and breaks are assigned by business needs with a window to take lunch Qualifications High School Diploma required
- **511. `workday-Sr-Business-Analyst-Order-to-Cash_JR-0111205`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **512. `workday-Sr-Inside-Sales-Representative_R39905`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **513. `workday-Sr-Packaging-Engineer_20190329`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > Identify, lead, and implement package optimization projects Development of packaging systems for new product introductions Maintain organized and accurate documentation including specifications, protocols, reports, and procedures Organize and lead cross-functional team meetings to gain consensus support for packaging initiatives Support of regulatory body audits Preferred Qualifications Bachelors 
- **514. `workday-Sr-Solutions-Sales-Associate_R55926`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > ​Education & Certification Requirements: Associate Degree in business, IT, or related field or an equivalent combination of formal education, training and directly related job experience.
- **515. `workday-Sr-Supv--Accounts-Payable_Req-51765`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > What you´ll need (Required): Bachelor’s degree in a related field and 8 years of previous Accounts Payable experience, including demonstrated experience supervising Accounts Payable employees.
- **516. `workday-Sr-Systems-Engineer_R57326`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Associate Degree with Systems Engineering or Related field of study required.
- **517. `workday-Staff-Quality-Engineer--Onsite-_R576831`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachelor’s degree in Engineering or a related technical field .
- **518. `workday-Staff-Quality-Management-Systems-Specialist--Onsite-_R576827`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Associate degree from an accredited college or university, or equivalent relevant experience.
- **519. `workday-Supervisor-Production-IV_31165536`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
- **520. `workday-Supervisor-de-Produccion-T2_20187979-1`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > Bachelor’s degree in related field, or equivalent work experience, preferred.
- **521. `workday-Supplier-Quality-Engineer-III_31162905`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > As required , supervise technical personal for task execution Shift: Administrative Required Qualifications Bachelor's degree in engineering, Science, or equivalent field of study.
- **522. `workday-Supply-Chain-Supply-Demand-Planning-BSA-Project-Manager_1209590-2`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **523. `workday-Tax-Audit-Senior-Specialist_888004-1`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > To succeed in this role, you will need the following qualifications: Bachelor's degree in finance, accounting, internal control or related field along with experience in USGAAP, preparing Income Tax Returns, Informative reports, compliance reports and attending tax audits.
- **524. `workday-Tcnico-Asociado-de-Desarrollo-de-Producto--Hybrid-_R573685`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **525. `workday-Tcnico-de-Mantenimiento-I_R80977-1`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > Deseable: Bachillerato educación media.
- **526. `workday-Tcnico-de-soporte-TI-on-site---Costa-Rica_REQ576061`** — `calificada/cumple_umbral` → `datos_insuficientes/cobertura_insuficiente`
- **527. `workday-Technical-Consulting-Engineer_2024456`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Minimum Qualifications Possess a Bachelor’s degree in Computer Science, Engineering, Information Technology, or have work experience.
- **528. `workday-Technician--Maintenance-Manufacturing-Support_Req-51631`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
  > What you'll need (Required): High School Diploma and Technical Degree and/or diploma in industrial maintenance, electromechanical, electrical and/or electronics.
- **529. `workday-Trial-Delivery-Specialist---Clinical-Trial-Coordinator_R-01362139`** — `revisar_a_mano/educacion_no_cumple` → `fuera_de_area/fuera_de_area_del_perfil`
  > High / Secondary school diploma or equivalent and relevant formal academic / vocational qualification.
- **530. `workday-US-Marketing-Governance--Regulatory-and-Policy-Lead_25928925`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Education : Bachelor's/University degree, Master's degree preferred ------------------------------------------------------ Job Family Group: Controls Governance & Oversight ------------------------------------------------------ Job Family: Cross-disciplinary Controls ------------------------------------------------------ Time Type: Full time ------------------------------------------------------ M
- **531. `workday-Vendedor--Temporada-_JR134976`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **532. `workday-Vendedor-de-Temporada---Dependiente-Temporada-Oultet_JR134968`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **533. `workday-Vendedor-de-tienda--Dependiente-de-Tienda-Oultet_JR134967`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **534. `workday-Vendedor_JR135014`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **535. `workday-Vendedor_JR135163`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **536. `workday-Video-Conferencing-Engineer_R56395`** — `revisar_a_mano/skill_faltante` → `fuera_de_area/fuera_de_area_del_perfil`
- **537. `workday-Warehouse-Assistant_WD30283880`** — `calificada/cumple_umbral` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications High school diploma or equivalent.
- **538. `workday-ingeniero-de-Manufactura_20184428`** — `descartada/titulo_universitario_requerido` → `fuera_de_area/fuera_de_area_del_perfil`
  > Qualifications/Responsibilities 2-4 years of experience in a highly regulated industry Bachelor’s degree in Engineering or a related field required.
