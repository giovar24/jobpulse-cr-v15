#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Limpieza completa para corrida limpia: borra todo lo de scraping,
mantiene perfil de usuario y configuración.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

DB_PATH = Path("data/jobpulse_v15.db")

TABLES_TO_CLEAR = [
    # Datos de scraping
    "jobs",
    "job_analysis",
    "job_requirements",
    "job_field_status",
    "job_manual_overrides",
    "job_source_records",
    "source_run_sites",
    "source_runs",
    "source_job_memory",
    # Derivados por vacante: dependen de `jobs` con FK NO ACTION, asi que si
    # se quedan sirven de huerfanos (y `db check` reportaria violaciones FK).
    "job_match",
    "job_area",
    # Derivados de la corrida (FK a jobs): firmas de la segunda persona de
    # `educacion_no_confirmada`, postulaciones y su bitacora. Se limpian
    # tambien porque cuelgan de `jobs`: conservarlas dejaria FK violadas y,
    # como la firma va anclada al texto, con el corpus nuevo quedarian mudas.
    "job_match_decision",
    # Mismo criterio que la firma: la clasificacion IA de la via alternativa,
    # los dominios de la oferta y la nota informativa de huecos cuelgan de
    # `jobs` y van anclados a su texto; con el corpus nuevo quedarian mudas
    # (y huerfanas, porque el borrado se hace con foreign_keys OFF).
    "job_match_via_ia",
    "job_dominio",
    "job_nota_huecos",
    "postulacion_senal",
    "postulacion",
    # Metricas por etapa: describen corridas que se acaban de borrar.
    "pipeline_etapa",
    # IA/enriquecimiento
    "candidate_profile_import_snapshots",
]

TABLES_TO_KEEP = [
    # Perfil de usuario
    "candidate_profile_facts",
    "candidate_profile_imports",
    # Configuración
    "source_platforms",
    "source_sites",
    "source_sites_review_log",
    "user_job_state",
    "applications",
    # Taxonomias del sistema (no dependen de las vacantes)
    "area",
    "area_regla",
    "concepto",
    "concepto_no_normalizado",
    "nivel_escala",
]

def main() -> int:
    import sys
    if not DB_PATH.exists():
        print(f"BD no existe: {DB_PATH}")
        return 1

    # Confirmar via arg
    if len(sys.argv) < 2 or sys.argv[1].upper() != "SI":
        print("⚠️  Uso: python clean_run.py SI")
        print("   Esto borrará TODOS los jobs, análisis, runs, source_records.")
        print("   Se MANTIENEN: perfil usuario, sitios, plataformas, credenciales, estado manual.")
        return 0

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = OFF")

    try:
        # Verificar tablas existentes
        existing = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}

        cleared = []
        for table in TABLES_TO_CLEAR:
            if table in existing:
                count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                conn.execute(f"DELETE FROM {table}")
                # Reset autoincrement si existe
                conn.execute(f"DELETE FROM sqlite_sequence WHERE name = '{table}'")
                cleared.append(f"{table} ({count} filas)")
                print(f"  🗑️  {table}: {count} filas borradas")

        conn.execute("PRAGMA foreign_keys = ON")

        # La salud de los sitios se deriva de las corridas: si se borran las
        # corridas, tambien se borra su veredicto. Sin este reset, cada
        # `clean_run` dejaba vivos los raches de ceros y las banderas de
        # revision de corridas anteriores (y el sitio se volvia a marcar solo
        # en la siguiente corrida con 0).
        if "source_sites" in existing:
            conn.execute(
                """
                UPDATE source_sites
                SET health_status = 'unknown',
                    consecutive_zero_runs = 0,
                    review_required = 0,
                    updated_at = CURRENT_TIMESTAMP
                """
            )
            print("  ♻️  source_sites: salud y raches reiniciados")

        conn.commit()

        # Vacuum para liberar espacio
        conn.execute("VACUUM")

        # Comprobacion: lo que debe seguir vivo para que el sistema funcione.
        conservadas = []
        for table in TABLES_TO_KEEP:
            if table in existing:
                count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                conservadas.append((table, count))

        # Sin huerfanos: toda FK debe seguir apuntando a algo real.
        huerfanos = conn.execute(
            """SELECT COUNT(*) FROM job_match m
               WHERE NOT EXISTS (SELECT 1 FROM jobs j WHERE j.job_id = m.job_id)"""
        ).fetchone()[0]
        conn.close()

        print(f"\n✅ Limpieza completada. Tablas borradas: {len(cleared)}")
        for c in cleared:
            print(f"   - {c}")
        print("\n✅ Mantenidas intactas (perfil, configuración y taxonomías):")
        for table, count in conservadas:
            print(f"   - {table}: {count} filas")
        if huerfanos:
            print(f"\n⚠️  {huerfanos} filas huerfanas en job_match")

    except Exception as e:
        conn.rollback()
        conn.close()
        print(f"❌ Error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())