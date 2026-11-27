# -*- coding: utf-8 -*-
"""Tests de la extracción de skills del CV (Fase A: reglas + IA + mapeo).

Modulos cubiertos:
- ``mapeo_conceptos``: texto -> codigo canonico (estrategias y alias).
- ``vocabulario``: contexto canonico para el prompt de la IA.
- ``extraccion_perfil``: la cadena completa (reglas + IA + mapeo + resolver).
- ``cv_ia``: el saneo de la respuesta y el recorte del CV.

Ninguno de estos tests llama a la IA real (ni a la red): la IA se simula
con un cliente falso que devuelve una respuesta preparada.
"""
from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jobpulse_v15 import conceptos
from jobpulse_v15.candidate_profile import read_cv_text
from jobpulse_v15.cv_ia import (
    _habilidades,
    _recorta_habilidades,
    sanea_harvard,
)
from jobpulse_v15.extraccion_perfil import HechoPropuesto, extrae_perfil
from jobpulse_v15.mapeo_conceptos import (
    ALIAS,
    ALIAS_NORMALIZADO,
    MapeadorConceptos,
    Propuesta,
    _formas_alias,
    resuelve_fact,
)
from jobpulse_v15.vocabulario import carga_vocabulario, contexto_vocabulario


CV_TEXTO = """Giovanni Vargas Cruz
San Pablo, Heredia, Costa Rica

## Wyde Corporation - IT Contract Analyst
* Conducted compliance review of international IT leasing contracts.
* Generated structured Excel reports to support reconciliation.

### Competencies Demonstrated in This Role
* Active Directory Administration
* SAP Reporting (basic functional use)
* Advanced Excel Reporting
* Ticketing & Case Documentation
* Identity & Access Management (IAM)

## IBM / Kyndryl - Service Desk Analyst
* Managed user account administration in Active Directory.
* Administered basic Microsoft 365 services.

### Competencies Demonstrated
* SQL Querying (Transaction Validation)
* Windows Server Troubleshooting
* Incident Management

## Estudios
Bachiller en Educacion Media - MEP
Diplomado en Electronica - INTEC
Idiomas: Ingles (Profesional), Espanol (Bilingue)
"""


def _crear_taxonomia(con: sqlite3.Connection) -> None:
    """Taxonomia minima: las variantes que usa el CV de prueba."""
    variantes = [
        ("skill", "active directory", "active-directory"),
        ("skill", "active-directory", "active-directory"),
        ("skill", "sap", "sap"),
        ("skill", "excel", "excel"),
        ("skill", "incident-response", "incident-response"),
        ("skill", "incident management", "incident-response"),
        ("skill", "gestion-identidades", "gestion-identidades"),
        ("skill", "identity and access management", "gestion-identidades"),
        ("skill", "sql", "sql"),
        ("skill", "windows", "windows"),
        ("skill", "support", "soporte-tecnico"),
        ("skill", "soporte-tecnico", "soporte-tecnico"),
        ("skill", "crm", "crm"),
        ("skill", "comunicacion", "comunicacion"),
        ("skill", "data-validation", "data-validation"),
        ("skill", "analisis-de-datos", "analisis-de-datos"),
        ("skill", "metricas", "metricas"),
        ("skill", "regulatory compliance", "regulatory-compliance"),
        ("skill", "controles internos", "controles-internos"),
        ("skill", "activos fijos", "activos-fijos"),
        ("skill", "inventarios", "inventarios"),
        ("skill", "documentation", "documentation"),
        ("skill", "sistemas-operativos", "sistemas-operativos"),
        ("skill", "incident response", "incident-response"),
        ("skill", "gestion-tickets", "gestion-tickets"),
        ("language", "ingles", "ingles"),
        ("language", "espanol", "espanol"),
        ("education", "educacion-secundaria", "educacion-secundaria"),
        ("education", "educacion-tecnica", "educacion-tecnica"),
        ("education", "bachiller", "educacion-secundaria"),
        ("education", "diplomado", "educacion-tecnica"),
    ]
    con.executemany(
        "INSERT INTO concepto (categoria, variante, codigo_canonico, activa) "
        "VALUES (?, ?, ?, 1)",
        variantes,
    )
    con.commit()


class _ClienteFalso:
    """Cliente IA simulado: devuelve respuestas preparadas, sin red."""

    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.llamadas = 0
        self.tokens_in = 0
        self.tokens_out = 0

    async def chat_json(self, messages, **kwargs):
        self.llamadas += 1
        if not self.respuestas:
            return {"cv": {}}
        return self.respuestas.pop(0)


class TestMapeoConceptos(unittest.TestCase):
    """Texto redactado -> codigo canonico de la taxonomia."""

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.con = sqlite3.connect(":memory:")
        self.con.row_factory = sqlite3.Row
        self.con.execute(
            "CREATE TABLE concepto (categoria TEXT, variante TEXT, "
            "codigo_canonico TEXT, activa INTEGER DEFAULT 1)"
        )
        _crear_taxonomia(self.con)
        self.mapeador = MapeadorConceptos(self.con)

    def tearDown(self):
        self.con.close()
        self.temp.cleanup()

    def test_exacta_gana(self):
        p = self.mapeador.propone("skill", "sap")
        self.assertIsNotNone(p)
        self.assertEqual(p.codigo_canonico, "sap")
        self.assertEqual(p.estrategia, "EXACTA")

    def test_slug_espacios_guiones(self):
        p = self.mapeador.propone("skill", "active-directory")
        self.assertEqual(p.codigo_canonico, "active-directory")

    def test_sufijo_de_rol(self):
        """'X Administration' -> la base sin el rol."""
        p = self.mapeador.propone("skill", "active directory administration")
        self.assertIsNotNone(p)
        self.assertEqual(p.codigo_canonico, "active-directory")
        self.assertEqual(p.estrategia, "SUFIJO")

    def test_texto_libre_sin_codigo_devuelve_none(self):
        self.assertIsNone(self.mapeador.propone("skill", "capacidad de Learned"))

    def test_categoria_no_concepto_devuelve_none(self):
        self.assertIsNone(self.mapeador.propone("experience", "5 years"))

    def test_alias_curado(self):
        p = self.mapeador.propone("skill", "ticketing and case documentation")
        self.assertIsNotNone(p)
        self.assertEqual(p.codigo_canonico, "incident-response")

    def test_alias_clave_con_conector_y_ampersand(self):
        """Las claves de ``ALIAS`` se normalizan igual que el texto.

        Antes, "Lifecycle & Leasing Controls" normalizaba a "lifecycle
        leasing controls" pero la clave estaba escrita "lifecycle and leasing
        controls": el alias era **inalcanzable** (14 de 49 lo eran).
        """
        p = self.mapeador.propone("skill", "Lifecycle & Leasing Controls")
        self.assertIsNotNone(p)
        self.assertEqual(p.codigo_canonico, "controles-internos")
        self.assertEqual(p.estrategia, "ALIAS")

    def test_alias_con_puntos(self):
        """"U.S." se normaliza a "u.s."; el alias usa "u s": hay que unirlos."""
        p = self.mapeador.propone("skill", "U.S. Banking Compliance Awareness")
        self.assertIsNotNone(p)
        self.assertEqual(p.codigo_canonico, "regulatory-compliance")

    def test_alias_con_parentesis_se_descartan(self):
        """El texto entre parentesis no forma parte de la identidad."""
        p = self.mapeador.propone("skill", "KPI & Quality Score Performance (>85%)")
        self.assertIsNotNone(p)
        self.assertEqual(p.codigo_canonico, "metricas")
        p = self.mapeador.propone("skill", "End-User Support (Tier 1)")
        self.assertIsNotNone(p)
        self.assertEqual(p.codigo_canonico, "soporte-tecnico")

    def test_alias_sql_querying(self):
        """'sql querying' no cae en la subcadena 'sql' (filtro de una palabra)."""
        p = self.mapeador.propone("skill", "SQL Querying (Transaction Validation)")
        self.assertIsNotNone(p)
        self.assertEqual(p.codigo_canonico, "sql")

    def test_subcadena_no_confunde_ms_access(self):
        """'access' dentro de 'ms access' NO debe ganar: la variante
        completa es la que manda.

        Con el alias curado, "Access & Permissions Management" resuelve a
        ``gestion-identidades``; lo que este test protege es que **nunca**
        caiga en ``ms-access`` por la subcadena "access".
        """
        self.con.execute(
            "INSERT INTO concepto (categoria, variante, codigo_canonico, activa) "
            "VALUES ('skill', 'ms access', 'ms-access', 1)"
        )
        self.con.commit()
        mapeador = MapeadorConceptos(self.con)
        p = mapeador.propone("skill", "access and permissions management")
        self.assertIsNotNone(p)
        self.assertEqual(p.codigo_canonico, "gestion-identidades")
        self.assertNotEqual(p.codigo_canonico, "ms-access")

    def test_subcadena_usa_la_variante_mas_larga_valida(self):
        """'sql server' gana sobre 'sql' (la variante completa manda)."""
        self.con.execute(
            "INSERT INTO concepto (categoria, variante, codigo_canonico, activa) "
            "VALUES ('skill', 'sql server', 'sql-server', 1)"
        )
        self.con.commit()
        mapeador = MapeadorConceptos(self.con)
        p = mapeador.propone("skill", "sql server administration")
        self.assertIsNotNone(p)
        self.assertEqual(p.codigo_canonico, "sql-server")

    def test_propuesta_es_inmutable(self):
        p = Propuesta("sap", "EXACTA", 1.0, "sap")
        with self.assertRaises(Exception):
            p.codigo_canonico = "otro"  # type: ignore[misc]


class TestAliasCurados(unittest.TestCase):
    """Guardas de ``ALIAS``: una clave inalcanzable es un alias muerto.

    El mapeador busca el texto **normalizado** (sin conectores, sin
    parentesis), asi que una clave escrita de otra forma nunca coincide. Esto
    se colo en 14 de 49 claves (medido 2026-11-27) y no se notaba porque el
    hecho simplemente quedaba sin codigo (el motor lo ignora en silencio).
    """

    def test_todas_las_claves_son_alcanzables(self):
        for clave, codigo in ALIAS.items():
            formas = _formas_alias(clave)
            encontrados = [ALIAS_NORMALIZADO.get(f) for f in formas]
            self.assertIn(
                codigo,
                encontrados,
                f"clave de ALIAS inalcanzable: {clave!r} -> {formas}",
            )

    def test_sin_colisiones_entre_claves(self):
        """Dos claves no pueden normalizar a la misma forma con codigos distintos."""
        vistos: dict[str, str] = {}
        for clave, codigo in ALIAS.items():
            for forma in _formas_alias(clave):
                previo = vistos.get(forma)
                self.assertIn(
                    previo,
                    (None, codigo),
                    f"{clave!r} y otra clave chocan en {forma!r}",
                )
                vistos[forma] = codigo


class TestResolucionFact(unittest.TestCase):
    """``resuelve_fact`` es el post-proceso UNICO (extraccion y comparativa)."""

    def setUp(self):
        self.con = sqlite3.connect(":memory:")
        self.con.row_factory = sqlite3.Row
        self.con.execute(
            "CREATE TABLE concepto (categoria TEXT, variante TEXT, "
            "codigo_canonico TEXT, activa INTEGER DEFAULT 1)"
        )
        _crear_taxonomia(self.con)
        self.mapeador = MapeadorConceptos(self.con)

    def tearDown(self):
        self.con.close()

    def test_value_code_canonico_va_directo(self):
        codigo, estrategia, _conf = resuelve_fact(
            self.mapeador, {"category": "skill", "value_code": "sap"}
        )
        self.assertEqual(codigo, "sap")
        self.assertEqual(estrategia, "DIRECTO")

    def test_value_text_libre_pasa_por_el_mapeo(self):
        """La comparativa debe medir lo MISMO que la extraccion: con mapeo."""
        codigo, estrategia, _conf = resuelve_fact(
            self.mapeador,
            {
                "category": "skill",
                "value_code": "Lifecycle & Leasing Controls",
                "value_text": "Lifecycle & Leasing Controls",
            },
        )
        self.assertEqual(codigo, "controles-internos")
        self.assertEqual(estrategia, "ALIAS")

    def test_categoria_no_motor_devuelve_none(self):
        codigo, estrategia, conf = resuelve_fact(
            self.mapeador,
            {"category": "experience", "value_text": "Soporte Tecnico"},
        )
        self.assertIsNone(codigo)
        self.assertIsNone(estrategia)
        self.assertEqual(conf, 0.0)

    def test_comparativa_usa_el_mismo_post_proceso(self):
        """``cv_comparativa._marcar_resolubles`` marca resolubles con el mapeo."""
        from jobpulse_v15.cv_comparativa import _marcar_resolubles

        datos = _marcar_resolubles(
            self.con,
            [
                {
                    "category": "skill",
                    "value_code": "Lifecycle & Leasing Controls",
                    "value_text": "Lifecycle & Leasing Controls",
                },
                {
                    "category": "skill",
                    "value_code": "capacidad inventada",
                    "value_text": "capacidad inventada",
                },
            ],
        )
        por_texto = {d.value_text: d for d in datos}
        self.assertTrue(por_texto["Lifecycle & Leasing Controls"].resoluble)
        self.assertEqual(
            por_texto["Lifecycle & Leasing Controls"].codigo_canonico,
            "controles-internos",
        )
        self.assertFalse(por_texto["capacidad inventada"].resoluble)


class TestVocabulario(unittest.TestCase):
    """El contexto canonico que se mete en el prompt."""

    def setUp(self):
        self.con = sqlite3.connect(":memory:")
        self.con.row_factory = sqlite3.Row
        self.con.execute(
            "CREATE TABLE concepto (categoria TEXT, variante TEXT, "
            "codigo_canonico TEXT, activa INTEGER DEFAULT 1)"
        )
        self.con.execute(
            "CREATE TABLE job_requirements (category TEXT, codigo_canonico TEXT)"
        )
        _crear_taxonomia(self.con)
        self.con.execute(
            "INSERT INTO job_requirements (category, codigo_canonico) "
            "VALUES ('skill', 'sap')"
        )
        self.con.execute(
            "INSERT INTO job_requirements (category, codigo_canonico) "
            "VALUES ('skill', 'excel')"
        )
        self.con.commit()

    def tearDown(self):
        self.con.close()

    def test_carga_variantes_por_codigo(self):
        vocabulario = carga_vocabulario(self.con, "skill")
        self.assertIn("sap", vocabulario.codigos)
        self.assertIn("excel", vocabulario.codigos)

    def test_solo_codigos_en_uso_filtra(self):
        completo = carga_vocabulario(self.con, "skill", solo_codigos_en_uso=False)
        filtrado = carga_vocabulario(self.con, "skill", solo_codigos_en_uso=True)
        self.assertGreater(completo.total, filtrado.total)
        self.assertEqual(filtrado.total, 2)

    def test_para_prompt_incluye_codigo_y_variantes(self):
        texto = contexto_vocabulario(self.con, "skill")
        self.assertIn("sap", texto)
        self.assertIn("excel", texto)

    def test_categoria_sin_tabla_devuelve_vacio(self):
        self.assertEqual(carga_vocabulario(self.con, "license").total, 0)


class TestSaneoHabilidades(unittest.TestCase):
    """El saneo acepta las dos formas de habilidades."""

    def test_acepta_lista_de_strings(self):
        resultado = sanea_harvard({"cv": {"habilidades": ["Excel", "SAP"]}})
        habilidades = resultado["cv"]["habilidades"]
        self.assertEqual(len(habilidades), 2)
        self.assertEqual(habilidades[0]["nombre"], "Excel")
        self.assertIsNone(habilidades[0]["codigo"])

    def test_acepta_lista_de_dicts_con_codigo(self):
        resultado = sanea_harvard(
            {"cv": {"habilidades": [{"nombre": "Excel", "codigo": "excel"}]}}
        )
        habilidades = resultado["cv"]["habilidades"]
        self.assertEqual(habilidades[0]["codigo"], "excel")

    def test_descarta_entradas_vacias(self):
        resultado = sanea_harvard(
            {"cv": {"habilidades": [{"nombre": ""}, {"nombre": "Excel"}]}}
        )
        self.assertEqual(len(resultado["cv"]["habilidades"]), 1)

    def test_no_lanza_con_basura(self):
        resultado = sanea_harvard({"cv": {"habilidades": "basura"}})
        self.assertIsInstance(resultado["cv"]["habilidades"], list)


class TestRecorteHabilidades(unittest.TestCase):
    """El recorte del CV para la llamada de habilidades."""

    def test_cv_corto_no_se_recorta(self):
        texto = "corto"
        self.assertEqual(_recorta_habilidades(texto), texto)

    def test_cv_largo_prioriza_secciones_de_competencias(self):
        largo = "\n".join(["linea de relleno " * 10 for _ in range(400)])
        largo += "\n### Competencies Demonstrated\n* Active Directory Administration\n"
        recortado = _recorta_habilidades(largo)
        self.assertLessEqual(len(recortado), 9000)
        self.assertIn("Active Directory", recortado)


class TestExtraccionPerfil(unittest.TestCase):
    """La cadena completa: reglas + IA + mapeo + resolver."""

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.ruta = Path(self.temp.name) / "cv.md"
        self.ruta.write_text(CV_TEXTO, encoding="utf-8")
        self.con = sqlite3.connect(":memory:")
        self.con.row_factory = sqlite3.Row
        self.con.execute(
            "CREATE TABLE concepto (categoria TEXT, variante TEXT, "
            "codigo_canonico TEXT, activa INTEGER DEFAULT 1)"
        )
        _crear_taxonomia(self.con)

    def tearDown(self):
        self.con.close()
        self.temp.cleanup()

    def test_solo_reglas_no_llama_a_la_ia(self):
        cliente = _ClienteFalso([])
        propuesta = extrae_perfil(
            self.con, str(self.ruta), cliente_factory=lambda: cliente,
            usar_ia=False,
        )
        self.assertEqual(cliente.llamadas, 0)
        self.assertIsNotNone(propuesta)

    def test_la_ia_aporta_hechos_resolubles(self):
        """La IA devuelve codigos: el resolver los confirma."""
        respuestas = [
            {"cv": {"nombre": "Giovanni", "habilidades": []}},
            {"cv": {"habilidades": [
                {"nombre": "Active Directory Administration", "codigo": "active-directory"},
                {"nombre": "ServiceNow", "codigo": "servicenow"},
            ]}},
        ]
        cliente = _ClienteFalso(respuestas)
        propuesta = extrae_perfil(
            self.con, str(self.ruta), cliente_factory=lambda: cliente
        )
        self.assertEqual(cliente.llamadas, 2)
        codigos = {h.codigo_canonico for h in propuesta.hechos}
        # 'servicenow' NO esta en la taxonomia de prueba -> se descarta.
        self.assertIn("active-directory", codigos)
        self.assertNotIn("servicenow", codigos)

    def test_deduplica_por_codigo_canonico(self):
        """Dos textos que resuelven al mismo codigo = UN hecho."""
        respuestas = [
            {"cv": {"habilidades": []}},
            {"cv": {"habilidades": [
                {"nombre": "Excel", "codigo": "excel"},
                {"nombre": "Excel avanzado", "codigo": "excel"},
            ]}},
        ]
        cliente = _ClienteFalso(respuestas)
        propuesta = extrae_perfil(
            self.con, str(self.ruta), cliente_factory=lambda: cliente
        )
        excel = [h for h in propuesta.hechos if h.codigo_canonico == "excel"]
        self.assertEqual(len(excel), 1)

    def test_hechos_de_categoria_motor_sin_codigo_no_son_utiles(self):
        respuestas = [
            {"cv": {"habilidades": []}},
            {"cv": {"habilidades": [
                {"nombre": "Cosa inventada del CV", "codigo": None},
            ]}},
        ]
        cliente = _ClienteFalso(respuestas)
        propuesta = extrae_perfil(
            self.con, str(self.ruta), cliente_factory=lambda: cliente
        )
        sin_codigo = [h for h in propuesta.hechos if h.category == "skill"]
        for hecho in sin_codigo:
            self.assertFalse(hecho.util_para_el_motor)

    def test_la_ia_fallando_no_rompe_las_reglas(self):
        class _Roto:
            async def chat_json(self, *args, **kwargs):
                raise RuntimeError("IA caida")

        propuesta = extrae_perfil(
            self.con, str(self.ruta), cliente_factory=lambda: _Roto()
        )
        # El aviso del fallo queda VISIBLE (no se traga en silencio).
        self.assertTrue(any("IA fallo" in a for a in propuesta.avisos))
        self.assertIn("error", propuesta.metricas.get("ia", {}))

    def test_cv_md_se_lee(self):
        texto = read_cv_text(str(self.ruta))
        self.assertIn("Active Directory", texto)


class TestComoFact(unittest.TestCase):
    """``como_fact`` debe llevar el codigo canonico a ``value_code``.

    El repositorio re-resuelve SOLO ``value_code``; si se guarda el slug del
    texto, el mapeo (alias/sufijo/subcadena) se pierde y el hecho queda sin
    codigo (invisible para el motor). Era un bug de extremo a extremo: el
    dialogo mostraba el codigo y al guardar desaparecia.
    """

    def _hecho(self, category="skill", **extra):
        base = dict(
            category=category,
            value_code="lifecycle-leasing-controls",
            value_text="Lifecycle & Leasing Controls",
            codigo_canonico="controles-internos",
            origen="ia+mapeo",
            confianza=0.7,
        )
        base.update(extra)
        return HechoPropuesto(**base)

    def test_skill_con_codigo_usa_el_codigo_como_value_code(self):
        fact = self._hecho().como_fact()
        self.assertEqual(fact["value_code"], "controles-internos")
        self.assertEqual(fact["value_text"], "Lifecycle & Leasing Controls")

    def test_education_conserva_el_slug_del_titulo(self):
        """La educacion se identifica por el TITULO, no por el nivel."""
        hecho = self._hecho(
            category="education",
            value_code="bachiller-en-educacion-media",
            value_text="Bachiller en Educacion Media",
            codigo_canonico="educacion-secundaria",
        )
        fact = hecho.como_fact()
        self.assertEqual(fact["value_code"], "bachiller-en-educacion-media")

    def test_sin_codigo_conserva_el_value_code_original(self):
        hecho = self._hecho(codigo_canonico=None)
        self.assertEqual(
            hecho.como_fact()["value_code"], "lifecycle-leasing-controls"
        )

    def test_no_incluye_evidence_que_el_repositorio_rechaza(self):
        """``save_candidate_profile_facts`` rechaza claves desconocidas."""
        fact = self._hecho(evidence="Lifecycle & Leasing Controls")
        self.assertNotIn("evidence", fact.como_fact())


class TestResolverConMapeo(unittest.TestCase):
    """El resolver (punto unico) sigue mandando sobre el mapeo."""

    def setUp(self):
        self.con = sqlite3.connect(":memory:")
        self.con.row_factory = sqlite3.Row
        self.con.execute(
            "CREATE TABLE concepto (categoria TEXT, variante TEXT, "
            "codigo_canonico TEXT, activa INTEGER DEFAULT 1)"
        )
        _crear_taxonomia(self.con)

    def tearDown(self):
        self.con.close()

    def test_resolver_rechaza_codigo_inexistente(self):
        resueltos, sin = conceptos.resolver(
            self.con, [{"category": "skill", "value_code": "no-existe"}]
        )
        self.assertIsNone(resueltos[0]["codigo_canonico"])
        self.assertEqual(len(sin), 1)

    def test_resolver_acepta_codigo_canonico(self):
        resueltos, _sin = conceptos.resolver(
            self.con, [{"category": "skill", "value_code": "active-directory"}]
        )
        self.assertEqual(resueltos[0]["codigo_canonico"], "active-directory")


if __name__ == "__main__":
    unittest.main()
