# Diagrama de Componentes — Software NetEnforcer

Ubicación: `02_Arquitectura_Diseno/Diagramas_Arquitectura/Diagrama_Componentes_Software_NetEnforcer.md`
Estado del repositorio: 16-11-2026 (ambiente **PRD** `netenforcer-lab` activo; QA sandbox fuera de uso desde 02/11; topología HA `propuesta_ha`; SoT `main` / `prd/sot`; NOC = HTML+JS en nginx, no React).

![Diagrama de componentes](Diagrama_Componentes_Software_NetEnforcer.png)

Versión para la comisión: `NetEnforcer_Diagrama_Comision_16x9.png`.

## 1. Componentes

| Grupo | Componente | Detalle |
|---|---|---|
| Cliente | Dashboard NOC | HTML + JavaScript sin framework (`11_Diseño_Dashboard/NetEnforcer_Dashboard.html`), publicado con nginx (HTTPS); nginx reenvía `/api` a la API FastAPI. El React/Vite de `dashboard-frontend/` se retiró de PRD el 13/10 |
| API | `dashboard/` | FastAPI en `127.0.0.1:8000` (systemd `netenforcer-api`): devices, diff, attribution, topology, sot, change-control, rollback; login Argon2 + MFA TOTP para todos los roles, sesión de 8 h, segundo MFA para actualizar la SoT y eventos de auditoría en `db-sot`; roles lector, auditor, operador y administrador |
| Motor | `pipeline/` | cron cada 5 min (`netenforcer-pipeline-ec2.sh`): sync SoT → extract → diff → atribución; `boot_guard` no corre el ciclo ni marca `labReady` mientras el lab arranca o si el arranque falló |
| Motor | `extractor/` | Nornir; `docker exec` para FRR, iptables y switches L2 (bridge Linux); Meraki Dashboard API |
| Motor | `diff_engine/` | normalize, LCS, classify; `meraki_devices` separa MX/MS por serial |
| Motor | `atribucion/` | cruza el drift con syslog AAA por usuario (FreeRADIUS, `device-auth` / `device-config`) y con el change log de Meraki (`configurationChanges`) |
| Motor | `sot/` y `remediacion/` | acciones manuales desde el dashboard: actualizar SoT / `promote` (solo administrador con segundo MFA; commit en `prd/sot`, que pasa a `main` por PR) y `rollback` (operador, SoT → equipo) |
| Motor | `alertas/` | notificación por webhook (OE4), prevista y sin implementar |
| Persistencia | Estado local | clon de la SoT, extracts y resultados JSON en la EC2 |
| Persistencia | `db-sot` | PostgreSQL 16 detrás de fw1: `audit_events` (NOC), `auth_*` (login/MFA), `change_control_events` / `sot_promote_events` (si hay `SOT_HISTORY_DSN`). Ver `Modelo_Datos/Modelo_Datos_db-sot.md` |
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
- Después del rollback se ejecuta extract + diff para verificar; cada acción queda en `audit_events` (y en `change_control_events` si `SOT_HISTORY_DSN` está definido).

## 3. Límites del alcance

- El rollback es manual (lo inicia el operador desde el dashboard); no hay remediación automática.
- Actualizar SoT: MFA → revisar la solicitud → bitácora → segundo MFA, solo administrador (DSH-04 implementado).
- La notificación por webhook (OE4) está prevista, no implementada.
- La autenticación del dashboard usa usuarios locales (Argon2 + MFA); el proveedor RADIUS del dashboard está reservado. El acceso a los equipos del lab sí pasa por RADIUS (`ne-acceso`).
- Un cambio hecho con `docker exec` (sin RADIUS) se detecta igual, pero queda «No identificado» en la atribución.
- La red evaluada es un laboratorio virtualizado más la infraestructura Meraki del cliente; no se interviene producción.
- **QA (`netenforcer-sandbox`) está fuera de uso** desde el 02/11/2026 (típicamente `stopped`). El trabajo, demos y video son en PRD. Históricamente QA usaba `qa/sot` y solo Dashboard API (sin túnel); el peer VPN de QA en Meraki fue retirado.
- GitHub Actions solo valida el código; la detección de drift la ejecuta el pipeline en la EC2.

## 4. Narrativa para el informe final

El diagrama muestra los componentes de software de NetEnforcer en el ambiente PRD. GitHub contiene la Fuente de Verdad (`04_Source_of_Truth/`) y el código, que GitHub Actions valida en cada cambio. En la EC2 `netenforcer-lab`, un cron ejecuta cada 5 minutos el pipeline: sincroniza la SoT, extrae la configuración real del laboratorio Containerlab en topología de alta disponibilidad (FRR, iptables y switches L2) y de los equipos Meraki del sitio AFP UNO, la compara con la configuración aprobada mediante un motor de diferencias propio (normalización, LCS y clasificación) y atribuye cada desviación cruzándola con los registros AAA de FreeRADIUS y con el change log de Meraki. Los resultados se exponen por una API FastAPI a un dashboard NOC (HTML+JS + nginx) con HTTPS, MFA y cuatro roles. Ante un drift hay dos caminos: el operador devuelve el equipo a la configuración aprobada (`rollback`, con nota y confirmación), o el administrador incorpora el cambio a la SoT tras revisar la solicitud. Ambas acciones quedan en PostgreSQL (`db-sot`, sobre todo `audit_events`). La notificación por webhook se muestra como trabajo futuro.
