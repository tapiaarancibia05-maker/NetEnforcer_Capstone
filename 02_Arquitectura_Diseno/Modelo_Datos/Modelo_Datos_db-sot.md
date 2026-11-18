# Modelo de datos — `db-sot` (PostgreSQL 16)

**Versión:** 1.0 · **Fecha:** 13/11/2026 · **Responsable:** R2 (Cristian Tapia)  
**Ambiente de referencia:** PRD `netenforcer-lab` · BD `sot_history`  
**DDL:** `05_Laboratorio/dev/propuesta_ha/db-sot/init/`

## 1. Propósito

Registrar en el laboratorio:

1. **Expediente NOC** (`audit_events`): drift, acciones, enlaces y solicitudes.
2. **Acceso al dashboard** (`auth_*`): usuarios, sesiones, MFA, eventos de login.
3. **Expediente PMBOK** (`change_control_events` / `sot_promote_events`): promote y
   rollback con nota, ticket y verificación (requiere `SOT_HISTORY_DSN`).

Git sigue siendo la SoT. Si un DSN falta, el pipeline o el promote **no fallan**:
solo omiten el registro correspondiente.

## 2. Direccionamiento

| Plano | Dirección | Uso |
|---|---|---|
| Gestión Containerlab | `172.20.20.42:5432` | API y motor en la EC2 |
| Datos (vía fw1 eth5) | `10.2.50.10:5432` | Clientes dentro del lab |
| Enlace | `fw1:eth5` ↔ `db-sot:eth1` | Aislamiento detrás del firewall AAA |

## 3. Roles de base de datos

| Rol | Uso |
|---|---|
| `netenforcer` | Dueño / operaciones de lab (init, migraciones, promote con `SOT_HISTORY_DSN`) |
| `netenforcer_auth` | API del NOC (`AUTH_DSN`): permisos mínimos; **no** borra `auth_events` ni reescribe el historial de auditoría completo |

Contraseñas: solo en `/etc/netenforcer/secretos.env` y `.env` de la EC2 (nunca en Git).

## 4. Variables de entorno (EC2)

| Variable | Rol |
|---|---|
| `AUTH_DSN` | Login, MFA, `audit_events`, solicitudes SoT desde la API |
| `SOT_HISTORY_DSN` | Escritura del expediente `change_control_events` / `sot_promote_events` |

**Estado observado en PRD (13/11/2026):** `AUTH_DSN` configurado; `SOT_HISTORY_DSN`
ausente → tablas de change-control en **0 filas** aunque los rollbacks sí aparecen
en `audit_events` (categoría `accion`).

## 5. Diagrama lógico

```mermaid
erDiagram
  auth_users ||--o{ auth_sessions : tiene
  auth_users ||--o{ auth_trusted_devices : recuerda
  auth_users ||--o{ sot_update_requests : solicita
  auth_settings ||--|| auth_users : "interruptor MFA (fila única)"
  audit_events }o--|| auth_users : "username opcional"
  change_control_events }o--o| sot_promote_events : "complementa legacy"
```

## 6. Tablas

### 6.1 Expediente NOC — `audit_events` (`05` + migraciones `06`–`09`)

| Campo clave | Descripción |
|---|---|
| `event_id` | Identificador visible (p. ej. `DR-…`, `AC-…`, `EN-…`, `SO-…`) |
| `category` | `drift` \| `accion` \| `enlace` \| `solicitud` |
| `host_id` | Equipo o id de enlace |
| `dedupe_key` | Hallazgo abierto único (índice parcial si `resolved_at` es NULL) |
| `username`, `source_ip`, `channel` | Atribución |
| `action`, `status`, `reason`, `ref` | Acciones (rollback / promote) |
| `resolved_at`, `resolved_by` | Cierre de drift/enlace |
| `reviewed_*` | Marca «revisada» compartida en el NOC |
| `context`, `sot_commit`, `exported_*` | Evidencia y descargas |
| `drift_fingerprint`, `decided_*`, `decision_note` | Solicitudes Actualizar SoT |

La API inserta y lee; solo actualiza campos de atribución, cierre, revisión,
evidencia y decisión (GRANT acotados a `netenforcer_auth`).

### 6.2 Acceso — `auth_*` y `sot_update_requests` (`03`, `04`, `08`)

| Tabla | Rol |
|---|---|
| `auth_users` | Usuario, rol (`lector`/`auditor`/`operador`/`admin`), hash Argon2, MFA, `sot_step_up` |
| `auth_sessions` | Sesión por `token_hash` (8 h) |
| `auth_trusted_devices` | «Recordar dispositivo» |
| `auth_events` | Auditoría de login (append-only para la API) |
| `auth_settings` | Interruptor global MFA (sin fila ⇒ MFA obligatorio) |
| `sot_update_requests` | Solicitud operador → resolución admin (estado pending/approved/rejected) |

### 6.3 Control de cambios PMBOK — `change_control_events` (`02`)

Expediente unificado promote \| rollback: `audit_id`, `operator`, `reason`,
`ticket`, `verification_status`, `diff_summary`, etc.

### 6.4 Legacy — `sot_promote_events` (`01`)

Solo promotes históricos; el expediente unificado es `change_control_events`.

## 7. Estado observado en PRD (13/11/2026)

| Tabla | Filas (aprox.) | Nota |
|---|---|---|
| `audit_events` | ~985 | Drift/enlace cerrados; acciones y solicitudes activas en NOC |
| `auth_events` | ~563 | Login / MFA |
| `auth_sessions` | ~28 | Sesiones |
| `auth_users` | 5 | Equipo (todos `admin` en la demo actual); `sot_step_up` solo en `admin` |
| `change_control_events` | 0 | Falta `SOT_HISTORY_DSN` |
| `sot_promote_events` | 0 | Idem |
| `sot_update_requests` | 0 | Flujo de solicitudes vive también en `audit_events` (`solicitud`) |

Volumen de datos en host: `/opt/netenforcer/lab/db-sot/data` (~64 MiB).

## 8. Código consumidor

| Módulo | Tablas principales |
|---|---|
| `dashboard/auth/store.py` | `auth_*` |
| `dashboard/audit_log.py` | `audit_events` |
| `sot/history_db.py` | `change_control_events`, `sot_promote_events` |
| `dashboard/actions.py` | Expediente post-rollback / promote |

## 9. Referencias

- `05_Laboratorio/dev/propuesta_ha/db-sot/README.md`
- `02_Arquitectura_Diseno/Documento_Diseno_Arquitectura.md` (§6 Vista de datos)
- `02_Arquitectura_Diseno/Diagramas_Arquitectura/Diagrama_Componentes_Software_NetEnforcer.md`
