#!/bin/bash
# HTTPS + inicio de sesión del NOC (R4; QA 24-10-2026, PRD desde el 04/11; antes https-qa.sh).
# Reaplica la publicación por HTTPS después de bind-dashboard.sh, que en cada arranque deja nginx
# solo en el puerto 80. Se instala en /opt/netenforcer/dashboard/https-noc.sh y lo llama el
# override netenforcer-dashboard.service.d/https-noc.conf (ensure-https-noc-ec2.sh instala ambos).
#
# Certificado (en este orden; ninguno vive en Git):
#   1. Let's Encrypt, si NOC_DOMINIO está en el .env y existe
#      /etc/letsencrypt/live/<NOC_DOMINIO>/fullchain.pem (certificado de una CA reconocida, DSH-06).
#   2. Autofirmado /etc/nginx/ssl/ne-noc.crt (o el anterior ne-qa.crt, mientras se migra).
# El puerto 80 deja pasar /.well-known/acme-challenge/ (validación HTTP-01 de Let's Encrypt, para
# emitir y renovar) y todo lo demás lo redirige a HTTPS (AWS-01 tcp/80 sigue cumpliendo).
#
# Con AUTH_PROVIDER en el .env, la sesión la exige la API y nginx no pide auth_basic: el 401 de la
# API hace que el navegador deje de enviar la clave de nginx y no se llega al login. Sin
# AUTH_PROVIDER, auth_basic sigue activo: el NOC nunca queda sin una de las dos protecciones.
# Reversión: /root/rollback-https-noc.sh (lo deja ensure-https-noc-ec2.sh).
set -eu
ENV=/opt/netenforcer/app/.env
LOGIN_API=no
if grep -Eq '^AUTH_PROVIDER=.+' "$ENV" 2>/dev/null; then LOGIN_API=si; fi
DOMINIO=$(sed -n 's/^NOC_DOMINIO=//p' "$ENV" 2>/dev/null | tr -d '"[:space:]' | head -1)
if [ -n "$DOMINIO" ] && ! printf '%s' "$DOMINIO" | grep -Eq '^[A-Za-z0-9.-]{1,253}$'; then
  echo "https-noc: NOC_DOMINIO no válido; se ignora"; DOMINIO=""
fi

CERT=""; KEY=""; ORIGEN=""
if [ -n "$DOMINIO" ] && [ -f "/etc/letsencrypt/live/$DOMINIO/fullchain.pem" ]; then
  CERT="/etc/letsencrypt/live/$DOMINIO/fullchain.pem"
  KEY="/etc/letsencrypt/live/$DOMINIO/privkey.pem"; ORIGEN="letsencrypt"
else
  for n in ne-noc ne-qa; do
    if [ -f "/etc/nginx/ssl/$n.crt" ] && [ -f "/etc/nginx/ssl/$n.key" ]; then
      CERT="/etc/nginx/ssl/$n.crt"; KEY="/etc/nginx/ssl/$n.key"; ORIGEN="autofirmado ($n)"; break
    fi
  done
fi
if [ -z "$CERT" ]; then
  echo "https-noc: sin certificado; el dashboard queda en HTTP"; exit 0
fi
if [ "$LOGIN_API" = no ] && [ ! -f /etc/nginx/.htpasswd-netenforcer ]; then
  echo "https-noc: sin login ni htpasswd; el dashboard queda en HTTP"; exit 0
fi
NOMBRE="${DOMINIO:-_}"
mkdir -p /var/www/certbot

# Límite de solicitudes por IP (el NOC refresca seguido: margen amplio) y control de acceso
# (vacío = según el SG; "allow 127.0.0.1; deny all;" = solo por túnel SSM).
echo 'limit_req_zone $binary_remote_addr zone=ne_por_ip:10m rate=10r/s;' \
  > /etc/nginx/conf.d/ne-limites.conf
[ -f /etc/nginx/ne-acceso.conf ] || echo "# acceso según el SG" > /etc/nginx/ne-acceso.conf
cat > /etc/nginx/sites-available/ne-dashboard <<'EOF'
server {
  listen 80;
  server_name NE_NOMBRE;
  # Validación HTTP-01 de Let's Encrypt (emitir y renovar el certificado); nada más pasa por HTTP.
  location ^~ /.well-known/acme-challenge/ {
    root /var/www/certbot;
    default_type text/plain;
  }
  location / {
    return 301 https://$host$request_uri;
  }
}
server {
  listen 443 ssl;
  server_name NE_NOMBRE;
  ssl_certificate NE_CERT;
  ssl_certificate_key NE_KEY;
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
sed -i "s|NE_NOMBRE|$NOMBRE|g; s|NE_CERT|$CERT|; s|NE_KEY|$KEY|" /etc/nginx/sites-available/ne-dashboard
if [ "$LOGIN_API" = si ]; then
  sed -i '/#NE_AUTH_BASIC/d' /etc/nginx/sites-available/ne-dashboard
else
  sed -i 's|^  #NE_AUTH_BASIC$|  auth_basic "NetEnforcer NOC";\n  auth_basic_user_file /etc/nginx/.htpasswd-netenforcer;|' \
    /etc/nginx/sites-available/ne-dashboard
fi
nginx -t
systemctl reload nginx
echo "https-noc-aplicado (certificado: $ORIGEN; nombre: $NOMBRE)"
