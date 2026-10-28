#!/usr/bin/env python3
"""Recolector de eventos de Meraki hacia el syslog central (control M4, ambientes sin túnel).

Meraki es gestionado desde la nube: en QA (plan C, sin túnel) el MX no alcanza el syslog del lab.
Como hacen los SIEM con equipos gestionados desde la nube, se leen los eventos por la Dashboard API
y se reenvían al syslog central: registro de eventos del MX y los MS, y eventos de seguridad del
MX (IDS/IPS, malware). Los AP quedan fuera (solo conectividad). Solo lectura en Meraki. Solo
biblioteca estándar (cron EC2).

Uso: meraki-eventos-syslog.py --red L_xxx [--syslog 172.20.20.41:514]
                              [--env /opt/netenforcer/app/.env]
"""

from __future__ import annotations

import argparse
import json
import socket
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.meraki.com/api/v1"
ESTADO = Path("/var/lib/netenforcer/meraki-eventos.json")
PRODUCTOS = ("appliance", "switch")


def leer_key(env: Path) -> str:
    """MERAKI_API_KEY desde el .env de la aplicación (nunca se imprime)."""
    for linea in env.read_text(encoding="utf-8").splitlines():
        if linea.startswith("MERAKI_API_KEY="):
            return linea.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("Falta MERAKI_API_KEY en el .env")


def get(ruta: str, key: str) -> dict:
    """GET con reintento ante HTTP 429 (límite de solicitudes de la organización)."""
    req = urllib.request.Request(API + ruta, headers={"X-Cisco-Meraki-API-Key": key})
    for intento in range(6):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                time.sleep(int(exc.headers.get("Retry-After", 0) or 0) or 2 * (intento + 1))
                continue
            raise
    raise SystemExit("Meraki 429 persistente")


def a_syslog(evento: dict, producto: str) -> bytes:
    """Mensaje syslog (RFC 3164): prioridad local0.info, equipo y descripción del evento."""
    cuando = datetime.fromisoformat(evento["occurredAt"].replace("Z", "+00:00"))
    equipo = (evento.get("deviceName") or evento.get("deviceSerial") or "meraki").replace(" ", "_")
    datos = json.dumps(evento.get("eventData") or {}, ensure_ascii=False)[:600]
    texto = f"{evento.get('type')} · {evento.get('description')} · {datos}"
    return f"<134>{cuando:%b %d %H:%M:%S} meraki-{equipo} meraki-{producto}: {texto}".encode()


def a_syslog_seguridad(evento: dict) -> bytes:
    """Evento de seguridad del MX (IDS/IPS, malware) con prioridad local0.warning."""
    cuando = datetime.fromisoformat(evento["ts"].replace("Z", "+00:00"))
    campos = ("eventType", "priority", "message", "blocked", "srcIp", "destIp", "protocol")
    texto = " · ".join(f"{c}={evento[c]}" for c in campos if evento.get(c) not in (None, ""))
    return f"<132>{cuando:%b %d %H:%M:%S} meraki-MX meraki-seguridad: {texto[:900]}".encode()


def eventos_seguridad(red: str, key: str, desde: str | None) -> list[dict]:
    """Eventos de seguridad del MX; sin licencia o sin IDS la API responde error y se omiten."""
    ruta = f"/networks/{red}/appliance/security/events?perPage=100&sortOrder=ascending"
    ruta += f"&t0={desde}" if desde else "&timespan=3600"
    try:
        datos = get(ruta, key)
    except urllib.error.HTTPError as exc:
        print(f"[meraki-eventos] seguridad omitida: HTTP {exc.code}")
        return []
    eventos = datos if isinstance(datos, list) else []
    return [e for e in eventos if e.get("ts") and (not desde or e["ts"] > desde)]


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--red", required=True, help="ID de la red Meraki (L_...)")
    p.add_argument("--syslog", default="172.20.20.41:514", help="Servidor syslog host:puerto")
    p.add_argument("--env", type=Path, default=Path("/opt/netenforcer/app/.env"))
    a = p.parse_args()
    key = leer_key(a.env)
    host, puerto = a.syslog.rsplit(":", 1)
    estado = json.loads(ESTADO.read_text()) if ESTADO.exists() else {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    total = 0
    for producto in PRODUCTOS:
        desde = estado.get(producto)
        ruta = f"/networks/{a.red}/events?productType={producto}&perPage=100"
        if desde:
            ruta += f"&startingAfter={desde}"
        eventos = sorted(get(ruta, key).get("events", []), key=lambda e: e["occurredAt"])
        nuevos = [e for e in eventos if not desde or e["occurredAt"] > desde]
        for e in nuevos:
            sock.sendto(a_syslog(e, producto), (host, int(puerto)))
        if nuevos:
            estado[producto] = nuevos[-1]["occurredAt"]
        elif not desde:
            estado[producto] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        total += len(nuevos)
    seguridad = eventos_seguridad(a.red, key, estado.get("seguridad"))
    for e in seguridad:
        sock.sendto(a_syslog_seguridad(e), (host, int(puerto)))
    if seguridad:
        estado["seguridad"] = seguridad[-1]["ts"]
    elif "seguridad" not in estado:
        estado["seguridad"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    total += len(seguridad)
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps(estado))
    print(f"[meraki-eventos] {total} eventos enviados a {a.syslog}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
