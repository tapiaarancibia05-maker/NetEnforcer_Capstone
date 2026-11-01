#!/bin/bash
# QA (R4, 24-10-2026): reaplica HTTPS + inicio de sesion del dashboard despues de bind-dashboard.sh,
# que en cada arranque deja nginx solo en el puerto 80. Se instala en
# /opt/netenforcer/dashboard/https-qa.sh y lo llama el override
# netenforcer-dashboard.service.d/https-qa.conf. Reversion: /root/rollback-https-boot.sh
# El certificado (/etc/nginx/ssl/ne-qa.*) y el archivo de usuarios (/etc/nginx/.htpasswd-netenforcer)
# viven solo en la EC2: nunca en Git.
# Con AUTH_PROVIDER en el .env, la sesión la exige la API y nginx no pide auth_basic: el 401 de la
# API hace que el navegador deje de enviar la clave de nginx y no se llega al login. Sin
# AUTH_PROVIDER, auth_basic sigue activo: el NOC nunca queda sin una de las dos protecciones.
set -eu
LOGIN_API=no
if grep -Eq '^AUTH_PROVIDER=.+' /opt/netenforcer/app/.env 2>/dev/null; then LOGIN_API=si; fi
if [ ! -f /etc/nginx/ssl/ne-qa.crt ]; then
  echo "https-qa: sin certificado; el dashboard queda en HTTP"; exit 0
fi
if [ "$LOGIN_API" = no ] && [ ! -f /etc/nginx/.htpasswd-netenforcer ]; then
  echo "https-qa: sin login ni htpasswd; el dashboard queda en HTTP"; exit 0
fi
# Límite de solicitudes por IP (el NOC refresca seguido: margen amplio) y control de acceso
# (vacío = según el SG; "allow 127.0.0.1; deny all;" = solo por túnel SSM).
echo 'limit_req_zone $binary_remote_addr zone=ne_por_ip:10m rate=10r/s;' \
  > /etc/nginx/conf.d/ne-limites.conf
[ -f /etc/nginx/ne-acceso.conf ] || echo "# acceso según el SG" > /etc/nginx/ne-acceso.conf
cat > /etc/nginx/sites-available/ne-dashboard <<'EOF'
server {
  listen 80;
  server_name _;
  return 301 https://$host$request_uri;
}
server {
  listen 443 ssl;
  server_name _;
  ssl_certificate /etc/nginx/ssl/ne-qa.crt;
  ssl_certificate_key /etc/nginx/ssl/ne-qa.key;
  ssl_protocols TLSv1.2 TLSv1.3;
  ssl_prefer_server_ciphers on;
  add_header Strict-Transport-Security "max-age=31536000" always;
  add_header X-Content-Type-Options nosniff always;
  add_header X-Frame-Options DENY always;
  add_header Referrer-Policy no-referrer always;
  include /etc/nginx/ne-acceso.conf;
  limit_req zone=ne_por_ip burst=40 nodelay;
  #NE_AUTH_BASIC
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
if [ "$LOGIN_API" = si ]; then
  sed -i '/#NE_AUTH_BASIC/d' /etc/nginx/sites-available/ne-dashboard
else
  sed -i 's|^  #NE_AUTH_BASIC$|  auth_basic "NetEnforcer QA";\n  auth_basic_user_file /etc/nginx/.htpasswd-netenforcer;|' \
    /etc/nginx/sites-available/ne-dashboard
fi
nginx -t
systemctl reload nginx
echo https-qa-aplicado
