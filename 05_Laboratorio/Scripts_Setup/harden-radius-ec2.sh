#!/usr/bin/env bash
# RAD-01: aplicar clients/authorize del lab y sustituir testing123 en cada arranque.
#
# El contenedor FreeRADIUS nace con el secreto de fábrica en localhost; un
# reinicio de la EC2 (o recreate de containerlab) lo vuelve a traer. Este
# script debe correr tras cada deploy/boot, con NE_RADIUS_SECRET solo en
# /etc/netenforcer/secretos.env (nunca en Git).
#
# Uso:
#   sudo bash harden-radius-ec2.sh
# Instalado en EC2: sudo bash /opt/netenforcer/harden-radius-ec2.sh

set -euo pipefail

CLAB_PREFIX="${CLAB_PREFIX:-clab-netenforcer-dev}"
LAB_ROOT="${LAB_ROOT:-/opt/netenforcer/lab}"
RAD="${CLAB_PREFIX}-radius"
AUTH_LAB="${LAB_ROOT}/aaa/radius/authorize.lab"
CLIENTS_LAB="${LAB_ROOT}/aaa/radius/clients.lab.conf"
RESTART_RADIUS="${RESTART_RADIUS:-1}"

if ! docker inspect "${RAD}" >/dev/null 2>&1; then
  echo "ERROR: no está el contenedor ${RAD}" >&2
  exit 1
fi
if [ ! -f "${AUTH_LAB}" ] || [ ! -f "${CLIENTS_LAB}" ]; then
  echo "ERROR: faltan ${AUTH_LAB} o ${CLIENTS_LAB}" >&2
  exit 1
fi

if [ -z "${NE_RADIUS_SECRET:-}" ] && [ -f /etc/netenforcer/secretos.env ]; then
  NE_RADIUS_SECRET="$(grep -E '^NE_RADIUS_SECRET=' /etc/netenforcer/secretos.env | cut -d= -f2-)"
  export NE_RADIUS_SECRET
fi
if [ -z "${NE_RADIUS_SECRET:-}" ]; then
  echo "ERROR: NE_RADIUS_SECRET vacío (export o /etc/netenforcer/secretos.env)" >&2
  exit 1
fi

# Host legible por freerad vía bind (644) y hashes Crypt con un solo '$'. FreeRADIUS 3 no trata
# '$' como especial en el users file: con '$$' compara contra un hash que no existe y rechaza
# toda clave (en PRD no hubo ningún login exitoso hasta el 2026-11-04). Se corrigen los '$$'
# que hayan dejado versiones anteriores de este script.
chmod 644 "${AUTH_LAB}" "${CLIENTS_LAB}" || true
AUTH_LAB="${AUTH_LAB}" python3 - <<'PY'
import os
import re
from pathlib import Path

path = Path(os.environ["AUTH_LAB"])
text = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")


fixed = 0


def unesc(m: re.Match[str]) -> str:
    global fixed
    user, hashed = m.group(1), m.group(2)
    if "$$" not in hashed:
        return m.group(0)
    fixed += 1
    return f'{user} Crypt-Password := "{hashed.replace("$$", "$")}"'


new_text = re.sub(
    r'^(\S+)\s+Crypt-Password\s*:=\s*"([^"]*)"\s*$',
    unesc,
    text,
    flags=re.MULTILINE,
)
if fixed:
    path.write_text(new_text, encoding="utf-8")
    print(f"  Crypt-Password: '$$' → '$' en {fixed} usuario(s)")
PY

# /etc/raddb → /etc/freeradius (symlink). Con binds de clab, docker cp sobre
# authorize.lab/clients.lab.conf falla ("device or resource busy"): el host manda.
_is_bind_dest() {
  local dest="$1"
  docker inspect -f '{{range .Mounts}}{{println .Destination}}{{end}}' "${RAD}" \
    | grep -qx "${dest}"
}

AUTH_DEST="/etc/freeradius/mods-config/files/authorize.lab"
CLIENTS_LAB_DEST="/etc/freeradius/clients.lab.conf"
CLIENTS_DEST="/etc/freeradius/clients.conf"
AUTHORIZE_DEST="/etc/freeradius/mods-config/files/authorize"

docker start "${RAD}" >/dev/null 2>&1 || true
sleep 2

if _is_bind_dest "${AUTH_DEST}"; then
  echo "  authorize.lab: bind mount (host ${AUTH_LAB})"
else
  docker cp "${AUTH_LAB}" "${RAD}:${AUTH_DEST}"
fi
if _is_bind_dest "${CLIENTS_LAB_DEST}"; then
  echo "  clients.lab.conf: bind mount (host ${CLIENTS_LAB})"
else
  docker cp "${CLIENTS_LAB}" "${RAD}:${CLIENTS_LAB_DEST}"
fi

docker cp "${RAD}:${CLIENTS_DEST}" /tmp/clients.conf
docker cp "${RAD}:${AUTHORIZE_DEST}" /tmp/authorize
sed -i '/clients\.lab\.conf/d' /tmp/clients.conf
sed -i '/authorize\.lab/d' /tmp/authorize
printf '%s\n' '$INCLUDE clients.lab.conf' >> /tmp/clients.conf
printf '%s\n' '$INCLUDE authorize.lab' >> /tmp/authorize

# Sustitución segura (el secreto puede traer /, &, etc.; sed -i s/// falla).
NE_RADIUS_SECRET="${NE_RADIUS_SECRET}" python3 - <<'PY'
import os
from pathlib import Path

secret = os.environ["NE_RADIUS_SECRET"]
path = Path("/tmp/clients.conf")
text = path.read_text(encoding="utf-8", errors="replace")
if "testing123" not in text and secret not in text:
    raise SystemExit("clients.conf no tiene testing123 ni el secreto actual; revisar plantilla")
path.write_text(text.replace("testing123", secret), encoding="utf-8")
PY

docker cp /tmp/clients.conf "${RAD}:${CLIENTS_DEST}"
docker cp /tmp/authorize "${RAD}:${AUTHORIZE_DEST}"

# Permisos: binds quedan 644 en host; archivos internos del contenedor → freerad.
docker exec -u root "${RAD}" chown freerad:freerad \
  "${AUTHORIZE_DEST}" "${CLIENTS_DEST}" || true
if ! _is_bind_dest "${AUTH_DEST}"; then
  docker exec -u root "${RAD}" chown freerad:freerad "${AUTH_DEST}" || true
  docker exec -u root "${RAD}" chmod 640 "${AUTH_DEST}" || true
fi
if ! _is_bind_dest "${CLIENTS_LAB_DEST}"; then
  docker exec -u root "${RAD}" chown freerad:freerad "${CLIENTS_LAB_DEST}" || true
  docker exec -u root "${RAD}" chmod 640 "${CLIENTS_LAB_DEST}" || true
fi
if [ "${RESTART_RADIUS}" = "1" ]; then
  docker restart "${RAD}"
  sleep 4
  # Un reinicio borra los veth de containerlab: recrear fw1:eth3 ↔ radius:eth1.
  # Si queda eth3 huérfano en fw1 (LOWERLAYERDOWN), borrar antes de create.
  if ! nsenter -t "$(docker inspect -f '{{.State.Pid}}' "${RAD}")" -n ip link show eth1 >/dev/null 2>&1; then
    if command -v containerlab >/dev/null 2>&1; then
      docker exec "${CLAB_PREFIX}-fw1" ip link delete eth3 2>/dev/null || true
      docker exec "${RAD}" ip link delete eth1 2>/dev/null || true
      containerlab tools veth create -a "${CLAB_PREFIX}-fw1:eth3" -b "${RAD}:eth1" >/dev/null \
        && echo "  enlace fw1:eth3 - radius:eth1 recreado"
    fi
  fi
  # EC2-15: el enlace recreado nace sin IP; reponer fw1:eth3 y radius:eth1 desde netns-addr.conf
  # (mismo formato que aplica deploy-lab-merged-ec2.sh: nodo interfaz cidr [gateway prefijos...]).
  NETNS_CONF="${NETNS_CONF:-${LAB_ROOT}/propuesta_ha/netns-addr.conf}"
  if [ -f "${NETNS_CONF}" ]; then
    { grep -E '^(fw1[[:space:]]+eth3|radius[[:space:]]+eth1)[[:space:]]' "${NETNS_CONF}" || true; } \
      | while read -r n ifc cidr gw prefixes; do
        pid="$(docker inspect -f '{{.State.Pid}}' "${CLAB_PREFIX}-${n}" 2>/dev/null)" || continue
        if nsenter -t "${pid}" -n ip addr replace "${cidr}" dev "${ifc}" \
          && nsenter -t "${pid}" -n ip link set "${ifc}" up; then
          for p in ${prefixes}; do
            nsenter -t "${pid}" -n ip route replace "${p}" via "${gw}" \
              || echo "  AVISO: ${n} sin ruta ${p} via ${gw}" >&2
          done
          echo "  ${n} ${ifc} ${cidr}"
        else
          echo "  AVISO: no se pudo asignar ${cidr} a ${n}:${ifc} (EC2-15)" >&2
        fi
      done
  else
    echo "  AVISO: no está ${NETNS_CONF}; fw1:eth3 y radius:eth1 quedan sin IP (EC2-15)" >&2
  fi
fi

if docker exec "${RAD}" grep -E '^[[:space:]]*secret[[:space:]]*=[[:space:]]*testing123' /etc/raddb/clients.conf; then
  echo "ERROR: clients.conf aún tiene secret = testing123 activo" >&2
  exit 1
fi
echo "RAD-01_OK: RADIUS sin testing123 activo (${RAD})"
