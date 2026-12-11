# -*- coding: utf-8 -*-
"""Genera la NOTA INFORMATIVA de huecos criticos de un aviso (R7 + C).

QUE HACE
--------
La REGLA calcula que dominios pide el aviso (`job_dominio` vigente por texto)
y el perfil NO cubre (`profile_fact_dominio`, directo o por grupo). La IA solo
REDACTA la explicacion de cada hueco, con cita LITERAL del aviso.

QUE NO HACE (reglas duras)
--------------------------
* NO es un veredicto: no toca `job_match`, `viabilidad` ni el ranking ATS.
* NO cambia el hueco educativo (sigue `faltante`) ni la firma de la 2a persona.
* NO inventa: sin cita literal del aviso el item se descarta.

En la UI v2 la nota se genera BAJO DEMANDA al abrir el detalle de la vacante.
Este script es el equivalente para CLI/pruebas.

Uso:
    python run_nota_huecos.py --job <job_id>
    python run_nota_huecos.py --job <job_id> --forzar
    python run_nota_huecos.py --listar
    python run_nota_huecos.py --job <job_id> --confirmar-externo
"""
import argparse
import asyncio
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from jobpulse_v15 import nota_huecos  # noqa: E402
from jobpulse_v15.db import Database  # noqa: E402


def _confirmar_externo(aviso: str) -> bool:
    """Pide confirmacion antes de enviar el texto a un proveedor externo."""
    print("AVISO: %s" % aviso)
    if "--confirmar-externo" in sys.argv:
        print("Confirmado por --confirmar-externo.")
        return True
    try:
        respuesta = input(
            "¿Continuar enviando el texto del aviso a este proveedor? [s/N] "
        ).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return respuesta in ("s", "si", "sí", "y", "yes")


def _imprimir_nota(nota: dict) -> None:
    print("\n=== NOTA DE HUECOS ===")
    print("aviso   : %s" % nota.get("job_id"))
    print("estado  : %s" % nota.get("estado"))
    print("fecha   : %s" % nota.get("fecha"))
    print("modelo  : %s" % (nota.get("modelo") or "—"))
    print("resumen : %s" % (nota.get("resumen") or "—"))
    print("INFORMATIVA: no cambia el veredicto del Paso 5 ni el score.")
    for item in nota.get("notas") or []:
        etiqueta = "CRITICO" if item.get("criticidad") == "critico" else "SECUNDARIO"
        print("\n  [%s] %s" % (etiqueta, item.get("dominio")))
        print("    %s" % (item.get("texto") or ""))
        if item.get("cita_aviso"):
            print('    «%s»' % item["cita_aviso"])
        if item.get("como_cubrirlo"):
            print("    cómo cubrirlo: %s" % item["como_cubrirlo"])
        if item.get("origen") == "regla":
            print("    (explicación de respaldo: la IA no redactó este hueco)")


def _listar(connection: sqlite3.Connection, limite: int = 30) -> None:
    filas = connection.execute(
        """
        SELECT n.job_id, n.fecha, n.estado, n.resumen, j.title
        FROM job_nota_huecos n
        LEFT JOIN jobs j ON j.job_id = n.job_id
        ORDER BY n.fecha DESC, n.job_id
        LIMIT ?
        """,
        (limite,),
    ).fetchall()
    if not filas:
        print("No hay notas generadas todavía.")
        return
    print("Notas (%d mostradas):\n" % len(filas))
    for f in filas:
        print(
            "  %-52s %-11s %s  %s"
            % (f["job_id"], f["estado"], f["fecha"], (f["resumen"] or "")[:60])
        )


async def main() -> int:
    from dotenv import load_dotenv

    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Nota informativa de huecos criticos de un aviso (no vinculante)."
    )
    parser.add_argument("--job", help="Aviso para el que generar la nota.")
    parser.add_argument(
        "--listar", action="store_true", help="Listar las notas ya generadas."
    )
    parser.add_argument(
        "--forzar", action="store_true", help="Regenerar aunque la nota siga vigente."
    )
    parser.add_argument(
        "--confirmar-externo",
        action="store_true",
        help="No preguntar antes de enviar texto a un proveedor externo.",
    )
    args = parser.parse_args()

    db = Database()
    # Como el CLI y la UI: aplica las migraciones pendientes (035 crea la
    # tabla de la nota) antes de leer/escribir.
    db.initialize()
    connection = sqlite3.connect(db.path)
    connection.row_factory = sqlite3.Row
    try:
        if args.listar:
            _listar(connection)
            return 0
        if not args.job:
            parser.error("indica --job <job_id> o usa --listar")

        vigencia = nota_huecos.estado_vigencia(connection, args.job)
        if vigencia["estado"] == nota_huecos.VIGENTE and not args.forzar:
            print("La nota ya está vigente. Usa --forzar para regenerarla.")
            _imprimir_nota(vigencia["nota"])
            return 0

        from jobpulse_v15.ia_enrichment import aviso_privacidad, get_ia_client
        from jobpulse_v15.ia_servidor import asegurar_servidor

        cliente = get_ia_client()
        if not cliente:
            print("ERROR: IA no configurada (.env)")
            return 1
        aviso = aviso_privacidad(cliente)
        if aviso and not _confirmar_externo(aviso):
            print("Cancelado: no se envió nada al proveedor externo.")
            return 3

        servidor = asegurar_servidor(on_log=print)
        if servidor is None:
            print("IA externa o ya arriba: %s (no se arranca nada local)" % cliente.base_url)
        print("Modelo: %s" % getattr(cliente, "modelo", "?"))
        try:
            nota = await nota_huecos.generar_nota(connection, cliente, args.job)
        finally:
            await cliente.close()
            if servidor is not None:
                servidor.detener()
                print("Servidor IA detenido (lo abrió este script).")

        _imprimir_nota(nota)
        print(
            "\nRecuerda: esta nota NO reabre el compendio por título ni cambia "
            "el veredicto. El hueco educativo sigue siendo informativo."
        )
        return 0
    finally:
        connection.close()


if __name__ == "__main__":
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    sys.exit(asyncio.run(main()))
