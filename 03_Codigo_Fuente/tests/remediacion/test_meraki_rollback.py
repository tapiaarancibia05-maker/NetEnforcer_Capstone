"""Rollback Meraki: parseo de switch-port y plan de restore."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from netenforcer.remediacion.meraki_rollback import (
    MxPortDesired,
    SwitchPortDesired,
    apply_meraki_sot,
    parse_firewall_l3_line,
    parse_firewall_l7_line,
    parse_mx_port_line,
    parse_switch_port_line,
    parse_vlan_name_map,
    plan_l3_firewall_rules,
    plan_l7_firewall_rules,
    plan_mx_port_rollbacks,
    plan_switch_port_rollbacks,
    plan_vlan_name_rollbacks,
    serial_from_host_id,
    sot_host_for,
)


def test_sot_host_maps_child_serial() -> None:
    assert sot_host_for("meraki-q2dx-xlmj-7ggd") == "meraki"
    assert sot_host_for("meraki") == "meraki"
    assert sot_host_for("r4") == "r4"
    assert serial_from_host_id("meraki-q2dx-xlmj-7ggd") == "Q2DX-XLMJ-7GGD"
    assert serial_from_host_id("meraki") is None


def test_parse_switch_port_line_ap_trunk() -> None:
    line = (
        "switch-port Perimetral 1 2 enabled trunk vlan 100 voice None "
        "allowed 40,50,100 stp-guard bpdu guard name SCL01-AP"
    )
    port = parse_switch_port_line(line)
    assert port is not None
    assert port.device_name == "Perimetral 1"
    assert port.port_id == "2"
    assert port.enabled is True
    assert port.port_type == "trunk"
    assert port.vlan == 100
    assert port.voice_vlan is None
    assert port.allowed_vlans == "40,50,100"
    assert port.stp_guard == "bpdu guard"
    assert port.name == "SCL01-AP"
    body = port.api_body()
    assert body["enabled"] is True
    assert body["stpGuard"] == "bpdu guard"
    assert body["allowedVlans"] == "40,50,100"


def test_plan_restores_only_diverged_port_for_serial() -> None:
    sot = [
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD",
        "device Perimetral 2 model MS120-24 serial Q2DX-AAAA-BBBB",
        (
            "switch-port Perimetral 1 2 enabled trunk vlan 100 voice None "
            "allowed 40,50,100 stp-guard bpdu guard name SCL01-AP"
        ),
        (
            "switch-port Perimetral 2 2 enabled trunk vlan 100 voice None "
            "allowed 40,50,100 stp-guard bpdu guard name SCL02-AP"
        ),
    ]
    running = [
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD",
        "device Perimetral 2 model MS120-24 serial Q2DX-AAAA-BBBB",
        (
            "switch-port Perimetral 1 2 disabled trunk vlan 100 voice None "
            "allowed 40,50,100 stp-guard bpdu guard name SCL01-AP"
        ),
        (
            "switch-port Perimetral 2 2 enabled trunk vlan 100 voice None "
            "allowed 40,50,100 stp-guard bpdu guard name SCL02-AP"
        ),
    ]
    planned = plan_switch_port_rollbacks(sot, running, serial="Q2DX-XLMJ-7GGD")
    assert len(planned) == 1
    serial, desired = planned[0]
    assert serial == "Q2DX-XLMJ-7GGD"
    assert desired.enabled is True
    assert desired.port_id == "2"


def test_apply_meraki_sot_puts_and_refreshes() -> None:
    sot = (
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD\n"
        "switch-port Perimetral 1 2 enabled trunk vlan 100 voice None "
        "allowed 40,50,100 stp-guard bpdu guard name SCL01-AP\n"
    )
    running = (
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD\n"
        "switch-port Perimetral 1 2 disabled trunk vlan 100 voice None "
        "allowed 40,50,100 stp-guard bpdu guard name SCL01-AP\n"
    )
    client = MagicMock()
    settings = MagicMock()
    settings.meraki_api_key = "k"
    settings.meraki_base_url = "https://api.meraki.com/api/v1"
    settings.meraki_max_rps = 0
    settings.meraki_max_requests = 50
    detail = apply_meraki_sot(
        "meraki-q2dx-xlmj-7ggd",
        sot,
        running,
        settings=settings,
        client=client,
    )
    assert detail == "puertos_ms=1 mx_ports=0 l3_rules=0 l7_rules=0 vlan_names=0"
    client.put.assert_called_once()
    path, body = client.put.call_args[0]
    assert path == "/devices/Q2DX-XLMJ-7GGD/switch/ports/2"
    assert body["enabled"] is True


def test_apply_meraki_sot_rejects_when_only_unsupported_drift() -> None:
    sot = "organization Lab\nvlan 10 name LAN\n"
    running = "organization Lab\nvlan 10 name LAN\nvlan 99 name DRIFT\n"
    with pytest.raises(ValueError, match="firewall L3"):
        apply_meraki_sot("meraki", sot, running, client=MagicMock())


def test_parse_and_plan_mx_port() -> None:
    sot_line = "mx-port 2 enabled trunk vlan None allowed all"
    run_line = "mx-port 2 disabled trunk vlan None allowed all"
    port = parse_mx_port_line(sot_line)
    assert port is not None
    assert port.number == 2
    assert port.enabled is True
    assert port.api_body()["enabled"] is True
    planned = plan_mx_port_rollbacks([sot_line], [run_line])
    assert len(planned) == 1
    assert planned[0].enabled is True


def test_apply_meraki_sot_restores_mx_port_for_mx_child() -> None:
    sot = (
        "device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35\n"
        "mx-port 2 enabled trunk vlan None allowed all\n"
    )
    running = (
        "device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35\n"
        "mx-port 2 disabled trunk vlan None allowed all\n"
    )
    client = MagicMock()
    settings = MagicMock()
    settings.meraki_api_key = "k"
    settings.meraki_base_url = "https://api.meraki.com/api/v1"
    settings.meraki_max_rps = 0
    settings.meraki_max_requests = 50
    settings.meraki_network_id = "L_TESTNET"
    detail = apply_meraki_sot(
        "meraki-q2jn-stxx-jb35",
        sot,
        running,
        settings=settings,
        client=client,
    )
    assert detail == "puertos_ms=0 mx_ports=1 l3_rules=0 l7_rules=0 vlan_names=0"
    client.put.assert_called_once()
    path, body = client.put.call_args[0]
    assert path == "/networks/L_TESTNET/appliance/ports/2"
    assert body["enabled"] is True


def test_parse_and_plan_l3_firewall_skips_default_rule() -> None:
    """Msg 25 / DRIFT-MX-MRK-01: ruleset SoT sin Default rule; drift → plan completo."""
    line = (
        "firewall deny any 10.40.60.0/24:Any -> "
        "10.0.0.0/8,172.16.0.0/12,192.168.0.0/16:Any LB09 IoT sin acceso"
    )
    rule = parse_firewall_l3_line(line)
    assert rule is not None
    assert rule["policy"] == "deny"
    assert rule["srcCidr"] == "10.40.60.0/24"
    assert rule["destCidr"] == "10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"
    assert rule["comment"] == "LB09 IoT sin acceso"
    assert rule["syslogEnabled"] is False

    sot = [
        "firewall allow any 10.40.0.0/16:Any -> Any:Any LB10 redes del sitio",
        "firewall deny any Any:Any -> Any:Any LB11 denegación explícita",
        "firewall allow Any Any:Any -> Any:Any Default rule",
    ]
    running = [
        "firewall allow any Any:Any -> Any:Any DRIFT-MX-MRK-01 permitir todo",
        "firewall allow any 10.40.0.0/16:Any -> Any:Any LB10 redes del sitio",
        "firewall deny any Any:Any -> Any:Any LB11 denegación explícita",
        "firewall allow Any Any:Any -> Any:Any Default rule",
    ]
    assert plan_l3_firewall_rules(sot, sot) is None
    planned = plan_l3_firewall_rules(sot, running)
    assert planned is not None
    assert len(planned) == 2
    assert planned[0]["comment"] == "LB10 redes del sitio"
    assert planned[1]["comment"] == "LB11 denegación explícita"
    assert all(r.get("comment") != "Default rule" for r in planned)


def test_apply_meraki_sot_restores_l3_firewall() -> None:
    sot = (
        "device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35\n"
        "firewall deny any Any:Any -> Any:Any LB11 denegación explícita\n"
        "firewall allow Any Any:Any -> Any:Any Default rule\n"
    )
    running = (
        "device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35\n"
        "firewall allow any Any:Any -> Any:Any DRIFT-MX-MRK-01 permitir todo\n"
        "firewall deny any Any:Any -> Any:Any LB11 denegación explícita\n"
        "firewall allow Any Any:Any -> Any:Any Default rule\n"
    )
    client = MagicMock()
    settings = MagicMock()
    settings.meraki_api_key = "k"
    settings.meraki_base_url = "https://api.meraki.com/api/v1"
    settings.meraki_max_rps = 0
    settings.meraki_max_requests = 50
    settings.meraki_network_id = "L_TESTNET"
    detail = apply_meraki_sot(
        "meraki",
        sot,
        running,
        settings=settings,
        client=client,
    )
    assert detail == "puertos_ms=0 mx_ports=0 l3_rules=1 l7_rules=0 vlan_names=0"
    client.put.assert_called_once()
    path, body = client.put.call_args[0]
    assert path == "/networks/L_TESTNET/appliance/firewall/l3FirewallRules"
    assert body == {
        "rules": [
            {
                "policy": "deny",
                "protocol": "any",
                "srcCidr": "Any",
                "srcPort": "Any",
                "destCidr": "Any",
                "destPort": "Any",
                "comment": "LB11 denegación explícita",
                "syslogEnabled": False,
            }
        ]
    }


def test_parse_and_plan_l7_firewall() -> None:
    """Msg 25 / DRIFT-MX-MRK-03: ruleset L7 SoT completo si quitaron un bloqueo."""
    cat = parse_firewall_l7_line("firewall-l7 deny applicationCategory meraki:layer7/category/8")
    assert cat == {
        "policy": "deny",
        "type": "applicationCategory",
        "value": {"id": "meraki:layer7/category/8"},
    }
    host = parse_firewall_l7_line("firewall-l7 deny host ejemplo.cl")
    assert host == {"policy": "deny", "type": "host", "value": "ejemplo.cl"}

    sot = [
        "firewall-l7 deny applicationCategory meraki:layer7/category/8",
        "firewall-l7 deny host ejemplo.cl",
    ]
    running = ["firewall-l7 deny host ejemplo.cl"]
    assert plan_l7_firewall_rules(sot, sot) is None
    planned = plan_l7_firewall_rules(sot, running)
    assert planned is not None
    assert len(planned) == 2
    assert planned[0]["value"] == {"id": "meraki:layer7/category/8"}


def test_plan_vlan_name_rename_only() -> None:
    """Msg 25 / DRIFT-MX-MRK-04: solo rename de VLAN existentes en ambos lados."""
    sot = [
        "vlan 10",
        " name Usuarios",
        " subnet 10.40.10.0/24",
        "vlan 40",
        " name WiFi",
    ]
    running = [
        "vlan 10",
        " name WiFi-prueba",
        " subnet 10.40.10.0/24",
        "vlan 40",
        " name WiFi",
        "vlan 99",
        " name SoloRunning",
    ]
    assert parse_vlan_name_map(sot) == {10: "Usuarios", 40: "WiFi"}
    assert plan_vlan_name_rollbacks(sot, sot) == []
    assert plan_vlan_name_rollbacks(sot, running) == [(10, "Usuarios")]


def test_apply_meraki_sot_restores_l7_and_vlan_name() -> None:
    sot = (
        "device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35\n"
        "vlan 10\n"
        " name Usuarios\n"
        "firewall-l7 deny applicationCategory meraki:layer7/category/8\n"
    )
    running = (
        "device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35\n"
        "vlan 10\n"
        " name WiFi-prueba\n"
        "firewall-l7 deny host otro.cl\n"
    )
    client = MagicMock()
    settings = MagicMock()
    settings.meraki_api_key = "k"
    settings.meraki_base_url = "https://api.meraki.com/api/v1"
    settings.meraki_max_rps = 0
    settings.meraki_max_requests = 50
    settings.meraki_network_id = "L_TESTNET"
    detail = apply_meraki_sot(
        "meraki",
        sot,
        running,
        settings=settings,
        client=client,
    )
    assert detail == "puertos_ms=0 mx_ports=0 l3_rules=0 l7_rules=1 vlan_names=1"
    paths = [c.args[0] for c in client.put.call_args_list]
    assert "/networks/L_TESTNET/appliance/firewall/l7FirewallRules" in paths
    assert "/networks/L_TESTNET/appliance/vlans/10" in paths
    l7_body = next(
        c.args[1] for c in client.put.call_args_list if c.args[0].endswith("l7FirewallRules")
    )
    assert l7_body == {
        "rules": [
            {
                "policy": "deny",
                "type": "applicationCategory",
                "value": {"id": "meraki:layer7/category/8"},
            }
        ]
    }
    vlan_body = next(
        c.args[1] for c in client.put.call_args_list if c.args[0].endswith("/vlans/10")
    )
    assert vlan_body == {"name": "Usuarios"}


def test_switch_port_desired_equality() -> None:
    a = SwitchPortDesired(
        "Perimetral 1", "2", True, "trunk", 100, None, "40,50,100", "bpdu guard", "SCL01-AP"
    )
    b = SwitchPortDesired(
        "Perimetral 1", "2", True, "trunk", 100, None, "40,50,100", "bpdu guard", "SCL01-AP"
    )
    assert a == b
    assert MxPortDesired(2, True, "trunk", None, "all") == MxPortDesired(
        2, True, "trunk", None, "all"
    )


def test_plan_l3_blocks_empty_ruleset_when_mx_has_rules() -> None:
    """Msg 30: SoT sin firewall + MX con reglas → ValueError (no rules:[])."""
    sot = ["device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35"]
    running = [
        "device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35",
        "firewall deny any Any:Any -> Any:Any LB11 denegación explícita",
        "firewall allow Any Any:Any -> Any:Any Default rule",
    ]
    with pytest.raises(ValueError, match="Rollback L3 bloqueado"):
        plan_l3_firewall_rules(sot, running)


def test_plan_l7_blocks_empty_ruleset_when_mx_has_rules() -> None:
    """Msg 30: SoT sin firewall-l7 + MX con L7 → ValueError."""
    sot = ["device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35"]
    running = [
        "device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35",
        "firewall-l7 deny host ejemplo.cl",
    ]
    with pytest.raises(ValueError, match="Rollback L7 bloqueado"):
        plan_l7_firewall_rules(sot, running)


def test_apply_meraki_sot_empty_l3_does_not_call_api() -> None:
    """Msg 30: apply falla antes de PUT si el plan L3 vacío wipearía el MX."""
    sot = "device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35\n"
    running = (
        "device MX100_PRIMARIO model MX100 serial Q2JN-STXX-JB35\n"
        "firewall deny any Any:Any -> Any:Any LB11 denegación explícita\n"
        "firewall allow Any Any:Any -> Any:Any Default rule\n"
    )
    client = MagicMock()
    settings = MagicMock()
    settings.meraki_api_key = "k"
    settings.meraki_base_url = "https://api.meraki.com/api/v1"
    settings.meraki_max_rps = 0
    settings.meraki_max_requests = 50
    settings.meraki_network_id = "L_TESTNET"
    with pytest.raises(ValueError, match="Rollback L3 bloqueado"):
        apply_meraki_sot("meraki", sot, running, settings=settings, client=client)
    client.put.assert_not_called()


def test_apply_meraki_sot_simulate_skips_put() -> None:
    """Msg 30: --simular / simulate=True no escribe en Dashboard."""
    sot = (
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD\n"
        "switch-port Perimetral 1 2 enabled trunk vlan 100 voice None "
        "allowed 40,50,100 stp-guard bpdu guard name SCL01-AP\n"
    )
    running = (
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD\n"
        "switch-port Perimetral 1 2 disabled trunk vlan 100 voice None "
        "allowed 40,50,100 stp-guard bpdu guard name SCL01-AP\n"
    )
    client = MagicMock()
    settings = MagicMock()
    settings.meraki_api_key = "k"
    settings.meraki_base_url = "https://api.meraki.com/api/v1"
    settings.meraki_max_rps = 0
    settings.meraki_max_requests = 50
    settings.meraki_network_id = "L_TESTNET"
    detail = apply_meraki_sot(
        "meraki-q2dx-xlmj-7ggd",
        sot,
        running,
        settings=settings,
        client=client,
        simulate=True,
    )
    assert detail.startswith("SIMULATE ")
    assert "puertos_ms=1" in detail
    client.put.assert_not_called()
