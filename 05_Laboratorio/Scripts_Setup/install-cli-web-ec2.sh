#!/bin/bash
# Instala la CLI web (ttyd + nginx en 127.0.0.1:7680) sobre un lab Containerlab
# ya desplegado. No hace clab deploy/destroy, no toca SoT, API ni cron.
#
# Probado primero en netenforcer-sandbox; pensado para netenforcer-lab.
# Escucha solo en loopback: el acceso desde el PC es por tunel SSM.

set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
LOG_DIR=/var/log/netenforcer
INSTALL_DIR=/opt/netenforcer/cli-web

if ss -lnt | grep -q '127.0.0.1:7680' && [ ! -f /etc/nginx/sites-available/ne-cli-web ]; then
  echo "ABORT: el puerto 7680 ya esta en uso y no es ne-cli-web"
  ss -lntp | grep 7680 || true
  exit 1
fi

if ! command -v ttyd >/dev/null 2>&1; then
  curl -fsSL -o /tmp/ttyd.x86_64 \
    "https://github.com/tsl0922/ttyd/releases/download/1.7.7/ttyd.x86_64"
  install -m 0755 /tmp/ttyd.x86_64 /usr/local/bin/ttyd
  rm -f /tmp/ttyd.x86_64
fi
ttyd --version

if ! command -v nginx >/dev/null 2>&1; then
  apt-get update -y
  apt-get install -y nginx
fi

mkdir -p "$INSTALL_DIR" "$LOG_DIR"

cat > "$INSTALL_DIR/nodes.txt" <<'EOF'
r1|clab-netenforcer-dev-r1|vtysh|7701
r2|clab-netenforcer-dev-r2|vtysh|7702
r3|clab-netenforcer-dev-r3|vtysh|7703
r4|clab-netenforcer-dev-r4|vtysh|7704
sw1|clab-netenforcer-dev-sw1|vtysh|7705
fw1|clab-netenforcer-dev-fw1|sh|7706
host1|clab-netenforcer-dev-host1|sh|7707
host2|clab-netenforcer-dev-host2|sh|7708
host-aaa|clab-netenforcer-dev-host-aaa|sh|7709
radius|clab-netenforcer-dev-radius|sh|7710
syslog|clab-netenforcer-dev-syslog|sh|7711
EOF

cat > "$INSTALL_DIR/start-cli-web.sh" <<'EOS'
#!/bin/bash
set -euo pipefail
pkill -f "/usr/local/bin/ttyd" 2>/dev/null || true
sleep 1
while IFS="|" read -r name container shell port; do
  [ -z "${name:-}" ] && continue
  if ! docker ps --format "{{.Names}}" | grep -qx "$container"; then
    echo "SKIP $name ($container not running)"
    continue
  fi
  echo "START $name -> 127.0.0.1:$port ($shell)"
  /usr/local/bin/ttyd -W -i 127.0.0.1 -p "$port" -t fontSize=14 \
    -t titleFixed="NetEnforcer $name" \
    docker exec -it "$container" "$shell" \
    >/var/log/netenforcer/ttyd-"$name".log 2>&1 &
done < /opt/netenforcer/cli-web/nodes.txt
sleep 1
ss -lntp | grep -E "770[0-9]|771[01]" || true
EOS
chmod 0755 "$INSTALL_DIR/start-cli-web.sh"

# Solo el sitio de CLI. El default de nginx publica :80; este lab no lo usa.
rm -f /etc/nginx/sites-enabled/default
cat > /etc/nginx/sites-available/ne-cli-web <<'EOF'
server {
  listen 127.0.0.1:7680;
  server_name _;
  location = / {
    default_type text/html;
    return 200 "<html><body style=\"font-family:sans-serif;background:#111;color:#eee;padding:24px\"><h1>NetEnforcer CLI Web</h1><p>Usa /r1/ /r2/ /sw1/ /fw1/ desde la topologia.</p></body></html>";
  }
  location /r1/ { proxy_pass http://127.0.0.1:7701/; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600; }
  location /r2/ { proxy_pass http://127.0.0.1:7702/; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600; }
  location /r3/ { proxy_pass http://127.0.0.1:7703/; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600; }
  location /r4/ { proxy_pass http://127.0.0.1:7704/; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600; }
  location /sw1/ { proxy_pass http://127.0.0.1:7705/; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600; }
  location /fw1/ { proxy_pass http://127.0.0.1:7706/; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600; }
  location /host1/ { proxy_pass http://127.0.0.1:7707/; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600; }
  location /host2/ { proxy_pass http://127.0.0.1:7708/; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600; }
  location /host-aaa/ { proxy_pass http://127.0.0.1:7709/; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600; }
  location /radius/ { proxy_pass http://127.0.0.1:7710/; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600; }
  location /syslog/ { proxy_pass http://127.0.0.1:7711/; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600; }
}
EOF
ln -sfn /etc/nginx/sites-available/ne-cli-web /etc/nginx/sites-enabled/ne-cli-web
nginx -t
systemctl enable nginx
systemctl reload nginx || systemctl restart nginx

cat > /etc/systemd/system/netenforcer-cli-web.service <<'EOF'
[Unit]
Description=NetEnforcer CLI web (ttyd por nodo)
After=docker.service nginx.service
Wants=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/opt/netenforcer/cli-web/start-cli-web.sh
ExecStop=/usr/bin/pkill -f /usr/local/bin/ttyd

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable netenforcer-cli-web.service
systemctl restart netenforcer-cli-web.service

# CORS del dashboard local (localhost y 127.0.0.1). No imprime el .env.
ENV_FILE=/opt/netenforcer/app/03_Codigo_Fuente/.env
if [ -f "$ENV_FILE" ]; then
  if grep -q '^DASHBOARD_CORS_ORIGINS=' "$ENV_FILE"; then
    python3 - <<'PY'
from pathlib import Path
p = Path("/opt/netenforcer/app/03_Codigo_Fuente/.env")
lines = p.read_text(encoding="utf-8").splitlines()
need = ["http://localhost:5173", "http://127.0.0.1:5173"]
out = []
for line in lines:
    if line.startswith("DASHBOARD_CORS_ORIGINS="):
        val = line.split("=", 1)[1].strip().strip('"').strip("'")
        parts = [x.strip() for x in val.split(",") if x.strip()]
        for origin in need:
            if origin not in parts:
                parts.append(origin)
        out.append("DASHBOARD_CORS_ORIGINS=" + ",".join(parts))
    else:
        out.append(line)
p.write_text("\n".join(out) + "\n", encoding="utf-8")
print("CORS actualizado (origenes de dashboard local)")
PY
    if systemctl is-active --quiet netenforcer-api; then
      systemctl restart netenforcer-api
      echo "API reiniciada para aplicar CORS"
    fi
  else
    echo "AVISO: no hay DASHBOARD_CORS_ORIGINS en .env; no se modifico"
  fi
else
  echo "AVISO: no existe $ENV_FILE; CORS no tocado"
fi

echo "===CLI==="
curl -s -o /dev/null -w "nginx=%{http_code}\n" http://127.0.0.1:7680/ || true
curl -s -o /dev/null -w "r1=%{http_code}\n" http://127.0.0.1:7680/r1/ || true
echo DONE
