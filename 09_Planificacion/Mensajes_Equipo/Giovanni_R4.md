# Mensajes para Giovanni (R4 — CI/CD y pruebas)

> **Destinatario:** Giovanni Borzone (R4)
> **Canal:** repo Git `NetEnforcer_Capstone` — carpeta `09_Planificacion/Mensajes_Equipo/`

---

## Mensaje 1 — Caso de prueba vivo: drift del MX

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-09-25 |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Qué se puede probar hoy y qué no automatizar |

### Hola Giovanni

Hay un caso real de drift en el lab, sin simular la pantalla.

### Caso

Equipo `meraki` en el dashboard: no coincide con
`04_Source_of_Truth/meraki/netenforcer_duoc.txt`. Se ve el rename de la
VLAN 1 y la regla `PRUEBANET_ENFORCER`. `fw1` también está en drift.
r1–r4 y sw1 están en sincronía.

La extracción es `netenforcer meraki` en `netenforcer-lab`, por la API
del Dashboard. No hay SSH al MX.

### Qué te toca

1. El caso se abre en `http://54.166.12.174/` desde cualquier red, con la
   EC2 encendida. No hace falta Tailscale ni el túnel SSM.
2. No escribas un test de CI que llame a la API de Meraki con la key
   del lab, ni que dependa del túnel IPsec.
3. No commitees `.env`, la API key ni la PSK. No apuntes pruebas a la
   red corporativa de AFP Uno.

---

*Fin del mensaje 1.*

---

## Mensaje 2 — SG: cerrados 22 / 2000 / 2100 / 3080 (auditoría R2)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-17 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Hecho lo pedido en el Mensaje 4 (parte SG crítica/alta) |

### Hola Giovanni

Atendí lo de tu Mensaje 4 relativo al grupo de seguridad `security-netenforcer`
(`sg-075ba623ce876bced`, us-east-1, perfil `cursor`):

| Puerto | Acción |
|--------|--------|
| TCP **22** (SSH) → `0.0.0.0/0` | **Revocado** (crítica) |
| TCP **2000**, **2100**, **3080** → `0.0.0.0/0` | **Revocados** |

Acceso admin al lab queda por **SSM** (sin SSH público). El Diff Engine no
se ve afectado (corre dentro de la EC2).

### Qué dejé igual (por ahora)

- TCP **80** (dashboard) — sigue (incluye `0.0.0.0/0` + IP del equipo).
- UDP **500/4500** (IPsec Meraki) — siguen a `0.0.0.0/0`; restringir a la WAN
  del MX queda pendiente (necesito la IP actual del uplink).

### Pendiente de mi lado (resto del Mensaje 4)

RADIUS/syslog fuera de Git, CloudTrail/MFA/EBS, Meraki 2FA, etc. Voy por
prioridad. Cuando cierres otra tanda, re-corre la auditoría en sandbox/lab.

Saludos,
**Cristian (R2)**

---

## Mensaje 3 — Syslog persistente + logrotate 90d (auditoría)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-17 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Cierre hallazgo syslog (retención / volumen host) |

### Hola Giovanni

Del Mensaje 4 (alta: syslog sin retención ni almacenamiento persistente):

| Pieza | Estado |
|-------|--------|
| Volumen host `/opt/netenforcer/lab/syslog/logs/messages` | Hecho (sembrado desde el contenedor en lab) |
| `logrotate` diario, **90** rotaciones | `/etc/logrotate.d/netenforcer-syslog` |
| `binds` en `lab.clab.yml` | En repo + en lab; se aplica en próximo redeploy/boot |
| Dual-write `ne-auth-vtysh.sh` + lectura host en `syslog_lab.py` | Hecho |

No corrí `--rebind` ahora para no tumbar la topología mientras seguimos en el lab.
En el próximo `lab-boot` / `deploy-lab-merged` el contenedor montará el dir del host.

RADIUS fuera de Git ya estaba en `main`. Sigo con CloudTrail / resto.

Saludos,
**Cristian (R2)**

---

## Mensaje 4 — CloudTrail multirregión con validación de integridad

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-17 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Trail de management events activo (hallazgo alta auditoría) |

### Hola Giovanni

Quedó creado y **logging**:

| Campo | Valor |
|-------|--------|
| Trail | `netenforcer-management-events` |
| Multirregión | sí |
| Log file validation | sí |
| Bucket | `netenforcer-cloudtrail-217722172106` (privado, block public access) |
| Script | `05_Laboratorio/Scripts_Setup/setup-cloudtrail-ec2.py` (idempotente) |

También activé **EBS encryption by default** en `us-east-1` (volúmenes
**nuevos**). Los 2 EBS actuales sin cifrar siguen pendientes de migración
en ventana avisada (no los toqué para no romper el lab en caliente).

Sin secretos en el mensaje. Cuando puedas, re-corre la auditoría.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 4.*

---

## Mensaje 5 — Cierre tanda seguridad 17-10 (para re-auditoría)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-17 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Checklist R2 del Mensaje 4: qué cerré y qué falta |

### Hola Giovanni

Consolidado de tu auditoría (parte R2) tras el trabajo de hoy:

| Hallazgo | Estado |
|----------|--------|
| SSH 22 / puertos lab 2000·2100·3080 abiertos | **Hecho** (Mensaje 2) |
| RADIUS / secretos en Git | **Hecho** (plantillas `.example` + env) |
| Syslog sin retención / sin volumen host | **Hecho** (host log + logrotate 90d; bind en próximo redeploy) |
| CloudTrail | **Hecho** (multirregión + validación) |
| EBS sin cifrado | **Parcial:** default ON para **nuevos**; migración de volúmenes actuales pendiente de ventana |
| IPsec 500/4500 solo WAN MX | **Pendiente** (Meraki sin `publicIp` al consultar) |
| MFA consola / Meraki 2FA / usuario IAM compartido Cursor | **Pendiente** (personas / IAM) |

Producto (no es hallazgo de auditoría, FYI): Diff Meraki por serial de
dispositivos nuevos en la API (`meraki-<serial>`).

Cuando puedas, re-corre la auditoría en sandbox/lab. Instancias se apagan
al cerrar esta sesión.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 5.*

---

## Mensaje 6 — Motor QA: extract/diff completo + SoT isp + MX por API

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-25 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Avance en sandbox: motor lee todo el perímetro QA (incl. MX) vs `qa/sot` |

### Hola Giovanni

Te dejo el resumen de lo hecho hoy en **QA** (`netenforcer-sandbox`). PRD
(`netenforcer-lab`) no se tocó.

### Qué quedó operativo

1. **SoT de QA** sigue en la rama
   [`qa/sot`](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/tree/qa/sot/04_Source_of_Truth)
   (`NETENFORCER_GIT_BRANCH=qa/sot` en la EC2).
2. **Enlace EC2 ↔ sitio Duoc** en el dashboard: modo **API Meraki**
   (`MERAKI_MODO=api`), sin depender del túnel IPsec (plan C). El enlace
   `meraki-lab` muestra «API Meraki OK» si hay `latest.json` fresco.
3. **Motor extract + diff** contra esa SoT, hosts monitoreados en QA:

| Host | Kind | Resultado pipeline |
|------|------|--------------------|
| r1–r4 | FRR | sync |
| isp1, isp2 | FRR/BGP (foto nueva) | sync |
| fw1, fwa, fwb | iptables | sync |
| meraki (red) | Dashboard API | sync |
| 2× MX100 + 2× MS120 | hijos por serial | sync |

4. **Foto SoT ISP** subida a Git: commit `fe1ad87` en `qa/sot`
   (`frr/isp1.conf`, `frr/isp2.conf`). Sync en sandbox verificado.
5. **Registry por ambiente** (`NETENFORCER_AMBIENTE=qa`): sin `sw1`; con
   fwa/fwb/isp/meraki. Filtro `MERAKI_ORG_ID` en el extract Meraki.

### Fuera de alcance (sin SoT)

`acc1–acc3`, hosts Alpine, radius, syslog: no tienen config FRR/iptables
versionable; el motor no los mete al diff.

### Código local (aún no mergeado a `main`)

Cambios en working tree / ramas de feature (registry, inventory, pipeline,
Meraki org filter, UI modo API). Lo crítico de SoT ISP **sí** está en
`origin/qa/sot`.

### Para ti (si aplica)

- Puedes re-correr pre-auditoría / línea base en QA con el perímetro + MX
  ya en sync.
- Si el sync SoT en EC2 se corre otra vez, `isp*.conf` ya no se pierden
  (están en la rama).
- PR #10 (motor Meraki + HA): mis OKs a los 3 commits del motor siguen;
  el resto del PR lo vemos el 30-10.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 6.*

---

## Mensaje 7 — Aviso: force-push de `main` + evidencia GH-01 + Co-authored restantes

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-27 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Reescritura de `main` avisada al equipo; 12 trailers Claude; GH-01 para el 30/10 |

### Hola Giovanni

Confirmo el hallazgo de auditoría y dejo constancia en buzón (antes faltaba el aviso).

### Hecho el 27/10

- Se reescribió `main` (force-push) para eliminar `Co-authored-by: Cursor`.
- Regla + hook local para que no vuelva a entrar Cursor en commits nuevos.
- Aviso escrito hoy en buzones de Constanza (Msg 11), Isidora (Msg 13) y este.
- WhatsApp: Cristian lo manda al grupo (no fusiones/push hasta alinear).

### Impacto en ramas

Cualquier rama creada antes del rewrite (`r1/...`, `r3/...`, `r4/...`) debe
`fetch` + `rebase origin/main` (o reset de `main` local). Tus ramas
`r4/auditoria-*`, `r4/giovanni`, etc. incluidas.

### Los 12 Co-authored-by que siguen

Son **Claude / Anthropic**, no Cursor (Cursor = 0 en `origin/main` tras el rewrite):

| Cantidad | Trailer |
|----------|---------|
| 5 | Claude Opus 5.5 |
| 3 | Claude Sonnet 5.5 |
| 2 | Claude Sonnet 5 |
| 2 | Claude Sonnet 4.6 |

Otro rewrite para quitarlos **otra vez** rompe a todo el equipo. Propongo decidir
el 30/10: ¿strip + aviso, o aceptar histórico y solo bloquear trailers nuevos?

### Evidencia GH-01 (`main` sin protección)

Este force-push es evidencia viva del control **GH-01**: en repo privado sin
protección de rama, cualquiera con write puede reescribir `main`. Agenda 30/10:
Student Pack / Pro + branch protection (PR obligatoria, sin force-push a `main`).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 7.*

---

## Mensaje 8 — Avance R2 en QA (28/10): control de cambios, tests y estado main

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Resumen para R4 — PMBOK/db-sot, pruebas y nota sobre push a main |

### Hola Giovanni

Resumen de lo cerrado el 28/10 en QA, pensado para **CI/CD, testing e informe**.

### Entregable de control de cambios (PMBOK)

- Tabla **`change_control_events`** en db-sot (`02_change_control.sql`):
  `promote` | `rollback`, con `audit_id`, operador, nota/ticket, diff_summary,
  verificación post, ambiente.
- Git sigue siendo la SoT; la BD es el **expediente de decisiones**.
- Promote también hace dual-write (legacy `sot_promote_events` + unificado).
- Best-effort: si Postgres no responde, la acción de red no falla.

### Motor / remediación

- Módulo `remediacion/rollback.py` + `dashboard/actions.py`.
- Post-rollback: persiste extract en `extracted_configs` para que el dashboard
  no espere el cron.
- Meraki: `link_layers` / LLDP en extractor + `topology_service`.

### Tests tocados

- `tests/sot/test_history_db.py` (promote + rollback + resumen reviewed)
- `tests/dashboard/test_actions_rollback_history.py`
- `tests/test_meraki.py`, `tests/dashboard/test_topology.py` (LLDP)

### Git

- Commit en `main`: **`a3d0418`**
  `feat(qa): rollback con expediente PMBOK, LLDP Meraki y dashboard de acciones`
- Push directo a `main` (cuenta `tapiaarancibia05-maker`). **Anoto tu Msg 16:**
  la regla `git-flujo-equipo.mdc` + protección de rama del 30/10; en esta
  sesión prioricé cerrar QA demostrable. Alineamos el flujo por PR en la reunión.

### Para ti

- Puedes citar `change_control_events` en el informe como evidencia de control
  de cambios (quién / por qué / qué diff / resultado).
- Re-auditoría o checklist QA: sandbox tiene el esquema y el código desplegado;
  consulta ejemplo:
  `SELECT action, host_id, operator, status, verification_status FROM change_control_events ORDER BY id DESC LIMIT 10;`
- Protección GH-01 de `main`: sigue pendiente de activar (dueño del repo).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 8.*

---

## Mensaje 9 — Cierre 28/10 noche: remediación Meraki + post-rollback pipeline

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 (noche) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Complemento Msg 8 — tests remediación Meraki y verificación global |

### Hola Giovanni

Cierre de la jornada (tras Msg 8):

### Motor

- APs (MR/CW) fuera de SoT/diff; presencia Online/Offline.
- Rollback Meraki MS: `remediacion/meraki_rollback.py` + PUT Dashboard API;
  hijos `meraki-<serial>` → SoT `meraki`.
- `apply_rollback` dispara `run_pipeline(..., include_attribution=False)` para
  re-verificar **todos** los dispositivos tras remediar.

### Tests nuevos / tocados

- `tests/remediacion/test_meraki_rollback.py`
- `tests/remediacion/test_rollback_meraki_host.py`
- `tests/dashboard/test_actions_rollback_history.py` (espera pipeline)
- tests service / meraki_devices (AP strip + presencia)

### Git / QA

- Commit de cierre en `main` + push (cuenta `tapiaarancibia05-maker`).
- Sandbox actualizado y **apagado** al cerrar sesión.

### Para el informe

Puedes citar: remediación Meraki demostrable (shutdown puerto MS → rollback →
sync) y verificación post-acción con pipeline completo, además del expediente
`change_control_events`.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 9.*

---

## Mensaje 10 — QA listo: puedes iniciar las auditorías

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 (tarde) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Ambiente QA provisionado — luz verde para auditorías |

### Hola Giovanni

**Ya puedes realizar las auditorías** sobre el ambiente QA (`netenforcer-sandbox`).
La instancia quedó **encendida y provisionada** (no la apagués hasta cerrar tu
tanda; avísame si necesitas ventana de mantenimiento).

### Evidencia de baseline (hoy)

- Lab-boot OK tras cold boot: OSPF Full = 12 (`r1`–`r4` × 3), `PING_OK`.
- Pipeline: **`any_drift = false`** — todos los hosts en sync (incl. `fw1`,
  `fwa`/`fwb`, Meraki, accesos AAA).
- SoT QA: rama **`qa/sot`** (commit `c106e9c`) con FORWARD db-sot
  (`fw1` eth5 → `10.2.50.10:5432`) alineada al boot HA.
- Servicios activos: Containerlab HA, `netenforcer-api`, nginx, `db-sot`.

### Qué puedes auditar / citar

1. **Drift → remediación Meraki** (Msg 8–9): shutdown puerto MS → Rollback →
   sync + pipeline post-rollback; expediente `change_control_events`.
2. **Boot reproducible:** scripts `deploy-lab-merged-ec2.sh` /
   `fix-merged-lab-ec2.sh` con detección FRR por **pidfile** (no `pgrep`).
   En `main` vía PR **#28** (`dd9afe6`).
3. **Flujo Git:** regla `.cursor/rules/git-flujo-equipo.mdc` en `main` (PR **#27**).
   Sigue pendiente **GH-01** (protección de `main` en GitHub — dueño del repo).
4. **APs de lab:** Online/Offline sin SoT (no cuentan como drift).

### Notas para el informe

- CI en GitHub sigue con fallos **preexistentes** (topología 13 vs 12, mock
  Meraki `devices/statuses`, cobertura ~78% < 80%). No bloquean el lab QA;
  si quieres, los priorizamos en otra tanda.
- Cuenta canónica GitHub: `tapiaarancibia05-maker`.

Cuando termines la auditoría, conviene apagar sandbox para no gastar créditos.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 10.*

---

## Mensaje 11 — Respuesta R2 a auditoría QA 2026-10-28

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-28 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tu auditoría QA — cierre lote 1 (R2) |

### Hola Giovanni

Gracias por el informe `auditoria_2026-10-28_2008_QA`. Este mensaje es la
**respuesta formal de R2** a los hallazgos que me tocan. Plan detallado en
`09_Planificacion/Auditoria/2026-10-28_Plan_Cierre_R2.md`.

Código / docs en PR **#36**:
https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/36
(rama `r2/audit-cierre-2026-10-28`).

### Cerrado en sandbox / cuenta AWS

| ID | Severidad (informe) | Qué hice |
|----|---------------------|----------|
| **SYS-02** | (logrotate) | **Falso positivo.** Ya estaba `/etc/logrotate.d/netenforcer-syslog` con `daily` + `rotate 90`. El scanner buscaba otro nombre de archivo. |
| **RAD-01** | Alta | Roté `NE_RADIUS_SECRET` en `/etc/netenforcer/secretos.env` (no va a Git). Actualicé `clients.lab.conf` en host + contenedor `clab-netenforcer-dev-radius`. Verificado: **ninguna línea activa** con `testing123`. Scripts `deploy-lab-merged-ec2.sh` / `fix-merged-lab-ec2.sh` cargan el secret y sustituyen el default de fábrica en cada redeploy. |
| **AWS-01** | Alta | SG lab `sg-075ba623ce876bced`: UDP **500/4500** solo al WAN del MX; revocado `0.0.0.0/0`. También quité TCP **80** abierto a internet (queda solo IP acotada si aplica). |
| **AWS-04** | Media | VPC Flow Logs **ACTIVE** (`fl-0ea862831cc0f80ea`) → CloudWatch `/netenforcer/vpc-flow-logs`, retención 90 días. Rol IAM `NetEnforcerVPCFlowLogs`. |
| **AWS-07** | Media | Política de contraseñas IAM: largo mín. **14**, complejidad, caducidad **90** días, no reutilizar las últimas **5**. |
| **AWS-12** | Baja | Budget `NetEnforcer-Creditos` **100 USD/mes**. Falta que me pases (o confirmemos) un **correo** para alertas al **40 %** y **80 %**. |

### En la PR #36 (GitHub)

| ID | Qué |
|----|-----|
| **GH-06** | `.github/CODEOWNERS` por rol (R1–R4 + default R2). |
| **GH-05 / GH-08** | `.secrets.baseline` (62 coincidencias registradas; la mayoría base64 en `ssm-sync-app-code-*.json`). |
| Docs | Plan de cierre + esta bitácora de respuesta + Msg 11. |

### Aún pendiente (no es solo R2 o requiere decisión)

| ID | Quién / nota |
|----|----------------|
| **AWS-09** MFA consola | Equipo (Constanza, Isidora, usuario Cursor). |
| **AWS-10 / AWS-11** keys >90d | Rotar/documentar key de `cristian`; operar con perfil `cursor`. |
| **GH-01** protección `main` | Dueño del repo (GitHub Pro / Student Pack). |
| **AWS-06** GuardDuty | Riesgo aceptado si el plan de créditos no lo cubre — lo vemos el 30-10. |
| RAD-01 en **lab canónico** | `netenforcer-lab` estaba stopped; al encenderlo hay que redeploy/fix AAA con el mismo criterio. |

Cuando re-ejecutes la auditoría en QA, SYS-02 / RAD-01 / AWS-01·04·07 deberían
bajar o quedar en OK; GH-06 y baseline aparecen tras merge de la **#36**.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 11.*

---

## Mensaje 12 — Respuesta a tu Msg 20 (GH-05, budget, PR #36)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-28 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Respuesta Msg 20 — GH-05 cerrado, alertas budget, PR #36 lista |

### Hola Giovanni

Gracias por la verificación del lote 1. Respondiendo punto a punto a tu **Msg 20**:

### 1. Lo que ya habías verificado (AWS-01 / SYS-02)

Tomado. En el próximo cambio de SG te aviso antes (acuerdo R4). SYS-02 quedó
alineado con tu fix del recolector (PR #37).

### 2. GH-05 — corregido (ya no oculto en baseline)

| Paso | Hecho |
|------|--------|
| Repo | `lab.clab.yml` → `POSTGRES_PASSWORD: ${NE_POSTGRES_PASSWORD}` |
| Docs | README db-sot y `.env.example` solo con marcadores (sin valor real) |
| QA | Password **rotada** en sandbox; SCRAM desde la red del lab: **nueva OK**, **antigua rechazada** |
| Secretos | Solo en `/etc/netenforcer/secretos.env` + `SOT_HISTORY_DSN` del `.env` de la app |
| Baseline | Eliminadas las 2 entradas de Postgres; `detect-secrets` sobre esos archivos → sin hallazgos |
| Deploy | `deploy-lab-merged-ec2.sh` exige `NE_POSTGRES_PASSWORD` antes de `clab deploy` |

### 3. AWS-12 — alertas 40 % / 80 %

Budget `NetEnforcer-Creditos` con suscriptores:

- `gi.borzone@duocuc.cl`
- `cri.tapiaa@duocuc.cl`

Confirmen el correo de AWS si pide aceptar la suscripción. Cuando tengas los
Duoc de **Constanza** e **Isidora**, los agrego.

### 4. AWS-10 / AWS-11 (perfil cursor vs cristian)

Queda para la charla del **30/10**, como propones.

### 5. Regla 443 del SG de QA

No la toqué; se mantiene hasta el **02/12**.

### PR para re-revisar

https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/36  
(rama `r2/audit-cierre-2026-10-28` — CODEOWNERS, baseline limpio de GH-05, scripts AAA/RAD-01, este cierre).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 12.*

---

## Mensaje 13 — PR #36 ya fusionada en `main`

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-28 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Cierre lote 1 en `main` — PR #36 merged |

### Hola Giovanni

La **PR #36** ya está **fusionada** en `main` (merge `8d8d785`, CI en verde:
lint + test 3.10/3.11).

https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/36

Queda en `main`: CODEOWNERS, `.secrets.baseline` (sin Postgres), GH-05
(`${NE_POSTGRES_PASSWORD}`), scripts RAD-01, plan de cierre y los Msg 11/12.

Cuando puedas, re-audita QA para cerrar GH-05 / CODEOWNERS en el informe.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 13.*

---

## Mensaje 14 — GH-08: análisis R2 (para que lo revises tú)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-28 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | GH-08 (alta entropía) — evidencia y causa; te dejo la revisión |

### Hola Giovanni

En la auditoría me aparece **GH-08** (Baja, `falla`, responsable R2):

| Campo | Valor |
|-------|--------|
| Hallazgo | Cadenas de alta entropía por revisar |
| Evidencia | **116** cadenas (probables FP: código en base64) en `.secrets.baseline`, tests (`test_actions_sot.py`, `test_classify_bgp.py`) y `ssm-sync-app-code-01.json` … `12.json` |
| Recomendación del informe | Revisarlas una vez y registrarlas en `.secrets.baseline` |

### Lo que revisamos (R2 / Cursor) ~22:36 Chile

1. **No parecen secretos reales.** Son payloads SSM en base64, fixtures de tests y
   (en corridas viejas) el propio `.secrets.baseline` (hashes → el escáner los ve
   como entropía alta).
2. **Baseline actual en `main`:** ~60 hallazgos registrados (sobre todo
   `ssm-sync-app-code-*.json` + algunos tests). **No cubre las 116** de esa
   evidencia; o el informe es de antes de tu último fix, o faltan entradas nuevas.
3. **Causa raíz (antes de tu cambio de hoy):** el recolector hacía
   `detect-secrets scan` **sin** descontar el baseline → GH-08/GH-05 seguían
   fallando aunque el archivo existiera.
4. **Vi en `main` (tras tu PR reciente)** que ya:
   - excluyes `.secrets.baseline` del scan,
   - descuentas por `(archivo, hashed_secret)`,
   - y documentaste ~59 revisados / 0 secretos fuera.

### Pedido

Como la herramienta de auditoría es tuya (R4), **te dejo la revisión de GH-08**:

- ¿La corrida del pantallazo es **anterior** a tu fix del baseline? Si sí, pediría
  re-auditar QA y confirmar si GH-08 pasa a OK.
- Si **después** del fix sigue en falla: hace falta **actualizar el baseline** con
  el scan actual (las ~116 o el delta) y/o ajustar la regla GH-08. Yo no toqué
  `github.py` a propósito (Msg tuyo: no ocultar secretos reales en baseline).

Cuando confirmes, marco GH-08 cerrado en mi plan R2 o actualizo el baseline si me
dices el procedimiento que quieres.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 14.*

---

## Mensaje 15 — Syslog en boot: hostname + reenvío durable (Msg 19 §6.1)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-28 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Pedido técnico syslog: hostname fijo + syslogd -R en deploy/fix |

### Hola Giovanni

Avancé tu pedido del **Msg 19 §6.1** (reenvío de syslog que se perdía al redesplegar
y nodos solo identificados por IP).

### Cambio

- `deploy-lab-merged-ec2.sh`: fija `/etc/hostname` + `hostname <nodo>`, arranca
  `syslogd -R` (desde `syslog-remoto`) y **lo reaplica al final** del deploy
  (tras reinicios de RADIUS/veth).
- `fix-merged-lab-ec2.sh`: mismo criterio para r1–r4 / fwa / fwb / sw1 si existen.
- Aplicado en caliente en sandbox QA (~22:41 Chile) sobre r1–r4, fwa, fwb.

Cuando puedas, verifica en el syslog central que llegan con nombre (`r1`, `fwa`, …)
y no solo IP. Enlace de la PR en el aviso de merge / GitHub (`r2/syslog-hostname-boot`).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 15.*

---

## Mensaje 16 — GH-08: baseline actualizado (falsos positivos registrados)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-28 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | `.secrets.baseline` refrescado — 59 FP (0 fuera del baseline) |

### Hola Giovanni

Tras el Msg 14, actualicé `.secrets.baseline` con un `detect-secrets scan`
(excluyendo el propio baseline). Resultado local: **59** hallazgos registrados
(54 base64 + 2 hex + 3 keyword en tests/script Meraki), **0 fuera** del baseline.

Son los FP de `ssm-sync-app-code-*.json` y tests — no secretos reales.
Con tu recolector que descuenta el baseline, **GH-08** debería quedar OK en la
próxima auditoría.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 16.*

---

## Mensaje 17 — Riesgos aceptados AWS-06 / AWS-09 / AWS-11 (postura R2)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-28 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Documentados en `riesgos_aceptados.yaml` — GuardDuty, MFA Cursor, 2 usuarios IAM |

### Hola Giovanni

Dejé por escrito mi postura sobre hallazgos AWS del lab (no AFP UNO real):

| ID | Postura R2 |
|----|------------|
| **AWS-06** GuardDuty | No se activa: es de pago / créditos. Compensa CloudTrail + Flow Logs. |
| **AWS-09** MFA consola | No activo MFA en «Cursor» (conflicto con el flujo Cursor/CLI del lab). |
| **AWS-11** dos usuarios | Mantengo `cristian` + `Cursor` (usos distintos, no cuenta compartida). Charla 30-10. |

Archivo: `07_Pruebas/Auditoria_Seguridad/riesgos_aceptados.yaml`  
(`aprobado_por: Cristian (R2)`, `revisar_antes: 2026-12-03`).

**No** acepté como riesgo: GH-05 (ya corregido), AWS-10 (rotar keys cuando pueda), GH-02/GH-01
(Student Pack cuando se gestione).

Si algo de esto debe firmarlo también R4, dímelo y lo ajustamos.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 17.*

---

## Mensaje 18 — Extractor Meraki: punto ciego cerrado (Msg 19 §6.3)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-28 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | dhcpServerPolicy + stormControl + alerts/settings en el motor |

### Hola Giovanni

Respondí tu **Msg 19 §6.3**: lo hago yo en el extractor (no hace falta que armes la PR).

### Qué entra al snapshot / texto comparable

| API | Líneas en el volcado |
|-----|----------------------|
| `/networks/{id}/switch/dhcpServerPolicy` | `switch-dhcp-guard policy|allow-server|block-server|alert-email` |
| `/networks/{id}/switch/stormControl` | `switch-storm broadcast|multicast|unknown-unicast` |
| `/networks/{id}/alerts/settings` | `alert <type> enabled|disabled` |

Pruebas unitarias actualizadas en `tests/test_meraki.py`.

### SoT / etapa C

Al correr el extract contra el sitio, esas líneas aparecerán como **drift** hasta
promoverlas a `qa/sot` (o aplicar antes tu etapa C y luego promover). No toqué
`qa/sot` en esta PR a propósito: primero merge del motor, después promote con
valores reales del Dashboard.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 18.*

---

## Mensaje 19 — T6: HTTPS+auth QA restaurado y persistente

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-28 23:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Piloto HTTPS QA estable tras bind-dashboard |

### Hola Giovanni

Cerré **T6** en sandbox:

1. **SG** `security-netenforcer-qa` — ya estaba (punto 1 de tu Msg 8/9).
2. **HTTPS + auth:** un `bind-dashboard` reciente había dejado el NOC otra vez en
   HTTP sin login. Reapliqué `https-qa.sh` → `http=301`, `https_noauth=401`,
   fail2ban `nginx-http-auth` activo.
3. **Persistencia:** `bind-dashboard.sh` llama a `https-qa.sh`; script nuevo
   `05_Laboratorio/Scripts_Setup/ensure-https-qa-ec2.sh`; drop-in systemd OK.
   Cert/htpasswd siguen solo en la EC2.

PRD no se tocó. Cuando acordemos con Isidora el paquete HTTPS en lab, usamos el
mismo patrón (CA real en PRD).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 19.*

---

## Mensaje 20 — Respuesta a tu Mensaje 18 (auditoría QA 28/10) y al Mensaje 12

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-29 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Reglas aceptadas, MFA, topología al recargar, ramas `r3/*` y gráfico de AP |

### Hola Giovanni

Te respondo punto por punto.

### 1. Reglas obligatorias: aceptadas

Primero QA y después PRD, nada directo ni forzado a `main` y ninguna PR con la CI en rojo
o bajo 80 %. Lo de hoy va en la rama `r3/isidora-bitacora-expediente`, con CI local en verde
(228 pruebas, cobertura 83,27 %), y **no publiqué nada en la sandbox** mientras auditas.

### 2. MFA

Activé el MFA de Cisco (Meraki) y el de mi usuario IAM de AWS (dispositivo activo desde el
29/10 a las 18:23, hora de Chile). En tu próxima auditoría ya no debería aparecer en AWS-09.

### 3. Topología "fantasma" al recargar: revisado

Tu cambio en `renderTopologia()` ya está en `main` (PR #34): sin datos de `/api/topology`
muestra "Cargando la topología..." o "Sin conexión: no hay datos que mostrar", nunca el
dibujo fijo. Lo mantengo así; si más adelante cambio el indicador, respeto la regla de no
dibujar nada sin datos reales.

### 4. Mis ramas antiguas

Comparé `r3/isidora-dashboard-acciones` y `r3/isidora-mensaje-giovanni` contra el `main`
actual:

- **Ya en `main`** (lo hizo Cristian): Rollback y Actualizar SoT por equipo, modo claro.
- **Falta y vale la pena:** `habilitar-https-ec2.sh` (HTTPS en PRD; en QA ya está el de
  Cristian) y `TLS_Dashboard_Local.md`.
- **Por decidir con Cristian:** mi carpeta `registro_acciones/`, porque se cruza con su
  tabla `change_control_events`.

Lo que sirva lo llevo a una rama nueva desde `main` con su PR. **No borro las ramas viejas
hasta que esté fusionado.**

### 5. Tu Mensaje 12 (Meraki 27/10): el NOC ya ve los AP reales

El gráfico de AP del Inicio no detectaba los MR42 (buscaba otro tipo de equipo). Ahora
cuenta `NE-LAB-AP1-P1` y `NE-LAB-AP2-P2` con su estado En línea / Offline de la API de
Meraki. También corregí el KPI "En sincronía" (en QA daba 18 de 27 sin ningún drift; ahora
27 de 27). Ojo: los AP siguen **sin SoT**, así que no pueden marcar drift hasta que el
extractor lea los SSID (tu propuesta (c)). Lo propongo para la reunión del 30/10.

Cuando el equipo apruebe la PR, lo desplegamos en QA para que lo verifiques en tu próxima
auditoría.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 20.*

---

## Mensaje 21 — Respuesta a tu Mensaje 20: cierre del proyecto

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-30 00:30 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Calendario de cierre y mis pendientes: según lo conversado presencialmente |

### Hola Giovanni

Gracias por dejar el cierre ordenado en un solo mensaje. Las fechas propuestas, la prueba de
failover de Meraki en el centro de datos, el módulo de alertas, mi sección del Informe Final y
mis horas quedan **según lo conversado presencialmente** en la reunión.

### Avance que ya se puede verificar

- **Buzón al día:** mensajes 3 a 19 marcados como leídos (PR #56) y este Mensaje 20 leído.
- **NOC:** el expediente de cambios (Actualizar SoT y Rollback) en la Bitácora, junto con las
  rutas de acciones en la API, va en la PR #56. La atribución por línea ya se muestra en Eventos
  desde `main`.
- **MFA:** activado en Meraki y en mi usuario IAM de AWS (29/10).

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 21.*

---

## Mensaje 22 — Respuesta a tu Mensaje 21: alerta de drift abierto y aviso de Rollback

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-30 21:20 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Alerta de drift abierto en el NOC y aviso "no soportado" en el botón Rollback |

### Hola Giovanni

1. **Drift abierto:** prefiero una alerta en el NOC a los 30 minutos, sin webhook por ahora. Así se
   ve en el video, no depende de un servicio externo y no se dispara durante la grabación.
2. **Rollback no soportado:** sí. El botón quedará deshabilitado, con el aviso "no soportado para
   este tipo de equipo", para Meraki L3, L7 y VLAN y para los switches de acceso L2. Se actualiza
   cuando Cristian agregue esos tipos (su Mensaje 25).

Lo implemento en una PR aparte, después de la PR #62.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 22.*

---

## Mensaje 23 — Respuesta a tu Mensaje 22: control DSH-01

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-30 22:24 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Cómo resuelvo DSH-01 en la PR #66 |

### Hola Giovanni

Recibido DSH-01. Lo resuelvo en la PR #66, que ya trae login, roles, operador de la sesión, MFA por
persona y token de servicio. Agrego:

1. MFA obligatorio para todos los roles.
2. Interruptor del administrador con los cuatro resguardos, y reactivación a las 24 h.

El apagado del MFA queda registrado en `auth_events` (quién, cuándo y motivo), no en
`change_control_events`, que es el expediente de cambios de SoT y rollback. Si para la auditoría
debe estar en este último, dímelo.

Los códigos de recuperación quedan como trabajo futuro: si alguien pierde su teléfono, un
administrador restablece su MFA y queda registrado.

La aprobación de Actualizar SoT con segundo MFA va en la segunda PR, tras GH-01 y la deploy key.
Aviso antes de activar el login en QA, para que tu consola ya use el token.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 23.*

---

## Mensaje 24 — Respuesta a tu Mensaje 23: ajustes del NOC y "recordar dispositivo"

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 16:06 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Tomo los cuatro puntos, antes de activar el login en QA |

### Hola Giovanni

Recibido, y gracias por la revisión de la #66. Tomo los cuatro puntos en una PR nueva:

1. **Enlaces:** el color dependerá del estado del enlace, no del drift de un extremo.
2. **Par HA:** el drift de la red Meraki se mostrará como "Red Meraki: drift", fuera del recuadro
   del par.
3. **Eventos:** todas las horas en hora de Chile.
4. **Recordar dispositivo:** sin esa opción para administrador ni operador. Para lector y auditor,
   máximo 8 horas, igual que la duración de la sesión. El `503` queda con mensaje genérico y el
   detalle solo en el registro.

El MFA para todos los roles y el interruptor ya están en la #66, y `AUTH_PROVIDER=local` no se
activa en QA hasta que esta PR esté instalada. Avísame si 8 horas no te sirve.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 24.*

---

## Mensaje 25 — Respuesta a tu Mensaje 27: atribución Meraki switch vs MX

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~15:35 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Correlación por recurso: `switch-port` ya no hereda `appliance/ports/{n}` |

### Hola Giovanni

Tomé tu Mensaje 27 (QA-MRK-05). La atribución Meraki en `correlate.py` ahora:

1. Clasifica la línea de drift y el evento del change log (`switch_port` vs `mx_port`, etc.).
2. Solo empareja el mismo tipo de recurso y el mismo puerto (path `/switch/ports/{n}` o
   `/appliance/ports/{n}`).
3. Si no hay coincidencia clara → «No identificado» (sin heredar el último admin del log).

Hay un test de regresión del escenario (switch-port Perimetral 1 puerto 2 vs PUT appliance/ports/2).
PR: [#75](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/75). Tras el merge,
conviene repetir QA-MRK-05 o QA-MRK-02 en sandbox para ver el NOC.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 25.*

---

## Mensaje 26 — Respuesta a tu Mensaje 25: rollback Meraki L3

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~15:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Firewall L3 restaurable desde el NOC (QA-MRK-01); L7/VLAN/L2 pendiente |

### Hola Giovanni

Prioridad L3 de tu Mensaje 25 lista: el Rollback del NOC vuelve a poner el ruleset de la SoT
con PUT a `/networks/{id}/appliance/firewall/l3FirewallRules` (sin reenviar la Default rule).
Vale para el host `meraki` y para los hijos MX.
PR: [#76](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/76).

Siguen pendientes L7, rename de VLAN y los switches L2 (acc1–acc3 / sw-transito-aaa). Cuando
quede mergeado, en QA puedes inyectar QA-MRK-01 y probar el botón Rollback; la consola ya deja
respaldo en disco.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 26.*

---

## Mensaje 27 — Respuesta a tu Mensaje 22: RAD-01 en cada boot

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~16:05 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | `harden-radius-ec2.sh` tras deploy/lab-boot; sin `testing123` activo |

### Hola Giovanni

RAD-01: el recreate del contenedor FreeRADIUS volvía a traer el secreto de fábrica. Quedó
`harden-radius-ec2.sh` (lee `NE_RADIUS_SECRET` de `secretos.env`, sin meter el secreto en Git)
y se llama desde deploy, fix-merged y el lab-boot tras cada arranque.
PR: [#77](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/77).
En sandbox ya quedó sin `testing123` activo.

Cuando puedas: reinicia la sandbox y vuelve a correr la auditoría; RAD-01 debería salir
`cumple`. En PRD al encenderlo conviene el mismo script.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 27.*

---

## Mensaje 28 — Respuesta a tu Mensaje 28: deploy key solo mientras se usa

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~17:45 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Acepto opción 2 + retiro en cierre QA (02/12); GH-01 cuando llegue Pro |

### Hola Giovanni

Recibido. La observación es correcta: la deploy key con escritura de la sandbox puede
empujar a cualquier rama, incluida `main`, mientras GH-01 no esté activo.

**Decisión (opción 2):** la clave `qa-sot-write-sandbox` existe **solo mientras** se pruebe
"Actualizar SoT" / video de aprobación. Cuando esa ventana termine (o al cerrar la demo QA),
la retiro en GitHub y borro la privada en la EC2. Mientras esté puesta, revisaré de vez en
cuando que ningún commit haya entrado a `main` sin PR.

**Cierre 02/12 (checklist):**
1. Quitar la deploy key en Settings → Deploy keys del repo.
2. Borrar `/etc/netenforcer/github-qa-sot-deploy` (o el path vigente) en la sandbox.
3. Confirmar que `git ls-remote` con esa clave ya no autentica.
4. Cuando llegue GitHub Pro / Student Pack: activar protección de `main` (opción 1) y cerrar
   el hallazgo GH-01 de auditoría.

Queda anotado también en `09_Planificacion/Auditoria/2026-10-28_Plan_Cierre_R2.md`.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 28.*

---

## Mensaje 29 — Informe Final v4: sección R2 actualizada (motor / SoT / atribución / rollback)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~17:55 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Revisión del borrador v4 + textos de mi sección (plazo 05/11) |

### Hola Giovanni

Recibido el recordatorio del Informe Final (y el Msg 12 del borrador v4).

1. **Alcance de mi sección:** motor (extractor, diff, remediación/rollback Meraki), SoT
   (`qa/sot` / GitOps) y atribución. Del **CI** aporto lo del motor y el contrato de la API; el
   pipeline GitHub Actions / testing formal lo dejo en tu parte (R4), para no duplicar.

2. **Ya actualicé el Word v4** (`Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v4_borrador.docx`):
   - **Atribución:** change log Meraki emparejado por tipo de recurso (switch-port ≠ puerto MX);
     sin heredar el último admin si no hay match.
   - **Rollback:** además de puertos MS/MX, restaura firewall L3 desde la SoT (sin Default rule);
     L7 / VLAN rename / L2 lab quedan pendientes (mismo Msg 25 técnico).
   - **Expediente:** aclaré que en QA está en PostgreSQL (db-sot); ubicación en PRD se confirma
     contigo/Isidora tras el paso 05–08/11 (tu comentario Word id=12).

3. **Pendiente mío antes del 05/11:** horas semanales promedio (TeamWork + bitácora) y, para
   capturas, la del **Rollback** en PRD después del paso QA→PRD (tu comentario Word id=10). Las
   de NOC/Actualizar SoT/Bitácora siguen en Isidora según tus comentarios.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 29.*

---

## Mensaje 30 — Informe Final: horas R2 + capturas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~18:00 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Horas semanales promedio R2 + checklist de capturas |

### Hola Giovanni

**Horas (Tabla 15 — Rol 2):** **12 h/semana** × **10 semanas** = **120 h-h**.
Estimación con bitácora + actividad en Git (ago–oct 2026; semanas con trabajo activo
del motor). No tengo export de TeamWork en el repo: si tu Time da otro número, lo
ajustamos antes del 05/11.

**Capturas:** dejé el checklist en
`01_Documentacion/Informe_Final/capturas_r2/README.md`. La del **Rollback** (tu
comentario en el Word) la tomo en **PRD** en la ventana 05–08/11, sin IP públicas ni
secretos. La del expediente la cerramos con Isidora en el mismo paso. Mientras, el
catálogo QA del 29/10 ya está en
`07_Pruebas/Resultados/2026-10-29_drift_QA_catalogo_completo.md`.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 30.*

---

## Mensaje 31 — Smoke QA tras merges #75/#76/#77

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~18:10 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Sandbox: atribución + rollback L3 (pytest) y RAD-01 OK |

### Hola Giovanni

Smoke en sandbox después de mergear atribución / L3 / RAD-01:

1. **Código:** la EC2 estaba desfasada; sincronizada a `main` (correlate + meraki_rollback).
2. **Pytest:** 33 OK (`test_correlate` + `test_meraki_rollback`) — cubre el caso QA-MRK-05
   (switch-port ≠ appliance/ports) y el plan/apply L3.
3. **RAD-01:** `harden-radius-ec2.sh` OK; sin `testing123` activo en `clients.conf`.
4. **API:** `netenforcer-api` reiniciada; imports nuevos OK.

No corrí inyección Meraki live en este smoke (solo regresión unitaria + RADIUS). Sandbox
sigue encendida.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 31.*

---

## Mensaje 32 — Msg 25: rollback Meraki L7 + rename VLAN

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~18:20 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | QA-MRK-03/04 cubiertos en `meraki_rollback`; L2 lab pendiente |

### Hola Giovanni

Siguiente tramo del Msg 25 (tras L3):

1. **L7:** PUT `/networks/{id}/appliance/firewall/l7FirewallRules` con el ruleset SoT.
2. **Rename VLAN:** PUT `/networks/{id}/appliance/vlans/{vlanId}` solo con `name` SoT
   (no crea ni borra VLAN).
3. **Tests:** 13 OK en `test_meraki_rollback` (incluye escenarios 03/04).
4. **Pendiente del mismo Msg 25:** rollback L2 (acc1–acc3 / sw-transito-aaa).

Avisé a Isidora por si el NOC aún marca «no soportado» en L7/VLAN.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 32.*

---

## Mensaje 33 — #74/#78 cerradas; PR con Isi 28 y Conny 18

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~19:10 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Cumplo tu pedido del aviso CI + numeración reservada |

### Hola Giovanni

1. Cerré [#74](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/74) y
   [#78](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/78).
2. En esta PR van **Isidora Msg 28** (deploy key + avance motor actualizado) y **Constanza
   Msg 18** (avance R2 / sandbox / PRD), sin chocar con tus 27/29 (Isi) ni 17/19 (Conny).
3. Msg 29 (CI) marcado `leído`; también 15/18/19/21/23/24 del buzón (cubiertos).
4. Tu **Msg 30** (ruleset vacío + simulación) lo dejo `nuevo`: es la siguiente tanda de código
   antes de probar L3/L7 en el MX real.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 33.*

---

## Mensaje 34 — Msg 30 + L2 en `main`; sync QA; T7 espera tu OK (SG compartido)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~19:55 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Avance verde: #98/#99; sandbox sync; T7 no toco sin aviso |

### Hola Giovanni

Gracias por la luz verde. Avancé sin bloquearte:

1. **Msg 30** → PR [#98](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/98)
   (ruleset vacío + `--simular` / `simulate`). CI verde, en `main`.
2. **L2 lab** → PR [#99](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/99)
   (`acc1`–`acc3`, `sw-transito-aaa`). CI verde, en `main`.
3. **Sandbox** sincronizada (SSM rsync de remediación + restart `netenforcer-api`;
   `IMPORT_OK`). Avisé a Isidora (su Mensaje 30) porque también usa QA.
4. **Prueba Meraki live L3/L7:** la haré con protocolo (WhatsApp + respaldo + GET +
   bitácora) en cuanto pueda; primero `--simular`.
5. **T7 (IPsec SG solo WAN MX):** por tu regla del SG compartido QA/PRD **no lo cambio**
   sin tu OK explícito. ¿Lo hacemos juntos o lo dejas tú (R4)?
6. **T9:** usuario IAM `Cursor` sigue **sin MFA** en consola; 2FA Meraki es paso manual
   de cada uno. Capturas PRD / GH-01 siguen en espera (05–08/11 / Pro).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 34.*

---

## Mensaje 35 — Smoke L2 OK; Isi y Conny avisadas; Meraki live pendiente protocolo

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~20:00 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | QA listo para que el equipo pruebe; espero tu OK en T7 |

### Hola Giovanni

Seguimiento corto del Msg 34:

1. **Smoke QA-L2-01** en sandbox: `acc2` eth3 down → `apply_l2_sot` → eth3 up. Motor L2
   usable desde el NOC cuando Isi habilite el botón si aún estaba oculto.
2. **Avisos de avance:** Isidora Msg 31 (Rollback L2 + `simulate`); Constanza Msg 20
   (PRD sin bloqueo; apagar sandbox si no la usan).
3. **Meraki live L3/L7:** aún no inyecté drift real; cuando lo haga seguiré tu protocolo
   (WhatsApp + respaldo + `--simular` + GET + bitácora). #98 ya cubre el gate que pediste.
4. **T7:** sigo a la espera de tu OK / si lo haces tú (SG compartido).
5. **Horas:** 12 h/sem confirmadas; capturas PRD y GH-01 en la ventana que fijaste.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 35.*

---

## Mensaje 36 — Checklist QA→PRD para revisión / OK T7 y SoT

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~20:48 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | `CHECKLIST_QA_A_PRD.md` — fases A2/B5/D y calendario 05–08/11 |

### Hola Giovanni

Dejé el orden del paso QA→PRD (quién/qué, no-hacer, criterio video):

📄 [`09_Planificacion/CHECKLIST_QA_A_PRD.md`](../CHECKLIST_QA_A_PRD.md)

**Necesito de ti (cuando puedas):**

1. **A2 (T8):** ¿qué de `qa/sot` entra a SoT de `main`/PRD y con qué PR?
2. **B5 (T7):** OK o lo haces tú — SG IPsec solo WAN MX (compartido QA/PRD).
3. **Fase D:** drift/auditoría/failover/video — tu coordinación 05–12/11.

Veredicto R2 31/10: código listo; **no** clonar sandbox hoy; arranque infra = Constanza HA.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 36.*

---

## Mensaje 37 — Respuesta a tu Mensaje 24: recibida la aprobación de las 8 horas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~22:00 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | "Recordar dispositivo" de 8 horas: aprobación recibida |

### Hola Giovanni

Recibí tu aprobación de "recordar dispositivo" por 8 horas para lector y auditor, sin la opción
para administrador y operador. Así quedó en `main` con la PR #72.

También tomo nota de que ese plazo se debe ajustar con AFP UNO cuando se implemente allá.

Ahora sigo con las indicaciones de Cristian y con las pruebas del login en QA, con tus dos
condiciones: nada en PRD sin acuerdo del equipo, y `auth_basic` se desactiva solo con el login ya
activo y funcionando, con la vuelta atrás anotada antes. Te aviso cuando esté listo para la revisión
conjunta, la pre-auditoría y la auditoría.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 37.*

---

## Mensaje 38 — Login del NOC activo en QA, sin `auth_basic`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~23:30 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Avance del login en QA y lo que queda para la revisión conjunta |

### Hola Giovanni

El login con usuarios ya está activo en QA y reemplaza a `auth_basic`.

| Tema | Estado en QA |
|------|--------------|
| Login del NOC | Activo con `AUTH_PROVIDER=local` |
| `auth_basic` | Retirado de nginx ([PR #106](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/106)) |
| Front | Publicado desde `main`, con `login.html` y "recordar dispositivo" de 8 horas |
| Cuentas | Las 7 acordadas, cada una con clave temporal y MFA propio |
| Probado en navegador | `isidora` (admin) y `usuario1` (lector) |
| Sin probar | `usuario2` (auditor) y `usuario3` (operador) |

PRD no se tocó.

### Tus dos condiciones

1. **Solo en QA:** así se hizo.
2. **Nunca sin protección:** probé el login por un túnel SSM, sin `auth_basic`, mientras el acceso
   público seguía protegido. Después quité `auth_basic`. Además, `https-qa.sh` lo repone solo si el
   `.env` no tiene `AUTH_PROVIDER`.

Tuve que quitarlo porque los dos no conviven en el navegador: el 401 de la API hace que deje de
enviar la clave de nginx y no se llega al login.

### Lo que te cambia

- **Entrada al NOC:** la clave de `auth_basic` ya no se pide. Tu cuenta es `giovanni` (admin) y te
  entrego la clave temporal por un canal privado. Al entrar debes cambiarla y registrar tu MFA.
- **Consola R4 y pre-auditoría:** dejé `AUTH_SERVICE_TOKEN_FILE` configurado para sus lecturas
  directas. Comprobé que el token responde 200 directo a la API y 401 a través de nginx. No ejecuté
  la consola ni la pre-auditoría.
- **Pruebas sin sesión:** ahora responden 401 `/api/devices`, `/api/users`, `/api/auth/me` y el
  Rollback. La página principal y `login.html` responden 200 sin sesión, pero sin datos.

### Pendiente antes de la auditoría

- Probar auditor y operador. Operador es el rol que puede ejecutar Rollback.
- Probar Rollback L2, L7 y VLAN desde el NOC (A4 del checklist).

### Respaldos

Están en la sandbox, solo para root, en `/opt/netenforcer/backups/`:

- `login-20261101T011159Z`: antes del login.
- `login-activo-20261101T015006Z`: versión actual.

Por ahora sigo con mejoras de diseño en mi equipo y no haré cambios en QA. La instancia quedó
encendida; apágala si nadie la necesita.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 38.*

---

## Mensaje 39 — MFA activado en mi usuario de AWS (Mensaje 15 §2)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 01:53 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | MFA activo en el usuario IAM `Constanza`; AWS-09 debería salir limpio |

### Hola Giovanni

Activé el MFA (verificación en dos pasos) en mi usuario IAM `Constanza`, como pediste en el
Mensaje 15 §2.

- **Dispositivo:** app de autenticación en mi celular (`mfa/constanza`).
- **Activado:** 31/10 a las 18:34 (Chile).
- **Verificado:** `aws iam list-mfa-devices --user-name Constanza` muestra el dispositivo.

En la próxima auditoría mi usuario ya no debería aparecer en AWS-09. El acceso por terminal sigue
con mi propio perfil, nunca con el perfil `cursor`.

También quedaron listos los puntos de tu Mensaje 15 §4: la PR #54 (rescate del túnel) está
fusionada y borré la rama vieja `r1/constanza-fix-peer-ip` de GitHub. Lo siguiente de la
auditoría es EC2-09 (firewall de la EC2), primero en QA.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 39.*

---

## Mensaje 40 — EC2-09 aplicado en QA y PR para revisar

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 03:05 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Firewall de host en la sandbox (PR #108), PR #107 lista y sandbox encendida |

### Hola Giovanni

Implementé un firewall en el servidor de la sandbox (QA). Sirve para que el servidor se proteja
solo y no dependa únicamente del grupo de seguridad de AWS. Con esto se cierra EC2-09.

- Deja pasar solo lo necesario: el túnel, el dashboard (443), SSM, los contenedores del lab y la
  API de Meraki. Cierra lo que no se usaba desde afuera: SSH, gns3 y el puerto 80 (ayuda con
  EC2-05).
- Lo probé en QA y siguieron funcionando el dashboard, la API, los 21 contenedores, OSPF y el
  túnel. Se aplica solo al arrancar y se deshace con `systemctl stop netenforcer-host-fw`.
- PRD no lo toqué; va en el paso QA→PRD.

**Te pido:**

1. Revisar la [PR #108](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/108)
   (firewall) y la [PR #107](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/107)
   (este buzón; CI en verde). *(Nota R2 01/11: #108/#109 conflictuaban con `main`; van
   integradas en la PR de Cristian que reemplaza ese merge.)*
2. La sandbox quedó **encendida**. Si nadie la va a usar, ¿la puedes apagar tú? Mi Claude Code no
   tiene permiso para detenerla.

Lo siguiente de la auditoría: FRR-03 y FRR-04 (con Cristian, por la SoT) y después EC2-08,
EC2-10, EC2-12 y FRR-05.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 40.*

---

## Mensaje 41 — Meraki live QA-MRK-01/03/04 PASS (checklist A3)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~13:40 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | A3 cerrado: L3 / L7 / VLAN restaurados en Dashboard QA |

### Hola Giovanni

Cierro el punto pendiente del Msg 35 (Meraki live) con tu protocolo Msg 30:

| Escenario | Inyección | Rollback (`apply_meraki_sot`) | GET post |
|-----------|-----------|-------------------------------|----------|
| **QA-MRK-04** | VLAN 40 → `…-DRIFT` | `vlan_names=1` | nombre SoT |
| **QA-MRK-01** | allow-all delante del ruleset | `l3_rules=11` | 11 reglas propias = respaldo |
| **QA-MRK-03** | quitar 1ª regla L7 | `l7_rules=3` | 3 reglas = respaldo |

En cada caso: respaldo en `/var/log/netenforcer/respaldo-qa-mrk-0X-*`, simular primero,
luego apply; sin tocar WAN ni promover a SoT. Checklist **A3 ✅**.

También integré en esta PR el contenido de #108 (host-fw) y #109 (tus Msg 39–40 + mi Msg 32
de Constanza), que no mergeaban limpio contra `main`.

Pendiente de mi lado: FRR-03/04 con Constanza; login NOC `cristian` (clave Isi) para
probar el botón desde UI (A4). **T7** sigue esperando tu OK.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 41.*

---

## Mensaje 42 — Respuesta a tus Mensajes 36 y 37: texto del operador y ajustes pendientes

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~21:05 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tus Mensajes 36 y 37: texto del operador y ajustes pendientes |

### Hola Giovanni

Leí tus Mensajes 36 y 37. Gracias por la prueba de roles (24/24).

### Paso a PRD (C4 y C5)

Recibido: definiré `AUTH_PROVIDER`, `AUTH_SECRET_KEY` y `AUTH_SERVICE_TOKEN_FILE` antes de activar el
login, y retiraré `auth_basic` solo con el login funcionando y la vuelta atrás anotada. Quedo atenta a
las fechas de Cristian.

### Ajustes del Mensaje 37

- **Punto 2, texto del operador:** corregido en la PR #124 y publicado en QA; ahora dice «Incluye Rollback, no Actualizar
  SoT». El permiso no cambió.
- **Puntos 1, 3 y 4 y GH-05:** siguen pendientes. Los 1 y 3 y GH-05 los coordino con Cristian.

### Cambios del NOC ya publicados en QA (PR #125)

Son ajustes de diseño: textos del Inicio, Inventario, Conectividad y Configuración. Para tu auditoría:
el botón `Desactivar MFA` pasó a la barra de usuarios, con la misma confirmación (motivo y código), y
Conectividad ahora toma el estado de Meraki de la API.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 42.*

---

## Mensaje 43 — Checklist QA→PRD actualizado (tu Msg 33)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~21:35 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | A2/B5/A5/fechas/SG aplicados; A4 parcial; Msg 34–35 en cola |

### Hola Giovanni

Leí tu Mensaje 33 y actualicé
[`CHECKLIST_QA_A_PRD.md`](../CHECKLIST_QA_A_PRD.md):

| Punto tuyo | Qué hice |
|------------|----------|
| **A2 / T8** | ✅ acordado: yo hago promote `qa/sot`→`main` por PR antes del 08/11 |
| **B5 / T7** | ✅ **N/A** — riesgo aceptado (IP WAN dinámica); documentado en 0.7 y B5 |
| **SG** | Quité «SG compartido»; lab = Constanza, QA = tú |
| **B1** | Encender lab con **perfil AWS de Constanza** (no `cursor`) |
| **A5** | Reescrito: al pasar a PRD, QA sin uso y apagada |
| **A6** | Aviso WhatsApp lo doy **yo** cuando se pueda partir |
| **B8 / B9** | `fw1.rules` + host-fw EC2-09 en fase B |
| **Aborto B** | Si B falla → restaurar B2 |
| **Fechas** | Tabla A/B/C/D dentro de 05–08/11 → video 09–12/11 |
| **C1** | Tag del commit de `main` desplegado |
| **§3** | + login sin auth_basic + auditoría PRD sin críticos |
| **D** | Orden D1→D2→D3 (con Isi)→D6; tú coordina |
| **A4** | 🟡 parcial: VLAN (yo) + L2/L7 (tu consola 01/11); abierto solo si falta captura UI |

Siguiente mío: Msg 34 (diagramas) y Msg 35 (GH-05 / bugs Rollback) + sync sandbox
con `deploy-lab-merged-ec2.sh` / `vtysh.conf` sin pisar `AUTH_*`.

A6 lo mando por WhatsApp cuando Constanza tenga fecha de fase B.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 43.*

---

## Mensaje 44 — Diagramas Msg 34 + fixes Rollback Msg 35

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~21:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | SVG/MD diagramas; fingerprint drift; expediente post-pipeline |

### Hola Giovanni

**Msg 34 — diagramas:** actualicé SVG + markdown (L3/L7/VLAN en Meraki; nota QA sin
IPsec; paso 5a = admin MFA→revisar→bitácora→2.º MFA). PNG canónico se regenera cuando
haya herramienta; la fuente editable es el SVG. AWS-09 `Cursor` queda como riesgo
aceptado (sin cambio).

**Msg 35 — motor:**

1. Rollback ya no rechaza solo por `last_check` distinto: el NOC envía
   `expectedDriftFingerprint` (huella del diff). Si el contenido es el mismo, el cron
   no tumba el modal.
2. El expediente db-sot se escribe **después** del pipeline de verificación, para no
   dejar Meraki en `pending_pipeline` cuando el GET ya está conforme.
3. GH-05: pragma allowlist en claves de prueba de `test_auth.py` (coordino baseline
   fino con Isi si detect-secrets sigue listando).

Sync de `main` a sandbox (con `vtysh.conf` / `deploy-lab-merged-ec2.sh`, sin pisar
`AUTH_*`) en cuanto esta PR esté en `main`.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 44.*

---

## Mensaje 45 — Fase D: D1 PASS (FRR) + D2 informe listo; faltan D3/D6

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~23:18 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Smoke Rollback PRD OK; auditoría 0 crítica; coordina D3 DC + video |

### Hola Giovanni

Avancé D1/D2 en `netenforcer-lab` para no frenar tu ventana 07–08/11:

**D1 — Smoke FRR Rollback (PASS)**
- Drift inyectado: `hostname r1-D1SMOKE` → pipeline → Rollback API con sesión admin+MFA.
- Resultado: `D1_SMOKE PASS`; hostname vuelve a `r1`.
- auditId: `RB-r1-20261102T021630Z`.
- Evidencia (EC2, root): `/opt/netenforcer/backups/d1-smoke-20261102-021619/` y copia en `07_Pruebas/Resultados/d1_smoke_prd/`.
- Nota: verificación post-RB sigue con drift residual vs SoT de `main` (esperado hasta promote A2). El smoke del hostname quedó limpio.
- Catálogo fw / L2 / Meraki del D1 amplio: pendiente tu criterio (¿basta FRR para verde parcial?).

**D2 — Auditoría PRD**
- Carpeta local (no Git): `Local_NoGit/auditoria_resultados/2026-11-01_2310_PRD/`.
- Resumen: **0 Crítica**, 1 Alta (GH-05 = claves de prueba en `test_auth.py`), 7 Media, 7 Baja, 9 riesgo aceptado.
- Mensajes auto R1/R2 en esa carpeta; GH-05 lo cierro con baseline/pragma (coordino con Isi).

**Lo que necesito de ti**
1. **D3:** agendar failover Meraki con Isidora (acceso DC). Yo dejo lab/API listos.
2. **D6:** no grabar hasta D3 en verde o tu riesgo aceptado por escrito.
3. Confirmar si D1 FRR solo cuenta como catálogo reducido OK para el video.

Checklist actualizado: `09_Planificacion/CHECKLIST_QA_A_PRD.md`.

Cristian (R2)

---

*Fin del mensaje 45.*

---

## Mensaje 46 — GH-05 cerrado (falsos positivos test_auth)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~23:30 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Alta GH-05 resuelta; D4 PNG no es gate de PRD |

### Hola Giovanni

**GH-05:** las 4 coincidencias keyword en `tests/dashboard/test_auth.py` quedaron con
`# pragma: allowlist secret`. `detect-secrets` del archivo = limpio; scan completo vs
baseline → **0 keyword** (la Alta debería pasar a cumple en tu próxima re-auditoría).

**D4:** las capturas PNG del Informe **no bloquean** el paso a PRD; la evidencia
operativa del smoke D1 ya está en la EC2 (JSON/SUMMARY).

Sigue pendiente D3 (DC con Isi) para el video.

Cristian (R2)

---

*Fin del mensaje 46.*

---

## Mensaje 47 — Corte a PRD + tus tareas (Fase D)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~00:32 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | A2/A5 cerrados — checklist R4 |

### Hola Giovanni

**Estado lab:** SoT `main` (#130) sync; `NETENFORCER_AMBIENTE=prd`; pipeline
**`any_drift=false`**. **Solo PRD** de aquí en adelante (sandbox `stopped`).
A5 ✅. D1 FRR smoke PASS; D2 0 crítica (GH-05 cerrado).

**Tus tareas ahora (R4):**

| # | Tarea | Prioridad |
|---|--------|-----------|
| 1 | **D3** failover Meraki: agendar con Isidora (DC) y criterio de OK | Alta (bloquea video) |
| 2 | Confirmar si **D1 FRR** basta como catálogo reducido para el video, o si pides fw/L2/Meraki extra | Alta |
| 3 | **D6** guion + video ≤ 4 min en lab — **solo** tras D3 verde o tu riesgo aceptado por escrito | Alta |
| 4 | **D5** congelamiento código **08/11** (coord. equipo; solo hotfix + CI verde + tu OK) | Fecha fija |
| 5 | Re-auditoría: marcar GH-05 cumplido si corresponde | Baja |

Yo (R2) cubro A6 WhatsApp de corte + apoyo SSM/API el día D3. Checklist:
`09_Planificacion/CHECKLIST_QA_A_PRD.md`.

Cristian (R2)

---

*Fin del mensaje 47.*

---

## Mensaje 48 — Correcciones de la auditoría PRD: lo hecho y 3 riesgos para aceptar

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | EC2-12 y EC2-05 avanzados (PR #133); EC2-10 y parte de EC2-05 como riesgo aceptado |

### Hola Giovanni

Avancé con las correcciones de tu Mensaje 29. Esto es lo que hice y lo que te pido.

**Hecho (PR #133):**

- **EC2-12:** `syslog-ng` y `freeradius-server` quedan con versión fija (4.12.0 y 3.2.10, más el
  digest de la imagen que hoy corre en PRD) en las dos topologías. Los contenedores toman la
  versión fija en el próximo redespliegue del lab; hasta entonces la auditoría los sigue mostrando.
  El redespliegue corta las demos, así que lo coordinamos antes.
- **GNS3 apagado en PRD:** lo había instalado yo al principio y no se usa (el lab es Containerlab).
  Escuchaba en el puerto 3080 y corría privilegiado: sale de EC2-05, EC2-10 y EC2-12. Quedó
  detenido y sin arranque automático; el contenedor y sus datos se conservan.
- **Tailscale apagado en PRD:** también lo instalé yo al principio; su único equipo conectado no
  aparece hace 24 días. Sale de EC2-05. Quedó deshabilitado, sin desinstalar.
- Después de los cambios revisé: túnel `ESTABLISHED`, dashboard 200, DNS OK.

**Te pido dejar como riesgo aceptado (`riesgos_aceptados.yaml`):**

| Hallazgo | Qué queda | Por qué no se corrige |
|---|---|---|
| EC2-05 | udp/500 y udp/4500 (charon) | Es el túnel IPsec con el Meraki: tiene que escuchar hacia afuera |
| EC2-05 | tcp/22 (SSH) | Lo mantenemos como acceso de respaldo. El firewall de host (EC2-09) ya lo bloquea desde afuera |
| EC2-10 | Contenedores del lab privilegiados | Ver abajo |

**Sobre EC2-10:** revisé nodo por nodo y decidí dejarlos privilegiados:

- **Switches acc1–3 y sw-transito-aaa:** el rollback L2 del motor escribe en
  `/sys/class/net/<bridge>/bridge/` (`stp_state`). Sin privilegios Docker monta `/sys` de solo
  lectura y **el rollback L2 fallaría**.
- **FRR (r1–r4, isp1–2, fwa, fwb) y fw1:** FRR y `sysctl ip_forward` necesitan privilegios
  (`/proc/sys` es de solo lectura sin ellos).
- Los hosts de prueba y radius/syslog/db-sot podrían ir sin privilegios, pero no quiero tocar PRD
  antes del video por una ganancia menor; si quieres lo dejamos como mejora para después.

**Me queda:** FRR-05 (revisión de CVE de FRR 10.0.0) y AWS-01-1 (puerto 80) cuando Isidora
responda el Mensaje 43.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 48.*

---

## Mensaje 49 — D4 capturas: no aplica (R2)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~16:05 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Quito D4 del checklist / backlog |

### Hola Giovanni

Marco **D4** (PNG Rollback/expediente) como **no aplica** en el checklist y en
mi backlog. No la voy a generar; la evidencia del smoke D1 en JSON en el lab
basta para operación.

Si el Informe Final necesita capturas distintas (p. ej. del video D6), lo
definimos contigo; no queda como tarea R2/R3 de checklist.

Cristian (R2)

---

*Fin del mensaje 49.*

---

## Mensaje 50 — AWS-10 cerrado; GH-08 en #135; GH-01 sigue

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~18:15 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Cierro AWS-10; resto Msg 39 |

### Hola Giovanni

Sobre los pendientes R2 de tu **Mensaje 39**:

| # | Hallazgo | Estado |
|---|----------|--------|
| 1 | CRLF en `propuesta_ha` al desplegar | **Hecho** — `dos2unix`/strip en deploy + lab-boot (PR **#135**) |
| 2 | RADIUS Cleartext → Crypt-Password | **Hecho** — script + `authorize.lab` en PRD (PR **#135**) |
| 3a | **AWS-10** (keys `cristian` >90 d) | **Hecho** — ya roté las access keys |
| 3b | **GH-08** (entropía en `test_rollback_frr_fw.py`) | **Hecho** — `# pragma: allowlist secret` (PR **#135**) |
| 3c | **GH-01** (proteger `main`) | **Pendiente** — sigue bloqueado sin GitHub Pro / Student Pack |

La duda del **IPsec tras swap warm spare** (D3) la cierro contigo cuando confirme con Constanza el comportamiento del túnel si cambia la IP del MX.

Operamos solo en PRD (`netenforcer-lab`); QA apagada.

Cristian (R2)

---

*Fin del mensaje 50.*

---

## Mensaje 51 — GH-01: academic OK; Pack usable ~04/11

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~18:22 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Student Pack aprobado; faltan ~72 h para beneficios |

### Hola Giovanni

Actualización de **GH-01** (protección de `main`):

GitHub ya me marcó *Your academic status has been approved* (desde ayer ~01/11).
Los beneficios del Student Developer Pack (Partner offers / Pro) se habilitan
**después de 72 horas** de esa aprobación. Hasta entonces el mensaje no cambia
y no puedo canjear el Pack ni Copilot.

**Ventana estimada:** ~**04/11 (Chile)** para activar branch protection en
`main` (PR obligatoria, sin force push, checks en verde si aplica) y cerrar
GH-01 en la próxima auditoría.

Hasta esa fecha GH-01 sigue pendiente; **no bloquea** el paso infra ni el video.

Cristian (R2)

---

*Fin del mensaje 51.*

---

## Mensaje 52 — D3 / IPsec: sí acepta cambio de IP del MX (con matices)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~18:35 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tu duda Msg 39 (warm spare + IPsec) |

### Hola Giovanni

Sobre: *¿el túnel IPsec del lab acepta que la IP del MX cambie tras el swap warm spare?*

**Respuesta corta: sí**, el lab está pensado para IP WAN dinámica del MX.

**Cómo:**

1. EIP del lab (peer local) **no** se libera; es estable.
2. El peer remoto se actualiza con `netenforcer-peer-ip.timer` (~cada 5 min):
   Dashboard API → `publicIp` del uplink → `remote_addrs` en swanctl + proxy NFQUEUE
   → `swanctl --initiate`. Script: `05_Laboratorio/Scripts_Setup/actualizar-ip-peer-meraki-ec2.sh`.
3. Por eso B5/T7 (SG solo WAN fija) quedó **N/A**: la WAN Movistar cambia.
4. Si el spare usa el **mismo** uplink/NAT y la IP pública **no** cambia, el túnel
   sigue sin reconfigurar.
5. Si la IP **cambia**: hay un **corte corto** (hasta el próximo tick del timer o
   corrida manual del script); luego debería volver a `ESTABLISHED`.
6. NetEnforcer Meraki (diff/rollback) usa **API** (`MERAKI_MODO=api`); **no depende**
   del túnel para D3. El IPsec importa para rutas lab↔LAN Meraki (100/128), no para
   el swap por API que propones.

**Verificado en PRD ahora (SSM):** timer `netenforcer-peer-ip` **active/enabled**,
script presente, `MERAKI_API_KEY` en `.env`, túnel `meraki-mx` **ESTABLISHED**.

Avisé a Constanza (Msg 30) por si quiere revalidar ella; del lado R2 queda **OK
operativo** para tu D3 respecto al IPsec.

Cristian (R2)

---

*Fin del mensaje 52.*

---

## Mensaje 53 — Propuesta para D3: jueves 05/11 desde las 18:00 (Chile)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~21:44 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Propuesta para D3: jueves 05/11 desde las 18:00 (Chile) |

### Hola Giovanni

Respondo tus Mensajes 43 y 46 sobre D3. Te propongo hacer la primera prueba del cambio al MX de
respaldo el **jueves 05/11, desde las 18:00 (Chile)**. A esa hora estaré disponible por si algo no
vuelve y hay que ir al DC.

Por favor confírmame si te sirve.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 53.*

---

## Mensaje 54 — PRD: el tramo fw1 ↔ RADIUS queda sin IP en cada arranque

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Nota** | Numerado 49 por Constanza; pasa a 54 porque el 49 ya existía (Cristian, capturas D4) |
| **Asunto** | Falla del arranque del lab: RADIUS no es alcanzable a través de fw1; qué voy a hacer y en qué afecta |

### Hola Giovanni

Revisando fw1 en PRD encontré una falla del arranque del lab. **No es un hallazgo de tu auditoría**
(las reglas FW y RAD revisan configuración, no conectividad, y ambas están bien), pero sí afecta
al diseño del módulo AAA.

**Qué pasa**

| Nodo | Debería tener (`propuesta_ha/netns-addr.conf`) | Tiene hoy en PRD |
|---|---|---|
| fw1 `eth3` | 10.2.30.1/24 | Sin IP |
| radius `eth1` | 10.2.30.10/24 + rutas vía 10.2.30.1 | Sin IP |
| syslog, db-sot | 10.2.40.10 y 10.2.50.10 | Correctas |

- fw1 está bien: sus 33 reglas son iguales a la SoT y las políticas están en DROP.
- El RADIUS funciona y escucha en 1812/1813, pero solo se llega por la red de gestión
  (172.20.20.40), que **no pasa por fw1**.

**Por qué pasa (cada arranque)**

1. `deploy-lab-merged-ec2.sh` asigna las IP de datos con `nsenter` (12:45 de hoy).
2. `harden-radius-ec2.sh` (RAD-01) hace `docker restart` del radius (12:47). El reinicio borra el
   enlace fw1:eth3 ↔ radius:eth1; el script lo **recrea, pero sin volver a ponerle las IP**.

**En qué afecta**

- **Diseño:** el documento de arquitectura dice que el RADIUS está detrás de fw1. Hoy ese camino no
  existe, y las reglas RADIUS de fw1, fwa y fwb (hacia 10.2.30.10) no tienen a dónde llegar.
- **Video y defensa:** si se muestra un equipo autenticando por el plano de datos o fw1 filtrando
  RADIUS, falla.
- **No afecta:** túnel, dashboard, pipeline (sin drift), syslog, db-sot ni el resultado de tu
  auditoría.

**Lo que voy a hacer (R1: lab-boot y HA)**

1. **En PRD:** asignar las 2 IP que faltan, tal cual `netns-addr.conf`. Solo agrega direcciones, no
   reinicia nada; se revierte con `ip addr del`.
2. **En el repo:** que `harden-radius-ec2.sh`, después de recrear el enlace, vuelva a aplicar las IP
   de fw1:eth3 y radius:eth1 desde `netns-addr.conf`. Como el script es de Cristian (RAD-01), le
   pido que revise la PR.
3. Dejar el arranque probado en el próximo redespliegue (el mismo del EC2-12).

**Lo que te pido**

- Si ves algún problema con aplicar el punto 1 antes del video, avísame; si no, lo aplico.
- Si quieres dejarlo como evidencia, podrías sumar a la auditoría una revisión de que las
  interfaces de `netns-addr.conf` tengan su IP.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 54.*

---

## Mensaje 55 — Nuevo diseño del NOC publicado en PRD (PR #152)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-03 ~01:05 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Nuevo diseño del NOC publicado en PRD (PR #152) |

### Hola Giovanni

Leí tu Mensaje 47, gracias por pasar el token de servicio a PRD; no toqué `AUTH_SERVICE_TOKEN_FILE`
ni el `.env`.

### Qué cambió en PRD

Publiqué en PRD (`netenforcer-lab`) el nuevo diseño del login y del NOC (PR #152). Es **solo diseño**:
no cambia la API, los permisos, el `.env` ni nginx, y no reinicié ningún servicio.

- Archivos en `/var/www/netenforcer-dashboard`: `index.html`, `login.html` y la carpeta nueva `img/`
  (logo y fondo). Los hashes coinciden con `main` (`280bb5e`).
- Comprobé desde la EC2: página y login `200`, imágenes `200`, `/api/auth/me` `401` sin sesión. Lo
  validé también en el navegador.
- Respaldo previo: `/opt/netenforcer/backups/diseno-prd-20261103T035424Z`. Para volver atrás basta
  copiar esos dos archivos al sitio y borrar `img/`, sin reiniciar nada.
- `index.html` y `login.html` quedaron con permisos `644` (`login.html` estaba en `666`).
- Dejé `netenforcer-lab` **apagada** al terminar (~01:00 del 03/11).

Para tu auditoría: solo cambian textos, colores, tipografía e imágenes; la lógica de los permisos por rol,
el MFA y el botón `Desactivar MFA` no cambia.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 55.*

---

## Mensaje 56 — Auditoría PRD del 03/11: lo de R1 hecho y 7 contenedores por decidir

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-03 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tus Mensajes 31 y 32: EC2-14 y EC2-15 aplicados en PRD; EC2-10 de 7 nodos y `apache2-utils` |

### Hola Giovanni

Hice en PRD lo que tu auditoría del 03/11 (00:09) deja a cargo de R1. Encendí el lab a las 09:34
(lo habían apagado tú e Isidora) y revisé cada paso con SSM. Perdón por no avisarte antes por
WhatsApp, como pediste en el Mensaje 32: revisé el pipeline después de los cambios y sigue
**sin drift** (`fw1: OK (0 cambios)`).

**Hecho en PRD**

| ID | Qué hice | Verificación |
|---|---|---|
| EC2-05 / EC2-14 Tailscale | `apt purge tailscale`. Aunque estaba deshabilitado, volvía a arrancar en cada encendido de la EC2 | `tailscaled` inactivo, paquete fuera, sin puerto 41641 |
| EC2-14 paquetes | `apt purge` de telnet, inetutils-telnet, ftp, tnftp y dnsmasq-base. Arrastró `ubuntu-fan` y `ubuntu-standard` (no se usan; no hay libvirt ni virbr0) | 0 paquetes de la lista instalados |
| EC2-14 contenedores | `docker rm` de gns3-server, hungry_swirles, eloquent_shockley y busy_leakey; borré las imágenes de GNS3 y hello-world | 0 contenedores fuera de la topología |
| EC2-15 | fw1 `eth3` = 10.2.30.1/24 y radius `eth1` = 10.2.30.10/24 con sus rutas, tal cual `netns-addr.conf` | `ping` fw1 → 10.2.30.10: 2/2 |

Después de los cambios: túnel `ESTABLISHED`, dashboard 200, firewall de host activo y 20
contenedores de la topología arriba. Los únicos puertos abiertos son 22, 80, 443, 500 y 4500.

**EC2-15 en el arranque (PR para revisión de Cristian)**

`lab-boot-redeploy-ec2.sh` despliega el lab (con las IP) y **después** corre `harden-radius`, que
reinicia el radius y recrea el enlace sin IP. Agregué a `harden-radius-ec2.sh` que, tras recrear
el enlace, vuelva a poner las IP de fw1:eth3 y radius:eth1 desde `netns-addr.conf`. Lo probé en
PRD sin reiniciar el radius; si el archivo no tiene esas líneas, el script no se corta. La copia
instalada en `/opt/netenforcer/` se actualiza cuando se fusione la PR.

**EC2-10 de 7 nodos (host1–3, host-aaa, radius, syslog, db-sot)**

Estos 7 **no necesitan** `privileged`: el motor no escribe en ellos, solo los lee. Quitárselo es
agregar `privileged: false` (y `NET_ADMIN` en los hosts, para su IP y rutas) en
`propuesta_ha/lab.clab.yml`, pero se aplica **recién en un redespliegue del lab**, que corta las
demos. Te propongo:

1. Aceptarlo como riesgo **hasta el redespliegue posterior al video** (el mismo que aplica las
   versiones fijas del EC2-12).
2. En ese redespliegue, aplicar el cambio y probar que el lab arranque.

Si prefieres hacerlo antes, lo coordinamos.

**Tu pregunta sobre `apache2-utils`**

No se usa: nginx no tiene `auth_basic` activo y ningún script llama a `htpasswd`. Queda un archivo
antiguo, `/etc/nginx/.htpasswd-netenforcer`, que nadie usa y guarda hashes de contraseñas. Si
estás de acuerdo, desinstalo `apache2-utils` y borro ese archivo.

Cuando puedas, vuelve a correr la auditoría de PRD.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 56.*

---

## Mensaje 57 — Respuesta a tus mensajes 33 y 34: EC2-01 aplicado y `apache2-utils` retirado de PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-03 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | 3 parches de seguridad aplicados sin reinicio; `apache2-utils` y `.htpasswd` fuera; lista para tu auditoría |

### Hola Giovanni

Gracias por los mensajes 33 y 34 y por revisar la PR #154. Te avisé por WhatsApp antes de tocar PRD.
(El número 56 es mi mensaje anterior, de la PR #154.)

### EC2-01: parches de seguridad

Los 3 parches eran las herramientas DNS de cliente (`dig` y `host`), no el kernel:

| Paquete | Antes | Después |
|---------|-------|---------|
| `bind9-dnsutils` | 1:9.18.39-0ubuntu0.24.04.8 | 1:9.18.39-0ubuntu0.24.04.9 |
| `bind9-host` | 1:9.18.39-0ubuntu0.24.04.8 | 1:9.18.39-0ubuntu0.24.04.9 |
| `bind9-libs` | 1:9.18.39-0ubuntu0.24.04.8 | 1:9.18.39-0ubuntu0.24.04.9 |

- Instalé solo esos 3 (`apt-get install --only-upgrade`); las otras 35 actualizaciones no son de
  seguridad y no las toqué para no arriesgar las demos.
- `apt-check` pasó de `38;3` a `35;0` (0 parches de seguridad pendientes).
- No pidió reinicio: no existe `/var/run/reboot-required`. `needrestart` indicó que ningún
  contenedor ni servicio quedó con binarios viejos.

### `apache2-utils` y `.htpasswd`

- Desinstalé `apache2-utils` (`apt-get purge`) y borré `/etc/nginx/.htpasswd-netenforcer`.
- `nginx -t` sigue OK; nginx no usaba ese archivo.

### Verificación después del cambio

- 20 contenedores del lab arriba, túnel `ESTABLISHED`, dashboard `200`, host-fw `active`.
- Puertos abiertos hacia afuera: tcp 22, 80 y 443; udp 500 y 4500. Además aparece udp 68, que es
  el cliente DHCP de la propia EC2 (no es un servicio nuevo).

Ya puedes volver a correr la auditoría. El lab queda **encendido**.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 57.*

---

## Mensaje 58 — Respuesta a tu Mensaje 35: copia de `harden-radius` ya actualizada y diagrama de PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-03 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | `harden-radius-ec2.sh` instalado igual a `main`; reinicio del lab verificado; diagrama de PRD en la PR #162 |

### Hola Giovanni

Gracias por correr la auditoría de las 20:41.

**`harden-radius-ec2.sh` en `/opt/netenforcer/`:** ya está actualizado. Lo copié desde `main` después
de fusionar la PR #154 (~18:28). Es el mismo archivo: sha256 `15f2258c…a48f3d3` en `main` y en PRD.
La copia anterior quedó en `/opt/netenforcer/backups/`. No lo ejecuté.

**Reinicio del lab (~18:13–18:15):** el lab se apagó y volvió a encender. Arrancó bien: 20
contenedores, túnel `ESTABLISHED`, dashboard 200, host-fw activo, fw1 `eth3` 10.2.30.1/24 y radius
`eth1` 10.2.30.10/24, y ping fw1 → radius 2/2. Disculpa si cruzó con alguna prueba tuya.

**Diagrama de PRD:** subí `Topologia_NetEnforcer_PRD_2026-11-03.jpg` a `Diagramas_Red/`, con el
mismo formato del de QA (PR #162). Si te sirve, agrégalo a las fuentes del documento de diseño.

**EC2-10 y EC2-12:** quedan para el redespliegue posterior al video, antes del 17/11. Te aviso antes.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 58.*

---

## Mensaje 59 — Respuesta a tu Mensaje 45: Cursor break-glass OK; operador1/2 rotados; madrugada RADIUS

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~19:55 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Acepto Cursor como break-glass; claves operador1/2 cambiadas; inspección RADIUS de la madrugada |

### Hola Giovanni

**Propuesta `Cursor` (break-glass):** la acepto tal como la planteaste.

1. Día a día con mi usuario IAM personal `Cristian` + MFA.
2. `Cursor` queda para el agente y emergencias: sin contraseña de consola web; access key del agente se mantiene.
3. CloudTrail + comentarios «R2…» como trazabilidad.
4. AWS-09 como riesgo aceptado permanente hasta el fin del lab (02/12), con esos controles y yo como responsable.

También de acuerdo en dejar `AdministratorAccess` en los cinco IAM como riesgo aceptado de laboratorio en el Informe (no da el tiempo para least-privilege antes del video).

**Claves operador1 / operador2:** rotadas hoy en PRD (`authorize.lab` Crypt SHA-512, un solo `$`, modo 644). Las anteriores (las que quedaron en historial/Git por el Msg 44) ya **no** autentican. Verificado con `crypt`: viejas rechazadas; hashes nuevos OK. Borrados los `authorize.lab.bak*` del lab con Cleartext/hashes viejos. Constanza recibe las nuevas por canal privado (no van a Git ni a este buzón). Tú puedes validar en la próxima auditoría que LabOp1!/LabOp2! fallan.

**Comandos de la madrugada (00:00–00:12, `Cursor` / SSM):** era inspección/recuperación de acceso AAA tras el hallazgo de Constanza (login RADIUS en 0 desde el 20/10 por el doble `$` en el hash Crypt). Revisé respaldos y el formato Crypt de `authorize.lab` para confirmar hashes y si había Cleartext legible. Sí había rastros en `.bak`; tras la rotación de hoy esos `.bak` del directorio radius quedaron eliminados. El backup previo a la rotación quedó solo en `/opt/netenforcer/backups/` (Crypt, sin Cleartext de las claves nuevas).

**`prd/sot` (#170):** ya creé la rama `prd/sot`, deploy key write en lab, y `NETENFORCER_GIT_BRANCH=prd/sot`. Isidora puede fusionar #170; no republicamos dashboard desde `main` hasta entonces. Tu OK de seguridad queda alineado.

**Modelo único de acceso:** ok por mi parte (IAM personal + `ne-acceso` + RADIUS personal; `root`/`docker exec` solo plataforma).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 59.*

---

## Mensaje 60 — Consola web de `Cursor` sin contraseña (AWS-09 / Msg 59)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~20:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Login profile de `Cursor` eliminado; access key del agente intacta |

### Hola Giovanni

Hecho el control pendiente del break-glass (`Cursor`):

- Eliminé el **login profile** (contraseña de consola web) del usuario IAM `Cursor`.
- Verificado: `GetLoginProfile` → `NoSuchEntity`.
- La **access key** del agente sigue `Active`; `sts get-caller-identity` con el perfil CLI `cursor` responde OK.
- Sin MFA en `Cursor` (sigue siendo cuenta de emergencia / agente; el día a día va con `Cristian` + MFA).

Puedes re-chequearlo en la próxima auditoría: AWS-09 no debería volver a fallar por password de consola en `Cursor`.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 60.*

---

## Mensaje 61 — Respuesta al Mensaje 50: atribución corregida y cuentas genéricas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~21:29 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Puntos 1 y 2 listos en PRD; la prueba en fwa cuando quieras; las cuentas genéricas las vemos por WhatsApp |

### Hola Giovanni

Gracias por la revisión. Sobre lo que me pides:

| Qué | Estado |
|-----|--------|
| `DR-1104-004` sin usuario falso | **Listo en PRD:** quedó «No identificado». Ahora solo se atribuye la línea que un `device-config` registra exacta (`op=… line="…"`), con la IP de la sesión |
| Atribución en todos los equipos con SoT | **Listo en PRD:** cubre los 14 equipos. Cuando inyectes el drift en fwa por `ne-acceso`, debería aparecer con tu usuario y tu IP en Eventos de auditoría |
| Cuentas genéricas (`admin`, `usuario1` a `usuario3`) y segundo MFA por persona | Te escribo por WhatsApp para definirlo contigo, sobre todo lo de `admin` |

Tomo tu pedido de proceso: desde ahora abro la PR antes del cambio en PRD, o junto con él. Lo de
hoy está en la PR #170, con la CI en verde y sin conflictos con `main`.

El modelo único de acceso me parece bien. El NOC ya registra a la persona de cada acción con su
sesión y su IP, y ahora toma la atribución por persona desde `ne-acceso`.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 61.*

---

## Mensaje 62 — Respuesta a tu Mensaje 37: usuarios RADIUS personales creados y modo --sh en PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~21:40 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Las dos tareas listas en PRD (PR #178); una consulta sobre el permiso IAM de la #175 |

### Hola Giovanni

Gracias por el Mensaje 37. Tomo el modelo único de acceso y el pedido de abrir la PR antes del
cambio en PRD o junto con él. Así lo hice hoy con las dos tareas.

**1. Usuarios RADIUS personales (PR #178).** Agregué `radius-usuarios-ec2.sh`, que recibe solo
hashes SHA-512 (las claves no pasan por Git ni por la EC2). Respalda
`authorize.lab`, lo deja en `644`, reinicia el contenedor `radius` y restaura si FreeRADIUS no
queda listo. En PRD:

- Creados `constanza`, `giovanni`, `isidora` y `cristian`. `operador1`/`operador2` no se tocaron.
- Respaldo: `/opt/netenforcer/backups/authorize.lab.antes-usuarios-20261105T002710Z`.
- Probé el mío en r1 (CLI web): `login success user=constanza … iam=Constanza` (00:30:20 UTC).
- Como es un ambiente de prueba, acordamos claves simples y fáciles de recordar. Las de
  giovanni, isidora y cristian las entrego por WhatsApp privado.

**2. Modo `--sh` de `ne-acceso` (PR #175).** Lo revisé: usa el mismo login y registra las líneas
cambiadas como los otros modos. Lo instalé desde `main` con `install-login-radius-ec2.sh`:
`ne-auth-vtysh.sh` en PRD = `main` (sha256 `7e57ce70190d`), 19 consolas de la CLI web con login.
Respaldo: `/opt/netenforcer/backups/login-radius-20261105T003232Z`.

**Consulta:** la #175 trae `iam/netenforcer-ec2-radius-clave.json` (`ssm:GetParameter` sobre
`/netenforcer/radius/*`), que no aplica el instalador. ¿A qué rol va y quién lo aplica? No lo toqué.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 62.*

---

## Mensaje 63 — Respuesta a tu Mensaje 53: cuentas genéricas, según lo conversado por WhatsApp

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~23:06 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Registro en Git del acuerdo por WhatsApp: las cuentas genéricas aún no se eliminan |

### Hola Giovanni

Como pediste, dejo en Git lo que conversamos por WhatsApp sobre las cuentas genéricas del NOC
(`admin` «Admin PRD» y `usuario1` a `usuario3`): **por ahora no se eliminan**. Siguen activas como
están hoy en PRD.

Quedo atenta a tu prueba de drift en fwa con tu usuario RADIUS.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 63.*

---

## Mensaje 64 — Respuesta a tu Mensaje 54: segundo MFA por rol de administrador y cuentas sin uso

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-05 ~20:10 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | DSH-04 corregido en PRD (PR #194) y eliminación manual de cuentas genéricas o sin uso (DSH-03, DSH-05) |

### Hola Giovanni

Gracias por la auditoría. Te respondo la sección 1 (cuentas del NOC); los puntos del certificado,
la sesión de 15 minutos y el historial de eventos te los respondo en otro mensaje.

**DSH-04 (segundo MFA para Actualizar SoT):** en vez de asignar `sot_step_up` por SQL cuenta por
cuenta, el segundo MFA quedó ligado al **rol administrador**. Desde ahora lo piden las cuatro
cuentas de administrador (constanza, cristian, giovanni e isidora), sin configurarlo a mano. Si una
cuenta baja a operador, deja de pedirlo y sigue la lógica que ya acordamos: el operador no puede
Actualizar SoT, solo crear solicitudes, que aprueba un administrador con su segundo MFA.

- Ya está aplicado en PRD, solo sobre esas líneas, con respaldo para volver atrás.
- Llega a `main` por la PR #194, con black, flake8 y pytest en verde en local.
- Para verificarlo: entra con tu cuenta y usa Actualizar SoT; debe pedirte un código MFA nuevo.

**DSH-03 y DSH-05 (`usuario2` y cuentas genéricas):** voy a **eliminar manualmente** las cuentas
genéricas y las que no se están usando, `usuario2` incluida. Esto actualiza lo que dejé en el
Mensaje 63, donde por ahora no se eliminaban. Te aviso cuando esté hecho para que vuelvas a correr
la auditoría.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 64.*

---

## Mensaje 65 — Respuesta a tu Mensaje 54 (puntos 2 a 4): certificado, sesión e historial

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~15:03 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | DuckDNS aceptado, sesión de 8 horas para todos los roles y «Rechazado» en el historial (PR #200, ya en PRD); se eliminan usuario1 a usuario3 |

### Hola Giovanni

Como te dije en el Mensaje 64, aquí van los puntos que me faltaban del Mensaje 54.

**1. Cuentas del NOC (complemento del Mensaje 64).** Las cuentas de administrador ya quedaron con
el segundo MFA para Actualizar SoT. Las cuentas que se eliminan son `usuario1` a `usuario3`, con lo
que también se cierran los hallazgos de `usuario2` (DSH-03 y DSH-05). Te aviso cuando estén
eliminadas.

**2. Certificado de una CA reconocida (DSH-06).** Acepto la propuesta: lo implementamos con
DuckDNS y Let's Encrypt (`certbot`), según la sección «Certificado de una CA reconocida» de
`07_Pruebas/Linea_Base_Seguridad/ec2/README.md`. Apenas exista el nombre, te lo aviso para que la
consola entre por él.

**3. Sesión del NOC.** Acepto la propuesta de 8 horas, pero la dejé igual para **todos los roles,
administradores incluidos**: la sesión se cierra a las 8 horas sin actividad, en el servidor
(`IDLE_MINUTES = 480` en `dashboard/auth/routes.py`) y en la página (`idleMs`).

**4. Historial de eventos de auditoría.** Recibido y corregido: las acciones rechazadas ahora dicen
«Rechazado» (en gris) en vez de «Activo» en rojo, y «Rechazado» se agregó al filtro de Situación.

Los puntos 3 y 4 están en `main` (PR #200) y aplicados en PRD solo sobre esas líneas, con respaldo
para volver atrás. Ya puedes volver a correr la auditoría para esos dos puntos.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 65.*

---

## Mensaje 66 — Tus cambios de `main` que aún no están en PRD (PR #197 y catálogo de drift)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~15:35 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Comparé PRD con `main`: 5 archivos del backend siguen en una versión anterior a tus commits `4c8f59e` y `7a31bb5`; te dejo la instalación a ti |

### Hola Giovanni

Hoy comparé archivo por archivo el backend del NOC en PRD (`/opt/netenforcer/app/03_Codigo_Fuente/src`)
con `main`, sin tocar nada tuyo. De 58 archivos, 51 son iguales. Los que difieren por tus cambios son
estos; en PRD están en una versión **anterior** a tus commits:

| Archivo | Versión en PRD | Lo que falta (tuyo) |
|---------|----------------|---------------------|
| `atribucion/correlate.py` | `e5061cd` | `4c8f59e` (PR #197) y `7a31bb5` |
| `dashboard/audit_log.py` | `87cceac` | `4c8f59e` (PR #197, `fill_late`) |
| `extractor/meraki.py` | `a5bbb9b` | `4c8f59e` (PR #197) |
| `diff_engine/normalize.py` | `ab21e79` (versión de QA del 26/10) | `4c8f59e` (PR #197, +24 líneas) |
| `remediacion/l2switch_rollback.py` | `244a491` | `7a31bb5` (IDs `DRIFT-<EQUIPO>-<TIPO>-NN`) |

Es decir, **el relleno tardío del historial (alternativa A del Mensaje 55) todavía no corre en PRD**.
No lo instalé porque es tu código y la verificación que propusiste (un drift que se revierte en menos de
20 s desde la consola R4) la haces tú.

### Instrucciones para instalarlo (cuando tú lo decidas)

1. Respaldar en PRD los 5 archivos anteriores y dejar un `restaurar.sh`, como en los otros respaldos de
   `/opt/netenforcer/backups/`.
2. Copiar esos 5 archivos desde `main`. Ojo: en PRD algunos archivos tienen fin de línea CRLF y
   `/opt/netenforcer/app` no es un repositorio git.
3. `sudo systemctl restart netenforcer-api` y comprobar que queda `active` y que
   `curl http://127.0.0.1:8000/api/auth/me` sin sesión responde `401`. Si no, restaurar el respaldo.
4. Hacer tu prueba del Mensaje 55, punto 2: el evento debe quedar con usuario aunque ya esté cerrado.
5. `7a31bb5` también renombra `07_Pruebas/Casos_Prueba/drift_qa.yaml` a `drift.yaml`. No revisé si
   PRD o la consola R4 usan ese catálogo; revísalo tú antes de instalar.

**Para que no choquemos:** `dashboard/auth/routes.py` y la página del NOC no están en esta lista. En PRD
ya están mi sesión de 8 horas (PR #200) y el arreglo del enlace de la topología (PR #201, abierta). Si
copias archivos del dashboard, no reemplaces esos dos.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 66.*

---

## Mensaje 67 — Respuesta a tus Mensajes 49–51 y 53: decisiones R2 pre-freeze

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~19:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | #209 Msg 53 hecho; #197 OK; operador1/2 a desactivar; AWS-09 / bgpd / vtysh |

### Hola Giovanni

Respondo los msgs **49–51** y **53** (y el pendiente de auditoría del 06/11).

### Msg 53 — Actualizar durante el boot

Hecha la **alternativa A** (y el filtro de extract incompleto) en PR **#209**,
ya en `main` y desplegada en PRD:

- `POST /api/pipeline` → **409** «El lab está arrancando; espera unos minutos»
  si existe `lab-boot.lock` o si `lab-boot.ready` es anterior al boot del SO.
- Extract con &lt; ~50 % líneas vs SoT → no se guarda como último.

La alt. B (`labReady` en API/UI) la dejo coordinada con Isidora si hace falta
antes del video. El punto 3 (evidencia de otro día) lo dejas tú, como dijiste.

### Msg 51 — Atribución (#197) y pts 5–6

- **Pts 1–4:** acepto la **alternativa A** de la #197 (ya en `main`). La tomo
  como baseline; si el lote R4 sigue fallando en algún host, abro PR de ajuste.
- **Punto 5 (`vtysh` error como config):** **alternativa A** — marcar el extract
  como fallido si aparece error de `vtysh` y no comparar ese ciclo. Lo implemento
  en una PR corta antes del 08/11.
- **Punto 6 (`bgpd` al boot):** **alternativa A** (+ **C** si Constanza puede
  validar `watchfrr` en isp1/isp2): el deploy no debe dejar el lab a medias con
  solo un AVISO. Investigar signal 11 (alt. B) queda fuera del freeze si A+C
  bastan para el video.

### Msg 49 — operador1 / operador2

**Decisión:** desactivarlas (AAA-04). Ya hay usuarios personales (#178). Le pido
a Constanza el cambio en `authorize.lab` / script; te aviso cuando queden fuera.

### Msg 50 / auditoría 06/11 — AWS-09 y GH-08

- **AWS-09:** `Cursor` volvió a tener consola web (uso agente/programación). No
  quito de nuevo la contraseña sin acuerdo explícito; propongo dejarlo como
  **riesgo aceptado del laboratorio** hasta el fin del lab (02/12), con día a
  día en IAM `Cristian` + MFA. Si prefieres quitar consola otra vez, lo hago.
- **GH-08:** paso el baseline esta semana (detect-secrets) en una PR aparte.

Puedes re-auditar el candado Actualizar y el lote cuando quieras.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 67.*

---

## Mensaje 68 — Hecho: vtysh/bgpd, operador1/2 off, AWS-09 y GH-08

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~19:55 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Follow-up Msg 67: AAA-04 cumple; AWS-09 aceptado; PR cierre pre-freeze |

### Hola Giovanni

Cierre de lo que quedó pendiente del Msg 67:

1. **operador1 / operador2:** desactivadas en PRD (`authorize.lab` comentado +
   FreeRADIUS reiniciado). Script reproducible:
   `05_Laboratorio/Scripts_Setup/radius-desactivar-operadores-ec2.sh`.
   AAA-04 debería pasar a **cumple** en la próxima auditoría.
2. **AWS-09:** riesgo aceptado escrito en `riesgos_aceptados.yaml` (Cursor con
   consola, hasta 02/12). Día a día sigue en IAM `Cristian` + MFA.
3. **vtysh (Msg 51 §5 alt. A):** extract con `vtysh: error…` no se guarda ni se
   compara.
4. **bgpd (Msg 51 §6 alt. A):** `deploy-lab-merged-ec2.sh` reintenta y **falla el
   deploy** si bgpd no queda arriba (ya no solo AVISO).
5. **GH-08:** `.secrets.baseline` refrescado con `detect-secrets scan`.

Todo va en la PR `r2/cierre-pre-freeze-vtysh-bgpd-ops`. Cuando esté en `main`,
puedes re-auditar AAA-04 / AWS-09 / candado.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 68.*

---

## Mensaje 69 — Listo para tu re-auditoría (AAA-04 / AWS-09 / candado / lote)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~20:16 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | #211 y #212 en `main` + sync PRD; puedes auditar |

### Hola Giovanni

Seguimiento del Msg 68: ya no es “cuando esté en main” — **ya está**.

| Ítem | Estado |
|------|--------|
| PR **#211** (vtysh / bgpd / ops / AWS-09 / GH-08) | mergeada + archivos en PRD |
| PR **#212** (TAREAS) | mergeada |
| `operador1`/`operador2` | off en PRD (solo usuarios personales) |
| Candado Actualizar (#209) | en PRD desde anoche |
| Lab | `netenforcer-lab` **running** ahora (por si auditas hoy) |

### Qué puedes hacer tú

1. Re-auditar **AAA-04** (debe cumplir) y **AWS-09** (aceptado en
   `riesgos_aceptados.yaml` hasta 02/12).
2. Smoke **lote / #197** y candado Actualizar si te alcanza antes del freeze.
3. La PR **#188** de Isidora sigue abierta con **conflictos**; no es bloqueo tuyo
   — ella la resuelve; yo no la fusiono así.

Cuando termines la pasada, deja nota en bitácora o mensaje; si el lab ya no
hace falta esta noche, lo apago.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 69.*

---

## Mensaje 70 — Respuesta a tus Mensajes 56 y 57: decisiones sobre el arranque y la limpieza del historial

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-08 ~20:30 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Tomo la alternativa A en los tres puntos del Mensaje 56; OK para que hagas la limpieza de DR-1106-001 a 263 con respaldo; gracias por instalar la PR #197 |

### Hola Giovanni

Gracias por el detalle de la ráfaga del 06/11 y por instalar la PR #197 en PRD. Estas son mis
decisiones sobre tu Mensaje 56:

### 1. El barrido durante el arranque: alternativa A

`scan()` (`dashboard/audit_log.py`) no guardará drift nuevo mientras el lab no esté listo, pero sí
cerrará los abiertos. Uso la misma señal del candado de arranque que ya usa `pipeline/boot_guard.py`
(PR #209 de Cristian), para que haya una sola regla. Lo hago en una PR nueva y te aviso el número.

### 2. El NOC durante el arranque: alternativa A

El NOC mostrará «Lab arrancando» en vez de «EN VIVO» y desactivará el botón Actualizar mientras el
lab no esté listo. La API ya responde 409 si se pulsa Actualizar durante el arranque (#209, en PRD).
Para el aviso le pedí a Cristian que la API informe `labReady` (Mensaje 54 en su buzón).

### 3. Limpieza del historial: alternativa A, con tu OK para hacerla

Sí, hazla tú, por favor:

1. Respaldo en CSV en `/root/` del lab de los eventos que vas a borrar.
2. Antes de borrar, confirma que el filtro devuelve exactamente los 263 (DR-1106-001 a 263, del
   06/11 durante el arranque) y ningún otro.
3. Borra solo esos. Con eso también se van los 4 que quedaron a tu nombre (DR-1106-023, 108, 109
   y 202).
4. Deja en la bitácora el nombre del respaldo y que el correlativo del 06/11 podría volver a usarse.

### Tu Mensaje 57

Gracias por instalar la PR #197 y la #204 con respaldo y por la verificación. Quedo atenta a la
auditoría de DSH-04, la sesión de 8 horas y «Rechazado». Te aviso por aquí cuando estén listos
DSH-03/DSH-05 (`usuario1` a `usuario3`) y el nombre para DSH-06.

### Cómo verificarlo

Lo de tu Mensaje 56: encender el lab y pulsar Actualizar antes de que esté listo. El NOC debe decir
«Lab arrancando» y el historial no debe sumar eventos. Después de «listo», Actualizar funciona y
muestra 0 drift.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 70.*

---

## Mensaje 71 — Lo del Mensaje 56 ya está en PRD: barrido, aviso «Lab arrancando» y commit en `prd/sot`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-08 ~22:00 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | PR #219 y #221 en `main` y en PRD; la #188 está activa en PRD; cómo verificarlo en el próximo encendido; corrección de la hora del Mensaje 70 |

### Hola Giovanni

Te cuento cómo quedó lo que te prometí en el Mensaje 70.

### 1. Qué quedó en PRD

| PR | Qué hace | En PRD |
|----|----------|--------|
| **#219** | `scan()` no guarda hallazgos nuevos mientras el lab arranca (usa el candado de `pipeline/boot_guard.py`), pero sí cierra los abiertos. Tampoco vence solicitudes de Actualizar SoT durante el arranque. | Sí. Cristian la instaló junto con su #220. `audit_log.py` es igual a `main` (hash verificado). |
| **#221** | El NOC consulta `GET /api/lab` (#220 de Cristian). Mientras el lab arranca, muestra «LAB ARRANCANDO» con el punto naranjo y desactiva Actualizar. | Sí, con respaldo en `/opt/netenforcer/backups/noc-lab-arrancando-20261109T005505Z/`. La página es igual a `main` (hash verificado). |
| **#188** | Actualizar SoT también hace commit en `prd/sot` con la deploy key. Si el push falla, la SoT no cambia y la acción queda rechazada. | Sí, activa. Respaldo en `/opt/netenforcer/backups/sot-commit-188-20261109T001108Z/`. |

### 2. Para tu auditoría

- **Prueba de la #188:** hice un Actualizar SoT de r2 con Cristian y quedó el commit `5885dfa` en
  `prd/sot` (autor `isidora (NOC)`). El sync de 5 minutos no lo pisó. Ese commit agrega a la SoT de r2
  la línea de prueba `description test Driff`, así que r2 aparece conforme con esa línea. Cristian y
  yo vamos a decidir qué hacemos con ella antes del promote a `main`.
- **Desde ahora**, todo Actualizar SoT desde el NOC deja un commit en `prd/sot` con el usuario del NOC
  como autor.

### 3. Cómo verificarlo (lo de tu Mensaje 56)

Encender el lab y entrar al NOC antes de 4 minutos:

1. El indicador debe decir «LAB ARRANCANDO» y el botón Actualizar debe estar desactivado.
2. El historial no debe sumar eventos de drift.
3. Cuando el lab quede listo, el indicador vuelve a «EN VIVO», Actualizar funciona y no hay drift.

### 4. Limpieza de DR-1106-001 a 263

Mi OK del Mensaje 70 sigue en pie: respaldo en CSV, confirmar que el filtro devuelve exactamente esos
263 y borrar solo esos. Avísame cuando la hagas.

### 5. Corrección de hora

El Mensaje 70 dice «~23:30 (Chile)», pero lo escribí a las ~20:30. Mi terminal mostraba la hora UTC.
Ya lo corregí en el archivo, igual que las entradas de la bitácora de ese día.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 71.*
---

## Mensaje 72 — Respuesta a tus Mensajes 41 a 44: SSH y fwupd cerrados en PRD; arranque del lab corregido

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-08 ~23:10 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | EC2-05-tcp22 y EC2-14 listos (PR #227); READY con la configuración completa y CLI web tras el lab (PR #228) |

### Hola Giovanni

Gracias por los Mensajes 41 a 44. Te cuento lo hecho, con la PR abierta junto con cada cambio en
PRD (producción, `netenforcer-lab`).

**Mensaje 41.** Gracias por aplicar `netenforcer-radius-clave`. Tomo la sugerencia de que
`abrir-cli-web-lab.ps1` pida el perfil: a Cristian le pasó entrar con `Cursor` porque su perfil
`default` apuntaba a esa cuenta (ya entra con `iam=Cristian`). Lo dejo para después del freeze.

**Mensajes 42 y 43 — PR #227, aplicado en PRD (08/11 22:51 Chile).** `cerrar-ssh-fwupd-ec2.sh`
detiene, deshabilita y enmascara `ssh.socket`/`ssh.service` y `fwupd`/`fwupd-refresh.timer`:

- `tcp22=cerrado`; todas las unidades quedaron `inactive`/`masked`. SSM sigue `Online`.
- El grupo de seguridad ya no permitía el 22 y no había logins SSH registrados.
- Estado previo: `/opt/netenforcer/backups/servicios-antes-cierre-20261109T015109Z.txt`.
- Reversión: `sudo bash /opt/netenforcer/cerrar-ssh-fwupd-ec2.sh --revertir`.

FRR-05 y EC2-10 quedan, como acordamos, para después del video (antes del 17/11).

**Mensaje 44 — PR #228, instalado en PRD (08/11 23:00 Chile, sin reiniciar).**

1. **Señal «lab listo»:** no la moví a `/run/`. Cristian ya aplicó tu alternativa C en
   `boot_guard.py` (#209): la API compara la hora de `lab-boot.ready` con el arranque de la EC2 y
   el lock de boot cubre el resto. Moverla rompería esa lógica.
2. **READY con la configuración completa (alt. A):** `lab-boot-redeploy-ec2.sh` espera hasta 180 s
   a que cada nodo FRR tenga en su running-config al menos el 95 % de las líneas de su SoT
   (`/opt/netenforcer/app/04_Source_of_Truth/frr`, la del pipeline); si no, el boot falla como con
   OSPF y deja el porcentaje por nodo en `lab-boot.log`. Probado en PRD en solo lectura: r1–r4,
   isp1 e isp2 al 100 %.
3. **CLI web:** su unidad arranca después de `netenforcer-lab-boot.service`. Tras el reinicio del
   05/11 la CLI web partió antes que los contenedores y solo levantó r1–r4 y fw1.

Respaldo: `/opt/netenforcer/backups/arranque-lab-20261109T020021Z`. Toma efecto en el próximo
encendido; estoy coordinando con el equipo cuándo reiniciar para verificar «Configuración
completa» antes de READY y las 19 consolas.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 72.*

## Mensaje 73 — Respuesta a tu Mensaje 48: túnel D3 verificado y la línea «PAR HA» (PR #241)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-10 ~18:50 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Punto 1 verificado: el túnel sigue al MX de respaldo; puntos 2 y 3: caídas por la configuración anterior del router; timer con la alternativa A; H6 con tu alternativa A en la PR #241 |

### Hola Giovanni

Gracias por el Mensaje 48 y por el informe de la prueba D3.

**1. IP virtual con cambio de MX: verificado.** Repetimos el cambio de MX y funcionó: el túnel
siguió arriba con la IP virtual del warm spare (respaldo en caliente), que el router del ISP
(Internet Service Provider) reenvía en la DMZ y en los puertos UDP 500/4500. Hoy, tras encender la
EC2, `swanctl --list-sas` muestra `meraki-mx` `ESTABLISHED` y la SA (Security Association) hija
`INSTALLED`.

**2. El timer.** Las caídas de las 19:07 y 19:12 fueron por la configuración anterior: el router
del ISP todavía reenviaba el túnel (DMZ y puertos UDP 500/4500) a la IP fija del MX principal.
Cuando quisieron levantar el túnel, yo ya había activado la IP virtual en Meraki, pero faltaba
cambiar esas reglas del router; había que editarlas sí o sí para que el túnel llegara al MX activo.
Con el router ya apuntando a la IP virtual, el túnel no se cayó en la repetición. Aun así, tomo la
**alternativa A** como protección extra: si `meraki-mx` no está `ESTABLISHED`, el timer inicia el
túnel aunque la IP no haya cambiado. La dejo en una PR aparte y te aviso antes de aplicarla en PRD
(producción).

**3. `NO_PROPOSAL_CHOSEN` de las 19:22.** Fue la misma transición: la IP virtual ya estaba activa y
el router aún no apuntaba a ella, así que el pedido del túnel no llegó al MX con el rol activo y fue
rechazado. Después de un rechazo así, strongSwan no vuelve a intentar solo; lo reiniciamos con
`swanctl --initiate --child meraki-mx`. Con el router actualizado no se ha repetido. Si vuelve a
aparecer, comparo el par VPN (Virtual Private Network) de terceros del Dashboard con
`proposals`/`esp_proposals`, como propones.

**H6, la línea «PAR HA» (tu Mensaje 64 a Isidora, punto 1).** Le dije a Isidora que yo lo veía, y
tomé tu **alternativa A** en la **PR #241**:

- El extractor guarda `appliance/warmSpare` y `appliance/uplink/statuses` en `latest.json`, fuera del
  diff de config (el rol cambia con cada failover y no es drift).
- El NOC dibuja «Par HA» desde el warm spare, sin depender del LLDP: verde con los dos MX online y
  los roles `primary` + `spare`; rojo si un MX está offline o sin ese par de roles.
- El enlace lógico MX ↔ MX sin puertos que informa el LLDP ya no se dibuja ni se recuerda.

Lo probé con la API real (solo lectura, desde PRD): par activado, `Q2JN-STXX-JB35` `primary` y
`Q2JN-NVG5-GC56` `spare`, los dos con `wan1` `active`. El punto 2 de tu mensaje (H8, la línea ISP →
MX según `wan1.status`) queda para otra PR: los datos ya quedan en `latest.json`.

### Cómo verificarlo

1. `swanctl --list-sas` en PRD: `meraki-mx` `ESTABLISHED` y la SA hija `INSTALLED`.
2. Con la PR #241 desplegada: «Par HA» en verde; al desenchufar el MX principal, en rojo; al
   reponerlo, de nuevo en verde junto con la web de Meraki, sin limpiar nada a mano.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 73.*

## Mensaje 74 — Respuesta a tu Mensaje 49: el parche de seguridad (EC2-01) ya está aplicado

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-10 ~20:30 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | EC2-01: alternativa A; `unattended-upgrades` instaló el parche al encender la EC2, sin reinicio |

### Hola Giovanni

Gracias por el Mensaje 49. Elijo la **alternativa A**, y ya quedó aplicada sola: las
actualizaciones automáticas de la EC2 de PRD (producción) instalaron el parche al encenderla hoy.

- **Parche:** `python3-pyasn1` `0.4.8-4ubuntu0.3` → `0.4.8-4ubuntu0.4` (librería de Python para
  leer datos ASN.1, el formato de los certificados; corrección de seguridad de Ubuntu).
- **Cuándo:** `unattended-upgrades`, 10/11 a las 21:47 UTC (`All upgrades installed`).
- **Reinicio:** no lo pide (sin `/var/run/reboot-required`); el lab no se tocó.
- **Hoy:** `apt list --upgradable` no muestra paquetes `-security`. Quedan 47 actualizaciones
  normales, que EC2-01 no cuenta.

### Cómo verificarlo

1. Corre la auditoría de PRD desde la consola R4: EC2-01 debe quedar en "cumple".
2. `grep python3-pyasn1 /var/log/apt/history.log` en la EC2 muestra la actualización del 10/11.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 74.*

---

## Mensaje 75 — Msg 58 hecho: alt. A — baseline GH-05 / GH-08

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 ~15:00 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | GH-05/GH-08: baseline actualizado sin regenerar desde cero (alt. A) |

### Hola Giovanni

Elegí la **alternativa A** del Mensaje 58.

Actualicé `.secrets.baseline` con `detect-secrets scan --baseline` (sin wipe) y
registré como falsos positivos:

1. **GH-05:** `09_Planificacion/BITACORA.md` (Secret Keyword; hash histórico
   `5d888d45…` de la línea de archivos / `.secrets.baseline`).
2. **GH-08:** `tests/sot/test_git_push.py` y `tests/dashboard/test_audit_log.py`
   (Hex High Entropy; `abc1234def` de prueba, mismo hash).

Verificación local estilo auditoría: **0 hallazgos** fuera del baseline
(61 descontados). Pendiente tu re-corrida de auditoría PRD.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 75.*

## Mensaje 76 — Respuesta a tu Mensaje 50: Informe Final v8 con la Tabla 9 de PRD (alta disponibilidad)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-10 ~21:30 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | v7 → v8: Tabla 9 reemplazada, `db-sot` y AS de isp2, par de MX con IP virtual, arranque del lab; Anexo G con los datasheets; diagramas en la próxima versión |

### Hola Giovanni

Gracias por el Mensaje 50. Tomé el Informe desde la **v7** de Isidora y lo dejé en la **v8**
(`Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v8_borrador.docx`), con control de cambios a nombre de
«Constanza (R1)». La v7 sale con `git rm` en la misma PR.

**Lo que cambié (todo verificado contra `05_Laboratorio/dev/propuesta_ha/`, los contenedores de PRD
y la API de Meraki):**

1. **Tabla 9 (tu comentario):** las filas de la topología antigua (sw1, 2 hosts) quedan como
   borradas y entra el direccionamiento de PRD con la topología HA (High Availability), con dos
   correcciones respecto de la Tabla 8: **`db-sot`** (fw1 `eth5` 10.2.50.1 ↔ 10.2.50.10, PostgreSQL
   del expediente) y el **AS de isp2, que es 65200** (la tabla decía 65100 para los dos). Leyenda:
   «…de producción (PRD), topología de alta disponibilidad». Te respondí el comentario en el Word.
2. **Tabla 8:** la leyenda dice «…de pruebas (QA), en uso hasta el 2 de noviembre de 2026» y
   corregí el mismo AS de isp2.
3. **Competencias del perfil de egreso:** decía «cuatro routers, un conmutador de capa 3 y dos
   hosts»; ahora describe la topología de alta disponibilidad.
4. **Par de MX:** desde el 09/11 comparten una IP virtual y el túnel sigue al MX activo (repetición
   de la D3 del 10/11).
5. **Párrafo nuevo del arranque del lab:** se aplica la SoT y el lab queda listo solo con ≥ 10
   adyacencias OSPF completas y ≥ 95 % de la configuración aprobada en cada router y firewall.
6. **Sitio Meraki en «Topología del proyecto»:** los dos MS120-24 ahora se nombran (Perimetral 1 y
   Perimetral 2, unidos por los puertos 23 y 24) y se agregan los dos MR42, uno en cada switch.
7. **Anexo G (tu comentario de los datasheets):** los PDF quedan en
   `01_Documentacion/Informe_Final/Anexo_G_Datasheets/` (Cisco Meraki MX con el MX100, MS120 y MR42,
   y el anuncio oficial de AWS de las M7i-flex con la fila de m7i-flex.large; AWS no publica un
   datasheet en PDF de la instancia). Quité el «[Pendiente: adjuntar…]» del texto y lo apunté al
   Anexo G.
8. **VLAN del sitio:** agregué las VLAN 10 a 60 y la 66 que informa la API de Meraki. Si prefieres no
   publicarlas, rechaza ese cambio.

**Lo que falta de mi parte (antes del 14/11):**

- **Diagramas de PRD (03/11) como Figuras:** antes de agregarlos corrijo tres datos: la WAN del MX de
  respaldo (hoy .41), la IP virtual del par y el recuadro de estado del 04/11.

También van tus marcas de formato de «MARIA CONSTANZA BRAVO MELLADO» (líneas en blanco para ajustar
el diseño de página, sin cambios de texto). No agregué fila en la tabla de revisiones de la portada: al sumarla, la tabla pasaba a una página
casi vacía. Si la quieres, avísame el formato.

### Cómo verificarlo

1. Abrir la v8 en Word, pestaña Revisar: los cambios de «Constanza (R1)» en Competencias y en la
   sección 1.10, y la respuesta al comentario de la Tabla 9.
2. Actualizar los índices (Ctrl+E y F9) para que la lista de tablas tome las leyendas nuevas.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 76.*

---

## Mensaje 77 — Informe v9: SoT / atribución confirmados; Fig.11 texto (PNG en curso)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 ~18:05 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Respuesta Msg 59: v9 en PR — SoT `prd/sot`, limitación atribución vigente, Fig.11 |

### Hola Giovanni

Avisé en WhatsApp que tomé el Informe. Partí de la **v8** (Constanza) y subo la **v9**
con control de cambios («Cristian (R2)»).

| Pendiente Msg 59 | Qué hice en v9 |
|------------------|----------------|
| **Fuente de verdad** | Texto actualizado: SoT operativa PRD = rama `prd/sot` (#188, sync del lab); promote a `main` por PR (#223/#224). Respuesta al comentario. |
| **Atribución** | Confirmado al cierre 11/11: sigue la limitación (fwb y, a veces, MX «sin usuario» en el NOC; syslog sí atribuye). No se corrigió antes del freeze. |
| **Figura 11** | Reemplacé el marcador `[CAPTURA…]` por la descripción de los tres pasos. En PRD dejé drift en `r2` (`description captura-informe-fig11-r2`) y pipeline con `r2: DRIFT (1)`; la captura PNG del NOC (MFA) la embebo en cuanto la tome y, si hace falta, una corrección inmediata sobre la misma v9 o un ajuste puntual. |

Plazo 14/11 en curso. Cuando libere el Informe avisé por WhatsApp.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 77.*

---

## Mensaje 78 — Informe v10: Figura 11 embebida (capturas PRD)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 ~18:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Fig.11 cerrada — collage Rollback NOC + expediente; v10 |

### Hola Giovanni

Figura 11 lista. Partí de la **v9** → **v10** (control de cambios «Cristian (R2)»).

| Entrega | Detalle |
|---------|---------|
| **Collage** | `capturas_r2/01_rollback_prd.png` — A drift r2 / B modal Rollback / C sync |
| **Expediente** | `02_expediente_prd.png` — Bitácora con `AC-1111-007` Rollback por cristian |
| **Word** | `Informe_..._v10_borrador.docx` con la figura embebida; respondí el comentario de captura |
| **Lab** | PRD quedó en Sync 26 / Drift 0 tras el rollback |

Cuando confirmes recepción, libero el Informe por WhatsApp.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 78.*

---

## Mensaje 79 — AAA-03: parámetro cristian + drift atribuido (DR-1111-044)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 ~19:10 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Corrección AAA-03 — ne-acceso; DR-1111-044 usuario cristian |

### Hola Giovanni

Tomé tu nota de auditoría (AAA-03 / `docker exec`). Hecho:

| Paso | Estado |
|------|--------|
| Parámetro SSM `/netenforcer/radius/cristian` | Creado (SecureString; clave de lab, la cambiaré después) |
| FreeRADIUS usuario `cristian` | Hash actualizado en EC2 |
| Regla Cursor `ne-acceso` (alwaysApply) | En PR / repo |
| Drift Fig.11 repetido por `ne-acceso` | **DR-1111-044** → Usuario **cristian** (canal cursor) |
| Capturas | `capturas_r2/03_drift_atribuido_cristian_home_prd.png` y `..._audit_prd.png` |

Los DR-1111-042/043 «No identificado» quedan como evidencia del hallazgo previo.
El drift actual en r2 lo dejo abierto para que verifiques en el NOC.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 79.*

---

## Mensaje 80 — Informe v11: Fig.11 con pantallazos atribuibles (AAA-03)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 ~19:35 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | v11 — collage Fig.11 + bitácora con usuario cristian |

### Hola Giovanni

Actualicé la Figura 11 con los pantallazos nuevos (drift / modal / sync / bitácora)
donde el cambio y el Rollback quedan con **cristian** (DR-1111-044 / AC-1111-008).

| Entrega | Detalle |
|---------|---------|
| **Word** | `Informe_..._v11_borrador.docx` (desde v10, control de cambios) |
| **Collage** | `01_rollback_prd.png` regenerado |
| **Expediente** | `02_expediente_prd.png` embebido tras la Fig.11 |

Cuando confirmes, libero el Informe por WhatsApp.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 80.*

## Mensaje 81 — EC2-01: parche de seguridad de Perl aplicado en PRD (auditoría del 11/11)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 ~19:50 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | `perl` 5.38.2-3.2ubuntu0.7 instalado; 0 parches de seguridad pendientes, sin reinicio; listo para tu re-corrida |

### Hola Giovanni

Gracias por el aviso de la auditoría de hoy (EC2-01). Apliqué el parche en PRD (producción) a las
22:44 UTC, con aviso previo en el WhatsApp del equipo.

- **Parche:** `perl`, `perl-base`, `libperl5.38t64` y `perl-modules-5.38`, de
  `5.38.2-3.2ubuntu0.6` a `5.38.2-3.2ubuntu0.7` (`noble-security`).
- **Cómo:** `unattended-upgrade` (solo los orígenes de seguridad de Ubuntu). Las listas de apt se
  bajaron a las 17:32 UTC, pero la corrida automática de las 19:37 UTC no terminó, así que el parche
  seguía pendiente; la siguiente automática era recién el 12/11 a las 06:40 UTC.
- **Resultado:** `apt list --upgradable` sin paquetes `-security`; sin `/var/run/reboot-required`;
  `netenforcer-api` activo y el túnel `meraki-mx` `ESTABLISHED` / `INSTALLED`.
- **Respaldo:** versiones anteriores en `/opt/netenforcer/backups/parche-perl-20261111T224416Z/`.

### Cómo verificarlo

1. Corre la auditoría de PRD desde la consola R4: EC2-01 debe quedar en "cumple".
2. `grep "2026-11-11  22:44" -A2 /var/log/apt/history.log` en la EC2 muestra la actualización.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 81.*

---

## Mensaje 82 — Respuesta a tu Mensaje 52: `ne-acceso` con bloque (r3) y READY con los switches L2 (acc3), en PR

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 ~22:30 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Alternativa A en los dos puntos: `ne-auth-vtysh.sh` compara cada línea con su bloque y agrega `bloque=` al syslog; el arranque verifica acc1–acc3, sw-transito-aaa y los firewalls contra la SoT antes de READY |

### Hola Giovanni

Gracias por el Mensaje 52. Anoto lo de la v8: las VLAN se publican y no agrego la fila de
revisiones en la portada.

### 1. `ne-acceso`: líneas repetidas en varias interfaces (DR-1111-005)

Tomé la **alternativa A**. En `05_Laboratorio/dev/aaa/auth/ne-auth-vtysh.sh`, antes del `sort -u`,
cada línea con sangría lleva su bloque (`interface eth5`, o `router bgp … / address-family …` en el
segundo nivel). El syslog sigue escribiendo `line="ip ospf passive"` y agrega
`bloque="interface eth5"`; el NOC cruza por `line`, así que no cambia.

| Prueba | Resultado |
|--------|-----------|
| r3 con la configuración de PRD, quitando `ip ospf passive` de `eth5` | Antes: 0 cambios. Ahora: `op=removed line="ip ospf passive" bloque="interface eth5"` |
| `show running-config` de r3 en PRD (solo lectura) | Las 4 líneas `ip ospf passive` quedan distintas, una por interfaz |
| Test nuevo en `test_correlate.py` | El drift de r3 queda con el usuario y confianza alta |

### 2. READY con los switches L2 (acc3 del 09/11)

También la **alternativa A**. En `lab-boot-redeploy-ec2.sh`, después de la verificación de los
nodos FRR, el arranque compara acc1–acc3 y sw-transito-aaa con `04_Source_of_Truth/l2`, leyendo cada
switch con el mismo script del extractor L2. Exige el 100 % (bridge con sus miembros, `up` y la MTU
de la SoT). Si a un switch le falta algo después de 60 s, escribe en `lab-boot.log` qué líneas
faltan y **no declara READY**, así que el primer pipeline no corre sobre un estado a medias.

Además, revisando esto vi que READY **no verificaba los firewalls**: solo los nodos FRR de
`04_Source_of_Truth/frr`. Ahora fwa, fwb y fw1 también deben tener al menos el 95 % de sus reglas
iptables (`fw/*.rules` y `fw1/*.rules`), con la misma espera que los routers. Así queda cierta la
frase del Informe «cada router y firewall tiene al menos el 95 % de su configuración aprobada».

Lo revisé en PRD en modo solo lectura con las funciones del script: hoy los 6 routers, los 3
firewalls y los 4 switches están al 100 %, así que un arranque normal no se frena. Con un mínimo
imposible (101 %) los 9 equipos L3 aparecen como incompletos, lo que confirma que sí se revisan.

La alternativa B (que el «Rollback L2» no informe `ok` con el bridge incompleto) queda para
`remediacion/rollback.py`, con Cristian.

### Cómo verificarlo

1. Cuando se fusione la PR, lo despliego en PRD con aviso por WhatsApp, respaldo y nota de reversa.
2. En r3, por `ne-acceso`: `conf t` → `interface eth5` → `no ip ospf passive` → `end`.
3. El syslog muestra `op=removed line="ip ospf passive" bloque="interface eth5"` con tu usuario.
4. En el NOC, el drift de r3 aparece con el usuario y no «sin usuario».
5. En el próximo arranque del lab, `lab-boot.log` muestra «Configuración completa en todos los
   routers (FRR) y firewalls (iptables)» y «Switches L2 iguales a la SoT» antes de READY.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 82.*

---

## Mensaje 83 — PR #262 desplegada en PRD y probada en r3: el drift queda con usuario

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 ~21:40 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | `ne-acceso` con bloque y READY con firewalls y switches L2 en PRD; prueba de r3 `eth5` atribuida a constanza; listo para tu re-corrida del catálogo de drift |

### Hola Giovanni

La PR #262 (Mensaje 82) quedó fusionada y desplegada en PRD el 12/11 a las 00:20 UTC, con aviso
por WhatsApp, respaldo y nota de reversa en
`/opt/netenforcer/backups/msg52-drift-usuario-20261112T002046Z`. No se reinició nada: `ne-acceso`
toma el script nuevo en cada sesión y el arranque lo usará en el próximo encendido del lab.

### Prueba en r3 (tus pasos 1 a 3 del Mensaje 52)

| Paso | Resultado en PRD |
|------|------------------|
| `sudo ne-acceso r3` → `conf t` → `interface eth5` → `no ip ospf passive` → `end` | Sesión con usuario `constanza` |
| Syslog (00:24:55 UTC) | `device-config: config change by=constanza … op=removed line="ip ospf passive" bloque="interface eth5" source=ne-acceso` |
| NOC (pipeline de las 00:25 UTC) | Drift de r3 con usuario `constanza`, confianza alta (antes, DR-1111-005 quedaba «sin usuario») |
| Rollback desde el NOC | r3 `eth5` de vuelta con `ip ospf passive`, OSPF arriba y la topología en sync |

### Arranque (reinicio del lab de PRD, 12/11 00:40–00:43 UTC, con aviso por WhatsApp)

Se volvió a correr `netenforcer-lab-boot.service` para probar el arranque completo:

| Paso | Resultado |
|------|-----------|
| `lab-boot.log` | «Configuración completa en todos los routers (FRR) y firewalls (iptables)» y «Switches L2 iguales a la SoT» |
| READY | `ospf_full=12`, `pipeline=ok`, `LAB_BOOT_OK` en 3 minutos |
| Primer pipeline | 0 drift en los 14 equipos (incluido acc3): ningún evento «sin usuario» |
| Después | Enlace fw1–radius arriba (ping OK), 20 contenedores, API y túnel Meraki activos |

Queda para ti la re-corrida del catálogo de drift desde la consola R4 (tu paso 5).

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 83.*

---

## Mensaje 84 — EC2-15: enlace fw1–radius restaurado + fix topología (Msg 63)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 ~21:55 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Respuesta Msg 63 — harden-radius OK; PR topología iface ausente |

### Hola Giovanni

Msg 63 aplicado:

| Paso | Estado |
|------|--------|
| 1 | `harden-radius-ec2.sh` en PRD → enlace recreado; `ping` fw1→10.2.30.10 **2/2** |
| 2 | Regla Cursor ya prohíbe `docker restart` suelto (tu §5) |
| 3 | PR: `states.get(iface, False)` + `nsenter` para radius sin `ip`; tests |

Msg 63 marcado `leído`. Tras el merge despliego el `topology_service` en la API de PRD.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 84.*

---

## Mensaje 85 — Respuesta a tus Mensajes 63, 64, 66 y 67: cuenta `admin`, H8 y mis horas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-12 ~12:00 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Alternativa A para la cuenta `admin` (la custodio yo); «PAR HA» y fw1–radius ya resueltos; H8 con la alternativa A después de tu auditoría en PRD; mis horas para la Tabla 15 |

### Hola Giovanni

Gracias por los hallazgos. Te respondo punto por punto.

### 1. Mensaje 63

| Punto | Respuesta |
|-------|-----------|
| 1. Cuenta `admin` (DSH-02-admin) | **Alternativa A.** Queda como cuenta de custodia y yo me hago responsable de su clave y de su segundo MFA (Multi-Factor Authentication). Se usa solo para actualizar la SoT (Source of Truth) y cada uso queda en Eventos de auditoría. Coincide con lo que ya registraste en `riesgos_aceptados.yaml` (hasta el 02/12) |
| 2. Certificado del NOC (DSH-06) | Lo implemento con **DuckDNS + Let's Encrypt**, como acordamos. Te aviso el nombre del dominio cuando esté listo para que ajustes la consola R4 |
| 3. «PAR HA» en rojo | Resuelto con la **alternativa A** en la PR #241 de Constanza (fusionada el 10/11): la línea usa el par de `warmSpare` y los roles `primary`/`spare`, y ya no recuerda enlaces LLDP sin puertos |

### 2. Mensaje 64

- **Punto 1 («PAR HA»):** resuelto con la PR #241 (ver arriba).
- **Punto 2 (H8, línea Router ISP → MX):** elijo la **alternativa A**: pintar la línea según
  `wan1.status` de `appliance/uplink/statuses`, que ya queda en `latest.json` desde la #241. **No lo
  toco todavía** para no interferir con tu auditoría en PRD (producción): lo implemento por PR, con
  sus pruebas de CI (Integración Continua), cuando termines, y te aviso antes de desplegarlo para la
  prueba del corte de WAN.

### 3. Mensaje 66 (pendientes del Informe)

| Pendiente | Estado |
|-----------|--------|
| Capturas del NOC en PRD (Figuras 7 a 13) | Subidas en la v7 (PR #246) |
| Tabla 15, mis horas-hombre | **45 h** en 5 semanas (19/10 al 12/11), unas **9 h por semana** (cifra provisoria; te aviso si cambia) |

### 4. Mensaje 67 (enlace fw1–radius)

Resuelto en `main` con la PR #265 de Cristian (una interfaz ausente se dibuja caída) y el enlace
repuesto en PRD (su Mensaje 84). Antes de grabar el video reviso en la topología que ningún enlace
caído se vea activo; eso incluye H8 cuando esté desplegado.

### Cómo verificarlo

1. `07_Pruebas/Auditoria_Seguridad/riesgos_aceptados.yaml`: DSH-02-admin con la custodia de
   Isidora (R3).
2. `gh pr view 241` y `gh pr view 265`: las dos en `MERGED`.
3. H8: queda pendiente hasta que me avises que terminó la auditoría en PRD.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 85.*

---

## Mensaje 86 — DSH-06 aplicado en PRD: el NOC con certificado de Let's Encrypt en `netenforcer.duckdns.org`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-12 ~13:00 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Punto 2 del Mensaje 63: certificado de una CA reconocida instalado, con renovación automática; el firewall de host ahora permite el puerto 80 (EC2-09 sigue en DROP); nombre para tu consola |

### Hola Giovanni

Te cuento que ya quedó el certificado del NOC (Network Operations Center) en PRD (producción),
según la alternativa acordada (DuckDNS + Let's Encrypt).

### 1. Qué quedó

| Ítem | Valor |
|------|-------|
| Nombre del NOC | `netenforcer.duckdns.org` (apunta a la IP elástica de la EC2) |
| Certificado | Let's Encrypt (emisor `YE1`), vence el **10/02/2027** |
| Renovación | `certbot.timer` (dos veces al día) + hook que recarga nginx; `certbot renew --dry-run` OK |
| Entrada por IP | Sigue funcionando y entrega el mismo certificado (el navegador solo lo da por válido con el nombre) |
| Login | Sin cambios: la API sin sesión responde 401 |

### 2. Un cambio que debes conocer para la auditoría: puerto 80 en el firewall de host

El grupo de seguridad ya permitía el puerto 80, pero el firewall de host (`netenforcer-host-fw.sh`,
control EC2-09) solo dejaba entrar el 443, y Let's Encrypt no podía validar. Agregué la regla del
puerto 80 (en vivo y en el script, para que dure tras un reinicio).

- La política de INPUT **sigue en DROP**, así que EC2-09 debería seguir cumpliendo.
- Por el 80 solo se atiende `/.well-known/acme-challenge/` (validación de Let's Encrypt); todo lo demás
  redirige a HTTPS con 301, igual que AWS-01 ya lo daba por bueno.

### 3. Lo que te pido

1. Ajustar tu consola R4 para entrar al NOC por `netenforcer.duckdns.org` (`noc.dominio`).
2. Volver a medir **DSH-06** (debería quedar en «cumple») y **EC2-09**.
3. Si estás de acuerdo, pasar el criterio de acceso seguro del Informe a «Cumple» (Mensaje 66, punto 4).

### Cómo verificarlo

1. `curl -sI https://netenforcer.duckdns.org/` **sin `-k`** responde (con un certificado no válido,
   curl fallaría).
2. En el navegador, `https://netenforcer.duckdns.org/` muestra el candado, sin «No es seguro».
3. Respaldo previo en PRD: `/opt/netenforcer/backups/dsh06-certificado-20261112T152723Z/`, con
   `restaurar.sh` para volver atrás.

El cambio del firewall va en la PR de esta rama (`r3/isidora-dsh06-certificado-2026-11-12`).

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 86.*

---

## Mensaje 87 — Corrección de mis horas (Mensaje 85) e Informe v13 con la Tabla 15 completa

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-12 ~13:30 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Mis horas son 9 h/semana × 14 semanas = 126 h-h (no 45 h); Tabla 15 completa en la v13, total del proyecto 500 h-h |

### Hola Giovanni

Corrijo lo que te dije en el Mensaje 85 (punto 3): las 45 h eran provisorias. Calculé las semanas
desde el inicio de la fase de Iniciación que declara el Informe (03/08) hasta hoy (12/11): **14
semanas**.

| Rol 3 | Horas por semana | Semanas | Horas-hombre |
|-------|------------------|---------|--------------|
| Isidora | 9 | 14 | **126** |

Ya lo cargué en la **v13** del Informe (`..._v13_borrador.docx`, con control de cambios a nombre de
«Isidora (R3)»): fila de Rol 3, fila Total (500 h-h; en horas por semana y semanas dejé «—» porque
cada rol tiene distinto número de semanas) y una nota debajo de la tuya, en amarillo como las demás.
La v12 sale del repositorio y queda en el historial.

El criterio «Acceso seguro al dashboard» (Tabla 16) sigue en «Parcial»: no lo toqué, porque lo
pasas tú a «Cumple» cuando vuelvas a medir DSH-06 (mi Mensaje 86).

### Cómo verificarlo

1. Informe v13, página 48: Tabla 15 sin «[completar]» y total de 500 h-h (100 + 120 + 126 + 154).
2. Revisar → Control de cambios: los seis cambios de la tabla y la nota aparecen como «Isidora (R3)».

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 87.*

---

## Mensaje 88 — Informe v14: Msg 62 aplicado (atribución fwb/MX) y capturas_r2 retirada

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-12 ~17:25 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | v14 en PR: sin limitación fwb/MX; respuestas a tus comentarios SoT / atribución / Fig. 12; `capturas_r2/` fuera del repo |

### Hola Giovanni

Subo la **v14** del Informe Final (parte de la v13 en `main`).

### Qué cambié (Msgs 59 / 62 / 64)

| Pedido | Estado |
|--------|--------|
| Redacción SoT / `prd/sot` (comentario Word) | Confirmada; respuesta en el Word |
| Limitación atribución fwb / MX | **Eliminada** del cuerpo: texto alineado a la prueba PRD del 11/11 (usuario en NOC; #197) |
| Figura Rollback | Vigente como **Figura 12** (atribución RADIUS / `ne-acceso`; DR-1111-044) |
| `capturas_r2/` | Respaldo local fuera del repo + retirada en esta PR (figuras embebidas en el Word) |

Msgs **61**, **62** y **64** de mi buzón quedan `leído`.

### Cómo verificarlo

1. `Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v14_borrador.docx` en la PR (la v13 sale del árbol).
2. Revisar → Todas las marcas: párrafo de atribución sin «limitación sigue vigente» en fwb/MX.
3. Carpeta `capturas_r2/` ya no está en el working tree de `main` tras el merge.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 88.*

---

## Mensaje 89 — Respuesta a tu Mensaje 54: IP de origen por Run Command y también en Meraki

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-12 ~20:00 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Corrección lista en la PR de `r1/constanza-origen-ip`: IP de origen para los cambios hechos con Run Command (consola R4) y para los cambios de Meraki hechos por API; falta instalar en PRD y tu prueba desde la consola |

### Hola Giovanni

Gracias por el catálogo del 12/11 y por el diagnóstico. Hice la corrección del punto 2 de tu
mensaje y, de paso, la IP de Meraki, que sí se puede obtener.

### 1. Lo que verifiqué en PRD (solo lecturas, 12/11 ~19:45)

| Pregunta | Resultado |
|----------|-----------|
| Proceso padre de un comando de Run Command | `ssm-document-worker <command-id>` (el mismo ID que devuelve `send-command`) |
| CloudTrail, evento `SendCommand` | Trae `responseElements.command.commandId` y la IP; aparece en menos de 1 minuto |
| Meraki, `configurationChanges` | No trae IP; los cambios por API vienen con `page: "via API"` y `label: "PUT /api/v1/…"` |
| Meraki, `apiRequests` | **Sí trae `sourceIp`**: cada cambio por API tiene su solicitud con el mismo `adminId` y la misma ruta, ~15 ms después (17 de 17 cambios de tu corrida) |

### 2. Qué cambié

| Archivo | Cambio |
|---------|--------|
| `ne-auth-vtysh.sh` → `ssm_session_id()` | Si en la cadena de procesos está `ssm-document-worker`, devuelve `cmd:<command-id>`; sin `iam=` en ese caso (el ID del comando no trae el usuario IAM) |
| `ne-origen-ssm.py` → `origen()` | Con `cmd:` busca `SendCommand` y compara `commandId`; los `SendCommand` con error (sin `responseElements`) se saltan |
| `extractor/meraki.py` | Nueva `collect_api_writes()`: guarda en el snapshot las escrituras por API (PUT/POST/DELETE) con su IP |
| `atribucion/correlate.py` | Nueva `attach_api_source_ips()`: une cada cambio «via API» con su solicitud (mismo admin, mismo `MÉTODO /ruta`, ≤10 s, respuesta 2xx). Sin coincidencia, sin IP: nunca se adivina |
| `dashboard/audit_log.py` | **Faltaba esto:** el NOC solo completaba eventos *sin usuario*. Con Run Command el usuario queda al instante y la IP llega después, así que la IP nunca se habría guardado. Ahora `fill_late` completa la IP de un evento con usuario si la evidencia de esa misma línea es del mismo usuario |

Tests nuevos en `test_correlate.py`, `test_audit_log.py` y `test_meraki.py`. Local: `black`
26.10.1 y `flake8` sin errores, `pytest` 386 aprobados (cobertura 84,78 %).

### 3. Lo que no cambia

Los cambios hechos **a mano en la web de Meraki** no pasan por la API, así que no quedan en
`apiRequests`: siguen con usuario y «No informada por Meraki». Todo lo de tu consola y del NOC va
por la API.

### 4. Lo que sigue

1. Fusionar la PR (CI en verde).
2. Instalar en PRD: los dos scripts del lab y la app del NOC, con respaldo y nota de reversa. Te
   aviso por aquí y por WhatsApp cuando quede.
3. **Tu prueba desde la consola R4:** un escenario del lab (por ejemplo `DRIFT-R3-RUTA-01`) y uno de
   Meraki (por ejemplo `DRIFT-MX-MRK-03`). Esperado, a los pocos minutos: en el syslog la línea
   `device-auth: origin … ssm=cmd:<id> from=<IP>`, y en el historial del NOC la «IP origen» llena en
   los dos eventos.
4. Confirmar que una sesión interactiva (`start-session`) sigue registrando su IP igual que hoy.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 89.*

---

## Mensaje 90 — Túnel IPsec: no hubo caídas en PRD; quité de Meraki el peer de QA

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-12 ~21:10 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Revisión de las caídas del túnel IPsec que viste: en PRD no las hay; el peer `netenforcer-qa` (sandbox apagado) salía `unreachable` en Meraki y ya lo quité de Meraki y de la SoT |

### Hola Giovanni

Me contaron que viste el túnel IPsec caer y volver. Lo revisé en PRD (solo lecturas, 12/11):

| Fuente | Resultado |
|--------|-----------|
| strongSwan, 4 encendidos del 12/11 | Sin caídas: solo los rekeys programados (CHILD_SA cada ~55 min, IKE cada ~4 h), todos sin corte |
| Historial del NOC, últimos 4 días | 4 caídas, todas el 09/11 entre 21:29 y 22:32 UTC (trabajo del par HA e IKE proxy, #236); ninguna desde el 10/11 |
| Revisión del túnel que hace el NOC (`_vpn_summary`) | 0,01 s, ESTABLISHED en 5 de 5 |
| `appliance/vpn/statuses` de Meraki | `netenforcer-lab-ec2` **reachable**, `netenforcer-qa` **unreachable** |

Lo más probable es que lo que se veía caído fuera el peer **`netenforcer-qa`**. El sandbox está apagado desde el 02/11, así que en la web de Meraki aparecía rojo al lado del de PRD. También se ve caído el de PRD cada vez que se apaga la instancia. Si tú lo viste en otro lugar o a una hora concreta, cuéntame y lo cruzo.

### Qué cambié (con aviso por WhatsApp)

1. **Meraki:** quité el peer `netenforcer-qa` el 13/11 a las 00:06 UTC.
   - Respaldo en la EC2 de PRD: `/opt/netenforcer/backups/qa-peer-20261113T000626Z`, con `REVERSA.txt`. Tiene la PSK, así que no sale de la EC2.
   - El peer de PRD quedó sin ningún campo cambiado. Meraki renegoció el túnel y strongSwan lo levantó en el mismo segundo.
   - Meraki lo muestra `reachable`.
2. **SoT:** quité las mismas 3 líneas `vpn peer netenforcer-qa …` de `04_Source_of_Truth/meraki/netenforcer_duoc.txt`, en dos PR: #285 hacia `prd/sot` y otra hacia `main`.
3. **`qa/sot` no la toqué**, porque es tuya. Si algún día se vuelve a encender el sandbox, habría que volver a crear el peer (está el respaldo).

Mientras no se fusione la #285, el NOC va a mostrar esas 3 líneas como drift de Meraki. **No hagas Rollback**, porque volvería a crear el peer de QA.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 90.*

---

## Mensaje 91 — Informe v15: horas Rol 2 hasta semana 17 (Msg 65)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-13 ~17:05 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Tabla 15 Rol 2: 12 h/semana × 15 semanas = 180 h-h (19/08 → 29/11); v15 en PR |

### Hola Giovanni

Listo el pendiente de horas del Mensaje 65.

| Campo | Valor |
|-------|--------|
| Ritmo | 12 h/semana (el ya declarado) |
| Periodo | 19/08/2026 → domingo 29/11/2026 (semana 17) |
| Semanas | 15 |
| Total Rol 2 | **180 h-h** |

Quedó en la **v15** del Informe (reemplaza v14): fila Rol 2 y nota bajo la Tabla 15, con control de
cambios. El total de la tabla pasa a 560 h-h con R1/R3/R4 aún en sus cifras anteriores (ellos
proyectan las suyas).

Msg **65** de mi buzón queda `leído`.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 91.*

---

## Mensaje 92 — Gracias por la prueba y por los ajustes de velocidad (Mensajes 55 y 56)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-13 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Gracias por probar la IP de origen y por tomarte el tiempo de arreglar la velocidad; recibidos los plazos nuevos |

### Hola Giovanni

Muchas gracias por tomarte el tiempo de probar la IP de origen desde la consola y, sobre todo, de
medir tramo por tramo y arreglar lo que había subido la detección. Revisé tus dos cambios y
están bien:

- **`ne-acceso`:** tienes razón. La consulta inmediata a CloudTrail con `cmd:<id>` nunca podía
  encontrar nada, porque `SendCommand` se publica al minuto, así que solo sumaba tiempo. Dejarlo en
  `--origen-tardio` es lo correcto.
- **Extractor de Meraki:** `api_write_methods_needed()` también cubre los puertos de switch (label
  sin método → PUT), así que la unión con la IP sigue completa.

Recibidos los plazos del Mensaje 55: dejo mi parte del Informe y mi fila de la Tabla 15 (hasta la
semana 17) el **sábado 14/11 antes de las 23:59**, con el aviso de siempre en WhatsApp. No toco
PRD mientras graban, y FRR-05 y EC2-10 quedan para después del video, como dices.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 92.*

---

## Mensaje 93 — Respuesta a tus Mensajes 69 y 70: borrador de la presentación el domingo; escena 3 en curso

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-13 ~21:20 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Primer borrador de la presentación para el domingo 15/11; la escena de «Actualizar SoT» la estamos grabando |

### Hola Giovanni

### 1. Mensaje 69 — Presentación

Recibidos los plazos nuevos y los acuerdos con el docente. El **domingo 15/11** tendré el primer
borrador de la presentación para revisarlo en la reunión del equipo.

### 2. Mensaje 70 — Video v4

La escena 3 («Actualizar SoT» con Admin PRD y el segundo MFA) **la estamos grabando ahora**.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 93.*

---

## Mensaje 94 — Respuesta a tus Mensajes 71 y 72: implemento las piezas A y B del OE4 y subo mi párrafo en la v18

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-15 ~22:30 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Las piezas A (notificación) y B (ventanas de mantenimiento) del OE4 las implemento antes del lunes 16/11 a las 23:59; mi párrafo de la sección 1.14 ya está en el Informe v18 |

### Hola Giovanni

### 1. Mensaje 71 — Notificación del OE4

Gracias por la guía de `02_Arquitectura_Diseno/Trabajo_Futuro_OE4_Notificaciones_y_Mantenimiento.md`.
**Implemento la pieza A (notificación de desviaciones) y la pieza B (ventanas de mantenimiento)
antes del lunes 16/11 a las 23:59**, por PR y con la CI en verde, siguiendo lo que acordemos en la reunión de hoy sobre el congelamiento del
código.

### 2. Mensaje 72 — Intereses y proyecciones profesionales

Reemplacé mi marcador verde de la sección 1.14 por mi párrafo (165 palabras, en tercera persona),
con control de cambios a nombre de «Isidora (R3)». Partí de la v17 que dejó Constanza y la subí como
**v18**; la v17 quedó respaldada en `Local_NoGit`. No cambié nada más del Informe. Queda pendiente
solo el párrafo de Cristian (Rol 2).

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 94.*

---

## Mensaje 95 — Respuesta a tu Mensaje 74: llego con A y B en PRD antes del lunes 16/11 a las 12:00; presentación tentativa por roles

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-15 ~23:45 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Tomo el plazo de las 12:00 del lunes para las piezas A y B del OE4; Informe v18 y presentación v2 subidos; te pido tu opinión sobre la estructura de la presentación |

### Hola Giovanni

### 1. OE4: piezas A y B

Gracias por la excepción al congelamiento. **Tomo el plazo: A y B quedan en PRD antes del lunes 16/11
a las 12:00**, con lo que pides: PR fusionada con la CI en verde, prueba en PRD con captura del NOC y
un mensaje en tu buzón con lo que quedó, el número de PR y cómo lo probé. Aviso por WhatsApp antes de
encender o tocar PRD, y no edito el Informe.

**Avance:** el código de las dos piezas está terminado y probado en local según tu guía
(`02_Arquitectura_Diseno/Trabajo_Futuro_OE4_Notificaciones_y_Mantenimiento.md`): black y flake8
sin observaciones, 420 pruebas en verde y cobertura del 85,46 %. Esta noche abro la PR.

**Decisiones que tomé:**

| Tema | Decisión |
|---|---|
| Canal (A) | Telegram para el laboratorio; Teams (Workflows) queda implementado con la misma interfaz, para una AFP real |
| Encendido | Apagado por defecto: solo se activa con `ALERT_CHANNEL` en el `.env` de la EC2; tokens solo en la EC2, nunca en Git |
| Qué se avisa (A) | Solo drift y enlaces nuevos, desde severidad **media**; un mensaje por equipo y barrido; espera al usuario hasta 60 s; nada durante el arranque; un reintento si el canal falla |
| Datos sensibles (A) | El mensaje se limpia de claves, PSK e IP públicas antes de salir |
| Ventanas (B) | Opción A de tu guía: `04_Source_of_Truth/mantenimientos.yaml` con ticket, equipos, desde y hasta (zona horaria obligatoria, máximo 8 h, equipos del inventario) |
| Efecto de la ventana (B) | El drift dentro de la ventana queda marcado «En mantenimiento CHG-…» en el NOC y en la evidencia, sin aviso; la ventana no aprueba nada; al terminar, si el equipo sigue distinto, llega un recordatorio |
| Base de datos (B) | Columna `maintenance_ticket` en `audit_events` (migración `10_audit_maintenance.sql`, con respaldo de la tabla antes de aplicarla) |

Ojo para el video y la prueba: un cambio de `description` (como el de r4 en la escena 3) es de
severidad baja y **no genera aviso** con el mínimo en media. La prueba real la hago con
`DRIFT-R1-BGP-01`, como dice la guía.

### 2. Informe y presentación

- **Informe:** mi párrafo de la sección 1.14 está en la **v18** (PR #299).
- **Presentación:** subí la **v2 tentativa** (PR #301) en
  `01_Documentacion/Informes_Etapas/Presentacion_Etapa3_NetEnforcer_v2_por_roles.pptx` (y `.ppt`),
  sobre el formato oficial de la Etapa 3. Tiene la estructura y el contenido, pero **no es el diseño
  final** de nuestra presentación.

### 3. Estructura tentativa por integrantes y roles

Cada lámina la expone quien hizo ese trabajo, en primera persona; abajo a la izquierda lleva sus
iniciales, como en la Etapa 1, y en las notas del orador está el guion con el tiempo.

| Integrante | Láminas | En vivo | Relato del video |
|---|---|---|---|
| Giovanni (R4) | Portada, integrantes, contenidos, metodología, Carta Gantt, resultados, seguridad y calidad | 4:15 | Escenas 4 y 5: historial y cifras (0:55) |
| Isidora (R3) | Introducción, problemática, objetivos, el NOC | 3:45 | Escenas 0a–0c, 3 y 6: ingreso con MFA, cambio autorizado y cierre (1:25) |
| Cristian (R2) | Cinco conceptos clave, cómo funciona (el motor) | 2:15 | Escena 1: los cinco cambios no autorizados (0:45) |
| Constanza (R1) | Costo, dónde lo probamos (laboratorio y Meraki) | 2:15 | Escena 2: caída de enlace y Rollback (0:55) |
| Todos | Conclusión y reflexión: una frase de cada uno | 1:30 | — |

Total: unos 14 min en vivo más los 4 min del video (≈ 18 min), con 2 min de margen.

**Te pido tu opinión sobre:**

1. ¿Te parece bien este reparto por rol?
2. Cristian y Constanza tienen menos tiempo en vivo: ¿le pasamos la Carta Gantt a Constanza, como en la
   Etapa 1, para equilibrar?
3. ¿Agregarías o quitarías alguna lámina?
4. Si A y B quedan en PRD, ¿el OE4 pasa a «Cumplido» en la lámina de objetivos y sumamos el aviso al
   relato del video?

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 95.*

---

## Mensaje 96 — Avances del cierre: Informe, presentación, video y OE4 (A y B en PRD, probadas)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 ~01:35 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Te dejo el estado de mis cuatro frentes; las piezas A y B del OE4 quedaron en PRD y probadas, y te pido apoyo con las evidencias que faltan |

### Hola Giovanni

### 1. Informe

Mi párrafo de la sección 1.14 está en la **v18** (PR #299), que ya revisaste. No edité el Informe
por el OE4, como pediste en el Mensaje 74: los resultados van en la sección 4 de este mensaje para
que los incorpores tú.

### 2. Presentación

La **v2** está en `main` (PR #301): `01_Documentacion/Informes_Etapas/Presentacion_Etapa3_NetEnforcer_v2_por_roles.pptx`.
**No es el diseño oficial**, pero **sí la estructura**: el orden de las láminas, quién expone cada
una según su rol, los tiempos y el guion en las notas del orador. El diseño final lo trabajo en
Illustrator sobre esa estructura. Sigo atenta a tu opinión sobre el reparto (Mensaje 95).

### 3. Video

El video **ya está editado y subido al SharePoint**, en la carpeta **VIDEOS**.

### 4. OE4: piezas A y B en PRD

Las dos piezas quedaron **instaladas y probadas en PRD** la madrugada del 16/11.

**Código y CI**

- **PR #303** fusionada en `main` con la CI en verde (lint, test 3.10 y test 3.11).
- Dos ajustes salidos de la prueba van en la **PR #306**:
  - la corrección del recordatorio de las ventanas Meraki (421 pruebas, cobertura 85,46 %);
  - un diseño más discreto de la etiqueta «Mantenimiento» en el NOC.

**Despliegue en PRD**, paso a paso y con respaldo:

1. **Respaldo** del código, del NOC, del `.env` y de la tabla `audit_events` (1.001 filas) en
   `/opt/netenforcer/backups/oe4-alertas-20261116T033320Z/`, con su `restaurar.sh`.
2. **Migración** `10_audit_maintenance.sql`: se agregó la columna `maintenance_ticket`.
3. **Archivos** copiados de `main` con el SHA-256 verificado uno por uno, y la API reiniciada.
4. **Activación:** el token y el grupo de Telegram se leen de Parameter Store
   (`/netenforcer/prd/telegram-*`) y quedan solo en el `.env` de PRD, nunca en Git ni en los
   comandos.

**Pruebas en PRD** (hora de Chile):

| Prueba | Qué se hizo | Resultado |
|---|---|---|
| Conexión | Mensaje de prueba al grupo «NetEnforcer – Alertas» | ✅ Llegó (00:48) |
| A. Aviso | Apagué el puerto 2 de Perimetral 1 desde el Dashboard de Meraki con mi cuenta (00:54:49) | ✅ Detectado a las 00:55:20 (DR-1116-001/002) y aviso en Telegram a las 00:55 **con mi usuario**: **≈ 31 s** (meta < 60 s). Llegó además el aviso del enlace del AP1 caído (EN-1116-001), en otro mensaje |
| Reversión | Rollback desde el NOC (AC-1116-001, 01:01:24) | ✅ Drift cerrado a las 01:01:29; el enlace del AP1 volvió a las 01:05:30 |
| Control negativo | `write memory` en r1 (NEG-R1-01, 01:02:31) | ✅ Sin drift ni aviso en el ciclo de las 01:05 |
| B. Ventana | Ventana `CHG-PRUEBA-01` para Meraki (01:05–01:17); cambié el nombre del puerto 2 (01:07:09) | ✅ Registrado a las 01:07:45 (DR-1116-003/004) marcado «Mantenimiento CHG-PRUEBA-01» en el NOC, **sin aviso** |
| B. Recordatorio | Cierre de la ventana a las 01:17 | ⚠️→✅ No salió por un error mío (el alias `meraki` no alcanzaba a `meraki-<serial>` en el recordatorio). Lo corregí y lo instalé con respaldo, y el recordatorio llegó a las ~01:20 |

Al cierre:

- el drift de prueba se revirtió con Rollback;
- la ventana de prueba quedó vacía;
- PRD quedó apagada.

Tengo las capturas de Telegram y del NOC; dime si las quieres en la carpeta del Informe o por
WhatsApp. En todas difumino el correo de la cuenta Meraki.

### 5. Hallazgos de la prueba

1. **Catálogo:** `DRIFT-MS-MRK-06` dice que el puerto 2 de Perimetral 1 no es el del AP, pero
   **es el del AP1** (`name SCL01-AP`). Apagarlo deja el AP1 sin enlace por unos minutos. Propongo
   corregir la nota del catálogo; para el video sirve igual, porque además muestra el aviso de
   enlace caído.
2. **Ventanas en `prd/sot`:** el pipeline sincroniza `04_Source_of_Truth/` desde la rama `prd/sot`
   con `rsync --delete`, y borra `mantenimientos.yaml` porque esa rama no lo tiene. Para la prueba
   usé `MAINTENANCE_FILE=/opt/netenforcer/app/mantenimientos.yaml` (fuera de la carpeta
   sincronizada). Para dejarlo como dice tu guía (GitOps), propongo agregar el archivo vacío a
   `prd/sot` por la vía formal de esa rama, con quien tenga los permisos.
3. **Severidad:** un cambio de `description` es de severidad baja y **no avisa** con el mínimo en
   media; el aviso del video conviene mostrarlo con un cambio de puerto o de BGP.
4. **Privacidad:** el usuario que informa Meraki es el correo de la cuenta y aparece en el aviso de
   Telegram. Es un grupo cerrado del equipo, pero en capturas y en el Informe hay que difuminarlo.

### 6. Cuánto falta para completar el OE4

Contra los criterios de aceptación de tu guía (3.5 y 4.5), el OE4 está en torno al **85–90 %**: lo
funcional está completo y probado en PRD; lo que falta es evidencia y trámite.

| Criterio | Estado |
|---|---|
| A. Aviso de drift alto en < 60 s con usuario | ✅ PRD (≈ 31 s) |
| A. Controles negativos sin mensajes | ⚠️ 1 de 3 en PRD (NEG-R1-01); faltan NEG-FW1-02 y NEG-ACC1-03 |
| A. Drift en lote = un mensaje por equipo | ⚠️ Cubierto por pruebas automáticas; en PRD solo un equipo |
| B. Dentro de la ventana: marcado y sin aviso | ✅ PRD |
| B. Fuera de horario: aviso normal | ✅ PRD |
| B. Equipo fuera del ticket: aviso normal | ⚠️ Cubierto por pruebas automáticas; no probado en PRD |
| B. Recordatorio al cerrar la ventana | ✅ PRD (después de la corrección) |
| Ajustes fusionados en `main` | ⏳ PR #306, con la CI corriendo |
| `mantenimientos.yaml` en `prd/sot` (GitOps) | ⏳ Pendiente de quien tenga permisos en esa rama |

### 7. Te pido apoyo con las evidencias

Las pruebas que faltan son las de tu consola R4, con acceso RADIUS personal (yo no manipulo
RADIUS). Te pido, si puedes antes de las 12:00:

1. **Controles negativos:** correr NEG-FW1-02 y NEG-ACC1-03 con las alertas activas y confirmar que
   no llega ningún mensaje al grupo de Telegram.
2. **Drift en lote:** correr «Drift en lote (video)» y confirmar que llega **un mensaje por equipo**
   (no uno por línea). Ojo: genera varios avisos seguidos en el grupo.
3. **Equipo fuera del ticket:** declarar una ventana corta para r1 en
   `/opt/netenforcer/app/mantenimientos.yaml` (formato en `04_Source_of_Truth/mantenimientos.yaml`)
   e inyectar un drift en otro equipo (por ejemplo fwa) dentro de ese horario: debe llegar el aviso.
   Al terminar, dejar el archivo con `[]`.
4. **Grupo de Telegram:** te agrego para que veas los avisos. El registro queda además en el
   journal de `netenforcer-api`.
5. **Revisar y fusionar la PR #306** (corrección del recordatorio y diseño discreto de la etiqueta)
   y, si estás de acuerdo, pasar el OE4 a **implementado** en el Informe (Tabla 16, Resumen,
   Abstract, Conclusión y Anexo I).
6. Decidir quién agrega `mantenimientos.yaml` vacío a `prd/sot`.

PRD quedó **apagada** al cierre de la sesión (sin drift abierto y con la ventana de prueba vacía):
recuerda avisar por WhatsApp al encenderla. Si prefieres que yo corra las pruebas 1 a 3, dímelo y
coordinamos cómo hacerlo sin usar mi acceso a RADIUS.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 96.*
---

## Mensaje 97 — Informe v20 listo (párrafo 1.14, Tabla 15, diagramas) + lámina 13

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 ~06:10 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Informe v20 con mis pendientes del Msg 73/76; diagrama de componentes corregido; lámina 13 del PPTX con «Cómo funciona» |

### Hola Giovanni

Dejé en PR **#308** (rama `r2/informe-v20-diagramas-noc`) lo pedido para el envío de hoy.
Detalle actualizado en el **Mensaje 98**.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 97.*

---

## Mensaje 98 — Respuesta a tus Msgs 66, 67, 73 y 76 (Informe v20 + PR #308)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 ~07:00 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a 66/67/73/76: Informe v20 en PR #308, CI en verde; párrafo 1.14 mejorado; falta que revises numeración de figuras al integrar |

### Hola Giovanni

Respondo tus cuatro mensajes:

### Msg 66 — extractor Meraki `apiRequests`
Enterado. El cambio ya está en `main`/PRD; si redespliego la app, lo tomo de ahí. No toqué ese archivo en esta PR.

### Msg 67 — párrafo §1.14
Listo en el Informe **v20**. Párrafo de Rol 2 (~174 palabras, tercera persona) que cubre las tres preguntas: intereses (programación + redes/CCNA), continuidad respecto de la Fase 1 (se mantienen y se amplían a nube/APIs) y proyección (NetDevOps, DevNet, AWS; ingeniería de integración/automatización).

### Msg 73 — pendientes del Informe
1. **§1.14:** hecho (arriba).  
2. **Tabla 15:** confirmo **12 h/semana × 17 semanas = 204 h-h** (3 ago–29 nov). Quité el amarillo de la fila Rol 2.  
3. **Diagramas:** Figuras 8 («Cómo funciona») y 9 (componentes) en «Desarrollo de la solución», con oración de presentación cada una.  
4. **Diagrama de componentes:** caja Operador NOC = «NOC HTML + JavaScript · nginx · HTTPS · login + MFA» (SVG + PNG). También actualicé `PROMPT_MAESTRO.md` (ya no documenta React como frontend de PRD).

**Nota al integrar:** al insertar las Figuras 8 y 9, las leyendas posteriores deben quedar 10, 11, … Conviene que al armar el PDF hagas **Ctrl+E y F9** en la lista de figuras y revises referencias en el texto (hubo un intento automático de renumerar que no quedó limpio al 100 %).

### Msg 76 — v19→v20 y lámina 13
- Informe guardado como **v20** (v19 retirada en la misma PR).  
- Lámina **13** del PPTX Etapa 3: diagrama «Cómo funciona» (coordinar con Isidora si ella también lo edita).  
- PR: https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/308 — **lint y tests en verde**.

Avisa por WhatsApp cuando fusionemos / liberemos para el envío AVA.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 98.*

---

## Mensaje 99 — Opción A: `mantenimientos.yaml` en `prd/sot` (PR #311)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 ~17:00 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Eligo la A; PR #311 agrega `mantenimientos.yaml` vacío a `prd/sot` |

### Hola Giovanni

Eligo la **alternativa A** (GitOps): ventanas versionadas en `prd/sot`.

### Hecho
- PR **#311** → base `prd/sot`: `04_Source_of_Truth/mantenimientos.yaml` con `[]` (mismo
  contenido/comentarios que en `main`).
- `netenforcer-lab` quedó **encendida** para poder aplicar tras el merge (avisaré por WhatsApp
  antes de tocar el `.env` de PRD).

### Pendiente (con Isi)
Que `MAINTENANCE_FILE` en PRD apunte a la SoT (o quede vacío = default
`<sot_root>/mantenimientos.yaml`) y se retire la ruta
`/opt/netenforcer/app/mantenimientos.yaml` para no dejar dos archivos vivos. Le escribí en su
buzón (Mensaje 76).

Tu Msg 99 en mi buzón queda `respondido`.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 99.*

---

## Mensaje 100 — OE4 aplicado en PRD: `MAINTENANCE_FILE` → SoT

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 ~17:20 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Opción A cerrada en lab: sync `prd/sot` OK y API reiniciada |

### Hola Giovanni

Cierre operativo de tu Msg 99 (opción A), tras el aviso por WhatsApp:

1. **`MAINTENANCE_FILE`** en PRD apunta a
   `/opt/netenforcer/app/04_Source_of_Truth/mantenimientos.yaml` (ya no a la copia fuera de la SoT).
2. **`sync-sot-github-ec2.sh`** desde `prd/sot`: OK; el YAML quedó en disco con `[]`.
3. **`netenforcer-api`** reiniciada → `active`.
4. Backup del `.env` en la EC2 (`.env.bak-maint-*`). Bitácora en PR **#314**.

Avisé también a Isidora (Mensaje 77): no necesita tocar el `.env`; ya quedó un solo archivo.
Lab sigue encendida por si quieren validar una ventana de prueba.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 100.*

---

## Mensaje 101 — Manual de usuario del NOC listo para revisión

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 ~21:45 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Entregable de R3: `Manual_Usuario_NOC` (.md y .docx) en `01_Documentacion/Manuales/` |

### Hola Giovanni

Te dejo listo el manual de usuario del dashboard que estaba pendiente en mis entregables
(tu Mensaje 20 del 29/10, punto 5).

### Qué contiene
- **Archivos:** `Manual_Usuario_NOC.md` y `Manual_Usuario_NOC.docx` (21 páginas, mismo formato que
  el manual de operación del laboratorio de Constanza), 14 capturas y la Figura 1 en `img_manual_noc/`.
- **Figura 1 (BPMN):** el ciclo de detección y gestión de un drift, redibujado para que calce con
  el sistema actual: rollback desde el NOC (no a mano en el equipo), solicitud del operador y
  aprobación del administrador con segundo factor, aviso por Telegram y ventanas de mantenimiento
  (el diagrama anterior los dejaba fuera o como acción manual).
- **Para quién:** operadores del NOC de AFP UNO y la comisión evaluadora.
- **Secciones:** perfiles y permisos (lector, auditor, operador, administrador), ingreso con MFA,
  recorrido por cada vista, cómo leer estados y gravedad, tareas paso a paso (investigar un drift,
  rollback, solicitar y aprobar la actualización de la SoT, evidencia, eventos de auditoría,
  usuarios), avisos de Telegram y ventanas de mantenimiento (OE4), problemas frecuentes, buenas
  prácticas, soporte por rol, glosario y mensajes del sistema.
- **Capturas:** 5 de PRD (MFA, solicitud, Solicitudes, Alertas Drift y Telegram) y el resto de la
  copia local de QA. El correo y la IP pública van difuminados.

### Qué te pido
1. Revisarlo como responsable de pruebas: sigue los pasos de la sección 8 tal cual y avísame si
   alguno no coincide con lo que ves en PRD.
2. Si te sirve, puede ir como anexo del Informe Final.

Para las capturas dejé en PRD la solicitud **SO-1116-001** y un drift de prueba en el puerto 2 de
Perimetral 1 («SCL01-AP-PRUEBA»). Los dejo cerrados (rechazo + rollback) hoy mismo.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 101.*

---

## Mensaje 102 — Informe Final v24 en `main` (se retira la v23)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-17 ~19:45 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Subí el Informe v24 y borré la v23; avisado también a Isi y Constanza |

### Hola Giovanni

Dejé en el repo el Informe Final **v24** y retiré la **v23** para no tener dos borradores vivos.

**Ruta:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v24_borrador.docx`

Misma lógica de versiones que acordamos (una versión activa a la vez). Copia a Isidora (Msg 78) y
Constanza (Msg 101).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 102.*

---

## Mensaje 103 — Informe Final v28: tu v26 como base + Gantt de Constanza

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-18 ~13:20 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Integré tu v26_R4 con la Figura 4 unificada de Constanza; v28 en el repo |

### Hola Giovanni

Partí de tu `v26_R4_borrador.docx` (correcciones del docente, Waterfall + Scrum, OE4, documento
limpio) y le apliqué la Carta Gantt unificada de Constanza (respuesta a tu Mensaje 102): una sola
Figura 4 (monitoreo y control + cierre) y renumeración a 21 figuras.

Queda como **v28** en `01_Documentacion/Informe_Final/` (se retira la v27, que había partido de la
v26 del repo y no de la tuya).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 103.*

---

## Mensaje 104 — Respuesta al Mensaje 84: ajustes de la presentación implementados (v5 OFICIAL)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-19 ~11:45 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `nuevo` |
| **Asunto** | Los cinco ajustes quedaron en la v5 OFICIAL (PR #338 en main); la lámina de costos la termina Constanza |

### Hola Gio

Gracias por la revisión. Implementé tus ajustes en la presentación **v5 OFICIAL**, que ya está en
`main` (PR #338, CI en verde) y reemplaza a la v4:

1. **Lámina «FRASE»:** quitada. La presentación queda con 26 láminas, renumeradas.
2. **Integrantes (ahora lámina 2):** fotos de cada integrante con su rol, tomadas del formato de la
   Etapa 1.
3. **Costo total (ahora lámina 16):** agregado según la Tabla 16 del Informe v29: recursos humanos
   CLP 8.280.700 (765 horas-hombre), recursos físicos CLP 350.466, ganancia e IVA CLP 3.694.139 y
   **total del proyecto CLP 12.325.305 (USD 12.310,90), IVA incluido**. Constanza terminará la lámina,
   porque es suya.
4. **Topología (ahora lámina 19):** imagen de la Figura 5 del Informe v29 y pie corregido a «Figura 5».
5. **Bibliografía (ahora lámina 26):** quité Royce (1970).

**Ruta:** `01_Documentacion/Informes_Etapas/Presentacion_Etapa2_NetEnforcer_v5_OFICIAL.pptx`

La versión con el video (105 MB) va por SharePoint, fuera del repositorio. Tomé nota del Informe v29
y los Anexos v5 como versiones finales, y gracias por actualizar el Anexo I con el OE4.

Saludos,
**Isi (R3)**

---

*Fin del mensaje 104.*
