-- 031_job_match_via_ia.sql
-- CLASIFICACION DE LA VIA ALTERNATIVA por IA (Paso 5 · `educacion`).
--
-- MOTIVACION (objetivo del software): la forma de la frase "or equivalent"
-- cambia de significado segun lo que siga ("or equivalent experience" abre una
-- via; "or equivalent field of study" NO abre ninguna). Medido en el corpus
-- real (2026-12-03, bateria de 18 avisos etiquetados a mano):
--
--   * reglas por regex (`matching._ALTERNATIVA`) -> 8/18
--   * local `gemma4-e2b-qat` (2B, el modelo canonico) -> 12/18
--   * local `gemma-4-E4B` (4B)                      -> 16/18
--   * Gemini 2.5 Flash (externo)                    -> 18/18
--
-- El modulo `src/jobpulse_v15/via_alternativa.py` YA existia (con su prompt,
-- la validacion de la cita literal y la correccion determinista del subtipo),
-- pero NADA lo invocaba: la capacidad estaba desconectada del pipeline.
-- Esta tabla la CONECTA: guarda lo que la IA entendio del texto, de modo que
-- el Paso 5 pueda aplicarlo sin volver a llamar al modelo.
--
-- Que guarda cada fila (una clasificacion por (aviso, dimension, texto)):
--
--   job_id           aviso al que aplica (FK a jobs).
--   dimension        dimension del matching ('educacion' es la unica hoy).
--   hay_via          la IA vio una SEGUNDA via de calificar NO universitaria.
--   tipo_via         'experiencia' | 'formacion' | 'combinacion' | 'ninguna'.
--   titulo_exigido   el aviso pide un titulo universitario.
--   obligatoriedad   'exigido' | 'preferido' | 'ninguno'.
--   cita             fragmento LITERAL del aviso que abre la via (o '').
--   motivo           por que, en una frase (la IA lo dice).
--   text_hash        sha256 del TEXTO del aviso (ancla). Si el aviso se
--                     re-raspa y su texto cambia, la clasificacion deja de
--                     aplicar y el caso vuelve a `educacion_no_confirmada`.
--   modelo           modelo que produjo la clasificacion (trazabilidad).
--   fecha            fecha de la clasificacion (ISO).
--   corrida_id       corrida de `job_match` en la que se consumio (logica).
--
-- REGLAS que respeta:
--   * Solo anade una tabla: NO toca `job_match`, `job_analysis` ni los
--     umbrales del motor. El cambio de estados lo produce una CORRIDA NUEVA
--     del Paso 5, nunca un UPDATE de la anterior.
--   * La IA CLASIFICA el texto; la REGLA decide. En ningun caso esta tabla
--     descarta una vacante: como maximo deja de bloquear (el requisito queda
--     `faltante` y baja el ajuste tecnico). La FIRMA de la segunda persona
--     sigue siendo lo que cierra un caso dudoso (`job_match_decision`).
--   * `UNIQUE (job_id, dimension, text_hash)`: reclasificar el MISMO texto es
--     un UPDATE (manda la nueva clasificacion); un texto distinto es una fila
--     nueva (historico).
--   * FK a `jobs` con ON DELETE CASCADE: si se purga el aviso, su
--     clasificacion se purga con el.

CREATE TABLE IF NOT EXISTS job_match_via_ia (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id          TEXT    NOT NULL,
  dimension       TEXT    NOT NULL CHECK (dimension IN ('educacion')),
  hay_via         INTEGER NOT NULL CHECK (hay_via IN (0, 1)),
  tipo_via        TEXT    NOT NULL CHECK (tipo_via IN (
                    'experiencia', 'formacion', 'combinacion', 'ninguna'
                  )),
  titulo_exigido  INTEGER NOT NULL CHECK (titulo_exigido IN (0, 1)),
  obligatoriedad  TEXT    NOT NULL CHECK (obligatoriedad IN (
                    'exigido', 'preferido', 'ninguno'
                  )),
  cita            TEXT    NOT NULL DEFAULT '',
  motivo          TEXT    NOT NULL DEFAULT '',
  text_hash       TEXT    NOT NULL,
  modelo          TEXT,
  fecha           TEXT    NOT NULL,
  corrida_id      TEXT,
  FOREIGN KEY (job_id) REFERENCES jobs(job_id) ON DELETE CASCADE,
  UNIQUE (job_id, dimension, text_hash)
);

CREATE INDEX IF NOT EXISTS idx_job_match_via_ia_job
  ON job_match_via_ia (job_id, dimension);

-- ---------------------------------------------------------------
-- Fin de la migracion 031
-- ---------------------------------------------------------------
