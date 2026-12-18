# -*- coding: utf-8 -*-
"""Tests de la UI v2 (plana y modular).

Dos bloques:
1. Lógica de datos (SIN Tk): store, filtros, formato y exportación CSV.
2. Humo de la ventana (CON Tk): el shell monta la pestaña y la tabla
   muestra los avisos; al seleccionar uno, el panel de detalle se llena.
"""
from __future__ import annotations

import csv
import dataclasses
import gc
import os
import sys
import tempfile
import time
import tkinter as tk
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from jobpulse_v15.candidate_profile import CandidateProfileSuggestion
from jobpulse_v15.db import Database
from jobpulse_v15.repository import Repository
from jobpulse_v15 import scraper
from jobpulse_v15.ui_v2 import configuracion as config_ui
from jobpulse_v15.ui_v2.app import AppShell, PESTANIAS
from jobpulse_v15.ui_v2.data.fuentes import FuentesStore
from jobpulse_v15.ui_v2.data.paso5 import Paso5Store, ResumenPaso5
from jobpulse_v15.ui_v2.data.vacantes import AtsStore, VacanteAts
from jobpulse_v15.ui_v2.data.jobs import (
    JobsStore,
    RawQuery,
    exportar_csv,
    idioma_texto,
    recortar,
    resumen_por_campo,
    salario_texto,
    ubicacion_texto,
)
from jobpulse_v15.ui_v2.data.profile import (
    ProfileQuery,
    ProfileStore,
    fact_desde_sugerencia,
)
from jobpulse_v15.ui_v2.data.profile import exportar_csv as exportar_perfil_csv
from jobpulse_v15.ui_v2.data.postulaciones import PostulacionesStore
from jobpulse_v15.ui_v2.data.vacantes import AtsStore
from jobpulse_v15.ui_v2.tabs import configuracion as config_mod
from jobpulse_v15.ui_v2.tabs import perfil as perfil_mod
from jobpulse_v15.ui_v2.tabs import scraping as scraping_mod
from jobpulse_v15.ui_v2.tabs import vacantes as vacantes_mod
from jobpulse_v15.ui_v2.tabs.base import TabContext
from jobpulse_v15.ui_v2.tabs.postulaciones import PostulacionesTab
from jobpulse_v15.ui_v2.tabs.vacantes import VacantesTab
from jobpulse_v15.ui_v2.theme import (
    DENSIDADES,
    NOMBRES_DENSIDAD,
    PALETAS,
    apply_theme,
    metrics_por_nombre,
)


def _tkroot_reintentos(intentos: int = 5) -> tk.Tk:
    """Root de Tk oculto (Windows a veces falla con 'tk.tcl' no usable)."""
    ultimo: tk.TclError | None = None
    for _ in range(intentos):
        try:
            root = tk.Tk()
            root.withdraw()
            return root
        except tk.TclError as exc:
            ultimo = exc
            time.sleep(0.2)
    raise ultimo if ultimo else RuntimeError("tk.Tk() fallo sin detalle")


class TestDatosCrudos(unittest.TestCase):
    """La capa de datos no depende de Tk."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "ui-v2.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_platform("greenhouse", "Greenhouse", "api")
        self.repository.register_site(
            "intel-cr", "workday", "Intel Careers CR",
            "https://intel.example.test", company_name="Intel", country="CR",
        )
        self.repository.register_site(
            "acme-cr", "greenhouse", "Acme CR",
            "https://acme.example.test", company_name="Acme", country="CR",
        )
        self.repository.save_job(
            {
                "job_id": "workday-REQ-1",
                "title": "Software Engineer",
                "company": "Intel",
                "country": "CR",
                "city": "San Jose",
                "region": "San José",
                "location_raw": "San Jose, Costa Rica",
                "posting_language": "en",
                "date_published": "2026-10-20",
                "salary_raw": "USD 65,000-100,000",
                "salary_min": 65000,
                "salary_max": 100000,
                "salary_currency": "USD",
                "salary_period": "annual",
                "description_raw": "x" * 500,
            },
            site_id="intel-cr",
            source_job_id="REQ-1",
            source_url="https://intel.example.test/jobs/1",
        )
        self.repository.save_job(
            {
                "job_id": "greenhouse-REQ-2",
                "title": "Data Analyst",
                "company": "Acme",
                "country": "CR",
                "location_raw": "Costa Rica (Remote)",
                "posting_language": "es",
                "date_published": "2026-10-21",
                "description_raw": "corto",
            },
            site_id="acme-cr",
            source_job_id="REQ-2",
            source_url="https://acme.example.test/jobs/2",
        )
        self.store = JobsStore(self.repository)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_carga_los_avisos_con_su_plataforma(self):
        filas = self.store.load()
        self.assertEqual(len(filas), 2)
        plataformas = {f.job_id: f.platform for f in filas}
        self.assertEqual(plataformas["workday-REQ-1"], "workday")
        self.assertEqual(plataformas["greenhouse-REQ-2"], "greenhouse")

    def test_filtra_por_plataforma(self):
        filas = self.store.load(RawQuery(plataforma="greenhouse"))
        self.assertEqual([f.job_id for f in filas], ["greenhouse-REQ-2"])

    def test_filtra_por_texto(self):
        filas = self.store.load(RawQuery(texto="Data Analyst"))
        self.assertEqual([f.job_id for f in filas], ["greenhouse-REQ-2"])

    def test_filtra_solo_con_descripcion(self):
        filas = self.store.load(RawQuery(solo_con_descripcion=True))
        self.assertEqual([f.job_id for f in filas], ["workday-REQ-1"])

    def test_detalle_trae_texto_crudo_y_fuentes(self):
        detalle = self.store.detail("workday-REQ-1")
        self.assertIsNotNone(detalle)
        self.assertEqual(len(detalle.description_raw), 500)
        self.assertEqual(detalle.row.salary_raw, "USD 65,000-100,000")
        self.assertEqual(len(detalle.sources), 1)
        self.assertEqual(detalle.sources[0]["site_id"], "intel-cr")

    def test_resumen_por_campo(self):
        resumen = resumen_por_campo(self.store.load())
        self.assertEqual(resumen["total"], 2)
        self.assertEqual(resumen["con_descripcion"], 1)
        self.assertEqual(resumen["con_salario"], 1)
        self.assertEqual(resumen["con_fecha"], 2)

    def test_formatos_puros(self):
        fila = self.store.load(RawQuery(plataforma="workday"))[0]
        self.assertEqual(idioma_texto("es"), "Español")
        self.assertEqual(idioma_texto(""), "Sin determinar")
        self.assertIn("USD", salario_texto(fila))
        self.assertEqual(ubicacion_texto(fila), "San Jose, Costa Rica")
        self.assertEqual(recortar("a" * 100, 10), "aaaaaaaaa…")

    def test_el_salario_de_relleno_se_muestra_como_sin_dato(self):
        """El "₡1 - ₡1" de ANE NO se muestra: es un marcador de posicion.

        Decision del usuario (2026-12-10): "ocultarlo y marcarlo como sin
        dato". Mostrar "₡1 - ₡1" hace pensar que el puesto paga 1 colon.
        """
        fila = dataclasses.replace(
            self.store.load(RawQuery(plataforma="workday"))[0],
            salary_min=None,
            salary_raw="₡1 - ₡1",
        )
        self.assertEqual(salario_texto(fila), "Sin dato")

    def test_el_contador_de_salario_ignora_el_relleno(self):
        """Un aviso con "₡1 - ₡1" cuenta como SIN salario, no como con salary."""
        fila = dataclasses.replace(
            self.store.load(RawQuery(plataforma="workday"))[0],
            salary_min=None,
            salary_raw="₡1 - ₡1",
        )
        resumen = resumen_por_campo([fila])
        self.assertEqual(resumen["con_salario"], 0)
        # El resto de los formatos reales sigue contando
        real = self.store.load(RawQuery(plataforma="workday"))[0]
        self.assertEqual(resumen_por_campo([real])["con_salario"], 1)

    def test_exporta_csv(self):
        filas = self.store.load()
        destino = Path(self.temp_dir.name) / "salida.csv"
        total = exportar_csv(filas, destino)
        self.assertEqual(total, 2)
        with destino.open(encoding="utf-8-sig") as archivo:
            leido = list(csv.DictReader(archivo))
        self.assertEqual(len(leido), 2)
        self.assertEqual(leido[0]["job_id"], filas[0].job_id)


class TestShellVisual(unittest.TestCase):
    """El shell monta la app y la pestaña de datos crudos."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "ui-v2.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_site(
            "intel-cr", "workday", "Intel Careers CR",
            "https://intel.example.test", company_name="Intel", country="CR",
        )
        self.repository.save_job(
            {
                "job_id": "workday-REQ-1",
                "title": "Software Engineer",
                "company": "Intel",
                "country": "CR",
                "city": "San Jose",
                "location_raw": "San Jose, Costa Rica",
                "posting_language": "en",
                "date_published": "2026-10-20",
                "description_raw": "x" * 500,
            },
            site_id="intel-cr",
            source_job_id="REQ-1",
            source_url="https://intel.example.test/jobs/1",
        )
        self.root = _tkroot_reintentos()
        self.theme = apply_theme(self.root)
        self.shell = AppShell(self.root, self.repository, theme=self.theme)

    def tearDown(self):
        self.root.update_idletasks()
        self.root.destroy()
        gc.collect()
        self.temp_dir.cleanup()

    def test_registra_las_pestanas_registradas(self):
        self.assertEqual(len(self.shell.instancias), len(PESTANIAS))
        self.assertEqual(self.shell.pestana_activa().key, "crudos")

    def test_la_tabla_muestra_los_avisos(self):
        self.root.update()
        pestana = self.shell.pestana_activa()
        pestana.refresh()
        self.root.update()
        tabla = pestana._widgets["tabla"]
        self.assertEqual(tabla.get_children(), ("workday-REQ-1",))
        valores = tabla.item("workday-REQ-1", "values")
        self.assertIn("Software Engineer", valores)

    def test_seleccionar_una_fila_llena_el_detalle(self):
        self.root.update()
        pestana = self.shell.pestana_activa()
        pestana.refresh()
        tabla = pestana._widgets["tabla"]
        tabla.selection_set("workday-REQ-1")
        self.root.update()
        self.assertIsNotNone(pestana.detalle)
        self.assertEqual(pestana.detalle.row.job_id, "workday-REQ-1")
        self.assertEqual(pestana._widgets["kv"]["job_id"].value_label.cget("text"),
                         "workday-REQ-1")

    def test_las_tarjetas_de_resumen_estan_colocadas(self):
        """Regresion: un StatTile sin empaquetar no lo gestiona ningun gestor."""
        self.root.update()
        pestana = self.shell.pestana_activa()
        pestana.refresh()
        self.root.update()
        for clave, tile in pestana._tiles.items():
            with self.subTest(tarjeta=clave):
                self.assertEqual(tile.winfo_manager(), "pack")
                self.assertTrue(tile.pack_info())

    def test_las_fuentes_ttk_son_interpretables_por_tk(self):
        """Regresion: font='Segoe UI' sin llaves rompe el render del Treeview."""
        from tkinter import font as tkfont
        for estilo in ("Flat.Treeview", "Flat.Treeview.Heading",
                       "Flat.TButton", "TEntry"):
            with self.subTest(estilo=estilo):
                espec = self.theme.styles.lookup(estilo, "font")
                self.assertTrue(espec, f"{estilo} sin fuente")
                fuente = tkfont.Font(root=self.root, font=espec)
                self.assertEqual(fuente.actual("family"), self.theme.metrics.font_family)


class TestShellSinAvisos(unittest.TestCase):
    """La pestaña debe abrir sin avisos (estado vacío) sin romperse."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "vacia.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.root = _tkroot_reintentos()
        self.theme = apply_theme(self.root)
        self.shell = AppShell(self.root, self.repository, theme=self.theme)

    def tearDown(self):
        self.root.update_idletasks()
        self.root.destroy()
        gc.collect()
        self.temp_dir.cleanup()

    def test_refresh_sin_avisos_muestra_el_estado_vacio(self):
        self.root.update()
        pestana = self.shell.pestana_activa()
        pestana.refresh()  # no debe lanzar (pack vs grid)
        self.root.update()
        self.assertEqual(pestana._widgets["tabla"].get_children(), ())
        vacio = pestana._widgets["vacio"]
        self.assertEqual(vacio.winfo_manager(), "grid")  # mismo gestor que el marco
        self.assertTrue(vacio.grid_info())
        self.assertEqual(pestana._widgets["estado"].cget("text").split()[0], "0")


class TestPerfilStore(unittest.TestCase):
    """La capa de datos del perfil no depende de Tk."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "perfil.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.store = ProfileStore(self.repository)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_guarda_y_lista(self):
        self.store.save("language", "en", "Inglés", qualifier="B2")
        hechos = self.store.load()
        self.assertEqual(len(hechos), 1)
        self.assertEqual(hechos[0].category, "language")
        self.assertEqual(hechos[0].value_code, "en")
        self.assertEqual(hechos[0].nivel_legible, "B2")
        self.assertEqual(hechos[0].origin, "manual")

    def test_actualiza_por_categoria_y_codigo(self):
        self.store.save("skill", "python", "Python")
        self.store.save("skill", "python", "Python avanzado", qualifier="avanzado")
        hechos = self.store.load()
        self.assertEqual(len(hechos), 1)
        self.assertEqual(hechos[0].value_text, "Python avanzado")

    def test_elimina(self):
        self.store.save("skill", "python", "Python")
        fact_id = self.store.load()[0].fact_id
        self.assertTrue(self.store.delete(fact_id))
        self.assertEqual(self.store.load(), [])
        self.assertFalse(self.store.delete(fact_id))

    def test_estado_educacion_y_numero_solo_en_su_categoria(self):
        self.store.save("education", "bachelor", "Bachillerato",
                        education_status="completed")
        self.store.save("experience", "total", "Experiencia", numeric_value="3", unit="years")
        # En otra categoría el estado/numero se descartan (no rompen el guardado).
        self.store.save("skill", "python", "Python",
                        education_status="completed", numeric_value="9")
        por_clave = {(h.category, h.value_code): h for h in self.store.load()}
        self.assertEqual(por_clave[("education", "bachelor")].education_status, "completed")
        self.assertEqual(por_clave[("experience", "total")].numeric_value, 3.0)
        self.assertEqual(por_clave[("experience", "total")].nivel_legible, "3 years")
        self.assertEqual(por_clave[("skill", "python")].education_status, "")
        self.assertIsNone(por_clave[("skill", "python")].numeric_value)

    def test_filtra_por_categoria_y_texto(self):
        self.store.save("skill", "python", "Python")
        self.store.save("language", "en", "Inglés")
        self.assertEqual([h.value_code for h in self.store.load(ProfileQuery(categoria="skill"))],
                         ["python"])
        self.assertEqual([h.value_code for h in self.store.load(ProfileQuery(texto="ingl"))],
                         ["en"])

    def test_resumen(self):
        self.store.save("skill", "python", "Python")
        self.store.save("skill", "sql", "SQL")
        self.store.save("language", "en", "Inglés")
        resumen = self.store.resumen(self.store.load())
        self.assertEqual(resumen.total, 3)
        self.assertEqual(resumen.categorias_cubiertas, 2)
        self.assertEqual(resumen.por_categoria["skill"], 2)
        self.assertEqual(resumen.manuales, 3)
        self.assertEqual(resumen.importados, 0)

    def test_importa_y_revierte(self):
        total = self.store.import_facts("cv.pdf", [
            {"category": "skill", "value_code": "python", "value_text": "Python"},
            {"category": "language", "value_code": "en", "value_text": "Inglés",
             "qualifier": "B2"},
        ])
        self.assertEqual(total, 2)
        self.assertEqual(self.store.resumen(self.store.load()).importados, 2)
        self.assertEqual(len(self.store.importaciones()), 1)
        resultado = self.store.revertir_ultima()
        self.assertEqual(resultado["removed"], 2)
        self.assertEqual(self.store.load(), [])

    def test_fact_desde_sugerencia_respeta_categorias(self):
        skill = fact_desde_sugerencia(CandidateProfileSuggestion(
            category="skill", value_code="python", value_text="Python",
        ))
        self.assertEqual(skill["category"], "skill")
        self.assertIsNone(skill["education_status"])
        self.assertIsNone(skill["numeric_value"])
        edu = fact_desde_sugerencia(CandidateProfileSuggestion(
            category="education", value_code="bachelor", value_text="Bachillerato",
            education_status="completed",
        ))
        self.assertEqual(edu["education_status"], "completed")

    def test_exporta_csv(self):
        self.store.save("skill", "python", "Python")
        destino = Path(self.temp_dir.name) / "perfil.csv"
        total = exportar_perfil_csv(self.store.load(), destino)
        self.assertEqual(total, 1)
        with destino.open(encoding="utf-8-sig") as archivo:
            leido = list(csv.DictReader(archivo))
        self.assertEqual(leido[0]["value_code"], "python")


class TestPerfilTab(unittest.TestCase):
    """La pestaña de perfil monta, lista y permite dar de alta."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "perfil-ui.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.root = _tkroot_reintentos()
        self.theme = apply_theme(self.root)
        self.shell = AppShell(self.root, self.repository, theme=self.theme)
        self.shell.mostrar(1)  # pestaña "perfil"
        self.pestana = self.shell.pestana_activa()
        self.assertEqual(self.pestana.key, "perfil")
        # Silencia los diálogos modales durante el test.
        self._patch = unittest.mock.patch.object(
            perfil_mod.messagebox, "showinfo",
            side_effect=lambda *a, **k: None,
        )
        self._patch.start()
        self.addCleanup(self._patch.stop)

    def tearDown(self):
        self.root.update_idletasks()
        self.root.destroy()
        gc.collect()
        self.temp_dir.cleanup()

    def _cargar_fact_manual(self):
        self.pestana._widgets["categoria"].current(0)  # contact
        self.pestana._set_entry("codigo", "nombre")
        self.pestana._set_entry("valor", "Giovanni")
        self.pestana.guardar()

    def test_alta_manual_llena_la_tabla(self):
        self._cargar_fact_manual()
        self.assertEqual(len(self.pestana._widgets["tabla"].get_children()), 1)
        self.assertEqual(self.repository.list_candidate_profile_facts()[0]["value_text"],
                         "Giovanni")

    def test_seleccionar_carga_el_formulario(self):
        self._cargar_fact_manual()
        tabla = self.pestana._widgets["tabla"]
        tabla.selection_set(tabla.get_children()[0])
        self.root.update()
        self.assertEqual(self.pestana._get_entry("codigo"), "nombre")
        self.assertEqual(self.pestana._get_entry("valor"), "Giovanni")
        self.assertEqual(self.pestana._editando_id is not None, True)

    def test_estado_educacion_solo_activo_en_education(self):
        combos = self.pestana._widgets
        combos["categoria"].current(0)  # contact
        self.pestana._aplicar_categoria()
        self.assertEqual(str(combos["estado_educacion"].cget("state")), "disabled")
        categoria_educacion = list(
            perfil_mod.CATEGORIAS
        ).index("education")
        combos["categoria"].current(categoria_educacion)
        self.pestana._aplicar_categoria()
        self.assertEqual(str(combos["estado_educacion"].cget("state")), "readonly")

    def test_refresh_sin_datos_no_rompe(self):
        self.pestana.refresh()
        self.root.update()
        self.assertEqual(self.pestana._widgets["tabla"].get_children(), ())
        self.assertEqual(self.pestana._widgets["vacio"].winfo_manager(), "grid")

    def test_el_flujo_completar_perfil_guarda_y_deja_de_preguntar(self):
        """Flujo completo: el hueco se guarda y desaparece del cuestionario.

        Se parchea el diálogo para no abrir ventana: lo que se prueba es el
        ENCUADRE de la pestaña (calcular huecos -> guardar -> recalcular).
        """
        from jobpulse_v15.perfil_huecos import Hueco, HuecosPerfil

        huecos = HuecosPerfil(
            faltan=(Hueco(categoria="skill", codigo="python", avisos=3),),
            areas_catalogo=(("informatica", "Informática"),),
        )

        class _FalsoDialogo:
            @staticmethod
            def mostrar(_parent, _theme, _huecos):
                return {
                    "facts": [
                        {"category": "skill", "value_code": "python",
                         "value_text": "Python"},
                    ],
                    "areas": ["informatica"],
                }

        with unittest.mock.patch.object(
            perfil_mod, "CompletarPerfilDialog", _FalsoDialogo
        ):
            self.pestana.completar_perfil()

        hechos = self.repository.list_candidate_profile_facts()
        self.assertEqual(
            sorted((h["category"], h["value_code"]) for h in hechos),
            [("area", "informatica"), ("skill", "python")],
        )
        # Relleno una sola vez: el hueco ya no se vuelve a preguntar.
        self.assertNotIn(
            "python", [h.codigo for h in self.pestana.store.huecos().faltan]
        )
        # Y el área quedó marcada.
        self.assertIn(
            "informatica", self.pestana.store.huecos().areas_marcadas
        )

    def test_el_flujo_extraer_de_cv_guarda_lo_que_el_usuario_marca(self):
        """Flujo «Extraer de CV»: extraer -> revisar -> guardar.

        Se parchea el diálogo (para no abrir ventana) y la extracción (para
        no llamar a la IA): lo que se prueba es el ENCUADRE de la pestaña.
        """
        from jobpulse_v15.extraccion_perfil import HechoPropuesto, PropuestaPerfil

        propuesta = PropuestaPerfil(fuente="cv.md")
        propuesta.hechos = [
            HechoPropuesto(
                category="skill", value_code="python", value_text="Python",
                codigo_canonico="python", origen="ia", confianza=1.0,
            ),
            HechoPropuesto(
                category="skill", value_code="inventada", value_text="Inventada",
                codigo_canonico=None, origen="ia", confianza=0.5,
            ),
        ]

        class _FalsoDialogo:
            @staticmethod
            def mostrar(_parent, _theme, _propuesta):
                # El usuario marca SOLO el que tiene codigo.
                return [h for h in _propuesta.hechos if h.codigo_canonico]

        with unittest.mock.patch.object(
            perfil_mod, "ExtraccionPerfilDialog", _FalsoDialogo
        ), unittest.mock.patch.object(
            perfil_mod.filedialog, "askopenfilename", return_value="cv.md"
        ), unittest.mock.patch.object(
            self.pestana, "_confirmar_ia_externa", return_value=True
        ), unittest.mock.patch.object(
            self.pestana.store, "extraer_perfil", return_value=propuesta
        ):
            self.pestana.extraer_de_cv()

        hechos = self.repository.list_candidate_profile_facts()
        self.assertEqual(
            [(h["category"], h["value_code"]) for h in hechos],
            [("skill", "python")],
        )
        # El hecho guardado lleva codigo canonico (lo que el motor lee).
        self.assertEqual(hechos[0]["codigo_canonico"], "python")

    def test_el_flujo_extraer_de_cv_no_guarda_si_se_cancela(self):
        from jobpulse_v15.extraccion_perfil import HechoPropuesto, PropuestaPerfil

        propuesta = PropuestaPerfil(fuente="cv.md")
        propuesta.hechos = [
            HechoPropuesto(
                category="skill", value_code="python", value_text="Python",
                codigo_canonico="python", origen="ia", confianza=1.0,
            ),
        ]

        class _DialogoCancelado:
            @staticmethod
            def mostrar(_parent, _theme, _propuesta):
                return None

        with unittest.mock.patch.object(
            perfil_mod, "ExtraccionPerfilDialog", _DialogoCancelado
        ), unittest.mock.patch.object(
            perfil_mod.filedialog, "askopenfilename", return_value="cv.md"
        ), unittest.mock.patch.object(
            self.pestana, "_confirmar_ia_externa", return_value=True
        ), unittest.mock.patch.object(
            self.pestana.store, "extraer_perfil", return_value=propuesta
        ):
            self.pestana.extraer_de_cv()

        self.assertEqual(self.repository.list_candidate_profile_facts(), [])


class TestStoreHuecos(unittest.TestCase):
    """La capa de datos expone los huecos y sincroniza las áreas."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "huecos-ui.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.store = ProfileStore(self.repository)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_sincronizar_areas_deja_exacto_el_conjunto(self):
        from jobpulse_v15 import areas as areas_mod
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(self.database.path)) as connection:
            areas_mod.sembrar_taxonomia(connection)
            connection.commit()

        resultado = self.store.sincronizar_areas(["informatica", "ventas"])
        self.assertEqual(resultado["guardadas"], 2)
        self.assertEqual(resultado["quitadas"], 0)

        hechos = self.store.load(ProfileQuery(categoria="area"))
        self.assertEqual(
            sorted(h.value_code for h in hechos), ["informatica", "ventas"]
        )

    def test_sincronizar_areas_quita_las_que_dejan_de_estar(self):
        from jobpulse_v15 import areas as areas_mod
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(self.database.path)) as connection:
            areas_mod.sembrar_taxonomia(connection)
            connection.commit()

        self.store.sincronizar_areas(["informatica", "ventas"])
        resultado = self.store.sincronizar_areas(["informatica"])
        self.assertEqual(resultado["quitadas"], 1)
        self.assertEqual(resultado["guardadas"], 0)

        hechos = self.store.load(ProfileQuery(categoria="area"))
        self.assertEqual([h.value_code for h in hechos], ["informatica"])

    def test_sincronizar_areas_es_idempotente(self):
        from jobpulse_v15 import areas as areas_mod
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(self.database.path)) as connection:
            areas_mod.sembrar_taxonomia(connection)
            connection.commit()

        self.store.sincronizar_areas(["informatica"])
        resultado = self.store.sincronizar_areas(["informatica"])
        self.assertEqual(resultado["guardadas"], 0)
        self.assertEqual(resultado["quitadas"], 0)
        self.assertEqual(
            len(self.store.load(ProfileQuery(categoria="area"))), 1
        )

    def test_save_many_guarda_los_hechos(self):
        total = self.store.save_many([
            {"category": "skill", "value_code": "python", "value_text": "Python"},
        ])
        self.assertEqual(total, 1)
        hechos = self.store.load(ProfileQuery(categoria="skill"))
        self.assertEqual([h.value_code for h in hechos], ["python"])


class TestDialogoCompletarPerfil(unittest.TestCase):
    """El diálogo «Completar perfil» muestra los huecos y devuelve lo marcado."""

    def setUp(self):
        from jobpulse_v15.perfil_huecos import HuecosPerfil, Hueco

        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "dialogo.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.root = _tkroot_reintentos()
        self.theme = apply_theme(self.root)
        self.huecos = HuecosPerfil(
            faltan=(
                Hueco(categoria="skill", codigo="python", avisos=31,
                      niveles=("required",)),
                Hueco(categoria="skill", codigo="excel", avisos=12),
            ),
            areas_catalogo=(("informatica", "Informática"),),
            areas_marcadas=(),
        )

    def tearDown(self):
        self.root.update_idletasks()
        self.root.destroy()
        gc.collect()
        self.temp_dir.cleanup()

    def _abrir(self):
        from jobpulse_v15.ui_v2.dialogs import CompletarPerfilDialog

        dialogo = CompletarPerfilDialog(self.root, self.theme, self.huecos)
        self.root.update()
        return dialogo

    def test_lista_los_huecos_y_las_areas(self):
        dialogo = self._abrir()
        self.assertEqual(len(dialogo._variables), 2)
        self.assertEqual(len(dialogo._areas), 1)
        dialogo.destroy()

    def test_devuelve_solo_los_marcados(self):
        dialogo = self._abrir()
        dialogo._variables[0][0].set(True)
        dialogo._areas["informatica"].set(True)
        dialogo._aceptar()
        self.assertIsNotNone(dialogo.resultado)
        self.assertEqual(
            [h["value_code"] for h in dialogo.resultado["facts"]], ["python"]
        )
        self.assertEqual(dialogo.resultado["areas"], ["informatica"])

    def test_cancelar_no_devuelve_nada(self):
        dialogo = self._abrir()
        dialogo._variables[0][0].set(True)
        dialogo._cancelar()
        self.assertIsNone(dialogo.resultado)

    def test_el_filtro_oculta_las_filas_que_no_coinciden(self):
        dialogo = self._abrir()
        # Las secciones: (marco, [(fila, texto_buscable)]). La de skills es
        # la segunda (la primera es la de areas).
        seccion = dialogo._secciones[1]
        filas = dict((texto, fila) for fila, texto in seccion[1])
        dialogo._filtrar("excel")
        self.root.update()
        # La fila de 'excel' sigue visible; la de 'python' no.
        self.assertNotEqual(filas["excel"].winfo_manager(), "")
        self.assertEqual(filas["python"].winfo_manager(), "")
        dialogo.destroy()


class TestVacantesTab(unittest.TestCase):
    """La pestaña del ranking ATS se monta y no rompe el shell."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "ui-v2-vacantes.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.root = _tkroot_reintentos()
        self.theme = apply_theme(self.root)

    def tearDown(self):
        self.root.update_idletasks()
        self.root.destroy()
        gc.collect()
        self.temp_dir.cleanup()

    def _pestana(self) -> "VacantesTab":
        contexto = TabContext(
            repository=self.repository,
            theme=self.theme,
            services={"ats_store": AtsStore(self.repository)},
        )
        pestana = VacantesTab(contexto)
        marco = pestana.build(self.root)
        marco.grid(row=0, column=0, sticky="nsew")
        self.root.update()
        return pestana

    def test_la_pestana_esta_registrada(self):
        self.assertIn("vacantes", [clase.key for clase in PESTANIAS])

    def test_se_monta_con_la_tabla_vacia(self):
        pestana = self._pestana()
        pestana.refresh()
        self.root.update()
        self.assertEqual(pestana._widgets["tabla"].get_children(), ())
        self.assertEqual(pestana._widgets["vacio"].winfo_manager(), "grid")
        self.assertIn("estado", pestana._widgets)
        self.assertIn("detalle", pestana._widgets)

    def test_el_detalle_empaqueta_sus_secciones(self):
        """Las secciones del detalle deben estar EMPACADAS (si no, invisibles).

        Bug latente corregido al anadir la nota de huecos: `seccion()` creaba
        el marco y lo devolvia SIN `pack`, asi que todo el panel de detalle
        quedaba creado pero fuera de la vista.
        """
        pestana = self._pestana()
        for clave in ("bloque_cubiertas", "bloque_faltantes", "bloque_nota"):
            self.assertEqual(
                pestana._widgets[clave].winfo_manager(), "pack", clave
            )
        self.assertIn("nota_resumen", pestana._widgets)
        self.assertIn("nota_boton", pestana._widgets)

    def test_el_detalle_muestra_la_nota_de_huecos_sin_generarla(self):
        """Sin nota guardada, el detalle muestra el aviso de que es informativa."""
        pestana = self._pestana()
        fila = VacanteAts(
            job_id="job-sin-nota", title="Puesto", company="Acme", area="IT",
            score=60.0, veredicto="ajustable", skills_pct=None,
            experiencia_pct=None, educacion_pct=None, idiomas_pct=None,
        )
        pestana.detalle = fila
        pestana._pintar_detalle(fila)
        self.root.update()
        self.assertIn("informativa", pestana._widgets["nota_resumen"].cget("text").lower())
        self.assertEqual(
            pestana._widgets["nota_boton"].cget("text"), "Generar nota (IA)"
        )

    def test_sin_avisos_no_lanza_el_calculo_pesado(self):
        pestana = self._pestana()
        pestana.recalcular()
        self.root.update()
        self.assertFalse(pestana._calculando)
        self.assertEqual(pestana._widgets["estado"].cget("text"), "No hay avisos guardados para rankear.")

    def test_el_calculo_en_segundo_plano_pinta_la_tabla(self):
        """El `after` va por el marco de la pestaña (no es un widget Tk)."""
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_site(
            "intel-cr", "workday", "Intel Careers CR",
            "https://intel.example.test", company_name="Intel", country="CR",
        )
        self.repository.save_job(
            {
                "job_id": "workday-REQ-1",
                "title": "IT Support Specialist",
                "company": "Intel",
                "country": "CR",
                "location_raw": "San Jose, Costa Rica",
                "posting_language": "en",
                "date_published": "2026-10-20",
                "description_raw": "Soporte TI con Active Directory y ServiceNow. " * 5,
            },
            site_id="intel-cr",
            source_job_id="REQ-1",
            source_url="https://intel.example.test/jobs/REQ-1",
        )
        pestana = self._pestana()
        pestana.recalcular()
        for _ in range(100):
            self.root.update()
            if not pestana._calculando:
                break
            time.sleep(0.02)
        self.assertFalse(pestana._calculando)
        self.assertEqual(len(pestana._widgets["tabla"].get_children()), 1)
        self.assertEqual(pestana.filas[0].title, "IT Support Specialist")

    def test_columna_requisitos_y_filtro_de_requisitos_obligatorios(self):
        """O2.2: columna "Req." + casilla "solo con requisitos obligatorios"."""
        pestana = self._pestana()
        pestana.filas = [
            VacanteAts(job_id="job-a", title="Puesto A", company="Acme",
                       area="—", score=70.0, veredicto="ajustable",
                       skills_pct=None,
                       experiencia_pct=None, educacion_pct=None,
                       idiomas_pct=None, req_obligatorios=3),
            VacanteAts(job_id="job-b", title="Puesto B", company="Acme",
                       area="—", score=50.0, veredicto="debil",
                       skills_pct=None,
                       experiencia_pct=None, educacion_pct=None,
                       idiomas_pct=None, req_obligatorios=0),
        ]
        pestana._pintar_tabla()
        self.root.update()

        tabla = pestana._widgets["tabla"]
        self.assertEqual(tabla.set("job-a", "req"), "3")
        self.assertEqual(tabla.set("job-b", "req"), "0")
        self.assertEqual(len(tabla.get_children()), 2)

        pestana._widgets["solo_requisitos"].set(True)
        pestana._pintar_tabla()
        self.root.update()
        self.assertEqual(tabla.get_children(), ("job-a",))

        pestana._widgets["solo_requisitos"].set(False)
        pestana._pintar_tabla()
        self.root.update()
        self.assertEqual(len(tabla.get_children()), 2)

    def test_el_paso5_persiste_la_corrida_y_puebla_la_columna(self):
        """El botón corre el matching y deja la corrida en `job_match`."""
        pestana = self._pestana()
        # La fila del ranking (con su estado del Paso 5).
        pestana.filas = [
            VacanteAts(job_id="job-a", title="Puesto A", company="Acme",
                       area="—", score=70.0, veredicto="ajustable",
                       skills_pct=None,
                       experiencia_pct=None, educacion_pct=None,
                       idiomas_pct=None)
        ]
        pestana._pintar_tabla()
        self.root.update()

        with unittest.mock.patch.object(
                pestana.paso5, "ejecutar",
                return_value=ResumenPaso5(
                    corrida_id="20261103_101010", evaluadas=1,
                    conteo=(("compatible", "cumple", 1),),
                )) as ejecutar:
            with unittest.mock.patch.object(
                    pestana.store, "estados_paso5",
                    return_value={"job-a": "compatible"}):
                with unittest.mock.patch.object(
                        vacantes_mod.messagebox, "showinfo") as info:
                    pestana.ejecutar_paso5()
                    for _ in range(100):
                        self.root.update()
                        if not pestana._corriendo_paso5:
                            break
                        time.sleep(0.02)
        self.assertTrue(ejecutar.called)
        self.assertFalse(pestana._corriendo_paso5)
        # La columna "Paso 5" de la tabla se puebla sola.
        valores = pestana._widgets["tabla"].item("job-a", "values")
        self.assertEqual(valores[-1], "compatible")
        self.assertIn("20261103_101010",
                      pestana._widgets["estado"].cget("text"))
        self.assertTrue(info.called)


class TestPostulacionesTab(unittest.TestCase):
    """La pestaña del registro de postulaciones (estado + bitácora)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "ui-v2-postulaciones.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.root = _tkroot_reintentos()
        self.theme = apply_theme(self.root)
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_site(
            "workday-demo", "workday", "Demo", "https://demo.example.test",
            company_name="Demo", country="CR",
        )
        self.repository.save_job(
            {
                "job_id": "workday-REQ-1",
                "title": "IT Support Specialist",
                "company": "Demo",
                "country": "CR",
                "posting_language": "en",
                "description_raw": "Soporte TI con ServiceNow.",
            },
            site_id="workday-demo",
            source_job_id="REQ-1",
            source_url="https://demo.example.test/jobs/REQ-1",
        )

    def tearDown(self):
        self.root.update_idletasks()
        self.root.destroy()
        gc.collect()
        self.temp_dir.cleanup()

    def _pestana(self) -> PostulacionesTab:
        contexto = TabContext(
            repository=self.repository,
            theme=self.theme,
            services={},
        )
        pestana = PostulacionesTab(contexto)
        marco = pestana.build(self.root)
        marco.grid(row=0, column=0, sticky="nsew")
        self.root.update()
        return pestana

    def test_la_pestana_esta_registrada_despues_de_vacantes(self):
        claves = [clase.key for clase in PESTANIAS]
        self.assertIn("postulaciones", claves)
        self.assertEqual(
            claves.index("postulaciones"), claves.index("vacantes") + 1
        )

    def test_se_monta_vacia(self):
        pestana = self._pestana()
        pestana.refresh()
        self.root.update()

        self.assertEqual(pestana._widgets["tabla"].get_children(), ())
        self.assertEqual(pestana._widgets["vacio"].winfo_manager(), "grid")
        self.assertIn(
            "Sin postulaciones", pestana._widgets["estado"].cget("text")
        )

    def test_muestra_la_postulacion_registrada_y_su_bitacora(self):
        self.repository.registrar_postulacion(
            "workday-REQ-1", "interview", fecha="2026-12-01 09:00:00"
        )
        pestana = self._pestana()
        pestana.refresh()
        self.root.update()

        self.assertEqual(
            pestana._widgets["tabla"].get_children(), ("workday-REQ-1",)
        )
        valores = pestana._widgets["tabla"].item("workday-REQ-1", "values")
        self.assertEqual(valores[0], "Entrevista")
        self.assertEqual(valores[1], "IT Support Specialist")

        pestana._widgets["tabla"].selection_set("workday-REQ-1")
        pestana._on_seleccion()
        self.root.update()

        self.assertEqual(
            pestana._widgets["detalle_kv"]["titulo"].cget("text"),
            "IT Support Specialist",
        )
        self.assertEqual(
            pestana._widgets["detalle_kv"]["estado"].cget("text"), "Entrevista"
        )
        self.assertGreater(
            len(pestana._widgets["bitacora"].winfo_children()), 0
        )

    def test_el_resumen_cuenta_los_estados(self):
        self.repository.registrar_postulacion(
            "workday-REQ-1", "interview", fecha="2026-12-01 09:00:00"
        )
        store = PostulacionesStore(self.repository)

        datos = store.resumen()

        self.assertEqual(datos["total"], 1)
        self.assertEqual(datos["interview"], 1)
        self.assertEqual(datos["applied"], 0)
        self.assertEqual(datos["sin_respuesta"], 0)

    # -- configurar el acceso al correo (credencial IMAP desde la UI) --

    def test_guardar_credencial_correo_usa_upsert_credencial(self):
        # La app-password va al keyring vía upsert_credencial (se parchea para
        # no tocar las credenciales reales del usuario en el test).
        store = PostulacionesStore(self.repository)
        with unittest.mock.patch(
            "jobpulse_v15.ui_v2.data.postulaciones.upsert_credencial"
        ) as upsert:
            upsert.return_value = {"empresa": "gmail", "usuario": "yo@gmail.com"}
            resultado = store.guardar_credencial_correo("yo@gmail.com", "app-pass")
        upsert.assert_called_once_with("gmail", "yo@gmail.com", "app-pass")
        self.assertEqual(resultado["usuario"], "yo@gmail.com")

    def test_guardar_credencial_correo_rechaza_usuario_o_clave_vacia(self):
        store = PostulacionesStore(self.repository)
        with self.assertRaises(ValueError):
            store.guardar_credencial_correo("yo@gmail.com", "")
        with self.assertRaises(ValueError):
            store.guardar_credencial_correo("", "app-pass")

    def test_dialogo_correo_precarga_usuario_y_devuelve_los_valores(self):
        from jobpulse_v15.ui_v2.dialogs import ConfigurarCorreoDialog

        dlg = ConfigurarCorreoDialog(self.root, self.theme, "yo@gmail.com")
        self.root.update()
        self.assertEqual(dlg._var_usuario.get(), "yo@gmail.com")
        self.assertEqual(dlg._var_password.get(), "")
        dlg._var_password.set("app-pass")
        dlg._aceptar()  # fija resultado y destruye la ventana
        self.assertEqual(dlg.resultado, ("yo@gmail.com", "app-pass"))

    def test_dialogo_correo_cancelar_devuelve_none(self):
        from jobpulse_v15.ui_v2.dialogs import ConfigurarCorreoDialog

        dlg = ConfigurarCorreoDialog(self.root, self.theme)
        dlg._cancelar()
        self.assertIsNone(dlg.resultado)

    def test_dialogo_correo_sin_clave_avisa_y_no_acepta(self):
        from jobpulse_v15.ui_v2.dialogs import ConfigurarCorreoDialog

        dlg = ConfigurarCorreoDialog(self.root, self.theme)
        dlg._var_usuario.set("yo@gmail.com")
        with unittest.mock.patch(
            "jobpulse_v15.ui_v2.dialogs.messagebox.showwarning"
        ) as aviso:
            dlg._aceptar()
        aviso.assert_called_once()
        self.assertIsNone(dlg.resultado)
        dlg.destroy()

    def test_la_pestana_tiene_el_boton_configurar_correo(self):
        pestana = self._pestana()
        self.assertIn("configurar_correo", pestana._widgets)
        self.assertIn("importar_correo", pestana._widgets)

    def test_configurar_correo_guarda_la_credencial(self):
        pestana = self._pestana()
        with unittest.mock.patch(
            "jobpulse_v15.ui_v2.tabs.postulaciones.ConfigurarCorreoDialog.mostrar",
            return_value=("nuevo@gmail.com", "app-pass"),
        ), unittest.mock.patch.object(
            PostulacionesStore, "credencial_correo", return_value=None
        ), unittest.mock.patch.object(
            PostulacionesStore, "guardar_credencial_correo",
            return_value={"usuario": "nuevo@gmail.com"},
        ) as guardar, unittest.mock.patch(
            "jobpulse_v15.ui_v2.tabs.postulaciones.messagebox.showinfo"
        ):
            guardado = pestana.configurar_correo()
        self.assertTrue(guardado)
        guardar.assert_called_once_with("nuevo@gmail.com", "app-pass")


class TestConfiguracionPersistencia(unittest.TestCase):
    """ui_config.json (merge con claves ajenas) y .env (update selectivo). SIN Tk."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.ruta_cfg = Path(self.temp_dir.name) / "ui_config.json"
        self._parches = [
            unittest.mock.patch.object(config_ui, "ARCHIVO", self.ruta_cfg),
        ]
        for parche in self._parches:
            parche.start()
            self.addCleanup(parche.stop)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_guardar_hace_merge_y_no_pisa_claves_ajenas(self):
        """Regresión: el mismo archivo escribe ciclo_vida y la UI clásica."""
        config_ui.guardar({"otra_clave": 1})
        config_ui.guardar({config_ui.CLAVE_PALETA: "oscuro"})
        datos = config_ui.cargar()
        self.assertEqual(datos["otra_clave"], 1)
        self.assertEqual(config_ui.paleta_actual(), "oscuro")

    def test_cargar_sin_archivo_o_ilegible_devuelve_vacio(self):
        self.assertEqual(config_ui.cargar(Path(self.temp_dir.name) / "no.json"), {})
        roto = Path(self.temp_dir.name) / "roto.json"
        roto.write_text("{no es json", encoding="utf-8")
        self.assertEqual(config_ui.cargar(roto), {})

    def test_densidad_se_guarda_y_se_lee(self):
        """Sin densidad guardada → '' (crear_app cae a «normal»)."""
        self.assertEqual(config_ui.densidad_actual(), "")
        config_ui.guardar({config_ui.CLAVE_DENSIDAD: "compacta"})
        self.assertEqual(config_ui.densidad_actual(), "compacta")

    def test_directorio_csv_solo_si_la_carpeta_existe(self):
        self.assertIsNone(config_ui.directorio_csv())
        carpeta = Path(self.temp_dir.name) / "exports"
        carpeta.mkdir()
        config_ui.guardar({config_ui.CLAVE_CSV_DIR: str(carpeta)})
        self.assertEqual(config_ui.directorio_csv(), str(carpeta))
        # Carpeta borrada después de guardar → el diálogo cae al default de Tk.
        config_ui.guardar({config_ui.CLAVE_CSV_DIR: str(carpeta / "borrada")})
        self.assertIsNone(config_ui.directorio_csv())

    def test_guardar_env_actualiza_solo_las_claves_pedidas(self):
        env = Path(self.temp_dir.name) / ".env"
        env.write_text("# comentario\nOTRA=1\nIA_MODEL=viejo\n", encoding="utf-8")
        config_ui.guardar_env({"IA_MODEL": "nuevo", "IA_RPM": ""}, ruta=env)
        lineas = env.read_text(encoding="utf-8").splitlines()
        self.assertIn("# comentario", lineas)      # comentarios intactos
        self.assertIn("OTRA=1", lineas)            # claves ajenas intactas
        self.assertIn("IA_MODEL=nuevo", lineas)    # pedida → actualizada
        self.assertNotIn("IA_MODEL=viejo", lineas)
        self.assertIn("IA_RPM=", lineas)           # vacío = sin tope (opt-in)

    def test_guardar_env_agrega_clave_nueva_y_sana_saltos(self):
        env = Path(self.temp_dir.name) / ".env"
        env.write_text("EXISTE=1\n", encoding="utf-8")
        config_ui.guardar_env({"IA_MODEL": "a\nb"}, ruta=env)
        texto = env.read_text(encoding="utf-8")
        self.assertIn("EXISTE=1", texto)
        self.assertIn("IA_MODEL=a b", texto)  # un salto rompería el archivo
        self.assertNotIn("IA_MODEL=a\nb", texto)


class TestConfigNavegador(unittest.TestCase):
    """Lectura/escritura de la config del navegador (BRAVE_*) SIN Tk."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.ruta_env = Path(self.temp_dir.name) / ".env"
        parches = [
            unittest.mock.patch.object(config_ui, "ENV", self.ruta_env),
            unittest.mock.patch.dict(os.environ, {}, clear=False),
        ]
        for clave in ("BRAVE_BIN", "BRAVE_PERFIL", "BRAVE_CDP_PORT"):
            os.environ.pop(clave, None)
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_leer_env_parsea_el_archivo(self):
        self.ruta_env.write_text(
            "# comentario\nBRAVE_CDP_PORT=9333\nBRAVE_BIN=\"C:/brave.exe\"\n"
            "LINEA_SIN_IGUAL\n",
            encoding="utf-8",
        )
        valores = config_ui.leer_env()
        self.assertEqual(valores["BRAVE_CDP_PORT"], "9333")
        self.assertEqual(valores["BRAVE_BIN"], "C:/brave.exe")
        self.assertNotIn("LINEA_SIN_IGUAL", valores)

    def test_leer_env_sin_archivo_devuelve_vacio(self):
        self.assertEqual(config_ui.leer_env(), {})

    def test_valor_env_prefiere_el_entorno_sobre_el_archivo(self):
        self.ruta_env.write_text("BRAVE_PERFIL=PerfilArchivo\n", encoding="utf-8")
        os.environ["BRAVE_PERFIL"] = "PerfilEntorno"
        self.assertEqual(config_ui.valor_env("BRAVE_PERFIL"), "PerfilEntorno")
        os.environ.pop("BRAVE_PERFIL")
        self.assertEqual(config_ui.valor_env("BRAVE_PERFIL"), "PerfilArchivo")

    def test_puerto_cdp_desde_el_env_y_defecto(self):
        self.ruta_env.write_text("BRAVE_CDP_PORT=9444\n", encoding="utf-8")
        self.assertEqual(config_ui.puerto_cdp(), 9444)
        self.ruta_env.write_text("BRAVE_CDP_PORT=abc\n", encoding="utf-8")
        self.assertEqual(config_ui.puerto_cdp(),
                         config_ui.PUERTO_CDP_DEFECTO)

    def test_guardar_navegador_escribe_el_env_y_lo_aplica_al_entorno(self):
        config_ui.guardar_navegador("C:/brave.exe", "Profile 1", 9555)
        texto = self.ruta_env.read_text(encoding="utf-8")
        self.assertIn("BRAVE_BIN=C:/brave.exe", texto)
        self.assertIn("BRAVE_PERFIL=Profile 1", texto)
        self.assertIn("BRAVE_CDP_PORT=9555", texto)
        # Y rija en esta misma sesión (load_dotenv no vuelve a mandar).
        self.assertEqual(os.environ["BRAVE_CDP_PORT"], "9555")
        self.assertEqual(config_ui.puerto_cdp(), 9555)

    def test_guardar_navegador_con_valores_vacios_limpia_el_entorno(self):
        os.environ["BRAVE_BIN"] = "C:/viejo.exe"
        config_ui.guardar_navegador("", "", 9222)
        self.assertNotIn("BRAVE_BIN", os.environ)
        self.assertEqual(os.environ["BRAVE_CDP_PORT"], "9222")

    def test_guardar_navegador_no_pisa_las_claves_ajenas(self):
        self.ruta_env.write_text("IA_MODEL=gemma\n", encoding="utf-8")
        config_ui.guardar_navegador("C:/brave.exe", "Default", 9222)
        self.assertIn("IA_MODEL=gemma",
                      self.ruta_env.read_text(encoding="utf-8"))


class TestFuentesStore(unittest.TestCase):
    """Sondas de scraping (source_sites) SIN Tk."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "fuentes.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_platform("greenhouse", "Greenhouse", "api")
        self.repository.register_site(
            "intel-cr", "workday", "Intel Careers CR",
            "https://intel.example.test", company_name="Intel", country="CR",
        )
        self.repository.register_site(
            "acme-cr", "greenhouse", "Acme CR",
            "https://acme.example.test", company_name="Acme", country="CR",
        )
        self.store = FuentesStore(self.repository)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_lista_las_sondas_con_su_plataforma(self):
        filas = self.store.sitios()
        self.assertEqual(len(filas), 2)
        por_id = {f.site_id: f for f in filas}
        self.assertEqual(por_id["intel-cr"].plataforma, "Workday")
        self.assertEqual(por_id["intel-cr"].tipo, "api")
        self.assertTrue(por_id["intel-cr"].activo)

    def test_plataformas_ordenadas_y_conteo(self):
        self.assertEqual(self.store.plataformas(), ["Greenhouse", "Workday"])
        self.assertEqual(self.store.conteo(), (2, 2))

    def test_alternar_persiste_en_la_bd_sin_borrar_nada(self):
        cambiadas = self.store.alternar(["intel-cr", "acme-cr"], False)
        self.assertEqual(cambiadas, 2)
        self.assertEqual(self.store.conteo(), (0, 2))
        habilitados = {s["site_id"]: s["enabled"]
                       for s in self.repository.list_sites()}
        self.assertEqual(habilitados, {"intel-cr": False, "acme-cr": False})
        # Reactivar vuelve al estado original (nada se pierde).
        self.store.alternar(["intel-cr", "acme-cr"], True)
        self.assertEqual(self.store.conteo(), (2, 2))

    def test_alternar_un_id_inexistente_no_cambia_nada(self):
        self.assertEqual(self.store.alternar(["no-existe"], False), 0)
        self.assertEqual(self.store.conteo(), (2, 2))

    def test_el_sitio_que_pide_login_se_marca(self):
        """O13 · 3.3: salud `requiere_login` → la fila lo avisa con 🔑."""
        filas = {f.site_id: f for f in self.store.sitios()}
        self.assertFalse(filas["intel-cr"].requiere_login)
        self.assertEqual(filas["intel-cr"].salud, "unknown")

        self.repository.record_site_result(
            self.repository.start_site_run("intel-cr", "workday"),
            "intel-cr",
            jobs_found=0, jobs_valid=0, jobs_new=0, jobs_duplicate=0,
            status="requires_login",
        )
        filas = {f.site_id: f for f in self.store.sitios()}
        self.assertTrue(filas["intel-cr"].requiere_login)
        self.assertEqual(filas["intel-cr"].salud, "requiere_login")
        # El otro sitio no se toca.
        self.assertFalse(filas["acme-cr"].requiere_login)


class TestConfiguracionTab(unittest.TestCase):
    """La pestaña de Configuración monta, pausa sondas y cambia esquemas."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        temp = Path(self.temp_dir.name)
        self.database = Database(temp / "config-ui.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_platform("greenhouse", "Greenhouse", "api")
        self.repository.register_site(
            "intel-cr", "workday", "Intel Careers CR",
            "https://intel.example.test", company_name="Intel", country="CR",
        )
        self.repository.register_site(
            "acme-cr", "greenhouse", "Acme CR",
            "https://acme.example.test", company_name="Acme", country="CR",
        )
        self.ruta_cfg = temp / "ui_config.json"
        self.ruta_env = temp / ".env"

        # Nada de red, nada de diálogos modales, nada de .env real.
        self.showinfo = unittest.mock.MagicMock(side_effect=lambda *a, **k: None)
        self.showwarning = unittest.mock.MagicMock(side_effect=lambda *a, **k: None)
        self.showerror = unittest.mock.MagicMock(side_effect=lambda *a, **k: None)
        # La pestaña actualiza os.environ al guardar: se restaura al final.
        self._env_ia = {clave: os.environ.get(clave) for clave in
                        ("IA_PROVEEDOR", "IA_BASE_URL", "IA_MODEL",
                         "IA_API_KEY", "IA_MAX_LLAMADAS", "IA_RPM",
                         "BRAVE_BIN", "BRAVE_PERFIL", "BRAVE_CDP_PORT")}
        self.addCleanup(self._restaurar_env_ia)
        # Esta clase prueba la tarjeta de IA LOCAL: el endpoint debe ser local
        # SIEMPRE. Si otro test importó `jobpulse_v15.cli` (que hace
        # load_dotenv() al importar), os.environ trae el .env REAL del
        # desarrollador (p.ej. https://ollama.com/v1) y la tarjeta se pinta
        # como "IA externa" -> falla por el entorno, no por el código.
        os.environ["IA_BASE_URL"] = "http://127.0.0.1:8081/v1"
        os.environ["IA_PROVEEDOR"] = "custom"
        os.environ["IA_MODEL"] = "gemma4-e2b-qat"
        config_mod._HANDLE_SERVIDOR = None  # el global no se hereda entre tests
        config_mod._HANDLE_BRAVE = None
        parches = [
            unittest.mock.patch.object(config_ui, "ARCHIVO", self.ruta_cfg),
            unittest.mock.patch.object(config_ui, "ENV", self.ruta_env),
            unittest.mock.patch.object(config_mod, "servidor_arriba",
                                        return_value=False),
            unittest.mock.patch.object(config_mod, "confirmar",
                                        return_value=True),
            unittest.mock.patch.object(config_mod.messagebox, "showinfo",
                                        self.showinfo),
            unittest.mock.patch.object(config_mod.messagebox, "showwarning",
                                        self.showwarning),
            unittest.mock.patch.object(config_mod.messagebox, "showerror",
                                        self.showerror),
            unittest.mock.patch("dotenv.load_dotenv", return_value=False),
            unittest.mock.patch("jobpulse_v15.ia_servidor.load_dotenv",
                                return_value=False),
        ]
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        self.addCleanup(setattr, config_mod, "_HANDLE_SERVIDOR", None)
        self.addCleanup(setattr, config_mod, "_HANDLE_BRAVE", None)

        self.root = _tkroot_reintentos()
        self.theme = apply_theme(self.root)
        self.shell = AppShell(self.root, self.repository, theme=self.theme)
        self.shell.mostrar(6)  # pestaña "configuracion"
        self.pestana = self.shell.pestana_activa()
        self.assertEqual(self.pestana.key, "configuracion")

    def tearDown(self):
        for _ in range(5):  # drena los after de los hilos antes de destruir
            self.root.update()
            time.sleep(0.01)
        self.root.update_idletasks()
        self.root.destroy()
        gc.collect()
        self.temp_dir.cleanup()

    def _esperar(self, cond, timeout: float = 3.0) -> bool:
        limite = time.time() + timeout
        while time.time() < limite:
            self.root.update()
            if cond():
                return True
            time.sleep(0.02)
        return bool(cond())

    def _restaurar_env_ia(self) -> None:
        for clave, valor in self._env_ia.items():
            if valor is None:
                os.environ.pop(clave, None)
            else:
                os.environ[clave] = valor

    def test_la_pestana_esta_registrada(self):
        claves = [clase.key for clase in PESTANIAS]
        self.assertIn("configuracion", claves)
        self.assertEqual(claves, ["crudos", "perfil", "vacantes", "postulaciones",
                                  "scraping", "cuentas", "configuracion"])

    def test_monta_las_seis_tarjetas_y_lista_las_sondas(self):
        self.root.update()
        for clave in ("ia_estado", "ia_proveedor", "tabla", "paleta",
                      "sondas_hint", "brave_bin", "brave_perfil",
                      "brave_puerto", "brave_estado"):
            with self.subTest(widget=clave):
                self.assertIn(clave, self.pestana._widgets)
        self.assertEqual(len(self.pestana._widgets["tabla"].get_children()), 2)
        self.assertEqual(self.pestana._widgets["sondas_hint"].cget("text"),
                         "2 de 2 activas")
        # El estado de la IA local se pinta desde el hilo (servidor_arriba
        # parcheado a False → "apagado"); si no llega, el after nunca corre.
        self.assertTrue(self._esperar(
            lambda: "apagado" in self.pestana._widgets["ia_estado"].cget("text")
            or "ARRIBA" in self.pestana._widgets["ia_estado"].cget("text")))

    def test_pausar_seleccion_persiste_y_muestra_el_aviso(self):
        self.root.update()
        tabla = self.pestana._widgets["tabla"]
        tabla.selection_set(*tabla.get_children())
        self.pestana.pausar_seleccion()
        self.root.update()
        self.assertEqual(self.pestana._widgets["sondas_hint"].cget("text"),
                         "0 de 2 activas")
        # Ninguna corrida verá estas fuentes: select_sites() las excluye.
        self.assertEqual(
            {s["site_id"]: s["enabled"] for s in self.repository.list_sites()},
            {"intel-cr": 0, "acme-cr": 0})
        aviso = self.pestana._widgets["sondas_aviso"]
        self.assertTrue(aviso.grid_info())  # visible (grid_remove → grid())

    def test_pausar_todas_respeta_la_confirmacion(self):
        self.root.update()
        with unittest.mock.patch.object(config_mod, "confirmar",
                                        return_value=False):
            self.pestana.pausar_todas()
        self.root.update()
        self.assertEqual(self.pestana._widgets["sondas_hint"].cget("text"),
                         "2 de 2 activas")
        with unittest.mock.patch.object(config_mod, "confirmar",
                                        return_value=True):
            self.pestana.pausar_todas()
        self.root.update()
        self.assertEqual(self.pestana._widgets["sondas_hint"].cget("text"),
                         "0 de 2 activas")
        self.pestana.activar_todas()
        self.root.update()
        self.assertEqual(self.pestana._widgets["sondas_hint"].cget("text"),
                         "2 de 2 activas")
        self.assertFalse(self.pestana._widgets["sondas_aviso"].grid_info())

    def test_filtro_por_plataforma_acota_la_tabla(self):
        self.root.update()
        self.pestana._widgets["sondas_filtro"].set("Workday")
        self.pestana.refresh()
        self.root.update()
        hijos = self.pestana._widgets["tabla"].get_children()
        self.assertEqual(hijos, ("intel-cr",))

    def test_el_sitio_que_pide_login_muestra_la_llave(self):
        """O13 · 3.3: la tabla de sondas marca 🔑 a quien pide iniciar sesión."""
        self.repository.record_site_result(
            self.repository.start_site_run("intel-cr", "workday"),
            "intel-cr",
            jobs_found=0, jobs_valid=0, jobs_new=0, jobs_duplicate=0,
            status="requires_login",
        )
        self.pestana.refresh()
        self.root.update()
        tabla = self.pestana._widgets["tabla"]
        estado_intel = tabla.item("intel-cr", "values")[0]
        estado_acme = tabla.item("acme-cr", "values")[0]
        self.assertIn("🔑", estado_intel)
        self.assertNotIn("🔑", estado_acme)

    def test_guardar_ia_escribe_el_env_y_valida_los_limites(self):
        self.root.update()
        with unittest.mock.patch.object(config_ui, "guardar_env") as guardar:
            self.pestana._widgets["ia_proveedor"].set("Ollama (local)")
            self.pestana._on_proveedor()
            # El preset rellena base_url/modelo (combo muestra nombres).
            self.assertEqual(self.pestana._get("ia_base_url"),
                             "http://localhost:11434/v1")
            self.pestana._set("ia_max", "100")
            self.pestana._set("ia_rpm", "")
            self.pestana._set("ia_max_vacantes", "50")
            self.pestana.guardar_ia()
        self.assertTrue(guardar.called)
        valores = guardar.call_args.args[0]
        self.assertEqual(valores["IA_PROVEEDOR"], "ollama-local")  # clave, no nombre
        self.assertEqual(valores["IA_MAX_LLAMADAS"], "100")
        self.assertEqual(valores["IA_RPM"], "")  # vacío = sin tope
        self.assertEqual(valores["IA_MAX_VACANTES"], "50")  # tope ajustable

        with unittest.mock.patch.object(config_ui, "guardar_env") as guardar:
            self.pestana._set("ia_max", "no-es-numero")
            self.pestana.guardar_ia()
        self.assertFalse(guardar.called)
        self.assertTrue(self.showwarning.called)

    def test_ollama_cloud_es_un_preset_mas(self):
        """La nube (acceso gratis) y Ollama local son opciones distintas."""
        self.root.update()
        with unittest.mock.patch.object(config_ui, "guardar_env") as guardar:
            self.pestana._widgets["ia_proveedor"].set("Ollama Cloud")
            self.pestana._on_proveedor()
            self.assertEqual(self.pestana._get("ia_base_url"),
                             "https://ollama.com/v1")
            self.pestana.guardar_ia()
        valores = guardar.call_args.args[0]
        self.assertEqual(valores["IA_PROVEEDOR"], "ollama")
        self.assertEqual(valores["IA_BASE_URL"], "https://ollama.com/v1")

    def test_guardar_ia_toma_effecto_en_la_misma_sesion(self):
        """load_dotenv NO pisa variables ya presentes: se actualiza os.environ."""
        self.root.update()
        with unittest.mock.patch.object(config_ui, "guardar_env"):
            self.pestana._widgets["ia_proveedor"].set("NVIDIA NIM")
            self.pestana._on_proveedor()
            self.pestana.guardar_ia()
        self.assertEqual(os.environ.get("IA_PROVEEDOR"), "nvidia")
        self.assertEqual(os.environ.get("IA_BASE_URL"),
                         "https://integrate.api.nvidia.com/v1")

    def test_listar_modelos_devuelve_la_lista_del_endpoint(self):
        self.root.update()
        # El usuario tiene "auto" escrito: debe seguir tras listar.
        self.pestana._widgets["ia_model"].set("auto")

        class ClienteFalso:
            def __init__(self, config):
                self.config = config

            async def listar_modelos(self):
                return ["modelo-a", "modelo-b"]

        with unittest.mock.patch("jobpulse_v15.ia_api.IAClient", ClienteFalso):
            self.pestana.listar_modelos()
            self.assertTrue(self._esperar(lambda: self.showinfo.called))
        texto = self.showinfo.call_args.args[1]
        self.assertIn("modelo-a", texto)
        self.assertIn("modelo-b", texto)
        # El combobox «Modelo:» queda con las opciones para ELEGIR una.
        valores = str(self.pestana._widgets["ia_model"].cget("values"))
        self.assertIn("modelo-a", valores)
        self.assertIn("modelo-b", valores)
        # Y el valor escrito por el usuario se conserva ("auto", etc.).
        self.assertEqual(self.pestana._widgets["ia_model"].get(), "auto")

    def test_cambiar_el_esquema_guarda_y_reconstruye_la_app(self):
        self.root.update()
        self.pestana._widgets["paleta"].set("Oscuro")
        self.pestana.aplicar_paleta()
        self.assertTrue(self._esperar(
            lambda: self.shell.theme.color("bg") == PALETAS["oscuro"].bg),
            "la app no se reconstruyó con la paleta oscura")
        datos = config_ui.cargar()
        self.assertEqual(datos.get("paleta"), "oscuro")
        # Sigue siendo la misma app: 4 pestañas y la activa conservada.
        self.assertEqual(len(self.shell.instancias), len(PESTANIAS))
        self.assertEqual(self.shell.pestana_activa().key, "configuracion")
        # La nueva instancia ya arranca con la paleta elegida.
        self.assertEqual(
            self.shell.pestana_activa()._widgets["paleta"].get(), "Oscuro")

    def test_cambiar_la_densidad_guarda_y_reconstruye(self):
        """Mismo botón «Aplicar ahora»: guarda densidad y remonta la app."""
        self.root.update()
        self.pestana._widgets["densidad"].set("Compacta")
        self.pestana.aplicar_paleta()
        self.assertTrue(self._esperar(
            lambda: self.shell.theme.metrics.row_height
            == DENSIDADES["compacta"].row_height),
            "la app no se reconstruyó con la densidad compacta")
        datos = config_ui.cargar()
        self.assertEqual(datos.get("densidad"), "compacta")
        # La pestaña conserva la activa y recarga sus combos desde el JSON.
        self.assertEqual(self.shell.pestana_activa().key, "configuracion")
        self.assertEqual(
            self.shell.pestana_activa()._widgets["densidad"].get(), "Compacta")
        # La densidad también cambia la tipografía (font_scale < 1).
        self.assertLess(self.shell.theme.metrics.font_scale, 1.0)

    def test_directorio_csv_se_guarda_y_se_puede_limpiar(self):
        self.root.update()
        carpeta = Path(self.temp_dir.name) / "exports"
        carpeta.mkdir()
        with unittest.mock.patch.object(
                config_mod.filedialog, "askdirectory",
                return_value=str(carpeta)):
            self.pestana._elegir_directorio()
        self.root.update()
        self.assertEqual(self.pestana._csv_var.get(), str(carpeta))
        self.assertEqual(config_ui.directorio_csv(), str(carpeta))
        self.pestana._usar_predeterminado()
        self.assertEqual(config_ui.cargar().get("csv_dir"), "")

    def test_arrancar_y_detener_la_ia_local(self):
        """O7.3: se guarda SOLO el handle que arrancó esta UI y se detiene."""
        self.root.update()
        handle = unittest.mock.MagicMock()
        with unittest.mock.patch.object(config_mod, "asegurar_servidor",
                                        return_value=handle) as asegurar:
            self.pestana.arrancar_ia_local()
            self.assertTrue(self._esperar(
                lambda: config_mod._HANDLE_SERVIDOR is not None))
        asegurar.assert_called_once()
        self.assertIs(config_mod._HANDLE_SERVIDOR, handle)

        self.pestana.detener_ia_local()
        self.assertTrue(self._esperar(
            lambda: config_mod._HANDLE_SERVIDOR is None))
        handle.detener.assert_called_once()

    def test_detener_sin_handle_propio_es_noop(self):
        """Si la IA la arrancó otro, esta UI jamás la apaga (O7.3)."""
        self.root.update()
        self.assertIsNone(config_mod._HANDLE_SERVIDOR)
        self.pestana.detener_ia_local()  # no debe lanzar ni lanzar hilos
        self.assertIsNone(config_mod._HANDLE_SERVIDOR)
        self.assertFalse(self.showerror.called)

    # -- navegador (Brave / CDP) --------------------------------------
    def test_la_tarjeta_de_navegador_muestra_la_configuracion(self):
        self.root.update()
        self.ruta_env.write_text(
            "BRAVE_BIN=C:/brave.exe\nBRAVE_PERFIL=Profile 1\n"
            "BRAVE_CDP_PORT=9333\n", encoding="utf-8")
        self.pestana._cargar_navegador()
        self.assertEqual(self.pestana._get("brave_bin"), "C:/brave.exe")
        self.assertEqual(self.pestana._get("brave_perfil"), "Profile 1")
        self.assertEqual(self.pestana._get("brave_puerto"), "9333")

    def test_guardar_navegador_escribe_el_env_y_lo_aplica(self):
        self.root.update()
        self.pestana._set("brave_bin", "C:/brave.exe")
        self.pestana._set("brave_perfil", "Profile 1")
        self.pestana._set("brave_puerto", "9333")
        self.pestana.guardar_brave()
        texto = self.ruta_env.read_text(encoding="utf-8")
        self.assertIn("BRAVE_BIN=C:/brave.exe", texto)
        self.assertIn("BRAVE_PERFIL=Profile 1", texto)
        self.assertIn("BRAVE_CDP_PORT=9333", texto)
        # Y rija en esta misma sesión.
        self.assertEqual(os.environ["BRAVE_CDP_PORT"], "9333")
        self.assertEqual(config_ui.puerto_cdp(), 9333)

    def test_un_puerto_invalido_no_se_guarda(self):
        self.root.update()
        self.pestana._set("brave_puerto", "abc")
        self.pestana.guardar_brave()
        self.assertTrue(self.showwarning.called)
        self.assertFalse(self.ruta_env.exists())

    def test_verificar_cdp_informa_el_estado(self):
        self.root.update()
        self.pestana._set("brave_puerto", "9333")
        with unittest.mock.patch("jobpulse_v15.browser_manager.cdp_vivo",
                                  return_value=True):
            self.pestana.verificar_cdp()
            self.assertTrue(self._esperar(
                lambda: "hay un navegador" in
                self.pestana._widgets["brave_estado"].cget("text").lower()))
        self.assertIn("9333",
                      self.pestana._widgets["brave_estado"].cget("text"))

    def test_abrir_y_detener_brave_solo_toca_el_que_abrio_la_ui(self):
        """Como el servidor IA (O7.3): el navegador ajeno no se toca."""
        self.root.update()
        self.pestana._set("brave_puerto", "9333")
        manager = unittest.mock.MagicMock()
        with unittest.mock.patch("jobpulse_v15.browser_manager.asegurar_brave",
                                  return_value=manager) as asegurar:
            self.pestana.abrir_brave()
            self.assertTrue(self._esperar(
                lambda: config_mod._HANDLE_BRAVE is not None))
        asegurar.assert_called_once_with(9333)
        self.assertIs(config_mod._HANDLE_BRAVE, manager)

        self.pestana.detener_brave()
        self.assertTrue(self._esperar(
            lambda: config_mod._HANDLE_BRAVE is None))
        manager.stop_brave_sync.assert_called_once()

    def test_detener_brave_sin_handle_propio_es_noop(self):
        self.root.update()
        self.assertIsNone(config_mod._HANDLE_BRAVE)
        self.pestana.detener_brave()
        self.assertIsNone(config_mod._HANDLE_BRAVE)

    # -- cachés -----------------------------------------------------
    def test_la_tarjeta_de_caches_monta_la_fila_de_la_ia(self):
        self.root.update()
        for clave in ("cache_ia", "cache_boton_1"):
            with self.subTest(widget=clave):
                self.assertIn(clave, self.pestana._widgets)

    def test_la_tarjeta_muestra_el_tamano_de_las_caches(self):
        from jobpulse_v15 import caches

        self.root.update()
        estados = {
            caches.CLAVE_IA: caches.EstadoCache(
                clave=caches.CLAVE_IA, titulo=caches.TITULO_IA,
                ruta="C:/cache/ia", archivos_totales=12, bytes_totales=2048),
        }
        with unittest.mock.patch.object(caches, "estado_caches",
                                        return_value=estados):
            self.pestana._cargar_caches()
        self.root.update()
        texto_ia = self.pestana._widgets["cache_ia"].cget("text")
        self.assertIn("12 respuestas", texto_ia)
        self.assertIn("C:/cache/ia", texto_ia)

    def test_limpiar_la_cache_ia_pide_confirmacion_y_borra(self):
        from jobpulse_v15 import caches

        self.root.update()
        estados = {
            caches.CLAVE_IA: caches.EstadoCache(
                clave=caches.CLAVE_IA, titulo=caches.TITULO_IA,
                ruta="C:/cache/ia", archivos_totales=12, bytes_totales=2048),
        }
        resultado = caches.ResultadoLimpieza(caches.CLAVE_IA, 12, 2048)
        # OJO: el nombre de `with ... as X` se borra al salir del bloque
        # (comportamiento de Python): por eso se guarda en otra variable.
        parche = unittest.mock.patch.object(caches, "estado_caches",
                                            return_value=estados)
        parche.start()
        self.addCleanup(parche.stop)
        parche2 = unittest.mock.patch.object(caches, "limpiar",
                                             return_value=resultado)
        limpiar = parche2.start()
        self.addCleanup(parche2.stop)
        self.pestana._cargar_caches()
        self.pestana._limpiar_cache(1)
        # El worker corre en un hilo: se espera a que termine.
        self.assertTrue(self._esperar(lambda: limpiar.called))
        self.assertTrue(self._esperar(lambda: self.showinfo.called))
        limpiar.assert_called_once_with(caches.CLAVE_IA)
        # El diálogo final informa de lo liberado.
        self.assertIn("2.0 KB", self.showinfo.call_args[0][1])

    def test_limpiar_una_cache_que_no_se_conoce_no_hace_nada(self):
        from jobpulse_v15 import caches

        self.root.update()
        parche = unittest.mock.patch.object(caches, "limpiar")
        limpiar = parche.start()
        self.addCleanup(parche.stop)
        self.pestana._limpiar_cache(99)
        self.assertFalse(limpiar.called)

    # -- retención --------------------------------------------------
    def test_la_tarjeta_de_retencion_monta_el_formulario(self):
        self.root.update()
        for clave in ("retencion_meses", "retencion_solo_vigentes",
                      "retencion_estado"):
            with self.subTest(widget=clave):
                self.assertIn(clave, self.pestana._widgets)

    def test_guardar_retencion_escribe_la_preferencia(self):
        from jobpulse_v15 import ciclo_vida

        self.root.update()
        self.pestana._widgets["retencion_meses"].set("3")
        self.pestana._widgets["retencion_solo_vigentes"].set(False)
        self.pestana.guardar_retencion()
        self.root.update()
        datos = config_ui.cargar()
        self.assertEqual(datos[ciclo_vida.CLAVE_RETENCION_PUESTOS], 3)
        self.assertFalse(datos["solo_vigentes"])
        self.assertIn("muestra todo",
                      self.pestana._widgets["retencion_estado"].cget("text"))

    def test_guardar_retencion_con_un_mes_invalido_no_escribe(self):
        from jobpulse_v15 import ciclo_vida

        self.root.update()
        self.pestana._widgets["retencion_meses"].set("5")
        self.pestana.guardar_retencion()
        self.assertTrue(self.showwarning.called)
        self.assertNotIn(ciclo_vida.CLAVE_RETENCION_PUESTOS,
                         config_ui.cargar())

    # -- diagnóstico ------------------------------------------------
    def test_la_tarjeta_de_diagnostico_monta_el_panel(self):
        self.root.update()
        for clave in ("diagnostico_boton", "diagnostico_texto",
                      "diagnostico_estado"):
            with self.subTest(widget=clave):
                self.assertIn(clave, self.pestana._widgets)

    def test_el_diagnostico_pinta_el_informe(self):
        from jobpulse_v15 import diagnostico as modulo

        self.root.update()
        reporte = modulo.ReporteDiagnostico(
            ok=True, base="C:/bd.db", esquema=16, integridad="ok", fk=0,
            total_jobs=535, analizados=535, requisitos=120,
            huecos_criticos=10, huecos_secundarios=20,
            calidad={"total_jobs": 535, "missing_company": 1},
        )
        parche = unittest.mock.patch.object(modulo, "diagnostico",
                                            return_value=reporte)
        parche.start()
        self.addCleanup(parche.stop)
        self.pestana.ejecutar_diagnostico()
        self.assertTrue(self._esperar(
            lambda: "Avisos: 535" in
            self.pestana._widgets["diagnostico_texto"].get("1.0", "end")))
        self.assertIn("sana",
                      self.pestana._widgets["diagnostico_estado"].cget("text"))


class TestScrapingTab(unittest.TestCase):
    """La pestaña de Scraping monta, filtra por grupo y lanza el barrido."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        temp = Path(self.temp_dir.name)
        self.database = Database(temp / "scraping-ui.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.repository.register_platform("workday", "Workday", "api")
        self.repository.register_platform("greenhouse", "Greenhouse", "api")
        self.repository.register_site(
            "intel-cr", "workday", "Intel Careers CR",
            "https://intel.example.test", company_name="Intel", country="CR",
            run_groups=("directos",), site_config={"pages": 3},
        )
        self.repository.register_site(
            "acme-cr", "greenhouse", "Acme CR",
            "https://acme.example.test", company_name="Acme", country="CR",
            run_groups=("cr-gov",),
        )
        self.root = _tkroot_reintentos()
        self.theme = apply_theme(self.root)
        self.shell = AppShell(self.root, self.repository, theme=self.theme)
        self.shell.mostrar(4)  # pestaña "scraping"
        self.pestana = self.shell.pestana_activa()
        self.assertEqual(self.pestana.key, "scraping")

    def tearDown(self):
        for _ in range(5):
            self.root.update()
            time.sleep(0.01)
        self.root.update_idletasks()
        self.root.destroy()
        gc.collect()
        self.temp_dir.cleanup()

    def _esperar(self, cond, timeout: float = 3.0) -> bool:
        limite = time.time() + timeout
        while time.time() < limite:
            self.root.update()
            if cond():
                return True
            time.sleep(0.02)
        return bool(cond())

    def test_la_pestana_esta_registrada(self):
        self.assertIn("scraping", [clase.key for clase in PESTANIAS])

    def test_monta_y_lista_las_fuentes(self):
        self.root.update()
        tabla = self.pestana._widgets["tabla"]
        self.assertEqual(set(tabla.get_children()), {"intel-cr", "acme-cr"})
        valores = tabla.item("intel-cr", "values")
        self.assertIn("Intel Careers CR", valores)
        self.assertIn("3", valores)  # páginas del site_config

    def test_el_filtro_por_grupo_acota_la_tabla(self):
        self.root.update()
        self.pestana._widgets["grupo"].set("cr-gov")
        self.pestana._pintar_tabla()
        self.root.update()
        self.assertEqual(self.pestana._widgets["tabla"].get_children(),
                         ("acme-cr",))

    def test_ejecutar_seleccionados_pinta_el_resumen(self):
        self.root.update()
        tabla = self.pestana._widgets["tabla"]
        tabla.selection_set("intel-cr")
        resumen = scraper.ResumenBarrido(resultados=[
            scraper.ResultadoSitio("intel-cr", "Workday", scraper.ESTADO_OK,
                                    jobs_found=7, jobs_new=2, jobs_duplicate=5,
                                    jobs_skipped=1),
        ])
        with unittest.mock.patch.object(
                scraping_mod.scraper, "ejecutar_barrido",
                return_value=resumen) as ejecutar:
            self.pestana.ejecutar_seleccion()
            self.assertTrue(self._esperar(
                lambda: self.pestana._widgets["resumen_nuevas"].cget("text") == "2"))
        ejecutar.assert_called_once()
        self.assertEqual(ejecutar.call_args.args[0], ["intel-cr"])
        self.assertEqual(self.pestana._widgets["resumen_encontradas"].cget("text"),
                         "7")
        self.assertEqual(self.pestana._widgets["resumen_duplicadas"].cget("text"),
                         "5")
        log = self.pestana._widgets["log"].get("1.0", "end")
        self.assertIn("Barrido", log)

    def test_sin_seleccion_no_lanza_nada(self):
        self.root.update()
        with unittest.mock.patch.object(scraping_mod.scraper,
                                        "ejecutar_barrido") as ejecutar:
            self.pestana.ejecutar_seleccion()
        self.assertFalse(ejecutar.called)

    def test_cancelar_pide_el_fin(self):
        self.root.update()
        self.pestana._corriendo = True
        self.pestana.cancelar()
        self.assertTrue(self.pestana._cancelar.is_set())

    # -- pipeline (O12 · Ola 2.2 / 2.3) ---------------------------
    def _pipeline_falso(self, llamadas):
        def fake_ejecutar(repository, **kwargs):
            llamadas.update(kwargs)
            return {
                "ok": True,
                "corrida": "20261105_120000",
                "detenido": False,
                "etapas": {
                    "analisis": {"ok": True, "analizados": 1},
                    "reanalisis": {"ok": True, "reanalizados": 0},
                    "paso5": {"ok": True, "corrida": "20261105_120000"},
                },
                "errores": [],
            }

        return fake_ejecutar

    def test_procesar_llama_al_pipeline_con_las_etapas(self):
        self.root.update()
        llamadas = {}
        from jobpulse_v15 import ia_enrichment as iae

        with unittest.mock.patch.object(iae, "get_ia_client", lambda: None), \
                unittest.mock.patch.object(
                    scraping_mod.pipeline, "ejecutar",
                    self._pipeline_falso(llamadas)):
            self.pestana.procesar()
            self.assertTrue(self._esperar(lambda: not self.pestana._procesando))

        self.assertEqual(
            llamadas["etapas"],
            ("analisis", "ia", "reanalisis", "backfill", "paso5", "via",
             "evidencia"),
        )
        # La confirmación de privacidad (aquí no hay proveedor externo) viaja
        # al pipeline para que la etapa `via` pueda usar la IA configurada.
        self.assertTrue(llamadas["confirmar_externo"])
        log = self.pestana._widgets["log"].get("1.0", "end")
        self.assertIn("PIPELINE", log)

    def test_enriquecer_ia_solo_pide_ia_y_reanalisis(self):
        self.root.update()
        llamadas = {}
        from jobpulse_v15 import ia_enrichment as iae

        with unittest.mock.patch.object(iae, "get_ia_client", lambda: None), \
                unittest.mock.patch.object(
                    scraping_mod.pipeline, "ejecutar",
                    self._pipeline_falso(llamadas)):
            self.pestana.enriquecer_ia()
            self.assertTrue(self._esperar(lambda: not self.pestana._procesando))

        self.assertEqual(llamadas["etapas"], ("ia", "reanalisis"))

    def test_ia_externa_pide_confirmacion_antes_de_enviar_texto(self):
        """Con proveedor externo el texto sale de la máquina: se pregunta."""
        self.root.update()
        llamadas = {}
        from jobpulse_v15 import ia_enrichment as iae

        cliente = type("Cliente", (), {"es_local": False, "base_url": "https://x"})()

        with unittest.mock.patch.object(iae, "get_ia_client", lambda: cliente), \
                unittest.mock.patch.object(
                    iae, "aviso_privacidad", lambda _c: "El texto sale de aquí"), \
                unittest.mock.patch.object(
                    scraping_mod, "confirmar", lambda *a, **k: False), \
                unittest.mock.patch.object(
                    scraping_mod.pipeline, "ejecutar",
                    self._pipeline_falso(llamadas)):
            self.pestana.enriquecer_ia()
            self.root.update()

        self.assertFalse(llamadas)  # no se envió nada
        log = self.pestana._widgets["log"].get("1.0", "end")
        self.assertIn("cancelado", log)

    def test_el_puerto_cdp_por_defecto_viene_de_la_configuracion(self):
        """El puerto CDP del barrido es el configurado (BRAVE_CDP_PORT)."""
        with unittest.mock.patch.object(config_ui, "ENV",
                                        Path(self.temp_dir.name) / ".env"):
            (Path(self.temp_dir.name) / ".env").write_text(
                "BRAVE_CDP_PORT=9555\n", encoding="utf-8")
            with unittest.mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("BRAVE_CDP_PORT", None)
                root = _tkroot_reintentos()
                try:
                    theme = apply_theme(root)
                    shell = AppShell(root, self.repository, theme=theme)
                    shell.mostrar(4)
                    pestana = shell.pestana_activa()
                    root.update()
                    self.assertEqual(pestana._widgets["puerto"].get(), "9555")
                    self.assertEqual(pestana._puerto(), 9555)
                finally:
                    root.update_idletasks()
                    root.destroy()
                    gc.collect()


class TestCuentasTab(unittest.TestCase):
    """La pestaña de Cuentas lista los sitios de login y guarda credenciales.

    Nada de archivos del usuario ni de keyring real: las rutas de
    `jobpulse_v15.credenciales` van a un temporal y el almacén seguro se
    simula con un dict.
    """

    def setUp(self):
        from jobpulse_v15 import credenciales

        self.credenciales = credenciales
        self.temp_dir = tempfile.TemporaryDirectory()
        base = Path(self.temp_dir.name)
        self.claves: dict[str, str] = {}

        def _guardar(empresa, password):
            self.claves[empresa.strip().casefold()] = password
            return True

        def _leer(empresa):
            return self.claves.get((empresa or "").strip().casefold())

        def _borrar(empresa):
            self.claves.pop((empresa or "").strip().casefold(), None)

        parches = [
            unittest.mock.patch.object(credenciales, "CRED_JSON",
                                       base / "credenciales.json"),
            unittest.mock.patch.object(credenciales, "REQ_JSON",
                                       base / "login_requerido.json"),
            unittest.mock.patch.object(credenciales, "PENDING_JSON",
                                       base / "pending_login.json"),
            unittest.mock.patch.object(credenciales, "LOGIN_SITES_JSON",
                                       base / "login_sites.json"),
            unittest.mock.patch.object(credenciales, "_password_guardar",
                                       _guardar),
            unittest.mock.patch.object(credenciales, "_password_leer", _leer),
            unittest.mock.patch.object(credenciales, "_password_borrar", _borrar),
        ]
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)

        self.database = Database(base / "cuentas-ui.db")
        self.database.initialize()
        self.repository = Repository(self.database)
        self.root = _tkroot_reintentos()
        self.theme = apply_theme(self.root)
        self.shell = AppShell(self.root, self.repository, theme=self.theme)
        self.shell.mostrar(5)  # pestaña "cuentas"
        self.pestana = self.shell.pestana_activa()
        self.assertEqual(self.pestana.key, "cuentas")

    def tearDown(self):
        for _ in range(5):
            self.root.update()
            time.sleep(0.01)
        self.root.update_idletasks()
        self.root.destroy()
        gc.collect()
        self.temp_dir.cleanup()

    def test_la_pestana_esta_registrada(self):
        self.assertIn("cuentas", [clase.key for clase in PESTANIAS])

    def test_lista_los_sitios_de_login(self):
        self.root.update()
        tabla = self.pestana._widgets["tabla"]
        iids = set(tabla.get_children())
        self.assertIn("ANE", iids)
        self.assertIn("Indeed", iids)
        valores = tabla.item("ANE", "values")
        self.assertIn("Sin credencial", valores)

    def test_seleccionar_llena_el_formulario_sin_la_password(self):
        self.root.update()
        tabla = self.pestana._widgets["tabla"]
        tabla.selection_set("ANE")
        self.pestana._seleccion_cambiada()
        self.root.update()
        self.assertEqual(self.pestana._get("empresa"), "ANE")
        self.assertEqual(self.pestana._get("password"), "")
        # El campo de contraseña está enmascarado.
        self.assertEqual(self.pestana._widgets["password"].cget("show"), "*")

    def test_guardar_escribe_la_credencial_y_actualiza_la_tabla(self):
        self.root.update()
        tabla = self.pestana._widgets["tabla"]
        tabla.selection_set("ANE")
        self.pestana._seleccion_cambiada()
        self.pestana._set("usuario", "giovar24")
        self.pestana._set("password", "clave-secreta")
        self.pestana.guardar()
        self.root.update()
        # La contraseña quedó en el almacén, no en la tabla.
        self.assertEqual(self.claves.get("ane"), "clave-secreta")
        valores = tabla.item("ANE", "values")
        self.assertIn("Con credencial", valores)
        self.assertNotIn("clave-secreta", " ".join(str(v) for v in valores))
        self.assertEqual(self.pestana._get("password"), "")

    def test_eliminar_credencial(self):
        self.root.update()
        self.pestana._set("empresa", "ANE")
        self.pestana._set("usuario", "giovar24")
        self.pestana._set("password", "clave-secreta")
        self.pestana.guardar()
        self.root.update()
        self.pestana.eliminar()
        self.root.update()
        self.assertEqual(self.claves, {})
        valores = self.pestana._widgets["tabla"].item("ANE", "values")
        self.assertIn("Sin credencial", valores)

    def test_sin_empresa_no_guarda(self):
        self.root.update()
        self.pestana.limpiar_formulario()
        self.pestana.guardar()
        self.assertEqual(self.claves, {})
        self.assertIn("sitio", self.pestana._widgets["estado"].cget("text"))

    def test_quitar_un_seed_no_se_permite(self):
        """ANE/Indeed/LinkedIn son seeds del sistema: no se quitan."""
        self.root.update()
        tabla = self.pestana._widgets["tabla"]
        tabla.selection_set("ANE")
        self.pestana.quitar_sitio()
        self.assertIn("base del sistema",
                      self.pestana._widgets["estado"].cget("text"))
        self.assertIn("ANE", set(tabla.get_children()))


class TestDensidad(unittest.TestCase):
    """Densidades de la UI v2: métricas, escalado tipográfico y defectos."""

    def test_las_tres_densidades_estan_definidas(self):
        self.assertEqual(set(DENSIDADES), {"compacta", "normal", "amplia"})
        self.assertEqual(set(NOMBRES_DENSIDAD), set(DENSIDADES))
        self.assertLess(DENSIDADES["compacta"].row_height,
                        DENSIDADES["normal"].row_height)
        self.assertLess(DENSIDADES["normal"].row_height,
                        DENSIDADES["amplia"].row_height)
        self.assertLess(DENSIDADES["compacta"].pad, DENSIDADES["normal"].pad)
        self.assertLess(DENSIDADES["normal"].pad, DENSIDADES["amplia"].pad)
        self.assertLess(DENSIDADES["compacta"].font_scale, 1.0)
        self.assertGreater(DENSIDADES["amplia"].font_scale, 1.0)

    def test_valor_desconocido_cae_al_defecto(self):
        self.assertIs(metrics_por_nombre("gigante"), DENSIDADES["normal"])
        self.assertIs(metrics_por_nombre(None), DENSIDADES["normal"])
        self.assertIs(metrics_por_nombre(""), DENSIDADES["normal"])

    def test_theme_escala_las_fuentes_segun_la_densidad(self):
        root = _tkroot_reintentos()
        try:
            normal = apply_theme(root)
            self.assertEqual(normal.font(10), "{Segoe UI} 10 normal")
            compacta = apply_theme(root, metrics=DENSIDADES["compacta"])
            self.assertEqual(compacta.font(10), "{Segoe UI} 9 normal")
            self.assertEqual(compacta.mono(9), "{Consolas} 8")
            amplia = apply_theme(root, metrics=DENSIDADES["amplia"])
            self.assertEqual(amplia.font(10), "{Segoe UI} 11 normal")
            # Mínimo piso: una fuente de 1 px no se leería.
            self.assertTrue(compacta.font(1).endswith(" 6 normal"))
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
