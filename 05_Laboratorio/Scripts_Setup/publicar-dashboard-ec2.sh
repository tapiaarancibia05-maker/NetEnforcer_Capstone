#!/bin/bash
# Publica el dashboard (HTML/dist) en nginx de la EC2.
# La API sigue en 127.0.0.1:8000. nginx reenvía /api.
#
# Tras el bind HTTP, si existe https-noc.sh (antes https-qa.sh), se reaplica HTTPS y el
# acceso (login de la API o auth_basic). Ver 07_Pruebas/Linea_Base_Seguridad/ec2/.
#
# Uso en la EC2, con el tar.gz del dist:
#   sudo bash publicar-dashboard-ec2.sh /tmp/netenforcer-dashboard.tgz

set -euo pipefail

TARBALL="${1:-/tmp/netenforcer-dashboard.tgz}"
WEB_ROOT="/var/www/netenforcer-dashboard"
SITE="/etc/nginx/sites-available/ne-dashboard"
BIND_SCRIPT="/opt/netenforcer/dashboard/bind-dashboard.sh"
HTTPS_NOC="/opt/netenforcer/dashboard/https-noc.sh"

if [[ ! -f "$TARBALL" ]]; then
  echo "No está el paquete: $TARBALL" >&2
  exit 1
fi

install -d -m 0755 "$WEB_ROOT" /opt/netenforcer/dashboard
find "$WEB_ROOT" -mindepth 1 -delete
tar -xzf "$TARBALL" -C "$WEB_ROOT"

cat > "$BIND_SCRIPT" <<'EOS'
#!/bin/bash
# Bind base HTTP; https-noc.sh (ExecStartPost o llamada al final) pone TLS+auth.
set -euo pipefail
cat > /etc/nginx/sites-available/ne-dashboard <<'EOF'
server {
  listen 80;
  server_name _;
  root /var/www/netenforcer-dashboard;
  index index.html;

  location /api/ {
    proxy_pass http://127.0.0.1:8000;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
  }

  location ^~ /_react_retiro/ { deny all; return 404; }
  location ^~ /assets/ { return 404; }
  location = /topologia.html { return 404; }

  location / {
    try_files $uri $uri/ /index.html;
  }
}
EOF
ln -sfn /etc/nginx/sites-available/ne-dashboard /etc/nginx/sites-enabled/ne-dashboard
nginx -t
systemctl reload nginx || systemctl restart nginx
# Mientras la EC2 no se migre con ensure-https-noc-ec2.sh, sigue sirviendo el nombre anterior.
if [[ -x /opt/netenforcer/dashboard/https-noc.sh ]]; then
  /opt/netenforcer/dashboard/https-noc.sh || true
elif [[ -x /opt/netenforcer/dashboard/https-qa.sh ]]; then
  /opt/netenforcer/dashboard/https-qa.sh || true
fi
echo "Dashboard bind OK (HTTP base; HTTPS si https-noc.sh aplicó)"
EOS
chmod 0755 "$BIND_SCRIPT"

cat > /etc/systemd/system/netenforcer-dashboard.service <<'EOF'
[Unit]
Description=Dashboard NetEnforcer en el puerto 80
After=network-online.target nginx.service netenforcer-api.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/opt/netenforcer/dashboard/bind-dashboard.sh

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable netenforcer-dashboard.service
bash "$BIND_SCRIPT"
