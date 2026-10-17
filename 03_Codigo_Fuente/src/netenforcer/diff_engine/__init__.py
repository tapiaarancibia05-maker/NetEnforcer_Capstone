"""Motor de comparación LCS (Fase 4).

Normaliza SoT vs extract (`frr` / `iptables` / `meraki`), aplica LCS línea a
línea y clasifica severidad. Consumido por CLI, pipeline, atribución y
dashboard (`normalize` + `line_opcodes`). Ver README.md del módulo.
"""

from netenforcer.diff_engine.compare import DiffResult, LineChange, compare_configs
from netenforcer.diff_engine.meraki_devices import (
    MerakiDevice,
    new_devices_vs_sot,
    parse_meraki_devices,
)

__all__ = [
    "DiffResult",
    "LineChange",
    "MerakiDevice",
    "compare_configs",
    "new_devices_vs_sot",
    "parse_meraki_devices",
]
