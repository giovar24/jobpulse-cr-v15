# -*- coding: utf-8 -*-
"""Tests del barrido de scraping (dominio, SIN Tk).

`scraper.ejecutar_barrido` es lo que permite lanzar un barrido desde la UI:
se prueba con un fetcher FALSO (nada de red) y una BD temporal.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15 import scraper
from jobpulse_v15.db import Database
from jobpulse_v15.repository import Repository


class FetcherFalso:
    """Fetcher de mentira: devuelve ofertas fijas y registra lo que le pidieron."""

    def __init__(self, ofertas=None, error=None):
        self.ofertas = list(ofertas or [])
        self.error = error
        self.llamadas: list[dict] = []

    def fetch(self, site, **kwargs):
        self.llamadas.append({"site": dict(site), **kwargs})
        if self.error is not None:
            raise self.error
        return list(self.ofertas)


class FetcherPorSitio:
    """Fetcher falso que castiga con 429 solo los site_id indicados.

    Sirve para el cortacircuitos: la plataforma castigada es la de esos sitios
    y el resto de plataformas responde normal.
    """

    def __init__(self, castigados):
        self.castigados = set(castigados)
        self.llamadas: list[str] = []

    def fetch(self, site, **_kwargs):
        site_id = site["site_id"]
        self.llamadas.append(site_id)
        if site_id in self.castigados:
            raise RuntimeError(
                f"Workday devolvio HTTP 429 para https://{site_id}.test/jobs."
            )
        return []


def _oferta(source_job_id: str, titulo: str = "Puesto de prueba") -> dict:
    return {
        "source_job_id": source_job_id,
        "source_url": f"https://ejemplo.test/{source_job_id}",
        "job": {"title": titulo, "company": "Empresa Test", "country": "CR"},
        "raw_payload": {},
    }


class TestEjecutarBarrido(unittest.TestCase):
    """El barrido ingiere, respeta lo pausado y no se cae por un error."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.ruta_db = Path(self.temp_dir.name) / "barrido.db"
        self.database = Database(self.ruta_db)
        self.database.initialize()
        self.repository = Repository(self.database)
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_platform("greenhouse", "Greenhouse", "api")
        self.repository.register_site(
            "intel-cr", "workday", "Intel Careers CR",
            "https://intel.example.test", company_name="Intel", country="CR",
            run_groups=("directos",), site_config={"pages": 5},
        )
        self.repository.register_site(
            "acme-cr", "greenhouse", "Acme CR",
            "https://acme.example.test", company_name="Acme", country="CR",
            run_groups=("cr-gov",),
        )
        self.repository.set_site_enabled("acme-cr", False)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _barrer(self, ids, fetcher=None, **kwargs):
        fetcher = fetcher or FetcherFalso([_oferta("REQ-1")])
        # Pausa 0: la pausa entre sitios de la misma plataforma es de
        # produccion (evita el 429 de Workday); en tests no debe dormir.
        kwargs.setdefault("pausa_entre_sitios", 0)
        with unittest.mock.patch.object(scraper, "instanciar_fetcher",
                                        return_value=fetcher):
            return scraper.ejecutar_barrido(
                ids, database_path=self.ruta_db, **kwargs), fetcher

    def test_ingerta_las_ofertas_y_cuenta_el_resumen(self):
        resumen, fetcher = self._barrer(["intel-cr"])
        self.assertEqual(len(resumen.resultados), 1)
        resultado = resumen.resultados[0]
        self.assertEqual(resultado.estado, scraper.ESTADO_OK)
        self.assertEqual(resultado.jobs_found, 1)
        self.assertEqual(resultado.jobs_new, 1)
        self.assertEqual(resumen.jobs_new, 1)
        self.assertEqual(resumen.errores, 0)
        # La oferta quedó en la BD.
        self.assertIsNotNone(self.repository.get_job("intel-cr:REQ-1"))

    def test_los_sitios_pausados_no_entran(self):
        resumen, fetcher = self._barrer(["acme-cr"])
        self.assertEqual(resumen.resultados[0].estado, scraper.ESTADO_PAUSADO)
        self.assertEqual(fetcher.llamadas, [])

    def test_un_error_no_tumba_la_corrida(self):
        resumen, _ = self._barrer(["intel-cr"],
                                  fetcher=FetcherFalso(error=RuntimeError("boom")))
        self.assertEqual(resumen.resultados[0].estado, scraper.ESTADO_ERROR)
        self.assertIn("boom", resumen.resultados[0].mensaje)
        self.assertEqual(resumen.errores, 1)

    def test_usa_las_paginas_del_site_config(self):
        _resumen, fetcher = self._barrer(["intel-cr"])
        self.assertEqual(fetcher.llamadas[0]["pages"], 5)

    def test_pasa_las_ofertas_descartadas_a_mano(self):
        """Lo que el usuario descartó no se vuelve a ofrecer."""
        _resumen, _fetcher = self._barrer(["intel-cr"])
        self.repository.set_user_job_state("intel-cr:REQ-1", "reviewed",
                                           skip_automatic=True)
        _resumen, fetcher = self._barrer(["intel-cr"])
        omitidos = fetcher.llamadas[0]["skip_source_job_ids"]
        self.assertIn("REQ-1", omitidos)

    def test_sitio_inexistente_y_plataforma_sin_fetcher(self):
        resumen, _ = self._barrer(["no-existe"])
        self.assertEqual(resumen.resultados[0].estado, scraper.ESTADO_NO_EXISTE)

    def test_cancela_despues_del_sitio_en_curso(self):
        """La cancelación corta DESPUÉS del sitio en curso (no a medias)."""
        llamadas = {"n": 0}

        def should_stop() -> bool:
            llamadas["n"] += 1
            return llamadas["n"] > 1  # el primer sitio sí se barre

        resumen, _ = self._barrer(["intel-cr", "intel-cr"], should_stop=should_stop)
        self.assertTrue(resumen.cancelado)
        self.assertEqual(len(resumen.resultados), 1)

    def test_el_progreso_avisa_de_cada_sitio(self):
        eventos: list[scraper.Progreso] = []
        self._barrer(["intel-cr"], on_progress=eventos.append)
        etapas = [e.etapa for e in eventos]
        self.assertIn("inicio", etapas)
        self.assertIn("fin", etapas)

    def test_pausa_entre_sitios_de_la_misma_plataforma(self):
        """Regresion 2026-12-01: encadenar tenants de Workday dispara su 429.

        La pausa va SOLO entre sitios seguidos de la misma plataforma (la que
        comparte el mismo limitador de peticiones).
        """
        self.repository.register_site(
            "intel-cr-2", "workday", "Intel Careers CR 2",
            "https://intel2.example.test", company_name="Intel", country="CR",
        )
        with unittest.mock.patch.object(scraper.time, "sleep") as dormir:
            self._barrer(["intel-cr", "intel-cr-2"], pausa_entre_sitios=1.5)
        self.assertEqual(dormir.call_count, 1)
        self.assertEqual(dormir.call_args.args[0], 1.5)

    def test_sin_pausa_entre_plataformas_distintas(self):
        """Cada plataforma tiene su propio limitador: no hay que esperar."""
        with unittest.mock.patch.object(scraper.time, "sleep") as dormir:
            self._barrer(["intel-cr", "acme-cr"], pausa_entre_sitios=1.5)
        dormir.assert_not_called()

    def _registrar_workdays(self, cuantos: int) -> list[str]:
        ids = ["intel-cr"]
        for n in range(2, cuantos + 1):
            site_id = f"intel-cr-{n}"
            self.repository.register_site(
                site_id, "workday", f"Intel Careers CR {n}",
                f"https://intel{n}.example.test",
                company_name="Intel", country="CR",
            )
            ids.append(site_id)
        return ids

    def test_cortacircuitos_aplaza_la_plataforma_castigada(self):
        """Regresion 2026-12-11: el 429 castiga la IP, no el tenant.

        Si Workday encadena 429, el barrido NO sigue golpeandolo: aplaza lo
        que falta al final, prueba las otras plataformas y luego retoma.
        """
        ids = self._registrar_workdays(4)
        self.repository.set_site_enabled("acme-cr", True)
        ids.append("acme-cr")
        fetcher = FetcherPorSitio(set(ids) - {"acme-cr"})
        resumen, _ = self._barrer(
            ids, fetcher=fetcher, cortacircuitos_429=2)
        # 2 fallos -> rota ANTES de seguir; greenhouse corre mientras tanto.
        self.assertEqual(
            fetcher.llamadas,
            ["intel-cr", "intel-cr-2", "acme-cr", "intel-cr-3", "intel-cr-4"],
        )
        self.assertEqual(resumen.aplazadas, ["workday"])
        self.assertEqual(resumen.omitidos_429, 0)

    def test_cortacircuitos_omite_lo_que_queda_si_sigue_castigada(self):
        """Tras el aplazamiento se retoma una sola vez; si sigue en 429, los
        sitios restantes se OMITEN sin golpear la IP otra vez."""
        ids = self._registrar_workdays(5)
        fetcher = FetcherPorSitio(set(ids))
        resumen, _ = self._barrer(
            ids, fetcher=fetcher, cortacircuitos_429=2)
        # El ultimo sitio nunca se pide: ya se sabe que la IP esta castigada.
        self.assertEqual(fetcher.llamadas, ids[:4])
        self.assertEqual(resumen.omitidos_429, 1)
        self.assertEqual(
            resumen.resultados[-1].estado, scraper.ESTADO_OMITIDO_429)
        self.assertEqual(resumen.errores, 4)

    def test_un_error_que_no_es_429_no_dispara_el_cortacircuitos(self):
        ids = self._registrar_workdays(4)
        fetcher = FetcherFalso(error=RuntimeError("boom"))
        resumen, _ = self._barrer(
            ids, fetcher=fetcher, cortacircuitos_429=2)
        self.assertEqual(resumen.aplazadas, [])
        self.assertEqual(len(resumen.resultados), len(ids))
        self.assertEqual(len(fetcher.llamadas), len(ids))

    def test_cortacircuitos_en_cero_no_reordena(self):
        ids = self._registrar_workdays(4)
        fetcher = FetcherPorSitio(set(ids))
        resumen, _ = self._barrer(
            ids, fetcher=fetcher, cortacircuitos_429=0)
        self.assertEqual(fetcher.llamadas, ids)
        self.assertEqual(resumen.omitidos_429, 0)


class TestHelpers(unittest.TestCase):
    """Ayudantes puros del módulo de barrido."""

    def test_instanciar_fetcher_desconocido_devuelve_none(self):
        self.assertIsNone(scraper.instanciar_fetcher("plataforma-fantasma"))

    def test_plataforma_de_sitio_usa_el_adapter_como_respaldo(self):
        sitio = {"platform_id": "", "site_config": {"adapter": "workday"}}
        self.assertEqual(scraper.plataforma_de_sitio(sitio), "workday")
        sitio = {"platform_id": "greenhouse", "site_config": {}}
        self.assertEqual(scraper.plataforma_de_sitio(sitio), "greenhouse")

    def test_todos_los_fetchers_aceptan_skip_source_job_ids(self):
        """El dispatcher pasa los descartados: TODOS deben aceptarlos."""
        import importlib
        import inspect

        for platform_id in scraper.FETCHERS:
            with self.subTest(plataforma=platform_id):
                modulo, _, clase = scraper.FETCHERS[platform_id].partition(":")
                mod = importlib.import_module(modulo)
                firma = inspect.signature(getattr(mod, clase).fetch)
                self.assertIn("skip_source_job_ids", firma.parameters)


if __name__ == "__main__":
    unittest.main()
