"""API FastAPI del dashboard de NetEnforcer.

Corre con: `uvicorn netenforcer.dashboard.api:app --reload --port 8000`
"""

from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Literal

from fastapi import Body, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from netenforcer.config.settings import get_settings
from netenforcer.dashboard import audit_log
from netenforcer.dashboard.actions import (
    action_error_detail,
    apply_rollback,
    apply_sot_refresh,
    sot_git_info,
)
from netenforcer.dashboard.auth.routes import auth_middleware, router as auth_router
from netenforcer.dashboard.auth.routes import request_ip, session_operator, verify_step_up
from netenforcer.dashboard.attribution_service import get_attribution, list_attribution
from netenforcer.dashboard.service import DeviceDetail, get_device, list_devices
from netenforcer.dashboard.topology_service import build_topology
from netenforcer.remediacion.rollback import RollbackError
from netenforcer.sot.history_db import ChangeControlRow, list_change_control_events
from netenforcer.sot.promote import PromoteError

logger = logging.getLogger(__name__)

# Eventos de auditoría: el barrido corre en la API aunque nadie tenga el NOC abierto.
_audit_scanner = audit_log.Scanner(interval=20.0)


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    _audit_scanner.start()
    yield
    _audit_scanner.stop()


app = FastAPI(title="NetEnforcer Dashboard API", version="1.1.0", lifespan=_lifespan)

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


@app.get("/api/lab")
def api_lab_status() -> dict:
    """Estado de arranque del lab para el NOC (Msg 54 / alt. B Msg 53).

    ``labReady`` usa la misma señal que el candado de ``POST /api/pipeline``
    (``pipeline/boot_guard.py``). Sin sesión → 401 si AUTH está activo.
    """
    from netenforcer.pipeline.boot_guard import BOOT_BLOCK_MSG, lab_boot_block_reason

    reason = lab_boot_block_reason()
    ready = reason is None
    return {
        "labReady": ready,
        "message": None if ready else (reason or BOOT_BLOCK_MSG),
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


_ACTION_TEXT = {"promote": "Actualizar SoT", "rollback": "Rollback"}


def _record_action(
    request: Request,
    action: str,
    device_id: str,
    body: dict[str, Any],
    result: dict | None,
    error: str | None = None,
) -> str | None:
    """Deja la acción en Eventos de auditoría (quién, desde dónde, por qué y el resultado)."""
    status = (result or {}).get("status") or "rejected"
    if error:
        text = f"{_ACTION_TEXT[action]} rechazado: {error}"
    elif action == "rollback":
        ver = ((result or {}).get("verification") or {}).get("status") or "pendiente"
        text = f"Rollback a la SoT {str((result or {}).get('sotCommit') or '')[:7]}"
        text += f" · verificación: {ver}"
    elif status == "applied":
        prev = str(((result or {}).get("previous") or {}).get("commit") or "")[:7]
        cur = str(((result or {}).get("current") or {}).get("commit") or "")[:7]
        text = f"SoT actualizada {prev} → {cur}"
    else:
        text = "SoT revisada: ya estaba en la última versión"
    event_id = audit_log.record_action(
        action=action,
        host_id=device_id,
        username=str(body.get("operator") or ""),
        source_ip=request_ip(request),
        reason=str(body.get("reason") or "").strip(),
        status=status if not error else "rejected",
        ref=(result or {}).get("auditId"),
        description=text,
    )
    audit_log.scan()
    return event_id


_MIN_NOTE = 10


def _store_or_503() -> audit_log.AuditStore:
    store = audit_log.get_store()
    if store is None:
        raise HTTPException(status_code=503, detail="Eventos de auditoría no disponibles")
    return store


def _current_fingerprint(device_id: str) -> str | None:
    """Huella del drift actual del equipo (None si no está en drift)."""
    from netenforcer.remediacion.rollback import drift_fingerprint

    device = get_device(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Equipo no encontrado")
    return drift_fingerprint(device.diff) if device.status == "drift" else None


def _check_request(store: audit_log.AuditStore, request_id: str, device_id: str) -> dict:
    """Antes de aprobar: la solicitud sigue pendiente y es del mismo drift que se pidió."""
    row = store.get(request_id)
    if not row or row["category"] != "solicitud" or row["host_id"] != device_id:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada para este equipo")
    if row.get("status") != "pending":
        raise HTTPException(
            status_code=409, detail=f"La solicitud {request_id} ya no está pendiente"
        )
    if _current_fingerprint(device_id) != row.get("drift_fingerprint"):
        store.decide_request(request_id, "expired", None, "", audit_log.EXPIRED_NOTE, None)
        raise HTTPException(
            status_code=409,
            detail=f"La solicitud {request_id} venció: el drift cambió desde que se pidió",
        )
    return row


@app.post("/api/devices/{device_id}/sot-request")
def api_sot_request(request: Request, device_id: str, body: dict[str, Any] = Body(...)) -> dict:
    """Operador: solicita a un administrador que actualice la SoT con el drift actual."""
    store = _store_or_503()
    body = session_operator(request, body)
    reason = str(body.get("reason") or "").strip()
    if len(reason) < _MIN_NOTE:
        raise HTTPException(status_code=400, detail="La nota debe tener al menos 10 caracteres")
    if str(body.get("confirm") or "") != device_id:
        raise HTTPException(status_code=400, detail="Confirma escribiendo el equipo")
    if device_id == audit_log.MERAKI_NET:
        # Configuración de red, no un equipo: se solicita sobre el equipo Meraki afectado.
        raise HTTPException(
            status_code=400, detail="Las solicitudes se hacen sobre un equipo, no sobre la red"
        )
    fingerprint = _current_fingerprint(device_id)
    if fingerprint is None:
        raise HTTPException(status_code=400, detail="El equipo no tiene drift que solicitar")
    expected = body.get("expectedDriftFingerprint")
    if expected and expected != fingerprint:
        raise HTTPException(status_code=409, detail="El drift cambió: revisa el equipo de nuevo")
    for old in store.requests_for(device_id):
        if old.get("status") == "pending":
            raise HTTPException(
                status_code=409,
                detail=f"Ya hay una solicitud en revisión para este equipo: {old['event_id']}",
            )
        # Rechazada por el mismo drift: la respuesta es hacer Rollback, no volver a pedir.
        if old.get("status") == "rejected" and old.get("drift_fingerprint") == fingerprint:
            raise HTTPException(
                status_code=409,
                detail=f"La solicitud {old['event_id']} fue rechazada para este drift: "
                "realiza Rollback",
            )
    event_id = audit_log.record_request(
        host_id=device_id,
        username=str(body.get("operator") or ""),
        source_ip=request_ip(request),
        reason=reason,
        fingerprint=fingerprint,
        store=store,
    )
    return {"id": event_id, "status": "pending"}


@app.post("/api/sot-requests/{request_id}/reject")
def api_sot_request_reject(
    request: Request, request_id: str, body: dict[str, Any] = Body(...)
) -> dict:
    """Administrador: rechaza una solicitud (la alerta vuelve al operador para hacer Rollback).

    El motivo es siempre el mismo: el drift no se considera legítimo.
    """
    store = _store_or_503()
    body = session_operator(request, body)
    reason = audit_log.REJECT_NOTE
    row = store.get(request_id)
    if not row or row["category"] != "solicitud":
        raise HTTPException(status_code=404, detail="Solicitud no encontrada")
    by = str(body.get("operator") or "") or None
    if not store.decide_request(request_id, "rejected", by, request_ip(request), reason, None):
        raise HTTPException(
            status_code=409, detail=f"La solicitud {request_id} ya no está pendiente"
        )
    return {"id": request_id, "status": "rejected"}


@app.post("/api/devices/{device_id}/sot/refresh")
def api_sot_refresh(request: Request, device_id: str, body: dict[str, Any] = Body(...)) -> dict:
    """Botón Actualizar SoT: incorpora el running actual a la SoT del equipo.

    A todo administrador le pide antes un segundo código MFA (control DSH-04).
    """
    body = session_operator(request, body)
    otp = str(body.pop("otp", "") or "")
    request_id = str(body.pop("requestId", "") or "")
    denied = verify_step_up(request, otp, f"actualizar_sot {device_id}")
    if denied:
        _record_action(request, "promote", device_id, body, None, error=denied)
        raise HTTPException(status_code=403, detail=denied)
    store = _store_or_503() if request_id else None
    if store is not None:
        req = _check_request(store, request_id, device_id)
        # Aprobación desde Solicitudes: la confirmación y la nota salen de la solicitud.
        body["confirm"] = device_id
        body["reason"] = f"Aprobación de {request_id}: {req.get('reason') or ''}".strip()
    else:
        # Directo desde Inventario: misma ventana que Aceptar (sin nota ni nombre del equipo);
        # el administrador ya confirmó con el botón (y con el segundo MFA si su cuenta lo exige).
        body["confirm"] = device_id
        if len(str(body.get("reason") or "").strip()) < 10:
            body["reason"] = "Actualizar SoT directo desde Inventario"
    started = datetime.now(timezone.utc)
    try:
        result = apply_sot_refresh(device_id, body)
    except PromoteError as exc:
        detail = action_error_detail(exc)
        _record_action(request, "promote", device_id, body, None, error=str(detail))
        raise HTTPException(status_code=400, detail=detail) from exc
    action_id = _record_action(request, "promote", device_id, body, result)
    if store is not None:
        decision = (
            str(body.get("operator") or "") or None,
            request_ip(request),
            str(body.get("reason") or "").strip(),
        )
        if not store.decide_request(request_id, "approved", *decision, action_id):
            # Mientras se aplicaba, el barrido vio el drift resuelto y la venció: es aprobada.
            if action_id and not store.approve_expired(request_id, *decision, action_id, started):
                logger.warning("Solicitud %s no quedó aprobada tras %s", request_id, action_id)
        result = {**result, "requestId": request_id}
    return result


@app.post("/api/devices/{device_id}/rollback")
def api_rollback(request: Request, device_id: str, body: dict[str, Any] = Body(...)) -> dict:
    """Botón Rollback: vuelve el equipo a su SoT y verifica con el pipeline."""
    body = session_operator(request, body)
    try:
        result = apply_rollback(device_id, body)
    except RollbackError as exc:
        detail = action_error_detail(exc)
        _record_action(request, "rollback", device_id, body, None, error=str(detail))
        raise HTTPException(status_code=400, detail=detail) from exc
    _record_action(request, "rollback", device_id, body, result)
    return result


@app.post("/api/devices/{device_id}/review")
def api_review(request: Request, device_id: str, body: dict[str, Any] = Body(...)) -> dict:
    """Marca (``reviewed: true``) o desmarca el drift del equipo como revisado, para todos.

    Queda guardado quién, cuándo y desde qué IP. Requiere permiso ``revisar``.
    """
    store = audit_log.get_store()
    if store is None:
        raise HTTPException(status_code=503, detail="Eventos de auditoría no disponibles")
    who = session_operator(request, body).get("operator") or None
    reviewed = bool(body.get("reviewed", True))
    try:
        updated = store.review(device_id, who, request_ip(request), reviewed)
    except Exception as exc:  # noqa: BLE001 — la base no responde: el NOC lo avisa
        logger.warning("No se pudo guardar la revisión de %s: %s", device_id, exc)
        raise HTTPException(status_code=503, detail="No se pudo guardar la revisión") from exc
    return {"hostId": device_id, "reviewed": reviewed, "updated": updated, "by": who}


def _device_info(host_id: str) -> dict[str, Any] | None:
    """Nombre, tipo e IP del equipo para el encabezado de la evidencia (best-effort)."""
    info: dict[str, Any] | None = None
    try:
        for d in list_devices():
            if d.id == host_id:
                info = {"id": d.id, "type": d.type, "ip": d.ip, "label": d.id}
        for n in build_topology(max_age=4.0).get("nodes") or []:
            if n.get("id") == host_id:
                info = info or {"id": host_id, "type": n.get("kind"), "ip": n.get("ip")}
                info["label"] = n.get("label") or host_id
    except Exception:  # noqa: BLE001 — sin datos del equipo la evidencia igual se genera
        logger.warning("Evidencia: no se pudo leer el equipo %s", host_id, exc_info=True)
    return info


def _evidence_response(
    request: Request, rows: list[dict], host_id: str, device: bool, filename: str
) -> PlainTextResponse:
    store = audit_log.get_store()
    who = session_operator(request, {}).get("operator") or None
    ip = request_ip(request)
    text = audit_log.evidence_text(
        rows,
        store=store,
        device=_device_info(host_id) if device else None,
        exporter=who,
        exporter_ip=ip,
    )
    if rows:
        store.mark_exported([r["event_id"] for r in rows], who, ip)
    return PlainTextResponse(
        text,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/audit-events/{event_id}/evidence")
def api_event_evidence(request: Request, event_id: str) -> PlainTextResponse:
    """Evidencia .txt de un evento (columna Evidencia del Historial). Queda registrada."""
    store = audit_log.get_store()
    if store is None:
        raise HTTPException(status_code=503, detail="Eventos de auditoría no disponibles")
    row = store.get(event_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Evento no encontrado")
    is_device = row["category"] != "enlace"
    return _evidence_response(
        request, [row], row["host_id"], is_device, f"evidencia-{event_id}.txt"
    )


@app.get("/api/devices/{device_id}/evidence")
def api_device_evidence(request: Request, device_id: str) -> PlainTextResponse:
    """Evidencia .txt del drift vigente de un equipo (botón de «Evento registrado»)."""
    store = audit_log.get_store()
    if store is None:
        raise HTTPException(status_code=503, detail="Eventos de auditoría no disponibles")
    rows = store.open_drift(device_id)
    ids = "-".join(r["event_id"] for r in rows[:3]) or "sin-eventos"
    return _evidence_response(request, rows, device_id, True, f"evidencia-{device_id}-{ids}.txt")


@app.post("/api/pipeline")
def api_run_pipeline(request: Request) -> dict:
    """Botón Actualizar del NOC: corre extract + Diff Engine (+ atribución).

    Requiere permiso ``acciones`` (operador/admin). Si ya hay un pipeline en curso
    o el lab está arrancando (candado ``lab-boot``) responde **409**.
    """
    # session_operator valida sesión cuando AUTH está activo (body vacío OK).
    session_operator(request, {})
    from netenforcer.pipeline.boot_guard import lab_boot_block_reason

    boot_block = lab_boot_block_reason()
    if boot_block:
        raise HTTPException(status_code=409, detail=boot_block)
    if not _pipeline_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="Ya hay un pipeline en curso; espera a que termine",
        )
    try:
        from netenforcer.pipeline.run import run_pipeline

        logger.info("NOC: pipeline manual (extract+diff+atribución)")
        result = run_pipeline(get_settings(), include_attribution=True)
        audit_log.scan()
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


@app.get("/api/audit-events")
def api_audit_events(
    category: Literal["drift", "accion", "enlace"] | None = Query(None),
    limit: int = Query(300, ge=1, le=5000),
    days: int | None = Query(None, ge=1, le=366),
    host_id: str | None = Query(None, max_length=128),
) -> list[dict]:
    """Eventos de auditoría guardados (``audit_events``); sin base devuelve ``[]``.

    ``days`` limita a lo creado en los últimos N días (Historial y Bitácora del equipo: 30);
    ``host_id`` deja solo los de un equipo (Bitácora). Lo guardado no se borra nunca.
    """
    store = audit_log.get_store()
    if store is None:
        return []
    try:
        return [audit_log.to_api(r) for r in store.list(category, limit, days, host_id)]
    except Exception as exc:  # noqa: BLE001 — la base no responde: el NOC lo avisa
        logger.warning("No se pudieron leer los eventos de auditoría: %s", exc)
        raise HTTPException(status_code=503, detail="Eventos de auditoría no disponibles") from exc
