"""Tests del fetcher de Indeed (sin red): deteccion del muro de login.

Regresion 2026-11-27: ``_muro_login`` es ``async`` y el llamador lo usaba SIN
``await``; la condicion era siempre verdadera (un coroutine es truthy) y el
fetcher reportaba «muro de login detectado» SIEMPRE, sin raspar nada.
"""
import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15.indeed import IndeedFetcher


class _PaginaFalsa:
    def __init__(self, titulo: str = "", cuerpo: str = "") -> None:
        self._titulo = titulo
        self._cuerpo = cuerpo

    async def title(self) -> str:
        return self._titulo

    async def inner_text(self, selector: str) -> str:
        return self._cuerpo


class _PaginaRota:
    async def title(self) -> str:
        raise RuntimeError("page closed")

    async def inner_text(self, selector: str) -> str:
        raise RuntimeError("page closed")


class TestMuroLogin(unittest.TestCase):
    def setUp(self) -> None:
        self.fetcher = IndeedFetcher()

    def _muro(self, pagina) -> bool:
        return asyncio.run(self.fetcher._muro_login(pagina))

    def test_es_una_coroutine(self):
        """El contrato: el llamador DEBE hacer ``await``."""
        self.assertTrue(asyncio.iscoroutinefunction(self.fetcher._muro_login))

    def test_detecta_el_muro_por_titulo(self):
        self.assertTrue(self._muro(_PaginaFalsa("Sign in | Indeed")))

    def test_detecta_el_muro_por_cuerpo(self):
        self.assertTrue(
            self._muro(_PaginaFalsa("Indeed", "Sign in to see this job"))
        )

    def test_resultados_normales_no_son_muro(self):
        self.assertFalse(
            self._muro(_PaginaFalsa("Soporte Técnico | Indeed", "10 empleos"))
        )

    def test_una_pagina_rota_no_es_muro(self):
        self.assertFalse(self._muro(_PaginaRota()))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
