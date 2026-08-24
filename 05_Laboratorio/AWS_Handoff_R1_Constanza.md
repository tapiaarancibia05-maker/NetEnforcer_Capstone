# Handoff R1 (Constanza) — Infra AWS NetEnforcer

> **23 ago 2026:** tamaños y presupuesto vigentes en  
> [`Solucion_Infra_AWS_v2_Creditos.md`](./Solucion_Infra_AWS_v2_Creditos.md)  
> (créditos USD 101 hasta el 2 dic; **no** usar t3.xlarge 24/7).  
> Este archivo queda como contexto de red/SG; **no** seguir la tabla t3.xlarge de la Fase A.

**Fecha:** 22 agosto 2026 (red/SG); costos actualizados 23 ago  
**De:** Cristian (R2)  
**Para:** Constanza (R1 Infraestructura)  
**Base:** ADR-001 + lab local ya operativo en Docker

Cuenta AWS del equipo: `217722172106`.  
Región objetivo: **`us-east-1`** (Virginia). Cuota On-Demand verificada: **16 vCPU** (alcanza).  
**No reutilizar** el VPC `VPCtest` (`10.0.0.0/16`) ni el default como “el lab”. Crear VPC propio con tags `Project=NetEnforcer`.

Aún **no hay** AWS Budgets. Pedido del ADR: alerta a **USD 50** y **USD 100** mensuales.

---

## 1. Qué levantar (dos fases)

### Fase A — ahora (mínimo para el extractor)

Una sola EC2 con Docker + Containerlab. Ahí vive la topología. NetEnforcer (Python) puede correr **en la misma VM** al inicio.

| Recurso | Spec |
|---------|------|
| 1 × EC2 | **`t3.xlarge`** (4 vCPU / **16 GB**). El ADR dice `t3.large` 8 GB; queda justo si entra Nokia SR Linux. Recomendación R2: 16 GB. |
| AMI | Ubuntu 22.04 LTS (`amd64`) |
| Disco | gp3 **40–60 GB** (imágenes Docker: SR Linux ~3 GB, cEOS pesado) |
| Hostname | `netenforcer-lab` |
| Par de claves | `netenforcer-lab` (entregar `.pem` solo por canal seguro, no Git) |

### Fase B — cuando el lab Docker esté estable (ADR completo)

| Recurso | Spec |
|---------|------|
| 1 × EC2 extra | `t3.small` (2 vCPU / 2 GB), Ubuntu 22.04, disco 20 GB |
| Hostname | `netenforcer-app` |
| Rol | Python 3.12, Nornir, FastAPI, cron 5 min, runner CI si aplica |
| Red | **Misma VPC y misma subnet privada** que el lab. Habla a `172.20.20.0/24` **solo si** Tailscale subnet-router o si el lab publica esa red hacia la VPC (ver §4). |

Sin Tailscale, la app **en otra EC2 no ve** `172.20.20.0/24` (esa red es el bridge de Containerlab **dentro** del host lab). Opciones: (1) app y lab en la **misma** EC2; (2) Tailscale subnet router en el lab anunciando `172.20.20.0/24`; (3) más adelante, enrutamiento avanzado. Para Sprint 2, **(1) o (2)**.

---

## 2. Red AWS (VPC)

Crear, no heredar:

| Recurso | Valor |
|---------|--------|
| VPC | `10.10.0.0/16` nombre `vpc-netenforcer` |
| Subnet pública | `10.10.1.0/24` AZ `us-east-1a` (lab necesita pull de imágenes) |
| IGW | sí |
| Ruta 0.0.0.0/0 | a IGW en la subnet pública |
| (Opcional) subnet privada | `10.10.2.0/24` para `netenforcer-app` más adelante |

**Importante:** `172.20.20.0/24` **no** es CIDR de la VPC. Es la red **management de Containerlab** dentro de Docker en la EC2 lab.

---

## 3. Security Group `sg-netenforcer-lab`

Inbound (origen = IPs del equipo o Tailscale, **nunca 0.0.0.0/0** en SSH si se puede evitar):

| Puerto | Protocolo | Uso |
|--------|-----------|-----|
| 22 | TCP | SSH Ubuntu |
| 41641 | UDP | Tailscale (si se usa) |
| ICMP | — | diagnóstico entre VMs del equipo |

Outbound: all (pull Docker Hub / GHCR / Ubuntu).

No abrir 22 a todo Internet. Si hace falta temporal, restringir a IPs del equipo y rotar.

Elastic IP: **opcional**. Si hay Tailscale, no es obligatoria.

---

## 4. Software en `netenforcer-lab`

Instalar **nativo** (no Docker Desktop):

1. Docker Engine + compose plugin  
2. Containerlab (script oficial https://containerlab.dev)  
3. Usuario `ubuntu` en grupo `docker`  
4. (Opcional) Tailscale + `--advertise-routes=172.20.20.0/24` (ver `05_Laboratorio/Scripts_Setup/tailscale_setup.md`)

Topología **mínima a clonar** (ya funciona en local, YAML en el repo):

`05_Laboratorio/dev/lab.clab.yml`

- 4 × FRR (`quay.io/frrouting/frr:10.0.0`) r1–r4  
- 1 × FRR L3 `sw1` (en local sustituye Nokia)  
- 2 × Alpine host1/host2  
- Mgmt clab: `172.20.20.21–.25`, `.31–.32`

En AWS, cuando SR Linux bootee, **sw1** se puede reemplazar por Nokia (`ghcr.io/nokia/srlinux:25.10.1` o la tag que fije el equipo). En Windows **no** booteó; en EC2 Linux sí es el plan.

---

## 5. Imágenes Docker a tener en el lab (pull)

| Imagen | Para | Nota |
|--------|------|------|
| `quay.io/frrouting/frr:10.0.0` | routers | Ya usada |
| `alpine:3` | hosts | Ya usada |
| `ghcr.io/srl-labs/clab` | deploy clab | Ya en cuenta/disco local |
| `ghcr.io/nokia/srlinux:25.10.1` | switch Nokia | ~3.2 GB; reservar RAM |
| cEOS-Lab (Arista) | switches L3 ADR | **Descarga con cuenta Arista**, no es pull público |
| Cisco XRd | IOS-XR | Licencia / imagen del portal Cisco |
| VyOS container | WAN/firewall ADR | Definir tag con R1 |

Fase A puede vivir **solo con FRR + Alpine** (igual que el arquetipo local). cEOS/XRd/VyOS son Fase B del ADR.

---

## 6. IAM y operación

- Usuario de trabajo del lab: IAM **`Cursor`** (admin). No poner access keys en Git.  
- Constanza: usar su usuario IAM o el mismo `Cursor` con auditoría; no compartir la contraseña de consola por chat.  
- Apagado: **stop** de EC2 de noche (ahorra cómputo; el EBS se cobra igual). Snapshot semanal del volumen lab.

vCPU Fase A: `t3.xlarge` = 4. Fase B + `t3.small` = 6. Cuota 16 → OK.

---

## 7. Checklist de entrega (Constanza)

- [ ] VPC `vpc-netenforcer` + subnet `10.10.1.0/24` + IGW  
- [ ] SG `sg-netenforcer-lab` (SSH restringido)  
- [ ] Key pair + EC2 `t3.xlarge` Ubuntu 22.04, 40 GB+  
- [ ] Docker + Containerlab instalados; `docker ps` OK  
- [ ] Tag `Project=NetEnforcer`, `Owner=R1`  
- [ ] AWS Budget 50 / 100 USD  
- [ ] (Opcional) Tailscale en la EC2  
- [ ] Avisar a R2 cuando haya IP (Tailscale o SSH) para clonar el YAML y desplegar

R2 se encarga del `clab deploy`, inventario Nornir y extractor. R1 entrega la **máquina y la red AWS**.

---

## 8. Lo que R2 ya validó (no repetir)

- CLI AWS del proyecto: perfil `cursor`, región `us-east-1`.  
- `AdministratorAccess` en usuario `Cursor`.  
- Tipos `t3.small` / `t3.large` / `t3.xlarge` disponibles en `us-east-1`.  
- Lab local extractor OK (5 FRR). SSH desde Windows a `172.20.20.0/24` **no aplica**; en AWS el extractor debe correr **en Linux junto al Docker** o vía Tailscale.
