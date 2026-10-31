# Diagrama de Componentes — Software NetEnforcer

Ubicación: `02_Arquitectura_Diseno/Diagramas_Arquitectura/Diagrama_Componentes_Software_NetEnforcer.md`
Estado del repositorio: 31-10-2026 (ambiente PRD, `netenforcer-lab`).

![Diagrama de componentes](Diagrama_Componentes_Software_NetEnforcer.png)

Versión para la comisión: `NetEnforcer_Diagrama_Comision_16x9.png`.

## 1. Componentes

| Grupo | Componente | Detalle |
|---|---|---|
| Cliente | Dashboard NOC | React 19 + Vite, publicado con nginx; nginx reenvía `/api` a la API |
| API | `dashboard/` | FastAPI en `127.0.0.1:8000` (systemd `netenforcer-api`): devices, diff, attribution, topology, sot, change-control, rollback; login Argon2 + MFA TOTP, usuarios y roles |
| Motor | `pipeline/` | cron cada 5 min (`netenforcer-pipeline-ec2.sh`): sync SoT → extract → diff → atribución |
| Motor | `extractor/` | Nornir + Netmiko/NAPALM; `docker exec` para FRR, iptables y switches L2; Meraki Dashboard API |
| Motor | `diff_engine/` | normalize, LCS, classify; `meraki_devices` separa MX/MS por serial |
| Motor | `atribucion/` | cruza el drift con syslog AAA (FreeRADIUS) y con el change log de Meraki (`configurationChanges`) |
| Motor | `sot/` y `remediacion/` | acciones manuales desde el dashboard: `promote` (cambio aprobado → Git) y `rollback` (SoT → equipo) |
| Motor | `alertas/` | previsto (Slack / Teams), sin implementar |
| Persistencia | Estado local | clon de la SoT, extracts y resultados JSON en la EC2 |
| Persistencia | `db-sot` | PostgreSQL 16 en el lab: historial de control de cambios (promote / rollback) y tablas de usuarios |
| Lab | Containerlab | r1–r4, sw1, isp1, isp2 (FRR 10), fw1 (iptables), hosts, FreeRADIUS, syslog-ng, db-sot |
| Externo | GitHub | SoT en `04_Source_of_Truth/` (rama `main` = PRD, `qa/sot` = QA); GitHub Actions con black, flake8 y pytest (cobertura mínima 80 %) |
| Externo | Cisco Meraki | MX100 y MS120 del cliente; lectura y rollback por Dashboard API; túnel IPsec IKEv2 (strongSwan) entre la EC2 y el MX |

## 2. Rollback (remediación manual)

- FRR: reaplica la SoT con `docker exec` + `vtysh -b`; los secretos (`${OSPF_KEY}`, `${BGP_PASSWORD}`) se renderizan desde `/etc/netenforcer/secretos.env`.
- fw1: reaplica las reglas iptables de la SoT.
- Meraki: `PUT` de puertos MS (`switch-port`), puertos LAN del MX (`mx-port`) y reglas de firewall L3.
- Después del rollback se ejecuta extract + diff para verificar; cada acción queda registrada en `db-sot`.

## 3. Límites del alcance

- El rollback es manual (lo inicia el operador desde el dashboard); no hay remediación automática.
- Las alertas a Slack / Teams están previstas, no implementadas.
- La autenticación del dashboard usa usuarios locales (Argon2 + MFA); el proveedor RADIUS está reservado y todavía no concede acceso.
- La red evaluada es un laboratorio virtualizado más la infraestructura Meraki del cliente; no se interviene producción.
- QA (`netenforcer-sandbox`) usa la misma arquitectura con SoT en la rama `qa/sot` y una topología HA (isp1/isp2, fwa/fwb, acc1–acc3).
- GitHub Actions solo valida el código; la detección de drift la ejecuta el pipeline en la EC2.

## 4. Narrativa para el informe final

El diagrama muestra los componentes de software de NetEnforcer en el ambiente PRD. GitHub contiene la Fuente de Verdad (`04_Source_of_Truth/`) y el código, que GitHub Actions valida en cada cambio. En la EC2 `netenforcer-lab`, un cron ejecuta cada 5 minutos el pipeline: sincroniza la SoT, extrae la configuración real del laboratorio Containerlab (FRR, iptables) y de los equipos Meraki del cliente, la compara con la configuración aprobada mediante un motor de diferencias propio (normalización, LCS y clasificación) y atribuye cada desviación cruzándola con los registros AAA de FreeRADIUS y con el change log de Meraki. Los resultados se exponen por una API FastAPI a un dashboard NOC con login y MFA. Ante un drift, el operador decide desde el dashboard: incorpora el cambio a la SoT (`promote`) o devuelve el equipo a la configuración aprobada (`rollback`); ambas acciones quedan registradas en PostgreSQL como control de cambios. Las alertas a Slack / Teams se muestran como trabajo futuro.
