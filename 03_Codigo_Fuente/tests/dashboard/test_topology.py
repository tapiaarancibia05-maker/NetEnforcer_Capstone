"""Tests del snapshot de topología (sin docker real)."""

from __future__ import annotations

from pathlib import Path

from netenforcer.config.settings import Settings
from netenforcer.dashboard import topology_service as topo


def test_build_topology_with_mocks(monkeypatch, tmp_path: Path) -> None:
    """Con docker/OSPF/VPN mockeados, el JSON tiene nodos, links y summary."""
    sot = tmp_path / "sot"
    (sot / "frr").mkdir(parents=True)
    (sot / "fw1").mkdir()
    (sot / "meraki").mkdir()
    for name in ("r1", "r2", "r3", "r4", "sw1"):
        (sot / "frr" / f"{name}.conf").write_text(f"hostname {name}\n", encoding="utf-8")
    (sot / "fw1" / "fw1.rules").write_text(
        "*filter\n:FORWARD DROP [0:0]\nCOMMIT\n", encoding="utf-8"
    )
    (sot / "meraki" / "netenforcer_duoc.txt").write_text(
        "organization DuocUC\n", encoding="utf-8"
    )
    extracted = tmp_path / "extracted"
    extracted.mkdir()
    for name in ("r1", "r2", "r3", "r4", "sw1"):
        (extracted / f"{name}_t.txt").write_text(f"hostname {name}\n", encoding="utf-8")
    (extracted / "fw1_t.txt").write_text(
        "*filter\n:FORWARD DROP [0:0]\nCOMMIT\n", encoding="utf-8"
    )
    (extracted / "meraki").mkdir()
    (extracted / "meraki" / "latest.txt").write_text(
        "organization DuocUC\n", encoding="utf-8"
    )
    inv = tmp_path / "inv"
    inv.mkdir()
    (inv / "hosts.yaml").write_text(
        "\n".join(
            [
                "r1: {hostname: 172.20.20.21, groups: [frr]}",
                "r2: {hostname: 172.20.20.22, groups: [frr]}",
                "r3: {hostname: 172.20.20.23, groups: [frr]}",
                "r4: {hostname: 172.20.20.24, groups: [frr]}",
                "sw1: {hostname: 172.20.20.25, groups: [frr]}",
                "fw1: {hostname: 172.20.20.50, groups: [firewall]}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    settings = Settings(
        sot_root=sot,
        sot_dir=sot / "frr",
        extracted_configs_dir=extracted,
        nornir_inventory_dir=inv,
    )

    monkeypatch.setattr(topo, "_docker_running", lambda _c: True)
    monkeypatch.setattr(
        topo,
        "_ospf_summary",
        lambda: {"available": True, "fullNeighbors": 2, "expected": 2, "raw": ""},
    )
    monkeypatch.setattr(
        topo,
        "_vpn_summary",
        lambda: {
            "available": True,
            "established": True,
            "includesVlan30": False,
            "detail": "ESTABLISHED",
        },
    )
    monkeypatch.setattr(topo, "_dataplane_ping_ok", lambda: True)

    result = topo.build_topology(settings)
    assert len(result["nodes"]) == 12
    assert len(result["links"]) == 13
    assert result["summary"]["linksUp"] == 13
    assert result["vpn"]["established"] is True
    assert result["dataplane"]["host1ToHost2"] is True
    meraki = next(n for n in result["nodes"] if n["id"] == "meraki")
    assert meraki["driftStatus"] in {"sync", "drift", "no-data"}
