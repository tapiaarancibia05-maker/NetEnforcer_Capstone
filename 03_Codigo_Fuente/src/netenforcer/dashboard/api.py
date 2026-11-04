"""API FastAPI del dashboard de NetEnforcer.

Corre con: `uvicorn netenforcer.dashboard.api:app --reload --port 8000`
"""

from __future__ import annotations

import logging
import threading
from typing import Any, Literal

from fastapi import Body, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from netenforcer.config.settings import get_settings
from netenforcer.dashboard.actions import (
    action_error_detail,
    apply_rollback,
    apply_sot_refresh,
    sot_git_info,
)
from netenforcer.dashboard.auth.routes import auth_middleware, router as auth_router
from netenforcer.dashboard.auth.routes import session_operator
from netenforcer.dashboard.attribution_service import get_attribution, list_attribution
from netenforcer.dashboard.service import DeviceDetail, get_device, list_devices
from netenforcer.dashboard.topology_service import build_topology
from netenforcer.remediacion.rollback import RollbackError
from netenforcer.sot.history_db import ChangeControlRow, list_change_control_events
from netenforcer.sot.promote import PromoteError

logger = logging.getLogger(__name__)

app = FastAPI(title="NetEnforcer Dashboard API", version="1.1.0")

# Evita dos extract+diff en paralelo desde el NOC (cron / lab-boot siguen aparte).
_pipeline_lock = threading.Lock()

_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origin_list(),
    allow_methods=["*"],
    allow_headers=["*"],
)
app.middleware("http")(auth_middleware)
app.include_router(auth_router)


def _summary(device: DeviceDetail) -> dict:
    from netenforcer.remediacion.rollback import drift_fingerprint

    return {
        "id": device.id,
        "ip": device.ip,
        "type": device.type,
        "role": device.role,
        "status": device.status,
        "lastCheck": device.last_check,
        "driftFingerprint": drift_fingerprint(device.diff),
    }


def _detail(device: DeviceDetail) -> dict:
    """Detalle con diff unificado + proyección SoT/running (pestaña Source of Truth)."""
    return {
        **_summary(device),
        "diff": [{"type": line.type, "text": line.text} for line in device.diff],
        "sotLines": list(device.sot_lines),
        "runningLines": list(device.running_lines),
    }


@app.get("/api/devices")
def api_list_devices() -> list[dict]:
    """Lista liviana de equipos (sin diff) para el sidebar y las stats."""
    return [_summary(d) for d in list_devices()]


@app.get("/api/devices/{device_id}")
def api_get_device(device_id: str) -> dict:
    """Detalle: diff LCS, ``sotLines`` (baseline) y ``runningLines`` (extract proyectado).

    En hijos Meraki (``meraki-<serial>``) las líneas SoT/running son la proyección
    por equipo (red compartida + config propia), no el snapshot completo de red.
    """
    device = get_device(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Equipo no encontrado")
    return _detail(device)


@app.get("/api/attribution")
def api_list_attribution(refresh: bool = Query(False)) -> list[dict]:
    """Atribucion (quien/cuando) para hosts con login RADIUS."""
    return [a.to_dict() for a in list_attribution(refresh=refresh)]


@app.get("/api/devices/{device_id}/attribution")
def api_get_attribution(device_id: str, refresh: bool = Query(False)) -> dict:
    """Atribucion de un equipo."""
    item = get_attribution(device_id, refresh=refresh)
    if item is None:
        raise HTTPException(status_code=404, detail="Sin atribucion para este equipo")
    return item.to_dict()


@app.get("/api/topology")
def api_topology() -> dict:
    """Snapshot vivo: nodos, enlaces (estado OSPF por enlace), VPN Meraki y host1→host2.

    Se cachea 4 s para que varias pestañas abiertas no multipliquen los docker exec.
    """
    return build_topology(max_age=4.0)


@app.get("/api/sot")
def api_sot() -> dict:
    """Última versión de la SoT en Git (commit, autor, rama)."""
    return sot_git_info()


@app.post("/api/devices/{device_id}/sot/refresh")
def api_sot_refresh(request: Request, device_id: str, body: dict[str, Any] = Body(...)) -> dict:
    """Botón Actualizar SoT: incorpora el running actual a la SoT del equipo."""
    try:
        return apply_sot_refresh(device_id, session_operator(request, body))
    except PromoteError as exc:
        raise HTTPException(status_code=400, detail=action_error_detail(exc)) from exc


@app.post("/api/devices/{device_id}/rollback")
def api_rollback(request: Request, device_id: str, body: dict[str, Any] = Body(...)) -> dict:
    """Botón Rollback: vuelve el equipo a su SoT y verifica con el pipeline."""
    try:
        return apply_rollback(device_id, session_operator(request, body))
    except RollbackError as exc:
        raise HTTPException(status_code=400, detail=action_error_detail(exc)) from exc


@app.post("/api/pipeline")
def api_run_pipeline(request: Request) -> dict:
    """Botón Actualizar del NOC: corre extract + Diff Engine (+ atribución).

    Requiere permiso ``acciones`` (operador/admin). Si ya hay un pipeline en curso
    responde **409**.
    """
    # session_operator valida sesión cuando AUTH está activo (body vacío OK).
    session_operator(request, {})
    if not _pipeline_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="Ya hay un pipeline en curso; espera a que termine",
        )
    try:
        from netenforcer.pipeline.run import run_pipeline

        logger.info("NOC: pipeline manual (extract+diff+atribución)")
        result = run_pipeline(get_settings(), include_attribution=True)
        diff = result.get("diff") if isinstance(result, dict) else None
        any_drift = bool(diff.get("any_drift")) if isinstance(diff, dict) else None
        return {
            "ok": True,
            "finishedAt": result.get("finished_at"),
            "extractedHosts": result.get("extracted_hosts") or [],
            "anyDrift": any_drift,
            "attributionPath": result.get("attribution_path"),
        }
    except HTTPException:
        raise
    except Exception as exc:
        # Frontera API: cualquier fallo del extract/diff debe llegar legible al NOC.
        logger.exception("NOC: pipeline manual falló")
        raise HTTPException(status_code=500, detail=str(exc) or "Pipeline falló") from exc
    finally:
        _pipeline_lock.release()


def _change_control(row: ChangeControlRow) -> dict:
    return {
        "id": row.id,
        "createdAt": row.created_at,
        "auditId": row.audit_id,
        "action": row.action,
        "hostId": row.host_id,
        "status": row.status,
        "operator": row.operator,
        "reason": row.reason,
        "ticket": row.ticket,
        "verificationStatus": row.verification_status,
        "changeCount": row.change_count,
        "sotCommit": row.sot_commit,
    }


@app.get("/api/change-control")
def api_list_change_control(
    limit: int = Query(50, ge=1, le=200),
    host_id: str | None = Query(None),
    action: Literal["promote", "rollback"] | None = Query(None),
) -> list[dict]:
    """Expediente durable de control de cambios (``change_control_events`` en db-sot).

    Sin ``SOT_HISTORY_DSN`` o con la BD caída devuelve ``[]`` (best-effort).
    """
    rows = list_change_control_events(limit=limit, host_id=host_id or None, action=action)
    return [_change_control(r) for r in rows]


@app.get("/api/devices/{device_id}/change-control")
def api_device_change_control(
    device_id: str,
    limit: int = Query(50, ge=1, le=200),
) -> list[dict]:
    """Promote / rollback registrados para un equipo (pestaña Bitácora)."""
    rows = list_change_control_events(limit=limit, host_id=device_id)
    return [_change_control(r) for r in rows]
