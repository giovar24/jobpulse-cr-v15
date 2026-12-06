# -*- coding: utf-8 -*-
"""Tests de la VIA ALTERNATIVA clasificada por IA (`job_match_via_ia`).

Patron: tempfile + Database + sqlite3 directo (no toca la BD real).

Que se comprueba aqui:

* la PERSISTENCIA de la clasificacion (anclada al sha256 del TEXTO del
  aviso): si el texto cambia, la clasificacion deja de aplicar;
* el motor aplica la clasificacion SOLO cuando el NO pudo decidir
  (`educacion_no_confirmada`): "hay via" -> el requisito queda `faltante`
  (no bloquea, baja el ajuste); "sin via" -> el caso sigue ABIERTO;
* la IA NUNCA descarta una vacante (ni con "hay via" ni con "sin via");
* la FIRMA de la segunda persona MANDA sobre la clasificacion de la IA;
* la clasificacion NO pisa un veredicto que el motor ya dio;
* el pase guarda solo los veredictos utilizables (cita literal).
"""
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15 import matching
from jobpulse_v15 import via_alternativa
from jobpulse_v15.db import Database


#: Texto con una via alternativa que el motor NO puede resolver (queda abierto).
ALTERNATIVA = "Minimum Bachelor's degree or its equivalent. Strong MS Office skills."

#: Texto que el motor CONFIRMA (descarta): la IA no puede rescatarlo.
BLOQUEANTE = "We are looking for professionals. Bachelor's Degree in Accounting required."

#: Texto con una via alternativa CLARA ("or equivalent experience"): el motor
#: la ve por regex, asi que no queda abierto (sirve de control).
CLARA = "Bachelor's degree or equivalent experience in accounting required."


def _crear_base(tmpdir: str) -> sqlite3.Connection:
    db = Database(Path(tmpdir) / "test.db")
    db.initialize()
    connection = sqlite3.connect(db.path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _insertar_fact(connection: sqlite3.Connection, code: str, canon: str) -> None:
    connection.execute(
        """
        INSERT INTO candidate_profile_facts
            (category, value_code, value_text, codigo_canonico)
        VALUES ('education', ?, ?, ?)
        """,
        (code, code, canon),
    )


def _insertar_job(
    connection: sqlite3.Connection, job_id: str, descripcion: str
) -> None:
    connection.execute(
        """
        INSERT INTO jobs (job_id, title, company, description_raw, requirements_raw,
                          posting_language)
        VALUES (?, 'Puesto de prueba', 'Acme CR', ?, NULL, 'undetermined')
        """,
        (job_id, descripcion),
    )
    connection.execute(
        """
        INSERT INTO job_analysis
            (job_id, text_hash, extractor_version, analysis_status, is_current)
        VALUES (?, 'hash-test', 'test-v1', 'complete', 1)
        """,
        (job_id,),
    )
    analysis_id = connection.execute(
        "SELECT analysis_id FROM job_analysis WHERE job_id = ?", (job_id,)
    ).fetchone()["analysis_id"]
    connection.execute(
        """
        INSERT INTO job_requirements
            (analysis_id, category, value_code, value_text, requirement_level,
             codigo_canonico, origin)
        VALUES (?, 'education', 'bachelor', 'Bachelor', 'required',
                'educacion-universitaria', 'manual')
        """,
        (analysis_id,),
    )


def _clasificar(
    connection: sqlite3.Connection,
    job_id: str,
    texto: str,
    *,
    hay_via: bool = True,
    tipo_via: str = "experiencia",
    obligatoriedad: str = "exigido",
    titulo_exigido: bool = True,
) -> None:
    """Guarda una clasificacion como si la hubiera hecho la IA."""
    veredicto = via_alternativa.VeredictoVia(
        titulo_exigido,
        hay_via,
        tipo_via,
        "cita literal de prueba" if hay_via else "",
        "motivo de prueba",
        True,
        obligatoriedad,
    )
    via_alternativa.guardar_veredicto(
        connection,
        job_id=job_id,
        veredicto=veredicto,
        text_hash=via_alternativa.hash_texto_aviso(texto),
        modelo="modelo-de-prueba",
        fecha="2026-12-05",
    )
    connection.commit()


class TestPersistencia(unittest.TestCase):
    """La clasificacion se guarda y se ancla al texto del aviso."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.connection = _crear_base(self.tmpdir.name)
        _insertar_job(self.connection, "job-1", ALTERNATIVA)
        self.connection.commit()

    def tearDown(self):
        self.connection.close()
        self.tmpdir.cleanup()

    def test_guarda_y_recupera_el_veredicto(self):
        _clasificar(self.connection, "job-1", ALTERNATIVA)
        guardados = via_alternativa.cargar_veredictos(self.connection)
        self.assertIn("job-1", guardados)
        self.assertEqual(guardados["job-1"]["tipo_via"], "experiencia")
        self.assertEqual(guardados["job-1"]["hay_via"], 1)
        self.assertEqual(guardados["job-1"]["obligatoriedad"], "exigido")

    def test_reclasificar_el_mismo_texto_actualiza_la_fila(self):
        _clasificar(self.connection, "job-1", ALTERNATIVA, tipo_via="experiencia")
        _clasificar(self.connection, "job-1", ALTERNATIVA, tipo_via="combinacion")
        filas = self.connection.execute(
            "SELECT COUNT(*) n FROM job_match_via_ia WHERE job_id='job-1'"
        ).fetchone()["n"]
        self.assertEqual(filas, 1)
        guardados = via_alternativa.cargar_veredictos(self.connection)
        self.assertEqual(guardados["job-1"]["tipo_via"], "combinacion")

    def test_la_clasificacion_no_aplica_si_el_texto_cambio(self):
        _clasificar(self.connection, "job-1", ALTERNATIVA)
        # El aviso se re-raspa: cambia el texto.
        self.connection.execute(
            "UPDATE jobs SET description_raw=? WHERE job_id=?",
            ("Otro texto totalmente distinto.", "job-1"),
        )
        self.connection.commit()
        guardados = via_alternativa.cargar_veredictos(self.connection)
        self.assertNotIn("job-1", guardados)

    def test_el_hash_es_el_mismo_texto_que_lee_el_motor(self):
        evaluador = matching.EvaluadorPaso5(self.connection)
        self.assertEqual(
            via_alternativa.hash_texto_aviso(evaluador.textos_por_job["job-1"]),
            via_alternativa.hash_texto_aviso(ALTERNATIVA),
        )

    def test_la_tabla_acepta_solo_los_tipos_validos(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                """
                INSERT INTO job_match_via_ia
                    (job_id, dimension, hay_via, tipo_via, titulo_exigido,
                     obligatoriedad, cita, motivo, text_hash, fecha)
                VALUES ('job-1', 'educacion', 1, 'inventada', 1, 'exigido',
                        '', '', 'hash', '2026-12-05')
                """
            )


class TestLaClasificacionEnElMotor(unittest.TestCase):
    """El motor aplica la clasificacion SOLO en los casos que dejo abiertos."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.connection = _crear_base(self.tmpdir.name)
        _insertar_fact(self.connection, "bachiller", "educacion-secundaria")

    def tearDown(self):
        self.connection.close()
        self.tmpdir.cleanup()

    def test_sin_clasificacion_el_caso_sigue_abierto(self):
        _insertar_job(self.connection, "job-1", ALTERNATIVA)
        self.connection.commit()
        evaluador = matching.EvaluadorPaso5(self.connection)
        resultado = evaluador.evaluar_job("job-1")
        self.assertEqual(resultado.estado, matching.ESTADO_REVISAR)
        self.assertEqual(resultado.motivo, matching.MOTIVO_EDUCACION_NO_CONFIRMADA)

    def test_con_via_el_requisito_queda_faltante_y_no_bloquea(self):
        _insertar_job(self.connection, "job-1", ALTERNATIVA)
        self.connection.commit()
        _clasificar(self.connection, "job-1", ALTERNATIVA, tipo_via="experiencia")
        evaluador = matching.EvaluadorPaso5(self.connection)
        resultado = evaluador.evaluar_job("job-1")
        # No se descarta: el titulo deja de BLOQUEAR y el requisito queda
        # 'faltante' (mismo efecto que la firma 'no_bloqueo': la vacante va a
        # revision manual con el motivo 'educacion_no_cumple', el hueco baja
        # el ajuste tecnico).
        self.assertNotEqual(resultado.estado, matching.ESTADO_DESCARTADA)
        self.assertEqual(resultado.estado, matching.ESTADO_REVISAR)
        self.assertEqual(resultado.motivo, matching.MOTIVO_EDUCACION_NO_CUMPLE)
        self.assertEqual(resultado.nc_count, 0)

    def test_la_via_es_un_hueco_que_no_promueve_la_banda(self):
        # Misma regla que la firma 'no_bloqueo' (R6): el hueco con via
        # alternativa NO cuenta como *knockout*.
        _insertar_job(self.connection, "job-1", ALTERNATIVA)
        self.connection.commit()
        _clasificar(self.connection, "job-1", ALTERNATIVA, tipo_via="experiencia")
        evaluador = matching.EvaluadorPaso5(self.connection)
        requisito = evaluador.requisitos_por_job["job-1"][0]
        estado, _conf, con_alternativa = evaluador.evaluar_educacion_con_decision(
            requisito, ALTERNATIVA, "job-1"
        )
        self.assertEqual(estado, "faltante")
        self.assertTrue(con_alternativa)

    def test_sin_via_el_caso_sigue_abierto_para_la_segunda_persona(self):
        _insertar_job(self.connection, "job-1", ALTERNATIVA)
        self.connection.commit()
        _clasificar(
            self.connection, "job-1", ALTERNATIVA, hay_via=False, tipo_via="ninguna"
        )
        evaluador = matching.EvaluadorPaso5(self.connection)
        resultado = evaluador.evaluar_job("job-1")
        # La IA no vio via: el caso NO se cierra solo, espera la firma.
        self.assertEqual(resultado.estado, matching.ESTADO_REVISAR)
        self.assertEqual(resultado.motivo, matching.MOTIVO_EDUCACION_NO_CONFIRMADA)

    def test_la_ia_nunca_descarta_una_vacante(self):
        _insertar_job(self.connection, "job-1", ALTERNATIVA)
        self.connection.commit()
        _clasificar(self.connection, "job-1", ALTERNATIVA, tipo_via="combinacion")
        evaluador = matching.EvaluadorPaso5(self.connection)
        resultado = evaluador.evaluar_job("job-1")
        self.assertNotEqual(resultado.estado, matching.ESTADO_DESCARTADA)

    def test_la_clasificacion_no_pisa_un_veredicto_que_el_motor_ya_dio(self):
        # El texto CONFIRMA el titulo: el motor ya descarta, la clasificacion
        # de la IA ("hay via") NO puede rescatarlo.
        _insertar_job(self.connection, "job-2", BLOQUEANTE)
        self.connection.commit()
        _clasificar(self.connection, "job-2", BLOQUEANTE, tipo_via="experiencia")
        evaluador = matching.EvaluadorPaso5(self.connection)
        resultado = evaluador.evaluar_job("job-2")
        self.assertEqual(resultado.estado, matching.ESTADO_DESCARTADA)
        self.assertEqual(resultado.motivo, matching.MOTIVO_BLOQUEANTE)

    def test_la_firma_manda_sobre_la_clasificacion_de_la_ia(self):
        from jobpulse_v15 import decisiones

        _insertar_job(self.connection, "job-1", ALTERNATIVA)
        self.connection.commit()
        _clasificar(self.connection, "job-1", ALTERNATIVA, tipo_via="experiencia")
        # La segunda persona firma 'bloqueo_real': su veredicto es el que vale.
        decisiones.guardar_decision(
            self.connection,
            job_id="job-1",
            dimension=decisiones.DIMENSION_EDUCACION,
            veredicto=decisiones.VEREDICTO_BLOQUEO_REAL,
            criterio="criterio de prueba",
            revisor="Revisor",
            fecha="2026-12-05",
            text_hash=decisiones.hash_aviso(None, ALTERNATIVA),
        )
        self.connection.commit()
        evaluador = matching.EvaluadorPaso5(self.connection)
        resultado = evaluador.evaluar_job("job-1")
        self.assertEqual(resultado.estado, matching.ESTADO_DESCARTADA)

    def test_la_ia_distingue_lo_que_el_regex_no_distingue(self):
        # HALLAZGO (2026-12-05): el regex `_tiene_alternativa` acierta en
        # "or equivalent experience" Y en "or equivalent field of study": en
        # los dos casos el motor devuelve `confirmada=False` y deja el caso
        # ABIERTO. No puede decir cual de los dos es una via real.
        #
        # La IA SI puede: es el discriminador que faltaba. Con "hay via"
        # (experiencia) el titulo deja de bloquear; con "sin via" (otro
        # titulo) el caso sigue abierto para la segunda persona.
        _insertar_job(self.connection, "job-1", CLARA)
        self.connection.commit()
        evaluador = matching.EvaluadorPaso5(self.connection)
        antes = evaluador.evaluar_job("job-1")
        self.assertEqual(antes.motivo, matching.MOTIVO_EDUCACION_NO_CONFIRMADA)

        _clasificar(self.connection, "job-1", CLARA, tipo_via="experiencia")
        evaluador2 = matching.EvaluadorPaso5(self.connection)
        despues = evaluador2.evaluar_job("job-1")
        self.assertEqual(despues.motivo, matching.MOTIVO_EDUCACION_NO_CUMPLE)
        self.assertNotEqual(despues.estado, matching.ESTADO_DESCARTADA)


class TestPaseDeClasificacion(unittest.TestCase):
    """El pase guarda solo los veredictos utilizables."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.connection = _crear_base(self.tmpdir.name)

    def tearDown(self):
        self.connection.close()
        self.tmpdir.cleanup()

    def test_los_casos_abiertos_son_los_de_la_corrida_vigente(self):
        _insertar_job(self.connection, "job-1", ALTERNATIVA)
        self.connection.execute(
            """
            INSERT INTO job_match (job_id, estado, puntaje, cubiertos, faltantes,
                                   motivo, cobertura, corrida_id, evaluado_at,
                                   valida)
            VALUES ('job-1', 'revisar_a_mano', NULL, '[]', '[]',
                    'educacion_no_confirmada', 0.0, 'corrida-1',
                    '2026-12-05T00:00:00', 1)
            """
        )
        self.connection.commit()
        pendientes = via_alternativa.avisos_pendientes_via(self.connection)
        self.assertEqual(pendientes, ["job-1"])

    def test_una_corrida_invalida_no_cuenta(self):
        _insertar_job(self.connection, "job-1", ALTERNATIVA)
        self.connection.execute(
            """
            INSERT INTO job_match (job_id, estado, puntaje, cubiertos, faltantes,
                                   motivo, cobertura, corrida_id, evaluado_at,
                                   valida)
            VALUES ('job-1', 'revisar_a_mano', NULL, '[]', '[]',
                    'educacion_no_confirmada', 0.0, 'corrida-1',
                    '2026-12-05T00:00:00', 0)
            """
        )
        self.connection.commit()
        self.assertEqual(via_alternativa.avisos_pendientes_via(self.connection), [])


if __name__ == "__main__":
    unittest.main()
