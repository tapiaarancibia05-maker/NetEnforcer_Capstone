"""Rollback Meraki: reaplica SoT vía Dashboard API.

Los hijos del dashboard (`meraki-<serial>`) comparten la SoT canónica `meraki`.
- ``switch-port`` → PUT ``/devices/{serial}/switch/ports/{id}`` (MS).
- ``mx-port`` → PUT ``/networks/{net}/appliance/ports/{n}`` (LAN del MX).
- ``firewall`` (L3) → PUT ``/networks/{net}/appliance/firewall/l3FirewallRules``
  (ruleset completo; sin la «Default rule», que Meraki agrega sola).
- ``firewall-l7`` → PUT ``/networks/{net}/appliance/firewall/l7FirewallRules``.
- ``vlan`` + `` name`` → PUT ``/networks/{net}/appliance/vlans/{id}`` (solo nombre).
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
from netenforcer.extractor.meraki import MerakiDashboard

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

# mx-port 2 enabled trunk vlan None allowed all
_MX_PORT_RE = re.compile(
    r"^mx-port\s+(?P<number>\S+)\s+(?P<enabled>enabled|disabled)\s+(?P<type>\S+)\s+"
    r"vlan\s+(?P<vlan>\S+)\s+allowed\s+(?P<allowed>\S+)\s*$",
    re.IGNORECASE,
)

# firewall allow tcp 10.40.10.0/24:Any -> 10.40.30.0/24:443 LB05 usuarios …
# El comentario puede llevar espacios; CIDR/puerto admiten listas con coma.
_FIREWALL_L3_RE = re.compile(
    r"^firewall\s+(?P<policy>\S+)\s+(?P<protocol>\S+)\s+"
    r"(?P<srcCidr>[^:\s]+):(?P<srcPort>\S+)\s+->\s+"
    r"(?P<destCidr>[^:\s]+):(?P<destPort>\S+)"
    r"(?:\s+(?P<comment>.*))?$",
    re.IGNORECASE,
)
_DEFAULT_L3_COMMENT = "Default rule"

# firewall-l7 deny applicationCategory meraki:layer7/category/8
# firewall-l7 deny host ejemplo.cl
_FIREWALL_L7_RE = re.compile(
    r"^firewall-l7\s+(?P<policy>\S+)\s+(?P<type>\S+)\s+(?P<value>.+)\s*$",
    re.IGNORECASE,
)
_L7_VALUE_AS_ID = frozenset({"application", "applicationcategory"})

# Bloque multi-línea del extract: ``vlan 10`` + `` name …`` (indentado).
_VLAN_ID_RE = re.compile(r"^vlan\s+(?P<id>\d+)\s*$", re.IGNORECASE)
_VLAN_NAME_RE = re.compile(r"^ name\s+(?P<name>.+)\s*$")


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


@dataclass(frozen=True)
class MxPortDesired:
    """Estado deseado de un puerto LAN del MX (``appliance/ports``)."""

    number: int
    enabled: bool
    port_type: str
    vlan: int | None
    allowed_vlans: str | None

    def api_body(self) -> dict[str, Any]:
        """Cuerpo parcial para ``updateNetworkAppliancePort``."""
        body: dict[str, Any] = {
            "enabled": self.enabled,
            "type": self.port_type,
        }
        if self.vlan is not None:
            body["vlan"] = self.vlan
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


def _int_or_none(raw: str) -> int | None:
    if raw.lower() in ("none", "", "null"):
        return None
    try:
        return int(raw)
    except ValueError:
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


def parse_mx_port_line(line: str) -> MxPortDesired | None:
    """Parsea una línea ``mx-port …`` normalizada.

    Args:
        line: Línea del snapshot Meraki.

    Returns:
        ``MxPortDesired`` o None si no coincide.
    """
    match = _MX_PORT_RE.match(line.strip())
    if match is None:
        return None
    number = _int_or_none(match.group("number"))
    if number is None:
        return None
    return MxPortDesired(
        number=number,
        enabled=match.group("enabled").lower() == "enabled",
        port_type=match.group("type").strip(),
        vlan=_int_or_none(match.group("vlan")),
        allowed_vlans=match.group("allowed").strip(),
    )


def _is_firewall_l3_line(line: str) -> bool:
    """True si la línea es regla L3 (no L7)."""
    lowered = line.strip().lower()
    return lowered.startswith("firewall ") and not lowered.startswith("firewall-l7 ")


def parse_firewall_l3_line(line: str) -> dict[str, Any] | None:
    """Parsea una línea ``firewall …`` al cuerpo de la API L3.

    Args:
        line: Línea del snapshot Meraki.

    Returns:
        Dict con campos Dashboard, o None si no coincide.
    """
    match = _FIREWALL_L3_RE.match(line.strip())
    if match is None:
        return None
    comment = (match.group("comment") or "").strip()
    return {
        "policy": match.group("policy").strip(),
        "protocol": match.group("protocol").strip(),
        "srcCidr": match.group("srcCidr").strip(),
        "srcPort": match.group("srcPort").strip(),
        "destCidr": match.group("destCidr").strip(),
        "destPort": match.group("destPort").strip(),
        "comment": comment,
        "syslogEnabled": False,
    }


def _firewall_l3_lines(lines: list[str]) -> list[str]:
    """Líneas L3 del snapshot (orden del extract)."""
    return [line for line in lines if _is_firewall_l3_line(line)]


def _custom_l3_rule_count(firewall_lines: list[str]) -> int:
    """Cuántas reglas L3 no son la Default rule (protegidas ante wipe)."""
    count = 0
    for line in firewall_lines:
        parsed = parse_firewall_l3_line(line)
        if parsed is None:
            continue
        if parsed.get("comment") == _DEFAULT_L3_COMMENT:
            continue
        count += 1
    return count


def plan_l3_firewall_rules(
    sot_lines: list[str],
    running_lines: list[str],
) -> list[dict[str, Any]] | None:
    """Ruleset L3 a PUT si SoT ≠ running; ``None`` si no hay drift L3.

    Omite la «Default rule» del cuerpo (Meraki la vuelve a añadir).

    Args:
        sot_lines: Snapshot SoT normalizado.
        running_lines: Extract normalizado.

    Returns:
        Lista de reglas API, o ``None`` si las líneas L3 coinciden.

    Raises:
        ValueError: Línea ``firewall`` de la SoT no parseable (excepto Default),
            o SoT sin reglas propias mientras el MX sí las tiene (evitar ``rules: []``).
    """
    sot_fw = _firewall_l3_lines(sot_lines)
    run_fw = _firewall_l3_lines(running_lines)
    if sot_fw == run_fw:
        return None
    rules: list[dict[str, Any]] = []
    for line in sot_fw:
        parsed = parse_firewall_l3_line(line)
        if parsed is None:
            raise ValueError(f"No se pudo parsear regla L3 de la SoT: {line!r}")
        if parsed.get("comment") == _DEFAULT_L3_COMMENT:
            continue
        rules.append(parsed)
    # Msg 30: no mandar rules:[] si el MX tiene segmentación real.
    if not rules and _custom_l3_rule_count(run_fw) > 0:
        raise ValueError(
            "Rollback L3 bloqueado: la SoT no define reglas firewall y el MX sí las "
            "tiene; enviar rules:[] borraría la segmentación. Actualiza la SoT "
            "antes de reintentar."
        )
    return rules


def parse_firewall_l7_line(line: str) -> dict[str, Any] | None:
    """Parsea ``firewall-l7 …`` al cuerpo de la API L7.

    Args:
        line: Línea del snapshot Meraki.

    Returns:
        Dict con ``policy``, ``type`` y ``value`` (str o ``{"id": …}``), o None.
    """
    match = _FIREWALL_L7_RE.match(line.strip())
    if match is None:
        return None
    policy = match.group("policy").strip()
    rule_type = match.group("type").strip()
    value_raw = match.group("value").strip()
    if rule_type.lower() in _L7_VALUE_AS_ID:
        value: Any = {"id": value_raw}
    else:
        value = value_raw
    return {"policy": policy, "type": rule_type, "value": value}


def _firewall_l7_lines(lines: list[str]) -> list[str]:
    """Líneas L7 del snapshot (orden del extract)."""
    return [line for line in lines if line.strip().lower().startswith("firewall-l7 ")]


def plan_l7_firewall_rules(
    sot_lines: list[str],
    running_lines: list[str],
) -> list[dict[str, Any]] | None:
    """Ruleset L7 a PUT si SoT ≠ running; ``None`` si no hay drift L7.

    Args:
        sot_lines: Snapshot SoT normalizado.
        running_lines: Extract normalizado.

    Returns:
        Lista de reglas API, o ``None`` si las líneas L7 coinciden.

    Raises:
        ValueError: Línea ``firewall-l7`` de la SoT no parseable, o SoT sin
            reglas L7 mientras el MX sí las tiene (evitar ``rules: []``).
    """
    sot_fw = _firewall_l7_lines(sot_lines)
    run_fw = _firewall_l7_lines(running_lines)
    if sot_fw == run_fw:
        return None
    rules: list[dict[str, Any]] = []
    for line in sot_fw:
        parsed = parse_firewall_l7_line(line)
        if parsed is None:
            raise ValueError(f"No se pudo parsear regla L7 de la SoT: {line!r}")
        rules.append(parsed)
    # Msg 30: no mandar rules:[] si el MX tiene bloqueos L7.
    if not rules and run_fw:
        raise ValueError(
            "Rollback L7 bloqueado: la SoT no define reglas firewall-l7 y el MX sí "
            "las tiene; enviar rules:[] borraría los bloqueos L7. Actualiza la SoT "
            "antes de reintentar."
        )
    return rules


def parse_vlan_name_map(lines: list[str]) -> dict[int, str]:
    """Mapa ``vlan_id`` → nombre desde bloques multi-línea del extract.

    Args:
        lines: Snapshot Meraki normalizado (conserva `` name`` indentado).

    Returns:
        Solo VLANs que traen línea `` name``.
    """
    names: dict[int, str] = {}
    current_id: int | None = None
    for line in lines:
        id_match = _VLAN_ID_RE.match(line)
        if id_match is not None:
            current_id = int(id_match.group("id"))
            continue
        name_match = _VLAN_NAME_RE.match(line)
        if name_match is not None and current_id is not None:
            names[current_id] = name_match.group("name").strip()
            continue
        # Otra propiedad del bloque (subnet, dhcp, …) o línea de otro tipo.
        if not line.startswith(" ") and not line.startswith("\t"):
            current_id = None
    return names


def plan_vlan_name_rollbacks(
    sot_lines: list[str],
    running_lines: list[str],
) -> list[tuple[int, str]]:
    """VLANs cuyo nombre en running ≠ SoT (solo rename; no crea ni borra).

    Args:
        sot_lines: Snapshot SoT normalizado.
        running_lines: Extract normalizado.

    Returns:
        Lista ``(vlan_id, nombre_sot)`` a PUT.
    """
    sot_names = parse_vlan_name_map(sot_lines)
    run_names = parse_vlan_name_map(running_lines)
    planned: list[tuple[int, str]] = []
    for vlan_id, sot_name in sorted(sot_names.items()):
        run_name = run_names.get(vlan_id)
        if run_name is not None and run_name != sot_name:
            planned.append((vlan_id, sot_name))
    return planned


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


def _mx_ports_by_number(lines: list[str]) -> dict[int, MxPortDesired]:
    """Mapa número de puerto MX → estado deseado."""
    out: dict[int, MxPortDesired] = {}
    for line in lines:
        port = parse_mx_port_line(line)
        if port is not None:
            out[port.number] = port
    return out


def _name_for_serial(lines: list[str], serial: str) -> str | None:
    """Nombre del equipo con ese serial en el snapshot."""
    device = devices_by_serial(lines).get(serial.upper())
    return device.name if device is not None else None


def _is_mx_serial(lines: list[str], serial: str) -> bool:
    """True si el serial corresponde a un appliance MX en el snapshot."""
    device = devices_by_serial(lines).get(serial.upper())
    if device is None:
        return False
    return str(device.model or "").upper().startswith("MX")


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
        device_name = _name_for_serial(running_lines, serial) or _name_for_serial(sot_lines, serial)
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
            raise ValueError(f"No hay serial para el switch '{desired.device_name}' en el extract")
        planned.append((device_serial, desired))
    return planned


def plan_mx_port_rollbacks(
    sot_lines: list[str],
    running_lines: list[str],
) -> list[MxPortDesired]:
    """Puertos LAN del MX a restaurar donde SoT ≠ running.

    Args:
        sot_lines: Snapshot SoT normalizado.
        running_lines: Extract normalizado.

    Returns:
        Lista de ``MxPortDesired`` divergentes.
    """
    sot_ports = _mx_ports_by_number(sot_lines)
    run_ports = _mx_ports_by_number(running_lines)
    planned: list[MxPortDesired] = []
    for number, desired in sorted(sot_ports.items()):
        current = run_ports.get(number)
        if current is not None and current == desired:
            continue
        planned.append(desired)
    return planned


def apply_meraki_switch_ports(
    planned: list[tuple[str, SwitchPortDesired]],
    *,
    client: MerakiDashboard,
) -> int:
    """Aplica los PUTs de puerto MS. Devuelve cuántos se enviaron.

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
            "Meraki rollback puerto MS %s/%s → enabled=%s",
            serial,
            desired.port_id,
            desired.enabled,
        )
        client.put(path, body)
    return len(planned)


def apply_meraki_mx_ports(
    planned: list[MxPortDesired],
    *,
    client: MerakiDashboard,
    network_id: str,
) -> int:
    """Aplica los PUTs de puerto LAN del MX. Devuelve cuántos se enviaron.

    Args:
        planned: Salida de ``plan_mx_port_rollbacks``.
        client: Cliente Dashboard.
        network_id: Id de red Meraki (``L_…``).

    Returns:
        Cantidad de puertos actualizados.

    Raises:
        ValueError: Si falta ``network_id``.
    """
    if not network_id.strip():
        raise ValueError(
            "Falta MERAKI_NETWORK_ID para rollback de mx-port "
            "(puertos LAN del MX son por red, no por serial)"
        )
    for desired in planned:
        path = f"/networks/{network_id}/appliance/ports/{desired.number}"
        body = desired.api_body()
        logger.info(
            "Meraki rollback mx-port %s → enabled=%s",
            desired.number,
            desired.enabled,
        )
        client.put(path, body)
    return len(planned)


def apply_meraki_l3_firewall(
    rules: list[dict[str, Any]],
    *,
    client: MerakiDashboard,
    network_id: str,
) -> int:
    """PUT del ruleset L3 completo. Devuelve cuántas reglas se enviaron.

    Args:
        rules: Salida de ``plan_l3_firewall_rules`` (sin Default rule).
        client: Cliente Dashboard.
        network_id: Id de red Meraki (``L_…``).

    Returns:
        Cantidad de reglas en el cuerpo.

    Raises:
        ValueError: Si falta ``network_id``.
    """
    if not network_id.strip():
        raise ValueError(
            "Falta MERAKI_NETWORK_ID para rollback del firewall L3 "
            "(las reglas son por red, no por serial)"
        )
    path = f"/networks/{network_id}/appliance/firewall/l3FirewallRules"
    logger.info("Meraki rollback firewall L3 → %s reglas", len(rules))
    client.put(path, {"rules": rules})
    return len(rules)


def apply_meraki_l7_firewall(
    rules: list[dict[str, Any]],
    *,
    client: MerakiDashboard,
    network_id: str,
) -> int:
    """PUT del ruleset L7 completo. Devuelve cuántas reglas se enviaron.

    Args:
        rules: Salida de ``plan_l7_firewall_rules``.
        client: Cliente Dashboard.
        network_id: Id de red Meraki (``L_…``).

    Returns:
        Cantidad de reglas en el cuerpo.

    Raises:
        ValueError: Si falta ``network_id``.
    """
    if not network_id.strip():
        raise ValueError(
            "Falta MERAKI_NETWORK_ID para rollback del firewall L7 "
            "(las reglas son por red, no por serial)"
        )
    path = f"/networks/{network_id}/appliance/firewall/l7FirewallRules"
    logger.info("Meraki rollback firewall L7 → %s reglas", len(rules))
    client.put(path, {"rules": rules})
    return len(rules)


def apply_meraki_vlan_names(
    planned: list[tuple[int, str]],
    *,
    client: MerakiDashboard,
    network_id: str,
) -> int:
    """PUT del nombre SoT en cada VLAN divergente.

    Args:
        planned: Lista ``(vlan_id, nombre)`` de ``plan_vlan_name_rollbacks``.
        client: Cliente Dashboard.
        network_id: Id de red Meraki (``L_…``).

    Returns:
        Cantidad de VLANs actualizadas.

    Raises:
        ValueError: Si falta ``network_id``.
    """
    if not network_id.strip():
        raise ValueError(
            "Falta MERAKI_NETWORK_ID para rollback de nombre de VLAN "
            "(las VLAN son por red, no por serial)"
        )
    for vlan_id, name in planned:
        path = f"/networks/{network_id}/appliance/vlans/{vlan_id}"
        logger.info("Meraki rollback vlan %s → name=%s", vlan_id, name)
        client.put(path, {"name": name})
    return len(planned)


def _log_simulated_puts(
    planned_ms: list[tuple[str, SwitchPortDesired]],
    planned_mx: list[MxPortDesired],
    planned_l3: list[dict[str, Any]] | None,
    planned_l7: list[dict[str, Any]] | None,
    planned_vlans: list[tuple[int, str]],
    *,
    network_id: str,
) -> None:
    """Registra en log qué PUT se enviarían sin tocar la API (Msg 30)."""
    for serial, desired in planned_ms:
        logger.info(
            "SIMULAR PUT /devices/%s/switch/ports/%s → %s",
            serial,
            desired.port_id,
            desired.api_body(),
        )
    for desired in planned_mx:
        logger.info(
            "SIMULAR PUT /networks/%s/appliance/ports/%s → %s",
            network_id,
            desired.number,
            desired.api_body(),
        )
    if planned_l3 is not None:
        logger.info(
            "SIMULAR PUT /networks/%s/appliance/firewall/l3FirewallRules → %s reglas",
            network_id,
            len(planned_l3),
        )
    if planned_l7 is not None:
        logger.info(
            "SIMULAR PUT /networks/%s/appliance/firewall/l7FirewallRules → %s reglas",
            network_id,
            len(planned_l7),
        )
    for vlan_id, name in planned_vlans:
        logger.info(
            "SIMULAR PUT /networks/%s/appliance/vlans/%s → name=%s",
            network_id,
            vlan_id,
            name,
        )


def apply_meraki_sot(
    host_id: str,
    sot_text: str,
    running_text: str,
    *,
    settings: Settings | None = None,
    client: MerakiDashboard | None = None,
    simulate: bool = False,
) -> str:
    """Restaura puertos MS/MX, firewall L3/L7 y nombres de VLAN vía API.

    El extract + diff de **todos** los equipos lo hace ``apply_rollback``
    con ``run_pipeline`` tras aplicar, para no duplicar el pull Meraki.

    Args:
        host_id: ``meraki`` o ``meraki-<serial>``.
        sot_text: Contenido del archivo SoT.
        running_text: Texto del último extract (``snapshot_to_text``).
        settings: Settings con API key / network id.
        client: Cliente inyectable (tests).
        simulate: Si True, calcula el plan y lo registra en log sin PUT (Msg 30).

    Returns:
        Detalle corto (p. ej. ``puertos_ms=1 … l7_rules=2 vlan_names=1``).
        Con ``simulate=True`` el detalle empieza por ``SIMULATE ``.

    Raises:
        MerakiApiError: Fallo HTTP.
        ValueError: Sin recursos aplicables, serial desconocido o ruleset vacío
            bloqueado (Msg 30).
    """
    settings = settings or get_settings()
    sot_lines = normalize_config(sot_text, kind="meraki")
    run_lines = normalize_config(running_text, kind="meraki")
    serial = serial_from_host_id(host_id)

    planned_ms: list[tuple[str, SwitchPortDesired]] = []
    planned_mx: list[MxPortDesired] = []
    planned_l3: list[dict[str, Any]] | None = None
    planned_l7: list[dict[str, Any]] | None = None
    planned_vlans: list[tuple[int, str]] = []
    network_scoped = False
    if serial is None:
        planned_ms = plan_switch_port_rollbacks(sot_lines, run_lines)
        planned_mx = plan_mx_port_rollbacks(sot_lines, run_lines)
        network_scoped = True
    elif _is_mx_serial(run_lines + sot_lines, serial):
        # Hijo MX: LAN del appliance y firewall/VLAN son de la red (no por serial).
        planned_mx = plan_mx_port_rollbacks(sot_lines, run_lines)
        network_scoped = True
    else:
        planned_ms = plan_switch_port_rollbacks(sot_lines, run_lines, serial=serial)

    if network_scoped:
        planned_l3 = plan_l3_firewall_rules(sot_lines, run_lines)
        planned_l7 = plan_l7_firewall_rules(sot_lines, run_lines)
        planned_vlans = plan_vlan_name_rollbacks(sot_lines, run_lines)

    if (
        not planned_ms
        and not planned_mx
        and planned_l3 is None
        and planned_l7 is None
        and not planned_vlans
    ):
        raise ValueError(
            "No hay switch-port, mx-port, firewall L3/L7 ni rename de VLAN "
            "divergentes para restaurar (rollback L2 lab pendiente)"
        )

    n_ms = len(planned_ms)
    n_mx = len(planned_mx)
    n_l3 = len(planned_l3) if planned_l3 is not None else 0
    n_l7 = len(planned_l7) if planned_l7 is not None else 0
    n_vlan = len(planned_vlans)
    detail = (
        f"puertos_ms={n_ms} mx_ports={n_mx} l3_rules={n_l3} " f"l7_rules={n_l7} vlan_names={n_vlan}"
    )

    if simulate:
        _log_simulated_puts(
            planned_ms,
            planned_mx,
            planned_l3,
            planned_l7,
            planned_vlans,
            network_id=settings.meraki_network_id or "(sin-network-id)",
        )
        logger.info("Simulación Meraki terminada (sin PUT): %s", detail)
        return f"SIMULATE {detail}"

    if client is None:
        client = MerakiDashboard(
            settings.meraki_api_key,
            base_url=settings.meraki_base_url,
            max_rps=settings.meraki_max_rps,
            max_requests=settings.meraki_max_requests,
        )
    if planned_ms:
        apply_meraki_switch_ports(planned_ms, client=client)
    if planned_mx:
        apply_meraki_mx_ports(
            planned_mx,
            client=client,
            network_id=settings.meraki_network_id,
        )
    if planned_l3 is not None:
        apply_meraki_l3_firewall(
            planned_l3,
            client=client,
            network_id=settings.meraki_network_id,
        )
    if planned_l7 is not None:
        apply_meraki_l7_firewall(
            planned_l7,
            client=client,
            network_id=settings.meraki_network_id,
        )
    if planned_vlans:
        apply_meraki_vlan_names(
            planned_vlans,
            client=client,
            network_id=settings.meraki_network_id,
        )
    return detail
