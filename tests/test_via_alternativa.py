# -*- coding: utf-8 -*-
"""Tests del detector de VIA ALTERNATIVA por IA (`jobpulse_v15.via_alternativa`).

Estos tests NO llaman a la IA: verifican la VALIDACION de su respuesta y las
reglas deterministas que la acompanian (el subtipo se ancla a la cita, la cita
tiene que ser literal, una respuesta incoherente se descarta).

La medicion con modelos reales vive en `docs/REGLAS_NEGOCIO_EDUCACION.md`
(§R6.2) porque necesita credenciales y red.
"""

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15 import via_alternativa


TEXTO = (
    "MINIMUM QUALIFICATIONS: BA/BS degree or an equivalent combination of "
    "education and experience is required. 3+ years of experience."
)


class ClienteFalso:
    """Cliente IA minimo que devuelve una respuesta preparada."""

    def __init__(self, respuesta):
        self.respuesta = respuesta
        self.llamadas = 0

    async def chat_json(self, messages, **kwargs):
        self.llamadas += 1
        if isinstance(self.respuesta, Exception):
            raise self.respuesta
        return self.respuesta


class TestValidarRespuesta(unittest.TestCase):
    """La validacion es la garantia de que el veredicto es auditable."""

    def _respuesta(self, **cambios):
        base = {
            "titulo_universitario_exigido": True,
            "obligatoriedad": "exigido",
            "via_alternativa": True,
            "tipo_via": "combinacion",
            "cita": "BA/BS degree or an equivalent combination of education and experience is required.",
            "motivo": "ofrece combinacion de educacion y experiencia",
        }
        base.update(cambios)
        return base

    def test_respuesta_valida(self):
        ver = via_alternativa.validar_respuesta(self._respuesta(), TEXTO)
        self.assertIsNotNone(ver)
        self.assertTrue(ver.hay_via)
        self.assertEqual(ver.tipo_via, "combinacion")
        self.assertEqual(ver.obligatoriedad, "exigido")
        self.assertTrue(ver.cita_literal)

    def test_cita_inventada_se_descarta(self):
        """Una cita que NO esta en el texto invalida el veredicto entero."""
        ver = via_alternativa.validar_respuesta(
            self._respuesta(cita="Bachelor's degree in Computer Science"), TEXTO
        )
        self.assertIsNone(ver)

    def test_sin_cita_se_descarta(self):
        ver = via_alternativa.validar_respuesta(self._respuesta(cita=""), TEXTO)
        self.assertIsNone(ver)

    def test_via_true_sin_tipo_se_descarta(self):
        """Respuesta incoherente: hay_via=true pero tipo_via='ninguna'."""
        ver = via_alternativa.validar_respuesta(
            self._respuesta(tipo_via="ninguna"), TEXTO
        )
        self.assertIsNone(ver)

    def test_via_false_limpia_el_subtipo(self):
        """Si no hay via, el subtipo se anula (no queda 'experiencia' huerfana)."""
        ver = via_alternativa.validar_respuesta(
            self._respuesta(via_alternativa=False, tipo_via="experiencia", cita="x"),
            TEXTO,
        )
        self.assertIsNotNone(ver)
        self.assertFalse(ver.hay_via)
        self.assertEqual(ver.tipo_via, "ninguna")
        self.assertEqual(ver.cita, "")

    def test_no_dict_es_none(self):
        self.assertIsNone(via_alternativa.validar_respuesta(["no", "es", "dict"], TEXTO))

    def test_falta_el_booleano_es_none(self):
        ver = via_alternativa.validar_respuesta({"tipo_via": "experiencia"}, TEXTO)
        self.assertIsNone(ver)

    def test_obligatoriedad_se_normaliza(self):
        for bruto, esperado in [
            ("exigido", "exigido"),
            ("required", "exigido"),
            ("preferido", "preferido"),
            ("preferred", "preferido"),
            ("deseable", "preferido"),
            ("ninguno", "ninguno"),
            ("", "ninguno"),
            ("inventado", "ninguno"),
        ]:
            with self.subTest(bruto=bruto):
                ver = via_alternativa.validar_respuesta(
                    self._respuesta(obligatoriedad=bruto), TEXTO
                )
                self.assertIsNotNone(ver)
                self.assertEqual(ver.obligatoriedad, esperado)


class TestCorreccionTipo(unittest.TestCase):
    """El subtipo se ancla a la CITA (la evidencia), no a lo que dice la IA."""

    def test_combinacion_manda(self):
        self.assertEqual(
            via_alternativa._corregir_tipo(
                "experiencia", "an equivalent combination of education and experience"
            ),
            "combinacion",
        )

    def test_experiencia_gana_si_no_hay_combinacion(self):
        self.assertEqual(
            via_alternativa._corregir_tipo("combinacion", "or equivalent experience"),
            "experiencia",
        )

    def test_formacion(self):
        self.assertEqual(
            via_alternativa._corregir_tipo("experiencia", "or a technical diploma"),
            "formacion",
        )

    def test_sin_marcas_respeta_lo_declarado(self):
        self.assertEqual(
            via_alternativa._corregir_tipo("experiencia", "algo generico"), "experiencia"
        )


class TestConsultar(unittest.TestCase):
    """La llamada a la IA: nunca rompe, y valida lo que llega."""

    def test_respuesta_valida_se_acepta(self):
        cliente = ClienteFalso({
            "titulo_universitario_exigido": True,
            "obligatoriedad": "exigido",
            "via_alternativa": True,
            "tipo_via": "combinacion",
            "cita": "BA/BS degree or an equivalent combination of education and experience is required.",
            "motivo": "ok",
        })
        ver = asyncio.run(via_alternativa.consultar_via_alternativa(cliente, TEXTO))
        self.assertIsNotNone(ver)
        self.assertTrue(ver.hay_via)
        self.assertEqual(cliente.llamadas, 1)

    def test_error_de_red_no_rompe(self):
        """Un fallo de la IA devuelve None (queda para revision manual)."""
        cliente = ClienteFalso(RuntimeError("Error de red: All connection attempts failed"))
        ver = asyncio.run(via_alternativa.consultar_via_alternativa(cliente, TEXTO))
        self.assertIsNone(ver)

    def test_texto_vacio_no_llama(self):
        cliente = ClienteFalso({})
        ver = asyncio.run(via_alternativa.consultar_via_alternativa(cliente, ""))
        self.assertIsNone(ver)
        self.assertEqual(cliente.llamadas, 0)

    def test_cliente_none_no_rompe(self):
        ver = asyncio.run(via_alternativa.consultar_via_alternativa(None, TEXTO))
        self.assertIsNone(ver)


class TestPropiedades(unittest.TestCase):
    """Atajos de la dataclass (los usa la logica de R6)."""

    def test_propiedades_de_tipo(self):
        ver = via_alternativa.VeredictoVia(
            True, True, "experiencia", "cita", "motivo", True, "exigido"
        )
        self.assertTrue(ver.es_experiencia)
        self.assertFalse(ver.es_combinacion)
        self.assertFalse(ver.es_formacion)

        ver2 = via_alternativa.VeredictoVia(
            True, True, "combinacion", "cita", "motivo", True, "exigido"
        )
        self.assertTrue(ver2.es_combinacion)

        ver3 = via_alternativa.VeredictoVia(
            True, True, "formacion", "cita", "motivo", True, "exigido"
        )
        self.assertTrue(ver3.es_formacion)

    def test_sin_via_ninguna_propiedad_es_true(self):
        ver = via_alternativa.VeredictoVia(
            False, False, "ninguna", "", "motivo", True, "ninguno"
        )
        self.assertFalse(ver.es_experiencia)
        self.assertFalse(ver.es_combinacion)
        self.assertFalse(ver.es_formacion)


class TestSchema(unittest.TestCase):
    """El esquema de la respuesta es lo que se manda al proveedor."""

    def test_campos_requeridos(self):
        req = via_alternativa.VIA_ALTERNATIVA_SCHEMA["required"]
        for campo in (
            "titulo_universitario_exigido",
            "obligatoriedad",
            "via_alternativa",
            "tipo_via",
            "cita",
            "motivo",
        ):
            self.assertIn(campo, req)

    def test_tipo_via_permite_los_cuatro(self):
        enum = via_alternativa.VIA_ALTERNATIVA_SCHEMA["properties"]["tipo_via"]["enum"]
        self.assertEqual(
            set(enum), {"experiencia", "formacion", "combinacion", "ninguna"}
        )

    def test_obligatoriedad_permite_las_tres(self):
        enum = via_alternativa.VIA_ALTERNATIVA_SCHEMA["properties"]["obligatoriedad"]["enum"]
        self.assertEqual(set(enum), {"exigido", "preferido", "ninguno"})

    def test_el_prompt_menciona_los_casos_dificiles(self):
        """El prompt debe seguir cubriendo las trampas medidas."""
        prompt = via_alternativa.VIA_ALTERNATIVA_PROMPT
        for trozo in (
            "equivalent field of study",
            "or an equivalent degree",
            "High School Diploma",
            "or equivalent",
        ):
            with self.subTest(trozo=trozo):
                self.assertIn(trozo, prompt)


if __name__ == "__main__":
    unittest.main()
