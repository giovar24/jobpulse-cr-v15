-- 029_profile_hole_decision.sql
-- HUECOS DEL PERFIL QUE EL TITULAR DECIDIO **NO APLICAR**.
--
-- MOTIVACION (criterio S1 del plan de mejores puestos): el flujo
-- «Completar perfil» calcula de forma determinista lo que el CORPUS pide y el
-- perfil no registra. El titular marca solo lo que realmente tiene; lo que no
-- marca no se guarda como hecho (nunca se inventa un dato). Pero sin un
-- registro de "lo revise y no aplica", el hueco se recalculaba en cada
-- apertura y volvia a preguntarse SIEMPRE: el flujo no podia cerrarse nunca.
--
-- Que guarda cada fila (una decision por (categoria, codigo)):
--
--   categoria   categoria del motor a la que pertenece el hueco
--               ('skill' | 'language' | 'education' | 'license').
--   codigo      `codigo_canonico` del hueco (la cola de la taxonomia ya lo
--               exige; un hueco sin codigo no se puede descartar: seria
--               descartar a ciegas).
--   nota        por que no aplica (texto libre, opcional).
--   decidido_en fecha ISO de la decision.
--
-- REGLAS que respeta:
--   * Solo anade una tabla: NO toca `candidate_profile_facts` ni el matching.
--     Un hueco descartado NO es un hecho: el motor sigue sin verlo (es
--     honesto: la persona declaro que no lo tiene).
--   * `PRIMARY KEY (categoria, codigo)`: descartar dos veces el mismo hueco
--     es un UPDATE (la ultima decision manda), no filas duplicadas.
--   * Si mas adelante el titular registra el hecho (p. ej. obtiene la
--     licencia), el hecho manda: `calcular_huecos` lo excluye por estar en el
--     perfil y `ProfileStore.save_many` retira la decision vieja para que no
--     quede una decision huerfana.
--   * Cargar el perfil de OTRA persona (`reemplazar`) borra tambien estas
--     decisiones: son del titular, no de la maquina.

CREATE TABLE IF NOT EXISTS profile_hole_decision (
  categoria   TEXT NOT NULL CHECK (categoria IN (
                'skill', 'language', 'education', 'license'
              )),
  codigo      TEXT NOT NULL,
  nota        TEXT,
  decidido_en TEXT NOT NULL,
  PRIMARY KEY (categoria, codigo)
);

CREATE INDEX IF NOT EXISTS idx_profile_hole_decision_categoria
  ON profile_hole_decision (categoria);

-- ---------------------------------------------------------------
-- Fin de la migracion 029
-- ---------------------------------------------------------------
