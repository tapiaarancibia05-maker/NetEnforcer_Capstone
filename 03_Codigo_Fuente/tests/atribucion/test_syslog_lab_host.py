"""Tests de lectura de syslog persistente en host."""

from __future__ import annotations

from pathlib import Path

import pytest

from netenforcer.atribucion import syslog_lab
from netenforcer.config.settings import Settings


@pytest.fixture
def settings() -> Settings:
    """Settings mínimos para fetch_lab_syslog."""
    return Settings()


def test_fetch_prefers_host_log(tmp_path: Path, monkeypatch, settings: Settings) -> None:
    """Si existe el log en host, no usa docker exec."""
    host = tmp_path / "messages"
    host.write_text(
        "Oct 17 12:00:00 r1 device-auth: login user=operador1\n"
        "Oct 17 12:01:00 r1 noise: ignore\n"
        "Oct 17 12:02:00 r1 device-config: change by=operador1\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("NE_SYSLOG_HOST_LOG", str(host))

    def _boom(*_a, **_k):  # pragma: no cover - no debe llamarse
        raise AssertionError("no debe usar docker si hay host log")

    monkeypatch.setattr(syslog_lab, "extract_via_docker", _boom)
    text = syslog_lab.fetch_lab_syslog(settings)
    assert "device-auth" in text
    assert "device-config" in text
    assert "noise" not in text


def test_fetch_falls_back_to_docker(tmp_path: Path, monkeypatch, settings: Settings) -> None:
    """Sin archivo host, delega en docker exec."""
    missing = tmp_path / "no-existe" / "messages"
    monkeypatch.setenv("NE_SYSLOG_HOST_LOG", str(missing))
    monkeypatch.setattr(
        syslog_lab,
        "extract_via_docker",
        lambda *_a, **_k: "Oct 17 device-auth: ok\n",
    )
    assert "device-auth" in syslog_lab.fetch_lab_syslog(settings)
