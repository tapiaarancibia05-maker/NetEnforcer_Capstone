#!/usr/bin/env bash
# Desactiva operador1/operador2 en authorize.lab (AAA-04 → cumple).
# Comenta los bloques Crypt-Password; no borra el historial del archivo.
# Uso (en la EC2 PRD):
#   sudo bash radius-desactivar-operadores-ec2.sh

set -euo pipefail

CLAB_PREFIX="${CLAB_PREFIX:-clab-netenforcer-dev}"
RAD="${CLAB_PREFIX}-radius"
AUTH_LAB="${AUTH_LAB:-/opt/netenforcer/lab/aaa/radius/authorize.lab}"
BK="/opt/netenforcer/backups/authorize.lab.antes-desact-ops-$(date -u +%Y%m%dT%H%M%SZ)"

if [ ! -f "${AUTH_LAB}" ]; then
  echo "ERROR: falta ${AUTH_LAB}" >&2
  exit 1
fi

mkdir -p "$(dirname "${BK}")"
cp -p "${AUTH_LAB}" "${BK}"
chmod 600 "${BK}"
echo "respaldo=${BK}"

AUTH_LAB="${AUTH_LAB}" python3 - <<'PY'
import os
import re
from pathlib import Path

path = Path(os.environ["AUTH_LAB"])
text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
removed = []
for user in ("operador1", "operador2"):
    patron = re.compile(
        rf"^{re.escape(user)}\s+Crypt-Password[^\n]*\n(?:[ \t]+[^\n]*\n)*",
        re.M,
    )
    if not patron.search(text):
        print(f"ausente={user}")
        continue
    text = patron.sub(
        f"# DESACTIVADO AAA-04 ({user}) — ver Msg 45 Constanza / Msg 67 Gio\n",
        text,
        count=1,
    )
    removed.append(user)
    print(f"desactivado={user}")

path.write_text(text, encoding="utf-8")
if not removed:
    print("nada_que_hacer")
PY

chmod 644 "${AUTH_LAB}"

docker restart "${RAD}" >/dev/null
sleep 8
if [ "$(docker inspect -f '{{.State.Status}} {{.RestartCount}}' "${RAD}")" = "running 0" ] \
  && docker exec "${RAD}" pgrep freeradius >/dev/null 2>&1; then
  echo "radius=listo"
else
  echo "ERROR: FreeRADIUS no quedó listo; restauro ${BK}" >&2
  cp "${BK}" "${AUTH_LAB}"
  chmod 644 "${AUTH_LAB}"
  docker restart "${RAD}" >/dev/null
  exit 1
fi

# Verificación: no deben quedar entradas activas.
if grep -E '^(operador1|operador2)[[:space:]]+Crypt-Password' "${AUTH_LAB}"; then
  echo "ERROR: aún hay Crypt-Password activo para operador*" >&2
  exit 1
fi
echo "usuarios_activos=$(grep -E '^[a-z][a-z0-9._-]*[[:space:]]+Crypt-Password' "${AUTH_LAB}" | awk '{print $1}' | tr '\n' ' ')"
echo DONE
