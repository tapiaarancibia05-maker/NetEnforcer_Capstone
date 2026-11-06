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


def extract_line_count(text: str) -> int:
    """Cuenta líneas no vacías (aprox. tamaño útil del extract)."""
    return sum(1 for line in text.splitlines() if line.strip())


def is_extract_incomplete(extract_text: str, sot_text: str, *, min_ratio: float = 0.5) -> bool:
    """True si el extract es vacío o mucho más corto que la SoT.

    Args:
        extract_text: Running-config recién leída.
        sot_text: Baseline SoT del mismo host.
        min_ratio: Umbral líneas extract / líneas SoT (Msg 53 alt. A: ~50 %).

    Returns:
        True → no guardar como último extract (evitar drift falso masivo).
    """
    extract_n = extract_line_count(extract_text)
    sot_n = extract_line_count(sot_text)
    if extract_n == 0:
        return True
    if sot_n <= 0:
        return False
    return (extract_n / sot_n) < min_ratio
