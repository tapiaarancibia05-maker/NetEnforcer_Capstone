"""Tests de descubrimiento de dispositivos Meraki nuevos."""

from __future__ import annotations

from netenforcer.diff_engine.classify import classify_line
from netenforcer.diff_engine.meraki_devices import (
    is_meraki_access_point,
    is_shared_meraki_network_line,
    lines_for_device,
    meraki_role_for_model,
    new_devices_vs_sot,
    parse_meraki_devices,
    project_meraki_for_device,
    strip_meraki_ap_device_lines,
)
from netenforcer.diff_engine.normalize import normalize_config


def test_parse_and_detect_new_switch() -> None:
    sot = normalize_config(
        "organization Demo\n"
        "device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA\n"
        "network Lab\n",
        kind="meraki",
    )
    extract = normalize_config(
        "organization Demo\n"
        "device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA\n"
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD\n"
        "network Lab\n",
        kind="meraki",
    )
    devices = parse_meraki_devices(extract)
    assert len(devices) == 2
    news = new_devices_vs_sot(sot, extract)
    assert len(news) == 1
    assert news[0].name == "Perimetral 1"
    assert news[0].device_id == "meraki-q2dx-xlmj-7ggd"


def test_device_line_is_high_severity() -> None:
    assert (
        classify_line(
            "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD",
            kind="meraki",
        )
        == "high"
    )


def test_lineas_propias_de_cada_equipo() -> None:
    """Cada switch recibe sus puertos y su STP; el MX, el firewall y sus puertos."""
    lines = normalize_config(
        "device MX100_Primario model MX100 serial Q2JN-AAAA-AAAA\n"
        "device Perimetral 1 model MS120-24 serial Q2DX-1111-1111\n"
        "device Perimetral 10 model MS120-24 serial Q2DX-1010-1010\n"
        "device Cam model MV12 serial Q2MV-0000-0000\n"
        "firewall deny any Any:Any -> Any:Any LB11\n"
        "firewall-l7 deny applicationCategory meraki:layer7/category/8\n"
        "mx-port 4 disabled trunk vlan 1 allowed all\n"
        "switch-stp priority Perimetral 1 4096\n"
        "switch-port Perimetral 1 2 disabled trunk vlan 100\n"
        "switch-port Perimetral 10 2 enabled access vlan 10\n",
        kind="meraki",
    )
    mx, p1, p10, cam = parse_meraki_devices(lines)
    assert lines_for_device(lines, p1) == [
        "switch-stp priority Perimetral 1 4096",
        "switch-port Perimetral 1 2 disabled trunk vlan 100",
    ]
    assert lines_for_device(lines, p10) == ["switch-port Perimetral 10 2 enabled access vlan 10"]
    assert [x.split()[0] for x in lines_for_device(lines, mx)] == [
        "firewall",
        "firewall-l7",
        "mx-port",
    ]
    assert lines_for_device(lines, cam) == []


def test_proyeccion_por_equipo_incluye_red_y_excluye_puertos_ajenos() -> None:
    """La baseline de un MS trae VLAN/org y sus puertos, no los del otro switch."""
    lines = normalize_config(
        "organization Demo\n"
        "device Perimetral 1 model MS120-24 serial Q2DX-1111-1111\n"
        "device Perimetral 2 model MS120-24 serial Q2DX-2222-2222\n"
        "network Lab\n"
        "vlan 10\n"
        " name USR\n"
        "switch-port Perimetral 1 2 enabled access vlan 10\n"
        "switch-port Perimetral 2 2 disabled access vlan 20\n",
        kind="meraki",
    )
    p1, p2 = parse_meraki_devices(lines)
    proj = project_meraki_for_device(lines, p1)
    text = "\n".join(proj)
    assert "organization Demo" in text
    assert "vlan 10" in text
    assert "Q2DX-1111-1111" in text
    assert "switch-port Perimetral 1 2" in text
    assert "Q2DX-2222-2222" not in text
    assert "Perimetral 2 2" not in text
    assert is_shared_meraki_network_line("vlan 10")
    assert not is_shared_meraki_network_line("switch-port Perimetral 1 2 enabled")
    assert meraki_role_for_model("MR42") == "AP"
    assert meraki_role_for_model("MS120-24") == "MS"
    assert is_meraki_access_point("MR42")
    assert is_meraki_access_point("CW9166I")
    assert not is_meraki_access_point("MX100")
    stripped = strip_meraki_ap_device_lines(
        [
            "device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA",
            "device AP1 model MR42 serial Q2XX-AP01-AP01",
            "vlan 10",
        ]
    )
    assert stripped == [
        "device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA",
        "vlan 10",
    ]
    assert (
        new_devices_vs_sot(
            ["device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA"],
            [
                "device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA",
                "device AP1 model MR42 serial Q2XX-AP01-AP01",
            ],
        )
        == []
    )
