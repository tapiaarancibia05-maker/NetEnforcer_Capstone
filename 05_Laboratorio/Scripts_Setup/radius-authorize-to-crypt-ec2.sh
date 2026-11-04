#!/usr/bin/env bash
# Convierte Cleartext-Password → Crypt-Password (SHA-512) en authorize.lab.
# Control R1 / Msg 39 Gio. No imprime secretos.
#
# Uso (en la EC2):
#   sudo bash /opt/netenforcer/radius-authorize-to-crypt-ec2.sh
# Luego: sudo bash /opt/netenforcer/harden-radius-ec2.sh

set -euo pipefail

LAB_ROOT="${LAB_ROOT:-/opt/netenforcer/lab}"
AUTH_LAB="${AUTH_LAB:-${LAB_ROOT}/aaa/radius/authorize.lab}"

if [ ! -f "${AUTH_LAB}" ]; then
  echo "ERROR: falta ${AUTH_LAB}" >&2
  exit 1
fi

# Backup local (solo root) antes de tocar.
umask 077
cp -a "${AUTH_LAB}" "${AUTH_LAB}.bak-cleartext-$(date -u +%Y%m%dT%H%M%SZ)"

AUTH_LAB="${AUTH_LAB}" python3 - <<'PY'
import crypt
import os
import re
from pathlib import Path

path = Path(os.environ["AUTH_LAB"])
text = path.read_text(encoding="utf-8", errors="replace")
# Quitar CRLF por si quedó de una copia Windows.
text = text.replace("\r\n", "\n").replace("\r", "\n")

pat = re.compile(
    r"^(\S+)\s+Cleartext-Password\s*:=\s*\"([^\"]*)\"\s*$",
    re.MULTILINE,
)

converted = 0

def _repl(match: re.Match[str]) -> str:
    global converted
    user = match.group(1)
    password = match.group(2)
    hashed = crypt.crypt(password, crypt.METHOD_SHA512)
    # El hash va tal cual: FreeRADIUS 3 no trata '$' como especial en el users file
    # (con '$$' compara contra un hash que no existe y rechaza toda clave).
    converted += 1
    return f'{user} Crypt-Password := "{hashed}"'


new_text, n = pat.subn(_repl, text)
if n == 0 and "Cleartext-Password" in text:
    raise SystemExit(
        "ERROR: hay Cleartext-Password pero no matcheó el patrón (revisar comillas)"
    )
if n == 0 and "Crypt-Password" in text:
    print("OK: authorize.lab ya usa Crypt-Password (sin cambios)")
else:
    path.write_text(new_text, encoding="utf-8")
    print(f"OK: convertidos {n} usuario(s) a Crypt-Password (SHA-512)")
PY

# 644: el contenedor lo lee por bind mount como usuario freerad. Con 600 FreeRADIUS no arranca
# ("Could not open included file ... authorize.lab: Permission denied").
chmod 644 "${AUTH_LAB}"
echo "RADIUS_CRYPT_OK: ${AUTH_LAB}"
