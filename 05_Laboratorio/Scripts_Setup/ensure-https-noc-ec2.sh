#!/bin/bash
# Instala / repara el HTTPS + inicio de sesión del NOC (QA o PRD; antes ensure-https-qa-ec2.sh).
# Origen versionado: 07_Pruebas/Linea_Base_Seguridad/ec2/ (antes qa_ec2/).
#
# Uso (en la EC2, como root):
#   sudo bash /opt/netenforcer/app/05_Laboratorio/Scripts_Setup/ensure-https-noc-ec2.sh
#
# Migra desde los nombres anteriores sin dejar el NOC sin HTTPS: instala https-noc.sh y su
# override, quita https-qa.sh y https-qa.conf, y cambia la llamada en bind-dashboard.sh. Antes
# de tocar nada deja un respaldo y /root/rollback-https-noc.sh. Certificado, claves y htpasswd
# viven solo en la EC2 (nunca en Git). Para el certificado de Let's Encrypt, ver ec2/README.md.
set -euo pipefail

APP_ROOT="${APP_ROOT:-/opt/netenforcer/app}"
SRC="${APP_ROOT}/07_Pruebas/Linea_Base_Seguridad/ec2"
DASH="/opt/netenforcer/dashboard"
HTTPS_SH="${DASH}/https-noc.sh"
DROPIN_DIR="/etc/systemd/system/netenforcer-dashboard.service.d"
BIND="${DASH}/bind-dashboard.sh"

if [[ ! -d "${SRC}" ]]; then
  echo "Falta ${SRC}; sincroniza el repo en ${APP_ROOT}" >&2
  exit 1
fi

# 1. Respaldo y reversión (antes de cambiar nada).
TS=$(date +%Y%m%d-%H%M%S)
R="/root/respaldo-https-noc-${TS}"
mkdir -p "${R}"; chmod 700 "${R}"
for f in "${DASH}/https-qa.sh" "${HTTPS_SH}" "${DROPIN_DIR}/https-qa.conf" \
         "${DROPIN_DIR}/https-noc.conf" "${BIND}" /etc/nginx/sites-available/ne-dashboard; do
  [[ -e "${f}" ]] && cp -a "${f}" "${R}/" || true
done
cat > /root/rollback-https-noc.sh <<EOF
#!/bin/bash
# Vuelve al estado anterior a ensure-https-noc-ec2.sh (${TS}).
set -eu
rm -f "${HTTPS_SH}" "${DROPIN_DIR}/https-noc.conf"
[ -f "${R}/https-qa.sh" ] && install -m 0750 "${R}/https-qa.sh" "${DASH}/https-qa.sh"
[ -f "${R}/https-qa.conf" ] && install -m 0644 "${R}/https-qa.conf" "${DROPIN_DIR}/https-qa.conf"
[ -f "${R}/bind-dashboard.sh" ] && cp -a "${R}/bind-dashboard.sh" "${BIND}"
[ -f "${R}/ne-dashboard" ] && cp -a "${R}/ne-dashboard" /etc/nginx/sites-available/ne-dashboard
systemctl daemon-reload
nginx -t && systemctl reload nginx
echo rollback-https-noc-aplicado
EOF
chmod 700 /root/rollback-https-noc.sh

# 2. Nombres nuevos.
install -d -m 0755 "${DASH}" "${DROPIN_DIR}"
install -m 0750 "${SRC}/https-noc.sh" "${HTTPS_SH}"
install -m 0644 "${SRC}/netenforcer-dashboard.service.d/https-noc.conf" \
  "${DROPIN_DIR}/https-noc.conf"

# 3. bind-dashboard.sh llama a https-noc.sh (reemplaza la llamada anterior o la agrega).
if [[ -f "${BIND}" ]]; then
  sed -i 's|/opt/netenforcer/dashboard/https-qa\.sh|/opt/netenforcer/dashboard/https-noc.sh|g' "${BIND}"
  if ! grep -q 'https-noc.sh' "${BIND}"; then
    cat >> "${BIND}" <<'EOF'

# Reaplicar TLS + acceso (login de la API o auth_basic) tras el bind HTTP.
if [[ -x /opt/netenforcer/dashboard/https-noc.sh ]]; then
  /opt/netenforcer/dashboard/https-noc.sh || true
fi
EOF
  fi
fi

# 4. Fuera los nombres anteriores (ya respaldados).
rm -f "${DROPIN_DIR}/https-qa.conf" "${DASH}/https-qa.sh"

systemctl daemon-reload
if systemctl is-enabled netenforcer-dashboard.service >/dev/null 2>&1; then
  systemctl restart netenforcer-dashboard.service || true
else
  bash "${HTTPS_SH}" || true
fi

echo "=== verificar ==="
curl -s -o /dev/null -w "http=%{http_code}\n" http://127.0.0.1/ || true
curl -sk -o /dev/null -w "https=%{http_code}\n" https://127.0.0.1/ || true
curl -s -o /dev/null -w "api_sin_sesion=%{http_code}\n" http://127.0.0.1:8000/api/devices || true
ls "${DROPIN_DIR}"
echo "ensure-https-noc: OK (espera http=301 y https=200; api_sin_sesion=401 con login)."
echo "Respaldo: ${R} · Reversión: /root/rollback-https-noc.sh"
