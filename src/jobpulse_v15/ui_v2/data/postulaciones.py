# -*- coding: utf-8 -*-
"""Registro de postulaciones para la UI v2 — SIN Tk.

TABLA CANÓNICA (decisión 2026-11-30):

* **`postulacion`** — estado ACTUAL por vacante (una fila por `job_id`).
* **`postulacion_senal`** — bitácora de evidencias (correo / Workday / registro
  manual). El estado actual se deriva de aquí con `estado_mas_avanzado`.
* **`applications`** — legacy del esquema inicial (001): no tiene FK y solo la
  usan `Repository.record_application`/`list_applications` y sus tests. NO se
  usa en la UI ni en el registro real; se conserva para no romper el esquema.

REGLA DE DISEÑO (acordada 2026-11-04): un rechazo NO significa que el perfil no
califique. Este store solo lleva la bitácora del proceso; no calibra ni
reentrena nada del motor de ajuste (`viabilidad.py`). El silencio de RRHH
tampoco es un rechazo: una postulación sin respuesta queda en `applied`.

ACCESO (Workday): usa el **navegador del usuario por CDP**. Si no hay CDP vivo,
`browser_manager.asegurar_brave` abre Brave con el perfil real (cookies y sesión
ya incorporadas) y se cierra al terminar SOLO si esta llamada lo abrió.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Callable, Sequence

from jobpulse_v15 import browser_manager
from jobpulse_v15.credenciales import credencial, upsert_credencial
from jobpulse_v15.correo_postulaciones import (
    ConfigCorreo,
    ErrorCorreoPostulaciones,
    recolectar_senales,
)
from jobpulse_v15.postulaciones import ESTADOS_POSTULACION, sin_respuesta
from jobpulse_v15.repository import Repository
from jobpulse_v15.workday_postulaciones import (
    ErrorWorkdayPostulaciones,
    a_senales,
    patrones_candidato,
    recolectar_aplicaciones,
)

#: Credencial de correo por defecto (misma que usa la CLI).
CREDENCIAL_CORREO = "gmail"

Progreso = Callable[[str], None]


@dataclass(frozen=True)
class Postulacion:
    """Una fila del registro: estado actual de una vacante postulada."""

    job_id: str
    estado: str
    portal: str
    ultima_fecha: str
    actualizado_en: str
    titulo: str
    empresa: str
    estado_texto: str
    sin_respuesta: bool

    @classmethod
    def desde(cls, fila: dict[str, Any]) -> "Postulacion":
        return cls(
            job_id=str(fila.get("job_id") or ""),
            estado=str(fila.get("estado") or ""),
            portal=str(fila.get("portal") or ""),
            ultima_fecha=str(fila.get("ultima_fecha") or ""),
            actualizado_en=str(fila.get("actualizado_en") or ""),
            titulo=str(fila.get("title") or ""),
            empresa=str(fila.get("company") or ""),
            estado_texto=str(fila.get("estado_texto") or ""),
            sin_respuesta=bool(fila.get("sin_respuesta")),
        )


class PostulacionesStore:
    """Operaciones del registro de postulaciones (sin Tk)."""

    def __init__(self, repository: Repository) -> None:
        self.repository = repository

    # ------------------------------------------------------------ lectura --
    def listar(self, estado: str | None = None) -> list[Postulacion]:
        """Registro por vacante (la más reciente primero)."""
        return [
            Postulacion.desde(fila)
            for fila in self.repository.listar_postulaciones(estado=estado)
        ]

    def resumen(self) -> dict[str, int]:
        """Totales del embudo (solo bookkeeping, no aptitud)."""
        filas = self.listar()
        datos = {"total": len(filas), "sin_respuesta": 0}
        for estado in ESTADOS_POSTULACION:
            datos[estado] = 0
        for fila in filas:
            datos[fila.estado] = datos.get(fila.estado, 0) + 1
            if fila.sin_respuesta:
                datos["sin_respuesta"] += 1
        return datos

    def senales(self, job_id: str | None = None, limite: int = 100) -> list[dict[str, Any]]:
        """Bitácora de evidencias (opcionalmente de una sola vacante)."""
        return self.repository.listar_senales_postulacion(
            job_id=job_id, limite=limite
        )

    # ----------------------------------------------------------- registro --
    def registrar(
        self,
        job_id: str,
        estado: str = "applied",
        *,
        fecha: str | None = None,
    ) -> dict[str, int]:
        """Marca una vacante como postulada (registro manual de la UI)."""
        return self.repository.registrar_postulacion(job_id, estado, fecha=fecha)

    # ------------------------------------------------------------ correo ---
    def credencial_correo(self, nombre: str = CREDENCIAL_CORREO) -> dict[str, Any] | None:
        """Credencial IMAP guardada (None si falta usuario o app-password)."""
        datos = credencial(nombre)
        if not datos or not datos.get("usuario") or not datos.get("password"):
            return None
        return datos

    def guardar_credencial_correo(
        self, usuario: str, password: str, nombre: str = CREDENCIAL_CORREO
    ) -> dict[str, Any]:
        """Guarda la credencial IMAP (usuario + app-password) desde la UI.

        La app-password NUNCA va al repo ni a texto plano: `upsert_credencial`
        la mete en el Administrador de Credenciales de Windows (keyring). El
        JSON local solo guarda metadatos. Devuelve el registro (sin password).
        Lanza `ValueError` si falta el usuario o la app-password.
        """
        usuario = (usuario or "").strip()
        password = (password or "").strip()
        if not usuario or not password:
            raise ValueError("Faltan el usuario o la app-password del correo.")
        return upsert_credencial(nombre, usuario, password)

    def importar_correo(
        self,
        *,
        dias: int = 90,
        nombre: str = CREDENCIAL_CORREO,
        host: str = "imap.gmail.com",
        puerto: int = 993,
        carpeta: str = "INBOX",
    ) -> dict[str, Any]:
        """Lee las notificaciones del buzón y guarda las señales.

        Devuelve ``{senales, guardadas, nuevas, casadas}``. Solo se guardan
        derivados mínimos (estado, fecha, remitente, asunto y referencia): el
        cuerpo del correo nunca se almacena.
        """
        datos = self.credencial_correo(nombre)
        if datos is None:
            raise ErrorCorreoPostulaciones(
                "No hay credencial de correo guardada. Guárdala con: "
                f"jobpulse-v15 credenciales set {nombre} --usuario <correo> "
                "--password <app-password>"
            )
        config = ConfigCorreo(
            host=host,
            puerto=int(puerto),
            usuario=str(datos.get("usuario") or ""),
            carpeta=carpeta,
            dias=int(dias),
        )
        senales = recolectar_senales(
            usuario=config.usuario,
            password=str(datos.get("password") or ""),
            config=config,
        )
        if not senales:
            return {"senales": 0, "guardadas": 0, "nuevas": 0, "casadas": 0}
        resultado = self.repository.registrar_senales_postulacion(senales)
        return {"senales": len(senales), **resultado}

    # ----------------------------------------------------------- Workday ---
    def sitios_workday(self, solo: Sequence[str] | None = None) -> list[dict[str, Any]]:
        """Sitios Workday registrados (opcionalmente filtrados por `site_id`)."""
        filtro = set(solo or ())
        return [
            sitio
            for sitio in self.repository.list_sites()
            if sitio.get("platform_id") == "workday"
            and (not filtro or sitio.get("site_id") in filtro)
        ]

    def importar_workday(
        self,
        *,
        sitios: Sequence[str] | None = None,
        port: int | None = None,
        progreso: Progreso | None = None,
    ) -> dict[str, Any]:
        """Lee «Mis postulaciones» de Workday con la SESIÓN DEL NAVEGADOR.

        Abre Brave con el perfil real (cookies ya incorporadas) solo si no hay
        CDP vivo; si lo abrió esta llamada, lo cierra al terminar. Devuelve un
        resumen con los sitios leídos, las aplicaciones vistas y los errores.
        """
        objetivos = self.sitios_workday(sitios)
        if not objetivos:
            return {
                "sitios": 0,
                "con_datos": 0,
                "aplicaciones": 0,
                "guardadas": 0,
                "nuevas": 0,
                "casadas": 0,
                "errores": [],
            }
        puerto = int(port) if port else browser_manager.puerto_cdp_configurado()
        abierto = None
        try:
            abierto = browser_manager.asegurar_brave(puerto)
        except Exception as exc:  # noqa: BLE001 - se explica al usuario
            raise ErrorWorkdayPostulaciones(
                f"No se pudo abrir Brave con CDP en el puerto {puerto} ({exc}). "
                "Si Brave ya está abierto sin CDP, ciérralo y reintenta."
            ) from exc

        errores: list[str] = []
        senales = []
        con_datos = 0
        try:
            for indice, sitio in enumerate(objetivos, start=1):
                site_id = str(sitio.get("site_id") or "")
                if progreso is not None:
                    progreso(f"Workday · {site_id} ({indice}/{len(objetivos)})…")
                base_url = str(sitio.get("base_url") or "")
                try:
                    aplicaciones = asyncio.run(
                        recolectar_aplicaciones(
                            base_url,
                            port=puerto,
                            patrones=patrones_candidato(base_url),
                        )
                    )
                except ErrorWorkdayPostulaciones as exc:
                    errores.append(f"{site_id}: {exc}")
                    continue
                except Exception as exc:  # noqa: BLE001 - depende del navegador
                    errores.append(f"{site_id}: no se pudo leer ({exc})")
                    continue
                if aplicaciones:
                    con_datos += 1
                    senales.extend(a_senales(aplicaciones))
        finally:
            if abierto is not None:
                abierto.stop_brave_sync()

        if not senales:
            return {
                "sitios": len(objetivos),
                "con_datos": 0,
                "aplicaciones": 0,
                "guardadas": 0,
                "nuevas": 0,
                "casadas": 0,
                "errores": errores,
            }
        resultado = self.repository.registrar_senales_postulacion(senales)
        return {
            "sitios": len(objetivos),
            "con_datos": con_datos,
            "aplicaciones": len(senales),
            "errores": errores,
            **resultado,
        }
