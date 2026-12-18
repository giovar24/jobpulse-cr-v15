# -*- coding: utf-8 -*-
"""Diálogos (Toplevel) reutilizables de la UI v2.

Los diálogos reciben `theme` y datos planos; no hablan con el repositorio.
Así una pestaña nueva puede reutilizarlos sin acoplarse.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Any, Mapping, Sequence

from jobpulse_v15.perfil_huecos import HuecosPerfil
from jobpulse_v15.ui_v2.data.profile import etiqueta_categoria, fact_desde_sugerencia
from jobpulse_v15.ui_v2.theme import Theme
from jobpulse_v15.ui_v2.widgets import FlatButton, ScrollFrame, SearchField, SectionTitle
from jobpulse_v15.ui_v2.i18n import t


class RevisionImportacionDialog(tk.Toplevel):
    """Revisión de los datos detectados en un CV: el usuario elige cuáles guardar.

    Uso::

        seleccionados = RevisionImportacionDialog.mostrar(parent, theme, importacion)
        if seleccionados is not None:
            store.import_facts(importacion.source_name, seleccionados)
    """

    def __init__(self, parent: tk.Misc, theme: Theme, importacion) -> None:
        super().__init__(parent)
        self.theme = theme
        self.importacion = importacion
        self.resultado: list[dict[str, Any]] | None = None
        self._variables: list[tuple[tk.BooleanVar, Any]] = []

        self.title(t("Revisar datos del CV"))
        self.configure(bg=theme.color("surface"))
        self.geometry("720x620")
        self.minsize(560, 420)
        self.transient(parent.winfo_toplevel())
        self._construir()
        self._centrar(parent)
        self.protocol("WM_DELETE_WINDOW", self._cancelar)

    # -- API de conveniencia --
    @classmethod
    def mostrar(cls, parent: tk.Misc, theme: Theme, importacion) -> list[dict[str, Any]] | None:
        dialogo = cls(parent, theme, importacion)
        dialogo.grab_set()
        dialogo.wait_window()
        return dialogo.resultado

    # -- construcción --
    def _construir(self) -> None:
        theme = self.theme
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        cabecera = tk.Frame(self, bg=theme.color("surface"))
        cabecera.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 8))
        tk.Label(
            cabecera, text=t("Datos detectados en el CV"), bg=theme.color("surface"),
            fg=theme.color("text"), font=theme.font(14, "bold"), anchor="w",
        ).pack(anchor="w")
        tk.Label(
            cabecera,
            text=f"Fuente: {self.importacion.source_name} · "
                 f"{len(self.importacion.suggestions)} dato(s) propuesto(s)",
            bg=theme.color("surface"), fg=theme.color("text_muted"),
            font=theme.font(9), anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        if self.importacion.warnings:
            avisos = tk.Frame(
                self, bg=theme.color("warning_soft"),
                highlightbackground=theme.color("warning"), highlightthickness=1,
            )
            avisos.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
            for advertencia in self.importacion.warnings:
                tk.Label(
                    avisos, text=f"• {advertencia}", bg=theme.color("warning_soft"),
                    fg=theme.color("warning"), font=theme.font(8),
                    wraplength=640, justify="left", anchor="w",
                ).pack(anchor="w", padx=10, pady=3)

        scroll = ScrollFrame(self, theme)
        scroll.grid(row=2, column=0, sticky="nsew", padx=20)
        if not self.importacion.suggestions:
            tk.Label(
                scroll.inner, text=t("No se detectaron datos compatibles."),
                bg=theme.color("surface"), fg=theme.color("text_muted"),
                font=theme.font(10),
            ).pack(pady=20)
        for sugerencia in self.importacion.suggestions:
            self._fila_sugerencia(scroll.inner, sugerencia)

        pie = tk.Frame(self, bg=theme.color("surface"))
        pie.grid(row=3, column=0, sticky="ew", padx=20, pady=16)
        FlatButton(pie, theme, "Seleccionar todo", command=lambda: self._marcar(True),
                   variant="ghost").pack(side="left")
        FlatButton(pie, theme, "Ninguno", command=lambda: self._marcar(False),
                   variant="ghost").pack(side="left", padx=(6, 0))
        FlatButton(pie, theme, "Cancelar", command=self._cancelar, variant="flat").pack(
            side="right"
        )
        FlatButton(pie, theme, "Importar seleccionados", command=self._aceptar,
                   variant="accent").pack(side="right", padx=(0, 8))

    def _fila_sugerencia(self, parent: tk.Misc, sugerencia) -> None:
        theme = self.theme
        marco = tk.Frame(
            parent, bg=theme.color("surface_alt"),
            highlightbackground=theme.color("border"), highlightthickness=1,
        )
        marco.pack(fill="x", pady=4)
        var = tk.BooleanVar(value=True)
        self._variables.append((var, sugerencia))
        tk.Checkbutton(
            marco, variable=var, bg=theme.color("surface_alt"),
            activebackground=theme.color("surface_alt"),
            highlightthickness=0, bd=0,
        ).pack(side="left", padx=(6, 2), pady=6)

        textos = tk.Frame(marco, bg=theme.color("surface_alt"))
        textos.pack(side="left", fill="x", expand=True, padx=(0, 8), pady=6)
        tk.Label(
            textos,
            text=f"{etiqueta_categoria(sugerencia.category)} · {sugerencia.value_text}",
            bg=theme.color("surface_alt"), fg=theme.color("text"),
            font=theme.font(10, "bold"), anchor="w",
        ).pack(anchor="w")
        detalle = f"código: {sugerencia.value_code}"
        if sugerencia.qualifier:
            detalle += f" · nivel: {sugerencia.qualifier}"
        tk.Label(
            textos, text=detalle, bg=theme.color("surface_alt"),
            fg=theme.color("text_muted"), font=theme.font(8), anchor="w",
        ).pack(anchor="w")
        if sugerencia.evidence:
            tk.Label(
                textos, text=f"“{sugerencia.evidence.strip()[:160]}”",
                bg=theme.color("surface_alt"), fg=theme.color("text_faint"),
                font=theme.font(8), anchor="w", wraplength=560, justify="left",
            ).pack(anchor="w", pady=(2, 0))

    def _marcar(self, valor: bool) -> None:
        for var, _ in self._variables:
            var.set(valor)

    # -- acciones --
    def _aceptar(self) -> None:
        seleccionados = [
            fact_desde_sugerencia(sugerencia)
            for var, sugerencia in self._variables
            if var.get()
        ]
        self.resultado = seleccionados or None
        self.destroy()

    def _cancelar(self) -> None:
        self.resultado = None
        self.destroy()

    def _centrar(self, parent: tk.Misc) -> None:
        try:
            self.update_idletasks()
            raiz = parent.winfo_toplevel()
            x = raiz.winfo_rootx() + (raiz.winfo_width() - self.winfo_width()) // 2
            y = raiz.winfo_rooty() + (raiz.winfo_height() - self.winfo_height()) // 3
            self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        except tk.TclError:  # pragma: no cover - depende del SO
            pass


class ExtraccionPerfilDialog(tk.Toplevel):
    """Revisión de las competencias EXTRACTAS del CV (reglas + IA).

    Es el paso intermedio del flujo «Extraer de CV»: la IA (o las reglas)
    proponen hechos ya resueltos a código canónico, y el usuario confirma
    cuáles son REALES (el sistema no puede saberlo: el CV puede mentir o
    quedarse corto).

    Muestra para cada hecho:
    - el texto de la competencia tal como aparece en el CV;
    - el **código canónico** que le corresponde (lo que el motor lee);
    - si NO tiene código, lo avisa: «el motor no lo leerá».

    Uso::

        seleccionados = ExtraccionPerfilDialog.mostrar(parent, theme, propuesta)
        if seleccionados:
            store.save_many([h.como_fact() for h in seleccionados])
    """

    def __init__(self, parent: tk.Misc, theme: Theme, propuesta) -> None:
        super().__init__(parent)
        self.theme = theme
        self.propuesta = propuesta
        self.resultado: list[Any] | None = None
        self._variables: list[tuple[tk.BooleanVar, Any]] = []

        self.title(t("Revisar competencias extraídas"))
        self.configure(bg=theme.color("surface"))
        self.geometry("780x640")
        self.minsize(620, 420)
        self.transient(parent.winfo_toplevel())
        self._construir()
        self._centrar(parent)
        self.protocol("WM_DELETE_WINDOW", self._cancelar)

    @classmethod
    def mostrar(
        cls, parent: tk.Misc, theme: Theme, propuesta
    ) -> list[Any] | None:
        dialogo = cls(parent, theme, propuesta)
        dialogo.grab_set()
        dialogo.wait_window()
        return dialogo.resultado

    # -- construcción --
    def _construir(self) -> None:
        theme = self.theme
        propuesta = self.propuesta
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        cabecera = tk.Frame(self, bg=theme.color("surface"))
        cabecera.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 8))
        tk.Label(
            cabecera, text=t("Competencias extraídas del CV"), bg=theme.color("surface"),
            fg=theme.color("text"), font=theme.font(14, "bold"), anchor="w",
        ).pack(anchor="w")
        utiles = len(propuesta.skills_utiles)
        total_skills = len(propuesta.skills)
        sin_codigo = len(propuesta.sin_codigo)
        tk.Label(
            cabecera,
            text=t("{} de {} skills con código canónico (las que el motor usa para comparar). "
                   "Marca solo las que realmente tienes.").format(utiles, total_skills),
            bg=theme.color("surface"), fg=theme.color("text_muted"),
            font=theme.font(9), anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        if sin_codigo:
            tk.Label(
                cabecera,
                text=t("⚠ {} competencia(s) sin código canónico: el motor no las leerá "
                       "hasta que exista en la taxonomía.").format(sin_codigo),
                bg=theme.color("surface"), fg=theme.color("warning"),
                font=theme.font(8), anchor="w",
            ).pack(anchor="w", pady=(4, 0))

        if propuesta.avisos:
            avisos = tk.Frame(
                self, bg=theme.color("warning_soft"),
                highlightbackground=theme.color("warning"), highlightthickness=1,
            )
            avisos.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
            for advertencia in propuesta.avisos:
                tk.Label(
                    avisos, text=f"• {advertencia}", bg=theme.color("warning_soft"),
                    fg=theme.color("warning"), font=theme.font(8),
                    wraplength=680, justify="left", anchor="w",
                ).pack(anchor="w", padx=10, pady=3)

        scroll = ScrollFrame(self, theme)
        scroll.grid(row=2, column=0, sticky="nsew", padx=20)
        if not propuesta.hechos:
            tk.Label(
                scroll.inner, text=t("No se detectaron competencias."),
                bg=theme.color("surface"), fg=theme.color("text_muted"),
                font=theme.font(10),
            ).pack(pady=20)
        for hecho in propuesta.hechos:
            self._fila_hecho(scroll.inner, hecho)

        pie = tk.Frame(self, bg=theme.color("surface"))
        pie.grid(row=3, column=0, sticky="ew", padx=20, pady=16)
        FlatButton(pie, theme, "Marcar visibles", command=lambda: self._marcar(True),
                   variant="ghost").pack(side="left")
        FlatButton(pie, theme, "Ninguno", command=lambda: self._marcar(False),
                   variant="ghost").pack(side="left", padx=(6, 0))
        FlatButton(pie, theme, "Cancelar", command=self._cancelar, variant="flat").pack(
            side="right"
        )
        FlatButton(pie, theme, "Guardar seleccionados", command=self._aceptar,
                   variant="accent").pack(side="right", padx=(0, 8))

    def _fila_hecho(self, parent: tk.Misc, hecho) -> None:
        theme = self.theme
        marco = tk.Frame(
            parent, bg=theme.color("surface_alt"),
            highlightbackground=theme.color("border"), highlightthickness=1,
        )
        marco.pack(fill="x", pady=4)
        var = tk.BooleanVar(value=True)
        self._variables.append((var, hecho))
        tk.Checkbutton(
            marco, variable=var, bg=theme.color("surface_alt"),
            activebackground=theme.color("surface_alt"),
            highlightthickness=0, bd=0,
        ).pack(side="left", padx=(6, 2), pady=6)

        textos = tk.Frame(marco, bg=theme.color("surface_alt"))
        textos.pack(side="left", fill="x", expand=True, padx=(0, 8), pady=6)
        tk.Label(
            textos,
            text=f"{etiqueta_categoria(hecho.category)} · {hecho.value_text}",
            bg=theme.color("surface_alt"), fg=theme.color("text"),
            font=theme.font(10, "bold"), anchor="w",
        ).pack(anchor="w")
        if hecho.codigo_canonico:
            detalle = t("código canónico: {}").format(hecho.codigo_canonico)
            color = theme.color("success")
        else:
            detalle = t("sin código canónico — el motor no lo leerá")
            color = theme.color("warning")
        tk.Label(
            textos, text=detalle, bg=theme.color("surface_alt"),
            fg=color, font=theme.font(8), anchor="w",
        ).pack(anchor="w")
        extra = t("origen: {} · confianza {:.0%}").format(hecho.origen, hecho.confianza)
        if hecho.qualifier:
            extra += t(" · nivel: {}").format(hecho.qualifier)
        tk.Label(
            textos, text=extra, bg=theme.color("surface_alt"),
            fg=theme.color("text_faint"), font=theme.font(8), anchor="w",
        ).pack(anchor="w")

    def _marcar(self, valor: bool) -> None:
        for var, _ in self._variables:
            var.set(valor)

    # -- acciones --
    def _aceptar(self) -> None:
        self.resultado = [hecho for var, hecho in self._variables if var.get()] or None
        self.destroy()

    def _cancelar(self) -> None:
        self.resultado = None
        self.destroy()

    def _centrar(self, parent: tk.Misc) -> None:
        try:
            self.update_idletasks()
            raiz = parent.winfo_toplevel()
            x = raiz.winfo_rootx() + (raiz.winfo_width() - self.winfo_width()) // 2
            y = raiz.winfo_rooty() + (raiz.winfo_height() - self.winfo_height()) // 3
            self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        except tk.TclError:  # pragma: no cover - depende del SO
            pass


class CompletarPerfilDialog(tk.Toplevel):
    """«Completar perfil»: revisar los huecos del corpus y guardar los que SÍ se tienen.

    Los huecos salen de :func:`jobpulse_v15.perfil_huecos.calcular_huecos`
    (implementación única, agnóstica del titular): el diálogo solo los
    presenta y devuelve lo que el usuario marcó. **No toca SQLite.**

    Uso::

        datos = CompletarPerfilDialog.mostrar(parent, theme, huecos)
        if datos is not None:
            store.save_many(datos["facts"])   # hechos marcados
            store.sincronizar_areas(datos["areas"])  # conjunto final de áreas
    """

    def __init__(self, parent: tk.Misc, theme: Theme, huecos: HuecosPerfil) -> None:
        super().__init__(parent)
        self.theme = theme
        self.huecos = huecos
        self.resultado: dict[str, Any] | None = None
        #: (var, hecho_dict) de los huecos marcados
        self._variables: list[tuple[tk.BooleanVar, dict[str, Any]]] = []
        #: código -> BooleanVar de las áreas del catálogo
        self._areas: dict[str, tk.BooleanVar] = {}
        #: (seccion_frame, [(fila, texto_busqueda)]) para filtrar
        self._secciones: list[tuple[tk.Frame, list[tuple[tk.Frame, str]]]] = []
        self._boton_guardar: FlatButton | None = None
        #: (categoria, codigo) que el titular decidio NO aplicar
        self._descartados: list[tuple[str, str]] = []
        #: ruta del widget -> (categoria, codigo) del hueco que representa
        self._hueco_de_fila: dict[str, tuple[str, str]] = {}
        #: ultimo texto del filtro (se re-aplica tras repintar)
        self._consulta = ""

        self.title(t("Completar perfil"))
        self.configure(bg=theme.color("surface"))
        self.geometry("780x640")
        self.minsize(600, 440)
        self.transient(parent.winfo_toplevel())
        self._construir()
        self._centrar(parent)
        self.protocol("WM_DELETE_WINDOW", self._cancelar)

    # -- API de conveniencia --
    @classmethod
    def mostrar(
        cls, parent: tk.Misc, theme: Theme, huecos: HuecosPerfil
    ) -> dict[str, Any] | None:
        dialogo = cls(parent, theme, huecos)
        dialogo.grab_set()
        dialogo.wait_window()
        return dialogo.resultado

    # -- construcción --
    def _construir(self) -> None:
        theme = self.theme
        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)

        cabecera = tk.Frame(self, bg=theme.color("surface"))
        cabecera.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 6))
        tk.Label(
            cabecera, text=t("Completar perfil"), bg=theme.color("surface"),
            fg=theme.color("text"), font=theme.font(14, "bold"), anchor="w",
        ).pack(anchor="w")
        tk.Label(
            cabecera,
            text=(
                f"Skills que pide el corpus — marca solo las tuyas: "
                f"{self.huecos.resumen_linea()} · "
                f"{self.huecos.avisos_evaluables} aviso(s) evaluables"
            ),
            bg=theme.color("surface"), fg=theme.color("text_muted"),
            font=theme.font(9), anchor="w", wraplength=720, justify="left",
        ).pack(anchor="w", pady=(2, 0))
        tk.Label(
            cabecera,
            text=t(
                "Esta lista es lo que piden los avisos, NO lo que te falta: "
                "marca solo lo que SÍ tienes. Lo que revises y no aplique, "
                "descártalo con «No aplica» y dejará de preguntarse."
            ),
            bg=theme.color("surface"), fg=theme.color("text_faint"),
            font=theme.font(8), anchor="w", wraplength=720, justify="left",
        ).pack(anchor="w", pady=(4, 0))

        if self.huecos.sin_canonico:
            aviso = tk.Frame(
                self, bg=theme.color("warning_soft"),
                highlightbackground=theme.color("warning"), highlightthickness=1,
            )
            aviso.grid(row=1, column=0, sticky="ew", padx=20, pady=(6, 0))
            tk.Label(
                aviso,
                text=(
                    f"⚠ {len(self.huecos.sin_canonico)} dato(s) guardados sin código "
                    "canónico: el motor los ignora. Re-regístralos desde el formulario."
                ),
                bg=theme.color("warning_soft"), fg=theme.color("warning"),
                font=theme.font(8), anchor="w", wraplength=700, justify="left",
            ).pack(anchor="w", padx=10, pady=5)

        filtro = tk.Frame(self, bg=theme.color("surface"))
        filtro.grid(row=2, column=0, sticky="ew", padx=20, pady=(8, 6))
        filtro.columnconfigure(0, weight=1)
        SearchField(
            filtro, theme, placeholder=t("Filtrar por código…"),
            on_change=self._filtrar,
        ).grid(row=0, column=0, sticky="ew")
        FlatButton(
            filtro, theme, t("Marcar visibles"),
            command=lambda: self._marcar_visibles(True), variant="flat",
        ).grid(row=0, column=1, padx=(8, 0))
        FlatButton(
            filtro, theme, t("Ninguno"),
            command=lambda: self._marcar_visibles(False), variant="ghost",
        ).grid(row=0, column=2, padx=(4, 0))
        FlatButton(
            filtro, theme, t("No aplica (visibles)"),
            command=self._descartar_visibles, variant="ghost",
        ).grid(row=0, column=3, padx=(4, 0))

        scroll = ScrollFrame(self, theme)
        scroll.grid(row=3, column=0, sticky="nsew", padx=20)
        self._scroll = scroll
        self._pintar_listado(scroll.inner)

        pie = tk.Frame(self, bg=theme.color("surface"))
        pie.grid(row=4, column=0, sticky="ew", padx=20, pady=16)
        FlatButton(pie, theme, t("Cancelar"), command=self._cancelar,
                   variant="flat").pack(side="right")
        self._boton_guardar = FlatButton(
            pie, theme, t("Guardar marcados"), command=self._aceptar,
            variant="accent",
        )
        self._boton_guardar.pack(side="right", padx=(0, 8))
        self._actualizar_contador()

    def _pintar_listado(self, padre: tk.Misc) -> None:
        theme = self.theme
        # Repintado completo: `_descartar_visibles` destruye el contenido y
        # vuelve a llamar aqui, asi que las colecciones se reconstruyen.
        self._variables = []
        self._areas = {}
        self._secciones = []
        self._hueco_de_fila = {}
        descartados = set(self._descartados)
        # -- áreas de empleo (catálogo completo; sin marcadas se evalúa TODO) --
        if self.huecos.areas_catalogo:
            seccion = self._nueva_seccion(padre, t("Áreas de empleo"))
            if not self.huecos.areas_marcadas:
                tk.Label(
                    seccion, text=t(
                        "Ninguna marcada → se evalúan todas las áreas. "
                        "Marca las que te interesan."
                    ),
                    bg=theme.color("surface"), fg=theme.color("warning"),
                    font=theme.font(8), anchor="w", wraplength=680,
                    justify="left",
                ).pack(fill="x", padx=10, pady=(0, 4))
            marcas = set(self.huecos.areas_marcadas)
            for codigo, nombre in self.huecos.areas_catalogo:
                var = tk.BooleanVar(value=codigo in marcas)
                self._areas[codigo] = var
                fila = tk.Frame(seccion, bg=theme.color("surface_alt"),
                                highlightbackground=theme.color("border"),
                                highlightthickness=1)
                fila.pack(fill="x", pady=2, padx=10)
                tk.Checkbutton(
                    fila, variable=var, text=f"{nombre}  ({codigo})",
                    bg=theme.color("surface_alt"), fg=theme.color("text"),
                    activebackground=theme.color("surface_alt"),
                    highlightthickness=0, bd=0, font=theme.font(9),
                    command=self._actualizar_contador,
                ).pack(side="left", padx=6, pady=5)
                self._secciones[-1][1].append(
                    (fila, f"{codigo} {nombre}".casefold())
                )

        # -- huecos por categoría --
        por_categoria = self.huecos.por_categoria()
        for categoria, huecos in por_categoria.items():
            pendientes = tuple(
                hueco for hueco in huecos
                if (hueco.categoria, hueco.codigo) not in descartados
            )
            if not pendientes:
                continue
            cerrada = categoria in ("education", "license")
            seccion = self._nueva_seccion(
                padre,
                f"{etiqueta_categoria(categoria)} · {len(pendientes)}"
                + (f" — {t('categoría cerrada: elige entre las opciones')}"
                   if cerrada else ""),
            )
            for hueco in pendientes:
                hecho = {
                    "category": hueco.categoria,
                    "value_code": hueco.codigo,
                    "value_text": hueco.codigo.replace("-", " "),
                }
                var = tk.BooleanVar(value=False)
                self._variables.append((var, hecho))

                fila = tk.Frame(seccion, bg=theme.color("surface_alt"),
                                highlightbackground=theme.color("border"),
                                highlightthickness=1)
                fila.pack(fill="x", pady=2, padx=10)
                tk.Checkbutton(
                    fila, variable=var, bg=theme.color("surface_alt"),
                    activebackground=theme.color("surface_alt"),
                    highlightthickness=0, bd=0,
                    command=self._actualizar_contador,
                ).pack(side="left", padx=(6, 2), pady=5)

                textos = tk.Frame(fila, bg=theme.color("surface_alt"))
                textos.pack(side="left", fill="x", expand=True, padx=(0, 8),
                            pady=4)
                tk.Label(
                    textos, text=hueco.codigo, bg=theme.color("surface_alt"),
                    fg=theme.color("text"), font=theme.font(9, "bold"),
                    anchor="w",
                ).pack(anchor="w")
                # Afinidad = avisos que lo piden junto a algo que el perfil
                # ya tiene: es la señal de "probablemente lo tienes".
                detalle = f"lo piden {hueco.avisos} aviso(s)"
                if hueco.avisos_afines:
                    detalle += f" · {hueco.avisos_afines} junto a lo que ya tienes"
                if hueco.niveles:
                    detalle += " · niveles: " + ", ".join(hueco.niveles)
                tk.Label(
                    textos, text=detalle, bg=theme.color("surface_alt"),
                    fg=theme.color("text_muted"), font=theme.font(8),
                    anchor="w",
                ).pack(anchor="w")
                # Registrar la fila para el filtrado (texto buscable = código).
                self._secciones[-1][1].append((fila, hueco.codigo.casefold()))
                self._hueco_de_fila[str(fila)] = (hueco.categoria, hueco.codigo)

        if not self._variables and not self._areas:
            tk.Label(
                padre, text=t("El perfil ya cubre todo lo que el corpus pide."),
                bg=theme.color("surface"), fg=theme.color("text_muted"),
                font=theme.font(10),
            ).pack(pady=24)

    def _nueva_seccion(self, padre: tk.Misc, titulo: str) -> tk.Frame:
        theme = self.theme
        marco = tk.Frame(padre, bg=theme.color("surface"))
        marco.pack(fill="x", pady=(10, 2))
        SectionTitle(marco, theme, titulo).pack(fill="x", padx=10)
        # Las filas van en un contenedor aparte para poder ocultarlas al filtrar
        # sin perder la cabecera de la sección.
        contenedor = tk.Frame(marco, bg=theme.color("surface"))
        contenedor.pack(fill="x")
        self._secciones.append((marco, []))
        return contenedor

    # -- filtrado y marcado --
    def _filtrar(self, texto: str) -> None:
        self._consulta = texto
        consulta = texto.strip().casefold()
        for marco, filas in self._secciones:
            visible = False
            for fila, busqueda in filas:
                coincide = not consulta or consulta in busqueda
                if coincide:
                    fila.pack(fill="x", pady=2, padx=10)
                    visible = True
                else:
                    fila.pack_forget()
            # La sección entera desaparece si no queda ninguna fila visible.
            if visible or not filas:
                marco.pack(fill="x", pady=(10, 2))
            else:
                marco.pack_forget()

    def _marcar_visibles(self, valor: bool) -> None:
        # Solo lo VISIBLE (el boton lo dice): con el filtro puesto, marcar
        # todo el corpus seria un descarte/marcado masivo invisible.
        visibles = self._claves_visibles()
        for var, hecho in self._variables:
            if (hecho["category"], hecho["value_code"]) in visibles:
                var.set(valor)
        for var in self._areas.values():
            var.set(valor)
        self._actualizar_contador()

    def _claves_visibles(self) -> set[tuple[str, str]]:
        """``(categoria, codigo)`` de las filas de hueco que se estan viendo."""
        visibles: set[tuple[str, str]] = set()
        for _marco, filas in self._secciones:
            for fila, _busqueda in filas:
                if not fila.winfo_manager():
                    continue
                clave = self._hueco_de_fila.get(str(fila))
                if clave:
                    visibles.add(clave)
        return visibles

    def _descartar_visibles(self) -> None:
        """Registra los huecos VISIBLES como «no aplica» (no son hechos).

        No se guarda nada en el perfil: el motor sigue sin verlos (honesto).
        Solo dejan de preguntarse en las siguientes aperturas del flujo.
        """
        visibles = sorted(self._claves_visibles() - set(self._descartados))
        if not visibles:
            messagebox.showinfo(
                t("Completar perfil"),
                t("No hay huecos visibles que descartar."),
                parent=self,
            )
            return
        if not confirmar(
            self,
            t("No aplica"),
            t(
                "¿Marcar {} hueco(s) visibles como «no aplica»?\n"
                "No se guardan como datos: solo dejan de preguntarse "
                "(el motor seguirá sin verlos)."
            ).format(len(visibles)),
        ):
            return
        self._descartados.extend(visibles)
        self._repintar()

    def _repintar(self) -> None:
        """Rehace el listado conservando áreas marcadas y el filtro."""
        areas_previas = {codigo: var.get() for codigo, var in self._areas.items()}
        consulta = self._consulta
        for hijo in self._scroll.inner.winfo_children():
            hijo.destroy()
        self._pintar_listado(self._scroll.inner)
        for codigo, var in self._areas.items():
            if codigo in areas_previas:
                var.set(areas_previas[codigo])
        if consulta:
            self._filtrar(consulta)
        self._actualizar_contador()

    def _actualizar_contador(self) -> None:
        if self._boton_guardar is None:
            return
        hechos = sum(1 for var, _ in self._variables if var.get())
        areas = sum(1 for var in self._areas.values() if var.get())
        self._boton_guardar.configure(
            text=t("Guardar marcados") + f" ({hechos} dato(s), {areas} área(s))"
        )

    # -- acciones --
    def _aceptar(self) -> None:
        hechos = [hecho for var, hecho in self._variables if var.get()]
        areas = [codigo for codigo, var in self._areas.items() if var.get()]
        self.resultado = {
            "facts": hechos,
            "areas": areas,
            # Huecos revisados y descartados: NO son hechos, solo evitan que
            # el flujo vuelva a preguntarlos.
            "descartados": list(self._descartados),
        }
        self.destroy()

    def _cancelar(self) -> None:
        self.resultado = None
        self.destroy()

    def _centrar(self, parent: tk.Misc) -> None:
        try:
            self.update_idletasks()
            raiz = parent.winfo_toplevel()
            x = raiz.winfo_rootx() + (raiz.winfo_width() - self.winfo_width()) // 2
            y = raiz.winfo_rooty() + (raiz.winfo_height() - self.winfo_height()) // 3
            self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        except tk.TclError:  # pragma: no cover - depende del SO
            pass


class ConfigurarCorreoDialog(tk.Toplevel):
    """Configura el acceso IMAP al correo (Gmail + app-password).

    La app-password se guarda en el Administrador de Credenciales de Windows
    (keyring), nunca en el repo. Del correo solo se guardan derivados mínimos
    (el cuerpo nunca se almacena). Devuelve ``(usuario, app_password)`` o
    ``None`` si se cancela.

    Uso::

        datos = ConfigurarCorreoDialog.mostrar(parent, theme, usuario_actual)
        if datos:
            store.guardar_credencial_correo(*datos)
    """

    def __init__(self, parent: tk.Misc, theme: Theme,
                 usuario_actual: str = "") -> None:
        super().__init__(parent)
        self.theme = theme
        self.usuario_actual = (usuario_actual or "").strip()
        self.resultado: tuple[str, str] | None = None

        self.title(t("Configurar acceso al correo"))
        self.configure(bg=theme.color("surface"))
        self.geometry("560x420")
        self.minsize(480, 360)
        self.transient(parent.winfo_toplevel())
        self._construir()
        self._centrar(parent)
        self.protocol("WM_DELETE_WINDOW", self._cancelar)

    @classmethod
    def mostrar(cls, parent: tk.Misc, theme: Theme,
                usuario_actual: str = "") -> tuple[str, str] | None:
        dialogo = cls(parent, theme, usuario_actual)
        dialogo.grab_set()
        dialogo.wait_window()
        return dialogo.resultado

    # -- construcción --
    def _construir(self) -> None:
        theme = self.theme
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        cabecera = tk.Frame(self, bg=theme.color("surface"))
        cabecera.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 8))
        tk.Label(
            cabecera, text=t("Acceso al correo (IMAP)"),
            bg=theme.color("surface"), fg=theme.color("text"),
            font=theme.font(14, "bold"), anchor="w",
        ).pack(anchor="w")
        tk.Label(
            cabecera,
            text=t("Lee las notificaciones de postulación de tu buzón. La "
                   "app-password se guarda en el Administrador de Credenciales "
                   "de Windows y el cuerpo del correo nunca se almacena."),
            bg=theme.color("surface"), fg=theme.color("text_muted"),
            font=theme.font(9), anchor="w", justify="left", wraplength=500,
        ).pack(anchor="w", pady=(2, 0))

        cuerpo = tk.Frame(self, bg=theme.color("surface"))
        cuerpo.grid(row=2, column=0, sticky="nsew", padx=20, pady=(6, 0))
        cuerpo.columnconfigure(1, weight=1)

        tk.Label(
            cuerpo, text=t("Correo:"), bg=theme.color("surface"),
            fg=theme.color("text_faint"), font=theme.font(9), anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(6, 0))
        self._var_usuario = tk.StringVar(value=self.usuario_actual)
        self._entry_usuario = tk.Entry(
            cuerpo, textvariable=self._var_usuario, bd=0, relief="flat",
            bg=theme.color("surface_alt"), fg=theme.color("text"),
            insertbackground=theme.color("text"), font=theme.font(10),
            highlightthickness=1, highlightbackground=theme.color("border_strong"),
            highlightcolor=theme.color("accent"),
        )
        self._entry_usuario.grid(row=0, column=1, sticky="ew", padx=(10, 0),
                                 pady=(6, 0), ipady=4)

        tk.Label(
            cuerpo, text=t("App-password:"), bg=theme.color("surface"),
            fg=theme.color("text_faint"), font=theme.font(9), anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(12, 0))
        self._var_password = tk.StringVar()
        self._entry_password = tk.Entry(
            cuerpo, textvariable=self._var_password, bd=0, relief="flat",
            bg=theme.color("surface_alt"), fg=theme.color("text"),
            insertbackground=theme.color("text"), font=theme.font(10),
            show="*", highlightthickness=1,
            highlightbackground=theme.color("border_strong"),
            highlightcolor=theme.color("accent"),
        )
        self._entry_password.grid(row=1, column=1, sticky="ew", padx=(10, 0),
                                  pady=(12, 0), ipady=4)

        tk.Label(
            cuerpo,
            text=t("Gmail: cuenta → Seguridad → Verificación en 2 pasos → "
                   "«App passwords». Genera una y pégala aquí (no es tu "
                   "contraseña normal)."),
            bg=theme.color("surface"), fg=theme.color("text_faint"),
            font=theme.font(8), anchor="w", justify="left", wraplength=500,
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(12, 0))

        pie = tk.Frame(self, bg=theme.color("surface"))
        pie.grid(row=3, column=0, sticky="ew", padx=20, pady=16)
        FlatButton(pie, theme, t("Cancelar"), command=self._cancelar,
                   variant="flat").pack(side="left")
        FlatButton(pie, theme, t("Guardar"), command=self._aceptar,
                   variant="accent").pack(side="right")

    # -- acciones --
    def _aceptar(self) -> None:
        usuario = self._var_usuario.get().strip()
        password = self._var_password.get().strip()
        if not usuario or not password:
            messagebox.showwarning(
                t("Configurar acceso al correo"),
                t("Faltan el correo o la app-password."),
                parent=self,
            )
            return
        self.resultado = (usuario, password)
        self.destroy()

    def _cancelar(self) -> None:
        self.resultado = None
        self.destroy()

    def _centrar(self, parent: tk.Misc) -> None:
        try:
            self.update_idletasks()
            raiz = parent.winfo_toplevel()
            x = raiz.winfo_rootx() + (raiz.winfo_width() - self.winfo_width()) // 2
            y = raiz.winfo_rooty() + (raiz.winfo_height() - self.winfo_height()) // 3
            self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        except tk.TclError:  # pragma: no cover - depende del SO
            pass


def confirmar(parent: tk.Misc, titulo: str, mensaje: str) -> bool:
    """Confirmación simple (sí/no) con el estilo del sistema."""
    from tkinter import messagebox

    return bool(messagebox.askyesno(titulo, mensaje, parent=parent.winfo_toplevel()))


def pedir_texto(parent: tk.Misc, titulo: str, mensaje: str,
                valor_inicial: str = "", *, password: bool = False) -> str:
    """Pide una línea de texto (modal). Devuelve "" si se cancela.

    Es el equivalente plano de `simpledialog.askstring` pero con el estilo
    de la UI v2 (plano, sin Toplevel_tk feo).
    """
    from tkinter import simpledialog

    try:
        raiz = parent.winfo_toplevel()
    except tk.TclError:  # pragma: no cover - depende del SO
        raiz = parent
    valor = simpledialog.askstring(
        titulo, mensaje, initialvalue=valor_inicial, parent=raiz,
        show="*" if password else "",
    )
    return str(valor or "").strip()
