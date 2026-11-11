"""POST /api/pipeline — botón Actualizar del NOC (extract + diff)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from netenforcer.dashboard import api as api_module
from netenforcer.pipeline import boot_guard


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """API sin AUTH (como lab local); pipeline mockeado."""
    monkeypatch.setenv("AUTH_PROVIDER", "")
    # Forzar relectura de settings si el módulo ya cacheó algo.
    return TestClient(api_module.app)


@pytest.fixture
def lab_boot_ready(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Lab listo: ``.ready`` presente y epoch de boot anterior (Msg 57)."""
    ready = tmp_path / "lab-boot.ready"
    ready.write_text("ok\n", encoding="utf-8")
    monkeypatch.setenv("NETENFORCER_BOOT_LOCK", str(tmp_path / "no.lock"))
    monkeypatch.setenv("NETENFORCER_BOOT_READY", str(ready))
    monkeypatch.setattr(boot_guard, "_ec2_boot_epoch", lambda: ready.stat().st_mtime - 60.0)
    monkeypatch.setattr(boot_guard, "_systemd_lab_boot_failed", lambda: False)


def test_pipeline_ok_devuelve_resumen(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, lab_boot_ready: None
) -> None:
    def _fake_run(settings: Any, *, include_attribution: bool = True) -> dict[str, Any]:
        assert include_attribution is True
        return {
            "finished_at": "2026-11-04T01:00:00+00:00",
            "extracted_hosts": ["isp", "fwa"],
            "diff": {"any_drift": False, "hosts": []},
            "attribution_path": "/tmp/attr.json",
        }

    monkeypatch.setattr("netenforcer.pipeline.run.run_pipeline", _fake_run)
    response = client.post("/api/pipeline", json={})
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["extractedHosts"] == ["isp", "fwa"]
    assert body["anyDrift"] is False
    assert body["finishedAt"] == "2026-11-04T01:00:00+00:00"


def test_pipeline_lab_arrancando_responde_409(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    lock = tmp_path / "boot.lock"
    lock.write_text("1\n", encoding="utf-8")
    monkeypatch.setenv("NETENFORCER_BOOT_LOCK", str(lock))

    def _should_not_run(*_a: Any, **_k: Any) -> dict[str, Any]:
        raise AssertionError("no debe correr durante el boot del lab")

    monkeypatch.setattr("netenforcer.pipeline.run.run_pipeline", _should_not_run)
    response = client.post("/api/pipeline", json={})
    assert response.status_code == 409
    assert "arrancando" in response.json()["detail"].lower()


def test_lab_status_ready(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, lab_boot_ready: None
) -> None:
    response = client.get("/api/lab")
    assert response.status_code == 200
    body = response.json()
    assert body["labReady"] is True
    assert body["message"] is None


def test_lab_status_arrancando(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    lock = tmp_path / "boot.lock"
    lock.write_text("1\n", encoding="utf-8")
    monkeypatch.setenv("NETENFORCER_BOOT_LOCK", str(lock))
    response = client.get("/api/lab")
    assert response.status_code == 200
    body = response.json()
    assert body["labReady"] is False
    assert "arrancando" in (body["message"] or "").lower()


def test_lab_status_boot_failed(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("NETENFORCER_BOOT_LOCK", str(tmp_path / "no.lock"))
    monkeypatch.setenv("NETENFORCER_BOOT_READY", str(tmp_path / "no.ready"))
    monkeypatch.setattr(boot_guard, "_systemd_lab_boot_failed", lambda: True)
    response = client.get("/api/lab")
    assert response.status_code == 200
    body = response.json()
    assert body["labReady"] is False
    assert "falló" in (body["message"] or "").lower()


def test_pipeline_ocupado_responde_409(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, lab_boot_ready: None
) -> None:
    acquired = api_module._pipeline_lock.acquire(blocking=False)
    assert acquired is True
    try:

        def _should_not_run(*_a: Any, **_k: Any) -> dict[str, Any]:
            raise AssertionError("no debe correr con el candado tomado")

        monkeypatch.setattr("netenforcer.pipeline.run.run_pipeline", _should_not_run)
        response = client.post("/api/pipeline", json={})
        assert response.status_code == 409
        assert "curso" in response.json()["detail"].lower()
    finally:
        api_module._pipeline_lock.release()


def test_pipeline_falla_responde_500(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, lab_boot_ready: None
) -> None:
    def _boom(*_a: Any, **_k: Any) -> dict[str, Any]:
        raise RuntimeError("SSH timeout en isp")

    monkeypatch.setattr("netenforcer.pipeline.run.run_pipeline", _boom)
    response = client.post("/api/pipeline", json={})
    assert response.status_code == 500
    assert "SSH timeout" in response.json()["detail"]
