"""Tests de endpoints de atribucion."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from netenforcer.config.settings import Settings
from netenforcer.dashboard.api import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    state = tmp_path / "state"
    attr_file = state / "attribution" / "latest.json"
    attr_file.parent.mkdir(parents=True)
    attr_file.write_text(
        json.dumps(
            {
                "schema": "netenforcer.attribution_report.v1",
                "hosts": [
                    {
                        "host": "r1",
                        "has_drift": True,
                        "attribution": {
                            "user": "operador1",
                            "confidence": "high",
                            "login_log": "login success user=operador1",
                            "config_log": "config change by=operador1",
                            "notes": "test",
                            "source_ip": "10.2.10.10",
                            "changes": [
                                {
                                    "operation": "added",
                                    "line": "description NO_AUTORIZADO",
                                    "user": "operador1",
                                    "sourceIp": "10.2.10.10",
                                    "ts": "2026-10-12 10:05:00",
                                    "channel": "ssh",
                                    "confidence": "high",
                                    "evidence": "device-config …",
                                }
                            ],
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    settings = Settings(state_dir=state)
    monkeypatch.setattr(
        "netenforcer.dashboard.attribution_service.get_settings",
        lambda: settings,
    )
    return TestClient(app)


def test_list_attribution(client: TestClient) -> None:
    res = client.get("/api/attribution")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["user"] == "operador1"
    assert data[0]["confidence"] == "high"
    assert data[0]["sourceIp"] == "10.2.10.10"
    assert len(data[0]["changes"]) == 1
    assert data[0]["changes"][0]["operation"] == "added"
    assert data[0]["changes"][0]["channel"] == "ssh"


def test_get_attribution_device(client: TestClient) -> None:
    res = client.get("/api/devices/r1/attribution")
    assert res.status_code == 200
    assert res.json()["host"] == "r1"


def test_get_attribution_404(client: TestClient) -> None:
    res = client.get("/api/devices/r99/attribution")
    assert res.status_code == 404
