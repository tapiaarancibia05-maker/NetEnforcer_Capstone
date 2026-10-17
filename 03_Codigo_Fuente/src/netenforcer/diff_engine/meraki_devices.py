"""Descubrimiento y diff por dispositivo Meraki (serial).

El extract Meraki es un snapshot de red; los switches/MX aparecen como líneas
``device <nombre> model <modelo> serial <serial>``. Cuando entra un equipo
nuevo (p. ej. Perimetral 1), el Diff Engine lo detecta por serial frente a la
SoT y puede exponer un diff propio sin inventariarlo a mano en Nornir.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_DEVICE_RE = re.compile(
    r"^device\s+(?P<name>.*?)\s+model\s+(?P<model>\S+)\s+serial\s+(?P<serial>\S+)\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class MerakiDevice:
    """Dispositivo declarado en un snapshot Meraki normalizado."""

    name: str
    model: str
    serial: str
    line: str

    @property
    def device_id(self) -> str:
        """Id estable para API/dashboard: ``meraki-<serial-lower>``."""
        return f"meraki-{self.serial.lower()}"


def parse_meraki_devices(lines: list[str]) -> list[MerakiDevice]:
    """Extrae dispositivos de líneas ya normalizadas.

    Args:
        lines: Salida de ``normalize_config(..., kind="meraki")``.

    Returns:
        Lista de dispositivos (orden de aparición; un serial gana la 1.ª línea).
    """
    seen: set[str] = set()
    devices: list[MerakiDevice] = []
    for line in lines:
        match = _DEVICE_RE.match(line.strip())
        if match is None:
            continue
        serial = match.group("serial").strip()
        key = serial.upper()
        if key in seen:
            continue
        seen.add(key)
        devices.append(
            MerakiDevice(
                name=match.group("name").strip(),
                model=match.group("model").strip(),
                serial=serial,
                line=line.strip(),
            )
        )
    return devices


def devices_by_serial(lines: list[str]) -> dict[str, MerakiDevice]:
    """Mapa serial(upper) → dispositivo."""
    return {d.serial.upper(): d for d in parse_meraki_devices(lines)}


def new_devices_vs_sot(
    sot_lines: list[str], extract_lines: list[str]
) -> list[MerakiDevice]:
    """Dispositivos presentes en el extract y ausentes en la SoT.

    Args:
        sot_lines: SoT Meraki normalizada.
        extract_lines: Extract Meraki normalizado.

    Returns:
        Equipos nuevos (orden del extract).
    """
    approved = devices_by_serial(sot_lines)
    return [d for d in parse_meraki_devices(extract_lines) if d.serial.upper() not in approved]


def missing_devices_vs_extract(
    sot_lines: list[str], extract_lines: list[str]
) -> list[MerakiDevice]:
    """Dispositivos en SoT que ya no aparecen en el extract."""
    current = devices_by_serial(extract_lines)
    return [d for d in parse_meraki_devices(sot_lines) if d.serial.upper() not in current]
