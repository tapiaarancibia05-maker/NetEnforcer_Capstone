"""Extractor para FRRouting (docker exec o Netmiko)."""

from __future__ import annotations

import logging

from nornir.core.task import Task
from nornir_netmiko.tasks import netmiko_send_command

from netenforcer.extractor.base import ConfigExtractor
from netenforcer.extractor.docker_exec import extract_via_docker

logger = logging.getLogger(__name__)


class FrrExtractor(ConfigExtractor):
    """Extrae configuración de FRRouting (`vtysh`)."""

    def extract(self, nornir_task: Task) -> str:
        """Obtiene running-config por Docker o por SSH.

        Args:
            nornir_task: Tarea Nornir del host FRR.

        Returns:
            Texto de configuración.

        Raises:
            RuntimeError: Si no se puede extraer la configuración.
        """
        host = nornir_task.host
        logger.info("Extrayendo running-config de FRR: %s", host.name)
        container = host.data.get("container")
        if container:
            return extract_via_docker(
                str(container),
                ["vtysh", "-c", "show running-config"],
            )

        result = nornir_task.run(
            task=netmiko_send_command,
            command_string="show running-config",
            name="frr-show-run",
        )
        inner = result[0]
        if inner.failed or inner.result is None:
            raise RuntimeError(f"Fallo al extraer config de {host.name}: {inner}")
        return str(inner.result)
