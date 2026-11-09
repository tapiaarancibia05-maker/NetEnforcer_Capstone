#!/usr/bin/env bash
# Despliega lab unificado (FRR + AAA) en EC2 netenforcer-lab.
# Requiere archivos en /opt/netenforcer/lab/ (lab.clab.yml + aaa/ + SoT FRR).
set -euo pipefail

LAB_ROOT="${LAB_ROOT:-/opt/netenforcer/lab}"
CLAB_PREFIX="clab-netenforcer-dev"
SOT_FRR="${SOT_FRR:-/opt/netenforcer/lab/sot/frr}"

# Msg 39 Gio / control L1: copias desde Windows dejan CRLF y rompen syslogd/clab
# (p. ej. puerto `514\r`). Normalizar LF antes de deploy.
ne_strip_crlf_tree() {
  local d
  for d in "$@"; do
    [ -d "${d}" ] || continue
    find "${d}" -type f \( \
      -name '*.yml' -o -name '*.yaml' -o -name '*.conf' -o -name '*.rules' \
      -o -name '*.sql' -o -name '*.sh' -o -name '*.md' -o -name 'syslog-remoto' \
      -o -name 'vtysh.conf' -o -name 'netns-addr.conf' -o -name 'authorize.lab' \
      -o -name 'clients.lab.conf' \
      \) -print0 2>/dev/null | xargs -0 -r sed -i 's/\r$//' || true
  done
  if [ -f "${LAB_ROOT}/lab.clab.yml" ]; then
    sed -i 's/\r$//' "${LAB_ROOT}/lab.clab.yml" || true
  fi
}
echo "=== CRLF -> LF (propuesta_ha / frr / aaa) ==="
ne_strip_crlf_tree "${LAB_ROOT}/propuesta_ha" "${LAB_ROOT}/frr" "${LAB_ROOT}/aaa"

echo "=== SYSLOG HOST DIR (persistencia) ==="
mkdir -p "${LAB_ROOT}/syslog/logs"
touch "${LAB_ROOT}/syslog/logs/messages"
chmod 755 "${LAB_ROOT}/syslog" "${LAB_ROOT}/syslog/logs"
chmod 644 "${LAB_ROOT}/syslog/logs/messages"

echo "=== DB-SOT HOST DIR (historial promotes) ==="
mkdir -p "${LAB_ROOT}/db-sot/data" "${LAB_ROOT}/db-sot/init"
chown -R 999:999 "${LAB_ROOT}/db-sot/data" 2>/dev/null || true

# GH-05: password Postgres solo desde secretos.env (Containerlab expande ${NE_POSTGRES_PASSWORD}).
if [ -z "${NE_POSTGRES_PASSWORD:-}" ] && [ -f /etc/netenforcer/secretos.env ]; then
  # shellcheck disable=SC1091
  NE_POSTGRES_PASSWORD="$(grep -E '^NE_POSTGRES_PASSWORD=' /etc/netenforcer/secretos.env | cut -d= -f2-)"
  export NE_POSTGRES_PASSWORD
fi
if [ -z "${NE_POSTGRES_PASSWORD:-}" ]; then
  echo "ERROR: define NE_POSTGRES_PASSWORD en /etc/netenforcer/secretos.env (GH-05)" >&2
  exit 1
fi
export NE_POSTGRES_PASSWORD

echo "=== CLAB DEPLOY ==="
cd "$LAB_ROOT"
containerlab deploy -t "$LAB_ROOT/lab.clab.yml" --reconfigure

echo "=== FRR SoT ==="
# vtysh.conf de la SoT (aviso legal «banner motd», FRR-04 / Ley 21.459); sin él, vacío como antes.
if [ -f "${SOT_FRR}/../vtysh.conf" ]; then
  cp "${SOT_FRR}/../vtysh.conf" /tmp/vtysh.conf
else
  : > /tmp/vtysh.conf
fi
# Base r1–r4 + sw1; además, cualquier equipo con su .conf en la SoT y contenedor en la
# topología (p. ej. firewalls perimetrales fwa/fwb de la propuesta HA).
SOT_NODES=""
for n in r1 r2 r3 r4 sw1 $(for f in "${SOT_FRR}"/*.conf; do basename "${f}" .conf; done); do
  case " ${SOT_NODES} " in *" ${n} "*) continue ;; esac
  # Solo equipos con .conf en la SoT y contenedor en la topología (p. ej. sin sw1 en la propuesta HA).
  [ -f "${SOT_FRR}/${n}.conf" ] && docker inspect "${CLAB_PREFIX}-${n}" >/dev/null 2>&1 \
    && SOT_NODES="${SOT_NODES} ${n}"
done
# Secretos del lab: solo en la EC2 (root, 600), nunca en Git. La SoT guarda marcadores como ${OSPF_KEY};
# aquí se reemplazan por la clave real al copiar. Si no existe, se genera una vez (16 hex, máximo MD5 de FRR).
SECRETOS="${SECRETOS:-/etc/netenforcer/secretos.env}"
if [ ! -f "${SECRETOS}" ]; then
  mkdir -p "$(dirname "${SECRETOS}")"
  (umask 077; echo "OSPF_KEY=$(openssl rand -hex 8)" > "${SECRETOS}")
fi
chmod 600 "${SECRETOS}"
OSPF_KEY="$(sed -n 's/^OSPF_KEY=//p' "${SECRETOS}")"
for n in ${SOT_NODES}; do
  C="${CLAB_PREFIX}-${n}"
  (umask 077; sed "s|\${OSPF_KEY}|${OSPF_KEY}|g" "${SOT_FRR}/${n}.conf" > /tmp/frr-render.conf)
  docker cp /tmp/frr-render.conf "${C}:/etc/frr/frr.conf"
  rm -f /tmp/frr-render.conf
  docker cp "${SOT_FRR}/../daemons.conf" "${C}:/etc/frr/daemons" 2>/dev/null \
    || docker cp "${LAB_ROOT}/frr/daemons.conf" "${C}:/etc/frr/daemons"
  docker cp /tmp/vtysh.conf "${C}:/etc/frr/vtysh.conf"
  docker exec "${C}" chown frr:frr /etc/frr/frr.conf /etc/frr/daemons /etc/frr/vtysh.conf
done

# Proveedores simulados (BGP de borde): configuración propia, fuera de la SoT.
# Si los nodos no existen en la topología, se omiten (compatible con labs sin BGP).
EXT_FRR="${EXT_FRR:-${LAB_ROOT}/frr}"
FRR_NODES="${SOT_NODES}"
for n in isp1 isp2; do
  C="${CLAB_PREFIX}-${n}"
  if docker inspect "${C}" >/dev/null 2>&1 && [ -f "${EXT_FRR}/${n}.conf" ]; then
    docker cp "${EXT_FRR}/${n}.conf" "${C}:/etc/frr/frr.conf"
    docker cp /tmp/vtysh.conf "${C}:/etc/frr/vtysh.conf"
    docker exec "${C}" chown frr:frr /etc/frr/frr.conf /etc/frr/vtysh.conf
    FRR_NODES="${FRR_NODES} ${n}"
  fi
done

# Tras ``clab deploy --reconfigure`` la imagen FRR ya levanta zebra/ospfd/watchfrr.
# Matar daemons y relanzarlos provoca pid-lock / segfault (boot QA 2026-10-28).
# Solo arrancamos lo que falte; la config se aplica después con ``vtysh -b``.
# Opt-in: FORCE_RESTART_FRR=1 vuelve al pkill+restart (debug).
if [ "${FORCE_RESTART_FRR:-0}" = "1" ]; then
  echo "  FORCE_RESTART_FRR=1 → pkill ospfd/bgpd/vrrpd"
  for n in ${FRR_NODES}; do
    C="${CLAB_PREFIX}-${n}"
    docker exec "${C}" sh -c 'pkill -9 ospfd 2>/dev/null || true; rm -f /var/run/frr/ospfd.pid'
    docker exec "${C}" sh -c 'pkill -9 bgpd 2>/dev/null || true; rm -f /var/run/frr/bgpd.pid'
    docker exec "${C}" sh -c 'pkill -9 vrrpd 2>/dev/null || true; rm -f /var/run/frr/vrrpd.pid'
  done
  sleep 2
fi

# ¿Daemon FRR vivo? Preferir pidfile (pgrep a veces no existe / no matchea en la imagen).
frr_daemon_up() {
  # $1=container $2=daemon (zebra|ospfd|bgpd|vrrpd)
  docker exec "$1" sh -c \
    "test -f /var/run/frr/$2.pid && kill -0 \"\$(cat /var/run/frr/$2.pid)\" 2>/dev/null" \
    >/dev/null 2>&1
}

# Esperar a que zebra del entrypoint esté listo (boot frío post-reconfigure).
echo "=== espera daemons FRR (zebra) ==="
for _ in $(seq 1 45); do
  ready=0
  total=0
  for n in ${FRR_NODES}; do
    total=$((total + 1))
    frr_daemon_up "${CLAB_PREFIX}-${n}" zebra && ready=$((ready + 1))
  done
  [ "${total}" -gt 0 ] && [ "${ready}" -eq "${total}" ] && break
  sleep 1
done
echo "  zebra listos: ${ready:-0}/${total:-0}"

# VRRP (FRR vrrpd) necesita una macvlan por grupo con la MAC virtual 00:00:5e:00:01:<vrid>.
# Se crean desde la configuración (interface → "vrrp N ip VIP"); sin VRRP no hace nada.
create_vrrp_macvlans() {
  awk '/^interface /{ifc=$2} /^ *ip address /{split($3,a,"/"); pl[ifc]=a[2]}
       /^ *vrrp [0-9]+ ip /{print ifc, $2, $4, pl[ifc]}' "$2" |
  while read -r ifc vrid vip plen; do
    mv="vrrp4-${ifc}-${vrid}"; mac="$(printf '00:00:5e:00:01:%02x' "${vrid}")"
    docker exec "$1" sh -c "ip link del ${mv} 2>/dev/null; ip link add ${mv} link ${ifc} type macvlan mode bridge \
      && ip link set dev ${mv} address ${mac} && ip addr add ${vip}/${plen:-24} dev ${mv} && ip link set dev ${mv} up" \
      || echo "  AVISO: no se pudo crear ${mv} en $1 (VRRP sin interfaz virtual)"
  done
}
for n in ${SOT_NODES}; do
  create_vrrp_macvlans "${CLAB_PREFIX}-${n}" "${SOT_FRR}/${n}.conf"
done

# Arranque condicional: nunca tumbar el deploy si el daemon ya corre (pid-lock → exit 1).
# Msg 51 §6 (alt. A): si un nodo con "router bgp" no deja bgpd arriba, el deploy falla
# (antes solo imprimía AVISO y el lab quedaba a medias hacia los ISP).
BGP_FAIL=0
for n in ${FRR_NODES}; do
  C="${CLAB_PREFIX}-${n}"
  if ! frr_daemon_up "${C}" zebra; then
    docker exec "${C}" /usr/lib/frr/zebra -d -F traditional -A 127.0.0.1 -s 90000000 \
      || echo "  AVISO: zebra no arrancó en ${n} (¿ya corría?)"
  fi
  if ! frr_daemon_up "${C}" ospfd; then
    docker exec "${C}" /usr/lib/frr/ospfd -d -A 127.0.0.1 \
      || echo "  AVISO: ospfd no arrancó en ${n} (¿ya corría?)"
  fi
  # bgpd / vrrpd solo donde la configuración los usa.
  if docker exec "${C}" grep -q "^router bgp" /etc/frr/frr.conf 2>/dev/null; then
    if ! frr_daemon_up "${C}" bgpd; then
      if ! docker exec "${C}" /usr/lib/frr/bgpd -d -A 127.0.0.1; then
        echo "  reintento bgpd sin -d en ${n}..."
        # Segundo intento en foreground-daemon mode (hallazgo Gio: -d a veces segfault).
        docker exec -d "${C}" /usr/lib/frr/bgpd -A 127.0.0.1 || true
        sleep 2
      fi
      if ! frr_daemon_up "${C}" bgpd; then
        echo "ERROR: bgpd no arrancó en ${n} (Msg 51 alt. A)" >&2
        BGP_FAIL=1
      fi
    fi
  fi
  if docker exec "${C}" grep -q "^ *vrrp [0-9]" /etc/frr/frr.conf 2>/dev/null; then
    if ! frr_daemon_up "${C}" vrrpd; then
      docker exec "${C}" /usr/lib/frr/vrrpd -d -A 127.0.0.1 \
        || echo "  AVISO: vrrpd no arrancó en ${n}"
    fi
  fi
done
if [ "${BGP_FAIL}" = "1" ]; then
  echo "ERROR: uno o más bgpd no arrancaron; abortando deploy (lab incompleto)" >&2
  exit 1
fi

# Firewalls perimetrales (propuesta HA): política iptables desde la SoT (${SOT_FRR}/../fw).
# fw1 (módulo AAA) NO se toca aquí: conserva su propio flujo más abajo.
SOT_FW="${SOT_FW:-${SOT_FRR}/../fw}"
for f in "${SOT_FW}"/*.rules; do
  [ -f "${f}" ] || continue
  n="$(basename "${f}" .rules)"; C="${CLAB_PREFIX}-${n}"
  [ "${n}" = "fw1" ] && continue
  docker inspect "${C}" >/dev/null 2>&1 || continue
  docker exec "${C}" sh -c 'command -v iptables-restore >/dev/null || apk add --no-cache iptables >/dev/null'
  docker cp "${f}" "${C}:/etc/iptables.rules"
  docker exec "${C}" sh -c 'iptables-restore < /etc/iptables.rules' && echo "  ${n}: política aplicada"
  if [ -f "${SOT_FW}/sysctl-${n}.conf" ]; then
    docker cp "${SOT_FW}/sysctl-${n}.conf" "${C}:/etc/sysctl-ne.conf"
    docker exec "${C}" sysctl -q -p /etc/sysctl-ne.conf || echo "  AVISO: sysctl de ${n} con errores"
  fi
done

# Registro centralizado (Msg 19 R4): hostname del nodo + syslogd -R al syslog del lab.
# Sin hostname fijo, en el collector solo se ve la IP. Se reaplica al final del deploy
# porque reinicios de contenedores (p. ej. RADIUS) pueden tumbar syslogd.
SYSLOG_REMOTO="${SOT_FRR}/../syslog-remoto"
ne_enable_syslog_forward() {
  local dest="$1" n c
  [ -n "${dest}" ] || return 0
  for n in ${SOT_NODES}; do
    c="${CLAB_PREFIX}-${n}"
    docker inspect "${c}" >/dev/null 2>&1 || continue
    # BusyBox: fijar nombre visible en syslog remoto; luego reenvío UDP.
    if docker exec "${c}" sh -c \
      "printf '%s\n' '${n}' > /etc/hostname; hostname '${n}' 2>/dev/null || true; \
       pkill syslogd 2>/dev/null || true; syslogd -R ${dest} -L"; then
      echo "  ${n}: hostname=${n} syslog → ${dest}"
    else
      echo "  AVISO: ${n} sin reenvío de syslog"
    fi
  done
}
if [ -f "${SYSLOG_REMOTO}" ]; then
  echo "=== SYSLOG REMOTO ==="
  ne_enable_syslog_forward "$(head -1 "${SYSLOG_REMOTO}")"
fi
sleep 3
for n in ${FRR_NODES}; do docker exec "${CLAB_PREFIX}-${n}" vtysh -b; done
sleep 5

echo "=== RADIUS (RAD-01) ==="
HARDEN_RAD="$(dirname "$(readlink -f "${BASH_SOURCE[0]}" 2>/dev/null || echo "$0")")/harden-radius-ec2.sh"
if [ ! -f "${HARDEN_RAD}" ]; then
  HARDEN_RAD="/opt/netenforcer/harden-radius-ec2.sh"
fi
if [ ! -f "${HARDEN_RAD}" ]; then
  HARDEN_RAD="/opt/netenforcer/app/05_Laboratorio/Scripts_Setup/harden-radius-ec2.sh"
fi
if [ ! -f "${HARDEN_RAD}" ]; then
  echo "ERROR: falta harden-radius-ec2.sh" >&2
  exit 1
fi
export CLAB_PREFIX LAB_ROOT
bash "${HARDEN_RAD}"

# Direcciones de datos aplicadas con nsenter (opcional: ${SOT_FRR}/../netns-addr.conf).
NETNS_CONF="${SOT_FRR}/../netns-addr.conf"
if [ -f "${NETNS_CONF}" ]; then
  grep -vE '^\s*(#|$)' "${NETNS_CONF}" | while read -r n ifc cidr gw prefixes; do
    pid="$(docker inspect -f '{{.State.Pid}}' "${CLAB_PREFIX}-${n}" 2>/dev/null)" || continue
    nsenter -t "${pid}" -n ip addr replace "${cidr}" dev "${ifc}" && nsenter -t "${pid}" -n ip link set "${ifc}" up
    for p in ${prefixes}; do nsenter -t "${pid}" -n ip route replace "${p}" via "${gw}"; done
    echo "  ${n} ${ifc} ${cidr}"
  done
fi

echo "=== FW1 BASELINE ==="
if [ -f "${SOT_FW}/fw1.rules" ]; then
  # Política de fw1 desde la SoT de la propuesta (línea base + sysctl); si no existe, el script del módulo AAA.
  F1="${CLAB_PREFIX}-fw1"
  docker exec "${F1}" sh -c 'for i in 1 2 3; do command -v iptables-restore >/dev/null && break; apk add --no-cache iptables >/dev/null 2>&1 || sleep 5; done'
  docker cp "${SOT_FW}/fw1.rules" "${F1}:/etc/iptables.rules"
  if [ -f "${SOT_FW}/sysctl-fw1.conf" ]; then
    docker cp "${SOT_FW}/sysctl-fw1.conf" "${F1}:/etc/sysctl-fw1.conf"
    docker exec "${F1}" sysctl -q -p /etc/sysctl-fw1.conf || echo "  AVISO: sysctl de fw1 con errores"
  fi
  docker exec "${F1}" sh -c 'iptables-restore < /etc/iptables.rules' && echo "  fw1: política de la SoT aplicada"
else
  docker cp "${LAB_ROOT}/aaa/fw1-baseline-rules.sh" "${CLAB_PREFIX}-fw1:/tmp/fw1-baseline-rules.sh"
  docker exec "${CLAB_PREFIX}-fw1" sh /tmp/fw1-baseline-rules.sh
fi

echo "=== AUTH SCRIPT ==="
mkdir -p "${LAB_ROOT}/aaa/auth"
chmod +x "${LAB_ROOT}/aaa/auth/ne-auth-vtysh.sh"

# Reaplicar syslog al cierre (tras reinicios de RADIUS/veth) — Msg 19 R4.
if [ -f "${SYSLOG_REMOTO}" ]; then
  echo "=== SYSLOG REMOTO (reapply) ==="
  ne_enable_syslog_forward "$(head -1 "${SYSLOG_REMOTO}")"
fi

echo "=== CHECKS ==="
RAD="${CLAB_PREFIX}-radius"
docker ps --format '{{.Names}} {{.Status}}' | grep netenforcer-dev
docker exec "${CLAB_PREFIX}-r1" vtysh -c 'show ip ospf neighbor' | head -8
docker exec "${CLAB_PREFIX}-host-aaa" ping -c 2 -W 2 10.2.10.1 || true
# Credenciales solo desde entorno / secretos.env (nunca hardcode en el script versionado).
if [ -z "${NE_RADIUS_SECRET:-}" ] && [ -f /etc/netenforcer/secretos.env ]; then
  NE_RADIUS_SECRET="$(grep -E '^NE_RADIUS_SECRET=' /etc/netenforcer/secretos.env | cut -d= -f2-)"
  export NE_RADIUS_SECRET
fi
if [ -n "${NE_RADIUS_SECRET:-}" ] && [ -n "${NE_USER:-}" ] && [ -n "${NE_PASS:-}" ]; then
  docker exec "${RAD}" radtest "${NE_USER}" "${NE_PASS}" 127.0.0.1 0 "${NE_RADIUS_SECRET}" 2>&1 | tail -3
  NE_USER="${NE_USER}" NE_PASS="${NE_PASS}" NE_RADIUS_SECRET="${NE_RADIUS_SECRET}" \
    "${LAB_ROOT}/aaa/auth/ne-auth-vtysh.sh" r1 --check
else
  echo "AVISO: omite radtest/auth-check — define NE_RADIUS_SECRET, NE_USER y NE_PASS en el entorno"
fi

echo "DEPLOY_MERGED_OK"
