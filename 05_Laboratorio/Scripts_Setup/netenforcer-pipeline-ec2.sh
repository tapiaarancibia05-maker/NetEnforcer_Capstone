#!/bin/bash
# Ejecuta netenforcer pipeline (extract + diff + atribucion) en la EC2.
# Llamado por cron cada 5 min o manualmente.

set -euo pipefail

APP_ROOT="${APP_ROOT:-/opt/netenforcer/app}"
CODE_DIR="${APP_ROOT}/03_Codigo_Fuente"
VENV="${CODE_DIR}/venv"
ENV_FILE="${APP_ROOT}/.env"
LOG_TAG="[netenforcer-pipeline]"

if [ ! -x "${VENV}/bin/netenforcer" ]; then
  echo "${LOG_TAG} ERROR: venv no instalado. Corre install-netenforcer-ec2.sh" >&2
  exit 1
fi

if ! docker ps --format '{{.Names}}' | grep -q 'clab-netenforcer-dev-r1'; then
  echo "${LOG_TAG} SKIP: lab Containerlab no activo"
  exit 0
fi

set -a
# shellcheck disable=SC1090
[ -f "${ENV_FILE}" ] && source "${ENV_FILE}"
set +a

SYNC_SOT="${SYNC_SOT_SCRIPT:-/opt/netenforcer/sync-sot-github-ec2.sh}"
if [ -x "${SYNC_SOT}" ]; then
  bash "${SYNC_SOT}" || echo "${LOG_TAG} AVISO: sync SoT desde GitHub fallo; usa copia local"
fi

cd "${CODE_DIR}"
export PYTHONUNBUFFERED=1

echo "${LOG_TAG} START $(date -u +%Y-%m-%dT%H:%M:%SZ)"
if "${VENV}/bin/netenforcer" pipeline; then
  echo "${LOG_TAG} OK sin drift"
else
  code=$?
  echo "${LOG_TAG} FIN con drift o aviso (exit ${code})"
  exit 0
fi
