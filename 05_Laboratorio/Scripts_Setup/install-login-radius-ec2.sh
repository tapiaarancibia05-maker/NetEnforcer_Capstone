#!/bin/bash
# Instala el login RADIUS para todos los equipos del lab (consola de la EC2 y CLI web).
# Copia ne-auth-vtysh.sh y ne-origen-ssm.py a /opt/netenforcer/lab/aaa/auth, crea el comando
# `ne-acceso`, deja un aviso al abrir la consola y reinstala la CLI web para que cada consola
# pase por el login. Respalda lo que reemplaza en /opt/netenforcer/backups/.
# No toca Containerlab, SoT, API, cron ni FreeRADIUS.
#
# Uso (en la EC2, desde una copia del repo):
#   sudo bash 05_Laboratorio/Scripts_Setup/install-login-radius-ec2.sh
# Antes, el rol de la EC2 necesita iam/netenforcer-ec2-origen-ssm.json (ver dev/aaa/README.md);
# sin ese permiso el login funciona igual, pero las líneas quedan con origen=pendiente.

set -euo pipefail

AQUI="$(cd "$(dirname "$0")" && pwd)"
SRC="$AQUI/../dev/aaa/auth"
DEST=/opt/netenforcer/lab/aaa/auth
BK="/opt/netenforcer/backups/login-radius-$(date -u +%Y%m%dT%H%M%SZ)"

mkdir -p "$DEST" "$BK"
for f in "$DEST/ne-auth-vtysh.sh" /opt/netenforcer/cli-web/nodes.txt \
  /opt/netenforcer/cli-web/start-cli-web.sh /etc/nginx/sites-available/ne-cli-web; do
  if [ -f "$f" ]; then cp -p "$f" "$BK/"; fi
done

install -m 0750 -o root -g root "$SRC/ne-auth-vtysh.sh" "$DEST/ne-auth-vtysh.sh"
install -m 0750 -o root -g root "$SRC/ne-origen-ssm.py" "$DEST/ne-origen-ssm.py"
ln -sfn "$DEST/ne-auth-vtysh.sh" /usr/local/bin/ne-acceso

cat > /etc/profile.d/netenforcer-acceso.sh <<'EOF'
# Aviso al abrir la consola de la EC2 (login RADIUS del lab).
case "$-" in
  *i*)
    echo "NetEnforcer: para entrar a un equipo usa  sudo ne-acceso <equipo>  (login RADIUS)."
    echo "Los cambios hechos con docker exec directo quedan sin usuario en el NOC."
    ;;
esac
EOF
chmod 0644 /etc/profile.d/netenforcer-acceso.sh

NE_SKIP_CORS=1 bash "$AQUI/install-cli-web-ec2.sh"

echo "===LOGIN-RADIUS==="
if python3 -c 'import boto3' 2>/dev/null; then echo "boto3=ok"; else echo "AVISO: falta boto3"; fi
bash -n "$DEST/ne-auth-vtysh.sh" && echo "sintaxis=ok"
echo "respaldo=$BK"
echo DONE
