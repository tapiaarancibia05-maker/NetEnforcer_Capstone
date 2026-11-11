"""Candado de arranque del lab y filtro de extract incompleto (Msg 53 / 57)."""

from __future__ import annotations

from pathlib import Path

from netenforcer.extractor.quality import is_extract_incomplete
from netenforcer.pipeline import boot_guard
from netenforcer.pipeline.boot_guard import (
    BOOT_BLOCK_MSG,
    BOOT_FAIL_MSG,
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
    """Sin ready y sin /proc/uptime (típico en tests Windows) → no bloquea."""
    monkeypatch.setenv("NETENFORCER_BOOT_LOCK", str(tmp_path / "no.lock"))
    monkeypatch.setenv("NETENFORCER_BOOT_READY", str(tmp_path / "no.ready"))
    monkeypatch.setattr(boot_guard, "_ec2_boot_epoch", lambda: None)
    monkeypatch.setattr(boot_guard, "_systemd_lab_boot_failed", lambda: False)
    assert lab_boot_block_reason() is None
    assert is_lab_ready() is True


def test_lab_boot_sin_ready_uptime_reciente_bloquea(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("NETENFORCER_BOOT_LOCK", str(tmp_path / "no.lock"))
    monkeypatch.setenv("NETENFORCER_BOOT_READY", str(tmp_path / "no.ready"))
    monkeypatch.setenv("NETENFORCER_BOOT_GRACE_SEC", "1800")
    monkeypatch.setattr(boot_guard, "_ec2_boot_epoch", lambda: 1_000_000.0)
    # age = now - boot_epoch → 60 s (dentro de la gracia)
    monkeypatch.setattr(boot_guard.time, "time", lambda: 1_000_060.0)
    monkeypatch.setattr(boot_guard, "_systemd_lab_boot_failed", lambda: False)
    assert lab_boot_block_reason() == BOOT_BLOCK_MSG
    assert is_lab_ready() is False


def test_lab_boot_sin_ready_uptime_viejo_falla(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("NETENFORCER_BOOT_LOCK", str(tmp_path / "no.lock"))
    monkeypatch.setenv("NETENFORCER_BOOT_READY", str(tmp_path / "no.ready"))
    monkeypatch.setenv("NETENFORCER_BOOT_GRACE_SEC", "1800")
    monkeypatch.setattr(boot_guard, "_ec2_boot_epoch", lambda: 1_000_000.0)
    monkeypatch.setattr(boot_guard.time, "time", lambda: 1_000_000.0 + 4000)
    monkeypatch.setattr(boot_guard, "_systemd_lab_boot_failed", lambda: False)
    assert lab_boot_block_reason() == BOOT_FAIL_MSG
    assert is_lab_ready() is False


def test_lab_boot_systemd_failed_sin_ready(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("NETENFORCER_BOOT_LOCK", str(tmp_path / "no.lock"))
    monkeypatch.setenv("NETENFORCER_BOOT_READY", str(tmp_path / "no.ready"))
    monkeypatch.setattr(boot_guard, "_systemd_lab_boot_failed", lambda: True)
    assert lab_boot_block_reason() == BOOT_FAIL_MSG
    assert is_lab_ready() is False


def test_extract_incompleto_vacio() -> None:
    sot = "\n".join(f"line-{i}" for i in range(100))
    assert is_extract_incomplete("", sot) is True
    assert is_extract_incomplete("solo-unas\nlineas\n", sot) is True


def test_extract_completo_ok() -> None:
    sot = "\n".join(f"line-{i}" for i in range(100))
    extract = "\n".join(f"line-{i}" for i in range(80))
    assert is_extract_incomplete(extract, sot) is False
