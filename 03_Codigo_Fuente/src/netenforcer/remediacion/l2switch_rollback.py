"""Rollback de switches L2 del lab (acc1–acc3, sw-transito-aaa).

Reaplica la SoT bridge Linux vía ``docker exec`` + ``ip link`` / sysfs.
No toca ``eth0`` (mgmt containerlab) ni ``lo``. Persistencia: solo runtime del
contenedor (igual que el drift inyectado en QA-L2-*).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from netenforcer.diff_engine.normalize import normalize_config
from netenforcer.extractor.docker_exec import extract_via_docker

logger = logging.getLogger(__name__)

_CLAB_PREFIX = "clab-netenforcer-dev"
_SKIP_IFACES = frozenset({"lo", "eth0"})

_HOSTNAME_RE = re.compile(r"^hostname\s+(?P<name>\S+)\s*$", re.IGNORECASE)
_BRIDGE_ATTR_RE = re.compile(
    r"^bridge\s+(?P<br>\S+)\s+(?P<attr>stp_state|vlan_filtering)\s+(?P<val>\S+)\s*$",
    re.IGNORECASE,
)
_BRIDGE_MEMBER_RE = re.compile(
    r"^bridge\s+(?P<br>\S+)\s+member\s+(?P<iface>\S+)\s*$",
    re.IGNORECASE,
)
_IFACE_ADMIN_RE = re.compile(
    r"^interface\s+(?P<iface>\S+)\s+admin\s+(?P<state>up|down)\s*$",
    re.IGNORECASE,
)
_IFACE_MTU_RE = re.compile(
    r"^interface\s+(?P<iface>\S+)\s+mtu\s+(?P<mtu>\d+)\s*$",
    re.IGNORECASE,
)
_IFACE_MASTER_RE = re.compile(
    r"^interface\s+(?P<iface>\S+)\s+master\s+(?P<br>\S+)\s*$",
    re.IGNORECASE,
)
_IFACE_IP_RE = re.compile(
    r"^interface\s+(?P<iface>\S+)\s+ip\s+address\s+(?P<cidr>\S+)\s*$",
    re.IGNORECASE,
)


@dataclass
class L2DesiredState:
    """Estado L2 declarado en la SoT (bridges + interfaces)."""

    hostname: str | None = None
    bridge_attrs: dict[str, dict[str, str]] = field(default_factory=dict)
    members: dict[str, set[str]] = field(default_factory=dict)
    admin: dict[str, str] = field(default_factory=dict)
    mtu: dict[str, int] = field(default_factory=dict)
    master: dict[str, str] = field(default_factory=dict)
    addresses: dict[str, list[str]] = field(default_factory=dict)


def parse_l2_sot(lines: list[str]) -> L2DesiredState:
    """Parsea líneas normalizadas ``l2switch`` a estado deseado.

    Args:
        lines: Salida de ``normalize_config(..., kind="l2switch")``.

    Returns:
        ``L2DesiredState`` con bridges, miembros e interfaces.

    Raises:
        ValueError: Línea no reconocida (no comentario; la normalización ya las quitó).
    """
    state = L2DesiredState()
    for line in lines:
        if match := _HOSTNAME_RE.match(line):
            state.hostname = match.group("name")
            continue
        if match := _BRIDGE_ATTR_RE.match(line):
            br = match.group("br")
            state.bridge_attrs.setdefault(br, {})[match.group("attr").lower()] = match.group("val")
            continue
        if match := _BRIDGE_MEMBER_RE.match(line):
            br = match.group("br")
            iface = match.group("iface")
            if iface in _SKIP_IFACES:
                continue
            state.members.setdefault(br, set()).add(iface)
            continue
        if match := _IFACE_ADMIN_RE.match(line):
            iface = match.group("iface")
            if iface not in _SKIP_IFACES:
                state.admin[iface] = match.group("state").lower()
            continue
        if match := _IFACE_MTU_RE.match(line):
            iface = match.group("iface")
            if iface not in _SKIP_IFACES:
                state.mtu[iface] = int(match.group("mtu"))
            continue
        if match := _IFACE_MASTER_RE.match(line):
            iface = match.group("iface")
            if iface not in _SKIP_IFACES:
                state.master[iface] = match.group("br")
            continue
        if match := _IFACE_IP_RE.match(line):
            iface = match.group("iface")
            if iface not in _SKIP_IFACES:
                state.addresses.setdefault(iface, []).append(match.group("cidr"))
            continue
        raise ValueError(f"Línea L2 de la SoT no reconocida: {line!r}")
    return state


def build_l2_apply_script(state: L2DesiredState) -> str:
    """Genera un script ``sh`` que deja el contenedor alineado con la SoT.

    Orden: crear bridges → attrs STP/VLAN → master → MTU → admin → IP → hostname.
    Así se cubren DRIFT-ACC2-L2-01 (admin), DRIFT-ACC3-L2-02 (master) y DRIFT-SWAAA-L2-03 (MTU).

    Args:
        state: Estado parseado de la SoT.

    Returns:
        Script multilínea terminado en ``echo OK``.
    """
    cmds: list[str] = ["set -e"]

    bridges = sorted(
        set(state.bridge_attrs)
        | set(state.members)
        | {br for br in state.master.values()}
        | {iface for iface in state.admin if iface.startswith("br")}
    )
    for br in bridges:
        cmds.append(
            f"if [ ! -d /sys/class/net/{br}/bridge ]; then "
            f"ip link add name {br} type bridge; fi"
        )

    for br, attrs in sorted(state.bridge_attrs.items()):
        for attr, val in sorted(attrs.items()):
            cmds.append(f"echo {val} > /sys/class/net/{br}/bridge/{attr}")

    # Miembros: asegurar master según SoT (también vía interface … master).
    for br, ifaces in sorted(state.members.items()):
        for iface in sorted(ifaces):
            cmds.append(
                f"ip link set {iface} master {br} 2>/dev/null || "
                f"ip link set dev {iface} master {br}"
            )
    for iface, br in sorted(state.master.items()):
        if iface in _SKIP_IFACES:
            continue
        cmds.append(
            f"ip link set {iface} master {br} 2>/dev/null || "
            f"ip link set dev {iface} master {br}"
        )

    # MTU: puertos primero, bridge después (DRIFT-SWAAA-L2-03).
    port_mtus = {k: v for k, v in state.mtu.items() if not k.startswith("br")}
    br_mtus = {k: v for k, v in state.mtu.items() if k.startswith("br")}
    for iface, mtu in sorted(port_mtus.items()):
        cmds.append(f"ip link set dev {iface} mtu {mtu}")
    for iface, mtu in sorted(br_mtus.items()):
        cmds.append(f"ip link set dev {iface} mtu {mtu}")

    for iface, st in sorted(state.admin.items()):
        cmds.append(f"ip link set {iface} {st}")

    for iface, cidrs in sorted(state.addresses.items()):
        cmds.append(f"ip addr flush dev {iface} 2>/dev/null || true")
        for cidr in cidrs:
            cmds.append(f"ip addr add {cidr} dev {iface}")

    if state.hostname:
        # BusyBox hostname; falla soft si el contenedor lo bloquea.
        cmds.append(f"hostname {state.hostname} 2>/dev/null || true")

    cmds.append("echo OK")
    return "\n".join(cmds) + "\n"


def apply_l2_sot(
    host_id: str,
    sot_text: str,
    *,
    container: str | None = None,
) -> str:
    """Aplica la SoT L2 al contenedor Alpine del lab.

    Args:
        host_id: ``acc1``, ``acc2``, ``acc3`` o ``sw-transito-aaa``.
        sot_text: Contenido del ``.conf`` en Git.
        container: Override del nombre Docker (tests).

    Returns:
        Detalle corto (p. ej. ``bridges=1 members=3``).

    Raises:
        ValueError: SoT vacía o línea no parseable.
        RuntimeError: Fallo de ``docker exec``.
    """
    lines = normalize_config(sot_text, kind="l2switch")
    if not lines:
        raise ValueError(f"SoT L2 de '{host_id}' quedó vacía tras normalizar")
    state = parse_l2_sot(lines)
    script = build_l2_apply_script(state)
    target = container or f"{_CLAB_PREFIX}-{host_id}"
    logger.info(
        "Rollback L2 %s → container=%s bridges=%s",
        host_id,
        target,
        sorted(state.members.keys() | state.bridge_attrs.keys()),
    )
    extract_via_docker(target, ["sh", "-c", script])
    n_members = sum(len(v) for v in state.members.values())
    return (
        f"bridges={len(state.bridge_attrs) or len(state.members)} "
        f"members={n_members} ifaces={len(state.admin)}"
    )
