#!/usr/bin/env bash
# Despliega lab unificado (FRR + AAA) en EC2 netenforcer-lab.
# Requiere archivos en /opt/netenforcer/lab/ (lab.clab.yml + aaa/ + SoT FRR).
set -euo pipefail

LAB_ROOT="${LAB_ROOT:-/opt/netenforcer/lab}"
CLAB_PREFIX="clab-netenforcer-dev"
SOT_FRR="${SOT_FRR:-/opt/netenforcer/lab/sot/frr}"

echo "=== SYSLOG HOST DIR (persistencia) ==="
mkdir -p "${LAB_ROOT}/syslog/logs"
touch "${LAB_ROOT}/syslog/logs/messages"
chmod 755 "${LAB_ROOT}/syslog" "${LAB_ROOT}/syslog/logs"
chmod 644 "${LAB_ROOT}/syslog/logs/messages"

echo "=== CLAB DEPLOY ==="
cd "$LAB_ROOT"
containerlab deploy -t "$LAB_ROOT/lab.clab.yml" --reconfigure

echo "=== FRR SoT ==="
touch /tmp/vtysh.conf
for n in r1 r2 r3 r4 sw1; do
  C="${CLAB_PREFIX}-${n}"
  docker cp "${SOT_FRR}/${n}.conf" "${C}:/etc/frr/frr.conf"
  docker cp "${SOT_FRR}/../daemons.conf" "${C}:/etc/frr/daemons" 2>/dev/null \
    || docker cp "${LAB_ROOT}/frr/daemons.conf" "${C}:/etc/frr/daemons"
  docker cp /tmp/vtysh.conf "${C}:/etc/frr/vtysh.conf"
  docker exec "${C}" chown frr:frr /etc/frr/frr.conf /etc/frr/daemons /etc/frr/vtysh.conf
done

sleep 2
for n in r1 r2 r3 r4 sw1; do
  C="${CLAB_PREFIX}-${n}"
  docker exec "${C}" sh -c 'pkill -9 ospfd 2>/dev/null || true; rm -f /var/run/frr/ospfd.pid'
done
sleep 2
for n in r1 r2 r3 r4 sw1; do
  C="${CLAB_PREFIX}-${n}"
  docker exec "${C}" sh -c 'pgrep zebra >/dev/null || /usr/lib/frr/zebra -d -F traditional -A 127.0.0.1 -s 90000000'
  docker exec "${C}" /usr/lib/frr/ospfd -d -A 127.0.0.1
done
sleep 3
for n in r1 r2 r3 r4 sw1; do docker exec "${CLAB_PREFIX}-${n}" vtysh -b; done
sleep 5

echo "=== RADIUS ==="
RAD="${CLAB_PREFIX}-radius"
AUTH_LAB="${LAB_ROOT}/aaa/radius/authorize.lab"
CLIENTS_LAB="${LAB_ROOT}/aaa/radius/clients.lab.conf"
if [ ! -f "${AUTH_LAB}" ] || [ ! -f "${CLIENTS_LAB}" ]; then
  echo "ERROR: faltan secretos AAA en ${LAB_ROOT}/aaa/radius/" >&2
  echo "  Copia authorize.lab.example → authorize.lab y clients.lab.conf.example → clients.lab.conf" >&2
  echo "  (archivos reales no van a Git; ver 05_Laboratorio/dev/aaa/README.md)" >&2
  exit 1
fi
docker cp "${AUTH_LAB}" "${RAD}:/etc/raddb/mods-config/files/authorize.lab"
docker cp "${CLIENTS_LAB}" "${RAD}:/etc/raddb/clients.lab.conf"
docker cp "${RAD}:/etc/raddb/clients.conf" /tmp/clients.conf
docker cp "${RAD}:/etc/raddb/mods-config/files/authorize" /tmp/authorize
sed -i '/clients\.lab\.conf/d' /tmp/clients.conf
sed -i '/authorize\.lab/d' /tmp/authorize
echo '$INCLUDE clients.lab.conf' >> /tmp/clients.conf
echo '$INCLUDE authorize.lab' >> /tmp/authorize
docker cp /tmp/clients.conf "${RAD}:/etc/raddb/clients.conf"
docker cp /tmp/authorize "${RAD}:/etc/raddb/mods-config/files/authorize"
docker restart "${RAD}"
sleep 4

echo "=== FW1 BASELINE ==="
docker cp "${LAB_ROOT}/aaa/fw1-baseline-rules.sh" "${CLAB_PREFIX}-fw1:/tmp/fw1-baseline-rules.sh"
docker exec "${CLAB_PREFIX}-fw1" sh /tmp/fw1-baseline-rules.sh

echo "=== AUTH SCRIPT ==="
mkdir -p "${LAB_ROOT}/aaa/auth"
chmod +x "${LAB_ROOT}/aaa/auth/ne-auth-vtysh.sh"

echo "=== CHECKS ==="
docker ps --format '{{.Names}} {{.Status}}' | grep netenforcer-dev
docker exec "${CLAB_PREFIX}-r1" vtysh -c 'show ip ospf neighbor' | head -8
docker exec "${CLAB_PREFIX}-host-aaa" ping -c 2 -W 2 10.2.10.1 || true
# Credenciales solo desde entorno (nunca hardcode en el script versionado).
if [ -n "${NE_RADIUS_SECRET:-}" ] && [ -n "${NE_USER:-}" ] && [ -n "${NE_PASS:-}" ]; then
  docker exec "${RAD}" radtest "${NE_USER}" "${NE_PASS}" 127.0.0.1 0 "${NE_RADIUS_SECRET}" 2>&1 | tail -3
  NE_USER="${NE_USER}" NE_PASS="${NE_PASS}" NE_RADIUS_SECRET="${NE_RADIUS_SECRET}" \
    "${LAB_ROOT}/aaa/auth/ne-auth-vtysh.sh" r1 --check
else
  echo "AVISO: omite radtest/auth-check — define NE_RADIUS_SECRET, NE_USER y NE_PASS en el entorno"
fi

echo "DEPLOY_MERGED_OK"
