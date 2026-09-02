"""Comparador SoT vs running-config."""

from __future__ import annotations

from dataclasses import dataclass, field

from netenforcer.diff_engine.classify import Severity, classify_line
from netenforcer.diff_engine.lcs import Opcode, line_opcodes
from netenforcer.diff_engine.normalize import normalize_config


@dataclass
class LineChange:
    """Un alta o baja respecto al SoT."""

    operation: str
    line: str
    severity: Severity


@dataclass
class DiffResult:
    """Resultado de comparar un host."""

    host: str
    has_drift: bool
    equal_count: int
    changes: list[LineChange] = field(default_factory=list)


def compare_configs(
    host: str, sot_text: str, running_text: str, *, kind: str = "frr"
) -> DiffResult:
    """Compara textos de SoT y running.

    Args:
        host: Nombre de inventario.
        sot_text: Contenido aprobado.
        running_text: Extraído del dispositivo.
        kind: Tipo de config (`frr` o `iptables`).

    Returns:
        Diff con cambios clasificados.
    """
    sot = normalize_config(sot_text, kind=kind)
    running = normalize_config(running_text, kind=kind)
    opcodes: list[Opcode] = line_opcodes(sot, running)
    changes: list[LineChange] = []
    equal = 0
    for op, line in opcodes:
        if op == "equal":
            equal += 1
            continue
        changes.append(
            LineChange(operation=op, line=line, severity=classify_line(line, kind=kind))
        )
    return DiffResult(host=host, has_drift=bool(changes), equal_count=equal, changes=changes)
