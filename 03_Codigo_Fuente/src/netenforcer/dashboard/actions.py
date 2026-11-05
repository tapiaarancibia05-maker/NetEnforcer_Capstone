"""Acciones manuales del dashboard: SoT (promote) y rollback."""

from __future__ import annotations

import logging
import subprocess
from datetime import datetime, timezone
from typing import Any

from netenforcer.config.settings import Settings, get_settings
from netenforcer.dashboard.service import get_device
from netenforcer.remediacion.rollback import rollback_host
from netenforcer.config.sot_registry import get_entry
from netenforcer.sot.git_push import SotPushError, push_sot_file
from netenforcer.sot.promote import PromoteError, promote_host

logger = logging.getLogger(__name__)


def sot_git_info(settings: Settings | None = None) -> dict[str, Any]:
    """Última versión de la SoT en Git (``GET /api/sot``)."""
    settings = settings or get_settings()
    root = settings.sot_root
    info = {
        "commit": "local",
        "message": "SoT local (sin git)",
        "branch": "",
        "author": "",
        "committedAt": "",
        "root": str(root),
    }
    try:

        def _git(*args: str) -> str:
            return subprocess.check_output(
                ["git", "-C", str(root), *args],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=10,
            ).strip()

        info["commit"] = _git("rev-parse", "HEAD")
        info["message"] = _git("log", "-1", "--pretty=%s")
        info["author"] = _git("log", "-1", "--pretty=%an")
        info["committedAt"] = _git("log", "-1", "--pretty=%cI")
        try:
            info["branch"] = _git("rev-parse", "--abbrev-ref", "HEAD")
        except subprocess.SubprocessError:
            info["branch"] = ""
    except (OSError, subprocess.SubprocessError):
        logger.info("SoT sin repositorio git en %s", root)
    return info


def apply_sot_refresh(
    host_id: str,
    body: dict[str, Any],
    *,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Incorpora el extract actual a la SoT (promote) — botón Actualizar SoT.

    Args:
        host_id: Equipo.
        body: JSON del modal (operator, reason, confirm, …).
        settings: Settings opcional.

    Returns:
        Payload que consume el modal del dashboard.
    """
    settings = settings or get_settings()
    operator = str(body.get("operator") or "").strip()
    reason = str(body.get("reason") or "").strip()
    confirm = str(body.get("confirm") or "").strip()
    if confirm != host_id:
        raise PromoteError(f"Confirmación inválida (escribe exactamente {host_id})")
    if not operator:
        raise PromoteError("Indica el usuario operador")
    if len(reason) < 10:
        raise PromoteError("La nota debe tener al menos 10 caracteres")

    before = get_device(host_id, settings=settings)
    if before is None:
        raise PromoteError(f"Equipo '{host_id}' no encontrado")
    before_status = before.status
    head_before = sot_git_info(settings)
    from_commit = body.get("fromCommit") or head_before.get("commit")

    ticket = reason if reason.upper().startswith("CHG") else f"CHG-UI-{reason[:24]}"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    audit_id = f"SOT-{host_id}-{stamp}"
    entry = get_entry(host_id, settings)
    sot_file = entry.resolve(settings) if entry else None
    previous_text = (
        sot_file.read_text(encoding="utf-8") if sot_file and sot_file.is_file() else None
    )
    result = promote_host(
        host_id,
        ticket,
        dry_run=False,
        settings=settings,
        actor=operator,
        note=reason,
        audit_id=audit_id,
    )

    # PRD: el cambio también va como commit a prd/sot; si no queda en Git, se deshace en disco
    # (si no, el sync lo pisaría a los 5 min y el NOC habría mostrado algo que no quedó).
    git_commit = None
    if result.wrote and entry is not None:
        try:
            git_commit = push_sot_file(
                entry.relative_path,
                result.new_body,
                message=(
                    f"sot({host_id}): {audit_id}\n\n{reason}\n\n"
                    f"Aplicado por {operator} desde el NOC."
                ),
                author=operator,
                settings=settings,
            )
        except SotPushError as exc:
            if previous_text is None:
                result.sot_path.unlink(missing_ok=True)
            else:
                result.sot_path.write_text(previous_text, encoding="utf-8")
            logger.warning("Actualizar SoT de %s sin commit en Git: %s", host_id, exc)
            raise PromoteError(
                f"No se pudo guardar el cambio en Git ({exc}); la SoT no cambió"
            ) from exc

    after = get_device(host_id, settings=settings)
    after_status = after.status if after else "unknown"
    head_after = sot_git_info(settings)
    if git_commit:
        head_after = {**head_after, "commit": git_commit, "branch": settings.sot_push_branch}
    return {
        "status": "applied" if result.wrote else "noop",
        "previous": {
            "commit": from_commit,
            "message": head_before.get("message") or "",
        },
        "current": {
            "commit": head_after.get("commit") or "local",
            "message": ticket,
            "branch": head_after.get("branch") or "",
            "author": operator,
            "committedAt": stamp,
        },
        "before": before_status,
        "after": after_status,
        "auditId": audit_id,
        "operator": operator,
        "sotPath": str(result.sot_path),
    }


def apply_rollback(
    host_id: str,
    body: dict[str, Any],
    *,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Vuelve el equipo a su SoT — botón Rollback.

    Tras aplicar: (1) expediente en db-sot, (2) pipeline extract+diff de **todos**
    los hosts monitoreados para verificar el estado global antes de responder.
    """
    settings = settings or get_settings()
    reviewed = body.get("reviewed") if isinstance(body.get("reviewed"), dict) else None
    simulate = bool(body.get("simulate") or body.get("simular"))
    expected_fp = body.get("expectedDriftFingerprint") or body.get("expected_drift_fingerprint")
    result = rollback_host(
        host_id,
        operator=str(body.get("operator") or ""),
        reason=str(body.get("reason") or ""),
        confirm=str(body.get("confirm") or ""),
        expected_last_check=body.get("expectedLastCheck"),
        expected_drift_fingerprint=str(expected_fp) if expected_fp else None,
        settings=settings,
        simulate=simulate,
    )

    # Simulación Msg 30: sin expediente ni pipeline (no hubo escritura).
    if result.status == "simulated":
        return {
            "status": result.status,
            "sotCommit": result.sot_commit,
            "auditId": result.audit_id,
            "operator": result.operator,
            "verification": {"status": result.verification_status, "detail": result.detail or ""},
            "pipeline": None,
            "simulate": True,
        }

    # Diff engine global primero: así el expediente no queda en pending_pipeline (Msg 35).
    pipeline_payload: dict[str, Any] | None = None
    ver_status = result.verification_status
    ver_detail = result.detail or ""
    try:
        from netenforcer.pipeline.run import run_pipeline

        logger.info("Post-rollback: corriendo pipeline (extract+diff) para verificar todos")
        pipeline_result = run_pipeline(settings, include_attribution=False)
        diff = pipeline_result.get("diff") if isinstance(pipeline_result, dict) else None
        hosts = []
        any_drift = False
        if isinstance(diff, dict):
            any_drift = bool(diff.get("any_drift"))
            raw_hosts = diff.get("hosts") or []
            if isinstance(raw_hosts, list):
                hosts = raw_hosts
        pipeline_payload = {
            "anyDrift": any_drift,
            "hosts": hosts,
            "finishedAt": pipeline_result.get("finished_at"),
            "extractedHosts": pipeline_result.get("extracted_hosts") or [],
        }
        after = get_device(host_id, settings=settings)
        if after is not None:
            ver_status = after.status
            remaining = sum(1 for line in after.diff if line.type != "unchanged")
            extra = f"cambios_restantes={remaining}"
            ver_detail = f"{ver_detail};{extra}" if ver_detail else extra
        elif ver_status == "pending_pipeline":
            # Meraki: pipeline OK pero sin DeviceDetail del id pedido → conforme si no hay drift.
            ver_status = "drift" if any_drift else "sync"
    except Exception as exc:  # noqa: BLE001 — el apply ya ocurrió
        logger.warning("Post-rollback: pipeline de verificación falló: %s", exc)
        if ver_status == "pending_pipeline":
            ver_status = "unknown"

    # Expediente PMBOK: best-effort, con el estado de verificación ya resuelto.
    try:
        from netenforcer.config.sot_registry import get_entry
        from netenforcer.remediacion.meraki_rollback import sot_host_for
        from netenforcer.sot.history_db import record_rollback_event

        entry = get_entry(sot_host_for(host_id), settings)
        sot_relpath = None
        kind = ""
        if entry is not None:
            kind = entry.kind
            try:
                sot_relpath = str(entry.resolve(settings).relative_to(settings.sot_root))
            except ValueError:
                sot_relpath = str(entry.resolve(settings))
        record_rollback_event(
            audit_id=result.audit_id,
            host_id=result.host_id,
            operator=result.operator,
            reason=result.reason,
            status=result.status,
            sot_commit=result.sot_commit,
            verification_status=ver_status,
            kind=kind,
            sot_relpath=sot_relpath,
            reviewed=reviewed,
            detail=ver_detail or None,
            settings=settings,
        )
    except Exception as exc:  # noqa: BLE001 — no tumbar respuesta API
        logger.warning("No se pudo registrar rollback en db-sot: %s", exc)

    return {
        "status": result.status,
        "sotCommit": result.sot_commit,
        "auditId": result.audit_id,
        "operator": result.operator,
        "verification": {"status": ver_status, "detail": ver_detail},
        "pipeline": pipeline_payload,
    }


def action_error_detail(exc: Exception) -> str:
    """Mensaje corto para HTTP 400."""
    return str(exc) or exc.__class__.__name__
