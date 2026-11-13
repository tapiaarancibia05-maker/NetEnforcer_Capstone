#!/bin/bash
# Acceso autenticado a los equipos del lab (CLI web y consola de la EC2).
# Flujo: usuario/clave → FreeRADIUS → syslog (quién, desde dónde, cuándo) → consola del equipo.
# Durante la sesión compara la configuración cada NE_INTERVALO segundos (10 por omisión) y deja
# una línea device-config por cada línea agregada o quitada, con el usuario que la cambió, sin
# esperar a que cierre la consola. Al cerrar registra lo que quede pendiente.
#
# Uso en la EC2 (también como `ne-acceso`):
#   sudo ne-acceso r1                         # consola del equipo (vtysh o sh según el equipo)
#   sudo ne-acceso r1 --check                 # solo valida usuario y clave
#   sudo ne-acceso r1 --exec "conf t" "..."   # comandos vtysh sin consola (solo equipos FRR)
#   sudo ne-acceso fw1 --sh "iptables -L"     # un comando sh sin consola (cualquier equipo);
#                                             # stdin pasa al equipo (p. ej. iptables-restore)
# Sin TTY: exportar NE_USER y NE_PASS.
#
# Origen: el ID de la sesión SSM sale del proceso ssm-session-worker (consola: proceso padre;
# CLI web: dueño de la conexión a nginx, cuyo puerto llega en TTYD_USER). La IP de esa sesión
# la entrega CloudTrail (ne-origen-ssm.py); si aún no aparece, se registra más tarde con una
# línea `origin` que trae el mismo session=.

set -euo pipefail

CLAB_PREFIX="clab-netenforcer-dev"
RAD="${CLAB_PREFIX}-radius"
SYS="${CLAB_PREFIX}-syslog"
SELF="$(readlink -f "$0")"
ORIGEN_SSM="$(dirname "$SELF")/ne-origen-ssm.py"
# Copia en el host EC2 (sobrevive recreate del contenedor; ver install-syslog-persist-ec2.sh).
HOST_SYSLOG_LOG="${NE_SYSLOG_HOST_LOG:-/opt/netenforcer/lab/syslog/logs/messages}"
MAX_LINEAS=30

# Equipo → shell interactiva y forma de leer su configuración (la misma del extractor).
node_shell() {
  case "$1" in
    r1 | r2 | r3 | r4 | isp1 | isp2) echo vtysh ;;
    fwa | fwb) echo bash ;;
    fw1 | acc1 | acc2 | acc3 | sw-transito-aaa | host1 | host2 | host3 | host-aaa | radius | syslog) echo sh ;;
    *) return 1 ;;
  esac
}

node_kind() {
  case "$1" in
    r1 | r2 | r3 | r4 | isp1 | isp2) echo frr ;;
    fwa | fwb) echo fw-frr ;;
    fw1) echo iptables ;;
    acc1 | acc2 | acc3 | sw-transito-aaa) echo l2 ;;
    *) echo ninguno ;;
  esac
}

ts_iso() { date -u +%Y-%m-%dT%H:%M:%SZ; }

log_syslog() {
  local tag="$1"
  local msg="$2"
  local line
  local dir_host dir_bind
  line="$(date '+%b %e %H:%M:%S') ${NODE} ${tag}: ${msg}"
  # Host (persistente) + contenedor (atribución vía docker exec). Si el /var/log del contenedor
  # es un bind de la misma carpeta del host, basta una escritura (si no, la línea sale doble).
  dir_host="$(dirname "${HOST_SYSLOG_LOG}")"
  mkdir -p "${dir_host}"
  printf '%s\n' "${line}" >> "${HOST_SYSLOG_LOG}" || true
  if docker ps --format '{{.Names}}' | grep -qx "$SYS"; then
    dir_bind="$(docker inspect -f \
      '{{range .Mounts}}{{if eq .Destination "/var/log"}}{{.Source}}{{end}}{{end}}' "$SYS")"
    if [[ "$(readlink -f "${dir_bind:-/nonexistent}")" != "$(readlink -f "${dir_host}")" ]]; then
      printf '%s\n' "$line" | docker exec -i "$SYS" sh -c 'cat >> /var/log/messages' || true
    fi
  fi
}

# IP de una sesión SSM según CloudTrail (vacío si todavía no aparece).
ip_de_sesion() {
  [[ -n "$1" && -x "$ORIGEN_SSM" ]] || return 0
  timeout 20 "$ORIGEN_SSM" "$1" 2>/dev/null || true
}

# Modo interno: espera a que CloudTrail publique la sesión (tarda minutos) y deja la IP.
if [[ "${1:-}" == "--origen-tardio" ]]; then
  NODE="$2" NS="$3" SID="$4" USERNAME="$5"
  for _ in $(seq 1 15); do
    sleep 60
    IP="$(ip_de_sesion "$SID")"
    if [[ -n "$IP" ]]; then
      log_syslog "device-auth" "origin user=${USERNAME} host=${NODE} at=$(ts_iso) session=${NS} ssm=${SID} from=${IP} source=ne-acceso"
      exit 0
    fi
  done
  log_syslog "device-auth" "origin user=${USERNAME} host=${NODE} at=$(ts_iso) session=${NS} ssm=${SID} origen=no-encontrado source=ne-acceso"
  exit 0
fi

NODE="${1:-}"
shift || true
MODE="shell"
if [[ "${1:-}" == "--check" ]]; then
  MODE="check"
  shift || true
elif [[ "${1:-}" == "--exec" ]]; then
  MODE="exec"
  shift || true
elif [[ "${1:-}" == "--sh" ]]; then
  MODE="sh"
  shift || true
fi

if [[ -z "$NODE" ]] || ! SHELL_NODO="$(node_shell "$NODE")"; then
  echo "Uso: $0 <equipo> [--check | --exec cmd... | --sh 'comando']" >&2
  echo "Equipos: r1 r2 r3 r4 isp1 isp2 fwa fwb fw1 acc1 acc2 acc3 sw-transito-aaa" >&2
  echo "         host1 host2 host3 host-aaa radius syslog" >&2
  exit 2
fi
KIND="$(node_kind "$NODE")"
CTR="${CLAB_PREFIX}-${NODE}"
CANAL="${NE_CANAL:-consola}"

if ! docker ps --format '{{.Names}}' | grep -qx "$CTR"; then
  echo "Contenedor no encontrado: $CTR" >&2
  exit 1
fi

# ID de la sesión SSM que abrió este acceso. No se le pregunta al usuario: se lee del sistema.
# Sesión interactiva o CLI web: ssm-session-worker <session-id>. Run Command (consola R4,
# Msg 54 de Gio): ssm-document-worker <command-id>, que se devuelve como «cmd:<command-id>».
ssm_session_id() {
  local pid="" port args
  if [[ "$CANAL" == "cli-web" ]]; then
    # nginx pone en X-NE-Puerto el puerto de origen de la conexión del túnel; ttyd lo deja
    # en TTYD_USER. El dueño de esa conexión hacia nginx es el ssm-session-worker del túnel.
    port="${TTYD_USER:-}"
    [[ "$port" =~ ^[0-9]{1,5}$ ]] || return 1
    pid="$(ss -tnpH "( sport = :${port} and dport = :7680 )" 2>/dev/null \
      | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)"
  else
    pid=$$
    while [[ -n "$pid" && "$pid" -gt 1 ]]; do
      grep -qaE 'ssm-(session|document)-worker' "/proc/${pid}/cmdline" 2>/dev/null && break
      pid="$(awk '{print $4}' "/proc/${pid}/stat" 2>/dev/null || true)"
    done
  fi
  [[ -n "$pid" && -r "/proc/${pid}/cmdline" ]] || return 1
  mapfile -d '' args < "/proc/${pid}/cmdline"
  case "${args[0]:-}" in
    *ssm-session-worker)
      [[ "${args[1]:-}" =~ ^[A-Za-z0-9._@+=,-]{1,96}$ ]] || return 1
      printf '%s' "${args[1]}"
      ;;
    *ssm-document-worker)
      [[ "${args[1]:-}" =~ ^[A-Za-z0-9-]{1,64}$ ]] || return 1
      printf 'cmd:%s' "${args[1]}"
      ;;
    *) return 1 ;;
  esac
}

prompt_creds() {
  if [[ -n "${NE_USER:-}" && -n "${NE_PASS:-}" ]]; then
    USERNAME="$NE_USER"
    PASSWORD="$NE_PASS"
    return
  fi
  if [[ ! -t 0 ]]; then
    echo "Sin TTY: exporta NE_USER y NE_PASS" >&2
    exit 2
  fi
  read -r -p "Usuario RADIUS: " USERNAME
  read -r -s -p "Password: " PASSWORD
  echo
}

# Escapa comillas y barras para un atributo de radclient.
esc() {
  local s="${1//\\/\\\\}"
  printf '%s' "${s//\"/\\\"}"
}

# La clave va por stdin y el secreto por archivo temporal: no quedan en la lista de procesos.
radius_auth() {
  local out
  out="$(printf 'User-Name = "%s"\nUser-Password = "%s"\n' "$(esc "$USERNAME")" "$(esc "$PASSWORD")" \
    | docker exec -i "$RAD" sh -c '
      umask 077; f=$(mktemp)
      awk "/^client localhost \\{/,/^\\}/" /etc/raddb/clients.conf \
        | sed -nE "s/^[[:space:]]*secret[[:space:]]*=[[:space:]]*\"?([^\"]*)\"?[[:space:]]*$/\\1/p" \
        | head -1 > "$f"
      radclient -x -S "$f" 127.0.0.1:1812 auth; rc=$?; rm -f "$f"; exit $rc' 2>&1 || true)"
  grep -q "Received Access-Accept" <<< "$out"
}

# Configuración actual normalizada (una línea por dato, sin encabezados ni contadores).
snapshot() {
  {
    case "$KIND" in
      frr) docker exec "$CTR" vtysh -c 'show running-config' ;;
      iptables) docker exec "$CTR" iptables-save -t filter ;;
      fw-frr)
        docker exec "$CTR" iptables-save -t filter
        docker exec "$CTR" vtysh -c 'show running-config'
        ;;
      # Mismo script que netenforcer.extractor.l2switch.L2_EXTRACT_SCRIPT.
      l2) docker exec -i "$CTR" sh -s << 'EOS'
echo "hostname $(hostname)"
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
done
EOS
        ;;
      *) : ;;
    esac
  } 2>/dev/null | con_bloque \
    | sed -E 's/[[:space:]]+\[[0-9]+:[0-9]+\]$//; s/^[[:space:]]+//; s/[[:space:]]+$//' \
    | grep -vE '^($|!|#|Building configuration|Current configuration)' | LC_ALL=C sort -u || true
}

# Msg 52 de Gio (alt. A): antepone a cada línea con sangría su bloque y un tabulador
# («interface eth5<TAB>ip ospf passive»). Sin esto, quitar una línea repetida en varias
# interfaces no se veía como cambio (sort -u la dejaba igual). Un segundo nivel de sangría
# (address-family) lleva los dos encabezados: «router bgp 65001 / address-family ipv4 unicast».
con_bloque() {
  awk '{
    sub(/\r$/, "")
    match($0, /^[ \t]*/); d = RLENGTH; s = substr($0, d + 1)
    if (s == "" || s ~ /^!/) next
    if (d == 0) { top = s; sub1 = ""; print; next }
    if (d == 1 || sub1 == "") { sub1 = s; print top "\t" s; next }
    print top " / " sub1 "\t" s
  }'
}

campos_origen() {
  local c="session=${NS} canal=${CANAL}"
  if [[ -n "$SID" ]]; then
    c+=" ssm=${SID}"
    # El ID de sesión trae el usuario IAM («giovanni-0abc…»); el de Run Command no.
    [[ "$SID" == cmd:* ]] || c+=" iam=${SID%-*}"
    if [[ -n "$IP" ]]; then c+=" from=${IP}"; else c+=" origen=pendiente"; fi
  else
    c+=" origen=sin-sesion-ssm"
  fi
  printf '%s' "$c"
}

# Registra cada línea agregada o quitada durante la sesión.
registrar_cambios() {
  local antes="$1" despues="$2" ts n=0 total op linea bloque
  ts="$(ts_iso)"
  total="$( { LC_ALL=C comm -13 "$antes" "$despues"; LC_ALL=C comm -23 "$antes" "$despues"; } | wc -l)"
  CAMBIOS="$total"
  ((total > 0)) || return 0
  [[ -z "$IP" && -n "$SID" && "$SID" != cmd:* ]] && IP="$(ip_de_sesion "$SID")"
  while IFS='|' read -r op linea; do
    n=$((n + 1))
    if ((n > MAX_LINEAS)); then
      log_syslog "device-config" "config change by=${USERNAME} host=${NODE} at=${ts} $(campos_origen) op=truncado line=\"$((total - MAX_LINEAS)) lineas mas\" source=ne-acceso"
      break
    fi
    bloque=""
    if [[ "$linea" == *$'\t'* ]]; then
      bloque="${linea%%$'\t'*}"
      linea="${linea#*$'\t'}"
      bloque="$(printf '%s' "$bloque" | tr -d '"[:cntrl:]' | cut -c1-120)"
    fi
    linea="$(printf '%s' "$linea" | tr -d '"[:cntrl:]' | cut -c1-200)"
    log_syslog "device-config" "config change by=${USERNAME} host=${NODE} at=${ts} $(campos_origen) op=${op} line=\"${linea}\"${bloque:+ bloque=\"${bloque}\"} source=ne-acceso"
  done < <(LC_ALL=C comm -13 "$antes" "$despues" | sed 's/^/added|/'
    LC_ALL=C comm -23 "$antes" "$despues" | sed 's/^/removed|/')
}

NS="$(date -u +%H%M%S)-$(od -An -N3 -tx1 /dev/urandom | tr -d ' \n')"
SID="$(ssm_session_id || true)"
# Run Command (cmd:<id>): CloudTrail publica SendCommand recién a los 1–2 min, así que buscarlo
# aquí siempre vuelve vacío y suma ~1,5 s por consulta al cambio. La IP la deja --origen-tardio.
IP=""
[[ "$SID" == cmd:* ]] || IP="$(ip_de_sesion "$SID")"

INTENTOS=1
[[ "$MODE" == "shell" && -z "${NE_USER:-}" ]] && INTENTOS=3
for intento in $(seq 1 "$INTENTOS"); do
  prompt_creds
  if [[ ! "$USERNAME" =~ ^[A-Za-z0-9._-]{1,32}$ ]]; then
    echo "Usuario no válido" >&2
    USERNAME="invalido"
  elif radius_auth; then
    log_syslog "device-auth" "login success user=${USERNAME} host=${NODE} at=$(ts_iso) $(campos_origen) source=ne-acceso"
    echo "Access-Accept — usuario=${USERNAME} equipo=${NODE} sesión=${NS}"
    break
  fi
  log_syslog "device-auth" "login failure user=${USERNAME} host=${NODE} at=$(ts_iso) $(campos_origen) source=ne-acceso"
  echo "Access-Reject — acceso denegado" >&2
  ((intento == INTENTOS)) && exit 1
done
unset PASSWORD NE_PASS

if [[ -n "$SID" && -z "$IP" ]]; then
  setsid nohup "$SELF" --origen-tardio "$NODE" "$NS" "$SID" "$USERNAME" > /dev/null 2>&1 < /dev/null &
fi

if [[ "$MODE" == "check" ]]; then
  echo "AUTH_OK"
  exit 0
fi

TMP="$(mktemp -d)"
VIGIA=""
trap '[[ -n "$VIGIA" ]] && kill "$VIGIA" 2>/dev/null; rm -rf "$TMP"' EXIT
snapshot > "$TMP/ultimo"
CAMBIOS=0
CERRADA=0
INTERVALO="${NE_INTERVALO:-10}"

# Compara la configuración actual con la última registrada y deja en syslog lo nuevo. La usan el
# vigilante (durante la sesión) y el cierre, bajo candado para no registrar dos veces lo mismo.
registrar_pendiente() {
  [[ "$KIND" != "ninguno" ]] || return 0
  (
    flock 9
    snapshot > "$TMP/ahora"
    # Una lectura fallida llega vacía: no es que se borró toda la configuración.
    [[ -s "$TMP/ahora" || ! -s "$TMP/ultimo" ]] || exit 0
    registrar_cambios "$TMP/ultimo" "$TMP/ahora"
    if ((CAMBIOS > 0)); then
      mv "$TMP/ahora" "$TMP/ultimo"
      echo "$CAMBIOS" >> "$TMP/conteo"
    fi
  ) 9> "$TMP/candado"
}

# Durante la consola interactiva: registra los cambios a medida que ocurren, sin esperar el exit.
vigilar() {
  set +e
  while sleep "$INTERVALO"; do
    kill -0 "$PRINCIPAL" 2>/dev/null || exit 0
    registrar_pendiente
  done
}

cerrar_sesion() {
  ((CERRADA)) && return 0
  CERRADA=1
  if [[ -n "$VIGIA" ]]; then
    kill "$VIGIA" 2>/dev/null || true
    wait "$VIGIA" 2>/dev/null || true
    VIGIA=""
  fi
  registrar_pendiente
  CAMBIOS="$(awk '{s += $1} END {print s + 0}' "$TMP/conteo" 2>/dev/null || echo 0)"
  log_syslog "device-auth" "logout user=${USERNAME} host=${NODE} at=$(ts_iso) $(campos_origen) changes=${CAMBIOS} source=ne-acceso"
}

if [[ "$MODE" == "exec" ]]; then
  if [[ "$#" -lt 1 || "$SHELL_NODO" != "vtysh" ]]; then
    echo "--exec requiere comandos vtysh y un equipo FRR (r1-r4, isp1, isp2)" >&2
    exit 2
  fi
  ARGS=()
  for c in "$@"; do
    ARGS+=(-c "$c")
  done
  docker exec "$CTR" vtysh "${ARGS[@]}"
  cerrar_sesion
  echo "Cambios registrados en syslog: ${CAMBIOS} línea(s)."
  exit 0
fi

# Un comando sh sin consola, en cualquier equipo (iptables y L2 no tienen vtysh). El stdin de
# ne-acceso pasa al equipo; las credenciales llegan por NE_USER/NE_PASS, no por stdin.
if [[ "$MODE" == "sh" ]]; then
  if [[ "$#" -ne 1 || -z "$1" ]]; then
    echo "--sh requiere un solo comando entre comillas" >&2
    exit 2
  fi
  set +e
  docker exec -i "$CTR" sh -c "$1"
  RC=$?
  set -e
  cerrar_sesion
  echo "Cambios registrados en syslog: ${CAMBIOS} línea(s)."
  exit "$RC"
fi

# Si se cierra la pestaña de la CLI web llega SIGHUP: igual se registran los cambios.
trap 'cerrar_sesion; exit 0' HUP TERM
echo "Abriendo ${SHELL_NODO} en ${NODE}. Salir con 'exit'."
echo "(Cada línea de configuración que cambies queda en syslog con tu usuario en ~${INTERVALO} s.)"
PRINCIPAL=$$
vigilar < /dev/null &
VIGIA=$!
set +e
docker exec -it "$CTR" "$SHELL_NODO"
RC=$?
set -e
cerrar_sesion
exit "$RC"
