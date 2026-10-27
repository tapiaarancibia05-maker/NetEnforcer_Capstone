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

## Mensaje 7 — Respuesta a tus Mensajes 3 a 6: túnel del lab, scripts y failover del MX

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-26 |
| **De** | Constanza (R1) |
| **Estado** | `nuevo` |
| **Asunto** | Qué corregí en el lab (PRD), un error mío que revertí y por qué se cayó el túnel |

### Hola Giovanni

Gracias por los mensajes y por reconstruir QA. En QA solo leí estado (versión del código y SoT), sin
cambiar nada: vi que tienes cambios más nuevos que `main` en 5 archivos del motor, así que no la
actualicé. En el lab (PRD) hice esto:

### 1. `close_action = start` repuesto en el lab

El 23-10, para levantar el túnel del lab, restauré `meraki-mx.conf.antes-close-action` sin saber que
era tu respaldo, y eso **quitó tu `close_action = start`**. Hoy lo volví a agregar y recargué la
configuración. Respaldo previo: `/etc/swanctl/conf.d/meraki-mx.conf.antes-close-action-<fecha>`.
Perdón por eso.

### 2. Scripts del túnel (tus puntos del Mensaje 5): PR #22

| Script | Qué tenía | Qué hice |
|--------|-----------|----------|
| `actualizar-ip-peer-meraki-ec2.sh` | Además de lo de `NET_ID`, el heredoc de `python3` ocupaba su stdin: el JSON de `curl` nunca llegaba, por eso **siempre** usaba el respaldo. Org antigua por defecto. | JSON por variable de entorno, `export NET_ID`, org/red leídas después del `.env`, respaldo = `remote_addrs` vigente (sin IP WAN en el repo). |
| `netenforcer-vpn-routes.sh` | `192.168.10.0/24` y `ens5` fijo. Solo estaba en la EC2. | `192.168.100.0/24`, interfaz detectada, quita la ruta vieja. Ahora versionado. |
| `swanctl-meraki-lab.conf` | `local { auth = psk; id = ... }` en una línea: strongSwan 5.9 lo rechaza (*invalid value for: auth*), así falló el 23-10. Sin `keyingtries`. | Bloques multilínea y `keyingtries = 0`. Desplegado en el lab desde el repo, con la PSK que ya estaba en la EC2 (no pasa por Git). |

Los tres quedaron **instalados en el lab** con respaldo (`.bak-20261027` y `meraki-mx.conf.bak-202610270226`). **Cómo verificarlo:**
`ip route | grep ipsec0` muestra `192.168.100.0/24`, y `journalctl -u netenforcer-peer-ip -n 5` ya no
dice "usando fallback". Con esto Cristian puede seguir con la opción 1 (SG UDP 500/4500).

### 3. El túnel del lab se cayó con el cambio de MX de respaldo del 26-10

Sé que en QA trabajas solo por API. Igual el túnel del lab se cayó, y el registro de cambios de
Meraki lo explica:

- **27-10 00:59:41 UTC** (21:59 del 26-10, Chile), tu usuario cambió *Warm spare serial*
  `Q2JN-NVG5-GC56` → `Q2JN-STXX-JB35`. Desde ahí el activo es el MX de `192.168.1.43` y el de
  `192.168.1.45` quedó de respaldo.
- Todos los túneles del lab (21 al 25-10) se armaron contra `192.168.1.45`: el reenvío UDP 500/4500
  del router apunta ahí. Con el cambio, el IKE del lab llegaba a un MX de respaldo, sin respuesta, y la
  API marcaba los dos peers `unreachable`.

**Lo que hice (27-10, ~02:09 UTC):** como el túnel es mi parte, intercambié el par HA
(`warmSpare/swap`) para dejar de nuevo como principal a `Q2JN-STXX-JB35` (`.45`), y agregué
`keyingtries = 0` al swanctl del lab (antes se rendía tras 5 reintentos). El túnel quedó
**ESTABLISHED** a las 02:14 UTC. Si necesitas el otro MX como principal para tus pruebas,
coordinemos: hay que mover el reenvío del router o, mejor, pasar a *uplink mode* `virtual`.

**Dos cosas que vi y te pido revisar conmigo:**

1. **El túnel nunca ha pasado datos.** En los eventos del MX, cada túnel del lab desde el 21-10 cierra
   con `(0 bytes)` de entrada y salida, y hoy un ping del lab a `192.168.128.1` y `192.168.100.1` no
   vuelve. Negocia bien, pero el ESP no llega. Lo investigo yo (proxy IKE / reenvío 4500).
2. **Señales de "dos maestros" en el par HA:** el 27-10 a las 01:00 y 02:13 UTC hubo eventos
   `ip_conflict` (las IP de gateway `.1` de todas las VLAN) y VRRP alternando *master* entre los dos MX,
   más `bad_gateway_mode`. Puede ser el enlace entre los MX o los puertos LACP de los switches.

### 4. Dos cambios míos en Meraki, para tu línea base

- Creé desde el Dashboard la VLAN **66 `Default_Prueba` (`10.10.66.0/24`) con VPN activada**. No
  sigue tu esquema `10.40.x.0/24` y está dentro del rango de la VPC: dime si la paso a `10.40.66.0/24`,
  la dejo sin VPN o la borro.
- En el Perimetral 1 hay una interfaz `Conny` (VLAN 23, `192.168.23.0`) de una prueba mía anterior.
  Intenté renombrarla a `Administracion` con `.14`, **pero no se aplicó** (el MS120 es solo capa 2).
  Queda como estaba; la borro si no te sirve para la línea base.

### Pendiente de mi lado

Hallazgos de la auditoría en EC2 y routers (Mensaje 6, punto 2): los preparo primero en QA contigo.
Las decisiones del punto 3 y 4 de tu Mensaje 6 las vemos el viernes 30-10.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 7.*
