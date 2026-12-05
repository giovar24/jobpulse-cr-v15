# -*- coding: utf-8 -*-
"""Tests del catalogo geografico de Costa Rica (``ubicaciones_cr``).

La jerarquia es **pais -> provincia -> canton -> distrito** (de mayor a
menor) y el ULTIMO recurso para los campos de ciudad que la ubicacion no
resuelve es la tabla de lugares leida del TEXTO del aviso.
"""

import unittest

from jobpulse_v15 import ubicaciones_cr as u
from jobpulse_v15.workday import WorkdayFetcher


class TestCatalogo(unittest.TestCase):
    """La semilla se carga completa y sin ambiguedades."""

    def test_catalogo_completo(self):
        self.assertEqual(len(u.provincias()), 7)
        self.assertEqual(len(u.cantones_unicos()), 84)
        self.assertGreaterEqual(len(u.distritos_unicos()), 350)

    def test_resolver_respeta_el_orden_de_mayor_a_menor(self):
        # Primero la provincia, despues el canton y al final el distrito.
        self.assertEqual(u.resolver("San Jose")[0], u.NIVEL_PROVINCIA)
        self.assertEqual(u.resolver("Grecia")[0], u.NIVEL_CANTON)
        self.assertEqual(u.resolver("Ulloa")[0], u.NIVEL_DISTRITO)

    def test_canton_deduce_la_provincia(self):
        self.assertEqual(
            u.resolver("Grecia"), (u.NIVEL_CANTON, "Alajuela", "Grecia", "Grecia")
        )

    def test_nombre_ambiguo_entre_canton_y_distrito(self):
        # "Belen" es canton en Heredia y distrito en Guanacaste: sin contexto
        # no se decide (no se adivina).
        self.assertEqual(len(u.candidatos("Belen")), 2)
        self.assertIsNone(u.resolver_direccion("Belen, Costa Rica")["region"])
        # Con la provincia nombrada, si se decide.
        self.assertEqual(
            u.resolver_direccion("Belen, Heredia"),
            {"city": "Belén", "region": "Heredia"},
        )

    def test_distrito_deduce_canton_y_provincia(self):
        self.assertEqual(
            u.resolver("Ulloa"),
            (u.NIVEL_DISTRITO, "Heredia", "Heredia", "Ulloa"),
        )

    def test_lugar_desconocido_no_se_resuelve(self):
        self.assertIsNone(u.resolver("Ultra Park II"))
        self.assertIsNone(u.resolver("Lagunilla"))


class TestHuecosRecuperables(unittest.TestCase):
    """Qué ubicaciones pueden llenar ``city``/``region`` (sin adivinar)."""

    def test_nombra_canton_solo_con_lugar_concreto(self):
        # "Belén" es cantón (Heredia) y distrito (Guanacaste): es un lugar.
        self.assertTrue(u.nombra_canton("Belen, Costa Rica"))
        self.assertTrue(u.nombra_canton("San Carlos"))
        # Una provincia sola no da ciudad: el prompt devuelve city=null.
        self.assertFalse(u.nombra_canton("Heredia, Costa Rica"))
        self.assertFalse(u.nombra_canton("Heredia Costa Rica"))
        self.assertFalse(u.nombra_canton("Alajuela"))
        # País, modalidad y texto sin lugar tampoco.
        self.assertFalse(u.nombra_canton("Costa Rica"))
        self.assertFalse(u.nombra_canton("Remote"))
        self.assertFalse(u.nombra_canton("Oficina Central"))
        self.assertFalse(u.nombra_canton(None))

    def test_provincias_posibles(self):
        self.assertEqual(u.provincias_posibles("Alajuela"), {"Alajuela"})
        # "Belén" es ambiguo: se devuelven las dos provincias posibles.
        self.assertEqual(
            u.provincias_posibles("Belen"), {"Heredia", "Guanacaste"}
        )
        self.assertEqual(u.provincias_posibles("Costa Rica"), set())
        self.assertEqual(u.provincias_posibles("Lagunilla"), set())
        self.assertEqual(u.provincias_posibles(None), set())


class TestResolverDireccion(unittest.TestCase):
    """La resolucion de una ubicacion completa."""

    def resolver(self, texto, **kwargs):
        return u.resolver_direccion(texto, **kwargs)

    def test_provincia_nombrada_es_cierta(self):
        self.assertEqual(
            self.resolver("San Jose, Costa Rica"),
            {"city": None, "region": "San José"},
        )

    def test_canton_nombrado_da_ciudad_y_provincia(self):
        self.assertEqual(
            self.resolver("Grecia, Costa Rica"),
            {"city": "Grecia", "region": "Alajuela"},
        )

    def test_distrito_ambiguo_se_desambigua_con_el_canton(self):
        # "San Antonio" aparece en 8 distritos: el canton "Belen" lo fija.
        self.assertEqual(
            self.resolver("San Antonio, Belen, Heredia, Costa Rica"),
            {"city": "San Antonio", "region": "Heredia"},
        )

    def test_lugar_ambiguo_sin_canton_no_inventa_provincia(self):
        # "Lagunilla" no esta en la division territorial: no se adivina.
        self.assertEqual(
            self.resolver("Lagunilla, Costa Rica"),
            {"city": "Lagunilla", "region": None},
        )

    def test_jerarquia_completa(self):
        self.assertEqual(
            self.resolver("San Antonio, Belen, Heredia, Costa Rica"),
            {"city": "San Antonio", "region": "Heredia"},
        )
        self.assertEqual(
            self.resolver("Tres Rios, La Union, Cartago, Costa Rica"),
            {"city": "Tres Ríos", "region": "Cartago"},
        )

    def test_la_repeticion_es_el_idioma_ciudad_canton_pais(self):
        # "Heredia, Heredia, Costa Rica" = ciudad, canton, pais: la repeticion
        # desambigua el nombre homonimo de la provincia.
        self.assertEqual(
            self.resolver("Heredia, Heredia, Costa Rica"),
            {"city": "Heredia", "region": "Heredia"},
        )
        self.assertEqual(
            self.resolver("San José, San José, Costa Rica"),
            {"city": "San José", "region": "San José"},
        )
        self.assertEqual(
            self.resolver("San Jose-San Jose-Costa Rica"),
            {"city": "San José", "region": "San José"},
        )
        # Sin repetir no se adivina.
        self.assertEqual(
            self.resolver("Alajuela, Costa Rica"),
            {"city": None, "region": "Alajuela"},
        )

    def test_la_provincia_vale_aunque_venga_pegada(self):
        # "Belen Heredia" sin coma: la provincia sigue siendo cierta.
        self.assertEqual(
            self.resolver("HCLTech, Belen Heredia."),
            {"city": None, "region": "Heredia"},
        )
        self.assertEqual(
            self.resolver("Costa Rica-Cartago-Wet Plant"),
            {"city": None, "region": "Cartago"},
        )

    def test_lugares_de_provincias_distintas_no_son_ciudad(self):
        # "Gravilias" (San Jose) + "Tres Rios" (Cartago) no es una ciudad.
        for texto in ("Gravilias Tres Rios", "Sucursal Toyota Zapote",
                      "El Lagar Barrio Cuba"):
            with self.subTest(texto=texto):
                self.assertIsNone(self.resolver(texto)["city"])

    def test_el_ruido_no_es_ciudad(self):
        casos = {

            "Costa Rica Remote": (None, None),
            "Global Service Center- Costa Rica": (None, None),
            "Costa Rica-Cartago-Wet Plant": (None, "Cartago"),
            "San Jose, Costa Rica Local Office": (None, "San José"),
            "San Jose, Central, Costa Rica": (None, "San José"),
        }
        for texto, (ciudad, provincia) in casos.items():
            with self.subTest(texto=texto):
                resultado = self.resolver(texto)
                self.assertEqual(resultado["city"], ciudad)
                self.assertEqual(resultado["region"], provincia)

    def test_acepta_cualquier_separador(self):
        for texto in (
            "Grecia, Costa Rica",
            "Grecia - Costa Rica",
            "Grecia / Costa Rica",
            "Grecia_Costa Rica",
            "Grecia Costa Rica",
        ):
            with self.subTest(texto=texto):
                self.assertEqual(
                    self.resolver(texto),
                    {"city": "Grecia", "region": "Alajuela"},
                )


class TestTablaDeLugares(unittest.TestCase):
    """El ULTIMO recurso: un lugar conocido nombrado en el TEXTO del aviso."""

    TEXTO_ULTRA = (
        "Benefits: This is a hybrid position based in Ultra Park II, "
        "Lagunilla (Heredia). On-site presence is required only when necessary."
    )
    TEXTO_AFZ = "You will be based at our office in AFZ, Heredia on Mondays."

    def test_ultra_park_da_lagunilla_heredia(self):
        self.assertEqual(
            u.resolver_lugar(self.TEXTO_ULTRA),
            ("Ultra Park II", "Lagunilla", "Heredia"),
        )

    def test_afz_da_lagunilla_heredia(self):
        self.assertEqual(
            u.resolver_lugar(self.TEXTO_AFZ),
            ("AFZ", "Lagunilla", "Heredia"),
        )

    def test_el_texto_resuelve_lo_que_la_ubicacion_no(self):
        self.assertEqual(
            u.resolver_direccion(
                "Global Service Center- Costa Rica",
                descripcion=self.TEXTO_ULTRA,
                work_mode="hybrid",
            ),
            {"city": "Lagunilla", "region": "Heredia"},
        )

    def test_no_se_aplica_a_los_trabajos_remotos(self):
        # Un aviso remoto no tiene sede que resolver.
        self.assertEqual(
            u.resolver_direccion(
                "Costa Rica", descripcion=self.TEXTO_ULTRA, work_mode="remote"
            ),
            {"city": None, "region": None},
        )

    def test_no_se_aplica_si_el_texto_dice_remoto(self):
        self.assertEqual(
            u.resolver_direccion(
                "Costa Rica",
                descripcion="This is a fully remote position. " + self.TEXTO_ULTRA,
            ),
            {"city": None, "region": None},
        )

    def test_no_contradice_la_provincia_ya_resuelta(self):
        # El texto habla de Heredia, pero la ubicacion dice Alajuela: no se
        # pisa la provincia ya conocida.
        self.assertEqual(
            u.resolver_direccion(
                "Costa Rica - Alajuela",
                descripcion=self.TEXTO_ULTRA,
                work_mode="hybrid",
            ),
            {"city": None, "region": "Alajuela"},
        )

    def test_lugares_ambiguos_no_se_eligen(self):
        texto = "You will rotate between Ultra Park II (Heredia) and Coyol (Alajuela)."
        self.assertIsNone(u.resolver_lugar(texto))


class TestRuido(unittest.TestCase):
    def test_ciudad_basura(self):
        self.assertTrue(u.ciudad_es_basura("GCG_Costa Rica_San Jose"))
        self.assertTrue(u.ciudad_es_basura("Costa Rica"))
        self.assertFalse(u.ciudad_es_basura("Heredia"))
        self.assertFalse(u.ciudad_es_basura(None))

    def test_descriptores_no_son_ciudad(self):
        self.assertFalse(u.es_ciudad_plausible("Central"))
        self.assertFalse(u.es_ciudad_plausible("Ciudad del Este"))
        self.assertFalse(u.es_ciudad_plausible("Local Office"))
        self.assertTrue(u.es_ciudad_plausible("Lagunilla"))

    def test_solo_costa_rica(self):
        self.assertTrue(u.es_costa_rica("CR", "Costa Rica"))
        self.assertTrue(u.es_costa_rica("CRI", "Costa Rica"))
        self.assertFalse(u.es_costa_rica("MX", "Mexico"))
        self.assertFalse(u.es_costa_rica("CR", "Mexico"))


class TestCiudadNoValida(unittest.TestCase):
    """Lo que NO es una ciudad: planta, sede, pais o nombre de la empresa.

    Bug corregido el 2026-11-01: en la corrida por la UI quedaron 9 avisos
    con ciudad basura ("BSC" x5, "Dry Plant", "LifeSync Amphenol" x2,
    "Brazil"): o la daba el adaptador, o la devolvia la IA, y el
    ``COALESCE`` de los UPDATE la conservaba para siempre.
    """

    def test_planta_y_sede_no_son_ciudad(self):
        self.assertFalse(u.es_ciudad_plausible("Dry Plant"))
        self.assertFalse(u.es_ciudad_plausible("BSC"))
        self.assertTrue(u.ciudad_es_basura("Dry Plant"))
        self.assertTrue(u.ciudad_es_basura("BSC"))

    def test_pais_no_es_ciudad(self):
        self.assertFalse(u.es_ciudad_plausible("Brazil"))
        self.assertFalse(u.es_ciudad_plausible("Mexico"))
        self.assertTrue(u.ciudad_es_basura("Brazil"))
        self.assertEqual(
            u.resolver_direccion("Brazil (Remote)", descripcion=""),
            {"city": None, "region": None},
        )

    def test_ciudad_ambigua_con_region_no_es_basura(self):
        """La region guardada desambigua el nombre: no se borra la ciudad.

        Regresion (2026-11-27): ``location normalize`` borraba "Santa Cruz"
        (Guanacaste) y "Zapote" (Alajuela) porque el nombre existe en varias
        provincias, aunque la region ya dijera cual era.
        """
        self.assertFalse(u.ciudad_es_basura("Santa Cruz", "Guanacaste"))
        self.assertFalse(u.ciudad_es_basura("Zapote", "Alajuela"))
        # Sin region que desambigue, sigue siendo basura (no se adivina).
        self.assertTrue(u.ciudad_es_basura("Santa Cruz"))
        self.assertTrue(u.ciudad_es_basura("Gravilias Tres Rios"))

    def test_pais_homonimo_no_es_ciudad(self):
        """Un distrito llamado como un pais no convierte un aviso de fuera."""
        self.assertEqual(
            u.resolver_direccion("Godofredo Viana, Maranhão, Brasil"),
            {"city": None, "region": None},
        )

    def test_nombre_de_empresa_no_es_ciudad(self):
        self.assertTrue(
            u.coincide_con_empresa("LifeSync Amphenol", "LifeSync - Amphenol")
        )
        self.assertFalse(u.coincide_con_empresa("Heredia", "HCLTech"))
        self.assertFalse(u.coincide_con_empresa(None, "HCLTech"))
        self.assertTrue(
            u.ciudad_es_basura("LifeSync Amphenol", None, "LifeSync - Amphenol")
        )

    def test_resolver_descarta_el_nombre_de_la_empresa(self):
        self.assertEqual(
            u.resolver_direccion(
                "LifeSync Amphenol Costa Rica",
                descripcion="",
                empresa="LifeSync - Amphenol",
            ),
            {"city": None, "region": None},
        )

    def test_ciudad_es_valida(self):
        self.assertTrue(u.ciudad_es_valida("Heredia"))
        self.assertTrue(u.ciudad_es_valida("San Antonio", "Heredia"))
        self.assertTrue(u.ciudad_es_valida("Lagunilla"))
        self.assertFalse(u.ciudad_es_valida("BSC"))
        self.assertFalse(u.ciudad_es_valida("Dry Plant"))
        self.assertFalse(u.ciudad_es_valida("Brazil"))
        self.assertFalse(u.ciudad_es_valida(None))
        self.assertFalse(
            u.ciudad_es_valida("LifeSync Amphenol", None, "LifeSync - Amphenol")
        )

    def test_region_debe_ser_provincia(self):
        self.assertTrue(u.es_provincia_valida("Heredia"))
        self.assertTrue(u.es_provincia_valida("San José"))
        self.assertFalse(u.es_provincia_valida("Costa Rica"))
        self.assertFalse(u.es_provincia_valida("Remote"))
        self.assertFalse(u.es_provincia_valida(None))


class TestAdaptadorWorkday(unittest.TestCase):
    """El adaptador de Workday usa el catalogo compartido."""

    def test_otro_pais_no_se_normaliza(self):
        self.assertEqual(
            WorkdayFetcher.normalize_location("Alajuela, Costa Rica", "MX", "Mexico"),
            {"city": None, "region": None},
        )

    def test_delega_en_el_catalogo(self):
        self.assertEqual(
            WorkdayFetcher.normalize_location("Grecia, Costa Rica", "CR", "Costa Rica"),
            {"city": "Grecia", "region": "Alajuela"},
        )


if __name__ == "__main__":
    unittest.main()
