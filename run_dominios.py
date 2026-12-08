"""Clasifica con IA los DOMINIOS que pide cada oferta (capa 2 de la regla C).

QUE HACE
--------
El motor del Paso 5 compara los años de experiencia del CV contra la SUMA
total (16 años), lo que cuenta años de recepción de materiales como si
fueran de soporte técnico: un DATO FALSO.

La capa 1 (migración 032) ya separa el perfil por dominios (`soporte-ti`,
`service-desk`, `networking`...) y el motor los compara contra la EVIDENCIA
del requisito ("2+ years of technical support"). Pero el texto COMPLETO de un
aviso dice más cosas de las que el extractor separó: un "Support Engineer"
que además pide scripting y redes.

Este script consulta a la IA SOLO eso: que ÁREA DE TRABAJO pide de verdad
cada aviso y cuántos años pide en cada una. Lo guarda en la tabla
`job_dominio` (migración 032), anclado al sha256 del texto del aviso.

QUE NO HACE (reglas duras)
---------------------------
* La IA **clasifica el texto**; la REGLA decide. La IA no descarta, no
  califica y no decide umbrales (0.60 / 0.80) ni bandas.
* Cada dominio necesita una **cita literal** del aviso: sin cita, no se
  guarda (regla del proyecto: todo requisito vigente lleva evidencia).
* No toca `job_match`: el cambio de estados lo produce una CORRIDA NUEVA del
  Paso 5 (nunca un UPDATE de la anterior).

La clasificación se ancla al sha256 del TEXTO del aviso: si el aviso se
re-raspa y su texto cambia, deja de aplicar.

Uso:
    python run_dominios.py                       # todas las ofertas
    python run_dominios.py --job <job_id>        # una concreta
    python run_dominios.py --listar              # solo listar
    python run_dominios.py --confirmar-externo
"""
import argparse
import asyncio
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from jobpulse_v15 import dominios as dom
from jobpulse_v15 import dominios_ia
from jobpulse_v15.db import Database
from jobpulse_v15.ia_enrichment import get_ia_client
from jobpulse_v15.ia_servidor import asegurar_servidor


def _confirmar_externo(aviso: str) -> bool:
    """Pide confirmacion antes de enviar texto de avisos a un proveedor externo."""
    print(f"AVISO: {aviso}")
    if "--confirmar-externo" in sys.argv:
        print("Confirmado por --confirmar-externo.")
        return True
    try:
        respuesta = input(
            "¿Continuar enviando el texto de los avisos a este proveedor? [s/N] "
        ).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return respuesta in ("s", "si", "sí", "y", "yes")


def _listar(connection: sqlite3.Connection, limit: int = 30) -> None:
    """Muestra los dominios guardados por oferta."""
    por_oferta = dom.dominios_de_oferta(connection)
    if not por_oferta:
        print("No hay dominios clasificados todavia.")
        print("Ejecuta: python run_dominios.py")
        return
    print("Ofertas con dominios clasificados: %d\n" % len(por_oferta))
    mostrados = 0
    for job_id, items in sorted(por_oferta.items()):
        if mostrados >= limit:
            print("... (mas ofertas; usa --listar-todas para verlas todas)")
            break
        mostrados += 1
        resumen = ", ".join(
            "%s%s" % (i["dominio"], ("(%g)" % i["minimo_anos"]) if i["minimo_anos"] else "")
            for i in items
        )
        print("  %-52s %s" % (job_id, resumen))
    print(
        "\nAhora corre el Paso 5 (corrida NUEVA) para que el motor aplique "
        "la clasificacion:\n  .\\.venv\\Scripts\\python.exe -X utf8 run_paso5.py"
    )


async def main() -> int:
    from dotenv import load_dotenv

    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Clasifica con IA los dominios (areas de trabajo) que pide cada oferta."
    )
    parser.add_argument("--job", help="Clasificar solo este aviso.")
    parser.add_argument(
        "--listar", action="store_true", help="Solo listar, sin llamar a la IA."
    )
    parser.add_argument(
        "--listar-todas",
        action="store_true",
        help="En el listado, mostrar todas las ofertas (no solo 30).",
    )
    parser.add_argument(
        "--proveedor",
        help="Proveedor IA a usar (por ejemplo 'google'); por defecto el de .env.",
    )
    parser.add_argument("--modelo", help="Modelo a usar; por defecto el del proveedor.")
    parser.add_argument(
        "--confirmar-externo",
        action="store_true",
        help="No preguntar antes de enviar texto a un proveedor externo.",
    )
    parser.add_argument(
        "--reclasificar",
        action="store_true",
        help="Volver a consultar tambien las ofertas ya clasificadas.",
    )
    args = parser.parse_args()

    db = Database()
    connection = sqlite3.connect(db.path)
    connection.row_factory = sqlite3.Row
    try:
        if args.listar or args.listar_todas:
            _listar(connection, 10**6 if args.listar_todas else 30)
            return 0

        if args.job:
            trabajo = [args.job]
        else:
            trabajo = None
        print("Avisos a clasificar: %s" % (args.job or "TODOS (%d)" % _total(connection)))

        if args.proveedor or args.modelo:
            # Override del proveedor/modelo (p. ej. Gemini 2.5 Flash).
            from jobpulse_v15.ia_api import IAClient

            config = {}
            if args.proveedor:
                config["proveedor"] = args.proveedor
            if args.modelo:
                config["modelo"] = args.modelo
            cliente = IAClient(config)
        else:
            cliente = get_ia_client()
        if not cliente:
            print("ERROR: IA no configurada (.env)")
            return 1

        from jobpulse_v15.ia_enrichment import aviso_privacidad

        aviso = aviso_privacidad(cliente)
        if aviso and not _confirmar_externo(aviso):
            print("Cancelado: no se envio nada al proveedor externo.")
            return 3

        servidor = asegurar_servidor(on_log=print)
        if servidor is None:
            if getattr(cliente, "es_local", False):
                print("Servidor IA ya arriba: %s (no se toca)" % cliente.base_url)
            else:
                print(
                    "Proveedor IA externo: %s (no hay servidor local que arrancar)"
                    % cliente.base_url
                )

        print("Modelo: %s" % getattr(cliente, "modelo", "?"))
        try:
            resumen = await dominios_ia.clasificar_dominios(
                connection,
                cliente,
                job_ids=trabajo,
                on_event=print,
                reclasificar=args.reclasificar,
            )
        finally:
            await cliente.close()
            if servidor is not None:
                servidor.detener()
                print("Servidor IA detenido (lo abrio este script).")

        print("\n=== RESUMEN ===")
        print("consultados  : %d" % resumen["consultados"])
        print("guardados    : %d" % resumen["guardados"])
        print("sin veredicto: %d" % resumen["sin_veredicto"])
        print("saltadas     : %d (ya clasificadas)" % resumen.get("saltadas", 0))
        for dominio, n in sorted(
            resumen["dominios"].items(), key=lambda item: -item[1]
        ):
            print("  %-24s %d" % (dominio, n))
        print(
            "\nAhora corre el Paso 5 (corrida NUEVA) para que el motor aplique "
            "la clasificacion:\n  .\\.venv\\Scripts\\python.exe -X utf8 run_paso5.py"
        )
        return 0
    finally:
        connection.close()


def _total(connection: sqlite3.Connection) -> int:
    fila = connection.execute("SELECT COUNT(*) FROM jobs").fetchone()
    return int(fila[0]) if fila else 0


if __name__ == "__main__":
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    sys.exit(asyncio.run(main()))
