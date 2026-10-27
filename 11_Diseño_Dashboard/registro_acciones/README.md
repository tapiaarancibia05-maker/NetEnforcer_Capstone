# Registro histórico de acciones (Rollback y Actualizar SoT)

Cada vez que alguien presiona **Rollback** o **Actualizar SoT** en el dashboard, el motor
debe dejar una línea en un log y guardarla en una base de datos histórica. Se registran
**todos los intentos**: los aplicados y los rechazados (nota corta, confirmación incorrecta,
estado desactualizado, disparo no manual). Así queda evidencia de quién intentó qué, desde
dónde y por qué.

| Archivo | Para qué |
|---|---|
| `esquema.sql` | Tabla `acciones` en SQLite. Solo admite agregar filas: los triggers bloquean `UPDATE` y `DELETE`. |
| `acciones_prueba.jsonl` | 10 registros de prueba (usuarios y tickets ficticios) para empezar a armar la base. |
| `ejemplo_registro_dashboard.jsonl` | Log real de dos acciones hechas desde el dashboard contra la API simulada: un rollback y una actualización de la SoT de r1. |
| `cargar_registro.py` | Crea la base y carga un log JSON Lines. Se puede repetir: no duplica filas. |

```powershell
python cargar_registro.py                                    # acciones_prueba.jsonl → acciones.db
python cargar_registro.py ejemplo_registro_dashboard.jsonl   # acciones reales hechas desde el dashboard
```

`acciones.db` no se sube a Git (`.gitignore`): cada uno la genera desde el log.

## Formato del log (una línea JSON por intento)

```json
{"id": "RB-0003", "ts": "2026-10-21T09:14:31Z", "action": "rollback", "device_id": "fw1",
 "user": "operador2", "note": "CHG-041 · puerto 8080 abierto sin ticket, se revierte",
 "trigger": "manual", "client_ip": "10.2.10.11", "result": "applied", "http_status": 200,
 "detail": null, "status_before": "drift", "status_after": "sync",
 "sot_commit_before": "4f92580", "sot_commit_after": "4f92580",
 "reviewed_last_check": "2026-10-21 09:10:05",
 "lines_removed": ["-A INPUT -p tcp --dport 8080 -j ACCEPT"],
 "lines_restored": ["-A INPUT -p tcp --dport 514 -j ACCEPT"]}
```

| Campo | Contenido |
|---|---|
| `id` | `RB-NNNN` (rollback) o `SOT-NNNN` (actualizar SoT). Es el "Registro" que muestra el modal. |
| `ts` | Hora UTC, ISO 8601. |
| `action` | `rollback` o `sot_update`. |
| `device_id` | Equipo sobre el que se actuó. |
| `user`, `note` | Campos «Usuario» y «Nota» del modal. Vacíos si el intento llegó sin ellos. |
| `trigger` | Debe ser `manual`. Cualquier otro valor se rechaza y queda registrado (columna `trigger_mode`). |
| `client_ip` | IP de origen de la solicitud. |
| `result` | `applied`, `no_change` (la SoT ya estaba al día) o `rejected`. |
| `http_status`, `detail` | Código de respuesta y motivo del rechazo (`null` si se aplicó). |
| `status_before`, `status_after` | Conformidad del equipo antes y después (`sync`, `drift`…). |
| `sot_commit_before`, `sot_commit_after` | Versión de la SoT del equipo antes y después. Solo cambia con `sot_update`. |
| `reviewed_last_check` | El extract que el usuario tenía en pantalla al confirmar. |
| `lines_removed`, `lines_restored` | En un rollback: líneas que se quitaron del equipo y las que se restauraron. |

## Para el backend

- Escribir la línea **antes de responder** al dashboard, también cuando se rechaza.
- El archivo de log solo crece (append). La base se alimenta desde él con `cargar_registro.py`
  o con la misma lógica dentro del motor.
- `user` y `note` vienen del modal. Cuando el dashboard tenga inicio de sesión, `user` debe salir
  de la sesión y no del formulario.
- En la API los campos del modal llegan como `operator` (Usuario) y `reason` (Nota).

## Consultas útiles

```sql
-- Historial de un equipo
SELECT ts, id, action, user, result, note FROM acciones WHERE device_id = 'r1' ORDER BY ts;
-- Intentos rechazados y por qué
SELECT ts, id, device_id, user, http_status, detail FROM acciones WHERE result = 'rejected' ORDER BY ts DESC;
-- Cambios de SoT aplicados
SELECT ts, device_id, user, sot_commit_before, sot_commit_after, note FROM acciones
 WHERE action = 'sot_update' AND result = 'applied' ORDER BY ts DESC;
```
