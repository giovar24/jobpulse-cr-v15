# -*- coding: utf-8 -*-
"""Tests de instalacion_ia (logica pura; sin red ni descargas)."""
from pathlib import Path

from jobpulse_v15.instalacion_ia import (
    ARCHIVOS_MODELO_E4B,
    BYTES_TOTALES_MODELO,
    BYTES_TOTALES_MODELO_E4B,
    MODELO_DIR_E4B_DEFECTO,
    REPO_MODELO_E4B,
    ArchivoModelo,
    estado_llama,
    estado_modelo,
    modelo_dir_e4b,
    peso_legible,
    verificar_integridad,
)

FAKE = (
    ArchivoModelo("a.gguf", "a.gguf", 10, "0" * 64),
    ArchivoModelo("MTP/b.gguf", "b.gguf", 20, "f" * 64),
)


def test_peso_legible() -> None:
    assert peso_legible(500) == "500 B"
    assert peso_legible(2048) == "2.00 KiB"
    assert peso_legible(3 * 1024**2) == "3.00 MiB"
    assert "GiB" in peso_legible(BYTES_TOTALES_MODELO)


def test_bytes_totales() -> None:
    # 2.62 GB + 987 MB + 59 MB (verificado contra el repo de Unsloth)
    assert BYTES_TOTALES_MODELO == 2_620_370_976 + 986_833_728 + 59_235_648


def test_estado_modelo_vacio(tmp_path: Path) -> None:
    presentes, faltantes = estado_modelo(tmp_path, FAKE)
    assert presentes == []
    assert [a.nombre_local for a in faltantes] == ["a.gguf", "b.gguf"]


def test_estado_modelo_por_tamano(tmp_path: Path) -> None:
    (tmp_path / "a.gguf").write_bytes(b"x" * 10)  # tamano correcto
    (tmp_path / "b.gguf").write_bytes(b"x" * 5)   # corrupto (tamano corto)
    presentes, faltantes = estado_modelo(tmp_path, FAKE)
    assert [a.nombre_local for a in presentes] == ["a.gguf"]
    assert [a.nombre_local for a in faltantes] == ["b.gguf"]


def test_verificar_integridad_detecta_hash_malo(tmp_path: Path) -> None:
    (tmp_path / "a.gguf").write_bytes(b"x" * 10)
    problemas = verificar_integridad(tmp_path, (FAKE[0],), log=lambda *a: None)
    assert len(problemas) == 1
    assert "a.gguf" in problemas[0]
    assert "SHA256" in problemas[0]


def test_verificar_integridad_ignora_ausentes(tmp_path: Path) -> None:
    assert verificar_integridad(tmp_path, FAKE, log=lambda *a: None) == []


def test_estado_llama(tmp_path: Path) -> None:
    exe = tmp_path / "llama-server.exe"
    assert estado_llama(exe) is False
    exe.write_bytes(b"MZ")
    assert estado_llama(exe) is True


# ─── E4B alternativo (integrado 2026-12-23) ─────────────────────────────────


def test_bytes_totales_e4b() -> None:
    # 4.22 GB + 992 MB + 60 MB (descarga real 2026-12-23)
    assert BYTES_TOTALES_MODELO_E4B == 4_215_695_776 + 991_552_320 + 59_678_016
    assert BYTES_TOTALES_MODELO_E4B > BYTES_TOTALES_MODELO


def test_archivos_e4b_nombres_y_sha() -> None:
    nombres = [a.nombre_local for a in ARCHIVOS_MODELO_E4B]
    assert nombres == [
        "gemma-4-E4B-it-qat-UD-Q4_K_XL.gguf",
        "mmproj-BF16.gguf",
        "mtp-gemma-4-E4B-it-Q4_0.gguf",   # MTP/ se aplana a la raiz
    ]
    assert all(len(a.sha256) == 64 for a in ARCHIVOS_MODELO_E4B)
    assert all(c in "0123456789abcdef" for a in ARCHIVOS_MODELO_E4B for c in a.sha256)
    assert REPO_MODELO_E4B.startswith("unsloth/")


def test_estado_modelo_e4b(tmp_path: Path) -> None:
    # mismo formato que E4B (MTP/ aplanado) pero con tamanos diminutos:
    # no se escriben 4 GB en el temp de pytest.
    falsos = tuple(
        ArchivoModelo(a.ruta_repo, a.nombre_local, 10 + i, "0" * 64)
        for i, a in enumerate(ARCHIVOS_MODELO_E4B)
    )
    raiz = tmp_path / "gemma-4-E4B-it-qat-UD-Q4_K_XL"
    raiz.mkdir()
    (raiz / falsos[0].nombre_local).write_bytes(b"x" * falsos[0].bytes_esperados)
    (raiz / falsos[1].nombre_local).write_bytes(b"x")  # tamano corto -> corrupto
    presentes, faltantes = estado_modelo(raiz, falsos)
    assert [a.nombre_local for a in presentes] == [falsos[0].nombre_local]
    assert [a.nombre_local for a in faltantes] == [
        falsos[1].nombre_local, falsos[2].nombre_local
    ]


def test_modelo_dir_e4b_env(monkeypatch) -> None:
    monkeypatch.setenv("IA_MODEL_DIR_E4B", r"Z:\otro\lugar")
    assert str(modelo_dir_e4b()).replace("/", "\\").endswith(r"otro\lugar")
    monkeypatch.delenv("IA_MODEL_DIR_E4B")
    assert str(modelo_dir_e4b()) == MODELO_DIR_E4B_DEFECTO
