# Cambios de la EC2 de QA (fuera del código de la aplicación)

Piezas que R4 aplicó en la sandbox (QA = Quality Assurance, ambiente de pruebas) desde el
24-10-2026 y que viven en la EC2. Se versionan aquí para llevarlas a PRD (producción, el lab) en el
paso QA→PRD (`09_Planificacion/CHECKLIST_QA_A_PRD.md`, fase B). Al 01-11-2026 **en PRD no se
aplicó nada**. Ningún archivo contiene secretos: el certificado, la clave TLS y las variables
`AUTH_*` del login existen solo en la EC2.

| Archivo | Se instala en | Para qué |
|---|---|---|
| `https-qa.sh` | `/opt/netenforcer/dashboard/https-qa.sh` | Dashboard solo por HTTPS con inicio de sesión (control A2). `bind-dashboard.sh` lo dejaba en HTTP en cada arranque |
| `netenforcer-dashboard.service.d/https-qa.conf` | `/etc/systemd/system/netenforcer-dashboard.service.d/` | Llama a `https-qa.sh` después de `bind-dashboard.sh` (`ExecStartPost`) |
| `pipeline-con-candado.sh` | `/opt/netenforcer/pipeline-con-candado.sh` | Un solo pipeline a la vez (`flock`): evita corridas acumuladas que saturaban la API de Meraki |
| `netenforcer-lab-boot.service.d/pipeline-candado.conf` | `/etc/systemd/system/netenforcer-lab-boot.service.d/` | El arranque usa el pipeline con candado (`PIPELINE_SH`) |
| `netenforcer-lab-boot.service.d/sot-ha.conf` | `/etc/systemd/system/netenforcer-lab-boot.service.d/` | El arranque despliega la SoT de la topología HA (`SOT_FRR=…/propuesta_ha/frr`). **Sin él, el despliegue usa `/opt/netenforcer/lab/sot/frr` y fw1 arranca sin la línea base** (ver `../fw1/PERSISTENCIA.md`). En QA está como `override.conf` desde el 24-10 |
| (cron) | `/etc/cron.d/netenforcer-pipeline` | La línea `*/5` apunta a `pipeline-con-candado.sh` |

## Instalar (QA ya lo tiene; en PRD, durante la fase B del paso QA→PRD)

Atajo R2 (T6): desde el repo en la EC2:

```bash
sudo bash /opt/netenforcer/app/05_Laboratorio/Scripts_Setup/ensure-https-qa-ec2.sh
```

Manual (equivalente):

```bash
sudo install -m 750 https-qa.sh /opt/netenforcer/dashboard/https-qa.sh
sudo install -m 755 pipeline-con-candado.sh /opt/netenforcer/pipeline-con-candado.sh
sudo cp -r netenforcer-dashboard.service.d netenforcer-lab-boot.service.d /etc/systemd/system/
sudo sed -i 's|/opt/netenforcer/netenforcer-pipeline-ec2.sh|/opt/netenforcer/pipeline-con-candado.sh|' /etc/cron.d/netenforcer-pipeline
sudo systemctl daemon-reload && sudo systemctl restart netenforcer-dashboard
```

`bind-dashboard.sh` (y `publicar-dashboard-ec2.sh`) también llaman a `https-qa.sh` al
final si el script existe, para que un bind manual no deje el NOC otra vez en HTTP.

En PRD el certificado debe ser de una CA (Certificate Authority, autoridad certificadora) real, no
autofirmado.

## Verificar

- `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1/` → `301`
- `curl -sk -o /dev/null -w '%{http_code}' https://127.0.0.1/api/devices` → `401` sin sesión
  (desde el 31-10 el login del NOC reemplaza a `auth_basic`; la página y `login.html` responden 200)
- `systemctl show netenforcer-lab-boot -p Environment` → incluye `SOT_FRR=…/propuesta_ha/frr`
- Pre-auditoría (consola R4, opción 4): A2 ✅, M7 ✅ y la SoT de la topología ✅ después de un
  reinicio.

## Revertir (en la EC2 de QA)

- `/root/rollback-https-boot.sh` (y, si se quiere volver a HTTP sin inicio de sesión,
  `/root/rollback-https-aaa.sh`).
- `/root/rollback-pipeline-candado.sh`.
- Cliente Meraki del motor: `/root/rollback-meraki-cliente.sh`.

Diseño completo del uso de la API de Meraki: [`../MERAKI_API.md`](../MERAKI_API.md).
