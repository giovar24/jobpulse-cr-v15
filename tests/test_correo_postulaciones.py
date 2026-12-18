# -*- coding: utf-8 -*-
"""Tests del lector de correo de postulaciones (IMAP).

NUNCA hay red en los tests: se usan mensajes .eml sinteticos y un doble de
IMAP. Lo que se verifica ademas:
  * el cuerpo del correo NUNCA se guarda (solo derivados minimos);
  * un rechazo es una SENAL DE PROCESO, no una etiqueta de aptitud.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15.correo_postulaciones import (  # noqa: E402
    ConfigCorreo,
    ErrorCorreoPostulaciones,
    consulta_gmail,
    consulta_imap_estandar,
    mensaje_a_diccionario,
    mensaje_a_senal,
    recolectar_senales,
)
from jobpulse_v15.postulaciones import (  # noqa: E402
    ESTADO_APPLIED,
    ESTADO_INTERVIEW,
    ESTADO_REJECTED,
    PORTAL_WORKDAY,
    clasificar,
)

EML_APLICACION = """From: no-reply@myworkdayjobs.com
To: persona@example.com
Subject: Your application for Support Engineer has been received
Date: Tue, 03 Nov 2026 10:15:00 -0600
Content-Type: text/plain; charset="utf-8"

Thank you for applying to Example Corp.
Apply here: https://example.wd1.myworkdayjobs.com/en-US/External/job/
Costa-Rica/Support-Engineer_R38059
"""

EML_ENTREVISTA = """From: talent@example.com
Subject: Next steps for Support Engineer
Date: Wed, 04 Nov 2026 09:00:00 -0600
Content-Type: text/plain; charset="utf-8"

We would like to schedule an interview with the hiring team.
"""

EML_RECHAZO = """From: no-reply@myworkdayjobs.com
Subject: Update on your application
Date: Wed, 04 Nov 2026 11:00:00 -0600
Content-Type: text/plain; charset="utf-8"

After careful consideration we have not selected your application for this
position. We encourage you to apply again.
"""

EML_PUBLICIDAD = """From: boletin@example.com
Subject: Our new coffee menu is here
Date: Wed, 04 Nov 2026 08:00:00 -0600
Content-Type: text/plain; charset="utf-8"

Check out our latest promotions.
"""

EML_HTML = """From: no-reply@myworkdayjobs.com
Subject: Your application has been received
Date: Wed, 04 Nov 2026 08:00:00 -0600
Content-Type: text/html; charset="utf-8"

<html><body><p>Thank you for applying.</p>
<a href="https://example.wd1.myworkdayjobs.com/en-US/External/job/Costa-Rica/Analyst_JR1234">
Apply</a></body></html>
"""

# Correo real casi siempre es multipart/alternative (text/plain + text/html).
# Los .eml de arriba son de una sola parte; este ejercita la rama multipart de
# `_cuerpo_texto` (donde estaba el bug `part`/`parte`, 2026-12-17).
EML_MULTIPART = """From: no-reply@myworkdayjobs.com
To: persona@example.com
Subject: Your application for Support Engineer has been received
Date: Tue, 03 Nov 2026 10:15:00 -0600
MIME-Version: 1.0
Content-Type: multipart/alternative; boundary="FRONTERA"

--FRONTERA
Content-Type: text/plain; charset="utf-8"

Thank you for applying to Example Corp.
Apply here: https://example.wd1.myworkdayjobs.com/en-US/External/job/
Costa-Rica/Support-Engineer_R38059
--FRONTERA
Content-Type: text/html; charset="utf-8"

<html><body><p>Thank you for applying to Example Corp.</p></body></html>
--FRONTERA--
"""


class _IMAPFalso:
    """Doble minimo de IMAP4_SSL (nunca red)."""

    def __init__(self, mensajes):
        self.mensajes = list(mensajes)
        self.buscadas: list = []
        self.login_recibido = None
        self.cerrado = False

    def login(self, usuario, password):
        self.login_recibido = (usuario, password)
        return ("OK", [b""])

    def select(self, carpeta):
        return ("OK", [b"1"])

    def search(self, charset, *criterios):
        self.buscadas.append(criterios)
        # IMAP real devuelve los numeros separados por espacio en UN bloque.
        numeros = " ".join(str(i) for i in range(1, len(self.mensajes) + 1))
        return ("OK", [numeros.encode()])

    def fetch(self, numero, opciones):
        indice = int(numero) - 1
        return ("OK", [(b"1 (RFC822 {1}", self.mensajes[indice])])

    def logout(self):
        self.cerrado = True
        return ("BYE", [b""])


class _IMAPXGMRawRoto(_IMAPFalso):
    """X-GM-RAW lanza (como el Gmail real cuando la consulta lleva espacios);
    el respaldo ``SINCE <fecha>`` si funciona. Reproduce el bug de 2026-12-17
    (la consulta cruda se mandaba a SINCE y el servidor la rechazaba)."""

    def search(self, charset, *criterios):
        self.buscadas.append(criterios)
        if criterios and criterios[0] == "X-GM-RAW":
            raise RuntimeError(
                "SEARCH command error: BAD [b'Could not parse command']"
            )
        numeros = " ".join(str(i) for i in range(1, len(self.mensajes) + 1))
        return ("OK", [numeros.encode()])


class TestConsulta(unittest.TestCase):
    def test_consulta_gmail_filtra_por_dominio_y_antiguedad(self):
        consulta = consulta_gmail(("myworkdayjobs.com", "greenhouse.io"), 30)

        self.assertIn("newer_than:30d", consulta)
        self.assertIn("myworkdayjobs.com", consulta)
        self.assertIn("greenhouse.io", consulta)

    def test_consulta_imap_estandar_usa_since(self):
        from datetime import datetime

        consulta = consulta_imap_estandar(
            30, datetime(2026, 8, 1)
        )

        self.assertEqual(consulta, "SINCE 01-Aug-2026")


class TestMensajes(unittest.TestCase):
    def test_cabeceras_y_cuerpo(self):
        datos = mensaje_a_diccionario(EML_APLICACION)

        self.assertEqual(datos["remitente"], "no-reply@myworkdayjobs.com")
        self.assertIn("Support Engineer", datos["asunto"])
        self.assertIn("Thank you for applying", datos["cuerpo"])
        self.assertTrue(datos["fecha"].startswith("2026-11-03"))

    def test_clasifica_aplicacion(self):
        senal = mensaje_a_senal(EML_APLICACION)

        self.assertIsNotNone(senal)
        self.assertEqual(senal.estado, ESTADO_APPLIED)
        self.assertEqual(senal.portal, PORTAL_WORKDAY)
        self.assertEqual(senal.source_job_id, "Support-Engineer_R38059")

    def test_clasifica_entrevista(self):
        senal = mensaje_a_senal(EML_ENTREVISTA)

        self.assertEqual(senal.estado, ESTADO_INTERVIEW)

    def test_clasifica_rechazo(self):
        senal = mensaje_a_senal(EML_RECHAZO)

        self.assertEqual(senal.estado, ESTADO_REJECTED)

    def test_el_correo_no_relevante_no_produce_senal(self):
        self.assertIsNone(mensaje_a_senal(EML_PUBLICIDAD))

    def test_html_sin_texto_plano(self):
        senal = mensaje_a_senal(EML_HTML)

        self.assertIsNotNone(senal)
        self.assertEqual(senal.estado, ESTADO_APPLIED)
        self.assertEqual(senal.source_job_id, "Analyst_JR1234")

    def test_la_senal_no_guarda_el_cuerpo(self):
        senal = mensaje_a_senal(EML_RECHAZO)

        self.assertFalse(hasattr(senal, "cuerpo"))
        # Lo que se conserva son derivados minimos.
        self.assertNotIn("careful consideration", senal.__dict__.values())

    def test_multipart_no_revienta_y_clasifica(self):
        # La rama multipart de `_cuerpo_texto` tenia un NameError (`part` en
        # vez de `parte`); el correo real es multipart y reventaba al leerlo.
        senal = mensaje_a_senal(EML_MULTIPART)

        self.assertIsNotNone(senal)
        self.assertEqual(senal.estado, ESTADO_APPLIED)
        self.assertEqual(senal.source_job_id, "Support-Engineer_R38059")


class TestRecoleccion(unittest.TestCase):
    def test_recolecta_las_senales_y_descarta_el_resto(self):
        imap = _IMAPFalso([EML_APLICACION, EML_PUBLICIDAD, EML_ENTREVISTA])

        senales = recolectar_senales(
            usuario="persona@example.com",
            password="app-password",
            config=ConfigCorreo(usuario="persona@example.com"),
            fabrica_imap=lambda host, puerto: imap,
        )

        self.assertEqual([s.estado for s in senales], [ESTADO_APPLIED, ESTADO_INTERVIEW])
        self.assertEqual(imap.login_recibido, ("persona@example.com", "app-password"))
        self.assertTrue(imap.cerrado)

    def test_sin_credencial_no_intenta_conectar(self):
        with self.assertRaises(ErrorCorreoPostulaciones):
            recolectar_senales(
                usuario="",
                password="",
                fabrica_imap=lambda host, puerto: _IMAPFalso([]),
            )

    def test_fallo_de_login_no_deja_la_sesion_abierta(self):
        class _IMAPFallido(_IMAPFalso):
            def login(self, usuario, password):
                raise RuntimeError("credenciales invalidas")

        imap = _IMAPFallido([])
        with self.assertRaises(ErrorCorreoPostulaciones):
            recolectar_senales(
                usuario="persona@example.com",
                password="mala",
                fabrica_imap=lambda host, puerto: imap,
            )
        self.assertTrue(imap.cerrado)

    def test_xgmraw_se_manda_entre_comillas(self):
        # Gmail rechaza X-GM-RAW sin comillas cuando la consulta lleva
        # espacios (bug 2026-12-17): la consulta debe ir entrecomillada.
        imap = _IMAPFalso([EML_APLICACION])

        recolectar_senales(
            usuario="persona@example.com",
            password="app-password",
            config=ConfigCorreo(usuario="persona@example.com"),
            fabrica_imap=lambda host, puerto: imap,
        )

        xgmraw = [c for c in imap.buscadas if c and c[0] == "X-GM-RAW"]
        self.assertTrue(xgmraw, "no se intento ninguna busqueda X-GM-RAW")
        consulta = xgmraw[0][1]
        self.assertTrue(consulta.startswith('"') and consulta.endswith('"'))
        self.assertIn("newer_than:", consulta)
        self.assertIn("from:(", consulta)

    def test_xgmraw_roto_cae_al_respaldo_since(self):
        # Si X-GM-RAW falla, el respaldo es un SINCE con FECHA (no la
        # consulta cruda de Gmail, que el servidor rechaza).
        imap = _IMAPXGMRawRoto([EML_APLICACION, EML_ENTREVISTA])

        senales = recolectar_senales(
            usuario="persona@example.com",
            password="app-password",
            config=ConfigCorreo(usuario="persona@example.com"),
            fabrica_imap=lambda host, puerto: imap,
        )

        self.assertEqual(
            [s.estado for s in senales], [ESTADO_APPLIED, ESTADO_INTERVIEW]
        )
        respaldos = [c for c in imap.buscadas if c and c[0] != "X-GM-RAW"]
        self.assertTrue(respaldos, "no se uso ningun respaldo tras el fallo")
        self.assertTrue(respaldos[0][0].startswith("SINCE"))


class TestFiltroRuido(unittest.TestCase):
    """El ruido de LinkedIn (boletines, conexiones, mensajes, alertas) NO es
    una senal de postulacion, aunque traiga palabras clave. Medido 2026-12-17
    en el buzon real: 30 de 33 senales eran ruido de remitentes de difusion."""

    def test_boletin_linkedin_no_es_senal(self):
        senal = clasificar(
            "newsletters-noreply@linkedin.com",
            "SPECTRAFORCE Workforce Digest: October 2026",
            "This issue covers interview trends and the next steps for recruiters.",
        )
        self.assertIsNone(senal)

    def test_solicitud_de_conexion_no_es_senal(self):
        senal = clasificar(
            "invitations@linkedin.com",
            "I want to connect",
            "You have a new connection request. Would you like to connect?",
        )
        self.assertIsNone(senal)

    def test_mensaje_no_es_senal(self):
        senal = clasificar(
            "messaging-digest-noreply@linkedin.com",
            "Nitin just messaged you",
            "Nitin sent you a message on LinkedIn.",
        )
        self.assertIsNone(senal)

    def test_open_to_work_no_es_senal(self):
        senal = clasificar(
            "messages-noreply@linkedin.com",
            "Alvaro and Stephanie are open to work",
            "Two people in your network are open to work.",
        )
        self.assertIsNone(senal)

    def test_alerta_de_empleo_no_es_senal(self):
        senal = clasificar(
            "jobalerts-noreply@linkedin.com",
            "HCLTech is hiring: Technical Recruiter",
            "A new job matches your search criteria.",
        )
        self.assertIsNone(senal)

    def test_frase_de_conexion_es_ruido_aunque_el_remitente_no_se_conozca(self):
        # La capa de contenido atrapa el ruido aunque el remitente no este
        # en la lista de difusion.
        senal = clasificar(
            "alguien@ejemplo.com",
            "Quick question",
            "I want to connect and also discuss an interview opportunity.",
        )
        self.assertIsNone(senal)

    def test_postulacion_real_de_linkedin_si_es_senal(self):
        # jobs-noreply@linkedin.com SI manda confirmaciones de postulacion.
        senal = clasificar(
            "jobs-noreply@linkedin.com",
            "Your application to Feuji",
            "Thank you for applying. We have received your application.",
        )
        self.assertIsNotNone(senal)
        self.assertEqual(senal.estado, ESTADO_APPLIED)

    def test_confirmacion_con_next_steps_es_applied_no_entrevista(self):
        # «your application was sent ... next steps» no debe quedar como
        # entrevista: "next steps" suelto es una senal debil (2026-12-17).
        senal = clasificar(
            "jobs-noreply@linkedin.com",
            "Giovanni , your application was sent to Feuji",
            "Your application was sent to Feuji. You will be notified about "
            "next steps.",
        )
        self.assertIsNotNone(senal)
        self.assertEqual(senal.estado, ESTADO_APPLIED)

    def test_invitacion_real_a_entrevista_sigue_siendo_entrevista(self):
        # La senal FUERTE de entrevista (schedule/interview) gana sobre
        # applied: no se rompio la deteccion de entrevistas reales.
        senal = clasificar(
            "jobs-noreply@ejemplo.com",
            "Interview invitation",
            "We received your application and would like to schedule an "
            "interview with the team.",
        )
        self.assertIsNotNone(senal)
        self.assertEqual(senal.estado, ESTADO_INTERVIEW)

    def test_inmail_de_reclutador_no_se_filtra(self):
        # Un InMail interactivo (de una persona) no es difusion: se conserva.
        senal = clasificar(
            "inmail-hit-reply@linkedin.com",
            "Amazon Job Opportunity",
            "A recruiter wants to discuss a role with you. We will be in touch.",
        )
        self.assertIsNotNone(senal)


class TestWorkdayMyworkdayCom(unittest.TestCase):
    """Regresión 2026-12-17: la confirmación de postulación de Sysco venía de
    ``sysco@myworkday.com`` —un dominio Distinto de workday.com /
    myworkdayjobs.com (no es subdominio, así que el ``from:`` de Gmail no lo
    catchaba)— con asunto «Online Application Completed»."""

    def test_myworkday_com_es_dominio_portal(self):
        from jobpulse_v15.postulaciones import DOMINIOS_PORTAL, portal_del_remitente

        dominios = [dominio for dominio, _ in DOMINIOS_PORTAL]
        self.assertIn("myworkday.com", dominios)
        self.assertEqual(portal_del_remitente("sysco@myworkday.com"), PORTAL_WORKDAY)

    def test_online_application_completed_es_applied(self):
        senal = clasificar("sysco@myworkday.com", "Online Application Completed", "")

        self.assertIsNotNone(senal)
        self.assertEqual(senal.estado, ESTADO_APPLIED)
        self.assertEqual(senal.portal, PORTAL_WORKDAY)

    def test_la_consulta_incluye_myworkday_com(self):
        from jobpulse_v15.correo_postulaciones import (
            DOMINIOS_POR_DEFECTO,
            consulta_gmail,
        )

        consulta = consulta_gmail(DOMINIOS_POR_DEFECTO, 90)
        self.assertIn("myworkday.com", consulta)


if __name__ == "__main__":
    unittest.main()
