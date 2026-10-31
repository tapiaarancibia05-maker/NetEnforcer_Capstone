# Tareas pendientes — Cristian Tapia (R2)

> **Uso:** al iniciar sesión en Cursor, pregunta *«¿qué tarea tengo?»* o
> *«¿cuál es mi tarea pendiente?»*. El asistente debe leer este archivo y
> responder con el **backlog activo** (abajo) y los mensajes `nuevo` en
> `Mensajes_Equipo/Cristian_R2.md`.

---

## Próxima sesión — tarea activa

| Campo | Valor |
|-------|--------|
| **Tarea** | **Prueba Meraki live** (Msg 30 protocolo) + T9 MFA manual |
| **Estado** | `pendiente` — L2 (#99) y Msg 30 (#98) en `main`; sandbox sync OK |
| **Prioridad** | P1 |
| **Hecho cuando** | `--simular` + Rollback L3/L7/VLAN en QA con aviso WhatsApp, respaldo, GET y bitácora |
| **Cómo arrancar** | `netenforcer rollback-meraki meraki --simular`; luego protocolo live. **T7:** esperar OK de Gio (SG compartido) |
| **No confundir** | Capturas PRD / GH-01 esperan. No tocar WAN MX ni SG/túnel sin avisar |

---

## Sesión 2026-10-31 (tarde Chile) — hecho hoy

Ambiente: **QA** (`netenforcer-sandbox`). SoT diff: rama `qa/sot`. Flujo: PR → `main` (**CI verde antes de merge**).

| # | Entrega | Evidencia |
|---|---------|-----------|
| 1 | Atribución Meraki: no cruzar switch-port ↔ appliance/ports | PR **#75** |
| 2 | Rollback Meraki firewall **L3** | PR **#76** |
| 3 | RAD-01 persistente en boot (`harden-radius-ec2.sh`) | PR **#77** |
| 4 | AUTH_DSN + rol `netenforcer_auth` (QA) | PR **#79** |
| 5 | Msg 28 deploy key: opción 2 + checklist cierre | PR **#85** |
| 6 | Informe v4: sección R2 (atribución + rollback) | PR **#86** |
| 7 | Informe: horas R2 12 h/sem × 10 = 120 h-h + checklist capturas | PR **#87** |
| 8 | Smoke QA post-merge (pytest correlate/L3 + RAD-01); sync código sandbox | PR **#88** (docs) |
| 9 | Rollback Meraki **L7** + **rename VLAN** | PR **#90** (lint de #90 corregido después en `main`) |
| 10 | Regla Cursor: CI en verde antes de `gh pr merge` | PR **#94** |
| 11 | Diagramas arquitectura (respaldo) | PR **#91** |

**Siguiente código:** L2 lab (Msg 25). **Informe:** capturas Rollback/expediente en **PRD 05–08/11**; validar horas con TeamWork si difiere.

---

## Sesión 2026-10-28 (noche Chile) — archivo

Ambiente: **QA**. Ver tabla histórica en bitácora / PRs **#46–#50**.

---

## Backlog activo — actualizado 2026-10-31 ~18:45 (Chile)

| Campo | Valor |
|-------|--------|
| **Actualizada** | 2026-10-31 (Chile) — post cola #75–#79 / #90 / Informe / regla CI |
| **Origen** | Giovanni Msg 22/25/27/28; Isidora change-control; plan sesión 31/10 |
| **Estado** | `en_curso` — Meraki remediación casi cerrada; **siguiente = L2 lab** |
| **Reglas de equipo** | Primero QA → luego PRD; nada directo/`--force` a `main` (solo PR); **CI verde** antes de merge (`.cursor/rules/ci-verde-antes-de-merge.mdc`); sin `Co-authored-by: Cursor`; credenciales propias |

### Orden sugerido (prioridad)

| # | Prioridad | Tarea | Mensaje | Hecho cuando |
|---|-----------|--------|---------|--------------|
| **T1** | P0 | CI verde: `black` en 3 archivos tuyos + PR | R4 #7 | `completada` — PR #11 |
| **T2** | P0 | Publicar NOC nuevo en **lab** | R3 #5 | `completada` — 2026-10-25 |
| **T3** | P1 | Desplegar `main` en QA → PRD | R4 #9 | `completada` — 2026-10-25 |
| **T4** | P1 | API atribución por línea `changes[]` | R3 #5 | `completada` — PR #49; endurecido #75 |
| **T5** | P1 | Responder buzón Giovanni (lote 6–11) | R4 | `completada` |
| **T6** | P2 | Dashboard HTTPS (+ auth nginx) QA | R4 #8 | `completada` — PR #50 |
| **T7** | P2 | IPsec SG solo WAN MX | R4 #6 | **pausada** — SG compartido; Msg 34 a Gio |
| **T8** | P2 | Foto SoT + línea base | R4 #9 | `parcial` — `qa/sot` al día; `qa/sot`→`main` con acuerdo |
| **T9** | P3 | IAM propio / MFA / 2FA Meraki | R4 #6/#21 | **abierta** (MFA Cursor parcial) |
| **T10** | P1 | Extractor Meraki dhcp/storm/alerts + promote QA | R4 #19 | `completada` — PR #46 |
| **Msg18** | P1 | API `GET /api/change-control` + UI Bitácora | propio / R3 | `completada` — **Isidora** (no hace falta plan B R2) |
| **Msg25-L3** | P1 | Rollback Meraki firewall L3 | R4 #25 | `completada` — PR **#76** |
| **Msg25-L7** | P1 | Rollback Meraki firewall L7 | R4 #25 | `completada` — PR **#90** |
| **Msg25-VLAN** | P1 | Rollback rename VLAN Meraki | R4 #25 | `completada` — PR **#90** |
| **Msg25-L2** | P1 | Rollback switches L2 lab | R4 #25 | `completada` — PR **#99** + smoke QA-L2-01 |
| **Msg22** | P1 | RAD-01 persistente en boot | R4 #22 | `completada` — PR **#77** |
| **Msg27** | P1 | Atribución switch-port ≠ MX ports | R4 #27 | `completada` — PR **#75** |
| **Msg28** | P2 | Deploy key write: alcance / retiro | R4 #28 | `completada` — respuesta opción 2, PR **#85** |
| **INF-sec** | P1 | Informe: sección motor/SoT/atribución/rollback | R4 | `completada` — PR **#86** |
| **INF-hrs** | P1 | Horas semanales R2 (Tabla 15) | R4 | `completada` (12 h/sem; validar TeamWork) — PR **#87** |
| **INF-cap** | P1 | Capturas Rollback (+ expediente con Isidora) | R4 Word | **`pendiente` — PRD 05–08/11** |
| **GH-01** | P1 | Proteger `main` (PR + checks) | auditoría | **`pendiente` — GitHub Pro / Student Pack** |
| **QA-sync** | P2 | Sync sandbox a `main` (código #90+) | propio | `completada` — #98/#99 en sandbox 31/10 |
| **Docs-PR** | P3 | Cerrar #74/#78 + PR Isi28/Conny18 | Gio WhatsApp | `en_curso` esta PR; #74/#78 CLOSED |
| **Msg30** | P0 | Rollback Meraki: negar ruleset vacío + `--simular` | R4 #30 | `completada` — PR **#98** |

### Detalle Msg 25 — remediación Meraki / L2

| Campo | Valor |
|-------|--------|
| **L3** | PUT `l3FirewallRules` (sin Default rule) — #76 |
| **L7** | PUT `l7FirewallRules` — #90 |
| **VLAN** | PUT `appliance/vlans/{id}` solo `name` — #90 |
| **L2 lab** | **Pendiente** — `acc1`–`acc3`, `sw-transito-aaa` |
| **Tests** | `tests/remediacion/test_meraki_rollback.py` (L3/L7/VLAN) |
| **NOC** | Avisada Isidora (Msg 26): habilitar Rollback si aún dice «no soportado» en L7/VLAN |

### Detalle Msg 18 — change-control (cerrada por R3)

| Campo | Valor |
|-------|--------|
| **Estado** | `completada` (Isidora: API + pestaña Bitácora) |
| **Plan B R2** | No aplicar; borrador Msg 18 se puede marcar `leído` / archivar |

### Informe Final — R2

| Campo | Valor |
|-------|--------|
| **Sección Word** | Actualizada (atribución por recurso; rollback L3/L7/VLAN) |
| **Horas** | 12 h/semana × 10 = 120 h-h (Git + bitácora); confirmar TeamWork |
| **Capturas** | Checklist en `01_Documentacion/Informe_Final/capturas_r2/`; obligatorias en **PRD** |
| **Plazo sección/horas** | Antes del **05/11** (horas ya informadas a Gio; capturas después del paso QA→PRD) |

### En espera / no bloquear

- **SoT foto (T8):** `qa/sot` → `main` solo con acuerdo del equipo.
- **Deploy key write:** solo mientras pruebas Actualizar SoT; retiro cierre QA **02/12**.
- **Alertas Slack/Teams:** fuera del foco inmediato.
- **T7 / T9:** hardening SG IPsec e IAM/MFA.
- **F6 Meraki + L2:** L3/L7/VLAN (#76/#90) + Msg 30 (#98) + L2 lab (#99) en `main`; PRD no asumir sync.

### Buzón (revisar al arrancar)

Muchos siguen en `nuevo` aunque el trabajo ya está hecho. Priorizar marcar `leído` cuando corresponda.

| Msg | De | Estado archivo | Acción sugerida |
|-----|-----|----------------|-----------------|
| 12 | Giovanni | `leído` | Informe — sección/horas hechas; capturas PRD |
| 15 | Giovanni | `nuevo` | Informativo Meraki — marcar `leído` si ya asimilado |
| 18 | Cristian | `nuevo` | Plan B **obsoleto** — marcar `leído` / archivar |
| 19 / 21 / 23 / 24 | Gio / Isi | `nuevo` | Revisar y marcar `leído` (mayormente cubiertos) |
| 25 | Giovanni | `leído` | L2 lab = tarea activa |
| 28 | Giovanni | `leído` | Respuesta enviada |

---

## Archivo — Incorporar cambios planificados a la SoT (promote baseline)

| Campo | Valor |
|-------|--------|
| **Registrada** | 2026-09-02 |
| **Actualizada** | 2026-10-31 |
| **Fase** | 5 (GitOps / SoT) |
| **Estado** | `completada` — demo e2e lab; promotes QA OK |
| **Prioridad** | Media — ciclo GitOps operativo |

### Qué ya existe

| Pieza | Estado |
|-------|--------|
| SoT GitHub (`main` / `qa/sot`) + sync EC2 | ✅ |
| CLI `netenforcer sot promote` + tests | ✅ |
| Promote Meraki QA | ✅ |
| Escritura `change_control_events` | ✅ |
| Lectura API change-control | ✅ (Isidora) |
| Rollback Meraki MS/MX/L3/L7/VLAN | ✅ |
| Rollback L2 lab | ❌ Msg 25 resto |

### Uso

```powershell
netenforcer sot promote r1 --ticket CHG-042 --dry-run
netenforcer sot promote meraki --ticket QA-… --force   # solo baseline planificada
```

---

## Fase 6 (remediación / rollback) — estado

| Campo | Valor |
|-------|--------|
| **Actualizada** | 2026-10-31 |
| **Estado QA Meraki** | L3/L7/VLAN + puertos MS/MX en `main` |
| **Estado QA L2 lab** | `pendiente` |
| **PRD** | No asumir sync en `netenforcer-lab` |

Acuerdo cliente (solo alertas vs rollback en prod) = cierre de proyecto.

---

## Cómo marcar completada

Cambia `Estado` → `completada`, fecha, tabla de prioridad, entrada en `BITACORA.md`.
Si cambia contrato API → avisar a Isidora.
**No push a `main` sin CI verde** (regla Cursor + equipo).
