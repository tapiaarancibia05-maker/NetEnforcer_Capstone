#!/bin/bash
# Firewall de host de la EC2 (auditoría EC2-09): entrada en DROP y solo lo necesario permitido.
# Toca solo INPUT; FORWARD y nat quedan para Docker y Containerlab (el lab no pasa por aquí).
# Idempotente. Instalar en /usr/local/sbin/ y usar con netenforcer-host-fw.service.
# Uso: netenforcer-host-fw.sh [aplicar|quitar]   (quitar = volver a INPUT ACCEPT)
set -eu
CH=NE-HOST-IN

quitar() {
  iptables -P INPUT ACCEPT
  while iptables -C INPUT -j "$CH" 2>/dev/null; do iptables -D INPUT -j "$CH"; done
  iptables -F "$CH" 2>/dev/null || true
  iptables -X "$CH" 2>/dev/null || true
  echo "firewall de host quitado (INPUT ACCEPT)"
}

aplicar() {
  iptables -N "$CH" 2>/dev/null || iptables -F "$CH"
  iptables -A "$CH" -i lo -j ACCEPT
  # Respuestas a lo que inicia la EC2: SSM, API de Meraki, apt
  iptables -A "$CH" -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
  # Túnel IPsec (la regla NFQUEUE de ike-nfq-proxy va antes, al inicio de INPUT)
  iptables -A "$CH" -p udp -m multiport --dports 500,4500 -j ACCEPT
  iptables -A "$CH" -p esp -j ACCEPT
  iptables -A "$CH" -i ipsec0 -j ACCEPT
  # Dashboard (nginx)
  # HTTP: solo validación HTTP-01 de Let's Encrypt y redirección a HTTPS (DSH-06)
  iptables -A "$CH" -p tcp --dport 80 -j ACCEPT
  iptables -A "$CH" -p tcp --dport 443 -j ACCEPT
  # Contenedores del lab hacia el host
  iptables -A "$CH" -i docker0 -j ACCEPT
  iptables -A "$CH" -i br-+ -j ACCEPT
  iptables -A "$CH" -i virbr0 -j ACCEPT
  iptables -A "$CH" -p icmp -j ACCEPT
  iptables -A "$CH" -p udp --dport 68 -j ACCEPT
  iptables -C INPUT -j "$CH" 2>/dev/null || iptables -A INPUT -j "$CH"
  iptables -P INPUT DROP
  echo "firewall de host aplicado (INPUT DROP)"
}

case "${1:-aplicar}" in
  aplicar) aplicar ;;
  quitar) quitar ;;
  *) echo "uso: $0 [aplicar|quitar]" >&2; exit 2 ;;
esac
