#!/bin/bash
# Obtiene publicIp del uplink Meraki via Dashboard API y actualiza swanctl + iptables si cambió.
# Ejecutado por netenforcer-peer-ip.timer cada 5 minutos.
# Ruta destino: /usr/local/sbin/actualizar-ip-peer-meraki-ec2.sh

set -euo pipefail

APP_ROOT="${APP_ROOT:-/opt/netenforcer/app}"
ENV_FILE="${APP_ENV:-${APP_ROOT}/.env}"
SWANCTL_CONF="/etc/swanctl/conf.d/meraki-mx.conf"
PROXY_SVC="/etc/systemd/system/ike-nfq-proxy.service"
STATE_DIR="/var/lib/netenforcer"
STATE_FILE="${STATE_DIR}/meraki-remote-ip"
LOG_TAG="[netenforcer-peer-ip]"

set -a; [ -f "${ENV_FILE}" ] && . "${ENV_FILE}"; set +a

# Org/red Net_EnforcerDuoc_2; se leen después del .env para que sus valores manden.
ORG_ID="${MERAKI_ORG_ID:-1799265}"
export NET_ID="${MERAKI_NETWORK_ID:-L_3893924827815216515}"
FALLBACK_IP="${MERAKI_PEER_FALLBACK_IP:-$(grep 'remote_addrs' "${SWANCTL_CONF}" | awk '{print $3}' | head -1)}"

if [ -z "${MERAKI_API_KEY:-}" ]; then
  echo "${LOG_TAG} ERROR: falta MERAKI_API_KEY en ${ENV_FILE}" >&2
  exit 1
fi

# Obtener publicIp del uplink activo (descarta IPs privadas RFC1918)
# El JSON va por variable de entorno: el heredoc de python3 ocupa su stdin.
export UPLINKS_JSON="$(curl -sf --max-time 15 \
  -H "X-Cisco-Meraki-API-Key: ${MERAKI_API_KEY}" \
  "https://api.meraki.com/api/v1/organizations/${ORG_ID}/appliance/uplink/statuses" || true)"
NEW_IP=$(python3 << 'PYEOF'
import sys, json, os
PRIVATE = ('10.','192.168.','172.16.','172.17.','172.18.','172.19.',
           '172.20.','172.21.','172.22.','172.23.','172.24.','172.25.',
           '172.26.','172.27.','172.28.','172.29.','172.30.','172.31.')
NET_ID = os.environ.get('NET_ID', '')
try:
    data = json.loads(os.environ.get('UPLINKS_JSON', ''))
    for dev in data:
        if dev.get('networkId') == NET_ID:
            for up in dev.get('uplinks', []):
                if up.get('status') not in ('Active', 'active', 'ready'):
                    continue
                for field in ('publicIp', 'ip'):
                    ip = up.get(field, '')
                    if ip and not any(ip.startswith(p) for p in PRIVATE):
                        print(ip)
                        sys.exit(0)
except Exception:
    pass
PYEOF
  2>/dev/null || true)

NEW_IP="$(printf '%s' "${NEW_IP}" | tr -d '[:space:]')"

if ! printf '%s' "${NEW_IP}" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$'; then
  echo "${LOG_TAG} API sin IP pública válida, usando fallback ${FALLBACK_IP}"
  NEW_IP="${FALLBACK_IP}"
fi

install -d -m 0755 "${STATE_DIR}"
OLD_IP=""
[ -f "${STATE_FILE}" ] && OLD_IP="$(tr -d '[:space:]' < "${STATE_FILE}")"
CURRENT_IP=$(grep 'remote_addrs' "${SWANCTL_CONF}" | awk '{print $3}' | head -1 | tr -d '[:space:]')

if [ "${NEW_IP}" = "${OLD_IP}" ] && [ "${NEW_IP}" = "${CURRENT_IP}" ]; then
  echo "${LOG_TAG} sin cambio (${NEW_IP})"
  exit 0
fi

echo "${LOG_TAG} actualizando ${CURRENT_IP:-?} -> ${NEW_IP}"
sed -i "s/remote_addrs = .*/remote_addrs = ${NEW_IP}/" "${SWANCTL_CONF}"

# Si cambió la IP: actualizar iptables y el unit del proxy
if [ -n "${OLD_IP}" ] && [ "${NEW_IP}" != "${OLD_IP}" ]; then
  iptables -D OUTPUT -p udp -d "${OLD_IP}" --dport 4500 -j NFQUEUE --queue-num 100 2>/dev/null || true
  iptables -D INPUT  -p udp -s "${OLD_IP}" --sport 500  --dport 4500 -j NFQUEUE --queue-num 101 2>/dev/null || true
  iptables -I OUTPUT -p udp -d "${NEW_IP}" --dport 4500 -j NFQUEUE --queue-num 100
  iptables -I INPUT  -p udp -s "${NEW_IP}" --sport 500  --dport 4500 -j NFQUEUE --queue-num 101
  sed -i "s/-d ${OLD_IP}/-d ${NEW_IP}/g; s/-s ${OLD_IP}/-s ${NEW_IP}/g" "${PROXY_SVC}"
  systemctl daemon-reload
  systemctl restart ike-nfq-proxy.service
fi

printf '%s\n' "${NEW_IP}" > "${STATE_FILE}"
/usr/sbin/swanctl --load-all 2>&1 | grep -vE 'failed to load|no authorities|no pools' || true
/usr/sbin/swanctl --terminate --ike meraki-mx 2>/dev/null || true
sleep 2
/usr/sbin/swanctl --initiate --child meraki-mx 2>&1 | tail -3 || true
echo "${LOG_TAG} listo: túnel apuntando a ${NEW_IP}"
