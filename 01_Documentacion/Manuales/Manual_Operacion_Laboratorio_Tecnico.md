# Manual de operación del laboratorio NetEnforcer — versión técnica

> **Versión:** 1.1 (borrador) — 03/11/2026 (v1.0: 29/10/2026)
> **Responsable:** María Constanza Bravo (R1, Infraestructura de Red y Laboratorio)
> **Para quién:** integrantes del equipo y quien deba operar el laboratorio sin depender de R1.
> **Fuera de este manual:** claves, contraseñas, tokens e IP públicas. Viven solo en las EC2
> (archivos de root con permisos 600) o se comparten por canal seguro, nunca en Git.

## 1. Qué es el laboratorio

El laboratorio reproduce la red de AFP UNO para que NetEnforcer detecte desvíos de configuración
(drift) contra la SoT (Source of Truth, configuración aprobada en Git). Tiene dos partes:

- **Red simulada en AWS** (Amazon Web Services): routers FRR, firewalls, switches, hosts y servicios
  AAA dentro de Containerlab, en una EC2 (Elastic Compute Cloud).
- **Equipos Meraki reales** en el DC de AFP UNO: par MX100 (warm spare), dos MS120-24 (Perimetral 1
  y 2) y dos AP MR42. NetEnforcer los lee por la Dashboard API de Meraki.

### 1.1 Los dos ambientes

| | PRD (producción) | QA (pruebas) |
|---|---|---|
| EC2 | `netenforcer-lab` (`i-074bb42f940068d89`) | `netenforcer-sandbox` (`i-030df5c146b501406`) |
| Uso | Demo, video y operación productiva | Pruebas, auditorías y drift antes de PRD |
| SoT | Rama `main` | Rama `qa/sot` |
| Topología | `05_Laboratorio/dev/propuesta_ha/lab.clab.yml` (alta disponibilidad) | `05_Laboratorio/dev/propuesta_ha/lab.clab.yml` (alta disponibilidad) |
| Acceso a Meraki | Dashboard API + túnel IPsec al MX | Solo Dashboard API (sin túnel) |
| Dueño de los cambios | Equipo (por PR) | Coordinar antes con R4 (Giovanni) |

Región: `us-east-1`. Red de la VPC: `10.10.1.0/24`. Red de gestión de Containerlab:
`172.20.20.0/24` (existe solo dentro de cada EC2). Diagrama de red:
`02_Arquitectura_Diseno/Diagramas_Red/`. Detalle de la convivencia entre ambientes:
`05_Laboratorio/Convivencia_QA_PRD.md`.

### 1.2 Qué corre en cada EC2

| Componente | Cómo corre | Qué hace |
|---|---|---|
| `netenforcer-lab-boot.service` | systemd, al encender | Redespliega Containerlab, aplica la SoT de FRR, espera OSPF Full y lanza el primer pipeline. Puede tardar hasta 15 min |
| `netenforcer-api.service` | systemd | API FastAPI en `127.0.0.1:8000` (solo local) |
| nginx | systemd | Publica el dashboard NOC y reenvía `/api` a la API |
| Pipeline | cron cada 5 min (`/etc/cron.d/netenforcer-pipeline`) | Extrae, compara con la SoT (diff) y atribuye cambios. Log: `/var/log/netenforcer/pipeline.log` |
| Sincronizador de la SoT | `sync-sot-github-ec2.sh`, antes del pipeline | Trae `04_Source_of_Truth/` desde GitHub (rama según `NETENFORCER_GIT_BRANCH` en `.env`) |
| Túnel IPsec (solo PRD en uso) | strongSwan `swanctl` + `ike-nfq-proxy.service` | Túnel IKEv2 al MX; ver §5 |
| Syslog persistente | `install-syslog-persist-ec2.sh` | Logs AAA en el host, rotación 90 días |

## 2. Reglas de operación

1. **Primero QA, después PRD.** Todo cambio se prueba en la sandbox; pasa a PRD solo con acuerdo
   del equipo.
2. **Nada directo a `main`.** Cada cambio va en una rama propia y entra por PR (Pull Request) con
   la CI (Integración Continua) en verde y cobertura de pruebas de al menos 80 %.
3. **Cada uno con sus credenciales:** su usuario de AWS (con MFA), su clave de API de Meraki y su
   cuenta de GitHub. Así CloudTrail y el registro de cambios de Meraki muestran quién hizo qué.
4. **Coordinar antes de tocar QA** (redesplegar, actualizar código o tocar equipos): avisar a R4.
5. **Cambios en Meraki:** cada cambio en los pares VPN del MX reinicia **todos** los túneles.
   Avisar al equipo antes. La API admite unas 10 solicitudes por segundo entre las dos EC2.
6. **Cambios en FRR o firewalls generan drift.** Si el cambio es intencional, se incorpora a la SoT
   (de común acuerdo con R2) en la rama del ambiente correspondiente.
7. **Apagar las EC2 al terminar** para no gastar créditos de AWS.

## 3. Encender y apagar

Los scripts están en `05_Laboratorio/Scripts_Setup/` y se corren desde PowerShell en el PC.
Por defecto usan el perfil de AWS `cursor` (usuario compartido, en retiro): **pasar siempre el
perfil propio** con `-Profile <tu-perfil>`.

### 3.1 Sandbox (QA)

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
cd 05_Laboratorio\Scripts_Setup
.\levantar-sandbox-completo.ps1 -Profile <tu-perfil>   # EC2 + túneles SSM + dashboard local
.\apagar-sandbox.ps1 -Profile <tu-perfil>              # al terminar
```

`levantar-sandbox-completo.ps1` espera a que SSM esté *Online* y deja abiertas dos ventanas de
túnel: API en `127.0.0.1:8000` y CLI web en `127.0.0.1:17680`. No las cierres mientras trabajas.

### 3.2 Lab (PRD)

```powershell
aws ec2 start-instances --instance-ids i-074bb42f940068d89 --profile <tu-perfil> --region us-east-1
aws ec2 wait instance-running --instance-ids i-074bb42f940068d89 --profile <tu-perfil> --region us-east-1
# ... trabajar ...
aws ec2 stop-instances --instance-ids i-074bb42f940068d89 --profile <tu-perfil> --region us-east-1
```

### 3.3 Ver el estado

```powershell
aws ec2 describe-instances --profile <tu-perfil> --region us-east-1 `
  --instance-ids i-030df5c146b501406 i-074bb42f940068d89 `
  --query "Reservations[].Instances[].[Tags[?Key=='Name']|[0].Value,State.Name]" --output table
```

Después de encender, **esperar a que termine `netenforcer-lab-boot`** (hasta 15 min) antes de
revisar el dashboard: mientras corre, el pipeline se salta (lock de arranque) y OSPF puede
aparecer en 0.

## 4. Cómo entrar

No hay SSH desde Internet (puerto 22 cerrado en el grupo de seguridad). Todo el acceso es por
**SSM** (AWS Systems Manager) con el usuario IAM propio.

| Para | Cómo |
|---|---|
| Consola de la EC2 | `aws ssm start-session --target <id-instancia> --profile <tu-perfil> --region us-east-1` |
| API (`/docs`) | `.\abrir-api-sandbox.ps1` o `.\abrir-api-lab.ps1` → `http://127.0.0.1:8000/docs` |
| CLI web de los equipos | `.\abrir-cli-web-sandbox.ps1` o `.\abrir-cli-web-lab.ps1 -Nodo r1` → `http://127.0.0.1:17680/<nodo>/` |
| Dashboard NOC | PRD: navegador a la IP elástica del lab (se comparte por canal del equipo). QA: HTTPS con usuario propio, solo mientras esté habilitado |

Los túneles del lab y de la sandbox usan **los mismos puertos locales** (8000 y 17680): no abrir
los dos a la vez.

## 5. Túnel IPsec con Meraki (PRD)

### 5.1 Cómo funciona

- strongSwan (IKEv2, `swanctl`) en la EC2 se conecta al **MX100 primario** del par HA.
  Configuración: `/etc/swanctl/conf.d/meraki-mx.conf` (plantilla sin clave en
  `Scripts_Setup/swanctl-meraki-lab.conf`; la clave PSK solo en la EC2).
- El MX está detrás de **doble NAT** (router del sitio → WAN del MX). El router del sitio reenvía
  UDP 500/4500 al MX, y `ike-nfq-proxy.service` corrige la diferencia de puertos IKE entre
  strongSwan y Meraki.
- `netenforcer-peer-ip` (timer cada 2 min) consulta la API de Meraki y actualiza la IP pública
  del MX en strongSwan si cambia.
- `netenforcer-vpn-routes` crea la interfaz `ipsec0` (XFRM, `if_id 42`) y las rutas a las redes
  del sitio: `192.168.128.0/24` (VLAN 1 Default) y `192.168.100.0/24` (VLAN 100 Gestión).
- La conexión usa `close_action = start` y `keyingtries = 0`: se reconecta sola y no deja de
  reintentar.
- **QA no usa túnel:** el motor de la sandbox lee Meraki solo por la API. Su servicio de túnel
  sigue habilitado al arranque, por lo que puede intentar conectarse al encender; si eso choca con
  el túnel del lab, coordinar con R4 para deshabilitarlo.

### 5.2 Cómo verificarlo (en la EC2, por SSM)

```bash
systemctl is-active strongswan-starter ike-nfq-proxy   # ambos "active"
sudo swanctl --list-sas            # debe mostrar meraki-mx ESTABLISHED y un CHILD_SA INSTALLED
ip route | grep ipsec0             # rutas a 192.168.128.0/24 y 192.168.100.0/24
journalctl -u netenforcer-peer-ip -n 5   # no debe decir "usando fallback"
ping -c 3 192.168.100.1            # tráfico real por el túnel
```

En Meraki: *Security & SD-WAN → Site-to-site VPN* muestra el estado del par
`netenforcer-lab-ec2`, y el registro de eventos indica los bytes de cada CHILD_SA.

## 6. Verificaciones de rutina

| Qué | Comando (en la EC2) | Resultado esperado |
|---|---|---|
| Arranque terminado | `systemctl status netenforcer-lab-boot` | `active (exited)` sin error |
| Contenedores | `sudo containerlab inspect --all` | Todos `running` |
| OSPF | `sudo docker exec clab-netenforcer-dev-r1 vtysh -c "show ip ospf neighbor"` | Vecinos en `Full` |
| API | `curl -s 127.0.0.1:8000/api/topology \| head -c 300` | JSON con `summary` |
| Pipeline | `tail -n 20 /var/log/netenforcer/pipeline.log` | Corridas cada 5 min sin error |
| SoT al día | `sudo bash /opt/netenforcer/sync-sot-github-ec2.sh` | Trae la rama del ambiente (`main` o `qa/sot`) y lista los archivos de `frr/` y `fw1/` |
| Dashboard | Abrir el NOC | Equipos arriba y drift solo donde corresponde |

## 7. Problemas frecuentes

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| OSPF en 0 y contenedores sin `eth1` tras encender | Containerlab arrancó sin redesplegar los enlaces | Esperar a `netenforcer-lab-boot`; si falló: `sudo bash /opt/netenforcer/lab-boot-redeploy-ec2.sh` |
| FRR no levanta tras un redeploy (*pid-lock*) | Daemons reiniciados dos veces | Corregido en el script de despliegue (PR #28); usar el script, no reiniciar FRR a mano |
| fw1 pierde el enlace con RADIUS tras redesplegar | El despliegue reinicia el contenedor de RADIUS | `harden-radius-ec2.sh` recrea el enlace y repone las IP de fw1 `eth3` y radius `eth1` desde `netns-addr.conf` (PR #154). Si faltan: `sudo bash /opt/netenforcer/harden-radius-ec2.sh` |
| El túnel cae y no vuelve | Cambio en los pares VPN del MX, o MX de respaldo activo | Revisar §5.2; confirmar en Meraki cuál MX es el primario activo; `sudo swanctl --initiate --child <child>` |
| `swanctl` descarta la configuración (*invalid value for: auth*) | Bloques `local { ... }` / `remote { ... }` escritos en una línea | Usar la forma multilínea de la plantilla del repo |
| `netenforcer-peer-ip` siempre dice "usando fallback" | Versión antigua del script | Instalar la versión corregida de `actualizar-ip-peer-meraki-ec2.sh` |
| Túnel IKE arriba pero no pasa tráfico (0 bytes) | Reenvío UDP 4500 del sitio o proxy IKE. **Al 03/11** el túnel está `ESTABLISHED` y Meraki lo ve *reachable*; falta la prueba de tráfico real desde un equipo detrás del MX (con R3) | No cambiar pares VPN sin coordinar; registrar hallazgos en el buzón de R1 |
| Pipeline con error 429 | Límite de la API de Meraki compartido entre QA y PRD | El cliente reintenta solo; no agregar consultas sin repartirlas |
| Dashboard en "CONECTANDO…" o topología incompleta | API caída o boot aún en curso | `systemctl status netenforcer-api`; esperar el boot; avisar a R2 si persiste |
| No abre `127.0.0.1:8000` | Túnel SSM cerrado u ocupado por el otro ambiente | Cerrar el otro túnel y volver a abrir el script |

## 8. Antes de cerrar la sesión

1. Si hiciste cambios intencionales, confirma que estén en una rama con su PR.
2. Anota lo hecho en `09_Planificacion/BITACORA.md` y, si afecta a otros, deja un mensaje en su buzón
   (`09_Planificacion/Mensajes_Equipo/`).
3. Apaga las EC2 que encendiste (§3), salvo acuerdo distinto (por ejemplo, una auditoría en curso).
4. Cierra las ventanas de túnel SSM.

## 9. Referencias

- `05_Laboratorio/Convivencia_QA_PRD.md` — reglas QA/PRD, NETMAP y reversión.
- `05_Laboratorio/Scripts_Setup/` — scripts de instalación, arranque y túnel.
- `05_Laboratorio/dev/` — topologías Containerlab (PRD y propuesta HA de QA).
- `04_Source_of_Truth/` y rama `qa/sot` — configuración aprobada por ambiente.
- `02_Arquitectura_Diseno/Diagramas_Red/` — diagramas de red.

**Siglas:** AAA = Authentication, Authorization and Accounting · AP = Access Point · CI = Integración
Continua · DC = Data Center · EC2 = Elastic Compute Cloud · FRR = Free Range Routing · HA = alta
disponibilidad · IKE = Internet Key Exchange · IPsec = Internet Protocol Security · MFA = verificación
en dos pasos · NAT = Network Address Translation · NOC = Network Operations Center · OSPF = Open Shortest
Path First · PR = Pull Request · PSK = clave precompartida · SoT = Source of Truth · SSM = AWS Systems
Manager · VPC = Virtual Private Cloud
