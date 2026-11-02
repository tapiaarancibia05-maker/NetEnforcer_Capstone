#!/bin/bash
# Reenvío de syslog de los equipos FRR al syslog central después del arranque (R4, control L1).
#
# Hallazgo del 02-11-2026 en PRD: 0 mensajes de los equipos en el syslog central desde el
# arranque, porque el destino de la SoT llegó con \r (CRLF) y el syslogd de busybox no lo
# interpreta. Este script espera la ruta (OSPF) en cada equipo, reinicia su syslogd con el destino
# limpio y prueba que un mensaje de cada uno llegue. Corre después de netenforcer-lab-boot.
#
# Uso: netenforcer-syslog-reenvio.sh   (lo corre netenforcer-syslog-reenvio.service al arrancar)
set -u
X=clab-netenforcer-dev
NODOS="r1 r2 r3 r4 fwa fwb"
ESPERA=600 # segundos máximos esperando la ruta (OSPF)
LOG=/opt/netenforcer/lab/syslog/logs/messages

SF=$(systemctl show netenforcer-lab-boot -p Environment --value 2>/dev/null |
  tr ' ' '\n' | sed -n 's/^SOT_FRR=//p')
SOT=$(dirname "${SF:-/opt/netenforcer/lab/propuesta_ha/sot-ha.conf}")
# Sin espacios ni \r: si la SoT llegó a la EC2 con fin de línea CRLF (copia desde Windows),
# syslogd recibe "514\r" como puerto y nunca envía (causa del hallazgo del 02-11-2026).
DEST=$(head -1 "$SOT/syslog-remoto" 2>/dev/null | tr -d '\r[:space:]')
DEST=${DEST:-10.2.40.10:514}
IP=${DEST%%:*}
echo "destino syslog: $DEST (SoT $SOT)"

inicio=$(date +%s)
for n in $NODOS; do
  until docker exec "$X-$n" ip route get "$IP" >/dev/null 2>&1; do
    if (($(date +%s) - inicio > ESPERA)); then
      echo "$n: sin ruta a $IP tras ${ESPERA}s; se reinicia igual"
      break
    fi
    sleep 5
  done
done

for n in $NODOS; do
  docker exec "$X-$n" sh -c "pkill syslogd 2>/dev/null; syslogd -R $DEST -L" &&
    echo "$n: syslogd -> $DEST"
done

M=ne-reenvio-$(date +%Y%m%d%H%M%S)
sleep 1
for n in $NODOS; do docker exec "$X-$n" logger -t "$M" "prueba de reenvío R4"; done
sleep 3
L=$(grep -c "$M" "$LOG" 2>/dev/null || true)
echo "prueba activa: ${L:-0} de $(echo $NODOS | wc -w) equipos llegaron al syslog central"
