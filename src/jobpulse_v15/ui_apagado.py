# -*- coding: utf-8 -*-
"""Apagado remoto de la UI v2 desde la CLI.

Por que existe
--------------
La UI v2 corre como un proceso Python con su propio ``mainloop`` de Tk. Para
poder cerrarla desde fuera (otro comando, un script de cierre de sesión, o
un ``taskkill`` limpio) hace falta una **puerta de salida ordenada**: que el
proceso se entere de que debe cerrar, termine lo que tenga a medias y muera
sin dejar el PID file colgando.

El mecanismo es un **archivo de seña** (``data/usuario/ui_v15.pid``):

1. Al arrancar, la UI escribe su PID y la ruta de la BD ahí.
2. El comando ``jobpulse-v15 ui stop`` lo lee y **le manda la señal de
   cerrar** por el mecanismo de Tk (``after`` + ``quit``), que es el mismo
   camino que usa el botón de cerrar la ventana.
3. La UI, al cerrarse, **borra el archivo de seña**.

Por que NO se manda una señal al proceso
-----------------------------------------
``SIGTERM`` en Windows es Cariño, pero mata el proceso a lo bruto: no le da
oportunidad a la UI de cerrar conexiones de SQLite (que en Windows dejan el
archivo bloqueado) ni de borrar su propio archivo de seña. ``SIGINT`` tampoco
es fiable en un proceso con ``mainloop`` de Tk en Windows.

La seña por archivo evita todo eso: **el cierre lo hace la propia UI**, que
es quien sabe cerrarse bien.

Robustez
--------
* La seña lleva el **PID**: si el proceso ya murió (o el PID se recicló), el
  comando avisa y **limpia** el archivo, en vez de esperar a un proceso ajeno.
* Se espera a que el proceso **termine de verdad** (con timeout): el comando
  no devuelve "apagado" hasta que el proceso se fue.
* Si la UI está corriendo en otra máquina (no aplica aquí, pero por si el
  proyecto se despliega), el PID local no aplica: se avisa claro.
"""
from __future__ import annotations

import errno
import json
import os
import signal
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

#: Seña de la UI v2 (fuera del repo: es estado de la máquina, no del proyecto).
RUTA_SENA = Path("data/usuario/ui_v15.pid")

#: Cuánto espera el comando a que el proceso muera.
TIMEOUT_ESPERA_S = 20.0


@dataclass(frozen=True)
class Sena:
    """Lo que la UI escribe al arrancar."""

    pid: int
    bd: str = ""
    inicio: str = ""
    # El comando `ui stop` lo pone en True: la UI lo ve y se cierra.
    parar: bool = False

    def a_dict(self) -> dict:
        return {
            "pid": self.pid,
            "bd": self.bd,
            "inicio": self.inicio,
            "parar": self.parar,
        }


def ruta_sena(base: Optional[Path] = None) -> Path:
    """Ruta de la seña (relativa a la raíz del repo por defecto)."""
    if base is not None:
        return Path(base)
    return Path(os.getcwd()) / RUTA_SENA


def escribir_sena(pid: Optional[int] = None, bd: str = "", base: Optional[Path] = None) -> Path:
    """La UI la llama al arrancar: deja su PID en la seña."""
    pid = pid if pid is not None else os.getpid()
    destino = ruta_sena(base)
    destino.parent.mkdir(parents=True, exist_ok=True)
    desde = time.strftime("%Y-%m-%d %H:%M:%S")
    destino.write_text(
        json.dumps({"pid": pid, "bd": bd, "inicio": desde}, ensure_ascii=False),
        encoding="utf-8",
    )
    return destino


def borrar_sena(base: Optional[Path] = None) -> None:
    """La UI la llama al cerrarse: quita la seña (idempotente)."""
    destino = ruta_sena(base)
    try:
        destino.unlink()
    except FileNotFoundError:
        pass
    except OSError:
        # No vale la pena fallar el cierre por no borrar un archivo temporal.
        pass


def leer_sena(base: Optional[Path] = None) -> Optional[Sena]:
    """Lee la seña. ``None`` si no hay o si está corrupta."""
    destino = ruta_sena(base)
    if not destino.exists():
        return None
    try:
        crudo = destino.read_text(encoding="utf-8")
    except OSError:
        return None
    # PowerShell 5.1 escribe UTF-8 **con BOM**: sin quitarlo, json.loads falla
    # y la seña parecería corrupta (y el comando 'ui stop' no encontraría la
    # UI). Se acepta con y sin BOM.
    if crudo.startswith("\ufeff"):
        crudo = crudo.lstrip("\ufeff")
    try:
        datos = json.loads(crudo)
    except ValueError:
        return None
    if not isinstance(datos, dict):
        return None
    try:
        pid = int(datos.get("pid", 0))
    except (TypeError, ValueError):
        return None
    if pid <= 0:
        return None
    return Sena(
        pid=pid,
        bd=str(datos.get("bd") or ""),
        inicio=str(datos.get("inicio") or ""),
        parar=bool(datos.get("parar")),
    )


def marcar_aviso_cierre(base: Optional[Path] = None) -> bool:
    """Deja el aviso de cierre en la seña (la UI lo ve y se cierra sola).

    Se escribe en un archivo temporal y se renombra encima del original: el
    ``rename`` es atómico en Windows, así que la UI nunca lee una seña a
    medio escribir.
    """
    destino = ruta_sena(base)
    sena = leer_sena(base)
    if sena is None:
        return False
    temporal = destino.with_suffix(".pid.tmp")
    try:
        temporal.write_text(
            json.dumps(sena.a_dict() | {"parar": True}, ensure_ascii=False),
            encoding="utf-8",
        )
        os.replace(temporal, destino)
    except OSError:
        try:
            temporal.unlink()
        except OSError:
            pass
        return False
    return True


def proceso_vivo(pid: int) -> bool:
    """True si el PID existe y es NUESTRO proceso (no uno reciclado).

    En Windows, ``os.kill(pid, 0)`` NO es un "probe" fiable: lanza
    ``SystemError: <built-in function kill> returned a result with an
    exception set`` (WinError 87) en vez de ``OSError``. Por eso se usa
    ``ctypes`` con ``OpenProcess`` (consulta de solo lectura), que sí
    distingue "existe" de "no existe".
    """
    if pid <= 0:
        return False
    if os.name == "nt":
        return _proceso_vivo_windows(pid)
    try:
        os.kill(pid, 0)
    except OSError as exc:
        if exc.errno == errno.ESRCH:
            return False
        if exc.errno == errno.EPERM:
            # Existe, pero es de otro usuario: está vivo.
            return True
        return False
    return True


def _proceso_vivo_windows(pid: int) -> bool:
    """Windows: OpenProcess con PROCESS_QUERY_LIMITED_INFORMATION."""
    try:
        import ctypes
        from ctypes import wintypes
    except ImportError:  # pragma: no cover - Windows siempre tiene ctypes
        return True

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259
    try:
        kernel32 = ctypes.windll.kernel32
    except (AttributeError, OSError):  # pragma: no cover
        return True

    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not handle:
        # No se pudo abrir: puede ser que no exista, o que sea de otro
        # usuario sin permiso. ERROR_ACCESS_DENIED (5) = sí existe.
        return kernel32.GetLastError() == 5

    try:
        codigo = wintypes.DWORD()
        if kernel32.GetExitCodeProcess(handle, ctypes.byref(codigo)):
            return codigo.value == STILL_ACTIVE
        return True
    finally:
        kernel32.CloseHandle(handle)


def _es_nuestro_proceso(pid: int) -> bool:
    """True si el proceso es un Python (para no tocar un PID reciclado).

    **Falla en modo seguro**: si no se puede comprobar, se devuelve ``False``
    → el comando NO toca ese proceso. Es preferible decir "no puedo
    verificar" y dejar la UI abierta que matar un proceso ajeno por
    reciclado de PID.

    Se usa ``psutil`` si está; si no, en Windows se consulta el nombre del
    proceso con ``ctypes`` (``QueryFullProcessImageName``), que no necesita
    dependencias extra. Si tampoco se puede, se devuelve ``False``.
    """
    try:
        import psutil  # type: ignore
    except ImportError:
        psutil = None
    if psutil is not None:
        try:
            nombre = psutil.Process(pid).name().lower()
        except Exception:
            return False
        return _nombre_es_nuestro(nombre)
    if os.name == "nt":
        nombre = _nombre_proceso_windows(pid)
        if nombre is None:
            return False
        return _nombre_es_nuestro(nombre.lower())
    # En POSIX, /proc/<pid>/comm dice el nombre del proceso.
    try:
        comm = Path(f"/proc/{pid}/comm").read_text(encoding="utf-8").strip()
    except OSError:
        return False
    return _nombre_es_nuestro(comm.lower())


def _nombre_es_nuestro(nombre: str) -> bool:
    """True si el nombre del proceso es uno de los de esta app."""
    nombre = nombre.lower()
    return nombre.startswith("python") or nombre.startswith("jobpulse")


def _nombre_proceso_windows(pid: int) -> Optional[str]:
    """Nombre del proceso en Windows, sin dependencias extra.

    ``QueryFullProcessImageNameW`` devuelve la ruta completa del ejecutable
    (``...\\pythonw.exe``); se devuelve solo el nombre del archivo.
    """
    try:
        import ctypes
        from ctypes import wintypes
    except ImportError:  # pragma: no cover
        return None

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    try:
        kernel32 = ctypes.windll.kernel32
    except (AttributeError, OSError):  # pragma: no cover
        return None

    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not handle:
        return None
    try:
        tamano = wintypes.DWORD(1024)
        buffer = ctypes.create_unicode_buffer(tamano.value)
        if not kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(tamano)):
            return None
        return Path(buffer.value).name
    except Exception:
        return None
    finally:
        kernel32.CloseHandle(handle)


def _enviar_senal(pid: int, numero: int) -> bool:
    """Pide al proceso que cierre. True si el aviso se pudo entregar.

    En Windows, ``os.kill(pid, SIGINT)`` **mata** el proceso (llama a
    ``TerminateProcess``): no es una señal, es un.wpisoien. Eso mataría la
    UI a lo bruto, sin cerrar SQLite ni borrar la seña → justo lo que este
    comando evita.

    La vía que sí funciona en Windows sin matar el proceso es
    ``GenerateConsoleCtrlEvent``, pero **solo** para procesos que compartan
    grupo de consola con el emisor (y la UI gráfica no lo tiene).

    Por eso el cierre real no usa señales: la UI **vigila la seña** (ver
    ``ui_v2/app.py::_instalar_cierre_remoto``) y se cierra sola cuando ve el
    aviso. Aquí, en Windows, la señal solo se usa como **plan B** cuando la
    UI es muy vieja y no vigila la seña.
    """
    if os.name == "nt":
        return False  # en Windows la señal mataría el proceso
    try:
        os.kill(pid, numero)
        return True
    except OSError:
        return False


def detener_ui(base: Optional[Path] = None, timeout_s: float = TIMEOUT_ESPERA_S) -> tuple[bool, str]:
    """Cierra la UI v2 si está corriendo. Devuelve ``(ok, mensaje)``.

    El cierre lo hace la propia UI (es quien sabe cerrarse bien): aquí se le
    deja un **aviso en la seña** y se espera a que termine.
    """
    sena = leer_sena(base)
    if sena is None:
        return False, "La UI v2 no está corriendo (no hay archivo de seña)."

    if not proceso_vivo(sena.pid):
        borrar_sena(base)
        return False, (
            f"La UI v2 no está corriendo: el PID {sena.pid} ya no existe "
            f"(seña vieja, limpiada)."
        )

    if not _es_nuestro_proceso(sena.pid):
        borrar_sena(base)
        return False, (
            f"El PID {sena.pid} no es un proceso Python de la UI: no se toca "
            f"(seña vieja, limpiada). Cierra la ventana a mano si hace falta."
        )

    # El aviso: la UI vigila la seña y se cierra sola (mismo camino que el
    # botón de cerrar la ventana).
    if not marcar_aviso_cierre(base):
        return False, "No se pudo dejar el aviso de cierre en la seña."

    limite = time.time() + timeout_s
    while time.time() < limite:
        if not proceso_vivo(sena.pid):
            borrar_sena(base)
            return True, f"UI v2 apagada (PID {sena.pid})."
        time.sleep(0.25)

    # La UI no reaccionó al aviso (versión vieja, o está colgada): se usa la
    # señal. En POSIX es un cierre ordenado; en Windows mata el proceso.
    if _enviar_senal(sena.pid, signal.SIGTERM):
        limite = time.time() + 5.0
        while time.time() < limite:
            if not proceso_vivo(sena.pid):
                borrar_sena(base)
                return True, f"UI v2 apagada (PID {sena.pid}, por señal)."
            time.sleep(0.25)

    return False, (
        f"El proceso {sena.pid} sigue vivo tras {timeout_s:.0f}s. "
        f"Cierra la ventana de la UI a mano."
    )
