"""Estado vivo de la topología de laboratorio para el dashboard."""

from __future__ import annotations

import ipaddress
import json
import logging
import os
import re
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from netenforcer.config.settings import Settings, get_settings
from netenforcer.dashboard.service import _meraki_status_by_serial, list_devices
from netenforcer.extractor.meraki import parse_link_layer_edges, parse_switch_port_edges

logger = logging.getLogger(__name__)

_CLAB_PREFIX = "clab-netenforcer-dev"

# Topología que containerlab escribe en cada deploy: nodos y enlaces reales del lab.
# Los equipos que no están en el modelo fijo se agregan solos (p. ej. isp1/isp2 del BGP de borde).
_CLAB_TOPOLOGY_DATA = Path(
    os.environ.get(
        "NE_CLAB_TOPOLOGY_DATA",
        f"/opt/netenforcer/lab/{_CLAB_PREFIX}/topology-data.json",
    )
)

# Nodos dibujados en topologia.html (id → metadatos fijos).
_TOPOLOGY_NODES: list[dict[str, Any]] = [
    {
        "id": "sw1",
        "kind": "switch",
        "label": "sw1",
        "role": "Switch L3",
        "mgmt": "172.20.20.25",
        "zone": "core",
    },
    {
        "id": "r1",
        "kind": "router",
        "label": "r1",
        "role": "Router OSPF",
        "mgmt": "172.20.20.21",
        "zone": "core",
    },
    {
        "id": "r2",
        "kind": "router",
        "label": "r2",
        "role": "Router OSPF",
        "mgmt": "172.20.20.22",
        "zone": "core",
    },
    {
        "id": "r3",
        "kind": "router",
        "label": "r3",
        "role": "Router OSPF",
        "mgmt": "172.20.20.23",
        "zone": "core",
    },
    {
        "id": "r4",
        "kind": "router",
        "label": "r4",
        "role": "Router OSPF",
        "mgmt": "172.20.20.24",
        "zone": "core",
    },
    {
        "id": "host1",
        "kind": "host",
        "label": "host1",
        "role": "LAN 10.1.13.10",
        "mgmt": "172.20.20.31",
        "zone": "hosts",
    },
    {
        "id": "host2",
        "kind": "host",
        "label": "host2",
        "role": "LAN 10.1.23.10",
        "mgmt": "172.20.20.32",
        "zone": "hosts",
    },
    {
        "id": "fw1",
        "kind": "firewall",
        "label": "fw1",
        "role": "Firewall AAA",
        "mgmt": "172.20.20.50",
        "zone": "aaa",
    },
    {
        "id": "radius",
        "kind": "service",
        "label": "radius",
        "role": "FreeRADIUS",
        "mgmt": "172.20.20.40",
        "zone": "aaa",
    },
    {
        "id": "syslog",
        "kind": "service",
        "label": "syslog",
        "role": "Syslog",
        "mgmt": "172.20.20.41",
        "zone": "aaa",
    },
    {
        "id": "host-aaa",
        "kind": "host",
        "label": "host-aaa",
        "role": "LAN 10.2.10.10",
        "mgmt": "172.20.20.33",
        "zone": "aaa",
    },
    {
        "id": "db-sot",
        "kind": "server",
        "label": "db-sot",
        "role": "Postgres historial SoT",
        "mgmt": "172.20.20.42",
        "zone": "aaa",
    },
    {
        "id": "meraki",
        "kind": "meraki",
        "label": "Meraki MX",
        "role": "VPN hub Duoc",
        "mgmt": "192.168.128.1",
        "zone": "wan",
    },
]

# Enlaces lógicos (data-plane / AAA / VPN). Interfaces y subredes según
# 05_Laboratorio/dev/lab.clab.yml y la SoT FRR (04_Source_of_Truth/frr/).
_TOPOLOGY_LINKS: list[dict[str, str]] = [
    {
        "id": "host1-r1",
        "a": "host1",
        "b": "r1",
        "kind": "access",
        "aIf": "eth1",
        "bIf": "eth2",
        "subnet": "10.1.13.0/24",
    },
    {
        "id": "host2-r2",
        "a": "host2",
        "b": "r2",
        "kind": "access",
        "aIf": "eth1",
        "bIf": "eth2",
        "subnet": "10.1.23.0/24",
    },
    {
        "id": "r1-r2",
        "a": "r1",
        "b": "r2",
        "kind": "ospf",
        "aIf": "eth1",
        "bIf": "eth1",
        "subnet": "10.1.12.0/24",
    },
    {
        "id": "r1-r3",
        "a": "r1",
        "b": "r3",
        "kind": "ospf",
        "aIf": "eth3",
        "bIf": "eth1",
        "subnet": "10.1.14.0/24",
    },
    {
        "id": "r2-r4",
        "a": "r2",
        "b": "r4",
        "kind": "ospf",
        "aIf": "eth3",
        "bIf": "eth1",
        "subnet": "10.1.24.0/24",
    },
    {
        "id": "r3-r4",
        "a": "r3",
        "b": "r4",
        "kind": "ospf",
        "aIf": "eth2",
        "bIf": "eth2",
        "subnet": "10.1.34.0/24",
    },
    {
        "id": "r3-sw1",
        "a": "r3",
        "b": "sw1",
        "kind": "ospf",
        "aIf": "eth3",
        "bIf": "eth1",
        "subnet": "10.1.35.0/24",
    },
    {
        "id": "r4-sw1",
        "a": "r4",
        "b": "sw1",
        "kind": "ospf",
        "aIf": "eth3",
        "bIf": "eth2",
        "subnet": "10.1.45.0/24",
    },
    {
        "id": "aaa-fw1",
        "a": "host-aaa",
        "b": "fw1",
        "kind": "aaa",
        "aIf": "eth1",
        "bIf": "eth1",
        "subnet": "10.2.10.0/24",
    },
    {
        "id": "fw1-r1",
        "a": "fw1",
        "b": "r1",
        "kind": "aaa",
        "aIf": "eth2",
        "bIf": "eth4",
        "subnet": "10.2.20.0/24",
    },
    {
        "id": "fw1-radius",
        "a": "fw1",
        "b": "radius",
        "kind": "aaa",
        "aIf": "eth3",
        "bIf": "eth1",
        "subnet": "",
    },
    {
        "id": "fw1-syslog",
        "a": "fw1",
        "b": "syslog",
        "kind": "aaa",
        "aIf": "eth4",
        "bIf": "eth1",
        "subnet": "",
    },
    {
        "id": "fw1-db-sot",
        "a": "fw1",
        "b": "db-sot",
        "kind": "aaa",
        "aIf": "eth5",
        "bIf": "eth1",
        "subnet": "10.2.50.0/24",
    },
    {
        "id": "meraki-lab",
        "a": "meraki",
        "b": "r1",
        "kind": "vpn",
        "aIf": "",
        "bIf": "",
        "subnet": "IPsec IKEv2",
    },
]

# Routers FRR a los que se les consulta la tabla de vecinos OSPF.
_OSPF_ROUTERS: tuple[str, ...] = ("r1", "r2", "r3", "r4", "sw1")

# Fila de `show ip ospf neighbor` (FRR):
# 2.2.2.2  1 Full/-  1h02m03s  35.123s 10.1.12.2  eth1:10.1.12.1  0 0 0
_OSPF_NEIGHBOR_RE = re.compile(
    r"^(?P<rid>\d+\.\d+\.\d+\.\d+)\s+\d+\s+(?P<state>\S+)\s+.*?"
    r"(?P<addr>\d+\.\d+\.\d+\.\d+)\s+(?P<iface>[\w.-]+):\d+\.\d+\.\d+\.\d+",
    re.MULTILINE,
)

# Caché corta del snapshot: varias pestañas refrescando cada 8 s no deben
# multiplicar los docker exec en la EC2.
_CACHE: dict[str, Any] = {"at": 0.0, "data": None}


def _run(cmd: list[str], timeout: int = 8) -> tuple[int, str]:
    """Ejecuta un comando local y devuelve (código, stdout+stderr)."""
    try:
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        logger.debug("comando falló: %s (%s)", cmd, exc)
        return 1, str(exc)
    out = (completed.stdout or "") + (completed.stderr or "")
    return completed.returncode, out


def _docker_running(container: str) -> bool | None:
    """True/False si el contenedor existe; None si docker no está disponible."""
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return None
    code, out = _run(
        [docker_bin, "inspect", "-f", "{{.State.Running}}", container],
        timeout=5,
    )
    if code != 0:
        return False
    return out.strip().lower() == "true"


def parse_ospf_neighbors(output: str) -> list[dict[str, str]]:
    """Parsea la salida de texto de `show ip ospf neighbor` de FRR.

    Args:
        output: Salida cruda de vtysh.

    Returns:
        Lista de vecinos con routerId, state (p. ej. ``Full/-``), address e iface.
    """
    return [
        {
            "routerId": m.group("rid"),
            "state": m.group("state"),
            "address": m.group("addr"),
            "iface": m.group("iface"),
        }
        for m in _OSPF_NEIGHBOR_RE.finditer(output)
    ]


def _ospf_neighbors(router: str) -> list[dict[str, str]] | None:
    """Vecinos OSPF de un router FRR; None si no se pudo consultar."""
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return None
    code, out = _run(
        [docker_bin, "exec", f"{_CLAB_PREFIX}-{router}", "vtysh", "-c", "show ip ospf neighbor"],
        timeout=10,
    )
    if code != 0:
        return None
    return parse_ospf_neighbors(out)


def parse_bgp_neighbors(output: str) -> dict[str, str]:
    """Parsea `show bgp neighbors json` de FRR: hostname del vecino → estado BGP.

    Args:
        output: Salida JSON de vtysh.

    Returns:
        Mapa hostname (capacidad Hostname de BGP) → ``bgpState`` (p. ej. ``Established``).
    """
    try:
        data = json.loads(output)
    except ValueError:
        return {}
    if not isinstance(data, dict):
        return {}
    return {
        str(peer["hostname"]): str(peer.get("bgpState", ""))
        for peer in data.values()
        if isinstance(peer, dict) and peer.get("hostname")
    }


def _bgp_neighbors(router: str) -> dict[str, str] | None:
    """Vecinos BGP de un router FRR por hostname; None si no se pudo consultar."""
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return None
    code, out = _run(
        [docker_bin, "exec", f"{_CLAB_PREFIX}-{router}", "vtysh", "-c", "show bgp neighbors json"],
        timeout=10,
    )
    if code != 0:
        return None
    return parse_bgp_neighbors(out)


_IP_ADDR_RE = re.compile(
    r"^\d+:\s+(?P<iface>[^\s@]+)\s+inet\s+(?P<cidr>\d+\.\d+\.\d+\.\d+/\d+)", re.M
)

# Subredes por interfaz de los equipos descubiertos: cambian poco, se reutilizan 60 s.
_SUBNET_CACHE: dict[str, tuple[float, dict[str, str]]] = {}


def parse_ip_addr_subnets(output: str) -> dict[str, str]:
    """Parsea `ip -4 -o addr show`: interfaz → subred (la primera de cada interfaz).

    Args:
        output: Salida cruda dentro del contenedor.

    Returns:
        Mapa ``ethX`` → subred en notación CIDR (p. ej. ``10.3.1.0/30``).
    """
    result: dict[str, str] = {}
    for m in _IP_ADDR_RE.finditer(output):
        iface = m.group("iface")
        if iface not in result:
            result[iface] = str(ipaddress.ip_interface(m.group("cidr")).network)
    return result


def _iface_subnets(node_id: str) -> dict[str, str]:
    """Subredes por interfaz de un contenedor del lab ({} si no se pudo leer)."""
    cached = _SUBNET_CACHE.get(node_id)
    if cached and time.monotonic() - cached[0] < 60:
        return cached[1]
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return {}
    code, out = _run(
        [docker_bin, "exec", f"{_CLAB_PREFIX}-{node_id}", "ip", "-4", "-o", "addr", "show"],
        timeout=6,
    )
    subnets = parse_ip_addr_subnets(out) if code == 0 else {}
    _SUBNET_CACHE[node_id] = (time.monotonic(), subnets)
    return subnets


def _ospf_summary() -> dict[str, Any]:
    """Vecinos Full en r1 (indicador de convergencia del core)."""
    neighbors = _ospf_neighbors("r1")
    if neighbors is None:
        return {"available": False, "fullNeighbors": 0, "raw": ""}
    full = sum(1 for n in neighbors if n["state"].startswith("Full"))
    return {"available": True, "fullNeighbors": full, "expected": 2, "raw": ""}


def _is_full_on(neighbors: list[dict[str, str]] | None, iface: str) -> bool | None:
    """True si hay vecino Full en esa interfaz; None si no hay datos del router."""
    if neighbors is None:
        return None
    return any(n["iface"] == iface and n["state"].startswith("Full") for n in neighbors)


def _vpn_summary() -> dict[str, Any]:
    """Estado del túnel IPsec Meraki en el host EC2."""
    code, out = _run(["ipsec", "status"], timeout=6)
    if code != 0:
        code2, out2 = _run(["swanctl", "--list-sas"], timeout=6)
        if code2 != 0:
            return {"available": False, "established": False, "detail": "sin strongSwan"}
        out = out2
    established = "ESTABLISHED" in out or "INSTALLED" in out
    has_vlan30 = "192.168.30.0/24" in out
    return {
        "available": True,
        "established": established,
        "includesVlan30": has_vlan30,
        "detail": "ESTABLISHED" if established else "DOWN",
    }


def _dataplane_ping_ok() -> bool | None:
    """Ping host1 → host2 vía OSPF (prueba de funcionalidad end-to-end)."""
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return None
    code, _ = _run(
        [
            docker_bin,
            "exec",
            f"{_CLAB_PREFIX}-host1",
            "ping",
            "-c",
            "1",
            "-W",
            "2",
            "10.1.23.10",
        ],
        timeout=8,
    )
    return code == 0


def parse_ip_br_link(output: str) -> dict[str, bool]:
    """Parsea `ip -br link`: nombre de iface → True si está UP.

    Args:
        output: Salida cruda de ``ip -br link`` dentro del contenedor.

    Returns:
        Mapa ``ethX`` → oper UP (sin el sufijo ``@ifN`` de veth).
    """
    result: dict[str, bool] = {}
    for line in output.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        name = parts[0].split("@", 1)[0]
        result[name] = parts[1].upper() == "UP"
    return result


_IP_LINK_RE = re.compile(
    r"^\d+:\s+(?P<name>[^:@\s]+)(?:@[^:]*)?:\s+<(?P<flags>[^>]*)>(?P<rest>.*)$",
    re.MULTILINE,
)


def parse_ip_link(output: str) -> dict[str, bool]:
    """Parsea `ip link` / `ip -o link` (BusyBox y iproute2).

    Prefiere el campo ``state UP|DOWN``; si no viene, exige flag ``UP`` sin
    ``NO-CARRIER`` (enlace admin-up pero sin peer cuenta como down).

    Args:
        output: Salida cruda de ``ip link`` o ``ip -o link``.

    Returns:
        Mapa iface → True si la interfaz está operativa.
    """
    result: dict[str, bool] = {}
    for m in _IP_LINK_RE.finditer(output):
        name = m.group("name")
        state_m = re.search(r"\bstate\s+(\w+)", m.group("rest"), re.IGNORECASE)
        if state_m:
            result[name] = state_m.group(1).upper() == "UP"
            continue
        flags = set(m.group("flags").split(","))
        result[name] = "UP" in flags and "NO-CARRIER" not in flags
    return result


def _container_ifaces(node_id: str) -> dict[str, bool] | None:
    """Estado UP/DOWN de las ifaces del contenedor; None si no se pudo leer.

    Intenta ``ip -br`` (iproute2 en FRR) y cae a ``ip -o link`` / ``ip link``
    para BusyBox (hosts, fw1), que no soporta ``-br``. Si el contenedor no trae
    ``ip`` (p. ej. radius), lee el netns desde el host con ``nsenter`` (Msg 63 /
    EC2-15).
    """
    if node_id == "meraki" or node_id.startswith("meraki-"):
        return None
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return None
    container = f"{_CLAB_PREFIX}-{node_id}"
    code, out = _run([docker_bin, "exec", container, "ip", "-br", "link"], timeout=6)
    if code == 0 and out.strip():
        parsed = parse_ip_br_link(out)
        if parsed:
            return parsed
    for args in (("ip", "-o", "link"), ("ip", "link")):
        code, out = _run([docker_bin, "exec", container, *args], timeout=6)
        if code == 0 and out.strip():
            parsed = parse_ip_link(out)
            if parsed:
                return parsed
    # Contenedores sin binario ``ip``: netns del host (nsenter).
    code, pid_out = _run(
        [docker_bin, "inspect", "-f", "{{.State.Pid}}", container],
        timeout=6,
    )
    if code != 0 or not pid_out.strip().isdigit():
        return None
    pid = pid_out.strip()
    nsenter_bin = shutil.which("nsenter")
    if not nsenter_bin or pid == "0":
        return None
    for args in (("ip", "-o", "link"), ("ip", "link")):
        code, out = _run([nsenter_bin, "-t", pid, "-n", *args], timeout=6)
        if code == 0 and out.strip():
            parsed = parse_ip_link(out)
            if parsed:
                return parsed
    return None


def _collect_iface_map(
    running_map: dict[str, bool | None],
    links: list[dict[str, str]] | None = None,
) -> dict[tuple[str, str], bool | None]:
    """(node, iface) → UP para los extremos de cada enlace dibujado.

    Si el mapa de ifaces del contenedor se leyó y la interfaz no aparece,
    se marca ``False`` (caída / ausente). Así el NOC no dibuja «up» un enlace
    cuya veth ya no existe tras un ``docker restart`` (EC2-15 / Msg 63).
    """
    needed: dict[str, set[str]] = {}
    for link in _TOPOLOGY_LINKS if links is None else links:
        # Meraki LLDP no vive en docker: no consultar ifaces de contenedor.
        if link["kind"] in ("vpn", "meraki"):
            continue
        for side, key in (("a", "aIf"), ("b", "bIf")):
            iface = link.get(key) or ""
            if not iface:
                continue
            needed.setdefault(link[side], set()).add(iface)

    result: dict[tuple[str, str], bool | None] = {}
    for node_id, ifaces in needed.items():
        if running_map.get(node_id) is not True:
            for iface in ifaces:
                result[(node_id, iface)] = None
            continue
        states = _container_ifaces(node_id)
        for iface in ifaces:
            if states is None:
                result[(node_id, iface)] = None
            else:
                # Ausente en el mapa leído → down (no None: evita falso «ambos Up»).
                result[(node_id, iface)] = states.get(iface, False)
    return result


def _link_state(
    link: dict[str, str],
    running_map: dict[str, bool | None],
    ospf_map: dict[str, list[dict[str, str]] | None],
    vpn: dict[str, Any],
    iface_map: dict[tuple[str, str], bool | None] | None = None,
) -> tuple[str, str]:
    """Estado de un enlace: ``up`` | ``degraded`` | ``down`` | ``unknown`` + detalle."""
    if link["kind"] == "vpn":
        # QA (plan C): sin túnel IPsec; el enlace refleja lectura fresca de la API Meraki.
        if vpn.get("mode") == "api":
            return ("up", "API Meraki OK") if vpn.get("apiOk") else ("down", "API Meraki sin datos")
        if vpn.get("established"):
            return "up", "IPsec ESTABLISHED"
        return ("down", "IPsec DOWN") if vpn.get("available") else ("unknown", "sin strongSwan")

    # Enlace LLDP que dejó de verse (puerto apagado, AP sin energía): sigue dibujado, caído.
    if link.get("remembered"):
        return "down", f"sin LLDP desde {link.get('lastSeen') or '—'}"

    # Puerto del switch Meraki apagado o sin enlace: el cable no está operativo.
    port_status = link.get("portStatus")
    if port_status and port_status != "Connected":
        return "down", f"puerto {link.get('aIf') or ''}: {port_status}"

    a_run = running_map.get(link["a"])
    b_run = running_map.get(link["b"])
    if a_run is False or b_run is False:
        caido = link["a"] if a_run is False else link["b"]
        return "down", f"{caido} down"
    if a_run is None or b_run is None:
        return "unknown", "sin dato de contenedores"

    # Router ISP → MX (H8): con el MX online, la línea sigue el estado de su WAN en Meraki.
    if link.get("source") == "wan" and link.get("wanStatus"):
        return _wan_link_state(link["wanStatus"])

    if link.get("source") == "ha":
        roles = link.get("haRoles") or {}
        if sorted(roles.values()) == ["primary", "spare"]:
            return "up", "par HA: " + ", ".join(f"{n} {r}" for n, r in sorted(roles.items()))
        return "down", "par HA sin rol: " + ", ".join(
            f"{n} {r or '—'}" for n, r in sorted(roles.items())
        )

    # Shutdown / cable down: prioriza el estado real de la iface sobre
    # "ambos contenedores Up" (caso típico: eth4 de r1 apagada hacia fw1).
    if iface_map is not None:
        for side, key in (("a", "aIf"), ("b", "bIf")):
            iface = link.get(key) or ""
            if not iface:
                continue
            up = iface_map.get((link[side], iface))
            if up is False:
                return "down", f"{link[side]}:{iface} no existe o down"

    if link["kind"] == "bgp":
        if link.get("bgpState") == "Established":
            return "up", "BGP Established"
        return "degraded", f"contenedores Up, BGP {link.get('bgpState') or 'sin sesión'}"

    if link["kind"] != "ospf":
        return "up", "ambos nodos Up"

    a_full = _is_full_on(ospf_map.get(link["a"]), link["aIf"])
    b_full = _is_full_on(ospf_map.get(link["b"]), link["bIf"])
    if a_full is None and b_full is None:
        # Sin vtysh (tests / docker ausente): se conserva el criterio por contenedores.
        return "up", "ambos nodos Up (OSPF sin dato)"
    if a_full or b_full:
        return "up", "OSPF Full"
    return "degraded", "contenedores Up, sin adyacencia OSPF Full"


_MERAKI_DEVICE_RE = re.compile(
    r"^device\s+(?P<name>.*?)\s+model\s+(?P<model>\S+)\s+serial\s+(?P<serial>\S+)",
    re.MULTILINE,
)


def _ha_pair_links(orgs: list[dict], serial_to_id: dict[str, str]) -> list[dict]:
    """Enlace «Par HA» entre los dos MX del warm spare, con el rol que informa Meraki.

    Sale de ``appliance/warmSpare`` (qué MX forman el par) y de ``appliance/uplink/statuses``
    (``highAvailability.role`` de cada MX), los mismos datos que muestra la web de Meraki. Así
    la línea se ve siempre y se normaliza junto con Meraki, sin depender del LLDP.

    Args:
        orgs: ``organizations`` de ``latest.json``.
        serial_to_id: Serial en mayúsculas → id del nodo ``meraki-<serial>``.

    Returns:
        Un enlace ``source=ha`` por par activado con sus dos MX en el inventario.
    """
    out = []
    for org in orgs:
        roles: dict[str, str] = {}
        for item in org.get("appliance_uplink_statuses") or []:
            if isinstance(item, dict):
                role = (item.get("highAvailability") or {}).get("role") or ""
                roles[str(item.get("serial") or "").upper()] = str(role).lower()
        for pair in org.get("warm_spare") or []:
            if not isinstance(pair, dict) or not pair.get("enabled"):
                continue
            primary = str(pair.get("primarySerial") or "").upper()
            spare = str(pair.get("spareSerial") or "").upper()
            a_id, b_id = serial_to_id.get(primary), serial_to_id.get(spare)
            if not a_id or not b_id or a_id == b_id:
                continue
            out.append(
                {
                    "id": f"meraki-ha-{'-'.join(sorted((a_id, b_id)))}",
                    "a": a_id,
                    "b": b_id,
                    "kind": "meraki",
                    "source": "ha",
                    "aIf": "",
                    "bIf": "",
                    "subnet": "HA",
                    "haRoles": {a_id: roles.get(primary, ""), b_id: roles.get(spare, "")},
                }
            )
    return out


_WAN_UPLINK = "wan1"
_WAN_UP = ("active", "ready")
_WAN_DOWN = ("failed", "not connected")


def _wan_status_by_serial(orgs: list[dict]) -> dict[str, str]:
    """Estado de la WAN principal (``wan1``) de cada MX, según ``appliance/uplink/statuses``.

    Es el mismo dato que muestra la web de Meraki en el uplink del MX. Distingue un MX
    encendido y sin internet (WAN ``failed``) de un MX apagado (offline en ``devices/statuses``).

    Args:
        orgs: ``organizations`` de ``latest.json``.

    Returns:
        Serial en mayúsculas → estado en minúsculas (``active``, ``ready``, ``failed``…).
        Un MX sin ``wan1`` informado no aparece.
    """
    out: dict[str, str] = {}
    for org in orgs:
        for item in org.get("appliance_uplink_statuses") or []:
            if not isinstance(item, dict):
                continue
            for uplink in item.get("uplinks") or []:
                if isinstance(uplink, dict) and uplink.get("interface") == _WAN_UPLINK:
                    status = str(uplink.get("status") or "").strip().lower()
                    if status:
                        out[str(item.get("serial") or "").upper()] = status
    return out


def _wan_link_state(status: str) -> tuple[str, str]:
    """Estado de la línea Router ISP → MX según el estado de su WAN en Meraki.

    Verde con ``active`` (en uso) o ``ready`` (lista, p. ej. el MX de respaldo del par);
    rojo con ``failed`` o ``not connected``; cualquier otro (``connecting``) queda degradado.
    """
    detail = f"WAN {_WAN_UPLINK}: {status}"
    if status in _WAN_UP:
        return "up", detail
    if status in _WAN_DOWN:
        return "down", detail
    return "degraded", detail


def _has_port(link: dict) -> bool:
    """True si el enlace LLDP trae puerto; sin puertos no es un cable físico.

    La API de Meraki informa a ratos un enlace lógico entre los MX del par warm spare, sin
    puertos. Si se recordara, el NOC lo dibujaría caído cada vez que la API deja de
    informarlo, aunque no haya ningún cable desconectado.
    """
    return bool(link.get("aIf") or link.get("bIf"))


def _remember_lldp(
    links: list[dict], node_ids: set[str], memory_path: Path, now: str
) -> list[dict]:
    """Recuerda los enlaces LLDP con puerto y devuelve, como caídos, los que dejaron de verse.

    Sin LLDP, un AP o switch perdía su equipo padre: quedaba colgando del hub y se movía de
    lugar en la topología. Con la memoria conserva su lugar y el enlace se dibuja caído.

    Args:
        links: Enlaces LLDP vistos en esta lectura.
        node_ids: Equipos Meraki presentes hoy (un equipo retirado no deja enlaces fantasma).
        memory_path: Archivo JSON de estado (``state_dir/topology/meraki_lldp.json``).
        now: Marca de tiempo UTC de esta lectura.

    Returns:
        Enlaces recordados que hoy no aparecen, marcados ``remembered``.
    """
    try:
        memory = json.loads(memory_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        memory = {}
    seen = {link["id"] for link in links}
    for link in links:
        if _has_port(link):  # sin puertos es un enlace lógico (ej. el par HA de los MX)
            memory[link["id"]] = {**link, "lastSeen": now}
    try:
        memory_path.parent.mkdir(parents=True, exist_ok=True)
        memory_path.write_text(json.dumps(memory, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        logger.warning("No se pudo guardar la memoria LLDP en %s", memory_path)
    out = []
    for link_id, old in memory.items():
        if link_id in seen or old.get("a") not in node_ids or old.get("b") not in node_ids:
            continue
        if not _has_port(old):  # recordado antes de este filtro: no se dibuja caído
            continue
        kept = {k: v for k, v in old.items() if k != "portStatus"}
        out.append({**kept, "remembered": True})
    return out


def _load_dynamic_meraki_nodes(
    latest_txt: Path | None = None,
    latest_json: Path | None = None,
    lldp_memory: Path | None = None,
) -> tuple[list[dict], list[dict]]:
    """Lee el extract Meraki y arma nodos + enlaces (LLDP si hay, si no hub legado).

    Args:
        latest_txt: ``extracted_configs/meraki/latest.txt`` (inventario en texto).
        latest_json: ``latest.json`` con ``link_layers`` de la Dashboard API.
        lldp_memory: Archivo donde se recuerdan los enlaces LLDP (None = sin memoria).

    Returns:
        Nodos ``meraki-<serial>`` y enlaces ``kind=meraki``. Con LLDP, los cables
        unen equipos reales; los MX siguen colgando del hub ``meraki`` (el front
        los reescribe a Router ISP). Sin LLDP, se conserva el hub a todos (fallback).
    """
    existing_ids = {n["id"] for n in _TOPOLOGY_NODES}
    code_meraki = Path(__file__).parents[3] / "extracted_configs" / "meraki"
    latest = latest_txt or (code_meraki / "latest.txt")
    snap_path = latest_json or (code_meraki / "latest.json")
    nodes: list[dict] = []
    links: list[dict] = []
    try:
        text = latest.read_text(encoding="utf-8")
    except OSError:
        return nodes, links

    serial_to_id: dict[str, str] = {}
    mx_ids: list[str] = []
    for m in _MERAKI_DEVICE_RE.finditer(text):
        name = m.group("name").strip()
        if not name:
            continue  # omitir MX sin nombre (ya representado por nodo "meraki")
        serial = m.group("serial")
        model = m.group("model")
        node_id = f"meraki-{serial.lower()}"
        serial_to_id[serial.upper()] = node_id
        if node_id in existing_ids:
            continue
        model_u = model.upper()
        if model_u.startswith("MS"):
            kind = "meraki-switch"
        elif model_u.startswith("MR") or model_u.startswith("CW"):
            kind = "meraki-ap"
        else:
            kind = "meraki"
        if model_u.startswith("MX"):
            mx_ids.append(node_id)
        nodes.append(
            {
                "id": node_id,
                "kind": kind,
                "label": name,
                "role": model,
                "mgmt": "",
                "zone": "wan",
            }
        )

    lldp_edges: list[dict[str, str]] = []
    wan_status: dict[str, str] = {}
    try:
        snap = json.loads(snap_path.read_text(encoding="utf-8"))
        links.extend(_ha_pair_links(snap.get("organizations") or [], serial_to_id))
        wan_status = _wan_status_by_serial(snap.get("organizations") or [])
        for org in snap.get("organizations") or []:
            # El puerto del switch es la evidencia física del AP: manda sobre linkLayer.
            port_edges = parse_switch_port_edges(
                org.get("switch_port_neighbors"), org.get("devices")
            )
            located = {edge["b_serial"].upper() for edge in port_edges}
            lldp_edges.extend(port_edges)
            for layer in org.get("link_layers") or []:
                lldp_edges.extend(
                    edge
                    for edge in parse_link_layer_edges(layer.get("topology"))
                    if not {edge["a_serial"].upper(), edge["b_serial"].upper()} & located
                )
    except (OSError, ValueError, TypeError):
        lldp_edges = []
    ha_pairs = {frozenset((link["a"], link["b"])) for link in links if link["source"] == "ha"}

    wired: set[str] = set()
    for edge in lldp_edges:
        a_id = serial_to_id.get(edge["a_serial"].upper())
        b_id = serial_to_id.get(edge["b_serial"].upper())
        if not a_id or not b_id or a_id == b_id:
            continue
        pair = frozenset((a_id, b_id))
        if pair in ha_pairs and not (edge.get("a_port") or edge.get("b_port")):
            continue  # enlace lógico del par HA: ya lo dibuja «Par HA» con el rol de Meraki
        link_id = f"meraki-lldp-{'-'.join(sorted(pair))}"
        if any(link["id"] == link_id for link in links):
            continue
        links.append(
            {
                "id": link_id,
                "a": a_id,
                "b": b_id,
                "kind": "meraki",
                "source": "lldp",
                "aIf": edge.get("a_port") or "",
                "bIf": edge.get("b_port") or "",
                "subnet": "LLDP",
                **({"portStatus": edge["port_status"]} if edge.get("port_status") else {}),
            }
        )
        wired.update(pair)

    if lldp_memory is not None:
        meraki_ids = set(serial_to_id.values())
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        for link in _remember_lldp(links, meraki_ids, lldp_memory, now):
            links.append(link)
            wired.update((link["a"], link["b"]))

    # WAN: cada MX cuelga del hub ``meraki`` (el front lo reescribe a Router ISP).
    # Con LLDP, MS/MR cableados no usan el hub (evita estrellas falsas). Sin LLDP,
    # o si un equipo aún no aparece en link-layer, se conserva el hub (fallback).
    for node in nodes:
        node_id = node["id"]
        is_mx = str(node.get("role") or "").upper().startswith("MX")
        if (lldp_edges or wired) and not is_mx and node_id in wired:
            continue
        source = "wan" if is_mx else "hub"
        link = {
            "id": f"{node_id}-{'wan' if is_mx else 'link'}",
            "a": "meraki",
            "b": node_id,
            "kind": "meraki",
            "source": source,
            "aIf": "",
            "bIf": "",
            "subnet": node.get("role") or "",
        }
        status = wan_status.get(node_id.removeprefix("meraki-").upper()) if is_mx else None
        if status:
            link["wanStatus"] = status  # H8: la línea del ISP sigue la WAN del MX
        links.append(link)
    return nodes, links


def _load_dynamic_lab_nodes(
    path: Path | None = None,
) -> tuple[list[dict], list[dict], set[frozenset[str]] | None, set[str] | None]:
    """Lee topology-data.json de containerlab y retorna nodos/enlaces fuera del modelo fijo.

    Las etiquetas ``ne-kind``, ``ne-role`` y ``ne-layer`` de lab.clab.yml (si existen)
    definen tipo, rol y capa del equipo descubierto.

    Args:
        path: Ruta al JSON (tests); por defecto ``_CLAB_TOPOLOGY_DATA``.

    Returns:
        Nodos marcados ``discovered``, enlaces de tipo ``lab`` (el tipo final, p. ej.
        ``bgp`` u ``ospf``, se decide en ``build_topology`` según los vecinos detectados)
        los pares de nodos cableados y los nombres de los nodos del lab (None si no hay JSON).
    """
    try:
        data = json.loads((path or _CLAB_TOPOLOGY_DATA).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [], [], None, None
    existing_ids = {n["id"] for n in _TOPOLOGY_NODES}
    known_pairs = {frozenset((link["a"], link["b"])) for link in _TOPOLOGY_LINKS}
    nodes: list[dict] = []
    for name, meta in (data.get("nodes") or {}).items():
        if name in existing_ids or not isinstance(meta, dict):
            continue
        image = str(meta.get("image", ""))
        labels = meta.get("labels") or {}
        kind = "router" if "frr" in image else "host" if "alpine" in image else "service"
        nodes.append(
            {
                "id": name,
                "kind": str(labels.get("ne-kind") or kind),
                "label": name,
                "role": str(labels.get("ne-role") or f"Descubierto en containerlab · {image}"),
                "mgmt": str(meta.get("mgmt-ipv4-address", "")),
                "zone": str(labels.get("ne-layer") or "edge"),
                "discovered": True,
            }
        )
    links: list[dict] = []
    present: set[frozenset[str]] = set()
    for item in data.get("links") or []:
        ends = (item or {}).get("endpoints") or {}
        a, z = ends.get("a") or {}, ends.get("z") or {}
        if not a.get("node") or not z.get("node"):
            continue
        present.add(frozenset((a["node"], z["node"])))
        if frozenset((a["node"], z["node"])) in known_pairs:
            continue
        links.append(
            {
                "id": f"{a['node']}-{z['node']}",
                "a": a["node"],
                "b": z["node"],
                "kind": "lab",
                "aIf": str(a.get("interface", "")),
                "bIf": str(z.get("interface", "")),
                "subnet": "",
            }
        )
    return nodes, links, present, set((data.get("nodes") or {}).keys())


def _meraki_running(node_id: str, status_by_serial: dict[str, str]) -> bool | None:
    """Conectividad de un equipo Meraki según la API; ``None`` si la API no informó su estado.

    El nodo ``meraki`` es la configuración de red del par HA, no un equipo: no tiene estado propio.
    """
    if not node_id.startswith("meraki-"):
        return True
    status = status_by_serial.get(node_id.removeprefix("meraki-").upper())
    return None if status is None else status == "online"


def build_topology(settings: Settings | None = None, max_age: float = 0.0) -> dict[str, Any]:
    """Arma el snapshot de topología para la UI en vivo.

    Args:
        settings: Settings opcionales (tests).
        max_age: Segundos que se reutiliza el último snapshot (0 = siempre fresco).

    Returns:
        Dict con nodes, links, vpn, ospf y resumen.
    """
    now = time.monotonic()
    if max_age > 0 and _CACHE["data"] is not None and now - _CACHE["at"] < max_age:
        return _CACHE["data"]

    settings = settings or get_settings()
    monitored = {d.id: d for d in list_devices(settings)}
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    _meraki_dir = settings.extracted_configs_dir / "meraki"
    _dyn_nodes, _dyn_links = _load_dynamic_meraki_nodes(
        _meraki_dir / "latest.txt",
        _meraki_dir / "latest.json",
        settings.state_dir / "topology" / "meraki_lldp.json",
    )
    _lab_nodes, _lab_links, _wired, _lab_names = _load_dynamic_lab_nodes()
    # Con topology-data.json, un enlace fijo que ya no está cableado deja de dibujarse.
    _fixed_links = [
        {**link}
        for link in _TOPOLOGY_LINKS
        if _wired is None or link["kind"] == "vpn" or frozenset((link["a"], link["b"])) in _wired
    ]
    # Igual con los equipos fijos: si ya no están en el lab (p. ej. sw1), no se dibujan.
    _fixed_nodes = [
        n
        for n in _TOPOLOGY_NODES
        if _lab_names is None or n["kind"] == "meraki" or n["id"] in _lab_names
    ]
    _all_nodes = _fixed_nodes + _dyn_nodes + _lab_nodes
    _all_links = _fixed_links + _dyn_links + _lab_links

    running_map: dict[str, bool | None] = {}
    status_by_serial = _meraki_status_by_serial(settings)
    for meta in _all_nodes:
        node_id = meta["id"]
        kind = meta.get("kind")
        if kind in ("meraki", "meraki-switch", "meraki-ap"):
            # Meraki físico: no hay contenedor; la conectividad viene de la API.
            running_map[node_id] = _meraki_running(node_id, status_by_serial)
        else:
            running_map[node_id] = _docker_running(f"{_CLAB_PREFIX}-{node_id}")

    _frr_kinds = ("router", "firewall")
    _discovered_frr = tuple(
        n["id"] for n in _lab_nodes if n["kind"] in _frr_kinds and running_map.get(n["id"])
    )
    ospf_map: dict[str, list[dict[str, str]] | None] = {
        r: (_ospf_neighbors(r) if running_map.get(r) else None)
        for r in _OSPF_ROUTERS + _discovered_frr
    }
    iface_map = _collect_iface_map(running_map, _all_links)

    # Enlaces descubiertos: BGP si alguno de los extremos ve al otro como vecino BGP;
    # OSPF si hay adyacencia Full en la interfaz del enlace; si no, acceso.
    bgp_routers = {
        end
        for link in _lab_links
        for end in (link["a"], link["b"])
        if running_map.get(end)
        and any(n["id"] == end and n["kind"] in _frr_kinds for n in _all_nodes)
    }
    bgp_map = {r: _bgp_neighbors(r) for r in sorted(bgp_routers)}
    for link in _lab_links:
        states = [
            (bgp_map.get(x) or {}).get(y)
            for x, y in ((link["a"], link["b"]), (link["b"], link["a"]))
        ]
        if any(states):
            link["kind"] = "bgp"
            link["bgpState"] = (
                "Established" if "Established" in states else next(s for s in states if s)
            )
        elif _is_full_on(ospf_map.get(link["a"]), link["aIf"]) or _is_full_on(
            ospf_map.get(link["b"]), link["bIf"]
        ):
            link["kind"] = "ospf"
        else:
            link["kind"] = "access"
        # Subred del enlace desde la IP de cualquiera de sus extremos (un switch L2 no tiene IP).
        for end, iface in ((link["a"], link["aIf"]), (link["b"], link["bIf"])):
            if running_map.get(end) and iface:
                subnet = _iface_subnets(end).get(iface)
                if subnet:
                    link["subnet"] = subnet
                    break
    # Enlaces fijos sin subred declarada (p. ej. fw1–radius): se toma la del lab, si existe.
    if _wired is not None:
        for link in _fixed_links:
            if link["subnet"] or link["kind"] == "vpn":
                continue
            for end, iface in ((link["a"], link["aIf"]), (link["b"], link["bIf"])):
                subnet = _iface_subnets(end).get(iface) if running_map.get(end) and iface else None
                if subnet:
                    link["subnet"] = subnet
                    break

    nodes: list[dict[str, Any]] = []
    for meta in _all_nodes:
        node_id = meta["id"]
        running = running_map[node_id]
        container = (
            None
            if meta.get("kind") in ("meraki", "meraki-switch", "meraki-ap")
            else f"{_CLAB_PREFIX}-{node_id}"
        )

        mon = monitored.get(node_id)
        if mon is not None:
            drift_status = mon.status
            last_check = mon.last_check
            ip = mon.ip or meta["mgmt"]
        else:
            drift_status = "unmonitored"
            last_check = None
            ip = meta["mgmt"]

        # AP: nunca «unmonitored» en el chip — solo online/offline.
        if meta.get("kind") == "meraki-ap":
            if drift_status not in ("online", "offline"):
                drift_status = "offline"
            health = "up" if drift_status == "online" else "down"
        elif running is True:
            health = "up"
        elif running is False:
            health = "down"
        else:
            health = "unknown"

        node: dict[str, Any] = {
            **meta,
            "ip": ip,
            "container": container,
            "running": running,
            "health": health,
            "driftStatus": drift_status,
            "lastCheck": last_check,
        }
        if node_id in _OSPF_ROUTERS:
            neighbors = ospf_map.get(node_id)
            node["ospf"] = {
                "available": neighbors is not None,
                "fullNeighbors": sum(1 for n in neighbors or [] if n["state"].startswith("Full")),
                "neighbors": neighbors or [],
            }
        nodes.append(node)

    ospf = _ospf_summary()
    vpn = _vpn_summary()
    # QA sin túnel (plan C): Meraki se lee por API; el enlace indica si hay lectura reciente.
    if settings.meraki_modo.lower() == "api":
        latest = settings.extracted_configs_dir / "meraki" / "latest.json"
        fresh = latest.is_file() and time.time() - latest.stat().st_mtime < 900
        vpn = {
            **vpn,
            "mode": "api",
            "apiOk": fresh,
            "established": fresh,  # UI legado que mira established
            "detail": "API Meraki OK (sin túnel)" if fresh else "API Meraki sin datos recientes",
        }
    e2e = _dataplane_ping_ok()

    links: list[dict[str, Any]] = []
    for link in _all_links:
        state, detail = _link_state(link, running_map, ospf_map, vpn, iface_map)
        up: bool | None = True if state == "up" else None if state == "unknown" else False
        item = {**link, "state": state, "up": up, "detail": detail}
        if link.get("id") == "meraki-lab" and vpn.get("mode") == "api":
            item["subnet"] = "API Meraki"
        links.append(item)

    sync_count = sum(1 for n in nodes if n["driftStatus"] == "sync")
    drift_count = sum(1 for n in nodes if n["driftStatus"] == "drift")
    up_count = sum(1 for n in nodes if n["health"] == "up")
    ospf_links = [link for link in links if link["kind"] == "ospf"]

    data = {
        "generatedAt": stamp,
        "lab": "netenforcer-lab",
        "clabPrefix": _CLAB_PREFIX,
        "nodes": nodes,
        "links": links,
        "ospf": ospf,
        "vpn": vpn,
        "dataplane": {"host1ToHost2": e2e},
        "summary": {
            "nodesUp": up_count,
            "nodesTotal": len(nodes),
            "sync": sync_count,
            "drift": drift_count,
            "linksUp": sum(1 for link in links if link["up"] is True),
            "linksTotal": len(links),
            "ospfAdjUp": sum(1 for link in ospf_links if link["state"] == "up"),
            "ospfAdjTotal": len(ospf_links),
            "healthy": (
                up_count >= 11
                and drift_count == 0
                and bool(ospf.get("fullNeighbors", 0) >= 2)
                and bool(vpn.get("apiOk") if vpn.get("mode") == "api" else vpn.get("established"))
                and e2e is True
            ),
        },
    }
    _CACHE["at"] = now
    _CACHE["data"] = data
    return data
