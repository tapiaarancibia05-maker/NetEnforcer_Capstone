#!/bin/bash
# QA (R4, 25-10-2026): publica el dashboard de QA en internet por un período acotado, para revisión
# del equipo y demo. Uso (como root en la EC2 de QA):
#   publicar-dashboard-temporal.sh <archivo-con-linea-htpasswd> <fecha-cierre-UTC "AAAA-MM-DD HH:MM:SS">
# Medidas: usuario de demo propio (solo su hash llega a la EC2), fail2ban (5 intentos fallidos en
# 10 min = IP bloqueada 1 h), límite de solicitudes por IP en nginx (https-noc.sh) y cierre automático:
# un timer de systemd quita el usuario de demo y deja el dashboard solo por túnel SSM.
# El puerto 443 del SG de QA se abre y se cierra desde AWS (no desde la EC2).
# Reversión: /root/rollback-dashboard-publico.sh
set -eu
LINEA="$1"; CIERRE="$2"
U=$(cut -d: -f1 "$LINEA")
H=/etc/nginx/.htpasswd-netenforcer
TS=$(date +%Y%m%d-%H%M); R=/root/respaldo-dashboard-publico-$TS; mkdir -p $R; chmod 700 $R
cp -a $H $R/; cp -a /etc/nginx/ne-acceso.conf $R/ 2>/dev/null || true

# 1. Usuario de demo (reemplaza uno anterior con el mismo nombre)
sed -i "/^${U}:/d" $H
cat "$LINEA" >> $H
rm -f "$LINEA"

# 2. fail2ban contra adivinanza de contraseñas
command -v fail2ban-client >/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y -q fail2ban >/dev/null
cat > /etc/fail2ban/jail.d/ne-dashboard.conf <<'EOF'
[nginx-http-auth]
enabled  = true
# Ubuntu usa backend = systemd por defecto: sin "auto", fail2ban no lee el archivo de nginx.
backend  = auto
port     = http,https
logpath  = /var/log/nginx/error.log
maxretry = 5
findtime = 10m
bantime  = 1h
EOF
systemctl enable --now fail2ban >/dev/null 2>&1; systemctl restart fail2ban

# 3. Acceso público (vacío) y nginx con el límite por IP
echo "# acceso público temporal hasta ${CIERRE} UTC (R4)" > /etc/nginx/ne-acceso.conf
/opt/netenforcer/dashboard/https-noc.sh >/dev/null

# 4. Cierre automático (Persistent: si la EC2 estaba apagada, corre al encenderla)
cat > /usr/local/sbin/ne-cierre-demo.sh <<EOF
#!/bin/bash
sed -i "/^${U}:/d" $H
echo 'allow 127.0.0.1; deny all;  # cierre automático del acceso público (R4)' > /etc/nginx/ne-acceso.conf
nginx -t && systemctl reload nginx
logger -t ne-cierre-demo "dashboard QA: acceso público cerrado; usuario ${U} eliminado"
EOF
chmod 700 /usr/local/sbin/ne-cierre-demo.sh
cat > /etc/systemd/system/ne-cierre-demo.service <<'EOF'
[Unit]
Description=Cierra el acceso público temporal al dashboard de QA (R4)
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/ne-cierre-demo.sh
EOF
cat > /etc/systemd/system/ne-cierre-demo.timer <<EOF
[Unit]
Description=Cierre programado del acceso público al dashboard de QA (R4)
[Timer]
OnCalendar=${CIERRE} UTC
Persistent=true
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload; systemctl enable --now ne-cierre-demo.timer >/dev/null

# 5. Reversión
cat > /root/rollback-dashboard-publico.sh <<EOF
#!/bin/bash
# Revierte la publicación temporal (además, cerrar el 443 del SG desde AWS).
set -eu
systemctl disable --now ne-cierre-demo.timer 2>/dev/null || true
rm -f /etc/systemd/system/ne-cierre-demo.* /usr/local/sbin/ne-cierre-demo.sh /etc/fail2ban/jail.d/ne-dashboard.conf
systemctl daemon-reload; systemctl restart fail2ban 2>/dev/null || true
cp -a $R/.htpasswd-netenforcer $H
echo "# acceso según el SG" > /etc/nginx/ne-acceso.conf
nginx -t && systemctl reload nginx; echo revertido
EOF
chmod 700 /root/rollback-dashboard-publico.sh
echo "RESPALDO=$R"
echo "CIERRE=$(systemctl list-timers ne-cierre-demo.timer --no-pager | sed -n 2p)"
fail2ban-client status nginx-http-auth | grep -E "Status|Currently"
