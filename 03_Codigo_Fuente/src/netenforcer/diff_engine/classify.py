"""Clasificación de severidad de un cambio de línea."""

from __future__ import annotations

from typing import Literal

Severity = Literal["high", "medium", "low"]


def classify_line(line: str) -> Severity:
    """Asigna severidad a una línea de drift.

    Args:
        line: Línea de config (ya normalizada).

    Returns:
        `high` si toca interfaz/OSPF, `medium` hostname, `low` el resto.
    """
    lowered = line.lower().lstrip()
    if lowered.startswith("hostname "):
        return "medium"
    if lowered.startswith(("interface ", "ip address", "router ospf", "ospf ", "network ")):
        return "high"
    if "ip ospf" in lowered:
        return "high"
    return "low"
