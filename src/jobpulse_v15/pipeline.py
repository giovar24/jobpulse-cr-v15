# -*- coding: utf-8 -*-
"""Orquestador ÚNICO del pipeline (O12 · Ola 2.1).

Una sola implementación de cada etapa, para que CLI, UI clásica (solo los
pasos que ya delega), UI v2 y los scripts de la raíz den **el mismo estado** de
la base. Mismo patrón que ya resolvió la triplicación de `analysis_flow`:

| Etapa | Implementación única | Qué hace |
|---|---|---|
| `scrape` | `scraper.ejecutar_barrido` | barrido de los sitios (Brave bajo demanda) |
| `analisis` | `analysis_flow.extract_job_analysis` | análisis por reglas de los pendientes |
| `ia` | `ia_enrichment.pase_completo` | enriquecimiento IA (servidor bajo demanda) |
| `reanalisis` | `analysis_flow.reananalizar_con_campos_fuente` | integra `skills`/`languages` al análisis |
| `backfill` | `repository.backfill_requirements_canonico` | rellena `codigo_canonico` NULL (idempotente) |
| `paso5` | `matching.ejecutar_paso5` | corrida NUEVA de `job_match` |
| `via` | `via_alternativa.clasificar_vias` | la IA clasifica la vía alternativa de los casos educativos abiertos y, si hay vía, corre otra corrida del Paso 5 |
| `evidencia` | `jobpulse_v15.evidencia` | genera y verifica el documento |

Reglas del proyecto que este módulo **no** cambia:

* el Paso 5 es siempre una **corrida nueva** (`corrida_id` nuevo; las previas
  `valida=0`), nunca un UPDATE;
* `IA_MAX_VACANTES` y demás límites son opt-in: sin valor no hay tope;
* la etapa `ia` con proveedor externo **no arranca** nada local, y la
  confirmación de privacidad la hace el CALLER (UI) antes de invocar;
* ninguna etapa borra ni funde datos.

Métricas por etapa (Ola 4.3): este módulo es el ÚNICO punto donde se
cronometran las etapas. Cada una deja una fila en `pipeline_etapa`
(migración 024) con su duración, avisos, requisitos y errores, para poder
auditar POR QUÉ una corrida "dio menos". La instrumentación es **puramente
aditiva**: si falla, la corrida sigue (una métrica nunca rompe un pipeline).
"""
from __future__ import annotations

import sqlite3
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from jobpulse_v15 import pipeline_metricas

#: Todas las etapas, en el ORDEN en que se ejecutan. La lista vive en
#: `pipeline_metricas` (única fuente): este módulo la recorre y la
#: instrumenta.
ETAPAS: tuple[str, ...] = pipeline_metricas.ETAPAS

#: Lo que corre un "Procesar" normal: sobre los avisos que ya están en la BD.
#: `scrape` necesita sitios y `backfill` recorre todos los requisitos, así que
#: se piden EXPLÍCITAMENTE.
ETAPAS_POR_DEFECTO: tuple[str, ...] = (
    "analisis",
    "ia",
    "reanalisis",
    "paso5",
    "via",
    "evidencia",
)

#: Las que se pueden pedir sin argumentos extra.
ETAPAS_QUE_NECESITAN_ARGUMENTOS: dict[str, str] = {
    "scrape": "requiere `sites` (ids de sitio a barrer)",
}


def _noop(_texto: str) -> None:
    return None


def ejecutar(
    repository,
    *,
    etapas: Sequence[str] | None = None,
    progreso: Callable[[str], None] | None = None,
    evaluar_todo: bool = False,
    sites: Sequence[str] | None = None,
    pages: int = 2,
    port: int | None = None,
    max_vacantes: int | None = None,
    limite_analisis: int = 10000,
    db_path: str | Path | None = None,
    docs_dir: str | Path | None = None,
    salida_evidencia: str | Path | None = None,
    should_stop: Callable[[], bool] | None = None,
    confirmar_externo: bool = False,
) -> dict[str, Any]:
    """Ejecuta las etapas pedidas y devuelve el resumen de cada una.

    ``etapas=None`` usa :data:`ETAPAS_POR_DEFECTO`. Un nombre desconocido es
    ``ValueError`` (nunca se ignora en silencio).

    Devuelve::

        {"ok": bool, "corrida": str | None, "corrida_pipeline": str,
         "detenido": bool,
         "etapas": {"analisis": {...}, "ia": {...}, ...},
         "errores": [str, ...]}

    Si una etapa lanza una excepción, se registra, se marca ``ok=False`` y se
    **detienen** las siguientes (no tiene sentido evaluar sobre un análisis que
    reventó). Un resultado de etapa con ``ok=False`` (p. ej. IA "atascada") NO
    aborta: el Paso 5 se corre igual, para que el usuario vea el estado real.

    ``corrida`` es el ``corrida_id`` del Paso 5 (el de `job_match`).
    ``corrida_pipeline`` es el id de ESTA ejecución del pipeline
    (`pipe_<timestamp>`): agrupa las filas de `pipeline_etapa` (Ola 4.3).
    """
    log = progreso or _noop
    pedidas = tuple(etapas) if etapas is not None else ETAPAS_POR_DEFECTO
    desconocidas = [e for e in pedidas if e not in ETAPAS]
    if desconocidas:
        raise ValueError(
            "Etapa(s) desconocida(s): %s (válidas: %s)"
            % (", ".join(desconocidas), ", ".join(ETAPAS))
        )
    ruta_db = Path(db_path) if db_path else Path(repository.database.path)
    resultados: dict[str, dict[str, Any]] = {}
    errores: list[str] = []
    corrida: str | None = None
    detenido = False

    # ── Métricas por etapa (Ola 4.3) ──────────────────────────────
    # El esquema se migra al abrir la base (convención del proyecto): la
    # migración 024 crea `pipeline_etapa`. Si algo falla, la corrida sigue.
    base_metricas = repository.database
    if Path(base_metricas.path) != ruta_db:
        base_metricas = pipeline_metricas.base_de(ruta_db)
    try:
        pipeline_metricas.asegurar_esquema(base_metricas, log)
    except Exception as exc:  # noqa: BLE001 - la métrica no rompe la corrida
        log("[métricas] No se pudo preparar el esquema de métricas: %s" % exc)
    corrida_pipeline = pipeline_metricas.nuevo_corrida_id(base_metricas)

    for nombre in ETAPAS:
        if nombre not in pedidas:
            continue
        if should_stop is not None and should_stop():
            detenido = True
            log("— Pipeline detenido antes de la etapa %s." % nombre)
            break
        log("=== %s ===" % nombre.upper())
        iniciado_en = datetime.now()
        reloj = time.perf_counter()
        try:
            resultado = _EJECUTORAS[nombre](
                repository,
                log,
                evaluar_todo=evaluar_todo,
                sites=sites,
                pages=pages,
                port=port,
                max_vacantes=max_vacantes,
                limite_analisis=limite_analisis,
                db_path=ruta_db,
                docs_dir=docs_dir,
                salida_evidencia=salida_evidencia,
                should_stop=should_stop,
                confirmar_externo=confirmar_externo,
            )
        except Exception as exc:  # noqa: BLE001 - se reporta, no se traga
            resultado = {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc)}
            errores.append("%s: %s" % (nombre, resultado["error"]))
        duracion_ms = int((time.perf_counter() - reloj) * 1000)
        terminado_en = datetime.now()
        resultado.setdefault("ok", True)
        resultados[nombre] = resultado
        if resultado.get("corrida"):
            corrida = str(resultado["corrida"])
        _registrar_metrica(
            base_metricas,
            corrida_pipeline,
            nombre,
            resultado,
            duracion_ms,
            iniciado_en,
            terminado_en,
            log,
        )
        if "error" in resultado:
            log("✗ %s: %s" % (nombre, resultado["error"]))
            break

    ok = not errores and all(r.get("ok", True) for r in resultados.values())
    return {
        "ok": ok,
        "corrida": corrida,
        "corrida_pipeline": corrida_pipeline,
        "detenido": detenido,
        "etapas": resultados,
        "errores": errores,
    }


def _registrar_metrica(
    base,
    corrida_pipeline: str,
    nombre: str,
    resultado: Mapping[str, Any],
    duracion_ms: int,
    iniciado_en: datetime,
    terminado_en: datetime,
    log: Callable[[str], None],
) -> None:
    """Guarda la métrica de UNA etapa (Ola 4.3).

    Puramente aditiva: si la escritura falla (BD bloqueada, tabla que no
    existe, ...) se avisa en el log y la corrida CONTINÚA. Una métrica
    nunca puede romper un pipeline.
    """
    try:
        pipeline_metricas.registrar_etapa(
            base,
            corrida_id=corrida_pipeline,
            etapa=nombre,
            ok=bool(resultado.get("ok", True)),
            duracion_ms=duracion_ms,
            resultado=resultado,
            iniciado_en=iniciado_en,
            terminado_en=terminado_en,
            error=resultado.get("error"),
        )
    except Exception as exc:  # noqa: BLE001 - la métrica no rompe la corrida
        log("[métricas] No se pudo registrar la etapa %s: %s" % (nombre, exc))


# ---------------------------------------------------------------------------
# Etapas
# ---------------------------------------------------------------------------
def _etapa_scrape(
    repository,
    log,
    *,
    sites,
    pages,
    port,
    db_path,
    should_stop,
    **_ignorados,
) -> dict[str, Any]:
    """Barrido de los sitios pedidos (sin sitios no hay nada que hacer)."""
    if not sites:
        return {"ok": False, "motivo": ETAPAS_QUE_NECESITAN_ARGUMENTOS["scrape"]}
    from jobpulse_v15 import scraper
    from jobpulse_v15.browser_manager import puerto_cdp_configurado

    def _evento(evento: scraper.Progreso) -> None:
        icono = {"inicio": "→", "fin": "✓", "error": "✗", "aviso": "·"}.get(
            evento.etapa, "·"
        )
        log(
            "%s [%d/%d] %s · %s %s"
            % (
                icono,
                evento.indice,
                evento.total,
                evento.plataforma,
                evento.site_id,
                evento.detalle,
            ).rstrip()
        )

    resumen = scraper.ejecutar_barrido(
        list(sites),
        pages=pages,
        port=port or puerto_cdp_configurado(),
        database_path=db_path,
        on_progress=_evento,
        should_stop=should_stop,
        espera_recuperacion=scraper.espera_recuperacion_configurada(),
        # 2026-12-20: la rotacion de Workday corre en el barrido del pipeline
        # (es el camino "todos los sitios"); la seleccion explicita de la UI
        # ("Ejecutar seleccionados") no la usa.
        rotacion=True,
    )
    return {
        "ok": (
            resumen.errores == 0
            and not resumen.cancelado
            and resumen.omitidos_429 == 0
        ),
        "cancelado": resumen.cancelado,
        "sitios": len(resumen.resultados),
        "sitios_ok": resumen.sitios_ok,
        "aplazadas_429": list(resumen.aplazadas),
        "omitidos_429": resumen.omitidos_429,
        "jobs_found": resumen.jobs_found,
        "jobs_new": resumen.jobs_new,
        "jobs_duplicate": resumen.jobs_duplicate,
        "jobs_skipped": resumen.jobs_skipped,
        "detalles_omitidos": resumen.detalles_omitidos,
        "detalles_pedidos": resumen.detalles_pedidos,
        "aplazados": resumen.aplazados,
        "errores": resumen.errores,
        "por_sitio": [
            {
                "site_id": r.site_id,
                "plataforma": r.plataforma,
                "estado": r.estado,
                "jobs_found": r.jobs_found,
                "jobs_new": r.jobs_new,
                "detalles_omitidos": r.detalles_omitidos,
                "detalles_pedidos": r.detalles_pedidos,
                "mensaje": r.mensaje,
            }
            for r in resumen.resultados
        ],
    }


def _etapa_analisis(
    repository,
    log,
    *,
    limite_analisis,
    should_stop=None,
    **_ignorados,
) -> dict[str, Any]:
    """Análisis por reglas de los avisos que aún no tienen análisis."""
    from jobpulse_v15.analysis_flow import extract_job_analysis

    pendientes = repository.search_jobs(
        review_reason="analysis_missing", limit=limite_analisis
    )
    log("%d aviso(s) sin análisis." % len(pendientes))
    ok = fallos = 0
    requisitos_guardados = 0
    for job in pendientes:
        if should_stop is not None and should_stop():
            break
        try:
            guardado = extract_job_analysis(repository, str(job["job_id"]))
            ok += 1
            requisitos_guardados += len(guardado.get("requirements") or [])
        except (ValueError, sqlite3.Error) as exc:
            fallos += 1
            log("✗ %s: %s" % (job["job_id"], exc))
    log(
        "Reglas: %d analizados, %d con error, %d requisito(s) guardado(s)."
        % (ok, fallos, requisitos_guardados)
    )
    return {
        "ok": fallos == 0,
        "pendientes": len(pendientes),
        "analizados": ok,
        "fallos": fallos,
        "requisitos_guardados": requisitos_guardados,
    }


def _etapa_ia(
    repository,
    log,
    *,
    max_vacantes,
    db_path,
    **_ignorados,
) -> dict[str, Any]:
    """Pase IA completo (servidor bajo demanda; externo = no arranca nada).

    La CONFIRMACIÓN de privacidad la hace el caller (UI) antes de llamar: aquí
    solo se registra el aviso en el log. Sin IA configurada se OMITE sin
    romper el pipeline (el análisis por reglas ya se hizo).
    """
    import asyncio

    from jobpulse_v15 import ia_enrichment as iae
    from jobpulse_v15 import ia_estado as ie
    from jobpulse_v15.ia_servidor import asegurar_servidor

    cliente = iae.get_ia_client()
    if not cliente:
        log("IA no configurada (Configuración → IA); etapa omitida.")
        return {
            "ok": False,
            "estado": "omitido",
            "motivo": "IA no configurada (IA_PROVEEDOR/IA_BASE_URL/IA_MODEL)",
        }
    aviso = iae.aviso_privacidad(cliente)
    if aviso:
        log("⚠️ %s" % aviso)
    servidor = asegurar_servidor(on_log=log)
    try:
        antes = ie.snapshot_enriquecimiento(Path(db_path))
        respuesta = asyncio.run(
            iae.pase_completo(
                on_event=log, max_vacantes=max_vacantes, db_path=str(db_path)
            )
        )
    finally:
        if servidor is not None:
            servidor.detener()
    despues = ie.snapshot_enriquecimiento(Path(db_path))
    veredicto = ie.evaluar_ia(antes, despues, respuesta)
    log(ie.resumen_linea(veredicto))
    if not veredicto.get("ok"):
        log("⚠️ El enriquecimiento NO completó su trabajo (ver motivo).")
    return {
        "ok": bool(veredicto.get("ok")),
        "estado": veredicto.get("estado"),
        "motivo": veredicto.get("motivo"),
        "avance": veredicto.get("avance", {}),
        "stats_ia": respuesta,
    }


def _etapa_reanalisis(repository, log, *, should_stop=None, **_ignorados) -> dict[str, Any]:
    """Re-análisis de lo que quedó obsoleto.

    Dos motivos (O13 · Ola 4.1):
    * el aviso tiene `skills`/idiomas que su análisis no integró (Ola 1.1);
    * el TEXTO del aviso cambió (el scraper trajo más texto del que se
      analizó): el `text_hash` del análisis vigente ya no cuadra.
    """
    from jobpulse_v15.analysis_flow import (
        reananalizar_con_campos_fuente,
        reananalizar_texto_cambiado,
    )

    stats = reananalizar_con_campos_fuente(repository, on_progress=log)
    texto = reananalizar_texto_cambiado(repository, on_progress=log)
    log(
        "Re-análisis por texto nuevo: %d de %d aviso(s) re-analizado(s)."
        % (texto.get("reanalizados", 0), texto.get("candidatos", 0))
    )
    return dict(
        stats,
        texto_candidatos=texto.get("candidatos", 0),
        texto_reanalizados=texto.get("reanalizados", 0),
        texto_errores=texto.get("errores", 0),
        ok=stats.get("errores", 0) == 0 and texto.get("errores", 0) == 0,
    )


def _etapa_backfill(repository, log, **_ignorados) -> dict[str, Any]:
    """Rellena `codigo_canonico` NULL (idempotente, solo NULL)."""
    with repository.database.connection() as connection:
        pendientes = connection.execute(
            "SELECT COUNT(*) FROM job_requirements WHERE codigo_canonico IS NULL"
        ).fetchone()[0]
    resultado = repository.backfill_requirements_canonico()
    log(
        "Backfill canónico: %d actualizado(s) de %d sin código."
        % (resultado.get("actualizados", 0), pendientes)
    )
    return {
        "ok": True,
        "sin_codigo": pendientes,
        "actualizados": resultado.get("actualizados", 0),
        "revisados": resultado.get("revisados", 0),
        "sin_concepto": resultado.get("sin_concepto", 0),
    }


def _etapa_paso5(
    repository,
    log,
    *,
    evaluar_todo,
    db_path,
    **_ignorados,
) -> dict[str, Any]:
    """Corrida NUEVA del Paso 5 (nunca UPDATE de la anterior)."""
    from jobpulse_v15 import matching

    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    try:
        corrida, resultados = matching.ejecutar_paso5(
            connection, aplicar_filtro_areas=not evaluar_todo
        )
    finally:
        connection.close()
    por_estado = dict(Counter(r.estado for r in resultados))
    por_motivo = dict(Counter(r.motivo for r in resultados))
    requisitos_evaluados = sum(int(r.total_req or 0) for r in resultados)
    log(
        "Paso 5: corrida %s · %d evaluada(s) · %d requisito(s) evaluado(s) · %s"
        % (
            corrida,
            len(resultados),
            requisitos_evaluados,
            ", ".join("%s=%d" % (k, v) for k, v in sorted(por_estado.items())),
        )
    )
    return {
        "ok": True,
        "corrida": corrida,
        "evaluadas": len(resultados),
        "requisitos_evaluados": requisitos_evaluados,
        "por_estado": por_estado,
        "por_motivo": por_motivo,
    }


def _etapa_via(
    repository,
    log,
    *,
    db_path,
    evaluar_todo,
    confirmar_externo=False,
    **_ignorados,
) -> dict[str, Any]:
    """Clasifica la VÍA ALTERNATIVA de los casos educativos abiertos (R6).

    La IA lee el texto de los avisos que quedaron en
    `revisar_a_mano / educacion_no_confirmada` y devuelve si abren una segunda
    vía de calificar que NO sea un título universitario (experiencia,
    formación o combinación), con cita literal obligatoria. La IA **clasifica**;
    la REGLA decide, y una firma de la segunda persona siempre manda.

    Si guardó alguna clasificación CON vía, corre una **corrida NUEVA** del
    Paso 5 para que el motor la aplique (nunca se actualiza la anterior).

    Con proveedor EXTERNO el texto sale de la máquina: la confirmación la hace
    el CALLER y llega en ``confirmar_externo``. Sin confirmación la etapa se
    OMITE (no rompe el pipeline y no envía nada).
    """
    import asyncio

    from jobpulse_v15 import via_alternativa

    conexion = sqlite3.connect(str(db_path))
    conexion.row_factory = sqlite3.Row
    try:
        pendientes = via_alternativa.avisos_pendientes_via(conexion)
        fila = conexion.execute(
            "SELECT corrida_id FROM job_match WHERE valida = 1 LIMIT 1"
        ).fetchone()
    finally:
        conexion.close()

    if not pendientes:
        log("Vía alternativa: 0 caso(s) abierto(s); nada que clasificar.")
        return {
            "ok": True,
            "estado": "sin_pendientes",
            "consultados": 0,
            "guardados": 0,
            "sin_veredicto": 0,
            "vias": {},
        }

    log("Vía alternativa: %d caso(s) abierto(s)." % len(pendientes))

    async def _clasificar():
        from jobpulse_v15.ia_enrichment import aviso_privacidad, get_ia_client
        from jobpulse_v15.ia_servidor import asegurar_servidor

        cliente = get_ia_client()
        if cliente is None:
            return None
        try:
            aviso = aviso_privacidad(cliente)
            if aviso and not confirmar_externo:
                log("⚠️ %s" % aviso)
                log(
                    "Vía alternativa OMITIDA: proveedor externo sin confirmación "
                    "(%d caso(s))." % len(pendientes)
                )
                return {"omitido_externo": True}
            servidor = (
                asegurar_servidor(on_log=log)
                if getattr(cliente, "es_local", False)
                else None
            )
            conexion = sqlite3.connect(str(db_path))
            conexion.row_factory = sqlite3.Row
            try:
                return await via_alternativa.clasificar_vias(
                    conexion,
                    cliente,
                    job_ids=pendientes,
                    corrida_id=str(fila["corrida_id"]) if fila else None,
                    on_event=log,
                )
            finally:
                conexion.close()
                if servidor is not None:
                    servidor.detener()
        finally:
            await cliente.close()

    resumen = asyncio.run(_clasificar())
    if resumen is None:
        log(
            "IA no configurada; vía alternativa omitida (%d caso(s))."
            % len(pendientes)
        )
        return {
            "ok": True,
            "estado": "omitido",
            "motivo": "IA no configurada",
            "consultados": 0,
            "guardados": 0,
            "sin_veredicto": 0,
            "vias": {},
        }
    if resumen.get("omitido_externo"):
        return {
            "ok": True,
            "estado": "omitido_externo",
            "motivo": "proveedor externo sin confirmación",
            "consultados": len(pendientes),
            "guardados": 0,
            "sin_veredicto": 0,
            "vias": {},
        }

    vias = dict(resumen.get("vias") or {})
    log(
        "Vía alternativa: %d consultado(s), %d guardado(s), %d sin veredicto · %s"
        % (
            resumen.get("consultados", 0),
            resumen.get("guardados", 0),
            resumen.get("sin_veredicto", 0),
            ", ".join("%s=%d" % (k, v) for k, v in sorted(vias.items())) or "—",
        )
    )
    resultado: dict[str, Any] = {
        "ok": True,
        "estado": "clasificado",
        "consultados": int(resumen.get("consultados", 0)),
        "guardados": int(resumen.get("guardados", 0)),
        "sin_veredicto": int(resumen.get("sin_veredicto", 0)),
        "vias": vias,
    }
    # Solo una clasificación CON vía puede cambiar el veredicto del motor.
    # Un "sin_via" deja el caso abierto: no hace falta otra corrida.
    hay_via = any(tipo != "sin_via" for tipo in vias)
    if resultado["guardados"] and hay_via:
        log("Hay vía alternativa: corrida NUEVA del Paso 5 para aplicarla.")
        paso5 = _etapa_paso5(
            repository, log, evaluar_todo=evaluar_todo, db_path=db_path
        )
        resultado["corrida_paso5"] = paso5.get("corrida")
        resultado["paso5"] = paso5
        resultado["corrida"] = paso5.get("corrida")
    return resultado


def _etapa_evidencia(
    repository,
    log,
    *,
    db_path,
    docs_dir,
    salida_evidencia,
    **_ignorados,
) -> dict[str, Any]:
    """Genera el documento de la corrida vigente y lo verifica por consulta."""
    from jobpulse_v15 import evidencia

    docs = Path(docs_dir) if docs_dir else evidencia.docs_dir_para(db_path)
    generado = evidencia.generar_evidencia(
        db_path=db_path, docs_dir=docs, salida=salida_evidencia, log=log
    )
    verificado = evidencia.verificar_evidencia(
        db_path=db_path, docs_dir=docs, doc=generado["ruta"], log=_noop
    )
    if verificado["ok"]:
        log("Evidencia OK: %d verificación(es) literal(es)." % verificado["verificaciones"])
    else:
        log("⚠️ Evidencia con %d discrepancia(s)." % len(verificado["fallos"]))
    # Los avisos que la evidencia documenta (para que el contador sea
    # COMPARABLE con el del Paso 5: los mismos avisos de la misma corrida).
    documentados = 0
    conexion = sqlite3.connect(str(db_path))
    try:
        documentados = int(
            conexion.execute(
                "SELECT COUNT(*) FROM job_match WHERE corrida_id = ?",
                (generado["corrida"],),
            ).fetchone()[0]
        )
    finally:
        conexion.close()
    return {
        "ok": bool(verificado["ok"]),
        "corrida": generado["corrida"],
        "documento": str(generado["ruta"]),
        "documentados": documentados,
        "descartadas": generado["descartadas"],
        "no_confirmadas": generado["no_confirmadas"],
        "verificaciones": verificado["verificaciones"],
        "fallos": verificado["fallos"],
    }


_EJECUTORAS: Mapping[str, Callable[..., dict[str, Any]]] = {
    "scrape": _etapa_scrape,
    "analisis": _etapa_analisis,
    "ia": _etapa_ia,
    "reanalisis": _etapa_reanalisis,
    "backfill": _etapa_backfill,
    "paso5": _etapa_paso5,
    "via": _etapa_via,
    "evidencia": _etapa_evidencia,
}


def resumen_linea(resultado: Mapping[str, Any]) -> str:
    """Una línea legible del resultado completo (log/consola)."""
    partes = []
    for nombre in ETAPAS:
        etapa = resultado.get("etapas", {}).get(nombre)
        if not etapa:
            continue
        if "error" in etapa:
            partes.append("%s=ERROR" % nombre)
        elif nombre == "paso5":
            partes.append("paso5=%s" % etapa.get("corrida"))
        elif nombre == "via":
            partes.append("via=%d" % etapa.get("guardados", 0))
        elif nombre == "ia":
            partes.append("ia=%s" % etapa.get("estado"))
        elif nombre == "reanalisis":
            partes.append("reanálisis=%d" % etapa.get("reanalizados", 0))
        elif nombre == "evidencia":
            partes.append("evidencia=%s" % ("OK" if etapa.get("ok") else "FALLOS"))
        elif nombre == "scrape":
            partes.append("scrape=%d nuevas" % etapa.get("jobs_new", 0))
        else:
            partes.append("%s=%s" % (nombre, "OK" if etapa.get("ok") else "—"))
    return ("PIPELINE: " + (" · ".join(partes) if partes else "sin etapas")) + (
        "" if resultado.get("ok") else "  ⚠️ CON PROBLEMAS"
    ) + (
        "  · corrida=%s" % resultado["corrida_pipeline"]
        if resultado.get("corrida_pipeline")
        else ""
    )
