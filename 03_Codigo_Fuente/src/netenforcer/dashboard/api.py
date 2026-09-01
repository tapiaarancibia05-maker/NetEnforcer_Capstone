"""API FastAPI del dashboard de NetEnforcer.

Corre con: `uvicorn netenforcer.dashboard.api:app --reload --port 8000`
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from netenforcer.dashboard.service import DeviceDetail, get_device, list_devices

app = FastAPI(title="NetEnforcer Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _summary(device: DeviceDetail) -> dict:
    return {
        "id": device.id,
        "ip": device.ip,
        "type": device.type,
        "role": device.role,
        "status": device.status,
        "lastCheck": device.last_check,
    }


def _detail(device: DeviceDetail) -> dict:
    return {
        **_summary(device),
        "diff": [{"type": line.type, "text": line.text} for line in device.diff],
    }


@app.get("/api/devices")
def api_list_devices() -> list[dict]:
    """Lista liviana de equipos (sin diff) para el sidebar y las stats."""
    return [_summary(d) for d in list_devices()]


@app.get("/api/devices/{device_id}")
def api_get_device(device_id: str) -> dict:
    """Detalle de un equipo, incluido el diff completo."""
    device = get_device(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Equipo no encontrado")
    return _detail(device)
