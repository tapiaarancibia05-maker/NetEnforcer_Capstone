"""Clasificación de severidad de un cambio de línea."""

from __future__ import annotations

from typing import Literal

Severity = Literal["high", "medium", "low"]


def classify_line(line: str, *, kind: str = "frr") -> Severity:
    """Asigna severidad a una línea de drift.

    Args:
        line: Línea de config (ya normalizada).
        kind: Tipo de config (`frr`, `iptables`, `l2switch` o `meraki`).

    Returns:
        Severidad según impacto en red.
    """
    lowered = line.lower().lstrip()
    if kind == "meraki":
        if lowered.startswith(
            (
                "device ",  # alta: equipo nuevo/ausente vs SoT (p. ej. Perimetral)
                "firewall ",
                "firewall-l7 ",
                "mx-port ",  # alta: habilitar o cambiar la VLAN de un puerto abre o corta una red
                "switch-port ",
                "vpn ",
                "static-route ",
                "subnet ",
                "appliance-ip ",
                "fixed-ip ",
                "reserved-ip ",
            )
        ):
            return "high"
        if lowered.startswith(("vlan ", "name ", "dhcp ", "dns ", "switch-stp ")):
            return "medium"
        return "low"
    if kind == "l2switch":
        # Sacar un puerto del bridge, apagarlo o cambiar su IP corta la LAN que cuelga del switch.
        if any(k in lowered for k in (" member ", " admin ", " master ", " ip address ")):
            return "high"
        if lowered.startswith(("bridge ", "hostname ")) or " mtu " in lowered:
            return "medium"
        return "low"
    if kind == "iptables":
        if lowered.startswith("-a forward") and "drop" in lowered:
            return "high"
        if lowered.startswith("-a forward"):
            return "high"
        if lowered.startswith(":forward "):
            return "high"
        return "medium"
    if lowered.startswith("hostname "):
        return "medium"
    if lowered.startswith(("interface ", "ip address", "router ospf", "ospf ", "network ")):
        return "high"
    if "ip ospf" in lowered:
        return "high"
    # BGP de borde: vecinos, políticas y filtros de prefijos cambian qué rutas entran/salen.
    if lowered.startswith(
        (
            "router bgp",
            "bgp ",
            "neighbor ",
            "address-family ",
            "ip prefix-list ",
            "route-map ",
            "match ip address ",
            "ip route ",
        )
    ):
        return "high"
    return "low"
