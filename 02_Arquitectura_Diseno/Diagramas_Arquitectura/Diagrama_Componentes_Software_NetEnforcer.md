# Diagrama de Componentes — Software NetEnforcer

Ubicación: `02_Arquitectura_Diseno/Diagramas_Arquitectura/Diagrama_Componentes_Software_NetEnforcer.md`
Estado del repositorio: 11-11-2026 (ambiente PRD `netenforcer-lab`, topología HA desde el promote A2, PR #130; SoT de PRD en la rama `prd/sot` desde el PR #188).

![Diagrama de componentes](Diagrama_Componentes_Software_NetEnforcer.png)

Versión para la comisión: `NetEnforcer_Diagrama_Comision_16x9.png`.

## 1. Componentes

| Grupo | Componente | Detalle |
|---|---|---|
| Cliente | Dashboard NOC | React 19 + Vite, publicado con nginx (HTTPS); nginx reenvía `/api` a la API |
| API | `dashboard/` | FastAPI en `127.0.0.1:8000` (systemd `netenforcer-api`): devices, diff, attribution, topology, sot, change-control, rollback; login Argon2 + MFA TOTP para todos los roles, sesión de 8 h, segundo MFA para actualizar la SoT y eventos de auditoría en `db-sot`; roles lector, auditor, operador y administrador |
| Motor | `pipeline/` | cron cada 5 min (`netenforcer-pipeline-ec2.sh`): sync SoT → extract → diff → atribución; `boot_guard` no corre el ciclo ni marca `labReady` mientras el lab arranca o si el arranque falló |
| Motor | `extractor/` | Nornir; `docker exec` para FRR, iptables y switches L2 (bridge Linux); Meraki Dashboard API |
| Motor | `diff_engine/` | normalize, LCS, classify; `meraki_devices` separa MX/MS por serial |
| Motor | `atribucion/` | cruza el drift con syslog AAA por usuario (FreeRADIUS, `device-auth` / `device-config`) y con el change log de Meraki (`configurationChanges`) |
| Motor | `sot/` y `remediacion/` | acciones manuales desde el dashboard: actualizar SoT / `promote` (solo administrador con segundo MFA; commit en `prd/sot`, que pasa a `main` por PR) y `rollback` (operador, SoT → equipo) |
| Motor | `alertas/` | notificación por webhook (OE4), prevista y sin implementar |
| Persistencia | Estado local | clon de la SoT, extracts y resultados JSON en la EC2 |
| Persistencia | `db-sot` | PostgreSQL 16 en el lab: historial de control de cambios (promote / rollback), usuarios, eventos, revisiones y evidencia de auditoría |
| Lab | Containerlab (HA) | isp1, isp2, r1–r4 (FRR 10, VRRP en r3/r4), fw1, fwa, fwb (iptables), acc1–acc3 y sw-transito-aaa (L2), hosts, FreeRADIUS, syslog-ng, db-sot |
| Acceso | Técnico de red | CLI web (ttyd) y `ne-acceso` en la EC2: login RADIUS con usuario personal antes de abrir la consola del equipo; cada línea cambiada queda en syslog con el usuario (AAA-03). El arranque del lab aplica la SoT del NOC |
| Externo | GitHub | código y SoT aprobada en `main`; SoT de PRD en `prd/sot` (pasa a `main` por PR); `qa/sot` = QA; GitHub Actions con black, flake8 y pytest (cobertura mínima 80 %) |
| Externo | Cisco Meraki | Sitio AFP UNO: 2 MX100 en HA y 2 MS120; lectura y rollback por Dashboard API; túnel IPsec IKEv2 (strongSwan) solo entre la EC2 PRD y el MX |

## 2. Rollback (remediación manual)

- FRR: reaplica la SoT con `docker exec` + `vtysh -b`; los secretos (`${OSPF_KEY}`, `${BGP_PASSWORD}`) se renderizan desde `/etc/netenforcer/secretos.env`.
- fw1, fwa y fwb: reaplica las reglas iptables de la SoT.
- Switches L2 (acc1–acc3, sw-transito-aaa): reaplica el bridge con `docker exec` + `ip link` / sysfs, sin tocar `eth0`.
- Meraki: `PUT` de puertos MS (`switch-port`), puertos LAN del MX (`mx-port`), nombres de VLAN y reglas de firewall L3 y L7. La CLI ofrece `netenforcer rollback-meraki --simular` para ver el plan sin escribir.
- El operador debe escribir una nota y confirmar el equipo antes de aplicar.
- Después del rollback se ejecuta extract + diff para verificar; cada acción queda registrada en `db-sot`.

## 3. Límites del alcance

- El rollback es manual (lo inicia el operador desde el dashboard); no hay remediación automática.
- Actualizar SoT: MFA → revisar la solicitud → bitácora → segundo MFA, solo administrador (DSH-04 implementado).
- La notificación por webhook (OE4) está prevista, no implementada.
- La autenticación del dashboard usa usuarios locales (Argon2 + MFA); el proveedor RADIUS del dashboard está reservado. El acceso a los equipos del lab sí pasa por RADIUS.
- Un cambio hecho con `docker exec` (sin RADIUS) se detecta igual, pero queda «No identificado» en la atribución.
- La red evaluada es un laboratorio virtualizado más la infraestructura Meraki del cliente; no se interviene producción.
- QA (`netenforcer-sandbox`) usa la misma pila con SoT en la rama `qa/sot` y se conecta a Meraki solo por Dashboard API (sin túnel IPsec, plan C). Solo PRD usa el túnel.
- GitHub Actions solo valida el código; la detección de drift la ejecuta el pipeline en la EC2.

## 4. Narrativa para el informe final

El diagrama muestra los componentes de software de NetEnforcer en el ambiente PRD. GitHub contiene la Fuente de Verdad (`04_Source_of_Truth/`) y el código, que GitHub Actions valida en cada cambio. En la EC2 `netenforcer-lab`, un cron ejecuta cada 5 minutos el pipeline: sincroniza la SoT, extrae la configuración real del laboratorio Containerlab en topología de alta disponibilidad (FRR, iptables y switches L2) y de los equipos Meraki del sitio AFP UNO, la compara con la configuración aprobada mediante un motor de diferencias propio (normalización, LCS y clasificación) y atribuye cada desviación cruzándola con los registros AAA de FreeRADIUS y con el change log de Meraki. Los resultados se exponen por una API FastAPI a un dashboard NOC con HTTPS, MFA y cuatro roles. Ante un drift hay dos caminos: el operador devuelve el equipo a la configuración aprobada (`rollback`, con nota y confirmación), o el administrador incorpora el cambio a la SoT tras revisar la solicitud. Ambas acciones quedan registradas en PostgreSQL como expediente de cambios. La notificación por webhook se muestra como trabajo futuro.
