"""Auditoría de cambios en Cisco Meraki vía Dashboard API.

No usa VPN ni SSH. La key vive en `MERAKI_API_KEY` (`.env`), nunca en el repo.
"""

from __future__ import annotations

import difflib
import json
import logging
import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import requests

from netenforcer.config.settings import Settings
from netenforcer.config.sot_registry import get_entry
from netenforcer.diff_engine.normalize import normalize_config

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
    """Cliente mínimo GET/PUT sobre `api.meraki.com`, respetuoso del límite de la org.

    Meraki permite 10 solicitudes/s por organización, compartidas por todas las aplicaciones
    (pipeline, NOC, consola R4, recolector de eventos). Por eso el cliente limita su ritmo
    (`max_rps`), corta paginaciones que se repiten, reintenta los 429 con espera creciente y
    tiene un tope de solicitudes por corrida: nunca consulta sin fin.

    Args:
        api_key: Key del dashboard.
        base_url: Prefijo `/api/v1`.
        session: Sesión `requests` (inyectable en tests).
        timeout: Segundos por request.
        max_rps: Solicitudes por segundo de este cliente (0 = sin límite, solo en tests).
        max_requests: Tope de solicitudes por instancia (una corrida del pipeline).
        max_pages: Tope de páginas por `get`.
        max_attempts: Intentos por solicitud ante HTTP 429.
        user_agent: Identifica la aplicación en API Analytics de Meraki (auditoría del consumo).
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.meraki.com/api/v1",
        session: Optional[requests.Session] = None,
        timeout: int = 30,
        max_rps: float = 5.0,
        max_requests: int = 500,
        max_pages: int = 50,
        max_attempts: int = 5,
        user_agent: str = "NetEnforcer/1.0 (Capstone AFP UNO)",
    ) -> None:
        if not api_key.strip():
            raise MerakiApiError("Falta MERAKI_API_KEY en el entorno")
        self._base = base_url.rstrip("/")
        self._timeout = timeout
        self._intervalo = 1.0 / max_rps if max_rps > 0 else 0.0
        self._max_requests = max_requests
        self._max_pages = max_pages
        self._max_attempts = max_attempts
        self._ultimo = 0.0
        self._sleep = time.sleep
        self.requests_made = 0
        self._session = session or requests.Session()
        self._session.headers.update(
            {
                "X-Cisco-Meraki-API-Key": api_key.strip(),
                "Accept": "application/json",
                "User-Agent": user_agent,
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
        vistas: set[str] = set()
        while url:
            # Meraki a veces devuelve un `next` que apunta a la misma página (configurationChanges
            # con startingAfter = ts del último cambio): sin este corte el bucle no termina.
            if url in vistas or len(vistas) >= self._max_pages:
                logger.warning("Meraki: paginación cortada en %s", url.split("?")[0])
                break
            vistas.add(url)
            response = self._request(url, query)
            query = None
            body = response.json()
            if not isinstance(body, list):
                return body
            nuevos = [item for item in body if item not in pages]
            if pages and not nuevos:
                logger.warning("Meraki: página sin datos nuevos en %s", url.split("?")[0])
                break
            pages.extend(nuevos)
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

    def put(self, path: str, body: dict[str, Any]) -> Any:
        """PUT JSON (p. ej. actualizar puerto de switch).

        Args:
            path: Ruta relativa (`/devices/{serial}/switch/ports/{portId}`).
            body: Cuerpo parcial; Meraki solo cambia los campos enviados.

        Returns:
            JSON de respuesta.

        Raises:
            MerakiApiError: Si la API responde 4xx/5xx (salvo 429 reintentado).
        """
        url = path if path.startswith("http") else f"{self._base}{path}"
        for attempt in range(1, self._max_attempts + 1):
            if self.requests_made >= self._max_requests:
                raise MerakiApiError(
                    f"Meraki: tope de {self._max_requests} solicitudes por corrida alcanzado",
                    status=429,
                )
            self._esperar_turno()
            self.requests_made += 1
            response = self._session.put(url, json=body, timeout=self._timeout)
            if response.status_code == 429 and attempt < self._max_attempts:
                base = float(response.headers.get("Retry-After", "1") or 1)
                wait = min(base * 2 ** (attempt - 1) + random.uniform(0, 0.5), 60.0)
                logger.warning("Meraki PUT 429, esperando %.1fs (intento %s)", wait, attempt)
                self._sleep(wait)
                continue
            if response.status_code >= 400:
                raise MerakiApiError(
                    f"Meraki HTTP {response.status_code} en {url.split('?')[0]}",
                    status=response.status_code,
                )
            if not response.content:
                return None
            return response.json()
        raise MerakiApiError(f"Meraki PUT sin respuesta valida en {url.split('?')[0]}", status=429)

    def _esperar_turno(self) -> None:
        """Espacia las solicitudes para no pasar de `max_rps`."""
        if self._intervalo:
            falta = self._ultimo + self._intervalo - time.monotonic()
            if falta > 0:
                self._sleep(falta)
        self._ultimo = time.monotonic()

    def _request(self, url: str, params: Optional[dict[str, Any]]) -> requests.Response:
        """Un GET con ritmo limitado y reintentos ante 429 (Retry-After con espera creciente).

        Args:
            url: URL completa.
            params: Query o None.

        Returns:
            Respuesta exitosa.

        Raises:
            MerakiApiError: Error HTTP, 429 persistente o tope de solicitudes agotado.
        """
        for attempt in range(1, self._max_attempts + 1):
            if self.requests_made >= self._max_requests:
                raise MerakiApiError(
                    f"Meraki: tope de {self._max_requests} solicitudes por corrida alcanzado",
                    status=429,
                )
            self._esperar_turno()
            self.requests_made += 1
            response = self._session.get(url, params=params, timeout=self._timeout)
            if response.status_code == 429 and attempt < self._max_attempts:
                base = float(response.headers.get("Retry-After", "1") or 1)
                wait = min(base * 2 ** (attempt - 1) + random.uniform(0, 0.5), 60.0)
                logger.warning("Meraki 429, esperando %.1fs (intento %s)", wait, attempt)
                self._sleep(wait)
                continue
            if response.status_code >= 400:
                raise MerakiApiError(
                    f"Meraki HTTP {response.status_code} en {url.split('?')[0]}",
                    status=response.status_code,
                )
            return response
        raise MerakiApiError(f"Meraki sin respuesta valida en {url.split('?')[0]}", status=429)


def pick_active_mx_public_ip(
    statuses: Any,
    *,
    network_id: Optional[str] = None,
) -> Optional[str]:
    """Elige la IP pública activa del MX para el peer IPsec.

    Prefiere el equipo con rol HA ``primary`` y un uplink ``active`` con
    ``publicIp``. Si no hay primary, usa cualquier uplink activo.

    Args:
        statuses: Respuesta de ``/organizations/{id}/appliance/uplink/statuses``.
        network_id: Si se indica, solo mira esa red Meraki.

    Returns:
        IP pública, o None si Meraki no reporta ninguna.
    """
    if not isinstance(statuses, list):
        return None
    devices = [
        item
        for item in statuses
        if isinstance(item, dict) and (network_id is None or item.get("networkId") == network_id)
    ]

    def _score(device: dict[str, Any]) -> int:
        ha = device.get("highAvailability") or {}
        role = str(ha.get("role") or "").lower()
        if role == "primary":
            return 0
        if role == "spare":
            return 2
        return 1

    for device in sorted(devices, key=_score):
        for uplink in device.get("uplinks") or []:
            if not isinstance(uplink, dict):
                continue
            public_ip = uplink.get("publicIp")
            status = str(uplink.get("status") or "").lower()
            if public_ip and status in ("active", "ready"):
                return str(public_ip)
        for uplink in device.get("uplinks") or []:
            if not isinstance(uplink, dict):
                continue
            public_ip = uplink.get("publicIp")
            if public_ip:
                return str(public_ip)
    return None


def fetch_mx_public_ip(
    client: MerakiDashboard,
    *,
    organization_id: Optional[str] = None,
    network_id: Optional[str] = None,
) -> Optional[str]:
    """Consulta la Dashboard API y devuelve la IP pública activa del MX.

    Args:
        client: Cliente autenticado.
        organization_id: Org Meraki. Si falta, usa la primera de la cuenta.
        network_id: Red a filtrar (ej. NetEnforcer_Duoc).

    Returns:
        IP pública del uplink, o None.

    Raises:
        MerakiApiError: Si la API falla.
    """
    org_id = organization_id
    if not org_id:
        organizations = client.get("/organizations")
        if isinstance(organizations, dict):
            organizations = [organizations]
        if not organizations:
            return None
        org_id = str(organizations[0]["id"])
    statuses = client.get(f"/organizations/{org_id}/appliance/uplink/statuses")
    return pick_active_mx_public_ip(statuses, network_id=network_id)


def parse_link_layer_edges(topology: Any) -> list[dict[str, str]]:
    """Convierte ``GET /networks/{id}/topology/linkLayer`` en aristas serial↔serial.

    Solo conserva enlaces con dos extremos de tipo dispositivo Meraki (tienen
    ``serial``). Sirve para dibujar la topología real (LLDP/CDP) en el dashboard,
    sin inventar padres por orden alfabético.

    Args:
        topology: JSON de link-layer (``nodes`` + ``links``) o ``None``.

    Returns:
        Lista de dicts con ``a_serial``, ``b_serial``, ``a_port``, ``b_port``.
    """
    if not isinstance(topology, dict):
        return []
    edges: list[dict[str, str]] = []
    seen: set[frozenset[str]] = set()
    for link in topology.get("links") or []:
        if not isinstance(link, dict):
            continue
        ends = link.get("ends") or []
        if not isinstance(ends, list) or len(ends) < 2:
            continue
        # Sin LLDP/CDP en ningún extremo ni fecha de reporte, Meraki no observó el cable
        # (pasa con un AP offline): no se dibuja un enlace que nadie vio.
        observed = link.get("lastReportedAt") or any(
            isinstance(end, dict)
            and isinstance(end.get("discovered"), dict)
            and (end["discovered"].get("lldp") or end["discovered"].get("cdp"))
            for end in ends[:2]
        )
        if not observed:
            continue
        serials: list[str] = []
        ports: list[str] = []
        for end in ends[:2]:
            if not isinstance(end, dict):
                break
            device = end.get("device") if isinstance(end.get("device"), dict) else {}
            serial = str(device.get("serial") or end.get("serial") or "").strip()
            if not serial:
                break
            discovered = end.get("discovered") if isinstance(end.get("discovered"), dict) else {}
            lldp = discovered.get("lldp") if isinstance(discovered.get("lldp"), dict) else {}
            port = str(lldp.get("portId") or lldp.get("portDescription") or "").strip()
            serials.append(serial)
            ports.append(port)
        if len(serials) != 2:
            continue
        key = frozenset(s.upper() for s in serials)
        if key in seen:
            continue
        seen.add(key)
        edges.append(
            {
                "a_serial": serials[0],
                "b_serial": serials[1],
                "a_port": ports[0],
                "b_port": ports[1],
            }
        )
    return edges


def collect_switch_port_neighbors(
    client: MerakiDashboard, devices: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Vecinos LLDP/CDP que ve cada puerto de los switches MS.

    Un puerto deshabilitado conserva su último vecino, así que sirve para ubicar un AP
    offline, que ya no aparece bien en ``topology/linkLayer``.

    Args:
        client: Cliente autenticado.
        devices: Dispositivos de la organización.

    Returns:
        Una fila por puerto con vecino: ``serial``, ``portId``, ``enabled``, ``status``
        y ``neighbor`` (``systemName`` de LLDP).
    """
    rows: list[dict[str, Any]] = []
    for device in devices:
        serial = str(device.get("serial") or "")
        if not serial or not str(device.get("model") or "").upper().startswith("MS"):
            continue
        statuses = client.get_optional(f"/devices/{serial}/switch/ports/statuses")
        for port in statuses if isinstance(statuses, list) else []:
            lldp = port.get("lldp") if isinstance(port, dict) else None
            name = str((lldp or {}).get("systemName") or "").strip()
            if name:
                rows.append(
                    {
                        "serial": serial,
                        "portId": str(port.get("portId") or ""),
                        "enabled": bool(port.get("enabled")),
                        "status": str(port.get("status") or ""),
                        "neighbor": name,
                    }
                )
    return rows


def parse_switch_port_edges(neighbors: Any, devices: Any) -> list[dict[str, str]]:
    """Aristas switch↔AP según los vecinos de los puertos (un solo switch por AP).

    Si dos puertos ven al mismo AP (por ejemplo, tras moverlo), gana el que está conectado.

    Args:
        neighbors: Filas de ``collect_switch_port_neighbors``.
        devices: Dispositivos del snapshot.

    Returns:
        Lista de dicts con ``a_serial`` (switch), ``b_serial`` (AP), ``a_port``, ``b_port``
        y ``port_status`` (estado del puerto del switch).
    """
    from netenforcer.diff_engine.meraki_devices import is_meraki_access_point

    serial_by_ap = {
        str(device.get("name") or "").strip(): str(device.get("serial") or "")
        for device in devices or []
        if isinstance(device, dict) and is_meraki_access_point(str(device.get("model") or ""))
    }
    edges: dict[str, dict[str, str]] = {}
    rows = [row for row in neighbors or [] if isinstance(row, dict)]
    for row in sorted(rows, key=lambda item: item.get("status") != "Connected"):
        # systemName de un equipo Meraki: "Meraki MR42 - NE-LAB-AP1-P1".
        name = str(row.get("neighbor") or "").split(" - ", 1)[-1].strip()
        ap_serial = serial_by_ap.get(name)
        if ap_serial and ap_serial not in edges:
            edges[ap_serial] = {
                "a_serial": str(row.get("serial") or ""),
                "b_serial": ap_serial,
                "a_port": f"Port {row.get('portId')}" if row.get("portId") else "",
                "b_port": "",
                "port_status": str(row.get("status") or ""),
            }
    return list(edges.values())


#: Métodos que cambian configuración (los GET del NOC y de la consola no interesan).
_API_WRITE_METHODS = ("PUT", "POST", "DELETE")
#: Campos de ``apiRequests`` que se guardan: lo justo para unir con el change log.
_API_REQUEST_KEYS = ("ts", "adminId", "method", "path", "responseCode", "sourceIp")


def api_write_methods_needed(changes: list[dict[str, Any]]) -> list[str]:
    """Métodos de ``apiRequests`` que hace falta consultar según el change log.

    Solo los cambios «via API» tienen solicitud en ``apiRequests``. Su label trae el método
    (``PUT /api/v1/...``), salvo los puertos de switch («<switch> / <puerto>»), que son PUT.
    Sin cambios por API no se consulta nada: cada consulta tarda ~1 s y alargaba la detección
    (13/11, de 12 a 17 s promedio en PRD).
    """
    needed: set[str] = set()
    for change in changes:
        if not isinstance(change, dict):
            continue
        if "api" not in str(change.get("page") or "").lower():
            continue
        method = str(change.get("label") or "").strip().split(" ", 1)[0].upper()
        needed.add(method if method in _API_WRITE_METHODS else "PUT")
    return [m for m in _API_WRITE_METHODS if m in needed]


def collect_api_writes(
    client: MerakiDashboard,
    org_id: str,
    timespan_seconds: int,
    methods: tuple[str, ...] | list[str] = _API_WRITE_METHODS,
) -> list[dict[str, Any]]:
    """Escrituras por API de la organización, con la IP de origen de cada una.

    El change log (``configurationChanges``) no trae la IP; ``apiRequests`` sí, y cada cambio
    hecho por API («via API», label ``PUT /api/v1/...``) tiene ahí su solicitud con el mismo
    admin y la misma ruta. Los cambios hechos en el Dashboard web no pasan por la API: para
    ellos Meraki no entrega la IP.

    Args:
        client: Cliente ya autenticado.
        org_id: Organización.
        timespan_seconds: Misma ventana que el change log.
        methods: Métodos a consultar (por defecto, todos los de escritura).

    Returns:
        Lista de solicitudes (solo los campos de ``_API_REQUEST_KEYS``); vacía si la API no
        responde, porque la IP es un dato extra y no debe cortar la extracción.
    """
    writes: list[dict[str, Any]] = []
    for method in methods:
        try:
            rows = client.get(
                f"/organizations/{org_id}/apiRequests"
                f"?timespan={timespan_seconds}&perPage=1000&method={method}"
            )
        except MerakiApiError as exc:
            logger.warning("Meraki apiRequests %s no disponible (HTTP %s)", method, exc.status)
            continue
        for row in rows if isinstance(rows, list) else []:
            if isinstance(row, dict):
                writes.append({k: row.get(k) for k in _API_REQUEST_KEYS})
    return writes


def collect_snapshot(
    client: MerakiDashboard, timespan_seconds: int = 86400, organization_id: str = ""
) -> dict[str, Any]:
    """Arma un snapshot JSON de organizaciones, MX y change log.

    Args:
        client: Cliente ya autenticado.
        timespan_seconds: Ventana del change log.
        organization_id: Si se indica, solo esa organización (las demás de la key se omiten).

    Returns:
        Diccionario serializable.
    """
    organizations = client.get("/organizations")
    if isinstance(organizations, dict):
        organizations = [organizations]
    if organization_id:
        organizations = [o for o in organizations if str(o.get("id")) == str(organization_id)]
    snapshot_orgs: list[dict[str, Any]] = []
    for org in organizations:
        org_id = str(org["id"])
        networks = client.get(f"/organizations/{org_id}/networks")
        devices = client.get(f"/organizations/{org_id}/devices")
        # Estado Online/Offline (sobre todo AP): no entra al diff de config.
        status_by_serial: dict[str, str] = {}
        raw_statuses = client.get_optional(f"/organizations/{org_id}/devices/statuses")
        if isinstance(raw_statuses, list):
            for item in raw_statuses:
                if not isinstance(item, dict):
                    continue
                serial = str(item.get("serial") or "").strip()
                if serial:
                    status_by_serial[serial.upper()] = str(item.get("status") or "").strip().lower()
        appliances = []
        for network in networks:
            products = network.get("productTypes") or []
            if "appliance" not in products:
                continue
            net_id = network["id"]
            switch: dict[str, Any] = {}
            if "switch" in products:
                # Puertos y STP de los MS de la red: la línea base de puertos (AP, usuarios,
                # servidores y sin uso) también es configuración que el motor debe vigilar.
                # DHCP guard / storm (Msg 19 R4): sin esto el dashboard no ve drift de etapa C.
                switch = {
                    "switch_stp": client.get_optional(f"/networks/{net_id}/switch/stp"),
                    "switch_dhcp_server_policy": client.get_optional(
                        f"/networks/{net_id}/switch/dhcpServerPolicy"
                    ),
                    "switch_storm_control": client.get_optional(
                        f"/networks/{net_id}/switch/stormControl"
                    ),
                    "switch_ports": {
                        device["serial"]: client.get_optional(
                            f"/devices/{device['serial']}/switch/ports"
                        )
                        for device in devices
                        if device.get("networkId") == net_id
                        and str(device.get("model") or "").startswith("MS")
                    },
                }
            appliances.append(
                {
                    "id": net_id,
                    "name": network.get("name"),
                    "vlans": client.get_optional(f"/networks/{net_id}/appliance/vlans"),
                    "l3_firewall_rules": client.get_optional(
                        f"/networks/{net_id}/appliance/firewall/l3FirewallRules"
                    ),
                    "l7_firewall_rules": client.get_optional(
                        f"/networks/{net_id}/appliance/firewall/l7FirewallRules"
                    ),
                    "appliance_ports": client.get_optional(f"/networks/{net_id}/appliance/ports"),
                    "site_to_site_vpn": client.get_optional(
                        f"/networks/{net_id}/appliance/vpn/siteToSiteVpn"
                    ),
                    "third_party_vpn_peers": client.get_optional(
                        f"/networks/{net_id}/appliance/vpn/thirdPartyVPNPeers"
                    ),
                    "static_routes": client.get_optional(
                        f"/networks/{net_id}/appliance/staticRoutes"
                    ),
                    # Alertas de red (Msg 19): desactivar una alerta no debe quedar invisible.
                    "alerts_settings": client.get_optional(f"/networks/{net_id}/alerts/settings"),
                    **switch,
                }
            )
        try:
            raw_changes = client.get(
                f"/organizations/{org_id}/configurationChanges"
                f"?timespan={timespan_seconds}&perPage=100"
            )
        except MerakiApiError as exc:
            logger.warning(
                "Change log de Meraki no disponible (HTTP %s). Se compara la config.",
                exc.status,
            )
            raw_changes = None
        change_log_available = isinstance(raw_changes, list)
        changes = raw_changes if change_log_available else []
        api_writes = collect_api_writes(
            client, org_id, timespan_seconds, api_write_methods_needed(changes)
        )
        third_party_vpn_peers = client.get_optional(
            f"/organizations/{org_id}/appliance/vpn/thirdPartyVPNPeers"
        )
        # Topología L2 (LLDP): no entra al diff de config (_config_view la ignora).
        net_ids = sorted(
            {str(device.get("networkId")) for device in devices if device.get("networkId")}
        )
        switch_net_ids = {
            str(network.get("id"))
            for network in networks
            if "switch" in (network.get("productTypes") or [])
        }
        link_layers: list[dict[str, Any]] = []
        for net_id in net_ids:
            topo = client.get_optional(f"/networks/{net_id}/topology/linkLayer")
            if isinstance(topo, dict):
                link_layers.append({"networkId": net_id, "topology": topo})
        # Par HA (warm spare) y rol de cada MX: estado para la topología del NOC; no entra al
        # diff de config (_config_view los ignora), porque el rol cambia con cada failover.
        warm_spare: list[dict[str, Any]] = []
        for network in networks:
            if "appliance" not in (network.get("productTypes") or []):
                continue
            pair = client.get_optional(f"/networks/{network['id']}/appliance/warmSpare")
            if isinstance(pair, dict):
                warm_spare.append({"networkId": str(network["id"]), **pair})
        uplink_statuses = client.get_optional(f"/organizations/{org_id}/appliance/uplink/statuses")
        snapshot_orgs.append(
            {
                "id": org_id,
                "name": org.get("name"),
                "third_party_vpn_peers": third_party_vpn_peers,
                "warm_spare": warm_spare,
                "appliance_uplink_statuses": (
                    uplink_statuses if isinstance(uplink_statuses, list) else []
                ),
                "devices": [
                    {
                        "serial": device.get("serial"),
                        "model": device.get("model"),
                        "name": device.get("name"),
                        "networkId": device.get("networkId"),
                        "firmware": device.get("firmware"),
                        "status": status_by_serial.get(str(device.get("serial") or "").upper(), ""),
                    }
                    for device in devices
                ],
                "appliance_networks": appliances,
                "link_layers": link_layers,
                "switch_port_neighbors": collect_switch_port_neighbors(
                    client,
                    [
                        device
                        for device in devices
                        if str(device.get("networkId")) in switch_net_ids
                    ],
                ),
                "configuration_changes": changes,
                "change_log_available": change_log_available,
                "api_requests": api_writes,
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
        Solo dispositivos y config de appliances. Los AP (MR/CW) y el campo
        ``status`` Online/Offline no entran: no son Source of Truth.
    """
    from netenforcer.diff_engine.meraki_devices import is_meraki_access_point

    orgs = []
    for org in snapshot.get("organizations", []):
        devices_cfg: list[dict[str, Any]] = []
        for device in org.get("devices") or []:
            if not isinstance(device, dict):
                continue
            if is_meraki_access_point(str(device.get("model") or "")):
                continue
            devices_cfg.append(
                {
                    "serial": device.get("serial"),
                    "model": device.get("model"),
                    "name": device.get("name"),
                    "networkId": device.get("networkId"),
                    "firmware": device.get("firmware"),
                }
            )
        orgs.append(
            {
                "id": org.get("id"),
                "devices": devices_cfg,
                "appliance_networks": org.get("appliance_networks"),
                "third_party_vpn_peers": org.get("third_party_vpn_peers"),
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


def _peer_list(peers: Any) -> list[dict[str, Any]]:
    """Lista de peers no-Meraki, venga como lista o como objeto ``peers``.

    Args:
        peers: Respuesta de ``thirdPartyVPNPeers``, o None.

    Returns:
        Peers sin filtrar. El secreto no se usa al volcar el texto.
    """
    if isinstance(peers, dict):
        raw = peers.get("peers") or []
    elif isinstance(peers, list):
        raw = peers
    else:
        raw = []
    return [item for item in raw if isinstance(item, dict)]


def _vlan_lines(vlan: dict[str, Any]) -> list[str]:
    """Líneas comparables de una VLAN: nombre, subred, IP, DHCP y reservas.

    Args:
        vlan: Objeto de la Dashboard API.

    Returns:
        Líneas estables, con la IP y el DHCP que el visor debe detectar.
    """
    lines = [
        f"vlan {vlan.get('id')}",
        f" name {vlan.get('name')}",
        f" subnet {vlan.get('subnet')}",
    ]
    if vlan.get("applianceIp"):
        lines.append(f" appliance-ip {vlan.get('applianceIp')}")
    if vlan.get("dhcpHandling"):
        lines.append(f" dhcp {vlan.get('dhcpHandling')}")
    dns = vlan.get("dnsNameservers")
    if dns:
        lines.append(f" dns {' '.join(str(dns).split())}")
    reserved = vlan.get("reservedIpRanges") or []
    if isinstance(reserved, list):
        for item in reserved:
            if not isinstance(item, dict):
                continue
            lines.append(f" reserved-ip {item.get('start')}-{item.get('end')}")
    fixed = vlan.get("fixedIpAssignments") or {}
    if isinstance(fixed, dict):
        for mac in sorted(fixed):
            entry = fixed[mac] if isinstance(fixed[mac], dict) else {}
            lines.append(f" fixed-ip {entry.get('ip')} {entry.get('name') or mac}")
    return lines


def _vpn_lines(vpn: Any, peers: Any) -> list[str]:
    """Modo VPN, subredes que entran al túnel y peers. Nunca incluye la PSK.

    Args:
        vpn: Respuesta de ``siteToSiteVpn``.
        peers: Respuesta de ``thirdPartyVPNPeers``.

    Returns:
        Líneas de VPN sitio a sitio.
    """
    lines: list[str] = []
    if isinstance(vpn, dict) and vpn.get("mode"):
        lines.append(f"vpn mode {vpn.get('mode')}")
        subnets = vpn.get("subnets") or []
        if isinstance(subnets, list):
            ordered = sorted(
                (item for item in subnets if isinstance(item, dict)),
                key=lambda item: str(item.get("localSubnet") or ""),
            )
            for subnet in ordered:
                use_vpn = "yes" if subnet.get("useVpn") else "no"
                lines.append(f" vpn subnet {subnet.get('localSubnet')} use-vpn {use_vpn}")
    for peer in sorted(_peer_list(peers), key=lambda item: str(item.get("name") or "")):
        name = peer.get("name")
        lines.append(f"vpn peer {name} public-ip {peer.get('publicIp')}")
        private = peer.get("privateSubnets") or []
        if isinstance(private, list):
            for cidr in sorted(str(item) for item in private):
                lines.append(f"vpn peer {name} private-subnet {cidr}")
        if peer.get("ikeVersion"):
            lines.append(f"vpn peer {name} ike-version {peer.get('ikeVersion')}")
        if peer.get("localId"):
            lines.append(f"vpn peer {name} local-id {peer.get('localId')}")
        if peer.get("remoteId"):
            lines.append(f"vpn peer {name} remote-id {peer.get('remoteId')}")
    return lines


def _static_route_lines(routes: Any) -> list[str]:
    """Rutas estáticas: subred e IP de gateway.

    Args:
        routes: Lista de la API, o None.

    Returns:
        Una línea por ruta.
    """
    if not isinstance(routes, list):
        return []
    ordered = sorted(
        (item for item in routes if isinstance(item, dict)),
        key=lambda item: str(item.get("subnet") or ""),
    )
    return [
        (
            f"static-route {route.get('name')} subnet {route.get('subnet')} "
            f"gateway {route.get('gatewayIp')}"
        )
        for route in ordered
    ]


def _l7_lines(l7: Any) -> list[str]:
    """Reglas L7 del MX (bloqueo por aplicación o categoría).

    Args:
        l7: Respuesta de ``l7FirewallRules``, o None.

    Returns:
        Una línea por regla, con el id de la categoría o el valor.
    """
    rules = l7.get("rules") if isinstance(l7, dict) else None
    lines = []
    for rule in rules or []:
        value = rule.get("value")
        if isinstance(value, dict):
            value = value.get("id")
        lines.append(f"firewall-l7 {rule.get('policy')} {rule.get('type')} {value}")
    return lines


def l3_rule_line(rule: dict[str, Any]) -> str:
    """Línea de una regla L3 del MX, tal como queda en el extract y en la SoT."""
    comment = rule.get("comment") or ""
    return (
        "firewall "
        f"{rule.get('policy')} {rule.get('protocol')} "
        f"{rule.get('srcCidr')}:{rule.get('srcPort')} -> "
        f"{rule.get('destCidr')}:{rule.get('destPort')} {comment}".rstrip()
    )


def firewall_lines_from_change(value: Any) -> list[str] | None:
    """Reglas de firewall de un ``oldValue``/``newValue`` del change log, como líneas SoT.

    El change log guarda el cuerpo completo de la regla (``{"l7FirewallRules": [...]}`` o
    ``{"l3_firewall_rules": {"rules": [...]}}``), no la línea: comparar las líneas armadas
    antes y después dice qué regla apareció o desapareció en ese cambio.

    Args:
        value: Valor del change log (texto JSON o ya decodificado).

    Returns:
        Líneas ``firewall …`` / ``firewall-l7 …``, o None si el valor no es de firewall.
    """
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return None
    if not isinstance(value, dict):
        return None
    l7 = value.get("l7FirewallRules", value.get("l7_firewall_rules"))
    if isinstance(l7, list):
        return _l7_lines({"rules": l7})
    if isinstance(l7, dict):
        return _l7_lines(l7)
    l3 = value.get("l3_firewall_rules", value.get("l3FirewallRules"))
    if isinstance(l3, dict):
        l3 = l3.get("rules")
    if isinstance(l3, list):
        return [l3_rule_line(r) for r in l3 if isinstance(r, dict)]
    return None


def _onoff(value: Any) -> str:
    return "enabled" if value else "disabled"


def _appliance_port_lines(ports: Any) -> list[str]:
    """Puertos LAN del MX: estado, modo y VLAN.

    Args:
        ports: Respuesta de ``appliance/ports``, o None.

    Returns:
        Una línea por puerto.
    """
    if not isinstance(ports, list):
        return []
    ordered = sorted(
        (p for p in ports if isinstance(p, dict)), key=lambda p: int(p.get("number") or 0)
    )
    return [
        f"mx-port {p.get('number')} {_onoff(p.get('enabled'))} {p.get('type')} "
        f"vlan {p.get('vlan')} allowed {p.get('allowedVlans')}"
        for p in ordered
    ]


def _dhcp_guard_lines(policy: Any) -> list[str]:
    """DHCP Server Policy (DHCP guard) de la red switch.

    Args:
        policy: Respuesta de ``/networks/{id}/switch/dhcpServerPolicy``.

    Returns:
        Líneas estables de política, servidores y alerta por correo.
    """
    if not isinstance(policy, dict):
        return []
    lines = [f"switch-dhcp-guard policy {policy.get('defaultPolicy')}"]
    for mac in sorted(str(m).lower() for m in (policy.get("allowedServers") or [])):
        lines.append(f"switch-dhcp-guard allow-server {mac}")
    for mac in sorted(str(m).lower() for m in (policy.get("blockedServers") or [])):
        lines.append(f"switch-dhcp-guard block-server {mac}")
    alerts = policy.get("alerts") if isinstance(policy.get("alerts"), dict) else {}
    email = alerts.get("email") if isinstance(alerts.get("email"), dict) else {}
    lines.append(f"switch-dhcp-guard alert-email {_onoff(email.get('enabled'))}")
    return lines


def _storm_control_lines(storm: Any) -> list[str]:
    """Control de tormentas L2 de la red switch.

    Args:
        storm: Respuesta de ``/networks/{id}/switch/stormControl``.

    Returns:
        Una línea por umbral (broadcast / multicast / unknown-unicast).
    """
    if not isinstance(storm, dict):
        return []
    return [
        f"switch-storm broadcast {storm.get('broadcastThreshold')}",
        f"switch-storm multicast {storm.get('multicastThreshold')}",
        f"switch-storm unknown-unicast {storm.get('unknownUnicastThreshold')}",
    ]


def _alerts_settings_lines(settings: Any) -> list[str]:
    """Alertas de la red (Dashboard → Network-wide → Alerts).

    Args:
        settings: Respuesta de ``/networks/{id}/alerts/settings``.

    Returns:
        Una línea por tipo de alerta, ordenada por ``type``.
    """
    if not isinstance(settings, dict):
        return []
    alerts = settings.get("alerts")
    if not isinstance(alerts, list):
        return []
    lines: list[str] = []
    for alert in sorted(
        (a for a in alerts if isinstance(a, dict)),
        key=lambda a: str(a.get("type") or ""),
    ):
        lines.append(f"alert {alert.get('type')} {_onoff(alert.get('enabled'))}")
    return lines


def _switch_lines(net: dict[str, Any], names: dict[str, str]) -> list[str]:
    """STP, DHCP guard, storm y puertos de los switches MS de la red.

    Args:
        net: Red del snapshot (con ``switch_stp`` y ``switch_ports`` si tiene switches).
        names: Serial → nombre del equipo, para que el diff diga qué switch cambió.

    Returns:
        Líneas de STP/DHCP/storm y una línea por puerto.
    """
    lines: list[str] = []
    stp = net.get("switch_stp")
    if isinstance(stp, dict):
        lines.append(f"switch-stp rstp {_onoff(stp.get('rstpEnabled'))}")
        for item in stp.get("stpBridgePriority") or []:
            for serial in item.get("switches") or []:
                lines.append(
                    f"switch-stp priority {names.get(serial, serial)} {item.get('stpPriority')}"
                )
    lines.extend(_dhcp_guard_lines(net.get("switch_dhcp_server_policy")))
    lines.extend(_storm_control_lines(net.get("switch_storm_control")))
    ports_by_serial = net.get("switch_ports") or {}
    for serial in sorted(ports_by_serial, key=lambda s: names.get(s, s)):
        ports = ports_by_serial[serial]
        if not isinstance(ports, list):
            continue
        for p in sorted(ports, key=lambda p: int(str(p.get("portId") or 0).split("_")[-1] or 0)):
            lines.append(
                f"switch-port {names.get(serial, serial)} {p.get('portId')} "
                f"{_onoff(p.get('enabled'))} {p.get('type')} vlan {p.get('vlan')} "
                f"voice {p.get('voiceVlan')} allowed {p.get('allowedVlans')} "
                f"stp-guard {p.get('stpGuard')} name {p.get('name')}"
            )
    return lines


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
                f"device {device.get('name')} model {device.get('model')} "
                f"serial {device.get('serial')}"
            )
        names = {str(d.get("serial")): str(d.get("name") or d.get("serial")) for d in devices}
        for net in org.get("appliance_networks") or []:
            lines.append(f"network {net.get('name')}")
            vlans = net.get("vlans") if isinstance(net.get("vlans"), list) else []
            for vlan in sorted(vlans, key=lambda item: item.get("id") or 0):
                lines.extend(_vlan_lines(vlan))
            firewall = net.get("l3_firewall_rules")
            rules = firewall.get("rules") if isinstance(firewall, dict) else None
            for rule in rules or []:
                lines.append(l3_rule_line(rule))
            lines.extend(_l7_lines(net.get("l7_firewall_rules")))
            lines.extend(_appliance_port_lines(net.get("appliance_ports")))
            lines.extend(_switch_lines(net, names))
            lines.extend(_alerts_settings_lines(net.get("alerts_settings")))
            lines.extend(_static_route_lines(net.get("static_routes")))
            lines.extend(_vpn_lines(net.get("site_to_site_vpn"), net.get("third_party_vpn_peers")))
        lines.extend(_vpn_lines(None, org.get("third_party_vpn_peers")))
    return "\n".join(lines) + "\n"


def text_diff(approved: str, current_text: str) -> str:
    """Diff unificado entre la SoT y el texto recién extraído.

    Usa la misma normalización Meraki que el Diff Engine (ignora comentarios
    `#` y líneas vacías) para que un encabezado de auditoría en la SoT no
    genere falso drift frente al extract vivo.

    Args:
        approved: Configuración aprobada (archivo en Git).
        current_text: Volcado actual del equipo.

    Returns:
        Diff unificado, o cadena vacía si las líneas coinciden.
    """
    from netenforcer.diff_engine.meraki_devices import strip_meraki_ap_device_lines

    old_lines = strip_meraki_ap_device_lines(normalize_config(approved, kind="meraki"))
    new_lines = strip_meraki_ap_device_lines(normalize_config(current_text, kind="meraki"))
    if old_lines == new_lines:
        return ""
    return "\n".join(
        difflib.unified_diff(old_lines, new_lines, fromfile="sot", tofile="equipo", lineterm="")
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
        difflib.unified_diff(
            old_lines, new_lines, fromfile="anterior", tofile="actual", lineterm=""
        )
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
    client = MerakiDashboard(
        settings.meraki_api_key,
        base_url=settings.meraki_base_url,
        max_rps=settings.meraki_max_rps,
        max_requests=settings.meraki_max_requests,
    )
    current = collect_snapshot(
        client, timespan_seconds=timespan_seconds, organization_id=settings.meraki_org_id
    )
    out_dir = settings.extracted_configs_dir / "meraki"
    out_dir.mkdir(parents=True, exist_ok=True)
    latest = out_dir / "latest.json"
    previous: Optional[dict[str, Any]] = None
    if latest.exists():
        previous = json.loads(latest.read_text(encoding="utf-8"))
    diff = diff_snapshots(previous, current)
    config_text = snapshot_to_text(current)
    entry = get_entry("meraki", settings)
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
