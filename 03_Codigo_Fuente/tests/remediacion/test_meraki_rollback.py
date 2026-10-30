"""Rollback Meraki: parseo de switch-port y plan de restore."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from netenforcer.remediacion.meraki_rollback import (
    MxPortDesired,
    SwitchPortDesired,
    apply_meraki_sot,
    parse_mx_port_line,
    parse_switch_port_line,
    plan_mx_port_rollbacks,
    plan_switch_port_rollbacks,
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
    assert detail == "puertos_ms=1 mx_ports=0"
    client.put.assert_called_once()
    path, body = client.put.call_args[0]
    assert path == "/devices/Q2DX-XLMJ-7GGD/switch/ports/2"
    assert body["enabled"] is True


def test_apply_meraki_sot_rejects_when_only_non_port_drift() -> None:
    sot = "organization Lab\nvlan 10 name LAN\n"
    running = "organization Lab\nvlan 10 name LAN\nvlan 99 name DRIFT\n"
    with pytest.raises(ValueError, match="switch-port ni mx-port"):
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
    assert detail == "puertos_ms=0 mx_ports=1"
    client.put.assert_called_once()
    path, body = client.put.call_args[0]
    assert path == "/networks/L_TESTNET/appliance/ports/2"
    assert body["enabled"] is True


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
