"""Tests de la CAPA 2 de la regla C: la IA clasifica los dominios de la oferta.

La IA **clasifica el texto**; la REGLA decide. Estos tests fijan los limites
duros de la clasificacion:
  * la IA no puede INVENTAR un dominio (solo los del catalogo);
  * cada dominio necesita una CITA LITERAL del aviso (sin cita, no se guarda);
  * `minimo_anos` y `peso` se normalizan;
  * una respuesta ilegible no se guarda (el caso queda para la regla).
"""

from __future__ import annotations

import asyncio
import sqlite3
import unittest

from jobpulse_v15 import dominios_ia


CATALOGO = ["soporte-ti", "desarrollo-software", "networking", "qa"]

AVISO = (
    "Basic Qualifications Bachelor's degree or equivalent in Computer Science "
    "2+ years of technical support, or 2+ years of software development "
    "experience Advanced English (C1)"
)


class TestValidarRespuesta(unittest.TestCase):
    def test_acepta_dominios_con_cita_literal(self):
        datos = {
            "dominios": [
                {
                    "dominio": "soporte-ti",
                    "minimo_anos": 2,
                    "peso": 1.0,
                    "cita": "2+ years of technical support",
                }
            ],
            "motivo": "pide soporte tecnico",
        }
        v = dominios_ia.validar_respuesta(datos, AVISO, CATALOGO)
        self.assertTrue(v.valido)
        self.assertEqual(len(v.dominios), 1)
        self.assertEqual(v.dominios[0].dominio, "soporte-ti")
        self.assertEqual(v.dominios[0].minimo_anos, 2.0)
        self.assertEqual(v.dominios[0].peso, 1.0)
        self.assertTrue(v.dominios[0].cita_literal)

    def test_descarta_dominio_inventado(self):
        """La IA no puede inventar un dominio que no esta en el catalogo."""
        datos = {
            "dominios": [
                {
                    "dominio": "dominio-inventado",
                    "minimo_anos": 5,
                    "peso": 1.0,
                    "cita": "2+ years of technical support",
                }
            ],
            "motivo": "x",
        }
        v = dominios_ia.validar_respuesta(datos, AVISO, CATALOGO)
        self.assertTrue(v.vacio)

    def test_descarta_cita_no_literal(self):
        """Sin cita literal el dato no es utilizable (regla del proyecto)."""
        datos = {
            "dominios": [
                {
                    "dominio": "soporte-ti",
                    "minimo_anos": 2,
                    "peso": 1.0,
                    "cita": "5 years of something else",
                }
            ],
            "motivo": "x",
        }
        v = dominios_ia.validar_respuesta(datos, AVISO, CATALOGO)
        self.assertTrue(v.vacio)

    def test_descarta_cita_vacia(self):
        datos = {
            "dominios": [
                {"dominio": "soporte-ti", "minimo_anos": 2, "peso": 1.0, "cita": ""}
            ],
            "motivo": "x",
        }
        v = dominios_ia.validar_respuesta(datos, AVISO, CATALOGO)
        self.assertTrue(v.vacio)

    def test_no_repetye_dominio(self):
        datos = {
            "dominios": [
                {
                    "dominio": "soporte-ti",
                    "minimo_anos": 2,
                    "peso": 1.0,
                    "cita": "2+ years of technical support",
                },
                {
                    "dominio": "soporte-ti",
                    "minimo_anos": 9,
                    "peso": 0.5,
                    "cita": "2+ years of technical support",
                },
            ],
            "motivo": "x",
        }
        v = dominios_ia.validar_respuesta(datos, AVISO, CATALOGO)
        self.assertEqual(len(v.dominios), 1)
        self.assertEqual(v.dominios[0].minimo_anos, 2.0)

    def test_normaliza_peso_fuera_de_rango(self):
        datos = {
            "dominios": [
                {
                    "dominio": "soporte-ti",
                    "minimo_anos": 2,
                    "peso": 5.0,
                    "cita": "2+ years of technical support",
                }
            ],
            "motivo": "x",
        }
        v = dominios_ia.validar_respuesta(datos, AVISO, CATALOGO)
        self.assertEqual(v.dominios[0].peso, 1.0)

    def test_minimo_anos_invalido_se_vuelve_cero(self):
        datos = {
            "dominios": [
                {
                    "dominio": "soporte-ti",
                    "minimo_anos": "muchos",
                    "peso": 1.0,
                    "cita": "2+ years of technical support",
                }
            ],
            "motivo": "x",
        }
        v = dominios_ia.validar_respuesta(datos, AVISO, CATALOGO)
        self.assertEqual(v.dominios[0].minimo_anos, 0.0)

    def test_minimo_anos_negativo_se_vuelve_cero(self):
        datos = {
            "dominios": [
                {
                    "dominio": "soporte-ti",
                    "minimo_anos": -5,
                    "peso": 1.0,
                    "cita": "2+ years of technical support",
                }
            ],
            "motivo": "x",
        }
        v = dominios_ia.validar_respuesta(datos, AVISO, CATALOGO)
        self.assertEqual(v.dominios[0].minimo_anos, 0.0)

    def test_respuesta_ilegible_no_es_valida(self):
        v = dominios_ia.validar_respuesta("no soy json", AVISO, CATALOGO)
        self.assertFalse(v.valido)
        self.assertTrue(v.vacio)

    def test_lista_ausente_no_es_valida(self):
        v = dominios_ia.validar_respuesta({"motivo": "x"}, AVISO, CATALOGO)
        self.assertFalse(v.valido)

    def test_lista_vacia_es_valida(self):
        """La IA puede no ver dominios: no es un error."""
        v = dominios_ia.validar_respuesta({"dominios": [], "motivo": "x"}, AVISO, CATALOGO)
        self.assertTrue(v.valido)
        self.assertTrue(v.vacio)


class TestParsearRespuesta(unittest.TestCase):
    def test_json_plano(self):
        datos = dominios_ia.parsear_respuesta('{"dominios": [], "motivo": "x"}')
        self.assertEqual(datos["dominios"], [])

    def test_json_en_bloque_de_codigo(self):
        crudo = '```json\n{"dominios": [], "motivo": "x"}\n```'
        datos = dominios_ia.parsear_respuesta(crudo)
        self.assertEqual(datos["motivo"], "x")

    def test_json_con_ruido_alrededor(self):
        crudo = 'Aqui tienes:\n{"dominios": [], "motivo": "x"}\nlisto'
        datos = dominios_ia.parsear_respuesta(crudo)
        self.assertEqual(datos["dominios"], [])

    def test_texto_invalido(self):
        self.assertIsNone(dominios_ia.parsear_respuesta("nada que ver"))


class TestClasificarDominios(unittest.TestCase):
    """El pase salta las ofertas ya clasificadas (re-correr es barato).

    Un ``--job`` explicito o ``--reclasificar`` vuelven a consultar.
    """

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE dominio (
                codigo TEXT PRIMARY KEY,
                nombre TEXT,
                activa INTEGER DEFAULT 1,
                orden INTEGER DEFAULT 0
            );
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
                modelo TEXT,
                PRIMARY KEY (job_id, dominio)
            );
            """
        )
        self.conn.execute("INSERT INTO dominio (codigo) VALUES ('soporte-ti')")
        self.conn.executemany(
            "INSERT INTO jobs (job_id, description_raw) VALUES (?, ?)",
            [
                ("j1", "2+ years of technical support"),
                ("j2", "3 years of technical support"),
            ],
        )
        self.llamadas = 0

    def tearDown(self):
        self.conn.close()

    def _cliente(self):
        llamadas = self

        class Cliente:
            modelo = "modelo-teste"

            async def chat_json(self, messages, **kwargs):
                llamadas.llamadas += 1
                texto = messages[-1]["content"]
                # Cita literal tomada del propio texto (pasa la validacion).
                cita = (
                    "2+ years of technical support"
                    if "2+ years" in texto
                    else "3 years of technical support"
                )
                return {
                    "dominios": [
                        {
                            "dominio": "soporte-ti",
                            "minimo_anos": 2,
                            "peso": 1.0,
                            "cita": cita,
                        }
                    ],
                    "motivo": "soporte tecnico",
                }

        return Cliente()

    def test_primera_vez_consulta_todo(self):
        resumen = asyncio.run(
            dominios_ia.clasificar_dominios(self.conn, self._cliente())
        )
        self.assertEqual(resumen["consultados"], 2)
        self.assertEqual(resumen["guardados"], 2)
        self.assertEqual(resumen["saltadas"], 0)
        self.assertEqual(self.llamadas, 2)

    def test_la_segunda_vez_salta_las_clasificadas(self):
        asyncio.run(dominios_ia.clasificar_dominios(self.conn, self._cliente()))
        resumen = asyncio.run(
            dominios_ia.clasificar_dominios(self.conn, self._cliente())
        )
        self.assertEqual(resumen["consultados"], 0)
        self.assertEqual(resumen["saltadas"], 2)
        # Ninguna llamada nueva a la IA.
        self.assertEqual(self.llamadas, 2)

    def test_job_explicito_no_se_salta(self):
        asyncio.run(dominios_ia.clasificar_dominios(self.conn, self._cliente()))
        resumen = asyncio.run(
            dominios_ia.clasificar_dominios(
                self.conn, self._cliente(), job_ids=["j1"]
            )
        )
        self.assertEqual(resumen["consultados"], 1)
        self.assertEqual(self.llamadas, 3)

    def test_reclasificar_vuelve_a_consultar(self):
        asyncio.run(dominios_ia.clasificar_dominios(self.conn, self._cliente()))
        resumen = asyncio.run(
            dominios_ia.clasificar_dominios(
                self.conn, self._cliente(), reclasificar=True
            )
        )
        self.assertEqual(resumen["consultados"], 2)
        self.assertEqual(self.llamadas, 4)

    def test_guarda_con_hash_del_texto(self):
        asyncio.run(dominios_ia.clasificar_dominios(self.conn, self._cliente()))
        fila = self.conn.execute(
            "SELECT text_hash, modelo, minimo_anos FROM job_dominio WHERE job_id = 'j1'"
        ).fetchone()
        import hashlib

        esperado = hashlib.sha256(
            b"2+ years of technical support"
        ).hexdigest()
        self.assertEqual(fila["text_hash"], esperado)
        self.assertEqual(fila["modelo"], "modelo-teste")
        self.assertEqual(fila["minimo_anos"], 2.0)

    def test_texto_cambiado_se_vuelve_a_consultar(self):
        """Un aviso re-raspado NO cuenta como clasificado: si contara, el
        motor ignoraría sus filas viejas (ancla rota) y nadie las
        re-consultaría: quedaría sin dominios para siempre."""
        from jobpulse_v15 import dominios

        asyncio.run(dominios_ia.clasificar_dominios(self.conn, self._cliente()))
        # j1 cambia de texto (con la cita dentro, para que el veredicto del
        # cliente de prueba siga siendo válido).
        self.conn.execute(
            "UPDATE jobs SET description_raw = ? WHERE job_id = 'j1'",
            ("Nuevo: 2+ years of technical support",),
        )
        resumen = asyncio.run(
            dominios_ia.clasificar_dominios(self.conn, self._cliente())
        )
        self.assertEqual(resumen["consultados"], 1)  # solo j1
        self.assertEqual(resumen["saltadas"], 1)  # j2 sigue vigente
        self.assertEqual(self.llamadas, 3)
        # Tras re-consultar, las dos vuelven a estar vigentes.
        self.assertEqual(
            dominios.ofertas_clasificadas(self.conn), {"j1", "j2"}
        )


class TestPrompt(unittest.TestCase):
    def test_el_prompt_lista_los_dominios_validos(self):
        prompt = dominios_ia.construir_prompt(CATALOGO)
        for codigo in CATALOGO:
            self.assertIn(codigo, prompt)

    def test_el_prompt_no_inventa_dominios_fuera_del_catalogo(self):
        prompt = dominios_ia.construir_prompt(["soporte-ti"])
        self.assertNotIn("networking", prompt)

    def test_el_prompt_incluye_el_resumen_del_perfil(self):
        prompt = dominios_ia.construir_prompt(CATALOGO, "- experience: Service Desk")
        self.assertIn("Service Desk", prompt)

    def test_sin_perfil_no_incluye_el_contexto(self):
        prompt = dominios_ia.construir_prompt(CATALOGO)
        self.assertNotIn("CONTEXTO DEL PERFIL", prompt)

    def test_el_prompt_exige_cita_literal(self):
        prompt = dominios_ia.construir_prompt(CATALOGO)
        self.assertIn("EXACTO", prompt.upper())


if __name__ == "__main__":
    unittest.main()
