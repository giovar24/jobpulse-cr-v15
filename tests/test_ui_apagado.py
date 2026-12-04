# -*- coding: utf-8 -*-
"""Tests del apagado remoto de la UI v2 (`jobpulse_v15.ui_apagado`).

No abren la UI: verifican la seña (escribir/leer/aviso/borrar), la
deteccion de proceso vivo y los caminos de error del comando `ui stop`.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15 import ui_apagado


class TestSena(unittest.TestCase):
    """La seña: un archivo JSON con el PID de la UI."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name) / "ui.pid"
        # PID propio: siempre existe mientras corra el test.
        self.mi_pid = os.getpid()

    def tearDown(self):
        self.tmp.cleanup()

    def test_escribir_y_leer(self):
        ui_apagado.escribir_sena(pid=self.mi_pid, bd="data/x.db", base=self.base)
        sena = ui_apagado.leer_sena(self.base)
        self.assertIsNotNone(sena)
        self.assertEqual(sena.pid, self.mi_pid)
        self.assertEqual(sena.bd, "data/x.db")
        self.assertFalse(sena.parar)
        self.assertTrue(sena.inicio)

    def test_borrar_es_idempotente(self):
        ui_apagado.escribir_sena(pid=self.mi_pid, base=self.base)
        ui_apagado.borrar_sena(self.base)
        self.assertIsNone(ui_apagado.leer_sena(self.base))
        # Segunda vez: no debe explodes.
        ui_apagado.borrar_sena(self.base)

    def test_sin_sena_devuelve_none(self):
        self.assertIsNone(ui_apagado.leer_sena(self.base))

    def test_sena_corrupta_devuelve_none(self):
        self.base.write_text("esto no es json", encoding="utf-8")
        self.assertIsNone(ui_apagado.leer_sena(self.base))

    def test_sena_con_bom(self):
        """PowerShell 5.1 escribe UTF-8 con BOM: la seña debe leerse igual."""
        self.base.write_text(
            json.dumps({"pid": self.mi_pid}), encoding="utf-8-sig"
        )
        sena = ui_apagado.leer_sena(self.base)
        self.assertIsNotNone(sena)
        self.assertEqual(sena.pid, self.mi_pid)

    def test_sena_con_pid_invalido(self):
        self.base.write_text(json.dumps({"pid": "abc"}), encoding="utf-8")
        self.assertIsNone(ui_apagado.leer_sena(self.base))

    def test_sena_con_pid_cero(self):
        self.base.write_text(json.dumps({"pid": 0}), encoding="utf-8")
        self.assertIsNone(ui_apagado.leer_sena(self.base))

    def test_marcar_aviso_cierre(self):
        ui_apagado.escribir_sena(pid=self.mi_pid, base=self.base)
        self.assertFalse(ui_apagado.leer_sena(self.base).parar)
        self.assertTrue(ui_apagado.marcar_aviso_cierre(self.base))
        sena = ui_apagado.leer_sena(self.base)
        self.assertTrue(sena.parar)
        # El aviso no debe romper el PID (la UI lo necesita para cerrarse).
        self.assertEqual(sena.pid, self.mi_pid)

    def test_marcar_aviso_sin_sena(self):
        self.assertFalse(ui_apagado.marcar_aviso_cierre(self.base))

    def test_no_deja_archivo_temporal(self):
        ui_apagado.escribir_sena(pid=self.mi_pid, base=self.base)
        ui_apagado.marcar_aviso_cierre(self.base)
        temporales = list(self.base.parent.glob("*.tmp"))
        self.assertEqual(temporales, [])


class TestProcesoVivo(unittest.TestCase):
    """Deteccion de proceso: nunca debe dar un falso positivo."""

    def test_propio_proceso_vivo(self):
        self.assertTrue(ui_apagado.proceso_vivo(os.getpid()))

    def test_pid_imposible(self):
        self.assertFalse(ui_apagado.proceso_vivo(0))
        self.assertFalse(ui_apagado.proceso_vivo(-1))

    def test_pid_inexistente(self):
        # Un PID enorme y valido, pero que no existe.
        self.assertFalse(ui_apagado.proceso_vivo(999999))


class TestDetenerUI(unittest.TestCase):
    """El comando `ui stop`: nunca debe matear un proceso ajeno."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name) / "ui.pid"

    def tearDown(self):
        self.tmp.cleanup()

    def test_sin_sena(self):
        ok, mensaje = ui_apagado.detener_ui(self.base)
        self.assertFalse(ok)
        self.assertIn("no está corriendo", mensaje)

    def test_sena_con_pid_muerto(self):
        self.base.write_text(
            json.dumps({"pid": 999999, "inicio": "2026-01-01 00:00:00"}),
            encoding="utf-8",
        )
        ok, mensaje = ui_apagado.detener_ui(self.base)
        self.assertFalse(ok)
        self.assertIn("ya no existe", mensaje)
        # La seña vieja se limpia.
        self.assertFalse(self.base.exists())

    def test_sena_con_pid_no_python(self):
        """Un PID reciclado que no es Python: no se toca, solo se limpia."""
        # El PID 4 (System) existe en Windows y no es Python.
        if os.name != "nt":
            self.skipTest("solo aplica a Windows")
        self.base.write_text(json.dumps({"pid": 4}), encoding="utf-8")
        ok, mensaje = ui_apagado.detener_ui(self.base)
        self.assertFalse(ok)
        self.assertIn("no es un proceso Python", mensaje)
        self.assertFalse(self.base.exists())

    def test_sin_psutil_usa_el_fallback_de_windows(self):
        """Sin psutil, en Windows se usa ctypes (no se toca nada a ciegas)."""
        if os.name != "nt":
            self.skipTest("solo aplica a Windows")
        real = sys.modules.get("psutil")
        sys.modules["psutil"] = None  # fuerza ImportError
        try:
            # El fallback por ctypes SI reconoce un proceso Python.
            self.assertTrue(ui_apagado._es_nuestro_proceso(os.getpid()))
            # Pero NO reconoce un proceso ajeno.
            self.assertFalse(ui_apagado._es_nuestro_proceso(4))
        finally:
            if real is not None:
                sys.modules["psutil"] = real
            else:
                sys.modules.pop("psutil", None)

    def test_nombre_proceso_windows(self):
        if os.name != "nt":
            self.skipTest("solo aplica a Windows")
        nombre = ui_apagado._nombre_proceso_windows(os.getpid())
        self.assertIsNotNone(nombre)
        self.assertTrue(nombre.lower().startswith("python"))


class TestCLI(unittest.TestCase):
    """El comando de la CLI se registr�� y responde."""

    def test_comando_ui_registrado(self):
        from jobpulse_v15 import cli

        # El parser se construye dentro de main(); se comprueba el texto del
        # comando en el codigo para no abrir la base en el test.
        import inspect

        fuente = inspect.getsource(cli.main)
        self.assertIn('"ui"', fuente)
        self.assertIn("ui_stop", fuente)

    def test_cmd_ui_stop_sin_ui(self):
        from jobpulse_v15 import cli

        class Args:
            ui_command = "stop"
            timeout = 1.0

        # Sin sena real: devuelve (False, mensaje) sin tocar nada.
        with tempfile.TemporaryDirectory() as tmp:
            original = ui_apagado.ruta_sena
            try:
                ui_apagado.ruta_sena = lambda base=None: Path(tmp) / "ui.pid"
                ok, mensaje = ui_apagado.detener_ui(timeout_s=1.0)
            finally:
                ui_apagado.ruta_sena = original
        self.assertFalse(ok)
        self.assertTrue(mensaje)

    def test_cmd_ui_status_sin_ui(self):
        from jobpulse_v15 import cli

        class Args:
            ui_command = "status"
            timeout = 1.0

        # El comando status imprime y devuelve 0 aunque la UI no corra.
        import contextlib
        import io

        buffer = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            original = ui_apagado.ruta_sena
            try:
                ui_apagado.ruta_sena = lambda base=None: Path(tmp) / "ui.pid"
                with contextlib.redirect_stdout(buffer):
                    codigo = cli._cmd_ui(Args())
            finally:
                ui_apagado.ruta_sena = original
        self.assertEqual(codigo, 0)
        self.assertIn("NO esta corriendo", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
