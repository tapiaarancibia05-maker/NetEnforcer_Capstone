"""Tests del cliente y del diff de Meraki, sin llamar a la API real."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import pytest

from netenforcer.extractor.meraki import (
    MerakiApiError,
    MerakiDashboard,
    collect_snapshot,
    config_line_diff,
    diff_snapshots,
    pick_active_mx_public_ip,
    render_report,
    snapshot_to_text,
)


class _Response:
    """Respuesta HTTP mínima para el cliente."""

    def __init__(
        self,
        payload: Any,
        status: int = 200,
        next_url: Optional[str] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> None:
        self._payload = payload
        self.status_code = status
        self.links = {"next": {"url": next_url}} if next_url else {}
        self.headers = headers or {}

    def json(self) -> Any:
        """Cuerpo JSON."""
        return self._payload


class _Session:
    """Sesión que responde según la URL pedida."""

    def __init__(self, routes: dict[str, list[_Response]]) -> None:
        self.headers: dict[str, str] = {}
        self.routes = routes
        self.calls: list[str] = []

    def get(
        self, url: str, params: Optional[dict[str, Any]] = None, timeout: int = 30
    ) -> _Response:
        """Devuelve la siguiente respuesta registrada para la URL."""
        del params, timeout
        self.calls.append(url)
        queue = self.routes[url]
        return queue.pop(0)


def test_pick_active_mx_public_ip_prioriza_primary() -> None:
    """En un par HA toma el uplink active del primary."""
    statuses = [
        {
            "networkId": "N1",
            "highAvailability": {"role": "spare"},
            "uplinks": [{"interface": "wan1", "status": "active", "publicIp": "203.0.113.1"}],
        },
        {
            "networkId": "N1",
            "highAvailability": {"role": "primary"},
            "uplinks": [{"interface": "wan1", "status": "active", "publicIp": "203.0.113.9"}],
        },
    ]
    assert pick_active_mx_public_ip(statuses, network_id="N1") == "203.0.113.9"
    assert pick_active_mx_public_ip(statuses, network_id="N_otra") is None


def test_falta_api_key() -> None:
    """Sin key no se construye el cliente."""
    with pytest.raises(MerakiApiError):
        MerakiDashboard("  ")


def test_get_concatena_paginas() -> None:
    """El Link next se sigue y las listas se unen."""
    session = _Session(
        {
            "https://api.meraki.com/api/v1/organizations": [
                _Response(
                    [{"id": "1"}], next_url="https://api.meraki.com/api/v1/organizations?page=2"
                )
            ],
            "https://api.meraki.com/api/v1/organizations?page=2": [_Response([{"id": "2"}])],
        }
    )
    client = MerakiDashboard("secret-key", session=session)
    assert client.get("/organizations") == [{"id": "1"}, {"id": "2"}]
    assert session.headers["X-Cisco-Meraki-API-Key"] == "secret-key"


def test_get_optional_404_es_none() -> None:
    """Una red sin VLANs no tumba la extracción."""
    session = _Session(
        {
            "https://api.meraki.com/api/v1/networks/N1/appliance/vlans": [
                _Response({"errors": []}, status=404)
            ]
        }
    )
    client = MerakiDashboard("secret-key", session=session)
    assert client.get_optional("/networks/N1/appliance/vlans") is None


def test_diff_primera_corrida_no_marca_cambio() -> None:
    """Sin snapshot previo solo se guarda la base."""
    current = {"organizations": [{"configuration_changes": [{"ts": "t", "label": "x"}]}]}
    diff = diff_snapshots(None, current)
    assert diff["baseline"] is True
    assert diff["has_changes"] is False


def test_diff_detecta_evento_nuevo_y_vlan() -> None:
    """Un change log nuevo o una VLAN distinta es un cambio."""
    previous = {
        "organizations": [
            {
                "id": "1",
                "devices": [{"serial": "Q2JN"}],
                "appliance_networks": [{"id": "N1", "vlans": [{"subnet": "192.168.128.0/24"}]}],
                "configuration_changes": [
                    {
                        "ts": "t1",
                        "adminId": "a",
                        "adminEmail": "a@b.c",
                        "networkId": "N1",
                        "page": "VLAN",
                        "label": "old",
                    }
                ],
            }
        ]
    }
    current = {
        "organizations": [
            {
                "id": "1",
                "devices": [{"serial": "Q2JN"}],
                "appliance_networks": [{"id": "N1", "vlans": [{"subnet": "192.168.128.0/24"}]}],
                "configuration_changes": [
                    {
                        "ts": "t1",
                        "adminId": "a",
                        "adminEmail": "a@b.c",
                        "networkId": "N1",
                        "page": "VLAN",
                        "label": "old",
                    },
                    {
                        "ts": "t2",
                        "adminId": "b",
                        "adminEmail": "b@b.c",
                        "adminName": "Ana",
                        "networkId": "N1",
                        "networkName": "NetEnforcer_Duoc",
                        "page": "Firewall",
                        "label": "Edited rule",
                    },
                ],
            }
        ]
    }
    diff = diff_snapshots(previous, current)
    assert diff["has_changes"] is True
    assert diff["config_changed"] is False
    assert len(diff["new_events"]) == 1
    text = render_report(current, diff, Path("latest.json"))
    assert "Edited rule" in text
    assert "Ana" in text

    changed = {
        "organizations": [
            {
                **current["organizations"][0],
                "appliance_networks": [{"id": "N1", "vlans": [{"subnet": "10.0.0.0/24"}]}],
            }
        ]
    }
    assert diff_snapshots(previous, changed)["config_changed"] is True


def test_texto_muestra_vlan_y_la_linea_que_cambia() -> None:
    """El volcado de texto incluye la VLAN y el diff marca el nombre."""
    previous = {
        "organizations": [
            {
                "name": "DuocUC",
                "devices": [{"name": "MX Primario", "model": "MX100", "serial": "Q2JN"}],
                "appliance_networks": [
                    {
                        "name": "NetEnforcer_Duoc",
                        "vlans": [{"id": 1, "name": "Default", "subnet": "192.168.128.0/24"}],
                    }
                ],
            }
        ]
    }
    current = {
        "organizations": [
            {
                "name": "DuocUC",
                "devices": [{"name": "MX Primario", "model": "MX100", "serial": "Q2JN"}],
                "appliance_networks": [
                    {
                        "name": "NetEnforcer_Duoc",
                        "vlans": [
                            {"id": 1, "name": "Default_Prueba", "subnet": "192.168.128.0/24"}
                        ],
                    }
                ],
            }
        ]
    }
    text = snapshot_to_text(current)
    assert "vlan 1" in text
    assert "name Default_Prueba" in text
    diff = config_line_diff(previous, current)
    assert "- name Default" in diff
    assert "+ name Default_Prueba" in diff


def test_diff_de_texto_contra_sot() -> None:
    """La línea que no está en la SoT sale en el diff unificado."""
    from netenforcer.extractor.meraki import text_diff

    approved = "vlan 1\n name Default\n"
    current = "vlan 1\n name Default_Prueba\n"
    diff = text_diff(approved, current)
    assert "- name Default" in diff
    assert "+ name Default_Prueba" in diff
    assert text_diff(approved, approved) == ""
    report = render_report(
        {"organizations": []},
        {
            "has_changes": True,
            "config_changed": True,
            "new_events": [],
            "compared_to": "sot",
            "baseline": False,
        },
        Path("latest.json"),
        line_diff=diff,
    )
    assert "Source of Truth" in report
    assert "CAMBIO:" in report


def test_text_diff_ignora_comentarios_de_auditoria_en_sot() -> None:
    """Encabezado `#` en la SoT (modo auditoría) no genera falso drift."""
    from netenforcer.extractor.meraki import text_diff

    approved = (
        "# Source of Truth — Meraki (modo auditoría)\n"
        "# Baseline 2026-09-25\n"
        "\n"
        "organization DuocUC\n"
        "vlan 1\n"
        " name Default_LABPrueba\n"
    )
    current = "organization DuocUC\nvlan 1\n name Default_LABPrueba\n"
    assert text_diff(approved, current) == ""


def test_texto_incluye_ip_vpn_y_omite_la_psk() -> None:
    """VLAN, rutas e IPsec entran al volcado. La PSK no."""
    snapshot = {
        "organizations": [
            {
                "name": "DuocUC",
                "devices": [],
                "appliance_networks": [
                    {
                        "name": "NetEnforcer_Duoc",
                        "vlans": [
                            {
                                "id": 1,
                                "name": "Default",
                                "subnet": "192.168.128.0/24",
                                "applianceIp": "192.168.128.1",
                                "dhcpHandling": "Run a DHCP server",
                                "dnsNameservers": "upstream_dns",
                                "fixedIpAssignments": {
                                    "aa:bb": {"ip": "192.168.128.50", "name": "pc-lab"}
                                },
                            }
                        ],
                        "site_to_site_vpn": {
                            "mode": "hub",
                            "subnets": [{"localSubnet": "192.168.128.0/24", "useVpn": True}],
                        },
                        "third_party_vpn_peers": {
                            "peers": [
                                {
                                    "name": "VPN-PRUEBA",
                                    "publicIp": "203.0.113.10",
                                    "privateSubnets": ["10.10.1.0/24", "172.20.20.0/24"],
                                    "secret": "no-debe-salir",
                                    "ikeVersion": "2",
                                }
                            ]
                        },
                        "static_routes": [
                            {
                                "name": "hacia-lab",
                                "subnet": "10.9.0.0/24",
                                "gatewayIp": "192.168.128.2",
                            }
                        ],
                    }
                ],
            }
        ]
    }
    text = snapshot_to_text(snapshot)
    assert "appliance-ip 192.168.128.1" in text
    assert "dhcp Run a DHCP server" in text
    assert "fixed-ip 192.168.128.50 pc-lab" in text
    assert "vpn subnet 192.168.128.0/24 use-vpn yes" in text
    assert "vpn peer VPN-PRUEBA public-ip 203.0.113.10" in text
    assert "vpn peer VPN-PRUEBA private-subnet 172.20.20.0/24" in text
    assert "static-route hacia-lab subnet 10.9.0.0/24 gateway 192.168.128.2" in text
    assert "no-debe-salir" not in text
    org_text = snapshot_to_text(
        {
            "organizations": [
                {
                    "name": "DuocUC",
                    "devices": [],
                    "third_party_vpn_peers": {
                        "peers": [
                            {
                                "name": "LAB",
                                "publicIp": "203.0.113.5",
                                "privateSubnets": ["10.10.1.0/24"],
                                "secret": "oculta",
                            }
                        ]
                    },
                }
            ]
        }
    )
    assert "vpn peer LAB public-ip 203.0.113.5" in org_text
    assert "oculta" not in org_text

    moved = {
        "organizations": [
            {
                **snapshot["organizations"][0],
                "appliance_networks": [
                    {
                        **snapshot["organizations"][0]["appliance_networks"][0],
                        "vlans": [
                            {
                                "id": 1,
                                "name": "Default",
                                "subnet": "192.168.128.0/24",
                                "applianceIp": "192.168.128.9",
                            }
                        ],
                    }
                ],
            }
        ]
    }
    diff = config_line_diff(snapshot, moved)
    assert "- appliance-ip 192.168.128.1" in diff
    assert "+ appliance-ip 192.168.128.9" in diff


def test_collect_snapshot_filtra_por_organization_id() -> None:
    """Con MERAKI_ORG_ID solo se consulta esa organización (QA/PRD aislados)."""
    base = "https://api.meraki.com/api/v1"
    session = _Session(
        {
            f"{base}/organizations": [
                _Response([{"id": "111", "name": "A"}, {"id": "222", "name": "B"}])
            ],
            f"{base}/organizations/222/networks": [_Response([])],
            f"{base}/organizations/222/configurationChanges?timespan=60&perPage=100": [
                _Response([])
            ],
            f"{base}/organizations/222/devices": [_Response([])],
            f"{base}/organizations/222/appliance/vpn/thirdPartyVPNPeers": [
                _Response({"peers": []})
            ],
        }
    )
    client = MerakiDashboard("fake-key", session=session)
    snap = collect_snapshot(client, timespan_seconds=60, organization_id="222")
    assert [o["id"] for o in snap["organizations"]] == ["222"]
    assert all("/organizations/111/" not in url for url in session.calls)
