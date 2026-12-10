-- 034_limpiar_salario_y_languages_basura.sql
-- QUITA LOS DATOS BASURA QUE YA HABIAN QUEDADO GUARDADOS.
--
-- MOTIVACION (medido el 2026-12-09 sobre el corpus real, 697 avisos):
--
-- Esta migracion es de DATOS: no cambia el esquema. Limpia lo que los
-- extractores de una version anterior dejaron guardado y que el motor
-- leia como si fuera un dato real.
--
-- 1. SALARIO DE RELLENO
--    ANE publica el rango "₡1 - ₡1" en casi todos sus avisos: es un
--    MARCADOR de posicion, no una compensacion. El contador de huecos ya
--    lo sabia (`_RE_SALARIO_FALSO`), pero el EXTRACTOR no: como `salary_raw`
--    era truthy, se consultaba al modelo, que respondia `salary_min=1` y
--    la basura quedaba guardada. Medido: 18 avisos de ANE con `salary_min`
--    entre 1 y 111 (₡1, ₡2, ₡111). La regla ahora vive en
--    `salario.es_salario_de_relleno` (fuente unica) y la usan el contador Y
--    el extractor, asi que no puede volver a pasar.
--
--    Aqui se BORRA el valor guardado (no se corrige a mano): el aviso queda
--    como "sin dato de salario", que es la verdad.
--
-- 2. `languages` CONTAMINADO
--    El modelo local confunde `languages` con lenguajes de programacion
--    (Python, Java, JavaScript, HTML, CSS) y con LUGARES (grecia, costa
--    rica). Un idioma que la taxonomia no reconoce no puede ser requisito,
--    asi que el motor lo IGNORA EN SILENCIO. Medido: 3 avisos con `languages`
--    contaminado que quedaban SIN requisito de idioma para siempre (el guard
--    "if not languages" bloqueaba la re-extraccion), aunque su texto dijera
--    "English B2".
--
--    Se BORRA el campo contaminado: el aviso vuelve a ser "hueco" y el
--    pase IA lo re-consulta (la puerta ahora mira si hay un IDIOMA REAL, no
--    si el campo esta lleno).
--
-- REGLAS:
--   * Solo se tocan los valores MEDIDOS, no una regla general: no se borra
--     un idioma real ("ingles", "español") ni un rango de >=4 cifras.
--   * Idempotente: reejecutarla no cambia nada.
--   * No se borra `skills`: sus frases largas las filtra el extractor.

-- ---------------------------------------------------------------
-- 1. Salario de relleno: el valor no es un dato -> NULL
-- ---------------------------------------------------------------
-- El rango de ANE es "₡1 - ₡1" (o "₡111 - ₡111", "₡1 - ₡2"): un numero de
-- HASTA 3 cifras. Un rango real ("₡1000 - ₡2000") tiene 4+ cifras y NO se
-- toca. El `GLOB` con 4 digitos consecutivos detecta "tiene 4 o mas".
--
-- Se borran SOLO los que traen el simbolo del colon (₡), que es como
-- ANE los publica.
UPDATE jobs
SET salary_min = NULL,
    salary_max = NULL
WHERE salary_min IS NOT NULL
  AND salary_min < 1000
  AND TRIM(COALESCE(salary_raw, '')) <> ''
  AND salary_raw LIKE '%₡%'
  AND (
       (salary_raw LIKE '%-%' OR salary_raw LIKE '%–%' OR salary_raw LIKE '%—%')
       AND salary_raw NOT GLOB '*[0-9][0-9][0-9][0-9]*'
  );

-- El `salary_raw` se conserva: es el texto que publico la FUENTE (el
-- marcador). Lo que se borra es la INTERPRETACION numerica inventada.

-- ---------------------------------------------------------------
-- 2. `languages` CONTAMINADO -> NULL (el aviso vuelve a ser hueco)
-- ---------------------------------------------------------------
-- Solo se limpia cuando el campo NO contiene NINGUN idioma real.
--
-- La lista son las escrituras REALES que traia el corpus (medidas el
-- 2026-12-09: 23 claves distintas). Se listan las que son un IDIOMA
-- (incluidas las acentuadas y las de los tableros en ingles); las que NO
-- son idiomas (Python, Java, grecia, costa rica, "American English")
-- quedan fuera y por eso su aviso se limpia.
--
-- La misma regla la aplica el codigo con `idiomas.nombre_idioma_a_variante`
-- (que ademas ignora lo que va entre parentesis: "Traditional Chinese
-- (Taiwan)" -> "chino").
UPDATE jobs
SET languages = NULL
WHERE languages IS NOT NULL
  AND TRIM(languages) NOT IN ('', '[]', '{}', 'null')
  AND NOT EXISTS (
      SELECT 1
      FROM json_each(jobs.languages) AS je
      WHERE je.key IN (
          -- espanol
          'espanol', 'español', 'Español', 'spanish', 'Spanish', 'es',
          'castellano',
          -- ingles
          'ingles', 'inglés', 'Inglés', 'english', 'English',
          -- frances
          'frances', 'francés', 'french', 'French', 'fr',
          -- aleman / portugues / italiano
          'aleman', 'alemán', 'german', 'German', 'de',
          'portugues', 'portugués', 'portuguese', 'Portuguese', 'pt',
          'italiano', 'italian', 'it',
          -- chino / japones / coreano / arabe / neerlandes
          'chino', 'chinese', 'Chinese', 'mandarin', 'Mandarin',
          'simplified chinese', 'Simplified Chinese',
          'traditional chinese', 'Traditional Chinese',
          'japones', 'japonés', 'japanese', 'Japanese',
          'coreano', 'korean', 'Korean',
          'arabe', 'árabe', 'arabic', 'Arabic',
          'neerlandes', 'neerlandés', 'dutch', 'Dutch'
      )
  );

-- ---------------------------------------------------------------
-- Fin de la migracion 034
-- ---------------------------------------------------------------
