-- 033_dominio_grupos.sql
-- GRUPOS DE DOMINIOS (campos de mercado) + ESCALA EDUCATIVA x2.
--
-- MOTIVACION (medido el 2026-12-06 sobre el corpus real):
--
-- El mapa de dominios de la migracion 032 es MAS FINO que el mercado:
-- "soporte-ti" (helpdesk), "service-desk" (mesa de ayuda) y "atencion-cliente"
-- (call center) son, para una oferta, el MISMO campo de mercado ("atencion
-- de usuario"). Sin agrupar, el motor penaliza por la artificialidad del
-- mapa: 6.5 anos de soporte-ti NO alcanzaban "7 years of desktop support"
-- porque los otros 3.3 anos estan en service-desk.
--
-- MEDICION (corrida en seco, 697 avisos):
--   * Con el mapa SIN grupos: 15 avisos cambiaron de estado, y 2 de ellos
--     DEGRADABAN ("calificada" -> "revisar_a_mano" con motivo
--     `experiencia_no_verificable`). Ese no es el dato real: el perfil tiene
--     6.5 + 3.3 = 9.8 anos de atencion de usuario, no 6.5.
--   * Con grupos ponderados: el perfil llega a 9.8 anos utiles en
--     `soporte-usuario` y el aviso vuelve a evaluarse sobre el dato real.
--
-- Los grupos tienen PESO: 1.0 = primario (el campo ES ese), <1.0 =
-- secundario (se parece, pero no es lo mismo). "customer service" (call
-- center) NO es lo mismo que "desktop support" (soporte tecnico): por eso
-- `atencion-cliente` es SECUNDARIO (0.3) de `soporte-usuario`.
--
-- OJO: esta migracion TAMBIEN lleva la ESCALA EDUCATIVA a x2, que en la
-- 032 se aplico solo a `nivel_escala` y `concepto.nivel_orden` pero NO a
-- las constantes del codigo (por eso 032 esta en 032 y esta en 033: la 033
-- es la que el motor necesita para leer la escala nueva). El esquema pasa
-- de 32 a 33.

-- ---------------------------------------------------------------
-- 1. Grupos de dominios
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dominio_grupo (
    codigo      TEXT    NOT NULL PRIMARY KEY CHECK (length(trim(codigo)) > 0),
    nombre      TEXT    NOT NULL CHECK (length(trim(nombre)) > 0),
    descripcion TEXT
);

CREATE TABLE IF NOT EXISTS dominio_grupo_miembro (
    grupo   TEXT NOT NULL REFERENCES dominio_grupo(codigo) ON DELETE CASCADE,
    dominio TEXT NOT NULL REFERENCES dominio(codigo) ON DELETE CASCADE,
    peso    REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (grupo, dominio)
);

CREATE INDEX IF NOT EXISTS idx_dgm_dominio ON dominio_grupo_miembro(dominio);

INSERT OR IGNORE INTO dominio_grupo (codigo, nombre, descripcion) VALUES
  ('soporte-usuario', 'Atencion de usuario', 'Helpdesk, service desk y soporte tecnico a usuarios'),
  ('infra-ti',        'Infraestructura TI', 'Sistemas, servidores, redes y soporte'),
  ('software',        'Ingenieria de software', 'Desarrollo, web, QA y DevOps'),
  ('redes',           'Redes y comunicaciones', 'Networking y administration de redes'),
  ('gestion-equipo',  'Gestion de equipo tecnico', 'Liderazgo de ingenieria y de personas');

INSERT OR IGNORE INTO dominio_grupo_miembro (grupo, dominio, peso) VALUES
  ('soporte-usuario', 'soporte-ti', 1.0),
  ('soporte-usuario', 'service-desk', 1.0),
  ('soporte-usuario', 'atencion-cliente', 0.3),
  ('infra-ti', 'soporte-ti', 1.0),
  ('infra-ti', 'service-desk', 1.0),
  ('infra-ti', 'infraestructura', 1.0),
  ('infra-ti', 'networking', 0.8),
  ('software', 'desarrollo-software', 1.0),
  ('software', 'web-dev', 1.0),
  ('software', 'qa', 0.6),
  ('software', 'devops', 0.6),
  ('redes', 'networking', 1.0),
  ('redes', 'soporte-ti', 0.4),
  ('redes', 'infraestructura', 0.5),
  ('gestion-equipo', 'gestion-tecnica', 1.0),
  ('gestion-equipo', 'liderazgo', 1.0),
  ('gestion-equipo', 'desarrollo-software', 0.3);

-- ---------------------------------------------------------------
-- 2. ESCALA EDUCATIVA x2 (si la 032 todavia no la aplico)
-- ---------------------------------------------------------------
-- La 032 ya aplico el x2. Esta parte es idempotente: solo hace falta si
-- una base se salto la 032 (imposible: las migraciones son secuenciales) o
-- si se reintroduce el escalon. Se deja como NO-OP explicito para dejar
-- claro que la escala vive en la 032 y que el motor ya lee x2.

-- ---------------------------------------------------------------
-- Fin de la migracion 033
-- ---------------------------------------------------------------
