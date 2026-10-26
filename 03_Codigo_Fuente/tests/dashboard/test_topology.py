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
    (sot / "meraki" / "netenforcer_duoc.txt").write_text("organization DuocUC\n", encoding="utf-8")
    extracted = tmp_path / "extracted"
    extracted.mkdir()
    for name in ("r1", "r2", "r3", "r4", "sw1"):
        (extracted / f"{name}_t.txt").write_text(f"hostname {name}\n", encoding="utf-8")
    (extracted / "fw1_t.txt").write_text("*filter\n:FORWARD DROP [0:0]\nCOMMIT\n", encoding="utf-8")
    (extracted / "meraki").mkdir()
    (extracted / "meraki" / "latest.txt").write_text("organization DuocUC\n", encoding="utf-8")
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
        "_collect_iface_map",
        lambda _running: {
            (link[side], link[key]): True
            for link in topo._TOPOLOGY_LINKS
            if link["kind"] != "vpn"
            for side, key in (("a", "aIf"), ("b", "bIf"))
            if link.get(key)
        },
    )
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


_FRR_NEIGHBORS_R1 = """
Neighbor ID     Pri State     Up Time   Dead Time Address         Interface
2.2.2.2           1 Full/-    1h02m03s  35.123s 10.1.12.2       eth1:10.1.12.1       0 0 0
3.3.3.3           1 Init/-    0m04s     39.001s 10.1.14.2       eth3:10.1.14.1       0 0 0
"""


def test_parse_ospf_neighbors_frr() -> None:
    """El parser toma router-id, estado e interfaz de la salida de FRR."""
    rows = topo.parse_ospf_neighbors(_FRR_NEIGHBORS_R1)
    assert [r["routerId"] for r in rows] == ["2.2.2.2", "3.3.3.3"]
    assert rows[0]["state"] == "Full/-"
    assert rows[0]["iface"] == "eth1"
    assert rows[1]["iface"] == "eth3"


def test_link_state_ospf_por_interfaz() -> None:
    """Full en la interfaz del enlace = up; contenedores arriba sin Full = degraded."""
    running = {"r1": True, "r2": True, "r3": True}
    neighbors = topo.parse_ospf_neighbors(_FRR_NEIGHBORS_R1)
    ospf_map = {"r1": neighbors, "r2": None, "r3": []}
    links = {link["id"]: link for link in topo._TOPOLOGY_LINKS}

    state, _ = topo._link_state(links["r1-r2"], running, ospf_map, {})
    assert state == "up"
    state, detail = topo._link_state(links["r1-r3"], running, ospf_map, {})
    assert state == "degraded"
    assert "OSPF" in detail


def test_link_state_nodo_caido_y_vpn() -> None:
    """Un extremo caído deja el enlace down; la VPN depende de strongSwan."""
    links = {link["id"]: link for link in topo._TOPOLOGY_LINKS}
    state, detail = topo._link_state(links["r1-r2"], {"r1": True, "r2": False}, {}, {})
    assert state == "down"
    assert "r2" in detail
    assert topo._link_state(links["meraki-lab"], {}, {}, {"established": True})[0] == "up"
    assert topo._link_state(links["meraki-lab"], {}, {}, {"available": True})[0] == "down"
    assert topo._link_state(links["meraki-lab"], {}, {}, {"available": False})[0] == "unknown"
    # QA plan C: modo API (sin IPsec) usa apiOk.
    assert (
        topo._link_state(links["meraki-lab"], {}, {}, {"mode": "api", "apiOk": True})[1]
        == "API Meraki OK"
    )
    assert (
        topo._link_state(links["meraki-lab"], {}, {}, {"mode": "api", "apiOk": False})[0]
        == "down"
    )


def test_parse_ip_br_link() -> None:
    """`ip -br link` distingue UP/DOWN y limpia el sufijo @ifN de veth."""
    raw = (
        "eth0             UP             aa:bb:cc:dd:ee:00\n"
        "eth4@if42        DOWN           aa:c1:ab:67:58:04\n"
    )
    assert topo.parse_ip_br_link(raw) == {"eth0": True, "eth4": False}


def test_parse_ip_link_busybox() -> None:
    """BusyBox `ip -o link`: usa `state` y trata NO-CARRIER como down."""
    raw = (
        "1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN qlen 1000\n"
        "2: eth1@if10: <BROADCAST,MULTICAST> mtu 1500 qdisc noqueue state DOWN\n"
        "3: eth2@if11: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 state UP\n"
        "4: eth3@if12: <NO-CARRIER,BROADCAST,MULTICAST,UP> mtu 9500 state DOWN\n"
    )
    assert topo.parse_ip_link(raw) == {
        "lo": False,
        "eth1": False,
        "eth2": True,
        "eth3": False,
    }


def test_link_state_iface_down_aaa() -> None:
    """Enlace AAA (fw1↔r1): iface shutdown = down aunque ambos contenedores Up."""
    links = {link["id"]: link for link in topo._TOPOLOGY_LINKS}
    running = {"fw1": True, "r1": True}
    iface_map = {("fw1", "eth2"): True, ("r1", "eth4"): False}
    state, detail = topo._link_state(links["fw1-r1"], running, {}, {}, iface_map)
    assert state == "down"
    assert "r1:eth4" in detail
    iface_ok = {("fw1", "eth2"): True, ("r1", "eth4"): True}
    assert topo._link_state(links["fw1-r1"], running, {}, {}, iface_ok)[0] == "up"


def test_links_tienen_interfaces_y_subred() -> None:
    """Cada enlace de datos declara interfaces para dibujarlas en la topología."""
    for link in topo._TOPOLOGY_LINKS:
        if link["kind"] != "vpn":
            assert link["aIf"].startswith("eth") and link["bIf"].startswith("eth")
