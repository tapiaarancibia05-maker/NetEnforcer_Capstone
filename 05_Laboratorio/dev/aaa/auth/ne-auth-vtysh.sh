#!/bin/bash
# Acceso autenticado a vtysh (lab canónico + módulo AAA).
# Flujo: user/pass → FreeRADIUS → syslog (quién+cuándo) → vtysh.
#
# Uso en EC2 netenforcer-lab:
#   sudo /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1
#
# Solo validar (secretos fuera de Git; ver authorize.lab.example):
#   export NE_RADIUS_SECRET='...'   # mismo secret que clients.lab.conf
#   NE_USER=operador1 NE_PASS='...' sudo -E .../ne-auth-vtysh.sh r1 --check

set -euo pipefail

CLAB_PREFIX="clab-netenforcer-dev"

NODE="${1:-}"
shift || true
MODE="shell"
if [[ "${1:-}" == "--check" ]]; then
  MODE="check"
  shift || true
elif [[ "${1:-}" == "--exec" ]]; then
  MODE="exec"
  shift || true
fi

if [[ -z "$NODE" || ! "$NODE" =~ ^(r1|r2)$ ]]; then
  echo "Uso: $0 <r1|r2> [--check | --exec cmd...]" >&2
  exit 2
fi

CTR="${CLAB_PREFIX}-${NODE}"
RAD="${CLAB_PREFIX}-radius"
SYS="${CLAB_PREFIX}-syslog"
# Copia en el host EC2 (sobrevive recreate del contenedor; ver install-syslog-persist-ec2.sh).
HOST_SYSLOG_LOG="${NE_SYSLOG_HOST_LOG:-/opt/netenforcer/lab/syslog/logs/messages}"

if ! docker ps --format '{{.Names}}' | grep -qx "$CTR"; then
  echo "Contenedor no encontrado: $CTR" >&2
  exit 1
fi

log_syslog() {
  local tag="$1"
  local msg="$2"
  local line
  line="$(date '+%b %e %H:%M:%S') ${NODE} ${tag}: ${msg}"
  # Dual-write: host (persistente) + contenedor (atribuación vía docker exec).
  mkdir -p "$(dirname "${HOST_SYSLOG_LOG}")"
  printf '%s\n' "${line}" >> "${HOST_SYSLOG_LOG}" || true
  if docker ps --format '{{.Names}}' | grep -qx "$SYS"; then
    docker exec "$SYS" sh -c "printf '%s\n' \"$line\" >> /var/log/messages" || true
  fi
}

prompt_creds() {
  if [[ -n "${NE_USER:-}" && -n "${NE_PASS:-}" ]]; then
    USERNAME="$NE_USER"
    PASSWORD="$NE_PASS"
    return
  fi
  if [[ ! -t 0 ]]; then
    echo "Sin TTY: exporta NE_USER y NE_PASS" >&2
    exit 2
  fi
  read -r -p "Usuario RADIUS: " USERNAME
  read -r -s -p "Password: " PASSWORD
  echo
}

radius_auth() {
  local out
  local secret="${NE_RADIUS_SECRET:-}"
  if [[ -z "$secret" ]]; then
    echo "Define NE_RADIUS_SECRET (mismo valor que secret= en clients.lab.conf)" >&2
    exit 2
  fi
  out="$(docker exec "$RAD" radtest "$USERNAME" "$PASSWORD" 127.0.0.1 0 "$secret" 2>&1 || true)"
  if echo "$out" | grep -q "Received Access-Accept"; then
    return 0
  fi
  return 1
}

prompt_creds
TS="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

if radius_auth; then
  MSG="login success user=${USERNAME} host=${NODE} at=${TS} source=ne-auth-vtysh"
  log_syslog "device-auth" "$MSG"
  echo "Access-Accept — usuario=${USERNAME} host=${NODE} (${TS})"
else
  MSG="login failure user=${USERNAME} host=${NODE} at=${TS} source=ne-auth-vtysh"
  log_syslog "device-auth" "$MSG"
  echo "Access-Reject — acceso denegado" >&2
  exit 1
fi

if [[ "$MODE" == "check" ]]; then
  echo "AUTH_OK"
  exit 0
fi

if [[ "$MODE" == "exec" ]]; then
  if [[ "$#" -lt 1 ]]; then
    echo "--exec requiere al menos un comando vtysh" >&2
    exit 2
  fi
  ARGS=()
  for c in "$@"; do
    ARGS+=(-c "$c")
  done
  docker exec "$CTR" vtysh "${ARGS[@]}"
  CFG_MSG="config change via vtysh by=${USERNAME} host=${NODE} at=${TS} source=ne-auth-vtysh"
  log_syslog "device-config" "$CFG_MSG"
  echo "Cambio aplicado y registrado en syslog (device-config)."
  exit 0
fi

echo "Abriendo vtysh en ${NODE}. Salir con 'exit'."
echo "(Al salir se registrara fin de sesion + device-config en syslog.)"
set +e
docker exec -it "$CTR" vtysh
RC=$?
set -e
END_TS="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
log_syslog "device-config" "config change via vtysh by=${USERNAME} host=${NODE} at=${END_TS} source=ne-auth-vtysh session=interactive"
log_syslog "device-auth" "logout user=${USERNAME} host=${NODE} at=${END_TS} source=ne-auth-vtysh"
exit "$RC"
