"""Extractor para Nokia SR Linux (docker exec o Netmiko)."""

from __future__ import annotations

import logging

from nornir.core.task import Task
from nornir_netmiko.tasks import netmiko_send_command

from netenforcer.extractor.base import ConfigExtractor
from netenforcer.extractor.docker_exec import extract_via_docker

logger = logging.getLogger(__name__)


class SrlinuxExtractor(ConfigExtractor):
    """Extrae configuración de Nokia SR Linux."""

    def extract(self, nornir_task: Task) -> str:
        """Obtiene config por Docker (`sr_cli`) o por SSH.

        Args:
            nornir_task: Tarea Nornir del host SR Linux.

        Returns:
            Texto de configuración.

        Raises:
            RuntimeError: Si no se puede extraer la configuración.
        """
        host = nornir_task.host
        logger.info("Extrayendo running-config de SR Linux: %s", host.name)
        container = host.data.get("container")
        if container:
            dump_cmd = (
                "cat /etc/opt/srlinux/config/json/config.json 2>/dev/null "
                "|| sr_cli -- info"
            )
            return extract_via_docker(str(container), ["bash", "-lc", dump_cmd])

        result = nornir_task.run(
            task=netmiko_send_command,
            command_string="info",
            name="srlinux-info",
        )
        inner = result[0]
        if inner.failed or inner.result is None:
            raise RuntimeError(f"Fallo al extraer config de {host.name}: {inner}")
        return str(inner.result)
