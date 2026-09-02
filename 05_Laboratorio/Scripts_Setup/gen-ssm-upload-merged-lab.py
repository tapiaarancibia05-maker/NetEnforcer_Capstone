"""Solo sube archivos del lab unificado a la EC2 (sin deploy)."""
from __future__ import annotations

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEV = ROOT / "05_Laboratorio" / "dev"
OUT = Path(__file__).resolve().parent / "ssm-upload-merged-lab.json"
SETUP = Path(__file__).resolve().parent

UPLOADS: list[tuple[Path, str]] = [
    (DEV / "lab.clab.yml", "/opt/netenforcer/lab/lab.clab.yml"),
    (DEV / "frr" / "daemons.conf", "/opt/netenforcer/lab/frr/daemons.conf"),
    (DEV / "aaa" / "fw1-baseline-rules.sh", "/opt/netenforcer/lab/aaa/fw1-baseline-rules.sh"),
    (DEV / "aaa" / "auth" / "ne-auth-vtysh.sh", "/opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh"),
    (DEV / "aaa" / "radius" / "authorize.lab", "/opt/netenforcer/lab/aaa/radius/authorize.lab"),
    (DEV / "aaa" / "radius" / "clients.lab.conf", "/opt/netenforcer/lab/aaa/radius/clients.lab.conf"),
    (DEV / "aaa" / "sot" / "fw1-baseline.rules", "/opt/netenforcer/lab/aaa/sot/fw1-baseline.rules"),
    (SETUP / "fix-merged-lab-ec2.sh", "/opt/netenforcer/lab/fix-merged-lab-ec2.sh"),
]
for name in ["r1", "r2", "r3", "r4", "sw1"]:
    UPLOADS.append(
        (ROOT / "04_Source_of_Truth" / "frr" / f"{name}.conf", f"/opt/netenforcer/lab/sot/frr/{name}.conf")
    )
UPLOADS.append((DEV / "frr" / "daemons.conf", "/opt/netenforcer/lab/sot/daemons.conf"))


def main() -> None:
    cmds = ["mkdir -p /opt/netenforcer/lab/aaa/auth /opt/netenforcer/lab/aaa/radius /opt/netenforcer/lab/aaa/sot /opt/netenforcer/lab/sot/frr /opt/netenforcer/lab/frr"]
    for local, remote in UPLOADS:
        cmds.append(f"echo {base64.b64encode(local.read_bytes()).decode()} | base64 -d > {remote}")
    cmds.append("chmod +x /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh /opt/netenforcer/lab/aaa/fw1-baseline-rules.sh /opt/netenforcer/lab/fix-merged-lab-ec2.sh")
    cmds.append("sed -i 's/\\r$//' /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh")
    cmds.append("ls -la /opt/netenforcer/lab/aaa/auth/")
    cmds.append("echo UPLOAD_OK")
    OUT.write_text(json.dumps({"commands": cmds}), encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
