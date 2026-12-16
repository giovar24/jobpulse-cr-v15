"""Sonda 429 de Workday: comprueba si la IP ya puede volver a barrer.

Solo lectura: UNA peticion de listado (`POST /jobs`, limit=1) por sitio, con el
mismo UA y endpoint que el fetcher real. No ingesta avisos ni escribe en la BD
(abre la base en modo solo lectura, sin migraciones).

Uso:
  python -X utf8 tools\\sonda_workday_429.py                # solo sitios en error
  python -X utf8 tools\\sonda_workday_429.py --todos        # todos los Workday
  python -X utf8 tools\\sonda_workday_429.py --sitio workday-roche
  python -X utf8 tools\\sonda_workday_429.py --limite 5 --espera 2

Codigos de salida:
  0 = todos HTTP 200  -> IP limpia: se puede re-barrer Workday
  2 = algun HTTP 429  -> IP castigada: NO reintentar hoy (esperar a que se
                         enfríe o cambiar de IP; insistir alarga el castigo)
  1 = otro error (red, URL invalida, BD ausente)

Medido 2026-12-16 (ver docs/SCRAPING.md, seccion "Rate limit de Workday"): el
429 tiene DOS capas — una global por IP y umbral propio por tenant — asi que
una sonda que toca UNA vez cada tenant distingue "IP castigada" de "tenant
concreto bloqueado".
"""
import argparse
import json
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from jobpulse_v15.db import Database
from jobpulse_v15.workday import WorkdayFetcher

#: Mismo UA que el fetcher real (workday._request_json).
UA = "JobPulse-CR-v1.5"


def sitios_a_sondear(
    db_path: Path, *, todos: bool, sitios: list[str], limite: int | None
) -> list[sqlite3.Row]:
    """Filas site_id/base_url/site_config_json/health_status (solo lectura)."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        if sitios:
            placeholders = ",".join("?" for _ in sitios)
            filas = list(con.execute(
                f"""
                SELECT site_id, base_url, site_config_json, health_status
                FROM source_sites
                WHERE platform_id = 'workday' AND site_id IN ({placeholders})
                ORDER BY site_id
                """,
                tuple(sitios),
            ))
            encontrados = {f["site_id"] for f in filas}
            faltantes = [s for s in sitios if s not in encontrados]
            if faltantes:
                raise SystemExit(
                    "No existen (o no son Workday): " + ", ".join(faltantes)
                )
        elif todos:
            filas = list(con.execute(
                """
                SELECT site_id, base_url, site_config_json, health_status
                FROM source_sites
                WHERE platform_id = 'workday'
                ORDER BY site_id
                """
            ))
        else:
            filas = list(con.execute(
                """
                SELECT site_id, base_url, site_config_json, health_status
                FROM source_sites
                WHERE platform_id = 'workday' AND health_status = 'error'
                ORDER BY site_id
                """
            ))
    finally:
        con.close()
    if limite is not None:
        filas = filas[:limite]
    return filas


def sondear(fila: sqlite3.Row, *, timeout: float) -> tuple[object, str]:
    """1 peticion de listado. Devuelve (codigo_http_o_etiqueta, detalle)."""
    tenant, cluster, board = WorkdayFetcher._parse_board_url(fila["base_url"])
    config = json.loads(fila["site_config_json"] or "{}")
    query = config.get("search_text") or "Costa Rica"
    url = (
        f"https://{tenant}.{cluster}.myworkdayjobs.com"
        f"/wday/cxs/{tenant}/{board}/jobs"
    )
    body = json.dumps(
        {"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": query}
    ).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": UA,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, ""
    except urllib.error.HTTPError as exc:
        detalle = ""
        if exc.code == 429:
            retry_after = exc.headers.get("Retry-After")
            if retry_after:
                detalle = f"Retry-After={retry_after}"
        return exc.code, detalle
    except Exception as exc:  # noqa: BLE001 - la sonda reporta, no decide
        return "ERROR", str(exc)[:80]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sonda 429 de Workday (solo lectura, 1 peticion por sitio)."
    )
    parser.add_argument("--todos", action="store_true",
                        help="sondear todos los tableros Workday, no solo los de error")
    parser.add_argument("--sitio", action="append", default=[],
                        metavar="SITE_ID", help="sondear solo ese sitio (repetible)")
    parser.add_argument("--limite", type=int, default=None, metavar="N",
                        help="sondear como maximo N sitios")
    parser.add_argument("--espera", type=float, default=1.5, metavar="SEG",
                        help="segundos entre peticiones (por defecto 1.5)")
    parser.add_argument("--timeout", type=float, default=20.0, metavar="SEG",
                        help="timeout por peticion (por defecto 20)")
    args = parser.parse_args(argv)

    db = Database()
    if not db.path.is_file():
        print(f"No existe la base: {db.path}", file=sys.stderr)
        return 1
    try:
        filas = sitios_a_sondear(
            db.path, todos=args.todos, sitios=args.sitio, limite=args.limite
        )
    except SystemExit as exc:
        print(exc, file=sys.stderr)
        return 1
    if not filas:
        print("No hay sitios Workday que sondear (¿ninguno en error?).")
        return 0

    print(f"sonda Workday: {len(filas)} sitio(s), 1 peticion de listado c/u\n")
    resultados: dict[str, object] = {}
    for indice, fila in enumerate(filas):
        try:
            codigo, detalle = sondear(fila, timeout=args.timeout)
        except ValueError as exc:  # URL invalida en la BD
            codigo, detalle = "URL-INVALIDA", str(exc)[:80]
        resultados[fila["site_id"]] = codigo
        marca = fila["health_status"] or "-"
        extra = f" ({detalle})" if detalle else ""
        print(f"  {fila['site_id']:34s} salud={marca:8s} -> HTTP {codigo}{extra}")
        if indice + 1 < len(filas) and args.espera > 0:
            time.sleep(args.espera)

    ok = [s for s, c in resultados.items() if c == 200]
    r429 = [s for s, c in resultados.items() if c == 429]
    otros = [s for s, c in resultados.items() if c not in (200, 429)]
    print(f"\nresumen: {len(ok)} con 200 · {len(r429)} con 429 · "
          f"{len(otros)} con otro resultado")

    if r429:
        print("VEREDICTO: IP castigada (429). NO reintentar hoy: esperar a que "
              "se enfríe o cambiar de IP.")
        return 2
    if otros:
        print("VEREDICTO: revisar los resultados que no son 200 ni 429 "
              "(red/URL, no es el rate-limit).")
        return 1
    print("VEREDICTO: IP limpia — se puede re-barrer Workday.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
