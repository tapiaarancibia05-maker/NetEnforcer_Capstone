#!/usr/bin/env bash
# Arranque del lab tras boot de la EC2: redeploy Containerlab + SoT FRR +
# espera OSPF Full. Evita el síntoma de contenedores up sin eth1+/OSPF.
#
# Llamado por systemd netenforcer-lab-boot.service (oneshot).
# Manual: sudo bash /opt/netenforcer/lab-boot-redeploy-ec2.sh

set -euo pipefail

LOG_TAG="[netenforcer-lab-boot]"
LAB_ROOT="${LAB_ROOT:-/opt/netenforcer/lab}"
DEPLOY_SH="${DEPLOY_SH:-/opt/netenforcer/deploy-lab-merged-ec2.sh}"
SCRIPTS_FALLBACK="/opt/netenforcer/app/05_Laboratorio/Scripts_Setup/deploy-lab-merged-ec2.sh"
LOCK_FILE="${LOCK_FILE:-/var/run/netenforcer-lab-boot.lock}"
READY_FILE="${READY_FILE:-/var/lib/netenforcer/lab-boot.ready}"
LOG_FILE="${LOG_FILE:-/var/log/netenforcer/lab-boot.log}"
CLAB_PREFIX="${CLAB_PREFIX:-clab-netenforcer-dev}"
# Suma de vecinos Full en r1–r4+sw1 (6 enlaces OSPF ⇒ ~12 entradas Full).
OSPF_FULL_MIN="${OSPF_FULL_MIN:-10}"
OSPF_WAIT_SEC="${OSPF_WAIT_SEC:-180}"
OSPF_POLL_SEC="${OSPF_POLL_SEC:-10}"

mkdir -p /var/log/netenforcer /var/lib/netenforcer
exec >>"${LOG_FILE}" 2>&1

log() { echo "${LOG_TAG} $*"; }

cleanup() {
  rm -f "${LOCK_FILE}"
}
trap cleanup EXIT

if [ -f "${LOCK_FILE}" ]; then
  log "AVISO: lock existente; otro boot en curso — saliendo"
  exit 0
fi
echo $$ > "${LOCK_FILE}"
rm -f "${READY_FILE}"

log "START $(date -u +%Y-%m-%dT%H:%M:%SZ)"

if ! command -v docker >/dev/null 2>&1; then
  log "ERROR: docker no encontrado"
  exit 1
fi
if ! command -v containerlab >/dev/null 2>&1; then
  log "ERROR: containerlab no encontrado"
  exit 1
fi

# Esperar a que el daemon Docker responda (boot frío).
for _ in $(seq 1 60); do
  if docker info >/dev/null 2>&1; then
    break
  fi
  sleep 2
done
if ! docker info >/dev/null 2>&1; then
  log "ERROR: docker no respondió a tiempo"
  exit 1
fi

if [ ! -f "${LAB_ROOT}/lab.clab.yml" ]; then
  log "ERROR: falta ${LAB_ROOT}/lab.clab.yml"
  exit 1
fi

# QA HA: la topología canónica vive en propuesta_ha (incluye db-sot detrás de fw1).
# Cada boot re-sincroniza lab.clab.yml para que un yml viejo no quite el nodo.
# CRLF desde Windows rompe parsers (Msg 39 Gio) — normalizar antes de copiar.
if [ -d "${LAB_ROOT}/propuesta_ha" ]; then
  find "${LAB_ROOT}/propuesta_ha" -type f -print0 2>/dev/null \
    | xargs -0 -r sed -i 's/\r$//' || true
  log "CRLF strip en propuesta_ha"
fi
HA_YML="${LAB_ROOT}/propuesta_ha/lab.clab.yml"
if [ -f "${HA_YML}" ] && grep -q 'db-sot:' "${HA_YML}"; then
  cp -a "${HA_YML}" "${LAB_ROOT}/lab.clab.yml"
  cp -a "${HA_YML}" "${LAB_ROOT}/lab.clab.yml.ha2"
  # Bind de init SQL relativo al yml activo en LAB_ROOT.
  mkdir -p "${LAB_ROOT}/db-sot/init"
  if [ -f "${LAB_ROOT}/propuesta_ha/db-sot/init/01_schema.sql" ]; then
    cp -a "${LAB_ROOT}/propuesta_ha/db-sot/init/01_schema.sql" \
      "${LAB_ROOT}/db-sot/init/01_schema.sql"
  fi
  log "Topología HA con db-sot aplicada desde propuesta_ha/lab.clab.yml"
elif ! grep -q 'db-sot:' "${LAB_ROOT}/lab.clab.yml"; then
  log "AVISO: lab.clab.yml sin nodo db-sot (historial SoT); continúa con el yml actual"
fi

# Volumen persistente Postgres (UID 999 = postgres en la imagen oficial).
mkdir -p "${LAB_ROOT}/db-sot/data" "${LAB_ROOT}/syslog/logs"
chown -R 999:999 "${LAB_ROOT}/db-sot/data" 2>/dev/null || true

if [ ! -x "${DEPLOY_SH}" ] && [ -f "${SCRIPTS_FALLBACK}" ]; then
  DEPLOY_SH="${SCRIPTS_FALLBACK}"
fi
if [ ! -f "${DEPLOY_SH}" ]; then
  log "ERROR: no está deploy-lab-merged-ec2.sh (${DEPLOY_SH})"
  exit 1
fi

log "Redeploy con ${DEPLOY_SH}"
export LAB_ROOT
# shellcheck disable=SC1090
bash "${DEPLOY_SH}"

# RAD-01: el recreate de containerlab vuelve a traer testing123 en localhost.
# Reaplicar siempre tras el deploy (idempotente; secreto solo en secretos.env).
HARDEN_RAD="${HARDEN_RAD:-/opt/netenforcer/harden-radius-ec2.sh}"
HARDEN_RAD_FALLBACK="/opt/netenforcer/app/05_Laboratorio/Scripts_Setup/harden-radius-ec2.sh"
if [ ! -f "${HARDEN_RAD}" ] && [ -f "${HARDEN_RAD_FALLBACK}" ]; then
  HARDEN_RAD="${HARDEN_RAD_FALLBACK}"
fi
if [ -f "${HARDEN_RAD}" ]; then
  log "RAD-01 harden-radius"
  bash "${HARDEN_RAD}" || log "AVISO: harden-radius falló (revisar NE_RADIUS_SECRET)"
else
  log "AVISO: no está harden-radius-ec2.sh; RAD-01 puede quedar abierto tras el boot"
fi

# El redeploy arma los equipos desde los archivos del lab, que no traen los cambios aceptados en
# la SoT (prd/sot): sin este paso, cada reinicio de la EC2 los borra y el NOC muestra drift
# (09/11: r1 perdió «description Enlace r2»). Se trae la SoT de GitHub, como el pipeline, y se
# aplica a cada equipo con la misma lógica del Rollback (`netenforcer sot aplicar`). Va antes de
# esperar OSPF porque recarga FRR.
APP_ROOT="${APP_ROOT:-/opt/netenforcer/app}"
NE_CLI="${APP_ROOT}/03_Codigo_Fuente/venv/bin/netenforcer"
SYNC_SOT="${SYNC_SOT_SCRIPT:-/opt/netenforcer/sync-sot-github-ec2.sh}"
if [ -x "${NE_CLI}" ]; then
  if [ -x "${SYNC_SOT}" ]; then
    bash "${SYNC_SOT}" || log "AVISO: sync SoT desde GitHub falló; usa copia local"
  fi
  log "Aplicando la SoT del NOC a los equipos"
  if (
    set -a
    # shellcheck disable=SC1091
    [ -f "${APP_ROOT}/.env" ] && . "${APP_ROOT}/.env"
    set +a
    cd "${APP_ROOT}/03_Codigo_Fuente" && "${NE_CLI}" sot aplicar
  ); then
    log "SoT aplicada"
  else
    log "AVISO: aplicar la SoT falló en algún equipo (ver líneas anteriores)"
  fi
else
  log "AVISO: no está ${NE_CLI}; los cambios aceptados en la SoT no se aplican tras el redeploy"
fi

ospf_full_count() {
  # QA HA no tiene sw1; solo cuenta nodos cuyo contenedor exista.
  local n total=0 out
  for n in r1 r2 r3 r4 sw1; do
    docker inspect "${CLAB_PREFIX}-${n}" >/dev/null 2>&1 || continue
    out="$(docker exec "${CLAB_PREFIX}-${n}" vtysh -c 'show ip ospf neighbor' 2>/dev/null || true)"
    total=$((total + $(echo "${out}" | grep -c Full || true)))
  done
  echo "${total}"
}

log "Esperando OSPF Full >= ${OSPF_FULL_MIN} (timeout ${OSPF_WAIT_SEC}s)"
elapsed=0
full=0
while [ "${elapsed}" -lt "${OSPF_WAIT_SEC}" ]; do
  full="$(ospf_full_count)"
  log "OSPF Full count=${full} (t=${elapsed}s)"
  if [ "${full}" -ge "${OSPF_FULL_MIN}" ]; then
    break
  fi
  sleep "${OSPF_POLL_SEC}"
  elapsed=$((elapsed + OSPF_POLL_SEC))
done

if [ "${full}" -lt "${OSPF_FULL_MIN}" ]; then
  log "ERROR: OSPF no alcanzó Full suficientes (${full} < ${OSPF_FULL_MIN})"
  docker exec "${CLAB_PREFIX}-r1" vtysh -c 'show ip ospf neighbor' || true
  exit 1
fi

# Msg 44 Gio (alt. A): OSPF Full no asegura que cada router haya cargado toda su configuración
# (VRRP, BGP). READY solo cuando cada nodo FRR tiene en su running-config al menos SOT_MIN_PCT %
# de las líneas de su SoT (la misma que usa el pipeline); si no, el primer pipeline vería un estado
# a medias como drift. Las líneas con ${OSPF_KEY} se omiten (en la SoT van sin renderizar).
SOT_CHECK_DIR="${SOT_CHECK_DIR:-/opt/netenforcer/app/04_Source_of_Truth/frr}"
SOT_MIN_PCT="${SOT_MIN_PCT:-95}"
SOT_WAIT_SEC="${SOT_WAIT_SEC:-180}"

normalizar_frr() {
  sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//' \
    | grep -vE '^($|!|#|frr version|frr defaults|Building configuration|Current configuration|end$)' \
    | grep -v 'OSPF_KEY' | LC_ALL=C sort -u || true
}

# Imprime "nodo:pct% " de cada nodo que no llega al mínimo (nada si todos están completos).
sot_incompletos() {
  local f n tot ok
  for f in "${SOT_CHECK_DIR}"/*.conf; do
    [ -f "${f}" ] || continue
    n="$(basename "${f}" .conf)"
    docker inspect "${CLAB_PREFIX}-${n}" >/dev/null 2>&1 || continue
    tot="$(normalizar_frr < "${f}" | wc -l)"
    [ "${tot}" -gt 0 ] || continue
    ok="$(LC_ALL=C comm -12 <(normalizar_frr < "${f}") \
      <(docker exec "${CLAB_PREFIX}-${n}" vtysh -c 'show running-config' 2>/dev/null | normalizar_frr) \
      | wc -l)"
    [ $((ok * 100 / tot)) -ge "${SOT_MIN_PCT}" ] || printf '%s:%s%% ' "${n}" $((ok * 100 / tot))
  done
}

# Firewalls (fwa, fwb, fw1): mismo mínimo con sus reglas iptables (fw/*.rules, fw1/*.rules). Antes
# READY no los revisaba. Se quitan los contadores [n:n] y «-m tcp|udp|icmp», que iptables-save
# agrega y la SoT no trae.
FW_CHECK_DIRS="${FW_CHECK_DIRS:-$(dirname "${SOT_CHECK_DIR}")/fw $(dirname "${SOT_CHECK_DIR}")/fw1}"

normalizar_fw() {
  sed -E 's/\r$//; s/[[:space:]]+\[[0-9]+:[0-9]+\]$//; s/ -m (tcp|udp|icmp)( |$)/ /' \
    | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//' | grep -vE '^($|#)' | LC_ALL=C sort -u || true
}

fw_incompletos() {
  local d f n tot ok
  for d in ${FW_CHECK_DIRS}; do
    for f in "${d}"/*.rules; do
      [ -f "${f}" ] || continue
      n="$(basename "${f}" .rules)"
      docker inspect "${CLAB_PREFIX}-${n}" >/dev/null 2>&1 || continue
      tot="$(normalizar_fw < "${f}" | wc -l)"
      [ "${tot}" -gt 0 ] || continue
      ok="$(LC_ALL=C comm -12 <(normalizar_fw < "${f}") \
        <(docker exec "${CLAB_PREFIX}-${n}" iptables-save -t filter 2>/dev/null | normalizar_fw) \
        | wc -l)"
      [ $((ok * 100 / tot)) -ge "${SOT_MIN_PCT}" ] || printf '%s:%s%% ' "${n}" $((ok * 100 / tot))
    done
  done
}

if [ -d "${SOT_CHECK_DIR}" ]; then
  log "Esperando configuración completa (>= ${SOT_MIN_PCT}% de la SoT por router y firewall, timeout ${SOT_WAIT_SEC}s)"
  elapsed=0
  faltan="$(sot_incompletos)$(fw_incompletos)"
  while [ -n "${faltan}" ] && [ "${elapsed}" -lt "${SOT_WAIT_SEC}" ]; do
    log "Configuración incompleta: ${faltan}(t=${elapsed}s)"
    sleep "${OSPF_POLL_SEC}"
    elapsed=$((elapsed + OSPF_POLL_SEC))
    faltan="$(sot_incompletos)$(fw_incompletos)"
  done
  if [ -n "${faltan}" ]; then
    log "ERROR: configuración incompleta tras ${SOT_WAIT_SEC}s: ${faltan}"
    exit 1
  fi
  log "Configuración completa en todos los routers (FRR) y firewalls (iptables)"
else
  log "AVISO: no está ${SOT_CHECK_DIR}; READY sin verificar la configuración contra la SoT"
fi

# Msg 52 de Gio (alt. A): los switches L2 (acc1–acc3, sw-transito-aaa) también deben coincidir
# con su SoT antes de READY. El 09/11 el «Rollback L2 acc3» dijo ok con br0 sin miembros, admin
# down y MTU 1500, y el primer pipeline lo registró como 10 drift «sin usuario». Se exige el 100 %
# de las líneas de la SoT, leídas con el mismo script que el extractor L2 del pipeline.
L2_CHECK_DIR="${L2_CHECK_DIR:-$(dirname "${SOT_CHECK_DIR}")/l2}"
L2_WAIT_SEC="${L2_WAIT_SEC:-60}"

# Mismo script que netenforcer.extractor.l2switch.L2_EXTRACT_SCRIPT.
L2_EXTRACT='echo "hostname $(hostname)"
for b in /sys/class/net/*/bridge; do
  [ -d "$b" ] || continue
  br=$(basename "$(dirname "$b")")
  echo "bridge $br stp_state $(cat "$b/stp_state")"
  echo "bridge $br vlan_filtering $(cat "$b/vlan_filtering" 2>/dev/null || echo 0)"
  for m in /sys/class/net/"$br"/brif/*; do
    [ -e "$m" ] && echo "bridge $br member $(basename "$m")"
  done
done
for i in /sys/class/net/*; do
  n=$(basename "$i")
  case "$n" in lo|eth0) continue ;; esac
  if [ $(( $(cat "$i/flags") & 1 )) -eq 1 ]; then st=up; else st=down; fi
  echo "interface $n admin $st"
  echo "interface $n mtu $(cat "$i/mtu")"
  [ -e "$i/master" ] && echo "interface $n master $(basename "$(readlink "$i/master")")"
  ip -o -4 addr show dev "$n" 2>/dev/null | while read -r _ _ _ cidr _; do
    echo "interface $n ip address $cidr"
  done
done'

normalizar_l2() {
  sed -E 's/\r$//; s/^[[:space:]]+//; s/[[:space:]]+$//' | grep -vE '^($|#)' | LC_ALL=C sort -u || true
}

# Imprime "nodo:faltan=N " de cada switch L2 al que le falta alguna línea de su SoT.
l2_incompletos() {
  local f n falta
  for f in "${L2_CHECK_DIR}"/*.conf; do
    [ -f "${f}" ] || continue
    n="$(basename "${f}" .conf)"
    docker inspect "${CLAB_PREFIX}-${n}" >/dev/null 2>&1 || continue
    falta="$(LC_ALL=C comm -23 <(normalizar_l2 < "${f}") \
      <(docker exec "${CLAB_PREFIX}-${n}" sh -c "${L2_EXTRACT}" 2>/dev/null | normalizar_l2) \
      | wc -l)"
    [ "${falta}" -eq 0 ] || printf '%s:faltan=%s ' "${n}" "${falta}"
  done
}

if [ -d "${L2_CHECK_DIR}" ]; then
  log "Verificando switches L2 contra la SoT (100 %, timeout ${L2_WAIT_SEC}s)"
  elapsed=0
  faltan="$(l2_incompletos)"
  while [ -n "${faltan}" ] && [ "${elapsed}" -lt "${L2_WAIT_SEC}" ]; do
    log "Switch L2 incompleto: ${faltan}(t=${elapsed}s)"
    sleep "${OSPF_POLL_SEC}"
    elapsed=$((elapsed + OSPF_POLL_SEC))
    faltan="$(l2_incompletos)"
  done
  if [ -n "${faltan}" ]; then
    log "ERROR: switches L2 distintos de la SoT tras ${L2_WAIT_SEC}s: ${faltan}"
    for f in "${L2_CHECK_DIR}"/*.conf; do
      n="$(basename "${f}" .conf)"
      docker inspect "${CLAB_PREFIX}-${n}" >/dev/null 2>&1 || continue
      LC_ALL=C comm -23 <(normalizar_l2 < "${f}") \
        <(docker exec "${CLAB_PREFIX}-${n}" sh -c "${L2_EXTRACT}" 2>/dev/null | normalizar_l2) \
        | sed "s/^/${LOG_TAG} falta en ${n}: /"
    done
    exit 1
  fi
  log "Switches L2 iguales a la SoT"
else
  log "AVISO: no está ${L2_CHECK_DIR}; READY sin verificar los switches L2"
fi

# Chequeo blando: LAN host1->host2 (no falla el boot si aun no hay ruta).
if docker exec "${CLAB_PREFIX}-host1" ping -c 2 -W 2 10.1.23.10 >/dev/null 2>&1; then
  log "ping host1->host2 OK"
else
  log "AVISO: ping host1->host2 fallo (OSPF ya Full; revisar rutas/default)"
fi

date -u +%Y-%m-%dT%H:%M:%SZ > "${READY_FILE}"
echo "ospf_full=${full}" >> "${READY_FILE}"
log "READY ospf_full=${full} $(date -u +%Y-%m-%dT%H:%M:%SZ)"

# Diff Engine: extract + diff LCS + atribucion, solo cuando el lab ya esta listo.
# Se libera el lock antes para que el pipeline no haga SKIP.
PIPELINE_SH="${PIPELINE_SH:-/opt/netenforcer/netenforcer-pipeline-ec2.sh}"
PIPELINE_FALLBACK="/opt/netenforcer/app/05_Laboratorio/Scripts_Setup/netenforcer-pipeline-ec2.sh"
if [ ! -x "${PIPELINE_SH}" ] && [ -f "${PIPELINE_FALLBACK}" ]; then
  PIPELINE_SH="${PIPELINE_FALLBACK}"
fi

rm -f "${LOCK_FILE}"
trap - EXIT

if [ -f "${PIPELINE_SH}" ]; then
  log "START Diff Engine / pipeline $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  if bash "${PIPELINE_SH}"; then
    log "pipeline OK"
    echo "pipeline=ok" >> "${READY_FILE}"
  else
    code=$?
    log "AVISO: pipeline exit ${code} (puede ser drift; no falla el boot)"
    echo "pipeline=exit_${code}" >> "${READY_FILE}"
  fi
else
  log "AVISO: no esta netenforcer-pipeline-ec2.sh; Diff Engine no arranco en boot"
  echo "pipeline=missing" >> "${READY_FILE}"
fi

log "LAB_BOOT_OK $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "LAB_BOOT_OK"
