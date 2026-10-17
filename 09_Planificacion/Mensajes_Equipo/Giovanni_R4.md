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
| **Estado** | `nuevo` |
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
| **Estado** | `nuevo` |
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
| **Estado** | `nuevo` |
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
| **Estado** | `nuevo` |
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
