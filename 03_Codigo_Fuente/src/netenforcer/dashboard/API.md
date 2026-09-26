# Contrato API — Dashboard NetEnforcer v1.1

Base URL desarrollo: `http://localhost:8000`  
Base URL EC2 (detras de nginx): `http://<host-ec2>/api` (proxy a uvicorn)

## Equipos y diff

### `GET /api/devices`

Lista equipos monitoreados (con SoT registrada).

```json
[
  {
    "id": "r1",
    "ip": "172.20.20.21",
    "type": "FRR (Linux)",
    "role": "FRR",
    "status": "sync | drift | no-data",
    "lastCheck": "2026-09-02 02:20:22"
  }
]
```

### `GET /api/devices/{device_id}`

Detalle + diff completo para el visor.

```json
{
  "id": "r1",
  "ip": "172.20.20.21",
  "type": "FRR (Linux)",
  "role": "FRR",
  "status": "drift",
  "lastCheck": "2026-09-02 02:20:22",
  "diff": [
    { "type": "unchanged", "text": "hostname r1" },
    { "type": "added", "text": "description CAMBIO-OPERADOR1" },
    { "type": "removed", "text": "description baseline" }
  ]
}
```

## Atribucion (R2 — syslog + RADIUS)

Generada por `netenforcer pipeline` en EC2 o `GET ?refresh=true`.

Hosts con atribucion: **r1, r2** (login via `ne-auth-vtysh.sh`).

### `GET /api/attribution`

```json
[
  {
    "host": "r1",
    "hasDrift": true,
    "user": "operador1",
    "confidence": "high",
    "loginLog": "Sep  2 02:02:30 r1 device-auth: login success user=operador1 ...",
    "configLog": "Sep  2 02:03:05 r1 device-config: config change via vtysh by=operador1 ...",
    "notes": "Usuario identificado: login RADIUS + device-config en syslog."
  }
]
```

### `GET /api/devices/{device_id}/attribution`

Mismo objeto que un elemento de la lista anterior. `404` si no hay datos.

Query opcional: `?refresh=true` — relee syslog del contenedor lab y recalcula.

## Topología en vivo

### `GET /api/topology`

Snapshot para `topologia.html` (auto-refresh ~8s):

- `nodes[]`: health (docker Up/Down), `driftStatus` (sync/drift), IP, zona
- `links[]`: up/down (OSPF/AAA/access/VPN)
- `ospf.fullNeighbors`, `vpn.established`, `dataplane.host1ToHost2`
- `summary.healthy`: red operativa y alineada a SoT

## Estados

| `status` / campo | Significado |
|------------------|-------------|
| `sync` | Sin drift vs SoT |
| `drift` | Hay cambios |
| `no-data` | Sin extract en disco |
| `confidence: high` | Login + device-config correlacionados |
| `confidence: medium` | Evidencia parcial |

## Pendiente (no implementado)

- `POST /api/devices/{id}/rollback`
- WebSocket / push de alertas
- Auth en la API

## Consumidor

Frontend: `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`  
Isidora puede anadir panel de atribucion leyendo `/api/devices/{id}/attribution`.
