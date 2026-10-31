#!/usr/bin/env bash
# Instala el redeploy de Containerlab al arrancar la EC2 netenforcer-lab.
# Ejecutar como root en la EC2:
#   bash instalar-lab-boot-ec2.sh
#
# No corre el redeploy ahora (salvo NETENFORCER_LAB_BOOT_NOW=1).
# El próximo reboot de la instancia lo ejecutará solo.

set -euo pipefail

SCRIPTS_SRC="$(cd "$(dirname "$0")" && pwd)"
OPT="/opt/netenforcer"
APP_SCRIPTS="${OPT}/app/05_Laboratorio/Scripts_Setup"

pick() {
  local name="$1"
  if [ -f "${SCRIPTS_SRC}/${name}" ]; then
    echo "${SCRIPTS_SRC}/${name}"
  elif [ -f "${APP_SCRIPTS}/${name}" ]; then
    echo "${APP_SCRIPTS}/${name}"
  else
    echo ""
  fi
}

BOOT_SH_SRC="$(pick lab-boot-redeploy-ec2.sh)"
DEPLOY_SRC="$(pick deploy-lab-merged-ec2.sh)"
HARDEN_SRC="$(pick harden-radius-ec2.sh)"
UNIT_SRC="$(pick netenforcer-lab-boot.service)"

if [ -z "${BOOT_SH_SRC}" ] || [ -z "${UNIT_SRC}" ]; then
  echo "ERROR: faltan lab-boot-redeploy-ec2.sh o netenforcer-lab-boot.service" >&2
  exit 1
fi

mkdir -p "${OPT}" /var/log/netenforcer /var/lib/netenforcer

copy_if_needed() {
  local src="$1" dst="$2" mode="$3"
  if [ "${src}" = "${dst}" ]; then
    chmod "${mode}" "${dst}"
    return 0
  fi
  install -m "${mode}" "${src}" "${dst}"
}

copy_if_needed "${BOOT_SH_SRC}" "${OPT}/lab-boot-redeploy-ec2.sh" 0755
if [ -n "${DEPLOY_SRC}" ]; then
  copy_if_needed "${DEPLOY_SRC}" "${OPT}/deploy-lab-merged-ec2.sh" 0755
fi
if [ -n "${HARDEN_SRC}" ]; then
  copy_if_needed "${HARDEN_SRC}" "${OPT}/harden-radius-ec2.sh" 0755
fi
copy_if_needed "${UNIT_SRC}" /etc/systemd/system/netenforcer-lab-boot.service 0644
# Asegurar que el unit en systemd apunta al script de /opt
cp -f "${OPT}/netenforcer-lab-boot.service" /etc/systemd/system/netenforcer-lab-boot.service
chmod 0644 /etc/systemd/system/netenforcer-lab-boot.service

systemctl daemon-reload
systemctl enable netenforcer-lab-boot.service

echo "=== lab-boot instalado ==="
echo "  script:  ${OPT}/lab-boot-redeploy-ec2.sh"
echo "  harden:  ${OPT}/harden-radius-ec2.sh (RAD-01)"
echo "  unit:    netenforcer-lab-boot.service (enabled)"
echo "  log:     /var/log/netenforcer/lab-boot.log"
echo "  ready:   /var/lib/netenforcer/lab-boot.ready"
echo "  Proximo start/reboot de la EC2 ejecuta el redeploy automaticamente."
systemctl is-enabled netenforcer-lab-boot.service

if [ "${NETENFORCER_LAB_BOOT_NOW:-0}" = "1" ]; then
  echo "=== Ejecutando redeploy ahora (NETENFORCER_LAB_BOOT_NOW=1) ==="
  systemctl start netenforcer-lab-boot.service
  systemctl status netenforcer-lab-boot.service --no-pager || true
fi
