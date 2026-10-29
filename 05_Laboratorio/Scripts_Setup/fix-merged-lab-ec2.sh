#!/usr/bin/env bash
# Post-deploy: FRR OSPF + RADIUS + auth (lab unificado).
set -euo pipefail
PREFIX="clab-netenforcer-dev"
LAB="/opt/netenforcer/lab"
SOT="${LAB}/sot/frr"

touch /tmp/vtysh.conf
for n in r1 r2 r3 r4 sw1; do
  C="${PREFIX}-${n}"
  docker cp "${SOT}/${n}.conf" "${C}:/etc/frr/frr.conf"
  docker cp "${LAB}/sot/daemons.conf" "${C}:/etc/frr/daemons"
  docker cp /tmp/vtysh.conf "${C}:/etc/frr/vtysh.conf"
  docker exec "${C}" chown frr:frr /etc/frr/frr.conf /etc/frr/daemons /etc/frr/vtysh.conf
done

# No matar ospfd si ya corre (pid-lock). Detectar por pidfile; start fallido no aborta.
frr_up() {
  docker exec "$1" sh -c \
    "test -f /var/run/frr/$2.pid && kill -0 \"\$(cat /var/run/frr/$2.pid)\" 2>/dev/null" \
    >/dev/null 2>&1
}
for n in r1 r2 r3 r4 sw1; do
  C="${PREFIX}-${n}"
  docker inspect "${C}" >/dev/null 2>&1 || continue
  if ! frr_up "${C}" zebra; then
    docker exec "${C}" /usr/lib/frr/zebra -d -F traditional -A 127.0.0.1 -s 90000000 || true
  fi
  if ! frr_up "${C}" ospfd; then
    docker exec "${C}" /usr/lib/frr/ospfd -d -A 127.0.0.1 || true
  fi
done
sleep 3
for n in r1 r2 r3 r4 sw1; do
  docker inspect "${PREFIX}-${n}" >/dev/null 2>&1 || continue
  docker exec "${PREFIX}-${n}" vtysh -b
done
sleep 5

RAD="${PREFIX}-radius"
AUTH_LAB="${LAB}/aaa/radius/authorize.lab"
CLIENTS_LAB="${LAB}/aaa/radius/clients.lab.conf"
if [ ! -f "${AUTH_LAB}" ] || [ ! -f "${CLIENTS_LAB}" ]; then
  echo "ERROR: faltan ${AUTH_LAB} o ${CLIENTS_LAB} (copiar desde *.example)" >&2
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
# RAD-01: reemplazar secreto de fábrica del localhost (testing123).
if [ -z "${NE_RADIUS_SECRET:-}" ] && [ -f /etc/netenforcer/secretos.env ]; then
  # shellcheck disable=SC1091
  NE_RADIUS_SECRET="$(grep -E '^NE_RADIUS_SECRET=' /etc/netenforcer/secretos.env | cut -d= -f2-)"
  export NE_RADIUS_SECRET
fi
if [ -n "${NE_RADIUS_SECRET:-}" ]; then
  sed -i "s/testing123/${NE_RADIUS_SECRET}/g" /tmp/clients.conf
fi
docker cp /tmp/clients.conf "${RAD}:/etc/raddb/clients.conf"
docker cp /tmp/authorize "${RAD}:/etc/raddb/mods-config/files/authorize"
docker restart "${RAD}"
sleep 4

chmod +x "${LAB}/aaa/auth/ne-auth-vtysh.sh"
sed -i 's/\r$//' "${LAB}/aaa/auth/ne-auth-vtysh.sh"

# Msg 19 R4: hostname + syslogd -R (mismo criterio que deploy-lab-merged-ec2.sh).
SYSLOG_REMOTO="${SOT}/../syslog-remoto"
if [ -f "${SYSLOG_REMOTO}" ]; then
  DEST="$(head -1 "${SYSLOG_REMOTO}")"
  echo "=== SYSLOG REMOTO ==="
  for n in r1 r2 r3 r4 sw1 fwa fwb; do
    C="${PREFIX}-${n}"
    docker inspect "${C}" >/dev/null 2>&1 || continue
    if docker exec "${C}" sh -c \
      "printf '%s\n' '${n}' > /etc/hostname; hostname '${n}' 2>/dev/null || true; \
       pkill syslogd 2>/dev/null || true; syslogd -R ${DEST} -L"; then
      echo "  ${n}: hostname=${n} syslog → ${DEST}"
    else
      echo "  AVISO: ${n} sin reenvío de syslog"
    fi
  done
fi

docker exec "${PREFIX}-r1" vtysh -c 'show ip ospf neighbor' | head -8
if [ -n "${NE_RADIUS_SECRET:-}" ] && [ -n "${NE_USER:-}" ] && [ -n "${NE_PASS:-}" ]; then
  docker exec "${RAD}" radtest "${NE_USER}" "${NE_PASS}" 127.0.0.1 0 "${NE_RADIUS_SECRET}" 2>&1 | tail -2
  NE_USER="${NE_USER}" NE_PASS="${NE_PASS}" NE_RADIUS_SECRET="${NE_RADIUS_SECRET}" \
    "${LAB}/aaa/auth/ne-auth-vtysh.sh" r1 --check
else
  echo "AVISO: omite radtest/auth-check — define NE_RADIUS_SECRET, NE_USER y NE_PASS"
fi
echo FIX_MERGED_OK
