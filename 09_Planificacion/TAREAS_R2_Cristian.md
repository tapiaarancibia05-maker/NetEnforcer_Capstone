# Tareas pendientes — Cristian Tapia (R2)

> **Uso:** al iniciar sesión en Cursor, pregunta *«¿qué tarea tengo?»* o
> *«¿cuál es mi tarea pendiente?»*. El asistente debe leer este archivo y
> responder con el **backlog activo** (abajo) y los mensajes `nuevo` en
> `Mensajes_Equipo/Cristian_R2.md`.

---

## Próxima sesión — tarea activa

| Campo | Valor |
|-------|--------|
| **Tarea** | **Msg 18** — API `change-control` (expediente BD) |
| **Estado** | `pendiente` — T4 y T6 cerradas |
| **Prioridad** | P1 |
| **Cómo arrancar** | Preguntar *«¿qué tarea tengo?»* → Msg 18 si Isidora no toma el expediente |

---

## Backlog activo — desde mensajes 5–9 (2026-10-25)

| Campo | Valor |
|-------|--------|
| **Actualizada** | 2026-10-28 (noche Chile, post-T6) |
| **Origen** | Isidora Msg 5; Giovanni Msg 6–9 (+ auditoría Msg 19/21) |
| **Estado** | `en_curso` — **T4 y T6 completadas**; siguiente Msg 18 |
| **Reglas de equipo** | Primero QA → luego PRD; nada directo/`--force` a `main` (solo PR); CI verde + cobertura ≥80 %; sin `Co-authored-by: Cursor`; credenciales propias |

### Orden sugerido (prioridad)

| # | Prioridad | Tarea | Mensaje | Hecho cuando |
|---|-----------|--------|---------|--------------|
| **T1** | P0 | CI verde: `black` en 3 archivos tuyos + PR | R4 #7 | `completada` — PR #11 mergeada (`2adb9cb`) |
| **T2** | P0 | Publicar NOC nuevo en **lab** (`index.html`) | R3 #5 | `completada` — 2026-10-25 en `/var/www/.../index.html` |
| **T3** | P1 | Desplegar `main` en **QA** (sandbox), validar motor, luego **PRD** (lab) | R4 #9 | `completada` — 2026-10-25 SSM 21/21 QA+PRD; smoke CLI/API OK |
| **T4** | P1 | API atribución **por línea** (`changes[]`: user, sourceIp, ts, …) | R3 #5 | `completada` — 2026-10-28 (`changes[]` ssh+meraki en `/api/attribution`) |
| **T5** | P1 | Responder buzón Giovanni: OK despliegue PRD; Meraki key RO; `-AwsProfile` | R4 #6/#8/#9/#10/#11 | `completada` respuesta — msgs 6/8/9/10/11 `leído` + seguimiento; PR #10 motor ×3 OK |
| **T6** | P2 | Dashboard HTTPS (+ auth nginx); empezar QA con SG separado | R4 #8 | `completada` — 2026-10-28: SG `security-netenforcer-qa`; HTTPS+auth restaurado y persistente (`https-qa.sh` + bind) |
| **T7** | P2 | IPsec SG solo WAN MX (cuando IP estable / sync automático) | R4 #6 | UDP 500/4500 no `0.0.0.0/0` — **abierta** |
| **T8** | P2 | Primera «foto» SoT + línea base (cuando R4 avise topología/auditorías) | R4 #9 | `parcial` — baseline QA 27/10 + Meraki dhcp/storm/alerts 28/10 (`qa/sot`); PRD/`main` SoT cuando el equipo decida |
| **T9** | P3 | IAM propio (no `Cursor`); MFA; 2FA Meraki org | R4 #6 / #21 | CloudTrail atribuye a tu usuario; MFA Cursor + rotar key `cristian` (Msg 21) — **abierta** |
| **T10** | P1 | Extractor Meraki: DHCP guard / storm / alerts (blind spot Msg 19 §6.3) | R4 #19 | `completada` — PR #46 + promote `qa/sot` `49bf89a` (ticket `QA-MERAKI-BLINDSPOT-20261028`) |

### Detalle T1 — black (rápido)

```powershell
cd 03_Codigo_Fuente
# venv con black==24.4.2 (misma versión que CI)
black --line-length 100 `
  src/netenforcer/atribucion/syslog_lab.py `
  src/netenforcer/dashboard/service.py `
  src/netenforcer/diff_engine/meraki_devices.py
# Rama + PR (no push directo a main)
```

### Detalle T2 — publicar dashboard lab

```bash
# En netenforcer-lab por SSM, repo al día:
git pull
sudo cp "11_Diseño_Dashboard/NetEnforcer_Dashboard.html" /var/www/netenforcer-dashboard/index.html
# Verificar http://<IP-lab>/ → #eventos con columnas nuevas
```

### Detalle T3 — despliegue código

**Estado:** `completada` 2026-10-25 (SSM 21/21 QA→PRD; smoke CLI/API OK).

1. Sync app/`main` primero en **sandbox** (QA).  
2. Correr extract/diff o pipeline; revisar r1–fw1 + meraki.  
3. Con OK → mismo despliegue en **lab** (tú como integración, salvo que delegues a R4).  
4. Documentar en bitácora; avisar Isidora si cambia contrato API.

### Detalle T4 — atribución por línea (motor) ← **completada**

| Campo | Valor |
|-------|--------|
| **Estado** | `completada` 2026-10-28 |
| **Contrato** | `11_Diseño_Dashboard/README.md` («Atribución por línea») |
| **Entrega** | `correlate.py` + `AttributionView.changes`; canal `ssh` (syslog) y `meraki` (change log); API.md; tests |
| **Nota** | Syslog AAA actual no trae cada comando: si no hay match fino, se hereda el usuario del host. `sourceIp` solo si el log trae `from=`/`ip=`/… |

### Detalle T6 — HTTPS + auth QA (cerrada 2026-10-28)

| Campo | Valor |
|-------|--------|
| **Estado** | `completada` |
| **SG** | `security-netenforcer-qa` (ya asignado; 443 temporal a `0.0.0.0/0` hasta cierre créditos) |
| **NOC** | TLS autofirmado + `auth_basic` + fail2ban; HTTP→301 HTTPS |
| **Persistencia** | `https-qa.sh` tras `bind-dashboard`; `ensure-https-qa-ec2.sh`; drop-in systemd |
| **Verify** | `http=301`, `https_noauth=401` en sandbox |

### Detalle T10 — Meraki blind spot (cerrada 2026-10-28)

| Campo | Valor |
|-------|--------|
| **Estado** | `completada` |
| **Código** | PR #46 → `main` (`switch/dhcpServerPolicy`, `stormControl`, `alerts/settings`) |
| **SoT QA** | Promote + push `origin/qa/sot` (`49bf89a`); disco sandbox sync OK; recheck `netenforcer meraki` exit 0 |

### En espera / no bloquear

- **SoT foto (T8):** baseline QA ya actualizada; promover `qa/sot` → `main` solo con acuerdo del equipo.  
- **F6 rollback:** `completada` en QA (2026-10-28) — módulo + dashboard + `change_control_events`.  
- **Promote baseline (CLI/demo):** `completada` (2026-10-17); promotes QA posteriores documentados en bitácora.  
- **Msg 18 (change-control API):** plan B si Isidora no expone el expediente en Bitácora/Eventos; **no** sustituye T4.

### Buzón `nuevo` (revisar al arrancar)

| Msg | De | Asunto (corto) |
|-----|-----|----------------|
| 12 | Giovanni | Borrador v4 Informe Final — revisión rol R2 + horas + capturas (antes 30/10) |
| 15 | Giovanni | Meraki 27/10 (WAN DHCP, AP, Wi-Fi prueba) — informativo |
| 18 | Cristian (borrador) | Plan B API `change-control` |
| 19 | Giovanni | Auditoría QA + reglas obligatorias + pendientes R2 |
| 21 | Giovanni | GH-05/08 cerrados; AWS-06/11 aceptados; AWS-09 MFA abierta; rotar key |

---

## Archivo — Incorporar cambios planificados a la SoT (promote baseline)

| Campo | Valor |
|-------|--------|
| **Registrada** | 2026-09-02 |
| **Actualizada** | 2026-10-28 |
| **Fase** | 5 (GitOps / SoT) |
| **Estado** | `completada` — demo e2e lab 2026-10-17 (`CHG-PROMOTE-20261017` en r1); promotes QA posteriores OK |
| **Prioridad** | Media — ciclo GitOps (promote) operativo |

### Contexto (qué problema resuelve)

Hoy NetEnforcer detecta **drift** (lab ≠ SoT en Git) y atribuye quién cambió.
Eso sirve para cambios **no autorizados**. El otro camino legítimo del ciclo
GitOps:

> Cuando hay un **cambio planificado y aprobado** por red/arquitectura, no debe
> quedar como error para siempre: la **nueva SoT en Git** debe actualizarse
> para reflejar la realidad aprobada.

| Situación | Significado del drift | Acción correcta |
|-----------|----------------------|-----------------|
| Cambio **no autorizado** | Desviación vs política | Alerta + atribución (+ rollback si el cliente lo aprueba; F6 en QA) |
| Cambio **planificado y aprobado** | Lab correcto; Git desactualizado | **Incorporar a SoT** (promote baseline) |

La aprobación formal vive en **Git** (commit/PR/merge; en QA → rama `qa/sot`).

### Flujo objetivo

```
Ventana de cambio / ticket
        ↓
Aplicar config en lab (operador)
        ↓
Extract (netenforcer extract / pipeline)
        ↓
¿Coincide con lo aprobado?
        ├─ Sí → Promover a SoT → commit + push (qa/sot o main) → EC2 sync → diff: sync
        └─ No → drift real → investigar / rollback
```

### Qué ya existe en el repo

| Pieza | Estado |
|-------|--------|
| SoT en GitHub `04_Source_of_Truth/` | ✅ (`main` PRD; `qa/sot` QA) |
| Sync EC2 (`sync-sot-github-ec2.sh`) | ✅ |
| Extract + diff + atribución | ✅ |
| Docs promote en `04_Source_of_Truth/README.md` | ✅ |
| CLI `netenforcer sot promote` | ✅ |
| Tests `tests/sot/test_promote.py` | ✅ |
| Bloqueo Meraki demo (salvo `--force`) | ✅ |
| Demo end-to-end en lab (r1 → promote → sync) | ✅ 2026-10-17 |
| Promote Meraki QA (dhcp/storm/alerts) | ✅ 2026-10-28 (`--force` + ticket) |
| Historial / expediente `change_control_events` | ✅ (escritura); lectura API Msg 18 pendiente |
| Ventana / `drift_planned` | ❌ opcional |
| Rollback (lab ← SoT) / Auto-Remediar | ✅ en **QA** (2026-10-28) |
| API `POST .../promote-sot` | ❌ opcional (Isidora) |

### Uso

```powershell
netenforcer sot promote r1 --ticket CHG-042 --dry-run
netenforcer sot promote r1 --ticket CHG-042
# Meraki: solo con --force y ticket de cambio planificado / baseline
netenforcer sot promote meraki --ticket QA-… --force
```

**Regla Meraki:** el bloqueo sin `--force` evita borrar drift de **demo** por
error. Sí se puede promover con `--force` cuando es **baseline planificada**
(ticket explícito), como `QA-MERAKI-BLINDSPOT-20261028`.

### Entregables

1. ~~Documentación~~
2. ~~CLI~~
3. ~~Tests~~
4. ~~Demo lab~~ — r1 cambio planificado → promote → push → sync API
5. Opcional: `drift_planned` / API UI

### Referencias

- `03_Codigo_Fuente/src/netenforcer/sot/promote.py`
- `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`

---

## Fase 6 (remediación / rollback) — estado en QA

| Campo | Valor |
|-------|--------|
| **Fecha decisión original** | 2026-10-14 (diferida hasta acuerdo cliente) |
| **Actualizada** | 2026-10-28 |
| **Estado** | `completada` en **QA** (sandbox) — motor + dashboard + expediente BD |
| **PRD** | No asumir desplegado en `netenforcer-lab` salvo sync explícito |

Implementado en QA: rollback FRR/L2/iptables/Meraki MS, extract post-rollback,
pipeline refresh, botones NOC y registro en `change_control_events`.

La decisión de producto con el cliente (solo alertas vs alertas + rollback en
producción) sigue siendo un tema de cierre; el código piloto ya está en QA.

---

## Cómo marcar completada

Cuando una tarea del backlog pase a hecha: cambia `Estado` a `completada`,
añade fecha, actualiza la tabla de prioridad y deja entrada en `BITACORA.md`.
Si cambia contrato API, avisar a Isidora.
