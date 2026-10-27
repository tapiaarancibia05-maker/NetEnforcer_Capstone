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

## Mensaje 7 — HTTPS en el dashboard de la EC2 (Let's Encrypt)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-26 |
| **De** | Isidora (R3) |
| **Estado** | `nuevo` |
| **Asunto** | Pasos en la EC2 para cifrar el dashboard con TLS |

### Hola Giovanni

Hoy el dashboard de la EC2 viaja en texto plano (nginx en el 80). Es el
hallazgo "nginx escucha en el puerto 80 sin certificado TLS" de tu
auditoría. Dejé listos los scripts para cerrarlo. Falta aplicarlos en la
EC2, que hoy no responde (sin ping ni puertos abiertos; parece apagada).

### Qué se implementa

- Certificado gratuito de **Let's Encrypt** (ECDSA P-256), de confianza en
  cualquier navegador. Se renueva solo con `certbot.timer`.
- Let's Encrypt necesita un nombre, no una IP. Se usa **sslip.io** (gratis,
  sin cuenta): `54-166-12-174.sslip.io` ya resuelve a la IP elástica.
- nginx con **TLS 1.3**, HSTS, `nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: no-referrer` y `server_tokens off`.
- Puerto 80 solo para la validación de Let's Encrypt y para redirigir
  (301) a `https://`. La API sigue en `127.0.0.1:8000`, sin exponerse.

### Qué te pido

1. **Encender** `netenforcer-lab` (`i-074bb42f940068d89`) y confirmar que
   responde.
2. **Abrir TCP 443** en `security-netenforcer` (`sg-075ba623ce876bced`,
   us-east-1). El 80 debe seguir abierto, porque Let's Encrypt valida por
   ahí y nginx redirige desde ahí.
   ```bash
   aws ec2 authorize-security-group-ingress --group-id sg-075ba623ce876bced \
     --protocol tcp --port 443 --cidr 0.0.0.0/0 --region us-east-1
   ```
3. **En la EC2, por SSM** (sin SSH), con el repo actualizado (`git pull`):
   ```bash
   sudo bash 05_Laboratorio/Scripts_Setup/habilitar-https-ec2.sh
   ```
   El script instala certbot, saca el certificado, cambia nginx a HTTPS,
   activa la renovación y hace un `certbot renew --dry-run`. Si se cae,
   copia la salida completa y avísame.
4. Si se vuelve a publicar un build, usa el
   `publicar-dashboard-ec2.sh` nuevo. Detecta el certificado y mantiene el
   HTTPS. El script viejo dejaba el sitio en HTTP.

### Cómo verificar

```bash
curl -sI http://54.166.12.174/ | head -3            # 301 → https://54-166-12-174.sslip.io/
curl -sI https://54-166-12-174.sslip.io/ | grep -i strict-transport
openssl s_client -connect 54-166-12-174.sslip.io:443 -tls1_2 </dev/null   # debe fallar
openssl s_client -connect 54-166-12-174.sslip.io:443 -tls1_3 </dev/null   # debe conectar
systemctl list-timers certbot.timer
```

Después, re-corre la auditoría en el lab. La regla de nginx debería pasar
a "Dashboard con TLS".

### Ojo

- La URL para compartir pasa a ser **`https://54-166-12-174.sslip.io/`**
  (reemplaza la del Mensaje 1). Si alguien abre `https://54.166.12.174/`
  (la IP sin el nombre), el navegador muestra una advertencia, porque el
  certificado es para el nombre.
- Si algún test o script apunta a `http://54.166.12.174/`, va a recibir
  301. Hay que cambiarlo a la URL nueva o seguir la redirección.
- No hace falta ningún secreto: el script no pide ni guarda credenciales.

Detalle completo en `05_Laboratorio/TLS_Dashboard_Local.md`.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 7.*
