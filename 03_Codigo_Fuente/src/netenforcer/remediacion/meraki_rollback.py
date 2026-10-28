"""Rollback Meraki: reaplica puertos MS desde la SoT vía Dashboard API.

Los hijos del dashboard (`meraki-<serial>`) comparten la SoT canónica `meraki`.
Solo se revierten líneas ``switch-port`` (switches MS); firewall/MX quedan fuera
de alcance hasta que exista apply dedicado.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any

from netenforcer.config.settings import Settings, get_settings
from netenforcer.diff_engine.meraki_devices import (
    devices_by_serial,
    parse_meraki_devices,
)
from netenforcer.diff_engine.normalize import normalize_config
from netenforcer.extractor.meraki import MerakiApiError, MerakiDashboard

logger = logging.getLogger(__name__)

# switch-port Perimetral 1 2 enabled trunk vlan 100 voice None allowed 40,50,100
# stp-guard bpdu guard name SCL01-AP
_SWITCH_PORT_RE = re.compile(
    r"^switch-port\s+(?P<name>.+?)\s+(?P<port>\S+)\s+"
    r"(?P<enabled>enabled|disabled)\s+(?P<type>\S+)\s+"
    r"vlan\s+(?P<vlan>\S+)\s+voice\s+(?P<voice>\S+)\s+"
    r"allowed\s+(?P<allowed>\S+)\s+stp-guard\s+(?P<stp>.+?)\s+"
    r"name\s+(?P<port_name>.*)\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SwitchPortDesired:
    """Estado deseado de un puerto MS según la SoT."""

    device_name: str
    port_id: str
    enabled: bool
    port_type: str
    vlan: int | None
    voice_vlan: int | None
    allowed_vlans: str | None
    stp_guard: str
    name: str

    def api_body(self) -> dict[str, Any]:
        """Cuerpo parcial para ``updateDeviceSwitchPort``."""
        body: dict[str, Any] = {
            "enabled": self.enabled,
            "type": self.port_type,
            "stpGuard": self.stp_guard,
            "name": self.name,
        }
        if self.vlan is not None:
            body["vlan"] = self.vlan
        if self.voice_vlan is not None:
            body["voiceVlan"] = self.voice_vlan
        elif self.port_type.lower() == "access":
            body["voiceVlan"] = None
        if self.allowed_vlans is not None and self.allowed_vlans.lower() != "none":
            body["allowedVlans"] = self.allowed_vlans
        return body


def is_meraki_host_id(host_id: str) -> bool:
    """True si el id es la red Meraki o un hijo ``meraki-<serial>``."""
    return host_id == "meraki" or host_id.startswith("meraki-")


def sot_host_for(host_id: str) -> str:
    """Host canónico en ``sot_registry`` para un id de dashboard Meraki."""
    if is_meraki_host_id(host_id):
        return "meraki"
    return host_id


def serial_from_host_id(host_id: str) -> str | None:
    """Serial Meraki desde ``meraki-q2dx-…``; None si es el agregado ``meraki``."""
    if host_id.startswith("meraki-") and host_id != "meraki":
        return host_id[len("meraki-") :].upper()
    return None


def parse_switch_port_line(line: str) -> SwitchPortDesired | None:
    """Parsea una línea ``switch-port …`` normalizada.

    Args:
        line: Línea del snapshot Meraki.

    Returns:
        ``SwitchPortDesired`` o None si no coincide.
    """
    match = _SWITCH_PORT_RE.match(line.strip())
    if match is None:
        return None

    def _int_or_none(raw: str) -> int | None:
        if raw.lower() in ("none", "", "null"):
            return None
        try:
            return int(raw)
        except ValueError:
            return None

    return SwitchPortDesired(
        device_name=match.group("name").strip(),
        port_id=str(match.group("port")).strip(),
        enabled=match.group("enabled").lower() == "enabled",
        port_type=match.group("type").strip(),
        vlan=_int_or_none(match.group("vlan")),
        voice_vlan=_int_or_none(match.group("voice")),
        allowed_vlans=match.group("allowed").strip(),
        stp_guard=match.group("stp").strip(),
        name=match.group("port_name").strip(),
    )


def _ports_by_key(lines: list[str], device_name: str | None) -> dict[str, SwitchPortDesired]:
    """Mapa ``device\\0portId`` → puerto SoT/running, filtrado por nombre si aplica."""
    out: dict[str, SwitchPortDesired] = {}
    for line in lines:
        port = parse_switch_port_line(line)
        if port is None:
            continue
        if device_name is not None and port.device_name != device_name:
            continue
        out[f"{port.device_name}\0{port.port_id}"] = port
    return out


def _name_for_serial(lines: list[str], serial: str) -> str | None:
    """Nombre del equipo con ese serial en el snapshot."""
    device = devices_by_serial(lines).get(serial.upper())
    return device.name if device is not None else None


def plan_switch_port_rollbacks(
    sot_lines: list[str],
    running_lines: list[str],
    *,
    serial: str | None = None,
) -> list[tuple[str, SwitchPortDesired]]:
    """Puertos MS a restaurar: (serial, desired) donde SoT ≠ running.

    Args:
        sot_lines: Snapshot SoT normalizado.
        running_lines: Extract normalizado.
        serial: Si se indica, solo puertos de ese equipo (hijo del dashboard).

    Returns:
        Lista de restores pendientes.

    Raises:
        ValueError: Si el serial no aparece en el extract o no hay mapa nombre→serial.
    """
    device_name: str | None = None
    serial_by_name = {
        d.name: d.serial.upper() for d in parse_meraki_devices(running_lines + sot_lines)
    }
    if serial is not None:
        device_name = _name_for_serial(running_lines, serial) or _name_for_serial(
            sot_lines, serial
        )
        if device_name is None:
            raise ValueError(f"Serial {serial} no aparece en SoT/extract Meraki")
        serial_by_name[device_name] = serial.upper()

    sot_ports = _ports_by_key(sot_lines, device_name)
    run_ports = _ports_by_key(running_lines, device_name)
    planned: list[tuple[str, SwitchPortDesired]] = []
    for key, desired in sot_ports.items():
        current = run_ports.get(key)
        if current is not None and current == desired:
            continue
        device_serial = serial_by_name.get(desired.device_name)
        if not device_serial:
            raise ValueError(
                f"No hay serial para el switch '{desired.device_name}' en el extract"
            )
        planned.append((device_serial, desired))
    return planned


def apply_meraki_switch_ports(
    planned: list[tuple[str, SwitchPortDesired]],
    *,
    client: MerakiDashboard,
) -> int:
    """Aplica los PUTs de puerto. Devuelve cuántos se enviaron.

    Args:
        planned: Salida de ``plan_switch_port_rollbacks``.
        client: Cliente Dashboard.

    Returns:
        Cantidad de puertos actualizados.
    """
    for serial, desired in planned:
        path = f"/devices/{serial}/switch/ports/{desired.port_id}"
        body = desired.api_body()
        logger.info(
            "Meraki rollback puerto %s/%s → enabled=%s",
            serial,
            desired.port_id,
            desired.enabled,
        )
        client.put(path, body)
    return len(planned)


def apply_meraki_sot(
    host_id: str,
    sot_text: str,
    running_text: str,
    *,
    settings: Settings | None = None,
    client: MerakiDashboard | None = None,
) -> str:
    """Restaura puertos MS en drift vía API (sin re-extract).

    El extract + diff de **todos** los equipos lo hace ``apply_rollback``
    con ``run_pipeline`` tras aplicar, para no duplicar el pull Meraki.

    Args:
        host_id: ``meraki`` o ``meraki-<serial>``.
        sot_text: Contenido del archivo SoT.
        running_text: Texto del último extract (``snapshot_to_text``).
        settings: Settings con API key.
        client: Cliente inyectable (tests).

    Returns:
        Detalle corto (p. ej. ``puertos_restaurados=1``).

    Raises:
        MerakiApiError: Fallo HTTP.
        ValueError: Sin puertos aplicables o serial desconocido.
    """
    settings = settings or get_settings()
    sot_lines = normalize_config(sot_text, kind="meraki")
    run_lines = normalize_config(running_text, kind="meraki")
    serial = serial_from_host_id(host_id)
    planned = plan_switch_port_rollbacks(sot_lines, run_lines, serial=serial)
    if not planned:
        # Puede haber drift no-MS (firewall, VLAN…). No fingimos éxito.
        raise ValueError(
            "No hay switch-port divergentes para restaurar "
            "(rollback Meraki hoy solo cubre puertos MS)"
        )

    if client is None:
        client = MerakiDashboard(
            settings.meraki_api_key,
            base_url=settings.meraki_base_url,
            max_rps=settings.meraki_max_rps,
            max_requests=settings.meraki_max_requests,
        )
    n = apply_meraki_switch_ports(planned, client=client)
    return f"puertos_restaurados={n}"
