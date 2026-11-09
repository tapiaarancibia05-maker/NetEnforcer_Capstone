#!/bin/bash
# Instala la CLI web (ttyd + nginx en 127.0.0.1:7680) sobre un lab Containerlab
# ya desplegado. No hace clab deploy/destroy, no toca SoT, API ni cron.
#
# Probado primero en netenforcer-sandbox; pensado para netenforcer-lab.
# Escucha solo en loopback: el acceso desde el PC es por tunel SSM.
#
# Cada consola entra por el login RADIUS (ne-auth-vtysh.sh): ttyd no abre el equipo directo.
# nginx manda en X-NE-Puerto el puerto de origen de la conexion del tunel (sobrescribe lo que
# venga del navegador) y ttyd lo entrega al script en TTYD_USER para identificar la sesion SSM.
# NE_SKIP_CORS=1 omite el ajuste de CORS del dashboard (no reinicia la API).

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

# Topologia HA (sin sw1). Todos entran por el login RADIUS.
cat > "$INSTALL_DIR/nodes.txt" <<'EOF'
r1|clab-netenforcer-dev-r1|7701
r2|clab-netenforcer-dev-r2|7702
r3|clab-netenforcer-dev-r3|7703
r4|clab-netenforcer-dev-r4|7704
fw1|clab-netenforcer-dev-fw1|7706
host1|clab-netenforcer-dev-host1|7707
host2|clab-netenforcer-dev-host2|7708
host-aaa|clab-netenforcer-dev-host-aaa|7709
radius|clab-netenforcer-dev-radius|7710
syslog|clab-netenforcer-dev-syslog|7711
isp1|clab-netenforcer-dev-isp1|7712
isp2|clab-netenforcer-dev-isp2|7713
fwa|clab-netenforcer-dev-fwa|7714
fwb|clab-netenforcer-dev-fwb|7715
acc1|clab-netenforcer-dev-acc1|7716
acc2|clab-netenforcer-dev-acc2|7717
acc3|clab-netenforcer-dev-acc3|7718
sw-transito-aaa|clab-netenforcer-dev-sw-transito-aaa|7719
host3|clab-netenforcer-dev-host3|7720
EOF

cat > "$INSTALL_DIR/start-cli-web.sh" <<'EOS'
#!/bin/bash
set -euo pipefail
ACCESO=/opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh
pkill -f "/usr/local/bin/ttyd" 2>/dev/null || true
sleep 1
while IFS="|" read -r name container port; do
  [ -z "${name:-}" ] && continue
  if ! docker ps --format "{{.Names}}" | grep -qx "$container"; then
    echo "SKIP $name ($container not running)"
    continue
  fi
  echo "START $name -> 127.0.0.1:$port (login RADIUS)"
  /usr/local/bin/ttyd -W -i 127.0.0.1 -p "$port" -H X-NE-Puerto -t fontSize=14 \
    -t titleFixed="NetEnforcer $name" \
    env NE_CANAL=cli-web "$ACCESO" "$name" \
    >/var/log/netenforcer/ttyd-"$name".log 2>&1 &
done < /opt/netenforcer/cli-web/nodes.txt
sleep 1
ss -lntp | grep -E "127.0.0.1:77[0-9][0-9]" || true
EOS
chmod 0755 "$INSTALL_DIR/start-cli-web.sh"

# Solo el sitio de CLI. El default de nginx publica :80; este lab no lo usa.
rm -f /etc/nginx/sites-enabled/default
# Un location por nodo, generado desde nodes.txt.
{
  echo "server {"
  echo "  listen 127.0.0.1:7680;"
  echo "  server_name _;"
  echo "  location = / {"
  echo "    default_type text/html;"
  echo "    return 200 \"<html><body style=\\\"font-family:sans-serif;background:#111;color:#eee;padding:24px\\\"><h1>NetEnforcer CLI Web</h1><p>Usa /r1/ /fwa/ /acc1/ ... desde la topologia. Cada consola pide usuario RADIUS.</p></body></html>\";"
  echo "  }"
  while IFS="|" read -r name _ port; do
    [ -z "${name:-}" ] && continue
    echo "  location /$name/ { proxy_pass http://127.0.0.1:$port/; proxy_http_version 1.1; proxy_set_header Upgrade \$http_upgrade; proxy_set_header Connection \"upgrade\"; proxy_set_header Host \$host; proxy_set_header X-NE-Puerto \$remote_port; proxy_read_timeout 3600; }"
  done < "$INSTALL_DIR/nodes.txt"
  echo "}"
} > /etc/nginx/sites-available/ne-cli-web
ln -sfn /etc/nginx/sites-available/ne-cli-web /etc/nginx/sites-enabled/ne-cli-web
nginx -t
systemctl enable nginx
systemctl reload nginx || systemctl restart nginx

cat > /etc/systemd/system/netenforcer-cli-web.service <<'EOF'
[Unit]
Description=NetEnforcer CLI web (ttyd por nodo)
# Tras el arranque del lab: si parte antes, los contenedores aún no existen y start-cli-web.sh
# salta sus consolas (pasó el 05/11: solo quedaron r1–r4 y fw1).
After=docker.service nginx.service netenforcer-lab-boot.service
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
if [ "${NE_SKIP_CORS:-0}" = 1 ]; then
  echo "CORS no tocado (NE_SKIP_CORS=1)"
elif [ -f "$ENV_FILE" ]; then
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
