"""Clasifica con IA la VIA ALTERNATIVA al titulo universitario.

QUE HACE
--------
El motor del Paso 5 deja un aviso en `revisar_a_mano / educacion_no_confirmada`
cuando el texto exige un titulo universitario pero el motor no puede resolver
si el aviso abre una SEGUNDA via de calificar ("or equivalent experience" SI la
abre; "or equivalent field of study" NO: sigue exigiendo un titulo).

Este script consulta a la IA SOLO esos casos, guarda la clasificacion en la
tabla `job_match_via_ia` (migracion 031) y deja que el motor la aplique en la
SIGUIENTE corrida del Paso 5.

QUE NO HACE (reglas duras)
--------------------------
* La IA CLASIFICA el texto; la REGLA decide. La clasificacion como maximo
  deja de BLOQUEAR (el requisito queda `faltante` y baja el ajuste tecnico).
  La IA NUNCA descarta una vacante.
* La IA NUNCA firma: un caso dudoso lo cierra una SEGUNDA persona
  (`jobpulse-v15 decision sign`).
* No toca `job_match`: el cambio de estados lo produce una CORRIDA NUEVA del
  Paso 5 (nunca un UPDATE de la anterior).

La clasificacion se ancla al sha256 del TEXTO del aviso: si el aviso se
re-raspa y su texto cambia, deja de aplicar y el caso vuelve a quedar abierto.

Uso:
    python run_via_alternativa.py                    # los casos abiertos
    python run_via_alternativa.py --job <job_id>     # uno concreto
    python run_via_alternativa.py --listar           # solo listar
    python run_via_alternativa.py --confirmar-externo
"""
import argparse
import asyncio
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from jobpulse_v15 import via_alternativa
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


def _listar(connection: sqlite3.Connection) -> None:
    """Muestra los casos abiertos y su clasificacion vigente."""
    pendientes = via_alternativa.avisos_pendientes_via(connection)
    guardados = via_alternativa.cargar_veredictos(connection)
    print("Casos en `educacion_no_confirmada` (corrida vigente): %d" % len(pendientes))
    for job_id in pendientes:
        fila = guardados.get(job_id)
        if fila:
            via = fila["tipo_via"] if fila["hay_via"] else "sin_via"
            print(
                "  %-52s %-12s %-10s %s"
                % (job_id, via, fila["obligatoriedad"], fila["cita"][:70])
            )
        else:
            print("  %-52s SIN CLASIFICAR" % job_id)


async def main() -> int:
    from dotenv import load_dotenv

    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Clasifica con IA la via alternativa al titulo universitario."
    )
    parser.add_argument("--job", help="Clasificar solo este aviso.")
    parser.add_argument("--listar", action="store_true", help="Solo listar, sin llamar a la IA.")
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
    args = parser.parse_args()

    db = Database()
    connection = sqlite3.connect(db.path)
    connection.row_factory = sqlite3.Row
    try:
        if args.listar:
            _listar(connection)
            return 0

        pendientes = via_alternativa.avisos_pendientes_via(connection)
        if args.job:
            if args.job not in pendientes:
                print(
                    "AVISO: %s no esta en `educacion_no_confirmada` (pendientes: %d)."
                    % (args.job, len(pendientes))
                )
            pendientes = [args.job]
        if not pendientes:
            print("No hay casos abiertos: no se llama a la IA.")
            return 0

        print("Casos a clasificar: %d" % len(pendientes))

        if args.proveedor or args.modelo:
            # Override del proveedor/modelo (p. ej. Gemini 2.5 Flash, medido
            # 18/18 en esta tarea; el local E2B se queda en 12/18).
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

        # Solo se arranca el servidor LOCAL si el cliente es local: con un
        # proveedor externo no hay nada que levantar (antes se cargaba el
        # modelo local sin usarlo).
        es_local = bool(getattr(cliente, "es_local", False))
        servidor = asegurar_servidor(on_log=print) if es_local else None
        if servidor is None:
            if es_local:
                print("Servidor IA ya arriba: %s (no se toca)" % cliente.base_url)
            else:
                print(
                    "Proveedor IA externo: %s (no hay servidor local que arrancar)"
                    % cliente.base_url
                )

        print("Modelo: %s" % getattr(cliente, "modelo", "?"))
        try:
            resumen = await via_alternativa.clasificar_vias(
                connection,
                cliente,
                job_ids=pendientes,
                on_event=print,
            )
        finally:
            await cliente.close()
            if servidor is not None:
                servidor.detener()
                print("Servidor IA detenido (lo abrio este script).")

        print("\n=== RESUMEN ===")
        print("consultados : %d" % resumen["consultados"])
        print("guardados   : %d" % resumen["guardados"])
        print("sin veredicto: %d" % resumen["sin_veredicto"])
        for tipo, n in sorted(resumen["vias"].items()):
            print("  %-12s %d" % (tipo, n))
        print(
            "\nAhora corre el Paso 5 (corrida NUEVA) para que el motor aplique "
            "la clasificacion:\n  .\\.venv\\Scripts\\python.exe -X utf8 run_paso5.py"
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
