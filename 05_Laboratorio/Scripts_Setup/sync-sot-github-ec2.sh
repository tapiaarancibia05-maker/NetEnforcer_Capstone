#!/bin/bash
# Actualiza 04_Source_of_Truth/ desde GitHub antes del pipeline (GitOps).
# Requiere GITHUB_TOKEN en .env para repos privados (PAT read-only).
#
# Uso (en EC2):
#   bash /opt/netenforcer/sync-sot-github-ec2.sh

set -euo pipefail

APP_ROOT="${APP_ROOT:-/opt/netenforcer/app}"
ENV_FILE="${APP_ROOT}/.env"
LOG_TAG="[sync-sot-github]"
REPO_URL="${NETENFORCER_REPO_URL:-https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone.git}"

# Leer .env antes de resolver la rama: en QA usamos NETENFORCER_GIT_BRANCH=qa/sot.
set -a
# shellcheck disable=SC1090
[ -f "${ENV_FILE}" ] && source "${ENV_FILE}"
set +a

GIT_BRANCH="${NETENFORCER_GIT_BRANCH:-main}"
REPO_URL="${NETENFORCER_REPO_URL:-$REPO_URL}"

SOT_DIR="${APP_ROOT}/04_Source_of_Truth"
mkdir -p "${SOT_DIR}"

_git_url() {
  # PATs fine-grained (github_pat_*) y classic requieren usuario en la URL.
  # Sin él, git pide Username en TTY y falla en SSM/cron:
  #   fatal: could not read Username for 'https://github.com'
  if [ -n "${GITHUB_TOKEN:-}" ]; then
    echo "${REPO_URL/https:\/\//https://x-access-token:${GITHUB_TOKEN}@}"
  else
    echo "${REPO_URL}"
  fi
}

_sync_from_shallow_clone() {
  local tmp
  tmp="$(mktemp -d)"
  echo "${LOG_TAG} Clone shallow de origin/${GIT_BRANCH} (solo SoT)..."
  git clone --depth 1 --branch "${GIT_BRANCH}" "$(_git_url)" "${tmp}"
  # meraki/ puede existir solo en el lab hasta que ese archivo esté en GitHub.
  # Si GitHub ya lo trae, se copia encima. Si no, no se borra la copia local.
  rsync -a --delete --exclude 'meraki/' "${tmp}/04_Source_of_Truth/" "${SOT_DIR}/"
  if [ -d "${tmp}/04_Source_of_Truth/meraki" ]; then
    mkdir -p "${SOT_DIR}/meraki"
    rsync -a "${tmp}/04_Source_of_Truth/meraki/" "${SOT_DIR}/meraki/"
  fi
  rm -rf "${tmp}"
}

if [ ! -d "${APP_ROOT}/.git" ]; then
  echo "${LOG_TAG} Sin .git en ${APP_ROOT}; sync SoT por clone temporal"
  _sync_from_shallow_clone
else
  cd "${APP_ROOT}"
  git remote set-url origin "$(_git_url)" 2>/dev/null || git remote add origin "$(_git_url)"
  echo "${LOG_TAG} git fetch origin/${GIT_BRANCH}..."
  git fetch --depth 1 origin "${GIT_BRANCH}"
  echo "${LOG_TAG} checkout 04_Source_of_Truth/ desde GitHub..."
  git checkout "origin/${GIT_BRANCH}" -- 04_Source_of_Truth/
fi

echo "${LOG_TAG} OK"
ls -1 "${SOT_DIR}/frr/" 2>/dev/null | head -6
ls -1 "${SOT_DIR}/fw1/" 2>/dev/null | head -3
