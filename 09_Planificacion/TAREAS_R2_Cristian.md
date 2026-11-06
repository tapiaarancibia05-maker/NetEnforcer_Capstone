# Tareas pendientes — Cristian Tapia (R2)

> **Uso:** al iniciar sesión en Cursor, pregunta *«¿qué tarea tengo?»* o
> *«¿cuál es mi tarea pendiente?»*. El asistente debe leer este archivo y
> responder con el **backlog activo** (abajo) y los mensajes `nuevo` en
> `Mensajes_Equipo/Cristian_R2.md`.

---

## Próxima sesión — tarea activa

| Campo | Valor |
|-------|--------|
| **Tarea** | **Sesión 06/11 noche** — arrancar P0 (Msg 53) + higiene docs |
| **Estado** | `en_curso` (06/11 ~19:30 Chile) |
| **Repo** | `main` = `d7fcb4d` (+ WIP local: TAREAS, bitácora plan, `.cursor/commands/`) |
| **EC2** | `netenforcer-lab` **running** · sandbox no usar |
| **Freeze** | **08/11** (domingo) — quedan ~1,5 días |
| **Buzón** | msgs **48–53** aún `nuevo` |
| **No hacer** | Sandbox · force `main` · secretos en buzón · apagar lab sin avisar si Isi/Gio prueban |

---

## Pauta de hoy (viernes 06/11 noche) — empezar aquí

### Bloque 0 — Higiene (10–15 min) antes de código

| # | Qué | Detalle |
|---|-----|---------|
| 0.1 | PR docs del plan | Rama `r2/plan-pre-freeze-0611`: `TAREAS_R2_Cristian.md` + entrada bitácora + opcional `.cursor/commands/` (`/revisar`, `/guarda`). CI verde → merge |
| 0.2 | WhatsApp corto a Isi | «¿Cuándo probamos #188 `prd/sot`? Lab encendido. Yo voy por candado Actualizar (Msg 53).» |

### Bloque A — P0 código (prioridad absoluta, ~60–90 min)

**Msg 53 — alternativas A (recomendadas)**

| Paso | Archivo / acción | Criterio de listo |
|------|------------------|-------------------|
| A1 | `dashboard/api.py` → `api_run_pipeline`: si existe `/var/run/netenforcer-lab-boot.lock` (o `lab-boot.ready` anterior al boot de la EC2) → **HTTP 409** con mensaje claro | Test pytest; NOC muestra el texto |
| A2 | Extractor / pipeline: no guardar como último un extract vacío o &lt; ~50 % líneas vs SoT → equipo «sin datos» + log | Test con extract vacío; sin drift masivo |
| A3 | PR `r2/pipeline-boot-lock` → CI verde → merge → sync/deploy API en PRD | En lab arrancando, Actualizar no genera 200+ drift |

*Opcional hoy (si sobra):* exponer `labReady` para que Isi desactive el botón (alt. B); si no, mañana con ella.

### Bloque B — wins rápidos en PRD (~15 min)

| # | Qué | Msg |
|---|-----|-----|
| B1 | Copiar `dashboard/API.md` de `main` → `/opt/netenforcer/app/.../API.md` (SSM; sin reinicio) | **52** |

### Bloque C — decisiones + mensajes (~30 min, puede ser fin de sesión)

| # | Decisión sugerida | Destinatario |
|---|-------------------|--------------|
| C1 | Aceptar #197 alt. A (iptables/Meraki/exit/revert); pts 5–6: vtysh=A o B; bgpd=A (+C si cabe) | Gio (buzón) |
| C2 | **Desactivar** `operador1`/`operador2` (o pedir a Conny el script) antes del 08/11 | Gio Msg **49** + Conny |
| C3 | AWS-09: o quitar consola `Cursor` otra vez, o MFA en usuarios con consola, o riesgo aceptado escrito | Gio Msg **50**/auditoría 06/11 |
| C4 | Marcar 48–53 `leído` + respuestas Isi (48/52) y Gio (49–51/53) | PR docs |

### Qué NO entra hoy (dejar para sábado 07/11)

- Smoke completo «Drift en lote» 13/13 (necesita A1–A2 en PRD + tiempo).
- Promote `prd/sot` → `main` (después de prueba #188).
- GH-08 baseline completo (P2; si sobran 20 min, un pase `detect-secrets`).
- Investigación profunda `bgpd` signal 11 (alt. B Msg 51) — solo si A no basta.

### Orden de ejecución esta noche

```
0.1 PR plan  →  0.2 WA Isi  →  A1–A3 candado  →  B1 API.md  →  C decisiones/msgs  →  /guarda + apagar lab si nadie prueba
```

### Criterio de éxito al cerrar hoy

- [ ] Candado pipeline en `main` (o PR abierta con CI verde).
- [ ] `API.md` alineado en PRD.
- [ ] Isi tiene hora (o ack) para #188.
- [ ] Al menos borrador de respuestas a Gio (53 + 49 + 51).
- [ ] Lab apagado si no hay prueba conjunta en curso.

---

## Backlog hasta freeze (07–08/11) — referencia

| # | Pri | Qué | Origen |
|---|-----|-----|--------|
| 1 | P0 | Candado Actualizar + extract incompleto | Msg **53** |
| 2 | P1 | Validar #197 en PRD (lote 13 equipos) | Msg **51** |
| 3 | P1 | vtysh / bgpd boot (elegir + implementar A) | Msg **51** |
| 4 | P1 | Prueba #188 `prd/sot` con Isi | Msg **48** |
| 5 | P1 | Desactivar operador1/2 | Msg **49** |
| 6 | P2 | AWS-09 + GH-08 | Msg **50** / auditoría 06/11 |

**Dependencias ajenas:** historial NOC viejo (Isi); UI labReady (Isi); atribución “otro día” (**Gio**); boot lab (Conny).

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
