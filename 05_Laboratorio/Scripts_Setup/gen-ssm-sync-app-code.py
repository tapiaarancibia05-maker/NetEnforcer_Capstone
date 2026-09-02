"""Sube codigo NetEnforcer (app) a la EC2 para pip install -e.

Uso:
  python gen-ssm-sync-app-code.py
  # Genera ssm-sync-app-code-NN.json (lotes <= 18 comandos por SSM)
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
CODE = ROOT / "03_Codigo_Fuente"
SOT = ROOT / "04_Source_of_Truth"
REMOTE_PREFIX = "/opt/netenforcer/app"
CHUNK_SIZE = 3500
MAX_CMDS_PER_DOC = 18

GLOBS = [
    "pyproject.toml",
    "requirements.txt",
    ".env.ec2.example",
    "config/inventory/*.yaml",
    "src/netenforcer/**/*.py",
]


def collect_files() -> list[Path]:
    files: list[Path] = []
    for pattern in GLOBS:
        files.extend(CODE.glob(pattern))
    for p in sorted(SOT.rglob("*")):
        if p.is_file() and p.stat().st_size > 0:
            files.append(p)
    return sorted(set(files))


def rel_remote(path: Path) -> str:
    if path.is_relative_to(CODE):
        return f"{REMOTE_PREFIX}/03_Codigo_Fuente/{path.relative_to(CODE).as_posix()}"
    if path.is_relative_to(SOT):
        return f"{REMOTE_PREFIX}/04_Source_of_Truth/{path.relative_to(SOT).as_posix()}"
    raise ValueError(path)


def upload_file_cmds(local: Path, remote: str) -> list[str]:
    data = base64.b64encode(local.read_bytes()).decode("ascii")
    tmp = f"{remote}.b64"
    parent = remote.rsplit("/", 1)[0]
    cmds = [f"mkdir -p {parent}", f"rm -f {tmp}"]
    for i in range(0, len(data), CHUNK_SIZE):
        chunk = data[i : i + CHUNK_SIZE]
        cmds.append(f"echo -n '{chunk}' >> {tmp}")
    cmds.append(f"base64 -d {tmp} > {remote}")
    cmds.append(f"rm -f {tmp}")
    return cmds


def chunk_sequences(sequences: list[list[str]]) -> list[list[str]]:
    """Agrupa por archivo completo; no parte un upload a la mitad."""
    batches: list[list[str]] = []
    current: list[str] = []
    for seq in sequences:
        for cmd in seq:
            if len(cmd) > 4000:
                raise ValueError(f"Comando demasiado largo ({len(cmd)}): {cmd[:80]}...")
        if len(current) + len(seq) > MAX_CMDS_PER_DOC and current:
            batches.append(current)
            current = []
        current.extend(seq)
        if len(current) >= MAX_CMDS_PER_DOC:
            batches.append(current)
            current = []
    if current:
        batches.append(current)
    return batches


def main() -> None:
    for old in OUT_DIR.glob("ssm-sync-app-code*.json"):
        old.unlink()

    files = collect_files()
    sequences: list[list[str]] = [
        [
            f"mkdir -p {REMOTE_PREFIX}/03_Codigo_Fuente",
            f"mkdir -p {REMOTE_PREFIX}/04_Source_of_Truth",
        ]
    ]
    for local in files:
        sequences.append(upload_file_cmds(local, rel_remote(local)))

    sequences.append(
        [
            "apt-get update -qq",
            "apt-get install -y -qq python3-venv python3-pip",
            f"test -f {REMOTE_PREFIX}/.env || cp {REMOTE_PREFIX}/03_Codigo_Fuente/.env.ec2.example {REMOTE_PREFIX}/.env",
            f"rm -rf {REMOTE_PREFIX}/03_Codigo_Fuente/venv",
            f"cd {REMOTE_PREFIX}/03_Codigo_Fuente && python3 -m venv venv",
            f"{REMOTE_PREFIX}/03_Codigo_Fuente/venv/bin/pip install --upgrade pip wheel",
            f"{REMOTE_PREFIX}/03_Codigo_Fuente/venv/bin/pip install 'setuptools<70'",
            f"{REMOTE_PREFIX}/03_Codigo_Fuente/venv/bin/pip install -r {REMOTE_PREFIX}/03_Codigo_Fuente/requirements.txt",
            f"{REMOTE_PREFIX}/03_Codigo_Fuente/venv/bin/pip install -e {REMOTE_PREFIX}/03_Codigo_Fuente",
        ]
    )

    batches = chunk_sequences(sequences)
    paths: list[Path] = []
    for idx, batch in enumerate(batches, start=1):
        out = OUT_DIR / f"ssm-sync-app-code-{idx:02d}.json"
        out.write_text(json.dumps({"commands": batch}), encoding="utf-8")
        paths.append(out)

    manifest = OUT_DIR / "ssm-sync-app-code-manifest.json"
    manifest.write_text(
        json.dumps({"batches": [p.name for p in paths], "files": len(files)}),
        encoding="utf-8",
    )
    print(f"Sync: {len(files)} archivos, {len(batches)} lotes SSM")
    for p in paths:
        print(f"  {p.name}")


if __name__ == "__main__":
    main()
