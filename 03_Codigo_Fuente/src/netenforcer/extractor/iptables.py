"""Extractor de reglas iptables (firewall Linux / fw1)."""

from __future__ import annotations

import logging

from nornir.core.task import Task

from netenforcer.extractor.base import ConfigExtractor
from netenforcer.extractor.docker_exec import extract_via_docker

logger = logging.getLogger(__name__)


class IptablesExtractor(ConfigExtractor):
    """Extrae tabla filter vía ``iptables-save -t filter``."""

    def extract(self, nornir_task: Task) -> str:
        """Obtiene reglas iptables del contenedor firewall.

        Args:
            nornir_task: Tarea Nornir del host firewall.

        Returns:
            Salida de iptables-save (solo filter).

        Raises:
            RuntimeError: Si no se puede extraer.
        """
        host = nornir_task.host
        logger.info("Extrayendo iptables filter de: %s", host.name)
        container = host.data.get("container")
        if not container:
            raise RuntimeError(
                f"{host.name}: falta data.container para extraer iptables (lab Docker)"
            )
        return extract_via_docker(
            str(container),
            ["iptables-save", "-t", "filter"],
        )
