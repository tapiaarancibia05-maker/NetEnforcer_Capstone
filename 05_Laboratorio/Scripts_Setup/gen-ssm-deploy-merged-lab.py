"""Genera JSON SSM para subir lab unificado (FRR+AAA) y desplegar en netenforcer-lab.

Uso:
  python gen-ssm-deploy-merged-lab.py
  aws ssm send-command ... --parameters file://ssm-deploy-merged-lab.json
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEV = ROOT / "05_Laboratorio" / "dev"
OUT = Path(__file__).resolve().parent / "ssm-deploy-merged-lab.json"
DEPLOY_SH = Path(__file__).resolve().parent / "deploy-lab-merged-ec2.sh"

UPLOADS: list[tuple[Path, str]] = [
    (DEV / "lab.clab.yml", "/opt/netenforcer/lab/lab.clab.yml"),
    (DEV / "frr" / "daemons.conf", "/opt/netenforcer/lab/frr/daemons.conf"),
    (DEV / "aaa" / "fw1-baseline-rules.sh", "/opt/netenforcer/lab/aaa/fw1-baseline-rules.sh"),
    (DEV / "aaa" / "auth" / "ne-auth-vtysh.sh", "/opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh"),
    (DEV / "aaa" / "radius" / "authorize.lab", "/opt/netenforcer/lab/aaa/radius/authorize.lab"),
    (DEV / "aaa" / "radius" / "clients.lab.conf", "/opt/netenforcer/lab/aaa/radius/clients.lab.conf"),
    (DEV / "aaa" / "sot" / "fw1-baseline.rules", "/opt/netenforcer/lab/aaa/sot/fw1-baseline.rules"),
    (DEPLOY_SH, "/opt/netenforcer/lab/deploy-lab-merged-ec2.sh"),
]

for name in ["r1", "r2", "r3", "r4", "sw1"]:
    UPLOADS.append(
        (ROOT / "04_Source_of_Truth" / "frr" / f"{name}.conf", f"/opt/netenforcer/lab/sot/frr/{name}.conf")
    )
UPLOADS.append(
    (DEV / "frr" / "daemons.conf", "/opt/netenforcer/lab/sot/daemons.conf")
)


def b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def main() -> None:
    cmds: list[str] = [
        "mkdir -p /opt/netenforcer/lab/{frr,aaa/{auth,radius,sot},sot/frr}",
    ]
    for local, remote in UPLOADS:
        parent = str(Path(remote).parent)
        cmds.append(f"mkdir -p {parent}")
        cmds.append(f"echo {b64(local)} | base64 -d > {remote}")
    cmds.append("chmod +x /opt/netenforcer/lab/deploy-lab-merged-ec2.sh")
    cmds.append("chmod +x /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh")
    cmds.append("chmod +x /opt/netenforcer/lab/aaa/fw1-baseline-rules.sh")
    cmds.append("sed -i 's/\\r$//' /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh")
    cmds.append("bash /opt/netenforcer/lab/deploy-lab-merged-ec2.sh")
    OUT.write_text(json.dumps({"commands": cmds}), encoding="utf-8")
    print(f"Wrote {OUT} ({len(cmds)} commands)")


if __name__ == "__main__":
    main()
