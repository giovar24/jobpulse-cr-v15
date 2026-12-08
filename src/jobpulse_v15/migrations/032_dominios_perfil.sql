-- 032_dominios_perfil.sql
-- CAPA 1 DE LA REGLA C: EL PERFIL POR "DOMINIOS" + ESCALON 3.5 DE
-- CERTIFICACION PROFESIONAL SUPERIOR.
--
-- MOTIVACION (decidido por el usuario el 2026-12-06, ver
-- `docs/PLAN_MEJORAS.md` §6.4):
--
-- El matching evalua REQUISITO POR REQUISITO y el perfil solo aporta 4
-- categorias (`skill`, `language`, `education`, `license`) + la SUMA total de
-- anos. Consecuencias medidas sobre el corpus real:
--
--   * `certification` (4x CCNA) es INFORMATIVA: el motor no la ve.
--   * `project` no tiene codigo canonico: el motor no la ve.
--   * `experience` solo se lee como SUMA: `cumple_experience` compara
--     `total_anos >= minimum`, asi que cuenta anos de RECEPCION DE
--     MATERIALES como si fueran de SOPORTE TECNICO. Eso no es una
--     puntuacion: es un DATO FALSO.
--
-- El usuario: "lo que busca es que el programa pueda resolver cuando es uno
-- u otro" y "se debe tomar todo el contexto de la oferta laboral con todo el
-- contexto de el cv para tomar una desicion, no es solo tomar una cantidad
-- de palabras que contengan el resultado... es mas concepto que una
-- informacion exacta".
--
-- ESTA MIGRACION SOLO PREPARA EL TERRENO (esquema + datos). NO cambia el
-- matching: los estados del Paso 5 solo cambian con una CORRIDA NUEVA.
--
-- REGLAS que respeta:
--   * Es una MIGRACION NUEVA (nunca `ALTER` manual ni editar una ya
--     aplicada). El esquema pasa de 31 a 32.
--   * No toca `job_match`: cualquier cambio de veredicto = corrida nueva.
--   * No borra ni funde nada: solo AGREGA tablas, columnas y filas.
--   * Los secretos y los datos personales del CV NO se tocan: esto es solo
--     el ESQUELETO (taxonomia de dominios) + una tabla de ASIGNACION.

-- ---------------------------------------------------------------
-- 1. Taxonomia de dominios (vocabulario compartido oferta <-> CV)
-- ---------------------------------------------------------------
-- Un dominio es un AREA DE TRABAJO ("soporte-ti", "networking",
-- "desarrollo-software"...). Es la unidad con la que se comparan los anos
-- de experiencia, las certificaciones y los proyectos del CV contra lo que
-- la oferta pide. No es lo mismo que `area` (que clasifica vacantes por
-- su titulo y filtra el Paso 5): el dominio es mas fino y describe CAPACIDAD.
--
-- `alias` son las frases que mapean a ese dominio (EN y ES). Las usa el
-- resolver de dominios (`dominios.resolver`); con las aliases cubriendo los
-- casos, un embedding no hace falta (el componente semantico se elimino el
-- 2026-11-11: `docs/PLAN_MEJORAS.md` §6.3).
CREATE TABLE IF NOT EXISTS dominio (
    codigo      TEXT    NOT NULL PRIMARY KEY CHECK (length(trim(codigo)) > 0),
    nombre      TEXT    NOT NULL CHECK (length(trim(nombre)) > 0),
    descripcion TEXT,
    categoria   TEXT    NOT NULL DEFAULT 'tecnico'
                CHECK (categoria IN ('tecnico', 'gestion', 'operaciones',
                                     'comercial', 'administrativo')),
    orden       INTEGER NOT NULL DEFAULT 0,
    activa      INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1))
);

-- Alias: cada alias apunta a un dominio. Sirven para mapear texto libre
-- ("technical support", "Service Desk Analyst") a un dominio canonico.
CREATE TABLE IF NOT EXISTS dominio_alias (
    alias       TEXT    NOT NULL COLLATE NOCASE CHECK (length(trim(alias)) > 0),
    dominio     TEXT    NOT NULL REFERENCES dominio(codigo) ON DELETE CASCADE,
    peso        REAL    NOT NULL DEFAULT 1.0,
    PRIMARY KEY (alias, dominio)
);

CREATE INDEX IF NOT EXISTS idx_dominio_alias_dominio ON dominio_alias(dominio);

-- NOTA: los GRUPOS de dominios (campos de mercado) van en la migracion **033**
-- (`033_dominio_grupos.sql`): la 032 ya se aplico a la BD real antes de
-- medir que el mapa sin grupos degradaba avisos. No se edita una migracion
-- ya aplicada.

-- ---------------------------------------------------------------
-- 2. Asignacion de dominios a los HECHOS del perfil
-- ---------------------------------------------------------------
-- Que hechos del CV pertenecen a que dominio. Se llena con el resolver
-- (`dominios.asignar_fact`) o a mano; el matching lo lee para saber:
--   * "2+ years of technical support" -> busca hechos de dominio
--     `soporte-ti` y SUMA sus anos (no los 16 anos totales).
--   * "or CCNA" -> busca hechos de dominio `networking` con esa
--     certificacion.
--
-- `anos` es la duracion del hecho cuando el hecho es de experiencia (se
-- copia de `candidate_profile_facts.numeric_value` para no depender del
-- calculo cada vez).
CREATE TABLE IF NOT EXISTS profile_fact_dominio (
    profile_fact_id INTEGER NOT NULL
        REFERENCES candidate_profile_facts(profile_fact_id) ON DELETE CASCADE,
    dominio         TEXT    NOT NULL REFERENCES dominio(codigo) ON DELETE CASCADE,
    anos            REAL,
    confianza       REAL    NOT NULL DEFAULT 1.0,
    fuente          TEXT    NOT NULL DEFAULT 'regla'
                   CHECK (fuente IN ('regla', 'ia', 'manual')),
    PRIMARY KEY (profile_fact_id, dominio)
);

CREATE INDEX IF NOT EXISTS idx_pfd_dominio ON profile_fact_dominio(dominio);
CREATE INDEX IF NOT EXISTS idx_pfd_anos ON profile_fact_dominio(dominio, anos);

-- ---------------------------------------------------------------
-- 3. Dominios que PIDE cada oferta (lo que el aviso nombra)
-- ---------------------------------------------------------------
-- Tabla GEMELA de la anterior, pero del lado de la oferta. La llena el pase
-- de IA (`via_alternativa.py` / el pase de conceptos): la IA lee el aviso
-- COMPLETO y devuelve CONCEPTOS (que dominio pide, que via abre, que nivel
-- declara) con cita literal; aqui se guardan ANCLADOS al texto del aviso
-- (como `job_match_via_ia`), para que el Paso 5 sea determinista.
--
-- La IA NO decide: clasifica. La regla decide.
CREATE TABLE IF NOT EXISTS job_dominio (
    job_id      TEXT    NOT NULL REFERENCES jobs(job_id) ON DELETE CASCADE,
    dominio     TEXT    NOT NULL REFERENCES dominio(codigo) ON DELETE CASCADE,
    peso        REAL    NOT NULL DEFAULT 1.0,
    minimo_anos REAL,
    cita        TEXT    NOT NULL DEFAULT '',
    text_hash   TEXT    NOT NULL,
    modelo      TEXT,
    fecha       TEXT    NOT NULL DEFAULT (date('now')),
    PRIMARY KEY (job_id, dominio)
);

CREATE INDEX IF NOT EXISTS idx_job_dominio_dominio ON job_dominio(dominio);

-- ---------------------------------------------------------------
-- 4. ESCALON 3.5: "CERTIFICACION PROFESIONAL SUPERIOR"
-- ---------------------------------------------------------------
-- La escalera educativa es (misma que `nivel_escala`):
--   1 secundaria
--   2 superior de ciclo corto (tecnico)
--   3 estudiante avanzado
--   4 titulo universitario
--   5 posgrado
--
-- Una certificacion profesional superior (CCNA, CCNP, CCIE/CCNE, CompTIA)
-- NO CABE en ningun escalon: no es un titulo universitario, pero el mercado
-- la trata casi como uno (el usuario: "este ultimo se considera casi como un
-- titulo universitario"). Por eso se inserta el escalon intermedio 3.5.
--
-- SQLite no tiene numeros decimales para INTEGER, asi que el orden se
-- multiplica por 2: 1, 2, 3, 4, 5 pasan a 2, 4, 6, 8, 10 y el nuevo
-- escalon 3.5 es 7. Es el mismo truco que uso `nivel_escala` con el
-- orden de idiomas.
--
-- OJO: `nivel_escala` y `concepto.nivel_orden` se CORREN (x2) en esta
-- migracion. `matching.py` lee esos numeros -> hay que actualizar las
-- constantes de `matching.py` (NIVEL_*) en el MISMO cambio, o el motor
-- dejaria de comparar bien. La migracion 032 y ese cambio de codigo van
-- juntos (los tests de migraciones lo comprueban).
UPDATE nivel_escala
   SET orden = orden * 2
 WHERE categoria = 'education';

INSERT OR IGNORE INTO nivel_escala (categoria, codigo, orden) VALUES
  ('education', 'certificacion_profesional', 7);

UPDATE concepto
   SET nivel_orden = nivel_orden * 2
 WHERE categoria = 'education' AND nivel_orden IS NOT NULL;

-- ---------------------------------------------------------------
-- 5. Semilla de la taxonomia de dominios
-- ---------------------------------------------------------------
-- Se insertan los dominios base y sus alias. Son la SEMILLA del sistema
-- (como `src/jobpulse_v15/seeds/areas.json` para las areas): se cargan con
-- un INSERT ... ON CONFLICT DO NOTHING, de modo que aplicarla dos veces no
-- rompe nada.
INSERT OR IGNORE INTO dominio (codigo, nombre, descripcion, categoria, orden) VALUES
  ('soporte-ti',        'Soporte TI',                 'Helpdesk, service desk, soporte tecnico a usuarios', 'tecnico', 10),
  ('service-desk',      'Service Desk',               'Atencion de incidentes y mesa de ayuda', 'tecnico', 20),
  ('soporte-software',  'Soporte de software',         'Mantenimiento, testing y soporte de aplicaciones', 'tecnico', 30),
  ('networking',        'Networking',                 'Redes, routing, switching, Cisco', 'tecnico', 40),
  ('desarrollo-software','Desarrollo de software',     'Programacion, frameworks, APIs', 'tecnico', 50),
  ('web-dev',           'Desarrollo web',              'HTML, CSS, JS, frameworks de navegador', 'tecnico', 60),
  ('qa',                'QA y testing',                'Pruebas funcionales, automatizadas', 'tecnico', 70),
  ('devops',            'DevOps',                     'CI/CD, IaC, cloud, contenedores', 'tecnico', 80),
  ('datos',             'Datos',                      'SQL, ETL, BI, analisis', 'tecnico', 90),
  ('seguridad',         'Seguridad de la informacion', 'Ciberseguridad, pentesting, compliance', 'tecnico', 100),
  ('infraestructura',   'Infraestructura',            'Servidores, storage, virtualizacion', 'tecnico', 110),
  ('gestion-tecnica',   'Gestion tecnica',            'Liderazgo de equipos de ingenieria', 'gestion', 120),
  ('liderazgo',         'Liderazgo',                  'Gestion de personas, equipos, proyectos', 'gestion', 130),
  ('atencion-cliente',  'Atencion al cliente',        'Call center, servicio al cliente, CX', 'operaciones', 140),
  ('logistica',         'Logistica',                  'Recepcion de materiales, almacen, inventario', 'operaciones', 150),
  ('produccion',        'Produccion',                 'Planta, manufactura, calidad', 'operaciones', 160),
  ('ventas',            'Ventas',                     'Ventas, comercial, cuentas', 'comercial', 170),
  ('administracion',    'Administracion',             'Contabilidad, finanzas, RRHH, legal', 'administrativo', 180),
  ('mercadeo',          'Mercadeo',                   'Marketing, comunicacion, marca', 'comercial', 190),
  ('diseno',            'Diseno',                     'UX/UI, diseno grafico, industrial', 'tecnico', 200),
  ('salud',             'Salud',                      'Enfermeria, medicina,取向 clinico', 'operaciones', 210),
  ('educacion',         'Educacion',                  'Ensenanza, capacitacion,ISTER', 'operaciones', 220);

-- Alias: frases de ofertas (EN) y del CV (EN/ES) -> dominio. El resolver
-- (`dominios.resolver`) usa esta tabla; es el sustituto DETERMINISTA del
-- embedding que se elimino (sin alias, "Service Desk Analyst" y "technical
-- support" no se encontrarian).
INSERT OR IGNORE INTO dominio_alias (alias, dominio, peso) VALUES
  -- soporte TI
  ('technical support', 'soporte-ti', 1.0),
  ('it support', 'soporte-ti', 1.0),
  ('technical support specialist', 'soporte-ti', 1.0),
  ('it support analyst', 'soporte-ti', 1.0),
  ('application support', 'soporte-ti', 1.0),
  ('application support specialist', 'soporte-ti', 1.0),
  ('soporte tecnico', 'soporte-ti', 1.0),
  ('soporte de aplicaciones', 'soporte-ti', 1.0),
  ('desktop support', 'soporte-ti', 0.9),
  ('end user support', 'soporte-ti', 0.9),
  ('helpdesk', 'soporte-ti', 0.9),
  ('help desk', 'soporte-ti', 0.9),
  ('mesa de ayuda', 'soporte-ti', 0.9),
  -- service desk
  ('service desk', 'service-desk', 1.0),
  ('service desk analyst', 'service-desk', 1.0),
  ('service desk operator', 'service-desk', 1.0),
  ('customer service desk', 'service-desk', 0.9),
  ('mesa de servicio', 'service-desk', 1.0),
  -- soporte de software
  ('software support', 'soporte-software', 1.0),
  ('software support engineer', 'soporte-software', 1.0),
  ('technical support engineer', 'soporte-software', 0.8),
  ('soporte de software', 'soporte-software', 1.0),
  -- networking
  ('networking', 'networking', 1.0),
  ('network support', 'networking', 1.0),
  ('network support engineer', 'networking', 1.0),
  ('network engineer', 'networking', 1.0),
  ('network administrator', 'networking', 1.0),
  ('cisco', 'networking', 1.0),
  ('ccna', 'networking', 1.0),
  ('ccnp', 'networking', 1.0),
  ('ccie', 'networking', 1.0),
  ('ccne', 'networking', 1.0),
  ('routing', 'networking', 0.9),
  ('switching', 'networking', 0.9),
  ('redes', 'networking', 1.0),
  -- desarrollo de software
  ('software development', 'desarrollo-software', 1.0),
  ('software engineer', 'desarrollo-software', 1.0),
  ('software developer', 'desarrollo-software', 1.0),
  ('software development experience', 'desarrollo-software', 1.0),
  ('full stack developer', 'desarrollo-software', 1.0),
  ('backend developer', 'desarrollo-software', 1.0),
  ('front end developer', 'desarrollo-software', 0.9),
  ('desarrollo de software', 'desarrollo-software', 1.0),
  ('desarrollador de software', 'desarrollo-software', 1.0),
  ('programacion', 'desarrollo-software', 0.9),
  ('programación', 'desarrollo-software', 0.9),
  -- web
  ('web development', 'web-dev', 1.0),
  ('web developer', 'web-dev', 1.0),
  ('frontend developer', 'web-dev', 1.0),
  ('front-end developer', 'web-dev', 1.0),
  ('desarrollo web', 'web-dev', 1.0),
  ('desarrollador web', 'web-dev', 1.0),
  ('html', 'web-dev', 0.8),
  ('css', 'web-dev', 0.8),
  ('javascript', 'web-dev', 0.9),
  ('react', 'web-dev', 0.9),
  ('angular', 'web-dev', 0.9),
  -- qa
  ('quality assurance', 'qa', 1.0),
  ('qa engineer', 'qa', 1.0),
  ('software quality assurance', 'qa', 1.0),
  ('testing', 'qa', 0.8),
  ('test tooling', 'qa', 0.9),
  ('pruebas', 'qa', 0.9),
  -- devops
  ('devops', 'devops', 1.0),
  ('ci/cd', 'devops', 1.0),
  ('ci cd pipelines', 'devops', 1.0),
  ('continuous integration', 'devops', 0.9),
  ('continuous delivery', 'devops', 0.9),
  ('kubernetes', 'devops', 0.9),
  ('docker', 'devops', 0.9),
  ('aws', 'devops', 0.8),
  ('azure', 'devops', 0.8),
  -- datos
  ('data analyst', 'datos', 1.0),
  ('data engineer', 'datos', 1.0),
  ('business intelligence', 'datos', 0.9),
  ('sql', 'datos', 0.8),
  ('etl', 'datos', 0.9),
  ('power bi', 'datos', 0.9),
  -- seguridad
  ('cybersecurity', 'seguridad', 1.0),
  ('information security', 'seguridad', 1.0),
  ('security analyst', 'seguridad', 1.0),
  ('security operations', 'seguridad', 0.9),
  ('compliance', 'seguridad', 0.8),
  ('seguridad de la informacion', 'seguridad', 1.0),
  -- infraestructura
  ('system administrator', 'infraestructura', 1.0),
  ('systems administrator', 'infraestructura', 1.0),
  ('server administration', 'infraestructura', 1.0),
  ('virtualization', 'infraestructura', 0.9),
  ('storage', 'infraestructura', 0.8),
  -- gestion
  ('engineering manager', 'gestion-tecnica', 1.0),
  ('technical manager', 'gestion-tecnica', 1.0),
  ('leading or managing engineering teams', 'gestion-tecnica', 1.0),
  ('leading engineering teams', 'gestion-tecnica', 1.0),
  ('managing engineering teams', 'gestion-tecnica', 1.0),
  ('leading or managing teams', 'gestion-tecnica', 0.9),
  ('gestion de equipos de ingenieria', 'gestion-tecnica', 1.0),
  ('project manager', 'liderazgo', 0.9),
  ('project management', 'liderazgo', 0.9),
  ('people leadership', 'liderazgo', 0.9),
  ('team leadership', 'liderazgo', 0.9),
  -- atencion al cliente
  ('customer service', 'atencion-cliente', 1.0),
  ('customer service representative', 'atencion-cliente', 1.0),
  ('customer support', 'atencion-cliente', 1.0),
  ('client service', 'atencion-cliente', 0.9),
  ('call center', 'atencion-cliente', 0.9),
  ('atencion al cliente', 'atencion-cliente', 1.0),
  ('servicio al cliente', 'atencion-cliente', 1.0),
  -- logistica
  ('materials receiving', 'logistica', 1.0),
  ('materials receiving supervisor', 'logistica', 1.0),
  ('receiving supervisor', 'logistica', 1.0),
  ('warehouse', 'logistica', 1.0),
  ('inventory', 'logistica', 0.9),
  ('logistics', 'logistica', 1.0),
  ('recepcion de materiales', 'logistica', 1.0),
  ('almacenamiento', 'logistica', 1.0),
  -- produccion
  ('production', 'produccion', 1.0),
  ('manufacturing', 'produccion', 1.0),
  ('quality control', 'produccion', 0.9),
  ('planta', 'produccion', 0.9),
  -- ventas
  ('sales', 'ventas', 1.0),
  ('account executive', 'ventas', 1.0),
  ('business development', 'ventas', 0.9),
  ('ventas', 'ventas', 1.0),
  -- administracion
  ('accounting', 'administracion', 1.0),
  ('accounts payable', 'administracion', 1.0),
  ('accounts receivable', 'administracion', 1.0),
  ('human resources', 'administracion', 1.0),
  ('hr', 'administracion', 0.8),
  ('finance', 'administracion', 1.0),
  ('legal', 'administracion', 0.9),
  ('payroll', 'administracion', 1.0),
  ('administracion', 'administracion', 1.0),
  ('administracion y finanzas', 'administracion', 1.0),
  -- mercadeo
  ('marketing', 'mercadeo', 1.0),
  ('digital marketing', 'mercadeo', 0.9),
  ('comunicacion', 'mercadeo', 0.9),
  ('mercadeo', 'mercadeo', 1.0),
  -- diseno
  ('ux', 'diseno', 1.0),
  ('ui', 'diseno', 1.0),
  ('user experience', 'diseno', 1.0),
  ('graphic design', 'diseno', 1.0),
  ('diseno grafico', 'diseno', 1.0),
  -- salud
  ('nursing', 'salud', 1.0),
  ('clinical', 'salud', 0.9),
  ('patient care', 'salud', 1.0),
  -- educacion
  ('teaching', 'educacion', 1.0),
  ('trainer', 'educacion', 0.8),
  ('capacitacion', 'educacion', 1.0),
  ('ensenanza', 'educacion', 1.0);

-- ---------------------------------------------------------------
-- Fin de la migracion 032
-- ---------------------------------------------------------------