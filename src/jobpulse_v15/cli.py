"""Comandos de mantenimiento para JobPulse CR 1.5."""

import argparse
import hashlib
import io
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv()

from jobpulse_v15.analysis import EXTRACTOR_VERSION, RuleBasedExtractor
from jobpulse_v15.ane import AneFetcher
from jobpulse_v15.ashby import AshbyFetcher
from jobpulse_v15.cinde import CindeFetcher
from jobpulse_v15.db import Database
from jobpulse_v15.lever import LeverFetcher
from jobpulse_v15.linkedin import LinkedInFetcher
from jobpulse_v15.indeed import IndeedFetcher
from jobpulse_v15.procomer import ProcomerFetcher
from jobpulse_v15.recruitee import RecruiteeFetcher
from jobpulse_v15.successfactors import SuccessFactorsFetcher
from jobpulse_v15.workable import WorkableFetcher
from jobpulse_v15.exports import PROFILE_COMPATIBILITY_LABELS, write_job_search_csv
from jobpulse_v15.greenhouse import GreenhouseFetcher
from jobpulse_v15.ingestion import IngestionError, IngestionService
from jobpulse_v15.repository import (
    JOB_REVIEW_FIELD_PREFIXES,
    JOB_REVIEW_REASON_CODES,
    REQUIREMENT_CATEGORIES,
    Repository,
)
from jobpulse_v15.workday import (
    MAX_PAGES,
    WorkdayFetcher,
    ciudad_es_basura,
)
from jobpulse_v15.ubicaciones_cr import (
    nombre_canonico,
    resolver_direccion,
)
from jobpulse_v15.browser_manager import puerto_cdp_configurado
from jobpulse_v15.scraper import detalles_conocidos_workday
from jobpulse_v15.credenciales import (
    lista_sitios_login, resumen, faltantes,
    upsert_credencial, borrar_credencial, credencial,
    agregar_sitio_login, quitar_sitio_login,
    marcar_auto_login, registrar_requerimiento,
)


def _parse_requirement(value: str) -> dict[str, str]:
    category, separator, value_code = value.partition("=")
    if not separator or not category.strip() or not value_code.strip():
        raise argparse.ArgumentTypeError(
            "el requisito debe usar el formato categoria=codigo, por ejemplo language=en"
        )
    return {"category": category.strip(), "value_code": value_code.strip()}


def _extract_job_analysis(repository: Repository, job_id: str) -> dict[str, Any]:
    """Compatibilidad: la implementacion vive en ``analysis_flow``."""
    from jobpulse_v15.analysis_flow import extract_job_analysis

    return extract_job_analysis(repository, job_id)


def _cmd_taxonomia_curar(repository: Repository, args) -> None:
    """Audita (y opcionalmente reconstruye) la cola de la taxonomia."""
    from jobpulse_v15 import taxonomia

    with repository.database.connection() as connection:
        informe = taxonomia.curar(
            connection,
            aplicar=bool(getattr(args, "apply", False)),
            limite=int(getattr(args, "limit", 50)),
        )
    print(json.dumps(informe, ensure_ascii=False, indent=2))


def _cmd_pipeline_etapas(repository: Repository, args) -> None:
    """Muestra las metricas por etapa de las corridas del pipeline (Ola 4.3).

    Sirve para auditar POR QUE una corrida "dio menos": cada etapa deja su
    duracion, avisos, requisitos y errores en `pipeline_etapa`.
    """
    from jobpulse_v15 import pipeline_metricas

    corrida_id = getattr(args, "corrida", None)
    with repository.database.connection() as connection:
        if corrida_id:
            corrida = pipeline_metricas.consultar_corrida(connection, str(corrida_id))
            corridas = [corrida] if corrida else []
        else:
            corridas = pipeline_metricas.consultar_corridas(
                connection, limite=int(getattr(args, "limite", 10))
            )
    if getattr(args, "json", False):
        print(json.dumps(corridas, ensure_ascii=False, indent=2))
        return
    if not corridas:
        if corrida_id:
            print("No existe la corrida %s." % corrida_id)
        else:
            print("Todavia no hay corridas del pipeline registradas.")
        return
    for corrida in corridas:
        print("=== %s ===" % corrida["corrida_id"])
        print(
            "%-12s %-6s %8s %8s %11s %8s"
            % ("etapa", "ok", "ms", "avisos", "requisitos", "errores")
        )
        for etapa in corrida["etapas"]:
            print(
                "%-12s %-6s %8d %8d %11d %8d"
                % (
                    etapa["etapa"],
                    "OK" if etapa["ok"] else "ERROR",
                    etapa["duracion_ms"],
                    etapa["avisos"],
                    etapa["requisitos"],
                    etapa["errores"],
                )
            )
        print(
            "  TOTAL %d ms | %d aviso(s) | %d requisito(s) | %d error(es)\n"
            % (
                corrida["duracion_ms"],
                corrida["avisos"],
                corrida["requisitos"],
                corrida["errores"],
            )
        )


def _cmd_decision_list(repository: Repository, args) -> None:
    """Lista las decisiones firmadas del matching (tabla ``job_match_decision``)."""
    from jobpulse_v15 import decisiones

    dimension = getattr(args, "dimension", None) or decisiones.DIMENSION_EDUCACION
    with repository.database.connection() as connection:
        filas = decisiones.listar_decisiones(
            connection,
            dimension=dimension,
            job_id=getattr(args, "job", None),
        )
    if not filas:
        print("No hay decisiones firmadas (%s)." % dimension)
        return
    print("%-52s %-14s %-12s %s" % ("job_id", "veredicto", "fecha", "revisor"))
    for fila in filas:
        print(
            "%-52s %-14s %-12s %s"
            % (
                fila["job_id"],
                fila["veredicto"],
                fila["fecha"],
                fila["revisor"],
            )
        )
    print("\n%d decision(es)." % len(filas))


def _cmd_dominio_list(repository: Repository, args) -> None:
    """Muestra los dominios del perfil y los anos por dominio (regla C)."""
    from jobpulse_v15 import dominios as dom

    with repository.database.connection() as connection:
        hay_tabla = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='dominio'"
        ).fetchone()
        if not hay_tabla:
            raise ValueError(
                "La base no tiene la tabla 'dominio' (migracion 032): "
                "actualiza el esquema con 'jobpulse-v15 init-db'."
            )
        anios = dom.anios_por_dominio(connection)
        hechos = dom.hechos_por_dominio(connection)
        nombres = {
            str(f["codigo"]): str(f["nombre"])
            for f in connection.execute("SELECT codigo, nombre FROM dominio")
        }

    if not hechos:
        print(
            "El perfil no tiene hechos asignados a dominios.\n"
            "Ejecuta: jobpulse-v15 dominio asignar"
        )
        return

    print("DOMINIOS DEL PERFIL (%d con hechos)\n" % len(hechos))
    print("%-24s %-10s %-9s %s" % ("dominio", "nombre", "anos", "hechos"))
    for codigo, lista in sorted(
        hechos.items(), key=lambda item: -anios.get(item[0], 0.0)
    ):
        categorias: dict[str, int] = {}
        for h in lista:
            categorias[h["category"]] = categorias.get(h["category"], 0) + 1
        resumen = ", ".join(
            "%s x%d" % (cat, n) for cat, n in sorted(categorias.items())
        )
        print(
            "%-24s %-10s %-9s %s"
            % (
                codigo,
                (nombres.get(codigo) or "")[:10],
                ("%.2f" % anios.get(codigo, 0.0)) if codigo in anios else "-",
                resumen,
            )
        )

    if getattr(args, "hechos", False):
        print("\nHECHOS POR DOMINIO")
        for codigo, lista in sorted(hechos.items()):
            print("\n  %s (%s)" % (codigo, nombres.get(codigo) or ""))
            for h in lista:
                extra = ""
                if h["anos"] is not None:
                    extra = " | %.2f anos" % h["anos"]
                print(
                    "    [%-14s] %s%s"
                    % (h["category"], (h["value_text"] or h["value_code"])[:70], extra)
                )

    print(
        "\nCon esto, un requisito como '2+ years of technical support' se "
        "compara\ncon los anos de SOPORTE TI, no con la suma total de anos."
    )


def _cmd_dominio_asignar(repository: Repository, args) -> None:
    """Asigna los hechos del perfil a sus dominios, por alias."""
    from jobpulse_v15 import dominios as dom

    with repository.database.connection() as connection:
        hay_tabla = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='dominio'"
        ).fetchone()
        if not hay_tabla:
            raise ValueError(
                "La base no tiene la tabla 'dominio' (migracion 032): "
                "actualiza el esquema con 'jobpulse-v15 init-db'."
            )
        resumen = dom.asignar_todo(
            connection, sobrescribir=bool(getattr(args, "sobrescribir", False))
        )
        connection.commit()
        anios = dom.anios_por_dominio(connection)

    print("Asignaciones por categoria:")
    for categoria, n in sorted(resumen.items()):
        print("  %-16s %d" % (categoria, n))
    if not resumen:
        print("  (ninguna: los hechos no mencionan ningun dominio conocido)")
        return
    print("\nAnos por dominio:")
    for codigo, valor in sorted(anios.items(), key=lambda item: -item[1]):
        print("  %-24s %.2f anos" % (codigo, valor))
    print(
        "\nAhora el paso 5 compara los anos en el dominio que pide cada aviso."
    )


def _cmd_dominio_ofertas(repository: Repository, args) -> None:
    """Muestra los dominios que pide cada oferta (capa 2, clasificados por IA)."""
    from jobpulse_v15 import dominios as dom

    with repository.database.connection() as connection:
        hay_tabla = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='job_dominio'"
        ).fetchone()
        if not hay_tabla:
            raise ValueError(
                "La base no tiene la tabla 'job_dominio' (migracion 032): "
                "actualiza el esquema con 'jobpulse-v15 init-db'."
            )
        por_oferta = dom.dominios_de_oferta(connection)

    job_id = getattr(args, "job", None)
    if job_id:
        por_oferta = {j: v for j, v in por_oferta.items() if j == job_id}

    if not por_oferta:
        print("No hay ofertas con dominios clasificados todavia.")
        print("Para clasificar con la IA: python run_dominios.py")
        return

    print("Ofertas con dominios clasificados: %d\n" % len(por_oferta))
    limite = int(getattr(args, "limite", 50) or 50)
    for jid, items in sorted(por_oferta.items())[:limite]:
        resumen = ", ".join(
            "%s%s"
            % (
                i["dominio"],
                ("(%g)" % i["minimo_anos"]) if i["minimo_anos"] else "",
            )
            for i in items
        )
        print("  %-52s %s" % (jid, resumen))
    if len(por_oferta) > limite:
        print("  ... (%d mas; usa --limite)" % (len(por_oferta) - limite))
    print(
        "\nLa IA CLASIFICA el texto; la REGLA decide. "
        "Corrida nueva del Paso 5 para aplicar: run_paso5.py"
    )


def _cmd_via_list(repository: Repository, args) -> None:
    """Muestra los casos abiertos y su clasificacion de via alternativa (IA)."""
    from jobpulse_v15 import via_alternativa

    with repository.database.connection() as connection:
        pendientes = via_alternativa.avisos_pendientes_via(connection)
        guardados = via_alternativa.cargar_veredictos(connection)

    job_id = getattr(args, "job", None)
    if job_id:
        pendientes = [j for j in pendientes if j == job_id]

    if not pendientes:
        print("No hay casos en `educacion_no_confirmada` (corrida vigente).")
        return

    print("Casos en `educacion_no_confirmada`: %d\n" % len(pendientes))
    print("%-52s %-12s %-10s %s" % ("job_id", "via", "obligatoriedad", "cita"))
    for jid in pendientes:
        fila = guardados.get(jid)
        if fila:
            via = fila["tipo_via"] if fila["hay_via"] else "sin_via"
            print(
                "%-52s %-12s %-10s %s"
                % (jid, via, fila["obligatoriedad"], (fila["cita"] or "")[:80])
            )
        else:
            print("%-52s %-12s %-10s %s" % (jid, "SIN CLASIFICAR", "-", ""))
    print(
        "\nPara clasificar con la IA: python run_via_alternativa.py\n"
        "La IA clasifica el texto; la REGLA decide. La IA nunca descarta."
    )


def _cmd_decision_sign(repository: Repository, args) -> None:
    """Registra la hoja de firma (JSON) en la tabla de decisiones del Paso 7."""
    from jobpulse_v15 import decisiones

    try:
        firma = decisiones.cargar_firma(args.file)
    except (OSError, ValueError) as exc:
        raise ValueError("No se pudo leer la firma: %s" % exc) from exc
    with repository.database.connection() as connection:
        if args.dry_run:
            actual = []
            citas_no_literal = []
            for item in firma["decisiones"]:
                job_id = str(item.get("job_id") or "").strip()
                igual = (
                    decisiones.hash_aviso_en_base(connection, job_id)
                    == str(item.get("text_hash") or "").strip()
                )
                actual.append(igual)
                if not igual:
                    continue
                texto = decisiones.texto_aviso_en_base(connection, job_id) or ""
                problematicas = decisiones.validar_citas(
                    str(item.get("criterio") or ""), texto
                )
                if problematicas:
                    citas_no_literal.append(
                        {"job_id": job_id, "citas": " | ".join(problematicas)}
                    )
            print(
                json.dumps(
                    {
                        "dimension": firma["dimension"],
                        "revisor": firma["revisor"],
                        "fecha": firma["fecha"],
                        "decisiones": len(firma["decisiones"]),
                        "texto_igual": sum(1 for ok in actual if ok),
                        "texto_cambiado": sum(1 for ok in actual if not ok),
                        "citas_no_literal": citas_no_literal,
                        "aplicado": False,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return
        resultado = decisiones.aplicar_firma(connection, firma)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    if resultado["texto_cambiado"]:
        print(
            "\n[AVISO] %d aviso(s) cambiaron de texto: su firma NO se aplico."
            % len(resultado["texto_cambiado"])
        )
    if resultado.get("citas_no_literal"):
        print(
            "\n[ERROR] %d decision(es) citan texto que NO es literal del aviso: "
            "su firma NO se aplico. Lo que va entre «...» tiene que ser una "
            "cita EXACTA del aviso (los nombres de reglas van entre comillas "
            "simples)." % len(resultado["citas_no_literal"])
        )
        for item in resultado["citas_no_literal"]:
            print("  - %s: %s" % (item["job_id"], item["citas"]))
        raise ValueError(
            "La firma tiene citas que no son literales del texto del aviso."
        )


def _cmd_areas_classify(repository: Repository, args) -> None:
    """Clasifica las vacantes por su titulo y guarda el area (derivada)."""
    from jobpulse_v15 import areas as areas_mod

    with repository.database.connection() as connection:
        if not areas_mod.cargar_areas(connection):
            raise ValueError(
                "No hay taxonomia de areas: ejecuta primero 'init-areas'."
            )
        if args.dry_run:
            reglas = areas_mod.cargar_reglas(connection)
            conteo: dict[str, int] = {}
            for fila in connection.execute("SELECT title FROM jobs"):
                clasificacion = areas_mod.clasificar_texto(fila["title"], reglas)
                conteo[clasificacion.area_codigo] = (
                    conteo.get(clasificacion.area_codigo, 0) + 1
                )
        else:
            conteo = areas_mod.clasificar_todas(connection)
    print("=== vacantes por area ===")
    for codigo, n in sorted(conteo.items(), key=lambda item: (-item[1], item[0])):
        print("  %-20s %4d" % (codigo, n))
    print("  TOTAL %d" % sum(conteo.values()))
    if args.dry_run:
        print("[dry-run] No se escribio nada en job_area.")


def _cmd_init_sources(repository: Repository, args) -> None:
    """Registra automáticamente las plataformas y sitios de Costa Rica por defecto.

    Este comando crea la configuración base de fuentes para v1.5:
    - Plataformas: ANE, CINDE, Procomer, LinkedIn, Indeed, Workday, Greenhouse,
      Ashby, Lever, Recruitee, Workable, SuccessFactors
    - Sitios: Uno por cada plataforma con configuración CR
    """
    group_gov = args.group_gov
    group_jobs = args.group_jobs
    skip = args.skip_existing

    # 1. Registrar plataformas
    platforms = [
        ("ane", "ANE/Brete", "browser", "es"),
        ("cinde", "CINDE Jobs", "api", "es"),
        ("procomer", "Procomer", "api", "es"),
        ("linkedin", "LinkedIn", "browser", "es"),
        ("indeed", "Indeed CR", "browser", "es"),
        ("workday", "Workday", "api", "en"),
        ("greenhouse", "Greenhouse", "api", "en"),
        ("ashby", "Ashby", "api", "en"),
        ("lever", "Lever", "api", "en"),
        ("recruitee", "Recruitee", "api", "en"),
        ("workable", "Workable", "api", "en"),
        ("successfactors", "SuccessFactors", "rss", "en"),
    ]

    for pid, name, ptype, lang in platforms:
        if skip:
            existing = repository.get_platform(pid)
            if existing:
                print(f"Plataforma ya existe (omitida): {pid}")
                continue
        repository.register_platform(pid, name, ptype, lang)
        print(f"Plataforma registrada: {pid}")

    # 2. Registrar sitios CR
    sites = [
        # Gobierno / portales estatales
        ("ane-cr", "ane", "ANE Costa Rica", "https://www.ane.cr", "ANE", "CR",
         [group_gov], {"search_text": "Soporte", "pages": 15}),
        ("cinde-cr", "cinde", "CINDE Jobs", "https://cindejobs.com", "CINDE", "CR",
         [group_gov], {"search_text": "Costa Rica", "pages": 10}),
        ("procomer-cr", "procomer", "Procomer CR", "https://talento.procomer.com", "PROCOMER", "CR",
         [group_gov], {"search_text": "Soporte", "pages": 5}),
        # Job boards (agregadores)
        ("linkedin-cr", "linkedin", "LinkedIn CR", "https://www.linkedin.com/jobs/search/",
         "LinkedIn", "CR", [group_jobs], {"search_text": "Soporte Técnico", "pages": 2}),
        ("indeed-cr", "indeed", "Indeed CR", "https://cr.indeed.com/jobs",
         "Indeed", "CR", [group_jobs], {"search_text": "Soporte Técnico", "pages": 2}),
    ]

    for site_id, platform, name, url, company, country, groups, config in sites:
        if skip:
            existing = repository.get_site(site_id)
            if existing:
                print(f"Sitio ya existe (omitido): {site_id}")
                continue
        repository.register_site(
            site_id, platform, name, url,
            company_name=company, country=country,
            run_groups=groups, enabled=True, site_config=config
        )
        print(f"Sitio registrado: {site_id} (plataforma: {platform}, grupos: {groups})")

    print("\n[OK] Fuentes CR inicializadas. Usa 'jobpulse-v15 site list --enabled-only' para verlas.")

    # Directorio ATS de Costa Rica (los mismos seeds que usa `site seed-cr`).
    if getattr(args, "ats_cr", False):
        from jobpulse_v15.seed_ats import registrar_directorio

        registrar_directorio(repository)


def _cmd_enrich_requirements_source(repository: Repository, args) -> None:
    """Re-analiza las vacantes integrando los CAMPOS ESTRUCTURADOS del aviso.

    El extractor por reglas solo lee el TEXTO, pero los avisos reales traen
    sus competencias en ``jobs.skills`` y los idiomas que PIDE en
    ``jobs.languages``. Sin usar esos campos, 135 de 535 avisos quedan SIN
    ningun requisito comparable (banda ``sin_datos`` del motor: no se puede
    decir si el perfil califica porque no hay nada que comparar).

    Simula por omision (dry-run). Con ``--apply`` re-analiza y guarda: cada
    aviso queda con un analisis NUEVO (la revision anterior se conserva como
    historial; ``job_analysis.is_current`` pasa a la nueva).
    """
    from jobpulse_v15.analysis_flow import extract_job_analysis, preparar_analisis

    records = repository.list_analisis_records(args.platform)
    if args.limit and args.limit > 0:
        records = records[: args.limit]
    # Un aviso puede venir de varios sitios: se analiza una sola vez.
    vistos: set[str] = set()
    unicos: list[dict[str, Any]] = []
    for record in records:
        job_id = str(record["job_id"])
        if job_id in vistos:
            continue
        vistos.add(job_id)
        unicos.append(record)

    report: dict[str, Any] = {
        "mode": "apply" if args.apply else "dry_run",
        "avisos": len(unicos),
        "analizados": 0,
        "avisos_con_requisitos_fuente": 0,
        "avisos_sin_requisitos_fuente": 0,
        "requisitos_fuente": 0,
        "errores": [],
        "muestra": [],
    }
    cola: dict[str, int] = {}

    if args.apply:
        for record in unicos:
            job_id = str(record["job_id"])
            try:
                resultado = extract_job_analysis(repository, job_id)
            except Exception as exc:  # pragma: no cover - diagnostico
                report["errores"].append({"job_id": job_id, "error": str(exc)})
                continue
            n = int(resultado["requisitos_fuente"])
            report["analizados"] += 1
            report["requisitos_fuente"] += n
            if n:
                report["avisos_con_requisitos_fuente"] += 1
            else:
                report["avisos_sin_requisitos_fuente"] += 1
            for etiqueta in resultado["sin_concepto"]:
                cola[etiqueta] = cola.get(etiqueta, 0) + 1
            if len(report["muestra"]) < 20 and n:
                report["muestra"].append(
                    {
                        "job_id": job_id,
                        "title": record.get("title"),
                        "requisitos_fuente": n,
                    }
                )
    else:
        with repository.database.connection() as connection:
            for record in unicos:
                try:
                    preparado = preparar_analisis(record, connection)
                except ValueError as exc:
                    report["errores"].append(
                        {"job_id": record["job_id"], "error": str(exc)}
                    )
                    continue
                n = len(preparado["requisitos_fuente"])
                report["analizados"] += 1
                report["requisitos_fuente"] += n
                if n:
                    report["avisos_con_requisitos_fuente"] += 1
                else:
                    report["avisos_sin_requisitos_fuente"] += 1
                for categoria, variante in preparado["sin_concepto"]:
                    etiqueta = f"{categoria}:{variante}"
                    cola[etiqueta] = cola.get(etiqueta, 0) + 1
                if len(report["muestra"]) < 20 and n:
                    report["muestra"].append(
                        {
                            "job_id": record["job_id"],
                            "title": record.get("title"),
                            "requisitos_fuente": n,
                        }
                    )

    report["sin_concepto"] = [
        {"variante": etiqueta, "n": n}
        for etiqueta, n in sorted(cola.items(), key=lambda par: -par[1])[:50]
    ]
    report["sin_concepto_total"] = sum(cola.values())
    print(json.dumps(report, ensure_ascii=False, indent=2))


def _agregar_argumentos_viabilidad(parser: argparse.ArgumentParser) -> None:
    """Argumentos comunes de `viabilidad list` y `viabilidad top`."""
    parser.add_argument(
        "--banda",
        choices=(
            "aplicar",
            "revisar",
            "no_prioritario",
            "sin_datos",
            "veto",
        ),
        help="Filtrar por banda de ajuste tecnico.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Maximo de vacantes a listar (0 = todas).",
    )
    parser.add_argument(
        "--evaluar-todo",
        action="store_true",
        help="Ignorar el filtro por areas del perfil (igual que el Paso 5).",
    )
    parser.add_argument(
        "--format",
        choices=("json", "csv"),
        default="json",
        help="Formato de salida. JSON es el predeterminado.",
    )
    parser.add_argument("--output", help="Escribir la salida en este archivo.")


def _cmd_viabilidad(repository: Repository, args) -> None:
    """Lista las vacantes por AJUSTE TECNICO (no por resultado del proceso)."""
    from jobpulse_v15.viabilidad import (
        a_fila,
        calcular_viabilidades,
        resumen_bandas,
    )

    avisos = repository.search_jobs(limit=100000)
    if not avisos:
        print("No hay vacantes guardadas.")
        return
    job_ids = [str(aviso.get("job_id") or "") for aviso in avisos]
    viabilidades = calcular_viabilidades(
        repository,
        job_ids,
        evaluar_todo=args.evaluar_todo,
    )
    if args.banda:
        viabilidades = [v for v in viabilidades if v.banda == args.banda]
    conteo = resumen_bandas(viabilidades)
    if args.limit and args.limit > 0:
        viabilidades = viabilidades[: args.limit]

    titulos = {str(aviso.get("job_id") or ""): aviso for aviso in avisos}
    filas: list[dict[str, Any]] = []
    for viabilidad in viabilidades:
        aviso = titulos.get(viabilidad.job_id, {})
        fila = a_fila(viabilidad)
        fila["titulo"] = aviso.get("title") or ""
        fila["empresa"] = aviso.get("company") or ""
        filas.append(fila)

    if args.format == "csv":
        import csv as csv_mod

        campos = [
            "ajuste",
            "banda",
            "titulo",
            "empresa",
            "cobertura_obligatorios",
            "faltantes_obligatorios",
            "huecos_con_alternativa",
            "total_requisitos",
            "veto",
            "resumen",
            "job_id",
        ]
        buffer = io.StringIO(newline="")
        escritor = csv_mod.DictWriter(buffer, fieldnames=campos, extrasaction="ignore")
        escritor.writeheader()
        for fila in filas:
            escritor.writerow(
                {
                    **fila,
                    "faltantes_obligatorios": "; ".join(
                        fila.get("faltantes_obligatorios") or []
                    ),
                    "huecos_con_alternativa": "; ".join(
                        fila.get("huecos_con_alternativa") or []
                    ),
                }
            )
        contenido = buffer.getvalue()
    else:
        contenido = json.dumps(
            {"bandas": conteo, "vacantes": filas}, ensure_ascii=False, indent=2
        )
    if args.output:
        Path(args.output).write_text(contenido, encoding="utf-8")
        print(f"Listado escrito en {args.output} ({len(filas)} vacantes).")
        return
    print(contenido)


def _cmd_ui(args) -> int:
    """Control de la UI v2: ver si corre y apagarla.

    NO toca la base de datos: la UI se apaga desde fuera, no se "administra".
    """
    from jobpulse_v15 import ui_apagado

    if args.ui_command == "status":
        sena = ui_apagado.leer_sena()
        if sena is None:
            print("UI v2: NO esta corriendo (no hay archivo de seña).")
            return 0
        if not ui_apagado.proceso_vivo(sena.pid):
            print(
                f"UI v2: NO esta corriendo (seña vieja: PID {sena.pid} ya no "
                f"existe). Se puede limpiar con 'jobpulse-v15 ui stop'."
            )
            return 0
        print(f"UI v2: CORRIENDO (PID {sena.pid}, arrancada {sena.inicio}).")
        return 0

    if args.ui_command == "stop":
        ok, mensaje = ui_apagado.detener_ui(timeout_s=args.timeout)
        print(mensaje)
        return 0 if ok else 1

    return 0


def _cmd_ia(args) -> int:
    """Mantenimiento de la IA (no toca la base de datos).

    La caché de respuestas vive en ``ia_api.CACHE_DIR`` (por omisión
    ``data/usuario/ia_cache/``, fuera de git). Vacíala cuando una corrida
    "no avanza": si todo sale de caché, el modelo no se vuelve a consultar.
    La implementación es la única del proyecto (``caches.limpiar_ia``).
    """
    from jobpulse_v15 import caches

    estado = caches.estado_ia()
    if args.ia_command == "estado-cache":
        print(f"{estado.titulo}: {estado.texto_resumen} ({estado.ruta})")
        return 0

    if args.ia_command == "limpiar-cache":
        resultado = caches.limpiar_ia()
        if not resultado.ok:
            print(f"No se pudo vaciar la caché IA: {resultado.error}")
            return 1
        print(
            f"Caché IA vaciada: {resultado.archivos_borrados} respuestas "
            f"({resultado.tamano_liberado}) en {estado.ruta}."
        )
        return 0

    return 0


def _cmd_postulaciones_correo(repository: Repository, args) -> None:
    """Lee las notificaciones de postulacion del buzon (IMAP) y las guarda."""
    from jobpulse_v15.correo_postulaciones import (
        ConfigCorreo,
        ErrorCorreoPostulaciones,
        recolectar_senales,
    )

    datos = credencial(args.cred)
    if not datos or not datos.get("usuario") or not datos.get("password"):
        print(
            f"No hay credencial para {args.cred!r}. Guardala con:\n"
            f"  jobpulse-v15 credenciales set {args.cred} --usuario <correo> "
            f"--password <app-password>"
        )
        return
    config = ConfigCorreo(
        host=args.host,
        puerto=args.puerto,
        usuario=str(datos.get("usuario")),
        carpeta=args.carpeta,
        dias=args.dias,
    )
    try:
        senales = recolectar_senales(
            usuario=config.usuario,
            password=str(datos.get("password")),
            config=config,
        )
    except ErrorCorreoPostulaciones as exc:
        print(f"No se pudo leer el correo: {exc}")
        return
    if not senales:
        print("No se encontraron notificaciones de postulacion.")
        return
    if not args.apply:
        print(f"[dry-run] {len(senales)} senales detectadas (no se guardaron):")
        for senal in senales[:20]:
            if isinstance(senal, dict):
                fecha = senal.get("fecha", "")
                estado = senal.get("estado", "")
                titulo = senal.get("titulo", "")
            else:
                fecha = senal.fecha
                estado = senal.estado
                titulo = senal.titulo
            print(f"  {fecha or '(sin fecha)'}  {estado:16} {titulo}")
        if len(senales) > 20:
            print(f"  ... y {len(senales) - 20} mas")
        return
    resultado = repository.registrar_senales_postulacion(senales)
    print(
        "Senales guardadas: {guardadas} (nuevas: {nuevas}, casadas: {casadas}).".format(
            **resultado
        )
    )


def _cmd_postulaciones_workday(repository: Repository, args) -> None:
    """Lee 'Mis postulaciones' de Workday con la sesion del navegador."""
    import asyncio

    from jobpulse_v15.workday_postulaciones import (
        ErrorWorkdayPostulaciones,
        a_senales,
        patrones_candidato,
        recolectar_aplicaciones,
    )

    sitios = [
        sitio
        for sitio in repository.list_sites()
        if sitio.get("platform_id") == "workday"
        and (not args.site or sitio.get("site_id") in args.site)
    ]
    if not sitios:
        print("No hay sitios Workday que leer.")
        return
    puerto = args.port or puerto_cdp_configurado()
    senales = []
    for sitio in sitios:
        try:
            aplicaciones = asyncio.run(
                recolectar_aplicaciones(
                    str(sitio.get("base_url") or ""),
                    port=puerto,
                    patrones=patrones_candidato(str(sitio.get("base_url") or "")),
                )
            )
        except ErrorWorkdayPostulaciones as exc:
            print(f"  {sitio.get('site_id')}: {exc}")
            continue
        except Exception as exc:  # pragma: no cover - depende del navegador
            print(f"  {sitio.get('site_id')}: no se pudo leer ({exc})")
            continue
        if aplicaciones:
            print(f"  {sitio.get('site_id')}: {len(aplicaciones)} postulaciones")
            senales.extend(a_senales(aplicaciones))
    if not senales:
        print("No se encontraron postulaciones (revisa la sesion del portal).")
        return
    if not args.apply:
        print(f"[dry-run] {len(senales)} senales detectadas (no se guardaron).")
        return
    resultado = repository.registrar_senales_postulacion(senales)
    print(
        "Senales guardadas: {guardadas} (nuevas: {nuevas}, casadas: {casadas}).".format(
            **resultado
        )
    )


def main() -> int:
    parser = argparse.ArgumentParser(prog="jobpulse-v15")
    parser.add_argument(
        "--db",
        help="Ruta a la base v1.5; por defecto usa v1_5/data/jobpulse_v15.db.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init-db", help="Crear la base y aplicar migraciones.")
    commands.add_parser("schema-version", help="Mostrar la version del esquema.")
    backup = commands.add_parser(
        "backup", help="Crear un respaldo consistente de la base v1.5."
    )
    backup.add_argument(
        "--output", required=True, type=Path, help="Ruta nueva para el archivo SQLite."
    )
    database_commands = commands.add_parser(
        "db", help="Verificar y mantener la base v1.5."
    )
    database_subcommands = database_commands.add_subparsers(
        dest="database_command", required=True
    )
    database_subcommands.add_parser(
        "check", help="Verificar integridad SQLite y claves foraneas."
    )
    platform = commands.add_parser("platform", help="Gestionar plataformas.")
    platform_commands = platform.add_subparsers(dest="platform_command", required=True)
    platform_add = platform_commands.add_parser("add", help="Registrar una plataforma.")
    platform_add.add_argument("--id", required=True)
    platform_add.add_argument("--name", required=True)
    platform_add.add_argument("--provider-type", required=True)
    platform_add.add_argument("--default-language", choices=("es", "en", "mixed"))

    site = commands.add_parser("site", help="Gestionar sitios y tableros.")
    site_commands = site.add_subparsers(dest="site_command", required=True)
    site_add = site_commands.add_parser("add", help="Registrar un sitio.")
    site_add.add_argument("--id", required=True)
    site_add.add_argument("--platform", required=True)
    site_add.add_argument("--name", required=True)
    site_add.add_argument("--url", required=True)
    site_add.add_argument("--company")
    site_add.add_argument("--country")
    site_add.add_argument("--group", action="append", default=[])
    site_add.add_argument("--disabled", action="store_true")

    site_list = site_commands.add_parser("list", help="Listar sitios.")
    site_list.add_argument("--enabled-only", action="store_true")
    site_list.add_argument("--group")
    site_list.add_argument(
        "--needs-review",
        action="store_true",
        help="Mostrar solo los sitios marcados para revision manual.",
    )

    site_state = site_commands.add_parser(
        "set-enabled", help="Activar o pausar un sitio."
    )
    site_state.add_argument("--id", required=True)
    state = site_state.add_mutually_exclusive_group(required=True)
    state.add_argument("--enabled", action="store_true")
    state.add_argument("--disabled", action="store_true")
    mark_reviewed = site_commands.add_parser(
        "mark-reviewed", help="Limpiar la bandera de revision manual."
    )
    mark_reviewed_target = mark_reviewed.add_mutually_exclusive_group(required=True)
    mark_reviewed_target.add_argument("--id")
    mark_reviewed_target.add_argument(
        "--all-needs-review",
        action="store_true",
        help=(
            "Resolver TODOS los sitios marcados para revision (reinicia su "
            "rache de ceros). Revisa la lista antes: no se pausa ningun sitio."
        ),
    )

    site_seed = site_commands.add_parser(
        "seed-cr",
        help=(
            "Registrar el directorio ATS de Costa Rica (tableros Workday, "
            "Greenhouse, Ashby, Lever, Recruitee, Workable, SuccessFactors)."
        ),
    )
    site_seed.add_argument(
        "--platform",
        action="append",
        default=[],
        choices=("workday", "greenhouse", "ashby", "lever", "recruitee",
                 "workable", "successfactors"),
        help="Restrictir a una plataforma (repetible).",
    )
    site_seed.add_argument(
        "--dry-run", action="store_true", help="Solo mostrar lo que se registraria."
    )
    site_seed.add_argument(
        "--disabled",
        action="store_true",
        help="Registrar los tableros pausados (por defecto se activan).",
    )

    # === Bootstrap automático de fuentes Costa Rica ===
    init_sources = commands.add_parser(
        "init-sources",
        help="Registra automáticamente las plataformas y sitios de Costa Rica por defecto.",
    )
    init_sources.add_argument(
        "--group-gov",
        default="cr-gov",
        help="Grupo para sitios gubernamentales (ANE, CINDE, Procomer).",
    )
    init_sources.add_argument(
        "--group-jobs",
        default="cr-jobs",
        help="Grupo para sitios de empleo general (LinkedIn, Indeed).",
    )
    init_sources.add_argument(
        "--skip-existing",
        action="store_true",
        help="No registrar plataformas/sitios que ya existan.",
    )
    init_sources.add_argument(
        "--ats-cr",
        action="store_true",
        help=(
            "Tambien registrar el directorio ATS de Costa Rica "
            "(Workday, Greenhouse, Ashby, Lever, Recruitee, Workable, "
            "SuccessFactors) desde los seeds empaquetados."
        ),
    )

    # === Areas de empleo (taxonomia + clasificacion) ===
    init_areas = commands.add_parser(
        "init-areas",
        help="Carga la taxonomia de areas de empleo y sus reglas (semilla del sistema).",
    )
    init_areas.add_argument(
        "--classify",
        action="store_true",
        help="Ademas clasifica las vacantes ya guardadas por su titulo.",
    )

    areas_cmd = commands.add_parser(
        "areas",
        help="Gestionar las areas de empleo y la clasificacion de las vacantes.",
    )
    areas_sub = areas_cmd.add_subparsers(dest="areas_command", required=True)
    areas_sub.add_parser("list", help="Lista las areas y cuantas vacantes tiene cada una.")
    areas_classify = areas_sub.add_parser(
        "classify",
        help="Reclasifica TODAS las vacantes por su titulo (usa las reglas de la BD).",
    )
    areas_classify.add_argument(
        "--dry-run",
        action="store_true",
        help="Solo muestra el conteo por area; no escribe en job_area.",
    )

    # === Taxonomia de conceptos ===
    taxonomia_cmd = commands.add_parser(
        "taxonomy",
        help="Curar la taxonomia de conceptos (variante de texto -> codigo).",
    )
    taxonomia_sub = taxonomia_cmd.add_subparsers(
        dest="taxonomy_command", required=True
    )
    taxonomia_curar = taxonomia_sub.add_parser(
        "curate",
        help=(
            "Audita la cola de la taxonomia y muestra que falta cubrir. "
            "Con --apply reconstruye la cola desde el corpus (descarta lo ya "
            "resuelto y lo que no es competencia)."
        ),
    )
    taxonomia_curar.add_argument(
        "--apply",
        action="store_true",
        help="Reconstruir la cola (por defecto solo informa).",
    )
    taxonomia_curar.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Cuantas variantes pendientes mostrar (0 = todas).",
    )

    # === Metricas del pipeline (Ola 4.3) ===
    pipeline_cmd = commands.add_parser(
        "pipeline",
        help="Auditar las etapas de las corridas del pipeline.",
    )
    pipeline_sub = pipeline_cmd.add_subparsers(
        dest="pipeline_command", required=True
    )
    pipeline_etapas = pipeline_sub.add_parser(
        "etapas",
        help=(
            "Metricas por etapa (tiempo, avisos, requisitos, errores) de las "
            "ultimas corridas del pipeline."
        ),
    )
    pipeline_etapas.add_argument(
        "--limite",
        type=int,
        default=10,
        help="Cuantas corridas mostrar (por defecto 10).",
    )
    pipeline_etapas.add_argument(
        "--corrida",
        default=None,
        help="Id de una corrida concreta (pipe_YYYYmmdd_HHMMSS).",
    )
    pipeline_etapas.add_argument(
        "--json",
        action="store_true",
        help="Salida en JSON (por defecto es una tabla legible).",
    )

    # === Credenciales y Login ===
    cred_cmd = commands.add_parser(
        "credenciales", help="Gestionar credenciales y lista de sitios con login."
    )
    cred_sub = cred_cmd.add_subparsers(dest="cred_command", required=True)

    cred_list = cred_sub.add_parser("list", help="Mostrar la lista de sitios que piden login.")
    cred_list.add_argument("--solo-faltantes", action="store_true", help="Solo sitios sin credencial.")
    cred_list.add_argument("--resumen", action="store_true", help="Solo mostrar conteos.")

    cred_set = cred_sub.add_parser("set", help="Guardar/actualizar credencial.")
    cred_set.add_argument("--empresa", required=True)
    cred_set.add_argument("--usuario", required=True)
    cred_set.add_argument("--password", default="", help="Clave (opcional si usa --sso).")
    cred_set.add_argument("--sso", choices=("google",), help="Metodo SSO (p.ej. google para Indeed/LinkedIn).")
    cred_set.add_argument("--url", default="", help="URL de login (opcional, para auto-login).")
    cred_set.add_argument("--auto", choices=("on", "off"), default="on", help="Activar auto-login (default: on).")
    cred_set.add_argument("--nota", default="", help="Nota interna.")
    cred_set.add_argument("--card-sel", default="", help="Selector CSS de tarjeta vacante (para login_sites).")
    cred_set.add_argument("--loc-sel", default="", help="Selector CSS de ubicacion (para login_sites).")

    cred_del = cred_sub.add_parser("del", help="Borrar credencial guardada.")
    cred_del.add_argument("--empresa", required=True)

    cred_auto = cred_sub.add_parser("auto", help="Activar/desactivar auto-login para una empresa.")
    cred_auto.add_argument("--empresa", required=True)
    cred_auto.add_argument("--estado", choices=("on", "off"), required=True)

    cred_add = cred_sub.add_parser("add-site", help="Dar de alta un sitio nuevo en la lista (+ barrido si --url).")
    cred_add.add_argument("--empresa", required=True)
    cred_add.add_argument("--url", default="", help="URL de login (opcional, para barrido).")
    cred_add.add_argument("--motivo", default="", help="Motivo/descripcion.")
    cred_add.add_argument("--grupo", choices=("estatales", "boards", "directos"), default="directos")
    cred_add.add_argument("--obligatorio", action="store_true")
    cred_add.add_argument("--card-sel", default="")
    cred_add.add_argument("--loc-sel", default="")

    cred_rm = cred_sub.add_parser("rm-site", help="Quitar un sitio MANUAL del flujo (seeds no se tocan).")
    cred_rm.add_argument("--empresa", required=True)

    # === Login manual (abre sitios en Brave para loguearse) ===
    login_cmd = commands.add_parser(
        "login", help="Abrir sitios en Brave para login manual (reusa tu sesion)."
    )
    login_cmd.add_argument("--list", action="store_true", help="Solo listar pendientes/recomendados.")
    login_cmd.add_argument("--verificar", action="store_true", help="Verificar sesion tras login.")

    run = commands.add_parser("run", help="Registrar corridas y resultados.")
    run_commands = run.add_subparsers(dest="run_command", required=True)
    run_start = run_commands.add_parser("start", help="Iniciar corrida de sitios activos.")
    run_start.add_argument("--kind", default="full")
    run_start.add_argument("--group")

    run_result = run_commands.add_parser(
        "site-result", help="Registrar el resultado de un sitio."
    )
    run_result.add_argument("--id", type=int, required=True, dest="run_id")
    run_result.add_argument("--site", required=True)
    run_result.add_argument("--found", type=int, required=True)
    run_result.add_argument("--valid", type=int, required=True)
    run_result.add_argument("--new", type=int, required=True)
    run_result.add_argument("--duplicates", type=int, required=True)
    run_result.add_argument("--error")
    run_result.add_argument("--review-after-zero-runs", type=int, default=3)

    run_finish = run_commands.add_parser("finish", help="Cerrar una corrida.")
    run_finish.add_argument("--id", type=int, required=True, dest="run_id")
    run_finish.add_argument("--summary")

    run_show = run_commands.add_parser("show", help="Mostrar corrida y sitios.")
    run_show.add_argument("--id", type=int, required=True, dest="run_id")
    run_list = run_commands.add_parser("list", help="Listar corridas recientes.")
    run_list.add_argument("--limit", type=int, default=20)

    analysis = commands.add_parser(
        "analysis", help="Extraer y consultar analisis estructurados."
    )
    analysis_commands = analysis.add_subparsers(
        dest="analysis_command", required=True
    )
    analysis_extract = analysis_commands.add_parser(
        "extract", help="Extraer requisitos con reglas locales."
    )
    analysis_extract.add_argument("--job", required=True)
    analysis_pending = analysis_commands.add_parser(
        "extract-pending",
        help="Analizar localmente vacantes que aun no tienen analisis.",
    )
    analysis_pending.add_argument(
        "--limit",
        type=int,
        default=25,
        help="Maximo de vacantes por ejecucion (1 a 500; predeterminado 25).",
    )
    analysis_pending.add_argument(
        "--include-manually-skipped",
        action="store_true",
        help="Incluir vacantes excluidas de las busquedas normales.",
    )
    analysis_pending.add_argument(
        "--dry-run",
        action="store_true",
        help="Mostrar las vacantes pendientes sin analizarlas.",
    )

    decision = commands.add_parser(
        "decision",
        help="Decisiones firmadas del matching (tabla de decisiones, Paso 7).",
    )
    decision_commands = decision.add_subparsers(
        dest="decision_command", required=True
    )
    decision_list = decision_commands.add_parser(
        "list", help="Listar las decisiones firmadas."
    )
    decision_list.add_argument(
        "--dimension",
        default="educacion",
        help="Dimension del matching (hoy solo 'educacion').",
    )
    decision_list.add_argument("--job", help="Mostrar solo un aviso.")
    decision_sign = decision_commands.add_parser(
        "sign",
        help="Registrar la hoja de firma (JSON) en la tabla de decisiones.",
    )
    decision_sign.add_argument(
        "--file", required=True, help="Ruta del JSON con la hoja de firma."
    )
    decision_sign.add_argument(
        "--dry-run",
        action="store_true",
        help="Comprobar la firma sin escribir nada en la base.",
    )

    via = commands.add_parser(
        "via",
        help="Via alternativa al titulo universitario (clasificada por IA).",
    )
    via_commands = via.add_subparsers(dest="via_command", required=True)
    via_list = via_commands.add_parser(
        "list",
        help="Listar los casos abiertos y su clasificacion de via alternativa.",
    )
    via_list.add_argument("--job", help="Mostrar solo un aviso.")

    dominio = commands.add_parser(
        "dominio",
        help="Dominios del perfil (regla C: comparar por dominio, no por suma).",
    )
    dominio_commands = dominio.add_subparsers(dest="dominio_command", required=True)
    dominio_list = dominio_commands.add_parser(
        "list",
        help="Listar los dominios del perfil y los anos por dominio.",
    )
    dominio_list.add_argument(
        "--hechos",
        action="store_true",
        help="Mostrar tambien los hechos que hay en cada dominio.",
    )
    dominio_asignar = dominio_commands.add_parser(
        "asignar",
        help="Asignar los hechos del perfil a sus dominios (por alias).",
    )
    dominio_asignar.add_argument(
        "--sobrescribir",
        action="store_true",
        help="Borrar las asignaciones actuales antes de recalcular.",
    )
    dominio_ofertas = dominio_commands.add_parser(
        "ofertas",
        help="Listar los dominios que pide cada oferta (clasificados por IA).",
    )
    dominio_ofertas.add_argument(
        "--job",
        help="Mostrar solo esta oferta.",
    )
    dominio_ofertas.add_argument(
        "--limite",
        type=int,
        default=50,
        help="Maximo de ofertas a mostrar (por defecto 50).",
    )

    quality = commands.add_parser(
        "quality", help="Consultar la calidad de datos de la base v1.5."
    )
    quality_commands = quality.add_subparsers(
        dest="quality_command", required=True
    )
    quality_commands.add_parser(
        "report", help="Mostrar un resumen global de datos para revision."
    )
    quality_duplicates = quality_commands.add_parser(
        "duplicates", help="Listar grupos candidatos a duplicados para revision."
    )
    quality_duplicates.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Maximo de grupos a mostrar (1-500).",
    )

    ingest = commands.add_parser(
        "ingest", help="Importar datos ya recolectados a la DB v1.5."
    )
    ingest_commands = ingest.add_subparsers(dest="ingest_command", required=True)
    import_json = ingest_commands.add_parser(
        "import-json", help="Importar ofertas desde un archivo JSON local."
    )
    import_json.add_argument("--site", required=True)
    import_json.add_argument("--input", required=True, type=Path)

    scrape = commands.add_parser(
        "scrape", help="Consultar explícitamente un proveedor configurado."
    )
    scrape_commands = scrape.add_subparsers(dest="scrape_command", required=True)
    scrape_workday = scrape_commands.add_parser(
        "workday", help="Consultar uno o varios tableros Workday habilitados."
    )
    scrape_workday_target = scrape_workday.add_mutually_exclusive_group(required=True)
    scrape_workday_target.add_argument("--site")
    scrape_workday_target.add_argument(
        "--group",
        help="Consultar secuencialmente los tableros Workday activos del grupo.",
    )
    scrape_workday.add_argument(
        "--pages", type=int, choices=range(1, MAX_PAGES + 1), default=1
    )
    scrape_workday.add_argument(
        "--search-text",
        help="Texto enviado a Workday (por defecto Costa Rica o la config del sitio).",
    )
    scrape_greenhouse = scrape_commands.add_parser(
        "greenhouse", help="Consultar tableros Greenhouse con su API publica."
    )
    scrape_greenhouse_target = scrape_greenhouse.add_mutually_exclusive_group(
        required=True
    )
    scrape_greenhouse_target.add_argument("--site")
    scrape_greenhouse_target.add_argument(
        "--group",
        help="Consultar secuencialmente los tableros Greenhouse activos del grupo.",
    )
    scrape_ashby = scrape_commands.add_parser(
        "ashby", help="Consultar tableros Ashby con su API publica."
    )
    scrape_ashby_target = scrape_ashby.add_mutually_exclusive_group(required=True)
    scrape_ashby_target.add_argument("--site")
    scrape_ashby_target.add_argument(
        "--group",
        help="Consultar secuencialmente los tableros Ashby activos del grupo.",
    )
    scrape_lever = scrape_commands.add_parser(
        "lever", help="Consultar tableros Lever con su API publica."
    )
    scrape_lever_target = scrape_lever.add_mutually_exclusive_group(required=True)
    scrape_lever_target.add_argument("--site")
    scrape_lever_target.add_argument(
        "--group",
        help="Consultar secuencialmente los tableros Lever activos del grupo.",
    )
    scrape_recruitee = scrape_commands.add_parser(
        "recruitee", help="Consultar tableros Recruitee con su API publica."
    )
    scrape_recruitee_target = scrape_recruitee.add_mutually_exclusive_group(
        required=True
    )
    scrape_recruitee_target.add_argument("--site")
    scrape_recruitee_target.add_argument(
        "--group",
        help="Consultar secuencialmente los tableros Recruitee activos del grupo.",
    )
    scrape_workable = scrape_commands.add_parser(
        "workable", help="Consultar tableros Workable con su API publica."
    )
    scrape_workable_target = scrape_workable.add_mutually_exclusive_group(
        required=True
    )
    scrape_workable_target.add_argument("--site")
    scrape_workable_target.add_argument(
        "--group",
        help="Consultar secuencialmente los tableros Workable activos del grupo.",
    )
    scrape_successfactors = scrape_commands.add_parser(
        "successfactors", help="Consultar portales SuccessFactors via su feed RSS."
    )
    scrape_successfactors_target = scrape_successfactors.add_mutually_exclusive_group(
        required=True
    )
    scrape_successfactors_target.add_argument("--site")
    scrape_successfactors_target.add_argument(
        "--group",
        help="Consultar secuencialmente los portales SuccessFactors activos del grupo.",
    )

    # === ANE (browser, barrido por fecha) ===
    scrape_ane = scrape_commands.add_parser(
        "ane", help="Consultar ANE/Brete (barrido por fecha, requiere Brave CDP)."
    )
    scrape_ane_target = scrape_ane.add_mutually_exclusive_group(required=True)
    scrape_ane_target.add_argument("--site")
    scrape_ane_target.add_argument(
        "--group",
        help="Consultar secuencialmente los sitios ANE activos del grupo.",
    )
    scrape_ane.add_argument(
        "--pages", type=int, default=15, help="Páginas de listado a recorrer (default: 15)."
    )
    scrape_ane.add_argument(
        "--port", type=int, default=puerto_cdp_configurado(),
        help="Puerto CDP de Brave (default: BRAVE_CDP_PORT o 9222).",
    )
    scrape_ane.add_argument(
        "--dias", type=int, default=30, help="Ventana de días hacia atrás (default: 30)."
    )
    scrape_ane.add_argument(
        "--revisitar",
        action="store_true",
        help=(
            "Re-baja el DETALLE de los avisos YA guardados (no usa el listado). "
            "Sirve para corregir el texto de avisos viejos cuando cambia el "
            "parser (Ola 4.1 · O5.3): el listado de ANE solo muestra lo nuevo."
        ),
    )
    scrape_ane.add_argument(
        "--limite", type=int, default=None,
        help="Con --revisitar: cuántos avisos revisitar (por defecto, todos).",
    )

    # === CINDE Jobs (API GraphQL, sin browser) ===
    scrape_cinde = scrape_commands.add_parser(
        "cinde", help="Consultar CINDE Jobs (API GraphQL pública, sin browser)."
    )
    scrape_cinde_target = scrape_cinde.add_mutually_exclusive_group(required=True)
    scrape_cinde_target.add_argument("--site")
    scrape_cinde_target.add_argument(
        "--group",
        help="Consultar secuencialmente los sitios CINDE activos del grupo.",
    )
    scrape_cinde.add_argument(
        "--pages", type=int, default=10, help="Páginas de resultados (default: 10, 100 por página)."
    )

    # === Procomer (API REST) ===
    scrape_procomer = scrape_commands.add_parser(
        "procomer", help="Consultar Procomer (API REST pública, sin browser)."
    )
    scrape_procomer_target = scrape_procomer.add_mutually_exclusive_group(required=True)
    scrape_procomer_target.add_argument("--site")
    scrape_procomer_target.add_argument(
        "--group",
        help="Consultar secuencialmente los sitios Procomer activos del grupo.",
    )
    scrape_procomer.add_argument(
        "--pages", type=int, default=5, help="Páginas de resultados (default: 5, 16 por página)."
    )
    scrape_procomer.add_argument(
        "--search-text", help="Término de búsqueda (default: config del sitio o 'Soporte')."
    )

    # === LinkedIn (browser, búsqueda por término) ===
    scrape_linkedin = scrape_commands.add_parser(
        "linkedin", help="Consultar LinkedIn Jobs (requiere Brave CDP con sesión)."
    )
    scrape_linkedin_target = scrape_linkedin.add_mutually_exclusive_group(required=True)
    scrape_linkedin_target.add_argument("--site")
    scrape_linkedin_target.add_argument(
        "--group",
        help="Consultar secuencialmente los sitios LinkedIn activos del grupo.",
    )
    scrape_linkedin.add_argument(
        "--pages", type=int, default=2, help="Páginas de resultados a scroll (default: 2)."
    )
    scrape_linkedin.add_argument(
        "--port", type=int, default=puerto_cdp_configurado(),
        help="Puerto CDP de Brave (default: BRAVE_CDP_PORT o 9222).",
    )

    # === Indeed (browser, búsqueda por término) ===
    scrape_indeed = scrape_commands.add_parser(
        "indeed", help="Consultar Indeed CR (requiere Brave CDP con sesión)."
    )
    scrape_indeed_target = scrape_indeed.add_mutually_exclusive_group(required=True)
    scrape_indeed_target.add_argument("--site")
    scrape_indeed_target.add_argument(
        "--group",
        help="Consultar secuencialmente los sitios Indeed activos del grupo.",
    )
    scrape_indeed.add_argument(
        "--pages", type=int, default=2, help="Páginas de resultados (default: 2)."
    )
    scrape_indeed.add_argument(
        "--port", type=int, default=puerto_cdp_configurado(),
        help="Puerto CDP de Brave (default: BRAVE_CDP_PORT o 9222).",
    )

    search = commands.add_parser("search", help="Buscar vacantes guardadas.")
    search.add_argument("--text", help="Texto en titulo, empresa, ubicacion o descripcion.")
    search.add_argument("--country")
    search.add_argument("--region")
    search.add_argument("--city")
    search.add_argument(
        "--published-from",
        help="Fecha minima de publicacion (AAAA-MM-DD), inclusiva.",
    )
    search.add_argument(
        "--published-to",
        help="Fecha maxima de publicacion (AAAA-MM-DD), inclusiva.",
    )
    search.add_argument(
        "--work-mode", choices=("onsite", "hybrid", "remote", "unknown")
    )
    search.add_argument(
        "--employment-type",
        help="Tipo de empleo exacto tal como esta guardado, por ejemplo Full-time.",
    )
    search.add_argument(
        "--schedule",
        help="Horario exacto tal como esta guardado, por ejemplo Night shift.",
    )
    search.add_argument(
        "--salary-currency",
        help="Moneda exacta de la oferta (por ejemplo CRC o USD).",
    )
    search.add_argument(
        "--salary-period",
        help="Periodo salarial exacto (por ejemplo monthly o annual).",
    )
    search.add_argument(
        "--salary-at-least",
        type=float,
        help="Piso salarial; requiere moneda y periodo.",
    )
    search.add_argument(
        "--salary-at-most",
        type=float,
        help="Tope salarial; requiere moneda y periodo.",
    )
    search.add_argument(
        "--posting-language", choices=("es", "en", "mixed", "undetermined")
    )
    search.add_argument(
        "--requirement",
        action="append",
        type=_parse_requirement,
        default=[],
        metavar="CATEGORY=CODE",
        help="Criterio estructurado repetible, por ejemplo language=en.",
    )
    search.add_argument("--include-preferred", action="store_true")
    search.add_argument("--include-inferred", action="store_true")
    search.add_argument("--include-ambiguous", action="store_true")
    search.add_argument(
        "--include-manually-skipped",
        action="store_true",
        help="Incluir vacantes marcadas para excluir de busquedas normales.",
    )
    search.add_argument(
        "--needs-review",
        action="store_true",
        help=(
            "Mostrar vacantes con company/pais/ubicacion faltantes o analisis "
            "incompleto, con error o campos ambiguos/desconocidos."
        ),
    )
    search.add_argument(
        "--solo-requisitos-obligatorios",
        action="store_true",
        help=(
            "Mostrar solo vacantes cuyo analisis vigente declara al menos un "
            "requisito obligatorio (los 'preferred' no cuentan)."
        ),
    )
    review_reason_choices = sorted(JOB_REVIEW_REASON_CODES) + [
        f"{prefix}:{category}"
        for prefix in sorted(JOB_REVIEW_FIELD_PREFIXES)
        for category in sorted(REQUIREMENT_CATEGORIES)
    ]
    search.add_argument(
        "--review-reason",
        choices=review_reason_choices,
        help="Limitar resultados a un motivo especifico de revision.",
    )
    search.add_argument(
        "--profile-compatibility",
        choices=tuple(PROFILE_COMPATIBILITY_LABELS),
        help="Filtrar por compatibilidad con los datos aprobados del perfil.",
    )
    search.add_argument(
        "--format",
        choices=("json", "csv"),
        default="json",
        help="Formato de salida. JSON es el predeterminado.",
    )
    search.add_argument(
        "--sort-by",
        choices=("last_seen", "date_published"),
        default="last_seen",
        help="Orden: ultima actividad de la fuente o fecha de publicacion.",
    )
    search.add_argument("--limit", type=int, default=50)

    location = commands.add_parser(
        "location", help="Normalizar datos de ubicacion almacenados."
    )
    location_commands = location.add_subparsers(
        dest="location_command", required=True
    )
    normalize_workday = location_commands.add_parser(
        "normalize-workday",
        help="Completar ciudad/provincia desde el payload Workday guardado.",
    )
    normalize_workday.add_argument("--site", help="Limitar a un sitio Workday.")
    normalize_workday.add_argument(
        "--apply",
        action="store_true",
        help="Guardar cambios; sin esta opcion solo muestra una simulacion.",
    )
    normalize_all = location_commands.add_parser(
        "normalize",
        help=(
            "Completar y corregir ciudad/provincia de TODAS las plataformas "
            "con el catalogo geografico (pais -> provincia -> canton -> "
            "distrito)."
        ),
    )
    normalize_all.add_argument(
        "--platform", help="Limitar a una plataforma (workday, harvie, ...)."
    )
    normalize_all.add_argument(
        "--apply",
        action="store_true",
        help="Guardar cambios; sin esta opcion solo muestra una simulacion.",
    )

    enrich = commands.add_parser(
        "enrich",
        help="Rellenar campos con REGLAS LOCALES (sin llamar a la IA).",
    )
    enrich_commands = enrich.add_subparsers(dest="enrich_command", required=True)
    enrich_work_mode = enrich_commands.add_parser(
        "work-mode",
        help=(
            "Rellenar la modalidad (remote/hybrid/onsite) de las vacantes que "
            "la tienen vacia usando la marca literal del aviso."
        ),
    )
    enrich_work_mode.add_argument(
        "--platform", help="Limitar a una plataforma (workday, harvie, ...)."
    )
    enrich_work_mode.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Maximo de vacantes a revisar (0 = todas).",
    )
    enrich_work_mode.add_argument(
        "--apply",
        action="store_true",
        help="Guardar cambios; sin esta opcion solo muestra una simulacion.",
    )
    enrich_posting_language = enrich_commands.add_parser(
        "posting-language",
        help=(
            "Detectar el idioma en que esta escrito cada aviso (es/en/mixed) "
            "para las vacantes que la fuente no lo declara. Es lo que aplica "
            "la regla de requisito de idioma del matching."
        ),
    )
    enrich_posting_language.add_argument(
        "--platform", help="Limitar a una plataforma (workday, harvie, ...)."
    )
    enrich_posting_language.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Maximo de vacantes a revisar (0 = todas).",
    )
    enrich_posting_language.add_argument(
        "--apply",
        action="store_true",
        help="Guardar cambios; sin esta opcion solo muestra una simulacion.",
    )
    enrich_profile_canonico = enrich_commands.add_parser(
        "profile-canonico",
        help=(
            "Rellenar el codigo canonico de los hechos del perfil (CAPA B). "
            "Sin esto el perfil es INVISIBLE para el motor: el Paso 5 exige "
            "codigo_canonico y descarta lo que no lo tiene."
        ),
    )
    enrich_profile_canonico.add_argument(
        "--apply",
        action="store_true",
        help="Guardar cambios; sin esta opcion solo muestra una simulacion.",
    )
    enrich_requirements_canonico = enrich_commands.add_parser(
        "requirements-canonico",
        help=(
            "Rellenar el codigo canonico de los REQUISITOS ya guardados. La "
            "taxonomia crece con cada migracion: sin este backfill, los "
            "requisitos viejos se quedan sin codigo y el motor los ignora "
            "en silencio (no se comparan con el perfil)."
        ),
    )
    enrich_requirements_canonico.add_argument(
        "--apply",
        action="store_true",
        help="Guardar cambios; sin esta opcion solo muestra una simulacion.",
    )
    enrich_requirements_source = enrich_commands.add_parser(
        "requirements-source",
        help=(
            "Re-analizar las vacantes integrando sus CAMPOS ESTRUCTURADOS "
            "(jobs.skills y jobs.languages): el extractor por reglas solo lee "
            "el texto, y sin estos campos muchos avisos quedan sin NINGUN "
            "requisito comparable (banda 'sin_datos'). Simula por omision."
        ),
    )
    enrich_requirements_source.add_argument(
        "--platform", help="Limitar a una plataforma (workday, harvie, ...)."
    )
    enrich_requirements_source.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Maximo de vacantes a re-analizar (0 = todas).",
    )
    enrich_requirements_source.add_argument(
        "--apply",
        action="store_true",
        help="Guardar el re-analisis; sin esta opcion solo muestra una simulacion.",
    )

    # --------------------------------------------------------------
    # Viabilidad = AJUSTE TECNICO del perfil con el aviso (no es
    # probabilidad de contratar: un rechazo humano no dice si el
    # perfil califica).
    # --------------------------------------------------------------
    viabilidad = commands.add_parser(
        "viabilidad",
        help=(
            "Ajuste tecnico del perfil con cada aviso (0-100) y su banda. "
            "No predice la contratacion: dice si el perfil cumple lo que "
            "el aviso pide."
        ),
    )
    viabilidad_commands = viabilidad.add_subparsers(
        dest="viabilidad_command", required=True
    )
    viabilidad_list = viabilidad_commands.add_parser(
        "list", help="Listar las vacantes por ajuste tecnico."
    )
    _agregar_argumentos_viabilidad(viabilidad_list)
    viabilidad_top = viabilidad_commands.add_parser(
        "top", help="Las vacantes con mejor ajuste tecnico."
    )
    _agregar_argumentos_viabilidad(viabilidad_top)
    viabilidad_top.set_defaults(limite=20)

    # --------------------------------------------------------------
    # Postulaciones = REGISTRO del proceso (no de aptitud)
    # --------------------------------------------------------------
    postulaciones = commands.add_parser(
        "postulaciones",
        help=(
            "REGISTRO de candidaturas (correo y Workday). Un rechazo NO "
            "significa que el perfil no califique, y el silencio de RRHH no "
            "es un rechazo."
        ),
    )
    postulaciones_commands = postulaciones.add_subparsers(
        dest="postulaciones_command", required=True
    )
    post_correo = postulaciones_commands.add_parser(
        "correo",
        help="Leer las notificaciones de postulacion del buzon (IMAP).",
    )
    post_correo.add_argument(
        "--dias",
        type=int,
        default=90,
        help="Cuanto correo revisar (por omision, 90 dias).",
    )
    post_correo.add_argument(
        "--host", default="imap.gmail.com", help="Servidor IMAP."
    )
    post_correo.add_argument(
        "--puerto", type=int, default=993, help="Puerto IMAP (SSL)."
    )
    post_correo.add_argument("--carpeta", default="INBOX", help="Carpeta IMAP.")
    post_correo.add_argument(
        "--cred",
        default="gmail",
        help="Nombre de la credencial en el almacen local (keyring).",
    )
    post_correo.add_argument(
        "--apply",
        action="store_true",
        help="Guardar las señales; sin esta opcion solo muestra una simulacion.",
    )
    post_workday = postulaciones_commands.add_parser(
        "workday",
        help="Leer 'Mis postulaciones' de Workday (usa la sesion del navegador).",
    )
    post_workday.add_argument(
        "--site",
        action="append",
        default=[],
        help="Sitio Workday a leer (repetible; por omision, todos).",
    )
    post_workday.add_argument(
        "--port",
        type=int,
        default=0,
        help="Puerto CDP del navegador (0 = el configurado en .env).",
    )
    post_workday.add_argument(
        "--apply",
        action="store_true",
        help="Guardar las señales; sin esta opcion solo muestra una simulacion.",
    )
    post_list = postulaciones_commands.add_parser(
        "list", help="Ver el REGISTRO de postulaciones por vacante."
    )
    post_list.add_argument(
        "--estado",
        choices=(
            "applied",
            "recruiter_contact",
            "interview",
            "offer",
            "rejected",
            "withdrawn",
        ),
        help=(
            "Filtrar por estado del proceso. 'applied' = postulada y sin "
            "respuesta explicita del portal (o en proceso): NO es un rechazo."
        ),
    )
    post_list.add_argument(
        "--format", choices=("json", "csv"), default="json"
    )

    # === ui (control de la interfaz grafica) ===
    ui_cmd = commands.add_parser(
        "ui",
        help="Controlar la UI v2 (ver si corre, apagarla).",
    )
    ui_sub = ui_cmd.add_subparsers(dest="ui_command", required=True)
    ui_sub.add_parser(
        "status",
        help="Ver si la UI v2 esta corriendo (PID y hora de arranque).",
    )
    ui_stop = ui_sub.add_parser(
        "stop",
        help="Cerrar la UI v2 si esta corriendo (cierre ordenado).",
    )
    ui_stop.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="Segundos que espera a que la UI cierre (por omision, 20).",
    )

    # === ia (mantenimiento del pase IA; NO abre la base) ===
    ia_cmd = commands.add_parser(
        "ia",
        help="Mantenimiento del pase IA (caché de respuestas).",
    )
    ia_sub = ia_cmd.add_subparsers(dest="ia_command", required=True)
    ia_sub.add_parser(
        "limpiar-cache",
        help="Borrar la caché de respuestas IA (obliga a re-inferir).",
    )
    ia_sub.add_parser(
        "estado-cache",
        help="Ver cuántas respuestas hay en la caché IA.",
    )

    args = parser.parse_args()

    # === ui / ia: NO abren la base (mantenimiento, no datos) ===
    if args.command == "ui":
        return _cmd_ui(args)
    if args.command == "ia":
        return _cmd_ia(args)

    database = Database(args.db)
    command_exit_code = 0
    if args.command == "init-db":
        version = database.initialize()
        print(f"Base v1.5 inicializada: {database.path} (esquema {version})")
    elif args.command == "backup":
        try:
            backup_path = database.backup_to(args.output)
        except (OSError, sqlite3.Error, ValueError) as exc:
            parser.error(f"No se pudo crear el respaldo: {exc}")
        print(json.dumps({"backup": str(backup_path)}, ensure_ascii=False))
    elif args.command == "db" and args.database_command == "check":
        try:
            report = database.check_integrity()
        except (OSError, sqlite3.Error) as exc:
            parser.error(f"No se pudo verificar la base: {exc}")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if not report["ok"]:
            command_exit_code = 1
    else:
        # El proyecto migra el esquema al abrir la base (convención de la
        # CLI, la UI y los scripts). Se AVISA cuando eso pasa: una migración
        # nunca debe aplicarse en silencio sobre la base real.
        try:
            version_antes = database.schema_version()
        except (OSError, sqlite3.Error):
            version_antes = 0
        database.initialize()
        version_despues = database.schema_version()
        if version_despues != version_antes:
            print(
                f"[esquema] Se aplicaron las migraciones "
                f"{version_antes + 1}-{version_despues} "
                f"(base: {database.path})."
            )
        if args.command == "schema-version":
            version = database.schema_version()
            print(f"Base: {database.path} (esquema {version})")
        else:
            repository = Repository(database)
            if args.command == "platform":
                repository.register_platform(
                    args.id,
                    args.name,
                    args.provider_type,
                    args.default_language,
                )
                print(f"Plataforma registrada: {args.id}")
            elif args.command == "site" and args.site_command == "add":
                repository.register_site(
                    args.id,
                    args.platform,
                    args.name,
                    args.url,
                    company_name=args.company,
                    country=args.country,
                    run_groups=args.group,
                    enabled=not args.disabled,
                )
                print(f"Sitio registrado: {args.id}")
            elif args.command == "site" and args.site_command == "list":
                sites = repository.list_sites(
                    enabled_only=args.enabled_only,
                    run_group=args.group,
                    needs_review_only=args.needs_review,
                )
                print(json.dumps(sites, ensure_ascii=False, indent=2))
            elif args.command == "site" and args.site_command == "set-enabled":
                updated = repository.set_site_enabled(
                    args.id, args.enabled
                )
                if not updated:
                    parser.error(f"No existe el sitio {args.id!r}.")
                state_text = "activo" if args.enabled else "pausado"
                print(f"Sitio {args.id}: {state_text}")
            elif args.command == "site" and args.site_command == "mark-reviewed":
                if args.all_needs_review:
                    pendientes = repository.list_sites(needs_review_only=True)
                    for sitio in pendientes:
                        repository.mark_site_reviewed(str(sitio["site_id"]))
                    print(
                        f"{len(pendientes)} sitio(s) marcados como revisados "
                        f"(rache de ceros reiniciado)."
                    )
                    for sitio in pendientes:
                        print(
                            f"  {sitio['site_id']} "
                            f"(plataforma={sitio['platform_id']}, "
                            f"ceros={sitio['consecutive_zero_runs']})"
                        )
                else:
                    if not repository.mark_site_reviewed(args.id):
                        parser.error(f"No existe el sitio {args.id!r}.")
                    print(f"Sitio {args.id}: revision marcada como resuelta.")
            elif args.command == "site" and args.site_command == "seed-cr":
                from jobpulse_v15.seed_ats import registrar_directorio

                stats = registrar_directorio(
                    repository,
                    args.platform or None,
                    enabled=not args.disabled,
                    dry_run=args.dry_run,
                )
                for site_id in stats["registrados"]:
                    print(f"Sitio registrado: {site_id}")
                for site_id, motivo in stats["omitidos"]:
                    print(f"Omitido: {site_id} ({motivo})")
                print(
                    f"[OK] {len(stats['registrados'])} registrado(s), "
                    f"{len(stats['omitidos'])} omitido(s) "
                    f"de {stats['tableros']} tablero(s)"
                    + (" [dry-run]" if stats.get("dry_run") else "")
                    + "."
                )
            elif args.command == "init-sources":
                _cmd_init_sources(repository, args)
            elif args.command == "init-areas":
                from jobpulse_v15 import areas as areas_mod

                with repository.database.connection() as connection:
                    stats = areas_mod.sembrar_taxonomia(connection)
                print(
                    f"[OK] Areas cargadas: {stats['areas']} area(s), "
                    f"{stats['reglas']} regla(s)."
                )
                if args.classify:
                    _cmd_areas_classify(repository, args)
            elif args.command == "taxonomy" and args.taxonomy_command == "curate":
                _cmd_taxonomia_curar(repository, args)
            elif args.command == "via" and args.via_command == "list":
                try:
                    _cmd_via_list(repository, args)
                except ValueError as exc:
                    parser.error(str(exc))
            elif args.command == "dominio" and args.dominio_command == "list":
                try:
                    _cmd_dominio_list(repository, args)
                except ValueError as exc:
                    parser.error(str(exc))
            elif args.command == "dominio" and args.dominio_command == "asignar":
                try:
                    _cmd_dominio_asignar(repository, args)
                except ValueError as exc:
                    parser.error(str(exc))
            elif args.command == "dominio" and args.dominio_command == "ofertas":
                try:
                    _cmd_dominio_ofertas(repository, args)
                except ValueError as exc:
                    parser.error(str(exc))
            elif args.command == "decision" and args.decision_command == "list":
                try:
                    _cmd_decision_list(repository, args)
                except ValueError as exc:
                    parser.error(str(exc))
            elif args.command == "decision" and args.decision_command == "sign":
                try:
                    _cmd_decision_sign(repository, args)
                except (ValueError, sqlite3.Error) as exc:
                    parser.error(str(exc))
            elif args.command == "pipeline" and args.pipeline_command == "etapas":
                _cmd_pipeline_etapas(repository, args)
            elif args.command == "areas" and args.areas_command == "list":
                from jobpulse_v15 import areas as areas_mod

                with repository.database.connection() as connection:
                    taxonomia = areas_mod.cargar_areas(connection)
                    conteo = areas_mod.conteo_por_area(connection)
                    perfil = sorted(areas_mod.areas_del_perfil(connection))
                print("%-20s %-42s %s" % ("codigo", "nombre", "vacantes"))
                for area in taxonomia:
                    print(
                        "%-20s %-42s %d"
                        % (
                            area["codigo"],
                            area["nombre"],
                            conteo.get(area["codigo"], 0),
                        )
                    )
                if perfil:
                    print("\nMarcadas en tu perfil: %s" % ", ".join(perfil))
                else:
                    print("\nTu perfil no marca ninguna area: se evalua todo.")
            elif args.command == "areas" and args.areas_command == "classify":
                _cmd_areas_classify(repository, args)
            elif args.command == "run" and args.run_command == "start":
                run_id = repository.start_run(args.kind, args.group)
                print(f"Corrida {run_id} iniciada.")
            elif args.command == "run" and args.run_command == "site-result":
                status = repository.record_site_result(
                    args.run_id,
                    args.site,
                    jobs_found=args.found,
                    jobs_valid=args.valid,
                    jobs_new=args.new,
                    jobs_duplicate=args.duplicates,
                    error_message=args.error,
                    review_after_zero_runs=args.review_after_zero_runs,
                )
                print(f"Resultado de {args.site}: {status}.")
            elif args.command == "run" and args.run_command == "finish":
                status = repository.finish_run(args.run_id, args.summary)
                print(f"Corrida {args.run_id} cerrada: {status}.")
            elif args.command == "run" and args.run_command == "show":
                run_data = repository.get_run(args.run_id)
                if run_data is None:
                    parser.error(f"No existe la corrida {args.run_id}.")
                print(json.dumps(run_data, ensure_ascii=False, indent=2))
            elif args.command == "run" and args.run_command == "list":
                print(json.dumps(
                    repository.list_runs(args.limit),
                    ensure_ascii=False,
                    indent=2,
                ))
            elif args.command == "quality" and args.quality_command == "report":
                print(
                    json.dumps(
                        repository.get_data_quality_summary(),
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            elif args.command == "quality" and args.quality_command == "duplicates":
                if not 1 <= args.limit <= 500:
                    parser.error("--limit debe estar entre 1 y 500.")
                print(
                    json.dumps(
                        repository.get_potential_duplicate_groups(args.limit),
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            elif args.command == "analysis" and args.analysis_command == "extract":
                try:
                    result = _extract_job_analysis(repository, args.job)
                except ValueError as exc:
                    parser.error(str(exc))
                print(json.dumps(result, ensure_ascii=False, indent=2))
            elif (
                args.command == "analysis"
                and args.analysis_command == "extract-pending"
            ):
                if not 1 <= args.limit <= 500:
                    parser.error("--limit debe estar entre 1 y 500.")
                try:
                    pending_jobs = repository.search_jobs(
                        review_reason="analysis_missing",
                        limit=args.limit,
                        include_manually_skipped=args.include_manually_skipped,
                    )
                except (ValueError, sqlite3.Error) as exc:
                    parser.error(str(exc))
                if args.dry_run:
                    print(
                        json.dumps(
                            {
                                "mode": "dry_run",
                                "pending": len(pending_jobs),
                                "jobs": [
                                    {
                                        "job_id": job["job_id"],
                                        "title": job.get("title"),
                                    }
                                    for job in pending_jobs
                                ],
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                else:
                    analyses = []
                    failures = []
                    skipped = []
                    for job in pending_jobs:
                        job_id = str(job["job_id"])
                        try:
                            if repository.get_current_analysis(job_id) is not None:
                                skipped.append(
                                    {
                                        "job_id": job_id,
                                        "reason": "analysis_created_after_queue_load",
                                    }
                                )
                                continue
                            analyses.append(_extract_job_analysis(repository, job_id))
                        except (ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "job_id": job_id,
                                    "title": job.get("title"),
                                    "error": str(exc),
                                }
                            )
                    print(
                        json.dumps(
                            {
                                "mode": "local",
                                "selected": len(pending_jobs),
                                "analyzed": len(analyses),
                                "skipped": skipped,
                                "failures": failures,
                                "analyses": analyses,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1
            elif args.command == "ingest" and args.ingest_command == "import-json":
                try:
                    with args.input.open("r", encoding="utf-8") as input_file:
                        payload = json.load(input_file)
                except OSError as exc:
                    parser.error(f"No se pudo leer {args.input}: {exc}")
                except json.JSONDecodeError as exc:
                    parser.error(
                        f"JSON invalido en {args.input}, linea {exc.lineno}: "
                        f"{exc.msg}"
                    )
                if isinstance(payload, dict):
                    offers = payload.get("offers")
                else:
                    offers = payload
                try:
                    result = IngestionService(repository).import_offers(
                        args.site, offers
                    )
                except IngestionError as exc:
                    parser.error(str(exc))
                except ValueError as exc:
                    parser.error(str(exc))
                print(json.dumps(result, ensure_ascii=False, indent=2))
            elif args.command == "scrape" and args.scrape_command == "workday":
                service = IngestionService(repository)
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_workday = (
                        site.get("platform_id", "").casefold() == "workday"
                        or config.get("adapter") == "workday"
                    )
                    if not is_workday:
                        parser.error(
                            f"El sitio {args.site!r} no esta registrado como Workday."
                        )
                    try:
                        result = service.fetch_and_import(
                            args.site,
                            lambda: WorkdayFetcher().fetch(
                                site,
                                pages=args.pages,
                                search_text=args.search_text,
                                skip_source_job_ids=(
                                    repository.list_skipped_source_job_ids(args.site)
                                ),
                                detalles_omitidos=detalles_conocidos_workday(
                                    repository, args.site
                                ),
                            ),
                            run_kind="workday",
                        )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold() == "workday"
                            or (site.get("site_config") or {}).get("adapter")
                            == "workday"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay tableros Workday habilitados para el grupo "
                            f"{args.group!r}."
                        )
                    fetcher = WorkdayFetcher()
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            result = service.fetch_and_import(
                                site_id,
                                lambda site=site, site_id=site_id: fetcher.fetch(
                                    site,
                                    pages=args.pages,
                                    search_text=args.search_text,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(
                                            site_id
                                        )
                                    ),
                                    detalles_omitidos=(
                                        detalles_conocidos_workday(
                                            repository, site_id
                                        )
                                    ),
                                ),
                                run_kind="workday",
                            )
                        except (IngestionError, ValueError) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1
            elif args.command == "scrape" and args.scrape_command == "greenhouse":
                service = IngestionService(repository)
                fetcher = GreenhouseFetcher()
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_greenhouse = (
                        site.get("platform_id", "").casefold() == "greenhouse"
                        or config.get("adapter") == "greenhouse"
                    )
                    if not is_greenhouse:
                        parser.error(
                            f"El sitio {args.site!r} no esta registrado como Greenhouse."
                        )
                    try:
                        result = service.fetch_and_import(
                            args.site,
                            lambda: fetcher.fetch(
                                site,
                                skip_source_job_ids=(
                                    repository.list_skipped_source_job_ids(args.site)
                                ),
                            ),
                            run_kind="greenhouse",
                        )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold() == "greenhouse"
                            or (site.get("site_config") or {}).get("adapter")
                            == "greenhouse"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay tableros Greenhouse habilitados para el grupo "
                            f"{args.group!r}."
                        )
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            result = service.fetch_and_import(
                                site_id,
                                lambda site=site, site_id=site_id: fetcher.fetch(
                                    site,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(
                                            site_id
                                        )
                                    ),
                                ),
                                run_kind="greenhouse",
                            )
                        except (IngestionError, ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1
            elif args.command == "scrape" and args.scrape_command == "ashby":
                service = IngestionService(repository)
                fetcher = AshbyFetcher()
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_ashby = (
                        site.get("platform_id", "").casefold() == "ashby"
                        or config.get("adapter") == "ashby"
                    )
                    if not is_ashby:
                        parser.error(
                            f"El sitio {args.site!r} no esta registrado como Ashby."
                        )
                    try:
                        result = service.fetch_and_import(
                            args.site,
                            lambda: fetcher.fetch(
                                site,
                                skip_source_job_ids=(
                                    repository.list_skipped_source_job_ids(args.site)
                                ),
                            ),
                            run_kind="ashby",
                        )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold() == "ashby"
                            or (site.get("site_config") or {}).get("adapter")
                            == "ashby"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay tableros Ashby habilitados para el grupo "
                            f"{args.group!r}."
                        )
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            result = service.fetch_and_import(
                                site_id,
                                lambda site=site, site_id=site_id: fetcher.fetch(
                                    site,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(
                                            site_id
                                        )
                                    ),
                                ),
                                run_kind="ashby",
                            )
                        except (IngestionError, ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1
            elif args.command == "scrape" and args.scrape_command == "lever":
                service = IngestionService(repository)
                fetcher = LeverFetcher()
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_lever = (
                        site.get("platform_id", "").casefold() == "lever"
                        or config.get("adapter") == "lever"
                    )
                    if not is_lever:
                        parser.error(
                            f"El sitio {args.site!r} no esta registrado como Lever."
                        )
                    try:
                        result = service.fetch_and_import(
                            args.site,
                            lambda: fetcher.fetch(
                                site,
                                skip_source_job_ids=(
                                    repository.list_skipped_source_job_ids(args.site)
                                ),
                            ),
                            run_kind="lever",
                        )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold() == "lever"
                            or (site.get("site_config") or {}).get("adapter")
                            == "lever"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay tableros Lever habilitados para el grupo "
                            f"{args.group!r}."
                        )
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            result = service.fetch_and_import(
                                site_id,
                                lambda site=site, site_id=site_id: fetcher.fetch(
                                    site,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(
                                            site_id
                                        )
                                    ),
                                ),
                                run_kind="lever",
                            )
                        except (IngestionError, ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1
            elif args.command == "scrape" and args.scrape_command == "recruitee":
                service = IngestionService(repository)
                fetcher = RecruiteeFetcher()
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_recruitee = (
                        site.get("platform_id", "").casefold() == "recruitee"
                        or config.get("adapter") == "recruitee"
                    )
                    if not is_recruitee:
                        parser.error(
                            f"El sitio {args.site!r} no esta registrado como Recruitee."
                        )
                    try:
                        result = service.fetch_and_import(
                            args.site,
                            lambda: fetcher.fetch(
                                site,
                                skip_source_job_ids=(
                                    repository.list_skipped_source_job_ids(args.site)
                                ),
                            ),
                            run_kind="recruitee",
                        )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold() == "recruitee"
                            or (site.get("site_config") or {}).get("adapter")
                            == "recruitee"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay tableros Recruitee habilitados para el grupo "
                            f"{args.group!r}."
                        )
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            result = service.fetch_and_import(
                                site_id,
                                lambda site=site, site_id=site_id: fetcher.fetch(
                                    site,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(
                                            site_id
                                        )
                                    ),
                                ),
                                run_kind="recruitee",
                            )
                        except (IngestionError, ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1
            elif args.command == "scrape" and args.scrape_command == "workable":
                service = IngestionService(repository)
                fetcher = WorkableFetcher()
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_workable = (
                        site.get("platform_id", "").casefold() == "workable"
                        or config.get("adapter") == "workable"
                    )
                    if not is_workable:
                        parser.error(
                            f"El sitio {args.site!r} no esta registrado como Workable."
                        )
                    try:
                        result = service.fetch_and_import(
                            args.site,
                            lambda: fetcher.fetch(
                                site,
                                skip_source_job_ids=(
                                    repository.list_skipped_source_job_ids(args.site)
                                ),
                            ),
                            run_kind="workable",
                        )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold() == "workable"
                            or (site.get("site_config") or {}).get("adapter")
                            == "workable"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay tableros Workable habilitados para el grupo "
                            f"{args.group!r}."
                        )
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            result = service.fetch_and_import(
                                site_id,
                                lambda site=site, site_id=site_id: fetcher.fetch(
                                    site,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(
                                            site_id
                                        )
                                    ),
                                ),
                                run_kind="workable",
                            )
                        except (IngestionError, ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1
            elif args.command == "scrape" and args.scrape_command == "successfactors":
                service = IngestionService(repository)
                fetcher = SuccessFactorsFetcher()
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_successfactors = (
                        site.get("platform_id", "").casefold() == "successfactors"
                        or config.get("adapter") == "successfactors"
                    )
                    if not is_successfactors:
                        parser.error(
                            f"El sitio {args.site!r} no esta registrado como "
                            f"SuccessFactors."
                        )
                    try:
                        result = service.fetch_and_import(
                            args.site,
                            lambda: fetcher.fetch(
                                site,
                                skip_source_job_ids=(
                                    repository.list_skipped_source_job_ids(args.site)
                                ),
                            ),
                            run_kind="successfactors",
                        )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold()
                            == "successfactors"
                            or (site.get("site_config") or {}).get("adapter")
                            == "successfactors"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay portales SuccessFactors habilitados para el "
                            f"grupo {args.group!r}."
                        )
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            result = service.fetch_and_import(
                                site_id,
                                lambda site=site, site_id=site_id: fetcher.fetch(
                                    site,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(
                                            site_id
                                        )
                                    ),
                                ),
                                run_kind="successfactors",
                            )
                        except (IngestionError, ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1

            # === ANE (browser, barrido por fecha) ===
            elif args.command == "scrape" and args.scrape_command == "ane":
                service = IngestionService(repository)
                fetcher = AneFetcher()
                db_path = repository.database.path
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_ane = (
                        site.get("platform_id", "").casefold() == "ane"
                        or config.get("adapter") == "ane"
                    )
                    if not is_ane:
                        parser.error(f"El sitio {args.site!r} no esta registrado como ANE.")
                    try:
                        if args.revisitar:
                            # Re-barrido de DETALLE: vuelve a bajar los avisos
                            # ya guardados (por su URL) para que su texto sea el
                            # de la fuente con el parser actual.
                            registros = repository.list_source_records(
                                args.site, limit=args.limite
                            )
                            result = service.fetch_and_import(
                                args.site,
                                lambda: fetcher.fetch_detalles_conocidos(
                                    site,
                                    source_jobs=registros,
                                    port=args.port,
                                ),
                                run_kind="ane",
                            )
                        else:
                            result = service.fetch_and_import(
                                args.site,
                                lambda: fetcher.fetch(
                                    site,
                                    pages=args.pages,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(args.site)
                                    ),
                                    port=args.port,
                                    dias=args.dias,
                                ),
                                run_kind="ane",
                            )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold() == "ane"
                            or (site.get("site_config") or {}).get("adapter") == "ane"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay sitios ANE habilitados para el grupo {args.group!r}."
                        )
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            if args.revisitar:
                                registros = repository.list_source_records(
                                    site_id, limit=args.limite
                                )
                                result = service.fetch_and_import(
                                    site_id,
                                    lambda site=site, site_id=site_id, registros=registros:
                                    fetcher.fetch_detalles_conocidos(
                                        site,
                                        source_jobs=registros,
                                        port=args.port,
                                    ),
                                    run_kind="ane",
                                )
                            else:
                                result = service.fetch_and_import(
                                    site_id,
                                    lambda site=site, site_id=site_id: fetcher.fetch(
                                        site,
                                        pages=args.pages,
                                        skip_source_job_ids=(
                                            repository.list_skipped_source_job_ids(site_id)
                                        ),
                                        port=args.port,
                                        dias=args.dias,
                                    ),
                                    run_kind="ane",
                                )
                        except (IngestionError, ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1

            # === CINDE Jobs (API GraphQL, sin browser) ===
            elif args.command == "scrape" and args.scrape_command == "cinde":
                service = IngestionService(repository)
                fetcher = CindeFetcher()
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_cinde = (
                        site.get("platform_id", "").casefold() == "cinde"
                        or config.get("adapter") == "cinde"
                    )
                    if not is_cinde:
                        parser.error(f"El sitio {args.site!r} no esta registrado como CINDE.")
                    try:
                        result = service.fetch_and_import(
                            args.site,
                            lambda: fetcher.fetch(
                                site,
                                pages=args.pages,
                                skip_source_job_ids=(
                                    repository.list_skipped_source_job_ids(args.site)
                                ),
                            ),
                            run_kind="cinde",
                        )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold() == "cinde"
                            or (site.get("site_config") or {}).get("adapter") == "cinde"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay sitios CINDE habilitados para el grupo {args.group!r}."
                        )
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            result = service.fetch_and_import(
                                site_id,
                                lambda site=site, site_id=site_id: fetcher.fetch(
                                    site,
                                    pages=args.pages,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(site_id)
                                    ),
                                ),
                                run_kind="cinde",
                            )
                        except (IngestionError, ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1

            # === Procomer (API REST) ===
            elif args.command == "scrape" and args.scrape_command == "procomer":
                service = IngestionService(repository)
                fetcher = ProcomerFetcher()
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_procomer = (
                        site.get("platform_id", "").casefold() == "procomer"
                        or config.get("adapter") == "procomer"
                    )
                    if not is_procomer:
                        parser.error(f"El sitio {args.site!r} no esta registrado como Procomer.")
                    try:
                        result = service.fetch_and_import(
                            args.site,
                            lambda: fetcher.fetch(
                                site,
                                pages=args.pages,
                                search_text=args.search_text,
                                skip_source_job_ids=(
                                    repository.list_skipped_source_job_ids(args.site)
                                ),
                            ),
                            run_kind="procomer",
                        )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold() == "procomer"
                            or (site.get("site_config") or {}).get("adapter") == "procomer"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay sitios Procomer habilitados para el grupo {args.group!r}."
                        )
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            result = service.fetch_and_import(
                                site_id,
                                lambda site=site, site_id=site_id: fetcher.fetch(
                                    site,
                                    pages=args.pages,
                                    search_text=args.search_text,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(site_id)
                                    ),
                                ),
                                run_kind="procomer",
                            )
                        except (IngestionError, ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1

            # === LinkedIn (browser, búsqueda por término) ===
            elif args.command == "scrape" and args.scrape_command == "linkedin":
                service = IngestionService(repository)
                fetcher = LinkedInFetcher()
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_linkedin = (
                        site.get("platform_id", "").casefold() == "linkedin"
                        or config.get("adapter") == "linkedin"
                    )
                    if not is_linkedin:
                        parser.error(f"El sitio {args.site!r} no esta registrado como LinkedIn.")
                    try:
                        result = service.fetch_and_import(
                            args.site,
                            lambda: fetcher.fetch(
                                site,
                                pages=args.pages,
                                skip_source_job_ids=(
                                    repository.list_skipped_source_job_ids(args.site)
                                ),
                                port=args.port,
                            ),
                            run_kind="linkedin",
                        )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold() == "linkedin"
                            or (site.get("site_config") or {}).get("adapter") == "linkedin"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay sitios LinkedIn habilitados para el grupo {args.group!r}."
                        )
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            result = service.fetch_and_import(
                                site_id,
                                lambda site=site, site_id=site_id: fetcher.fetch(
                                    site,
                                    pages=args.pages,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(site_id)
                                    ),
                                    port=args.port,
                                ),
                                run_kind="linkedin",
                            )
                        except (IngestionError, ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1

            # === Indeed (browser, búsqueda por término) ===
            elif args.command == "scrape" and args.scrape_command == "indeed":
                service = IngestionService(repository)
                fetcher = IndeedFetcher()
                if args.site is not None:
                    site = repository.get_site(args.site)
                    if site is None:
                        parser.error(f"No existe el sitio {args.site!r}.")
                    config = site.get("site_config") or {}
                    is_indeed = (
                        site.get("platform_id", "").casefold() == "indeed"
                        or config.get("adapter") == "indeed"
                    )
                    if not is_indeed:
                        parser.error(f"El sitio {args.site!r} no esta registrado como Indeed.")
                    try:
                        result = service.fetch_and_import(
                            args.site,
                            lambda: fetcher.fetch(
                                site,
                                pages=args.pages,
                                skip_source_job_ids=(
                                    repository.list_skipped_source_job_ids(args.site)
                                ),
                                port=args.port,
                            ),
                            run_kind="indeed",
                        )
                    except (IngestionError, ValueError, sqlite3.Error) as exc:
                        parser.error(str(exc))
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    sites = [
                        site
                        for site in repository.select_sites(args.group)
                        if (
                            site.get("platform_id", "").casefold() == "indeed"
                            or (site.get("site_config") or {}).get("adapter") == "indeed"
                        )
                    ]
                    if not sites:
                        parser.error(
                            f"No hay sitios Indeed habilitados para el grupo {args.group!r}."
                        )
                    results = []
                    failures = []
                    for site in sites:
                        site_id = site["site_id"]
                        try:
                            result = service.fetch_and_import(
                                site_id,
                                lambda site=site, site_id=site_id: fetcher.fetch(
                                    site,
                                    pages=args.pages,
                                    skip_source_job_ids=(
                                        repository.list_skipped_source_job_ids(site_id)
                                    ),
                                    port=args.port,
                                ),
                                run_kind="indeed",
                            )
                        except (IngestionError, ValueError, sqlite3.Error) as exc:
                            failures.append(
                                {
                                    "site_id": site_id,
                                    "run_id": (
                                        exc.run_id
                                        if isinstance(exc, IngestionError)
                                        else None
                                    ),
                                    "error": str(exc),
                                }
                            )
                            continue
                        results.append({"site_id": site_id, **result})
                    print(
                        json.dumps(
                            {
                                "mode": "group",
                                "group": args.group,
                                "sites_selected": len(sites),
                                "results": results,
                                "failures": failures,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    if failures:
                        command_exit_code = 1

            elif args.command == "search":
                levels = ["required"]
                if args.include_preferred:
                    levels.append("preferred")
                if args.include_inferred:
                    levels.append("inferred")
                if args.include_ambiguous:
                    levels.append("ambiguous")
                filters = {
                    key: value
                    for key, value in {
                        "country": args.country,
                        "region": args.region,
                        "city": args.city,
                        "work_mode": args.work_mode,
                        "employment_type": args.employment_type,
                        "schedule": args.schedule,
                        "salary_currency": args.salary_currency,
                        "salary_period": args.salary_period,
                        "posting_language": args.posting_language,
                    }.items()
                    if value is not None
                }
                try:
                    jobs = repository.search_jobs(
                        text=args.text,
                        requirements=args.requirement,
                        filters=filters,
                        requirement_levels=levels,
                        limit=args.limit,
                        include_manually_skipped=args.include_manually_skipped,
                        needs_review_only=args.needs_review,
                        review_reason=args.review_reason,
                        solo_requisitos_obligatorios=(
                            args.solo_requisitos_obligatorios
                        ),
                        sort_by=args.sort_by,
                        published_from=args.published_from,
                        published_to=args.published_to,
                        salary_at_least=args.salary_at_least,
                        salary_at_most=args.salary_at_most,
                    )
                except ValueError as exc:
                    parser.error(str(exc))
                if args.format == "csv" or args.profile_compatibility:
                    comparisons = repository.compare_jobs_to_candidate_profile(jobs)
                    for job in jobs:
                        status = repository.candidate_profile_status(
                            comparisons[job["job_id"]]
                        )
                        job["profile_compatibility"] = (
                            PROFILE_COMPATIBILITY_LABELS[status]
                        )
                    if args.profile_compatibility:
                        jobs = [
                            job
                            for job in jobs
                            if repository.candidate_profile_status(
                                comparisons[job["job_id"]]
                            )
                            == args.profile_compatibility
                        ]
                if args.format == "csv":
                    output = io.StringIO(newline="")
                    write_job_search_csv(output, jobs)
                    print(output.getvalue(), end="")
                else:
                    print(json.dumps(jobs, ensure_ascii=False, indent=2))
            elif (
                args.command == "location"
                and args.location_command == "normalize-workday"
            ):
                try:
                    records = repository.list_workday_location_records(args.site)
                except ValueError as exc:
                    parser.error(str(exc))
                report: dict[str, Any] = {
                    "mode": "apply" if args.apply else "dry_run",
                    "records_scanned": len(records),
                    "updates": [],
                    "skipped_existing": 0,
                    "skipped_unrecognized": 0,
                    "skipped_conflicting_sources": 0,
                }
                updates_by_job: dict[str, dict[str, str | None]] = {}
                conflicts: set[str] = set()
                # Ciudades guardadas que no pueden ser un lugar (firma del
                # parser viejo): se corrigen en vez de conservarse.
                corregir_ciudad: set[str] = set()
                for record in records:
                    basura = ciudad_es_basura(record["city"])
                    if record["city"] and record["region"] and not basura:
                        report["skipped_existing"] = (
                            int(report["skipped_existing"]) + 1
                        )
                        continue
                    raw_payload = record["raw_payload"]
                    if not isinstance(raw_payload, dict):
                        report["skipped_unrecognized"] = (
                            int(report["skipped_unrecognized"]) + 1
                        )
                        continue
                    detail = raw_payload.get("detail")
                    info = (
                        detail.get("jobPostingInfo")
                        if isinstance(detail, dict)
                        else None
                    )
                    listing = raw_payload.get("listing")
                    location_text = (
                        info.get("location")
                        if isinstance(info, dict)
                        else None
                    )
                    if not isinstance(location_text, str) or not location_text.strip():
                        location_text = (
                            listing.get("locationsText")
                            if isinstance(listing, dict)
                            else None
                        )
                    if not isinstance(location_text, str) or not location_text.strip():
                        location_text = record["location_raw"]
                    config = record["site_config"]
                    country = record["site_country"] or "CR"
                    country_query = (
                        config.get("country_query", "Costa Rica")
                        if isinstance(config, dict)
                        else "Costa Rica"
                    )
                    if not isinstance(country_query, str):
                        country_query = "Costa Rica"
                    normalized = WorkdayFetcher.normalize_location(
                        location_text if isinstance(location_text, str) else "",
                        country,
                        country_query,
                        descripcion=record.get("description_raw"),
                        work_mode=record.get("work_mode"),
                    )
                    city_update = (
                        normalized["city"]
                        if (not record["city"] or basura)
                        else None
                    )
                    region_update = (
                        normalized["region"] if not record["region"] else None
                    )
                    if (
                        city_update is None
                        and region_update is None
                        and not basura
                    ):
                        report["skipped_unrecognized"] = (
                            int(report["skipped_unrecognized"]) + 1
                        )
                        continue
                    city = (
                        normalized["city"]
                        if basura
                        else (record["city"] or city_update)
                    )
                    region = record["region"] or region_update
                    job_id = record["job_id"]
                    proposed = {"city": city, "region": region}
                    previous = updates_by_job.get(job_id)
                    if previous is not None and previous != proposed:
                        conflicts.add(job_id)
                    else:
                        if basura:
                            corregir_ciudad.add(job_id)
                        updates_by_job[job_id] = proposed

                for job_id, normalized in updates_by_job.items():
                    if job_id in conflicts:
                        report["skipped_conflicting_sources"] = (
                            int(report["skipped_conflicting_sources"]) + 1
                        )
                        continue
                    corregir = job_id in corregir_ciudad
                    update: dict[str, str | None | bool] = {
                        "job_id": job_id,
                        **normalized,
                    }
                    if corregir:
                        update["replace_city"] = True
                    if args.apply:
                        update["updated"] = repository.update_missing_job_location(
                            job_id,
                            city=normalized["city"],
                            region=normalized["region"],
                            replace_city=corregir,
                        )
                    report["updates"].append(update)
                if corregir_ciudad:
                    report["corrected_cities"] = len(corregir_ciudad)
                print(json.dumps(report, ensure_ascii=False, indent=2))
            elif args.command == "location" and args.location_command == "normalize":
                # Backfill con el catalogo geografico compartido: completa lo
                # que falta y corrige lo que el catalogo reconoce como
                # equivocado (basura del parser viejo, regiones del
                # normalizador legacy).
                records = repository.list_location_records(args.platform)
                report = {
                    "mode": "apply" if args.apply else "dry_run",
                    "records_scanned": len(records),
                    "updates": [],
                    "filled_city": 0,
                    "filled_region": 0,
                    "corrected_city": 0,
                    "corrected_region": 0,
                    "skipped_unchanged": 0,
                    "skipped_no_location": 0,
                }
                seen: set[str] = set()
                for record in records:
                    job_id = record["job_id"]
                    if job_id in seen:
                        continue
                    seen.add(job_id)
                    country = (record["country"] or "").strip().casefold()
                    if country not in {"cr", "cri"}:
                        report["skipped_no_location"] += 1
                        continue
                    location_raw = record["location_raw"] or ""
                    if not location_raw.strip():
                        report["skipped_no_location"] += 1
                        continue
                    resuelto = resolver_direccion(
                        location_raw,
                        descripcion=record["description_raw"],
                        work_mode=record["work_mode"],
                        empresa=record.get("company"),
                    )
                    city_actual = record["city"]
                    region_actual = record["region"]
                    ciudad_basura = ciudad_es_basura(
                        city_actual, region_actual, record.get("company")
                    )
                    canonica = nombre_canonico(city_actual) if city_actual else None
                    if ciudad_basura:
                        city = resuelto["city"]
                    elif resuelto["city"] and (
                        not city_actual
                        or canonica is None
                        or canonica != city_actual
                    ):
                        city = resuelto["city"]
                    else:
                        city = city_actual
                    region = resuelto["region"] or region_actual
                    if city == city_actual and region == region_actual:
                        report["skipped_unchanged"] += 1
                        continue
                    if not city_actual and city:
                        report["filled_city"] += 1
                    elif city != city_actual:
                        report["corrected_city"] += 1
                    if not region_actual and region:
                        report["filled_region"] += 1
                    elif region != region_actual:
                        report["corrected_region"] += 1
                    update = {
                        "job_id": job_id,
                        "platform_id": record["platform_id"],
                        "location_raw": location_raw,
                        "city_before": city_actual,
                        "city": city,
                        "region_before": region_actual,
                        "region": region,
                    }
                    if args.apply:
                        update["updated"] = repository.set_job_location(
                            job_id, city=city, region=region
                        )
                    report["updates"].append(update)
                print(json.dumps(report, ensure_ascii=False, indent=2))
            elif args.command == "enrich" and args.enrich_command == "work-mode":
                # Backfill de la modalidad con la REGLA determinista: la marca
                # literal del aviso ("#LI-Híbrido", "Working Conditions:
                # Remote / Work-from-home") se aplica sin llamar a la IA.
                # Solo RELENA huecos: nunca sobreescribe una modalidad ya
                # conocida ni una editada a mano.
                from jobpulse_v15.ia_enrichment import work_mode_por_patrones

                records = repository.list_work_mode_records(args.platform)
                if args.limit and args.limit > 0:
                    records = records[: args.limit]
                report = {
                    "mode": "apply" if args.apply else "dry_run",
                    "records_scanned": len(records),
                    "detected": 0,
                    "updated": 0,
                    "without_mark": 0,
                    "by_work_mode": {},
                    "updates": [],
                }
                seen: set[str] = set()
                for record in records:
                    job_id = record["job_id"]
                    if job_id in seen:
                        continue
                    seen.add(job_id)
                    modalidad = work_mode_por_patrones(
                        record["description_raw"],
                        record["requirements_raw"],
                        record["title"],
                    )
                    if not modalidad:
                        report["without_mark"] += 1
                        continue
                    report["detected"] += 1
                    report["by_work_mode"][modalidad] = (
                        report["by_work_mode"].get(modalidad, 0) + 1
                    )
                    update = {
                        "job_id": job_id,
                        "platform_id": record["platform_id"],
                        "work_mode_before": record["work_mode"],
                        "work_mode": modalidad,
                    }
                    if args.apply:
                        update["updated"] = repository.set_job_work_mode(
                            job_id, modalidad
                        )
                        if update["updated"]:
                            report["updated"] += 1
                    report["updates"].append(update)
                print(json.dumps(report, ensure_ascii=False, indent=2))
            elif args.command == "enrich" and args.enrich_command == "posting-language":
                # Backfill del IDIOMA DEL AVISO con la REGLA determinista: se
                # cuenta el texto (palabras funcionales, sin IA). Es el dato
                # que aplica la REGLA de requisitos de idioma del matching:
                # el aviso esta escrito en el idioma que hay que poder
                # trabajar, salvo que el aviso pida otro(s).
                from jobpulse_v15.idiomas import detectar_idioma_del_aviso

                records = repository.list_posting_language_records(args.platform)
                if args.limit and args.limit > 0:
                    records = records[: args.limit]
                report = {
                    "mode": "apply" if args.apply else "dry_run",
                    "records_scanned": len(records),
                    "detected": 0,
                    "updated": 0,
                    "undetermined": 0,
                    "by_language": {},
                    "updates": [],
                }
                seen: set[str] = set()
                for record in records:
                    job_id = record["job_id"]
                    if job_id in seen:
                        continue
                    seen.add(job_id)
                    idioma = detectar_idioma_del_aviso(
                        record["title"],
                        record["description_raw"],
                        record["requirements_raw"],
                    )
                    if idioma == "undetermined":
                        report["undetermined"] += 1
                        continue
                    report["detected"] += 1
                    report["by_language"][idioma] = (
                        report["by_language"].get(idioma, 0) + 1
                    )
                    update = {
                        "job_id": job_id,
                        "platform_id": record["platform_id"],
                        "posting_language_before": record["posting_language"],
                        "posting_language": idioma,
                    }
                    if args.apply:
                        update["updated"] = repository.set_job_posting_language(
                            job_id, idioma
                        )
                        if update["updated"]:
                            report["updated"] += 1
                    report["updates"].append(update)
                print(json.dumps(report, ensure_ascii=False, indent=2))
            elif args.command == "enrich" and args.enrich_command == "profile-canonico":
                # CAPA B: los hechos del perfil necesitan codigo canonico
                # (misma regla que los requisitos). Sin el, el motor ignora
                # el perfil y las vacantes salen sin requisitos.
                pendientes = repository.list_candidate_profile_facts()
                sin_codigo = [
                    hecho
                    for hecho in pendientes
                    if hecho.get("category")
                    in ("skill", "language", "license", "education", "experience")
                    and not hecho.get("codigo_canonico")
                ]
                report = {
                    "mode": "apply" if args.apply else "dry_run",
                    "facts_total": len(pendientes),
                    "facts_sin_codigo": len(sin_codigo),
                    "updated": 0,
                    "pendientes": [
                        {
                            "category": hecho.get("category"),
                            "value_code": hecho.get("value_code"),
                        }
                        for hecho in sin_codigo
                    ],
                }
                if args.apply:
                    report["updated"] = repository.backfill_candidate_profile_canonico()
                print(json.dumps(report, ensure_ascii=False, indent=2))
            elif (
                args.command == "enrich"
                and args.enrich_command == "requirements-canonico"
            ):
                # La taxonomia CRECE (migraciones 017/019/020): los
                # requisitos ya guardados se quedan con el codigo viejo (o sin
                # codigo) y el motor los IGNORA en silencio. Este backfill
                # (idempotente, solo NULL) los vuelve comparables.
                with repository.database.connection() as connection:
                    pendientes = connection.execute(
                        """
                        SELECT r.category, r.value_code, COUNT(*) n
                        FROM job_requirements AS r
                        WHERE r.codigo_canonico IS NULL
                        GROUP BY r.category, r.value_code
                        ORDER BY n DESC
                        """
                    ).fetchall()
                report = {
                    "mode": "apply" if args.apply else "dry_run",
                    "requisitos_sin_codigo": sum(fila["n"] for fila in pendientes),
                    "combinaciones": len(pendientes),
                    "updated": 0,
                    "pendientes": [
                        {
                            "category": fila["category"],
                            "value_code": fila["value_code"],
                            "n": fila["n"],
                        }
                        for fila in pendientes
                    ],
                }
                if args.apply:
                    resultado = repository.backfill_requirements_canonico()
                    report["updated"] = resultado["actualizados"]
                    report["revisados"] = resultado["revisados"]
                    report["sin_concepto"] = resultado["sin_concepto"]
                print(json.dumps(report, ensure_ascii=False, indent=2))
            elif (
                args.command == "enrich"
                and args.enrich_command == "requirements-source"
            ):
                # El texto del aviso no lo dice todo: las competencias y los
                # idiomas que PIDE vienen en `jobs.skills` / `jobs.languages`.
                # Sin integrarlos, muchos avisos no tienen NINGUN requisito
                # comparable con el perfil (banda `sin_datos`).
                _cmd_enrich_requirements_source(repository, args)
            # === viabilidad (ajuste tecnico) ===
            elif args.command == "viabilidad":
                try:
                    _cmd_viabilidad(repository, args)
                except ValueError as exc:
                    parser.error(str(exc))
            # === postulaciones (estado del proceso) ===
            elif args.command == "postulaciones":
                if args.postulaciones_command == "correo":
                    _cmd_postulaciones_correo(repository, args)
                elif args.postulaciones_command == "workday":
                    _cmd_postulaciones_workday(repository, args)
                elif args.postulaciones_command == "list":
                    filas = repository.listar_postulaciones(estado=args.estado)
                    if args.format == "csv":
                        import csv as csv_mod

                        campos = [
                            "job_id",
                            "estado",
                            "estado_texto",
                            "sin_respuesta",
                            "portal",
                            "ultima_fecha",
                            "title",
                            "company",
                        ]
                        buffer = io.StringIO(newline="")
                        escritor = csv_mod.DictWriter(
                            buffer, fieldnames=campos, extrasaction="ignore"
                        )
                        escritor.writeheader()
                        for fila in filas:
                            escritor.writerow(fila)
                        print(buffer.getvalue(), end="")
                    else:
                        print(json.dumps(filas, ensure_ascii=False, indent=2))
            # === credenciales ===
            elif args.command == "credenciales":
                if args.cred_command == "list":
                    if args.resumen:
                        print(json.dumps(resumen(), ensure_ascii=False, indent=2))
                    else:
                        sitios = lista_sitios_login()
                        if args.solo_faltantes:
                            sitios = [s for s in sitios if not s["tiene_credencial"]]
                        print(json.dumps(sitios, ensure_ascii=False, indent=2))
                elif args.cred_command == "resumen":
                    print(json.dumps(resumen(), ensure_ascii=False, indent=2))
                elif args.cred_command == "set":
                    auto = args.auto == "on"
                    reg = upsert_credencial(
                        args.empresa, args.usuario, args.password,
                        url=args.url, auto_login=auto, nota=args.nota,
                        sso=args.sso or "", card_sel=args.card_sel, loc_sel=args.loc_sel
                    )
                    print(json.dumps(reg, ensure_ascii=False, indent=2))
                elif args.cred_command == "del":
                    ok = borrar_credencial(args.empresa)
                    print(json.dumps({"empresa": args.empresa, "borrado": ok}, ensure_ascii=False))
                elif args.cred_command == "auto":
                    ok = marcar_auto_login(args.empresa, args.estado == "on")
                    print(json.dumps({"empresa": args.empresa, "auto_login": args.estado, "ok": ok}, ensure_ascii=False))
                elif args.cred_command == "add-site":
                    reg = agregar_sitio_login(
                        args.empresa, url=args.url, motivo=args.motivo,
                        grupo=args.grupo, obligatorio=args.obligatorio,
                        card_sel=args.card_sel, loc_sel=args.loc_sel
                    )
                    print(json.dumps(reg, ensure_ascii=False, indent=2))
                elif args.cred_command == "rm-site":
                    reg = quitar_sitio_login(args.empresa)
                    print(json.dumps(reg, ensure_ascii=False, indent=2))
            # === login manual ===
            elif args.command == "login":
                from jobpulse_v15.browser_manager import BraveManager
                sitios = lista_sitios_login()
                print("\n== SESIONES DE NAVEGADOR DE JOB PULSE CR v1.5 ==")
                print("Por defecto el login lo haces A MANO en tu Brave. Para los sitios\n"
                      "que exigen password puedes guardar tu credencial localmente:\n"
                      "  jobpulse-v15 credenciales set --empresa \"Empresa\" --usuario X --password Y\n"
                      "  (o --sso google para Indeed/LinkedIn)\n")
                for s in sitios:
                    est = ("PENDIENTE: " + (s.get("pendiente") or "")
                           if s.get("pendiente")
                           else ("recomendado" if s.get("recomendado") else "configurado"))
                    print(f"  [{est}] {s['empresa']} — {s.get('url','')}")
                    if s.get("porque"):
                        print(f"      {s['porque'][:150]}")
                if not any(s.get("pendiente") for s in sitios):
                    print("\nSin pendientes bloqueantes. Los 'recomendados' (Indeed) "
                          "suman cobertura si los activas.")
                if args.list:
                    return command_exit_code

                print("\nSe abrira cada sitio en TU Brave (pestaña en tu sesion viva).")
                print("Logueate con tu cuenta normal y vuelve aqui para confirmar.\n")
                for s in sitios:
                    url = s.get("url") or ""
                    if not url:
                        continue
                    mgr = BraveManager()
                    try:
                        mgr.start_brave()
                        import webbrowser
                        webbrowser.open(url)
                        print(f">> {s['empresa']}: {url}")
                        r = input("   Logueado/con sesion activa? [s]=resuelto "
                                  "[v]=verificar [n]=sigue pendiente "
                                  "[enter]=siguiente: ").strip().lower()
                        if r == "s" and s.get("pendiente"):
                            from jobpulse_v15.credenciales import quitar_pendiente
                            quitar_pendiente(s["empresa"])
                            print("   pendiente resuelto ✓")
                        elif r == "n":
                            print("   queda pendiente (se reintentara en la proxima corrida)")
                        elif r == "v":
                            # TODO: verificar_sesion
                            print("   verificar: (pendiente implementar)")
                    finally:
                        mgr.stop_brave()
                print("\nListo. La proxima corrida reusa estas sesiones.")

    return command_exit_code


if __name__ == "__main__":
    raise SystemExit(main())
