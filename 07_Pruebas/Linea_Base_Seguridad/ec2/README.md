# Cambios de las EC2 del lab (fuera del código de la aplicación)

Piezas que R4 aplicó primero en la sandbox (QA = Quality Assurance, ambiente de pruebas) desde el
24-10-2026 y que desde el paso QA→PRD (`09_Planificacion/CHECKLIST_QA_A_PRD.md`, fase B) viven
también en el lab (PRD = producción). Hasta el 05-11-2026 esta carpeta se llamaba `qa_ec2/`, y
el script HTTPS, `https-qa.sh`. Ningún archivo contiene secretos: los certificados, las claves TLS y
las variables `AUTH_*` del login existen solo en la EC2.

| Archivo | Se instala en | Para qué |
|---|---|---|
| `https-noc.sh` | `/opt/netenforcer/dashboard/https-noc.sh` | NOC solo por HTTPS con inicio de sesión (control A2). Usa el certificado de Let's Encrypt si existe (DSH-06); si no, el autofirmado. `bind-dashboard.sh` lo dejaba en HTTP en cada arranque |
| `netenforcer-dashboard.service.d/https-noc.conf` | `/etc/systemd/system/netenforcer-dashboard.service.d/` | Llama a `https-noc.sh` después de `bind-dashboard.sh` (`ExecStartPost`) |
| `pipeline-con-candado.sh` | `/opt/netenforcer/pipeline-con-candado.sh` | Un solo pipeline a la vez (`flock`): evita corridas acumuladas que saturaban la API de Meraki |
| `netenforcer-lab-boot.service.d/pipeline-candado.conf` | `/etc/systemd/system/netenforcer-lab-boot.service.d/` | El arranque usa el pipeline con candado (`PIPELINE_SH`) |
| `netenforcer-lab-boot.service.d/sot-ha.conf` | `/etc/systemd/system/netenforcer-lab-boot.service.d/` | El arranque despliega la SoT de la topología HA (`SOT_FRR=…/propuesta_ha/frr`). **Sin él, el despliegue usa `/opt/netenforcer/lab/sot/frr` y fw1 arranca sin la línea base** (ver `../fw1/PERSISTENCIA.md`) |
| (cron) | `/etc/cron.d/netenforcer-pipeline` | La línea `*/5` apunta a `pipeline-con-candado.sh` |

## Instalar o migrar el HTTPS del NOC

Desde el repo en la EC2 (sirve para instalar de cero y para migrar desde `https-qa.sh`):

```bash
sudo bash /opt/netenforcer/app/05_Laboratorio/Scripts_Setup/ensure-https-noc-ec2.sh
```

Antes de tocar nada deja un respaldo en `/root/respaldo-https-noc-<fecha>/` y la reversión
`/root/rollback-https-noc.sh`. Instala `https-noc.sh` y su override, quita `https-qa.sh` y
`https-qa.conf`, y cambia la llamada en `bind-dashboard.sh`. En PRD, solo con acuerdo del equipo.

`bind-dashboard.sh` (y `publicar-dashboard-ec2.sh`) llaman a `https-noc.sh` al final si existe,
para que un bind manual no deje el NOC otra vez en HTTP. Mientras una EC2 no se migre, siguen
usando `https-qa.sh`.

## Certificado de una CA reconocida (Let's Encrypt, gratuito) — DSH-06

Un certificado de una CA (Certificate Authority, autoridad certificadora) reconocida se emite para
un **nombre**, no para una IP. Pasos (R3, en la EC2 del lab, como root):

1. **Nombre gratuito:** crear un subdominio en [DuckDNS](https://www.duckdns.org) (por ejemplo
   `netenforcer-noc.duckdns.org`) que apunte a la IP elástica del lab. Comprobar con
   `getent hosts <nombre>`. El token de DuckDNS es un secreto: no va a Git (la IP elástica no
   cambia, así que no hace falta el actualizador).
2. **Nombre en el `.env`:** agregar `NOC_DOMINIO=<nombre>` en `/opt/netenforcer/app/.env` y correr
   `https-noc.sh`: nginx atiende `/.well-known/acme-challenge/` por el puerto 80 (lo demás sigue
   redirigiendo a HTTPS).
3. **Emitir:** `apt-get install -y certbot` y luego
   `certbot certonly --webroot -w /var/www/certbot -d <nombre> -m <correo del equipo> --agree-tos -n`.
   El grupo de seguridad **y el firewall de host** (`netenforcer-host-fw.sh`, EC2-09) deben
   permitir el puerto 80 desde internet (Let's Encrypt valida desde varios lugares). Antes de emitir,
   probar con `--dry-run` (servidor de pruebas, no gasta el límite de solicitudes).
4. **Usarlo:** correr `https-noc.sh`; la última línea debe decir `certificado: letsencrypt`.
5. **Renovación automática:** el temporizador `certbot.timer` renueva solo; para que nginx tome el
   certificado nuevo: `echo 'systemctl reload nginx' > /etc/letsencrypt/renewal-hooks/deploy/nginx.sh`
   y `chmod 755` a ese archivo. Probar con `certbot renew --dry-run`.
6. **Verificar:** `curl -sI https://<nombre>/` **sin `-k`** responde (si el certificado no fuera
   válido, curl fallaría). Avisar a R4 el nombre: la consola entra al NOC por él (`noc.dominio` en
   su configuración) y la auditoría mide DSH-06.

## Verificar

- `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1/` → `301`
- `curl -sk -o /dev/null -w '%{http_code}' https://127.0.0.1/api/devices` → `401` sin sesión
  (desde el 31-10 el login del NOC reemplaza a `auth_basic`; la página y `login.html` responden 200)
- `systemctl show netenforcer-lab-boot -p Environment` → incluye `SOT_FRR=…/propuesta_ha/frr`
- Pre-auditoría (consola R4, opción 4): A2 ✅, M7 ✅ y la SoT de la topología ✅ después de un
  reinicio. Auditoría formal: EC2-04 ✅ y DSH-06 ✅ con el certificado de Let's Encrypt.

## Revertir

- HTTPS: `/root/rollback-https-noc.sh` (lo deja `ensure-https-noc-ec2.sh`). En QA siguen
  `/root/rollback-https-boot.sh` y `/root/rollback-https-aaa.sh` de la instalación original.
- `/root/rollback-pipeline-candado.sh`.
- Cliente Meraki del motor: `/root/rollback-meraki-cliente.sh`.

Diseño completo del uso de la API de Meraki: [`../MERAKI_API.md`](../MERAKI_API.md).
