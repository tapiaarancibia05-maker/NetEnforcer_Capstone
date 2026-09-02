"""Genera JSON SSM para instalar NetEnforcer app en netenforcer-lab.

Uso:
  python gen-ssm-install-netenforcer.py
  aws ssm send-command --profile cursor --region us-east-1 \\
    --instance-ids i-074bb42f940068d89 \\
    --document-name AWS-RunShellScript \\
    --parameters file://ssm-install-netenforcer.json
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETUP = Path(__file__).resolve().parent
OUT = SETUP / "ssm-install-netenforcer.json"

UPLOADS: list[tuple[Path, str]] = [
    (SETUP / "install-netenforcer-ec2.sh", "/opt/netenforcer/install-netenforcer-ec2.sh"),
    (SETUP / "netenforcer-pipeline-ec2.sh", "/opt/netenforcer/netenforcer-pipeline-ec2.sh"),
    (SETUP / "sync-sot-github-ec2.sh", "/opt/netenforcer/sync-sot-github-ec2.sh"),
    (SETUP / "netenforcer-api.service", "/opt/netenforcer/netenforcer-api.service"),
    (ROOT / "03_Codigo_Fuente" / ".env.ec2.example", "/opt/netenforcer/app/.env.ec2.example"),
]


def b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def main() -> None:
    cmds: list[str] = [
        "mkdir -p /opt/netenforcer/app",
    ]
    for local, remote in UPLOADS:
        parent = str(Path(remote).parent)
        cmds.append(f"mkdir -p {parent}")
        cmds.append(f"echo {b64(local)} | base64 -d > {remote}")
    cmds.extend(
        [
            "chmod +x /opt/netenforcer/install-netenforcer-ec2.sh",
            "chmod +x /opt/netenforcer/netenforcer-pipeline-ec2.sh",
            "chmod +x /opt/netenforcer/sync-sot-github-ec2.sh",
            "sed -i 's/\\r$//' /opt/netenforcer/install-netenforcer-ec2.sh",
            "sed -i 's/\\r$//' /opt/netenforcer/netenforcer-pipeline-ec2.sh",
            "sed -i 's/\\r$//' /opt/netenforcer/sync-sot-github-ec2.sh",
        ]
    )
    OUT.write_text(json.dumps({"commands": cmds}), encoding="utf-8")
    print(f"Wrote {OUT} ({len(cmds)} commands)")


if __name__ == "__main__":
    main()
