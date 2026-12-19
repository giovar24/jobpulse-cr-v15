# -*- coding: utf-8 -*-
"""Tests de los huecos del perfil (`jobpulse_v15.perfil_huecos`).

Por que existe: la deteccion de Â«lo que el corpus pide y el perfil no
tieneÂ» es el flujo de **Completar perfil** de la UI v2. Tiene que ser
- **implementacion unica** (UI y tool CLI la comparten),
- **agnostica del titular** (nada hardcodeado: todo sale de la BD),
- **relleno una sola vez** (recalculado en cada llamada),
- y **solo lectura**.

Patron: tempfile + Database + Repository (no toca la BD real).
"""

import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15 import areas as areas_mod, candidate_profile
from jobpulse_v15 import perfil_huecos
from jobpulse_v15.db import Database
from jobpulse_v15.repository import Repository
from jobpulse_v15.ui_v2.data.profile import ProfileStore


def _requisito(category, value_code, level="ambiguous", evidence="Evidencia."):
    return {
        "category": category,
        "value_code": value_code,
        "value_text": value_code,
        "requirement_level": level,
        "evidence": evidence,
        "origin": "rule",
        "confidence": 0.9,
    }


class BasePerfilHuecos(unittest.TestCase):
    """Base: BD temporal con 1 aviso y 1 concepto de prueba."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.tmpdir.name) / "huecos.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.repository.register_platform(
            "workday", "Workday", "api", default_language="en"
        )
        self.repository.register_site(
            "acme-cr", "workday", "Acme", "https://example.test/jobs",
            company_name="Acme", country="CR",
        )
        self.repository.save_job(
            {
                "job_id": "job-1",
                "title": "Analista",
                "company": "Acme",
                "country": "CR",
                "description_raw": "Se requiere Python y Excel.",
            },
            site_id="acme-cr",
            source_job_id="J-1",
        )
        # Conceptos de prueba (la taxonomia de una BD nueva no trae 'python').
        with closing(sqlite3.connect(self.database.path)) as connection:
            connection.execute(
                "INSERT OR IGNORE INTO concepto "
                "(categoria, variante, codigo_canonico, origen) VALUES "
                "('skill', 'python', 'python', 'test'),"
                "('skill', 'excel', 'excel', 'test'),"
                "('language', 'ingles', 'ingles', 'test')"
            )
            # El catalogo de areas lo siembra areas.sembrar_taxonomia (no la
            # migracion): sin esto areas_catalogo viene vacio.
            areas_mod.sembrar_taxonomia(connection)
            connection.commit()

    def tearDown(self):
        self.tmpdir.cleanup()

    def _analizar(self, requisitos, job_id="job-1"):
        # field_status debe cuadrar con requirement_level (regla del repo):
        # un nivel 'ambiguous' exige status 'ambiguous' y viceversa.
        estados: dict[str, str] = {
            "language": "not_mentioned",
            "education": "not_mentioned",
            "license": "not_mentioned",
            "experience": "not_mentioned",
            "skill": "not_mentioned",
        }
        for req in requisitos:
            categoria = req["category"]
            if req["requirement_level"] == "ambiguous":
                estados[categoria] = "ambiguous"
            elif estados.get(categoria, "not_mentioned") != "ambiguous":
                estados[categoria] = "found"
        self.repository.save_analysis(
            job_id,
            text_hash=f"hash-{job_id}",
            extractor_version="rules-1",
            analysis_status="partial",
            field_statuses=estados,
            requirements=requisitos,
        )

    def _huecos(self):
        with closing(sqlite3.connect(self.database.path)) as connection:
            connection.row_factory = sqlite3.Row
            return perfil_huecos.calcular_huecos(connection)


class TestCalculoHuecos(BasePerfilHuecos):
    def test_detecta_lo_que_el_corpus_pide(self):
        self._analizar([_requisito("skill", "python", level="required")])
        huecos = self._huecos()
        skills = huecos.por_categoria()["skill"]
        self.assertEqual([h.codigo for h in skills], ["python"])
        self.assertEqual(skills[0].avisos, 1)
        self.assertEqual(skills[0].categoria, "skill")
        self.assertEqual(skills[0].niveles, ("required",))

    def test_relleno_una_sola_vez(self):
        """Al registrar el dato, el hueco desaparece (idempotente)."""
        self._analizar([_requisito("skill", "python", level="required")])
        self.assertIn("python", [h.codigo for h in self._huecos().faltan])

        self.repository.save_candidate_profile_facts(
            [{"category": "skill", "value_code": "python", "value_text": "Python"}]
        )
        self.assertNotIn("python", [h.codigo for h in self._huecos().faltan])

        # Recalcular otra vez no lo vuelve a mostrar.
        self.assertNotIn("python", [h.codigo for h in self._huecos().faltan])

    def test_hueco_descartado_deja_de_preguntarse(self):
        """«No aplica» oculta el hueco SIN inventar un hecho.

        Sin esto el flujo no podia cerrarse: lo no marcado se recalculaba y
        volvia a preguntarse en cada apertura (criterio S1).
        """
        self._analizar([_requisito("skill", "python", level="required")])
        self.assertEqual([h.codigo for h in self._huecos().faltan], ["python"])
        hechos_antes = len(self.repository.list_candidate_profile_facts())

        guardadas = self.repository.save_profile_hole_decisions(
            [{"categoria": "skill", "codigo": "python", "nota": "no lo uso"}]
        )
        self.assertEqual(guardadas, 1)
        huecos = self._huecos()
        self.assertNotIn("python", [h.codigo for h in huecos.faltan])
        self.assertIn(("skill", "python"), huecos.descartados)
        # Un descarte NO es un hecho: el perfil no cambia.
        self.assertEqual(
            len(self.repository.list_candidate_profile_facts()), hechos_antes
        )
        # Se puede restaurar: vuelve a estar pendiente.
        self.repository.delete_profile_hole_decisions([("skill", "python")])
        self.assertIn("python", [h.codigo for h in self._huecos().faltan])

    def test_descarte_idempotente(self):
        for _ in range(2):
            self.repository.save_profile_hole_decisions(
                [{"categoria": "license", "codigo": "licencia-conducir"}]
            )
        decisiones = self.repository.list_profile_hole_decisions()
        self.assertEqual(len(decisiones), 1)
        self.assertEqual(decisiones[0]["categoria"], "license")

    def test_descarte_rechaza_categoria_que_el_motor_no_lee(self):
        with self.assertRaisesRegex(ValueError, "Categoria de hueco no valida"):
            self.repository.save_profile_hole_decisions(
                [{"categoria": "experience", "codigo": "x"}]
            )

    def test_reemplazar_perfil_borra_los_descartes(self):
        """Los descartes son del TITULAR: otra persona no los hereda."""
        self.repository.save_profile_hole_decisions(
            [{"categoria": "skill", "codigo": "python"}]
        )
        self.repository.clear_candidate_profile_facts()
        self.assertEqual(self.repository.list_profile_hole_decisions(), [])

    def test_registrar_el_hecho_retira_el_descarte(self):
        """Si el titular acaba teniendo el dato, el hecho manda."""
        self._analizar([_requisito("skill", "python", level="required")])
        store = ProfileStore(self.repository)
        store.descartar_huecos([("skill", "python")])
        self.assertNotIn("python", [h.codigo for h in store.huecos().faltan])

        store.save_many(
            [{"category": "skill", "value_code": "python", "value_text": "Python"}]
        )
        self.assertEqual(store.huecos_descartados(), [])
        self.assertNotIn("python", [h.codigo for h in store.huecos().faltan])

    def test_hecho_mapeado_desaparece_del_hueco(self):
        """Lo que produce ``como_fact()`` (value_code = codigo) SI se lee.

        Antes se guardaba el slug del texto y el hecho quedaba sin
        ``codigo_canonico``: el motor lo ignoraba y el hueco seguia.
        """
        with closing(sqlite3.connect(self.database.path)) as connection:
            connection.execute(
                "INSERT OR IGNORE INTO concepto "
                "(categoria, variante, codigo_canonico, origen) VALUES "
                "('skill', 'controles internos', 'controles-internos', 'test')"
            )
            connection.commit()
        self._analizar([_requisito("skill", "controles-internos", level="required")])
        self.assertIn("controles-internos", [h.codigo for h in self._huecos().faltan])

        self.repository.save_candidate_profile_facts(
            [{
                "category": "skill",
                "value_code": "controles-internos",
                "value_text": "Lifecycle & Leasing Controls",
            }]
        )
        self.assertNotIn(
            "controles-internos", [h.codigo for h in self._huecos().faltan]
        )

    def test_el_hecho_extraido_se_guarda_de_punta_a_punta(self):
        """``HechoPropuesto.como_fact()`` pasa la validacion del repositorio.

        Regresion: incluia ``evidence``, que el repositorio rechaza (no hay
        columna) -> el guardado del dialogo fallaba SIEMPRE.
        """
        from jobpulse_v15.extraccion_perfil import HechoPropuesto

        with closing(sqlite3.connect(self.database.path)) as connection:
            connection.execute(
                "INSERT OR IGNORE INTO concepto "
                "(categoria, variante, codigo_canonico, origen) VALUES "
                "('skill', 'controles internos', 'controles-internos', 'test')"
            )
            connection.commit()
        hecho = HechoPropuesto(
            category="skill",
            value_code="lifecycle-leasing-controls",
            value_text="Lifecycle & Leasing Controls",
            codigo_canonico="controles-internos",
            origen="ia+mapeo",
            confianza=0.7,
            evidence="Lifecycle & Leasing Controls",
        )
        self.repository.save_candidate_profile_facts([hecho.como_fact()])
        guardados = [
            f for f in self.repository.list_candidate_profile_facts()
            if f["value_text"] == "Lifecycle & Leasing Controls"
        ]
        self.assertEqual(len(guardados), 1)
        self.assertEqual(guardados[0]["codigo_canonico"], "controles-internos")

    def test_preferred_no_genera_hueco(self):
        self._analizar([_requisito("skill", "python", level="preferred")])
        self.assertEqual(self._huecos().faltan, ())

    def test_requisito_sin_codigo_canonico_no_genera_hueco(self):
        """Sin codigo el motor lo ignora: tampoco debe prometerse como hueco."""
        with closing(sqlite3.connect(self.database.path)) as connection:
            connection.execute(
                "INSERT OR IGNORE INTO concepto "
                "(categoria, variante, codigo_canonico, origen) VALUES "
                "('skill', 'zzz-sin-concepto', NULL, 'test')"
            )
            connection.commit()
        self._analizar([_requisito("skill", "zzz-sin-concepto")])
        self.assertEqual(
            [h.codigo for h in self._huecos().faltan if h.categoria == "skill"], []
        )

    def test_solo_las_categorias_que_el_motor_lee(self):
        self._analizar(
            [
                _requisito("skill", "python"),
                _requisito("experience", "5-years"),
            ]
        )
        categorias = {h.categoria for h in self._huecos().faltan}
        self.assertEqual(categorias, {"skill"})

    def test_ordenado_por_numero_de_avisos(self):
        self.repository.save_job(
            {
                "job_id": "job-2",
                "title": "Otro",
                "company": "Acme",
                "country": "CR",
                "description_raw": "Python otra vez.",
            },
            site_id="acme-cr",
            source_job_id="J-2",
        )
        self._analizar([_requisito("skill", "excel"), _requisito("skill", "python")])
        self._analizar([_requisito("skill", "python")], job_id="job-2")
        skills = self._huecos().por_categoria()["skill"]
        self.assertEqual([h.codigo for h in skills], ["python", "excel"])
        self.assertEqual([h.avisos for h in skills], [2, 1])

    def test_ordenado_por_afinidad_con_el_perfil(self):
        """El inventario se ordena por CERCANÍA al perfil, no por volumen.

        Sin skills en el perfil, manda el volumen (desempate estable). Con
        una skill registrada, los códigos que aparecen **junto** a ella en
        los mismos avisos suben, aunque pidan menos avisos.
        """
        self.repository.save_job(
            {
                "job_id": "job-2",
                "title": "Otro",
                "company": "Acme",
                "country": "CR",
                "description_raw": "Python otra vez.",
            },
            site_id="acme-cr",
            source_job_id="J-2",
        )
        self._analizar([_requisito("skill", "excel"), _requisito("skill", "python")])
        self._analizar([_requisito("skill", "python")], job_id="job-2")
        # Sin perfil: python (2 avisos) antes que excel (1).
        self.assertEqual(
            [h.codigo for h in self._huecos().por_categoria()["skill"]],
            ["python", "excel"],
        )

        # Ahora el perfil tiene 'excel': 'python' es la que aparece junto
        # a ella, asi que sube (afinidad 1.0) aunque 'excel' ya no sea hueco.
        # Solo el aviso-1 pide ambos (excel + python): el aviso-2 pide solo
        # python, asi que no es "afín" por co-ocurrencia.
        self.repository.save_candidate_profile_facts(
            [{"category": "skill", "value_code": "excel", "value_text": "Excel"}]
        )
        skills = self._huecos().por_categoria()["skill"]
        self.assertEqual([h.codigo for h in skills], ["python"])
        self.assertEqual(skills[0].avisos_afines, 1)
        self.assertEqual(skills[0].afinidad, 0.5)

    def test_afinidad_cero_cuando_no_hay_vecinos(self):
        """Sin skills en el perfil no hay señal de afinidad (0)."""
        self._analizar([_requisito("skill", "python")])
        hueco = self._huecos().por_categoria()["skill"][0]
        self.assertEqual(hueco.afinidad, 0.0)
        self.assertEqual(hueco.avisos_afines, 0)

    def test_afinidad_usa_areas_marcadas(self):
        """Un aviso en un área marcada por el titular también es afín."""
        with closing(sqlite3.connect(self.database.path)) as connection:
            connection.execute(
                "INSERT OR IGNORE INTO concepto "
                "(categoria, variante, codigo_canonico, origen) VALUES "
                "('skill', 'sql', 'sql', 'test')"
            )
            connection.commit()
        # El aviso pide python + sql, y el titular marcó el área.
        self._analizar(
            [_requisito("skill", "python"), _requisito("skill", "sql")]
        )
        self.repository.save_candidate_profile_facts(
            [{"category": "area", "value_code": "informatica",
              "value_text": "Informatica"}]
        )
        # Sin area registrada en job_area, la afinidad viene del perfil.
        with closing(sqlite3.connect(self.database.path)) as connection:
            connection.execute(
                "INSERT OR IGNORE INTO job_area (job_id, area_codigo, confianza) "
                "VALUES ('job-1', 'informatica', 'titulo')"
            )
            connection.commit()
        huecos = {h.codigo: h for h in self._huecos().por_categoria()["skill"]}
        self.assertIn("python", huecos)
        self.assertEqual(huecos["python"].afinidad, 1.0)

    def test_es_agnostico_del_titular(self):
        """Los huecos salen de la BD: cambian si cambian los datos."""
        self._analizar([_requisito("skill", "python")])
        primeros = [h.codigo for h in self._huecos().faltan]

        # Otro perfil con otros datos -> otros huecos, sin tocar el corpus.
        self.repository.clear_candidate_profile_facts()
        self.repository.save_candidate_profile_facts(
            [{"category": "skill", "value_code": "python", "value_text": "Python"}]
        )
        segundos = [h.codigo for h in self._huecos().faltan]

        self.assertEqual(primeros, ["python"])
        self.assertEqual(segundos, [])

    def test_solo_lectura_no_encola_nada(self):
        self._analizar([_requisito("skill", "zzz-no-existe")])
        with closing(sqlite3.connect(self.database.path)) as connection:
            antes = connection.execute(
                "SELECT COUNT(*) FROM concepto_no_normalizado"
            ).fetchone()[0]
        self._huecos()
        with closing(sqlite3.connect(self.database.path)) as connection:
            despues = connection.execute(
                "SELECT COUNT(*) FROM concepto_no_normalizado"
            ).fetchone()[0]
        self.assertEqual(antes, despues)

    def test_areas_sin_marcar_muestrado_catalogo(self):
        huecos = self._huecos()
        self.assertEqual(huecos.areas_marcadas, ())
        # La migracion siembra el catalogo de areas.
        self.assertTrue(huecos.areas_catalogo)
        self.assertFalse(huecos.vacios)

    def test_area_marcada_deja_de_ser_hueco(self):
        self.repository.save_candidate_profile_facts(
            [{"category": "area", "value_code": "informatica", "value_text": "InformÃ¡tica"}]
        )
        self.assertIn("informatica", self._huecos().areas_marcadas)

    def test_hecho_motor_sin_codigo_se_reporta(self):
        with closing(sqlite3.connect(self.database.path)) as connection:
            connection.execute(
                "INSERT INTO candidate_profile_facts "
                "(category, value_code, value_text) VALUES "
                "('skill', 'sin-resolver', 'Sin resolver')"
            )
            connection.commit()
        huecos = self._huecos()
        self.assertEqual(len(huecos.sin_canonico), 1)
        self.assertEqual(huecos.sin_canonico[0].categoria, "skill")
        self.assertFalse(huecos.vacios)

    def test_categorias_cerradas_traen_opciones(self):
        huecos = self._huecos()
        cerradas = {o.categoria for o in huecos.opciones}
        self.assertTrue(cerradas <= {"education", "license"})


class TestStorePerfil(BasePerfilHuecos):
    """La capa de datos de la UI expone la MISMA implementacion."""

    def setUp(self):
        super().setUp()
        self.store = ProfileStore(self.repository)

    def test_store_huecos_usa_la_implementacion_unica(self):
        self._analizar([_requisito("skill", "python", level="required")])
        huecos = self.store.huecos()
        self.assertIn("python", [h.codigo for h in huecos.faltan])
        self.assertEqual(huecos.resumen_linea(), "skill 1")

    def test_store_huecos_refleja_lo_guardado(self):
        self._analizar([_requisito("skill", "python", level="required")])
        self.store.save("skill", "python", "Python")
        self.assertNotIn("python", [h.codigo for h in self.store.huecos().faltan])

    def test_reemplazar_perfil_borra_lo_anterior(self):
        """Cargar a OTRA persona: el perfil se limpia, el corpus no."""
        self._analizar([_requisito("skill", "python", level="required")])
        self.store.save("skill", "python", "Python")
        self.store.save("language", "en", "InglÃ©s")
        self.assertEqual(len(self.store.load()), 2)

        borrado = self.store.reemplazar()

        self.assertEqual(borrado["hechos"], 2)
        self.assertEqual(self.store.load(), [])
        # El corpus sigue intacto.
        with closing(sqlite3.connect(self.database.path)) as connection:
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM jobs").fetchone()[0], 1
            )
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM job_requirements").fetchone()[0],
                1,
            )
        # Y los huecos vuelven (el perfil quedo vacio).
        self.assertIn("python", [h.codigo for h in self.store.huecos().faltan])

    def test_reemplazar_perfil_puede_guardar_lo_nuevo(self):
        self.store.save("skill", "python", "Python")
        self.store.reemplazar(
            [{"category": "skill", "value_code": "excel", "value_text": "Excel"}]
        )
        hechos = self.store.load()
        self.assertEqual([h.value_code for h in hechos], ["excel"])

    def test_reemplazar_borra_las_importaciones(self):
        """Si no se borran, 'Revertir importaciÃ³n' restaurarÃ­a al anterior."""
        self.store.import_facts(
            "cv-viejo",
            [{"category": "skill", "value_code": "python", "value_text": "Python"}],
        )
        self.assertEqual(len(self.store.importaciones()), 1)
        self.store.reemplazar()
        self.assertEqual(self.store.importaciones(), [])
        self.assertIsNone(self.store.revertir_ultima())


class TestEncontrarCV(unittest.TestCase):
    """Auto-descubrimiento del CV del titular (sin preguntar)."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.dir_cv = Path(self.tmpdir.name) / "cv"

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_devuelve_none_si_no_hay_cv(self):
        self.assertIsNone(candidate_profile.encontrar_cv(self.dir_cv))

    def test_devuelve_none_si_no_existe_el_directorio(self):
        self.assertIsNone(candidate_profile.encontrar_cv(Path(self.tmpdir.name) / "no-existe"))

    def test_elige_el_mas_reciente(self):
        self.dir_cv.mkdir(parents=True)
        viejo = self.dir_cv / "cv_viejo.txt"
        nuevo = self.dir_cv / "cv_nuevo.txt"
        viejo.write_text("viejo", encoding="utf-8")
        nuevo.write_text("nuevo", encoding="utf-8")
        # Forzar mtimes: el nuevo debe ser el mas reciente.
        import os
        os.utime(viejo, (1_000_000_000, 1_000_000_000))
        os.utime(nuevo, (2_000_000_000, 2_000_000_000))
        self.assertEqual(candidate_profile.encontrar_cv(self.dir_cv), nuevo)

    def test_ignora_archivos_no_cv(self):
        self.dir_cv.mkdir(parents=True)
        (self.dir_cv / "notas.md").write_text("md vale", encoding="utf-8")
        (self.dir_cv / "imagen.png").write_bytes(b"png")
        self.assertEqual(
            candidate_profile.encontrar_cv(self.dir_cv),
            self.dir_cv / "notas.md",
        )


class TestAutoCompletarDesdeCV(BasePerfilHuecos):
    """El store auto-llena del CV lo que ya cubre: sin preguntar por aviso."""

    def setUp(self):
        super().setUp()
        self.store = ProfileStore(self.repository)
        self.tmpdir_cv = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmpdir_cv.cleanup()
        super().tearDown()

    def _cv(self, texto: str) -> str:
        ruta = Path(self.tmpdir_cv.name) / "cv.txt"
        ruta.write_text(texto, encoding="utf-8")
        return str(ruta)

    def test_sin_cv_no_auto_llena(self):
        self._analizar([_requisito("skill", "python", level="required")])
        # directorio_cv vacio = el sistema no encuentra CV = no auto-llena.
        vacio = Path(self.tmpdir_cv.name) / "vacio"
        vacio.mkdir()
        resultado = self.store.auto_completar_desde_cv(directorio_cv=vacio)
        self.assertIsNone(resultado["cv"])
        self.assertEqual(resultado["auto"], 0)
        self.assertIn("python", [h.codigo for h in self.store.huecos().faltan])

    def test_cv_que_mentiona_la_skill_se_auto_llena(self):
        self._analizar([_requisito("skill", "python", level="required")])
        ruta = self._cv("Experiencia con Python en backend.")
        resultado = self.store.auto_completar_desde_cv(ruta_cv=ruta)
        self.assertEqual(resultado["auto"], 1)
        self.assertEqual(resultado["genuinos"], 0)
        # El hecho quedo guardado y VISIBLE (con codigo canonico).
        hechos = self.store.load()
        skills = [h for h in hechos if h.category == "skill"]
        self.assertEqual(len(skills), 1)
        self.assertEqual(skills[0].value_code, "python")

    def test_cv_sin_la_skill_deja_el_hueco(self):
        self._analizar([_requisito("skill", "python", level="required")])
        ruta = self._cv("Soporte tecnico y atencion al cliente.")
        resultado = self.store.auto_completar_desde_cv(ruta_cv=ruta)
        self.assertEqual(resultado["auto"], 0)
        self.assertEqual(resultado["genuinos"], 1)
        self.assertIn("python", [h.codigo for h in self.store.huecos().faltan])

    def test_cv_ilegible_no_bloquea(self):
        """Un CV ilegible (valor invalido) cae al modo «preguntar»."""
        self._analizar([_requisito("skill", "python", level="required")])
        # read_cv_text lanza ValueError con una ruta inexistente.
        resultado = self.store.auto_completar_desde_cv(
            ruta_cv=str(Path(self.tmpdir_cv.name) / "no-existe.txt")
        )
        self.assertEqual(resultado["auto"], 0)
        self.assertEqual(resultado["genuinos"], 1)

    def test_no_pregunta_por_cada_aviso(self):
        """Una sola pasada: separa resueltos de genuinos sin preguntar."""
        self._analizar([
            _requisito("skill", "python", level="required"),
            _requisito("skill", "excel", level="required"),
        ])
        ruta = self._cv("Uso Python a diario.")  # NO menciona excel
        resultado = self.store.auto_completar_desde_cv(ruta_cv=ruta)
        self.assertEqual(resultado["auto"], 1)
        self.assertEqual(resultado["genuinos"], 1)
        codigos = [h.codigo for h in self.store.huecos().faltan]
        self.assertEqual(codigos, ["excel"])


class TestAutoResolverDesdeCV(BasePerfilHuecos):
    """El sistema resuelve los huecos SOLO, del CV: no pregunta por aviso.

    Regla: si el CV menciona la competencia (evidencia literal), se
    auto-llena; si no la menciona, el hueco es genuino y queda abierto
    (sin preguntar). Determinista, sin IA, solo lectura.
    """

    def _resuelve(self, cv_text: str):
        with closing(sqlite3.connect(self.database.path)) as connection:
            connection.row_factory = sqlite3.Row
            return perfil_huecos.huecos_resueltos_por_cv(connection, cv_text)

    def test_cv_con_la_skill_se_auto_llena(self):
        self._analizar([_requisito("skill", "python", level="required")])
        resueltos, genuinos = self._resuelve(
            "Experiencia con Python y Excel en proyectos."
        )
        self.assertEqual(len(resueltos), 1)
        self.assertEqual(resueltos[0].hueco.codigo, "python")
        self.assertEqual(resueltos[0].variante, "python")
        self.assertIn("Python", resueltos[0].evidencia)
        self.assertEqual(genuinos, ())

    def test_cv_sin_la_skill_deja_el_hueco_genuino(self):
        self._analizar([_requisito("skill", "python", level="required")])
        resueltos, genuinos = self._resuelve("Soporte tecnico y atencion al cliente.")
        self.assertEqual(resueltos, ())
        self.assertEqual(len(genuinos), 1)
        self.assertEqual(genuinos[0].codigo, "python")

    def test_no_pregunta_por_cada_hueco(self):
        """Los huecos se separan en una sola pasada: sin preguntas."""
        self._analizar([
            _requisito("skill", "python", level="required"),
            _requisito("skill", "excel", level="required"),
        ])
        # El CV tiene python pero NO excel: uno se resuelve, otro queda
        # genuino. El sistema no pregunto por ninguno.
        resueltos, genuinos = self._resuelve("Uso Python a diario.")
        self.assertEqual([r.hueco.codigo for r in resueltos], ["python"])
        self.assertEqual([g.codigo for g in genuinos], ["excel"])

    def test_limites_de_palabra_evitan_falsos_positivos(self):
        """'ocr' no debe casar dentro de 'microscope' ni 'score'."""
        with closing(sqlite3.connect(self.database.path)) as connection:
            connection.execute(
                "INSERT OR IGNORE INTO concepto "
                "(categoria, variante, codigo_canonico, origen) VALUES "
                "('skill', 'ocr', 'ocr', 'cv')"
            )
            connection.commit()
        self._analizar([_requisito("skill", "ocr", level="required")])
        # 'microscope' y 'score' contienen la subcadena 'ocr' pero NO la
        # palabra completa: el hueco sigue genuino.
        resueltos, genuinos = self._resuelve(
            "Trabajo con microscope y reviso score files."
        )
        self.assertEqual(resueltos, ())
        self.assertEqual([g.codigo for g in genuinos], ["ocr"])
        # Con la palabra completa (con limites) si se resuelve.
        resueltos, genuinos = self._resuelve("Manejo OCR para escaneo de documentos.")
        self.assertEqual(len(resueltos), 1)
        self.assertEqual(resueltos[0].variante, "ocr")

    def test_cv_vacio_deja_todo_genuino(self):
        self._analizar([_requisito("skill", "python", level="required")])
        resueltos, genuinos = self._resuelve("")
        self.assertEqual(resueltos, ())
        self.assertEqual(len(genuinos), 1)

    def test_variantes_cortas_se_descartan(self):
        """Una variante de 1-2 letras casaria con cualquier palabra."""
        with closing(sqlite3.connect(self.database.path)) as connection:
            connection.execute(
                "INSERT OR IGNORE INTO concepto "
                "(categoria, variante, codigo_canonico, origen) VALUES "
                "('skill', 'go', 'go-lang', 'cv'),"
                "('skill', 'golang', 'go-lang', 'cv')"
            )
            connection.commit()
        self._analizar([_requisito("skill", "go-lang", level="required")])
        # 'go' (2 letras) se descarta; 'golang' (6 letras) si busca.
        resueltos, genuinos = self._resuelve("Experiencia con Golang en backend.")
        self.assertEqual(len(resueltos), 1)
        self.assertEqual(resueltos[0].variante, "golang")
        # Sin 'golang' en el CV, el hueco queda genuino (no casa 'go'
        # dentro de 'algo' u otra palabra).
        resueltos, genuinos = self._resuelve("Trabajo en algo de soporte.")
        self.assertEqual(resueltos, ())
        self.assertEqual(len(genuinos), 1)

    def test_solo_lectura(self):
        """La funcion no escribe nada en la BD."""
        self._analizar([_requisito("skill", "python", level="required")])
        hechos_antes = len(self.repository.list_candidate_profile_facts())
        self._resuelve("Python everywhere.")
        hechos_despues = len(self.repository.list_candidate_profile_facts())
        self.assertEqual(hechos_antes, hechos_despues)


if __name__ == "__main__":
    unittest.main()

