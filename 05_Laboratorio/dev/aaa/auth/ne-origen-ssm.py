#!/usr/bin/env python3
"""IP de origen de un acceso SSM, según CloudTrail.

Uso: ne-origen-ssm.py <session-id>
     ne-origen-ssm.py cmd:<command-id>

Con un ID de sesión (interactiva o CLI web) busca el evento StartSession; con ``cmd:`` (Run
Command, por ejemplo la consola R4) busca el evento SendCommand de ese comando.

Imprime la IP y sale con 0. Sale con 2 si CloudTrail todavía no publica el evento (tarda
unos minutos) y con 1 si la consulta falla. Lo usa ne-auth-vtysh.sh para registrar desde
dónde entró cada usuario: dentro de la EC2 todos los accesos llegan por SSM, así que la IP
real solo está en CloudTrail.

Permiso necesario en el rol de la EC2: cloudtrail:LookupEvents (solo lectura).
"""

from __future__ import annotations

import ipaddress
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

import boto3

_SESSION_ID = re.compile(r"^[A-Za-z0-9._@+=,-]{1,96}$")
_COMMAND_ID = re.compile(r"^cmd:([A-Za-z0-9-]{1,64})$")
_IMDS = "http://169.254.169.254/latest"
_VENTANA = timedelta(hours=24)


def _region() -> str:
    """Región de la EC2 vía IMDSv2."""
    token_req = urllib.request.Request(
        f"{_IMDS}/api/token",
        method="PUT",
        headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"},
    )
    token = urllib.request.urlopen(token_req, timeout=2).read().decode()
    doc_req = urllib.request.Request(
        f"{_IMDS}/dynamic/instance-identity/document",
        headers={"X-aws-ec2-metadata-token": token},
    )
    return json.loads(urllib.request.urlopen(doc_req, timeout=2).read())["region"]


def _id_del_evento(detail: dict, evento: str) -> str | None:
    """ID de sesión (StartSession) o de comando (SendCommand) que trae el evento."""
    resp = detail.get("responseElements") or {}
    if evento == "SendCommand":
        # Un SendCommand con error viene sin responseElements: no es el acceso buscado.
        return (resp.get("command") or {}).get("commandId")
    return resp.get("sessionId")


def origen(acceso_id: str, region: str) -> str | None:
    """Busca en CloudTrail el evento del acceso y devuelve su IP de origen."""
    comando = _COMMAND_ID.match(acceso_id)
    evento, buscado = ("SendCommand", comando.group(1)) if comando else ("StartSession", acceso_id)
    cloudtrail = boto3.client("cloudtrail", region_name=region)
    pages = cloudtrail.get_paginator("lookup_events").paginate(
        LookupAttributes=[{"AttributeKey": "EventName", "AttributeValue": evento}],
        StartTime=datetime.now(timezone.utc) - _VENTANA,
    )
    for page in pages:
        for event in page["Events"]:
            detail = json.loads(event["CloudTrailEvent"])
            if _id_del_evento(detail, evento) != buscado:
                continue
            ip = detail.get("sourceIPAddress", "")
            try:
                return str(ipaddress.ip_address(ip))
            except ValueError:
                return None
    return None


def main(argv: list[str]) -> int:
    if len(argv) != 2 or not (_SESSION_ID.match(argv[1]) or _COMMAND_ID.match(argv[1])):
        print(__doc__.strip(), file=sys.stderr)
        return 1
    try:
        ip = origen(argv[1], _region())
    except Exception as exc:  # noqa: BLE001 — el script de acceso solo necesita saber si falló
        print(f"error: {type(exc).__name__}", file=sys.stderr)
        return 1
    if not ip:
        return 2
    print(ip)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
