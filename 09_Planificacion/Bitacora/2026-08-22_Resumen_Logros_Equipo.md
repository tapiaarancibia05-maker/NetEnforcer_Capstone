# Resumen del 22 de agosto de 2026 — para el equipo

**Quién escribe:** Cristian (R2)  
**Para:** Constanza (R1), Isidora (R3), Giovanni (R4)  
**Repo:** https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone (`main`)

Texto corto de lo que quedó hecho hoy. Sin jerga innecesaria.

---

## En una frase

Hoy el laboratorio **local ya funciona**, el programa **saca la config de los routers y detecta cambios no autorizados**, y AWS quedó **limpia** para que Constanza arme la infra del proyecto. Parte de esto **ya está en GitHub**; el Diff Engine de esta noche puede faltar un `git pull` si no se hizo un segundo push.

---

## 1. Laboratorio en el PC de Cristian (Docker)

Se levantó una red pequeña con Containerlab:

- 4 routers FRR: **r1, r2, r3, r4**
- 1 switch L3 (también FRR): **sw1** — en esta PC Nokia no arranca; en AWS se podrá cambiar
- 2 PCs de prueba: **host1, host2** (Alpine)

Hablan entre sí con **OSPF**. La red de management es `172.20.20.0/24` **dentro de Docker**, no es una VPC de AWS.

**Importante:** desde Windows no se hace SSH a esas IPs. El programa entra con `docker exec`.

YAML: `05_Laboratorio/dev/lab.clab.yml`

---

## 2. Lo que hace el código (R2)

1. **Extractor:** `netenforcer extract --all` lee el `running-config` de r1–r4 y sw1 y lo guarda en disco (esa carpeta no se sube a Git).
2. **Diff Engine:** `netenforcer diff --all` compara eso contra la **Source of Truth** en Git (`04_Source_of_Truth/frr/`).
3. Prueba real: si alguien cambia r1 a mano y vuelve a extraer, el sistema marca **DRIFT**. Si se revierte a lo del SoT, vuelve a “sin drift”.

El SoT **no se actualiza solo**. Solo cambia cuando el equipo **aprueba** un archivo y lo sube a Git. Lo que se consulta cada cierto tiempo (diseño: **cada 5 minutos** en AWS; hoy: cuando se corre el comando) es el equipo, no el SoT.

Aún **no** hay rollback automático ni dashboard.

---

## 3. AWS (cuenta del equipo)

- CLI del proyecto: perfil **`cursor`**, región **`us-east-1`**, usuario IAM `Cursor`.
- Se revisó que **sí se puede** usar AWS para el lab del ADR (cuota 16 vCPU, tipos t3 disponibles).
- **No** está creada todavía la VPC/EC2 de NetEnforcer.
- Se **borró basura de otros labs** (no era NetEnforcer):
  - 3 Elastic IPs sueltas
  - security groups FortiLink / WordPress Gerar
  - key pairs `fortilink-lab` y `gerar-ibvp-lab`
- Los grupos `default` de cada VPC no se pueden borrar (AWS no deja).

Qué tiene que armar R1: documento `05_Laboratorio/AWS_Handoff_R1_Constanza.md`  
Prompt para Cursor: `09_Planificacion/PROMPT_CURSOR_AWS_Infra_FaseA.md`  
Setup del PC de Constanza: `09_Planificacion/PROMPT_CURSOR_Setup_PC_Constanza.md`

Resumen: **1 EC2 t3.xlarge (16 GB) Ubuntu 22.04**, VPC nueva `10.10.0.0/16` (no usar `VPCtest`). La red `172.20.20.0/24` vive **dentro** de esa máquina, en Docker.

---

## 4. GitHub (para estar al día)

Último push grande del día: commit `9e6cd7b` — lab YAML, extractor, SoT FRR, ADR-001, handoff AWS, CI, prompts.

```text
git pull origin main
```

Si Cristian no subió el Diff Engine después de las 22:00, ese código puede estar solo en su PC hasta el próximo respaldo.

**No** van a Git: contraseñas, keys AWS, `.pem`, configs extraídas del lab.

---

## 5. Pendiente (quién)

| Quién | Qué |
|--------|-----|
| **Constanza (R1)** | VPC + EC2 lab en AWS; Budgets 50/100 USD; Docker+Containerlab en Linux |
| **Cristian (R2)** | Cron 5 min; remediación automática; alinear lab AWS cuando exista la VM |
| **Isidora (R3)** | Dashboard cuando el diff tenga API/salida estable |
| **Giovanni (R4)** | CI (ya hay workflow), pruebas, no dejar secretos en el repo |

---

## Cómo probar el demo local (quien esté en el PC del lab)

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\03_Codigo_Fuente
.\venv\Scripts\activate
netenforcer extract --all
netenforcer diff --all
```

Debería decir “sin drift” si nadie tocó los routers.
