"""Configuración común de las pruebas de la consola R4."""

from pathlib import Path

import pytest

from consola_r4 import meraki_lb, nucleo
from web import historial


@pytest.fixture(autouse=True)
def registro_aislado(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Las pruebas nunca escriben en los registros reales (Local_NoGit/R4/consola)."""
    registro = tmp_path / "registro_acciones.jsonl"
    monkeypatch.setattr(nucleo, "REGISTRO", registro)
    monkeypatch.setattr(nucleo.registrar, "__defaults__", (registro,))
    monkeypatch.setattr(historial, "CAMBIOS", tmp_path / "cambios.jsonl")
    monkeypatch.setattr(historial, "TAREAS", tmp_path / "tareas.jsonl")
    monkeypatch.setattr(historial, "BORRADORES", tmp_path / "borradores")
    monkeypatch.setattr(meraki_lb, "RESPALDOS", tmp_path / "respaldo_meraki")
    return registro
