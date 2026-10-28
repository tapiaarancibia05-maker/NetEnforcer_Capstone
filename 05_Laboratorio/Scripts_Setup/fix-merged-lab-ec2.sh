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

# No matar ospfd si ya corre (pid-lock / crash en boot). Solo arrancar faltantes.
for n in r1 r2 r3 r4 sw1; do
  C="${PREFIX}-${n}"
  docker inspect "${C}" >/dev/null 2>&1 || continue
  docker exec "${C}" sh -c 'pgrep -x zebra >/dev/null || /usr/lib/frr/zebra -d -F traditional -A 127.0.0.1 -s 90000000'
  docker exec "${C}" sh -c 'pgrep -x ospfd >/dev/null || /usr/lib/frr/ospfd -d -A 127.0.0.1'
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
docker cp /tmp/clients.conf "${RAD}:/etc/raddb/clients.conf"
docker cp /tmp/authorize "${RAD}:/etc/raddb/mods-config/files/authorize"
docker restart "${RAD}"
sleep 4

chmod +x "${LAB}/aaa/auth/ne-auth-vtysh.sh"
sed -i 's/\r$//' "${LAB}/aaa/auth/ne-auth-vtysh.sh"

docker exec "${PREFIX}-r1" vtysh -c 'show ip ospf neighbor' | head -8
if [ -n "${NE_RADIUS_SECRET:-}" ] && [ -n "${NE_USER:-}" ] && [ -n "${NE_PASS:-}" ]; then
  docker exec "${RAD}" radtest "${NE_USER}" "${NE_PASS}" 127.0.0.1 0 "${NE_RADIUS_SECRET}" 2>&1 | tail -2
  NE_USER="${NE_USER}" NE_PASS="${NE_PASS}" NE_RADIUS_SECRET="${NE_RADIUS_SECRET}" \
    "${LAB}/aaa/auth/ne-auth-vtysh.sh" r1 --check
else
  echo "AVISO: omite radtest/auth-check — define NE_RADIUS_SECRET, NE_USER y NE_PASS"
fi
echo FIX_MERGED_OK
