# -*- coding: utf-8 -*-
"""Tests del motor de VIABILIDAD (ajuste tecnico del perfil con el aviso).

Regla que el modulo respeta (y estos tests fijan): el score NO se entrena
con resultados de postulacion (un rechazo humano no dice si el perfil califica
o no); es deterministico y auditable.
"""
import contextlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15 import areas  # noqa: E402
from jobpulse_v15 import decisiones  # noqa: E402
from jobpulse_v15.db import Database  # noqa: E402
from jobpulse_v15.matching import EvaluadorPaso5  # noqa: E402
from jobpulse_v15.repository import Repository  # noqa: E402
from jobpulse_v15.viabilidad import (  # noqa: E402
    BANDA_APLICAR,
    BANDA_NO_PRIORITARIO,
    BANDA_REVISAR,
    BANDA_SIN_DATOS,
    BANDA_VETO,
    MOTIVO_EDUCACION_ALTERNATIVA,
    MOTIVO_OBLIGATORIO_FALTANTE,
    MOTIVO_VETO_AREA,
    MOTIVO_VETO_EDUCACION,
    evaluar_viabilidad,
    evaluar_viabilidades,
    resumen_bandas,
)


def requisito(category, value_code, value_text, level="required", **extra):
    base = {
        "category": category,
        "value_code": value_code,
        "value_text": value_text,
        "requirement_level": level,
        "evidence": extra.pop("evidence", f"{value_text} required."),
        "origin": "rule",
        "confidence": 0.9,
    }
    base.update(extra)
    return base


class TestViabilidad(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_site(
            "sitio-1",
            "workday",
            "Sitio 1",
            "https://example.test/jobs",
        )
        # Taxonomia de areas (la siembran `init-areas`, no las migraciones):
        # sin ella las ofertas no se clasifican al guardarse.
        with self.database.connection() as connection:
            areas.sembrar_taxonomia(connection)
        # Perfil: excel, sql, ingles B2, bachillerato (secundaria).
        self.repository.save_candidate_profile_fact("skill", "excel", "Excel")
        self.repository.save_candidate_profile_fact("skill", "sql", "SQL")
        self.repository.save_candidate_profile_fact(
            "language", "ingles", "Ingles", qualifier="B2"
        )
        self.repository.save_candidate_profile_fact(
            "education",
            "bachillerato",
            "Bachiller en Educacion Media",
            education_status="completed",
        )
        # La conexion debe VIVIR mientras se use el evaluador (carga el
        # perfil, los requisitos y los textos al construirse).
        self._stack = contextlib.ExitStack()
        self.connection = self._stack.enter_context(self.database.connection())

    def tearDown(self):
        # Cerrar la conexion ANTES de borrar el temporal (Windows no deja
        # borrar un archivo abierto).
        self._stack.close()
        self.temp_dir.cleanup()

    def _job(self, job_id, title="Support Engineer", description=""):
        self.repository.save_job(
            {
                "job_id": job_id,
                "title": title,
                "company": "Example",
                "country": "CR",
                "city": "San Jose",
                "posting_language": "en",
                "description_raw": description,
            },
            site_id="sitio-1",
            source_job_id=job_id,
        )
        return job_id

    def _analisis(self, job_id, requirements, **kwargs):
        # `field_statuses` debe ser coherente con los requisitos (el
        # repositorio rechaza un campo 'found' sin requisitos guardados).
        categorias = {req["category"] for req in requirements}
        default_status = {categoria: "found" for categoria in sorted(categorias)}
        self.repository.save_analysis(
            job_id,
            text_hash=f"hash-{job_id}-{len(requirements)}",
            extractor_version="rules-1",
            analysis_status=kwargs.pop("analysis_status", "complete"),
            field_statuses=kwargs.pop("field_statuses", default_status),
            requirements=requirements,
            **kwargs,
        )

    def _evaluar(self, job_id, **kwargs):
        # Evaluador NUEVO por evaluacion: carga requisitos/textos al
        # construirse, asi que debe ver los datos recien guardados.
        return evaluar_viabilidad(EvaluadorPaso5(self.connection), job_id, **kwargs)

    def _firmar_no_bloqueo(self, job_id):
        """Firma `no_bloqueo` para el aviso (segunda persona).

        Es lo que hace `jobpulse-v15 decision sign`: la decision queda
        anclada al sha256 del TEXTO del aviso.
        """
        texto = self.repository.get_job(job_id)["description_raw"]
        self.connection.execute(
            """
            INSERT INTO job_match_decision
                (job_id, dimension, veredicto, criterio, revisor, fecha,
                 text_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job_id,
                decisiones.DIMENSION_EDUCACION,
                decisiones.VEREDICTO_NO_BLOQUEO,
                "firma de prueba: el aviso abre via alternativa",
                "2a persona (test)",
                "2026-12-03",
                decisiones.hash_aviso(None, texto),
            ),
        )
        self.connection.commit()

    # ------------------------------------------------------------------ veto
    def test_veto_educativo_cuando_el_titulo_universitario_es_obligatorio(self):
        job_id = self._job(
            "job-bachelor",
            description="Required Qualifications: Bachelor's degree in Computer Science.",
        )
        self._analisis(
            job_id,
            [
                requisito(
                    "education",
                    "bachelor",
                    "Bachelor's degree",
                    evidence="Required Qualifications: Bachelor's degree in Computer Science.",
                )
            ],
        )

        v = self._evaluar(job_id)

        self.assertEqual(v.banda, BANDA_VETO)
        self.assertEqual(v.veto, MOTIVO_VETO_EDUCACION)

    def test_veto_de_area(self):
        self.repository.save_candidate_profile_fact(
            "area", "informatica", "Informatica"
        )
        job_id = self._job("job-cocinero", title="Chef de Cocina")
        self._analisis(job_id, [requisito("skill", "excel", "Excel")])

        v = self._evaluar(job_id)

        self.assertEqual(v.banda, BANDA_VETO)
        self.assertEqual(v.veto, MOTIVO_VETO_AREA)

    # --------------------------------------------------------------- bandas
    def test_todo_cubierto_va_a_aplicar(self):
        job_id = self._job("job-ok")
        self._analisis(
            job_id,
            [
                requisito("skill", "excel", "Excel"),
                requisito("skill", "sql", "SQL"),
                requisito("language", "ingles", "English"),
            ],
        )

        v = self._evaluar(job_id)

        self.assertEqual(v.banda, BANDA_APLICAR)
        self.assertGreaterEqual(v.ajuste, 85.0)
        self.assertEqual(v.cobertura_obligatorios, 1.0)

    def test_un_obligatorio_faltante_impide_aplicar(self):
        job_id = self._job("job-python")
        self._analisis(
            job_id,
            [
                requisito("skill", "excel", "Excel"),
                requisito("skill", "sql", "SQL"),
                requisito("skill", "python", "Python"),
            ],
        )

        v = self._evaluar(job_id)

        self.assertEqual(v.banda, BANDA_REVISAR)
        self.assertIn(MOTIVO_OBLIGATORIO_FALTANTE, v.motivos)
        self.assertEqual(v.faltantes_obligatorios, ["skill:python"])

    def test_un_preferred_faltante_no_bloquea(self):
        job_id = self._job("job-preferred")
        self._analisis(
            job_id,
            [
                requisito("skill", "excel", "Excel"),
                requisito("skill", "sql", "SQL"),
                requisito("skill", "python", "Python", level="preferred"),
            ],
        )

        v = self._evaluar(job_id)

        self.assertEqual(v.banda, BANDA_APLICAR)
        self.assertEqual(v.faltantes_obligatorios, [])

    def test_sin_requisitos_no_evaluable(self):
        job_id = self._job("job-vacio")
        self._analisis(job_id, [])

        v = self._evaluar(job_id)

        self.assertEqual(v.banda, BANDA_SIN_DATOS)

    # ---------------------------------------------- educacion con alternativa
    def test_educacion_con_via_alternativa_no_promueve_la_banda(self):
        """Regla del usuario (2026-12-03): un puesto que pide mas perfil del
        que se tiene (y abre una via alternativa) BAJA la compatibilidad; no
        la sube a 'revisar' como un faltante obligatorio normal.
        """
        job_id = self._job(
            "job-bachelor-alternativa",
            description=(
                "Required Qualifications: Bachelor's degree in Computer Science "
                "or equivalent professional experience."
            ),
        )
        self._analisis(
            job_id,
            [
                requisito(
                    "education",
                    "bachelor",
                    "Bachelor's degree",
                    evidence=(
                        "Required Qualifications: Bachelor's degree in Computer "
                        "Science or equivalent professional experience."
                    ),
                ),
            ],
        )
        self._firmar_no_bloqueo(job_id)

        v = self._evaluar(job_id)

        # El hueco educativo NO es un knockout: no hay 'faltantes obligatorios'
        # que promoverian la banda a 'revisar'.
        self.assertEqual(v.faltantes_obligatorios, [])
        self.assertEqual(v.huecos_con_alternativa, ["education:bachelor"])
        self.assertEqual(v.banda, BANDA_NO_PRIORITARIO)
        # El hueco SI baja el score: la educacion no esta cubierta.
        edu = [d for d in v.desglose if d.category == "education"]
        self.assertEqual(edu[0].estado, "falta")
        self.assertEqual(edu[0].motivo, MOTIVO_EDUCACION_ALTERNATIVA)
        self.assertTrue(edu[0].con_alternativa)
        self.assertFalse(edu[0].es_knockout)

    def test_educacion_sin_firma_no_promueve_ni_toca_el_hueco(self):
        """Sin firma, el motor no decide: el caso queda abierto y NO cuenta
        como faltante obligatorio (no promote la banda por un dato no
        confirmado).
        """
        job_id = self._job(
            "job-bachelor-sin-firma",
            description=(
                "Required Qualifications: Bachelor's degree in Computer Science "
                "or equivalent professional experience."
            ),
        )
        self._analisis(
            job_id,
            [
                requisito(
                    "education",
                    "bachelor",
                    "Bachelor's degree",
                    evidence=(
                        "Required Qualifications: Bachelor's degree in Computer "
                        "Science or equivalent professional experience."
                    ),
                ),
            ],
        )

        v = self._evaluar(job_id)

        self.assertEqual(v.faltantes_obligatorios, [])
        self.assertEqual(v.huecos_con_alternativa, [])
        edu = [d for d in v.desglose if d.category == "education"]
        self.assertEqual(edu[0].estado, "no_confirmado")

    def test_educacion_con_via_alternativa_baja_el_ajuste(self):
        """El hueco con via alternativa sigue RESTANDO en el score."""
        job_solo_skills = self._job("job-skills")
        self._analisis(
            job_solo_skills,
            [requisito("skill", "excel", "Excel")],
        )
        job_con_titulo = self._job(
            "job-con-titulo",
            description=(
                "Required Qualifications: Bachelor's degree or equivalent "
                "work experience required."
            ),
        )
        self._analisis(
            job_con_titulo,
            [
                requisito("skill", "excel", "Excel"),
                requisito(
                    "education",
                    "bachelor",
                    "Bachelor's degree",
                    evidence=(
                        "Required Qualifications: Bachelor's degree or "
                        "equivalent work experience required."
                    ),
                ),
            ],
        )
        self._firmar_no_bloqueo("job-con-titulo")

        v_skills = self._evaluar(job_solo_skills)
        v_titulo = self._evaluar(job_con_titulo)

        self.assertLess(v_titulo.ajuste, v_skills.ajuste)

    def test_una_licencia_no_comparable_no_penaliza(self):
        job_id = self._job("job-licencia")
        self._analisis(
            job_id,
            [
                requisito("skill", "excel", "Excel"),
                requisito("license", "b2", "Licencia B2"),
            ],
        )

        v = self._evaluar(job_id)

        # La licencia queda pendiente, no resta: el ajuste sigue en 'aplicar'.
        self.assertEqual(v.banda, BANDA_APLICAR)
        licencias = [d for d in v.desglose if d.category == "license"]
        self.assertEqual(len(licencias), 1)
        self.assertEqual(licencias[0].estado, "no_verificable")

    # ------------------------------------------------------------- puntaje
    def test_un_requisito_faltante_baja_el_ajuste(self):
        job_cubierto = self._job("job-cubierto")
        self._analisis(
            job_cubierto,
            [
                requisito("skill", "excel", "Excel"),
                requisito("skill", "sql", "SQL"),
            ],
        )
        job_parcial = self._job("job-parcial")
        self._analisis(
            job_parcial,
            [
                requisito("skill", "excel", "Excel"),
                requisito("skill", "python", "Python"),
            ],
        )

        v_cubierto = self._evaluar(job_cubierto)
        v_parcial = self._evaluar(job_parcial)

        self.assertGreater(v_cubierto.ajuste, v_parcial.ajuste)
        self.assertEqual(v_cubierto.ajuste, 100.0)

    # --------------------------------------------------------------- orden
    def test_ordena_por_banda_y_ajuste(self):
        ids = []
        for nombre, requisitos in (
            # Falta un obligatorio -> banda 'revisar'.
            (
                "job-a",
                [
                    requisito("skill", "excel", "Excel"),
                    requisito("skill", "python", "Python"),
                ],
            ),
            # Todo cubierto -> banda 'aplicar'.
            (
                "job-b",
                [
                    requisito("skill", "excel", "Excel"),
                    requisito("skill", "sql", "SQL"),
                    requisito("language", "ingles", "English"),
                ],
            ),
        ):
            ids.append(self._job(nombre))
            self._analisis(nombre, requisitos)

        viabilidades = evaluar_viabilidades(EvaluadorPaso5(self.connection), ids)

        self.assertEqual(viabilidades[0].job_id, "job-b")
        self.assertEqual(viabilidades[0].banda, BANDA_APLICAR)
        self.assertEqual(viabilidades[-1].job_id, "job-a")
        self.assertEqual(viabilidades[-1].banda, BANDA_REVISAR)

    def test_resumen_de_bandas(self):
        job_id = self._job("job-ok")
        self._analisis(job_id, [requisito("skill", "excel", "Excel")])

        conteo = resumen_bandas([self._evaluar(job_id)])

        self.assertEqual(conteo[BANDA_APLICAR], 1)
        self.assertEqual(conteo[BANDA_NO_PRIORITARIO], 0)


if __name__ == "__main__":
    unittest.main()
