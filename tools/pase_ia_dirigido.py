"""Pase IA DIRIGIDO a una lista de avisos (para operacion manual).

Usa la MISMA implementacion canonica del pase completo
(`ia_enrichment.enrich_job_fields` + `MAPEO_SAVE`), pero con una seleccion
explícita de avisos en vez de "todos los que les falta algo".

NO es un atajo: el texto que ve el modelo, el prompt, la validacion y el
guardado son los del pase normal. Lo único que cambia es la SELECCION.

Uso:
  python tools/pase_ia_dirigido.py <job_id> [<job_id> ...] [--dry]
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

from jobpulse_v15 import ia_enrichment as iae
from jobpulse_v15.db import Database
from jobpulse_v15.repository import Repository

BD = "data/jobpulse_v15.db"


async def main(argv: list[str]) -> int:
    dry = "--dry" in argv
    ids = [a for a in argv if not a.startswith("--")]
    if not ids:
        print(__doc__.strip())
        return 1

    load_dotenv()
    cliente = iae.get_ia_client()
    if not cliente:
        print("ERROR: IA no configurada (.env)")
        return 1
    print(f"IA: {cliente.base_url} | modelo: {cliente.modelo}")
    aviso = iae.aviso_privacidad(cliente)
    if aviso:
        print(f"AVISO: {aviso}")
        if "--confirmar-externo" not in argv:
            resp = input("¿Continuar? [s/N] ").strip().lower()
            if resp not in ("s", "si", "sí", "y", "yes"):
                print("Cancelado.")
                return 3

    error = await iae.verificar_servidor_ia(cliente)
    if error:
        print(f"ERROR preflight: {error}")
        await cliente.close()
        return 2
    print("Preflight OK.")

    db = Database(BD)
    repositorio = Repository(db)

    for job_id in ids:
        job = repositorio.get_job(job_id)
        if not job:
            print(f"[{job_id}] NO EXISTE")
            continue
        antes = {
            "languages": job.get("languages"),
            "skills": job.get("skills"),
            "salary_min": job.get("salary_min"),
        }
        filled = await iae.enrich_job(job, cliente)
        if not filled:
            print(f"[{job_id}] la IA no devolvio nada")
            continue
        # Mismo merge que el pase: solo lo que falta, solo lo tocado.
        tocado = []
        for campo, valor in filled.items():
            if campo not in iae.MAPEO_SAVE or valor in (None, "", [], {}):
                continue
            if campo == "work_mode":
                vacio = job.get(campo) in (None, "", "unknown")
            elif campo in ("salary_min", "salary_max", "salary_currency", "salary_period"):
                vacio = job.get(campo) is None
            else:
                vacio = job.get(campo) in (None, "", [], {})
            if not vacio:
                continue
            job[campo] = valor
            tocado.append(campo)
        if not tocado:
            print(f"[{job_id}] sin cambios (la IA no devolvio nada nuevo)")
            continue
        print(f"[{job_id}] campos llenados: {', '.join(tocado)}")
        for campo in ("languages", "skills"):
            if campo in tocado:
                print(f"    {campo}: {antes[campo]!r} -> {job.get(campo)!r}")
        if dry:
            print("    (--dry: no se guarda)")
            continue
        columnas = [iae.MAPEO_SAVE[f][0] for f in tocado]
        valores = [iae.MAPEO_SAVE[f][1](job) for f in tocado]
        with db.connection() as conn:
            conn.execute(
                f"UPDATE jobs SET {', '.join(c + ' = ?' for c in columnas)}"
                " WHERE job_id = ?",
                (*valores, job_id),
            )
        print("    guardado.")

    await cliente.close()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
