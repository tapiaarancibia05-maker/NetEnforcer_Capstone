"""Pruebas de la línea base Meraki (opción 5 → m), sin llamar a la API real."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from consola_r4 import meraki_lb  # noqa: E402
from consola_r4.nucleo import GuardaError  # noqa: E402

RED = "L_1"


def _lb() -> dict[str, Any]:
    lb = meraki_lb.cargar()
    lb["red_id"] = RED
    return lb


def _foto() -> dict[str, Any]:
    """Foto equivalente al sitio antes de la línea base (VLAN 1 y 100, puertos abiertos)."""
    puerto = {
        "enabled": True,
        "type": "trunk",
        "vlan": 1,
        "allowedVlans": "all",
        "stpGuard": "disabled",
        "name": None,
        "voiceVlan": None,
    }
    return {
        "equipos": [
            {
                "serial": "MX-1",
                "name": "MX100_Primario",
                "model": "MX100",
                "mac": "AA:00:00:00:00:01",
            },
            {
                "serial": "MX-2",
                "name": "MX100_Secundario",
                "model": "MX100",
                "mac": "aa:00:00:00:00:02",
            },
            {"serial": "MS-1", "name": "Perimetral 1", "model": "MS120-24", "mac": "bb:1"},
        ],
        "vlans": [
            {"id": 1, "name": "Default", "subnet": "192.168.128.0/24"},
            {"id": 100, "name": "Gestion_Switches", "subnet": "192.168.100.0/24"},
        ],
        "vpn": {"mode": "hub", "subnets": [{"localSubnet": "192.168.128.0/24", "useVpn": True}]},
        "l3": {
            "rules": [
                {
                    "comment": "Default rule",
                    "policy": "allow",
                    "protocol": "Any",
                    "srcPort": "Any",
                    "srcCidr": "Any",
                    "destPort": "Any",
                    "destCidr": "Any",
                }
            ]
        },
        "l7": {"rules": []},
        "alertas": {
            "alerts": [{"type": "applianceDown", "enabled": False, "filters": {"timeout": 60}}]
        },
        "mx_puertos": [
            {
                "number": n,
                "enabled": True,
                "type": "trunk",
                "vlan": 1,
                "allowedVlans": "all",
                "dropUntaggedTraffic": False,
            }
            for n in range(3, 12)
        ],
        "ms_puertos": {"MS-1": [{"portId": str(n), **puerto} for n in range(1, 29)]},
        "dhcp_guard": {
            "defaultPolicy": "allow",
            "allowedServers": [],
            "alerts": {"email": {"enabled": False}},
        },
        "storm": {
            "broadcastThreshold": 100,
            "multicastThreshold": 100,
            "unknownUnicastThreshold": 100,
        },
    }


def _cumple(f: dict[str, Any], lb: dict[str, Any]) -> dict[str, Any]:
    """Aplica en memoria todos los cambios: simula el sitio ya cargado."""
    f = copy.deepcopy(f)
    for c in meraki_lb.brechas(f, lb):
        if c.recurso.startswith("VLAN") and c.metodo == "POST":
            f["vlans"].append(dict(c.cuerpo))
        elif c.recurso.startswith("VLAN"):
            vid = int(c.ruta.rsplit("/", 1)[1])
            next(v for v in f["vlans"] if v["id"] == vid).update(c.cuerpo)
        elif c.recurso == "Firewall L3":
            f["l3"]["rules"] = c.cuerpo["rules"] + f["l3"]["rules"][-1:]
        elif c.recurso == "Firewall L7":
            f["l7"] = c.cuerpo
        elif c.recurso == "Alertas":
            f["alertas"] = c.cuerpo
        elif c.recurso.startswith("MX puerto"):
            n = int(c.ruta.rsplit("/", 1)[1])
            next(p for p in f["mx_puertos"] if p["number"] == n).update(c.cuerpo)
        elif "puerto" in c.recurso:
            serial, pid = c.ruta.split("/")[2], c.ruta.rsplit("/", 1)[1]
            next(p for p in f["ms_puertos"][serial] if p["portId"] == pid).update(c.cuerpo)
        elif c.recurso == "DHCP guard":
            f["dhcp_guard"] = c.cuerpo
        elif c.recurso == "Control de tormentas":
            f["storm"].update(c.cuerpo)
    return f


def test_expandir_rangos_y_listas() -> None:
    assert meraki_lb.expandir("2-3") == ["2", "3"]
    assert meraki_lb.expandir("11-12,25") == ["11", "12", "25"]
    assert meraki_lb.expandir(4) == ["4"]


def test_linea_base_del_repo_no_toca_puertos_protegidos() -> None:
    lb = meraki_lb.cargar()
    perfiles = {
        p for perf in lb["etapas"]["B"]["perfiles"] for p in meraki_lb.expandir(perf["puertos"])
    }
    assert not perfiles & {"1", "23", "24"}
    assert perfiles == {str(n) for n in range(2, 29)} - {"23", "24"}


def test_guarda_si_un_perfil_toca_un_puerto_protegido(tmp_path: Path) -> None:
    lb = yaml.safe_load(meraki_lb.LINEA_BASE.read_text(encoding="utf-8"))
    lb["etapas"]["B"]["perfiles"][0]["puertos"] = "1-3"
    ruta = tmp_path / "lb.yaml"
    ruta.write_text(yaml.safe_dump(lb), encoding="utf-8")
    with pytest.raises(GuardaError, match="protegidos"):
        meraki_lb.cargar(ruta)


def test_guarda_si_se_apaga_el_puerto_del_mx_hacia_los_switches(tmp_path: Path) -> None:
    lb = yaml.safe_load(meraki_lb.LINEA_BASE.read_text(encoding="utf-8"))
    lb["etapas"]["A"]["mx_puertos"][0]["numeros"] = "3-11"
    ruta = tmp_path / "lb.yaml"
    ruta.write_text(yaml.safe_dump(lb), encoding="utf-8")
    with pytest.raises(GuardaError, match="MX"):
        meraki_lb.cargar(ruta)


def test_vlans_existentes_no_se_tocan_y_las_nuevas_se_crean_con_su_dhcp() -> None:
    cambios = meraki_lb.brechas(_foto(), _lb(), ["A"])
    vlans = [c for c in cambios if c.recurso.startswith("VLAN")]
    creadas = [c.cuerpo["id"] for c in vlans if c.metodo == "POST"]
    assert creadas == [10, 20, 30, 40, 50, 60]
    assert all(c.ruta_reversion.endswith(f"/{c.cuerpo['id']}") for c in vlans if c.metodo == "POST")
    assert all(c.recurso not in ("VLAN 1", "VLAN 100") for c in vlans)
    dhcp_srv = next(c for c in vlans if c.metodo == "PUT" and c.ruta.endswith("/30"))
    assert dhcp_srv.cuerpo == {"dhcpHandling": "Do not respond to DHCP requests"}


def test_l3_termina_en_denegacion_explicita_y_guarda_lo_anterior() -> None:
    l3 = next(c for c in meraki_lb.brechas(_foto(), _lb()) if c.recurso == "Firewall L3")
    reglas = l3.cuerpo["rules"]
    assert reglas[-1]["policy"] == "deny" and reglas[-1]["destCidr"] == "Any"
    assert all(r["comment"] != "Default rule" for r in reglas)
    assert l3.antes == {"rules": []}  # solo existía la Default rule, que Meraki agrega sola


def test_puertos_del_mx_solo_los_sin_uso() -> None:
    mx = [c for c in meraki_lb.brechas(_foto(), _lb()) if c.recurso.startswith("MX puerto")]
    assert [c.recurso for c in mx] == [f"MX puerto {n}" for n in range(4, 12)]
    assert mx[0].antes["enabled"] is True


def test_switches_no_tocan_uplink_ni_lacp() -> None:
    sw = [c for c in meraki_lb.brechas(_foto(), _lb(), ["B"])]
    tocados = {c.ruta.rsplit("/", 1)[1] for c in sw}
    assert not tocados & {"1", "23", "24"}
    apagado = next(c for c in sw if c.ruta.endswith("/ports/11"))
    assert apagado.cuerpo["enabled"] is False and apagado.cuerpo["vlan"] == 999


def test_dhcp_guard_permite_las_mac_de_los_mx() -> None:
    guard = next(c for c in meraki_lb.brechas(_foto(), _lb(), ["C"]) if c.recurso == "DHCP guard")
    assert guard.cuerpo["defaultPolicy"] == "block"
    assert guard.cuerpo["allowedServers"] == ["aa:00:00:00:00:01", "aa:00:00:00:00:02"]


def test_dhcp_guard_con_respaldo_en_caliente_permite_la_mac_virtual() -> None:
    f = _foto()
    f["warm_spare"] = {"enabled": True, "primarySerial": "MX-1", "spareSerial": "MX-2"}
    guard = next(c for c in meraki_lb.brechas(f, _lb(), ["C"]) if c.recurso == "DHCP guard")
    assert guard.cuerpo["allowedServers"] == [
        "aa:00:00:00:00:01",
        "aa:00:00:00:00:02",
        "cc:03:d9:00:00:01",
    ]


def test_dhcp_guard_detecta_la_falta_de_la_mac_virtual() -> None:
    f = _foto()
    f["warm_spare"] = {"enabled": True, "primarySerial": "MX-1"}
    f["dhcp_guard"] = {
        "defaultPolicy": "block",
        "allowedServers": ["aa:00:00:00:00:01", "aa:00:00:00:00:02"],
        "alerts": {"email": {"enabled": True}},
    }
    cambios = [c for c in meraki_lb.brechas(f, _lb(), ["C"]) if c.recurso == "DHCP guard"]
    assert len(cambios) == 1
    assert "cc:03:d9:00:00:01" in cambios[0].cuerpo["allowedServers"]


def test_dhcp_guard_sin_respaldo_en_caliente_no_agrega_mac_virtual() -> None:
    f = _foto()
    f["warm_spare"] = {"enabled": False}
    guard = next(c for c in meraki_lb.brechas(f, _lb(), ["C"]) if c.recurso == "DHCP guard")
    assert guard.cuerpo["allowedServers"] == ["aa:00:00:00:00:01", "aa:00:00:00:00:02"]


def test_dhcp_guard_sin_mac_de_mx_se_niega() -> None:
    f = _foto()
    f["equipos"] = [e for e in f["equipos"] if not e["model"].startswith("MX")]
    with pytest.raises(GuardaError, match="DHCP"):
        meraki_lb.brechas(f, _lb(), ["C"])


def test_vpn_saca_las_subredes_nuevas_que_meraki_agrega() -> None:
    f = _foto()
    f["vpn"]["subnets"].append({"localSubnet": "10.40.10.0/24", "useVpn": True})
    vpn = next(c for c in meraki_lb.brechas(f, _lb(), ["A"]) if c.recurso == "VPN sitio a sitio")
    assert {"localSubnet": "10.40.10.0/24", "useVpn": False} in vpn.cuerpo["subnets"]
    assert {"localSubnet": "192.168.128.0/24", "useVpn": True} in vpn.cuerpo["subnets"]


def test_sitio_que_cumple_no_tiene_brechas() -> None:
    lb = _lb()
    assert meraki_lb.brechas(_cumple(_foto(), lb), lb) == []


def test_comparacion_ignora_mayusculas_y_espacios() -> None:
    lb = _lb()
    f = _cumple(_foto(), lb)
    for r in f["l3"]["rules"]:
        r["destCidr"] = str(r["destCidr"]).replace(",", ", ").upper()
    assert [c for c in meraki_lb.brechas(f, lb) if c.recurso == "Firewall L3"] == []


class ClienteFalso:
    """Registra las llamadas; `caer_en` simula un equipo que queda fuera de línea."""

    def __init__(self, fallar_en: str = "", caer_en: int = 0) -> None:
        self.llamadas: list[tuple[str, str]] = []
        self.fallar_en = fallar_en
        self.caer_en = caer_en
        self.consultas = 0

    def get(self, ruta: str) -> Any:
        self.consultas += 1
        caido = self.caer_en and self.consultas > self.caer_en
        return [{"name": "MX100_Primario", "status": "offline" if caido else "online"}]

    def put(self, ruta: str, cuerpo: Any) -> Any:
        if self.fallar_en and ruta.endswith(self.fallar_en):
            raise RuntimeError("HTTP 400")
        self.llamadas.append(("PUT", ruta))

    def post(self, ruta: str, cuerpo: Any) -> Any:
        self.llamadas.append(("POST", ruta))

    def delete(self, ruta: str) -> Any:
        self.llamadas.append(("DELETE", ruta))


def _aplicar(cliente: Any, cambios: list[meraki_lb.Cambio], tmp: Path, **kw: Any):
    return meraki_lb.aplicar(
        cliente, cambios, tmp, "1", rondas=2, espera=0, dormir=lambda s: None, **kw
    )


def test_aplicar_deja_reversion_y_no_revierte_si_todo_sigue_en_linea(tmp_path: Path) -> None:
    cambios = meraki_lb.brechas(_foto(), _lb(), ["A"])
    cliente = ClienteFalso()
    res = _aplicar(cliente, cambios, tmp_path)
    assert not res.error and not res.caidos and len(res.aplicados) == len(cambios)
    ops = json.loads((tmp_path / "reversion.json").read_text(encoding="utf-8"))
    assert ops[0] == {
        "metodo": "DELETE",
        "ruta": f"/networks/{RED}/appliance/vlans/10",
        "cuerpo": None,
    }
    assert not any(m == "DELETE" for m, _ in cliente.llamadas)


def test_error_de_escritura_revierte_lo_aplicado(tmp_path: Path) -> None:
    cambios = meraki_lb.brechas(_foto(), _lb(), ["A"])
    cliente = ClienteFalso(fallar_en="l3FirewallRules")
    res = _aplicar(cliente, cambios, tmp_path)
    assert "Firewall L3" in res.error and res.revertido
    borradas = [r for m, r in cliente.llamadas if m == "DELETE"]
    assert borradas[0].endswith("/vlans/60") and borradas[-1].endswith("/vlans/10")


def test_equipo_caido_en_la_vigilancia_revierte(tmp_path: Path) -> None:
    cambios = meraki_lb.brechas(_foto(), _lb(), ["B"])[:2]
    cliente = ClienteFalso(caer_en=1)
    res = _aplicar(cliente, cambios, tmp_path)
    assert res.caidos == ["MX100_Primario"] and res.revertido
    assert [m for m, _ in cliente.llamadas] == ["PUT", "PUT", "PUT", "PUT"]


def test_reconsultar_aplica_lo_que_meraki_agrega(tmp_path: Path) -> None:
    extra = meraki_lb.Cambio("A", "VPN sitio a sitio", "x", "PUT", "/vpn", {}, antes={"a": 1})
    cliente = ClienteFalso()
    res = _aplicar(cliente, [], tmp_path, reconsultar=lambda: [extra])
    assert res.aplicados == []  # sin cambios iniciales no se reconsulta
    res = _aplicar(
        cliente, meraki_lb.brechas(_foto(), _lb(), ["C"]), tmp_path, reconsultar=lambda: [extra]
    )
    assert res.aplicados[-1] is extra


def test_cliente_reintenta_ante_429() -> None:
    class Resp:
        def __init__(self, code: int) -> None:
            self.status_code, self.headers, self.text, self.content = code, {}, "", b"{}"

        def json(self) -> Any:
            return {"ok": True}

    class Sesion:
        def __init__(self) -> None:
            self.codigos = [429, 200]

        def request(self, *a: Any, **k: Any) -> Resp:
            return Resp(self.codigos.pop(0))

    esperas: list[float] = []
    c = meraki_lb.Cliente("k", sesion=Sesion(), dormir=esperas.append)
    assert c.get("/x") == {"ok": True} and c.solicitudes == 2 and 2 in esperas
