"""Eventos de auditoría guardados (``audit_events``): hallazgos, cierre y acciones."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping

import pytest
from fastapi.testclient import TestClient

from netenforcer.dashboard import api as api_module
from netenforcer.dashboard import audit_log
from netenforcer.dashboard.audit_log import Finding, Snapshot


@dataclass
class _Line:
    type: str
    text: str


@dataclass
class _Device:
    id: str
    status: str
    type: str = "FRR"
    diff: list[_Line] = field(default_factory=list)


SW = "meraki-q2dx-xlmj-7ggd"
OFF = "switch-port Perimetral 1 2 disabled trunk vlan 100"
ON = "switch-port Perimetral 1 2 enabled trunk vlan 100"


class FakeStore:
    """Store en memoria con el mismo contrato que ``PgAuditStore``."""

    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []

    def open_findings(self) -> list[dict[str, Any]]:
        return [r for r in self.rows if r.get("dedupe_key") and not r.get("resolved_at")]

    def insert(self, row: Mapping[str, Any]) -> str:
        prefix = audit_log.event_prefix(row["category"])
        seq = sum(1 for r in self.rows if r["event_id"].startswith(prefix)) + 1
        event_id = f"{prefix}{seq:03d}"
        self.rows.append({**row, "event_id": event_id, "created_at": datetime.now(timezone.utc)})
        return event_id

    def fill_attribution(self, event_id: str, finding: Finding) -> None:
        row = next(r for r in self.rows if r["event_id"] == event_id)
        row.update(username=finding.username, source_ip=finding.source_ip)

    def fill_source_ip(self, event_id: str, source_ip: str) -> None:
        row = next(r for r in self.rows if r["event_id"] == event_id)
        if not row.get("source_ip"):
            row.update(source_ip=source_ip)

    def resolve(self, event_id: str, resolved_by: str | None) -> None:
        row = next(r for r in self.rows if r["event_id"] == event_id)
        row.update(resolved_at=datetime.now(timezone.utc), resolved_by=resolved_by)

    def recent_action(self, host_id: str, since: datetime) -> str | None:
        hits = [
            r
            for r in self.rows
            if r["category"] == "accion"
            and r["status"] == "applied"
            and audit_log.action_matches_host(r["host_id"], host_id)
        ]
        return hits[-1]["event_id"] if hits else None

    def review(self, host_id: str, username: str | None, source_ip: str, reviewed: bool) -> int:
        hits = [
            r
            for r in self.rows
            if r["category"] == "drift"
            and r["host_id"] == host_id
            and (not reviewed or not r.get("reviewed_at"))
            and (reviewed or not r.get("resolved_at"))
        ]
        for r in hits:
            r.update(
                reviewed_at=datetime.now(timezone.utc) if reviewed else None,
                reviewed_by=username if reviewed else None,
                reviewed_ip=source_ip if reviewed else None,
            )
        return len(hits)

    def get(self, event_id: str) -> dict[str, Any] | None:
        return next((r for r in self.rows if r["event_id"] == event_id), None)

    def open_drift(self, host_id: str) -> list[dict[str, Any]]:
        return [
            r
            for r in self.rows
            if r["category"] == "drift" and r["host_id"] == host_id and not r.get("resolved_at")
        ]

    def recent_drift(self, since: datetime) -> list[dict[str, Any]]:
        return [r for r in self.rows if r["category"] == "drift" and r["created_at"] >= since]

    def resolved_by(self, event_id: str) -> list[dict[str, Any]]:
        return [r for r in self.rows if r.get("resolved_by") == event_id]

    def mark_exported(self, event_ids: list[str], username: str | None, source_ip: str) -> None:
        for r in self.rows:
            if r["event_id"] in event_ids:
                r.update(
                    exported_at=datetime.now(timezone.utc),
                    exported_by=username,
                    exported_ip=source_ip,
                    export_count=int(r.get("export_count") or 0) + 1,
                )

    def pending_requests(self, host_id: str | None = None) -> list[dict[str, Any]]:
        return [
            r
            for r in self.rows
            if r["category"] == "solicitud"
            and r.get("status") == "pending"
            and (not host_id or r["host_id"] == host_id)
        ]

    def requests_for(self, host_id: str) -> list[dict[str, Any]]:
        return [r for r in self.rows if r["category"] == "solicitud" and r["host_id"] == host_id]

    def decide_request(
        self, event_id: str, status: str, by: str | None, ip: str, note: str, ref: str | None
    ) -> bool:
        row = self.get(event_id)
        if not row or row.get("status") != "pending":
            return False
        row.update(status=status, decided_by=by, decided_ip=ip, decision_note=note, ref=ref)
        row["resolved_at"] = datetime.now(timezone.utc)
        return True

    def approve_expired(
        self, event_id: str, by: str | None, ip: str, note: str, ref: str, since: datetime
    ) -> bool:
        row = self.get(event_id)
        if not row or row.get("status") != "expired" or row.get("decided_by"):
            return False
        if row["resolved_at"] < since:
            return False
        row.update(status="approved", decided_by=by, decided_ip=ip, decision_note=note, ref=ref)
        return True

    def list(
        self,
        category: str | None,
        limit: int,
        days: int | None = None,
        host_id: str | None = None,
    ) -> list[dict[str, Any]]:
        since = datetime.now(timezone.utc) - timedelta(days=days or 100000)
        rows = [
            r
            for r in self.rows
            if (not category or r["category"] == category)
            and (not host_id or r["host_id"] == host_id)
            and r["created_at"] >= since
        ]
        return list(reversed(rows))[:limit]


def _meraki_devices() -> list[_Device]:
    diff = [_Line("removed", ON), _Line("added", OFF)]
    return [
        _Device("meraki", "drift", "Cisco Meraki MX", diff),
        _Device(SW, "drift", "Cisco Meraki MS120-24", diff),
        _Device("r1", "sync"),
    ]


def test_drift_meraki_queda_en_el_equipo_y_no_en_la_red() -> None:
    attribution = {
        "meraki": {
            "changes": [
                {"operation": "added", "line": OFF, "user": "ISIDORA", "channel": "meraki"},
            ]
        }
    }
    found, known = audit_log.drift_findings(_meraki_devices(), attribution)
    assert {f.host_id for f in found.values()} == {SW}
    added = next(f for f in found.values() if f.operation == "added")
    assert added.description == "Línea agregada"
    assert added.username == "ISIDORA"
    removed = next(f for f in found.values() if f.operation == "removed")
    assert removed.description == "Línea eliminada"
    assert known == {"meraki", SW, "r1"}


def test_linea_solo_de_la_red_va_al_mx() -> None:
    devices = [
        _Device("meraki", "drift", "Cisco Meraki MX", [_Line("added", "vlan 40 name X")]),
        _Device("meraki-mx-1", "sync", "Cisco Meraki MX100"),
    ]
    found, _ = audit_log.drift_findings(devices, {})
    assert [f.host_id for f in found.values()] == ["meraki-mx-1"]


def test_enlaces_y_vpn_sin_la_red_meraki() -> None:
    topo = {
        "nodes": [
            {"id": SW, "label": "Perimetral 1"},
            {"id": "ap1", "label": "NE-LAB-AP1-P1"},
            {"id": "meraki", "driftStatus": "drift"},
        ],
        "links": [
            {"id": "l1", "a": SW, "b": "ap1", "aIf": "Port 2", "state": "down", "detail": "x"},
            {"id": "l2", "a": "r1", "b": "r2", "state": "up"},
        ],
        "vpn": {"available": True, "established": False, "detail": "DOWN"},
    }
    found = audit_log.link_findings(topo)
    # La Configuración de red Meraki no es un enlace: su drift queda en el equipo.
    assert set(found) == {"enlace|l1|down", "enlace|vpn-meraki|down"}
    assert found["enlace|l1|down"].description.startswith(
        "Perimetral 1 (Port 2) ↔ NE-LAB-AP1-P1: enlace caído"
    )


def test_sync_no_repite_y_cierra_con_la_accion() -> None:
    store = FakeStore()
    found, known = audit_log.drift_findings(_meraki_devices(), {})
    snap = Snapshot(findings=found, known_hosts=known, topology_ok=True)
    assert audit_log.sync(store, snap)["nuevos"] == 2
    assert audit_log.sync(store, snap)["nuevos"] == 0  # el mismo hallazgo abierto no se repite

    action = audit_log.record_action(
        action="rollback",
        host_id=SW,
        username="isidora",
        source_ip="10.0.0.5",
        reason="Volver el puerto 2 a la SoT",
        status="applied",
        ref="RB-1",
        description="Rollback",
        store=store,
    )
    assert action and action.startswith("AC-")
    after = Snapshot(findings={}, known_hosts={SW}, topology_ok=True)
    assert audit_log.sync(store, after)["cerrados"] == 2
    assert all(r["resolved_by"] == action for r in store.rows if r["category"] == "drift")


def test_sync_meraki_resuelto_por_con_accion_en_otro_hijo() -> None:
    """Rollback registrado en el MX debe cerrar drift del MS con «Resuelto por»."""
    store = FakeStore()
    found, known = audit_log.drift_findings(_meraki_devices(), {})
    audit_log.sync(store, Snapshot(found, known, True))
    mx = "meraki-q2kx-aaaa-1111"
    action = audit_log.record_action(
        action="rollback",
        host_id=mx,
        username="cristian",
        source_ip="10.0.0.8",
        reason="Rollback sitio Meraki",
        status="applied",
        ref="RB-MRK",
        description="Rollback",
        store=store,
    )
    after = Snapshot(findings={}, known_hosts={SW, mx}, topology_ok=True)
    assert audit_log.sync(store, after)["cerrados"] == 2
    drifts = [r for r in store.rows if r["category"] == "drift"]
    assert all(r["host_id"] == SW for r in drifts)
    assert all(r["resolved_by"] == action for r in drifts)


def test_sync_no_cierra_lo_que_no_pudo_revisar() -> None:
    store = FakeStore()
    found, known = audit_log.drift_findings(_meraki_devices(), {})
    audit_log.sync(store, Snapshot(found, known, True))
    blind = Snapshot(findings={}, known_hosts=set(), topology_ok=False)
    assert audit_log.sync(store, blind)["cerrados"] == 0


def test_sync_completa_atribucion_tardia() -> None:
    store = FakeStore()
    f = Finding(key="drift|r1|added|x", category="drift", host_id="r1", description="d")
    audit_log.sync(store, Snapshot({f.key: f}, {"r1"}, True))
    later = Finding(
        key=f.key,
        category="drift",
        host_id="r1",
        description="d",
        username="u",
        source_ip="1.2.3.4",
    )
    assert audit_log.sync(store, Snapshot({f.key: later}, {"r1"}, True))["atribuidos"] == 1
    assert store.rows[0]["source_ip"] == "1.2.3.4"


def test_id_corto_por_tipo() -> None:
    now = datetime(2026, 11, 4, 15, 0, tzinfo=timezone.utc)
    assert audit_log.event_prefix("drift", now) == "DR-1104-"
    assert audit_log.event_prefix("accion", now) == "AC-1104-"
    assert audit_log.event_prefix("enlace", now) == "EN-1104-"


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> tuple[TestClient, FakeStore]:
    monkeypatch.setenv("AUTH_PROVIDER", "")
    store = FakeStore()
    monkeypatch.setattr(audit_log, "get_store", lambda settings=None: store)
    monkeypatch.setattr(audit_log, "scan", lambda *a, **k: None)
    return TestClient(api_module.app), store


def test_api_lista_eventos(client: tuple[TestClient, FakeStore]) -> None:
    http, store = client
    store.insert({"category": "enlace", "host_id": "l1", "description": "caído"})
    rows = http.get("/api/audit-events", params={"category": "enlace"}).json()
    assert rows[0]["id"].startswith("EN-") and rows[0]["description"] == "caído"


def test_rollback_queda_registrado_con_ip_y_nota(
    client: tuple[TestClient, FakeStore], monkeypatch: pytest.MonkeyPatch
) -> None:
    http, store = client

    def _fake(device_id: str, body: dict[str, Any]) -> dict[str, Any]:
        return {"status": "applied", "auditId": "RB-r1-1", "sotCommit": "abc1234def"}

    monkeypatch.setattr(api_module, "apply_rollback", _fake)
    body = {"operator": "isidora", "reason": "Cambio no autorizado en r1"}
    r = http.post("/api/devices/r1/rollback", json=body, headers={"X-Forwarded-For": "10.9.8.7"})
    assert r.status_code == 200
    row = store.rows[-1]
    assert row["category"] == "accion" and row["action"] == "rollback"
    assert row["source_ip"] == "10.9.8.7" and row["reason"] == "Cambio no autorizado en r1"
    assert row["ref"] == "RB-r1-1" and row["username"] == "isidora"


def test_api_historial_30_dias_trae_todos_los_tipos(client: tuple[TestClient, FakeStore]) -> None:
    http, store = client
    for cat in ("drift", "accion", "enlace"):
        store.insert({"category": cat, "host_id": "r1", "description": cat})
    store.insert({"category": "drift", "host_id": "r2", "description": "viejo"})
    store.rows[-1]["created_at"] = datetime.now(timezone.utc) - timedelta(days=40)
    rows = http.get("/api/audit-events", params={"days": 30}).json()
    assert sorted(r["category"] for r in rows) == ["accion", "drift", "enlace"]


def test_revisada_queda_para_todos_con_usuario_e_ip(client: tuple[TestClient, FakeStore]) -> None:
    http, store = client
    store.insert({"category": "drift", "host_id": "r1", "description": "Línea agregada"})
    store.insert({"category": "drift", "host_id": "r2", "description": "Línea agregada"})
    r = http.post(
        "/api/devices/r1/review",
        json={"reviewed": True, "operator": "isidora"},
        headers={"X-Forwarded-For": "10.1.2.3"},
    )
    assert r.status_code == 200 and r.json()["updated"] == 1
    rows = {e["hostId"]: e for e in http.get("/api/audit-events").json()}
    assert rows["r1"]["reviewedBy"] == "isidora" and rows["r1"]["reviewedIp"] == "10.1.2.3"
    assert rows["r2"]["reviewedAt"] is None
    r = http.post("/api/devices/r1/review", json={"reviewed": False, "operator": "isidora"})
    assert r.json()["updated"] == 1
    assert http.get("/api/audit-events").json()[-1]["reviewedBy"] is None


def test_drift_guarda_contexto_y_sot() -> None:
    diff = [
        _Line("unchanged", "router bgp 65001"),
        _Line("unchanged", "neighbor 10.1.12.2 next-hop-self"),
        _Line("removed", "neighbor 203.0.113.1 maximum-prefix 100"),
        _Line("unchanged", "neighbor 203.0.113.1 route-map RM-ISP-IN in"),
    ]
    found, known = audit_log.drift_findings([_Device("r1", "drift", "FRR", diff)], {})
    f = next(iter(found.values()))
    assert f.context.splitlines()[2] == "=> - neighbor 203.0.113.1 maximum-prefix 100"
    assert f.context.splitlines()[0] == "     router bgp 65001"
    store = FakeStore()
    audit_log.sync(store, Snapshot(found, known, True, sot_commit="abc1234"))
    assert store.rows[0]["sot_commit"] == "abc1234" and store.rows[0]["context"] == f.context


def test_evidencia_txt_legible_con_hash() -> None:
    store = FakeStore()
    store.insert(
        {
            "category": "drift",
            "host_id": "r1",
            "operation": "removed",
            "line": "neighbor 203.0.113.1 maximum-prefix 100",
            "description": "Línea eliminada",
            "context": "=> - neighbor 203.0.113.1 maximum-prefix 100",
            "sot_commit": "abc1234",
        }
    )
    text = audit_log.evidence_text(
        store.rows,
        store=store,
        device={"id": "r1", "label": "r1", "type": "FRR", "ip": "172.20.20.21"},
        exporter="isidora",
        exporter_ip="10.1.2.3",
    )
    assert text.startswith("EVIDENCIA DE AUDITORÍA")
    assert "Equipo: r1 (FRR · 172.20.20.21)" in text
    assert "- neighbor 203.0.113.1 maximum-prefix 100" in text
    assert "Usuario del cambio: No identificado" in text and "SoT comparada: abc1234" in text
    assert "Exportado por: isidora desde 10.1.2.3" in text
    body, _, tail = text.partition("\n" + "-" * 60 + "\n")
    import hashlib

    assert hashlib.sha256(body.encode("utf-8")).hexdigest() in tail


def test_evidencia_de_accion_lista_lo_que_cerro() -> None:
    store = FakeStore()
    store.insert({"category": "drift", "host_id": "r1", "operation": "added", "line": "x"})
    ac = store.insert(
        {
            "category": "accion",
            "host_id": "r1",
            "action": "rollback",
            "status": "applied",
            "username": "isidora",
            "source_ip": "10.1.2.3",
            "reason": "Cambio no autorizado",
            "ref": "RB-1",
            "description": "Rollback a la SoT abc",
        }
    )
    store.resolve(store.rows[0]["event_id"], ac)
    text = audit_log.evidence_text(
        [store.get(ac)], store=store, device=None, exporter="u", exporter_ip=""
    )
    assert "Acción: Rollback" in text and "Nota (por qué): Cambio no autorizado" in text
    assert store.rows[0]["event_id"] in text and "Alertas que cerró:" in text


def test_api_evidencia_descarga_txt_y_queda_registrada(
    client: tuple[TestClient, FakeStore], monkeypatch: pytest.MonkeyPatch
) -> None:
    http, store = client
    monkeypatch.setattr(api_module, "_device_info", lambda host_id: None)
    eid = store.insert({"category": "drift", "host_id": "r1", "operation": "added", "line": "x"})
    r = http.get(f"/api/audit-events/{eid}/evidence", headers={"X-Forwarded-For": "10.9.9.9"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/plain")
    assert f"evidencia-{eid}.txt" in r.headers["content-disposition"]
    assert eid in r.text
    assert store.rows[0]["export_count"] == 1 and store.rows[0]["exported_ip"] == "10.9.9.9"
    r = http.get("/api/devices/r1/evidence")
    assert r.status_code == 200 and eid in r.text and store.rows[0]["export_count"] == 2
    assert http.get("/api/audit-events/NO-EXISTE/evidence").status_code == 404


def test_solicitud_vence_si_el_drift_cambia() -> None:
    store = FakeStore()
    eid = audit_log.record_request(
        host_id="r1",
        username="op",
        source_ip="1.1.1.1",
        reason="x" * 12,
        fingerprint="A",
        store=store,
    )
    assert eid.startswith("SO-")
    same = Snapshot({}, {"r1"}, True, fingerprints={"r1": "A"})
    assert audit_log.sync(store, same)["vencidas"] == 0
    other = Snapshot({}, {"r1"}, True, fingerprints={"r1": "B"})
    assert audit_log.sync(store, other)["vencidas"] == 1
    assert store.get(eid)["status"] == "expired" and store.get(eid)["decision_note"]


def test_sync_en_arranque_no_guarda_drift_nuevo_pero_cierra_los_abiertos() -> None:
    store = FakeStore()
    old = Finding(key="drift|r1|removed|a", category="drift", host_id="r1", description="d")
    audit_log.sync(store, Snapshot({old.key: old}, {"r1"}, True))
    # Extracción incompleta del arranque: el drift viejo ya no se ve y aparecen líneas "eliminadas".
    noise = {
        f"drift|r1|removed|{n}": Finding(
            key=f"drift|r1|removed|{n}", category="drift", host_id="r1", description="d"
        )
        for n in ("b", "c")
    }
    stats = audit_log.sync(store, Snapshot(noise, {"r1"}, True), booting=True)
    assert stats["nuevos"] == 0 and stats["omitidos"] == 2 and stats["cerrados"] == 1
    assert len(store.rows) == 1  # solo el que ya estaba
    # Con el lab listo, lo mismo sí se guarda.
    assert audit_log.sync(store, Snapshot(noise, {"r1"}, True))["nuevos"] == 2


def test_sync_en_arranque_no_vence_solicitudes() -> None:
    store = FakeStore()
    eid = audit_log.record_request(
        host_id="r1",
        username="op",
        source_ip="1.1.1.1",
        reason="x" * 12,
        fingerprint="A",
        store=store,
    )
    other = Snapshot({}, {"r1"}, True, fingerprints={"r1": "B"})
    assert audit_log.sync(store, other, booting=True)["vencidas"] == 0
    assert store.get(eid)["status"] == "pending"


@pytest.mark.parametrize(("reason", "nuevos"), [("El lab está arrancando", 0), (None, 1)])
def test_scan_respeta_el_candado_de_arranque(
    monkeypatch: pytest.MonkeyPatch, reason: str | None, nuevos: int
) -> None:
    store = FakeStore()
    f = Finding(key="drift|r1|removed|x", category="drift", host_id="r1", description="d")
    monkeypatch.setattr(audit_log, "take_snapshot", lambda _s: Snapshot({f.key: f}, {"r1"}, True))
    monkeypatch.setattr(audit_log, "_late_attribution", lambda _st, _s: 0)
    monkeypatch.setattr(audit_log, "lab_boot_block_reason", lambda: reason)
    stats = audit_log.scan(store=store)
    assert stats is not None and stats["nuevos"] == nuevos and stats["omitidos"] == 1 - nuevos
    assert len(store.rows) == nuevos


@dataclass
class _Detail:
    id: str
    status: str
    diff: list[_Line]


def _drift_device(monkeypatch: pytest.MonkeyPatch, text: str = "x") -> None:
    dev = _Detail("r1", "drift", [_Line("added", text)])
    monkeypatch.setattr(api_module, "get_device", lambda device_id: dev)


def test_api_solicitud_crear_rechazar_y_aprobar(
    client: tuple[TestClient, FakeStore], monkeypatch: pytest.MonkeyPatch
) -> None:
    http, store = client
    _drift_device(monkeypatch)
    url = "/api/devices/r1/sot-request"
    body = {"operator": "usuario3", "reason": "Cambio aprobado por CHG-051", "confirm": "r1"}
    assert http.post(url, json={**body, "confirm": "otro"}).status_code == 400
    r = http.post(url, json=body, headers={"X-Forwarded-For": "10.0.0.7"})
    assert r.status_code == 200
    so = r.json()["id"]
    assert so.startswith("SO-") and store.get(so)["source_ip"] == "10.0.0.7"
    assert http.post(url, json=body).status_code == 409  # una pendiente por equipo

    reject = f"/api/sot-requests/{so}/reject"
    ok = http.post(reject, json={"operator": "isidora"})
    assert ok.status_code == 200 and store.get(so)["status"] == "rejected"
    assert store.get(so)["decision_note"] == audit_log.REJECT_NOTE
    assert http.post(reject, json={"operator": "isidora"}).status_code == 409
    # Rechazada para este drift: no se puede volver a pedir; con otro drift, sí.
    again = http.post(url, json=body)
    assert again.status_code == 409 and "Rollback" in again.json()["detail"]
    _drift_device(monkeypatch, "drift distinto")

    so2 = http.post(url, json=body).json()["id"]
    seen: list[dict[str, Any]] = []
    monkeypatch.setattr(
        api_module, "apply_sot_refresh", lambda d, b: seen.append(b) or {"status": "applied"}
    )
    sot = {"operator": "admin", "requestId": so2}  # sin nota ni confirmación: salen de la solicitud
    r = http.post("/api/devices/r1/sot/refresh", json=sot)
    assert r.status_code == 200 and r.json()["requestId"] == so2
    row = store.get(so2)
    assert row["status"] == "approved" and row["decided_by"] == "admin"
    assert row["ref"].startswith("AC-")
    assert seen[0]["confirm"] == "r1"
    assert seen[0]["reason"] == f"Aprobación de {so2}: Cambio aprobado por CHG-051"


def test_api_aprobar_solicitud_que_el_barrido_vence_durante_la_aprobacion(
    client: tuple[TestClient, FakeStore], monkeypatch: pytest.MonkeyPatch
) -> None:
    """SO-1113-001: el barrido vio el drift resuelto y la venció antes de cerrarla la API."""
    http, store = client
    _drift_device(monkeypatch)
    body = {"operator": "giovanni", "reason": "Descripción del enlace r4-acc2", "confirm": "r1"}
    so = http.post("/api/devices/r1/sot-request", json=body).json()["id"]

    def apply_y_barrido(_d: str, _b: dict[str, Any]) -> dict[str, Any]:
        store.decide_request(so, "expired", None, "", audit_log.EXPIRED_NOTE, None)
        return {"status": "applied"}

    monkeypatch.setattr(api_module, "apply_sot_refresh", apply_y_barrido)
    r = http.post("/api/devices/r1/sot/refresh", json={"operator": "admin", "requestId": so})
    assert r.status_code == 200
    row = store.get(so)
    assert row["status"] == "approved" and row["decided_by"] == "admin"
    assert row["ref"].startswith("AC-")


def test_api_aprobar_solicitud_vencida_no_aplica(
    client: tuple[TestClient, FakeStore], monkeypatch: pytest.MonkeyPatch
) -> None:
    http, store = client
    _drift_device(monkeypatch, "linea original")
    body = {"operator": "usuario3", "reason": "Cambio aprobado por CHG-051", "confirm": "r1"}
    so = http.post("/api/devices/r1/sot-request", json=body).json()["id"]
    _drift_device(monkeypatch, "otra linea")  # el drift cambió
    applied: list[str] = []
    monkeypatch.setattr(api_module, "apply_sot_refresh", lambda d, b: applied.append(d) or {})
    sot = {"operator": "admin", "reason": "Aprobada la solicitud", "requestId": so}
    r = http.post("/api/devices/r1/sot/refresh", json=sot)
    assert r.status_code == 409 and "venció" in r.json()["detail"]
    assert not applied and store.get(so)["status"] == "expired"


def test_api_bitacora_del_equipo_30_dias(client: tuple[TestClient, FakeStore]) -> None:
    http, store = client
    store.insert({"category": "drift", "host_id": "r1", "description": "r1 nuevo"})
    store.insert({"category": "accion", "host_id": "r1", "description": "rollback r1"})
    store.insert({"category": "drift", "host_id": "r2", "description": "otro equipo"})
    store.insert({"category": "drift", "host_id": "r1", "description": "r1 viejo"})
    store.rows[-1]["created_at"] = datetime.now(timezone.utc) - timedelta(days=45)
    rows = http.get("/api/audit-events", params={"host_id": "r1", "days": 30}).json()
    assert sorted(r["description"] for r in rows) == ["r1 nuevo", "rollback r1"]
    assert len(store.rows) == 4  # lo antiguo no se borra: solo no se muestra


def test_firewall_meraki_no_es_enlace_ni_se_solicita(client: tuple[TestClient, FakeStore]) -> None:
    topo = {"nodes": [{"id": "meraki", "driftStatus": "drift"}], "links": [], "vpn": {}}
    assert audit_log.link_findings(topo) == {}
    http, _ = client
    body = {"operator": "usuario3", "reason": "Cambio aprobado por CHG-051", "confirm": "meraki"}
    r = http.post("/api/devices/meraki/sot-request", json=body)
    assert r.status_code == 400 and "equipo" in r.json()["detail"]


def test_api_actualizar_sot_directo_sin_nota_ni_confirmacion(
    client: tuple[TestClient, FakeStore], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Desde Inventario se ve igual que Aceptar: la API completa confirmación y nota."""
    http, store = client
    seen: list[dict[str, Any]] = []
    monkeypatch.setattr(
        api_module, "apply_sot_refresh", lambda d, b: seen.append(b) or {"status": "applied"}
    )
    r = http.post("/api/devices/r1/sot/refresh", json={"operator": "isidora"})
    assert r.status_code == 200
    assert seen[0]["confirm"] == "r1"
    assert seen[0]["reason"] == "Actualizar SoT directo desde Inventario"
    accion = [x for x in store.rows if x["category"] == "accion"][0]
    assert accion["reason"] == "Actualizar SoT directo desde Inventario"


# --- Atribución tardía (05/11: drift guardado sin usuario y resuelto antes de la evidencia) ----


def _drift_row(store: FakeStore, host: str, op: str, line: str, seen: datetime) -> dict[str, Any]:
    store.insert(
        {
            "category": "drift",
            "host_id": host,
            "dedupe_key": f"drift|{host}|{op}|{line}",
            "operation": op,
            "line": line,
            "username": None,
        }
    )
    row = store.rows[-1]
    row["created_at"] = seen
    return row


def _syslog(*lines: str) -> list[Any]:
    from netenforcer.atribucion.correlate import parse_syslog

    return parse_syslog("\n".join(lines))


_SEEN = datetime(2026, 11, 5, 23, 47, 16, tzinfo=timezone.utc)
_CRISTIAN = (
    "Nov  5 23:49:05 r2 device-config: config change by=cristian host=r2 "
    "at=2026-11-05T23:49:03Z session=S1 canal=cli-web from=198.51.100.9 op=added "
    'line="description test actualizacion SoT" source=ne-acceso'
)


def test_fill_late_completa_drift_ya_resuelto_con_el_syslog() -> None:
    """La sesión interactiva se registró al salir, con el drift ya resuelto: igual se completa."""
    store = FakeStore()
    row = _drift_row(store, "r2", "added", "description test actualizacion SoT", _SEEN)
    row["resolved_at"] = _SEEN + timedelta(minutes=2)
    n = audit_log.fill_late(
        store, store.recent_drift(_SEEN - timedelta(hours=1)), _syslog(_CRISTIAN), []
    )
    assert n == 1
    assert row["username"] == "cristian" and row["source_ip"] == "198.51.100.9"


def test_fill_late_sin_evidencia_no_inventa_usuario() -> None:
    store = FakeStore()
    row = _drift_row(store, "r1", "removed", "router bgp 65001", _SEEN)
    other = _drift_row(store, "r2", "added", "shutdown", _SEEN)
    n = audit_log.fill_late(store, list(store.rows), _syslog(_CRISTIAN), [])
    assert n == 0 and row["username"] is None and other["username"] is None


def test_fill_late_exit_hereda_del_mismo_barrido() -> None:
    store = FakeStore()
    linea = _drift_row(store, "r2", "added", "description test actualizacion SoT", _SEEN)
    salida = _drift_row(store, "r2", "added", "exit", _SEEN + timedelta(seconds=1))
    aislada = _drift_row(store, "r1", "added", "exit", _SEEN)
    audit_log.fill_late(store, list(store.rows), _syslog(_CRISTIAN), [])
    assert linea["username"] == "cristian" and salida["username"] == "cristian"
    assert aislada["username"] is None


_GIO_RUN_COMMAND = (
    "Nov  5 23:47:10 r3 device-config: config change by=giovanni host=r3 "
    "at=2026-11-05T23:47:08Z session=S2 canal=consola ssm=cmd:1e3ac8a9-7067 origen=pendiente "
    'op=added line="ip route 10.99.0.0/16 Null0" source=ne-acceso'
)
_GIO_ORIGEN = (
    "Nov  5 23:48:30 r3 device-auth: origin user=giovanni host=r3 at=2026-11-05T23:48:30Z "
    "session=S2 ssm=cmd:1e3ac8a9-7067 from=198.51.100.7 source=ne-acceso"
)


def test_fill_late_ip_de_run_command_llega_despues_del_usuario() -> None:
    """Msg 54 de R4: el evento ya tiene usuario; la IP (CloudTrail) llega minutos después."""
    store = FakeStore()
    row = _drift_row(store, "r3", "added", "ip route 10.99.0.0/16 Null0", _SEEN)
    row["username"] = "giovanni"
    syslog = _syslog(_GIO_RUN_COMMAND)
    assert audit_log.fill_late(store, [row], syslog, []) == 0
    assert row.get("source_ip") is None  # todavía sin la línea «origin»
    assert audit_log.fill_late(store, [row], _syslog(_GIO_RUN_COMMAND, _GIO_ORIGEN), []) == 1
    assert row["username"] == "giovanni" and row["source_ip"] == "198.51.100.7"


def test_fill_late_ip_no_se_toma_de_otro_usuario() -> None:
    store = FakeStore()
    row = _drift_row(store, "r3", "added", "ip route 10.99.0.0/16 Null0", _SEEN)
    row["username"] = "cristian"
    assert audit_log.fill_late(store, [row], _syslog(_GIO_RUN_COMMAND, _GIO_ORIGEN), []) == 0
    assert row.get("source_ip") is None


def test_fill_late_meraki_con_change_log() -> None:
    store = FakeStore()
    seen = datetime(2026, 11, 5, 4, 4, 59, tzinfo=timezone.utc)
    line = "firewall-l7 deny applicationCategory meraki:layer7/category/8"
    row = _drift_row(store, "meraki-q2jn-stxx-jb35", "removed", line, seen)
    old = (
        '{"l7FirewallRules":[{"policy":"deny","type":"applicationCategory",'
        '"value":{"id":"meraki:layer7/category/8"}}]}'
    )
    change = {
        "ts": "2026-11-05T04:04:39.000Z",
        "adminEmail": "giovanni@example.org",
        "page": "via API",
        "label": "PUT /api/v1/networks/N_1/appliance/firewall/l7FirewallRules",
        "oldValue": old,
        "newValue": old.replace("category/8", "category/17"),
    }
    assert audit_log.fill_late(store, [row], [], [change]) == 1
    assert row["username"] == "giovanni@example.org"
