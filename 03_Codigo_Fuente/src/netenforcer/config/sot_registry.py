"""Registro de hosts monitoreados y rutas de su Source of Truth."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from netenforcer.config.settings import Settings, get_settings

ConfigKind = str  # "frr" | "iptables" | "meraki"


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


# Hosts con SoT activa (orden estable para CLI y dashboard).
SOT_ENTRIES: tuple[SotEntry, ...] = (
    SotEntry("r1", "frr", "frr/r1.conf"),
    SotEntry("r2", "frr", "frr/r2.conf"),
    SotEntry("r3", "frr", "frr/r3.conf"),
    SotEntry("r4", "frr", "frr/r4.conf"),
    SotEntry("sw1", "frr", "frr/sw1.conf"),
    SotEntry("fw1", "iptables", "fw1/fw1.rules"),
    SotEntry("meraki", "meraki", "meraki/netenforcer_duoc.txt"),
)


def get_entry(host_id: str) -> SotEntry | None:
    """Busca entrada por id de inventario."""
    for entry in SOT_ENTRIES:
        if entry.host_id == host_id:
            return entry
    return None


def iter_entries() -> tuple[SotEntry, ...]:
    """Todas las entradas SoT."""
    return SOT_ENTRIES
