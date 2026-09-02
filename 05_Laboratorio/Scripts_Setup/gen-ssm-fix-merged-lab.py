"""Genera SSM para fix post-deploy (FRR + RADIUS + auth)."""
from __future__ import annotations

import base64
import json
from pathlib import Path

FIX = Path(__file__).resolve().parent / "fix-merged-lab-ec2.sh"
OUT = Path(__file__).resolve().parent / "ssm-fix-merged-lab.json"

def main() -> None:
    b = base64.b64encode(FIX.read_bytes()).decode("ascii")
    cmds = [
        f"echo {b} | base64 -d > /tmp/fix-merged-lab-ec2.sh",
        "chmod +x /tmp/fix-merged-lab-ec2.sh",
        "bash /tmp/fix-merged-lab-ec2.sh",
    ]
    OUT.write_text(json.dumps({"commands": cmds}), encoding="utf-8")
    print(OUT)

if __name__ == "__main__":
    main()
