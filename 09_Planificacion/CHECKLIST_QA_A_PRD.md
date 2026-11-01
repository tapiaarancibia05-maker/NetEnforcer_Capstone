# Checklist — paso QA (sandbox) → PRD (lab)

> Ventana calendario: **05–08/11** (congelamiento código **08/11**).  
> Video en PRD: **09–12/11**. Entrega: **18/11**.  
> Actualizado: **2026-10-31 ~20:48 (Chile)** — Cristian (R2).

**No es un clon ciego de la sandbox.** Se lleva a `netenforcer-lab` lo acordado
(topología HA, código de `main`, SoT/PRD, HTTPS, seguridad), sin copiar
running-config FRR de QA ni tocar la WAN de los MX.

| Ambiente | EC2 | Instance ID | SoT diff |
|----------|-----|-------------|----------|
| **QA** | `netenforcer-sandbox` | `i-030df5c146b501406` | rama `qa/sot` |
| **PRD** | `netenforcer-lab` | `i-074bb42f940068d89` | SoT de `main` (tras acuerdo T8) |

---

## 0. Condiciones de entrada (hoy 31/10)

| # | Condición | Estado |
|---|-----------|--------|
| 0.1 | Motor remediación en `main` (L3/L7/VLAN + Msg 30 + L2) | ✅ #76/#90/#98/#99 |
| 0.2 | Catálogo drift QA 29/10 (detectados/restaurados) | ✅ resultados en `07_Pruebas/` |
| 0.3 | Código sync en sandbox (smoke L2-01/02/03) | ✅ 31/10 + **01/11** (-02/-03) |
| 0.4 | Prueba Meraki **live** L3/L7 en QA (protocolo Msg 30) | ⏳ `--simular` sin drift 01/11; falta inyectar |
| 0.5 | Topología HA ya en PRD | ❌ dueña R1 |
| 0.6 | Lab encendido + `main` desplegado en PRD | ❌ |
| 0.7 | OK equipo / Gio para SG compartido (T7) si aplica | ⏳ Msg 34–35 |
| 0.8 | GitHub Pro / protección `main` (GH-01) | ⏳ no bloquea el paso infra |

**Veredicto 31/10:** código QA listo para portar; **infra PRD aún no**. Arranque del paso = ventana **05–08/11** (o antes si Constanza avanza HA).

---

## 1. Orden de trabajo (quién / qué)

### Fase A — Preparación (antes de tocar lab)

| # | Qué | Quién | Hecho cuando | Estado |
|---|-----|-------|--------------|--------|
| A1 | Lista de nodos HA a desplegar en PRD (`lab.clab.yml.ha2` o acuerdo) | **R1** + R2 | YAML acordado; backup del `lab.clab.yml` canónico | ⬜ |
| A2 | Decidir SoT PRD: ¿portar piezas de `qa/sot` a `main` con PR? (T8) | **Equipo** (Gio) | Acuerdo escrito + PR SoT si aplica | ⬜ |
| A3 | Meraki live QA (simular → Rollback → GET → bitácora) | **R2** | Escenarios QA-MRK-01/03/04 OK | ✅ 01/11 ~13:40 (SSM + `apply_meraki_sot`; GET OK) |
| A4 | NOC: Rollback L2/L7/VLAN habilitado en UI si hacía falta | **R3** + R2 | Msg 31 Isi; botón no dice «no soportado» | ✅ 01/11 ~14:17 (VLAN 40 vía NOC `cristian`; GET `SCL01-WIFI-CORP`; RB-meraki-20261101T171656Z) |
| A5 | Apagar sandbox si nadie prueba; no mezclar túneles QA/PRD | **R1/R2** | Créditos; un solo peer IPsec activo a la vez | ⬜ |
| A6 | Aviso WhatsApp: «empezamos paso QA→PRD» | **R2 o R4** | Equipo enterado | ⬜ |

### Fase B — Infra PRD (dueña R1, apoyo R2)

| # | Qué | Quién | Hecho cuando | Estado |
|---|-----|-------|--------------|--------|
| B1 | Encender `netenforcer-lab` (perfil `cursor`, `us-east-1`) | **R1** | EC2 `running` | ⬜ |
| B2 | Backup config actual lab (clab yml, SoT disco, `.env` sin secretos al repo) | **R1** | Timestamp en `/opt/netenforcer/` o bitácora | ⬜ |
| B3 | Desplegar topología **HA** en lab (Containerlab + lab-boot) | **R1** | Nodos up; OSPF/HA según diseño | ⬜ |
| B4 | Túnel IPsec / rutas / peer IP en **lab** (sin romper QA) | **R1** (+ R4 si SG) | Túnel up; **no** WAN MX | ⬜ |
| B5 | T7: SG IPsec solo WAN MX (si Gio OK) | **R4 o R2** | Reglas SG; Msg OK Gio | ⬜ |
| B6 | RADIUS persistente (RAD-01) en boot PRD | **R2** | `harden-radius` / lab-boot OK | ⬜ |
| B7 | Disco / MFA / hallazgos auditoría R1 (Msg 15/16) | **R1** | Cumple o riesgo aceptado | ⬜ |

### Fase C — Código y SoT en lab (dueño R2)

| # | Qué | Quién | Hecho cuando | Estado |
|---|-----|-------|--------------|--------|
| C1 | Sync código `main` → `/opt/netenforcer/app` en lab | **R2** | API importa remediación; `IMPORT_OK` | ⬜ |
| C2 | `.env` PRD: `NETENFORCER_AMBIENTE` / SoT branch acordada | **R2** | Diffs contra SoT correcta | ⬜ |
| C3 | Pipeline cron + lab-boot + primer extract/diff | **R2** | Devices en API; sin drift fantasma masivo | ⬜ |
| C4 | Dashboard + HTTPS (cert real si aplica calendario) | **R3** + R1 nginx | NOC reachable; `/api` OK | ⬜ |
| C5 | AUTH_DSN / login si ya está en QA | **R3** + R2 | Tablas auth en db-sot PRD si aplica | ⬜ |

### Fase D — Validación PRD (dueño R4 + roles)

| # | Qué | Quién | Hecho cuando | Estado |
|---|-----|-------|--------------|--------|
| D1 | Smoke drift + Rollback (FRR / fw / L2 / Meraki) en PRD | **R4** + R2 | Catálogo reducido OK | ⬜ |
| D2 | Auditoría seguridad PRD (checklist) | **R4** | Informe / riesgos aceptados | ⬜ |
| D3 | Failover Meraki (centro de datos) según plan | **R4** / DC | Criterio Gio | ⬜ |
| D4 | Capturas Informe R2 (Rollback + expediente) | **R2** + R3 | PNG en `capturas_r2/` | ⬜ |
| D5 | Congelamiento código **08/11** | **Equipo** | Solo hotfixes | ⬜ |
| D6 | Guion + video ≤ 4 min en PRD | **R4** coord. | 09–12/11 | ⬜ |

---

## 2. Qué **no** hacer

- No `rsync` del running-config FRR de sandbox al lab.
- No promover drifts de prueba Meraki a la SoT.
- No tocar **WAN** de los MX.
- No cambiar el **SG compartido** ni el túnel del lab sin aviso a **Giovanni**.
- No asumir que PRD ya tiene HA, L2 o `qa/sot`.
- No grabar el video hasta D1–D3 en verde (o riesgo aceptado por Gio).

---

## 3. Criterio de “PRD listo para video”

- [ ] Topología HA (o la acordada) estable en lab tras reboot (lab-boot).
- [ ] Pipeline + Rollback demostrables (FRR y/o Meraki).
- [ ] NOC usable (HTTPS si el guion lo pide).
- [ ] Sin secretos en capturas / video.
- [ ] Gio da OK de grabación.

---

## 4. Contacto rápido

| Rol | Nombre | En este paso |
|-----|--------|--------------|
| R1 | **Constanza** | HA, lab-boot, túnel, auditoría infra |
| R2 | Cristian | Código `main`, RADIUS, pipeline, Meraki live QA, capturas |
| R3 | Isidora | NOC/HTTPS/login en PRD |
| R4 | Giovanni | SG/T7, drift PRD, video, OK final |

Bitácora: cada fase A–D con entrada al cerrarla.  
Buzón: mensajes referenciando este archivo.
