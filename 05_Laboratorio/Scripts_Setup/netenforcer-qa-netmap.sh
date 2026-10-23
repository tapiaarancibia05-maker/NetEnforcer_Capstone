#!/bin/bash
# Solo en netenforcer-sandbox (QA). Traduce la red de Containerlab 172.20.20.0/24 a
# 172.21.20.0/24 al salir por el túnel hacia el MX, para que QA y PRD convivan con el mismo
# Meraki sin chocar. Idempotente: deja las reglas al inicio de la tabla nat.
# Instalar en /usr/local/sbin/ y llamarlo desde netenforcer-vpn-routes.sh y
# netenforcer-qa-netmap.service. Ver 05_Laboratorio/Convivencia_QA_PRD.md.
set -eu
regla() {  # regla <cadena> <args...>: borra duplicados y la inserta primera
  local ch=$1; shift
  while iptables -t nat -C "$ch" "$@" 2>/dev/null; do iptables -t nat -D "$ch" "$@"; done
  iptables -t nat -I "$ch" 1 "$@"
}
regla POSTROUTING -o ipsec0 -s 10.10.1.214/32 -j SNAT --to-source 172.21.20.254
regla POSTROUTING -o ipsec0 -s 172.20.20.0/24 -j NETMAP --to 172.21.20.0/24
regla PREROUTING -i ipsec0 -d 172.21.20.0/24 -j NETMAP --to 172.20.20.0/24
echo "netmap QA aplicado"
