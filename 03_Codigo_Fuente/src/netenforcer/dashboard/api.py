"""API FastAPI del dashboard de NetEnforcer.

Corre con: `uvicorn netenforcer.dashboard.api:app --reload --port 8000`
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from netenforcer.config.settings import get_settings
from netenforcer.dashboard.attribution_service import get_attribution, list_attribution
from netenforcer.dashboard.service import DeviceDetail, get_device, list_devices
from netenforcer.dashboard.topology_service import build_topology

app = FastAPI(title="NetEnforcer Dashboard API", version="1.1.0")

_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origin_list(),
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
