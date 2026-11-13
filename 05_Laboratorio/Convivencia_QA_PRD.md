# Convivencia de QA y PRD con una sola infraestructura Meraki

> Versión 1.0 — 23/10/2026 — R4 (Giovanni Borzone), acordado en la reunión de equipo del 22/10.
> Versión 1.1 — 25/10/2026 — SoT de QA en la rama `qa/sot` y topología HA propia de QA.

## 1. Objetivo

El proyecto tiene dos ambientes en AWS (Amazon Web Services):

| Ambiente | EC2 (Elastic Compute Cloud) | Uso |
|---|---|---|
| PRD (Producción) | `netenforcer-lab` (`i-074bb42f940068d89`) | Laboratorio Productivo, dashboard NOC (Network Operations Center) y demo |
| QA (Quality Assurance, pruebas) | `netenforcer-sandbox` (`i-030df5c146b501406`) | Pruebas, auditorías y drift (desvío de configuración) antes de PRD |

Los dos deben ser una **réplica idéntica en equipos y funcionalidad** y poder **funcionar al mismo
tiempo y de forma independiente**, aunque la infraestructura Meraki en las instalaciones del cliente
(on-premise: 2 MX100 y 2 MS120 en el DC = centro de datos de AFP UNO) es una sola.

## 2. Cómo se construyó QA

1. Se respaldaron las dos EC2 como AMI (Amazon Machine Image) el 23/10/2026.
2. El disco de QA es un **clon del disco del lab** (topología Containerlab con módulo AAA =
   Authentication, Authorization and Accounting, servicios de arranque, SoT = Source of Truth,
   motor, API y dashboard), **cifrado** con la clave administrada de EBS (Elastic Block Store).
3. En el clon se cambió solo lo que identifica a la instancia: nombre del equipo, identificador de
   máquina, túnel IPsec (Internet Protocol Security) propio y la marca `NETENFORCER_AMBIENTE=qa`
   en `.env`. Se quitó la identidad de Tailscale (no se usa en QA).
4. El disco antiguo de QA y el disco antiguo del lab (sin cifrar) quedan guardados para revertir.

## 3. Reglas de convivencia

| Tema | PRD (lab) | QA (sandbox) |
|---|---|---|
| Lectura de Meraki (Dashboard API) | Clave del equipo | **La misma clave del equipo** (acuerdo del 22/10) |
| Par VPN (Virtual Private Network) en el MX | `netenforcer-lab-ec2`, subredes 172.20.20.0/24 y 10.10.1.0/24 | `netenforcer-sandbox-qa`, **solo 172.21.20.0/24**, clave propia |
| Red de Containerlab | 172.20.20.0/24 | 172.20.20.0/24 (idéntica), **traducida** a 172.21.20.0/24 al salir por el túnel (NETMAP) |
| Grupo de seguridad (SG = Security Group) | `security-netenforcer` | `security-netenforcer-qa`: solo UDP 500/4500 desde la WAN (Wide Area Network) del MX |
| Dashboard | Puerto 80 de su IP elástica (pendiente HTTPS, ver mensaje a Isidora) | **No se publica**: se abre por túnel SSM (Systems Manager) con `abrir-api-sandbox.ps1` |
| SoT (Source of Truth) | Rama `main` de GitHub | **Rama `qa/sot` de GitHub** (desde el 24/10; mismo sincronizador, con `NETENFORCER_GIT_BRANCH=qa/sot` en `.env`) |

La traducción (NETMAP) permite que las dos instancias usen internamente las mismas direcciones y
que el MX las distinga: lo que viene de 172.20.20.x del lab llega tal cual; lo que viene de QA
llega como 172.21.20.x. Así los dos túneles quedan arriba al mismo tiempo sin botarse.

Archivos: `Scripts_Setup/netenforcer-qa-netmap.sh` y `netenforcer-qa-netmap.service` (solo QA) y
las plantillas `swanctl-meraki-lab.conf` y `swanctl-meraki-sandbox.conf` (la clave real va solo en
la EC2).

### SoT y topología de QA (desde el 24/10/2026)

- **QA ya no es réplica del lab en topología:** desde el 24/10 prueba la propuesta de alta
  disponibilidad (HA = High Availability): isp1/isp2, fwa/fwb, r1–r4 y acc1–acc3. Es intencional;
  no se "corrige" con la topología ni con la SoT de `main`.
- **La SoT de QA es la rama `qa/sot`:**
  <https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/tree/qa/sot/04_Source_of_Truth>.
  Todo el equipo revisa QA contra esa rama; PRD sigue `main`.
- Cambios en QA: se coordinan antes con R4 (Giovanni). Pasar algo de QA a PRD (`qa/sot` → `main`)
  requiere acuerdo del equipo.

### Estado al 23/10/2026

- PRD: túnel arriba. QA: el MX responde *AUTH_FAILED* al par de QA; en revisión. Mientras tanto,
  QA funciona igual, porque el motor y el dashboard leen Meraki por la Dashboard API; solo falta
  el acceso por el túnel a las VLAN del MX.
- **Cada cambio en los pares VPN del MX (API `thirdPartyVPNPeers`) reinicia todos los túneles.**
  Por eso los dos túneles tienen `close_action = start` (se reconectan solos) y todo cambio en los
  pares se avisa al equipo antes.
- Las escrituras en Meraki se hacen solo con la clave de API personal de quien hace el cambio, para
  que el registro de cambios de Meraki muestre a la persona correcta.

### Límite de la API de Meraki

La organización admite unas 10 solicitudes por segundo **entre las dos instancias**. El pipeline
de cada una corre cada 5 minutos; si se agregan consultas, se reparten entre QA y PRD y se
reintenta ante el código 429.

## 4. Cómo revertir

| Cambio | Reversión |
|---|---|
| Disco de QA | Apagar QA, conectar `vol-0600a746129610338` (antiguo) como `/dev/sda1` |
| Disco del lab | Apagar el lab, conectar `vol-00bc848833f368d85` (antiguo) como `/dev/sda1` |
| Par VPN de QA en Meraki | Respaldo en `/root/meraki-vpn-peers-antes-2026-10-23.json` de QA (solo root) |
| SG de QA | Volver a asignar `security-netenforcer` a la sandbox |
| Todo | Restaurar desde las AMI del 23/10/2026 |

Los discos y AMI antiguos se eliminan solo cuando el equipo confirme que QA y PRD funcionan bien.
