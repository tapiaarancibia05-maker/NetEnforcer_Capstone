"""Lectura de syslog del contenedor Containerlab en la EC2."""

from __future__ import annotations

import gzip
import logging
import os
import re
from pathlib import Path

from netenforcer.config.settings import Settings, get_settings
from netenforcer.extractor.docker_exec import extract_via_docker

logger = logging.getLogger(__name__)

_SYSLOG_PATTERN = re.compile(r"device-auth|device-config|fw1-auth|fw1-config")
_SYSLOG_GREP = (
    "grep -E 'device-auth|device-config|fw1-auth|fw1-config' /var/log/messages | tail -80 || true"
)
# Persistencia en host EC2 (auditoría R4); ver install-syslog-persist-ec2.sh.
_DEFAULT_HOST_LOG = Path("/opt/netenforcer/lab/syslog/logs/messages")
# Rotación diaria: messages-AAAAMMDD o messages-AAAAMMDD.gz (no messages-kv.log).
_ROTATED = re.compile(r"-\d{8}(\.gz)?")


def _host_syslog_path() -> Path:
    """Ruta del log persistente en el host (override con NE_SYSLOG_HOST_LOG)."""
    raw = os.environ.get("NE_SYSLOG_HOST_LOG", "").strip()
    return Path(raw) if raw else _DEFAULT_HOST_LOG


def _read_text(path: Path) -> str:
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    return path.read_text(encoding="utf-8", errors="replace")


def _read_host_syslog(path: Path, *, max_lines: int = 600) -> str | None:
    """Lee líneas de atribución desde el archivo del host y su última rotación.

    El syslog rota cada día a medianoche UTC (``messages-AAAAMMDD[.gz]``): sin la rotación, un
    cambio de la tarde quedaba sin atribuir apenas cambiaba el día.

    Returns:
        Texto filtrado, cadena vacía si el archivo existe sin matches, o None si no hay archivo.
    """
    if not path.is_file():
        return None
    rotated = sorted(
        p
        for p in path.parent.glob(path.name + "-*")
        if _ROTATED.fullmatch(p.name[len(path.name) :])
    )
    text = ""
    for part in [*rotated[-1:], path]:
        try:
            text += _read_text(part) + "\n"
        except OSError as exc:
            logger.warning("No se pudo leer syslog host %s: %s", part, exc)
    matches = [ln for ln in text.splitlines() if _SYSLOG_PATTERN.search(ln)]
    if not matches:
        return ""
    return "\n".join(matches[-max_lines:]) + "\n"


def fetch_lab_syslog(settings: Settings | None = None) -> str:
    """Trae lineas de atribucion desde el host persistente o el contenedor syslog.

    Prefiere ``/opt/netenforcer/lab/syslog/logs/messages`` (volumen host) para
    no perder historial al recrear Containerlab. Si no existe, usa docker exec.

    Args:
        settings: Ajustes (container name).

    Returns:
        Texto syslog (puede ser vacio si no hay eventos AAA).

    Raises:
        RuntimeError: Si docker exec falla (solo cuando no hay log en host).
    """
    settings = settings or get_settings()
    host_path = _host_syslog_path()
    host_text = _read_host_syslog(host_path)
    if host_text is not None:
        logger.info("Leyendo syslog persistente del host: %s", host_path)
        return host_text

    container = settings.syslog_container
    logger.info("Leyendo syslog de %s", container)
    return extract_via_docker(
        container,
        ["sh", "-c", _SYSLOG_GREP],
        timeout=30,
    )
