"""Sonda 429 de Workday: comprueba si la IP ya puede volver a barrer.

Solo lectura: UNA peticion de listado (`POST /jobs`, limit=1) por sitio, con
el MISMO transporte que el fetcher real (`workday.pedir_cxs`: curl por
defecto, urllib solo si curl no esta instalado). No ingesta avisos ni escribe
en la BD (abre la base en modo solo lectura, sin migraciones).

Uso:
  python -X utf8 tools\\sonda_workday_429.py                # solo sitios en error
  python -X utf8 tools\\sonda_workday_429.py --todos        # todos los Workday
  python -X utf8 tools\\sonda_workday_429.py --sitio workday-roche
  python -X utf8 tools\\sonda_workday_429.py --limite 5 --espera 2
  python -X utf8 tools\\sonda_workday_429.py --cabeceras    # todas las cabeceras

Codigos de salida:
  0 = todos HTTP 200  -> IP limpia: se puede re-barrer Workday
  2 = algun HTTP 429  -> NO reintentar hoy. El 429 de Workday es (medido
                         2026-12-25) un Cloudflare challenge al fingerprint
                         del cliente, NO un rate-limit: el veredicto lo
                         distingue («CHALLENGE=cf-mitigated») — ver
                         docs/SCRAPING.md «Causa raíz 2026-12-25».
  1 = otro error (red, URL invalida, BD ausente)

Medido 2026-12-16 (ver docs/SCRAPING.md, seccion "Rate limit de Workday"): el
429 tiene DOS capas — una global por IP y umbral propio por tenant — asi que
una sonda que toca UNA vez cada tenant distingue "IP castigada" de "tenant
concreto bloqueado". (La causa de esas "capas" resulto ser el challenge
adaptativo por tenant, no un cupo: ver «Causa raíz 2026-12-25».)

Captura de diagnostico (2026-12-25): imprime las cabeceras clave de CADA
respuesta (`server`, `content-type`, `cf-mitigated`, `Retry-After`,
`X-RateLimit-*`/`RateLimit-*`) y, en un no-200, los primeros ~200 chars del
cuerpo. Motivo: Workday sirve el 429 de `/wday/cxs/` desde un WAF adaptativo
que puede devolver TANTO un rate-limit (JSON) COMO un Cloudflare managed
challenge (HTML con `cf-mitigated: challenge`) — son causas distintas con
medidas distintas. `--cabeceras` vuelca TODAS las cabeceras de cada
respuesta.
"""
import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

from jobpulse_v15.db import Database
from jobpulse_v15.workday import (
    WorkdayFetchError,
    WorkdayFetcher,
    es_challenge,
    pedir_cxs,
)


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


#: Cabeceras que interesan siempre (diagnostico de rate-limit vs. challenge).
CLAVES = ("server", "content-type", "cf-mitigated", "retry-after",
          "retry-after-ms", "x-ratelimit-limit", "x-ratelimit-remaining",
          "x-ratelimit-reset", "ratelimit-limit", "ratelimit-remaining",
          "ratelimit-reset", "x-request-id")


def _detalle_cabeceras(headers, *, todas: bool) -> str:
    """`k=v` de las cabeceras clave (o de todas, si `todas`)."""
    if not headers:
        return ""
    pares = []
    for nombre in headers:
        bajo = nombre.lower()
        if todas or bajo in CLAVES or "ratelimit" in bajo or "rate-limit" in bajo:
            valor = headers.get(nombre)
            if valor and len(str(valor)) > 120:
                valor = str(valor)[:120] + "…"
            pares.append(f"{bajo}={valor}")
    return " | ".join(pares)


def _detalle_cuerpo(cuerpo: bytes) -> str:
    """Primeros ~200 chars del cuerpo de un no-200 (JSON de rate-limit vs.
    HTML de challenge: `cf_chl_opt`, `Just a moment`, `Security Check`)."""
    texto = cuerpo[:300].decode("utf-8", "replace")
    return " ".join(texto.split())[:200]


def sondear(
    fila: sqlite3.Row, *, timeout: float, todas_cabeceras: bool = False
) -> tuple[object, str]:
    """1 peticion de listado con el MISMO transporte que el fetcher.

    Usa `workday.pedir_cxs` (curl por defecto): asi "exit 0" significa
    "el fetcher va a pasar", no "urllib paso una vez" (medido 2026-12-25:
    con urllib la sonda desafia donde curl pasa).
    """
    tenant, cluster, board = WorkdayFetcher._parse_board_url(fila["base_url"])
    config = json.loads(fila["site_config_json"] or "{}")
    query = config.get("search_text") or "Costa Rica"
    url = (
        f"https://{tenant}.{cluster}.myworkdayjobs.com"
        f"/wday/cxs/{tenant}/{board}/jobs"
    )
    payload = {"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": query}
    try:
        status, cabeceras, cuerpo = pedir_cxs(
            url, metodo="POST", payload=payload, timeout=timeout
        )
    except WorkdayFetchError as exc:
        return "ERROR", str(exc)[:160]
    partes: list[str] = []
    if status != 200 and es_challenge(cabeceras):
        # No es rate-limit: es el WAF desafiando al cliente (ver
        # docs/SCRAPING.md «Causa raíz»). Con el transporte curl esto seria
        # raro; si aparece, el sitio no se puede barrer ahora mismo.
        partes.append("CHALLENGE=cf-mitigated (fingerprint, NO rate-limit)")
    cab = _detalle_cabeceras(cabeceras, todas=todas_cabeceras)
    if cab:
        partes.append(cab)
    if status != 200:
        cuerpo_txt = _detalle_cuerpo(cuerpo)
        if cuerpo_txt:
            partes.append(f"cuerpo: {cuerpo_txt}")
    return status, " | ".join(partes)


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
    parser.add_argument("--cabeceras", action="store_true",
                        help="volver TODAS las cabeceras de cada respuesta")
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
    detalles: dict[str, str] = {}
    for indice, fila in enumerate(filas):
        try:
            codigo, detalle = sondear(
                fila, timeout=args.timeout, todas_cabeceras=args.cabeceras
            )
        except ValueError as exc:  # URL invalida en la BD
            codigo, detalle = "URL-INVALIDA", str(exc)[:80]
        resultados[fila["site_id"]] = codigo
        detalles[fila["site_id"]] = detalle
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
        hay_challenge = any(
            "CHALLENGE" in detalles.get(s, "") for s in r429
        )
        if hay_challenge:
            print(
                "VEREDICTO: challenge de Cloudflare (cf-mitigated, NO "
                "rate-limit): el WAF esta desafiando al cliente. NO barrer "
                "hoy; el transporte curl del fetcher deberia pasar — si la "
                "sonda (curl) da challenge, re-sondar mas tarde."
            )
        else:
            print("VEREDICTO: HTTP 429 sin challenge (rate-limit declarado). "
                  "NO reintentar hoy: esperar a que se enfríe.")
        return 2
    if otros:
        print("VEREDICTO: revisar los resultados que no son 200 ni 429 "
              "(red/URL, no es el rate-limit).")
        return 1
    print("VEREDICTO: IP limpia — se puede re-barrer Workday.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
