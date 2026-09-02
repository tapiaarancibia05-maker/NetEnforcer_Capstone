# Solución de infraestructura AWS — v2 (créditos hasta dic 2026)

**Estado:** vigente para R1/R2  
**Fecha:** 23 agosto 2026 (enmienda 25 ago: lab canónico = solo AWS)  
**Reemplaza en tamaños/costo:** el handoff del 22 ago (`t3.xlarge` 24/7) y la 2.ª EC2 del ADR-001.  
**No cambia:** región `us-east-1`, lab containerizado, vendors del ADR (Nokia/cEOS **después**).

**Lab canónico:** actualizaciones de topología/configs/demos → **EC2**. PC local no es el lab del equipo.

---

## 1. Restricción real de la cuenta

| Dato | Valor |
|------|--------|
| Cuenta | `2177-2217-2106` (nombre **SDN**) |
| Créditos | **USD 101,36** |
| Vence | **2 diciembre 2026** (~102 días) o al agotar créditos |
| Budgets | **no hay** — crear alertas USD 40 y USD 80 |
| Queda en AWS hoy | VPC `vpc-netenforcer` (`10.10.0.0/16`), subnet `10.10.1.0/24`, SG `security-netenforcer`, EC2 `netenforcer-lab1` (`i-074bb42f940068d89`) **`m7i-flex.large` (8 GB)**, Docker + Containerlab + lab FRR desplegado. Key `key`. SSH 22 solo `186.78.96.201/32`. SSM Online. |

La cuenta está en **Free plan**: `t3.large` está **bloqueado** (`FreeTierRestrictionError`). El equivalente 8 GB permitido es **`m7i-flex.large`** (`FreeTierEligible`).  
`t3.micro` (1 GB) no corre Containerlab + FRR. `t3.large`/`xlarge` **nunca** son Free Tier.

---

## 2. Qué necesita el proyecto (mínimo viable a diciembre)

| Necesidad | Cómo se cubre |
|-----------|----------------|
| Topología para extract/diff | YAML actual: 4× FRR + sw1 + 2 hosts Alpine (~1–2 GB RAM de contenedores + SO) |
| Acceso los 4 | SSH restringido + **Tailscale** (R2) |
| SoT + código | GitHub (ya existe) |
| Pull cada 5 min | Cron **en la misma VM del lab** (no segunda EC2) |
| Nokia / cEOS / XRd | **Fuera de este presupuesto 24/7**. Un día puntual `t3.xlarge` o queda para 2027 |

Una sola VM: Docker + Python + cron. La `t3.small` “app” del ADR se **aplaza**.

---

## 3. Arquitectura objetivo (hasta el 2 dic)

```
VPC vpc-netenforcer  10.10.0.0/16   us-east-1
└── subnet pública 10.10.1.0/24     us-east-1a   (+ IGW)
      └── EC2 netenforcer-lab1
            tipo: m7i-flex.large (8 GB)  [t3.large bloqueado por Free plan]
            Ubuntu 24.04, Docker + Containerlab + FRR lab
            Docker + Containerlab + Python 3.12
            clab: 172.20.20.0/24 (solo DENTRO de Docker)
            cron: extract + diff cada 5 min
            Tailscale (subnet router opcional)
```

**Lab diario de desarrollo:** PC de Cristian (ya funciona).  
**EC2:** demos, integración del equipo, cron. **Stop** cuando no haya clase/demo.

Esquemas (Mermaid + pizarra):  
[`02_Arquitectura_Diseno/Diagramas_Arquitectura/Esquema_AWS_v2.md`](../../02_Arquitectura_Diseno/Diagramas_Arquitectura/Esquema_AWS_v2.md)

---

## 4. Dinero (us-east-1 Linux, orden de magnitud)

Hasta el 2 dic ≈ 101 días.

| Escenario | Cómputo | Disco ~40 GB | ¿Cabe en USD 101? |
|-----------|---------|--------------|-------------------|
| micro 24/7 | ~25 | ~10 | Sí, **pero no hay lab** |
| **large 8 h/día + stop** | **~67** | ~10 | **Sí** (~USD 80) |
| large 24/7 | ~200 | ~10 | **No** |
| medium 12 h/día | ~50 | ~10 | Sí |
| xlarge 24/7 | ~400 | ~10 | No |

**Plan oficial del equipo:** `m7i-flex.large` (8 GB, Free plan), **apagada** fuera de uso (meta ≤ 8 h/día). No dejar 24/7: el crédito se acaba. Margen para picos o un día de prueba Nokia.

---

## 5. Qué hacer con lo que Constanza ya creó

1. **Hecho:** resize a `m7i-flex.large` (no usar `t3.large` mientras la cuenta sea Free plan).  
2. **Hecho:** SG SSH solo IP de Cristian; 80/443/3080 a `0.0.0.0/0` revocados. Añadir IPs del equipo / Tailscale cuando existan.  
3. Subnet `10.10.1.0/24` se deja.  
4. Key sigue `key` (Constanza); rotar cuando se pueda.  
5. Tags: `Project=NetEnforcer`, `Owner=R1`, `Env=lab` (pendiente si faltan).  
6. **Pendiente:** Budgets 40 / 80 USD.  
7. **Hecho:** Docker Engine + Containerlab + `lab.clab.yml` (4× FRR + sw1 + 2 hosts). OSPF Full en r1↔r2 y r1↔r3. No `docker restart` ni `kill` a PID 1 de FRR (corta veths).

---

## 6. Checklist R1 (esta semana)

- [x] Resize a **m7i-flex.large** (Free plan)
- [x] SG SSH restringido (IP Cristian)
- [ ] Budget 40 y 80
- [x] Ubuntu + Docker + clab + topología FRR
- [ ] Elastic IP o Tailscale (la IP pública cambia en cada start)
- [ ] Avisar IP / Tailscale al resto del equipo

## 7. Checklist R2 (en paralelo)

- [ ] Org Tailscale + 3 invitaciones
- [ ] Deploy del YAML en la EC2 cuando esté large
- [ ] Cron 5 min extract+diff
- [ ] Documentar: lab local = día a día; AWS = demo/equipo

---

## 8. Fuera de alcance hasta diciembre (con este crédito)

- Segunda EC2 `t3.small` permanente  
- Nokia + cEOS + XRd + VyOS **juntos 24/7**  
- Elastic IP (salvo que Tailscale no baste)  
- Instancias `.metal`
