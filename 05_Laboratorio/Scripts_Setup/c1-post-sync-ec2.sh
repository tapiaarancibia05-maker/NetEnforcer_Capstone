#!/usr/bin/env bash
# C1 post-sync en PRD (netenforcer-lab): venv editable + token de servicio + chequeos.
#
# Corre en la EC2 DESPUÉS de copiar main a /opt/netenforcer/app (archive S3 / sync).
# Responde Msg 41 (AUTH_SERVICE_TOKEN_FILE) y Msg 42 (pip install -e . / CLI netenforcer).
#
# Uso:
#   sudo bash /opt/netenforcer/app/05_Laboratorio/Scripts_Setup/c1-post-sync-ec2.sh
#   # o, si ya está instalado en opt:
#   sudo bash /opt/netenforcer/c1-post-sync-ec2.sh
#
# No borra .env ni /etc/netenforcer/servicio.token.

set -euo pipefail

APP_ROOT="${APP_ROOT:-/opt/netenforcer/app}"
CODE="${CODE:-$APP_ROOT/03_Codigo_Fuente}"
ENV_FILE="${ENV_FILE:-$APP_ROOT/.env}"
TOKEN_FILE="${TOKEN_FILE:-/etc/netenforcer/servicio.token}"
TOKEN_ENV_KEY="AUTH_SERVICE_TOKEN_FILE"
WEB_ROOT="${WEB_ROOT:-/var/www/netenforcer-dashboard}"
DASH_SRC=""
for p in \
  "$APP_ROOT/11_Diseño_Dashboard" \
  "$APP_ROOT/11_Diseno_Dashboard"; do
  if [ -d "$p" ]; then
    DASH_SRC="$p"
    break
  fi
done

log() { echo "[c1-post-sync] $*"; }

if [ ! -d "$CODE" ]; then
  echo "ERROR: no está $CODE" >&2
  exit 1
fi

echo ===PRESERVE_AUTH_TOKEN===
# Msg 41: no pisar el token; asegurar la clave en .env si el archivo existe.
if [ -f "$TOKEN_FILE" ]; then
  log "token presente: $TOKEN_FILE"
  if [ -f "$ENV_FILE" ]; then
    if grep -q "^${TOKEN_ENV_KEY}=" "$ENV_FILE"; then
      sed -i "s|^${TOKEN_ENV_KEY}=.*|${TOKEN_ENV_KEY}=${TOKEN_FILE}|" "$ENV_FILE"
    else
      printf '\n%s=%s\n' "$TOKEN_ENV_KEY" "$TOKEN_FILE" >>"$ENV_FILE"
    fi
    log "ENV ${TOKEN_ENV_KEY}=${TOKEN_FILE}"
  else
    log "AVISO: no hay $ENV_FILE (no se escribió la clave)"
  fi
else
  log "AVISO: no existe $TOKEN_FILE (Gio lo sembró en PRD; no crear uno aquí)"
fi

echo ===VENV_EDITABLE===
cd "$CODE"
if [ ! -x "$CODE/venv/bin/python" ]; then
  python3 -m venv venv
  log "venv creado"
fi
./venv/bin/pip install -U pip wheel
./venv/bin/pip install -r requirements.txt
# Msg 42: sin -e falta el entrypoint `netenforcer` del pipeline.
./venv/bin/pip install --no-deps -e .
if [ ! -x "$CODE/venv/bin/netenforcer" ]; then
  echo "ERROR: no está venv/bin/netenforcer tras pip install -e ." >&2
  exit 1
fi
log "CLI OK: $(./venv/bin/netenforcer --help 2>&1 | head -1 || true)"

export PYTHONPATH="$CODE/src${PYTHONPATH:+:$PYTHONPATH}"
./venv/bin/python -c 'from netenforcer.dashboard import api; print("IMPORT_OK")'

echo ===SYSTEMD_PYTHONPATH===
mkdir -p /etc/systemd/system/netenforcer-api.service.d
cat >/etc/systemd/system/netenforcer-api.service.d/pythonpath.conf <<EOF
[Service]
Environment=PYTHONPATH=$CODE/src
WorkingDirectory=$CODE
EOF
systemctl daemon-reload
systemctl restart netenforcer-api
sleep 5
set +e
for i in $(seq 1 20); do
  st=$(systemctl is-active netenforcer-api 2>/dev/null || true)
  log "api t=$i $st"
  if [ "$st" = active ]; then break; fi
  sleep 2
done
systemctl is-active netenforcer-api
curl -s -o /dev/null -w "api_devices=%{http_code}\n" http://127.0.0.1:8000/api/devices || true
set -e

echo ===DASHBOARD_IMG===
# Msg 43 Isi: publicar index + login + img/ (nginx 404 a /assets/).
if [ -n "$DASH_SRC" ] && [ -d "$WEB_ROOT" ]; then
  if [ -f "$DASH_SRC/NetEnforcer_Dashboard.html" ]; then
    cp -a "$DASH_SRC/NetEnforcer_Dashboard.html" "$WEB_ROOT/index.html"
  fi
  if [ -f "$DASH_SRC/login.html" ]; then
    cp -a "$DASH_SRC/login.html" "$WEB_ROOT/login.html"
    chmod 644 "$WEB_ROOT/login.html" || true
  fi
  if [ -d "$DASH_SRC/img" ]; then
    rm -rf "$WEB_ROOT/img"
    cp -a "$DASH_SRC/img" "$WEB_ROOT/img"
    log "dashboard img/ copiada"
  else
    log "AVISO: no hay $DASH_SRC/img"
  fi
  chmod 644 "$WEB_ROOT/index.html" 2>/dev/null || true
  log "DASHBOARD_REFRESH=yes"
else
  log "DASHBOARD_REFRESH=skip"
fi

echo ===MARKER===
if [ -f /opt/netenforcer/DEPLOYED_COMMIT.txt ]; then
  cat /opt/netenforcer/DEPLOYED_COMMIT.txt
fi
test -x "$CODE/venv/bin/netenforcer" && echo NETENFORCER_CLI=ok
grep -E "^${TOKEN_ENV_KEY}=" "$ENV_FILE" 2>/dev/null || echo "TOKEN_ENV=missing"
echo C1_POST_SYNC_OK
