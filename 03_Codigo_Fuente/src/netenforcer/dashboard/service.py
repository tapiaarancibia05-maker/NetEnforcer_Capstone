"""Lógica del dashboard: mapea inventario + SoT + extracts a equipos y diffs."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import yaml

from netenforcer.config.settings import Settings, get_settings
from netenforcer.config.sot_registry import get_entry, iter_entries
from netenforcer.diff_engine.lcs import line_opcodes
from netenforcer.diff_engine.meraki_devices import (
    devices_by_serial,
    is_meraki_access_point,
    meraki_role_for_model,
    parse_meraki_devices,
    project_meraki_for_device,
    project_meraki_shared_network,
    strip_meraki_ap_device_lines,
)
from netenforcer.diff_engine.normalize import normalize_config

logger = logging.getLogger(__name__)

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
    """Equipo del inventario con drift, diff y proyección SoT/running."""

    id: str
    ip: str
    type: str
    role: str
    status: str
    last_check: str | None
    diff: list[DiffLine] = field(default_factory=list)
    # Baseline aprobada (normalizada) y extract proyectado — pestaña Source of Truth.
    sot_lines: list[str] = field(default_factory=list)
    running_lines: list[str] = field(default_factory=list)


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


def _diff_from_opcodes(opcodes: list[tuple[str, str]]) -> list[DiffLine]:
    return [DiffLine(type=_OP_TO_DIFF_TYPE[op], text=line) for op, line in opcodes]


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

    sot_lines = normalize_config(sot_path.read_text(encoding="utf-8"), kind=entry.kind)
    if entry.kind == "meraki":
        # Los AP no se registran en la SoT: no deben generar drift de red.
        sot_lines = strip_meraki_ap_device_lines(sot_lines)
    extract_path = _latest_extract(settings.extracted_configs_dir, name)
    if extract_path is None:
        return DeviceDetail(
            id=name,
            ip=ip,
            type=device_type,
            role=role,
            status="no-data",
            last_check=None,
            sot_lines=sot_lines,
        )

    running_lines = normalize_config(extract_path.read_text(encoding="utf-8"), kind=entry.kind)
    if entry.kind == "meraki":
        running_lines = strip_meraki_ap_device_lines(running_lines)
    opcodes = line_opcodes(sot_lines, running_lines)
    diff = _diff_from_opcodes(opcodes)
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
        sot_lines=sot_lines,
        running_lines=running_lines,
    )


def _meraki_status_by_serial(settings: Settings) -> dict[str, str]:
    """Mapa serial→online|offline desde ``meraki/latest.json`` (API statuses)."""
    path = settings.extracted_configs_dir / "meraki" / "latest.json"
    out: dict[str, str] = {}
    try:
        snap = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        logger.debug("Sin latest.json Meraki para estados AP: %s", exc)
        return out
    for org in snap.get("organizations") or []:
        for device in org.get("devices") or []:
            if not isinstance(device, dict):
                continue
            serial = str(device.get("serial") or "").strip().upper()
            if not serial:
                continue
            raw = str(device.get("status") or "").strip().lower()
            if raw in ("online", "alerting"):
                out[serial] = "online"
            elif raw in ("offline", "dormant"):
                out[serial] = "offline"
            elif raw:
                # Otros estados Meraki → tratar como no reachable para el NOC.
                out[serial] = "offline"
    return out


def _build_meraki_child_devices(settings: Settings) -> list[DeviceDetail]:
    """Un DeviceDetail por serial visto en el extract Meraki.

    MX/MS: proyección SoT (red + equipo) y diff LCS.
    AP (MR/CW): **sin SoT** — solo estado ``online`` / ``offline`` de la API.
    """
    entry = get_entry("meraki", settings)
    if entry is None:
        return []
    sot_path = entry.resolve(settings)
    extract_path = _latest_extract(settings.extracted_configs_dir, "meraki")
    if extract_path is None or not sot_path.is_file():
        return []

    sot_lines = strip_meraki_ap_device_lines(
        normalize_config(sot_path.read_text(encoding="utf-8"), kind="meraki")
    )
    running_lines = normalize_config(extract_path.read_text(encoding="utf-8"), kind="meraki")
    approved = devices_by_serial(sot_lines)
    last_check = datetime.fromtimestamp(extract_path.stat().st_mtime, tz=timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    ap_status = _meraki_status_by_serial(settings)

    children: list[DeviceDetail] = []
    for device in parse_meraki_devices(running_lines):
        if is_meraki_access_point(device.model):
            presence = ap_status.get(device.serial.upper(), "offline")
            children.append(
                DeviceDetail(
                    id=device.device_id,
                    ip=device.serial,
                    type=f"Cisco Meraki {device.model}",
                    role=meraki_role_for_model(device.model),
                    status=presence,
                    last_check=last_check,
                    diff=[],
                    sot_lines=[],
                    running_lines=[f"status {presence}"],
                )
            )
            continue

        sot_dev = approved.get(device.serial.upper())
        sot_proj = (
            project_meraki_for_device(sot_lines, sot_dev)
            if sot_dev is not None
            else project_meraki_shared_network(sot_lines)
        )
        run_proj = project_meraki_for_device(running_lines, device)
        opcodes = line_opcodes(sot_proj, run_proj)
        diff = _diff_from_opcodes(opcodes)
        has_drift = any(d.type != "unchanged" for d in diff) or sot_dev is None
        children.append(
            DeviceDetail(
                id=device.device_id,
                ip=device.serial,
                type=f"Cisco Meraki {device.model}",
                role=meraki_role_for_model(device.model),
                status="drift" if has_drift else "sync",
                last_check=last_check,
                diff=diff,
                sot_lines=sot_proj,
                running_lines=run_proj,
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
