#!/bin/bash
# Instala el túnel IPsec IKEv2 (strongSwan swanctl) + proxy NFQUEUE en una EC2.
#
# Contexto: El Meraki MX está detrás de doble NAT (router Movistar → Meraki WAN).
# El proxy NFQUEUE resuelve la incompatibilidad: strongSwan envía IKE en UDP 4500
# con NONESP marker, pero el Meraki responde en UDP 500 sin marker.
#
# Uso:
#   sudo LOCAL_EIP=<EIP de la EC2> MERAKI_IP=<IP pública del MX> bash instalar-vpn-meraki-ec2.sh
#
# Variables de entorno requeridas (o las lee de /opt/netenforcer/app/.env):
#   LOCAL_EIP      EIP de la instancia (id IKE local) — se autodetecta si no se da
#   LOCAL_PRIV_IP  IP privada de la instancia (10.10.1.x) — se autodetecta si no se da
#   MERAKI_IP      IP pública del Meraki (o MERAKI_PEER_FALLBACK_IP del .env)
#   PSK            Pre-shared key del túnel

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# ── Parámetros ────────────────────────────────────────────────────────────────
LOCAL_EIP="${LOCAL_EIP:-}"
LOCAL_PRIV_IP="${LOCAL_PRIV_IP:-$(hostname -I | awk '{print $1}')}"
MERAKI_IP="${MERAKI_IP:-}"
PSK="${PSK:-}"

APP_ENV="/opt/netenforcer/app/.env"
if [ -f "${APP_ENV}" ]; then
  set -a; . "${APP_ENV}"; set +a
fi

if [ -z "${LOCAL_EIP}" ]; then
  LOCAL_EIP=$(curl -sf http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || true)
fi

if [ -z "${LOCAL_EIP}" ]; then
  echo "ERROR: LOCAL_EIP no definido y no se pudo autodetectar." >&2
  exit 1
fi

MERAKI_IP="${MERAKI_IP:-${MERAKI_PEER_FALLBACK_IP:-}}"
if [ -z "${MERAKI_IP}" ]; then
  echo "ERROR: MERAKI_IP no definido (ni MERAKI_PEER_FALLBACK_IP en el .env)." >&2
  exit 1
fi

if [ -z "${PSK}" ]; then
  echo "ERROR: PSK no definido." >&2
  exit 1
fi

echo ">>> LOCAL_EIP=${LOCAL_EIP}  LOCAL_PRIV_IP=${LOCAL_PRIV_IP}  MERAKI_IP=${MERAKI_IP}"

# ── 1. Paquetes ───────────────────────────────────────────────────────────────
echo "[1/6] Instalando paquetes..."
apt-get update -qq
apt-get install -y -qq strongswan strongswan-swanctl libcharon-extra-plugins \
  python3-pip python3-dev libnetfilter-queue-dev
pip3 install --quiet --break-system-packages netfilterqueue scapy 2>/dev/null || \
  apt-get install -y -qq python3-netfilterqueue python3-scapy 2>/dev/null || true

# ── 2. Proxy NFQUEUE ─────────────────────────────────────────────────────────
echo "[2/6] Instalando proxy IKE NFQUEUE..."
cp "${SCRIPT_DIR}/ike_nfq_proxy.py" /opt/ike_nfq_proxy.py
chmod +x /opt/ike_nfq_proxy.py

# Reemplazar IP del Meraki en el service unit
sed "s/__MERAKI_IP__/${MERAKI_IP}/g" \
  "${SCRIPT_DIR}/ike-nfq-proxy.service" \
  > /etc/systemd/system/ike-nfq-proxy.service

# ── 3. Drop-in strongswan-starter ────────────────────────────────────────────
echo "[3/6] Configurando drop-in strongswan-starter..."
mkdir -p /etc/systemd/system/strongswan-starter.service.d
cp "${SCRIPT_DIR}/strongswan-after-proxy.conf" \
  /etc/systemd/system/strongswan-starter.service.d/after-proxy.conf

# ── 4. swanctl config ─────────────────────────────────────────────────────────
echo "[4/6] Escribiendo /etc/swanctl/conf.d/meraki-mx.conf..."
mkdir -p /etc/swanctl/conf.d
cat > /etc/swanctl/conf.d/meraki-mx.conf << SWAN_EOF
connections {
    meraki-mx {
        version = 2
        local_addrs  = ${LOCAL_PRIV_IP}
        remote_addrs = ${MERAKI_IP}
        encap   = yes
        dpd_delay = 30s
        mobike  = no

        local  { auth = psk; id = ${LOCAL_EIP} }
        remote { auth = psk }

        proposals = aes256-sha256-modp2048, aes128-sha1-modp1024, 3des-sha1-modp1024

        children {
            meraki-mx {
                local_ts  = 172.20.20.0/24, 10.10.1.0/24
                remote_ts = 192.168.128.0/24, 192.168.100.0/24
                esp_proposals = aes256-sha256-modp2048, aes128-sha1, 3des-sha1
                start_action = start
                dpd_action   = restart
                if_id_in  = 42
                if_id_out = 42
            }
        }
    }
}

secrets {
    ike-meraki {
        id     = ${LOCAL_EIP}
        secret = "${PSK}"
    }
}
SWAN_EOF

# ── 5. Timer peer-IP ──────────────────────────────────────────────────────────
echo "[5/6] Instalando timer de actualización de IP del peer..."
cp "${SCRIPT_DIR}/actualizar-ip-peer-meraki-ec2.sh" \
  /usr/local/sbin/actualizar-ip-peer-meraki-ec2.sh
chmod +x /usr/local/sbin/actualizar-ip-peer-meraki-ec2.sh

cat > /etc/systemd/system/netenforcer-peer-ip.service << 'SVC_EOF'
[Unit]
Description=Actualiza remote peer IP del túnel Meraki en swanctl
After=network-online.target ike-nfq-proxy.service strongswan-starter.service
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/actualizar-ip-peer-meraki-ec2.sh
SVC_EOF

cat > /etc/systemd/system/netenforcer-peer-ip.timer << 'TMR_EOF'
[Unit]
Description=Verifica IP pública del peer Meraki cada 5 minutos

[Timer]
OnBootSec=90
OnUnitActiveSec=5min

[Install]
WantedBy=timers.target
TMR_EOF

# ── 6. Habilitar y arrancar ───────────────────────────────────────────────────
echo "[6/6] Habilitando y arrancando servicios..."
systemctl daemon-reload
systemctl enable --now ike-nfq-proxy.service
systemctl enable strongswan-starter.service
systemctl start strongswan-starter.service
systemctl enable --now netenforcer-peer-ip.timer

sleep 4
/usr/sbin/swanctl --load-all 2>&1 | grep -vE 'failed to load|no authorities|no pools'

echo ""
echo "=== Estado final ==="
for s in ike-nfq-proxy strongswan-starter netenforcer-peer-ip.timer; do
  printf "  %-35s %s\n" "$s" "$(systemctl is-active $s)"
done
echo ""
echo "Para verificar el túnel:"
echo "  ipsec status"
echo "  /usr/sbin/swanctl --list-sas"
