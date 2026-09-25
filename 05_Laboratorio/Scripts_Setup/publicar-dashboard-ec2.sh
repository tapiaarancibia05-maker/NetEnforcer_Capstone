#!/bin/bash
# Publica el dashboard (Vite dist) en nginx, puerto 80 de la EC2.
# La API sigue en 127.0.0.1:8000. nginx reenvía /api.
# El grupo de seguridad debe permitir TCP 80 para que entre el equipo
# desde fuera de Tailscale.
#
# Uso en la EC2, con el tar.gz del dist:
#   sudo bash publicar-dashboard-ec2.sh /tmp/netenforcer-dashboard.tgz

set -euo pipefail

TARBALL="${1:-/tmp/netenforcer-dashboard.tgz}"
WEB_ROOT="/var/www/netenforcer-dashboard"
SITE="/etc/nginx/sites-available/ne-dashboard"
BIND_SCRIPT="/opt/netenforcer/dashboard/bind-dashboard.sh"

if [[ ! -f "$TARBALL" ]]; then
  echo "No está el paquete: $TARBALL" >&2
  exit 1
fi

install -d -m 0755 "$WEB_ROOT" /opt/netenforcer/dashboard
find "$WEB_ROOT" -mindepth 1 -delete
tar -xzf "$TARBALL" -C "$WEB_ROOT"

cat > "$BIND_SCRIPT" <<'EOS'
#!/bin/bash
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

  location / {
    try_files $uri $uri/ /index.html;
  }
}
EOF
ln -sfn /etc/nginx/sites-available/ne-dashboard /etc/nginx/sites-enabled/ne-dashboard
nginx -t
systemctl restart nginx
echo "Dashboard en el puerto 80"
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
