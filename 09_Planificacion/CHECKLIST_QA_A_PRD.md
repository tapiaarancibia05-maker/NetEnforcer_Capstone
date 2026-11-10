# Checklist — paso QA (sandbox) → PRD (lab)

> Ventana calendario: **05–08/11** (congelamiento código **08/11**).  
> Video en PRD: **09–12/11**. Entrega Informe/presentación/video: **18/11**.  
> Defensa comisión: **03/12**.  
> Actualizado: **2026-11-02 ~16:05 (Chile)** — Cristian (R2): D4 capturas fuera de alcance.

**No es un clon ciego de la sandbox.** Se lleva a `netenforcer-lab` lo acordado
(topología HA, código de `main`, SoT/PRD, HTTPS, seguridad), sin copiar
running-config FRR de QA ni tocar la WAN de los MX.

| Ambiente | EC2 | Instance ID | SoT diff |
|----------|-----|-------------|----------|
| **QA** | `netenforcer-sandbox` | `i-030df5c146b501406` | rama `qa/sot` |
| **PRD** | `netenforcer-lab` | `i-074bb42f940068d89` | SoT de `main` (promote `qa/sot`→`main` por PR; dueño R2) |

**SG:** cada EC2 tiene el suyo (`security-netenforcer` = lab/PRD, dueña **Constanza**;
`security-netenforcer-qa` = sandbox/QA, Giovanni). **No hay SG compartido.** Túnel IPsec
y SG del lab: Constanza administra sin aviso previo a R4.

---

## 0. Condiciones de entrada (01/11 noche)

| # | Condición | Estado |
|---|-----------|--------|
| 0.1 | Motor remediación en `main` (L3/L7/VLAN + Msg 30 + L2) | ✅ #76/#90/#98/#99 |
| 0.2 | Catálogo drift QA 29/10 (detectados/restaurados) | ✅ resultados en `07_Pruebas/` |
| 0.3 | Código sync en sandbox (smoke L2 + consola R4 01/11) | ✅ (+ NOC #125 Isi) |
| 0.4 | Prueba Meraki **live** L3/L7/VLAN en QA (protocolo Msg 30) | ✅ A3 01/11; A4 VLAN NOC |
| 0.5 | Topología HA ya en PRD | ✅ B3 01/11 (isp/fwa/fwb/acc*+AAA+db-sot; sin sw1) |
| 0.6 | Lab encendido + `main` desplegado en PRD | ✅ C1 refresh 02/11 — tag `prd-deploy-ceb0bba` + API `IMPORT_OK` |
| 0.7 | T7 SG solo WAN MX | ❌ **no aplica** — riesgo aceptado (IP WAN dinámica Movistar hogar); Msg 33 Gio |
| 0.8 | GitHub Pro / protección `main` (GH-01) | ⏳ academic OK 01/11; Pack ~**04/11** (+72 h); no bloquea el paso infra |

**Veredicto 01/11:** motor + NOC listos para portar; **infra PRD aún no**. Paso = ventana
**05–08/11** (o antes si Constanza avanza HA). Pasar a PRD lo antes posible; luego QA
deja de usarse para pruebas.

---

## Fechas objetivo (hacia atrás desde 08/11 y video 09–12/11)

| Fase | Objetivo (Chile) | Notas |
|------|------------------|-------|
| **A** Preparación | **05/11** (o antes) | Checklist + WhatsApp A6; diagramas; sync QA |
| **B** Infra PRD | **05–06/11** | Dueña Constanza; aborto → restaurar B2 |
| **C** Código/SoT/NOC en lab | **06–07/11** | R2 + R3; tag de `main` en C1 |
| **D** Validación + video | **D1–D3:** 07–08/11 · **D6 video:** 09–12/11 | Dueño Gio; D3 con Isidora (DC) |
| Congelamiento | **08/11** | Solo hotfix + CI verde + OK Gio |
| Entrega | **18/11** | Informe + presentación + video |

---

## 1. Orden de trabajo (quién / qué)

### Fase A — Preparación (antes de tocar lab) — meta **05/11**

| # | Qué | Quién | Hecho cuando | Estado |
|---|-----|-------|--------------|--------|
| A1 | Lista de nodos HA a desplegar en PRD (`lab.clab.yml.ha2` o acuerdo) | **R1** + R2 | YAML acordado; backup del `lab.clab.yml` canónico | ✅ `propuesta_ha/lab.clab.yml` → lab (ha2); canónico en B2 |
| A2 | SoT PRD = promote `qa/sot`→`main` por PR (T8); R2 ejecuta antes del 08/11 | **R2** (+ acuerdo equipo) | PR SoT mergeada; admin NOC: MFA→revisar→bitácora→2.º MFA | ✅ **#130** 02/11 — SoT HA en `main`; lab pipeline **`any_drift=false`** (r1 IPs legacy + veth `fw1:eth2`↔`sw-transito:eth1` reparados ~00:25) |
| A3 | Meraki live QA (simular → Rollback → GET → bitácora) | **R2** | QA-MRK-01/03/04 OK | ✅ 01/11 |
| A4 | NOC: Rollback L2/L7/VLAN + roles auditor/operador | **R3** + R2 + R4 | Botón usable; VLAN R2 ✅; L2/L7 Gio consola 01/11; roles 24/24 Gio | 🟡 **parcial** — reabrir solo si falta evidencia en UI/capturas |
| A5 | Al pasar a PRD: QA sin uso y apagada; ajustes solo en PRD | **R1/R2** | Sandbox `stopped`; sin pruebas paralelas QA/PRD | ✅ **02/11** — sandbox `stopped`; R2: solo PRD; reglas Cursor + SoT `main` en lab |
| A6 | Aviso WhatsApp: «empezamos paso QA→PRD» | **R2** | Equipo enterado | ✅ **02/11 ~00:38** — Cristian envió aviso de corte (solo PRD; sandbox fuera; tareas R1/R3/R4) |

### Fase B — Infra PRD (dueña R1) — meta **05–06/11**

**Criterio de aborto:** si B falla, restaurar el respaldo de B2 y dejar PRD como estaba.

| # | Qué | Quién | Hecho cuando | Estado |
|---|-----|-------|--------------|--------|
| B1 | Encender `netenforcer-lab` (perfil **AWS de Constanza**, región `us-east-1`) | **R1** / R2 integración | EC2 `running` | ✅ 01/11 ~21:41 Chile (`i-074bb42f940068d89`, EIP `54.166.12.174`) |
| B2 | Backup config actual lab (clab yml, SoT disco, `.env` sin secretos al repo) | **R2** (integración) | Timestamp en `/opt/netenforcer/` o bitácora | ✅ `/opt/netenforcer/backups/prd-pre-cutover-20261102-005826` (+ symlink `…-LATEST`) |
| B3 | Desplegar topología **HA** en lab (Containerlab + lab-boot) | **R2** (integración; dueña nominal R1) | Nodos up; OSPF/HA según diseño | ✅ 01/11 ~22:25 — nodos HA+AAA up; OSPF Full en r1–r4; `sot-ha.conf` + `secretos.env` creados en EC2; listo `lab-boot.ready` si umbral OSPF |
| B4 | Túnel IPsec / rutas / peer IP en **lab** | **R1** / R2 verificación | Túnel up; **no** WAN MX; IP elástica del lab **no** liberar | ✅ 01/11 — IKEv2 ESTABLISHED + ESP; rutas `192.168.100/128` via `ipsec0`; peer timer OK (sin cambio); EIP `54.166.12.174` asociada; WAN MX no tocada |
| B5 | T7: SG IPsec solo WAN MX | — | **No aplica** — riesgo aceptado (IP WAN dinámica) | ✅ N/A Msg 33 |
| B6 | RADIUS persistente (RAD-01) en boot PRD | **R2** | `harden-radius` / lab-boot OK | ✅ 01/11 — script en `/opt/netenforcer/` + fallback app; hook en `lab-boot`; `NE_RADIUS_SECRET` en secretos.env; `RAD-01_OK` / sin `testing123` activo en `clients.conf` |
| B7 | Disco / MFA / hallazgos auditoría R1 | **R1** / R2 | Cumple o riesgo aceptado | ✅ 01/11 — EBS cifrado; `auditd` active + reglas EC2-08; MFA IAM = personal R1 (Msg 23 Gio); EC2-05/10/12 pendientes finos R1 |
| B8 | Confirmar `${SOT_FW}/fw1.rules` en lab y reiniciar fw1 una vez | **R1** / R2 | fw1 con línea base; ver `fw1/PERSISTENCIA.md` | ✅ 01/11 — `propuesta_ha/fw/fw1.rules` + reinicio; INPUT DROP + `LOG_DROP` |
| B9 | Firewall de host EC2-09 en PRD (como en QA) | **R1** / R2 | `netenforcer-host-fw` activo en lab | ✅ 01/11 — service enabled/active; INPUT DROP + `NE-HOST-IN` |
| B10 | Llevar a lab piezas de `07_Pruebas/Linea_Base_Seguridad/ec2/ (antes qa_ec2/)` (candado pipeline + HTTPS) | **R1** + R2/R3 | No solo código `main` | ✅ 01/11 — candado cron+boot; HTTPS interim autofirmado (`http=301`/`https=401`); CA real = C4 |

### Fase C — Código y SoT en lab (dueño R2) — meta **06–07/11**

| # | Qué | Quién | Hecho cuando | Estado |
|---|-----|-------|--------------|--------|
| C1 | Sync código `main` → lab; **tag** del commit desplegado | **R2** | API `IMPORT_OK`; tag anotado | ✅ refresh 02/11 — sync S3 `ceb0bba` → `/opt/netenforcer/app`; LF en src/SoT/lab; venv recreado; `IMPORT_OK`; API `401` (login); tag `prd-deploy-ceb0bba` |
| C2 | `.env` PRD: ambiente / SoT de `main` (post promote) | **R2** | Diffs contra SoT correcta | ✅ 01/11 — `NETENFORCER_AMBIENTE=prd`, branch `main`; A2 (#130) sync SoT HA OK 02/11 |
| C3 | Pipeline cron + lab-boot + primer extract/diff | **R2** | Devices en API; sin drift fantasma masivo | ✅ 02/11 — pipeline PRD sin drift (`any_drift=false`, 14 hosts sync incl. Meraki) |
| C4 | Dashboard + HTTPS (cert real si calendario) | **R3** + R1 nginx | NOC reachable; `/api` OK; login sin `auth_basic` | ✅ 01/11 — `http=301`/`https=200`; API vía HTTPS `401` sin sesión; **sin** `auth_basic`; cert autofirmado interim (CA real pendiente) |
| C5 | AUTH_* / login en PRD | **R3** + R2 | Definir vars antes de activar; rollback anotado | ✅ 01/11 — `AUTH_PROVIDER=local` + DSN/secret; admin bootstrap; rollback `/root/rollback-c5-auth.env.bak`; clave en `/root/netenforcer-auth-bootstrap-once.txt` (solo EC2) |

### Fase D — Validación PRD (dueño R4) — meta **07–08/11** / video **09–12/11**

Orden Gio: **D1 → D2** apenas B+C listos; **D3** con Isidora; **D6** solo con D1–D3 en verde o riesgo aceptado.

| # | Qué | Quién | Hecho cuando | Estado |
|---|-----|-------|--------------|--------|
| D1 | Smoke drift + Rollback (FRR / fw / L2 / Meraki) en PRD | **R4** + R2 | Catálogo reducido OK | ✅ **FRR r1** 01/11 — `D1_SMOKE PASS`; `RB-r1-20261102T021630Z`; hostname `r1-D1SMOKE`→`r1`. Catálogo fw/L2/Meraki pendiente Gio/demo |
| D2 | Auditoría seguridad PRD | **R4** | Informe; sin hallazgos críticos abiertos | ✅ 01/11 — **0 Crítica**; GH-05 (Alta) cerrado 01/11 noche (`pragma` en `test_auth.py`; scan keyword=0). Quedan medias/bajas no bloqueantes |
| D3 | Failover Meraki (DC) | **R4** + **Isidora** (acceso DC) | Criterio Gio | ✅ 09/11: corte de 1 s (pruebas 1–3) y 3 s (MX principal apagado), casi imperceptible para los usuarios. ✅ 10/11: túnel del lab corregido (R1, #236) y verificado con el MX principal desenchufado; NOC sin drift durante la falla. «PAR HA» corregido (R1, #241). Sigue H8 en el NOC (R3, Msg 64), sin bloquear la D3 |
| D4 | Capturas Informe R2 (Rollback + expediente) | — | — | ❌ **no aplica** 02/11 — Cristian: fuera de tareas; evidencia JSON D1 en EC2 basta |
| D5 | Congelamiento código **08/11** | **Equipo** | Solo hotfix + CI verde + OK Gio | ⬜ fecha objetivo intacta |
| D6 | Guion + video ≤ 4 min en PRD | **R4** coord. | 09–12/11 | ⬜ no grabar hasta D3 (o riesgo aceptado Gio) |

---

## 2. Qué **no** hacer

- No `rsync` del running-config FRR de sandbox al lab.
- No promover drifts de prueba Meraki a la SoT.
- No tocar **WAN** de los MX.
- No asumir SG compartido: el túnel y el SG del **lab** son de **Constanza**.
- No asumir que PRD ya tiene HA, L2 o SoT de `qa/sot` sin promote.
- No grabar el video hasta D1–D3 en verde (o riesgo aceptado por Gio).
- Tras pasar a PRD: no seguir usando QA para pruebas; apagar sandbox (créditos → 02/12).

---

## 3. Criterio de “PRD listo para video”

- [x] Topología HA (o la acordada) estable en lab tras reboot (lab-boot).
- [x] Pipeline + Rollback demostrables (FRR) — Meraki live queda para demo/D3.
- [x] NOC usable con **login activo** (sin `auth_basic`) + MFA admin enrolado.
- [x] Auditoría de PRD sin hallazgos **críticos** abiertos (GH-05 cerrado 01/11).
- [x] Capturas PNG D4 — **no aplica** (evidencia JSON D1; video sin secretos = criterio D6/Gio).
- [ ] Gio da OK de grabación (tras D3 o riesgo aceptado).

---

## 4. Contacto rápido

| Rol | Nombre | En este paso |
|-----|--------|--------------|
| R1 | **Constanza** | HA, lab-boot, túnel, SG lab, host-fw PRD, auditoría infra |
| R2 | Cristian | Código `main`, promote SoT, RADIUS, pipeline, A6 WhatsApp (D4 capturas = N/A) |
| R3 | Isidora | NOC/HTTPS/login en PRD; D3 DC con Gio |
| R4 | Giovanni | Fase D (smoke, auditoría PRD, video, OK final) |

Bitácora: cada fase A–D con entrada al cerrarla.  
Buzón: mensajes referenciando este archivo.
