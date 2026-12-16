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


class FetcherQueFallaYLuegoResponde:
    """Fetcher falso: falla las primeras N llamadas y luego devuelve la oferta."""

    def __init__(self, fallas=1, error=None):
        self.fallas = fallas
        self.error = error or RuntimeError("boom")
        self.llamadas: list[str] = []

    def fetch(self, site, **_kwargs):
        self.llamadas.append(site["site_id"])
        if len(self.llamadas) <= self.fallas:
            raise self.error
        return [_oferta("REQ-1")]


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

    # -- 2026-12-14: navegador que muere + pasada de recuperacion ----------
    def _registrar_navegador(self, cuantos: int = 1) -> list[str]:
        self.repository.register_platform("indeed", "Indeed", "browser")
        ids = []
        for n in range(1, cuantos + 1):
            site_id = "indeed-cr" if n == 1 else f"indeed-cr-{n}"
            self.repository.register_site(
                site_id, "indeed", f"Indeed CR {n}",
                f"https://cr{n}.indeed.test",
            )
            ids.append(site_id)
        return ids

    def test_reconecta_brave_si_murio_entre_sitios(self):
        """Si el CDP ya no responde, se reabre antes del siguiente sitio."""
        ids = self._registrar_navegador(2)
        managers = [unittest.mock.MagicMock(), unittest.mock.MagicMock()]
        with unittest.mock.patch(
            "jobpulse_v15.browser_manager.cdp_vivo",
            side_effect=[False, False, True, True],
        ), unittest.mock.patch(
            "jobpulse_v15.browser_manager.asegurar_brave",
            side_effect=managers,
        ) as asegurar:
            resumen, _fetcher = self._barrer(ids)

        # Inicio + sitio 1 se abren; el sitio 2 ya lo encuentra vivo.
        self.assertEqual(asegurar.call_count, 2)
        self.assertEqual(len(resumen.resultados), 2)
        self.assertEqual(resumen.sitios_ok, 2)
        # Solo se cierra el ultimo que esta corrida abrio.
        managers[-1].stop_brave_sync.assert_called_once()
        managers[0].stop_brave_sync.assert_not_called()

    def test_no_toca_el_brave_ajeno(self):
        """O7.2: si el CDP ya estaba vivo, no se abre ni se cierra nada."""
        ids = self._registrar_navegador(1)
        with unittest.mock.patch(
            "jobpulse_v15.browser_manager.cdp_vivo", return_value=True
        ), unittest.mock.patch(
            "jobpulse_v15.browser_manager.asegurar_brave"
        ) as asegurar:
            self._barrer(ids)
        asegurar.assert_not_called()

    def test_reintenta_una_vez_si_el_error_es_la_muerte_del_navegador(self):
        """Medido 2026-12-12: `indeed-cr` perdio el barrido por un Brave muerto."""
        ids = self._registrar_navegador(1)
        fetcher = FetcherQueFallaYLuegoResponde(
            fallas=1,
            error=RuntimeError(
                "BrowserType.connect_over_cdp: connect ECONNREFUSED ::1:9222"),
        )
        with unittest.mock.patch(
            "jobpulse_v15.browser_manager.cdp_vivo", return_value=False
        ), unittest.mock.patch(
            "jobpulse_v15.browser_manager.asegurar_brave"
        ) as asegurar:
            resumen, _fetcher = self._barrer(ids, fetcher=fetcher)

        self.assertEqual(len(fetcher.llamadas), 2)
        self.assertEqual(resumen.resultados[0].estado, scraper.ESTADO_OK)
        self.assertEqual(resumen.jobs_new, 1)
        # Inicio + antes del sitio + reintento.
        self.assertEqual(asegurar.call_count, 3)

    def test_el_reintento_por_navegador_es_uno_solo(self):
        ids = self._registrar_navegador(1)
        fetcher = FetcherFalso(error=RuntimeError("Target closed"))
        with unittest.mock.patch(
            "jobpulse_v15.browser_manager.cdp_vivo", return_value=True
        ):
            resumen, _fetcher = self._barrer(ids, fetcher=fetcher)
        self.assertEqual(len(fetcher.llamadas), 2)
        self.assertEqual(resumen.resultados[0].estado, scraper.ESTADO_ERROR)

    def test_un_error_que_no_es_del_navegador_no_se_reintenta(self):
        ids = self._registrar_navegador(1)
        fetcher = FetcherFalso(error=RuntimeError("boom"))
        with unittest.mock.patch(
            "jobpulse_v15.browser_manager.cdp_vivo", return_value=True
        ):
            resumen, _fetcher = self._barrer(ids, fetcher=fetcher)
        self.assertEqual(len(fetcher.llamadas), 1)
        self.assertEqual(resumen.resultados[0].estado, scraper.ESTADO_ERROR)

    def test_la_pasada_de_recuperacion_reintenta_los_sitios_en_error(self):
        fetcher = FetcherQueFallaYLuegoResponde(fallas=1)
        with unittest.mock.patch.object(scraper.time, "sleep") as dormir:
            resumen, _fetcher = self._barrer(
                ["intel-cr"], fetcher=fetcher, espera_recuperacion=0.01)

        self.assertEqual(len(fetcher.llamadas), 2)
        self.assertEqual(len(resumen.resultados), 1)
        self.assertEqual(resumen.resultados[0].estado, scraper.ESTADO_OK)
        self.assertEqual(resumen.errores, 0)
        self.assertEqual(resumen.jobs_new, 1)
        # La espera se hace en tramos: un solo tramo de 0.01 s.
        self.assertEqual(dormir.call_args.args[0], 0.01)

    def test_la_recuperacion_respeta_should_stop_durante_la_espera(self):
        llamadas = {"n": 0}

        def should_stop() -> bool:
            llamadas["n"] += 1
            return llamadas["n"] > 1  # el barrido corre; la espera se cancela

        fetcher = FetcherFalso(error=RuntimeError("boom"))
        resumen, _fetcher = self._barrer(
            ["intel-cr"], fetcher=fetcher,
            espera_recuperacion=600, should_stop=should_stop)

        self.assertTrue(resumen.cancelado)
        self.assertEqual(len(fetcher.llamadas), 1)

    def test_la_recuperacion_abandona_la_plataforma_al_primer_429(self):
        """Tras la espera, un 429 nuevo significa que la IP sigue castigada."""
        ids = self._registrar_workdays(2)
        fetcher = FetcherPorSitio(set(ids))
        with unittest.mock.patch.object(scraper.time, "sleep"):
            resumen, _fetcher = self._barrer(
                ids, fetcher=fetcher, espera_recuperacion=0.01)

        # 2 del barrido + 1 solo reintento (el segundo sitio ya no se golpea).
        self.assertEqual(fetcher.llamadas, ["intel-cr", "intel-cr-2", "intel-cr"])
        self.assertEqual(resumen.errores, 2)
        self.assertEqual(len(resumen.resultados), 2)

    def test_workday_no_pide_el_detalle_de_un_aviso_conocido_reciente(self):
        self.repository.save_job(
            {"job_id": "intel-cr:REQ-1", "title": "Puesto conocido"},
            site_id="intel-cr", source_job_id="REQ-1",
        )
        _resumen, fetcher = self._barrer(["intel-cr"])
        self.assertIn("REQ-1", fetcher.llamadas[0]["detalles_omitidos"])

    def test_la_ventana_de_detalle_conocido_es_configurable(self):
        self.repository.save_job(
            {"job_id": "intel-cr:REQ-1", "title": "Puesto conocido"},
            site_id="intel-cr", source_job_id="REQ-1",
        )
        with self.database.connection() as connection:
            connection.execute(
                "UPDATE source_job_memory SET last_seen_at = '2020-01-01 00:00:00'"
            )
        _resumen, fetcher = self._barrer(
            ["intel-cr"], dias_detalle_conocido=7)
        self.assertEqual(
            set(fetcher.llamadas[0]["detalles_omitidos"]), set())
        _resumen, fetcher = self._barrer(
            ["intel-cr"], dias_detalle_conocido=4000)
        self.assertIn("REQ-1", fetcher.llamadas[0]["detalles_omitidos"])

    def test_una_ventana_cero_pide_el_detalle_de_todos(self):
        """0 desactiva la omision (revision manual a fondo)."""
        self.repository.save_job(
            {"job_id": "intel-cr:REQ-1", "title": "Puesto conocido"},
            site_id="intel-cr", source_job_id="REQ-1",
        )
        _resumen, fetcher = self._barrer(
            ["intel-cr"], dias_detalle_conocido=0)
        self.assertEqual(
            set(fetcher.llamadas[0]["detalles_omitidos"]), set())

    # -- 2026-12-16: tope de detalles de refresco por sitio -----------------
    def _vencer(self, site_id: str, cuantos: int) -> None:
        """Deja `cuantos` avisos del sitio con el detalle VENCIDO (2020)."""
        for n in range(1, cuantos + 1):
            self.repository.save_job(
                {"job_id": f"{site_id}:REQ-{n}", "title": f"Puesto {n}"},
                site_id=site_id, source_job_id=f"REQ-{n}",
            )
        with self.database.connection() as connection:
            for n in range(1, cuantos + 1):
                connection.execute(
                    "UPDATE source_job_memory SET last_seen_at = ? "
                    "WHERE site_id = ? AND source_job_id = ?",
                    (f"2020-01-{n:02d} 00:00:00", site_id, f"REQ-{n}"),
                )

    def test_el_tope_de_detalles_refresca_solo_los_mas_viejos(self):
        """Regresion 2026-12-16: el lote sincronizado del 12-12 (172 detalles
        en un dia, que bloqueo la IP) no se pide de golpe: se refrescan los
        `MAX_DETALLES_POR_BARRIDO` vencidos mas viejos y el resto queda para
        el siguiente barrido (como oferta minima, sin pisar el texto)."""
        self._vencer("intel-cr", 7)
        _resumen, fetcher = self._barrer(["intel-cr"])

        self.assertEqual(scraper.MAX_DETALLES_POR_BARRIDO, 5)
        self.assertEqual(
            set(fetcher.llamadas[0]["detalles_omitidos"]),
            {"REQ-6", "REQ-7"},  # los 5 mas viejos (REQ-1..5) si se piden
        )

    def test_el_tope_de_detalles_no_corta_cuando_no_se_excede(self):
        """Con vencidos <= tope no se omite nada (sitios pequenos: sin cambio)."""
        self._vencer("intel-cr", scraper.MAX_DETALLES_POR_BARRIDO)
        _resumen, fetcher = self._barrer(["intel-cr"])
        self.assertEqual(
            set(fetcher.llamadas[0]["detalles_omitidos"]), set())

    def test_el_tope_de_detalles_se_puede_desactivar_por_sitio(self):
        """`site_config["max_detalles_por_barrido"] = 0` = sin tope."""
        self.repository.register_site(
            "intel-cr-libre", "workday", "Intel Libre",
            "https://libre.example.test", company_name="Intel", country="CR",
            site_config={"max_detalles_por_barrido": 0},
        )
        self._vencer("intel-cr-libre", 7)
        _resumen, fetcher = self._barrer(["intel-cr-libre"])
        self.assertEqual(
            set(fetcher.llamadas[0]["detalles_omitidos"]), set())

    def test_las_plataformas_de_navegador_no_se_separan(self):
        from jobpulse_v15.browser_manager import (
            PLATAFORMAS_NAVEGADOR as reales,
        )
        self.assertEqual(scraper.PLATAFORMAS_NAVEGADOR, reales)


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
