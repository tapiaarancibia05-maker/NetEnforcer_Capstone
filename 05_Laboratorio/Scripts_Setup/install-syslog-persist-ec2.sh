#!/usr/bin/env bash
# Syslog persistente en el host EC2 + logrotate 90 días (auditoría R4).
# Uso (en netenforcer-lab o sandbox):
#   sudo bash install-syslog-persist-ec2.sh
#   # Opcional: recrear solo el nodo syslog con bind (tras actualizar lab.clab.yml)
#   sudo bash install-syslog-persist-ec2.sh --rebind
set -euo pipefail

LAB_ROOT="${LAB_ROOT:-/opt/netenforcer/lab}"
LOG_DIR="${LAB_ROOT}/syslog/logs"
HOST_LOG="${LOG_DIR}/messages"
CLAB_PREFIX="${CLAB_PREFIX:-clab-netenforcer-dev}"
SYS="${CLAB_PREFIX}-syslog"
APP_AAA="${APP_AAA:-/opt/netenforcer/app/05_Laboratorio/dev/aaa}"
ROTATE_SRC_CANDIDATES=(
  "${LAB_ROOT}/aaa/syslog/logrotate-netenforcer-syslog.conf"
  "${APP_AAA}/syslog/logrotate-netenforcer-syslog.conf"
  "$(dirname "$0")/../dev/aaa/syslog/logrotate-netenforcer-syslog.conf"
)
REBIND=0
if [[ "${1:-}" == "--rebind" ]]; then
  REBIND=1
fi

echo "=== syslog persist: directorio host ==="
mkdir -p "${LOG_DIR}"
if docker ps --format '{{.Names}}' | grep -qx "${SYS}"; then
  if docker exec "${SYS}" test -f /var/log/messages 2>/dev/null; then
    echo "Sembrando ${HOST_LOG} desde contenedor ${SYS}..."
    docker cp "${SYS}:/var/log/messages" "${HOST_LOG}.seed" 2>/dev/null || true
    if [[ -f "${HOST_LOG}.seed" ]]; then
      if [[ ! -f "${HOST_LOG}" ]] || [[ ! -s "${HOST_LOG}" ]]; then
        mv -f "${HOST_LOG}.seed" "${HOST_LOG}"
      else
        # Conservar host; anexar líneas nuevas del contenedor si aplica.
        cat "${HOST_LOG}.seed" >> "${HOST_LOG}.from-ctr"
        rm -f "${HOST_LOG}.seed"
      fi
    fi
  fi
fi
touch "${HOST_LOG}"
chmod 755 "${LAB_ROOT}/syslog" "${LOG_DIR}"
chmod 644 "${HOST_LOG}"

echo "=== syslog persist: logrotate 90d ==="
ROTATE_SRC=""
for c in "${ROTATE_SRC_CANDIDATES[@]}"; do
  if [[ -f "$c" ]]; then
    ROTATE_SRC="$c"
    break
  fi
done
if [[ -z "${ROTATE_SRC}" ]]; then
  echo "ERROR: no encuentro logrotate-netenforcer-syslog.conf" >&2
  exit 1
fi
install -m 0644 "${ROTATE_SRC}" /etc/logrotate.d/netenforcer-syslog
# Validación no destructiva
logrotate -d /etc/logrotate.d/netenforcer-syslog >/tmp/netenforcer-logrotate-debug.txt 2>&1 || true
echo "OK logrotate → /etc/logrotate.d/netenforcer-syslog"
echo "  host log: ${HOST_LOG}"

if [[ "${REBIND}" -eq 1 ]]; then
  echo "=== syslog persist: rebind (redeploy topología) ==="
  if [[ ! -f "${LAB_ROOT}/lab.clab.yml" ]]; then
    echo "ERROR: falta ${LAB_ROOT}/lab.clab.yml" >&2
    exit 1
  fi
  if ! grep -q 'syslog/logs:/var/log' "${LAB_ROOT}/lab.clab.yml"; then
    echo "ERROR: lab.clab.yml sin binds de syslog; actualiza desde Git primero" >&2
    exit 1
  fi
  DEPLOY="${LAB_ROOT}/../deploy-lab-merged-ec2.sh"
  if [[ ! -x "${DEPLOY}" ]]; then
    DEPLOY="/opt/netenforcer/deploy-lab-merged-ec2.sh"
  fi
  if [[ -x "${DEPLOY}" ]]; then
    bash "${DEPLOY}"
  else
    echo "AVISO: sin deploy-lab-merged; solo containerlab --reconfigure"
    cd "${LAB_ROOT}"
    containerlab deploy -t "${LAB_ROOT}/lab.clab.yml" --reconfigure
  fi
fi

echo "=== listo ==="
ls -la "${LOG_DIR}"
docker inspect -f '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{println}}{{end}}' "${SYS}" 2>/dev/null || true
