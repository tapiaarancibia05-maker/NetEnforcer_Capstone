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

docker cp "${AUTH_LAB}" "${RAD}:/etc/raddb/mods-config/files/authorize.lab"
docker cp "${CLIENTS_LAB}" "${RAD}:/etc/raddb/clients.lab.conf"
docker cp "${RAD}:/etc/raddb/clients.conf" /tmp/clients.conf
docker cp "${RAD}:/etc/raddb/mods-config/files/authorize" /tmp/authorize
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

docker cp /tmp/clients.conf "${RAD}:/etc/raddb/clients.conf"
docker cp /tmp/authorize "${RAD}:/etc/raddb/mods-config/files/authorize"

if [ "${RESTART_RADIUS}" = "1" ]; then
  docker restart "${RAD}"
  sleep 4
  # Un reinicio borra los veth de containerlab: recrear fw1:eth3 ↔ radius:eth1.
  if ! nsenter -t "$(docker inspect -f '{{.State.Pid}}' "${RAD}")" -n ip link show eth1 >/dev/null 2>&1; then
    if command -v containerlab >/dev/null 2>&1; then
      containerlab tools veth create -a "${CLAB_PREFIX}-fw1:eth3" -b "${RAD}:eth1" >/dev/null \
        && echo "  enlace fw1:eth3 ↔ radius:eth1 recreado"
    fi
  fi
fi

if docker exec "${RAD}" grep -E '^[[:space:]]*secret[[:space:]]*=[[:space:]]*testing123' /etc/raddb/clients.conf; then
  echo "ERROR: clients.conf aún tiene secret = testing123 activo" >&2
  exit 1
fi
echo "RAD-01_OK: RADIUS sin testing123 activo (${RAD})"
