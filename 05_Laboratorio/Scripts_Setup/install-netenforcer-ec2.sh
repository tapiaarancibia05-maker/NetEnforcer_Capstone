#!/bin/bash
# Instala NetEnforcer (Python + venv + cron + API systemd) en netenforcer-lab.
# Ejecutar como root en la EC2 tras clonar el repo en APP_ROOT.
#
# Uso:
#   export APP_ROOT=/opt/netenforcer/app
#   bash install-netenforcer-ec2.sh

set -euo pipefail

APP_ROOT="${APP_ROOT:-/opt/netenforcer/app}"
CODE_DIR="${APP_ROOT}/03_Codigo_Fuente"
VENV="${CODE_DIR}/venv"
ENV_FILE="${APP_ROOT}/.env"
SCRIPTS="${APP_ROOT}/05_Laboratorio/Scripts_Setup"
UPLOAD_DIR="/opt/netenforcer"
REPO_URL="${NETENFORCER_REPO_URL:-https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone.git}"

echo "=== NetEnforcer install EC2 ==="
echo "APP_ROOT=${APP_ROOT}"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker no encontrado" >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "Instalando python3-venv..."
  apt-get update -qq
  apt-get install -y -qq python3 python3-venv python3-pip git
fi

mkdir -p /opt/netenforcer /var/lib/netenforcer /var/log/netenforcer

if [ ! -d "${APP_ROOT}/.git" ]; then
  if [ -f "${CODE_DIR}/pyproject.toml" ]; then
    echo "Codigo SSM presente en ${CODE_DIR}; omitiendo git clone"
  elif [ -d "${APP_ROOT}" ] && [ "$(ls -A "${APP_ROOT}" 2>/dev/null | wc -l)" -gt 0 ]; then
    BAK="${APP_ROOT}.bak.$(date +%s)"
    echo "APP_ROOT sin .git ni codigo; respaldo en ${BAK}..."
    mv "${APP_ROOT}" "${BAK}"
    echo "Clonando repo en ${APP_ROOT}..."
    git clone "${REPO_URL}" "${APP_ROOT}" || {
      echo "AVISO: git clone fallo; restaura desde backup o sync SSM"
      mkdir -p "${APP_ROOT}/03_Codigo_Fuente" "${APP_ROOT}/04_Source_of_Truth"
    }
  else
    echo "Clonando repo en ${APP_ROOT}..."
    git clone "${REPO_URL}" "${APP_ROOT}" || mkdir -p "${APP_ROOT}/03_Codigo_Fuente" "${APP_ROOT}/04_Source_of_Truth"
  fi
fi

if [ -d "${APP_ROOT}/.git" ]; then
  cd "${APP_ROOT}"
  git pull --ff-only || echo "AVISO: git pull fallo; sigue con codigo local"
fi

if [ ! -f "${CODE_DIR}/pyproject.toml" ]; then
  echo "AVISO: sin codigo en ${CODE_DIR}; corre gen-ssm-sync-app-code.py desde el PC"
fi

if [ -f "${CODE_DIR}/pyproject.toml" ]; then
  cd "${APP_ROOT}"
fi

if [ ! -f "${ENV_FILE}" ]; then
  cp "${CODE_DIR}/.env.ec2.example" "${ENV_FILE}"
  echo "Creado ${ENV_FILE} desde plantilla"
fi

# Cargar variables para el install (STATE_DIR, etc.)
set -a
# shellcheck disable=SC1090
source "${ENV_FILE}" 2>/dev/null || true
set +a

mkdir -p "${EXTRACTED_CONFIGS_DIR:-${CODE_DIR}/extracted_configs}"
mkdir -p "${STATE_DIR:-/var/lib/netenforcer}"

if [ ! -f "${CODE_DIR}/pyproject.toml" ]; then
  echo "ERROR: falta codigo en ${CODE_DIR}. Ejecuta sync SSM primero." >&2
  exit 1
fi

if [ ! -d "${VENV}" ]; then
  python3 -m venv "${VENV}"
fi

"${VENV}/bin/pip" install --upgrade pip wheel
"${VENV}/bin/pip" install -r "${CODE_DIR}/requirements.txt"
"${VENV}/bin/pip" install -e "${CODE_DIR}"

chmod +x "${UPLOAD_DIR}/netenforcer-pipeline-ec2.sh" 2>/dev/null || true
chmod +x "${SCRIPTS}/netenforcer-pipeline-ec2.sh" 2>/dev/null || true

PIPELINE_SH="${UPLOAD_DIR}/netenforcer-pipeline-ec2.sh"
[ -f "${PIPELINE_SH}" ] || PIPELINE_SH="${SCRIPTS}/netenforcer-pipeline-ec2.sh"

API_UNIT="${UPLOAD_DIR}/netenforcer-api.service"
[ -f "${API_UNIT}" ] || API_UNIT="${SCRIPTS}/netenforcer-api.service"

# Cron cada 5 min
CRON_FILE="/etc/cron.d/netenforcer-pipeline"
cat > "${CRON_FILE}" <<EOF
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
*/5 * * * * root ${PIPELINE_SH} >> /var/log/netenforcer/pipeline.log 2>&1
EOF
chmod 644 "${CRON_FILE}"

cp "${API_UNIT}" /etc/systemd/system/netenforcer-api.service
systemctl daemon-reload
systemctl enable netenforcer-api.service
systemctl restart netenforcer-api.service || systemctl start netenforcer-api.service

echo ""
echo "=== Instalacion OK ==="
echo "  Pipeline manual: ${PIPELINE_SH}"
echo "  API local:       curl -s http://127.0.0.1:8000/api/devices | head"
echo "  API status:    systemctl status netenforcer-api"
echo "  Cron:          ${CRON_FILE}"
echo "  Logs pipeline: /var/log/netenforcer/pipeline.log"
