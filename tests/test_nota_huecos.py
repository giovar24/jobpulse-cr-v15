# -*- coding: utf-8 -*-
"""Tests de la nota informativa de huecos criticos (`nota_huecos.py`).

Lo que se fija:
  * Los huecos los calcula la REGLA (dominios de `job_dominio` vigentes por
    texto vs. `profile_fact_dominio`, con grupos y minimo de anos).
  * La IA solo redacta: sin cita LITERAL no se guarda el item; los huecos que
    la IA omite se completan con una nota de la regla.
  * Ancla DOBLE: si cambia el aviso o el perfil, la nota es obsoleta.
  * AISLAMIENTO: generar la nota NO toca `job_match` (es informativa).
"""
import asyncio
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15 import decisiones, nota_huecos  # noqa: E402
from jobpulse_v15.db import Database  # noqa: E402


class _ClienteFalso:
    modelo = "fake"

    def __init__(self, respuesta=None, error=False):
        self.respuesta = respuesta
        self.error = error
        self.llamadas = 0

    async def chat_json(self, **kwargs):
        self.llamadas += 1
        if self.error:
            raise RuntimeError("la IA no responde en el test")
        return self.respuesta


class TestNotaHuecos(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "nota.db")
        self.database.initialize()
        self.conn = sqlite3.connect(self.database.path)
        self.conn.row_factory = sqlite3.Row

    def tearDown(self):
        self.conn.close()
        self.temp_dir.cleanup()

    # -- helpers ---------------------------------------------------------
    def _aviso(self, job_id="job-1", requisitos="2+ years of technical support",
               descripcion="Support Engineer"):
        self.conn.execute(
            "INSERT INTO jobs (job_id, title, posting_language, "
            "description_raw, requirements_raw) VALUES (?, ?, ?, ?, ?)",
            (job_id, "Support Engineer", "undetermined", descripcion, requisitos),
        )
        return decisiones.hash_aviso(requisitos, descripcion)

    def _dominio(self, job_id, text_hash, dominio="soporte-ti", peso=1.0,
                 minimo=2.0, cita="2+ years of technical support"):
        self.conn.execute(
            "INSERT INTO job_dominio (job_id, dominio, peso, minimo_anos, "
            "cita, text_hash) VALUES (?, ?, ?, ?, ?, ?)",
            (job_id, dominio, peso, minimo, cita, text_hash),
        )

    def _hecho(self, categoria="experience", codigo="exp-1", texto="Soporte",
               valor=None, unidad=None, dominio=None, anos=None):
        cur = self.conn.execute(
            "INSERT INTO candidate_profile_facts (category, value_code, "
            "value_text, numeric_value, unit) VALUES (?, ?, ?, ?, ?)",
            (categoria, codigo, texto, valor, unidad),
        )
        fact_id = cur.lastrowid
        if dominio:
            self.conn.execute(
                "INSERT INTO profile_fact_dominio (profile_fact_id, dominio, "
                "anos) VALUES (?, ?, ?)",
                (fact_id, dominio, anos),
            )
        return fact_id

    # -- calculo determinista --------------------------------------------
    def test_sin_dominios_es_sin_datos(self):
        self._aviso()
        base = nota_huecos.calcular_huecos(self.conn, "job-1")
        self.assertEqual(base["estado"], nota_huecos.ESTADO_SIN_DATOS)
        self.assertEqual(base["huecos"], [])

    def test_perfil_cubre_el_dominio_es_sin_huecos(self):
        h = self._aviso()
        self._dominio("job-1", h, "soporte-ti", 1.0, 2.0)
        self._hecho(dominio="soporte-ti", anos=3)
        base = nota_huecos.calcular_huecos(self.conn, "job-1")
        self.assertEqual(base["estado"], nota_huecos.ESTADO_SIN_HUECOS)

    def test_dominio_sin_evidencia_es_hueco_critico(self):
        h = self._aviso()
        self._dominio("job-1", h, "soporte-ti", 1.0, 2.0)
        base = nota_huecos.calcular_huecos(self.conn, "job-1")
        self.assertEqual(base["estado"], nota_huecos.ESTADO_OK)
        hueco = base["huecos"][0]
        self.assertEqual(hueco["dominio"], "soporte-ti")
        self.assertEqual(hueco["criticidad"], nota_huecos.CRITICO)
        self.assertEqual(hueco["tipo_hueco"], "sin_evidencia")

    def test_peso_bajo_es_secundario(self):
        h = self._aviso()
        self._dominio("job-1", h, "redes", 0.6, 2.0, "redes deseable")
        base = nota_huecos.calcular_huecos(self.conn, "job-1")
        self.assertEqual(base["huecos"][0]["criticidad"], nota_huecos.SECUNDARIO)

    def test_anios_insuficientes_es_parcial(self):
        h = self._aviso()
        self._dominio("job-1", h, "soporte-ti", 1.0, 2.0)
        self._hecho(dominio="soporte-ti", anos=1)
        base = nota_huecos.calcular_huecos(self.conn, "job-1")
        hueco = base["huecos"][0]
        self.assertEqual(hueco["tipo_hueco"], "parcial")
        self.assertEqual(hueco["anios_perfil"], 1.0)

    def test_certificacion_sin_anos_es_evidencia_sin_anos(self):
        h = self._aviso()
        self._dominio("job-1", h, "soporte-ti", 1.0, 2.0)
        self._hecho(categoria="certification", codigo="cert-1",
                    texto="CompTIA A+", dominio="soporte-ti", anos=None)
        base = nota_huecos.calcular_huecos(self.conn, "job-1")
        hueco = base["huecos"][0]
        self.assertEqual(hueco["tipo_hueco"], "evidencia_sin_anos")
        self.assertTrue(hueco["evidencia_perfil"])

    def test_cubre_por_grupo_de_dominios(self):
        """soporte-ti y service-desk comparten el grupo soporte-usuario."""
        h = self._aviso()
        self._dominio("job-1", h, "service-desk", 1.0, 2.0)
        self._hecho(dominio="soporte-ti", anos=3)
        base = nota_huecos.calcular_huecos(self.conn, "job-1")
        self.assertEqual(base["estado"], nota_huecos.ESTADO_SIN_HUECOS)

    def test_sin_minimo_con_evidencia_no_es_hueco(self):
        """Sin minimo de anos, una skill/certificacion ya cubre el dominio.

        El aviso pide el CONOCIMIENTO, no una antiguedad: marcarlo como hueco
        seria un falso positivo.
        """
        h = self._aviso()
        self._dominio("job-1", h, "soporte-ti", 1.0, None)
        self._hecho(categoria="certification", codigo="cert-1",
                    texto="CompTIA A+", dominio="soporte-ti", anos=None)
        base = nota_huecos.calcular_huecos(self.conn, "job-1")
        self.assertEqual(base["estado"], nota_huecos.ESTADO_SIN_HUECOS)

    # -- validacion de la respuesta de la IA -----------------------------
    def test_descarta_nota_sin_cita_literal(self):
        base = {
            "huecos": [
                {
                    "dominio": "soporte-ti",
                    "criticidad": nota_huecos.CRITICO,
                    "tipo_hueco": "sin_evidencia",
                    "minimo_anos": 2.0,
                    "anios_perfil": 0.0,
                    "cita_aviso": "",
                    "evidencia_perfil": [],
                }
            ]
        }
        datos = {
            "resumen": "x",
            "notas": [
                {"dominio": "soporte-ti", "texto": "Falta soporte",
                 "cita_aviso": "frase que no esta"}
            ],
        }
        resumen, notas = nota_huecos.validar_informe(
            datos, "texto real del aviso", base["huecos"]
        )
        self.assertEqual(resumen, "x")
        self.assertEqual(notas, [])

    def test_acepta_cita_literal_y_descarta_dominio_inventado(self):
        base = {
            "huecos": [
                {
                    "dominio": "soporte-ti",
                    "criticidad": nota_huecos.CRITICO,
                    "tipo_hueco": "sin_evidencia",
                    "minimo_anos": 2.0,
                    "anios_perfil": 0.0,
                    "cita_aviso": "",
                    "evidencia_perfil": [],
                }
            ]
        }
        texto = "Required: 2+ years of technical support"
        datos = {
            "resumen": "ok",
            "notas": [
                {"dominio": "soporte-ti", "texto": "Falta soporte técnico",
                 "cita_aviso": "2+ years of technical support"},
                {"dominio": "inventado", "texto": "no existe",
                 "cita_aviso": "Required"},
            ],
        }
        _, notas = nota_huecos.validar_informe(datos, texto, base["huecos"])
        self.assertEqual([n["dominio"] for n in notas], ["soporte-ti"])
        self.assertEqual(notas[0]["origen"], "ia")

    # -- generacion y vigencia -------------------------------------------
    def _preparar_hueco(self):
        h = self._aviso()
        self._dominio("job-1", h, "soporte-ti", 1.0, 2.0)
        return h

    def test_generar_nota_guarda_y_da_vigente(self):
        self._preparar_hueco()
        cliente = _ClienteFalso(
            {
                "resumen": "Falta soporte técnico comprobable.",
                "notas": [
                    {
                        "dominio": "soporte-ti",
                        "texto": "El aviso pide 2 años de soporte.",
                        "cita_aviso": "2+ years of technical support",
                        "como_cubrirlo": "experiencia",
                    }
                ],
            }
        )
        nota = asyncio.run(
            nota_huecos.generar_nota(self.conn, cliente, "job-1")
        )
        self.assertEqual(nota["estado"], nota_huecos.ESTADO_OK)
        self.assertEqual(nota["modelo"], "fake")
        self.assertEqual(nota["notas"][0]["origen"], "ia")
        vig = nota_huecos.estado_vigencia(self.conn, "job-1")
        self.assertEqual(vig["estado"], nota_huecos.VIGENTE)

    def test_ia_que_falla_deja_la_nota_de_la_regla(self):
        self._preparar_hueco()
        cliente = _ClienteFalso(error=True)
        nota = asyncio.run(
            nota_huecos.generar_nota(self.conn, cliente, "job-1")
        )
        self.assertEqual(nota["estado"], nota_huecos.ESTADO_OK)
        self.assertEqual(nota["notas"][0]["origen"], "regla")
        self.assertTrue(nota["notas"][0]["texto"])

    def test_sin_huecos_no_llama_a_la_ia(self):
        h = self._aviso()
        self._dominio("job-1", h, "soporte-ti", 1.0, 2.0)
        self._hecho(dominio="soporte-ti", anos=3)
        cliente = _ClienteFalso(error=True)
        nota = asyncio.run(
            nota_huecos.generar_nota(self.conn, cliente, "job-1")
        )
        self.assertEqual(nota["estado"], nota_huecos.ESTADO_SIN_HUECOS)
        self.assertEqual(cliente.llamadas, 0)

    def test_nota_obsoleta_si_cambia_el_perfil(self):
        self._preparar_hueco()
        cliente = _ClienteFalso({"resumen": "x", "notas": []})
        asyncio.run(
            nota_huecos.generar_nota(self.conn, cliente, "job-1")
        )
        self._hecho(dominio="soporte-ti", anos=5)
        vig = nota_huecos.estado_vigencia(self.conn, "job-1")
        self.assertEqual(vig["estado"], nota_huecos.OBSOLETA)
        self.assertIn("perfil", vig["motivo"])

    def test_nota_obsoleta_si_cambia_el_aviso(self):
        self._preparar_hueco()
        cliente = _ClienteFalso({"resumen": "x", "notas": []})
        asyncio.run(
            nota_huecos.generar_nota(self.conn, cliente, "job-1")
        )
        self.conn.execute(
            "UPDATE jobs SET description_raw = ? WHERE job_id = 'job-1'",
            ("Support Engineer (texto nuevo)",),
        )
        vig = nota_huecos.estado_vigencia(self.conn, "job-1")
        self.assertEqual(vig["estado"], nota_huecos.OBSOLETA)
        self.assertIn("aviso", vig["motivo"])

    def test_generar_nota_no_toca_job_match(self):
        """La nota es informativa: jamás crea ni modifica una corrida."""
        self._preparar_hueco()
        antes = self.conn.execute("SELECT COUNT(*) FROM job_match").fetchone()[0]
        cliente = _ClienteFalso({"resumen": "x", "notas": []})
        asyncio.run(
            nota_huecos.generar_nota(self.conn, cliente, "job-1")
        )
        despues = self.conn.execute("SELECT COUNT(*) FROM job_match").fetchone()[0]
        self.assertEqual(antes, despues)
        # y la nota quedo guardada como JSON legible
        fila = self.conn.execute(
            "SELECT notas_json FROM job_nota_huecos WHERE job_id = 'job-1'"
        ).fetchone()
        self.assertIsInstance(json.loads(fila["notas_json"]), list)


if __name__ == "__main__":
    unittest.main()
