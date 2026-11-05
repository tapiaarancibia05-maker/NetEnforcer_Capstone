#!/usr/bin/env bash
# Agrega o actualiza usuarios RADIUS personales en authorize.lab (login de ne-acceso).
# Recibe por stdin una línea por usuario: "<usuario> <hash SHA-512 crypt>" (openssl passwd -6).
# Nunca recibe claves en claro: el hash se genera en el PC de quien entrega las claves.
#
# Uso (en la EC2):
#   printf '%s\n' 'constanza $6$...' 'giovanni $6$...' | sudo bash radius-usuarios-ec2.sh
#
# Respalda authorize.lab, deja los hashes con un solo '$' y el archivo en 644 (el contenedor lo
# lee por bind mount), reinicia el contenedor radius y, si FreeRADIUS no queda listo, restaura.

set -euo pipefail

CLAB_PREFIX="${CLAB_PREFIX:-clab-netenforcer-dev}"
RAD="${CLAB_PREFIX}-radius"
AUTH_LAB="${AUTH_LAB:-/opt/netenforcer/lab/aaa/radius/authorize.lab}"
BK="/opt/netenforcer/backups/authorize.lab.antes-usuarios-$(date -u +%Y%m%dT%H%M%SZ)"

if [ ! -f "${AUTH_LAB}" ]; then
  echo "ERROR: falta ${AUTH_LAB}" >&2
  exit 1
fi

ENTRADA="$(mktemp)"
trap 'rm -f "${ENTRADA}"' EXIT
cat > "${ENTRADA}"

mkdir -p "$(dirname "${BK}")"
cp -p "${AUTH_LAB}" "${BK}"
chmod 600 "${BK}"
echo "respaldo=${BK}"

AUTH_LAB="${AUTH_LAB}" ENTRADA="${ENTRADA}" python3 - <<'PY'
import os
import re
from pathlib import Path

path = Path(os.environ["AUTH_LAB"])
text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
usuario_ok = re.compile(r"^[a-z][a-z0-9._-]{1,31}$")
hash_ok = re.compile(r"^\$6\$[^\s\"$]+\$[A-Za-z0-9./]{86}$")

for n, linea in enumerate(Path(os.environ["ENTRADA"]).read_text().splitlines(), 1):
    if not linea.strip():
        continue
    partes = linea.split()
    if len(partes) != 2 or not usuario_ok.match(partes[0]) or not hash_ok.match(partes[1]):
        raise SystemExit(f"ERROR: línea {n} no es '<usuario> <hash SHA-512>'")
    usuario, hashed = partes
    bloque = (
        f'{usuario} Crypt-Password := "{hashed}"\n'
        f'\tReply-Message := "NetEnforcer lab - {usuario}"\n'
    )
    # Reemplaza el bloque del usuario (línea de clave + líneas de respuesta con sangría).
    patron = re.compile(rf"^{re.escape(usuario)}\s+Crypt-Password[^\n]*\n(?:[ \t]+[^\n]*\n)*", re.M)
    if patron.search(text):
        text = patron.sub(lambda _m: bloque, text, count=1)
        print(f"actualizado={usuario}")
    else:
        text = text.rstrip("\n") + "\n\n" + bloque
        print(f"agregado={usuario}")

path.write_text(text, encoding="utf-8")
PY

chmod 644 "${AUTH_LAB}"

# Si el users file no se puede leer, el contenedor entra en ciclo de reinicio (RestartCount sube).
# El proceso del contenedor se llama freeradius (no radiusd).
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

grep -E '^[a-z][a-z0-9._-]*[[:space:]]+Crypt-Password' "${AUTH_LAB}" | awk '{print "usuario=" $1}'
echo DONE
