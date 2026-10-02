#!/bin/bash
# Instala el sync de IP publica del MX -> strongSwan (timer cada 2 min).
# Uso en la EC2:
#   sudo bash instalar-sync-ip-peer-meraki-ec2.sh

set -euo pipefail

SCRIPT_SRC="${1:-}"
DEST="/usr/local/sbin/actualizar-ip-peer-meraki-ec2.sh"
UNIT_DIR="/etc/systemd/system"

if [ -z "${SCRIPT_SRC}" ]; then
  if [ -f /opt/netenforcer/app/05_Laboratorio/Scripts_Setup/actualizar-ip-peer-meraki-ec2.sh ]; then
    SCRIPT_SRC=/opt/netenforcer/app/05_Laboratorio/Scripts_Setup/actualizar-ip-peer-meraki-ec2.sh
  elif [ -f "$(dirname "$0")/actualizar-ip-peer-meraki-ec2.sh" ]; then
    SCRIPT_SRC="$(dirname "$0")/actualizar-ip-peer-meraki-ec2.sh"
  else
    echo "Pasa la ruta de actualizar-ip-peer-meraki-ec2.sh" >&2
    exit 1
  fi
fi

if [ ! -s "${SCRIPT_SRC}" ]; then
  echo "Script vacio o inexistente: ${SCRIPT_SRC}" >&2
  exit 1
fi

install -m 0755 "${SCRIPT_SRC}" "${DEST}"

cat > "${UNIT_DIR}/netenforcer-peer-ip.service" <<'EOF'
[Unit]
Description=Actualiza right= del tunel Meraki con la IP publica del MX
After=network-online.target strongswan-starter.service
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/actualizar-ip-peer-meraki-ec2.sh
EOF

cat > "${UNIT_DIR}/netenforcer-peer-ip.timer" <<'EOF'
[Unit]
Description=Cada 2 min: IP publica del MX para el tunel IPsec

[Timer]
OnBootSec=1min
OnUnitActiveSec=2min
AccuracySec=30s
Unit=netenforcer-peer-ip.service

[Install]
WantedBy=timers.target
EOF

systemctl daemon-reload
systemctl enable --now netenforcer-peer-ip.timer
systemctl start netenforcer-peer-ip.service || true
systemctl is-active netenforcer-peer-ip.timer
echo "Timer activo. Log: journalctl -u netenforcer-peer-ip.service -n 50"
