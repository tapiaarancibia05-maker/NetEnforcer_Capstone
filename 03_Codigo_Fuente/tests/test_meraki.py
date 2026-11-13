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
    parse_link_layer_edges,
    parse_switch_port_edges,
    pick_active_mx_public_ip,
    render_report,
    snapshot_to_text,
    text_diff,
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


def test_paginacion_que_se_repite_se_corta() -> None:
    """Caso real (24-10-2026): configurationChanges devuelve un `next` a la misma página."""
    base = "https://api.meraki.com/api/v1/organizations/1/configurationChanges"
    repetida = f"{base}?startingAfter=2026-10-24T05:25:09Z"
    cambio = {"ts": "2026-10-24T05:25:09Z", "label": "L3"}
    session = _Session(
        {
            base: [_Response([{"ts": "t0"}, cambio], next_url=repetida)],
            repetida: [_Response([cambio], next_url=repetida) for _ in range(3)],
        }
    )
    client = MerakiDashboard("secret-key", session=session, max_rps=0)
    assert client.get("/organizations/1/configurationChanges") == [{"ts": "t0"}, cambio]
    assert len(session.calls) == 2  # antes: infinitas (miles de solicitudes por corrida)


def test_429_reintenta_con_espera_creciente_y_tiene_tope() -> None:
    """Respeta Retry-After con espera creciente y no reintenta sin fin."""
    url = "https://api.meraki.com/api/v1/organizations"
    session = _Session(
        {url: [_Response({}, status=429, headers={"Retry-After": "2"}) for _ in range(3)]}
    )
    client = MerakiDashboard("secret-key", session=session, max_rps=0, max_attempts=3)
    esperas: list[float] = []
    client._sleep = esperas.append  # type: ignore[method-assign]
    with pytest.raises(MerakiApiError) as exc:
        client.get("/organizations")
    assert exc.value.status == 429 and len(session.calls) == 3
    assert 2 <= esperas[0] < 2.6 and 4 <= esperas[1] < 4.6


def test_tope_de_solicitudes_por_corrida() -> None:
    """Un error de lógica no puede convertirse en miles de consultas a la org."""
    url = "https://api.meraki.com/api/v1/organizations"
    session = _Session({url: [_Response([{"id": "1"}]) for _ in range(3)]})
    client = MerakiDashboard("secret-key", session=session, max_rps=0, max_requests=2)
    client.get("/organizations")
    client.get("/organizations")
    with pytest.raises(MerakiApiError, match="tope"):
        client.get("/organizations")
    assert session.headers["User-Agent"].startswith("NetEnforcer/")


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
    api = [
        {
            "ts": "2026-11-12T15:04:45.864782Z",
            "adminId": "A1",
            "method": "PUT",
            "path": "/api/v1/networks/N_1/appliance/firewall/l7FirewallRules",
            "queryString": "",
            "userAgent": "consola-r4",
            "responseCode": 200,
            "sourceIp": "198.51.100.7",
        }
    ]
    session = _Session(
        {
            f"{base}/organizations": [
                _Response([{"id": "111", "name": "A"}, {"id": "222", "name": "B"}])
            ],
            f"{base}/organizations/222/networks": [_Response([])],
            f"{base}/organizations/222/configurationChanges?timespan=60&perPage=100": [
                _Response(
                    [
                        {
                            "ts": "2026-11-12T15:04:45.849Z",
                            "adminId": "A1",
                            "page": "via API",
                            "label": "PUT /api/v1/networks/N_1/appliance/firewall/l7FirewallRules",
                        }
                    ]
                )
            ],
            f"{base}/organizations/222/devices": [_Response([])],
            f"{base}/organizations/222/devices/statuses": [_Response([])],
            f"{base}/organizations/222/appliance/vpn/thirdPartyVPNPeers": [
                _Response({"peers": []})
            ],
            f"{base}/organizations/222/appliance/uplink/statuses": [_Response([])],
            f"{base}/organizations/222/apiRequests?timespan=60&perPage=1000&method=PUT": [
                _Response(api)
            ],
        }
    )
    client = MerakiDashboard("fake-key", session=session)
    snap = collect_snapshot(client, timespan_seconds=60, organization_id="222")
    assert [o["id"] for o in snap["organizations"]] == ["222"]
    assert all("/organizations/111/" not in url for url in session.calls)
    # 13/11: solo se consulta el método que aparece en los cambios «via API» (PUT).
    assert not any("method=POST" in url or "method=DELETE" in url for url in session.calls)
    # Msg 54 de R4: las escrituras por API se guardan con su IP, solo con los campos útiles.
    assert snap["organizations"][0]["api_requests"] == [
        {
            "ts": "2026-11-12T15:04:45.864782Z",
            "adminId": "A1",
            "method": "PUT",
            "path": "/api/v1/networks/N_1/appliance/firewall/l7FirewallRules",
            "responseCode": 200,
            "sourceIp": "198.51.100.7",
        }
    ]


def test_api_write_methods_needed_solo_los_cambios_por_api() -> None:
    """Sin cambios «via API» no se consulta apiRequests; puertos de switch por API = PUT."""
    from netenforcer.extractor.meraki import api_write_methods_needed

    web = {"page": "Switch ports", "label": "Perimetral 2 / 15"}
    assert api_write_methods_needed([web]) == []
    assert api_write_methods_needed([]) == []
    cambios = [
        web,
        {"page": "via API", "label": "Perimetral 1 / 2"},
        {"page": "via API", "label": "DELETE /api/v1/networks/N_1/appliance/staticRoutes/x"},
        "no-es-un-dict",
    ]
    assert api_write_methods_needed(cambios) == ["PUT", "DELETE"]  # type: ignore[arg-type]


def test_collect_api_writes_sin_metodos_no_consulta() -> None:
    """Con la lista de métodos vacía no hay ninguna llamada a apiRequests."""
    from netenforcer.extractor.meraki import collect_api_writes

    llamadas: list[str] = []

    class _Cliente:
        def get(self, path: str) -> Any:
            llamadas.append(path)
            return []

    assert collect_api_writes(_Cliente(), "1", 60, []) == []  # type: ignore[arg-type]
    assert llamadas == []


class _ClienteDosOrgs:
    """Cliente falso con dos organizaciones: la antigua y la nueva."""

    def get(self, path: str) -> Any:
        if path == "/organizations":
            return [{"id": "1795736", "name": "DuocUC"}, {"id": "1799265", "name": "Nueva"}]
        return []

    def get_optional(self, path: str) -> Any:
        return None


def test_collect_snapshot_limita_a_la_org_indicada() -> None:
    """Con organization_id solo se lee esa org; sin él, todas (comportamiento anterior)."""
    from netenforcer.extractor.meraki import collect_snapshot

    solo = collect_snapshot(_ClienteDosOrgs(), organization_id="1799265")  # type: ignore[arg-type]
    todas = collect_snapshot(_ClienteDosOrgs())  # type: ignore[arg-type]
    assert [o["id"] for o in solo["organizations"]] == ["1799265"]
    assert [o["id"] for o in todas["organizations"]] == ["1795736", "1799265"]


class _ClienteSitio:
    """Cliente falso con una red MX + MS (como el sitio AFP UNO)."""

    def __init__(self) -> None:
        self.paths: list[str] = []

    def get(self, path: str) -> Any:
        self.paths.append(path)
        if path == "/organizations":
            return [{"id": "1", "name": "Org"}]
        if path == "/organizations/1/networks":
            return [{"id": "N", "name": "Sitio", "productTypes": ["appliance", "switch"]}]
        if path == "/organizations/1/devices":
            return [
                {"serial": "MX-1", "name": "MX100_Primario", "model": "MX100", "networkId": "N"},
                {"serial": "MS-1", "name": "Perimetral 1", "model": "MS120-24", "networkId": "N"},
                {"serial": "MS-9", "name": "Otro", "model": "MS120-24", "networkId": "OTRA"},
            ]
        return []

    def get_optional(self, path: str) -> Any:
        self.paths.append(path)
        respuestas: dict[str, Any] = {
            "/networks/N/appliance/firewall/l7FirewallRules": {
                "rules": [
                    {
                        "policy": "deny",
                        "type": "applicationCategory",
                        "value": {"id": "meraki:layer7/category/8", "name": "P2P"},
                    },
                    {"policy": "deny", "type": "host", "value": "ejemplo.cl"},
                ]
            },
            "/networks/N/appliance/ports": [
                {"number": 4, "enabled": False, "type": "trunk", "vlan": 1, "allowedVlans": "all"},
                {"number": 3, "enabled": True, "type": "trunk", "vlan": 1, "allowedVlans": "all"},
            ],
            "/networks/N/switch/stp": {
                "rstpEnabled": True,
                "stpBridgePriority": [{"switches": ["MS-1"], "stpPriority": 4096}],
            },
            "/networks/N/switch/dhcpServerPolicy": {
                "defaultPolicy": "block",
                "allowedServers": ["aa:bb:cc:dd:ee:01", "AA:BB:CC:DD:EE:02"],
                "blockedServers": [],
                "alerts": {"email": {"enabled": True}},
            },
            "/networks/N/switch/stormControl": {
                "broadcastThreshold": 30,
                "multicastThreshold": 30,
                "unknownUnicastThreshold": 30,
            },
            "/networks/N/alerts/settings": {
                "alerts": [
                    {"type": "settingsChanged", "enabled": True},
                    {"type": "applianceDown", "enabled": False, "filters": {"timeout": 60}},
                ]
            },
            "/devices/MS-1/switch/ports": [
                {
                    "portId": "11",
                    "enabled": False,
                    "type": "access",
                    "vlan": 999,
                    "voiceVlan": None,
                    "allowedVlans": "all",
                    "stpGuard": "bpdu guard",
                    "name": "SIN_USO",
                },
                {
                    "portId": "2",
                    "enabled": True,
                    "type": "trunk",
                    "vlan": 100,
                    "voiceVlan": None,
                    "allowedVlans": "40,50,100",
                    "stpGuard": "bpdu guard",
                    "name": "SCL01-AP",
                },
            ],
        }
        return respuestas.get(path)


def test_snapshot_incluye_l7_puertos_del_mx_y_de_los_switches() -> None:
    """La línea base de puertos y L7 también se vigila (drift en switches y MX)."""
    cliente = _ClienteSitio()
    snap = collect_snapshot(cliente, organization_id="1")  # type: ignore[arg-type]
    assert "/devices/MS-9/switch/ports" not in cliente.paths  # switch de otra red
    texto = snapshot_to_text(snap)
    assert "firewall-l7 deny applicationCategory meraki:layer7/category/8" in texto
    assert "firewall-l7 deny host ejemplo.cl" in texto
    assert texto.index("mx-port 3 enabled") < texto.index("mx-port 4 disabled")
    assert "switch-stp rstp enabled" in texto
    assert "switch-stp priority Perimetral 1 4096" in texto
    assert "switch-dhcp-guard policy block" in texto
    assert "switch-dhcp-guard allow-server aa:bb:cc:dd:ee:01" in texto
    assert "switch-dhcp-guard allow-server aa:bb:cc:dd:ee:02" in texto
    assert "switch-dhcp-guard alert-email enabled" in texto
    assert "switch-storm broadcast 30" in texto
    assert "switch-storm multicast 30" in texto
    assert "switch-storm unknown-unicast 30" in texto
    assert "alert applianceDown disabled" in texto
    assert "alert settingsChanged enabled" in texto
    assert texto.index("alert applianceDown") < texto.index("alert settingsChanged")
    puerto_ap = (
        "switch-port Perimetral 1 2 enabled trunk vlan 100 voice None allowed 40,50,100 "
        "stp-guard bpdu guard name SCL01-AP"
    )
    assert puerto_ap in texto
    assert texto.index("switch-port Perimetral 1 2 ") < texto.index("switch-port Perimetral 1 11 ")
    assert "/networks/N/switch/dhcpServerPolicy" in cliente.paths
    assert "/networks/N/switch/stormControl" in cliente.paths
    assert "/networks/N/alerts/settings" in cliente.paths


def test_red_sin_switches_no_consulta_puertos() -> None:
    """Una red solo con MX no pide STP/DHCP/storm ni puertos; sí pide alertas."""

    class SoloMx(_ClienteSitio):
        def get(self, path: str) -> Any:
            if path == "/organizations/1/networks":
                return [{"id": "N", "name": "Sitio", "productTypes": ["appliance"]}]
            return super().get(path)

        def get_optional(self, path: str) -> Any:
            if path == "/networks/N/alerts/settings":
                self.paths.append(path)
                return {"alerts": [{"type": "applianceDown", "enabled": True}]}
            return super().get_optional(path)

    cliente = SoloMx()
    snap = collect_snapshot(cliente, organization_id="1")  # type: ignore[arg-type]
    texto = snapshot_to_text(snap)
    assert "switch-" not in texto
    assert "alert applianceDown enabled" in texto
    assert not any("/switch/" in p for p in cliente.paths)
    assert "/networks/N/alerts/settings" in cliente.paths


def test_parse_link_layer_edges_extrae_seriales_y_puertos() -> None:
    """Link-layer Meraki → aristas serial↔serial (lo que dibuja el dashboard)."""
    topo = {
        "links": [
            {
                "ends": [
                    {
                        "device": {"serial": "Q2JN-AAAA-AAAA", "name": "MX100_PRIMARIO"},
                        "discovered": {"lldp": {"portId": "1"}},
                    },
                    {
                        "device": {"serial": "Q2DX-BBBB-BBBB", "name": "Perimetral 1"},
                        "discovered": {"lldp": {"portId": "Port 1"}},
                    },
                ]
            },
            {"ends": [{"device": {"serial": "SOLO"}}, {"node": {"type": "other"}}]},
        ]
    }
    edges = parse_link_layer_edges(topo)
    assert edges == [
        {
            "a_serial": "Q2JN-AAAA-AAAA",
            "b_serial": "Q2DX-BBBB-BBBB",
            "a_port": "1",
            "b_port": "Port 1",
        }
    ]
    assert parse_link_layer_edges(None) == []
    assert parse_link_layer_edges({"links": []}) == []


def test_parse_link_layer_edges_omite_enlace_no_observado() -> None:
    """AP offline: Meraki inventa un enlace sin LLDP/CDP ni fecha; no se dibuja."""
    fantasma = {
        "ends": [
            {"device": {"serial": "MS-2"}, "discovered": {"lldp": None, "cdp": None}},
            {"device": {"serial": "AP-1"}, "discovered": {"lldp": None, "cdp": None}},
        ],
        "lastReportedAt": None,
    }
    assert parse_link_layer_edges({"links": [fantasma]}) == []


def test_parse_switch_port_edges_ubica_ap_offline_y_prefiere_conectado() -> None:
    """El AP queda en el puerto que lo vio; con dos puertos, gana el conectado."""
    devices = [
        {"name": "AP1", "model": "MR42", "serial": "AP-1"},
        {"name": "AP2", "model": "MR42", "serial": "AP-2"},
        {"name": "P1", "model": "MS120-24", "serial": "MS-1"},
    ]
    neighbors = [
        {"serial": "MS-1", "portId": "2", "status": "Disabled", "neighbor": "Meraki MR42 - AP1"},
        {"serial": "MS-1", "portId": "5", "status": "Disabled", "neighbor": "Meraki MR42 - AP2"},
        {"serial": "MS-2", "portId": "2", "status": "Connected", "neighbor": "Meraki MR42 - AP2"},
        {"serial": "MS-2", "portId": "23", "status": "Connected", "neighbor": "Meraki MS120 - P1"},
    ]
    edges = {edge["b_serial"]: edge for edge in parse_switch_port_edges(neighbors, devices)}
    assert set(edges) == {"AP-1", "AP-2"}
    assert (edges["AP-1"]["a_serial"], edges["AP-1"]["a_port"]) == ("MS-1", "Port 2")
    assert (edges["AP-2"]["a_serial"], edges["AP-2"]["a_port"]) == ("MS-2", "Port 2")
    assert parse_switch_port_edges(None, None) == []


def test_collect_snapshot_guarda_link_layers() -> None:
    """El snapshot incluye topology/linkLayer fuera del diff de config."""

    class ConTopo(_ClienteSitio):
        def get_optional(self, path: str) -> Any:
            if path == "/networks/N/topology/linkLayer":
                return {
                    "links": [
                        {
                            "ends": [
                                {
                                    "device": {"serial": "MX-1"},
                                    "discovered": {"lldp": {"portId": "1"}},
                                },
                                {
                                    "device": {"serial": "MS-1"},
                                    "discovered": {"lldp": {"portId": "1"}},
                                },
                            ]
                        }
                    ]
                }
            return super().get_optional(path)

    snap = collect_snapshot(ConTopo(), organization_id="1")  # type: ignore[arg-type]
    layers = snap["organizations"][0]["link_layers"]
    assert layers[0]["networkId"] == "N"
    assert parse_link_layer_edges(layers[0]["topology"])[0]["a_serial"] == "MX-1"
    # No debe contaminar la vista de config comparable.
    from netenforcer.extractor.meraki import _config_view

    assert "link_layers" not in _config_view(snap)["organizations"][0]
    assert "switch_port_neighbors" not in _config_view(snap)["organizations"][0]


def test_vecinos_de_puerto_no_cambian_la_config_comparada_con_la_sot() -> None:
    """Misma config antes y después: los vecinos LLDP no pueden generar drift falso."""

    class ConVecinos(_ClienteSitio):
        def get_optional(self, path: str) -> Any:
            if path.endswith("/switch/ports/statuses"):
                return [
                    {
                        "portId": "2",
                        "enabled": True,
                        "status": "Connected",
                        "lldp": {"systemName": "Meraki MR42 - AP1"},
                    }
                ]
            return super().get_optional(path)

    class SinVecinos(_ClienteSitio):
        def get_optional(self, path: str) -> Any:
            if path.endswith("/switch/ports/statuses"):
                return []
            return super().get_optional(path)

    con = collect_snapshot(ConVecinos(), organization_id="1")  # type: ignore[arg-type]
    sin = collect_snapshot(SinVecinos(), organization_id="1")  # type: ignore[arg-type]
    assert con["organizations"][0]["switch_port_neighbors"]  # la prueba debe tener vecinos
    assert sin["organizations"][0]["switch_port_neighbors"] == []
    assert snapshot_to_text(con) == snapshot_to_text(sin)
    assert text_diff(snapshot_to_text(sin), snapshot_to_text(con)) == ""


class _ClienteParHa:
    """Cliente falso con una red MX en warm spare."""

    def get(self, path: str) -> Any:
        if path == "/organizations":
            return [{"id": "1", "name": "Org"}]
        if path == "/organizations/1/networks":
            return [{"id": "N_1", "name": "Red", "productTypes": ["appliance"]}]
        return []

    def get_optional(self, path: str) -> Any:
        if path == "/networks/N_1/appliance/warmSpare":
            return {"enabled": True, "primarySerial": "Q2JN-A", "spareSerial": "Q2JN-B"}
        if path == "/organizations/1/appliance/uplink/statuses":
            return [{"serial": "Q2JN-A", "highAvailability": {"role": "primary"}}]
        return None


def test_collect_snapshot_guarda_par_ha_fuera_del_diff() -> None:
    """El par HA y los roles quedan en el snapshot para el NOC, pero no son drift."""
    from netenforcer.extractor.meraki import _config_view, collect_snapshot

    snap = collect_snapshot(_ClienteParHa())  # type: ignore[arg-type]
    org = snap["organizations"][0]
    assert org["warm_spare"] == [
        {"networkId": "N_1", "enabled": True, "primarySerial": "Q2JN-A", "spareSerial": "Q2JN-B"}
    ]
    assert org["appliance_uplink_statuses"][0]["highAvailability"]["role"] == "primary"
    vista = _config_view(snap)["organizations"][0]
    assert "warm_spare" not in vista and "appliance_uplink_statuses" not in vista
