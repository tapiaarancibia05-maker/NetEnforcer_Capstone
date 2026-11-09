#!/usr/bin/env bash
# Cierra servicios que la EC2 del lab no usa (auditoría R4):
#   EC2-05-tcp22  SSH escuchando en el 22 por ssh.socket. El acceso es por SSM con MFA y el grupo de
#                 seguridad ya no permite el 22; nadie entra por SSH (wtmp vacío).
#   EC2-14        fwupd (actualizador de firmware): en una EC2 no hay firmware que actualizar.
# Detiene, deshabilita y enmascara las unidades (fwupd es static y lo despiertan D-Bus y su
# timer: sin mask vuelve solo). Guarda el estado previo en /opt/netenforcer/backups/.
#
# Uso (en la EC2):   sudo bash cerrar-ssh-fwupd-ec2.sh
# Reversión:         sudo bash cerrar-ssh-fwupd-ec2.sh --revertir

set -euo pipefail

SSH_UNITS=(ssh.socket ssh.service)
FWUPD_UNITS=(fwupd.service fwupd-refresh.timer fwupd-refresh.service)

if [[ "${1:-}" == "--revertir" ]]; then
  systemctl unmask "${SSH_UNITS[@]}" "${FWUPD_UNITS[@]}"
  systemctl enable --now ssh.socket fwupd-refresh.timer
  systemctl start fwupd.service || true
  echo "REVERTIDO: ssh.socket y fwupd-refresh.timer habilitados"
  exit 0
fi

ESTADO="/opt/netenforcer/backups/servicios-antes-cierre-$(date -u +%Y%m%dT%H%M%SZ).txt"
mkdir -p "$(dirname "${ESTADO}")"
for u in "${SSH_UNITS[@]}" "${FWUPD_UNITS[@]}"; do
  printf '%s activo=%s habilitado=%s\n' "$u" \
    "$(systemctl is-active "$u" 2>/dev/null || true)" "$(systemctl is-enabled "$u" 2>/dev/null || true)"
done > "${ESTADO}"
echo "estado_previo=${ESTADO}"

systemctl disable --now "${SSH_UNITS[@]}" 2>/dev/null || true
systemctl stop "${FWUPD_UNITS[@]}" 2>/dev/null || true
systemctl disable fwupd-refresh.timer 2>/dev/null || true
systemctl mask "${SSH_UNITS[@]}" "${FWUPD_UNITS[@]}"

echo "===VERIFICACION==="
if ss -lnt | grep -qE '[:.]22[[:space:]]'; then
  echo "ERROR: el puerto 22 sigue escuchando" >&2
  exit 1
fi
echo "tcp22=cerrado"
for u in "${SSH_UNITS[@]}" "${FWUPD_UNITS[@]}"; do
  printf '%s activo=%s habilitado=%s\n' "$u" \
    "$(systemctl is-active "$u" 2>/dev/null || true)" "$(systemctl is-enabled "$u" 2>/dev/null || true)"
done
echo "reversion: sudo bash $0 --revertir"
echo DONE
