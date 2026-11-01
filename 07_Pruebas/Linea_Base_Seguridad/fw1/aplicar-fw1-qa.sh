#!/usr/bin/env bash
# Aplica o revierte la línea base de seguridad de fw1 en QA (EC2 netenforcer-sandbox).
# Se ejecuta como root en la EC2 (por SSM), con los archivos de esta carpeta al lado.
#
#   bash aplicar-fw1-qa.sh aplicar    # respalda el estado actual y carga la línea base
#   bash aplicar-fw1-qa.sh revertir   # restaura el último respaldo
#   bash aplicar-fw1-qa.sh estado     # muestra reglas y sysctl actuales
#
# Solo corre en la sandbox (QA): en el lab (PRD) se niega, salvo NE_PERMITIR_PRD=1.
# Persistencia: en cada arranque, deploy-lab-merged-ec2.sh reaplica la política de fw1 desde
# la SoT de la topología (${SOT_FW}/fw1.rules, en QA propuesta_ha/fw/fw1.rules, que incluye
# esta línea base). Este script queda para aplicar o revertir a mano; ver PERSISTENCIA.md.

set -euo pipefail

QA_ID="i-030df5c146b501406"
FW="${NE_FW_CONTAINER:-clab-netenforcer-dev-fw1}"
DIR="$(cd "$(dirname "$0")" && pwd)"
RESPALDOS="/var/lib/netenforcer/respaldos-fw1"

instancia() {
  local token
  token=$(curl -s -m 2 -X PUT http://169.254.169.254/latest/api/token \
    -H "X-aws-ec2-metadata-token-ttl-seconds: 60" || true)
  curl -s -m 2 -H "X-aws-ec2-metadata-token: ${token}" \
    http://169.254.169.254/latest/meta-data/instance-id || true
}

verificar_qa() {
  local id
  id="$(instancia)"
  if [ "${id}" != "${QA_ID}" ] && [ "${NE_PERMITIR_PRD:-0}" != "1" ]; then
    echo "ERROR: esta instancia (${id:-desconocida}) no es la sandbox (QA). No se aplica." >&2
    exit 2
  fi
}

estado() {
  echo "=== iptables-save (filter) ==="
  docker exec "${FW}" iptables-save -t filter
  echo "=== sysctl ==="
  while IFS='=' read -r clave _; do
    [ -z "${clave}" ] || [ "${clave#\#}" != "${clave}" ] && continue
    printf '%s=' "${clave}"
    docker exec "${FW}" sysctl -n "${clave}" 2>/dev/null || echo "?"
  done < "${DIR}/sysctl-fw1.conf"
}

aplicar() {
  verificar_qa
  local marca destino
  marca="$(date -u +%Y%m%dT%H%M%SZ)"
  destino="${RESPALDOS}/${marca}"
  mkdir -p "${destino}"
  docker exec "${FW}" iptables-save > "${destino}/iptables.save"
  : > "${destino}/sysctl.conf"
  while IFS='=' read -r clave _; do
    [ -z "${clave}" ] || [ "${clave#\#}" != "${clave}" ] && continue
    echo "${clave}=$(docker exec "${FW}" sysctl -n "${clave}" 2>/dev/null || echo 0)" \
      >> "${destino}/sysctl.conf"
  done < "${DIR}/sysctl-fw1.conf"
  echo "Respaldo: ${destino}"

  docker exec "${FW}" sh -c 'command -v iptables-restore >/dev/null || apk add --no-cache iptables >/dev/null'
  grep -vE '^\s*#|^\s*$' "${DIR}/sysctl-fw1.conf" | while IFS= read -r par; do
    docker exec "${FW}" sysctl -w "${par}" >/dev/null
  done
  docker exec -i "${FW}" iptables-restore < "${DIR}/fw1.rules.propuesto"
  echo "Línea base aplicada en ${FW}."
  estado
}

revertir() {
  verificar_qa
  local ultimo
  ultimo="$(ls -1d "${RESPALDOS}"/* 2>/dev/null | tail -1)"
  if [ -z "${ultimo}" ]; then
    echo "ERROR: no hay respaldos en ${RESPALDOS}." >&2
    exit 1
  fi
  # Vaciar la tabla filter primero: si el respaldo no la traía, iptables-restore no la borra.
  docker exec "${FW}" sh -c 'iptables -P INPUT ACCEPT; iptables -P FORWARD ACCEPT; \
    iptables -P OUTPUT ACCEPT; iptables -F; iptables -X'
  docker exec -i "${FW}" iptables-restore < "${ultimo}/iptables.save"
  while IFS= read -r par; do
    docker exec "${FW}" sysctl -w "${par}" >/dev/null || true
  done < "${ultimo}/sysctl.conf"
  echo "Revertido al respaldo ${ultimo}."
  estado
}

case "${1:-estado}" in
  aplicar) aplicar ;;
  revertir) revertir ;;
  estado) estado ;;
  *) echo "Uso: $0 aplicar|revertir|estado" >&2; exit 1 ;;
esac
