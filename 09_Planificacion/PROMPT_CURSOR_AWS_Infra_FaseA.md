# Prompt Cursor — crear infraestructura de red AWS (Fase A)

**Quién lo pega:** Constanza (R1) o Cristian (R2), en un chat Agent de Cursor con AWS CLI ya autenticado (`aws sts get-caller-identity`).  
**Alcance:** VPC + subnet + SG + EC2 lab + Budgets. **No** desplegar Containerlab ni Nokia en este prompt (eso es R2 después).  
**No pegar:** passwords, access keys, `.pem`.

Lee también: `05_Laboratorio/AWS_Handoff_R1_Constanza.md` y ADR-001.

---

```
Hola. Soy [Constanza Bravo / Cristian Tapia], rol [R1 Infra / R2 Automatización] del capstone NetEnforcer.

OBJETIVO
Crear en AWS la infraestructura de RED y la EC2 del laboratorio (Fase A). No despliegues Containerlab todavía. No subas nada a Git salvo un markdown de inventario de IDs SIN secretos, y solo si te lo pido.

CUENTA Y PERFIL
- Account ID: 217722172106
- Región: us-east-1
- Perfil CLI: cursor (verificar aws sts get-caller-identity --profile cursor). Si el ARN no es de esta cuenta, DETENTE.
- Tags en TODO: Project=NetEnforcer, Owner=R1, Env=lab, ManagedBy=cursor

NO HACER
- No uses el VPC default ni vpc llamado VPCtest (10.0.0.0/16).
- No abras SSH 22 a 0.0.0.0/0. Pregúntame el CIDR de mi IP pública (x.x.x.x/32) o usa un SG que solo permita mi IP detectada con un servicio público si estoy de acuerdo.
- No crees t3.large: usa t3.xlarge (16 GB) para el lab.
- No crees la EC2 netenforcer-app (t3.small) en esta sesión (Fase B).
- No pongas 172.20.20.0/24 como CIDR de la VPC. Esa red es SOLO el management de Containerlab DENTRO de Docker en la EC2.
- No imprimas ni commitees la clave privada .pem. Guárdala solo en el home del usuario (ej. ~/.ssh/netenforcer-lab.pem) con permisos 400.
- No uses instancias .metal.

CREAR (en este orden, validando cada paso)

1) VPC
   - Nombre: vpc-netenforcer
   - CIDR: 10.10.0.0/16
   - DNS hostnames: enabled

2) Subnet pública
   - Nombre: subnet-netenforcer-lab-public
   - CIDR: 10.10.1.0/24
   - AZ: us-east-1a
   - MapPublicIpOnLaunch: true

3) Internet Gateway igw-netenforcer + attach a la VPC

4) Route table rtb-netenforcer-public
   - 10.10.0.0/16 local
   - 0.0.0.0/0 -> IGW
   - Asociar a la subnet pública

5) Security Group sg-netenforcer-lab (en esa VPC)
   Inbound:
   - TCP 22 desde MI IP /32 (o la que yo te dé)
   - UDP 41641 desde 0.0.0.0/0 (Tailscale, opcional; si prefieres más cerrado, omítelo y avísame)
   - ICMP desde 10.10.0.0/16
   Outbound: all

6) Key pair EC2
   - Nombre: netenforcer-lab
   - Tipo: ed25519 o rsa
   - Si ya existe, no la recrees; úsala.

7) EC2
   - Name: netenforcer-lab
   - AMI: Ubuntu 22.04 LTS amd64 (oficial Canonical, la más reciente en us-east-1)
   - Instance type: t3.xlarge
   - Subnet: la pública de arriba
   - SG: sg-netenforcer-lab
   - Key: netenforcer-lab
   - EBS: gp3 50 GB, delete on termination = false (el lab no se borra al terminate por error)
   - User data mínimo: update apt, instalar docker.io, docker compose plugin, agregar ubuntu al grupo docker, instalar curl. Containerlab se puede dejar para un segundo paso (script oficial https://containerlab.dev) SI el user-data se hace largo; entonces instálalo por SSH al final y documenta el comando.
   - No Elastic IP salvo que yo lo pida.

8) AWS Budgets (cuenta 217722172106)
   - Alerta USD 50 (forecast o actual)
   - Alerta USD 100
   - Email: pregúntame a qué correo mandar las alertas si no está en el entorno. No inventes un correo.

9) (Opcional si hay tiempo) snapshot policy o al menos recuérdame: stop nocturno de la instancia.

AL TERMINAR
Entrégame una tabla:
- vpc-id, subnet-id, igw-id, rtb-id, sg-id, instance-id, PublicIp, AZ, AMI id
- Cómo conectar: ssh -i ~/.ssh/netenforcer-lab.pem ubuntu@<IP>
- Checklist de qué quedó pendiente (Containerlab, Tailscale, Fase B)

Si un create falla por cuota o AMI, DETENTE y explica. No improvises otra región.
```
