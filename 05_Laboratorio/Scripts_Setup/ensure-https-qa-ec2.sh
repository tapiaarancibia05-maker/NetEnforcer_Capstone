#!/bin/bash
# Instala / repara el piloto HTTPS+auth del dashboard en QA (sandbox).
# Origen versionado: 07_Pruebas/Linea_Base_Seguridad/qa_ec2/
#
# Uso (en netenforcer-sandbox):
#   sudo bash /opt/netenforcer/app/05_Laboratorio/Scripts_Setup/ensure-https-qa-ec2.sh
#
# No toca PRD (netenforcer-lab). Certificado y htpasswd solo viven en la EC2.
set -euo pipefail

APP_ROOT="${APP_ROOT:-/opt/netenforcer/app}"
SRC="${APP_ROOT}/07_Pruebas/Linea_Base_Seguridad/qa_ec2"
DASH="/opt/netenforcer/dashboard"
HTTPS_SH="${DASH}/https-qa.sh"
DROPIN_DIR="/etc/systemd/system/netenforcer-dashboard.service.d"

if [[ ! -d "${SRC}" ]]; then
  echo "Falta ${SRC}; sincroniza el repo en ${APP_ROOT}" >&2
  exit 1
fi

install -d -m 0755 "${DASH}" "${DROPIN_DIR}"
install -m 0750 "${SRC}/https-qa.sh" "${HTTPS_SH}"
install -m 0644 "${SRC}/netenforcer-dashboard.service.d/https-qa.conf" \
  "${DROPIN_DIR}/https-qa.conf"

# Si el bind actual no llama a https-qa, parchear el final (idempotente).
BIND="${DASH}/bind-dashboard.sh"
if [[ -f "${BIND}" ]] && ! grep -q 'https-qa.sh' "${BIND}"; then
  cat >> "${BIND}" <<'EOF'

# T6 / QA: reaplicar TLS + acceso (login de la API o auth_basic) tras el bind HTTP.
if [[ -x /opt/netenforcer/dashboard/https-qa.sh ]]; then
  /opt/netenforcer/dashboard/https-qa.sh || true
fi
EOF
  echo "bind-dashboard.sh: añadida llamada a https-qa.sh"
fi

systemctl daemon-reload
if systemctl is-enabled netenforcer-dashboard.service >/dev/null 2>&1; then
  systemctl restart netenforcer-dashboard.service || true
else
  bash "${HTTPS_SH}" || true
fi

echo "=== verify ==="
curl -s -o /dev/null -w "http=%{http_code}\n" http://127.0.0.1/ || true
curl -sk -o /dev/null -w "https_noauth=%{http_code}\n" https://127.0.0.1/ || true
curl -s -o /dev/null -w "api_sin_sesion=%{http_code}\n" http://127.0.0.1:8000/api/devices || true
echo "ensure-https-qa: OK (espera http=301; con login: https_noauth=200 y api_sin_sesion=401;"
echo "sin login: https_noauth=401)"
