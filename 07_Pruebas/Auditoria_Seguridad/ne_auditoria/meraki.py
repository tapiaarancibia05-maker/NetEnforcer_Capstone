"""Colector Meraki: Dashboard API v1, solo GET.

La API key se lee de una variable de entorno y nunca se guarda ni se imprime.
Se respeta el límite de ~10 solicitudes por segundo y se reintenta ante HTTP 429.
Minimización de datos: de los administradores solo se guarda nombre, rol y 2FA
(no el correo).
"""

from __future__ import annotations

import http.client
import json
import time
import urllib.error
import urllib.request
from typing import Any

BASE = "https://api.meraki.com/api/v1"
PAUSA_S = 0.15


class MerakiLectura:
    """Cliente mínimo de solo lectura. No existe método para escribir."""

    def __init__(self, api_key: str, base: str = BASE) -> None:
        if not api_key or len(api_key.strip()) < 20:
            raise ValueError("API key de Meraki vacía o inválida")
        self._key = api_key.strip()
        self.base = base

    def get(self, ruta: str) -> tuple[bool, Any]:
        """GET con reintento ante 429. Devuelve (ok, datos) o (False, 'HTTP nnn')."""
        url = f"{self.base}{ruta}"
        for intento in range(4):
            req = urllib.request.Request(
                url,
                method="GET",
                headers={
                    "Authorization": f"Bearer {self._key}",
                    "Accept": "application/json",
                    "User-Agent": "NetEnforcer-Auditoria/1.0",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    cuerpo = resp.read().decode("utf-8")
                    time.sleep(PAUSA_S)
                    return True, json.loads(cuerpo) if cuerpo else {}
            except urllib.error.HTTPError as exc:
                if exc.code == 429 and intento < 3:
                    try:
                        espera = float(exc.headers.get("Retry-After", "2"))
                    except (TypeError, ValueError):
                        espera = 2.0
                    time.sleep(min(espera, 30))
                    continue
                return False, f"HTTP {exc.code}"
            except (
                urllib.error.URLError,
                http.client.HTTPException,
                OSError,  # incluye TimeoutError, errores SSL y conexión cortada
                ValueError,  # incluye json.JSONDecodeError
            ) as exc:
                return False, type(exc).__name__
        return False, "HTTP 429"


_CLAVES_SECRETAS = {
    "secret",
    "psk",
    "presharedkey",
    "communitystring",
    "password",
    "authpassword",
    "privpassword",
    "sharedsecret",
    "radiussecret",
}


def sanear(obj: Any) -> Any:
    """Reemplaza por <oculto> cualquier campo secreto (PSK de VPN, comunidad SNMP...)."""
    if isinstance(obj, dict):
        return {
            k: ("<oculto>" if k.lower() in _CLAVES_SECRETAS and v else sanear(v))
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [sanear(x) for x in obj]
    return obj


def _admins_minimizados(admins: list[dict]) -> list[dict]:
    return [
        {
            "nombre": a.get("name"),
            "acceso_org": a.get("orgAccess"),
            "dos_factores": a.get("twoFactorAuthEnabled"),
            "estado": a.get("accountStatus"),
            "ultimo_acceso": a.get("lastActive"),
        }
        for a in admins
    ]


def recolectar(cliente: MerakiLectura, org_nombre: str, red_nombre: str, aviso=print) -> dict:
    """Lee la organización, la red y la configuración de seguridad de los MX."""
    r: dict[str, Any] = {}

    def guardar(clave: str, ruta: str) -> Any:
        ok, d = cliente.get(ruta)
        d = sanear(d)
        r[clave] = {"ok": ok, "datos": d} if ok else {"ok": False, "error": d}
        return d if ok else None

    orgs = guardar("organizaciones", "/organizations") or []
    # Sin respaldo a la primera org: la key también ve la org antigua y se auditaría la equivocada.
    org = next((o for o in orgs if o.get("name") == org_nombre), None)
    if not org:
        visibles = ", ".join(str(o.get("name")) for o in orgs) or "ninguna"
        r["no_verificable"] = f"No se encontró la org '{org_nombre}' (visibles: {visibles})."
        return r
    oid = org["id"]
    r["org"] = {"id": oid, "nombre": org.get("name"), "api_habilitada": org.get("api")}
    aviso(f"  Meraki: organización '{org.get('name')}'")

    admins = guardar("admins", f"/organizations/{oid}/admins")
    if admins is not None:
        r["admins"]["datos"] = _admins_minimizados(admins)
    guardar("login_security", f"/organizations/{oid}/loginSecurity")
    guardar("licencias", f"/organizations/{oid}/licenses/overview")
    guardar("dispositivos", f"/organizations/{oid}/devices?perPage=1000")
    guardar("vpn_terceros", f"/organizations/{oid}/appliance/vpn/thirdPartyVPNPeers")
    guardar("snmp_org", f"/organizations/{oid}/snmp")

    redes = guardar("redes", f"/organizations/{oid}/networks") or []
    red = next((n for n in redes if n.get("name") == red_nombre), None)
    if not red:
        r["red_no_encontrada"] = red_nombre
        return r
    nid = red["id"]
    r["red"] = {"id": nid, "nombre": red.get("name"), "productos": red.get("productTypes")}
    aviso(f"  Meraki: red '{red.get('name')}'")
    rutas = {
        "firmware": f"/networks/{nid}/firmwareUpgrades",
        "vlans": f"/networks/{nid}/appliance/vlans",
        "firewall_l3": f"/networks/{nid}/appliance/firewall/l3FirewallRules",
        "firewall_l7": f"/networks/{nid}/appliance/firewall/l7FirewallRules",
        "firewall_entrada": f"/networks/{nid}/appliance/firewall/inboundFirewallRules",
        "port_forwarding": f"/networks/{nid}/appliance/firewall/portForwardingRules",
        "nat_1a1": f"/networks/{nid}/appliance/firewall/oneToOneNatRules",
        "ids_ips": f"/networks/{nid}/appliance/security/intrusion",
        "malware": f"/networks/{nid}/appliance/security/malware",
        "filtro_contenido": f"/networks/{nid}/appliance/contentFiltering",
        "vpn_sitio": f"/networks/{nid}/appliance/vpn/siteToSiteVpn",
        "warm_spare": f"/networks/{nid}/appliance/warmSpare",
        "syslog": f"/networks/{nid}/syslogServers",
        "snmp_red": f"/networks/{nid}/snmp",
        "alertas": f"/networks/{nid}/alerts/settings",
        "ajustes_red": f"/networks/{nid}/settings",
    }
    for clave, ruta in rutas.items():
        guardar(clave, ruta)
    return r
