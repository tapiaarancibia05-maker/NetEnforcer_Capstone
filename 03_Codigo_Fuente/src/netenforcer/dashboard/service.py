"""Lógica del dashboard: mapea inventario + SoT + extracts a equipos y diffs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import yaml

from netenforcer.config.settings import Settings, get_settings
from netenforcer.config.sot_registry import get_entry, iter_entries
from netenforcer.diff_engine.lcs import line_opcodes
from netenforcer.diff_engine.meraki_devices import (
    devices_by_serial,
    lines_for_device,
    parse_meraki_devices,
)
from netenforcer.diff_engine.normalize import normalize_config

_GROUP_LABELS = {
    "frr": "FRR (Linux)",
    "srlinux": "Nokia SR Linux",
    "alpine": "Host Linux",
    "firewall": "Firewall Linux",
    "l2switch": "Switch L2 (bridge Linux)",
    "meraki": "Cisco Meraki MX",
}

_OP_TO_DIFF_TYPE = {"equal": "unchanged", "insert": "added", "delete": "removed"}


@dataclass
class DiffLine:
    """Una línea del visor de diff, ya clasificada para la UI."""

    type: str
    text: str


@dataclass
class DeviceDetail:
    """Equipo del inventario con su estado de drift y diff completo."""

    id: str
    ip: str
    type: str
    role: str
    status: str
    last_check: str | None
    diff: list[DiffLine] = field(default_factory=list)


def _load_hosts(settings: Settings) -> dict:
    """Lee `hosts.yaml` sin pasar por Nornir (el dashboard solo lee, no conecta)."""
    hosts_path = settings.nornir_inventory_dir / "hosts.yaml"
    if not hosts_path.is_file():
        return {}
    return yaml.safe_load(hosts_path.read_text(encoding="utf-8")) or {}


def _latest_extract(output_dir: Path, host_name: str) -> Path | None:
    """El extract más reciente de un host, o None si no hay ninguno."""
    if host_name == "meraki":
        latest = output_dir / "meraki" / "latest.txt"
        if latest.is_file():
            return latest
    if not output_dir.is_dir():
        return None
    matches = sorted(output_dir.glob(f"{host_name}_*.txt"))
    return matches[-1] if matches else None


def _device_type(groups: list[str]) -> str:
    for group in groups:
        if group in _GROUP_LABELS:
            return _GROUP_LABELS[group]
    return groups[0] if groups else "desconocido"


def _build_device(settings: Settings, name: str, host_cfg: dict) -> DeviceDetail | None:
    """Arma un `DeviceDetail`, o None si el host no tiene SoT (no se monitorea)."""
    entry = get_entry(name)
    if entry is None:
        return None
    sot_path = entry.resolve(settings)
    if not sot_path.is_file():
        return None

    groups = host_cfg.get("groups", [])
    ip = host_cfg.get("hostname", "")
    device_type = _device_type(groups)
    if "meraki" in groups:
        role = "MX"
    else:
        role = groups[0].upper() if groups else "Equipo"

    extract_path = _latest_extract(settings.extracted_configs_dir, name)
    if extract_path is None:
        return DeviceDetail(
            id=name, ip=ip, type=device_type, role=role, status="no-data", last_check=None
        )

    sot_lines = normalize_config(sot_path.read_text(encoding="utf-8"), kind=entry.kind)
    running_lines = normalize_config(extract_path.read_text(encoding="utf-8"), kind=entry.kind)
    opcodes = line_opcodes(sot_lines, running_lines)
    diff = [DiffLine(type=_OP_TO_DIFF_TYPE[op], text=line) for op, line in opcodes]
    has_drift = any(d.type != "unchanged" for d in diff)

    last_check = datetime.fromtimestamp(extract_path.stat().st_mtime, tz=timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    return DeviceDetail(
        id=name,
        ip=ip,
        type=device_type,
        role=role,
        status="drift" if has_drift else "sync",
        last_check=last_check,
        diff=diff,
    )


# Líneas del snapshot que ya van al diff propio de un MX/MS (no se reinyectan
# como “drift de red” a todos los hijos).
_MERAKI_DEVICE_OWNED_PREFIXES = (
    "device ",
    "switch-port ",
    "switch-stp ",
    "firewall ",
    "firewall-l7 ",
    "mx-port ",
)


def _is_shared_meraki_network_change(text: str) -> bool:
    """True si el cambio es de red compartida (VLAN, org, etc.), no de un equipo."""
    lowered = text.strip().lower()
    if not lowered:
        return False
    return not any(lowered.startswith(prefix) for prefix in _MERAKI_DEVICE_OWNED_PREFIXES)


def _build_meraki_child_devices(settings: Settings) -> list[DeviceDetail]:
    """Un DeviceDetail por serial visto en el extract Meraki.

    Cada MX/MS tiene su diff propio (puertos, firewall del appliance) y además
    **hereda** el drift de red compartida (VLAN, organization, network…). Así el
    icono de Perimetral/MX refleja VLAN nuevas sin marcar a todos por el puerto
    de otro switch.
    """
    entry = get_entry("meraki", settings)
    if entry is None:
        return []
    sot_path = entry.resolve(settings)
    extract_path = _latest_extract(settings.extracted_configs_dir, "meraki")
    if extract_path is None or not sot_path.is_file():
        return []

    sot_lines = normalize_config(sot_path.read_text(encoding="utf-8"), kind="meraki")
    running_lines = normalize_config(extract_path.read_text(encoding="utf-8"), kind="meraki")
    approved = devices_by_serial(sot_lines)
    last_check = datetime.fromtimestamp(extract_path.stat().st_mtime, tz=timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    network_opcodes = line_opcodes(sot_lines, running_lines)
    shared_network_changes = [
        DiffLine(type=_OP_TO_DIFF_TYPE[op], text=line)
        for op, line in network_opcodes
        if op != "equal" and _is_shared_meraki_network_change(line)
    ]

    children: list[DeviceDetail] = []
    for device in parse_meraki_devices(running_lines):
        sot_dev = approved.get(device.serial.upper())
        # Con su línea `device` van sus puertos (MS) o su firewall y puertos (MX).
        sot_side = (
            [sot_dev.line, *lines_for_device(sot_lines, sot_dev)] if sot_dev is not None else []
        )
        run_side = [device.line, *lines_for_device(running_lines, device)]
        opcodes = line_opcodes(sot_side, run_side)
        device_diff = [
            DiffLine(type=_OP_TO_DIFF_TYPE[op], text=line)
            for op, line in opcodes
            if op != "equal"
        ]
        role = "MS" if device.model.upper().startswith("MS") else "MX"
        device_texts = {d.text for d in device_diff}
        merged = device_diff + [c for c in shared_network_changes if c.text not in device_texts]
        has_drift = bool(merged) or sot_dev is None
        children.append(
            DeviceDetail(
                id=device.device_id,
                ip=device.serial,
                type=f"Cisco Meraki {device.model}",
                role=role,
                status="drift" if has_drift else "sync",
                last_check=last_check,
                diff=merged
                if has_drift
                else [
                    DiffLine(type=_OP_TO_DIFF_TYPE[op], text=line) for op, line in opcodes
                ],
            )
        )
    return children


def list_devices(settings: Settings | None = None) -> list[DeviceDetail]:
    """Equipos con SoT + dispositivos Meraki descubiertos en el último extract."""
    settings = settings or get_settings()
    hosts = _load_hosts(settings)
    monitored = {e.host_id for e in iter_entries()}
    devices = [
        device
        for name, cfg in sorted(hosts.items())
        if name in monitored
        if (device := _build_device(settings, name, cfg or {})) is not None
    ]
    if "meraki" in monitored and all(device.id != "meraki" for device in devices):
        meraki = _build_device(
            settings,
            "meraki",
            {"hostname": "NetEnforcer_Duoc", "groups": ["meraki"]},
        )
        if meraki is not None:
            devices.append(meraki)
    # Hijos Meraki (serial): aparecen solos cuando el snapshot los trae.
    known_ids = {d.id for d in devices}
    for child in _build_meraki_child_devices(settings):
        if child.id not in known_ids:
            devices.append(child)
    return devices


def get_device(device_id: str, settings: Settings | None = None) -> DeviceDetail | None:
    """Un equipo por id (inventario, meraki agregado o hijo por serial)."""
    for device in list_devices(settings):
        if device.id == device_id:
            return device
    return None
