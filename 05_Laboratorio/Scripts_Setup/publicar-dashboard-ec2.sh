#!/bin/bash
# Publica el dashboard (Vite dist) en nginx de la EC2.
# La API sigue en 127.0.0.1:8000. nginx reenvía /api.
#
# Si ya existe el certificado de Let's Encrypt (habilitar-https-ec2.sh), el
# sitio queda en HTTPS (443, TLS 1.3) y el 80 solo redirige. Si no, queda en
# HTTP en el 80, como antes. El grupo de seguridad debe permitir TCP 80 y 443.
#
# Uso en la EC2, con el tar.gz del dist:
#   sudo bash publicar-dashboard-ec2.sh /tmp/netenforcer-dashboard.tgz

set -euo pipefail

TARBALL="${1:-/tmp/netenforcer-dashboard.tgz}"
WEB_ROOT="/var/www/netenforcer-dashboard"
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
# Escribe el sitio nginx del dashboard: HTTPS si hay certificado, HTTP si no.
# Inicio de sesión (auth_basic) si existe el archivo de usuarios, como en QA (R4).
# Sin inicio de sesión, la API queda de solo lectura: los POST (Rollback,
# Actualizar SoT) se rechazan en nginx, para que nadie los dispare sin identificarse.
set -euo pipefail
SITE=/etc/nginx/sites-available/ne-dashboard
HTPASSWD=/etc/nginx/.htpasswd-netenforcer   # solo en la EC2, nunca en Git
DOMINIO="$(cat /etc/netenforcer/dashboard-dominio 2>/dev/null || true)"
install -d -m 0755 /var/www/acme
# Límite de solicitudes por IP y control de acceso (mismos nombres que en QA).
echo 'limit_req_zone $binary_remote_addr zone=ne_por_ip:10m rate=10r/s;' > /etc/nginx/conf.d/ne-limites.conf
[ -f /etc/nginx/ne-acceso.conf ] || echo "# acceso según el SG" > /etc/nginx/ne-acceso.conf

if [[ -n "$DOMINIO" && -f "/etc/letsencrypt/live/$DOMINIO/fullchain.pem" ]]; then
  cat > "$SITE" <<'EOF'
# 80: solo desafío ACME (renovación) y redirección a HTTPS
server {
  listen 80;
  server_name _;
  server_tokens off;

  location /.well-known/acme-challenge/ {
    root /var/www/acme;
  }

  location / {
    return 301 https://__DOMINIO__$request_uri;
  }
}

server {
  listen 443 ssl http2;
  server_name __DOMINIO__;
  server_tokens off;

  ssl_certificate     /etc/letsencrypt/live/__DOMINIO__/fullchain.pem;
  ssl_certificate_key /etc/letsencrypt/live/__DOMINIO__/privkey.pem;
  ssl_protocols TLSv1.3;
  ssl_session_cache shared:NE_TLS:10m;
  ssl_session_timeout 1d;
  ssl_session_tickets off;

  add_header Strict-Transport-Security "max-age=31536000" always;
  add_header X-Content-Type-Options "nosniff" always;
  add_header X-Frame-Options "DENY" always;
  add_header Referrer-Policy "no-referrer" always;

  include /etc/nginx/ne-acceso.conf;
  limit_req zone=ne_por_ip burst=40 nodelay;
  #LOGIN auth_basic "NetEnforcer";
  #LOGIN auth_basic_user_file /etc/nginx/.htpasswd-netenforcer;

  root /var/www/netenforcer-dashboard;
  index index.html;

  location /api/ {
    #SIN_LOGIN limit_except GET { deny all; }
    proxy_pass http://127.0.0.1:8000;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto https;
    proxy_set_header X-Remote-User $remote_user;   # usuario de la sesión, para el registro de acciones
  }

  location / {
    try_files $uri $uri/ /index.html;
  }
}
EOF
  sed -i "s/__DOMINIO__/$DOMINIO/g" "$SITE"
  if [[ -f "$HTPASSWD" ]]; then
    sed -i 's/#LOGIN //; /#SIN_LOGIN /d' "$SITE"
    MODO="https://$DOMINIO/ (con inicio de sesión)"
  else
    sed -i '/#LOGIN /d; s/#SIN_LOGIN //' "$SITE"
    MODO="https://$DOMINIO/ (SIN inicio de sesión: API de solo lectura; crear $HTPASSWD)"
  fi
else
  cat > "$SITE" <<'EOF'
server {
  listen 80;
  server_name _;
  server_tokens off;
  root /var/www/netenforcer-dashboard;
  index index.html;

  location /.well-known/acme-challenge/ {
    root /var/www/acme;
  }

  location /api/ {
    limit_except GET { deny all; }   # en HTTP no se aceptan acciones (POST)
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
  MODO="HTTP en el puerto 80, API de solo lectura (sin certificado; correr habilitar-https-ec2.sh)"
fi

ln -sfn "$SITE" /etc/nginx/sites-enabled/ne-dashboard
nginx -t
systemctl reload nginx || systemctl restart nginx
echo "Dashboard: $MODO"
EOS
chmod 0755 "$BIND_SCRIPT"

cat > /etc/systemd/system/netenforcer-dashboard.service <<'EOF'
[Unit]
Description=Dashboard NetEnforcer (nginx 80/443)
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
