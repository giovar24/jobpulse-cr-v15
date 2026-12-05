-- 030_normalizar_employment_type.sql
-- TIPOS DE EMPLEO CON VARIAS GRAFÍAS -> UNA SOLA FORMA CANÓNICA.
--
-- MOTIVACION (medido 2026-12-05): el prompt de la IA pide "Full-time",
-- "Part-time", "Contract" o "Internship", pero el modelo local (gemma4-e2b-qat)
-- devuelve también "Full time", "FullTime", "Full Time", "Part time" o "—".
-- El resultado eran cuatro grafías del MISMO tipo de empleo en `jobs`:
--
--   Full-time 404 | Full time 195 | FullTime 6 | Full Time 5 | Part time 3 | — 1
--
-- Normalizar SOLO en la extracción no arregla lo ya guardado, y cualquier
-- consulta por `employment_type = 'Full-time'` se deja fuera 206 avisos.
-- Esta migración es de DATOS: no cambia el esquema.
--
-- REGLAS:
--   * Solo se tocan las variantes CONOCIDAS (las de arriba y sus equivalentes
--     en español). Un valor desconocido se deja intacto: no se inventa un tipo.
--   * Idempotente: reejecutarla no cambia nada.
--   * "—" y "-" son relleno del modelo, no un tipo: pasan a NULL (el aviso
--     queda como "sin dato", que es la verdad).
--
-- La normalización de las filas NUEVAS vive en
-- `ia_enrichment._normalizar_employment_type` (misma tabla de equivalencias).

UPDATE jobs SET employment_type = 'Full-time'
WHERE employment_type IN (
    'Full time', 'FullTime', 'Full Time', 'full-time', 'full time', 'fulltime',
    'Tiempo completo', 'tiempo completo', 'Jornada completa', 'jornada completa'
);

UPDATE jobs SET employment_type = 'Part-time'
WHERE employment_type IN (
    'Part time', 'PartTime', 'part-time', 'part time', 'parttime',
    'Medio tiempo', 'medio tiempo', 'Jornada parcial', 'jornada parcial'
);

UPDATE jobs SET employment_type = 'Contract'
WHERE employment_type IN (
    'contract', 'Contractor', 'contractor', 'Freelance', 'freelance',
    'Contrato', 'contrato'
);

UPDATE jobs SET employment_type = 'Internship'
WHERE employment_type IN (
    'internship', 'Pasantía', 'pasantia', 'Pasantia', 'Practicante', 'practicante',
    'Práctica', 'practica'
);

UPDATE jobs SET employment_type = 'Temporary'
WHERE employment_type IN (
    'temporary', 'Temporal', 'temporal'
);

UPDATE jobs SET employment_type = NULL
WHERE employment_type IN ('—', '–', '-', '');
