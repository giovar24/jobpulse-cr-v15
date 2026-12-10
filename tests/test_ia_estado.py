# -*- coding: utf-8 -*-
"""Tests de jobpulse_v15.ia_estado — evaluación éxito/fallo del enriquecimiento."""
from __future__ import annotations

import pytest

from jobpulse_v15 import ia_estado as ie


def _snap(total=100, huecos=None, rec=None, **extra):
    """Snapshot falso para pruebas (no toca la BD)."""
    huecos = dict(huecos or {})
    return {
        "existe_bd": True,
        "ts": 0.0,
        "total": total,
        "analizados": total,
        "requisitos": 0,
        "huecos": huecos,
        "huecos_recuperables": dict(rec if rec is not None else huecos),
        "huecos_criticos": sum(huecos.get(k, 0) for k in ie.CRITICOS),
        "huecos_secundarios": sum(huecos.get(k, 0) for k in ie.SECUNDARIOS),
        "criticos_pendientes_rec": sum(
            (rec if rec is not None else huecos).get(k, 0) for k in ie.CRITICOS
        ),
        "secundarios_pendientes_rec": sum(
            (rec if rec is not None else huecos).get(k, 0) for k in ie.SECUNDARIOS
        ),
        **extra,
    }


def _fila(**kw):
    """Fila mínima de ``jobs`` para clasificar un hueco (sin BD)."""
    base = {
        "job_id": "J-1",
        "title": "",
        "city": None,
        "region": None,
        "location_raw": None,
        "work_mode": "unknown",
        "date_published": None,
        "employment_type": None,
        "skills": None,
        "languages": None,
        "salary_min": None,
        "salary_raw": None,
        "description_raw": "x" * 300,
        "requirements_raw": "",
    }
    base.update(kw)
    return base


class TestSinDato:
    """``_sin_dato`` separa lo que la fuente no publica de lo recuperable."""

    def test_descripcion_basura_es_sin_dato_para_todo(self):
        fila = _fila(description_raw="corto")
        for campo in ("city", "region", "work_mode", "employment_type",
                      "languages", "salary"):
            assert ie._sin_dato(campo, fila), campo

    def test_city_solo_con_canton_concreto(self):
        assert ie._sin_dato("city", _fila(location_raw="Costa Rica"))
        # Una provincia sola no da ciudad (el prompt devuelve null).
        assert ie._sin_dato("city", _fila(location_raw="Heredia, Costa Rica"))
        assert not ie._sin_dato("city", _fila(location_raw="Belen, Costa Rica"))

    def test_region_con_provincia_o_canton(self):
        assert ie._sin_dato("region", _fila(location_raw="Costa Rica"))
        assert not ie._sin_dato("region", _fila(location_raw="Alajuela"))
        assert not ie._sin_dato("region", _fila(city="Belen"))

    def test_work_mode_solo_con_declaracion_literal(self):
        # "hybrid cloud" no es modalidad; "this is a remote role" sí.
        assert ie._sin_dato(
            "work_mode", _fila(description_raw="x" * 250 + " hybrid cloud")
        )
        assert not ie._sin_dato(
            "work_mode",
            _fila(description_raw="x" * 250 + " This is a remote role."),
        )

    def test_salary_de_relleno_no_es_dato(self):
        assert ie._sin_dato("salary", _fila(salary_raw="₡1 - ₡1"))
        assert not ie._sin_dato("salary", _fila(salary_raw="$30,000 USD"))

    def test_salary_de_relleno_variante_no_es_dato(self):
        """La regla es la MISMA del extractor (`salario.es_salario_de_relleno`)."""
        assert ie._sin_dato("salary", _fila(salary_raw="₡111 - ₡111"))
        assert ie._sin_dato("salary", _fila(salary_raw="₡1 - ₡2"))
        # un rango real (4+ cifras) NO es relleno
        assert not ie._sin_dato("salary", _fila(salary_raw="₡1000 - ₡2000"))

    def test_languages_exige_nivel_cefr(self):
        assert ie._sin_dato(
            "languages",
            _fila(description_raw="x" * 250 + " English and Spanish"),
        )
        assert not ie._sin_dato(
            "languages", _fila(description_raw="x" * 250 + " English B2")
        )


class TestAvance:
    def test_cero_si_no_hay_snapshots(self):
        vacio = {"existe_bd": False}
        assert ie.avance(vacio, vacio)["campos_llenados"] == 0

    def test_suma_los_campos_llenados(self):
        antes = _snap(huecos={"city": 10, "skills": 5, "languages": 3})
        despues = _snap(huecos={"city": 4, "skills": 5, "languages": 0})
        av = ie.avance(antes, despues)
        assert av["campos_llenados"] == 6 + 3
        assert av["por_campo"] == {"city": 6, "languages": 3}

    def test_no_cuenta_regresiones_como_avance_negativo_cero(self):
        # Si un campo se "pierde", el delta es negativo y no suma
        antes = _snap(huecos={"city": 0})
        despues = _snap(huecos={"city": 5})
        assert ie.avance(antes, despues)["campos_llenados"] == 0

    def test_jobs_nuevos(self):
        antes = _snap(total=10)
        despues = _snap(total=30)
        assert ie.avance(antes, despues)["jobs_nuevos"] == 20


class TestEvaluar:
    def test_error_del_pase_es_fallido(self):
        antes = _snap(huecos={"city": 5})
        despues = _snap(huecos={"city": 5})
        v = ie.evaluar_ia(antes, despues, {"error": "CRÍTICO ciclo 1: timeout"})
        assert v["estado"] == "fallido"
        assert v["ok"] is False
        assert "timeout" in v["motivo"]

    def test_sin_progreso_con_pendientes_es_atascado(self):
        antes = _snap(huecos={"city": 5})
        despues = _snap(huecos={"city": 5})
        v = ie.evaluar_ia(antes, despues, {"ciclos": [], "completo": None})
        assert v["estado"] == "atascado"
        assert v["ok"] is False

    def test_progreso_y_criticos_llenos_es_completado(self):
        antes = _snap(huecos={"city": 10, "skills": 8})
        despues = _snap(huecos={"city": 0, "skills": 8})
        v = ie.evaluar_ia(antes, despues, {"ciclos": []})
        assert v["estado"] == "completado"
        assert v["ok"] is True
        assert v["avance"]["campos_llenados"] == 10

    def test_progreso_con_criticos_pendientes_es_parcial(self):
        antes = _snap(huecos={"city": 10, "skills": 8})
        despues = _snap(huecos={"city": 4, "skills": 0})
        v = ie.evaluar_ia(antes, despues, {"ciclos": []})
        assert v["estado"] == "parcial"
        assert v["ok"] is True
        assert v["avance"]["campos_llenados"] == 6 + 8

    def test_bd_vacia_es_sin_trabajo(self):
        antes = _snap(total=0, huecos={})
        despues = _snap(total=0, huecos={})
        v = ie.evaluar_ia(antes, despues, None)
        assert v["estado"] == "sin_trabajo"
        assert v["ok"] is True

    def test_huecos_solo_de_basura_no_es_fallo(self):
        # 10 huecos totales pero 0 recuperables (desc. basura) -> completado
        antes = _snap(huecos={"city": 10}, rec={"city": 0})
        despues = _snap(huecos={"city": 10}, rec={"city": 0})
        v = ie.evaluar_ia(antes, despues, {"ciclos": []})
        assert v["estado"] == "completado"
        assert v["ok"] is True

    def test_conserva_stats_ia(self):
        antes = _snap(huecos={"city": 10})
        despues = _snap(huecos={"city": 0})
        stats = {"ciclos": [{"total": 10, "enriched": 5}], "completo": {"total": 3}}
        v = ie.evaluar_ia(antes, despues, stats)
        assert v["stats_ia"]["ciclos"] == stats["ciclos"]
        assert v["stats_ia"]["completo"] == stats["completo"]


class TestResumen:
    def test_iconos_por_estado(self):
        antes = _snap(huecos={"city": 10})
        ok = ie.evaluar_ia(antes, _snap(huecos={"city": 0}), {})
        fallo = ie.evaluar_ia(antes, antes, {"error": "x"})
        assert "[OK]" in ie.resumen_linea(ok)
        assert "[FALLO]" in ie.resumen_linea(fallo)


class TestPredicadoLanguages:
    """`languages` lleno pero SIN idioma real sigue siendo un hueco.

    Medido 2026-12-09: 3 avisos con `languages` contaminado (lenguajes de
    programacion, "American English", lugares) quedaban sin requisito de
    idioma para siempre: el motor ignora en silencio lo que no es un idioma.

    El SQL usa la funcion `ES_IDIOMA` (la MISMA regla canonica que el
    Python) para que el contador y el extractor no puedan discrepar.
    """

    def _ids_hueco(self, languages):
        import sqlite3

        con = sqlite3.connect(":memory:")
        con.row_factory = sqlite3.Row
        con.create_function(
            "ES_IDIOMA", 1, ie._es_idioma_sql, deterministic=True
        )
        con.execute("CREATE TABLE jobs (job_id TEXT, languages TEXT)")
        con.execute("INSERT INTO jobs VALUES (?, ?)", ("J-1", languages))
        sql = ie.SECUNDARIOS["languages"]
        ids = [r["job_id"] for r in con.execute(f"SELECT job_id FROM jobs WHERE {sql}")]
        con.close()
        return ids

    def test_vacio_es_hueco(self):
        assert self._ids_hueco(None) == ["J-1"]
        assert self._ids_hueco("{}") == ["J-1"]

    def test_los_lenguajes_de_programacion_son_hueco(self):
        assert self._ids_hueco('{"Python": "B1", "Java": "B1"}') == ["J-1"]

    def test_los_lugares_son_hueco(self):
        assert self._ids_hueco('{"grecia": "nativo"}') == ["J-1"]

    def test_un_idioma_real_no_es_hueco(self):
        assert self._ids_hueco('{"ingles": "B2"}') == []
        assert self._ids_hueco('{"espanol": "nativo"}') == []

    def test_el_acentuado_de_ane_no_es_hueco(self):
        """ANE escribe "español"; la variante canonica es "espanol"."""
        assert self._ids_hueco('{"español": "nativo"}') == []

    def test_coincide_con_el_python(self):
        from jobpulse_v15 import ia_enrichment as iae

        for languages in (
            None,
            "{}",
            '{"Python": "B1"}',
            '{"grecia": "nativo"}',
            '{"ingles": "B2"}',
            '{"español": "nativo"}',
        ):
            sql_hueco = bool(self._ids_hueco(languages))
            py_hueco = not iae._languages_utiles(languages)
            assert sql_hueco == py_hueco, languages


def test_snapshot_real_no_revienta():
    """El snapshot contra la BD real debe ser válido (corre en cualquier estado)."""
    s = ie.snapshot_enriquecimiento()
    assert "total" in s and "huecos" in s and "huecos_recuperables" in s
    assert "huecos_sin_dato" in s
    assert isinstance(s["huecos"], dict)
    # Recuperables + sin dato = huecos; ninguno puede superar al total.
    for campo, n in s["huecos"].items():
        assert s["huecos_recuperables"][campo] <= n, campo
        assert (
            s["huecos_recuperables"][campo] + s["huecos_sin_dato"][campo] == n
        ), campo
