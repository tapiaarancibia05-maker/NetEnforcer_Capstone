"""Lectura de syslog del contenedor Containerlab en la EC2."""

from __future__ import annotations

import logging

from netenforcer.config.settings import Settings, get_settings
from netenforcer.extractor.docker_exec import extract_via_docker

logger = logging.getLogger(__name__)

_SYSLOG_GREP = (
    "grep -E 'device-auth|device-config|fw1-auth|fw1-config' /var/log/messages | tail -80 || true"
)


def fetch_lab_syslog(settings: Settings | None = None) -> str:
    """Trae lineas de atribucion desde el contenedor syslog del lab.

    Args:
        settings: Ajustes (container name).

    Returns:
        Texto syslog (puede ser vacio si no hay eventos AAA).

    Raises:
        RuntimeError: Si docker exec falla.
    """
    settings = settings or get_settings()
    container = settings.syslog_container
    logger.info("Leyendo syslog de %s", container)
    return extract_via_docker(
        container,
        ["sh", "-c", _SYSLOG_GREP],
        timeout=30,
    )
