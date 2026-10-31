"""Extractor de switches de acceso L2 (bridge Linux en Alpine: acc1–acc3, sw-transito-aaa)."""

from __future__ import annotations

import logging

from nornir.core.task import Task

from netenforcer.extractor.base import ConfigExtractor
from netenforcer.extractor.docker_exec import extract_via_docker

logger = logging.getLogger(__name__)

# Lee /sys/class/net (sin paquetes extra en Alpine) y escribe una línea autoexplicativa por dato,
# para que cada cambio del diff indique el bridge o el puerto afectado. eth0 (gestión de
# containerlab) y lo quedan fuera: no son configuración del switch.
# Público: lo reutiliza la verificación post-rollback L2.
L2_EXTRACT_SCRIPT = r"""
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
"""

# Alias interno (compat tests / imports previos).
_SCRIPT = L2_EXTRACT_SCRIPT


class L2SwitchExtractor(ConfigExtractor):
    """Extrae bridges, puertos miembro y estado de cada puerto del switch L2."""

    def extract(self, nornir_task: Task) -> str:
        """Obtiene la configuración L2 del contenedor switch.

        Args:
            nornir_task: Tarea Nornir del host switch.

        Returns:
            Una línea por dato (``bridge br0 member eth1``, ``interface eth1 admin up``…).

        Raises:
            RuntimeError: Si no se puede extraer.
        """
        host = nornir_task.host
        logger.info("Extrayendo configuración L2 de: %s", host.name)
        container = host.data.get("container")
        if not container:
            raise RuntimeError(f"{host.name}: falta data.container para extraer el switch L2")
        return extract_via_docker(str(container), ["sh", "-c", _SCRIPT])
