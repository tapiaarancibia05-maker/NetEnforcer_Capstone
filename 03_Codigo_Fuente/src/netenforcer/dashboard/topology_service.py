"""Estado vivo de la topología de laboratorio para el dashboard."""

from __future__ import annotations

import logging
import re
import shutil
import subprocess
from datetime import datetime, timezone
from typing import Any

from netenforcer.config.settings import Settings, get_settings
from netenforcer.dashboard.service import list_devices

logger = logging.getLogger(__name__)

_CLAB_PREFIX = "clab-netenforcer-dev"

# Nodos dibujados en topologia.html (id → metadatos fijos).
_TOPOLOGY_NODES: list[dict[str, Any]] = [
    {"id": "sw1", "kind": "switch", "label": "sw1", "role": "Switch L3", "mgmt": "172.20.20.25", "zone": "core"},
    {"id": "r1", "kind": "router", "label": "r1", "role": "Router OSPF", "mgmt": "172.20.20.21", "zone": "core"},
    {"id": "r2", "kind": "router", "label": "r2", "role": "Router OSPF", "mgmt": "172.20.20.22", "zone": "core"},
    {"id": "r3", "kind": "router", "label": "r3", "role": "Router OSPF", "mgmt": "172.20.20.23", "zone": "core"},
    {"id": "r4", "kind": "router", "label": "r4", "role": "Router OSPF", "mgmt": "172.20.20.24", "zone": "core"},
    {"id": "host1", "kind": "host", "label": "host1", "role": "LAN 10.1.13.10", "mgmt": "172.20.20.31", "zone": "hosts"},
    {"id": "host2", "kind": "host", "label": "host2", "role": "LAN 10.1.23.10", "mgmt": "172.20.20.32", "zone": "hosts"},
    {"id": "fw1", "kind": "firewall", "label": "fw1", "role": "Firewall AAA", "mgmt": "172.20.20.50", "zone": "aaa"},
    {"id": "radius", "kind": "service", "label": "radius", "role": "FreeRADIUS", "mgmt": "172.20.20.40", "zone": "aaa"},
    {"id": "syslog", "kind": "service", "label": "syslog", "role": "Syslog", "mgmt": "172.20.20.41", "zone": "aaa"},
    {"id": "host-aaa", "kind": "host", "label": "host-aaa", "role": "LAN 10.2.10.10", "mgmt": "172.20.20.33", "zone": "aaa"},
    {"id": "meraki", "kind": "meraki", "label": "Meraki MX", "role": "VPN hub Duoc", "mgmt": "192.168.128.1", "zone": "wan"},
]

# Enlaces lógicos (data-plane / AAA / VPN).
_TOPOLOGY_LINKS: list[dict[str, str]] = [
    {"id": "host1-r1", "a": "host1", "b": "r1", "kind": "access"},
    {"id": "host2-r2", "a": "host2", "b": "r2", "kind": "access"},
    {"id": "r1-r2", "a": "r1", "b": "r2", "kind": "ospf"},
    {"id": "r1-r3", "a": "r1", "b": "r3", "kind": "ospf"},
    {"id": "r2-r4", "a": "r2", "b": "r4", "kind": "ospf"},
    {"id": "r3-r4", "a": "r3", "b": "r4", "kind": "ospf"},
    {"id": "r3-sw1", "a": "r3", "b": "sw1", "kind": "ospf"},
    {"id": "r4-sw1", "a": "r4", "b": "sw1", "kind": "ospf"},
    {"id": "aaa-fw1", "a": "host-aaa", "b": "fw1", "kind": "aaa"},
    {"id": "fw1-r1", "a": "fw1", "b": "r1", "kind": "aaa"},
    {"id": "fw1-radius", "a": "fw1", "b": "radius", "kind": "aaa"},
    {"id": "fw1-syslog", "a": "fw1", "b": "syslog", "kind": "aaa"},
    {"id": "meraki-lab", "a": "meraki", "b": "r1", "kind": "vpn"},
]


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


def _ospf_summary() -> dict[str, Any]:
    """Vecinos Full en r1 (indicador de convergencia del core)."""
    container = f"{_CLAB_PREFIX}-r1"
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return {"available": False, "fullNeighbors": 0, "raw": ""}
    code, out = _run(
        [docker_bin, "exec", container, "vtysh", "-c", "show ip ospf neighbor"],
        timeout=10,
    )
    if code != 0:
        return {"available": False, "fullNeighbors": 0, "raw": out[-400:]}
    full = len(re.findall(r"\bFull/", out))
    return {"available": True, "fullNeighbors": full, "expected": 2, "raw": out[-400:]}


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


def build_topology(settings: Settings | None = None) -> dict[str, Any]:
    """Arma el snapshot de topología para la UI en vivo.

    Args:
        settings: Settings opcionales (tests).

    Returns:
        Dict con nodes, links, vpn, ospf y resumen.
    """
    settings = settings or get_settings()
    monitored = {d.id: d for d in list_devices(settings)}
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    nodes: list[dict[str, Any]] = []
    running_map: dict[str, bool | None] = {}
    for meta in _TOPOLOGY_NODES:
        node_id = meta["id"]
        if node_id == "meraki":
            running: bool | None = True  # remoto; el vivo es el túnel
            container = None
        else:
            container = f"{_CLAB_PREFIX}-{node_id}"
            running = _docker_running(container)
        running_map[node_id] = running

        mon = monitored.get(node_id)
        if mon is not None:
            drift_status = mon.status
            last_check = mon.last_check
            ip = mon.ip or meta["mgmt"]
        else:
            drift_status = "unmonitored"
            last_check = None
            ip = meta["mgmt"]

        if node_id == "meraki":
            health = "up" if running else "down"
        elif running is True:
            health = "up"
        elif running is False:
            health = "down"
        else:
            health = "unknown"

        nodes.append(
            {
                **meta,
                "ip": ip,
                "container": container,
                "running": running,
                "health": health,
                "driftStatus": drift_status,
                "lastCheck": last_check,
            }
        )

    ospf = _ospf_summary()
    vpn = _vpn_summary()
    e2e = _dataplane_ping_ok()

    links: list[dict[str, Any]] = []
    for link in _TOPOLOGY_LINKS:
        a_run = running_map.get(link["a"])
        b_run = running_map.get(link["b"])
        if link["kind"] == "vpn":
            up = bool(vpn.get("established"))
            detail = str(vpn.get("detail", ""))
        elif a_run is True and b_run is True:
            up = True
            detail = "ambos nodos Up"
        elif a_run is False or b_run is False:
            up = False
            detail = "nodo down"
        else:
            up = None
            detail = "sin dato"
        links.append({**link, "up": up, "detail": detail})

    sync_count = sum(1 for n in nodes if n["driftStatus"] == "sync")
    drift_count = sum(1 for n in nodes if n["driftStatus"] == "drift")
    up_count = sum(1 for n in nodes if n["health"] == "up")

    return {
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
            "healthy": (
                up_count >= 11
                and drift_count == 0
                and bool(ospf.get("fullNeighbors", 0) >= 2)
                and bool(vpn.get("established"))
                and e2e is True
            ),
        },
    }
