# -*- coding: utf-8 -*-
"""Tests de la señal de salario (jobpulse_v15.salario).

Cubre la puerta que decide si un aviso DECLARA su compensacion (marca de
salario + cifra con moneda en la misma frase) y que el contador de huecos
(SQL) diga EXACTAMENTE lo mismo que el extractor (Python).

Contexto: antes el prompt de salario solo se disparaba si el aviso traia el
campo `salary_raw` de la fuente, y las APIs de empleo casi nunca lo traen
(0 de 354 avisos en la corrida por la UI del 2026-11-01): los 14 avisos que
SI declaraban su compensacion en el texto nunca se procesaban.
"""
import unittest

from jobpulse_v15 import salario


class TestDeclaraSalario(unittest.TestCase):
    def test_reconoce_declaraciones_reales(self):
        casos = [
            "Estimated base salary: $19,984,600 CRC annually",
            "Compensation is of 420,000 colones per month.",
            "Hourly Rate: $10 to $23 USD per hour",
            "Earn $15 USD Per Hour",
            "Compensation: USD 1,400 – 1,600 per month",
            "Salary: ₡ 625000, Position Type: Full-time",
            "El salario base es de 1.200.000 colones mensuales.",
        ]
        for texto in casos:
            with self.subTest(texto=texto):
                self.assertTrue(salario.declara_salario(texto))

    def test_ignora_marca_sin_monto(self):
        # "compensation" generico sin cifra no es un dato de salario
        self.assertFalse(
            salario.declara_salario("We offer generous compensation and stock options")
        )

    def test_ignora_marca_con_moneda_pero_sin_cifra(self):
        """Visto en la corrida del 2026-11-01: la puerta disparaba sin cifra.

        "Compensation: Paid in USD" y "Compensation & Benefits USD" son
        marcas SIN monto: el modelo devolvia null y el panel seguia contando
        el aviso como hueco recuperable (8 de 19 falsos pendientes).
        """
        casos = [
            "Compensation: Paid in USD",
            "Compensation & Benefits USD Compensation Full-time, Monday to Friday",
            "Compensation is provided in USD, and advanced English is required.",
            # le pide la tarifa al CANDIDATO, no la declara
            "b) your proposed best Translation per word rate and Proofreading"
            " hourly rate in USD.",
            "USD Compensation",
        ]
        for texto in casos:
            with self.subTest(texto=texto):
                self.assertFalse(salario.declara_salario(texto))

    def test_ignora_cifra_de_funding_aunque_haya_salary_lejos(self):
        """La cifra y la marca deben estar en la MISMA frase (<80 chars)."""
        self.assertFalse(
            salario.declara_salario(
                "We've raised $26 million in Series B financing and are scaling"
                " fast. What you will work on Own pre-hire compliance checks."
            )
        )
        self.assertFalse(
            salario.declara_salario(
                "Competitive salary. We raised $200 million in funding."
            )
        )

    def test_reconoce_el_caso_colones_y_el_de_dolar_con_codigo(self):
        """Los 2 avisos que el modelo no extrajo en la corrida del 2026-11-01."""
        self.assertTrue(
            salario.declara_salario(
                "Travel Required: No, Salary: ₡ 625000, Position Type: Full-time"
            )
        )
        self.assertTrue(
            salario.declara_salario(
                "The estimated base salary for this role is $19,984,600 CRC annually"
            )
        )

    def test_ignora_cifra_que_no_es_salario(self):
        # ingresos / funding / ventas: no son compensacion del puesto
        self.assertFalse(
            salario.declara_salario(
                "We have raised $200 million in funding and $500 million in revenue"
            )
        )
        self.assertFalse(
            salario.declara_salario("Our masteries run from $4,000 to $6,000")
        )

    def test_ignora_texto_vacio(self):
        self.assertFalse(salario.declara_salario(None, "", "   "))

    def test_acepta_varios_textos(self):
        self.assertTrue(
            salario.declara_salario(
                "Puesto de ventas.", "La compensacion es de $2,000 USD mensuales."
            )
        )

    def test_tolera_acentos(self):
        self.assertTrue(
            salario.declara_salario("La remuneración es de $1,000 USD al mes")
        )
        self.assertTrue(
            salario.declara_salario("El salario es de 2.000.000 colones")
        )


class TestContextoSalario(unittest.TestCase):
    def test_recorta_alrededor_de_la_marca(self):
        texto = "x" * 5000 + " Compensation: USD 1,400 per month " + "y" * 5000
        contexto = salario.contexto_salario(texto)
        self.assertIsNotNone(contexto)
        self.assertIn("Compensation", contexto)
        self.assertLess(len(contexto), 2000)

    def test_centra_en_la_cifra_no_en_la_palabra(self):
        """La palabra sin cifra no debe gastar el fragmento.

        Caso real (ashby-owner, corrida 2026-11-01): "salary" aparecia en un
        parrafo de relleno y la cifra real ("$19,984,600 CRC annually") 700
        chars despues; el recorte centrado en la palabra no llegaba y el
        modelo devolvia null.
        """
        texto = (
            "Great benefits and a competitive salary discussion. "
            + "z" * 600
            + " Pay and benefits The estimated base salary for this role is"
            " $19,984,600 CRC annually. Other benefits include health coverage."
        )
        contexto = salario.contexto_salario(texto)
        self.assertIn("19,984,600", contexto)

    def test_ignora_la_marca_sin_cifra(self):
        self.assertIsNone(salario.contexto_salario("Compensation: Paid in USD"))

    def test_devuelve_none_sin_marca(self):
        self.assertIsNone(salario.contexto_salario("Un aviso sincompensacion"))

    def test_usa_el_texto_original(self):
        texto = "Compensation: USD 1,400 per month"
        self.assertEqual(salario.contexto_salario(texto), texto.strip())


class TestSalarioDeRelleno(unittest.TestCase):
    """El rango "₡1 - ₡1" de ANE es un MARCADOR, no una compensacion.

    Medido 2026-12-09 en la BD real: 19 avisos quedaron con `salary_min`
    entre 1 y 111 porque el EXTRACTOR consultaba al modelo (el `salary_raw`
    era truthy) y el modelo respondia `salary_min=1`. El contador ya sabia
    que era relleno; el extractor no. La regla vive en este modulo (fuente
    unica) para que los dos no puedan discrepar.
    """

    def test_reconoce_el_rango_de_relleno_de_ane(self):
        for texto in (
            "₡1 - ₡1",
            "₡111 - ₡111",
            "₡1 - ₡2",
            "₡1-₡1",
            "₡ 1 - ₡ 1",
        ):
            with self.subTest(texto=texto):
                self.assertTrue(salario.es_salario_de_relleno(texto))

    def test_un_salario_real_no_es_relleno(self):
        for texto in (
            "₡1000 - ₡2000",
            "₡ 625000",
            "$30,000 USD",
            "$19,984,600 CRC annually",
            None,
            "",
        ):
            with self.subTest(texto=texto):
                self.assertFalse(salario.es_salario_de_relleno(texto))

    def test_un_monto_suelto_de_1_a_3_digitos_es_relleno(self):
        """Un "$1" suelto es el mismo marcador, solo que sin el rango.

        El usuario lo explico el 2026-12-10: en muchos casos la persona que
        publico el puesto no quiso o no supo poner el salario, y el tablero
        guardo un 1. El corpus real no tiene ningun "$1" suelto, pero la
        regla debe ser correcta por si una fuente nueva lo trae.
        """
        for texto in (
            "$1",
            "$ 1",
            "€5",
            "₡111",
            "₡ 1",
        ):
            with self.subTest(texto=texto):
                self.assertTrue(salario.es_salario_de_relleno(texto))

    def test_un_monto_suelto_real_no_es_relleno(self):
        """Lo que NO debe romperse: los formatos reales de las fuentes.

        "¢ 250 mil" son 250.000 colones (salario REAL de Elempleo) y
        "₡50000 - ₡50000" son 50.000 (salario REAL de ANE). Ampliar la regla
        a los montos sueltos no puede tocar estos.
        """
        for texto in (
            "¢ 250 mil",
            "¢ 550 a 650 mil",
            "¢ 1 a 1,5 mil",
            "₡50000 - ₡50000",
            "₡1111 - ₡11111",
            "$15 USD",
            "$15",
            "$1000",
            "1000",
        ):
            with self.subTest(texto=texto):
                self.assertFalse(salario.es_salario_de_relleno(texto))

    def test_en_dolares_el_corte_es_mas_bajo_por_las_tarifas_por_hora(self):
        """$15 puede ser una tarifa POR HORA real (caso Workable medido).

        En colones 111 colones no es un salario en ninguna moneda, asi que
        ₡111 es relleno; en dolares "$15" SI puede ser real, asi que no se
        descarta. Solo un monto de 1 digito en dolares/euros es relleno.
        """
        self.assertTrue(salario.es_salario_de_relleno("$1"))
        self.assertTrue(salario.es_salario_de_relleno("€9"))
        self.assertFalse(salario.es_salario_de_relleno("$15"))
        self.assertFalse(salario.es_salario_de_relleno("€20"))
        self.assertTrue(salario.es_salario_de_relleno("₡111"))


class TestPredicadoSql(unittest.TestCase):
    def test_usa_el_mismo_regex_que_python(self):
        import re
        import sqlite3

        from jobpulse_v15 import salario as mod

        con = sqlite3.connect(":memory:")
        mod.registrar_funciones(con)
        con.execute(
            "CREATE TABLE jobs (salary_min INTEGER, salary_raw TEXT,"
            " description_raw TEXT, requirements_raw TEXT)"
        )
        filas = [
            (None, "", "Estimated base salary: $19,984,600 CRC annually", ""),
            (None, "", "We raised $200 million in funding", ""),
            (None, "", "We offer great compensation and learning programs", ""),
            (None, "", "Compensation: Paid in USD", ""),
            (None, "", "your proposed Proofreading hourly rate in USD.", ""),
            (None, "1 000 000 CRC", "", ""),
            (1000, "", "Compensation: USD 1,400 per month", ""),
        ]
        con.executemany(
            "INSERT INTO jobs VALUES (?,?,?,?)", filas
        )
        sql = mod.predicado_sql_hueco()
        ids = [r[0] for r in con.execute(f"SELECT salary_min FROM jobs WHERE {sql}")]
        # solo el aviso que declara un salario de verdad (y el que trae
        # salary_raw) quedan como hueco pendiente
        self.assertEqual(len(ids), 2)
        con.close()

    def test_el_regex_sql_es_el_de_python(self):
        import re

        from jobpulse_v15 import salario as mod

        self.assertTrue(
            re.search(
                mod._PATRON_SALARIO_Y_MONEDA,
                "Compensation: USD 1,400 per month",
                re.IGNORECASE,
            )
        )
        self.assertFalse(
            re.search(
                mod._PATRON_SALARIO_Y_MONEDA,
                "We raised $200 million in funding",
                re.IGNORECASE,
            )
        )
        self.assertFalse(
            re.search(
                mod._PATRON_SALARIO_Y_MONEDA,
                "great compensation package and continuous learning",
                re.IGNORECASE,
            )
        )

    def test_el_sql_excluye_el_salario_de_relleno(self):
        """El campo de relleno NO es un hueco pendiente: no hay dato.

        Y el TEXTO si lo es: el caso real es que la persona no supo poner
        el salario en la casilla y lo dejo en la descripcion.
        """
        import sqlite3

        from jobpulse_v15 import salario as mod

        con = sqlite3.connect(":memory:")
        mod.registrar_funciones(con)
        con.execute(
            "CREATE TABLE jobs (job_id TEXT, salary_min REAL, salary_raw TEXT,"
            " description_raw TEXT, requirements_raw TEXT)"
        )
        filas = [
            # relleno + el texto declara el salario REAL -> hueco pendiente
            ("relleno-con-texto", None, "₡1 - ₡1",
             "El salario es de $20,000 USD anuales para el puesto.", ""),
            # relleno + el texto NO declara salario -> NO es hueco
            ("relleno-sin-texto", None, "₡1 - ₡1",
             "Ofrecemos equipo de trabajo y Downtown.", ""),
            # campo vacio + el texto declara -> hueco pendiente
            ("vacio-con-texto", None, None,
             "El salario es de $20,000 USD anuales para el puesto.", ""),
            # campo real -> no hay hueco
            ("campo-real", 500000.0, "₡50000 - ₡50000",
             "El salario es de $20,000 USD anuales para el puesto.", ""),
        ]
        con.executemany("INSERT INTO jobs VALUES (?,?,?,?,?)", filas)
        sql = mod.predicado_sql_hueco()
        ids = {
            r[0]
            for r in con.execute(f"SELECT job_id FROM jobs WHERE {sql}")
        }
        self.assertEqual(ids, {"relleno-con-texto", "vacio-con-texto"})
        con.close()

    def test_sql_y_python_coinciden_sobre_el_relleno(self):
        """La funcion ES_RELLENO_SALARIO usa la MISMA regla que Python."""
        import sqlite3

        from jobpulse_v15 import salario as mod

        con = sqlite3.connect(":memory:")
        mod.registrar_funciones(con)
        casos = [
            "₡1 - ₡1",
            "₡111 - ₡111",
            "₡1 - ₡2",
            "$1",
            "€5",
            "$15",
            "¢ 250 mil",
            "₡50000 - ₡50000",
            "$15 USD",
            None,
        ]
        for texto in casos:
            con.execute("CREATE TABLE IF NOT EXISTS t (v TEXT)")
            con.execute("DELETE FROM t")
            con.execute("INSERT INTO t VALUES (?)", (texto,))
            sql = con.execute("SELECT ES_RELLENO_SALARIO(v) FROM t").fetchone()[0]
            with self.subTest(texto=texto):
                self.assertEqual(
                    bool(sql), mod.es_salario_de_relleno(texto)
                )
        con.close()


if __name__ == "__main__":
    unittest.main()
