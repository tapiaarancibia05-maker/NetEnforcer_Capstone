"""Registro de hosts monitoreados y rutas de su Source of Truth.

El inventario SoT depende del ambiente (`NETENFORCER_AMBIENTE`):

- **prd / vacío:** lab canónico — r1–r4, sw1, fw1, meraki.
- **qa:** sandbox HA — r1–r4, isp1/isp2, fw1, fwa, fwb, acc1–acc3, sw-transito-aaa, meraki
  (sin sw1; fwa/fwb iptables en ``fw/``; isp FRR/BGP; switches de acceso L2 en ``l2/``;
  MX/MS vía extract Meraki). RADIUS y syslog son servidores, no equipos de red: fuera del drift.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from netenforcer.config.settings import Settings, get_settings

ConfigKind = str  # "frr" | "iptables" | "l2switch" | "meraki"


@dataclass(frozen=True)
class SotEntry:
    """Un host con archivo SoT versionado en Git."""

    host_id: str
    kind: ConfigKind
    relative_path: str  # bajo 04_Source_of_Truth/

    def resolve(self, settings: Settings | None = None) -> Path:
        """Ruta absoluta al archivo SoT."""
        settings = settings or get_settings()
        return settings.sot_root / self.relative_path


# Lab canónico (PRD) y default si no hay ambiente.
_SOT_PRD: tuple[SotEntry, ...] = (
    SotEntry("r1", "frr", "frr/r1.conf"),
    SotEntry("r2", "frr", "frr/r2.conf"),
    SotEntry("r3", "frr", "frr/r3.conf"),
    SotEntry("r4", "frr", "frr/r4.conf"),
    SotEntry("sw1", "frr", "frr/sw1.conf"),
    SotEntry("fw1", "iptables", "fw1/fw1.rules"),
    SotEntry("meraki", "meraki", "meraki/netenforcer_duoc.txt"),
)

# Sandbox QA (topo HA): sin sw1; ISP + firewalls perimetrales + acceso L2 + Meraki (MX/MS).
_SOT_QA: tuple[SotEntry, ...] = (
    SotEntry("r1", "frr", "frr/r1.conf"),
    SotEntry("r2", "frr", "frr/r2.conf"),
    SotEntry("r3", "frr", "frr/r3.conf"),
    SotEntry("r4", "frr", "frr/r4.conf"),
    SotEntry("isp1", "frr", "frr/isp1.conf"),
    SotEntry("isp2", "frr", "frr/isp2.conf"),
    SotEntry("fw1", "iptables", "fw1/fw1.rules"),
    SotEntry("fwa", "iptables", "fw/fwa.rules"),
    SotEntry("fwb", "iptables", "fw/fwb.rules"),
    SotEntry("acc1", "l2switch", "l2/acc1.conf"),
    SotEntry("acc2", "l2switch", "l2/acc2.conf"),
    SotEntry("acc3", "l2switch", "l2/acc3.conf"),
    SotEntry("sw-transito-aaa", "l2switch", "l2/sw-transito-aaa.conf"),
    SotEntry("meraki", "meraki", "meraki/netenforcer_duoc.txt"),
)


def _ambiente(settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    return (settings.netenforcer_ambiente or "").strip().lower()


def iter_entries(settings: Settings | None = None) -> tuple[SotEntry, ...]:
    """Entradas SoT del ambiente activo.

    Args:
        settings: Settings opcionales (tests).

    Returns:
        Tupla estable de ``SotEntry`` para CLI, pipeline y dashboard.
    """
    if _ambiente(settings) == "qa":
        return _SOT_QA
    return _SOT_PRD


# Compat: importadores antiguos que leen SOT_ENTRIES directamente.
SOT_ENTRIES: tuple[SotEntry, ...] = _SOT_PRD


def get_entry(host_id: str, settings: Settings | None = None) -> SotEntry | None:
    """Busca entrada por id de inventario en el ambiente activo."""
    for entry in iter_entries(settings):
        if entry.host_id == host_id:
            return entry
    return None
