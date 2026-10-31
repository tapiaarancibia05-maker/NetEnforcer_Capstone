#!/usr/bin/env bash
# Crea el rol netenforcer_auth (permisos mínimos del login) y deja AUTH_DSN en el .env.
# Solo QA/sandbox por ahora. PRD no se toca.
#
# Uso (root en la EC2):
#   sudo bash provision-auth-db-ec2.sh
#
# Secretos: NE_AUTH_POSTGRES_PASSWORD en /etc/netenforcer/secretos.env (se genera si falta).
# Nunca imprime la clave ni el DSN completo.

set -euo pipefail

DB_CTR="${DB_CTR:-clab-netenforcer-dev-db-sot}"
DB_USER="${DB_USER:-netenforcer}"
DB_NAME="${DB_NAME:-sot_history}"
AUTH_ROLE="${AUTH_ROLE:-netenforcer_auth}"
SECRETOS="${SECRETOS:-/etc/netenforcer/secretos.env}"
APP_ENV="${APP_ENV:-/opt/netenforcer/app/.env}"
INIT_DIR="${INIT_DIR:-/opt/netenforcer/lab/propuesta_ha/db-sot/init}"
# Fallback si el lab aún no tiene copia en propuesta_ha.
INIT_FALLBACK="${INIT_FALLBACK:-/opt/netenforcer/app/05_Laboratorio/dev/propuesta_ha/db-sot/init}"
MGMT_HOST="${MGMT_HOST:-172.20.20.42}"
MGMT_PORT="${MGMT_PORT:-5432}"

if ! docker inspect "${DB_CTR}" >/dev/null 2>&1; then
  echo "ERROR: no está el contenedor ${DB_CTR}" >&2
  exit 1
fi
if ! docker exec "${DB_CTR}" pg_isready -U "${DB_USER}" -d "${DB_NAME}" >/dev/null 2>&1; then
  echo "ERROR: Postgres no responde en ${DB_CTR}" >&2
  exit 1
fi

pick_init() {
  local name="$1"
  if [ -f "${INIT_DIR}/${name}" ]; then
    echo "${INIT_DIR}/${name}"
  elif [ -f "${INIT_FALLBACK}/${name}" ]; then
    echo "${INIT_FALLBACK}/${name}"
  else
    echo ""
  fi
}

AUTH_SQL="$(pick_init 03_auth.sql)"
GRANTS_SQL="$(pick_init 04_auth_grants.sql)"
if [ -z "${AUTH_SQL}" ] || [ -z "${GRANTS_SQL}" ]; then
  echo "ERROR: faltan 03_auth.sql o 04_auth_grants.sql" >&2
  exit 1
fi

echo "=== esquema auth ==="
docker exec -i "${DB_CTR}" psql -U "${DB_USER}" -d "${DB_NAME}" < "${AUTH_SQL}"

# Password del rol de la API (solo en secretos.env).
touch "${SECRETOS}"
chmod 600 "${SECRETOS}"
if ! grep -qE '^NE_AUTH_POSTGRES_PASSWORD=' "${SECRETOS}" 2>/dev/null; then
  NEW_PW="$(openssl rand -base64 32 | tr -d '\n=/+' | cut -c1-40)"
  printf '\nNE_AUTH_POSTGRES_PASSWORD=%s\n' "${NEW_PW}" >> "${SECRETOS}"
  echo "  NE_AUTH_POSTGRES_PASSWORD generado en secretos.env"
fi
# shellcheck disable=SC1090
AUTH_PW="$(grep -E '^NE_AUTH_POSTGRES_PASSWORD=' "${SECRETOS}" | cut -d= -f2-)"
if [ -z "${AUTH_PW}" ]; then
  echo "ERROR: NE_AUTH_POSTGRES_PASSWORD vacío" >&2
  exit 1
fi

echo "=== rol ${AUTH_ROLE} ==="
# Escapar comillas simples para literales SQL.
AUTH_PW_SQL="${AUTH_PW//\'/\'\'}"
docker exec -i "${DB_CTR}" psql -U "${DB_USER}" -d "${DB_NAME}" <<SQL
DO \$\$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '${AUTH_ROLE}') THEN
    CREATE ROLE ${AUTH_ROLE} LOGIN PASSWORD '${AUTH_PW_SQL}';
  ELSE
    ALTER ROLE ${AUTH_ROLE} WITH LOGIN PASSWORD '${AUTH_PW_SQL}';
  END IF;
END
\$\$;
SQL

echo "=== grants ==="
docker exec -i "${DB_CTR}" psql -U "${DB_USER}" -d "${DB_NAME}" < "${GRANTS_SQL}"

DSN="postgresql://${AUTH_ROLE}:${AUTH_PW}@${MGMT_HOST}:${MGMT_PORT}/${DB_NAME}"
touch "${APP_ENV}"
chmod 600 "${APP_ENV}"
if grep -qE '^AUTH_DSN=' "${APP_ENV}" 2>/dev/null; then
  # Reescribir solo la línea AUTH_DSN sin volcar el valor a logs.
  TMP="$(mktemp)"
  grep -vE '^AUTH_DSN=' "${APP_ENV}" > "${TMP}" || true
  printf 'AUTH_DSN=%s\n' "${DSN}" >> "${TMP}"
  mv "${TMP}" "${APP_ENV}"
  chmod 600 "${APP_ENV}"
else
  printf '\nAUTH_DSN=%s\n' "${DSN}" >> "${APP_ENV}"
fi

echo "=== verificación (sin secretos) ==="
docker exec -i "${DB_CTR}" psql -U "${DB_USER}" -d "${DB_NAME}" -c \
  "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename LIKE 'auth_%' ORDER BY 1;"
docker exec -i "${DB_CTR}" psql -U "${DB_USER}" -d "${DB_NAME}" -c \
  "SELECT rolname FROM pg_roles WHERE rolname='${AUTH_ROLE}';"
# Conexión con el rol de la API: solo cuenta tablas visibles.
docker exec -e PGPASSWORD="${AUTH_PW}" -i "${DB_CTR}" \
  psql -U "${AUTH_ROLE}" -d "${DB_NAME}" -h 127.0.0.1 -c \
  "SELECT count(*) AS auth_users FROM auth_users;" >/dev/null
echo "AUTH_DSN_OK: variable AUTH_DSN presente en ${APP_ENV} (rol ${AUTH_ROLE})"
echo "Reinicia la API si AUTH_PROVIDER=local para tomar el DSN."
