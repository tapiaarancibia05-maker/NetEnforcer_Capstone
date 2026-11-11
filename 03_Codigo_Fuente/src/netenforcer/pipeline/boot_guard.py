"""Candado de arranque del lab: no correr pipeline mientras redeploy/boot.

Misma idea que ``netenforcer-pipeline-ec2.sh`` (SKIP si existe el lock).
Msg 53 (Giovanni): el botón Actualizar del NOC debe respetarlo.
Msg 57 (Constanza): sin ``lab-boot.ready`` tras un boot fallido no debe verse «listo».
"""

from __future__ import annotations

import logging
import os
import subprocess
import time
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULT_BOOT_LOCK = Path("/var/run/netenforcer-lab-boot.lock")
DEFAULT_BOOT_READY = Path("/var/lib/netenforcer/lab-boot.ready")
DEFAULT_BOOT_GRACE_SEC = 30 * 60
DEFAULT_BOOT_UNIT = "netenforcer-lab-boot.service"

BOOT_BLOCK_MSG = "El lab está arrancando; espera unos minutos"
BOOT_FAIL_MSG = (
    "El arranque del lab falló; revisa /var/log/netenforcer/lab-boot.log"
)


def _boot_lock_path() -> Path:
    return Path(os.environ.get("NETENFORCER_BOOT_LOCK", str(DEFAULT_BOOT_LOCK)))


def _boot_ready_path() -> Path:
    return Path(os.environ.get("NETENFORCER_BOOT_READY", str(DEFAULT_BOOT_READY)))


def _boot_grace_sec() -> float:
    raw = os.environ.get("NETENFORCER_BOOT_GRACE_SEC", str(DEFAULT_BOOT_GRACE_SEC))
    try:
        return max(0.0, float(raw))
    except ValueError:
        return float(DEFAULT_BOOT_GRACE_SEC)


def _boot_unit_name() -> str:
    return os.environ.get("NETENFORCER_BOOT_UNIT", DEFAULT_BOOT_UNIT)


def _ec2_boot_epoch() -> float | None:
    """Epoch del último arranque del SO (vía ``/proc/uptime``), o None fuera de Linux."""
    try:
        uptime = float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0])
    except (OSError, ValueError, IndexError):
        return None
    return time.time() - uptime


def _systemd_lab_boot_failed() -> bool:
    """True si ``systemctl is-failed`` reporta el unit de lab-boot como ``failed``."""
    unit = _boot_unit_name()
    try:
        completed = subprocess.run(
            ["systemctl", "is-failed", unit],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return completed.stdout.strip() == "failed"


def lab_boot_block_reason() -> str | None:
    """Motivo para bloquear el pipeline, o ``None`` si puede correr.

    Returns:
        Mensaje legible para el NOC (HTTP 409 / ``GET /api/lab``), o None.
    """
    lock = _boot_lock_path()
    if lock.is_file():
        logger.info("Pipeline bloqueado: candado de boot presente (%s)", lock)
        return BOOT_BLOCK_MSG

    ready = _boot_ready_path()
    if ready.is_file():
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

    # Sin .ready (Msg 57 alt. A): boot en curso, fallido, o nunca completó este ciclo.
    if _systemd_lab_boot_failed():
        logger.info("Pipeline bloqueado: %s en estado failed", _boot_unit_name())
        return BOOT_FAIL_MSG

    boot_epoch = _ec2_boot_epoch()
    if boot_epoch is None:
        # Fuera de Linux / sin /proc/uptime (tests locales): no inventar bloqueo.
        return None

    age = time.time() - boot_epoch
    grace = _boot_grace_sec()
    if age < grace:
        logger.info(
            "Pipeline bloqueado: sin lab-boot.ready y SO con %.0fs de uptime (< %.0fs)",
            age,
            grace,
        )
        return BOOT_BLOCK_MSG

    logger.info(
        "Pipeline bloqueado: sin lab-boot.ready tras %.0fs de uptime (arranque incompleto)",
        age,
    )
    return BOOT_FAIL_MSG


def is_lab_ready() -> bool:
    """True si el lab puede recibir Actualizar / pipeline (Msg 53 alt. B / Msg 54 Isi).

    Misma señal que ``lab_boot_block_reason``: listo cuando no hay motivo de bloqueo.

    Returns:
        ``True`` → el NOC puede habilitar Actualizar; ``False`` → mostrar aviso de arranque/falla.
    """
    return lab_boot_block_reason() is None
