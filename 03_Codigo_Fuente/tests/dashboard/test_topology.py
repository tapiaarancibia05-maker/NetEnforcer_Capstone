"""Tests del snapshot de topología (sin docker real)."""

from __future__ import annotations

import json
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

    monkeypatch.setattr(topo, "_CLAB_TOPOLOGY_DATA", tmp_path / "sin-topology-data.json")
    monkeypatch.setattr(topo, "_docker_running", lambda _c: True)
    monkeypatch.setattr(
        topo,
        "_collect_iface_map",
        lambda _running, _links=None: {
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
    # 12 equipos del lab + db-sot (historial de la SoT detrás de fw1).
    assert len(result["nodes"]) == 13
    assert any(n["id"] == "db-sot" for n in result["nodes"])
    assert len(result["links"]) == 14
    assert result["summary"]["linksUp"] == 14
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
        topo._link_state(links["meraki-lab"], {}, {}, {"mode": "api", "apiOk": False})[0] == "down"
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


def test_link_state_iface_ausente_fw1_radius() -> None:
    """EC2-15 / Msg 63: veth borrada → enlace down (no «ambos nodos Up»)."""
    links = {link["id"]: link for link in topo._TOPOLOGY_LINKS}
    running = {"fw1": True, "radius": True}
    # eth3 ausente en fw1 (False vía states.get(iface, False))
    iface_map = {("fw1", "eth3"): False, ("radius", "eth1"): True}
    state, detail = topo._link_state(links["fw1-radius"], running, {}, {}, iface_map)
    assert state == "down"
    assert "fw1:eth3" in detail


def test_collect_iface_map_marca_ausente_como_false(monkeypatch) -> None:
    """Si el mapa de ifaces se leyó y falta la iface, el valor es False."""
    monkeypatch.setattr(
        topo,
        "_container_ifaces",
        lambda node_id: {"eth1": True} if node_id == "radius" else {"eth2": True},
    )
    running = {"fw1": True, "radius": True}
    links = [
        {
            "id": "fw1-radius",
            "a": "fw1",
            "b": "radius",
            "kind": "aaa",
            "aIf": "eth3",
            "bIf": "eth1",
        }
    ]
    result = topo._collect_iface_map(running, links)
    assert result[("fw1", "eth3")] is False
    assert result[("radius", "eth1")] is True


def test_links_tienen_interfaces_y_subred() -> None:
    """Cada enlace de datos declara interfaces para dibujarlas en la topología."""
    for link in topo._TOPOLOGY_LINKS:
        if link["kind"] != "vpn":
            assert link["aIf"].startswith("eth") and link["bIf"].startswith("eth")


_CLAB_TOPOLOGY_DATA_BGP = {
    "name": "netenforcer-dev",
    "nodes": {
        "r1": {"image": "quay.io/frrouting/frr:10.0.0", "mgmt-ipv4-address": "172.20.20.21"},
        "isp1": {"image": "quay.io/frrouting/frr:10.0.0", "mgmt-ipv4-address": "172.20.20.61"},
    },
    "links": [
        {
            "endpoints": {
                "a": {"node": "r1", "interface": "eth1"},
                "z": {"node": "r2", "interface": "eth1"},
            }
        },
        {
            "endpoints": {
                "a": {"node": "r1", "interface": "eth5"},
                "z": {"node": "isp1", "interface": "eth1"},
            }
        },
    ],
}


def test_load_dynamic_lab_nodes(tmp_path: Path) -> None:
    """Solo agrega lo que no está en el modelo fijo (isp1 y su enlace)."""
    data = tmp_path / "topology-data.json"
    data.write_text(json.dumps(_CLAB_TOPOLOGY_DATA_BGP), encoding="utf-8")
    nodes, links, wired, names = topo._load_dynamic_lab_nodes(data)
    assert [n["id"] for n in nodes] == ["isp1"]
    assert nodes[0]["kind"] == "router" and nodes[0]["discovered"] is True
    assert [(lk["a"], lk["b"], lk["aIf"], lk["bIf"]) for lk in links] == [
        ("r1", "isp1", "eth5", "eth1")
    ]
    assert wired == {frozenset(("r1", "r2")), frozenset(("r1", "isp1"))}
    assert names == {"r1", "isp1"}
    assert topo._load_dynamic_lab_nodes(tmp_path / "no-existe.json") == ([], [], None, None)


def test_etiquetas_ne_definen_tipo_y_capa(tmp_path: Path) -> None:
    """Las etiquetas ne-* de lab.clab.yml mandan sobre la imagen (firewall en imagen FRR)."""
    data = tmp_path / "topology-data.json"
    data.write_text(
        json.dumps(
            {
                "nodes": {
                    "fwa": {
                        "image": "quay.io/frrouting/frr:10.0.0",
                        "labels": {
                            "ne-kind": "firewall",
                            "ne-role": "Firewall perimetral A",
                            "ne-layer": "perimetro",
                        },
                    }
                },
                "links": [],
            }
        ),
        encoding="utf-8",
    )
    nodes, _, _, _ = topo._load_dynamic_lab_nodes(data)
    assert (nodes[0]["kind"], nodes[0]["role"], nodes[0]["zone"]) == (
        "firewall",
        "Firewall perimetral A",
        "perimetro",
    )


def test_parse_bgp_neighbors_y_estado_enlace() -> None:
    """El hostname del vecino BGP define el estado del enlace descubierto."""
    raw = json.dumps(
        {
            "203.0.113.1": {"hostname": "isp1", "bgpState": "Established"},
            "10.1.12.2": {"hostname": "r2", "bgpState": "Active"},
        }
    )
    assert topo.parse_bgp_neighbors(raw) == {"isp1": "Established", "r2": "Active"}
    assert topo.parse_bgp_neighbors("no es json") == {}
    link = {"id": "r1-isp1", "a": "r1", "b": "isp1", "kind": "bgp", "aIf": "", "bIf": ""}
    running = {"r1": True, "isp1": True}
    assert topo._link_state({**link, "bgpState": "Established"}, running, {}, {})[0] == "up"
    assert topo._link_state({**link, "bgpState": "Active"}, running, {}, {})[0] == "degraded"


def test_parse_ip_addr_subnets() -> None:
    """`ip -4 -o addr` → subred por interfaz (la subred del enlace se dibuja en el NOC)."""
    raw = (
        "1: lo    inet 127.0.0.1/8 scope host lo\n"
        "2: eth1    inet 10.3.1.1/30 brd 10.3.1.3 scope global eth1\n"
        "9: eth5    inet 10.1.13.2/24 brd 10.1.13.255 scope global eth5\n"
        "9: eth5    inet 10.1.13.9/24 scope global secondary eth5\n"
    )
    assert topo.parse_ip_addr_subnets(raw) == {
        "lo": "127.0.0.0/8",
        "eth1": "10.3.1.0/30",
        "eth5": "10.1.13.0/24",
    }


def test_link_state_vpn_en_modo_api() -> None:
    """En QA sin túnel, el enlace hacia Meraki depende de la lectura por API."""
    vpn_link = next(link for link in topo._TOPOLOGY_LINKS if link["kind"] == "vpn")
    assert topo._link_state(vpn_link, {}, {}, {"mode": "api", "apiOk": True})[0] == "up"
    assert topo._link_state(vpn_link, {}, {}, {"mode": "api", "apiOk": False})[0] == "down"


def test_load_dynamic_meraki_nodes_cada_ap_en_su_switch(tmp_path: Path) -> None:
    """AP offline: el puerto de su switch manda sobre el enlace fantasma de linkLayer."""
    meraki = tmp_path / "meraki"
    meraki.mkdir()
    (meraki / "latest.txt").write_text(
        "device Perimetral 1 model MS120-24 serial MS-1\n"
        "device Perimetral 2 model MS120-24 serial MS-2\n"
        "device AP1 model MR42 serial AP-1\n"
        "device AP2 model MR42 serial AP-2\n",
        encoding="utf-8",
    )
    (meraki / "latest.json").write_text(
        json.dumps(
            {
                "organizations": [
                    {
                        "devices": [
                            {"name": "AP1", "model": "MR42", "serial": "AP-1"},
                            {"name": "AP2", "model": "MR42", "serial": "AP-2"},
                        ],
                        "switch_port_neighbors": [
                            {
                                "serial": "MS-1",
                                "portId": "2",
                                "status": "Disabled",
                                "neighbor": "Meraki MR42 - AP1",
                            },
                            {
                                "serial": "MS-2",
                                "portId": "2",
                                "status": "Connected",
                                "neighbor": "Meraki MR42 - AP2",
                            },
                        ],
                        "link_layers": [
                            {
                                "topology": {
                                    "links": [
                                        {
                                            "ends": [
                                                {
                                                    "device": {"serial": "MS-2"},
                                                    "discovered": {"lldp": None, "cdp": None},
                                                },
                                                {
                                                    "device": {"serial": "AP-1"},
                                                    "discovered": {"lldp": None, "cdp": None},
                                                },
                                            ],
                                            "lastReportedAt": None,
                                        }
                                    ]
                                }
                            }
                        ],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    _, links = topo._load_dynamic_meraki_nodes(meraki / "latest.txt", meraki / "latest.json")
    lldp = {(link["a"], link["b"]): link for link in links if link.get("source") == "lldp"}
    assert set(lldp) == {("meraki-ms-1", "meraki-ap-1"), ("meraki-ms-2", "meraki-ap-2")}
    running = {"meraki-ms-1": True, "meraki-ms-2": True, "meraki-ap-1": True, "meraki-ap-2": True}
    apagado = lldp[("meraki-ms-1", "meraki-ap-1")]
    conectado = lldp[("meraki-ms-2", "meraki-ap-2")]
    assert topo._link_state(apagado, running, {}, {})[0] == "down"
    assert topo._link_state(conectado, running, {}, {})[0] == "up"


def test_load_dynamic_meraki_nodes_usa_lldp(tmp_path: Path) -> None:
    """Con link_layers, MS cuelga del MX por LLDP (no del hub meraki)."""
    meraki = tmp_path / "meraki"
    meraki.mkdir()
    (meraki / "latest.txt").write_text(
        "device MX100_PRIMARIO model MX100 serial Q2JN-AAAA-AAAA\n"
        "device Perimetral 1 model MS120-24 serial Q2DX-BBBB-BBBB\n"
        "device NE-LAB-AP1-P1 model MR42 serial Q2KD-CCCC-CCCC\n",
        encoding="utf-8",
    )
    (meraki / "latest.json").write_text(
        json.dumps(
            {
                "organizations": [
                    {
                        "link_layers": [
                            {
                                "networkId": "N",
                                "topology": {
                                    "links": [
                                        {
                                            "ends": [
                                                {
                                                    "device": {"serial": "Q2JN-AAAA-AAAA"},
                                                    "discovered": {"lldp": {"portId": "1"}},
                                                },
                                                {
                                                    "device": {"serial": "Q2DX-BBBB-BBBB"},
                                                    "discovered": {"lldp": {"portId": "1"}},
                                                },
                                            ]
                                        },
                                        {
                                            "ends": [
                                                {
                                                    "device": {"serial": "Q2DX-BBBB-BBBB"},
                                                    "discovered": {"lldp": {"portId": "2"}},
                                                },
                                                {
                                                    "device": {"serial": "Q2KD-CCCC-CCCC"},
                                                    "discovered": {"lldp": {"portId": "1"}},
                                                },
                                            ]
                                        },
                                    ]
                                },
                            }
                        ]
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    nodes, links = topo._load_dynamic_meraki_nodes(meraki / "latest.txt", meraki / "latest.json")
    ids = {n["id"] for n in nodes}
    assert ids == {
        "meraki-q2jn-aaaa-aaaa",
        "meraki-q2dx-bbbb-bbbb",
        "meraki-q2kd-cccc-cccc",
    }
    lldp = [lk for lk in links if lk.get("source") == "lldp"]
    pairs = {frozenset((lk["a"], lk["b"])) for lk in lldp}
    assert frozenset(("meraki-q2jn-aaaa-aaaa", "meraki-q2dx-bbbb-bbbb")) in pairs
    assert frozenset(("meraki-q2dx-bbbb-bbbb", "meraki-q2kd-cccc-cccc")) in pairs
    # MX sigue al hub (WAN → Router ISP en el front); MS cableado no.
    hub = {(lk["a"], lk["b"]) for lk in links if lk["a"] == "meraki"}
    assert ("meraki", "meraki-q2jn-aaaa-aaaa") in hub
    assert ("meraki", "meraki-q2dx-bbbb-bbbb") not in hub
    assert ("meraki", "meraki-q2kd-cccc-cccc") not in hub


def test_meraki_running_usa_el_estado_de_la_api() -> None:
    estados = {"Q2AA-0001": "online", "Q2AA-0002": "offline"}
    assert topo._meraki_running("meraki-q2aa-0001", estados) is True
    assert topo._meraki_running("meraki-q2aa-0002", estados) is False
    assert topo._meraki_running("meraki-q2aa-0003", estados) is None
    assert topo._meraki_running("meraki", {}) is True


def test_enlace_de_meraki_offline_queda_down() -> None:
    link = {"a": "meraki-q2aa-0001", "b": "meraki-q2aa-0002", "kind": "access"}
    running = {"meraki-q2aa-0001": True, "meraki-q2aa-0002": False}
    assert topo._link_state(link, running, {}, {})[0] == "down"


def test_lldp_recordado_mantiene_el_padre_y_se_ve_caido(tmp_path: Path) -> None:
    """Sin LLDP, el AP sigue colgando de su switch con el enlace caído (no del hub)."""
    meraki = tmp_path / "meraki"
    meraki.mkdir()
    (meraki / "latest.txt").write_text(
        "device Perimetral 1 model MS120-24 serial Q2DX-BBBB-BBBB\n"
        "device NE-LAB-AP1-P1 model MR42 serial Q2KD-CCCC-CCCC\n",
        encoding="utf-8",
    )
    con_lldp = {
        "organizations": [
            {
                "switch_port_neighbors": [
                    {
                        "switch_serial": "Q2DX-BBBB-BBBB",
                        "port_id": "2",
                        "status": "Connected",
                        "neighbor_serial": "Q2KD-CCCC-CCCC",
                    }
                ],
                "devices": [],
            }
        ]
    }
    memoria = tmp_path / "estado" / "meraki_lldp.json"
    edge = {
        "a_serial": "Q2DX-BBBB-BBBB",
        "b_serial": "Q2KD-CCCC-CCCC",
        "a_port": "Port 2",
        "b_port": "",
        "port_status": "Connected",
    }

    def lectura(edges: list[dict]) -> list[dict]:
        (meraki / "latest.json").write_text(json.dumps(con_lldp), encoding="utf-8")
        original = topo.parse_switch_port_edges
        topo.parse_switch_port_edges = lambda *_: edges  # type: ignore[assignment]
        try:
            return topo._load_dynamic_meraki_nodes(
                meraki / "latest.txt", meraki / "latest.json", memoria
            )[1]
        finally:
            topo.parse_switch_port_edges = original  # type: ignore[assignment]

    ap = "meraki-q2kd-cccc-cccc"
    vivos = lectura([edge])
    assert [lk for lk in vivos if lk.get("source") == "lldp" and lk["b"] == ap]
    assert memoria.is_file()

    sin_lldp = lectura([])  # puerto apagado: el AP desaparece del LLDP
    recordado = [lk for lk in sin_lldp if lk.get("remembered")]
    assert len(recordado) == 1 and recordado[0]["a"] == "meraki-q2dx-bbbb-bbbb"
    assert recordado[0]["aIf"] == "Port 2" and "portStatus" not in recordado[0]
    assert not [lk for lk in sin_lldp if lk["a"] == "meraki" and lk["b"] == ap]  # sin hub
    estado, detalle = topo._link_state(recordado[0], {}, {}, {})
    assert estado == "down" and detalle.startswith("sin LLDP desde ")


def test_lldp_sin_puertos_no_se_recuerda(tmp_path: Path) -> None:
    """El enlace lógico del par HA (sin puertos) no se guarda ni se dibuja caído."""
    memoria = tmp_path / "meraki_lldp.json"
    mx1, mx2 = "meraki-q2jn-aaaa-aaaa", "meraki-q2jn-bbbb-bbbb"
    par_ha = {"id": "meraki-lldp-par", "a": mx1, "b": mx2, "aIf": "", "bIf": ""}
    ids = {mx1, mx2}

    assert topo._remember_lldp([par_ha], ids, memoria, "t1") == []
    assert json.loads(memoria.read_text(encoding="utf-8")) == {}

    # Recordado por una versión anterior: tampoco se dibuja caído.
    memoria.write_text(json.dumps({"meraki-lldp-par": par_ha}), encoding="utf-8")
    assert topo._remember_lldp([], ids, memoria, "t2") == []


def _snap_par_ha(roles: tuple[str, str]) -> dict:
    """latest.json con el par warm spare y el rol de cada MX (como la API de Meraki)."""
    return {
        "organizations": [
            {
                "warm_spare": [
                    {
                        "networkId": "N_1",
                        "enabled": True,
                        "primarySerial": "Q2JN-AAAA-AAAA",
                        "spareSerial": "Q2JN-BBBB-BBBB",
                    }
                ],
                "appliance_uplink_statuses": [
                    {"serial": "Q2JN-AAAA-AAAA", "highAvailability": {"role": roles[0]}},
                    {"serial": "Q2JN-BBBB-BBBB", "highAvailability": {"role": roles[1]}},
                ],
                "link_layers": [{"networkId": "N_1", "topology": {}}],
                "devices": [],
            }
        ]
    }


def _carga_par_ha(tmp_path: Path, snap: dict, edges: list[dict]) -> list[dict]:
    meraki = tmp_path / "meraki"
    meraki.mkdir(exist_ok=True)
    (meraki / "latest.txt").write_text(
        "device MX100_PRIMARIO model MX100 serial Q2JN-AAAA-AAAA\n"
        "device MX100_RESPALDO model MX100 serial Q2JN-BBBB-BBBB\n",
        encoding="utf-8",
    )
    (meraki / "latest.json").write_text(json.dumps(snap), encoding="utf-8")
    original = topo.parse_link_layer_edges
    topo.parse_link_layer_edges = lambda *_: edges  # type: ignore[assignment]
    try:
        return topo._load_dynamic_meraki_nodes(
            meraki / "latest.txt", meraki / "latest.json", tmp_path / "meraki_lldp.json"
        )[1]
    finally:
        topo.parse_link_layer_edges = original  # type: ignore[assignment]


def test_par_ha_sale_de_warm_spare_y_reemplaza_el_lldp_sin_puertos(tmp_path: Path) -> None:
    """«Par HA» se dibuja con el rol de Meraki aunque el LLDP no informe el enlace."""
    logico = {
        "a_serial": "Q2JN-AAAA-AAAA",
        "b_serial": "Q2JN-BBBB-BBBB",
        "a_port": "",
        "b_port": "",
    }
    for edges in ([], [logico]):
        links = _carga_par_ha(tmp_path, _snap_par_ha(("primary", "spare")), edges)
        mx_mx = [
            lk
            for lk in links
            if {lk["a"], lk["b"]} == {"meraki-q2jn-aaaa-aaaa", "meraki-q2jn-bbbb-bbbb"}
        ]
        assert [lk["source"] for lk in mx_mx] == ["ha"]
    running = {"meraki-q2jn-aaaa-aaaa": True, "meraki-q2jn-bbbb-bbbb": True}
    estado, detalle = topo._link_state(mx_mx[0], running, {}, {})
    assert estado == "up" and "primary" in detalle and "spare" in detalle


def test_par_ha_en_rojo_si_un_mx_cae_o_queda_sin_rol(tmp_path: Path) -> None:
    """Rojo con un MX offline o sin el par primary/spare; verde al normalizarse."""
    a, b = "meraki-q2jn-aaaa-aaaa", "meraki-q2jn-bbbb-bbbb"
    ok = {a: True, b: True}
    (enlace,) = [
        lk
        for lk in _carga_par_ha(tmp_path, _snap_par_ha(("primary", "spare")), [])
        if lk["source"] == "ha"
    ]
    assert topo._link_state(enlace, {a: False, b: True}, {}, {})[0] == "down"
    (sin_rol,) = [
        lk
        for lk in _carga_par_ha(tmp_path, _snap_par_ha(("primary", "")), [])
        if lk["source"] == "ha"
    ]
    estado, detalle = topo._link_state(sin_rol, ok, {}, {})
    assert estado == "down" and detalle.startswith("par HA sin rol")
    (dos_primary,) = [
        lk
        for lk in _carga_par_ha(tmp_path, _snap_par_ha(("primary", "primary")), [])
        if lk["source"] == "ha"
    ]
    assert topo._link_state(dos_primary, ok, {}, {})[0] == "down"


def _snap_wan(primario: str | None, respaldo: str | None) -> dict:
    """latest.json del par HA con el estado de ``wan1`` de cada MX (None = sin uplinks)."""
    snap = _snap_par_ha(("primary", "spare"))
    for item, status in zip(
        snap["organizations"][0]["appliance_uplink_statuses"], (primario, respaldo)
    ):
        if status is not None:
            item["uplinks"] = [
                {"interface": "wan1", "status": status},
                {"interface": "wan2", "status": "not connected"},
            ]
    return snap


def _lineas_isp(tmp_path: Path, snap: dict) -> dict[str, dict]:
    links = _carga_par_ha(tmp_path, snap, [])
    return {lk["b"]: lk for lk in links if lk["source"] == "wan"}


def test_linea_isp_sigue_el_estado_de_la_wan(tmp_path: Path) -> None:
    """H8: MX online y WAN caída → solo la línea del ISP en rojo; ready/active en verde."""
    a, b = "meraki-q2jn-aaaa-aaaa", "meraki-q2jn-bbbb-bbbb"
    ok = {"meraki": True, a: True, b: True}

    lineas = _lineas_isp(tmp_path, _snap_wan("failed", "ready"))
    assert lineas[a]["wanStatus"] == "failed"  # toma wan1, no wan2
    assert topo._link_state(lineas[a], ok, {}, {}) == ("down", "WAN wan1: failed")
    assert topo._link_state(lineas[b], ok, {}, {}) == ("up", "WAN wan1: ready")

    lineas = _lineas_isp(tmp_path, _snap_wan("active", "not connected"))
    assert topo._link_state(lineas[a], ok, {}, {}) == ("up", "WAN wan1: active")
    assert topo._link_state(lineas[b], ok, {}, {})[0] == "down"

    lineas = _lineas_isp(tmp_path, _snap_wan("connecting", "ready"))
    assert topo._link_state(lineas[a], ok, {}, {})[0] == "degraded"


def test_linea_isp_mx_apagado_manda_sobre_la_wan(tmp_path: Path) -> None:
    """MX offline: la línea queda roja por el equipo, aunque Meraki aún informe la WAN activa."""
    a = "meraki-q2jn-aaaa-aaaa"
    lineas = _lineas_isp(tmp_path, _snap_wan("active", "ready"))
    estado, detalle = topo._link_state(lineas[a], {"meraki": True, a: False}, {}, {})
    assert estado == "down" and detalle == f"{a} down"


def test_linea_isp_sin_dato_de_wan_conserva_el_criterio_anterior(tmp_path: Path) -> None:
    """Sin ``uplinks`` en latest.json (extract anterior): verde con el MX online, como antes."""
    a = "meraki-q2jn-aaaa-aaaa"
    lineas = _lineas_isp(tmp_path, _snap_wan(None, None))
    assert "wanStatus" not in lineas[a]
    assert topo._link_state(lineas[a], {"meraki": True, a: True}, {}, {}) == (
        "up",
        "ambos nodos Up",
    )


def test_wan_status_ignora_entradas_invalidas() -> None:
    orgs = [
        {
            "appliance_uplink_statuses": [
                "basura",
                {
                    "serial": "q2jn-cccc",
                    "uplinks": ["x", {"interface": "wan1", "status": "Active"}],
                },
                {"serial": "Q2JN-DDDD", "uplinks": [{"interface": "wan1", "status": ""}]},
            ]
        },
        {},
    ]
    assert topo._wan_status_by_serial(orgs) == {"Q2JN-CCCC": "active"}


def test_par_ha_desactivado_no_dibuja_enlace() -> None:
    orgs = [{"warm_spare": [{"enabled": False, "primarySerial": "A", "spareSerial": "B"}]}]
    assert topo._ha_pair_links(orgs, {"A": "meraki-a", "B": "meraki-b"}) == []
