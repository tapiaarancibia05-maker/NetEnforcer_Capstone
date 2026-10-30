"""Tests de los endpoints de acciones y del expediente de control de cambios."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from netenforcer.dashboard import api
from netenforcer.remediacion.rollback import RollbackError
from netenforcer.sot.history_db import ChangeControlRow
from netenforcer.sot.promote import PromoteError

client = TestClient(api.app)


def _row(**kw: Any) -> ChangeControlRow:
    base = {
        "id": 1,
        "created_at": "2026-10-28 22:10:00+00",
        "audit_id": "RB-r1-20261028T221000Z",
        "action": "rollback",
        "host_id": "r1",
        "status": "applied",
        "operator": "isidora",
        "reason": "Vuelta a la SoT tras prueba de drift",
        "ticket": "CHG-QA-001",
        "verification_status": "sync",
        "change_count": 3,
        "sot_commit": "abc1234",
    }
    base.update(kw)
    return ChangeControlRow(**base)


def test_change_control_global_con_filtros(monkeypatch: pytest.MonkeyPatch) -> None:
    llamadas: list[dict[str, Any]] = []

    def fake(**kw: Any) -> list[ChangeControlRow]:
        llamadas.append(kw)
        return [_row()]

    monkeypatch.setattr(api, "list_change_control_events", fake)
    res = client.get("/api/change-control?limit=10&host_id=r1&action=rollback")
    assert res.status_code == 200
    data = res.json()
    assert data == [
        {
            "id": 1,
            "createdAt": "2026-10-28 22:10:00+00",
            "auditId": "RB-r1-20261028T221000Z",
            "action": "rollback",
            "hostId": "r1",
            "status": "applied",
            "operator": "isidora",
            "reason": "Vuelta a la SoT tras prueba de drift",
            "ticket": "CHG-QA-001",
            "verificationStatus": "sync",
            "changeCount": 3,
            "sotCommit": "abc1234",
        }
    ]
    assert llamadas == [{"limit": 10, "host_id": "r1", "action": "rollback"}]


def test_change_control_rechaza_accion_desconocida() -> None:
    assert client.get("/api/change-control?action=borrar").status_code == 422
    assert client.get("/api/change-control?limit=0").status_code == 422


def test_change_control_por_equipo(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake(**kw: Any) -> list[ChangeControlRow]:
        assert kw == {"limit": 50, "host_id": "meraki-q2dx-aaaa-bbbb"}
        return [_row(action="promote", host_id="meraki-q2dx-aaaa-bbbb", verification_status=None)]

    monkeypatch.setattr(api, "list_change_control_events", fake)
    res = client.get("/api/devices/meraki-q2dx-aaaa-bbbb/change-control")
    assert res.status_code == 200
    assert res.json()[0]["action"] == "promote"
    assert res.json()[0]["verificationStatus"] is None


def test_change_control_sin_bd_devuelve_lista_vacia(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, "list_change_control_events", lambda **_kw: [])
    res = client.get("/api/devices/r1/change-control")
    assert res.status_code == 200
    assert res.json() == []


def test_sot_info(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, "sot_git_info", lambda: {"commit": "abc1234", "branch": "qa/sot"})
    res = client.get("/api/sot")
    assert res.status_code == 200
    assert res.json()["commit"] == "abc1234"


def test_rollback_ok_y_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, "apply_rollback", lambda host, body: {"status": "applied", "h": host})
    res = client.post("/api/devices/r1/rollback", json={"operator": "isidora"})
    assert res.status_code == 200
    assert res.json() == {"status": "applied", "h": "r1"}

    def falla(host: str, body: dict[str, Any]) -> dict[str, Any]:
        raise RollbackError("El rollback solo aplica a equipos con drift")

    monkeypatch.setattr(api, "apply_rollback", falla)
    res = client.post("/api/devices/r1/rollback", json={})
    assert res.status_code == 400
    assert res.json()["detail"] == "El rollback solo aplica a equipos con drift"


def test_sot_refresh_ok_y_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, "apply_sot_refresh", lambda host, body: {"status": "noop"})
    res = client.post("/api/devices/r1/sot/refresh", json={"operator": "isidora"})
    assert res.status_code == 200
    assert res.json()["status"] == "noop"

    def falla(host: str, body: dict[str, Any]) -> dict[str, Any]:
        raise PromoteError("Indica el usuario operador")

    monkeypatch.setattr(api, "apply_sot_refresh", falla)
    res = client.post("/api/devices/r1/sot/refresh", json={})
    assert res.status_code == 400
    assert res.json()["detail"] == "Indica el usuario operador"
