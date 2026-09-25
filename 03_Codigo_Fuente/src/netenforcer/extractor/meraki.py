"""Auditoría de cambios en Cisco Meraki vía Dashboard API.

No usa VPN ni SSH. La key vive en `MERAKI_API_KEY` (`.env`), nunca en el repo.
"""

from __future__ import annotations

import difflib
import json
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import requests

from netenforcer.config.settings import Settings
from netenforcer.config.sot_registry import get_entry

logger = logging.getLogger(__name__)

_CHANGE_KEYS = ("ts", "adminId", "adminEmail", "networkId", "page", "label")


class MerakiApiError(RuntimeError):
    """Error HTTP de la Dashboard API.

    Attributes:
        status: Código HTTP, si existe.
    """

    def __init__(self, message: str, status: Optional[int] = None) -> None:
        super().__init__(message)
        self.status = status


class MerakiDashboard:
    """Cliente mínimo de `GET` sobre `api.meraki.com`.

    Args:
        api_key: Key del dashboard.
        base_url: Prefijo `/api/v1`.
        session: Sesión `requests` (inyectable en tests).
        timeout: Segundos por request.
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.meraki.com/api/v1",
        session: Optional[requests.Session] = None,
        timeout: int = 30,
    ) -> None:
        if not api_key.strip():
            raise MerakiApiError("Falta MERAKI_API_KEY en el entorno")
        self._base = base_url.rstrip("/")
        self._timeout = timeout
        self._session = session or requests.Session()
        self._session.headers.update(
            {
                "X-Cisco-Meraki-API-Key": api_key.strip(),
                "Accept": "application/json",
            }
        )

    def get(self, path: str, params: Optional[dict[str, Any]] = None) -> Any:
        """GET con paginación `Link: rel=next` y reintento ante HTTP 429.

        Args:
            path: Ruta absoluta (`https://...`) o relativa (`/organizations`).
            params: Query string solo en la primera página.

        Returns:
            JSON decodificado. Si hay varias páginas, una lista concatenada.

        Raises:
            MerakiApiError: Si la API responde 4xx/5xx (salvo 429 reintentado).
        """
        url = path if path.startswith("http") else f"{self._base}{path}"
        pages: list[Any] = []
        query = params
        while url:
            response = self._request(url, query)
            query = None
            body = response.json()
            if isinstance(body, list):
                pages.extend(body)
            else:
                return body
            url = response.links.get("next", {}).get("url")
        return pages

    def get_optional(self, path: str) -> Any:
        """GET que convierte 400/404 en `None` (red sin esa función).

        Args:
            path: Ruta relativa.

        Returns:
            JSON o None.
        """
        try:
            return self.get(path)
        except MerakiApiError as exc:
            if exc.status in (400, 404):
                logger.info("Meraki omitido %s (HTTP %s)", path, exc.status)
                return None
            raise

    def _request(self, url: str, params: Optional[dict[str, Any]]) -> requests.Response:
        """Un GET, con un reintento si Meraki pide esperar.

        Args:
            url: URL completa.
            params: Query o None.

        Returns:
            Respuesta exitosa.

        Raises:
            MerakiApiError: Error HTTP distinto de un 429 ya reintentado.
        """
        for attempt in (1, 2):
            response = self._session.get(url, params=params, timeout=self._timeout)
            if response.status_code == 429 and attempt == 1:
                wait = int(response.headers.get("Retry-After", "1"))
                logger.warning("Meraki 429, esperando %ss", wait)
                time.sleep(wait)
                continue
            if response.status_code >= 400:
                raise MerakiApiError(
                    f"Meraki HTTP {response.status_code} en {url.split('?')[0]}",
                    status=response.status_code,
                )
            return response
        raise MerakiApiError(f"Meraki sin respuesta valida en {url}")


def collect_snapshot(client: MerakiDashboard, timespan_seconds: int = 86400) -> dict[str, Any]:
    """Arma un snapshot JSON de organizaciones, MX y change log.

    Args:
        client: Cliente ya autenticado.
        timespan_seconds: Ventana del change log.

    Returns:
        Diccionario serializable.
    """
    organizations = client.get("/organizations")
    if isinstance(organizations, dict):
        organizations = [organizations]
    snapshot_orgs: list[dict[str, Any]] = []
    for org in organizations:
        org_id = str(org["id"])
        networks = client.get(f"/organizations/{org_id}/networks")
        appliances = []
        for network in networks:
            if "appliance" not in (network.get("productTypes") or []):
                continue
            net_id = network["id"]
            appliances.append(
                {
                    "id": net_id,
                    "name": network.get("name"),
                    "vlans": client.get_optional(f"/networks/{net_id}/appliance/vlans"),
                    "l3_firewall_rules": client.get_optional(
                        f"/networks/{net_id}/appliance/firewall/l3FirewallRules"
                    ),
                    "site_to_site_vpn": client.get_optional(
                        f"/networks/{net_id}/appliance/vpn/siteToSiteVpn"
                    ),
                }
            )
        raw_changes = client.get_optional(
            f"/organizations/{org_id}/configurationChanges?timespan={timespan_seconds}&perPage=100"
        )
        change_log_available = isinstance(raw_changes, list)
        changes = raw_changes if change_log_available else []
        devices = client.get(f"/organizations/{org_id}/devices")
        snapshot_orgs.append(
            {
                "id": org_id,
                "name": org.get("name"),
                "devices": [
                    {
                        "serial": device.get("serial"),
                        "model": device.get("model"),
                        "name": device.get("name"),
                        "networkId": device.get("networkId"),
                        "firmware": device.get("firmware"),
                    }
                    for device in devices
                ],
                "appliance_networks": appliances,
                "configuration_changes": changes,
                "change_log_available": change_log_available,
            }
        )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "organizations": snapshot_orgs,
    }


def _config_view(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Parte comparable del snapshot, sin el change log ni la hora.

    Args:
        snapshot: Salida de `collect_snapshot`.

    Returns:
        Solo dispositivos y config de appliances.
    """
    orgs = []
    for org in snapshot.get("organizations", []):
        orgs.append(
            {
                "id": org.get("id"),
                "devices": org.get("devices"),
                "appliance_networks": org.get("appliance_networks"),
            }
        )
    return {"organizations": orgs}


def _change_id(change: dict[str, Any]) -> tuple[str, ...]:
    """Clave estable de un evento del change log.

    Args:
        change: Ítem de `configurationChanges`.

    Returns:
        Tupla de campos identificadores.
    """
    return tuple(str(change.get(key, "")) for key in _CHANGE_KEYS)


def diff_snapshots(
    previous: Optional[dict[str, Any]],
    current: dict[str, Any],
) -> dict[str, Any]:
    """Compara dos snapshots.

    Args:
        previous: Snapshot anterior, o None si es la primera corrida.
        current: Snapshot recién bajado.

    Returns:
        `has_changes`, `config_changed` y eventos nuevos del change log.
    """
    if previous is None:
        return {"has_changes": False, "config_changed": False, "new_events": [], "baseline": True}
    old_ids = {
        _change_id(item)
        for org in previous.get("organizations", [])
        for item in org.get("configuration_changes", [])
    }
    new_events = [
        item
        for org in current.get("organizations", [])
        for item in org.get("configuration_changes", [])
        if _change_id(item) not in old_ids
    ]
    config_changed = _config_view(previous) != _config_view(current)
    return {
        "has_changes": config_changed or bool(new_events),
        "config_changed": config_changed,
        "new_events": new_events,
        "baseline": False,
    }


def snapshot_to_text(snapshot: dict[str, Any]) -> str:
    """Vuelca el snapshot a líneas estables, tipo running-config.

    Args:
        snapshot: Salida de `collect_snapshot`.

    Returns:
        Texto terminado en salto de línea.
    """
    lines: list[str] = []
    for org in snapshot.get("organizations", []):
        lines.append(f"organization {org.get('name')}")
        devices = sorted(org.get("devices") or [], key=lambda item: str(item.get("name") or ""))
        for device in devices:
            lines.append(
                f"device {device.get('name')} model {device.get('model')} serial {device.get('serial')}"
            )
        for net in org.get("appliance_networks") or []:
            lines.append(f"network {net.get('name')}")
            vlans = net.get("vlans") if isinstance(net.get("vlans"), list) else []
            for vlan in sorted(vlans, key=lambda item: item.get("id") or 0):
                lines.append(f"vlan {vlan.get('id')}")
                lines.append(f" name {vlan.get('name')}")
                lines.append(f" subnet {vlan.get('subnet')}")
                if vlan.get("applianceIp"):
                    lines.append(f" appliance-ip {vlan.get('applianceIp')}")
            firewall = net.get("l3_firewall_rules")
            rules = firewall.get("rules") if isinstance(firewall, dict) else None
            for rule in rules or []:
                comment = rule.get("comment") or ""
                lines.append(
                    "firewall "
                    f"{rule.get('policy')} {rule.get('protocol')} "
                    f"{rule.get('srcCidr')}:{rule.get('srcPort')} -> "
                    f"{rule.get('destCidr')}:{rule.get('destPort')} {comment}".rstrip()
                )
            vpn = net.get("site_to_site_vpn")
            if isinstance(vpn, dict) and vpn.get("mode"):
                lines.append(f"vpn mode {vpn.get('mode')}")
    return "\n".join(lines) + "\n"


def text_diff(approved: str, current_text: str) -> str:
    """Diff unificado entre la SoT y el texto recién extraído.

    Args:
        approved: Configuración aprobada (archivo en Git).
        current_text: Volcado actual del equipo.

    Returns:
        Diff unificado, o cadena vacía si las líneas coinciden.
    """
    old_lines = approved.splitlines()
    new_lines = current_text.splitlines()
    if old_lines == new_lines:
        return ""
    return "\n".join(
        difflib.unified_diff(
            old_lines, new_lines, fromfile="sot", tofile="equipo", lineterm=""
        )
    )


def config_line_diff(previous: dict[str, Any], current: dict[str, Any]) -> str:
    """Diff unificado entre el texto anterior y el actual.

    Args:
        previous: Snapshot previo.
        current: Snapshot nuevo.

    Returns:
        Diff unificado, o cadena vacía si el texto es igual.
    """
    old_lines = snapshot_to_text(previous).splitlines()
    new_lines = snapshot_to_text(current).splitlines()
    return "\n".join(
        difflib.unified_diff(old_lines, new_lines, fromfile="anterior", tofile="actual", lineterm="")
    )


def render_report(
    current: dict[str, Any],
    diff: dict[str, Any],
    output_path: Path,
    config_text: str = "",
    line_diff: str = "",
) -> str:
    """Texto en español para la CLI.

    Args:
        current: Snapshot actual.
        diff: Resultado de `diff_snapshots`.
        output_path: Dónde quedó el JSON.

    Returns:
        Informe de varias líneas.
    """
    lines = [f"Snapshot Meraki guardado en {output_path}"]
    for org in current.get("organizations", []):
        lines.append(f"Organizacion: {org.get('name')} ({org.get('id')})")
        for device in org.get("devices", []):
            lines.append(
                f"  - {device.get('name') or device.get('serial')} "
                f"{device.get('model')} serial={device.get('serial')}"
            )
    if any(not org.get("change_log_available", True) for org in current.get("organizations", [])):
        lines.append(
            "El change log de la organizacion no esta disponible con esta key "
            "(HTTP 404). La comparacion usa la config: equipos, VLAN, firewall y VPN."
        )
    compared_to_sot = diff.get("compared_to") == "sot"
    if diff.get("baseline"):
        lines.append("Primera corrida: queda como base. La proxima avisara si hay cambios.")
    elif not diff["has_changes"]:
        if compared_to_sot:
            lines.append("Sin cambios respecto al Source of Truth.")
        else:
            lines.append("Sin cambios respecto al snapshot anterior.")
    else:
        if diff["config_changed"]:
            if compared_to_sot:
                lines.append("CAMBIO: la configuracion no coincide con el Source of Truth.")
            else:
                lines.append(
                    "CAMBIO: la configuracion de appliances no coincide con el snapshot anterior."
                )
        for event in diff["new_events"]:
            lines.append(
                "CAMBIO change log: "
                f"{event.get('ts')} {event.get('adminName') or event.get('adminEmail')} "
                f"{event.get('networkName') or ''} {event.get('page')} — {event.get('label')}"
            )
    if line_diff.strip():
        lines.append("")
        lines.append("--- diff ---")
        lines.append(line_diff.rstrip())
    if config_text.strip():
        lines.append("")
        lines.append("--- config ---")
        lines.append(config_text.rstrip())
    return "\n".join(lines)


@dataclass
class MerakiReport:
    """Resultado de una corrida de auditoría.

    Attributes:
        text: Informe para imprimir.
        has_changes: True si hay drift o eventos nuevos.
        output_path: JSON escrito.
    """

    text: str
    has_changes: bool
    output_path: Path


def pull_and_diff(settings: Settings, timespan_seconds: int = 86400) -> MerakiReport:
    """Descarga Meraki, la compara con la SoT y guarda el extract.

    Si no hay archivo SoT, compara contra el snapshot anterior (comportamiento
    de la primera versión del comando).

    Args:
        settings: Settings con `meraki_api_key`.
        timespan_seconds: Ventana del change log.

    Returns:
        Informe de la corrida.

    Raises:
        MerakiApiError: Si falta la key o la API falla.
    """
    client = MerakiDashboard(settings.meraki_api_key, base_url=settings.meraki_base_url)
    current = collect_snapshot(client, timespan_seconds=timespan_seconds)
    out_dir = settings.extracted_configs_dir / "meraki"
    out_dir.mkdir(parents=True, exist_ok=True)
    latest = out_dir / "latest.json"
    previous: Optional[dict[str, Any]] = None
    if latest.exists():
        previous = json.loads(latest.read_text(encoding="utf-8"))
    diff = diff_snapshots(previous, current)
    config_text = snapshot_to_text(current)
    entry = get_entry("meraki")
    sot_path = entry.resolve(settings) if entry is not None else None
    sot_text = ""
    if sot_path is not None and sot_path.is_file():
        sot_text = sot_path.read_text(encoding="utf-8")
    if sot_text:
        line_diff = text_diff(sot_text, config_text)
        diff["config_changed"] = bool(line_diff.strip())
        diff["has_changes"] = diff["config_changed"] or bool(diff["new_events"])
        diff["baseline"] = False
        diff["compared_to"] = "sot"
    else:
        line_diff = ""
        if previous and diff["config_changed"]:
            line_diff = config_line_diff(previous, current)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    stamped = out_dir / f"meraki_{stamp}.json"
    payload = json.dumps(current, indent=2, ensure_ascii=False)
    latest.write_text(payload, encoding="utf-8")
    stamped.write_text(payload, encoding="utf-8")
    text_path = out_dir / "latest.txt"
    text_path.write_text(config_text, encoding="utf-8")
    (out_dir / f"meraki_{stamp}.txt").write_text(config_text, encoding="utf-8")
    # Mismo nombre que el resto de extracts, para el diff del pipeline.
    (settings.extracted_configs_dir / f"meraki_{stamp}.txt").write_text(
        config_text, encoding="utf-8"
    )
    text = render_report(current, diff, latest, config_text=config_text, line_diff=line_diff)
    logger.info("Meraki snapshot %s cambios=%s", latest, diff["has_changes"])
    return MerakiReport(text=text, has_changes=bool(diff["has_changes"]), output_path=latest)
