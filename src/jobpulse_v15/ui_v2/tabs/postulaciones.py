# -*- coding: utf-8 -*-
"""Pestaña "Postulaciones": el REGISTRO del proceso (no una nota de aptitud).

Qué muestra:

- **La tabla** de `postulacion`: estado actual por vacante (aplicada, contacto,
  entrevista, oferta, rechazada, retirada).
- **La bitácora** de `postulacion_senal` de la fila seleccionada (correo,
  Workday o registro manual).
- **Importadores**: «Importar Workday» lee «Mis postulaciones» con la SESIÓN
  DEL NAVEGADOR (Brave del perfil real por CDP) y «Importar correo» lee las
  notificaciones del buzón (IMAP) si hay credencial guardada.

REGLA DE DISEÑO: un rechazo NO significa que el perfil no califique; el silencio
de RRHH tampoco es un rechazo. Esta pestaña solo lleva la bitácora.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from jobpulse_v15.postulaciones import ESTADOS_POSTULACION, ETIQUETA_ESTADO
from jobpulse_v15.ui_v2.data.postulaciones import Postulacion, PostulacionesStore
from jobpulse_v15.ui_v2.dialogs import ConfigurarCorreoDialog
from jobpulse_v15.ui_v2.tabs.base import BaseTab
from jobpulse_v15.ui_v2.widgets import (
    Card,
    EmptyState,
    FlatButton,
    SearchField,
    SectionTitle,
    StatTile,
)

COLUMNAS = ("estado", "titulo", "empresa", "portal", "fecha")
TITULOS = {
    "estado": "Estado",
    "titulo": "Puesto",
    "empresa": "Empresa",
    "portal": "Portal",
    "fecha": "Última fecha",
}
ANCHOS = {"estado": 190, "titulo": 330, "empresa": 180, "portal": 110, "fecha": 150}

#: Orden de la franja de métricas (el embudo, no una calificación).
METRICAS = (
    ("total", "Total"),
    ("applied", "Postuladas"),
    ("recruiter_contact", "Contacto"),
    ("interview", "Entrevista"),
    ("offer", "Oferta"),
    ("rejected", "Rechazadas"),
    ("withdrawn", "Retiradas"),
)


class PostulacionesTab(BaseTab):
    """Registro de postulaciones del usuario."""

    key = "postulaciones"
    title = "Postulaciones"
    subtitle = "A qué te postulaste y en qué estado va el proceso"
    icon = "📨"

    def __init__(self, context) -> None:
        super().__init__(context)
        self.store: PostulacionesStore = context.services.setdefault(
            "postulaciones_store", PostulacionesStore(context.repository)
        )
        self.filas: list[Postulacion] = []
        self.detalle: Postulacion | None = None
        self._widgets: dict[str, Any] = {}
        self._importando_workday = False
        self._importando_correo = False

    # ================================================================
    # Construcción
    # ================================================================
    def build(self, parent: tk.Misc) -> tk.Frame:
        marco = super().build(parent)
        theme = self.theme
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(3, weight=1)

        self._build_toolbar(marco)
        self._build_metricas(marco)
        self._build_cuerpo(marco)
        self._build_estado(marco)
        self.refresh()
        return marco

    def _build_toolbar(self, parent: tk.Misc) -> None:
        theme = self.theme
        barra = tk.Frame(parent, bg=theme.color("bg"))
        barra.grid(row=0, column=0, sticky="ew", padx=theme.metrics.pad,
                   pady=(theme.metrics.pad, 8))
        barra.columnconfigure(1, weight=1)

        self._widgets["buscador"] = SearchField(
            barra, theme, placeholder="Buscar por puesto o empresa…",
            on_change=lambda _t: self._pintar_tabla(),
        )
        self._widgets["buscador"].grid(row=0, column=0, sticky="ew")

        combo = ttk.Combobox(
            barra,
            values=["Todos los estados"] + [ETIQUETA_ESTADO[e] for e in ESTADOS_POSTULACION],
            state="readonly",
            width=22,
            font=theme.font(9),
        )
        combo.current(0)
        combo.bind("<<ComboboxSelected>>", lambda _e: self._pintar_tabla())
        combo.grid(row=0, column=1, sticky="e", padx=(10, 0))
        self._widgets["estado_filtro"] = combo

        self._widgets["importar_workday"] = FlatButton(
            barra, theme, "Importar Workday", command=self.importar_workday,
            variant="accent",
        )
        self._widgets["importar_workday"].grid(row=0, column=2, padx=(12, 0))

        self._widgets["configurar_correo"] = FlatButton(
            barra, theme, "Configurar correo", command=self.configurar_correo,
            variant="ghost",
        )
        self._widgets["configurar_correo"].grid(row=0, column=3, padx=(8, 0))

        self._widgets["importar_correo"] = FlatButton(
            barra, theme, "Importar correo", command=self.importar_correo,
        )
        self._widgets["importar_correo"].grid(row=0, column=4, padx=(8, 0))

        FlatButton(barra, theme, "Actualizar", command=self.refresh,
                   variant="flat").grid(row=0, column=5, padx=(8, 0))

    def _build_metricas(self, parent: tk.Misc) -> None:
        theme = self.theme
        franja = tk.Frame(parent, bg=theme.color("bg"))
        franja.grid(row=1, column=0, sticky="ew", padx=theme.metrics.pad, pady=(0, 10))
        self._tiles: dict[str, StatTile] = {}
        for indice, (clave, etiqueta) in enumerate(METRICAS):
            franja.columnconfigure(indice, weight=1, uniform="postulaciones")
            tarjeta = Card(franja, theme, padding=12)
            tarjeta.grid(row=0, column=indice, sticky="nsew",
                         padx=(0 if indice == 0 else 6, 6))
            tile = StatTile(tarjeta.body, theme, etiqueta)
            tile.pack(fill="both", expand=True)
            self._tiles[clave] = tile

    def _build_cuerpo(self, parent: tk.Misc) -> None:
        theme = self.theme
        cuerpo = tk.Frame(parent, bg=theme.color("bg"))
        cuerpo.grid(row=2, column=0, sticky="nsew", padx=theme.metrics.pad)
        cuerpo.columnconfigure(0, weight=1)
        cuerpo.rowconfigure(0, weight=1)

        tarjeta = Card(cuerpo, theme, padding=0)
        tarjeta.grid(row=0, column=0, sticky="nsew")
        marco_tabla = tk.Frame(tarjeta.body, bg=theme.color("surface"))
        marco_tabla.pack(fill="both", expand=True)
        marco_tabla.columnconfigure(0, weight=1)
        marco_tabla.rowconfigure(0, weight=1)

        tabla = ttk.Treeview(
            marco_tabla, columns=list(COLUMNAS), show="headings",
            selectmode="browse", style="Flat.Treeview",
        )
        for columna in COLUMNAS:
            tabla.heading(columna, text=TITULOS[columna])
            tabla.column(columna, width=ANCHOS[columna], minwidth=70,
                         anchor="w", stretch=(columna in ("titulo", "empresa")))
        tabla.grid(row=0, column=0, sticky="nsew")
        barra_y = ttk.Scrollbar(marco_tabla, orient="vertical", command=tabla.yview,
                                style="Flat.Vertical.TScrollbar")
        barra_y.grid(row=0, column=1, sticky="ns")
        tabla.configure(yscrollcommand=barra_y.set)
        tabla.bind("<<TreeviewSelect>>", self._on_seleccion)
        self._widgets["tabla"] = tabla

        self._widgets["vacio"] = EmptyState(
            marco_tabla, theme, "Sin postulaciones registradas",
            "Importa Workday/correo o marca una vacante como postulada desde "
            "la pestaña Vacantes.",
        )
        self._widgets["vacio"].grid(row=0, column=0, columnspan=2, sticky="nsew")
        self._widgets["vacio"].grid_remove()

        panel = Card(cuerpo, theme, padding=12)
        panel.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        cuerpo.columnconfigure(1, weight=0, minsize=theme.metrics.detail_width)
        self._construir_detalle(panel.body)

    def _construir_detalle(self, parent: tk.Misc) -> None:
        theme = self.theme
        self._widgets["detalle_vacio"] = EmptyState(
            parent, theme, "Ninguna postulación seleccionada",
            "Elige una fila para ver su bitácora.",
        )
        self._widgets["detalle_vacio"].pack(fill="both", expand=True)

        cuerpo = tk.Frame(parent, bg=theme.color("surface"))
        self._widgets["detalle_cuerpo"] = cuerpo

        SectionTitle(cuerpo, theme, "Postulación").pack(fill="x")
        self._widgets["detalle_kv"] = {}
        for clave, etiqueta in (
            ("titulo", "Puesto"),
            ("empresa", "Empresa"),
            ("estado", "Estado"),
            ("portal", "Portal"),
            ("fecha", "Última fecha"),
            ("actualizado", "Actualizado"),
        ):
            fila = tk.Frame(cuerpo, bg=theme.color("surface"))
            fila.pack(fill="x", pady=2)
            tk.Label(fila, text=etiqueta, bg=theme.color("surface"),
                     fg=theme.color("text_faint"), font=theme.font(8),
                     width=12, anchor="w").pack(side="left")
            valor = tk.Label(fila, text="—", bg=theme.color("surface"),
                             fg=theme.color("text"), font=theme.font(9),
                             anchor="w", justify="left", wraplength=250)
            valor.pack(side="left", fill="x", expand=True)
            self._widgets["detalle_kv"][clave] = valor

        SectionTitle(cuerpo, theme, "Bitácora").pack(fill="x", pady=(14, 4))
        self._widgets["bitacora"] = tk.Frame(cuerpo, bg=theme.color("surface"))
        self._widgets["bitacora"].pack(fill="both", expand=True)

        tk.Label(
            cuerpo,
            text="Un rechazo no mide tu aptitud; el silencio de RRHH tampoco "
                 "es un rechazo.",
            bg=theme.color("surface"), fg=theme.color("text_faint"),
            font=theme.font(8), anchor="w", justify="left", wraplength=260,
        ).pack(fill="x", pady=(12, 0))

    def _build_estado(self, parent: tk.Misc) -> None:
        theme = self.theme
        marco = tk.Frame(parent, bg=theme.color("bg"))
        marco.grid(row=3, column=0, sticky="ew", padx=theme.metrics.pad,
                   pady=(8, 12))
        self._widgets["estado"] = tk.Label(
            marco, text="", bg=theme.color("bg"), fg=theme.color("text_muted"),
            font=theme.font(9), anchor="w",
        )
        self._widgets["estado"].pack(side="left")

    # ================================================================
    # Datos
    # ================================================================
    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        if "tabla" not in self._widgets:
            return
        self.filas = self.store.listar()
        self._pintar_tabla()
        self._pintar_metricas()
        self._pintar_estado()

    def _estado_seleccionado(self) -> str:
        combo = self._widgets.get("estado_filtro")
        if combo is None or combo.current() <= 0:
            return ""
        return ESTADOS_POSTULACION[combo.current() - 1]

    def _filas_visibles(self) -> list[Postulacion]:
        buscador = self._widgets.get("buscador")
        texto = (buscador.value() if buscador is not None else "").strip().casefold()
        estado = self._estado_seleccionado()
        filas = [
            fila for fila in self.filas
            if (not estado or fila.estado == estado)
            and (not texto
                 or texto in fila.titulo.casefold()
                 or texto in fila.empresa.casefold())
        ]
        return filas

    def _pintar_tabla(self) -> None:
        tabla: ttk.Treeview = self._widgets["tabla"]
        seleccion = tabla.selection()
        tabla.delete(*tabla.get_children())
        for fila in self._filas_visibles():
            tabla.insert(
                "", "end", iid=fila.job_id,
                values=(
                    fila.estado_texto or fila.estado,
                    fila.titulo or fila.job_id,
                    fila.empresa,
                    fila.portal,
                    fila.ultima_fecha or "—",
                ),
            )
        if seleccion:
            vivos = [iid for iid in seleccion if tabla.exists(iid)]
            if vivos:
                tabla.selection_set(*vivos)
        vacio = self._widgets["vacio"]
        if tabla.get_children():
            vacio.grid_remove()
        else:
            vacio.grid()

    def _pintar_metricas(self) -> None:
        datos = self.store.resumen()
        for clave, tile in self._tiles.items():
            tile.update_values(str(datos.get(clave, 0)))

    def _pintar_estado(self) -> None:
        total = len(self.filas)
        visibles = len(self._filas_visibles())
        sin_respuesta = sum(1 for fila in self.filas if fila.sin_respuesta)
        if total:
            texto = f"{total} postulación(es) · {visibles} en la vista"
            if sin_respuesta:
                texto += f" · {sin_respuesta} sin respuesta (no es rechazo)"
        else:
            texto = (
                "Sin postulaciones registradas. «Importar Workday» usa la "
                "sesión del navegador; «Importar correo» pide una credencial IMAP."
            )
        self._widgets["estado"].configure(text=texto)

    def _on_seleccion(self, _event=None) -> None:
        tabla: ttk.Treeview = self._widgets["tabla"]
        seleccion = tabla.selection()
        if not seleccion:
            return
        job_id = seleccion[0]
        for fila in self.filas:
            if fila.job_id == job_id:
                self.detalle = fila
                self._pintar_detalle(fila)
                break

    def _pintar_detalle(self, fila: Postulacion) -> None:
        vacio = self._widgets["detalle_vacio"]
        cuerpo = self._widgets["detalle_cuerpo"]
        if vacio.winfo_ismapped():
            vacio.pack_forget()
        if not cuerpo.winfo_ismapped():
            cuerpo.pack(fill="both", expand=True)

        valores = {
            "titulo": fila.titulo or fila.job_id,
            "empresa": fila.empresa or "—",
            "estado": fila.estado_texto or fila.estado,
            "portal": fila.portal or "—",
            "fecha": fila.ultima_fecha or "—",
            "actualizado": fila.actualizado_en or "—",
        }
        for clave, valor in valores.items():
            self._widgets["detalle_kv"][clave].configure(text=valor)

        contenedor = self._widgets["bitacora"]
        for hijo in contenedor.winfo_children():
            hijo.destroy()
        senales = self.store.senales(job_id=fila.job_id, limite=50)
        if not senales:
            tk.Label(
                contenedor, text="Sin señales registradas.", bg=self.theme.color("surface"),
                fg=self.theme.color("text_faint"), font=self.theme.font(9), anchor="w",
            ).pack(anchor="w")
            return
        for senal in senales:
            estado = str(senal.get("estado") or "")
            etiqueta = ETIQUETA_ESTADO.get(estado, estado)
            fecha = str(senal.get("fecha") or "(sin fecha)")
            tk.Label(
                contenedor,
                text=f"• {fecha} · {etiqueta} · {senal.get('portal') or '—'}",
                bg=self.theme.color("surface"), fg=self.theme.color("text"),
                font=self.theme.font(8), anchor="w", justify="left", wraplength=260,
            ).pack(anchor="w", pady=1)

    # ================================================================
    # Importadores
    # ================================================================
    def _estado_texto(self, texto: str) -> None:
        etiqueta = self._widgets.get("estado")
        if etiqueta is not None:
            try:
                etiqueta.configure(text=texto)
            except tk.TclError:
                pass

    def importar_workday(self) -> None:
        """Lee «Mis postulaciones» con la sesión del navegador (en 2º plano)."""
        if self._importando_workday:
            return
        if not messagebox.askyesno(
            "Importar Workday",
            "Se usará la SESIÓN DEL NAVEGADOR (perfil real de Brave) para leer "
            "«Mis postulaciones» de los sitios Workday registrados.\n\n"
            "Si Brave está abierto sin CDP, ciérralo antes de continuar. "
            "¿Continuar?",
        ):
            return
        self._importando_workday = True
        self._widgets["importar_workday"].configure(state="disabled")
        self._estado_texto("Workday: abriendo/leyendo «Mis postulaciones»…")

        def trabajo() -> None:
            try:
                resultado = self.store.importar_workday(
                    progreso=lambda texto: self._programar(
                        lambda t=texto: self._estado_texto(str(t))
                    )
                )
            except Exception as error:  # noqa: BLE001 - se muestra al usuario
                mensaje = str(error)
                self._programar(lambda: self._fin_workday(None, mensaje))
                return
            self._programar(lambda: self._fin_workday(resultado, ""))

        self._lanzar_hilo(trabajo)

    def _fin_workday(self, resultado: dict[str, Any] | None, error: str) -> None:
        self._importando_workday = False
        boton = self._widgets.get("importar_workday")
        if boton is not None:
            boton.configure(state="normal")
        self.refresh()
        if error:
            self._estado_texto(f"Workday: {error}")
            messagebox.showerror("Importar Workday", error)
            return
        datos = resultado or {}
        errores = datos.get("errores") or []
        self._estado_texto(
            "Workday: {sitios} sitio(s) · {aplicaciones} aplicación(es) vistas · "
            "{nuevas} nueva(s)".format(
                sitios=datos.get("sitios", 0),
                aplicaciones=datos.get("aplicaciones", 0),
                nuevas=datos.get("nuevas", 0),
            )
            + (f" · {len(errores)} con error" if errores else "")
        )
        if not datos.get("aplicaciones"):
            messagebox.showinfo(
                "Importar Workday",
                "No se encontraron postulaciones. Revisa que la sesión del "
                "navegador esté iniciada en los portales Workday.",
            )
        elif errores:
            messagebox.showwarning(
                "Importar Workday",
                "Leídas {aplicaciones} aplicación(es); {n} sitio(s) con error:\n\n"
                "{detalle}".format(
                    aplicaciones=datos.get("aplicaciones", 0),
                    n=len(errores),
                    detalle="\n".join(errores[:8]),
                ),
            )

    def configurar_correo(self) -> bool:
        """Abre el diálogo y guarda la credencial IMAP. True si quedó guardada.

        La app-password va al Administrador de Credenciales de Windows (keyring),
        nunca al repo. Antes esto solo se podía hacer con el comando CLI
        ``credenciales set gmail``; ahora es un flujo de la propia UI.
        """
        actual = self.store.credencial_correo()
        usuario_actual = str(actual.get("usuario") or "") if actual else ""
        datos = ConfigurarCorreoDialog.mostrar(
            self.frame, self.theme, usuario_actual
        )
        if datos is None:
            return False
        usuario, password = datos
        try:
            self.store.guardar_credencial_correo(usuario, password)
        except Exception as error:  # noqa: BLE001 - se muestra al usuario
            messagebox.showerror(
                "Configurar correo", f"No se pudo guardar la credencial: {error}"
            )
            return False
        self._estado_texto("Correo: credencial guardada en el sistema.")
        messagebox.showinfo(
            "Configurar correo",
            "Credencial guardada (en el Administrador de Credenciales de "
            "Windows).\n\nYa puedes pulsar «Importar correo».",
        )
        return True

    def importar_correo(self) -> None:
        """Lee las notificaciones del buzón (IMAP) si hay credencial guardada."""
        if self._importando_correo:
            return
        if self.store.credencial_correo() is None:
            # No hay credencial: ofrecer configurarla desde la UI (antes solo
            # mandaba al usuario al comando CLI).
            if messagebox.askyesno(
                "Importar correo",
                "No hay credencial de correo guardada. ¿Configurarla ahora?",
            ):
                self.configurar_correo()
            return
        self._importando_correo = True
        self._widgets["importar_correo"].configure(state="disabled")
        self._estado_texto("Correo: leyendo notificaciones de postulación…")

        def trabajo() -> None:
            try:
                resultado = self.store.importar_correo()
            except Exception as error:  # noqa: BLE001
                mensaje = str(error)
                self._programar(lambda: self._fin_correo(None, mensaje))
                return
            self._programar(lambda: self._fin_correo(resultado, ""))

        self._lanzar_hilo(trabajo)

    def _fin_correo(self, resultado: dict[str, Any] | None, error: str) -> None:
        self._importando_correo = False
        boton = self._widgets.get("importar_correo")
        if boton is not None:
            boton.configure(state="normal")
        self.refresh()
        if error:
            self._estado_texto(f"Correo: {error}")
            messagebox.showerror("Importar correo", error)
            return
        datos = resultado or {}
        self._estado_texto(
            "Correo: {senales} señal(es) · {nuevas} nueva(s) · {casadas} "
            "casada(s) con el corpus".format(
                senales=datos.get("senales", 0),
                nuevas=datos.get("nuevas", 0),
                casadas=datos.get("casadas", 0),
            )
        )
        if not datos.get("senales"):
            messagebox.showinfo(
                "Importar correo",
                "No se encontraron notificaciones de postulación en el periodo.",
            )
