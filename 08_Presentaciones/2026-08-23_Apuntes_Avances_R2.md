# Apuntes — avances R2 (Cristian) para el equipo

**Uso:** reunión Meet / viernes 19:00. Tiempo sugerido: **8–10 min** + demo **3 min**.  
**Fecha de corte:** 23 agosto 2026.

---

## 0. Cómo abrir (30 s)

Soy R2: automatización y core (extractor + diff) e integración.  
Hoy: **qué ya corre en el lab local**, **qué falta**, y **cómo encaja con el AWS de Constanza y los créditos**.

---

## 1. El problema que resolvemos (1 min)

Los equipos se desvían de la config aprobada.  
NetEnforcer: **SoT en Git** vs **running-config**.  
Meta del título: detectar en **menos de 5 minutos**.  
Eso aún **no es automático** (no hay cron); el motor de comparar **sí existe**.

---

## 2. Lo que R2 ya entregó

### Lab local (Docker / Containerlab)

- 4 routers FRR (**r1–r4**) + switch L3 **sw1** + 2 hosts Alpine.  
- OSPF entre routers. Mgmt `172.20.20.0/24` **dentro de Docker**.  
- Nokia **no arranca** en esta PC; sw1 es FRR. En AWS, Nokia queda para después (créditos).  
- Desde Windows **no hay SSH** a esas IPs; el código usa `docker exec`.

### Código (en GitHub `main`)

| Pieza | Qué hace | Estado |
|--------|----------|--------|
| Extractor | Saca running-config de r1–r4 y sw1 | **Listo** |
| Diff Engine (LCS) | Lo compara con `04_Source_of_Truth/frr/` | **Listo** |
| SoT | Configs aprobadas versionadas | **Listo** (FRR) |
| Remediación / alertas / dashboard | Rollback, Slack, UI | **No** (R2 fase 6 / R3) |

Repo: `https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone`  
Último paquete R2: commit Diff Engine + resumen del 22 ago (`3e3cf16`).

### Cómo se ve el “éxito”

1. `netenforcer extract --all`  
2. `netenforcer diff --all` → **sin drift** si nadie tocó los routers.  
3. Cambio a mano en r1 → extract otra vez → **DRIFT** (ej. IP extra).  
4. Se revierte según el SoT → otra vez sin drift.

**El SoT no se actualiza solo.** Solo Git (cambio aprobado).  
Lo que se “consulta” a los equipos es el extract (hoy a mano; diseño: cada 5 min).

---

## 3. Demo en vivo (si hay Docker arriba)

```powershell
cd ...\03_Codigo_Fuente
.\venv\Scripts\activate
netenforcer extract --host r1
netenforcer diff --host r1
```

Si los contenedores están stopped: decirlo y mostrar un `.txt` de `extracted_configs` + el SoT. No perder 5 min levantando Docker si no está.

---

## 4. AWS (para alinear con Constanza) — 2 min

- Ella **ya creó** VPC `vpc-netenforcer` y una EC2 `netenforcer-lab` **`t3.micro`**.  
- El micro **no sirve** para Containerlab.  
- Créditos: **USD 101,36 hasta el 2 dic 2026**.  
- `t3.large` 24/7 **no alcanza**.  
- **Acuerdo propuesto (ADR-001-A):** una sola **`t3.large`**, **apagada** fuera de demos; Python en la misma VM; Nokia/cEOS 24/7 pospuestos.  
- **Doc:** `05_Laboratorio/Solucion_Infra_AWS_v2_Creditos.md`  
- **Esquema:** `02_Arquitectura_Diseno/Diagramas_Arquitectura/Esquema_AWS_v2.md`

Pedir ratificar el viernes.

---

## 5. Pendientes R2 (honestos)

| Ítem | Estado |
|------|--------|
| Org **Tailscale** + invitar al equipo | **Pendiente** (kickoff) |
| Cron 5 min en AWS | Cuando exista el large + clab |
| Extract por SSH (no solo docker exec) | Cuando el lab esté en la EC2 |
| API para Isidora (dashboard) | Siguiente contrato JSON del diff |
| Rollback automático | Fase 6, no ahora |
| Cobertura tests ≥ 70 % | Aún no |

---

## 6. Qué pido al resto

- **Constanza:** resize a `t3.large` + stop micro; SG SSH no a todo internet; Budgets 40/80.  
- **Isidora:** Slack del kickoff cuando haya qué notificar.  
- **Giovanni:** borrador de arquitectura; el ADR-001 + 001-A son insumo.  
- **Todos:** `git pull origin main` antes de la reunión.

---

## 7. Cierre (15 s)

R2 ya tiene **ciclo extraer–comparar** en lab local.  
Falta **operación** (Tailscale, AWS sized, cron) para que el equipo lo use junto.  
Preguntas.

---

## Si preguntan “¿en qué fase vamos?”

Calendario del título: **fases 1–2** (diseño + infra).  
Código R2: **prototipo de fases 3 y 4** (extractor + diff) sobre FRR, no sobre Cisco/Fortinet del alcance original.
