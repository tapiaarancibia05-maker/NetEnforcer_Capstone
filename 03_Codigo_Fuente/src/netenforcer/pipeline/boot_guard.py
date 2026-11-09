"""Candado de arranque del lab: no correr pipeline mientras redeploy/boot.

Misma idea que ``netenforcer-pipeline-ec2.sh`` (SKIP si existe el lock).
Msg 53 (Giovanni): el botón Actualizar del NOC debe respetarlo.
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULT_BOOT_LOCK = Path("/var/run/netenforcer-lab-boot.lock")
DEFAULT_BOOT_READY = Path("/var/lib/netenforcer/lab-boot.ready")
BOOT_BLOCK_MSG = "El lab está arrancando; espera unos minutos"


def _boot_lock_path() -> Path:
    return Path(os.environ.get("NETENFORCER_BOOT_LOCK", str(DEFAULT_BOOT_LOCK)))


def _boot_ready_path() -> Path:
    return Path(os.environ.get("NETENFORCER_BOOT_READY", str(DEFAULT_BOOT_READY)))


def _ec2_boot_epoch() -> float | None:
    """Epoch del último arranque del SO (vía ``/proc/uptime``), o None fuera de Linux."""
    try:
        uptime = float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0])
    except (OSError, ValueError, IndexError):
        return None
    return time.time() - uptime


def lab_boot_block_reason() -> str | None:
    """Motivo para bloquear el pipeline, o ``None`` si puede correr.

    Returns:
        Mensaje legible para el NOC (HTTP 409), o None.
    """
    lock = _boot_lock_path()
    if lock.is_file():
        logger.info("Pipeline bloqueado: candado de boot presente (%s)", lock)
        return BOOT_BLOCK_MSG

    ready = _boot_ready_path()
    if not ready.is_file():
        return None

    boot_epoch = _ec2_boot_epoch()
    if boot_epoch is None:
        return None

    try:
        ready_mtime = ready.stat().st_mtime
    except OSError:
        return None

    # Un .ready anterior al boot de esta EC2 es de un ciclo viejo (disco persistente).
    if ready_mtime < boot_epoch:
        logger.info(
            "Pipeline bloqueado: lab-boot.ready (%.0f) anterior al boot del SO (%.0f)",
            ready_mtime,
            boot_epoch,
        )
        return BOOT_BLOCK_MSG
    return None


def is_lab_ready() -> bool:
    """True si el lab puede recibir Actualizar / pipeline (Msg 53 alt. B / Msg 54 Isi).

    Misma señal que ``lab_boot_block_reason``: listo cuando no hay motivo de bloqueo.

    Returns:
        ``True`` → el NOC puede habilitar Actualizar; ``False`` → mostrar «Lab arrancando».
    """
    return lab_boot_block_reason() is None
