-- 035_job_nota_huecos.sql
-- NOTA INFORMATIVA de huecos criticos por aviso (combinacion A + C de R7).
--
-- MOTIVACION: R7 cerro que NO se construye un compendio de conocimientos por
-- titulo (2026-12-11): el "equivalente" se evalua por los DOMINIOS que pide
-- cada aviso (capa 2 de la regla C). Falta una pieza HUMANA: decirle a la
-- persona, en lenguaje llano, QUE conocimiento puede faltarle y por que.
--
-- Esta tabla guarda esa NOTA. NO es un veredicto:
--   * La REGLA calcula los huecos: los dominios de `job_dominio` (vigentes
--     por `text_hash`) que el perfil NO cubre segun `profile_fact_dominio`
--     (directo o por grupo). Determinista y auditable.
--   * La IA solo REDACTA la explicacion de cada hueco, con cita LITERAL del
--     aviso. Sin cita no se guarda el item.
--   * NADA de esta tabla entra en `job_match`, `viabilidad` ni el ranking ATS:
--     es texto informativo para la UI.
--
-- Ancla doble: `text_hash` (texto del aviso) y `perfil_hash` (hechos del
-- perfil). Si cambia cualquiera de los dos, la nota es OBSOLETA y se regenera
-- (una certificacion nueva puede cerrar un hueco).
--
-- Estados:
--   ok         -> hay huecos y la IA los explico.
--   sin_huecos -> el perfil cubre los dominios del aviso (no se llama a la IA).
--   sin_datos  -> el aviso no tiene dominios clasificados (corre run_dominios.py).
--
-- Una fila por aviso (la vigente); regenerar es un UPDATE.
-- FK a jobs con ON DELETE CASCADE.

CREATE TABLE IF NOT EXISTS job_nota_huecos (
  job_id       TEXT PRIMARY KEY,
  text_hash    TEXT NOT NULL,
  perfil_hash  TEXT NOT NULL,
  modelo       TEXT,
  fecha        TEXT NOT NULL,
  estado       TEXT NOT NULL CHECK (estado IN ('ok', 'sin_huecos', 'sin_datos')),
  resumen      TEXT NOT NULL DEFAULT '',
  notas_json   TEXT NOT NULL DEFAULT '[]',
  FOREIGN KEY (job_id) REFERENCES jobs(job_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_job_nota_huecos_fecha
  ON job_nota_huecos (fecha);

-- ---------------------------------------------------------------
-- Fin de la migracion 035
-- ---------------------------------------------------------------
