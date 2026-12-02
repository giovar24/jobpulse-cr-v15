# -*- coding: utf-8 -*-
"""Tests de la persistencia de señales de postulación (migracion 018).

Recuerdan la regla de diseño: el estado del PROCESO no es una etiqueta de
aptitud. Aquí se verifica el almacenamiento, el casado con el corpus y que
**el avance nunca se degrada**.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15.db import Database  # noqa: E402
from jobpulse_v15.postulaciones import Senal  # noqa: E402
from jobpulse_v15.repository import Repository  # noqa: E402


class TestPersistenciaPostulaciones(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_site(
            "workday-hpe", "workday", "HPE", "https://hpe.wd5.myworkdayjobs.com/Jobsathpe"
        )
        self._guardar_vacante(
            "workday-Support-Engineer_1211038", "Support-Engineer_1211038"
        )
        self._guardar_vacante("workday-Analyst_1212000", "Analyst_1212000")

    def tearDown(self):
        self.temp_dir.cleanup()

    def _guardar_vacante(self, job_id, source_job_id):
        self.repository.save_job(
            {
                "job_id": job_id,
                "title": "Puesto de prueba",
                "company": "HPE",
                "country": "CR",
                "city": "Heredia",
                "posting_language": "en",
                "description_raw": "Descripcion.",
            },
            site_id="workday-hpe",
            source_job_id=source_job_id,
            source_url=(
                "https://hpe.wd5.myworkdayjobs.com/Jobsathpe/job/Heredia-Costa-Rica/"
                + source_job_id
            ),
        )

    def _senal(self, **kwargs):
        base = {
            "estado": "applied",
            "portal": "workday",
            "source_job_id": "Support-Engineer_1211038",
            "url": (
                "https://hpe.wd5.myworkdayjobs.com/Jobsathpe/job/"
                "Heredia-Costa-Rica/Support-Engineer_1211038"
            ),
            "titulo": "Support Engineer",
            "empresa": "HPE",
            "remitente": "no-reply@myworkdayjobs.com",
            "asunto": "Your application has been received",
            "fecha": "2026-11-03 10:15:00",
        }
        base.update(kwargs)
        return Senal(**base)

    # ------------------------------------------------------------ guardar
    def test_guarda_la_senal_y_la_casa_con_el_corpus(self):
        resultado = self.repository.registrar_senales_postulacion([self._senal()])

        self.assertEqual(resultado["guardadas"], 1)
        self.assertEqual(resultado["casadas"], 1)
        senales = self.repository.listar_senales_postulacion()
        self.assertEqual(len(senales), 1)
        self.assertEqual(
            senales[0]["job_id"], "workday-Support-Engineer_1211038"
        )

    def test_una_senal_sin_corpus_queda_sin_casar(self):
        resultado = self.repository.registrar_senales_postulacion(
            [
                self._senal(
                    source_job_id="Desconocido_999",
                    url=(
                        "https://hpe.wd5.myworkdayjobs.com/Jobsathpe/job/"
                        "Heredia-Costa-Rica/Desconocido_999"
                    ),
                )
            ]
        )

        self.assertEqual(resultado["casadas"], 0)
        senales = self.repository.listar_senales_postulacion()
        self.assertIsNone(senales[0]["job_id"])

    def test_el_estado_por_vacante_se_deriva(self):
        self.repository.registrar_senales_postulacion([self._senal()])

        postulaciones = self.repository.listar_postulaciones()

        self.assertEqual(len(postulaciones), 1)
        self.assertEqual(postulaciones[0]["estado"], "applied")
        self.assertEqual(
            postulaciones[0]["job_id"], "workday-Support-Engineer_1211038"
        )

    def test_el_avance_no_se_degrada(self):
        self.repository.registrar_senales_postulacion([self._senal()])
        self.repository.registrar_senales_postulacion(
            [
                self._senal(
                    estado="interview",
                    fecha="2026-11-04 09:00:00",
                    asunto="Next steps: interview",
                )
            ]
        )
        # Llega un rechazo DESPUES: el avance ya no se pierde.
        self.repository.registrar_senales_postulacion(
            [
                self._senal(
                    estado="rejected",
                    fecha="2026-11-04 18:00:00",
                    asunto="Update on your application",
                )
            ]
        )

        mapa = self.repository.estado_postulacion_por_job()

        self.assertEqual(
            mapa["workday-Support-Engineer_1211038"], "interview"
        )

    def test_es_idempotente(self):
        self.repository.registrar_senales_postulacion([self._senal()])
        resultado = self.repository.registrar_senales_postulacion([self._senal()])

        self.assertEqual(len(self.repository.listar_senales_postulacion()), 1)
        self.assertEqual(resultado["guardadas"], 1)

    def test_filtra_por_estado(self):
        self.repository.registrar_senales_postulacion([self._senal()])
        self.repository.registrar_senales_postulacion(
            [
                self._senal(
                    source_job_id="Analyst_1212000",
                    estado="interview",
                    asunto="Next steps",
                    fecha="2026-11-04 09:00:00",
                )
            ]
        )

        entrevistas = self.repository.listar_senales_postulacion(estado="interview")

        self.assertEqual(len(entrevistas), 1)
        self.assertEqual(entrevistas[0]["estado"], "interview")

    def test_acepta_dicts(self):
        self.repository.registrar_senales_postulacion(
            [
                {
                    "estado": "applied",
                    "portal": "workday",
                    "source_job_id": "Analyst_1212000",
                    "url": "",
                    "fecha": "2026-11-03 10:15:00",
                }
            ]
        )

        senales = self.repository.listar_senales_postulacion()

        self.assertEqual(len(senales), 1)
        self.assertEqual(senales[0]["job_id"], "workday-Analyst_1212000")

    def test_rechaza_un_estado_invalido(self):
        with self.assertRaises(ValueError):
            self.repository.registrar_senales_postulacion(
                [{"estado": "contratado", "portal": "workday"}]
            )

    # ------------------------------------------------ registro manual (UI)
    def test_registro_manual_crea_la_senal_y_el_estado(self):
        resultado = self.repository.registrar_postulacion(
            "workday-Analyst_1212000",
            "applied",
            portal="manual",
            fecha="2026-12-01 09:00:00",
        )

        self.assertEqual(resultado["casadas"], 1)
        senales = self.repository.listar_senales_postulacion(
            job_id="workday-Analyst_1212000"
        )
        self.assertEqual(len(senales), 1)
        self.assertEqual(senales[0]["asunto"], "Registro manual")
        self.assertEqual(senales[0]["estado"], "applied")
        estado = self.repository.listar_postulaciones()
        self.assertEqual(len(estado), 1)
        self.assertEqual(estado[0]["job_id"], "workday-Analyst_1212000")
        self.assertEqual(estado[0]["estado"], "applied")

    def test_registro_manual_usa_la_plataforma_si_no_se_indica_portal(self):
        self.repository.registrar_postulacion(
            "workday-Analyst_1212000", "applied", fecha="2026-12-01 09:00:00"
        )

        senales = self.repository.listar_senales_postulacion(
            job_id="workday-Analyst_1212000"
        )

        self.assertEqual(senales[0]["portal"], "workday")

    def test_registro_manual_no_degrada_el_avance(self):
        self.repository.registrar_postulacion(
            "workday-Analyst_1212000", "interview", fecha="2026-12-01 09:00:00"
        )
        self.repository.registrar_postulacion(
            "workday-Analyst_1212000", "applied", fecha="2026-12-01 10:00:00"
        )

        mapa = self.repository.estado_postulacion_por_job()

        self.assertEqual(mapa["workday-Analyst_1212000"], "interview")

    def test_registro_manual_rechaza_vacante_inexistente(self):
        with self.assertRaises(ValueError):
            self.repository.registrar_postulacion("no-existe", "applied")

    def test_registro_manual_rechaza_estado_invalido(self):
        with self.assertRaises(ValueError):
            self.repository.registrar_postulacion(
                "workday-Analyst_1212000", "contratado"
            )

    def test_la_senal_respeta_el_job_id_explicito(self):
        """La UI ya sabe qué vacante marcó: no se vuelve a casar por REQID."""
        resultado = self.repository.registrar_senales_postulacion(
            [
                self._senal(
                    job_id="workday-Analyst_1212000",
                    source_job_id="REQID-QUE-NO-EXISTE",
                    asunto="Marcada desde Vacantes",
                )
            ]
        )

        self.assertEqual(resultado["casadas"], 1)
        senales = self.repository.listar_senales_postulacion(
            job_id="workday-Analyst_1212000"
        )
        self.assertEqual(len(senales), 1)
        self.assertEqual(
            self.repository.listar_senales_postulacion(
                job_id="workday-Support-Engineer_1211038"
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main()
