# Tareas pendientes — Cristian Tapia (R2)

> **Uso:** al iniciar sesión en Cursor, pregunta *«¿qué tarea tengo?»* o
> *«¿cuál es mi tarea pendiente?»*. El asistente debe leer este archivo y
> responder con el **backlog activo** (abajo) y los mensajes `nuevo` en
> `Mensajes_Equipo/Cristian_R2.md`.

---

## Próxima sesión — tarea activa

| Campo | Valor |
|-------|--------|
| **Tarea** | **Msg 18** — API `change-control` (expediente BD promote/rollback) |
| **Estado** | `pendiente` |
| **Prioridad** | P1 |
| **Hecho cuando** | `GET /api/change-control` (+ por device) en camelCase; tests mock; DSN vacío → `[]`; Bitácora NOC puede leer el expediente (UI R3 o plan B R2) |
| **Cómo arrancar** | Confirmar con Isidora que no duplica; luego PR `r2/change-control-api` (solo motor primero) |
| **No confundir** | ≠ T4 (atribución de *drift*). Msg 18 = historial de *acciones* del operador |

---

## Sesión 2026-10-28 (noche Chile) — hecho hoy

Ambiente: **QA** (`netenforcer-sandbox`). SoT diff: rama `qa/sot`. Flujo Git: PR → `main`.

| # | Entrega | Evidencia |
|---|---------|-----------|
| 1 | Extractor Meraki: DHCP guard, storm, alerts (blind spot Msg 19 §6.3) | PR **#46** → `main` |
| 2 | Promote baseline Meraki a SoT QA | ticket `QA-MERAKI-BLINDSPOT-20261028`; `qa/sot` **`49bf89a`**; recheck `netenforcer meraki` exit 0 |
| 3 | Bitácora promote Meraki | PR **#47** |
| 4 | Actualizar backlog TAREAS (F6/T8/T10 alineados) | PR **#48** |
| 5 | **T4** atribución por línea `changes[]` en `/api/attribution` (ssh + meraki) | PR **#49** → `main`; Msg 19 a Isidora |
| 6 | **T6** HTTPS + auth nginx persistente en QA | PR **#50** → `main`; Msg 19 a Giovanni; verify `http=301` / `https_noauth=401` |
| 7 | Deploy parcial en sandbox | `meraki.py` (T10), módulos T4, `https-qa` / bind |

**Siguiente:** Msg 18 (API change-control). Abiertas de menor prioridad: T7, T8 (parcial), T9; buzón informe v4 (Msg 12) antes del 30/10.

---

## Backlog activo — desde mensajes 5–9 (2026-10-25)

| Campo | Valor |
|-------|--------|
| **Actualizada** | 2026-10-28 23:55 (Chile) — cierre sesión nocturna |
| **Origen** | Isidora Msg 5; Giovanni Msg 6–9 / 19 / 21 |
| **Estado** | `en_curso` — T4, T6, T10 cerradas hoy; **siguiente Msg 18** |
| **Reglas de equipo** | Primero QA → luego PRD; nada directo/`--force` a `main` (solo PR); CI verde + cobertura ≥80 %; sin `Co-authored-by: Cursor`; credenciales propias |

### Orden sugerido (prioridad)

| # | Prioridad | Tarea | Mensaje | Hecho cuando |
|---|-----------|--------|---------|--------------|
| **T1** | P0 | CI verde: `black` en 3 archivos tuyos + PR | R4 #7 | `completada` — PR #11 mergeada (`2adb9cb`) |
| **T2** | P0 | Publicar NOC nuevo en **lab** (`index.html`) | R3 #5 | `completada` — 2026-10-25 en `/var/www/.../index.html` |
| **T3** | P1 | Desplegar `main` en **QA** (sandbox), validar motor, luego **PRD** (lab) | R4 #9 | `completada` — 2026-10-25 SSM 21/21 QA+PRD; smoke CLI/API OK |
| **T4** | P1 | API atribución **por línea** (`changes[]`) | R3 #5 | `completada` — 2026-10-28 PR **#49** |
| **T5** | P1 | Responder buzón Giovanni: OK despliegue PRD; Meraki key RO; `-AwsProfile` | R4 #6/#8/#9/#10/#11 | `completada` — msgs 6/8/9/10/11 `leído` + seguimiento |
| **T6** | P2 | Dashboard HTTPS (+ auth nginx); SG QA separado | R4 #8 | `completada` — 2026-10-28 PR **#50** |
| **T7** | P2 | IPsec SG solo WAN MX (cuando IP estable / sync automático) | R4 #6 | UDP 500/4500 no `0.0.0.0/0` — **abierta** |
| **T8** | P2 | Primera «foto» SoT + línea base | R4 #9 | `parcial` — baseline QA 27/10 + Meraki 28/10 (`qa/sot`); falta acuerdo `qa/sot`→`main` |
| **T9** | P3 | IAM propio (no `Cursor`); MFA; 2FA Meraki org | R4 #6 / #21 | MFA Cursor + rotar key `cristian` — **abierta** |
| **T10** | P1 | Extractor Meraki dhcp/storm/alerts + promote QA | R4 #19 §6.3 | `completada` — 2026-10-28 PR **#46** + `qa/sot` `49bf89a` |
| **Msg18** | P1 | API `GET /api/change-control` (+ UI Bitácora si plan B) | propio / R3 | **`pendiente` — próxima sesión** |

### Detalle T4 — atribución por línea (cerrada 2026-10-28)

| Campo | Valor |
|-------|--------|
| **PR** | #49 (`r2/t4-attribution-por-linea`) |
| **API** | `/api/attribution` → `changes[]`: operation, line, user, sourceIp, ts, channel (`ssh`\|`meraki`), confidence, evidence |
| **Hosts** | r1, r2 (syslog/RADIUS); meraki (change log Dashboard) |
| **Nota** | Sin match fino de comando → hereda usuario del host. Aviso: Msg 19 Isidora |

### Detalle T6 — HTTPS + auth QA (cerrada 2026-10-28)

| Campo | Valor |
|-------|--------|
| **PR** | #50 (`r2/t6-https-qa-persistente`) |
| **SG** | `security-netenforcer-qa` (443 temporal abierto; credencial demo por WhatsApp) |
| **NOC** | TLS autofirmado + `auth_basic` + fail2ban; HTTP→301 HTTPS |
| **Persistencia** | `bind-dashboard` → `https-qa.sh`; `ensure-https-qa-ec2.sh`; drop-in systemd |
| **Verify** | sandbox `http=301`, `https_noauth=401` |

### Detalle T10 — Meraki blind spot (cerrada 2026-10-28)

| Campo | Valor |
|-------|--------|
| **PR código** | #46 |
| **SoT QA** | Promote `--force` + push `origin/qa/sot` (`49bf89a`); sync disco OK |
| **Líneas** | `switch-dhcp-guard*`, `switch-storm*`, `alert *` |

### Detalle Msg 18 — change-control API ← **próxima sesión**

| Campo | Valor |
|-------|--------|
| **Estado** | `pendiente` (borrador en `Cristian_R2.md` Msg 18) |
| **Ya existe** | Tabla + escritura promote/rollback en `history_db.py`; `list_change_control_events` |
| **Falta motor** | `GET /api/change-control`, `GET /api/devices/{id}/change-control`; camelCase; tests mock; DSN vacío → `[]` |
| **Falta UI** | Bitácora/Eventos leen la API (Isidora o plan B R2) |
| **Criterio** | Tras Rollback/Promote en QA, Bitácora muestra el evento sin localStorage |

### En espera / no bloquear

- **SoT foto (T8):** baseline QA al día; `qa/sot` → `main` solo con acuerdo del equipo.  
- **F6 rollback:** `completada` en QA — motor + dashboard + escritura `change_control_events`.  
- **Promote baseline (CLI/demo):** `completada` 2026-10-17; promotes QA 27–28/10 OK.  
- **Alertas Slack/Teams:** módulo casi vacío — fuera del foco inmediato.  
- **T7 / T9:** hardening SG IPsec e IAM/MFA.

### Buzón (revisar al arrancar)

| Msg | De | Estado | Asunto (corto) |
|-----|-----|--------|----------------|
| 12 | Giovanni | `nuevo` | Informe Final v4 — revisión R2 + horas + capturas (**antes 30/10**) |
| 15 | Giovanni | `nuevo` | Meraki 27/10 (informativo) |
| 18 | Cristian | `nuevo` | Plan B API `change-control` ← **tarea activa** |
| 19 | Giovanni | `nuevo` | Auditoría QA + reglas + pendientes |
| 21 | Giovanni | `nuevo` | GH-05/08 OK; AWS-06/11 aceptados; MFA/key abiertas |
| → Isidora 19 | Cristian | enviado | T4 `changes[]` listo |
| → Giovanni 19 | Cristian | enviado | T6 HTTPS QA persistente |

---

## Archivo — Incorporar cambios planificados a la SoT (promote baseline)

| Campo | Valor |
|-------|--------|
| **Registrada** | 2026-09-02 |
| **Actualizada** | 2026-10-28 |
| **Fase** | 5 (GitOps / SoT) |
| **Estado** | `completada` — demo e2e lab 2026-10-17; promotes QA 27–28/10 OK |
| **Prioridad** | Media — ciclo GitOps operativo |

### Contexto

| Situación | Acción |
|-----------|--------|
| Cambio **no autorizado** | Alerta + atribución (+ rollback en QA si aplica) |
| Cambio **planificado y aprobado** | **Promote** a SoT (Git: `qa/sot` en QA) |

### Qué ya existe

| Pieza | Estado |
|-------|--------|
| SoT GitHub (`main` / `qa/sot`) + sync EC2 | ✅ |
| CLI `netenforcer sot promote` + tests | ✅ |
| Promote Meraki QA dhcp/storm/alerts | ✅ 2026-10-28 |
| Escritura `change_control_events` | ✅ |
| Lectura API change-control | ❌ Msg 18 |
| Rollback QA | ✅ |

### Uso

```powershell
netenforcer sot promote r1 --ticket CHG-042 --dry-run
netenforcer sot promote meraki --ticket QA-… --force   # solo baseline planificada
```

---

## Fase 6 (remediación / rollback) — estado en QA

| Campo | Valor |
|-------|--------|
| **Actualizada** | 2026-10-28 |
| **Estado** | `completada` en **QA** |
| **PRD** | No asumir sync en `netenforcer-lab` |

Motor + botones NOC + registro BD. Acuerdo cliente (solo alertas vs rollback en prod) = cierre de proyecto.

---

## Cómo marcar completada

Cambia `Estado` → `completada`, fecha, tabla de prioridad, entrada en `BITACORA.md`.
Si cambia contrato API → avisar a Isidora.
