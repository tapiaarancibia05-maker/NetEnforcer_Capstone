"""Genera JSON de SSM para copiar SoT FRR a contenedores clab (JSON no se commitea).

Orden en la EC2: clab deploy → este script (docker cp + vtysh -b) →
``docker exec <nodo> /usr/lib/frr/ospfd -d`` → otra vez ``vtysh -b``.
Nunca ``docker restart`` ni matar PID 1 (se caen los veth de Containerlab).
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOT = ROOT / "04_Source_of_Truth" / "frr"
DAEMONS = ROOT / "05_Laboratorio" / "dev" / "frr" / "daemons.conf"
OUT = Path(__file__).resolve().parent / "ssm-apply-frr-params.json"

NODES = ["r1", "r2", "r3", "r4", "sw1"]
PREFIX = "clab-netenforcer-dev"


def b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def main() -> None:
    cmds: list[str] = [f"echo {b64(DAEMONS)} | base64 -d > /tmp/daemons.conf"]
    for name in NODES:
        conf = SOT / f"{name}.conf"
        ctr = f"{PREFIX}-{name}"
        cmds.append(f"echo {b64(conf)} | base64 -d > /tmp/{name}.conf")
        cmds.append(f"docker cp /tmp/{name}.conf {ctr}:/etc/frr/frr.conf")
        cmds.append(f"docker cp /tmp/daemons.conf {ctr}:/etc/frr/daemons")
        cmds.append(f"docker exec {ctr} vtysh -b")
    cmds.append("docker exec clab-netenforcer-dev-r1 vtysh -c 'show ip ospf neighbor'")
    cmds.append("echo APPLY_OK")
    OUT.write_text(json.dumps({"commands": cmds}), encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
