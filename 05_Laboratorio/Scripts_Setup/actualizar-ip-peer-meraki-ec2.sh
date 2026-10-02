#!/bin/bash
# Lee la IP pública del MX (Dashboard API) y actualiza strongSwan si cambió.
# El peer de Meraki apunta a la IP elástica de la EC2 (fija). Lo que salta
# es la línea Movistar: hay que mover right= en /etc/ipsec.conf.
# No imprime la PSK ni la API key.

set -euo pipefail

APP_ROOT="${APP_ROOT:-/opt/netenforcer/app}"
CODE_DIR="${APP_ROOT}/03_Codigo_Fuente"
VENV="${CODE_DIR}/venv"
ENV_FILE="${APP_ENV:-${APP_ROOT}/.env}"
IPSEC_CONF="${IPSEC_CONF:-/etc/ipsec.conf}"
STATE_DIR="${STATE_DIR:-/var/lib/netenforcer}"
STATE_FILE="${STATE_DIR}/meraki-remote-ip"
CONN_NAME="${CONN_NAME:-meraki-mx}"
ORG_ID="${MERAKI_ORG_ID:-1795736}"
NET_ID="${MERAKI_NETWORK_ID:-N_3893924827815219885}"
LOG_TAG="[netenforcer-peer-ip]"

if [ ! -x "${VENV}/bin/netenforcer" ]; then
  echo "${LOG_TAG} ERROR: falta ${VENV}/bin/netenforcer" >&2
  exit 1
fi
if [ ! -f "${IPSEC_CONF}" ]; then
  echo "${LOG_TAG} ERROR: falta ${IPSEC_CONF}" >&2
  exit 1
fi

set -a
# shellcheck disable=SC1090
[ -f "${ENV_FILE}" ] && . "${ENV_FILE}"
set +a

if [ -z "${MERAKI_API_KEY:-}" ]; then
  echo "${LOG_TAG} ERROR: falta MERAKI_API_KEY" >&2
  exit 1
fi

cd "${CODE_DIR}"
NEW_IP="$("${VENV}/bin/netenforcer" meraki-remote-ip --org-id "${ORG_ID}" --network-id "${NET_ID}")"
NEW_IP="$(printf '%s' "${NEW_IP}" | tr -d '[:space:]')"

if ! printf '%s' "${NEW_IP}" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$'; then
  echo "${LOG_TAG} ERROR: IP invalida: ${NEW_IP}" >&2
  exit 1
fi

install -d -m 0755 "${STATE_DIR}"
OLD_IP=""
if [ -f "${STATE_FILE}" ]; then
  OLD_IP="$(tr -d '[:space:]' < "${STATE_FILE}")"
fi
CURRENT_RIGHT="$(awk '
  $1 == "conn" { in_conn = ($2 == "'"${CONN_NAME}"'") }
  in_conn && $1 ~ /^right=/ {
    split($1, a, "=")
    print a[2]
    exit
  }
' "${IPSEC_CONF}")"

if [ "${NEW_IP}" = "${OLD_IP}" ] && [ "${NEW_IP}" = "${CURRENT_RIGHT}" ]; then
  echo "${LOG_TAG} sin cambio (${NEW_IP})"
  exit 0
fi

echo "${LOG_TAG} actualizando right ${CURRENT_RIGHT:-?} -> ${NEW_IP}"
TMP="$(mktemp)"
awk -v conn="${CONN_NAME}" -v ip="${NEW_IP}" '
  $1 == "conn" { in_conn = ($2 == conn) }
  in_conn && $1 ~ /^right=/ {
    match($0, /^[ \t]*/)
    print substr($0, 1, RLENGTH) "right=" ip
    next
  }
  { print }
' "${IPSEC_CONF}" > "${TMP}"
if ! grep -Eq "^[[:space:]]*right=${NEW_IP}$" "${TMP}"; then
  echo "${LOG_TAG} ERROR: no se pudo escribir right= en ${IPSEC_CONF}" >&2
  rm -f "${TMP}"
  exit 1
fi
install -m 0644 "${TMP}" "${IPSEC_CONF}"
rm -f "${TMP}"
printf '%s\n' "${NEW_IP}" > "${STATE_FILE}"
chmod 0644 "${STATE_FILE}"

ipsec reload >/dev/null 2>&1 || systemctl reload strongswan-starter.service || true
ipsec down "${CONN_NAME}" >/dev/null 2>&1 || true
if ipsec up "${CONN_NAME}"; then
  echo "${LOG_TAG} tunel ${CONN_NAME} iniciado hacia ${NEW_IP}"
else
  echo "${LOG_TAG} AVISO: ipsec up fallo; strongSwan reintentara con auto=start" >&2
  exit 1
fi
