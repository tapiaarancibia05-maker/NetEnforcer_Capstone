# Módulo AAA en el Laboratorio Productivo (PRD) (netenforcer-lab)

Integra en la misma topología Containerlab `netenforcer-dev`:

| Nodo | Mgmt | Rol |
|------|------|-----|
| `fw1` | 172.20.20.50 | Firewall Linux + iptables |
| `radius` | 172.20.20.40 | FreeRADIUS |
| `syslog` | 172.20.20.41 | syslog-ng |
| `host-aaa` | 172.20.20.33 | Cliente no confiable (10.2.10.10) |

El core FRR (`r1`–`r4`, `sw1`, `host1`, `host2`) **no cambia** de direccionamiento.
`r1` gana `eth4` hacia `fw1` (10.2.20.2/24) solo para el segmento AAA.

## Credenciales lab (fuera de Git)

Los passwords y el secret RADIUS **no** van al repositorio (auditoría R4 / `.cursorrules` §7).

```bash
cd 05_Laboratorio/dev/aaa/radius
cp authorize.lab.example authorize.lab
cp clients.lab.conf.example clients.lab.conf
# Editar authorize.lab y clients.lab.conf con valores fuertes y únicos.
```

En la EC2, esos archivos viven en `/opt/netenforcer/lab/aaa/radius/` (no
sincronizar secretos al repo). El script de acceso lee el secreto del cliente
`localhost` dentro del contenedor `radius`: no hace falta exportarlo.

### Usuarios personales

Cada integrante entra con su propio usuario RADIUS (`constanza`, `giovanni`, `isidora`,
`cristian`). `operador1`/`operador2` están **desactivados** (AAA-04, 06/11/2026; script
`radius-desactivar-operadores-ec2.sh`). La clave se genera en el PC de quien la
entrega y a la EC2 solo viaja el hash:

```bash
openssl passwd -6 -stdin <<< 'clave'          # en el PC → $6$...
printf '%s\n' 'constanza $6$...' | sudo bash 05_Laboratorio/Scripts_Setup/radius-usuarios-ec2.sh
```

El script agrega o actualiza cada usuario, respalda `authorize.lab`, lo deja en `644`, reinicia
el contenedor `radius` y restaura el respaldo si FreeRADIUS no queda listo.

## Acceso autenticado a los equipos (EC2 y CLI web)

Todos los equipos del lab se abren con login RADIUS. En la consola de la EC2:

```bash
sudo ne-acceso r1                 # vtysh en r1–r4, isp1/isp2; bash en fwa/fwb; sh en el resto
sudo ne-acceso fw1 --check        # solo valida usuario y clave
NE_USER=operador1 NE_PASS='...' sudo -E ne-acceso r1 --exec "conf t" "..."   # sin consola
NE_USER=operador1 NE_PASS='...' sudo -E ne-acceso fw1 --sh "iptables -L"      # un comando sh
```

`--sh` ejecuta un solo comando `sh` en cualquier equipo (iptables y L2 no tienen vtysh) y deja
las mismas líneas `device-config` que una sesión. El stdin pasa al equipo (por ejemplo,
`ne-acceso fw1 --sh iptables-restore < reglas`) y el código de salida es el del comando. Lo usa
la consola R4 para inyectar y revertir los drift de prueba con el usuario RADIUS de quien prueba
(canal `consola-r4`). La consola no pone la clave en el comando SSM: la EC2 la lee del parámetro
SecureString `/netenforcer/radius/<usuario>`, para lo que el rol necesita
`05_Laboratorio/Scripts_Setup/iam/netenforcer-ec2-radius-clave.json` (solo `ssm:GetParameter`
sobre `/netenforcer/radius/*`).

En la CLI web (`http://127.0.0.1:17680/<equipo>/` por el túnel SSM), cada consola pide
usuario y clave antes de abrir el equipo.

Qué queda en el syslog por cada sesión (`session=` las une):

| Línea | Cuándo |
|---|---|
| `device-auth: login success\|failure user=… host=… session=… canal=… ssm=… iam=… from=<IP>` | Al validar la clave |
| `device-config: config change by=… host=… op=added\|removed line="…"` | Con la sesión abierta, ~10 s después del cambio (`NE_INTERVALO`), una por línea cambiada (máx. 30 por revisión); al salir, lo pendiente |
| `device-auth: logout … changes=N` | Al salir o al cerrar la pestaña |
| `device-auth: origin … session=… from=<IP>` | Minutos después, si CloudTrail aún no tenía la IP al entrar |

**Origen.** Dentro de la EC2 todas las sesiones llegan por el túnel SSM como `127.0.0.1`.
El script identifica la sesión SSM leyendo el proceso `ssm-session-worker` (en la consola es
el proceso padre; en la CLI web es el dueño de la conexión a nginx, cuyo puerto nginx manda
en `X-NE-Puerto` y ttyd entrega en `TTYD_USER`). `ne-origen-ssm.py` busca esa sesión en
CloudTrail y devuelve la IP pública. El rol de la EC2 necesita
`05_Laboratorio/Scripts_Setup/iam/netenforcer-ec2-origen-ssm.json` (solo
`cloudtrail:LookupEvents`):

```bash
aws iam put-role-policy --role-name netenforcer-ec2-ssm --policy-name netenforcer-origen-ssm \
  --policy-document file://05_Laboratorio/Scripts_Setup/iam/netenforcer-ec2-origen-ssm.json
```

Instalar en la EC2 (respaldo en `/opt/netenforcer/backups/login-radius-*`):

```bash
sudo bash 05_Laboratorio/Scripts_Setup/install-login-radius-ec2.sh
```

Límites: un cambio hecho con `docker exec` directo sigue sin usuario (el NOC lo muestra
como no identificado). Si dos personas cambian el mismo equipo a la vez, cada sesión
registra todo lo que cambió mientras estuvo abierta, incluidas líneas de la otra.

## Aplicar baseline fw1 tras redeploy

```bash
sudo docker exec clab-netenforcer-dev-fw1 sh /opt/fw1-baseline-rules.sh
# o copiar script y ejecutar (ver deploy-lab-merged-ec2.sh)
```

## Syslog persistente (host + logrotate 90 días)

Los eventos AAA se guardan también en el host EC2 para no perderlos al
recrear Containerlab (auditoría R4):

| Ruta | Rol |
|------|-----|
| `/opt/netenforcer/lab/syslog/logs/messages` | Log persistente (host) |
| `lab.clab.yml` → `binds` syslog | Monta ese dir en `/var/log` del contenedor |
| `/etc/logrotate.d/netenforcer-syslog` | Rotación diaria, **90** archivos |

```bash
# Instalar/sembrar en la EC2 (sin redeploy obligatorio):
sudo bash 05_Laboratorio/Scripts_Setup/install-syslog-persist-ec2.sh

# Activar el bind en el contenedor (redeploy topología; opcional si ya corre):
sudo bash 05_Laboratorio/Scripts_Setup/install-syslog-persist-ec2.sh --rebind
```

`ne-auth-vtysh.sh` hace dual-write (host + contenedor). La atribución
(`syslog_lab.py`) lee primero el archivo del host.

## Ver syslog

```bash
# Preferido (persistente en host):
sudo grep -E 'device-auth|device-config' /opt/netenforcer/lab/syslog/logs/messages | tail -20

# Dentro del contenedor:
sudo docker exec clab-netenforcer-dev-syslog grep -E 'device-auth|device-config' /var/log/messages | tail -20
```

## Origen

Migrado desde `netenforcer-sandbox` (EC2 separada) el 2026-09-01.
Prefijo contenedores: `clab-netenforcer-dev-*` (mismo Laboratorio Productivo (PRD)).
