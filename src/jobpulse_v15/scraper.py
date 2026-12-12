# -*- coding: utf-8 -*-
"""Barrido de scraping reutilizable (SIN Tk): lo usan la UI v2 y los scripts.

Es la pieza de dominio que permite **lanzar un barrido desde la interfaz**:

- resuelve el fetcher de cada plataforma (import perezoso: importar los 14
  adaptadores al arrancar la UI es lento y no hace falta);
- respeta ``source_sites.enabled`` (lo mismo que pausó la pestaña
  Configuración: una fuente pausada no entra en la corrida);
- respeta ``site_config["pages"]`` y las ofertas descartadas a mano
  (``user_job_state.skip_automatic``);
- abre Brave **solo si hace falta** y lo cierra **solo si esta corrida lo
  abrió** (O7.2): el Brave del usuario nunca se toca;
- registra cada corrida en ``source_runs`` vía ``IngestionService``.

REGLA: el llamador debe estar FUERA de un event loop (``fetch_and_import``
usa ``asyncio.run``). Desde la UI se ejecuta en un hilo.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import time
from typing import Any, Callable, Iterable, Sequence

# platform_id -> "módulo:Clase" (import perezoso).
FETCHERS: dict[str, str] = {
    "ane": "jobpulse_v15.ane:AneFetcher",
    "ashby": "jobpulse_v15.ashby:AshbyFetcher",
    "cinde": "jobpulse_v15.cinde:CindeFetcher",
    "elempleo": "jobpulse_v15.elempleo:ElempleoFetcher",
    "greenhouse": "jobpulse_v15.greenhouse:GreenhouseFetcher",
    "harvie": "jobpulse_v15.harvie:HarvieFetcher",
    "indeed": "jobpulse_v15.indeed:IndeedFetcher",
    "lever": "jobpulse_v15.lever:LeverFetcher",
    "linkedin": "jobpulse_v15.linkedin:LinkedInFetcher",
    "procomer": "jobpulse_v15.procomer:ProcomerFetcher",
    "recruitee": "jobpulse_v15.recruitee:RecruiteeFetcher",
    "successfactors": "jobpulse_v15.successfactors:SuccessFactorsFetcher",
    "workable": "jobpulse_v15.workable:WorkableFetcher",
    "workday": "jobpulse_v15.workday:WorkdayFetcher",
}

# Estados posibles de un sitio dentro del barrido.
ESTADO_OK = "ok"
ESTADO_ERROR = "error"
ESTADO_PAUSADO = "pausado"
ESTADO_SIN_FETCHER = "sin_fetcher"
ESTADO_NO_EXISTE = "no_existe"
ESTADO_CANCELADO = "cancelado"
# O13 · Ola 3.3: el sitio pide iniciar sesion (NO esta roto).
ESTADO_REQUIERE_LOGIN = "requiere_login"
# 2026-12-11: el limitador de la plataforma castigo la IP (429 repetidos). El
# sitio se APLAZA al final del barrido (se prueba otra plataforma mientras
# tanto) y, si al retomarlo sigue castigado, se OMITE sin golpearlo mas.
ESTADO_APLAZADO_429 = "aplazado_429"
ESTADO_OMITIDO_429 = "omitido_429"

# Numero de errores 429 SEGUIDOS de una plataforma que dispara el
# cortacircuitos. Medido 2026-12-11: sin el, un barrido de Workday se paso ~50
# min esperando reintentos de 6 tenants castigados. 0 desactiva el corte.
CORTACIRCUITOS_429 = 3

# Segundos de espera entre dos sitios SEGUIDOS de la misma plataforma.
# Medido 2026-12-01: un barrido de 129 sitios encadena los tenants de Workday y
# 35 de 49 acababan en 429. La pausa reparte esas peticiones; cada fetcher
# ademas honra `Retry-After` (Workday) y su propio `request_delay`.
PAUSA_MISMA_PLATAFORMA = 15.0


@dataclass(frozen=True)
class Progreso:
    """Evento de progreso del barrido (lo consume la UI en un hilo)."""

    indice: int
    total: int
    site_id: str
    plataforma: str
    etapa: str      # inicio | fin | error | aviso
    detalle: str = ""


@dataclass(frozen=True)
class ResultadoSitio:
    """Resultado de un sitio dentro del barrido."""

    site_id: str
    plataforma: str
    estado: str
    jobs_found: int = 0
    jobs_new: int = 0
    jobs_duplicate: int = 0
    jobs_skipped: int = 0
    mensaje: str = ""


@dataclass
class ResumenBarrido:
    """Resumen de la corrida completa."""

    resultados: list[ResultadoSitio] = field(default_factory=list)
    cancelado: bool = False
    # Plataformas que el cortacircuitos movio al final (2026-12-11).
    aplazadas: list[str] = field(default_factory=list)

    @property
    def jobs_found(self) -> int:
        return sum(r.jobs_found for r in self.resultados)

    @property
    def jobs_new(self) -> int:
        return sum(r.jobs_new for r in self.resultados)

    @property
    def jobs_duplicate(self) -> int:
        return sum(r.jobs_duplicate for r in self.resultados)

    @property
    def jobs_skipped(self) -> int:
        return sum(r.jobs_skipped for r in self.resultados)

    @property
    def errores(self) -> int:
        return sum(1 for r in self.resultados if r.estado == ESTADO_ERROR)

    @property
    def sitios_ok(self) -> int:
        return sum(1 for r in self.resultados if r.estado == ESTADO_OK)

    @property
    def omitidos_429(self) -> int:
        """Sitios que no se ejecutaron porque la IP seguia castigada."""
        return sum(
            1 for r in self.resultados if r.estado == ESTADO_OMITIDO_429
        )


def instanciar_fetcher(platform_id: str) -> Any | None:
    """Instancia el fetcher de la plataforma; None si no hay adaptador."""
    referencia = FETCHERS.get(platform_id)
    if not referencia:
        return None
    modulo, _, clase = referencia.partition(":")
    try:
        import importlib

        return getattr(importlib.import_module(modulo), clase)()
    except Exception:  # noqa: BLE001 - un adaptador roto no debe tumbar el barrido
        return None


def plataforma_de_sitio(site: dict[str, Any]) -> str:
    """Plataforma efectiva del sitio (``platform_id`` o ``site_config.adapter``)."""
    config = site.get("site_config") or {}
    return str(site.get("platform_id") or config.get("adapter") or "")


def ejecutar_barrido(
    site_ids: Sequence[str],
    *,
    pages: int = 2,
    port: int = 9222,
    dias: int = 30,
    database_path: str | Path | None = None,
    on_progress: Callable[[Progreso], None] | None = None,
    should_stop: Callable[[], bool] | None = None,
    pausa_entre_sitios: float = PAUSA_MISMA_PLATAFORMA,
    cortacircuitos_429: int = CORTACIRCUITOS_429,
) -> ResumenBarrido:
    """Barre los sitios indicados y devuelve el resumen de la corrida.

    - ``pages``: páginas por defecto; cada sitio usa la suya de
      ``site_config["pages"]`` si la tiene.
    - ``port``: puerto CDP para las plataformas de navegador.
    - ``on_progress``: recibe :class:`Progreso` (en el hilo del worker: la UI
      debe encolarlo, nunca tocar Tk aquí).
    - ``should_stop``: si devuelve True, el barrido termina **después** del
      sitio en curso (no se corta un fetch a medias).
    - ``pausa_entre_sitios``: segundos de espera entre dos sitios SEGUIDOS de la
      misma plataforma. Un barrido completo encadena decenas de tenants de
      Workday y dispara su 429 (medido 2026-12-01: 35 de 49 sitios); la pausa
      reparte esas peticiones. 0 lo desactiva (tests).
    - ``cortacircuitos_429``: nº de errores 429 SEGUIDOS de una plataforma que
      dispara la rotación. Como el 429 castiga la **IP** y no el tenant, seguir
      golpeando solo alarga el castigo: los sitios que faltan de esa plataforma
      se APLAZAN al final del barrido (se prueban las otras plataformas
      mientras tanto) y, si al retomarlos la IP sigue castigada, se OMITEN sin
      golpearla más. 0 lo desactiva.
    """
    from jobpulse_v15.db import Database
    from jobpulse_v15.ingestion import IngestionService
    from jobpulse_v15.repository import Repository
    from jobpulse_v15.scrape_dispatch import construir_llamada

    base = Database(database_path) if database_path else Database()
    base.initialize()
    repo = Repository(base)
    service = IngestionService(repo)

    # 1) Resolver sitios ANTES de abrir el navegador (si un sitio no existe
    #    o está pausado, no se toca nada más).
    planes: list[tuple[str, str, str]] = []
    for site_id in site_ids:
        sitio = repo.get_site(site_id)
        if sitio is None:
            planes.append((site_id, "", ESTADO_NO_EXISTE))
            continue
        plataforma = plataforma_de_sitio(sitio)
        if not sitio.get("enabled"):
            planes.append((site_id, plataforma, ESTADO_PAUSADO))
            continue
        planes.append((site_id, plataforma, ""))

    resumen = ResumenBarrido()
    total = len(planes)

    # 2) Brave: solo si algún sitio elegido lo necesita (O7.2).
    manager = None
    necesita = any(
        plataforma in {"ane", "indeed", "linkedin", "elempleo"}
        for _sid, plataforma, estado in planes if not estado
    )
    if necesita:
        from jobpulse_v15.browser_manager import asegurar_brave, cdp_vivo
        if cdp_vivo(port):
            _avanzar(on_progress, Progreso(0, total, "", "", "aviso",
                                           f"Brave CDP ya vivo en {port}"))
        else:
            manager = asegurar_brave(port)
            _avanzar(on_progress, Progreso(0, total, "", "", "aviso",
                                           f"Brave abierto por la UI (CDP {port})"))

    try:
        plataforma_previa = ""
        pendientes = list(planes)
        aplazadas: set[str] = set()
        abandonadas: set[str] = set()
        fallos_429: dict[str, int] = {}
        indice = 0
        posicion = 0
        while posicion < len(pendientes):
            site_id, plataforma, estado = pendientes[posicion]
            posicion += 1
            indice += 1
            if should_stop is not None and should_stop():
                resumen.cancelado = True
                break
            if estado:
                resumen.resultados.append(
                    ResultadoSitio(site_id, plataforma, estado,
                                   mensaje=_mensaje_estado(estado)))
                _avanzar(on_progress, Progreso(indice, total, site_id,
                                               plataforma, "fin",
                                               _mensaje_estado(estado)))
                continue

            if plataforma in abandonadas:
                # Ya se aplazo una vez y al retomarla seguia castigada: no se
                # golpea la IP otra vez (cada golpe alarga el castigo).
                mensaje = (
                    "No se ejecuto: la IP sigue castigada con 429 en "
                    f"{plataforma}; reintentar mas tarde."
                )
                resumen.resultados.append(ResultadoSitio(
                    site_id, plataforma, ESTADO_OMITIDO_429, mensaje=mensaje))
                _avanzar(on_progress, Progreso(indice, total, site_id,
                                               plataforma, "aviso", mensaje))
                continue

            # Pausa entre sitios de la MISMA plataforma: un barrido completo
            # encadena decenas de tenants de Workday y dispara su 429.
            if (
                pausa_entre_sitios > 0
                and plataforma == plataforma_previa
            ):
                time.sleep(pausa_entre_sitios)
            plataforma_previa = plataforma

            sitio = repo.get_site(site_id) or {}
            fetcher = instanciar_fetcher(plataforma)
            if fetcher is None:
                resumen.resultados.append(ResultadoSitio(
                    site_id, plataforma, ESTADO_SIN_FETCHER,
                    mensaje="No hay adaptador para esta plataforma."))
                _avanzar(on_progress, Progreso(indice, total, site_id,
                                               plataforma, "error",
                                               "Sin adaptador para la plataforma"))
                continue

            config = sitio.get("site_config") or {}
            paginas = int(config.get("pages", pages) or pages)
            omitidos = repo.list_skipped_source_job_ids(site_id)
            llamada = construir_llamada(
                plataforma, fetcher, sitio, pages=paginas, port=port,
                dias=dias, skip_source_job_ids=omitidos,
            )
            _avanzar(on_progress, Progreso(indice, total, site_id, plataforma,
                                           "inicio", f"{paginas} pág."))
            resultado: ResultadoSitio
            try:
                crudo = service.fetch_and_import(
                    site_id, llamada, run_kind=plataforma)
            except Exception as exc:  # noqa: BLE001 - un sitio no tumba la corrida
                resultado = ResultadoSitio(
                    site_id, plataforma, ESTADO_ERROR,
                    mensaje=f"{type(exc).__name__}: {exc}")
            else:
                resultado = ResultadoSitio(
                    site_id,
                    plataforma,
                    ESTADO_OK,
                    jobs_found=int(crudo.get("jobs_found", 0) or 0),
                    jobs_new=int(crudo.get("jobs_new", 0) or 0),
                    jobs_duplicate=int(crudo.get("jobs_duplicate", 0) or 0),
                    jobs_skipped=int(crudo.get("jobs_skipped", 0) or 0),
                )
                if crudo.get("requires_login"):
                    # El sitio pide sesion: no es un error ni un sitio roto.
                    resultado = ResultadoSitio(
                        site_id,
                        plataforma,
                        ESTADO_REQUIERE_LOGIN,
                        mensaje=str(crudo.get("mensaje") or
                                    "El sitio exige iniciar sesion."),
                    )
            resumen.resultados.append(resultado)
            _avanzar(on_progress, Progreso(
                indice, total, site_id, plataforma,
                "fin" if resultado.estado != ESTADO_ERROR else "error",
                f"{resultado.jobs_found} encontradas · {resultado.jobs_new} nuevas"
                if resultado.estado == ESTADO_OK
                else resultado.mensaje,
            ))

            if not cortacircuitos_429:
                continue
            # 2026-12-11: el 429 es de la IP, no del tenant. Si una plataforma
            # encadena fallos, se rota a las otras y se retoma al final.
            castigada = (
                resultado.estado == ESTADO_ERROR
                and "429" in resultado.mensaje
            )
            fallos_429[plataforma] = (
                fallos_429.get(plataforma, 0) + 1 if castigada else 0
            )
            if fallos_429.get(plataforma, 0) < cortacircuitos_429:
                continue
            restantes = [
                plan for plan in pendientes[posicion:]
                if plan[1] == plataforma
            ]
            if restantes and plataforma not in aplazadas:
                pendientes[posicion:] = (
                    [plan for plan in pendientes[posicion:]
                     if plan[1] != plataforma]
                    + restantes
                )
                aplazadas.add(plataforma)
                resumen.aplazadas.append(plataforma)
                fallos_429[plataforma] = 0
                _avanzar(on_progress, Progreso(
                    indice, total, site_id, plataforma, "aviso",
                    f"IP castigada ({cortacircuitos_429} 429 seguidos): se "
                    f"aplazan {len(restantes)} sitio(s) de {plataforma} al "
                    "final del barrido.",
                ))
            else:
                abandonadas.add(plataforma)
                _avanzar(on_progress, Progreso(
                    indice, total, site_id, plataforma, "aviso",
                    f"IP sigue castigada en {plataforma}: los sitios que "
                    "faltan no se golpean en esta corrida.",
                ))
    finally:
        # O7.2: solo se cierra el Brave que ESTA corrida abrió.
        if manager is not None:
            try:
                manager.stop_brave_sync()
            except Exception:  # noqa: BLE001
                pass
    return resumen


def _avanzar(on_progress: Callable[[Progreso], None] | None,
             progreso: Progreso) -> None:
    if on_progress is None:
        return
    try:
        on_progress(progreso)
    except Exception:  # noqa: BLE001 - un listener roto no corta el barrido
        pass


def _mensaje_estado(estado: str) -> str:
    return {
        ESTADO_PAUSADO: "Sitio pausado (no entra en la corrida).",
        ESTADO_NO_EXISTE: "El sitio no existe en la BD.",
        ESTADO_SIN_FETCHER: "No hay adaptador para esta plataforma.",
        ESTADO_CANCELADO: "Cancelado.",
        ESTADO_REQUIERE_LOGIN: "El sitio exige iniciar sesion.",
        ESTADO_OMITIDO_429: "No se ejecuto: la IP sigue castigada con 429.",
    }.get(estado, estado)
