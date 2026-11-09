"""Candado de arranque del lab y filtro de extract incompleto (Msg 53)."""

from __future__ import annotations

from pathlib import Path

from netenforcer.extractor.quality import is_extract_incomplete
from netenforcer.pipeline.boot_guard import (
    BOOT_BLOCK_MSG,
    is_lab_ready,
    lab_boot_block_reason,
)


def test_lab_boot_block_si_existe_lock(tmp_path: Path, monkeypatch) -> None:
    lock = tmp_path / "lab-boot.lock"
    lock.write_text("busy\n", encoding="utf-8")
    monkeypatch.setenv("NETENFORCER_BOOT_LOCK", str(lock))
    monkeypatch.setenv("NETENFORCER_BOOT_READY", str(tmp_path / "missing.ready"))
    assert lab_boot_block_reason() == BOOT_BLOCK_MSG
    assert is_lab_ready() is False


def test_lab_boot_libre_sin_lock(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("NETENFORCER_BOOT_LOCK", str(tmp_path / "no.lock"))
    monkeypatch.setenv("NETENFORCER_BOOT_READY", str(tmp_path / "no.ready"))
    assert lab_boot_block_reason() is None
    assert is_lab_ready() is True


def test_extract_incompleto_vacio() -> None:
    sot = "\n".join(f"line-{i}" for i in range(100))
    assert is_extract_incomplete("", sot) is True
    assert is_extract_incomplete("solo-unas\nlineas\n", sot) is True


def test_extract_completo_ok() -> None:
    sot = "\n".join(f"line-{i}" for i in range(100))
    extract = "\n".join(f"line-{i}" for i in range(80))
    assert is_extract_incomplete(extract, sot) is False
