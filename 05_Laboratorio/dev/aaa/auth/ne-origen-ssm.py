#!/usr/bin/env python3
"""IP de origen de una sesión SSM, según el evento StartSession de CloudTrail.

Uso: ne-origen-ssm.py <session-id>

Imprime la IP y sale con 0. Sale con 2 si CloudTrail todavía no publica el evento (tarda
unos minutos) y con 1 si la consulta falla. Lo usa ne-auth-vtysh.sh para registrar desde
dónde entró cada usuario: dentro de la EC2 todas las sesiones llegan por el túnel SSM como
127.0.0.1, así que la IP real solo está en CloudTrail.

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


def origen(session_id: str, region: str) -> str | None:
    """Busca el StartSession de ``session_id`` y devuelve su IP de origen."""
    cloudtrail = boto3.client("cloudtrail", region_name=region)
    pages = cloudtrail.get_paginator("lookup_events").paginate(
        LookupAttributes=[{"AttributeKey": "EventName", "AttributeValue": "StartSession"}],
        StartTime=datetime.now(timezone.utc) - _VENTANA,
    )
    for page in pages:
        for event in page["Events"]:
            detail = json.loads(event["CloudTrailEvent"])
            if (detail.get("responseElements") or {}).get("sessionId") != session_id:
                continue
            ip = detail.get("sourceIPAddress", "")
            try:
                return str(ipaddress.ip_address(ip))
            except ValueError:
                return None
    return None


def main(argv: list[str]) -> int:
    if len(argv) != 2 or not _SESSION_ID.match(argv[1]):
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
