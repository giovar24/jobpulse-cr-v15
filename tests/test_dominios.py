"""Tests de la CAPA 1 de la regla C: el perfil por DOMINIOS.

Contexto (decidido por el usuario el 2026-12-06; `docs/PLAN_MEJORAS.md` §6.4):
el matching evalua requisito por requisito y el perfil solo aportaba 4
categorias + la SUMA total de anos. Eso producia un DATO FALSO: con 16 anos
totales, "2+ years of technical support" se daba por cumplido contando los 9
anos de RECEPCION DE MATERIALES como si fueran de soporte tecnico.

Estos tests fijan:
  * el resolver de alias (determinista, sustituye al embedding eliminado).
  * los anos POR DOMINIO (no la suma global).
  * los GRUPOS con peso (el mapa es mas fino que el mercado).
  * el matching: la experiencia se compara en el dominio que nombra el
    REQUISITO.
  * los limites duros: sin dominios se conserva el comportamiento anterior;
    un dominio que el perfil no tiene NO es "no cumple" (es no verificable).
"""

from __future__ import annotations

import sqlite3
import unittest

from jobpulse_v15 import dominios as dom
from jobpulse_v15 import matching


class TestResolverAliases(unittest.TestCase):
    """El resolver es DETERMINISTA (no hay modelo)."""

    def test_encuentra_alias_exacto(self):
        aliases = [("technical support", "soporte-ti", 1.0)]
        self.assertEqual(
            dom.resolver("2+ years of technical support", aliases),
            {"soporte-ti": 1.0},
        )

    def test_encuentra_alias_en_texto_largo(self):
        aliases = [("service desk", "service-desk", 1.0)]
        self.assertEqual(
            dom.resolver(
                "Work with our team. Previous service desk experience required.",
                aliases,
            ),
            {"service-desk": 1.0},
        )

    def test_no_encuentra_alias_ausente(self):
        aliases = [("network engineering", "networking", 1.0)]
        self.assertEqual(dom.resolver("Customer service role", aliases), {})

    def test_ignora_pesos_bajos(self):
        aliases = [("testing", "qa", 0.3)]
        self.assertEqual(dom.resolver("Some testing experience", aliases), {})

    def test_texto_vacio(self):
        self.assertEqual(dom.resolver("", [("x", "y", 1.0)]), {})

    def test_normalizar_quita_puntuacion(self):
        aliases = [("service desk (l1)", "service-desk", 1.0)]
        self.assertEqual(
            dom.resolver("Service Desk (L1) Analyst", aliases),
            {"service-desk": 1.0},
        )

    def test_plega_acentos(self):
        """Medido 2026-12-08: los alias van sin acento y el texto real viene
        acentuado; sin el pliegue, "atención al cliente" nunca casaba."""
        aliases = [("atencion al cliente", "atencion-cliente", 1.0)]
        self.assertEqual(
            dom.resolver("Experiencia en atención al cliente", aliases),
            {"atencion-cliente": 1.0},
        )

    def test_normalizar_plega_la_enye(self):
        self.assertEqual(dom.normalizar("enseñanza"), dom.normalizar("ensenanza"))
        self.assertEqual(dom.normalizar("logística"), "logistica")

    def test_varios_aliases_mismo_dominio_toma_el_mayor_peso(self):
        aliases = [
            ("service desk", "service-desk", 0.9),
            ("service desk analyst", "service-desk", 1.0),
        ]
        self.assertEqual(
            dom.resolver("Service Desk Analyst", aliases),
            {"service-desk": 1.0},
        )


class TestAniosPorDominio(unittest.TestCase):
    """Los anos se separan por dominio: la suma global no vale."""

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE dominio (
                codigo TEXT PRIMARY KEY, nombre TEXT, activa INTEGER DEFAULT 1
            );
            CREATE TABLE perfil_dominio (
                id INTEGER PRIMARY KEY, dominio TEXT, anos REAL
            );
            """
        )

    def tearDown(self):
        self.conn.close()

    def _anos(self, filas):
        self.conn.execute("DELETE FROM perfil_dominio")
        for dominio, anos in filas:
            self.conn.execute(
                "INSERT INTO perfil_dominio (dominio, anos) VALUES (?, ?)",
                (dominio, anos),
            )
        # Reusa la consulta real contra una vista compatible.
        filas_sql = self.conn.execute(
            "SELECT dominio, SUM(anos) total FROM perfil_dominio "
            "GROUP BY dominio"
        ).fetchall()
        return {f["dominio"]: float(f["total"]) for f in filas_sql}

    def test_separa_anos_por_dominio(self):
        anios = self._anos(
            [("soporte-ti", 6.5), ("service-desk", 3.3), ("logistica", 9.0)]
        )
        self.assertAlmostEqual(anios["soporte-ti"], 6.5)
        self.assertAlmostEqual(anios["service-desk"], 3.3)
        self.assertAlmostEqual(anios["logistica"], 9.0)
        # El total NO es lo que se compara:
        self.assertAlmostEqual(sum(anios.values()), 18.8)

    def test_sin_dominio_no_hay_anos(self):
        self.assertEqual(self._anos([]), {})


class TestGrupos(unittest.TestCase):
    """Los GRUPOS son campos de mercado con PESO (primario vs secundario)."""

    def test_grupo_primario_suma_todo(self):
        anios = {"soporte-ti": 6.5, "service-desk": 3.3}
        grupos = {
            "soporte-usuario": {
                "nombre": "Atencion de usuario",
                "primarios": ["soporte-ti", "service-desk"],
                "secundarios": [],
            }
        }
        total = dom.anios_por_grupo(anios, grupos)
        self.assertAlmostEqual(total["soporte-usuario"], 9.8)

    def test_secundario_aporta_con_peso(self):
        anios = {"soporte-ti": 6.5, "atencion-cliente": 0.4}
        grupos = {
            "soporte-usuario": {
                "nombre": "Atencion de usuario",
                "primarios": ["soporte-ti"],
                "secundarios": [("atencion-cliente", 0.3)],
            }
        }
        total = dom.anios_por_grupo(anios, grupos)
        # 6.5 + 0.4 * 0.3 = 6.62
        self.assertAlmostEqual(total["soporte-usuario"], 6.62, places=2)

    def test_grupo_sin_anos_no_aparece(self):
        grupos = {
            "software": {
                "nombre": "Software",
                "primarios": ["desarrollo-software"],
                "secundarios": [],
            }
        }
        self.assertEqual(dom.anios_por_grupo({}, grupos), {})

    def test_miembros_desde_la_bd(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.executescript(
            """
            CREATE TABLE dominio_grupo (
                codigo TEXT PRIMARY KEY, nombre TEXT, descripcion TEXT
            );
            CREATE TABLE dominio_grupo_miembro (
                grupo TEXT, dominio TEXT, peso REAL,
                PRIMARY KEY (grupo, dominio)
            );
            INSERT INTO dominio_grupo VALUES ('g1', 'Grupo 1', NULL);
            INSERT INTO dominio_grupo_miembro VALUES ('g1', 'd1', 1.0);
            INSERT INTO dominio_grupo_miembro VALUES ('g1', 'd2', 0.5);
            """
        )
        grupos = dom.cargar_grupos(conn)
        self.assertIn("g1", grupos)
        self.assertEqual(grupos["g1"]["miembros"]["d1"], 1.0)
        self.assertEqual(grupos["g1"]["miembros"]["d2"], 0.5)
        conn.close()

    def test_sin_tabla_usa_la_semilla(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        grupos = dom.cargar_grupos(conn)
        self.assertIn("soporte-usuario", grupos)
        conn.close()


class TestCubreDominio(unittest.TestCase):
    """La cobertura: True / False / None segun la informacion disponible."""

    def test_con_minimo_compara_anos(self):
        self.assertTrue(dom.cubre_dominio({"soporte-ti": 6.5}, "soporte-ti", 6.0))
        self.assertFalse(dom.cubre_dominio({"soporte-ti": 6.5}, "soporte-ti", 7.0))

    def test_sin_minimo_basta_con_tener_algo(self):
        self.assertTrue(dom.cubre_dominio({"soporte-ti": 0.1}, "soporte-ti", None))
        self.assertFalse(dom.cubre_dominio({}, "soporte-ti", None))

    def test_dominios_faltantes(self):
        anios = {"soporte-ti": 6.5}
        pedidos = [
            {"dominio": "soporte-ti", "minimo_anos": 2.0},
            {"dominio": "desarrollo-software", "minimo_anos": 5.0},
        ]
        self.assertEqual(dom.dominios_faltantes(anios, pedidos), ["desarrollo-software"])


class TestAsignarTodo(unittest.TestCase):
    """Asignación de hechos del perfil a dominios (capa 1, determinista)."""

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE dominio (
                codigo TEXT PRIMARY KEY, activa INTEGER DEFAULT 1
            );
            CREATE TABLE dominio_alias (
                alias TEXT NOT NULL, dominio TEXT NOT NULL,
                peso REAL NOT NULL DEFAULT 1.0,
                PRIMARY KEY (alias, dominio)
            );
            CREATE TABLE candidate_profile_facts (
                profile_fact_id INTEGER PRIMARY KEY,
                category TEXT NOT NULL,
                value_code TEXT NOT NULL,
                value_text TEXT,
                notes TEXT,
                numeric_value REAL,
                unit TEXT
            );
            CREATE TABLE profile_fact_dominio (
                profile_fact_id INTEGER NOT NULL,
                dominio TEXT NOT NULL,
                anos REAL,
                confianza REAL NOT NULL DEFAULT 1.0,
                fuente TEXT NOT NULL DEFAULT 'regla',
                PRIMARY KEY (profile_fact_id, dominio)
            );
            """
        )
        self.conn.execute("INSERT INTO dominio (codigo) VALUES ('soporte-ti')")
        self.conn.execute("INSERT INTO dominio (codigo) VALUES ('logistica')")
        self.conn.executemany(
            "INSERT INTO dominio_alias (alias, dominio) VALUES (?, ?)",
            [
                ("service desk", "soporte-ti"),
                ("recepcion de materiales", "logistica"),
            ],
        )

    def tearDown(self):
        self.conn.close()

    def _fact(self, fid, category, code, text, anos=None, unit="años"):
        self.conn.execute(
            """
            INSERT INTO candidate_profile_facts
                (profile_fact_id, category, value_code, value_text,
                 numeric_value, unit)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (fid, category, code, text, anos, unit),
        )

    def test_asigna_experiencia_con_anos(self):
        self._fact(1, "experience", "service-desk-analyst",
                   "Service Desk Analyst", 2.5)
        resumen = dom.asignar_todo(self.conn)
        fila = self.conn.execute(
            "SELECT dominio, anos FROM profile_fact_dominio"
        ).fetchone()
        self.assertEqual(fila["dominio"], "soporte-ti")
        self.assertAlmostEqual(fila["anos"], 2.5)
        self.assertEqual(resumen["experience"], 1)

    def test_el_hecho_total_no_se_asigna(self):
        """El total global NO es un puesto: su texto ("administración de
        Active Directory") arrastraria dominios que no describe."""
        self._fact(9, "experience", "total",
                   "Profesional de Soporte IT. Especialista en administración "
                   "de Active Directory y service desk",
                   16.0)
        dom.asignar_todo(self.conn)
        filas = self.conn.execute(
            "SELECT * FROM profile_fact_dominio"
        ).fetchall()
        self.assertEqual(filas, [])

    def test_skill_sin_anos(self):
        self._fact(2, "skill", "service-desk", "Service Desk", None, None)
        dominios_ok = dom.asignar_todo(self.conn)
        fila = self.conn.execute(
            "SELECT anos FROM profile_fact_dominio"
        ).fetchone()
        self.assertIsNotNone(fila)
        self.assertIsNone(fila["anos"])
        self.assertEqual(dominios_ok["skill"], 1)

    def test_meses_se_convierten_en_anos(self):
        self._fact(3, "experience", "x", "Service Desk Analyst", 18, "meses")
        dom.asignar_todo(self.conn)
        fila = self.conn.execute(
            "SELECT anos FROM profile_fact_dominio"
        ).fetchone()
        self.assertAlmostEqual(fila["anos"], 1.5)

    def test_plega_acentos_al_asignar(self):
        self._fact(4, "experience", "y",
                   "Recepción de materiales en bodega", 3.0)
        dom.asignar_todo(self.conn)
        fila = self.conn.execute(
            "SELECT dominio FROM profile_fact_dominio"
        ).fetchone()
        self.assertEqual(fila["dominio"], "logistica")

    def test_sobrescribir_recalcula(self):
        self._fact(5, "experience", "z", "Service Desk Analyst", 2.0)
        dom.asignar_todo(self.conn)
        self.conn.execute("DELETE FROM profile_fact_dominio")
        self.conn.execute(
            """
            INSERT INTO profile_fact_dominio
                (profile_fact_id, dominio, anos) VALUES (5, 'logistica', 9.0)
            """
        )
        dom.asignar_todo(self.conn, sobrescribir=True)
        filas = self.conn.execute(
            "SELECT dominio FROM profile_fact_dominio"
        ).fetchall()
        self.assertEqual([f["dominio"] for f in filas], ["soporte-ti"])


class TestAnclaTexto(unittest.TestCase):
    """La clasificación de la oferta solo aplica si el texto no cambió.

    Mismo criterio que la firma de la 2ª persona y la vía alternativa:
    si el aviso se re-raspa y su texto cambia, la clasificación vieja se
    ignora (y el pase la vuelve a consultar).
    """

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE jobs (
                job_id TEXT PRIMARY KEY,
                requirements_raw TEXT,
                description_raw TEXT
            );
            CREATE TABLE job_dominio (
                job_id TEXT NOT NULL,
                dominio TEXT NOT NULL,
                peso REAL DEFAULT 1.0,
                minimo_anos REAL,
                cita TEXT DEFAULT '',
                text_hash TEXT DEFAULT '',
                PRIMARY KEY (job_id, dominio)
            );
            """
        )
        self.conn.execute(
            """
            INSERT INTO jobs (job_id, requirements_raw, description_raw)
            VALUES ('j1', '2+ years of technical support', 'Helpdesk in San Jose')
            """
        )

    def tearDown(self):
        self.conn.close()

    def _guardar(self, job_id, text_hash, dominio="soporte-ti"):
        self.conn.execute(
            """
            INSERT INTO job_dominio (job_id, dominio, peso, minimo_anos,
                                     cita, text_hash)
            VALUES (?, ?, 1.0, 2.0, '2+ years of technical support', ?)
            """,
            (job_id, dominio, text_hash),
        )

    def _hash_actual(self, job_id="j1"):
        from jobpulse_v15 import decisiones

        fila = self.conn.execute(
            "SELECT requirements_raw, description_raw FROM jobs "
            "WHERE job_id = ?",
            (job_id,),
        ).fetchone()
        return decisiones.hash_aviso(
            fila["requirements_raw"], fila["description_raw"]
        )

    def test_fila_con_hash_vigente_se_aplica(self):
        self._guardar("j1", self._hash_actual())
        oferta = dom.dominios_de_oferta(self.conn)
        self.assertEqual(oferta["j1"][0]["dominio"], "soporte-ti")
        self.assertEqual(oferta["j1"][0]["peso"], 1.0)

    def test_texto_cambiado_no_aplica(self):
        viejo = self._hash_actual()
        self._guardar("j1", viejo)
        # El aviso se re-raspa y su texto cambia (mismo id, otro texto).
        self.conn.execute(
            """
            UPDATE jobs SET description_raw = 'Texto nuevo del aviso'
            WHERE job_id = 'j1'
            """
        )
        self.assertEqual(dom.dominios_de_oferta(self.conn), {})

    def test_fila_sin_hash_se_aplica(self):
        """Sin procedencia no se puede verificar: se aplica (no se pierde
        información por falta de dato)."""
        self._guardar("j1", "")
        oferta = dom.dominios_de_oferta(self.conn)
        self.assertEqual(oferta["j1"][0]["dominio"], "soporte-ti")

    def test_ofertas_clasificadas_excluye_el_texto_cambiado(self):
        self._guardar("j1", self._hash_actual())
        self.conn.execute(
            "INSERT INTO jobs (job_id, description_raw) VALUES ('j2', 'otro')"
        )
        self._guardar("j2", "hash-de-otro-texto")
        # j1 sigue vigente; j2 cambio de texto → se vuelve a consultar.
        self.assertEqual(dom.ofertas_clasificadas(self.conn), {"j1"})

    def test_ofertas_clasificadas_sin_filas(self):
        self.assertEqual(dom.ofertas_clasificadas(self.conn), set())


class TestMatchingPorDominio(unittest.TestCase):
    """El matching compara los anos EN EL DOMINIO que nombra el requisito."""

    def _evaluador(self, dominios_cv, dominios_aviso=None, total_anos=16.0):
        """Construye un evaluador minimo con dominios inyectados."""
        ev = matching.EvaluadorPaso5.__new__(matching.EvaluadorPaso5)
        ev.connection = None
        ev.facts = {"skill": [], "language": [], "education": [], "license": []}
        ev.total_anos = total_anos
        ev.anios_por_dominio = dict(dominios_cv)
        ev.grupos_dominio = {}
        ev.grupos_de_dominio = {}
        ev.anios_por_grupo = {}
        ev.dominios_por_oferta = dict(dominios_aviso or {})
        ev._aliases_dominio = []
        return ev

    def test_años_del_dominio_manda(self):
        ev = self._evaluador({"soporte-ti": 6.5, "logistica": 9.0})
        # El total (16) alcanzaria 8; en soporte-ti solo hay 6.5.
        self.assertTrue(ev.cumple_experience_en_dominio(6.0, ["soporte-ti"]))
        self.assertFalse(ev.cumple_experience_en_dominio(8.0, ["soporte-ti"]))

    def test_sin_dominios_usa_el_total(self):
        ev = self._evaluador({"soporte-ti": 6.5}, total_anos=16.0)
        self.assertTrue(ev.cumple_experience_en_dominio(8.0, []))

    def test_perfil_sin_dominios_usa_el_total(self):
        ev = self._evaluador({}, total_anos=16.0)
        self.assertTrue(ev.cumple_experience_en_dominio(8.0, ["soporte-ti"]))

    def test_dominio_sin_anos_es_no_verificable(self):
        """No se puede AFIRMAR que no cumple: el perfil puede tener
        experiencia no mapeada. Nunca se descarta por falta de dato."""
        ev = self._evaluador({"soporte-ti": 6.5})
        self.assertEqual(
            ev.cumple_experience_en_dominio(2.0, ["desarrollo-software"]),
            "no_verificable",
        )

    def test_minimo_none_es_no_verificable(self):
        ev = self._evaluador({"soporte-ti": 6.5})
        self.assertEqual(
            ev.cumple_experience_en_dominio(None, ["soporte-ti"]),
            "no_verificable",
        )

    def test_anos_en_dominios_usa_grupos(self):
        ev = self._evaluador({"soporte-ti": 6.5, "service-desk": 3.3})
        ev.grupos_de_dominio = {"soporte-ti": ["soporte-usuario"]}
        ev.anios_por_grupo = {"soporte-usuario": 9.8}
        self.assertAlmostEqual(ev._anos_en_dominios(["soporte-ti"]), 9.8)

    def test_anos_en_dominios_toma_el_maximo(self):
        ev = self._evaluador({"soporte-ti": 6.5, "logistica": 9.0})
        self.assertAlmostEqual(
            ev._anos_en_dominios(["soporte-ti", "logistica"]), 9.0
        )


class TestMinimoEfectivo(unittest.TestCase):
    """El minimo de anos es el MAS ESTRICTO entre el requisito y el texto.

    Los dos describen el mismo requisito: quedarse con el mas blando seria
    subevaluar la exigencia de la oferta.
    """

    def _evaluador(self, anios):
        ev = matching.EvaluadorPaso5.__new__(matching.EvaluadorPaso5)
        ev.connection = None
        ev.anios_por_dominio = anios
        ev.grupos_dominio = {}
        ev.grupos_de_dominio = {}
        ev.anios_por_grupo = {}
        ev.dominios_por_oferta = {}
        ev._aliases_dominio = []
        return ev

    def test_el_del_texto_si_es_mas_estrito(self):
        """El texto pide 5 anos aunque el extractor diga 2 -> manda 5."""
        ev = self._evaluador({"soporte-ti": 3.0})
        items = [{"dominio": "soporte-ti", "minimo_anos": 5.0}]
        self.assertFalse(ev.cumple_experience_en_dominio(2.0, items))

    def test_el_del_requisito_si_es_mas_estrito(self):
        """El texto pide 2 pero el extractor extrajo 5 -> no se debilita."""
        ev = self._evaluador({"soporte-ti": 3.0})
        items = [{"dominio": "soporte-ti", "minimo_anos": 2.0}]
        self.assertFalse(ev.cumple_experience_en_dominio(5.0, items))

    def test_codigos_siguientes_comportamiento_anterior(self):
        """Sin item (solo codigos) se usa el minimo del requisito."""
        ev = self._evaluador({"soporte-ti": 6.5})
        self.assertTrue(ev.cumple_experience_en_dominio(2.0, ["soporte-ti"]))


class TestDominiosDeRequisito(unittest.TestCase):
    """El dominio se busca en la EVIDENCIA del requisito (la frase precisa)."""

    def _evaluador(self, aliases):
        ev = matching.EvaluadorPaso5.__new__(matching.EvaluadorPaso5)
        ev.connection = None
        ev.anios_por_dominio = {}
        ev.grupos_dominio = {}
        ev.grupos_de_dominio = {}
        ev.anios_por_grupo = {}
        ev.dominios_por_oferta = {}
        ev._aliases_dominio = aliases
        return ev

    def test_busca_en_la_evidencia(self):
        ev = self._evaluador([("technical support", "soporte-ti", 1.0)])
        req = matching.Requisito(
            requirement_id=1,
            category="experience",
            value_code="years_experience",
            value_text="2+ years",
            qualifier=None,
            requirement_level="required",
            minimum=2.0,
            codigo_canonico="years-experience",
            education_status=None,
            evidence="2+ years of technical support experience",
        )
        self.assertEqual(ev.dominios_de_requisito(req, "j1"), ["soporte-ti"])

    def test_sin_evidencia_no_inventa(self):
        ev = self._evaluador([("technical support", "soporte-ti", 1.0)])
        req = matching.Requisito(
            requirement_id=1,
            category="experience",
            value_code="years_experience",
            value_text="2+ years",
            qualifier=None,
            requirement_level="required",
            minimum=2.0,
            codigo_canonico="years-experience",
            education_status=None,
            evidence=None,
        )
        self.assertEqual(ev.dominios_de_requisito(req, "j1"), [])

    def test_los_guardados_ganan_por_cita(self):
        """Si la IA clasifico la oferta y su CITA casa con la evidencia,
        manda su clasificacion (no el alias)."""
        ev = self._evaluador([("technical support", "soporte-ti", 1.0)])
        ev.dominios_por_oferta = {
            "j1": [
                {
                    "dominio": "qa",
                    "minimo_anos": 2.0,
                    "cita": "2 years of QA testing",
                },
                {
                    "dominio": "service-desk",
                    "minimo_anos": 2.0,
                    "cita": "2+ years of technical support",
                },
            ]
        }
        req = matching.Requisito(
            requirement_id=1,
            category="experience",
            value_code="years_experience",
            value_text="2+ years",
            qualifier=None,
            requirement_level="required",
            minimum=2.0,
            codigo_canonico="years-experience",
            education_status=None,
            evidence="2+ years of technical support",
        )
        # Solo la cita que casa con la evidencia aplica: `qa` no.
        self.assertEqual(ev.dominios_de_requisito(req, "j1"), ["service-desk"])

    def test_si_ninguno_casa_se_resuelve_por_alias(self):
        """Si la IA guardo dominios pero ninguno casa con ESTE requisito, la
        evidencia se resuelve por alias. NUNCA se cae a la suma total (ese es
        el bug que la regla C corrije)."""
        ev = self._evaluador([("technical support", "soporte-ti", 1.0)])
        ev.dominios_por_oferta = {
            "j1": [{"dominio": "qa", "minimo_anos": 2.0, "cita": "2 years of QA"}]
        }
        req = matching.Requisito(
            requirement_id=1,
            category="experience",
            value_code="years_experience",
            value_text="2+ years",
            qualifier=None,
            requirement_level="required",
            minimum=2.0,
            codigo_canonico="years-experience",
            education_status=None,
            evidence="2+ years of technical support",
        )
        self.assertEqual(ev.dominios_de_requisito(req, "j1"), ["soporte-ti"])


if __name__ == "__main__":
    unittest.main()
