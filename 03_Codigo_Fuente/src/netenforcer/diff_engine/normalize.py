"""Normalización de running-config / SoT para comparar líneas.

vtysh agrega encabezados (`Building configuration...`) que no son config
real. Se quitan para no marcarlos como drift.
"""

from __future__ import annotations

_SKIP_EXACT = {
    "building configuration...",
    "current configuration:",
    "end",
    "domainname localdomain",
    "no ipv6 forwarding",
}


def normalize_config(text: str) -> list[str]:
    """Devuelve líneas de config comparables.

    Args:
        text: Running-config o archivo SoT.

    Returns:
        Líneas no vacías, sin `!` solos ni ruido de vtysh.
    """
    lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line == "!":
            continue
        if line.lower() in _SKIP_EXACT:
            continue
        lines.append(line)
    return lines
