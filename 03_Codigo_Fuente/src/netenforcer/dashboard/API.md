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

Hosts con atribucion: **r1, r2** (login via `ne-auth-vtysh.sh`) y **meraki**
(change log Dashboard API).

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
    "notes": "Usuario identificado: login RADIUS + device-config en syslog.",
    "changes": [
      {
        "operation": "added",
        "line": "description NO_AUTORIZADO",
        "user": "operador1",
        "sourceIp": "10.2.10.10",
        "ts": "2026-10-12 10:05:00",
        "channel": "ssh",
        "confidence": "high",
        "evidence": "… device-config: …"
      }
    ]
  }
]
```

`changes[]` (T4): una entrada por línea de drift emparejable con el diff de
`GET /api/devices/{id}` (`operation` = `added`|`removed`). Canal `ssh` (syslog)
o `meraki` (change log Dashboard). Si no hay evidencia para esa línea, no se
incluye (el NOC muestra «No identificado»).

Hosts: **r1, r2** (RADIUS/syslog) y **meraki** (configurationChanges).

### `GET /api/devices/{device_id}/attribution`

Mismo objeto que un elemento de la lista anterior. `404` si no hay datos.

Query opcional: `?refresh=true` — relee syslog del lab / Meraki y recalcula.

## Topología en vivo

### `GET /api/topology`

Snapshot para `topologia.html` (auto-refresh ~8s). La API lo cachea 4 s
(`build_topology(max_age=4.0)`) para que varias pestañas no multipliquen los
`docker exec` en la EC2.

- `nodes[]`: health (docker Up/Down), `driftStatus` (sync/drift), IP, zona.
  Los routers FRR (r1–r4, sw1) traen además `ospf`:
  `{available, fullNeighbors, neighbors: [{routerId, state, address, iface}]}`
  (parseo de `show ip ospf neighbor`).
- `links[]`: `a`, `b`, `kind` (ospf/aaa/access/vpn), `aIf`, `bIf`, `subnet`,
  `state` y `up`:
  - `state = up` → OSPF Full en la interfaz del enlace (o, en AAA/acceso,
    ambos contenedores Up); `up = true`
  - `state = degraded` → contenedores Up pero sin adyacencia Full; `up = false`
  - `state = down` → un extremo caído (o IPsec DOWN); `up = false`
  - `state = unknown` → sin datos; `up = null`
- `ospf.fullNeighbors` (r1), `vpn.established`, `dataplane.host1ToHost2`
- `summary.ospfAdjUp` / `summary.ospfAdjTotal`: adyacencias OSPF Full por enlace
- `summary.healthy`: red operativa y alineada a SoT

## Estados

| `status` / campo | Significado |
|------------------|-------------|
| `sync` | Sin drift vs SoT |
| `drift` | Hay cambios |
| `no-data` | Sin extract en disco |
| `confidence: high` | Login + device-config correlacionados |
| `confidence: medium` | Evidencia parcial |

## Acciones manuales y expediente

### `GET /api/sot`

Último commit de la SoT en Git (`commit`, `message`, `branch`, `author`, `committedAt`).

### `GET /api/lab`

Estado de arranque del lab para el NOC (Msg 54 Isidora / alt. B Msg 53). Misma
señal que el candado de `POST /api/pipeline` (`pipeline/boot_guard.py`).

```json
{"labReady": true, "message": null}
```

Si el lab está arrancando (`lab-boot.lock`, `lab-boot.ready` anterior al boot,
o sin `.ready` con poco uptime):

```json
{"labReady": false, "message": "El lab está arrancando; espera unos minutos"}
```

Si el arranque falló (unit `netenforcer-lab-boot` en `failed`, o sin `.ready`
tras la ventana de gracia, Msg 57):

```json
{"labReady": false,
 "message": "El arranque del lab falló; revisa /var/log/netenforcer/lab-boot.log"}
```

El frontend puede desactivar Actualizar y mostrar el `message` cuando
`labReady` es `false`. Con AUTH activo exige sesión (como el resto de `/api/*`).

### `POST /api/pipeline`

Botón **Actualizar** de la topología del NOC. Corre el ciclo completo
(`run_pipeline`: extract + Diff Engine + atribución) y deja los JSON de estado
listos para los GET. Body vacío `{}`. Respuesta ejemplo:

```json
{"ok": true, "finishedAt": "2026-11-04T01:20:00+00:00",
 "extractedHosts": ["isp", "fwa"], "anyDrift": false, "attributionPath": "…"}
```

Si ya hay un pipeline en curso → **409**. Si el lab está arrancando
(`NETENFORCER_BOOT_LOCK` / `lab-boot.ready` anterior al boot de la EC2) →
**409** con `detail`: «El lab está arrancando; espera unos minutos» (Msg 53).
Fallo interno → **500** con `detail`. Permiso `acciones` (operador/admin).
Lógica en `dashboard/api.py` → `pipeline/boot_guard.py` + `pipeline/run.py`.
El extract incompleto (&lt; ~50 % líneas vs SoT) no se guarda como último.

### `POST /api/devices/{device_id}/sot/refresh` y `POST /api/devices/{device_id}/rollback`

Botones **Actualizar SoT** y **Rollback** del NOC. Body JSON del modal:
`operator`, `reason` (≥ 10 caracteres), `confirm` (= `device_id`),
`expectedLastCheck` (aviso suave: si el cron refresca la hora no tumba el Rollback),
`expectedDriftFingerprint` (recomendado: copiar `driftFingerprint` del
`GET /api/devices/{id}`; si no coincide con el drift actual → **400**),
y opcional `reviewed`. En Meraki, `simulate` / `simular: true` (Msg 30) calcula el plan
sin PUT (`status: simulated`, sin expediente ni pipeline). Errores de validación → **400**
con `detail` legible. Lógica en `dashboard/actions.py` + `remediacion/rollback.py`.

`GET /api/devices` y `GET /api/devices/{id}` incluyen `driftFingerprint` (16 hex del
SHA-256 de líneas `added`/`removed` del diff; ignora `unchanged`).

### `GET /api/change-control?limit=50&host_id=&action=`

Expediente durable (`change_control_events` en db-sot), más reciente primero.
`action` ∈ `promote` | `rollback`; `limit` 1–200. Sin `SOT_HISTORY_DSN` o con la BD
caída responde `[]`.

```json
[{"id": 1, "createdAt": "2026-10-28 22:10:00+00", "auditId": "RB-r1-…",
  "action": "rollback", "hostId": "r1", "status": "applied", "operator": "isidora",
  "reason": "…", "ticket": "CHG-…", "verificationStatus": "sync",
  "changeCount": 3, "sotCommit": "abc1234"}]
```

### `GET /api/devices/{device_id}/change-control?limit=50`

Mismo contrato, filtrado por equipo. Lo consume la pestaña **Bitácora** del NOC.

## Pendiente (no implementado)

- WebSocket / push de alertas
- Auth en la API

## Consumidor

Frontend: `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`  
Isidora puede anadir panel de atribucion leyendo `/api/devices/{id}/attribution`.

## Acceso (`AUTH_PROVIDER`)

Sin `AUTH_PROVIDER`, la API funciona sin login y `/api/auth/*` y `/api/users*` responden 404.
Con `local`, toda `/api/*` exige sesión. `radius` queda reservado: responde 503 hasta que exista.

Variables en `.env`: `AUTH_PROVIDER`, `AUTH_SECRET_KEY` (clave Fernet para cifrar los secretos MFA),
`AUTH_DSN` (opcional; por defecto, `SOT_HISTORY_DSN`) y `AUTH_COOKIE_SECURE`. Toda escritura debe
enviar la cabecera `X-Requested-With: NetEnforcer`.

| Ruta | Permiso | Respuesta |
|------|---------|-----------|
| `POST /api/auth/login` `{username, password, otp?, recordar?}` | público | 200, 401 (`mfaRequired`, `mfaEnroll` con QR), 403, 423, 503 |
| `POST /api/auth/logout` | sesión | 204 |
| `GET /api/auth/me` | sesión | 200 |
| `POST /api/auth/ping` | sesión | 204 |
| `POST /api/auth/password` `{currentPassword, newPassword}` | sesión | 204, 400 |
| `POST /api/auth/mfa-switch` `{enabled, reason?, otp?}` | admin | 200, 400 (apagar exige motivo y código; se reactiva a las 24 h) |
| `GET`, `POST /api/users` | admin | lista; 201 con `tempPassword` |
| `PATCH`, `DELETE /api/users/{usuario}` | admin | 200, 204, 400, 404 |
| `POST /api/users/{usuario}/reset-password`, `reset-mfa`, `unlock`, `forget-devices` | admin | 200 |
| `POST /api/devices/{id}/rollback` | operador, admin | 403 sin permiso |
| `POST /api/pipeline` | operador, admin | 403 sin permiso; 409 si ya corre |
| `POST /api/devices/{id}/sot/refresh` | admin | 403 sin permiso |

Todos los roles usan MFA. `recordar` solo aplica a lector y auditor, por 8 horas (`canRemember`). `GET /api/auth/me` informa `mfaOff` mientras esté apagado. Sin sesión: 401. Con clave temporal sin cambiar: 403 con `passwordChangeRequired`. Base no
disponible: 503, nunca se deja pasar. Con sesión activa, el operador de las acciones es el de la
sesión.

Procesos locales (consola R4): `GET` con la cabecera `X-Service-Token`, solo directo a
`127.0.0.1:8000`. El token vive en un archivo de root (`AUTH_SERVICE_TOKEN_FILE`). No sirve a través
de nginx, ni para escribir, ni en `/api/users` o `/api/auth/*`.

Crear una cuenta en el servidor (la clave temporal se muestra una sola vez):
`python -m netenforcer.dashboard.auth.bootstrap <usuario> "<nombre>" <rol>`
