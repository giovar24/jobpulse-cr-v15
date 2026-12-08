# -*- coding: utf-8 -*-
"""Tests de las migraciones: 017 a 025.

Las migraciones son el UNICO mecanismo de cambio de esquema (AGENTS.md):
cambio de BD = archivo nuevo `NNN_*.sql`, nunca `ALTER` manual ni editar
una migracion ya aplicada. Estos tests:

  * comprueban que la version del esquema avanza bien;
  * comprueban que cada migracion hace LO QUE DICE (y es idempotente);
  * comprueban que la 019 corrige el alias erroneo 'google-workspace' ->
    'microsoft-365' (Google Workspace NO es Microsoft 365);
  * comprueban que la 020/021 Amplian la taxonomia con lo que los avisos
    reales piden (idiomas que faltaban, alias y conceptos nuevos).

Para la 019 se reproduce el estado PREMIGRACION a mano y se ejecuta el
archivo .sql: asi se verifica el SQL real, no una copia.
"""
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15.db import Database  # noqa: E402
from jobpulse_v15.repository import Repository  # noqa: E402

MIGRACIONES = Path(__file__).resolve().parents[1] / "src" / "jobpulse_v15" / "migrations"


def _aplicar(connection: sqlite3.Connection, nombre: str) -> None:
    """Ejecuta una migracion suelta (el SQL real del archivo)."""
    sql = (MIGRACIONES / nombre).read_text(encoding="utf-8")
    connection.executescript(sql)


class TestVersionDelEsquema(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_la_base_nueva_llega_a_la_ultima_migracion(self):
        version = self.database.initialize()

        self.assertEqual(version, 33)
        with self.database.connection() as connection:
            actual = connection.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(actual, 33)

    def test_inicializar_de_nuevo_no_cambia_nada(self):
        self.database.initialize()

        self.assertEqual(self.database.initialize(), 33)


class TestMigracion017(unittest.TestCase):
    """017: granularidad del nivel educativo (master/MBA/associate/bachiller)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _codigo(self, variante: str) -> str | None:
        with self.database.connection() as connection:
            fila = connection.execute(
                "SELECT codigo_canonico FROM concepto "
                "WHERE categoria='education' AND variante=?",
                (variante,),
            ).fetchone()
        return fila["codigo_canonico"] if fila else None

    def test_mba_y_master_son_posgrado(self):
        self.assertEqual(self._codigo("mba"), "educacion-posgrado")
        self.assertEqual(self._codigo("master"), "educacion-posgrado")

    def test_associate_degree_es_ciclo_corto(self):
        self.assertEqual(self._codigo("associate degree"), "educacion-tecnica")
        self.assertEqual(self._codigo("two year college degree"), "educacion-tecnica")

    def test_bachiller_a_secas_es_secundaria(self):
        # En CR 'bachiller' a secas es secundaria: NO es universitario.
        self.assertEqual(self._codigo("bachiller"), "educacion-secundaria")

    def test_la_escalera_de_niveles_cubre_los_cinco_niveles(self):
        with self.database.connection() as connection:
            niveles = {
                fila["codigo"]: fila["orden"]
                for fila in connection.execute(
                    "SELECT codigo, orden FROM nivel_escala "
                    "WHERE categoria='education'"
                )
            }
        self.assertEqual(
            niveles,
            {
                "secundaria": 2,
                "tecnico": 4,
                "estudiante_avanzado": 6,
                "certificacion_profesional": 7,
                "universitaria": 8,
                "posgrado": 10,
            },
        )


class TestMigracion018(unittest.TestCase):
    """018: tablas de señales de postulacion (estado del PROCESO)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()
        self.repository = Repository(self.database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_las_tablas_existen(self):
        with self.database.connection() as connection:
            tablas = {
                fila["name"]
                for fila in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
        self.assertIn("postulacion", tablas)
        self.assertIn("postulacion_senal", tablas)

    def test_los_estados_permitidos_son_los_del_diseno(self):
        # 'rejected' es un estado del PROCESO, no una etiqueta de aptitud.
        with self.database.connection() as connection:
            self.repository.register_platform("workday", "Workday", "api")
            self.repository.register_site(
                "sitio", "workday", "Sitio", "https://example.test/jobs"
            )
            self.repository.save_job(
                {
                    "job_id": "job-1",
                    "title": "Puesto",
                    "company": "Example",
                    "country": "CR",
                    "posting_language": "en",
                    "description_raw": "Descripcion.",
                },
                site_id="sitio",
                source_job_id="J-1",
            )
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    """
                    INSERT INTO postulacion (job_id, estado)
                    VALUES ('job-1', 'contratado')
                    """
                )

    def test_la_bitacora_es_idempotente(self):
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_site(
            "sitio", "workday", "Sitio", "https://example.test/jobs"
        )
        self.repository.save_job(
            {
                "job_id": "job-1",
                "title": "Puesto",
                "company": "Example",
                "country": "CR",
                "posting_language": "en",
                "description_raw": "Descripcion.",
            },
            site_id="sitio",
            source_job_id="J-1",
        )
        senal = {
            "estado": "applied",
            "portal": "workday",
            "source_job_id": "J-1",
            "url": "",
            "fecha": "2026-11-03 10:00:00",
            "remitente": "no-reply@myworkdayjobs.com",
            "asunto": "Your application has been received",
        }
        self.repository.registrar_senales_postulacion([senal])
        self.repository.registrar_senales_postulacion([senal])

        self.assertEqual(len(self.repository.listar_senales_postulacion()), 1)


class TestMigracion019(unittest.TestCase):
    """019: Google Workspace NO es Microsoft 365 (alias erroneo corregido)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_site(
            "sitio", "workday", "Sitio", "https://example.test/jobs"
        )
        self.repository.save_job(
            {
                "job_id": "job-1",
                "title": "Puesto",
                "company": "Example",
                "country": "CR",
                "posting_language": "en",
                "description_raw": "Descripcion.",
            },
            site_id="sitio",
            source_job_id="J-1",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def _estado_erroneo(self) -> None:
        """Reproduce el estado previo a la 019 (el alias erroneo)."""
        with self.database.connection() as connection:
            connection.execute(
                "UPDATE concepto SET codigo_canonico='microsoft-365' "
                "WHERE categoria='skill' AND variante='google-workspace'"
            )
            connection.execute(
                """
                INSERT INTO candidate_profile_facts (
                    category, value_code, value_text, codigo_canonico
                ) VALUES ('skill', 'google-workspace', 'Google Workspace',
                          'microsoft-365')
                """
            )
            self._insertar_requisito(
                connection, "google-workspace", "microsoft-365"
            )

    @staticmethod
    def _insertar_requisito(
        connection: sqlite3.Connection, value_code: str, codigo: str
    ) -> None:
        """Inserta un requisito con el codigo que se quiere probar."""
        connection.execute(
            """
            INSERT INTO job_analysis (
                job_id, text_hash, extractor_version, analysis_status
            ) VALUES ('job-1', 'hash-1', 'rules-1', 'partial')
            """
        )
        analysis_id = connection.execute(
            "SELECT analysis_id FROM job_analysis WHERE job_id='job-1'"
        ).fetchone()["analysis_id"]
        connection.execute(
            """
            INSERT INTO job_requirements (
                analysis_id, category, value_code, value_text,
                requirement_level, codigo_canonico, evidence, origin, confidence
            ) VALUES (?, 'skill', ?, ?, 'ambiguous', ?, ?, 'rule', 0.8)
            """,
            (analysis_id, value_code, value_code, codigo, value_code),
        )

    def test_la_019_corrige_el_alias_del_perfil(self):
        self._estado_erroneo()

        with self.database.connection() as connection:
            _aplicar(connection, "019_google_workspace.sql")
            codigo = connection.execute(
                "SELECT codigo_canonico FROM candidate_profile_facts "
                "WHERE category='skill' AND value_code='google-workspace'"
            ).fetchone()["codigo_canonico"]

        self.assertEqual(codigo, "google-workspace")

    def test_la_019_corrige_el_alias_de_los_requisitos(self):
        self._estado_erroneo()

        with self.database.connection() as connection:
            _aplicar(connection, "019_google_workspace.sql")
            codigo = connection.execute(
                "SELECT codigo_canonico FROM job_requirements "
                "WHERE value_code='google-workspace'"
            ).fetchone()["codigo_canonico"]

        self.assertEqual(codigo, "google-workspace")

    def test_la_019_no_toca_un_microsoft_365_legitimo(self):
        with self.database.connection() as connection:
            self._insertar_requisito(connection, "office 365", "microsoft-365")

        with self.database.connection() as connection:
            _aplicar(connection, "019_google_workspace.sql")
            codigo = connection.execute(
                "SELECT codigo_canonico FROM job_requirements "
                "WHERE value_code='office 365'"
            ).fetchone()["codigo_canonico"]

        self.assertEqual(codigo, "microsoft-365")

    def test_la_019_es_idempotente(self):
        self._estado_erroneo()

        with self.database.connection() as connection:
            _aplicar(connection, "019_google_workspace.sql")
            _aplicar(connection, "019_google_workspace.sql")
            codigo = connection.execute(
                "SELECT codigo_canonico FROM candidate_profile_facts "
                "WHERE category='skill' AND value_code='google-workspace'"
            ).fetchone()["codigo_canonico"]

        self.assertEqual(codigo, "google-workspace")

    def test_el_slug_active_directory_resuelve(self):
        with self.database.connection() as connection:
            fila = connection.execute(
                "SELECT codigo_canonico FROM concepto "
                "WHERE categoria='skill' AND variante='active-directory'"
            ).fetchone()
        self.assertIsNotNone(fila)
        self.assertEqual(fila["codigo_canonico"], "active-directory")


class TestMigracion020(unittest.TestCase):
    """020: conceptos para ALINEAR (skills y licencias que faltaban)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _codigo(self, categoria: str, variante: str) -> str | None:
        with self.database.connection() as connection:
            fila = connection.execute(
                "SELECT codigo_canonico FROM concepto "
                "WHERE categoria=? AND variante=?",
                (categoria, variante),
            ).fetchone()
        return fila["codigo_canonico"] if fila else None

    def test_la_base_nueva_llega_a_la_ultima_migracion(self):
        with self.database.connection() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(version, 33)

    def test_las_skills_que_pedia_el_corpus(self):
        for variante in (
            "java",
            "tableau",
            "six_sigma",
            "c++",
            "c#",
            "typescript",
            "autocad",
            "solidworks",
        ):
            self.assertEqual(self._codigo("skill", variante), variante)

    def test_las_clases_de_licencia_de_cr(self):
        for variante in ("a2", "b3", "c2", "d1", "d2", "d3", "e1", "f1"):
            self.assertEqual(
                self._codigo("license", variante), "licencia-conducir"
            )

    def test_la_licencia_generica_sin_clase(self):
        self.assertEqual(
            self._codigo("license", "driver's license"), "licencia-conducir"
        )

    def test_la_migracion_es_idempotente(self):
        with self.database.connection() as connection:
            antes = connection.execute(
                "SELECT COUNT(*) FROM concepto"
            ).fetchone()[0]
            _aplicar(connection, "020_conceptos_alineacion.sql")
            _aplicar(connection, "020_conceptos_alineacion.sql")
            despues = connection.execute(
                "SELECT COUNT(*) FROM concepto"
            ).fetchone()[0]
        self.assertEqual(antes, despues)

    def test_no_toca_los_conceptos_que_ya_existian(self):
        # 'excel' ya venia de la 009: la 020 no lo duplica ni lo cambia.
        self.assertEqual(self._codigo("skill", "excel"), "excel")
        self.assertEqual(self._codigo("skill", "microsoft excel"), "excel")
        self.assertEqual(self._codigo("license", "b1"), "licencia-conducir")


class TestMigracion021(unittest.TestCase):
    """021: taxonomia que crece con los CAMPOS ESTRUCTURADOS del aviso.

    El corpus real (2026-11-04) traia 2438 menciones de skills de la fuente
    y solo 45 resolvian: el 98% NO era comparable con el perfil. Esta
    migracion anade los idiomas que faltaban, los alias de lo que ya existia
    y los conceptos nuevos (retail, manufactura, calidad, contabilidad,
    finanzas, IT/soporte, RRHH).
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _codigo(self, categoria: str, variante: str) -> str | None:
        with self.database.connection() as connection:
            fila = connection.execute(
                "SELECT codigo_canonico FROM concepto "
                "WHERE categoria=? AND variante=?",
                (categoria, variante),
            ).fetchone()
        return fila["codigo_canonico"] if fila else None

    def test_los_idiomas_que_faltaban_existen(self):
        for variante, codigo in (
            ("aleman", "aleman"),
            ("german", "aleman"),
            ("italiano", "italiano"),
            ("chino", "chino"),
            ("simplified chinese", "chino"),
            ("japones", "japones"),
            ("coreano", "coreano"),
            ("arabe", "arabe"),
            ("neerlandes", "neerlandes"),
        ):
            self.assertEqual(self._codigo("language", variante), codigo)

    def test_los_alias_de_lo_que_ya_existia(self):
        # El aviso nombra la misma competencia de otra forma: tiene que
        # resolver al MISMO codigo canonico.
        self.assertEqual(self._codigo("skill", "consultas sql"), "sql")
        self.assertEqual(self._codigo("skill", "service now"), "servicenow")
        self.assertEqual(self._codigo("skill", "azure active directory"), "active-directory")
        self.assertEqual(self._codigo("skill", "microsoft office"), "microsoft-365")
        self.assertEqual(self._codigo("skill", "ci cd pipelines"), "ci-cd")

    def test_los_conceptos_nuevos_que_pedia_el_corpus(self):
        for variante, codigo in (
            ("apertura de caja", "apertura-caja"),
            ("frenteos", "frenteos"),
            ("transacciones de cobro", "transacciones-cobro"),
            ("manejo de inventarios", "inventarios"),
            ("quality control", "control-calidad"),
            ("journal entries", "asientos-contables"),
            ("incident response", "incident-response"),
            ("metodologias agiles", "metodologias-agiles"),
            ("kubernetes", "kubernetes"),
            ("troubleshooting", "troubleshooting"),
        ):
            self.assertEqual(self._codigo("skill", variante), codigo)

    def test_no_entran_las_etiquetas_genericas(self):
        # Funcion, sector o palabra vacia: no son competencias (contarlas
        # penaliza a todos los avisos por igual y esconde los gaps reales).
        for variante in ("ventas", "construccion", "analysis", "planning"):
            self.assertIsNone(self._codigo("skill", variante), variante)

    def test_la_migracion_es_idempotente(self):
        with self.database.connection() as connection:
            antes = connection.execute("SELECT COUNT(*) FROM concepto").fetchone()[0]
            _aplicar(connection, "021_taxonomia_fuente.sql")
            _aplicar(connection, "021_taxonomia_fuente.sql")
            despues = connection.execute("SELECT COUNT(*) FROM concepto").fetchone()[0]
        self.assertEqual(antes, despues)

    def test_no_toca_los_conceptos_que_ya_existian(self):
        self.assertEqual(self._codigo("skill", "excel"), "excel")
        self.assertEqual(self._codigo("skill", "python"), "python")
        self.assertEqual(self._codigo("language", "en"), "ingles")
        self.assertEqual(self._codigo("skill", "active-directory"), "active-directory")

    def test_todas_las_variantes_nuevas_estan_normalizadas(self):
        # El resolver busca `LOWER(TRIM(value_code))` y el modulo
        # `skills_fuente` normaliza igual: minusculas, sin acentos.
        with self.database.connection() as connection:
            filas = connection.execute(
                "SELECT variante FROM concepto "
                "WHERE categoria IN ('skill','language','license')"
            ).fetchall()
        for fila in filas:
            variante = fila["variante"]
            self.assertEqual(variante, variante.lower(), variante)
            self.assertNotIn("  ", variante, variante)


class TestMigracion022(unittest.TestCase):
    """022: el estado `requiere_login` de la salud de los sitios.

    SQLite no deja cambiar un CHECK con ALTER TABLE: la migracion recrea
    `source_sites` y `source_run_sites`. Estos tests comprueban que:
      * los datos sobreviven (sitios, avisos, corridas);
      * las claves foraneas siguen bien;
      * el estado nuevo se acepta y los viejos tambien.
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.repository.register_platform("ane", "ANE/Brete", "browser")
        self.repository.register_site(
            "ane-cr", "ane", "ANE Costa Rica", "https://www.ane.cr"
        )
        self.repository.save_job(
            {
                "job_id": "job-1",
                "title": "Puesto",
                "company": "Example",
                "country": "CR",
                "posting_language": "es",
                "description_raw": "Descripcion.",
            },
            site_id="ane-cr",
            source_job_id="J-1",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_los_datos_surviven_a_la_migracion(self):
        with self.database.connection() as connection:
            sitios = connection.execute("SELECT COUNT(*) FROM source_sites").fetchone()[0]
            avisos = connection.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        self.assertEqual(sitios, 1)
        self.assertEqual(avisos, 1)

    def test_las_claves_foraneas_siguen_validas(self):
        with self.database.connection() as connection:
            violaciones = connection.execute("PRAGMA foreign_key_check").fetchall()
            integridad = connection.execute("PRAGMA integrity_check").fetchone()[0]
        self.assertEqual(violaciones, [])
        self.assertEqual(integridad, "ok")

    def test_el_estado_requiere_login_se_acepta(self):
        with self.database.connection() as connection:
            connection.execute(
                "UPDATE source_sites SET health_status='requiere_login' "
                "WHERE site_id='ane-cr'"
            )
            estado = connection.execute(
                "SELECT health_status FROM source_sites WHERE site_id='ane-cr'"
            ).fetchone()[0]
        self.assertEqual(estado, "requiere_login")

    def test_los_estados_viejos_siguen_aceptados(self):
        with self.database.connection() as connection:
            for estado in ("unknown", "healthy", "zero_results",
                           "needs_review", "error", "unsupported"):
                with self.subTest(estado=estado):
                    connection.execute(
                        "UPDATE source_sites SET health_status=? WHERE site_id='ane-cr'",
                        (estado,),
                    )

    def test_la_corrida_tambien_distingue_requires_login(self):
        run_id = self.repository.start_site_run("ane-cr", "ane")
        with self.database.connection() as connection:
            connection.execute(
                "UPDATE source_run_sites SET status='requires_login' "
                "WHERE site_id='ane-cr' AND run_id=?",
                (run_id,),
            )
            estado = connection.execute(
                "SELECT status FROM source_run_sites WHERE site_id='ane-cr'"
            ).fetchone()[0]
        self.assertEqual(estado, "requires_login")

    def test_un_estado_invalido_sigue_rechazado(self):
        with self.database.connection() as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "UPDATE source_sites SET health_status='inventado' "
                    "WHERE site_id='ane-cr'"
                )


class TestMigracion023(unittest.TestCase):
    """023: curacion de la taxonomia, tanda 1.

    La cola `concepto_no_normalizado` es la lista de trabajo de la taxonomia.
    Con el corpus real tenia 1988 filas de las que 1976 no resolvian a nada
    (actividades, palabras vacias, sectores). La 023 la cura por LOTES: agrega
    ALIAS de conceptos que ya existian ("office 365 basico" -> Office 365) y
    CONCEPTOS NUEVOS para las herramientas y metodos que el corpus pide y no
    tenian ningun codigo (Mulesoft, PowerShell, MFA, ISO 9001...).

    Estos tests comprueban que:
      * los alias apuntan al codigo canonico correcto;
      * los conceptos nuevos existen;
      * las variantes son utilizables (minusculas, sin acentos, sin espacios
        raros): el resolver compara `LOWER(TRIM(variante))`;
      * la migracion es idempotente (INSERT OR IGNORE);
      * la migracion NO toca la cola (esa la reconstruye `taxonomy curate`).
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _codigo(self, categoria: str, variante: str) -> str | None:
        with self.database.connection() as connection:
            fila = connection.execute(
                "SELECT codigo_canonico FROM concepto "
                "WHERE categoria=? AND variante=?",
                (categoria, variante),
            ).fetchone()
        return fila["codigo_canonico"] if fila else None

    def test_la_base_nueva_llega_a_la_ultima_migracion(self):
        with self.database.connection() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(version, 33)

    def test_los_alias_apuntan_al_canonico_correcto(self):
        for variante, canonico in (
            ("office 365 basico", "microsoft-365"),
            ("excel basico", "excel"),
            ("windows basico", "windows"),
            ("power point", "powerpoint"),
            ("outlook", "email"),
            ("mantenimiento correctivo", "mantenimiento"),
            ("inventario", "inventarios"),
            ("documentacion y trazabilidad", "documentation"),
            ("cierre de cajas", "cierre-caja"),
            ("apertura de cajas", "apertura-caja"),
            ("administer microsoft 365", "microsoft-365"),
            ("capturing logs", "log-analysis"),
            ("sistemas operativos windows", "windows"),
        ):
            with self.subTest(variante=variante):
                self.assertEqual(self._codigo("skill", variante), canonico)

    def test_los_conceptos_nuevos_existen(self):
        for variante in (
            "mulesoft",
            "powershell",
            "mfa",
            "saml",
            "iso 9001",
            "iso 19011",
            "lectura de planos",
            "cableado estructurado",
            "electricidad",
            "fontaneria",
            "pcaob",
            "icfr",
            "coso",
            "asientos contables",
            "metrology",
            "calipers",
        ):
            with self.subTest(variante=variante):
                self.assertIsNotNone(self._codigo("skill", variante))

    def test_los_codigos_canonicos_nuevos_existen(self):
        """La curacion agrupa sinonimas bajo un codigo canonico."""
        with self.database.connection() as connection:
            codigos = {
                fila[0]
                for fila in connection.execute(
                    "SELECT DISTINCT codigo_canonico FROM concepto"
                )
            }
        for canonico in (
            "mulesoft",
            "powershell",
            "mfa",
            "saml",
            "iso-9001",
            "iso-19011",
            "lectura-planos",
            "metrologia",
            "cableado-estruturado",
            "electricidad",
            "fontaneria",
            "pcaob",
            "icfr",
            "coso",
            "asientos-contables",
            "inventarios",
        ):
            with self.subTest(canonico=canonico):
                self.assertIn(canonico, codigos)

    def test_los_alias_de_licencia_y_de_idioma(self):
        self.assertEqual(self._codigo("license", "b4"), "licencia-conducir")
        self.assertEqual(
            self._codigo("language", "traditional chinese taiwan"), "chino"
        )

    def test_las_variantes_son_utilizables(self):
        """El resolver compara `LOWER(TRIM(variante))`: sin acentos, sin
        espacios dobles y en minusculas."""
        with self.database.connection() as connection:
            filas = connection.execute(
                "SELECT categoria, variante FROM concepto"
            ).fetchall()
        for fila in filas:
            variante = fila["variante"]
            with self.subTest(variante=variante):
                self.assertEqual(variante, variante.lower())
                self.assertEqual(variante, variante.strip())
                self.assertNotIn("  ", variante)
                self.assertFalse(
                    any(c in variante for c in "áéíóúñÁÉÍÓÚÑ"),
                    "la variante lleva acentos: %r" % variante,
                )

    def test_la_migracion_es_idempotente(self):
        with self.database.connection() as connection:
            antes = connection.execute(
                "SELECT COUNT(*) FROM concepto"
            ).fetchone()[0]
            _aplicar(connection, "023_taxonomia_curacion_tanda_1.sql")
            despues = connection.execute(
                "SELECT COUNT(*) FROM concepto"
            ).fetchone()[0]
        self.assertEqual(antes, despues)

    def test_la_migracion_no_toca_la_cola(self):
        """La cola la reconstruye `taxonomy curate` (datos, no esquema)."""
        with self.database.connection() as connection:
            filas = connection.execute(
                "SELECT COUNT(*) FROM concepto_no_normalizado"
            ).fetchone()[0]
        self.assertEqual(filas, 0)


class TestMigracion024(unittest.TestCase):
    """024: metricas por etapa del pipeline (Ola 4.3).

    La tabla `pipeline_etapa` es instrumentacion PURAMENTE aditiva: una fila
    por etapa y por ejecucion del pipeline, con su duracion, avisos,
    requisitos y errores. Sirve para auditar POR QUE una corrida "dio menos".

    Estos tests comprueban que:
      * la tabla existe con las columnas esperadas;
      * los CHECK impiden numeros negativos;
      * NO hay claves foraneas (el `corrida_id` del pipeline es logico);
      * la migracion es idempotente;
      * NO toca los datos del matching (`job_match` sigue igual).
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_la_tabla_existe_con_sus_columnas(self):
        with self.database.connection() as connection:
            columnas = {
                fila["name"]
                for fila in connection.execute(
                    "SELECT name FROM pragma_table_info('pipeline_etapa')"
                )
            }
        self.assertEqual(
            columnas,
            {
                "id",
                "corrida_id",
                "etapa",
                "ok",
                "duracion_ms",
                "avisos",
                "requisitos",
                "errores",
                "detalle_json",
                "iniciado_en",
                "terminado_en",
            },
        )

    def test_los_indices_de_auditoria_existen(self):
        with self.database.connection() as connection:
            indices = {
                fila["name"]
                for fila in connection.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type='index' AND tbl_name='pipeline_etapa'"
                )
            }
        self.assertIn("idx_pipeline_etapa_corrida", indices)
        self.assertIn("idx_pipeline_etapa_etapa", indices)

    def test_no_tiene_claves_foraneas(self):
        """El `corrida_id` del pipeline es un id LOGICO (no hay tabla madre)."""
        with self.database.connection() as connection:
            filas = connection.execute(
                "PRAGMA foreign_key_list('pipeline_etapa')"
            ).fetchall()
        self.assertEqual(filas, [])

    def test_no_acepta_numeros_negativos(self):
        with self.database.connection() as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "INSERT INTO pipeline_etapa ("
                    " corrida_id, etapa, ok, duracion_ms, avisos, requisitos,"
                    " errores, detalle_json, iniciado_en, terminado_en"
                    ") VALUES ('pipe_x', 'analisis', 1, -1, 0, 0, 0, NULL,"
                    " '2026-11-06T10:00:00', '2026-11-06T10:00:01')"
                )

    def test_la_migracion_es_idempotente(self):
        with self.database.connection() as connection:
            _aplicar(connection, "024_pipeline_etapa.sql")
            _aplicar(connection, "024_pipeline_etapa.sql")
            filas = connection.execute(
                "SELECT COUNT(*) FROM pipeline_etapa"
            ).fetchone()[0]
        self.assertEqual(filas, 0)

    def test_no_toca_el_matching(self):
        """La tabla es de auditoria: `job_match` no se toca."""
        with self.database.connection() as connection:
            antes = connection.execute(
                "SELECT COUNT(*) FROM job_match"
            ).fetchone()[0]
            _aplicar(connection, "024_pipeline_etapa.sql")
            despues = connection.execute(
                "SELECT COUNT(*) FROM job_match"
            ).fetchone()[0]
        self.assertEqual(antes, despues)


class TestMigracion025(unittest.TestCase):
    """025: curacion de la taxonomia, tanda 2 (Ola 4.2).

    La cola `concepto_no_normalizado` tiene 1225 variantes pendientes; esta
    tanda cura las **28 que varios avisos piden** (>= 2 avisos, medida con
    `taxonomia.demanda_corpus`, no con el contador `veces` de la cola, que
    quedo duplicado tras el re-analisis).

    Division de la tanda:
      * 8 ALIAS a conceptos existentes ("power brakes" -> tooling-especializado,
        que es una maquina de la MISMA lista que ya curo la 023);
      * 10 CODIGOS NUEVOS (tuv, b2b, macos, servidores, sistemas-operativos,
        r, organizacion, comunicacion, validacion, variance-analysis);
      * 9 variantes se DEJAN en la cola a proposit (vagas, tareas, nombre de
        empresa, o FANTASMA de `demanda_corpus`: "espanol c1"/"ingles c1" ya
        los convierte el extractor en requisito de idioma).

    Estos tests comprueban que:
      * los alias apuntan al codigo canonico correcto;
      * los conceptos nuevos existen con sus variantes;
      * las variantes son utilizables (minusculas, sin acentos);
      * la migracion es idempotente (INSERT OR IGNORE);
      * la migracion NO toca la cola (esa la reconstruye `taxonomy curate`).
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _codigo(self, categoria: str, variante: str) -> str | None:
        with self.database.connection() as connection:
            fila = connection.execute(
                "SELECT codigo_canonico FROM concepto "
                "WHERE categoria=? AND variante=?",
                (categoria, variante),
            ).fetchone()
        return fila["codigo_canonico"] if fila else None

    def test_la_base_nueva_llega_a_la_ultima_migracion(self):
        with self.database.connection() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(version, 33)  # la 027 (decisiones), la 028 (escalera), la 029 (huecos descartados), la 030 (tipos de empleo) y la 031 (via IA) van despues

    def test_los_alias_apuntan_al_canonico_correcto(self):
        for variante, canonico in (
            ("power brakes", "tooling-especializado"),
            ("html css", "html"),
            ("nc capas", "acciones-correctivas"),
            ("service operations", "operational-support"),
            ("supply chain engineering", "abastecimiento"),
            ("informe de ventas", "reporting"),
            ("almacenamiento al vacio", "manipulacion-alimentos"),
            ("preliminado de alimentos", "manipulacion-alimentos"),
        ):
            with self.subTest(variante=variante):
                self.assertEqual(self._codigo("skill", variante), canonico)

    def test_los_conceptos_nuevos_existen(self):
        for variante, canonico in (
            ("tuv", "tuv"),
            ("b2b sales", "b2b"),
            ("macos", "macos"),
            ("sistemas operativos", "sistemas-operativos"),
            ("r", "r"),
            ("servers", "servidores"),
            ("servidores", "servidores"),
            ("organizacion", "organizacion"),
            ("comunicacion", "comunicacion"),
            ("listening skills", "comunicacion"),
            ("validacion", "validacion"),
            ("validation", "validacion"),
            ("variance analysis", "variance-analysis"),
        ):
            with self.subTest(variante=variante):
                self.assertEqual(self._codigo("skill", variante), canonico)

    def test_las_variantes_dejadas_en_la_cola_no_se_curan(self):
        """Las 9 variantes que no nombran competencia siguen SIN codigo.

        Incluye los FANTASMAS de `demanda_corpus` ("espanol c1", "ingles c1",
        "english target language"): el extractor ya los crea como requisito
        de idioma y curarlos como skills daria un falso "faltante".
        """
        for variante in (
            "espanol c1",
            "ingles c1",
            "english target language",
            "data driven settings",
            "external services",
            "four seasons",
            "providing product information",
            "upgrades",
            "website",
        ):
            with self.subTest(variante=variante):
                self.assertIsNone(self._codigo("skill", variante))

    def test_las_variantes_son_utilizables(self):
        """El resolver compara `LOWER(TRIM(variante))`: sin acentos, sin
        espacios dobles y en minusculas."""
        with self.database.connection() as connection:
            filas = connection.execute(
                "SELECT categoria, variante FROM concepto"
            ).fetchall()
        for fila in filas:
            variante = fila["variante"]
            with self.subTest(variante=variante):
                self.assertEqual(variante, variante.lower())
                self.assertEqual(variante, variante.strip())
                self.assertNotIn("  ", variante)
                self.assertFalse(
                    any(c in variante for c in "áéíóúñÁÉÍÓÚÑ"),
                    "la variante lleva acentos: %r" % variante,
                )

    def test_la_migracion_es_idempotente(self):
        with self.database.connection() as connection:
            antes = connection.execute(
                "SELECT COUNT(*) FROM concepto"
            ).fetchone()[0]
            _aplicar(connection, "025_taxonomia_curacion_tanda_2.sql")
            despues = connection.execute(
                "SELECT COUNT(*) FROM concepto"
            ).fetchone()[0]
        self.assertEqual(antes, despues)

    def test_la_migracion_no_toca_la_cola(self):
        """La cola la reconstruye `taxonomy curate` (datos, no esquema)."""
        with self.database.connection() as connection:
            filas = connection.execute(
                "SELECT COUNT(*) FROM concepto_no_normalizado"
            ).fetchone()[0]
        self.assertEqual(filas, 0)


class TestMigracion026(unittest.TestCase):
    """026: curacion de la taxonomia, tanda 3 (Ola 4.2).

    La cola `concepto_no_normalizado` tiene 1198 variantes pendientes (tras la
    curacion de la 025 sobre la corrida local `20261107_225916`); esta tanda
    cura las **57 que varios avisos piden** (>= 2 avisos reales, medida con
    `taxonomia.demanda_corpus`, no con el contador `veces` de la cola).

    Division de la tanda:
      * 25 ALIAS a conceptos existentes ("interpretacion de planos" ->
        lectura-planos; "sap basico" -> sap; "phone" -> atencion-al-cliente);
      * 23 variantes con CODIGOS NUEVOS (19 codigos: negociacion,
        marketing-automation, order-to-cash, cocteleria, preparacion-alimentos,
        evaluacion-riesgos, containerization, ich, onq, reservaciones,
        cierre-ventas, tecnicas-coccion, tecnicas-montaje, moto,
        vehiculo-propio, ventaneria, alarma, paneles-control, tarjetas-acceso);
      * 9 variantes se DEJAN en la cola a proposito (vagas, tareas, cargo o
        nombre de empresa: "website", "data driven settings", "upgrades",
        "four seasons", "explore products", "providing product information",
        "buenas practicas", "asesor", "liviano").

    Estos tests comprueban que:
      * los alias apuntan al codigo canonico correcto;
      * los conceptos nuevos existen con sus variantes;
      * las variantes que se dejan en la cola siguen SIN codigo;
      * las variantes son utilizables (minusculas, sin acentos);
      * la migracion es idempotente (INSERT OR IGNORE);
      * la migracion NO toca la cola (esa la reconstruye `taxonomy curate`).
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _codigo(self, categoria: str, variante: str) -> str | None:
        with self.database.connection() as connection:
            fila = connection.execute(
                "SELECT codigo_canonico FROM concepto "
                "WHERE categoria=? AND variante=?",
                (categoria, variante),
            ).fetchone()
        return fila["codigo_canonico"] if fila else None

    def test_la_base_nueva_llega_a_la_ultima_migracion(self):
        with self.database.connection() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(version, 33)

    def test_los_alias_apuntan_al_canonico_correcto(self):
        for variante, canonico in (
            ("interpretacion de planos", "lectura-planos"),
            ("interpretacion de diagramas", "lectura-planos"),
            ("planos", "lectura-planos"),
            ("drawings", "lectura-planos"),
            ("diagnostico", "troubleshooting"),
            ("investigate technical problems", "troubleshooting"),
            ("network diagnostics", "troubleshooting"),
            ("business analysis", "analisis-negocio"),
            ("invoicing", "facturacion"),
            ("collections", "cuentas-por-cobrar"),
            ("supply chain", "abastecimiento"),
            ("timelines", "project-planning"),
            ("seleccion", "reclutamiento"),
            ("sap basico", "sap"),
            ("iis", "servidores"),
            ("web server technologies", "servidores"),
            ("digitacion", "data-entry"),
            ("destrezas electricas", "electricidad"),
            ("destrezas mecanicas", "mecanica-industrial"),
            ("almacenamiento de alimentos", "manipulacion-alimentos"),
            ("conservacion de alimentos", "manipulacion-alimentos"),
            ("protocolos de higiene", "seguridad-alimentaria"),
            ("phone", "atencion-al-cliente"),
            ("phone calls", "atencion-al-cliente"),
            ("llamadas salientes outbound", "atencion-al-cliente"),
        ):
            with self.subTest(variante=variante):
                self.assertEqual(self._codigo("skill", variante), canonico)

    def test_los_conceptos_nuevos_existen(self):
        for variante, canonico in (
            ("negociacion", "negociacion"),
            ("cierre de ventas", "cierre-ventas"),
            ("marketing automation", "marketing-automation"),
            ("risk assessments", "evaluacion-riesgos"),
            ("order to cash", "order-to-cash"),
            ("containerization technologies", "containerization"),
            ("ich", "ich"),
            ("onq", "onq"),
            ("procesos de reservaciones", "reservaciones"),
            ("cocteleria", "cocteleria"),
            ("tecnicas de mixologia", "cocteleria"),
            ("tecnicas culinarias basicas", "preparacion-alimentos"),
            ("cortes", "preparacion-alimentos"),
            ("ensaladas", "preparacion-alimentos"),
            ("guarniciones", "preparacion-alimentos"),
            ("tecnicas de coccion", "tecnicas-coccion"),
            ("tecnicas de montaje", "tecnicas-montaje"),
            ("moto", "moto"),
            ("vehiculo propio", "vehiculo-propio"),
            ("sistemas de ventaneria", "ventaneria"),
            ("alarma", "alarma"),
            ("paneles", "paneles-control"),
            ("tarjetas", "tarjetas-acceso"),
        ):
            with self.subTest(variante=variante):
                self.assertEqual(self._codigo("skill", variante), canonico)

    def test_las_variantes_dejadas_en_la_cola_no_se_curan(self):
        """Las 9 variantes que no nombran competencia siguen SIN codigo."""
        for variante in (
            "website",
            "data driven settings",
            "upgrades",
            "four seasons",
            "explore products",
            "providing product information",
            "buenas practicas",
            "asesor",
            "liviano",
        ):
            with self.subTest(variante=variante):
                self.assertIsNone(self._codigo("skill", variante))

    def test_las_variantes_son_utilizables(self):
        """El resolver compara `LOWER(TRIM(variante))`: sin acentos, sin
        espacios dobles y en minusculas."""
        with self.database.connection() as connection:
            filas = connection.execute(
                "SELECT categoria, variante FROM concepto"
            ).fetchall()
        for fila in filas:
            variante = fila["variante"]
            with self.subTest(variante=variante):
                self.assertEqual(variante, variante.lower())
                self.assertEqual(variante, variante.strip())
                self.assertNotIn("  ", variante)
                self.assertFalse(
                    any(c in variante for c in "áéíóúñÁÉÍÓÚÑ"),
                    "la variante lleva acentos: %r" % variante,
                )

    def test_la_migracion_es_idempotente(self):
        with self.database.connection() as connection:
            antes = connection.execute(
                "SELECT COUNT(*) FROM concepto"
            ).fetchone()[0]
            _aplicar(connection, "026_taxonomia_curacion_tanda_3.sql")
            despues = connection.execute(
                "SELECT COUNT(*) FROM concepto"
            ).fetchone()[0]
        self.assertEqual(antes, despues)

    def test_la_migracion_no_toca_la_cola(self):
        """La cola la reconstruye `taxonomy curate` (datos, no esquema)."""
        with self.database.connection() as connection:
            filas = connection.execute(
                "SELECT COUNT(*) FROM concepto_no_normalizado"
            ).fetchone()[0]
        self.assertEqual(filas, 0)


class TestMigracion027(unittest.TestCase):
    """027: tabla de DECISIONES FIRMADAS del Paso 5 (`job_match_decision`).

    El motor no puede decidir, por si solo, si un titulo universitario
    bloquea o no: cuando el texto deja una via alternativa ("or equivalent
    experience"), el caso queda en `revisar_a_mano / educacion_no_confirmada`
    esperando el veredicto de una SEGUNDA persona (la revision previa la hizo
    el autor de la regla -> se descarta por sesgo).

    Estos tests comprueban que:
      * la tabla existe con sus CHECK (dimension y veredicto validos);
      * la decision se ancla al sha256 del TEXTO revisado (UNIQUE con
        `text_hash`): un texto distinto es una fila nueva (historico);
      * la FK a `jobs` borra la decision si se purga el aviso;
      * la migracion es idempotente;
      * NO toca `job_match` (los estados los produce una CORRIDA NUEVA).
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _insertar_job(self, connection: sqlite3.Connection, job_id: str) -> None:
        connection.execute(
            """INSERT INTO jobs (job_id, title, company, posting_language)
               VALUES (?, 'Puesto', 'Acme', 'undetermined')""",
            (job_id,),
        )

    def _firmar(self, connection: sqlite3.Connection, job_id: str, hash_texto: str):
        return connection.execute(
            """INSERT INTO job_match_decision
                   (job_id, dimension, veredicto, criterio, revisor, fecha,
                    text_hash)
               VALUES (?, 'educacion', 'no_bloqueo', 'via alternativa', 'Revisor',
                       '2026-11-08', ?)""",
            (job_id, hash_texto),
        ).lastrowid

    def test_la_base_nueva_llega_a_la_ultima_migracion(self):
        with self.database.connection() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(version, 33)

    def test_la_tabla_existe(self):
        with self.database.connection() as connection:
            fila = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                ("job_match_decision",),
            ).fetchone()
        self.assertIsNotNone(fila)

    def test_solo_acepta_las_dimensiones_y_veredictos_validos(self):
        with self.database.connection() as connection:
            self._insertar_job(connection, "job-1")
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    """INSERT INTO job_match_decision
                           (job_id, dimension, veredicto, criterio, revisor, fecha,
                            text_hash)
                       VALUES ('job-1', 'otra', 'no_bloqueo', 'x', 'R', '2026-11-08',
                               'h')"""
                )
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    """INSERT INTO job_match_decision
                           (job_id, dimension, veredicto, criterio, revisor, fecha,
                            text_hash)
                       VALUES ('job-1', 'educacion', 'quiza', 'x', 'R', '2026-11-08',
                               'h')"""
                )

    def test_el_mismo_texto_no_se_firma_dos_veces(self):
        with self.database.connection() as connection:
            self._insertar_job(connection, "job-1")
            self._firmar(connection, "job-1", "hash-1")
            with self.assertRaises(sqlite3.IntegrityError):
                self._firmar(connection, "job-1", "hash-1")
            # Un texto distinto es una fila nueva (historico).
            self._firmar(connection, "job-1", "hash-2")
            total = connection.execute(
                "SELECT COUNT(*) FROM job_match_decision WHERE job_id='job-1'"
            ).fetchone()[0]
        self.assertEqual(total, 2)

    def test_la_decision_se_borra_si_se_purga_el_aviso(self):
        with self.database.connection() as connection:
            self._insertar_job(connection, "job-1")
            self._firmar(connection, "job-1", "hash-1")
            connection.execute("DELETE FROM jobs WHERE job_id='job-1'")
            total = connection.execute(
                "SELECT COUNT(*) FROM job_match_decision"
            ).fetchone()[0]
        self.assertEqual(total, 0)

    def test_la_migracion_es_idempotente(self):
        with self.database.connection() as connection:
            self._insertar_job(connection, "job-1")
            self._firmar(connection, "job-1", "hash-1")
            _aplicar(connection, "027_job_match_decision.sql")
            total = connection.execute(
                "SELECT COUNT(*) FROM job_match_decision"
            ).fetchone()[0]
        self.assertEqual(total, 1)

    def test_la_migracion_no_toca_el_matching(self):
        with self.database.connection() as connection:
            columnas = [
                fila["name"]
                for fila in connection.execute("PRAGMA table_info(job_match)")
            ]
        self.assertNotIn("decision_id", columnas)
        self.assertNotIn("veredicto_humano", columnas)


class TestMigracion028(unittest.TestCase):
    """028: escalon "estudiante avanzado" en la escalera educativa.

    La regla de negocio (2026-11-08) coloca al estudiante sin graduar con
    80 %+ de los creditos ENTRE el diploma tecnico y el titulo universitario.
    La migracion inserta el escalon 3 y corre universitario (3->4) y posgrado
    (4->5). NO toca `job_match`: los estados cambian solo con una corrida
    nueva del Paso 5.
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _niveles(self) -> dict[str, int]:
        with self.database.connection() as connection:
            return {
                fila["codigo"]: fila["orden"]
                for fila in connection.execute(
                    "SELECT codigo, orden FROM nivel_escala "
                    "WHERE categoria='education'"
                )
            }

    def _nivel_concepto(self, variante: str) -> int | None:
        with self.database.connection() as connection:
            fila = connection.execute(
                "SELECT nivel_orden FROM concepto "
                "WHERE categoria='education' AND variante=?",
                (variante,),
            ).fetchone()
        return fila["nivel_orden"] if fila else None

    def test_la_base_nueva_llega_a_la_ultima_migracion(self):
        with self.database.connection() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(version, 33)

    def test_el_escalon_estudiante_avanzado_esta_entre_tecnico_y_universitario(self):
        niveles = self._niveles()
        self.assertEqual(niveles["tecnico"], 4)
        self.assertEqual(niveles["estudiante_avanzado"], 6)
        self.assertEqual(niveles["universitaria"], 8)
        self.assertEqual(niveles["posgrado"], 10)

    def test_los_conceptos_educativos_suben_un_escalon(self):
        # ESCALA x2 (migracion 032, 2026-12-06): la escalera va a 2, 4, 6,
        # (7 = certificacion profesional), 8, 10 para poder meter el escalon
        # 3.5. El ORDEN es el mismo; solo se duplican los numeros.
        self.assertEqual(self._nivel_concepto("bachelor"), 8)
        self.assertEqual(self._nivel_concepto("master"), 10)
        self.assertEqual(self._nivel_concepto("tecnico"), 4)
        self.assertEqual(self._nivel_concepto("high school"), 2)

    def test_no_se_aplica_dos_veces(self):
        """Reabrir la base (esquema ya al dia) no vuelve a correr la escalera."""
        self.database.initialize()
        niveles = self._niveles()
        self.assertEqual(niveles["universitaria"], 8)
        self.assertEqual(niveles["posgrado"], 10)
        self.assertEqual(self._nivel_concepto("bachelor"), 8)
        self.assertEqual(self._nivel_concepto("master"), 10)

    def test_no_toca_el_matching(self):
        """Es una migracion de DATOS: no crea ni cambia columnas de `job_match`."""
        with self.database.connection() as connection:
            columnas = [
                fila["name"]
                for fila in connection.execute("PRAGMA table_info(job_match)")
            ]
        self.assertNotIn("nivel_efectivo", columnas)
        self.assertNotIn("education_status", columnas)


class TestMigracion032Dominios(unittest.TestCase):
    """Migracion 032: el perfil por DOMINIOS + el escalon 3.5.

    Regla C (decidida el 2026-12-06, `docs/PLAN_MEJORAS.md` §6.4): el matching
    evalua requisito por requisito y el perfil solo aportaba 4 categorias +
    la SUMA total de anos. Eso producia un DATO FALSO (anos de recepcion de
    materiales contados como soporte tecnico).
    """

    def setUp(self):
        from jobpulse_v15.db import Database
        import tempfile
        from pathlib import Path

        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "test.db")
        self.database = Database(self.db_path)
        self.database.initialize()

    def tearDown(self):
        self.tmp.cleanup()

    def test_la_base_nueva_llega_a_la_ultima_migracion(self):
        with self.database.connection() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(version, 33)

    def test_las_tablas_de_dominios_existen(self):
        with self.database.connection() as connection:
            tablas = {
                fila["name"]
                for fila in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
        for tabla in (
            "dominio",
            "dominio_alias",
            "profile_fact_dominio",
            "job_dominio",
            "dominio_grupo",
            "dominio_grupo_miembro",
        ):
            self.assertIn(tabla, tablas)

    def test_la_semilla_de_dominios_esta_cargada(self):
        with self.database.connection() as connection:
            n_dominios = connection.execute("SELECT COUNT(*) FROM dominio").fetchone()[0]
            n_alias = connection.execute("SELECT COUNT(*) FROM dominio_alias").fetchone()[0]
            n_grupos = connection.execute("SELECT COUNT(*) FROM dominio_grupo").fetchone()[0]
        self.assertGreaterEqual(n_dominios, 20)
        self.assertGreaterEqual(n_alias, 100)
        self.assertGreaterEqual(n_grupos, 5)

    def test_el_escalon_de_certificacion_profesional_esta_entre_avanzado_y_universitario(self):
        """El escalon 3.5 (CCNA/CCNP/CCIE): no es universitario, pero el
        mercado lo trata casi como un titulo."""
        with self.database.connection() as connection:
            niveles = {
                fila["codigo"]: fila["orden"]
                for fila in connection.execute(
                    "SELECT codigo, orden FROM nivel_escala "
                    "WHERE categoria='education'"
                )
            }
        self.assertIn("certificacion_profesional", niveles)
        self.assertGreater(
            niveles["certificacion_profesional"], niveles["estudiante_avanzado"]
        )
        self.assertLess(
            niveles["certificacion_profesional"], niveles["universitaria"]
        )

    def test_la_escala_conserva_el_orden(self):
        with self.database.connection() as connection:
            niveles = [
                fila["orden"]
                for fila in connection.execute(
                    "SELECT orden FROM nivel_escala WHERE categoria='education' "
                    "ORDER BY orden"
                )
            ]
        self.assertEqual(niveles, sorted(niveles))
        self.assertEqual(len(set(niveles)), len(niveles))

    def test_no_toca_el_matching(self):
        """Solo prepara el terreno: los estados del Paso 5 cambian con una
        CORRIDA NUEVA, no con una migracion."""
        with self.database.connection() as connection:
            columnas = [
                fila["name"]
                for fila in connection.execute("PRAGMA table_info(job_match)")
            ]
            filas = connection.execute("SELECT COUNT(*) FROM job_match").fetchone()[0]
        self.assertNotIn("dominio", columnas)
        self.assertEqual(filas, 0)

    def test_no_se_aplica_dos_veces(self):
        with self.database.connection() as connection:
            antes = connection.execute("SELECT COUNT(*) FROM dominio").fetchone()[0]
        self.database.initialize()
        with self.database.connection() as connection:
            despues = connection.execute("SELECT COUNT(*) FROM dominio").fetchone()[0]
        self.assertEqual(antes, despues)


if __name__ == "__main__":
    unittest.main()
