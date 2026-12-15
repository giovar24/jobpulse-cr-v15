# -*- coding: utf-8 -*-
"""Tests del enriquecimiento IA con cliente simulado (sin servidor real).

Cubren: reintentos por campo, preflight del servidor, pase critico,
pase completo (incluye jobs que solo necesitan campos secundarios) y
persistencia en BD.
"""
import asyncio
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jobpulse_v15 import caches
from jobpulse_v15 import ia_enrichment as iae
from jobpulse_v15 import idiomas
from jobpulse_v15.db import Database
from jobpulse_v15.repository import Repository


RESPUESTAS = {
    iae.LOCATION_PROMPT: {"city": "Heredia", "region": "Heredia"},
    iae.WORK_MODE_PROMPT: {"work_mode": "onsite"},
    iae.DATE_PROMPT: {"date_published": "2026-10-20"},
    iae.EMPLOYMENT_PROMPT: {"employment_type": "Full-time"},
    iae.SALARY_PROMPT: {
        "salary_min": 1000000, "salary_max": 1500000,
        "salary_currency": "CRC", "salary_period": "monthly",
    },
    iae.SKILLS_PROMPT: {"skills": ["SQL", "Active Directory"]},
    iae.LANGUAGES_PROMPT: {"languages": {"ingles": "B2"}},
}


class FakeIAClient:
    """Cliente IA simulado: responde segun el prompt del sistema."""

    base_url = "http://fake.test"
    modelo = "fake-model"

    def __init__(self, fallar=False):
        self.llamadas = 0
        self.tokens_in = 0
        self.tokens_out = 0
        self.fallar = fallar
        self.prompts_pedidos = []
        self.max_tokens_pedidos = []
        self.cerrado = False

    async def chat_json(self, messages, schema=None, temperature=0.0,
                        max_tokens=0):
        self.llamadas += 1
        self.max_tokens_pedidos.append(max_tokens)
        if self.fallar:
            raise RuntimeError("servidor caido")
        system = messages[0]["content"]
        self.prompts_pedidos.append(system)
        return dict(RESPUESTAS.get(system, {"ok": True}))

    async def close(self):
        self.cerrado = True


class TestExtractField(unittest.TestCase):
    def _run(self, coro):
        return asyncio.run(coro)

    def test_extract_reintenta_3_veces_y_devuelve_none(self):
        cliente = FakeIAClient(fallar=True)
        resultado = self._run(iae._extract_field(
            cliente, iae.WORK_MODE_PROMPT, "texto", iae.WORK_MODE_SCHEMA,
            "work_mode",
        ))
        self.assertIsNone(resultado)
        self.assertEqual(cliente.llamadas, 3)

    def test_extract_devuelve_respuesta_del_esquema(self):
        cliente = FakeIAClient()
        resultado = self._run(iae._extract_field(
            cliente, iae.WORK_MODE_PROMPT, "texto", iae.WORK_MODE_SCHEMA,
            "work_mode",
        ))
        self.assertEqual(resultado, {"work_mode": "onsite"})
        self.assertEqual(cliente.llamadas, 1)

    def test_extract_pide_tope_holgado_para_modelos_que_razonan(self):
        """Con 300 el JSON salia truncado (nemotron: 261-572 tokens de razonamiento)."""
        cliente = FakeIAClient()
        self._run(iae._extract_field(
            cliente, iae.WORK_MODE_PROMPT, "texto", iae.WORK_MODE_SCHEMA,
            "work_mode",
        ))
        self.assertGreaterEqual(cliente.max_tokens_pedidos[-1], 4000)


class TestNeedsEnrichment(unittest.TestCase):
    def test_critical(self):
        self.assertTrue(iae.needs_critical_enrichment(
            {"work_mode": "unknown", "date_published": "2026-01-01"}))
        self.assertTrue(iae.needs_critical_enrichment(
            {"work_mode": "onsite", "date_published": "",
             "location_raw": "San Jose", "city": None}))
        # Region sola: antes no se consideraba hueco crítico y el aviso no se
        # tocaba nunca (bug corregido el 2026-12-04).
        self.assertTrue(iae.needs_critical_enrichment(
            {"work_mode": "onsite", "date_published": "2026-01-01",
             "city": "Heredia", "region": None,
             "location_raw": "Heredia, Costa Rica"}))
        self.assertFalse(iae.needs_critical_enrichment(
            {"work_mode": "onsite", "date_published": "2026-01-01",
             "city": "Heredia", "region": "Heredia"}))

    def test_secondary(self):
        self.assertTrue(iae.needs_secondary_enrichment({"skills": None}))
        self.assertTrue(iae.needs_secondary_enrichment(
            {"skills": ["SQL"], "languages": {}, "employment_type": None,
             "salary_raw": "1.000.000/mes", "salary_min": None}))
        self.assertFalse(iae.needs_secondary_enrichment({
            "skills": ["SQL"], "languages": {"ingles": "B2"},
            "employment_type": "Full-time", "salary_min": 1000000,
            "salary_raw": "x",
        }))


class TestPreflight(unittest.TestCase):
    def test_preflight_ok(self):
        error = asyncio.run(iae.verificar_servidor_ia(FakeIAClient()))
        self.assertIsNone(error)

    def test_preflight_falla_con_mensaje(self):
        error = asyncio.run(iae.verificar_servidor_ia(FakeIAClient(fallar=True)))
        self.assertIsNotNone(error)
        self.assertIn("no responde", error)

    def test_preflight_pide_tope_holgado_para_modelos_que_razonan(self):
        """Con max_tokens=20 nemotron devolvía content=null y el preflight
        diagnosticaba mal al proveedor como caído (medido 2026-12-14)."""
        cliente = FakeIAClient()
        asyncio.run(iae.verificar_servidor_ia(cliente))
        self.assertGreaterEqual(cliente.max_tokens_pedidos[-1], 4000)


class TestRunIAEnrichment(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "test.db")
        self.database = Database(self.db_path)
        self.database.initialize()
        self.repo = Repository(self.database)
        self.repo.register_platform("test", "Test", "directos")
        self.repo.register_site(
            "test-site", "test", "Sitio test",
            "https://example.test/jobs", run_groups=("all",),
        )
        self._insert_job()
        self.cliente = FakeIAClient()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _insert_job(self, **overrides):
        job = {
            "job_id": "T-1",
            "title": "IT Support Specialist",
            "company": "Test Corp",
            "location_raw": "San Jose, Heredia",
            "work_mode": "unknown",
            "date_published": "2026-10-20",
            "description_raw": "Soporte IT con Active Directory y SQL.",
        }
        job.update(overrides)
        self.repo.save_job(
            job, site_id="test-site", source_job_id=job["job_id"],
            source_url=f"https://example.test/jobs/{job['job_id']}",
        )

    def _run(self, modo="criticos", limit=50):
        only_critical = modo == "criticos"
        with patch.object(
            iae, "get_ia_client", return_value=self.cliente,
        ):
            return asyncio.run(iae.run_ia_enrichment(
                db_path=self.db_path, limit=limit,
                only_critical=only_critical,
            ))

    def test_pase_critico_enriquece_y_persiste(self):
        resultado = self._run()
        stats = resultado["stats"]
        self.assertEqual(stats["total"], 1)
        self.assertEqual(stats["enriched"], 1)
        self.assertEqual(stats["failed"], 0)
        self.assertGreater(stats["fields_filled"]["work_mode"], 0)
        self.assertEqual(stats["fields_filled"]["city"], 1)

        job = self.repo.get_job("T-1")
        self.assertEqual(job["work_mode"], "onsite")
        self.assertEqual(job["city"], "Heredia")
        self.assertEqual(job["region"], "Heredia")

    def test_los_avisos_excluidos_no_se_toquen(self):
        """Ola 5 · 1: un aviso estancado ni se selecciona ni se reintenta."""
        with patch.object(
            iae, "get_ia_client", return_value=self.cliente,
        ):
            resultado = asyncio.run(iae.run_ia_enrichment(
                db_path=self.db_path, limit=50, only_critical=True,
                exclude_ids={"T-1"},
            ))
        stats = resultado["stats"]
        self.assertEqual(stats["total"], 0)
        self.assertEqual(resultado["ids_estancados"], [])
        job = self.repo.get_job("T-1")
        self.assertEqual(job["work_mode"], "unknown")  # intacto
        # Solo la llamada del PREFLIGHT (1): ni una de enriquecimiento.
        self.assertEqual(self.cliente.llamadas, 1)

    def test_el_tope_recorta_la_seleccion(self):
        """El tope del pase cuenta avisos PROCESADOS, no candidatos.

        Desde 2026-12-04 la consulta no lleva LIMIT (se filtra después de
        excluir estancados): si ``seleccionados`` contara los candidatos, un
        tope pequeño se agotaría sin procesar nada.
        """
        for n in (2, 3):
            self._insert_job(job_id=f"T-{n}")
        resultado = self._run(limit=2)
        stats = resultado["stats"]
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["seleccionados"], 2)

    def test_devuelve_los_ids_estancados(self):
        """Un aviso que el modelo no puede enriquecer queda 'estancado'."""

        class ClienteQueFallaEnEnriquecimiento(FakeIAClient):
            async def chat_json(self, messages, schema=None, temperature=0.0,
                                max_tokens=0):
                if messages[0]["content"] == "Responde SOLO JSON.":
                    return await FakeIAClient.chat_json(
                        self, messages, schema, temperature, max_tokens)
                raise RuntimeError("el modelo no responde")

        with patch.object(
            iae, "get_ia_client",
            return_value=ClienteQueFallaEnEnriquecimiento(),
        ):
            resultado = asyncio.run(iae.run_ia_enrichment(
                db_path=self.db_path, limit=50, only_critical=True,
            ))
        self.assertEqual(resultado["stats"]["failed"], 1)
        self.assertEqual(resultado["ids_estancados"], ["T-1"])

    def test_pase_critico_salta_job_completo(self):
        # Job ya completo con criticos: no entra al pase critico.
        self.repo.save_job(
            {
                "job_id": "T-2", "title": "Full Job",
                "city": "Heredia", "region": "Heredia",
                "work_mode": "onsite",
                "date_published": "2026-10-21",
            },
            site_id="test-site", source_job_id="T-2",
            source_url="https://example.test/jobs/T-2",
        )
        resultado = self._run(limit=50)
        stats = resultado["stats"]
        self.assertEqual(stats["total"], 1)  # solo T-1
        self.assertEqual(stats["enriched"], 1)

    def test_pase_completo_incluye_secundarios(self):
        # Job con TODOS los criticos completos, sin skills/emp type.
        self.repo.save_job(
            {
                "job_id": "T-3", "title": "Full Job 2",
                "city": "Heredia", "region": "Heredia",
                "work_mode": "onsite",
                "date_published": "2026-10-21",
                "description_raw": "Se requiere Python y AWS.",
            },
            site_id="test-site", source_job_id="T-3",
            source_url="https://example.test/jobs/T-3",
        )
        # Pase completo: T-1 (criticos) y T-3 (solo secundarios).
        resultado_full = self._run(modo="completo", limit=50)
        self.assertEqual(resultado_full["stats"]["total"], 2)
        self.assertEqual(resultado_full["stats"]["enriched"], 2)

        job3 = self.repo.get_job("T-3")
        skills3 = job3["skills"]
        if isinstance(skills3, str):
            import json as _json
            skills3 = _json.loads(skills3) if skills3 not in ("", "null") else None
        self.assertEqual(skills3, ["SQL", "Active Directory"])
        self.assertEqual(job3["employment_type"], "Full-time")

        # Despues del pase, el critico no tiene nada pendiente.
        resultado_crit = self._run(limit=50)
        self.assertEqual(resultado_crit["stats"]["total"], 0)

    def test_salary_completo_se_persiste(self):
        # Salary solo se pide si hay salary_raw: min+max+currency+period
        # deben aplicar TODOS (antes se perdian max/currency/period).
        self.repo.save_job(
            {
                "job_id": "T-4", "title": "Job con salario",
                "city": "Heredia", "region": "Heredia",
                "work_mode": "onsite",
                "date_published": "2026-10-21",
                "salary_raw": "1 000 000 - 1 500 000 CRC/mes",
            },
            site_id="test-site", source_job_id="T-4",
            source_url="https://example.test/jobs/T-4",
        )
        # T-4 tiene los criticos completos: usa el pase completo.
        resultado = self._run(modo="completo", limit=50)
        self.assertEqual(resultado["stats"]["enriched"], 2)  # T-1 y T-4
        self.assertEqual(resultado["stats"]["fields_filled"]["salary"], 1)

        job = self.repo.get_job("T-4")
        self.assertEqual(job["salary_min"], 1000000)
        self.assertEqual(job["salary_max"], 1500000)
        self.assertEqual(job["salary_currency"], "CRC")
        self.assertEqual(job["salary_period"], "monthly")
        # skills/languages NO tocados: deben seguir vacios de verdad
        # (NULL/''), no la cadena basura 'null'.
        self.assertIn(job["skills"], (None, "", "[]"))

    def test_preflight_servidor_apagado_aborta_antes(self):
        self.cliente = FakeIAClient(fallar=True)
        resultado = self._run(limit=50)
        self.assertIn("error", resultado)
        self.assertIn("no responde", resultado["error"])
        # No toco la BD: el job sigue sin city.
        job = self.repo.get_job("T-1")
        self.assertIsNone(job["city"])


class TestPuertaSalario(unittest.TestCase):
    """El prompt de salario se dispara por el TEXTO, no por `salary_raw`.

    Bug corregido el 2026-11-01: la puerta exigia `salary_raw`, que las APIs
    de empleo casi nunca traen (0 de 354 avisos), y los 14 avisos que SI
    declaraban su compensacion nunca se procesaban.
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "test.db")
        self.database = Database(self.db_path)
        self.database.initialize()
        self.repo = Repository(self.database)
        self.repo.register_platform("test", "Test", "directos")
        self.repo.register_site(
            "test-site", "test", "Sitio test",
            "https://example.test/jobs", run_groups=("all",),
        )
        self.cliente = FakeIAClient()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _job(self, job_id, description):
        self.repo.save_job(
            {
                "job_id": job_id, "title": "Puesto con compensacion",
                "company": "Test Corp", "country": "CR",
                "city": "Heredia", "region": "Heredia",
                "work_mode": "onsite", "date_published": "2026-10-21",
                "description_raw": description,
            },
            site_id="test-site", source_job_id=job_id,
            source_url=f"https://example.test/jobs/{job_id}",
        )

    def _run(self):
        with patch.object(iae, "get_ia_client", return_value=self.cliente):
            return asyncio.run(iae.run_ia_enrichment(
                db_path=self.db_path, limit=50, only_critical=False,
            ))

    def test_salario_por_texto_sin_salary_raw(self):
        self._job(
            "S-1",
            "Excelente puesto. Compensation: USD 1,400 - 1,600 per month "
            "for the selected candidate.",
        )
        self.assertEqual(self.repo.get_job("S-1")["salary_raw"], None)
        resultado = self._run()
        self.assertIn(iae.SALARY_PROMPT, self.cliente.prompts_pedidos)
        job = self.repo.get_job("S-1")
        self.assertEqual(job["salary_min"], 1000000)
        self.assertEqual(job["salary_currency"], "CRC")

    def test_sin_declaracion_no_se_pide_salario(self):
        self._job(
            "S-2",
            "We are a growing company with great benefits and a competitive "
            "package for the right candidate.",
        )
        self._run()
        self.assertNotIn(iae.SALARY_PROMPT, self.cliente.prompts_pedidos)

    def test_needs_secondary_detecta_el_salario_por_texto(self):
        self.assertTrue(iae.needs_secondary_enrichment({
            "skills": ["SQL"], "languages": {"ingles": "B2"},
            "employment_type": "Full-time",
            "salary_min": None, "salary_raw": None,
            "description_raw": "Compensation: USD 2,000 per month",
        }))


class TestSalarioDeRelleno(unittest.TestCase):
    """El rango "₡1 - ₡1" de ANE NO es un salario: no se extrae ni se guarda.

    Medido 2026-12-09 en la BD real: 19 avisos quedaron con `salary_min`
    entre 1 y 111 porque el EXTRACTOR consultaba al modelo (el `salary_raw`
    era truthy) y el modelo respondia `salary_min=1`. El contador ya sabia
    que era relleno; el extractor no.
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "test.db")
        self.database = Database(self.db_path)
        self.database.initialize()
        self.repo = Repository(self.database)
        self.repo.register_platform("test", "Test", "directos")
        self.repo.register_site(
            "test-site", "test", "Sitio test",
            "https://example.test/jobs", run_groups=("all",),
        )
        self.cliente = FakeIAClient()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _job(self, job_id, salary_raw, description="Puesto de trabajo."):
        self.repo.save_job(
            {
                "job_id": job_id, "title": "Puesto ANE",
                "company": "Test Corp", "country": "CR",
                "city": "Heredia", "region": "Heredia",
                "work_mode": "onsite", "date_published": "2026-10-21",
                "description_raw": description,
                "salary_raw": salary_raw,
            },
            site_id="test-site", source_job_id=job_id,
            source_url=f"https://example.test/jobs/{job_id}",
        )

    def _run(self):
        with patch.object(iae, "get_ia_client", return_value=self.cliente):
            return asyncio.run(iae.run_ia_enrichment(
                db_path=self.db_path, limit=50, only_critical=False,
            ))

    def test_el_rango_de_relleno_no_dispara_el_prompt(self):
        self._job("R-1", "₡1 - ₡1")
        self._run()
        self.assertNotIn(iae.SALARY_PROMPT, self.cliente.prompts_pedidos)
        job = self.repo.get_job("R-1")
        self.assertIsNone(job["salary_min"])

    def test_el_rango_de_relleno_no_hace_pendiente_el_aviso(self):
        """La puerta de seleccion usa la MISMA regla que la del prompt."""
        self.assertFalse(iae.needs_secondary_enrichment({
            "skills": ["SQL"], "languages": {"ingles": "B2"},
            "employment_type": "Full-time",
            "salary_min": None, "salary_raw": "₡1 - ₡1",
            "description_raw": "Puesto sin declaracion de salario.",
        }))

    def test_un_salario_real_si_se_extrae(self):
        self._job(
            "R-2", "₡1000 - ₡2000",
            "Puesto. Compensation: ₡ 1,000,000 CRC per month.",
        )
        self._run()
        self.assertIn(iae.SALARY_PROMPT, self.cliente.prompts_pedidos)
        self.assertIsNotNone(self.repo.get_job("R-2")["salary_min"])

    def test_el_monto_suelto_de_relleno_no_dispara_el_prompt(self):
        """Un "$1" suelto es el mismo marcador que "₡1 - ₡1"."""
        self._job("R-3", "$1")
        self._run()
        self.assertNotIn(iae.SALARY_PROMPT, self.cliente.prompts_pedidos)
        self.assertIsNone(self.repo.get_job("R-3")["salary_min"])

    def test_el_salario_real_esta_en_la_descripcion_no_en_el_campo(self):
        """EL CASO REAL que describio el usuario (2026-12-10).

        En muchas ocasiones el campo de salario de la fuente esta mal (la
        persona no supo o no quiso ponerlo) pero el SALARIO REAL esta en la
        DESCRIPCION. Con un campo de relleno, la puerta NO debe cerrarse:
        el texto manda.
        """
        self._job(
            "R-4", "₡1 - ₡1",
            "Puesto de ventas. El salario es de $20,000 USD anuales "
            "para el puesto. Se busca alguien con experiencia.",
        )
        self._run()
        self.assertIn(iae.SALARY_PROMPT, self.cliente.prompts_pedidos)
        job = self.repo.get_job("R-4")
        self.assertIsNotNone(job["salary_min"])
        self.assertEqual(job["salary_currency"], "CRC")

    def test_el_campo_de_relleno_no_tapa_el_salario_del_texto(self):
        """La puerta de seleccion tambien deja pasar el texto."""
        self.assertTrue(iae.needs_secondary_enrichment({
            "skills": ["SQL"], "languages": {"ingles": "B2"},
            "employment_type": "Full-time",
            "salary_min": None, "salary_raw": "₡1 - ₡1",
            "description_raw": "El salario es de $20,000 USD anuales.",
        }))


class TestIdiomaAlFinalDelAviso(unittest.TestCase):
    """El idioma que esta AL FINAL del aviso se extrae igual.

    El extractor recortaba la descripcion a los 2000 primeros caracteres y
    la seccion de requisitos va al final: el nivel caia fuera del recorte y
    el aviso se quedaba sin requisito de idioma PARA SIEMPRE (medido el
    2026-12-10 en los 3 avisos de P8: el "C1" de Indeed esta en la pos
    2292 de 5191 y el "English and Spanish" del Workday en la 5940 de 7595).
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "test.db")
        self.database = Database(self.db_path)
        self.database.initialize()
        self.repo = Repository(self.database)
        self.repo.register_platform("test", "Test", "directos")
        self.repo.register_site(
            "test-site", "test", "Sitio test",
            "https://example.test/jobs", run_groups=("all",),
        )
        self.cliente = FakeIAClient()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _job(self, job_id, description):
        self.repo.save_job(
            {
                "job_id": job_id, "title": "Puesto largo",
                "company": "Test Corp", "country": "CR",
                "city": "Heredia", "region": "Heredia",
                "work_mode": "onsite", "date_published": "2026-10-21",
                "description_raw": description,
                "employment_type": "Full-time",
                "skills": '["SQL"]',
            },
            site_id="test-site", source_job_id=job_id,
            source_url=f"https://example.test/jobs/{job_id}",
        )

    def _run(self):
        with patch.object(iae, "get_ia_client", return_value=self.cliente):
            return asyncio.run(iae.run_ia_enrichment(
                db_path=self.db_path, limit=50, only_critical=False,
            ))

    def test_el_nivel_al_final_del_aviso_se_extrae(self):
        relleno = "Descripcion larga del puesto. " * 120
        self._job(
            "L-1",
            relleno
            + " What you need to succeed: Excellent English skills "
            "(at least C1 for both spoken and written).",
        )
        self._run()
        self.assertIn(iae.LANGUAGES_PROMPT, self.cliente.prompts_pedidos)
        job = self.repo.get_job("L-1")
        self.assertEqual(
            job["languages"], '{"ingles": "C1"}'
        )

    def test_un_aviso_sin_idioma_no_gasta_el_prompt(self):
        """Si el texto no menciona ningun idioma, no hay nada que preguntar."""
        self._job("L-2", "Puesto de ventas en Downtown. Downtown Store.")
        self._run()
        self.assertNotIn(iae.LANGUAGES_PROMPT, self.cliente.prompts_pedidos)
        self.assertIsNone(self.repo.get_job("L-2")["languages"])


class TestPuertaLanguages(unittest.TestCase):
    """`languages` lleno de basura NO es un dato de idioma: se re-extrae.

    Medido 2026-12-09: 3 avisos quedaron con `languages` contaminado
    (lenguajes de programacion de Elempleo; "American English" de Indeed;
    "grecia"/"costa rica" de Workday). El guard viejo ("if not languages")
    los dejaba sin requisito de idioma PARA SIEMPRE, aunque su texto dijera
    "English B2".
    """

    def test_los_lenguajes_de_programacion_no_cuentan(self):
        self.assertEqual(
            iae._languages_utiles({"Python": "B1", "Java": "B1"}), {}
        )

    def test_los_lugares_no_cuentan(self):
        self.assertEqual(
            iae._languages_utiles({"grecia": "nativo", "costa rica": "nativo"}),
            {},
        )

    def test_un_idioma_real_si_cuenta(self):
        self.assertEqual(
            iae._languages_utiles({"ingles": "B2"}), {"ingles": "B2"}
        )

    def test_acepta_el_json_crudo_de_la_bd(self):
        """Lo que llega de la columna es texto JSON, no un dict."""
        self.assertEqual(
            iae._languages_utiles('{"ingles": "B2"}'), {"ingles": "B2"}
        )
        self.assertEqual(
            iae._languages_utiles('{"Python": "B1"}'), {}
        )

    def test_el_acentuado_de_ane_si_cuenta(self):
        """ANE escribe "español" con acento; la variante canonica es sin acento."""
        self.assertEqual(
            iae._languages_utiles('{"español": "nativo"}'), {"espanol": "nativo"}
        )

    def test_needs_secondary_re_extrae_el_idioma_contaminado(self):
        self.assertTrue(iae.needs_secondary_enrichment({
            "skills": ["SQL"], "languages": {"Python": "B1", "Java": "B1"},
            "employment_type": "Full-time",
            "salary_min": 1000000, "salary_raw": None,
            "description_raw": "Requiere English B2.",
        }))

    def test_el_nivel_inventado_por_el_modelo_se_descarta(self):
        """El modelo INVENTA niveles: la regla es determinista.

        Medido el 2026-12-10: con el texto "Ability to communicate
        effectively in English and Spanish" (que NO dice ningun nivel), el
        E2B local devolvio ``{"ingles": "B2", "espanol": "B2"}``. Un nivel
        inventado se convierte en un requisito con nivel contra el perfil y
        puede descalificar a un candidato que SI cumple.
        """
        texto = "Ability to communicate effectively in English and Spanish."
        limpios = iae._limpiar_languages(
            {"ingles": "B2", "espanol": "B2"}, texto
        )
        # Los IDIOMAS se conservan; el NIVEL inventado, no.
        self.assertEqual(set(limpios), {"ingles", "espanol"})
        self.assertEqual(limpios["ingles"], "")
        self.assertEqual(limpios["espanol"], "")

    def test_el_nivel_que_el_texto_si_declara_se_conserva(self):
        texto = "Excellent English skills (at least C1 for both spoken and written)."
        limpios = iae._limpiar_languages({"ingles": "C1"}, texto)
        self.assertEqual(limpios, {"ingles": "C1"})

    def test_si_el_modelo_dice_un_nivel_que_el_texto_no_dice_gana_el_texto(self):
        """El texto es la verdad: el nivel del modelo se corrige."""
        texto = "Excellent English skills (at least C1)."
        limpios = iae._limpiar_languages({"ingles": "B2"}, texto)
        self.assertEqual(limpios, {"ingles": "C1"})

    def test_un_rango_toma_el_nivel_mas_bajo(self):
        """"C1-C2" exige el MINIMO: el requisito real es C1."""
        texto = "English C1-C2 required."
        limpios = iae._limpiar_languages({"ingles": "C2"}, texto)
        self.assertEqual(limpios, {"ingles": "C1"})

    def test_una_palabra_de_nivel_canonica(self):
        """"Fluent" es C1 (regla de `idiomas.NIVEL_PALABRAS`)."""
        texto = "Fluent English required for this role."
        limpios = iae._limpiar_languages({"ingles": "B2"}, texto)
        self.assertEqual(limpios, {"ingles": "C1"})

    def test_sin_textos_el_nivel_se_conserva_como_antes(self):
        """Sin textos no hay con que verificar: se conserva el nivel."""
        self.assertEqual(
            iae._limpiar_languages({"ingles": "C1"}), {"ingles": "C1"}
        )


class TestContextoIdioma(unittest.TestCase):
    """El texto que ve el modelo NO debe ser el recorte de 2000 caracteres.

    Medido el 2026-12-10: la seccion de requisitos va al FINAL del aviso
    ("What you need to succeed in this role: Excellent English skills (at
    least C1...)"), asi que el nivel caia FUERA del recorte y el aviso se
    quedaba sin requisito de idioma PARA SIEMPRE:
      - Indeed  (5191 chars): "C1" en la posicion 2292  -> fuera
      - Workday (7595 chars): "English and Spanish" en la 5940 -> fuera

    Es el mismo problema (y la misma solucion) que el del salario: por eso
    `salario.contexto_salario()` recorta el fragmento alrededor de la cifra.
    """

    def test_el_fragmento_incluye_el_nivel_que_esta_al_final(self):
        texto = (
            "Puesto de soporte. " + ("relleno " * 300)
            + "What you need to succeed: Excellent English skills "
            "(at least C1 for both spoken and written)."
        )
        ctx = idiomas.contexto_idioma(texto)
        self.assertIsNotNone(ctx)
        self.assertIn("C1", ctx)
        # El recorte de 2000 NO alcanza: el dato esta despues.
        self.assertNotIn("C1", texto[:2000])

    def test_sin_idioma_no_hay_contexto(self):
        self.assertIsNone(
            idiomas.contexto_idioma("Puesto de ventas. Downtown.")
        )

    def test_los_niveles_declarados_se_detectan(self):
        self.assertEqual(
            idiomas.niveles_declarados_en_texto("English at least C1"), {"C1"}
        )
        self.assertEqual(
            idiomas.niveles_declarados_en_texto("Español nativo"), {"nativo"}
        )
        self.assertEqual(
            idiomas.niveles_declarados_en_texto("English and Spanish"), set()
        )

    def test_el_contexto_trae_los_dos_idiomas(self):
        texto = "Ability to communicate effectively in English and Spanish."
        ctx = idiomas.contexto_idioma(texto)
        self.assertIn("English", ctx)
        self.assertIn("Spanish", ctx)

    def test_needs_secondary_no_re_extrae_un_idioma_real(self):
        self.assertFalse(iae.needs_secondary_enrichment({
            "skills": ["SQL"], "languages": {"ingles": "B2"},
            "employment_type": "Full-time",
            "salary_min": 1000000, "salary_raw": None,
            "description_raw": "Requiere English B2.",
        }))


class TestCiudadDevueltaPorLaIA(unittest.TestCase):
    """La IA tambien devuelve basura: una planta no es una ciudad."""

    class _Cliente(FakeIAClient):
        async def chat_json(self, messages, schema=None, temperature=0.0,
                            max_tokens=0):
            self.llamadas += 1
            system = messages[0]["content"]
            self.prompts_pedidos.append(system)
            if system == iae.LOCATION_PROMPT:
                return {"city": "Dry Plant", "region": "Cartago"}
            return dict(RESPUESTAS.get(system, {"ok": True}))

    def test_ciudad_basura_no_se_guarda(self):
        job = {
            "job_id": "L-1", "title": "Assoc Sewer",
            "company": "Edwards", "country": "CR",
            "location_raw": "Costa Rica-Cartago-Dry Plant",
            "work_mode": "onsite", "date_published": "2026-10-21",
            "description_raw": "Applies sewing skills in a production plant.",
        }
        cliente = self._Cliente()
        filled = asyncio.run(iae.enrich_job_fields(job, cliente))
        self.assertNotIn("city", filled)
        # La region si es una provincia real del catalogo
        self.assertEqual(filled.get("region"), "Cartago")

    def test_ciudad_valida_si_se_guarda(self):
        job = {
            "job_id": "L-2", "title": "Puesto",
            "company": "Edwards", "country": "CR",
            "location_raw": "Grecia, Costa Rica",
            "work_mode": "onsite", "date_published": "2026-10-21",
            "description_raw": "Descripcion del puesto.",
        }

        class _Cliente(FakeIAClient):
            async def chat_json(self, messages, schema=None, temperature=0.0,
                                max_tokens=0):
                self.llamadas += 1
                system = messages[0]["content"]
                self.prompts_pedidos.append(system)
                if system == iae.LOCATION_PROMPT:
                    return {"city": "Grecia", "region": "Alajuela"}
                return dict(RESPUESTAS.get(system, {"ok": True}))

        filled = asyncio.run(iae.enrich_job_fields(job, _Cliente()))
        self.assertEqual(filled.get("city"), "Grecia")
        self.assertEqual(filled.get("region"), "Alajuela")


class TestPaseCompleto(unittest.TestCase):
    """O7.3: orquestación compartida CLI/UI (ciclos críticos + pase completo)."""

    def setUp(self):
        # Nada de tocar la caché ni el archivo de estancados del usuario: cada
        # test usa un archivo temporal y un limpiador simulado.
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.estancados = str(Path(self._tmp.name) / "ia_estancados.json")
        entorno = patch.dict(os.environ, {"JOBPULSE_IA_ESTANCADOS": self.estancados})
        entorno.start()
        self.addCleanup(entorno.stop)
        self._limpiar = patch.object(caches, "limpiar_ia")
        self.mock_limpiar = self._limpiar.start()
        self.mock_limpiar.return_value = caches.ResultadoLimpieza(
            caches.CLAVE_IA, 0, 0
        )
        self.addCleanup(self._limpiar.stop)

    def _run(self, coro):
        return asyncio.run(coro)

    @staticmethod
    def _stats(**kw):
        base = {"total": 0, "enriched": 0, "failed": 0, "skipped": 0, "fields_filled": {}}
        base.update(kw)
        return base

    def test_ciclos_y_pase_completo(self):
        llamadas = []

        async def fake_run(limit=50, only_critical=True, db_path=None, **kw):
            llamadas.append(("crit" if only_critical else "full", limit))
            if only_critical:
                if len([c for c in llamadas if c[0] == "crit"]) == 1:
                    return {"stats": self._stats(total=10, enriched=4, skipped=6,
                                                fields_filled={"city": 4})}
                return {"stats": self._stats()}
            return {"stats": self._stats(total=5, enriched=2, skipped=3,
                                         fields_filled={"skills": 2})}

        eventos = []
        with patch.dict(os.environ, {}, clear=False), \
             patch.object(iae, "run_ia_enrichment", fake_run), \
             patch.object(iae, "get_ia_client", lambda: FakeIAClient()), \
             patch.object(iae, "verificar_servidor_ia", self._verificar_ok):
            os.environ.pop("IA_MAX_VACANTES", None)  # sin tope (opt-in)
            r = self._run(iae.pase_completo(on_event=eventos.append))
        self.assertEqual(len(r["ciclos"]), 2)  # 1 con trabajo + 1 vacío = stop
        self.assertEqual(r["completo"]["total"], 5)
        self.assertIn(("full", 2000), llamadas)
        self.assertIn(("crit", 500), llamadas)
        self.assertTrue(any("CR\u00cdTICO ciclo 1" in e for e in eventos))
        self.assertTrue(any("COMPLETO" in e for e in eventos))

    async def _verificar_ok(self, cliente):
        return None

    def test_solo_criticos_no_corre_pase_completo(self):
        llamadas = []

        async def fake_run(limit=50, only_critical=True, db_path=None, **kw):
            llamadas.append(("crit" if only_critical else "full", limit))
            if only_critical:
                return {"stats": self._stats()}
            raise AssertionError("el pase completo no debe correr con --solo-criticos")

        with patch.dict(os.environ, {}, clear=False), \
             patch.object(iae, "run_ia_enrichment", fake_run), \
             patch.object(iae, "get_ia_client", lambda: FakeIAClient()), \
             patch.object(iae, "verificar_servidor_ia", self._verificar_ok):
            os.environ.pop("IA_MAX_VACANTES", None)  # sin tope (opt-in)
            r = self._run(iae.pase_completo(solo_criticos=True))
        self.assertIsNone(r["completo"])
        self.assertEqual([c[0] for c in llamadas], ["crit"])

    def test_sin_configuracion_error_claro(self):
        with patch.object(iae, "get_ia_client", lambda: None):
            r = self._run(iae.pase_completo())
        self.assertIn("error", r)
        self.assertIn("no configurada", r["error"])

    def test_error_del_pase_se_propaga_con_lo_acumulado(self):
        async def fake_run(limit=50, only_critical=True, db_path=None, **kw):
            if len([1]) == 1 and only_critical:
                # primer ciclo ok, segundo ciclo revienta
                if not getattr(fake_run, "_ya", False):
                    fake_run._ya = True
                    return {"stats": self._stats(total=3, enriched=1)}
                fake_run._ya = True
                return {"error": "servidor cayo"}
            raise AssertionError("no debe llegar al completo")

        with patch.object(iae, "run_ia_enrichment", fake_run), \
             patch.object(iae, "get_ia_client", lambda: FakeIAClient()), \
             patch.object(iae, "verificar_servidor_ia", self._verificar_ok):
            r = self._run(iae.pase_completo())
        self.assertIn("error", r)
        self.assertIn("servidor cayo", r["error"])
        self.assertEqual(len(r.get("ciclos", [])), 1)

    def test_los_avisos_estancados_no_se_reintentan(self):
        """Ola 5 · 1: si un aviso ya se intentó y no rindió, no se reintenta.

        Sin esto, el ciclo 3 de la corrida local reintentó 433 avisos y
        llenó 0 (el modelo es determinista a temp 0.1).
        """
        exclusiones = []
        eventos = []

        async def fake_run(limit=50, only_critical=True, db_path=None, **kw):
            exclusiones.append(set(kw.get("exclude_ids") or set()))
            if only_critical:
                if len(exclusiones) == 1:
                    return {"stats": self._stats(total=10, enriched=4, failed=2,
                                                skipped=4),
                            "ids_estancados": ["A-1", "A-2"]}
                return {"stats": self._stats()}
            return {"stats": self._stats(total=3, enriched=1)}

        with patch.object(iae, "run_ia_enrichment", fake_run), \
             patch.object(iae, "get_ia_client", lambda: FakeIAClient()), \
             patch.object(iae, "verificar_servidor_ia", self._verificar_ok):
            r = self._run(iae.pase_completo(on_event=eventos.append))
        # El 2º ciclo y el pase completo excluyen los estancados.
        self.assertEqual(exclusiones[0], set())
        self.assertEqual(exclusiones[1], {"A-1", "A-2"})
        self.assertEqual(exclusiones[-1], {"A-1", "A-2"})
        self.assertTrue(any("estancados acumulados: 2" in e for e in eventos))

    def test_el_pase_reporta_el_consumo_real(self):
        """Ola 5 · 4: llamadas y tokens quedan guardados, no se pierden."""
        cliente = FakeIAClient()
        cliente.tokens_in = 1234
        cliente.tokens_out = 567

        async def fake_run(limit=50, only_critical=True, db_path=None, **kw):
            return {"stats": self._stats(total=1, enriched=1)}

        with patch.object(iae, "run_ia_enrichment", fake_run), \
             patch.object(iae, "get_ia_client", lambda: cliente), \
             patch.object(iae, "verificar_servidor_ia", self._verificar_ok):
            r = self._run(iae.pase_completo())
        self.assertEqual(r["uso"]["tokens_in"], 1234)
        self.assertEqual(r["uso"]["tokens_out"], 567)
        self.assertIn("llamadas", r["uso"])
        # El cliente del pase se cierra pase lo que pase.
        self.assertTrue(cliente.cerrado)

    def test_limpiar_cache_antes_de_la_corrida(self):
        async def fake_run(limit=50, only_critical=True, db_path=None, **kw):
            return {"stats": self._stats()}

        with patch.object(iae, "run_ia_enrichment", fake_run), \
             patch.object(iae, "get_ia_client", lambda: FakeIAClient()), \
             patch.object(iae, "verificar_servidor_ia", self._verificar_ok):
            r = self._run(iae.pase_completo(limpiar_cache=True))
        self.mock_limpiar.assert_called_once()
        self.assertEqual(r["cache_vaciada"], 0)

    def test_la_cache_se_conserva_por_defecto(self):
        async def fake_run(limit=50, only_critical=True, db_path=None, **kw):
            return {"stats": self._stats()}

        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("IA_LIMPIAR_CACHE", None)
            with patch.object(iae, "run_ia_enrichment", fake_run), \
                 patch.object(iae, "get_ia_client", lambda: FakeIAClient()), \
                 patch.object(iae, "verificar_servidor_ia", self._verificar_ok):
                self._run(iae.pase_completo())
        self.mock_limpiar.assert_not_called()

    def test_estancados_se_persisten_anclados_al_texto(self):
        async def fake_run(limit=50, only_critical=True, db_path=None, **kw):
            if only_critical:
                return {"stats": self._stats(total=2, skipped=2),
                        "ids_estancados": ["J-1", "J-2"],
                        "estancados_hashes": {"J-1": "h1", "J-2": "h2"}}
            return {"stats": self._stats()}

        with patch.object(iae, "run_ia_enrichment", fake_run), \
             patch.object(iae, "get_ia_client", lambda: FakeIAClient()), \
             patch.object(iae, "verificar_servidor_ia", self._verificar_ok):
            self._run(iae.pase_completo())
        datos = json.loads(Path(self.estancados).read_text(encoding="utf-8"))
        self.assertEqual(datos["avisos"], {"J-1": "h1", "J-2": "h2"})

        # La corrida siguiente los recibe como previos.
        previos = {}

        async def fake_run2(limit=50, only_critical=True, db_path=None, **kw):
            previos.update(kw.get("estancados_previos") or {})
            return {"stats": self._stats()}

        with patch.object(iae, "run_ia_enrichment", fake_run2), \
             patch.object(iae, "get_ia_client", lambda: FakeIAClient()), \
             patch.object(iae, "verificar_servidor_ia", self._verificar_ok):
            self._run(iae.pase_completo())
        self.assertEqual(previos, {"J-1": "h1", "J-2": "h2"})

    def test_un_aviso_enriquecido_sale_de_estancados(self):
        Path(self.estancados).write_text(
            json.dumps({
                "version": 1,
                "reglas": iae._huella_reglas(),
                "avisos": {"J-1": "h1", "J-2": "h2"},
            }),
            encoding="utf-8",
        )

        async def fake_run(limit=50, only_critical=True, db_path=None, **kw):
            if only_critical:
                return {"stats": self._stats(total=1, enriched=1),
                        "ids_enriquecidos": ["J-1"]}
            return {"stats": self._stats()}

        with patch.object(iae, "run_ia_enrichment", fake_run), \
             patch.object(iae, "get_ia_client", lambda: FakeIAClient()), \
             patch.object(iae, "verificar_servidor_ia", self._verificar_ok):
            self._run(iae.pase_completo())
        datos = json.loads(Path(self.estancados).read_text(encoding="utf-8"))
        self.assertEqual(datos["avisos"], {"J-2": "h2"})


class TestLimpiarCacheHabilitado(unittest.TestCase):
    """El interruptor de la caché: un valor explícito gana; si no, el .env."""

    def test_explicito_gana(self):
        self.assertTrue(iae.limpiar_cache_habilitado(True))
        self.assertFalse(iae.limpiar_cache_habilitado(False))

    def test_env(self):
        with patch.dict(os.environ, {"IA_LIMPIAR_CACHE": "1"}):
            self.assertTrue(iae.limpiar_cache_habilitado())
        with patch.dict(os.environ, {"IA_LIMPIAR_CACHE": "0"}):
            self.assertFalse(iae.limpiar_cache_habilitado())
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("IA_LIMPIAR_CACHE", None)
            self.assertFalse(iae.limpiar_cache_habilitado())


class TestWorkModePorPatrones(unittest.TestCase):
    """Modalidad declarada de forma literal: se resuelve sin llamar a la IA."""

    detectar = staticmethod(iae.work_mode_por_patrones)

    # ── Etiquetas #LI- (declaracion del reclutador) ───────────────
    def test_etiquetas_li_de_linkedin(self):
        casos = {
            "#LI-Onsite Required Skills:": "onsite",
            "#LI-ONSITE Required Skills:": "onsite",
            "# R POCR #LI-ONSITE Required Skills:": "onsite",
            "#RPOCRA #LI-Onsite Required Skills:": "onsite",
            "#LI-Hybrid - Why You Should Join Us": "hybrid",
            "#LI-Remote -": "remote",
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(self.detectar(texto), esperado)

    # ── Frases que describen la modalidad del PUESTO ─────────────
    def test_frases_de_modalidad_del_puesto(self):
        casos = {
            "Ability to work in a hybrid work environment.": "hybrid",
            "Hybrid work arrangement requiring on-site presence.": "hybrid",
            "This is a hybrid position based in Ultra Park II.": "hybrid",
            "Modelo híbrido. Beneficios: seguro médico.": "hybrid",
            "Esquema híbrido de trabajo.": "hybrid",
            "employees are required to work 100% onsite.": "onsite",
            "This role is 100% remote.": "remote",
            "Fully remote position.": "remote",
            "Trabajo totalmente remoto.": "remote",
            # ── Declaraciones medidas el 2026-12-05 (el E2B daba "unknown") ──
            # 8 avisos de Intel + 1 de LinkedIn.
            "This role follows our hybrid work model.": "hybrid",
            # Henkel: "Modelo de trabajo híbrido", no "modelo híbrido".
            "Modelo de trabajo híbrido con 3 días en oficina.": "hybrid",
            "Remote with occasional office attendance required.": "hybrid",
            "This role will require an on-site presence.": "onsite",
            "This job opportunity requires to be on site.": "onsite",
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(self.detectar(texto), esperado)

    # ── Lo que NO es modalidad: antes daba falsos positivos ──────
    def test_no_confunde_otros_usos_de_las_palabras(self):
        falsos = (
            "Access to an on-site fitness center.",
            "Familiarity with hybrid identity (Azure AD/Entra ID).",
            "Experience working in Agile, Waterfall, or hybrid project environments.",
            "Advanced RAG pipelines with hybrid search.",
            "Use dynamic presentation skills in onsite and/or virtual training.",
            "We offer a dynamic, hybrid-friendly culture.",
            "Over-the-Phone (OPI) and Video Remote Interpreter (VRI).",
            "Teletrabajo ocasional según necesidad del negocio.",
        )
        for texto in falsos:
            with self.subTest(texto=texto):
                self.assertIsNone(self.detectar(texto))

    # ── Casos REALES de la BD (detectados el 2026-10-31) ───────
    def test_marcas_reales_de_la_bd(self):
        casos = {
            # Etiqueta del reclutador en español.
            "#LI-Híbrido Primary Location San Jose, Costa Rica": "hybrid",
            # Campo "Working Conditions" de TD SYNNEX.
            "Working Conditions: Remote / Work-from-home.": "remote",
            "Working Conditions: Professional environment (Hybrid).": "hybrid",
            # Workday escribe "Hybrid Work : <regla>".
            "Hybrid Work : Candidates will be expected to work from the"
            " office at least 50% of the time.": "hybrid",
            # El puesto, no el servicio.
            "This is a remote role based out of Costa Rica.": "remote",
            # Oficina + algo de remoto = híbrido.
            "Zuora Costa Rica office (Heredia): Multiple office days with"
            " some remote flexibility.": "hybrid",
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(self.detectar(texto), esperado)

    # ── Lo que la regla NO debe resolver (conservador) ──────────
    def test_no_usa_boilerplate_de_la_empresa_ni_del_servicio(self):
        falsos = (
            # Beneficio de un puesto 100% remoto: NO es híbrido.
            "we currently offer a competitive pay structure and remote"
            " flexibility",
            # Puesto 100% presencial.
            "This role is based in our Costa Rica office in Heredia, with"
            " required office days every week.",
            # Campañas de marketing, no modalidad.
            "Experience managing both onsite (owned & operated) and offsite"
            " (programmatic, social) campaigns.",
            # "remoto" como característica del servicio.
            "Four weeks of paid training (on-site or remote) covering"
            " interpretation techniques.",
            "rather than informal or loosely managed remote roles",
            # Política general de la empresa (NO declara el puesto).
            "Por eso ofrecemos un modelo de trabajo flexible que combina el"
            " trabajo remoto con la colaboración presencial intencionada.",
            "Our Approach to Flexible Work With Flex Work, we're combining"
            " the best of both worlds: in-person time and remote.",
        )
        for texto in falsos:
            with self.subTest(texto=texto):
                self.assertIsNone(self.detectar(texto))

    def test_sin_texto_devuelve_none(self):
        self.assertIsNone(self.detectar(None, "", "   "))
        self.assertIsNone(self.detectar())

    def test_recorre_varios_textos_y_gana_el_primero(self):
        # La etiqueta suele estar en la descripcion, no en los requisitos.
        self.assertEqual(
            self.detectar("sin marca", "#LI-Hybrid"), "hybrid"
        )
        self.assertEqual(
            self.detectar("#LI-Onsite", "#LI-Hybrid"), "onsite"
        )

    # ── La etiqueta esta fuera del recorte de 2000 chars que ve la IA ──
    def test_lee_mas_alla_del_recorte_de_la_ia(self):
        relleno = "x" * 4000
        self.assertEqual(
            self.detectar(f"{relleno} #LI-Onsite Required Skills:"),
            "onsite",
        )


class TestWorkModeSinLlamarALaIA(unittest.TestCase):
    """``enrich_job_fields`` usa la regla y no gasta la llamada al modelo."""

    def test_no_consulta_el_modelo_si_hay_etiqueta(self):
        cliente = FakeIAClient()
        job = {
            "job_id": "P-1",
            "title": "Operario de Manufactura",
            "city": "Heredia",
            "region": "Heredia",
            "work_mode": "unknown",
            "date_published": "2026-10-20",
            "description_raw": "Descripcion larga. #LI-ONSITE Required Skills:",
        }
        filled = asyncio.run(iae.enrich_job_fields(job, cliente))
        self.assertEqual(filled.get("work_mode"), "onsite")
        # work_mode no se pidio al modelo: no hubo respuesta "onsite" del fake
        # que pudiera justificarlo (el fake tambien diria onsite), asi que se
        # comprueba contando llamadas: ninguna de modalidad.
        self.assertFalse(
            getattr(cliente, "prompts_pedidos", []).count(
                iae.WORK_MODE_PROMPT
            )
        )

    def test_si_no_hay_etiqueta_si_consulta_el_modelo(self):
        cliente = FakeIAClient()
        job = {
            "job_id": "P-2",
            "title": "Analista",
            "city": "Heredia",
            "region": "Heredia",
            "work_mode": "unknown",
            "date_published": "2026-10-20",
            "description_raw": "Buscamos una persona ordenada.",
        }
        filled = asyncio.run(iae.enrich_job_fields(job, cliente))
        self.assertEqual(filled.get("work_mode"), "onsite")


class TestNormalizacionEmpleo(unittest.TestCase):
    """El modelo devuelve el tipo de empleo con cuatro grafías distintas."""

    def test_variantes_del_modelo_acaban_en_la_forma_canonica(self):
        casos = {
            "Full-time": "Full-time",
            "Full time": "Full-time",
            "FullTime": "Full-time",
            "full time": "Full-time",
            "Tiempo completo": "Full-time",
            "Part time": "Part-time",
            "PartTime": "Part-time",
            "Medio tiempo": "Part-time",
            "Contractor": "Contract",
            "Freelance": "Contract",
            "Pasantía": "Internship",
            "Practicante": "Internship",
            "Temporal": "Temporary",
        }
        for valor, esperado in casos.items():
            with self.subTest(valor=valor):
                self.assertEqual(iae._normalizar_employment_type(valor), esperado)

    def test_relleno_y_desconocidos_no_se_guardan(self):
        for valor in (None, "", "  ", "—", "-", "Jornada mixta", "otro"):
            with self.subTest(valor=valor):
                self.assertIsNone(iae._normalizar_employment_type(valor))

    def test_enrich_job_fields_guarda_la_forma_canonica(self):
        class _Cliente(FakeIAClient):
            async def chat_json(self, messages, schema=None, temperature=0.0,
                                max_tokens=0):
                self.llamadas += 1
                system = messages[0]["content"]
                self.prompts_pedidos.append(system)
                if system == iae.EMPLOYMENT_PROMPT:
                    return {"employment_type": "Full Time"}
                return dict(RESPUESTAS.get(system, {"ok": True}))

        job = {
            "job_id": "E-1",
            "title": "Analista",
            "city": "Heredia",
            "region": "Heredia",
            "work_mode": "onsite",
            "date_published": "2026-10-20",
            "skills": ["SQL"],
            "languages": {"ingles": "B2"},
            "description_raw": "Buscamos una persona ordenada.",
        }
        filled = asyncio.run(iae.enrich_job_fields(job, _Cliente()))
        self.assertEqual(filled.get("employment_type"), "Full-time")


class TestFiltroDeIdiomas(unittest.TestCase):
    """El modelo confunde `languages` con lenguajes y con lugares."""

    def test_solo_pasa_lo_que_la_taxonomia_reconoce(self):
        limpios = iae._limpiar_languages({
            "English": "B2",
            "Spanish": "Native",
            "Python": "Advanced",
            "Java": "Intermediate",
            "HTML": "Advanced",
            "Grecia": "Native",
            "Costa Rica": "Native",
        })
        self.assertEqual(set(limpios), {"ingles", "espanol"})
        self.assertEqual(limpios["ingles"], "B2")

    def test_sin_idiomas_validos_devuelve_vacio(self):
        self.assertEqual(iae._limpiar_languages({"Python": "Advanced"}), {})
        self.assertEqual(iae._limpiar_languages(None), {})
        self.assertEqual(iae._limpiar_languages(["ingles"]), {})

    def test_enrich_job_fields_no_guarda_un_dict_vacio(self):
        class _Cliente(FakeIAClient):
            async def chat_json(self, messages, schema=None, temperature=0.0,
                                max_tokens=0):
                self.llamadas += 1
                system = messages[0]["content"]
                self.prompts_pedidos.append(system)
                if system == iae.LANGUAGES_PROMPT:
                    return {"languages": {"Python": "Advanced"}}
                return dict(RESPUESTAS.get(system, {"ok": True}))

        job = {
            "job_id": "L-9",
            "title": "Analista",
            "city": "Heredia",
            "region": "Heredia",
            "work_mode": "onsite",
            "date_published": "2026-10-20",
            "employment_type": "Full-time",
            "skills": ["SQL"],
            "description_raw": "Buscamos una persona ordenada.",
        }
        filled = asyncio.run(iae.enrich_job_fields(job, _Cliente()))
        self.assertNotIn("languages", filled)


class TestHuellaDeEstancados(unittest.TestCase):
    """P7: cambiar prompts, patrones o modelo invalida el archivo de estancados."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.ruta = Path(self._tmp.name) / "ia_estancados.json"

    def test_guardar_incluye_la_huella_y_cargar_la_acepta(self):
        iae._guardar_estancados(self.ruta, {"J-1": "h1"})
        datos = json.loads(self.ruta.read_text(encoding="utf-8"))
        self.assertEqual(datos["reglas"], iae._huella_reglas())
        self.assertEqual(iae._cargar_estancados(self.ruta), {"J-1": "h1"})

    def test_un_archivo_sin_huella_se_ignora(self):
        self.ruta.write_text(
            json.dumps({"version": 1, "avisos": {"J-1": "h1"}}),
            encoding="utf-8",
        )
        self.assertEqual(iae._cargar_estancados(self.ruta), {})

    def test_una_huella_distinta_se_ignora(self):
        self.ruta.write_text(
            json.dumps({
                "version": 1,
                "reglas": "otra-regla",
                "avisos": {"J-1": "h1"},
            }),
            encoding="utf-8",
        )
        self.assertEqual(iae._cargar_estancados(self.ruta), {})

    def test_cambiar_el_modelo_cambia_la_huella(self):
        with patch.dict(os.environ, {"IA_MODEL": "modelo-a"}):
            antes = iae._huella_reglas()
        with patch.dict(os.environ, {"IA_MODEL": "modelo-b"}):
            despues = iae._huella_reglas()
        self.assertNotEqual(antes, despues)

    def test_cambiar_un_patron_cambia_la_huella(self):
        antes = iae._huella_reglas()
        with patch.object(
            iae, "_PATRONES_WORK_MODE",
            iae._PATRONES_WORK_MODE + (("remote", re.compile(r"nuevo-patron")),),
        ):
            despues = iae._huella_reglas()
        self.assertNotEqual(antes, despues)


if __name__ == "__main__":
    unittest.main()
