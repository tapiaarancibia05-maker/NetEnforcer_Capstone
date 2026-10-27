#!/bin/bash
# Habilita HTTPS público en el dashboard de la EC2 con un certificado gratuito
# de Let's Encrypt (de confianza en cualquier navegador). Renovación automática.
#
# Requisitos:
#   - Dashboard ya publicado con publicar-dashboard-ec2.sh (nginx en el 80).
#   - Grupo de seguridad con TCP 80 y 443 abiertos (el 80 lo usa Let's Encrypt
#     para validar y para redirigir a HTTPS).
#
# Uso en la EC2 (por SSM):
#   sudo bash habilitar-https-ec2.sh                     # dominio <ip-con-guiones>.sslip.io
#   sudo DOMINIO=dashboard.midominio.cl bash habilitar-https-ec2.sh
#   sudo NE_ACME_EMAIL=correo@duocuc.cl bash habilitar-https-ec2.sh   # opcional
#   sudo NE_DASH_USER=isidora bash habilitar-https-ec2.sh   # crea o actualiza un usuario del dashboard
#
# Inicio de sesión (acuerdo del 22-10, igual que QA): el archivo de usuarios es
# /etc/nginx/.htpasswd-netenforcer y vive solo en la EC2. Con NE_DASH_USER, htpasswd pide
# la contraseña por teclado (correr en una sesión SSM interactiva). Sin ese archivo,
# el dashboard abre sin usuario pero la API queda de solo lectura (sin Rollback ni Actualizar SoT).

set -euo pipefail

BIND_SCRIPT="/opt/netenforcer/dashboard/bind-dashboard.sh"
if [[ ! -x "$BIND_SCRIPT" ]]; then
  echo "Primero publica el dashboard con publicar-dashboard-ec2.sh" >&2
  exit 1
fi

if [[ -z "${DOMINIO:-}" ]]; then
  # IP pública desde los metadatos de la instancia (IMDSv2)
  TOKEN="$(curl -fsS -X PUT http://169.254.169.254/latest/api/token \
    -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')"
  IP="$(curl -fsS -H "X-aws-ec2-metadata-token: $TOKEN" \
    http://169.254.169.254/latest/meta-data/public-ipv4)"
  DOMINIO="${IP//./-}.sslip.io"
fi
echo "Dominio: $DOMINIO"

if ! command -v certbot >/dev/null 2>&1 || ! command -v htpasswd >/dev/null 2>&1; then
  apt-get update -y
  apt-get install -y certbot apache2-utils
fi

HTPASSWD=/etc/nginx/.htpasswd-netenforcer
if [[ -n "${NE_DASH_USER:-}" ]]; then
  CREAR=(); [[ -f "$HTPASSWD" ]] || CREAR=(-c)
  htpasswd "${CREAR[@]}" -B "$HTPASSWD" "$NE_DASH_USER"   # pide la contraseña por teclado
  chown root:www-data "$HTPASSWD"; chmod 640 "$HTPASSWD"
fi

# Deja el 80 sirviendo el desafío ACME (sitio HTTP si aún no hay certificado)
install -d -m 0755 /etc/netenforcer /var/www/acme
echo "$DOMINIO" > /etc/netenforcer/dashboard-dominio
bash "$BIND_SCRIPT"

if [[ -n "${NE_ACME_EMAIL:-}" ]]; then
  CORREO=(--email "$NE_ACME_EMAIL")
else
  CORREO=(--register-unsafely-without-email)
fi

certbot certonly --webroot -w /var/www/acme -d "$DOMINIO" \
  --key-type ecdsa --elliptic-curve secp256r1 \
  --non-interactive --agree-tos "${CORREO[@]}" \
  --deploy-hook "systemctl reload nginx"

# Reescribe el sitio en modo HTTPS
bash "$BIND_SCRIPT"

# certbot instala certbot.timer (renueva 2 veces al día si faltan < 30 días)
systemctl enable --now certbot.timer
certbot renew --dry-run

echo
echo "Listo: https://$DOMINIO/"
[[ -f "$HTPASSWD" ]] || echo "AVISO: sin usuarios; la API queda de solo lectura. Crear uno con: sudo NE_DASH_USER=<usuario> bash $0"
curl -fsS -o /dev/null -w "Prueba HTTPS: %{http_code}\n" "https://$DOMINIO/" || true
