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
- comprueba el CDP **antes de cada sitio de navegador** y lo reabre si murió a
  mitad del barrido; si el error de un sitio es la muerte del navegador, el
  sitio se reintenta UNA vez (2026-12-14);
- puede hacer una **pasada de recuperación** al final para los sitios que
  quedaron en ``error``, tras una espera configurable (2026-12-14);
- registra cada corrida en ``source_runs`` vía ``IngestionService``.

REGLA: el llamador debe estar FUERA de un event loop (``fetch_and_import``
usa ``asyncio.run``). Desde la UI se ejecuta en un hilo.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import os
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

# Plataformas cuyos fetchers necesitan Brave/CDP. Copia local de
# `browser_manager.PLATAFORMAS_NAVEGADOR` para NO importar Playwright al cargar
# este modulo (lo importan la UI, el pipeline y los tests). Un test comprueba
# que las dos listas no se separen.
PLATAFORMAS_NAVEGADOR = frozenset({"ane", "indeed", "linkedin", "elempleo"})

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
# 2026-12-20: rotacion de Workday. NO son errores: el sitio no se ejecuto en
# esta barrido y queda para la siguiente (ventana de repeticion o tope por
# barrido). No suman a `ResumenBarrido.errores`.
ESTADO_APLAZADO_VENTANA = "aplazado_ventana"
ESTADO_APLAZADO_TOPE = "aplazado_tope"

# Numero de errores 429 SEGUIDOS de una plataforma que dispara el
# cortacircuitos. Medido 2026-12-11: sin el, un barrido de Workday se paso ~50
# min esperando reintentos de 6 tenants castigados. 0 desactiva el corte.
CORTACIRCUITOS_429 = 3

# Segundos de espera entre dos sitios SEGUIDOS de la misma plataforma.
# Medido 2026-12-01: un barrido de 129 sitios encadena los tenants de Workday y
# 35 de 49 acababan en 429. La pausa reparte esas peticiones; cada fetcher
# ademas honra `Retry-After` (Workday) y su propio `request_delay`.
PAUSA_MISMA_PLATAFORMA = 15.0

# Pasada de recuperacion (2026-12-14): tras el barrido, los sitios que quedaron
# en error se reintentan UNA vez. `ESPERA_RECUPERACION` es la espera previa: el
# 429 castiga la IP y necesita enfriarse (el pipeline usa ~900 s;
# `JOBPULSE_RECUPERACION_ESPERA` lo configura, 0 la desactiva). En la libreria
# el valor por defecto es 0 = sin pasada (tests y CLI no esperan 15 min).
ESPERA_RECUPERACION = 0.0

# Dias durante los que el DETALLE ya bajado de un aviso se considera vigente.
# Medido 2026-12-14: de 204 detalles pedidos en el barrido del 2026-12-12, 181
# eran de avisos ya conocidos; ese volumen es lo que dispara el 429 de Workday
# (por IP). Dentro de la ventana el sitio emite una oferta minima del listado y
# la ingesta solo refresca `last_seen_at`. Se puede ajustar por sitio con
# `site_config["dias_detalle_conocido"]` (0 = pedir el detalle siempre).
DIAS_DETALLE_CONOCIDO = 7

# Tope de detalles de REFRESCO por sitio y barrido. Medido 2026-12-16: el lote
# del 2026-12-12 fueron 172 detalles en un dia (bloqueo la IP) y esos mismos 172
# vencen todos juntos el 2026-12-19; sin tope se volverian a pedir de golpe.
# Con tope 5 ese lote queda en ~97 y se disuelve en 4 barridos (97/49/18/8). Solo cuenta el
# refresco de avisos CONOCIDOS: un aviso nuevo nunca entra en el tope (no esta
# en `source_job_memory`), asi que la captura de puestos nuevos no se recorta.
# Ajuste por sitio: `site_config["max_detalles_por_barrido"]` (0 = sin tope).
MAX_DETALLES_POR_BARRIDO = 5

# ROTACION DE SITIOS WORKDAY (2026-12-20). El 429 de Workday castiga la IP y
# un barrido que encadena todos los tenants la bloquea durante DIAS: medido,
# el barrido del 2026-12-12 pidio 176 detalles en un dia y la IP siguio
# castigada el 14, el 15 y el 19 (los mismos 8-9 sitios cayeron siempre; el
# 2026-12-20 `workday-intel` volvio a pasar solo, o sea que no estaban rotos).
# Por eso un sitio que YA corrio no vuelve a correr en la ventana, y por sitio
# de Workday no se ejecuta mas de un tope por barrido: el resto queda APLAZADO
# y corre en la SESION SIGUIENTE (no se pierde, se reparte).
#   - `VENTANA_REPETICION_WORKDAY`: dias durante los que un sitio Workday que
#     ya corrio se salta. Es la cadencia ya documentada (cada 2-3 dias).
#   - `MAX_SITIOS_WORKDAY_POR_BARRIDO`: tope de sitios Workday por barrido.
#     0 = sin tope. Los elegidos son los que MENOS tiempo llevan sin correr.
#     ATENCION: 17 es un valor INICIAL conservador, NO un limite medido (aun
#     no hay ni un barrido completo limpio desde que existen los topes de
#     detalles). `ResultadoSitio.detalles_pedidos` existe justamente para
#     medirlo y ajustarlo con evidencia.
# Ajuste: `JOBPULSE_VENTANA_WORKDAY` y `JOBPULSE_MAX_SITIOS_WORKDAY`.
VENTANA_REPETICION_WORKDAY = 3
MAX_SITIOS_WORKDAY_POR_BARRIDO = 17
#: Plataforma unica a la que aplica la rotacion (unico 429 por IP medido).
PLATAFORMA_ROTACION = "workday"

# Señales (en minusculas) de que el error del fetcher fue la MUERTE del
# navegador, no un fallo del sitio. Solo entonces se reabre y se reintenta:
# reintentar un 429 o un error del tablero solo golpea mas la IP.
_SENALES_NAVEGADOR_CAIDO = (
    "econnrefused",
    "connect_over_cdp",
    "connection refused",
    "target closed",
    "browser has been closed",
    "browser closed",
    "websocket",
)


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
    # Avisos conocidos cuyo DETALLE no se volvio a pedir (Workday, 2026-12-14).
    detalles_omitidos: int = 0
    # Detalles que SISE pidieron (ofertas cuyo detalle se bajo). Solo se
    # rellena en Workday: es la magnitud que quema la IP y con la que se
    # mide el tope de la rotacion (2026-12-20).
    detalles_pedidos: int = 0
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
    def detalles_omitidos(self) -> int:
        """Avisos conocidos que se refrescaron sin volver a bajar el detalle."""
        return sum(r.detalles_omitidos for r in self.resultados)

    @property
    def detalles_pedidos(self) -> int:
        """Detalles bajados de verdad (Workday): lo que consume el 429."""
        return sum(r.detalles_pedidos for r in self.resultados)

    @property
    def aplazados(self) -> int:
        """Sitios que NO se ejecutaron en esta barrido (rotacion de Workday)."""
        return sum(
            1 for r in self.resultados
            if r.estado in (ESTADO_APLAZADO_VENTANA, ESTADO_APLAZADO_TOPE)
        )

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
    espera_recuperacion: float = ESPERA_RECUPERACION,
    dias_detalle_conocido: int = DIAS_DETALLE_CONOCIDO,
    rotacion: bool = False,
    ventana_rotacion: int | None = None,
    max_sitios_workday: int | None = None,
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
    - ``espera_recuperacion``: segundos de espera antes de la **pasada de
      recuperación** (2026-12-14). Tras ella se reintentan UNA vez los sitios
      que quedaron en ``error``; los de una plataforma que vuelve a dar 429 se
      saltan (la IP ya está castigada). 0 la desactiva (tests); el pipeline y
      la UI v2 pasan ``espera_recuperacion_configurada()`` (~900 s por
      defecto).
    - ``dias_detalle_conocido``: días durante los que el detalle ya bajado de un
      aviso se considera vigente (solo Workday). Dentro de la ventana el sitio
      emite una oferta mínima del listado y la ingesta solo refresca
      ``last_seen_at``: no se pide el detalle y el 429 por IP no se dispara.
      Cada sitio puede sobreescribirlo con
      ``site_config["dias_detalle_conocido"]`` (0 = pedir el detalle siempre).
    - ``rotacion``: aplica la **rotacion de Workday** (2026-12-20). Un sitio
      Workday que ya corrio dentro de ``ventana_rotacion`` dias se marca
      ``aplazado_ventana`` y, de los que quedan, solo pasan los primeros
      ``max_sitios_workday`` (los que MENOS tiempo llevan sin correr); el
      resto queda ``aplazado_tope``. **No son errores**: se ejecutan en la
      sesion siguiente y no se pierden. False (por defecto) respeta la
      seleccion tal cual (la UI «Ejecutar seleccionados» y los tests).
      ``ventana_rotacion``/``max_sitios_workday`` por defecto salen de
      ``JOBPULSE_VENTANA_WORKDAY`` y ``JOBPULSE_MAX_SITIOS_WORKDAY``.
    """
    from jobpulse_v15.db import Database
    from jobpulse_v15.ingestion import IngestionService
    from jobpulse_v15.repository import Repository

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

    if rotacion:
        # Rotacion de Workday (2026-12-20): marca como APLAZADO lo que ya
        # corrio en la ventana y lo que excede el tope por barrido. Se hace
        # ANTES de resolver el navegador: si no queda ningun sitio que
        # ejecutar, no se abre Brave para nada.
        planes = _aplicar_rotacion(
            repo,
            planes,
            ventana_dias=(
                ventana_rotacion
                if ventana_rotacion is not None
                else ventana_rotacion_configurada()
            ),
            max_sitios=(
                max_sitios_workday
                if max_sitios_workday is not None
                else max_sitios_workday_configurado()
            ),
        )

    resumen = ResumenBarrido()
    total = len(planes)

    # 2) Brave: bajo demanda (O7.2) y con reapertura si muere a mitad del
    #    barrido (2026-12-14).
    necesita = any(
        plataforma in PLATAFORMAS_NAVEGADOR
        for _sid, plataforma, estado in planes if not estado
    )
    brave = _BraveDeBarrido(port, on_progress, total)
    if necesita:
        brave.asegurar()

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

            if plataforma in PLATAFORMAS_NAVEGADOR:
                # 2026-12-14: el navegador puede morir a mitad del barrido. Se
                # comprueba el CDP antes de CADA sitio de navegador y se
                # reabre si murio (medido 2026-12-12 en `indeed-cr`).
                brave.asegurar(indice=indice, site_id=site_id,
                               plataforma=plataforma)

            resultado = _ejecutar_sitio(
                service=service,
                repo=repo,
                site_id=site_id,
                plataforma=plataforma,
                pages=pages,
                port=port,
                dias=dias,
                dias_detalle_conocido=dias_detalle_conocido,
                es_navegador=plataforma in PLATAFORMAS_NAVEGADOR,
                brave=brave,
                indice=indice,
                total=total,
                on_progress=on_progress,
            )
            resumen.resultados.append(resultado)
            _avanzar(on_progress, Progreso(
                indice, total, site_id, plataforma,
                "fin" if resultado.estado != ESTADO_ERROR else "error",
                _mensaje_resultado(resultado),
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

        # 3) Pasada de recuperacion (2026-12-14): el 429 castiga la IP y suele
        #    soltarse con el tiempo. Los sitios en error se reintentan UNA vez
        #    tras la espera; si la plataforma vuelve a dar 429 se abandona.
        if espera_recuperacion > 0 and not resumen.cancelado:
            en_error = [
                r for r in resumen.resultados
                if r.estado == ESTADO_ERROR and r.plataforma not in abandonadas
            ]
            if en_error:
                _avanzar(on_progress, Progreso(
                    indice, total, "", "", "aviso",
                    f"Recuperacion: {len(en_error)} sitio(s) en error; se "
                    f"espera {espera_recuperacion:.0f}s antes de reintentar."))
                if not _esperar_recuperacion(espera_recuperacion, should_stop):
                    resumen.cancelado = True
                else:
                    plataforma_recuperacion = ""
                    for anterior in en_error:
                        if should_stop is not None and should_stop():
                            resumen.cancelado = True
                            break
                        if anterior.plataforma in abandonadas:
                            continue
                        if (
                            pausa_entre_sitios > 0
                            and anterior.plataforma == plataforma_recuperacion
                        ):
                            time.sleep(pausa_entre_sitios)
                        plataforma_recuperacion = anterior.plataforma
                        if anterior.plataforma in PLATAFORMAS_NAVEGADOR:
                            brave.asegurar(
                                indice=indice, site_id=anterior.site_id,
                                plataforma=anterior.plataforma,
                                reapertura=True)
                        nuevo = _ejecutar_sitio(
                            service=service,
                            repo=repo,
                            site_id=anterior.site_id,
                            plataforma=anterior.plataforma,
                            pages=pages,
                            port=port,
                            dias=dias,
                            dias_detalle_conocido=dias_detalle_conocido,
                            es_navegador=(
                                anterior.plataforma in PLATAFORMAS_NAVEGADOR
                            ),
                            brave=brave,
                            indice=indice,
                            total=total,
                            on_progress=on_progress,
                        )
                        # Se SUSTITUYE el resultado anterior (mismo sitio, no
                        # una fila nueva del resumen).
                        for pos, previo in enumerate(resumen.resultados):
                            if previo is anterior:
                                resumen.resultados[pos] = nuevo
                                break
                        if (
                            nuevo.estado == ESTADO_ERROR
                            and "429" in nuevo.mensaje
                        ):
                            abandonadas.add(anterior.plataforma)
                            _avanzar(on_progress, Progreso(
                                indice, total, anterior.site_id,
                                anterior.plataforma, "aviso",
                                "429 en la recuperacion: la IP sigue "
                                f"castigada en {anterior.plataforma}; no se "
                                "golpea mas en esta corrida."))
                        _avanzar(on_progress, Progreso(
                            indice, total, anterior.site_id,
                            anterior.plataforma,
                            "fin" if nuevo.estado != ESTADO_ERROR else "error",
                            _mensaje_resultado(nuevo)))
    finally:
        # O7.2: solo se cierra el Brave que ESTA corrida abrió.
        brave.cerrar()
    return resumen


def espera_recuperacion_configurada() -> float:
    """Segundos de espera antes de la pasada de recuperación del barrido.

    ``JOBPULSE_RECUPERACION_ESPERA`` la configura; **0 la desactiva** y sin
    valor se usa 900 s (15 min). El 429 de Workday castiga la **IP** y suele
    soltarse en minutos: reintentar en caliente solo alarga el castigo. Se
    acota a 2 h para que un valor absurdo no deje el barrido "colgado".
    Fuente única de la configuración para el pipeline y la UI v2.
    """
    valor = os.getenv("JOBPULSE_RECUPERACION_ESPERA")
    if valor is None or not valor.strip():
        return 900.0
    try:
        espera = float(valor)
    except ValueError:
        return 900.0
    if espera <= 0:
        return 0.0
    return min(espera, 7200.0)


def _entero_env(
    nombre: str, por_defecto: int, *, minimo: int, maximo: int
) -> int:
    """Entero de entorno con default si esta vacio o no parsea."""
    valor = os.getenv(nombre)
    if valor is None or not valor.strip():
        return por_defecto
    try:
        numero = int(valor)
    except ValueError:
        return por_defecto
    return max(minimo, min(numero, maximo))


def ventana_rotacion_configurada() -> int:
    """Dias durante los que un sitio Workday ya corrido se salta (0 = off).

    ``JOBPULSE_VENTANA_WORKDAY`` la configura. Es la cadencia ya documentada
    en ``docs/SCRAPING.md`` (Workday cada 2-3 dias, nunca semanal): un sitio
    que corrio hoy no vuelve a correr manana.
    """
    return _entero_env(
        "JOBPULSE_VENTANA_WORKDAY", VENTANA_REPETICION_WORKDAY,
        minimo=0, maximo=90,
    )


def max_sitios_workday_configurado() -> int:
    """Tope de sitios Workday por barrido (0 = sin tope).

    ``JOBPULSE_MAX_SITIOS_WORKDAY`` lo configura. El default **17 es
    inicial y conservador**, no un limite medido: sirve para partir los 51
    tenants en ~3 sesiones sin quemar la IP mientras se mide de verdad con
    ``ResultadoSitio.detalles_pedidos``.
    """
    return _entero_env(
        "JOBPULSE_MAX_SITIOS_WORKDAY", MAX_SITIOS_WORKDAY_POR_BARRIDO,
        minimo=0, maximo=1000,
    )


def _fecha_ultima_ejecucion(repo: Any, site_id: str) -> Any:
    """Ultima corrida del sitio como ``datetime`` naive en **UTC** (o None)."""
    from datetime import datetime

    try:
        ultima = repo.ultima_ejecucion_sitio(site_id)
    except Exception:  # noqa: BLE001 - una fuente rota no tumba la rotacion
        return None
    if not ultima:
        return None
    crudo = str(ultima.get("cuando") or "").strip()
    if not crudo:
        return None
    for formato in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M:%S.%f"):
        try:
            return datetime.strptime(crudo, formato)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(crudo)
    except ValueError:
        return None


def _aplicar_rotacion(
    repo: Any,
    planes: list[tuple[str, str, str]],
    *,
    ventana_dias: int,
    max_sitios: int,
) -> list[tuple[str, str, str]]:
    """Marca como APLAZADO lo que no debe correr en ESTE barrido (Workday).

    - **Ventana**: un sitio que ya corrio hace menos de ``ventana_dias`` dias
      se marca ``ESTADO_APLAZADO_VENTANA``.
    - **Tope**: de los que quedan, pasan solo ``max_sitios`` ordenados por lo
      mas antiguo sin correr (sin corrida = lo primero); el resto queda
      ``ESTADO_APLAZADO_TOPE``.

    Los aplazados conservan sitio y plataforma y solo cambian el ESTADO: el
    bucle del barrido ya sabe reportar cualquier estado no vacio, asi que no
    se pierden, no suman error y quedan auditables en ``pipeline_etapa``.
    Solo toca ``PLATAFORMA_ROTACION``: es la unica plataforma con 429 por IP
    medido. Las demas se devuelven tal cual y en su orden original.
    """
    from datetime import datetime, timedelta, timezone

    if ventana_dias <= 0 and max_sitios <= 0:
        return planes

    # SQLite usa CURRENT_TIMESTAMP (UTC); comparar en UTC para no mezclar
    # husos (en CR la diferencia son 6 h de desfase en la ventana).
    ahora = datetime.now(timezone.utc).replace(tzinfo=None)
    limite = ahora - timedelta(days=max(ventana_dias, 0))
    salida = list(planes)
    candidatos: list[tuple[int, Any]] = []

    for indice, (site_id, plataforma, estado) in enumerate(salida):
        if estado or plataforma != PLATAFORMA_ROTACION:
            continue
        ultima = _fecha_ultima_ejecucion(repo, site_id)
        if ventana_dias > 0 and ultima is not None and ultima >= limite:
            salida[indice] = (site_id, plataforma, ESTADO_APLAZADO_VENTANA)
            continue
        candidatos.append((indice, ultima))

    if max_sitios > 0 and len(candidatos) > max_sitios:
        orden = sorted(
            candidatos,
            key=lambda par: (par[1] is not None, par[1] or ahora),
        )
        fuera = {indice for indice, _ in orden[max_sitios:]}
        for indice, _ in candidatos:
            if indice in fuera:
                site_id, plataforma, _ = salida[indice]
                salida[indice] = (site_id, plataforma, ESTADO_APLAZADO_TOPE)
    return salida


def detalles_conocidos_workday(
    repo: Any,
    site_id: str,
    *,
    dias: int = DIAS_DETALLE_CONOCIDO,
    tope_sitio: int | None = None,
) -> set[str]:
    """Identidades de origen cuyo detalle NO se vuelve a pedir en este barrido.

    La ventana sale de ``site_config["dias_detalle_conocido"]`` del sitio o de
    ``dias``. **0 (o negativo) desactiva la omisión**: se pide el detalle de
    todos (útil para una revisión manual a fondo). Fuente única de la regla
    para el barrido y para el CLI ``scrape workday``.

    **Tope de refresco (2026-12-16):** además de la ventana, se refrescan como
    máximo ``tope_sitio`` detalles por sitio y barrido (por defecto
    ``site_config["max_detalles_por_barrido"]`` o ``MAX_DETALLES_POR_BARRIDO``;
    ``0`` = sin tope). De los avisos **vencidos** se piden los ``tope_sitio``
    más VIEJOS y el resto se emite como oferta mínima: queda pendiente para el
    siguiente barrido, sin pisar el texto guardado. Así un lote sincronizado
    (172 detalles el 2026-12-12, todos vencen el 2026-12-19) se disuelve en
    varios barridos en vez de volver a bloquear la IP. Los avisos **nuevos**
    no entran en el tope: no están en ``source_job_memory``.
    """
    sitio = repo.get_site(site_id) or {}
    config = sitio.get("site_config") or {}
    ventana = config.get("dias_detalle_conocido", dias)
    try:
        ventana = int(ventana)
    except (TypeError, ValueError):
        ventana = dias
    if ventana <= 0:
        return set()
    frescos = repo.list_source_job_ids_con_detalle_reciente(
        site_id, dias=ventana)
    if tope_sitio is None:
        tope_sitio = config.get(
            "max_detalles_por_barrido", MAX_DETALLES_POR_BARRIDO)
    try:
        tope_sitio = int(tope_sitio)
    except (TypeError, ValueError):
        tope_sitio = MAX_DETALLES_POR_BARRIDO
    if tope_sitio <= 0:
        return frescos
    vencidos = repo.list_source_job_ids_vencidos(site_id, dias=ventana)
    if len(vencidos) <= tope_sitio:
        return frescos
    # Los `tope_sitio` vencidos más viejos se refrescan (no entran en el set);
    # el resto se emite mínimo y seguirá vencido hasta el próximo barrido.
    return frescos | set(vencidos[tope_sitio:])


def _detalles_pedidos(plataforma: str, crudo: Any) -> int:
    """Ofertas cuyo DETALLE se bajo de verdad en este sitio (solo Workday).

    Es la magnitud que quema la IP de Workday (2026-12-20). La ingesta
    devuelve ``jobs_found = len(ofertas) + jobs_skipped`` (los descartados a
    mano cuentan como encontrados) y ``detalles_omitidos`` son las ofertas
    emitidas en modo minimo por la ventana/tope, asi que las peticiones
    reales son la resta de los tres. En las demas plataformas no aplica y
    queda 0 (no hay una ventana de detalle equivalente que medir).
    """
    if plataforma != PLATAFORMA_ROTACION:
        return 0
    try:
        encontradas = int(crudo.get("jobs_found", 0) or 0)
        descartadas = int(crudo.get("jobs_skipped", 0) or 0)
        omitidas = int(crudo.get("detalles_omitidos", 0) or 0)
    except (TypeError, ValueError, AttributeError):
        return 0
    return max(encontradas - descartadas - omitidas, 0)


def _ejecutar_sitio(
    *,
    service: Any,
    repo: Any,
    site_id: str,
    plataforma: str,
    pages: int,
    port: int,
    dias: int,
    dias_detalle_conocido: int,
    es_navegador: bool,
    brave: "_BraveDeBarrido",
    indice: int,
    total: int,
    on_progress: Callable[[Progreso], None] | None,
) -> ResultadoSitio:
    """Ejecuta UN sitio (fetch + ingesta) y devuelve su resultado.

    Si el error es la MUERTE del navegador (no un fallo del sitio ni un 429),
    reabre Brave y reintenta UNA vez con un fetcher NUEVO: el que falló pudo
    quedar con la página/contexto muerto encima. La ingesta del primer intento
    queda como una corrida fallida más del sitio (auditable).
    """
    from jobpulse_v15.scrape_dispatch import construir_llamada

    sitio = repo.get_site(site_id) or {}
    fetcher = instanciar_fetcher(plataforma)
    if fetcher is None:
        _avanzar(on_progress, Progreso(indice, total, site_id, plataforma,
                                       "error",
                                       "Sin adaptador para la plataforma"))
        return ResultadoSitio(
            site_id, plataforma, ESTADO_SIN_FETCHER,
            mensaje="No hay adaptador para esta plataforma.")

    config = sitio.get("site_config") or {}
    paginas = int(config.get("pages", pages) or pages)
    omitidos = repo.list_skipped_source_job_ids(site_id)
    detalles: set[str] | None = None
    if plataforma == "workday":
        # Avisos ya conocidos: no se vuelve a pedir su detalle hasta que pase
        # la ventana (el 429 de Workday es por IP y los detalles repetidos
        # eran el 90 % del trafico medido el 2026-12-14).
        detalles = detalles_conocidos_workday(
            repo, site_id, dias=dias_detalle_conocido)
    llamada = construir_llamada(
        plataforma, fetcher, sitio, pages=paginas, port=port,
        dias=dias, skip_source_job_ids=omitidos,
        detalles_omitidos=detalles,
    )
    _avanzar(on_progress, Progreso(indice, total, site_id, plataforma,
                                   "inicio", f"{paginas} pág."))
    try:
        crudo = service.fetch_and_import(site_id, llamada, run_kind=plataforma)
    except Exception as exc:  # noqa: BLE001 - un sitio no tumba la corrida
        if not es_navegador or not _parece_muerte_navegador(str(exc)):
            return ResultadoSitio(
                site_id, plataforma, ESTADO_ERROR,
                mensaje=f"{type(exc).__name__}: {exc}")
        _avanzar(on_progress, Progreso(
            indice, total, site_id, plataforma, "aviso",
            "El navegador murio durante el sitio: se reabre y se reintenta "
            "una vez."))
        brave.asegurar(indice=indice, site_id=site_id,
                       plataforma=plataforma, reapertura=True)
        fetcher = instanciar_fetcher(plataforma) or fetcher
        llamada = construir_llamada(
            plataforma, fetcher, sitio, pages=paginas, port=port,
            dias=dias, skip_source_job_ids=omitidos,
            detalles_omitidos=detalles,
        )
        _avanzar(on_progress, Progreso(indice, total, site_id, plataforma,
                                       "inicio",
                                       f"reintento · {paginas} pág."))
        try:
            crudo = service.fetch_and_import(
                site_id, llamada, run_kind=plataforma)
        except Exception as exc_reintento:  # noqa: BLE001
            return ResultadoSitio(
                site_id, plataforma, ESTADO_ERROR,
                mensaje=f"{type(exc_reintento).__name__}: {exc_reintento}")

    resultado = ResultadoSitio(
        site_id,
        plataforma,
        ESTADO_OK,
        jobs_found=int(crudo.get("jobs_found", 0) or 0),
        jobs_new=int(crudo.get("jobs_new", 0) or 0),
        jobs_duplicate=int(crudo.get("jobs_duplicate", 0) or 0),
        jobs_skipped=int(crudo.get("jobs_skipped", 0) or 0),
        detalles_omitidos=int(crudo.get("detalles_omitidos", 0) or 0),
        detalles_pedidos=_detalles_pedidos(plataforma, crudo),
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
    return resultado


class _BraveDeBarrido:
    """Brave de la corrida: abre bajo demanda y cierra SOLO lo que abrió.

    Antes se abría una vez por barrido; si el navegador moría a mitad (medido
    2026-12-12: ``indeed-cr`` falló con ``connect_over_cdp: ECONNREFUSED``),
    todos los sitios de navegador que venían después fallaban. Ahora se
    comprueba ``cdp_vivo`` antes de cada sitio de navegador y se reabre si
    murió. Un navegador que ya estaba arriba (el del usuario o del launcher)
    no se toca ni se cierra (O7.2).
    """

    def __init__(
        self,
        port: int,
        on_progress: Callable[[Progreso], None] | None,
        total: int,
    ) -> None:
        self.port = int(port)
        self.manager: Any = None
        self._on_progress = on_progress
        self._total = total
        self._primera = True

    def asegurar(
        self,
        *,
        indice: int = 0,
        site_id: str = "",
        plataforma: str = "",
        reapertura: bool = False,
    ) -> None:
        """Garantiza CDP vivo; lo abre (o reabre) si no lo está."""
        from jobpulse_v15.browser_manager import asegurar_brave, cdp_vivo

        if cdp_vivo(self.port):
            if self._primera:
                _avanzar(self._on_progress, Progreso(
                    indice, self._total, "", "", "aviso",
                    f"Brave CDP ya vivo en {self.port}"))
            self._primera = False
            return
        # El manager anterior, si lo había, apunta a un proceso muerto: no hay
        # nada que cerrar de él.
        self.manager = asegurar_brave(self.port)
        mensaje = (
            "Brave reabierto tras la caida del navegador"
            if reapertura else
            f"Brave abierto por el barrido (CDP {self.port})"
        )
        _avanzar(self._on_progress, Progreso(
            indice, self._total, site_id, plataforma, "aviso", mensaje))
        self._primera = False

    def cerrar(self) -> None:
        """Cierra el Brave que ESTA corrida abrió (nunca uno ajeno)."""
        if self.manager is None:
            return
        try:
            self.manager.stop_brave_sync()
        except Exception:  # noqa: BLE001
            pass
        self.manager = None


def _parece_muerte_navegador(mensaje: str) -> bool:
    """True si el error del fetcher huele a navegador caído, no a sitio roto."""
    texto = (mensaje or "").casefold()
    return any(senal in texto for senal in _SENALES_NAVEGADOR_CAIDO)


def _esperar_recuperacion(
    segundos: float,
    should_stop: Callable[[], bool] | None,
    *,
    tramo: float = 5.0,
) -> bool:
    """Espera la recuperación en tramos cortos para poder cancelar.

    Devuelve ``False`` si ``should_stop`` pidió parar durante la espera (el
    barrido queda cancelado y NO se hace la pasada de recuperación).
    """
    restante = float(segundos)
    while restante > 0:
        if should_stop is not None and should_stop():
            return False
        pausa = min(tramo, restante)
        time.sleep(pausa)
        restante -= pausa
    return True


def _mensaje_resultado(resultado: ResultadoSitio) -> str:
    if resultado.estado != ESTADO_OK:
        return resultado.mensaje
    mensaje = (f"{resultado.jobs_found} encontradas · "
               f"{resultado.jobs_new} nuevas")
    if resultado.detalles_omitidos:
        mensaje += f" · {resultado.detalles_omitidos} detalles omitidos"
    if resultado.detalles_pedidos:
        mensaje += f" · {resultado.detalles_pedidos} detalles pedidos"
    return mensaje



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
        ESTADO_APLAZADO_VENTANA: (
            "Ya corrio dentro de la ventana de repeticion: entra en la "
            "siguiente sesion."),
        ESTADO_APLAZADO_TOPE: (
            "Supera el tope de sitios Workday por barrido: queda para la "
            "siguiente sesion."),
    }.get(estado, estado)
