# Tareas pendientes — Cristian Tapia (R2)

> **Uso:** al iniciar sesión en Cursor, pregunta *«¿qué tarea tengo?»* o
> *«¿cuál es mi tarea pendiente?»*. El asistente debe leer este archivo y
> responder con el **backlog activo** (abajo) y los mensajes `nuevo` en
> `Mensajes_Equipo/Cristian_R2.md`.

---

## Próxima sesión — tarea activa

| Campo | Valor |
|-------|--------|
| **Tarea** | AAA-03 cerrado en lab; Fig.11 atribuida (`DR-1111-044`); liberar Informe WA |
| **Estado** | `en_curso` (11/11 ~19:10) — drift r2 abierto con usuario **cristian** para verificación auditor |
| **Repo** | Regla `ne-acceso` + capturas `03_drift_atribuido_*`; Informe v10 ya en `main` |
| **EC2** | `netenforcer-lab` **running** · Drift 1 (r2 atribuido) · **apagar al cerrar** |
| **Plazo duro** | Informe R2 → **sábado 14/11 23:59** (Msg **59** Gio) |
| **Buzón** | Msg **79** a Gio (AAA-03); liberar Informe por WhatsApp cuando Gio confirme |
| **No hacer** | `docker exec` para conf · Sandbox · force `main` · secretos en buzón |

---

## Pauta de ahora (miércoles 11/11 tarde) — empezar aquí

### Bloque 0 — Higiene (5 min)

| # | Qué |
|---|-----|
| 0.1 | Revisar working tree local (hay diffs en `TAREAS`, `BITACORA`, `Cristian_R2`, `capturas_r2/README`, `NetEnforcer_Dashboard.html`) — stash o commit por PR; no mezclar con el código del plan |
| 0.2 | Confirmar lab: ¿hace falta encendido para Fig. 11? Si sí, dejar running; si no, apagar al cerrar |

### Bloque A — Código P0 (~45–60 min)

| # | Qué | Criterio de listo | Msg |
|---|-----|-------------------|-----|
| A1 | **`boot_guard`:** si no hay `lab-boot.ready` tras boot reciente / servicio `failed` → `labReady: false` + mensaje claro (alt. **A** recomendada; B = archivo `.failed` con Conny) | Tests pytest; `GET /api/lab` coherente | **57** |
| A2 | PR `r2/labready-boot-failed` → CI verde → merge → sync API en PRD | Conny puede verificar tras un boot fallido | **57** |
| A3 | Responder Msg 57 (y acuse 55/56) en buzón Conny | Estado `leído` + Msg nuevo | **55–57** |

### Bloque B — Seguridad P1 (~20–30 min)

| # | Qué | Criterio de listo | Msg |
|---|-----|-------------------|-----|
| B1 | `detect-secrets scan --baseline .secrets.baseline` + marcar FP bitácora (GH-05) y 2 cadenas tests (GH-08) | Auditoría: GH-05/08 cumplen | **58** |
| B2 | PR corta + respuesta a Gio en buzón | Msg leído + alternativa A hecha | **58** |

### Bloque C — Informe Final (~60–90 min; plazo 14/11)

| # | Qué | Criterio de listo | Msg |
|---|-----|-------------------|-----|
| C0 | WhatsApp: «tomo el Informe» (v7 ya en `main`) | Nadie más editando | **59** |
| C1 | Confirmar redacción SoT / `prd/sot` (promote #223+#224) | Comentario Gio en Word cerrado | **59** |
| C2 | Atribución: fwb / MX sin usuario — confirmar limitación o matiz | Texto en Informe | **59** |
| C3 | **Fig. 11 Rollback** en PRD (paso a paso en `capturas_r2/README.md`) → PNG en carpeta → insertar como Figura | Captura sin IP pública | **59** |
| C4 | Guardar como **v8** (no pisar v7), control de cambios, PR + bitácora; WhatsApp «libero Informe v8» | PR mergeada | **59** |

### Orden sugerido hoy

```
0 higiene → A1–A3 labReady-fail → B1–B2 baseline → C0 aviso WA → C3 Fig.11 si lab ON → C1/C2 texto → C4 v8 (o mañana si se corta)
```

### Criterio de éxito al cerrar hoy

- [ ] Msg 57 resuelto en `main` + PRD (o PR abierta con CI verde).
- [ ] Msg 58 baseline actualizado (o PR abierta).
- [ ] Al menos Fig. 11 sacada **o** texto SoT/atribución avanzado en borrador local.
- [ ] Buzón 55–58 respondido/leído; 59 en progreso.
- [ ] Lab apagado si nadie más prueba.

---

## Backlog post-freeze (referencia)

| # | Pri | Qué | Origen |
|---|-----|-----|--------|
| 1 | P0 | labReady falso si boot falló | Msg **57** |
| 2 | P1 | GH-05 / GH-08 baseline | Msg **58** |
| 3 | P1 | Informe: SoT, atribución, Fig. 11 → v8 | Msg **59** (plazo **14/11**) |
| 4 | P2 | Acuses Conny 55/56 (SoT-on-boot ya en #232/#233) | Msg **55–56** |

**Hecho pre-freeze (referencia):** #209 candado · #211 vtysh/bgpd/ops · #188+#223+#224 SoT · #220/#221 labReady UI.

---

## Archivo — plan 03/11 (cierre fino GH/C1)

| Campo | Valor |
|-------|--------|
| **Estado** | parcialmente obsoleto — ver plan 06/11 arriba |
| **Hecho** | GH-01/03; Msg 60 Cursor sin consola (luego recreaste consola 04/11) |
| **Pendiente legacy** | C1 durable `c1-post-sync-ec2.sh` si aún no está en `main` |

---


## Sesión 2026-11-01 (domingo Chile) — pauta de trabajo

**Repo local:** al día con `origin/main` (`f129073`, +#105/#106 Isidora).  
**EC2:** sandbox `running` · lab `stopped`.  
**PRs abiertas (ajenas):** [#108](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/108) host-fw QA (CI verde); [#109](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/109) docs Conny (Msg 32 a ti).

### Orden sugerido hoy

| # | Prioridad | Qué hacer | Notas |
|---|-----------|-----------|-------|
| 1 | P0 | ~~Msg 31 (Isi) + Msg 32 (Conny)~~ | **leídos** 01/11; #108/#109 vía PR integración R2 |
| 2 | P0 | Obtener clave temporal `cristian` (canal privado Isi) → login NOC QA → cambiar clave + MFA | Sin esto no hay Rollback desde UI |
| 3 | P1 | ~~**QA-MRK live** A3~~ | **PASS 01/11** QA-MRK-01/03/04 (SSM; GET OK; bitácora) |
| 4 | P1 | Responder a Constanza: fecha para meter **banner + password vtysh** en `qa/sot` (FRR-03/04) | Ella aplica en lab containers; tú promotes a SoT QA |
| 5 | P2 | Smoke L2-02/03 si sobra tiempo (master / MTU) vía NOC tras login | L2-01 ya OK 31/10 |
| 6 | — | ~~T9 MFA IAM `Cursor`~~ | **Cancelado 01/11:** `Cursor` solo programa (CLI/SSM); no es operador NOC |
| 7 | Fin día | Bitácora + mensajes respuesta Isi/Conny; **apagar sandbox** (Conny pidió a Gio; tú puedes) | Lab no tocar |

### Cuidado operativo (Msg 31 Isi)

- Sync/código a sandbox: **no** pisar `AUTH_PROVIDER`, `AUTH_SECRET_KEY`, `AUTH_COOKIE_SECURE`, `AUTH_SERVICE_TOKEN_FILE`.
- `curl` local a `/api/*` → 401; usar sesión o service token (solo GET).
- Backups `db-sot`: ya hay `auth_*` reales en QA.

### Espera (sin bloqueo de la pauta)

| Ítem | Quién |
|------|--------|
| Merge #108 / #109 | Gio o Conny |
| T7 SG IPsec | Gio (Msg 34–36) |
| HA en lab (B1–B4) | Constanza avisa antes de encender lab |
| Capturas PRD / GH-01 | 05–08/11 / GitHub Pro |

---

## Sesión 2026-10-31 (noche Chile) — hecho hoy

Ambiente: **QA** (`netenforcer-sandbox`). SoT diff: rama `qa/sot`. Flujo: PR → `main` (**CI verde**).

| # | Entrega | Evidencia |
|---|---------|-----------|
| 1–11 | Cola mañana/tarde (#75–#94, Informe, docs) | ver tabla sesión tarde (abajo / bitácora) |
| 12 | Msg 30: ruleset vacío + `--simular` / `simulate` | PR **#98** |
| 13 | Rollback L2 lab (`acc1`–`acc3`, `sw-transito-aaa`) | PR **#99** |
| 14 | Sync sandbox + smoke QA-L2-01 (`acc2` eth3) | SSM + bitácora |
| 15 | Diagramas PNG en `capturas_r2/` | PR **#101** |
| 16 | Mensajes desbloqueo: Isi 31, Conny 20, Gio 34–35 | PR **#100** / **#102** |
| 17 | Docs Isi28 + Conny18; #74/#78 CLOSED | PR **#97** |

**Siguiente:** FRR-03/04 → `qa/sot` + login `cristian`. **Espera:** T7 (Gio), capturas PRD 05–08/11, GH-01 Pro.

---

## Sesión 2026-10-31 (tarde Chile) — archivo (resumen)

| # | Entrega | Evidencia |
|---|---------|-----------|
| 1 | Atribución Meraki switch vs MX | **#75** |
| 2 | Rollback Meraki L3 | **#76** |
| 3 | RAD-01 boot | **#77** |
| 4 | AUTH_DSN QA | **#79** |
| 5–8 | Deploy key, Informe, horas, smoke docs | **#85–#88** |
| 9 | Rollback L7 + VLAN | **#90** |
| 10–11 | Regla CI Cursor + diagramas | **#94**, **#91** |

---

## Backlog activo — actualizado 2026-10-31 ~20:00 (Chile)

| Campo | Valor |
|-------|--------|
| **Actualizada** | 2026-10-31 ~20:00 (Chile) — post #98/#99/#100/#101/#102 |
| **Origen** | Gio Msg 25/30 + luz verde WhatsApp; Isi NOC; Conny PRD |
| **Estado** | `en_curso` — motor + **Meraki live A3 PASS**; sigue FRR/`cristian`/T7 |
| **Reglas** | QA primero; PR + **CI verde**; sin force a `main`; sin WAN MX; SG/túnel/PRD solo con aviso a Gio |
| **EC2 ahora** | sandbox `running` · lab `stopped` |

### Orden sugerido (prioridad)

| # | Prioridad | Tarea | Mensaje | Hecho cuando |
|---|-----------|--------|---------|--------------|
| **QA-MRK** | P1 | Prueba live L3/L7/VLAN (+ simular primero) | R4 #30 | `completada` 01/11 — 01/03/04 PASS |
| **QA-L2** | P2 | Smoke QA-L2-02/03 (master / MTU) vía NOC | R4 #25 | sync tras Rollback |
| **T9** | P2 | MFA IAM `Cursor` / 2FA Meraki | R4 #6/#21 | **IAM Cursor: cancelado** (solo prog.). 2FA Meraki / MFA NOC `cristian` = aparte |
| **T7** | P2 | IPsec SG solo WAN MX | R4 #6 | **pausada** — Msg 34/35; espera OK Gio |
| **INF-cap** | — | Capturas Rollback + expediente | R4 Word | **`cancelada` 02/11** — D4 fuera de tareas R2 |
| **AWS-10** | P2 | Rotar access key `cristian` (>90 d) | auditoría Msg 39 | **`completada` 02/11** — Msg 50 Gio |
| **GH-01** | P1 | Proteger `main` | auditoría | **`pendiente`** — academic OK 01/11; Pack usable ~**04/11**; luego Rules en `main` |
| **GH-08** | P2 | Alta entropía `test_rollback_frr_fw` | Msg 39 | **`completada`** — pragma #135 |
| **T8** | P2 | Foto SoT `qa/sot`→`main` | R4 #9 | `parcial` — solo con acuerdo equipo |
| **T1–T6, T10** | — | (histórico) | — | `completada` |
| **Msg18** | — | change-control API/UI | R3 | `completada` (Isidora) |
| **Msg22** | — | RAD-01 boot | R4 #22 | `completada` — #77 |
| **Msg25-*** | — | L3/L7/VLAN/L2 | R4 #25 | `completada` — #76/#90/#99 |
| **Msg27** | — | Atribución switch ≠ MX | R4 #27 | `completada` — #75 |
| **Msg28** | — | Deploy key alcance | R4 #28 | `completada` — #85 |
| **Msg30** | — | Ruleset vacío + simular | R4 #30 | `completada` — #98 + live 01/11 |
| **INF-sec / INF-hrs** | — | Sección + horas Informe | R4 | `completada` — #86/#87 (TeamWork opcional) |
| **QA-sync** | — | Sync sandbox a main | propio | `completada` — 31/10 |
| **Docs-PR** | — | #74/#78 + Isi28/Conny18 | Gio | `completada` — #97 |

### Detalle remediación (Msg 25 + 30) — código cerrado

| Campo | Valor |
|-------|--------|
| **L3 / L7 / VLAN** | #76 / #90 — gate vacío + simular #98 |
| **L2 lab** | #99 + smoke QA-L2-01 |
| **CLI** | `netenforcer rollback-meraki … --simular` |
| **API** | body `simulate` / `simular: true` (`API.md`) |
| **NOC** | Isi Msg 31: habilitar Rollback L2 / L7/VLAN si aún oculto |
| **Pendiente R2** | Solo **prueba live** Meraki con protocolo |

### Informe Final — R2

| Campo | Valor |
|-------|--------|
| **Sección Word** | OK (atribución + rollback) |
| **Horas** | 12 h/sem × 10 = 120 h-h; TeamWork si difiere |
| **Capturas** | **N/A** 02/11 — D4 eliminada del backlog R2 |
| **Diagramas** | PNG en `capturas_r2/` (#101) |

### Paso QA → PRD

- **Checklist canónico:** [`CHECKLIST_QA_A_PRD.md`](./CHECKLIST_QA_A_PRD.md) (fases A–D, dueños, no-hacer).
- **Ventana:** 05–08/11 · congelamiento 08/11 · video 09–12/11.
- **Hoy (31/10):** código listo; infra PRD (HA) **no** — lidera Constanza.

### En espera / no bloquear

- **T7:** SG compartido QA/PRD — Gio decide (Msg 34/35).
- **GH-01:** academic aprobado; beneficios ~04/11 → activar branch protection (no bloquea video).
- **AWS-10:** cerrado 02/11 (keys `cristian` rotadas).
- **T8 SoT foto:** acuerdo de equipo antes de `qa/sot`→`main` (checklist A2).
- **Alertas Slack/Teams:** fuera de foco.
- **Deploy key write:** retiro cierre QA **02/12**.

### Buzón R2 (`Cristian_R2.md`)

Sin mensajes `nuevo` pendientes de lectura (Msg 30 marcado `leído`).  
Avisos enviados: Isi **31**, Conny **20**, Gio **34–35**.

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
| Rollback Meraki MS/MX/L3/L7/VLAN + simular/guard | ✅ |
| Rollback L2 lab | ✅ (#99) |

### Uso

```powershell
netenforcer sot promote r1 --ticket CHG-042 --dry-run
netenforcer sot promote meraki --ticket QA-… --force   # solo baseline planificada
netenforcer rollback-meraki meraki --simular
```

---

## Fase 6 (remediación / rollback) — estado

| Campo | Valor |
|-------|--------|
| **Actualizada** | 2026-10-31 ~20:00 |
| **Estado QA Meraki** | Código completo (L3/L7/VLAN + guard + simular); **live pendiente** |
| **Estado QA L2 lab** | Código + smoke-01 OK; opcional -02/-03 |
| **PRD** | No asumir sync en `netenforcer-lab` |

Acuerdo cliente (solo alertas vs rollback en prod) = cierre de proyecto.

---

## Cómo marcar completada

Cambia `Estado` → `completada`, fecha, tabla de prioridad, entrada en `BITACORA.md`.
Si cambia contrato API → avisar a Isidora.
**No push a `main` sin CI verde** (regla Cursor + equipo).
