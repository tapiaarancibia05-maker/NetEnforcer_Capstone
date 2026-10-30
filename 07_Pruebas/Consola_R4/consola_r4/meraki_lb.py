"""Opción 5 → Meraki: línea base del sitio AFP UNO como estado deseado.

La línea base vive en `07_Pruebas/Linea_Base_Seguridad/meraki/linea_base_meraki.yaml`. La consola
toma una foto (GET), calcula solo las brechas de cada etapa y, con `CONFIRMO`, las aplica con
respaldo, archivo de reversión y vigilancia: si un equipo que estaba en línea se cae, revierte sola.
Si no hay brechas, no escribe nada y se pasa directo a la auditoría.

Meraki no tiene QA (un solo sitio físico): cada escritura cambia el equipo real al instante.
Nunca se tocan los puertos protegidos (enlaces MX ↔ switches y LACP).
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
import yaml
from rich.table import Table

from consola_r4.nucleo import RAIZ, GuardaError, consola

LINEA_BASE = RAIZ / "07_Pruebas" / "Linea_Base_Seguridad" / "meraki" / "linea_base_meraki.yaml"
RESPALDOS = RAIZ / "Local_NoGit" / "R4" / "respaldo_meraki"
API = "https://api.meraki.com/api/v1"

CAMPOS_L3 = ("comment", "policy", "protocol", "srcPort", "srcCidr", "destPort", "destCidr")
CAMPOS_VLAN = (
    "name",
    "subnet",
    "applianceIp",
    "dhcpHandling",
    "dhcpLeaseTime",
    "dnsNameservers",
    "reservedIpRanges",
)
CAMPOS_PUERTO_MX = ("enabled", "type", "vlan", "allowedVlans", "dropUntaggedTraffic")
CAMPOS_PUERTO_MS = ("name", "enabled", "type", "vlan", "voiceVlan", "allowedVlans", "stpGuard")


class Cliente:
    """Cliente mínimo de la Dashboard API: ≤ 4 solicitudes/s y reintento ante HTTP 429.

    El límite de la org (10/s) lo comparten el pipeline, el NOC y la consola: se deja margen.
    """

    def __init__(
        self,
        key: str,
        sesion: Any | None = None,
        rps: float = 4.0,
        dormir: Callable[[float], None] = time.sleep,
    ) -> None:
        self._s = sesion or requests.Session()
        self._cab = {
            "X-Cisco-Meraki-API-Key": key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self._pausa = 1.0 / rps if rps > 0 else 0.0
        self._dormir = dormir
        self.solicitudes = 0

    def _llamar(self, metodo: str, ruta: str, cuerpo: Any = None) -> Any:
        for intento in range(7):
            self._dormir(self._pausa)
            self.solicitudes += 1
            r = self._s.request(metodo, API + ruta, headers=self._cab, json=cuerpo, timeout=30)
            if r.status_code == 429:
                espera = max(int(r.headers.get("Retry-After", 0) or 0), 2 * (intento + 1))
                self._dormir(espera)
                continue
            if r.status_code >= 400:
                raise RuntimeError(
                    f"Meraki HTTP {r.status_code} en {metodo} {ruta}: {r.text[:200]}"
                )
            return r.json() if r.content else None
        raise RuntimeError("límite de solicitudes de Meraki (429) persistente")

    def get(self, ruta: str) -> Any:
        return self._llamar("GET", ruta)

    def put(self, ruta: str, cuerpo: Any) -> Any:
        return self._llamar("PUT", ruta, cuerpo)

    def post(self, ruta: str, cuerpo: Any) -> Any:
        return self._llamar("POST", ruta, cuerpo)

    def delete(self, ruta: str) -> Any:
        return self._llamar("DELETE", ruta)


@dataclass
class Cambio:
    """Una brecha a corregir: qué se escribe y cómo se deshace."""

    etapa: str
    recurso: str
    detalle: str
    metodo: str  # PUT o POST
    ruta: str
    cuerpo: Any
    antes: Any = None  # cuerpo para revertir (PUT) · None en un POST (se revierte con DELETE)
    ruta_reversion: str = ""

    def reversion(self) -> dict[str, Any]:
        if self.metodo == "POST":
            return {"metodo": "DELETE", "ruta": self.ruta_reversion, "cuerpo": None}
        return {"metodo": "PUT", "ruta": self.ruta, "cuerpo": self.antes}


@dataclass
class Resultado:
    """Lo que pasó al aplicar una etapa."""

    aplicados: list[Cambio] = field(default_factory=list)
    error: str = ""
    caidos: list[str] = field(default_factory=list)
    revertido: bool = False


def expandir(rango: str) -> list[str]:
    """'2-3,5' → ['2', '3', '5'] (números de puerto como texto, igual que la API de switches)."""
    puertos: list[str] = []
    for parte in str(rango).split(","):
        parte = parte.strip()
        if "-" in parte:
            ini, fin = (int(x) for x in parte.split("-"))
            puertos.extend(str(n) for n in range(ini, fin + 1))
        elif parte:
            puertos.append(str(int(parte)))
    return puertos


def cargar(ruta: Path = LINEA_BASE) -> dict[str, Any]:
    """Lee la línea base y verifica que ningún perfil toque un puerto protegido."""
    lb = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    prot_ms = {str(p) for p in lb["protegidos"]["switches"]}
    prot_mx = {str(p) for p in lb["protegidos"]["mx"]}
    for perfil in lb["etapas"].get("B", {}).get("perfiles", []):
        choque = prot_ms & set(expandir(perfil["puertos"]))
        if choque:
            raise GuardaError(
                f"El perfil {perfil['name']} toca puertos protegidos: {sorted(choque)}"
            )
    for grupo in lb["etapas"].get("A", {}).get("mx_puertos", []):
        choque = prot_mx & set(expandir(grupo["numeros"]))
        if choque:
            raise GuardaError(f"La línea base apaga puertos protegidos del MX: {sorted(choque)}")
    return lb


def foto(cliente: Cliente, red: str, org: str) -> dict[str, Any]:
    """Estado actual (solo GET) de todo lo que la línea base declara."""
    n = f"/networks/{red}"
    equipos = [d for d in cliente.get(f"/organizations/{org}/devices") if d.get("networkId") == red]
    puertos_ms = {
        d["serial"]: cliente.get(f"/devices/{d['serial']}/switch/ports")
        for d in equipos
        if str(d.get("model", "")).startswith("MS")
    }
    return {
        "equipos": equipos,
        "vlans": cliente.get(f"{n}/appliance/vlans"),
        "vpn": cliente.get(f"{n}/appliance/vpn/siteToSiteVpn"),
        "l3": cliente.get(f"{n}/appliance/firewall/l3FirewallRules"),
        "l7": cliente.get(f"{n}/appliance/firewall/l7FirewallRules"),
        "alertas": cliente.get(f"{n}/alerts/settings"),
        "mx_puertos": cliente.get(f"{n}/appliance/ports"),
        "ms_puertos": puertos_ms,
        "dhcp_guard": cliente.get(f"{n}/switch/dhcpServerPolicy"),
        "storm": cliente.get(f"{n}/switch/stormControl"),
        "warm_spare": cliente.get(f"{n}/appliance/warmSpare"),
    }


def _mac_virtual_mx(f: dict[str, Any]) -> str | None:
    """MAC virtual con que responde el MX primario cuando hay respaldo en caliente.

    Meraki usa el prefijo ``cc:03:d9`` con los tres últimos octetos del primario
    (verificado el 30/10 en los eventos ``dhcp_blocked`` del sitio).
    """
    ws = f.get("warm_spare") or {}
    if not ws.get("enabled"):
        return None
    primario = next((d for d in f["equipos"] if d.get("serial") == ws.get("primarySerial")), None)
    if not primario or not primario.get("mac"):
        return None
    return "cc:03:d9:" + str(primario["mac"]).lower()[-8:]


def _sub(d: dict[str, Any], campos: tuple[str, ...] | list[str]) -> dict[str, Any]:
    return {k: d.get(k) for k in campos if k in d}


def _norm(valor: Any) -> Any:
    """Compara sin distinguir mayúsculas ni espacios (la API devuelve 'Any' o 'any')."""
    if isinstance(valor, str):
        return valor.replace(" ", "").lower()
    if isinstance(valor, list):
        return [_norm(v) for v in valor]
    if isinstance(valor, dict):
        return {k: _norm(v) for k, v in valor.items()}
    return valor


def _difiere(actual: dict[str, Any], deseado: dict[str, Any]) -> list[str]:
    return [k for k, v in deseado.items() if _norm(actual.get(k)) != _norm(v)]


def _brechas_vlans(f: dict[str, Any], a: dict[str, Any], red: str) -> list[Cambio]:
    actuales = {int(v["id"]): v for v in f["vlans"]}
    cambios = []
    for v in a.get("vlans", []):
        ruta = f"/networks/{red}/appliance/vlans"
        if v["id"] not in actuales:
            cambios.append(
                Cambio(
                    "A",
                    f"VLAN {v['id']}",
                    f"crear {v['name']} {v['subnet']}",
                    "POST",
                    ruta,
                    _sub(v, ("id", "name", "subnet", "applianceIp")),
                    ruta_reversion=f"{ruta}/{v['id']}",
                )
            )
            # La API crea la VLAN con lo básico; el DHCP y las reservas van en un PUT aparte.
            extra = _sub(v, CAMPOS_VLAN[3:])
            if extra:
                cambios.append(
                    Cambio(
                        "A",
                        f"VLAN {v['id']}",
                        "DHCP y reservas",
                        "PUT",
                        f"{ruta}/{v['id']}",
                        extra,
                        antes={},
                    )
                )
            continue
        deseado = _sub(v, CAMPOS_VLAN)
        malos = _difiere(actuales[v["id"]], deseado)
        if malos:
            cambios.append(
                Cambio(
                    "A",
                    f"VLAN {v['id']}",
                    "ajustar " + ", ".join(malos),
                    "PUT",
                    f"{ruta}/{v['id']}",
                    {k: deseado[k] for k in malos},
                    antes=_sub(actuales[v["id"]], malos),
                )
            )
    return cambios


def _brecha_vpn(f: dict[str, Any], a: dict[str, Any], red: str) -> list[Cambio]:
    fuera = set(a.get("vpn_fuera", []))
    vpn = f["vpn"] or {}
    subredes = vpn.get("subnets") or []
    malas = [s["localSubnet"] for s in subredes if s["localSubnet"] in fuera and s.get("useVpn")]
    if not malas:
        return []
    nuevas = [
        {
            "localSubnet": s["localSubnet"],
            "useVpn": s.get("useVpn") and s["localSubnet"] not in fuera,
        }
        for s in subredes
    ]
    return [
        Cambio(
            "A",
            "VPN sitio a sitio",
            "sacar de la VPN: " + ", ".join(malas),
            "PUT",
            f"/networks/{red}/appliance/vpn/siteToSiteVpn",
            {"mode": vpn.get("mode"), "subnets": nuevas},
            antes={
                "mode": vpn.get("mode"),
                "subnets": [_sub(s, ("localSubnet", "useVpn")) for s in subredes],
            },
        )
    ]


def _regla_l3(r: dict[str, Any]) -> dict[str, Any]:
    return {"srcPort": "Any", "syslogEnabled": False, **_sub(r, CAMPOS_L3)}


def _brecha_l3(f: dict[str, Any], a: dict[str, Any], red: str) -> list[Cambio]:
    if "l3" not in a:
        return []
    actuales = [r for r in f["l3"].get("rules", []) if r.get("comment") != "Default rule"]
    deseadas = [_regla_l3(r) for r in a["l3"]]
    if [_norm(_sub(r, CAMPOS_L3)) for r in actuales] == [
        _norm(_sub(r, CAMPOS_L3)) for r in deseadas
    ]:
        return []
    return [
        Cambio(
            "A",
            "Firewall L3",
            f"{len(actuales)} → {len(deseadas)} reglas (segmentación por VLAN)",
            "PUT",
            f"/networks/{red}/appliance/firewall/l3FirewallRules",
            {"rules": deseadas},
            antes={"rules": [{**_sub(r, CAMPOS_L3), "syslogEnabled": False} for r in actuales]},
        )
    ]


def _brecha_l7(f: dict[str, Any], a: dict[str, Any], red: str) -> list[Cambio]:
    reglas = (f["l7"] or {}).get("rules", [])
    bloqueadas = {
        (r.get("value") or {}).get("id")
        for r in reglas
        if r.get("type") == "applicationCategory" and r.get("policy") == "deny"
    }
    faltan = [c for c in a.get("l7_bloquear", []) if c not in bloqueadas]
    if not faltan:
        return []
    limpias = [
        {
            "policy": r["policy"],
            "type": r["type"],
            "value": {"id": r["value"]["id"]} if isinstance(r["value"], dict) else r["value"],
        }
        for r in reglas
    ]
    nuevas = [{"policy": "deny", "type": "applicationCategory", "value": {"id": c}} for c in faltan]
    return [
        Cambio(
            "A",
            "Firewall L7",
            f"bloquear {len(faltan)} categorías",
            "PUT",
            f"/networks/{red}/appliance/firewall/l7FirewallRules",
            {"rules": limpias + nuevas},
            antes={"rules": limpias},
        )
    ]


def _brecha_alertas(f: dict[str, Any], a: dict[str, Any], red: str) -> list[Cambio]:
    actuales = {x["type"]: x for x in (f["alertas"] or {}).get("alerts", [])}
    cuerpo, antes = [], []
    for al in a.get("alertas", []):
        act = actuales.get(al["type"], {})
        filtros = al.get("filters") or {}
        if act.get("enabled") and all(
            (act.get("filters") or {}).get(k) == v for k, v in filtros.items()
        ):
            continue
        cuerpo.append(
            {"type": al["type"], "enabled": True, **({"filters": filtros} if filtros else {})}
        )
        antes.append(
            {
                "type": al["type"],
                "enabled": bool(act.get("enabled")),
                **({"filters": act["filters"]} if act.get("filters") else {}),
            }
        )
    if not cuerpo:
        return []
    return [
        Cambio(
            "A",
            "Alertas",
            "activar " + ", ".join(x["type"] for x in cuerpo),
            "PUT",
            f"/networks/{red}/alerts/settings",
            {"alerts": cuerpo},
            antes={"alerts": antes},
        )
    ]


def _brechas_mx_puertos(f: dict[str, Any], a: dict[str, Any], red: str) -> list[Cambio]:
    actuales = {str(p["number"]): p for p in f["mx_puertos"]}
    cambios = []
    for grupo in a.get("mx_puertos", []):
        deseado = {k: v for k, v in grupo.items() if k != "numeros"}
        for num in expandir(grupo["numeros"]):
            if num not in actuales:
                continue
            malos = _difiere(actuales[num], deseado)
            if malos:
                cambios.append(
                    Cambio(
                        "A",
                        f"MX puerto {num}",
                        "ajustar " + ", ".join(malos),
                        "PUT",
                        f"/networks/{red}/appliance/ports/{num}",
                        {k: deseado[k] for k in malos},
                        antes=_sub(actuales[num], CAMPOS_PUERTO_MX),
                    )
                )
    return cambios


def _brechas_switch(f: dict[str, Any], b: dict[str, Any], nombres: dict[str, str]) -> list[Cambio]:
    cambios = []
    for serial, puertos in f["ms_puertos"].items():
        actuales = {str(p["portId"]): p for p in puertos}
        for perfil in b.get("perfiles", []):
            deseado = {k: v for k, v in perfil.items() if k != "puertos"}
            for pid in expandir(perfil["puertos"]):
                if pid not in actuales:
                    continue
                malos = _difiere(actuales[pid], deseado)
                if malos:
                    cambios.append(
                        Cambio(
                            "B",
                            f"{nombres.get(serial, serial)} puerto {pid}",
                            f"perfil {perfil['name']} ({', '.join(malos)})",
                            "PUT",
                            f"/devices/{serial}/switch/ports/{pid}",
                            {k: deseado[k] for k in malos},
                            antes=_sub(actuales[pid], CAMPOS_PUERTO_MS),
                        )
                    )
    return cambios


def _brechas_l2(f: dict[str, Any], c: dict[str, Any], red: str) -> list[Cambio]:
    cambios = []
    guard = c.get("dhcp_guard")
    if guard:
        actual = f["dhcp_guard"] or {}
        macs = sorted(
            str(d["mac"]).lower()
            for d in f["equipos"]
            if str(d.get("model", "")).startswith("MX") and d.get("mac")
        )
        if guard["defaultPolicy"] == "block" and not macs:
            raise GuardaError("DHCP guard en bloqueo sin las MAC de los MX: se cortaría el DHCP.")
        virtual = _mac_virtual_mx(f)
        if virtual:
            macs = sorted({*macs, virtual})
        permitidos = {str(m).lower() for m in actual.get("allowedServers") or []}
        correo = bool(((actual.get("alerts") or {}).get("email") or {}).get("enabled"))
        if (
            actual.get("defaultPolicy") != guard["defaultPolicy"]
            or not set(macs) <= permitidos
            or correo != guard.get("alertas_correo", False)
        ):
            cambios.append(
                Cambio(
                    "C",
                    "DHCP guard",
                    f"{guard['defaultPolicy']}; permitidas: {len(macs)} MAC de los MX",
                    "PUT",
                    f"/networks/{red}/switch/dhcpServerPolicy",
                    {
                        "defaultPolicy": guard["defaultPolicy"],
                        "allowedServers": macs,
                        "alerts": {"email": {"enabled": guard.get("alertas_correo", False)}},
                    },
                    antes=_sub(
                        actual, ("defaultPolicy", "allowedServers", "blockedServers", "alerts")
                    ),
                )
            )
    storm = c.get("storm_control")
    if storm and _difiere(f["storm"] or {}, storm):
        cambios.append(
            Cambio(
                "C",
                "Control de tormentas",
                ", ".join(f"{k}={v}" for k, v in storm.items()),
                "PUT",
                f"/networks/{red}/switch/stormControl",
                storm,
                antes=_sub(f["storm"] or {}, list(storm)),
            )
        )
    return cambios


def brechas(f: dict[str, Any], lb: dict[str, Any], etapas: list[str] | None = None) -> list[Cambio]:
    """Lo que falta para cumplir la línea base, por etapa y en orden de aplicación."""
    red = lb["red_id"]
    et = lb["etapas"]
    nombres = {d["serial"]: d.get("name") or d["serial"] for d in f["equipos"]}
    todas: list[Cambio] = []
    if "A" in et:
        a = et["A"]
        todas += _brechas_vlans(f, a, red) + _brecha_vpn(f, a, red) + _brecha_l3(f, a, red)
        todas += _brecha_l7(f, a, red) + _brecha_alertas(f, a, red) + _brechas_mx_puertos(f, a, red)
    if "B" in et:
        todas += _brechas_switch(f, et["B"], nombres)
    if "C" in et:
        todas += _brechas_l2(f, et["C"], red)
    return [c for c in todas if etapas is None or c.etapa in etapas]


def estados(cliente: Cliente, org: str) -> dict[str, str]:
    return {d["name"]: d["status"] for d in cliente.get(f"/organizations/{org}/devices/statuses")}


def guardar(carpeta: Path, nombre: str, datos: Any) -> Path:
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / nombre
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
    return ruta


def revertir_cambios(cliente: Cliente, ops: list[dict[str, Any]]) -> list[str]:
    """Deshace en orden inverso. Devuelve los errores (vacío = todo revertido)."""
    errores = []
    for op in reversed(ops):
        try:
            if op["metodo"] == "DELETE":
                cliente.delete(op["ruta"])
            else:
                cliente.put(op["ruta"], op["cuerpo"])
        except RuntimeError as exc:
            errores.append(str(exc))
    return errores


def aplicar(
    cliente: Cliente,
    cambios: list[Cambio],
    carpeta: Path,
    org: str,
    rondas: int = 8,
    espera: float = 30,
    dormir: Callable[[float], None] = time.sleep,
    reconsultar: Callable[[], list[Cambio]] | None = None,
    avance: Callable[[int, int, dict[str, str], float], None] | None = None,
) -> Resultado:
    """Aplica los cambios con reversión registrada antes de cada escritura y vigilancia final.

    `reconsultar` se llama una vez al terminar la lista: devuelve lo que la propia escritura dejó
    fuera de la línea base (p. ej., Meraki agrega las VLAN nuevas a la VPN) y se aplica también.
    Si una escritura falla o un equipo que estaba en línea se cae, revierte todo lo aplicado.
    `avance(ronda, rondas, estados, espera)` informa la vigilancia (ronda 0 = antes de empezar).
    """
    res = Resultado()
    ops: list[dict[str, Any]] = []
    inicial = estados(cliente, org)
    guardar(carpeta, "plan.json", [asdict(c) for c in cambios])
    pendientes = list(cambios)
    while pendientes:
        c = pendientes.pop(0)
        # El PUT complementario de una VLAN recién creada se deshace con el DELETE de la VLAN.
        if not (c.metodo == "PUT" and c.antes == {}):
            ops.append(c.reversion())
            guardar(carpeta, "reversion.json", ops)
        try:
            if c.metodo == "POST":
                cliente.post(c.ruta, c.cuerpo)
            else:
                cliente.put(c.ruta, c.cuerpo)
        except RuntimeError as exc:
            # La escritura fallida no se aplicó: no hay nada que deshacer de ella.
            if ops and ops[-1] == c.reversion():
                ops.pop()
                guardar(carpeta, "reversion.json", ops)
            res.error = f"{c.recurso}: {exc}"
            break
        res.aplicados.append(c)
        consola.print(f"  [green]✓[/] {c.recurso}: {c.detalle}")
        if not pendientes and reconsultar is not None:
            pendientes = reconsultar()
            reconsultar = None
    if not res.error:
        if avance:
            avance(0, rondas, inicial, espera)
        for ronda in range(1, rondas + 1):
            dormir(espera)
            ahora = estados(cliente, org)
            res.caidos = [
                n for n, s in ahora.items() if s != "online" and inicial.get(n) == "online"
            ]
            consola.print(
                f"  Vigilancia {ronda}/{rondas}: "
                f"{sum(s == 'online' for s in ahora.values())}/{len(ahora)} en línea"
            )
            if avance:
                avance(ronda, rondas, ahora, espera)
            if res.caidos:
                break
    if res.error or res.caidos:
        errores = revertir_cambios(cliente, ops)
        res.revertido = not errores
        guardar(carpeta, "reversion_resultado.json", {"errores": errores})
    return res


def ultima_reversion(base: Path = RESPALDOS) -> Path | None:
    archivos = sorted(base.glob("*_lb_*/reversion.json")) if base.exists() else []
    return archivos[-1] if archivos else None


def mostrar_plan(cambios: list[Cambio], titulos: dict[str, str]) -> None:
    t = Table(title="Brechas contra la línea base Meraki")
    t.add_column("Etapa")
    t.add_column("Recurso")
    t.add_column("Cambio")
    for c in cambios:
        t.add_row(f"{c.etapa} · {titulos.get(c.etapa, '')}", c.recurso, c.detalle)
    consola.print(t)


def carpeta_nueva(etapa: str, base: Path = RESPALDOS, ahora: datetime | None = None) -> Path:
    return base / f"{(ahora or datetime.now()):%Y-%m-%d_%H%M%S}_lb_{etapa}"
