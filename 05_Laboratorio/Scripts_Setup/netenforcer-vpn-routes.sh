#!/bin/bash
# Rutas hacia el sitio Meraki por el túnel IPsec (interfaz XFRM if_id 42).
# Ruta destino: /usr/local/sbin/netenforcer-vpn-routes.sh (netenforcer-vpn-routes.service)
set -eu

DEV="$(ip -o route show default | awk '{print $5}' | head -1)"
ip link show ipsec0 >/dev/null 2>&1 || ip link add ipsec0 type xfrm dev "${DEV}" if_id 42
ip link set ipsec0 up
ip route replace 192.168.128.0/24 dev ipsec0
ip route replace 192.168.100.0/24 dev ipsec0
ip route del 192.168.10.0/24 dev ipsec0 2>/dev/null || true
