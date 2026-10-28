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


# Configuración de la red que aplica a los MX (firewall y puertos LAN del appliance).
_MX_PREFIXES = ("firewall ", "firewall-l7 ", "mx-port ")

# Prefijos que pertenecen a un equipo concreto (no se proyectan a todos los hijos).
_DEVICE_OWNED_PREFIXES = (
    "device ",
    "switch-port ",
    "switch-stp ",
    "firewall ",
    "firewall-l7 ",
    "mx-port ",
)


def is_shared_meraki_network_line(text: str) -> bool:
    """True si la línea es de red compartida (VLAN, org, network, DHCP…), no de un equipo.

    Args:
        text: Línea ya normalizada del snapshot Meraki.

    Returns:
        False para ``device`` / puertos / firewall / mx-port; True para el resto con texto.
    """
    lowered = text.strip().lower()
    if not lowered:
        return False
    return not any(lowered.startswith(prefix) for prefix in _DEVICE_OWNED_PREFIXES)


def lines_for_device(lines: list[str], device: MerakiDevice) -> list[str]:
    """Líneas del snapshot que pertenecen a un equipo, para su diff propio en el NOC.

    Un switch recibe sus puertos y su prioridad STP (``switch-port <nombre> ...``); un MX, el
    firewall L3/L7 y los puertos del appliance. Así un cambio en un puerto pone en drift al
    switch que lo tiene, y no solo a la red ``meraki``.

    Args:
        lines: Snapshot Meraki normalizado (SoT o extract).
        device: Equipo del snapshot.

    Returns:
        Líneas del equipo, en el orden del snapshot (sin la línea ``device ...``).
    """
    if device.model.upper().startswith("MS"):
        prefixes: tuple[str, ...] = (
            f"switch-port {device.name} ",
            f"switch-stp priority {device.name} ",
        )
    elif device.model.upper().startswith("MX"):
        prefixes = _MX_PREFIXES
    else:
        prefixes = ()
    if not prefixes:
        return []
    return [line.strip() for line in lines if line.strip().startswith(prefixes)]


def project_meraki_for_device(lines: list[str], device: MerakiDevice) -> list[str]:
    """Proyecta el snapshot de red a la baseline visible de un solo equipo.

    Conserva el orden del archivo: líneas de red compartida + ``device`` de este
    serial + puertos/firewall propios. Sirve como SoT (o running) por hijo en el
    dashboard sin partir el archivo Git en N SoT.

    Args:
        lines: Snapshot Meraki normalizado (SoT o extract).
        device: Equipo cuya proyección se arma (nombre/serial de ese snapshot).

    Returns:
        Subconjunto ordenado de ``lines`` atribuible a ese equipo + red compartida.
    """
    owned = set(lines_for_device(lines, device))
    serial_u = device.serial.upper()
    projected: list[str] = []
    for line in lines:
        stripped = line.strip()
        if is_shared_meraki_network_line(line):
            projected.append(line)
            continue
        match = _DEVICE_RE.match(stripped)
        if match is not None and match.group("serial").strip().upper() == serial_u:
            projected.append(line)
            continue
        if stripped in owned:
            projected.append(line)
    return projected


def project_meraki_shared_network(lines: list[str]) -> list[str]:
    """Solo líneas de red compartida (equipo aún no aprobado en la SoT).

    Args:
        lines: Snapshot Meraki normalizado.

    Returns:
        VLAN/org/network/… en orden de aparición.
    """
    return [line for line in lines if is_shared_meraki_network_line(line)]


def meraki_role_for_model(model: str) -> str:
    """Rol corto para UI: MS / MX / MR / otro prefijo del modelo."""
    upper = (model or "").strip().upper()
    if upper.startswith("MS"):
        return "MS"
    if upper.startswith("MX"):
        return "MX"
    if upper.startswith("MR") or upper.startswith("CW"):
        return "AP"
    return upper[:4] if upper else "MERAKI"


def is_meraki_access_point(model: str) -> bool:
    """True si el modelo es un AP (MR / CW): solo presencia Online/Offline, sin SoT.

    Args:
        model: Modelo Meraki (``MR42``, ``CW9166I``, …).

    Returns:
        True para access points; False para MX/MS u otros.
    """
    upper = (model or "").strip().upper()
    return upper.startswith("MR") or upper.startswith("CW")


def _device_line_model(line: str) -> str | None:
    """Modelo de una línea ``device … model … serial …``, o None."""
    match = _DEVICE_RE.match(line.strip())
    return match.group("model").strip() if match else None


def strip_meraki_ap_device_lines(lines: list[str]) -> list[str]:
    """Quita líneas ``device`` de AP del snapshot (no forman parte de la SoT).

    Args:
        lines: Snapshot Meraki normalizado.

    Returns:
        Mismas líneas sin registros de access point.
    """
    out: list[str] = []
    for line in lines:
        model = _device_line_model(line)
        if model is not None and is_meraki_access_point(model):
            continue
        out.append(line)
    return out


def devices_by_serial(lines: list[str]) -> dict[str, MerakiDevice]:
    """Mapa serial(upper) → dispositivo."""
    return {d.serial.upper(): d for d in parse_meraki_devices(lines)}


def new_devices_vs_sot(sot_lines: list[str], extract_lines: list[str]) -> list[MerakiDevice]:
    """Dispositivos presentes en el extract y ausentes en la SoT.

    Args:
        sot_lines: SoT Meraki normalizada.
        extract_lines: Extract Meraki normalizado.

    Returns:
        Equipos nuevos (orden del extract). Los AP se omiten: no se registran en SoT.
    """
    approved = devices_by_serial(sot_lines)
    return [
        d
        for d in parse_meraki_devices(extract_lines)
        if d.serial.upper() not in approved and not is_meraki_access_point(d.model)
    ]


def missing_devices_vs_extract(
    sot_lines: list[str], extract_lines: list[str]
) -> list[MerakiDevice]:
    """Dispositivos en SoT que ya no aparecen en el extract (sin AP)."""
    current = devices_by_serial(extract_lines)
    return [
        d
        for d in parse_meraki_devices(sot_lines)
        if d.serial.upper() not in current and not is_meraki_access_point(d.model)
    ]
