# Tareas pendientes — Cristian Tapia (R2)

> **Uso:** al iniciar sesión en Cursor, pregunta *«¿qué tarea tengo?»* o
> *«¿cuál es mi tarea pendiente?»*. El asistente debe leer este archivo y
> responder con el **backlog activo** (abajo) y los mensajes `nuevo` en
> `Mensajes_Equipo/Cristian_R2.md`.

---

## Próxima sesión — tarea activa

| Campo | Valor |
|-------|--------|
| **Tarea** | **Sesión noche 01/11** — buzón Gio 33–35 + Isi 36 (ver plan abajo) |
| **Estado** | `en_curso` |
| **Prioridad** | P0 = checklist + diagramas + sync QA; P1 = bugs Rollback/GH-05 con Isi |
| **Hecho cuando** | Msg 33–36 `leído` + respuestas enviadas; checklist A2/B5/A5/A4 actualizado; sync sandbox |
| **Cómo arrancar** | Leer Msg 33 (checklist/T7) → 34 (diagramas) → 35 (auditoría) → 36 (Isi) |
| **En paralelo** | Sandbox `running` (Isi publicó #125); no pisar `AUTH_*` |
| **No hacer aún** | Promote `qa/sot`→`main` sin acuerdo · T7 (no aplica) · capturas PRD |

### Plan de trabajo ahora (01/11 noche)

| # | Pri | Qué | Origen | Notas |
|---|-----|-----|--------|-------|
| 1 | P0 | Actualizar `CHECKLIST_QA_A_PRD.md` (A2 acordado, B5 N/A, A5→apagar QA al pasar PRD, fechas 05–08/11, fw1.rules, host-fw PRD, A4 parcial) | Gio **Msg 33** | Responder a Gio |
| 2 | P0 | Ajustar diagramas arquitectura (L7+VLAN en Meraki; nota QA sin IPsec; paso 5a SoT = admin + 2 MFA) | Gio **Msg 34** | AWS-09 Cursor = riesgo aceptado (nada que hacer) |
| 3 | P0 | Sync `main` → sandbox **sin** pisar `AUTH_*`; incluir `deploy-lab-merged-ec2.sh` + `vtysh.conf` (FRR-04) | Gio **Msg 35** §5 + Isi **Msg 36** | Sandbox ya ON |
| 4 | P1 | GH-05: baseline / pragma en `test_auth.py` (con Isi) | Gio **Msg 35** + Isi **Msg 36** | Coordinar |
| 5 | P1 | Bug Rollback: `expectedLastCheck` por hora → contenido o aviso UI (con Isi) | Gio **Msg 35** §1 | Motor R2 + UI R3 |
| 6 | P1 | Meraki queda `pending_pipeline` tras Rollback OK (GET ya SoT) | Gio **Msg 35** §2 | Investigar estado post-rollback |
| 7 | P2 | Severidad puerto host apagado = «Crítico» ¿OK? | Gio **Msg 35** §3 | Decidir / documentar |
| 8 | P2 | Syslog L1 persistente en boot lab | Gio **Msg 35** §4 | Revisar lab-boot |
| 9 | P2 | AWS-10 rotar key `cristian` · GH-01/GH-08 (Pro / baseline) | Gio **Msg 35** | GH-01 sigue bloqueado sin Pro |
| — | — | ~~FRR-03/04 promote~~ | — | **FRR-04** ya R4/`vtysh.conf`; **FRR-03** riesgo aceptado (Gio) |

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
| **INF-cap** | P1 | Capturas Rollback + expediente | R4 Word | **`pendiente` — PRD 05–08/11** |
| **GH-01** | P1 | Proteger `main` | auditoría | **`pendiente` — GitHub Pro / Student Pack** |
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
| **Capturas** | Checklist `capturas_r2/`; obligatorias en **PRD 05–08/11** |
| **Diagramas** | PNG en `capturas_r2/` (#101) |

### Paso QA → PRD

- **Checklist canónico:** [`CHECKLIST_QA_A_PRD.md`](./CHECKLIST_QA_A_PRD.md) (fases A–D, dueños, no-hacer).
- **Ventana:** 05–08/11 · congelamiento 08/11 · video 09–12/11.
- **Hoy (31/10):** código listo; infra PRD (HA) **no** — lidera Constanza.

### En espera / no bloquear

- **T7:** SG compartido QA/PRD — Gio decide (Msg 34/35).
- **GH-01 / capturas PRD:** ventana 05–08/11 y GitHub Pro.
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
