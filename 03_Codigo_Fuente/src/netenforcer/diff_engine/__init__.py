"""Motor de comparación LCS (Fase 4).

Normaliza SoT vs extract (`frr` / `iptables` / `meraki`), aplica LCS línea a
línea y clasifica severidad. Consumido por CLI, pipeline, atribución y
dashboard (`normalize` + `line_opcodes`). Ver README.md del módulo.
"""

from netenforcer.diff_engine.compare import DiffResult, LineChange, compare_configs

__all__ = ["DiffResult", "LineChange", "compare_configs"]
