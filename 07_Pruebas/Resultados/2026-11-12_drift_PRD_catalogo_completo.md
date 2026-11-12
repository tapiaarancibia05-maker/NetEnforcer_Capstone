# Pruebas de drift en PRD — catálogo completo (12/11/2026)

**Responsable:** Giovanni Borzone (R4). **Entorno:** laboratorio de producción
(PRD = `netenforcer-lab`) y sitio Meraki de AFP UNO (organización `Net_EnforcerDuoc_2`). El ambiente
de pruebas (QA = Quality Assurance, `netenforcer-sandbox`) estaba apagado.
**Catálogo:** `07_Pruebas/Casos_Prueba/drift.yaml` (22 escenarios: 19 con drift esperado y
3 controles negativos). **Herramienta:** consola R4 (`07_Pruebas/Consola_R4`, interfaz web), modo
pipeline forzado, con el protocolo de la Parte E: foto inicial sin drift, respaldo, inyección,
medición en la API (Application Programming Interface) del centro de operaciones de red
(NOC = Network Operations Center), reversión y verificación de `sync`. Ningún cambio de prueba se
promovió a la fuente de verdad (SoT = Source of Truth).
**Acceso:** en los equipos del lab, por `ne-acceso` con el usuario RADIUS (Remote Authentication
Dial-In User Service) personal `giovanni`; en Meraki, por la API con la cuenta personal de R4.
**Horario:** 11:44–12:01 (hora de Chile), después del reinicio del lab de la mañana.

## Resultado global

| Indicador | Resultado |
|---|---|
| Drift detectado | **19/19** (0 falsos negativos) |
| Falsos positivos (controles negativos) | **0/3** |
| Línea exacta identificada en el diff | **19/19** |
| Escenarios restaurados | **22/22** |
| Detección (pipeline forzado) | promedio **12,4 s** (máx. 15 s) |
| Restauración | promedio **13,5 s** (máx. 18 s) |
| Atribución en el historial del NOC | **40 eventos, todos con usuario** (0 drift sin usuario) |
| Estado final del NOC | 26/26 equipos en `sync`, 0 drift (12:12) |

## Detalle por escenario

| ID | Equipo | Cambio | Detección (s) | Restauración (s) | Eventos NOC · usuario | Veredicto |
|---|---|---|---|---|---|---|
| DRIFT-R1-BGP-01 | r1 | Quitar el filtro de prefijos de entrada desde ISP1 | 13 | 12 | 1 · giovanni | OK |
| DRIFT-R1-BGP-02 | r1 | Quitar el límite de prefijos (maximum-prefix) del vecino ISP1 | 15 | 14 | 1 · giovanni | OK |
| DRIFT-R1-BGP-03 | r1 | Apagar la sesión BGP (Border Gateway Protocol) con ISP1 | 11 | 15 | 1 · giovanni | OK |
| DRIFT-R2-OSPF-01 | r2 | Costo OSPF (Open Shortest Path First) 500 en un enlace | 11 | 13 | 1 · giovanni | OK |
| DRIFT-R3-OSPF-02 | r3 | Quitar la interfaz pasiva OSPF hacia la LAN de usuarios | 12 | 15 | 1 · giovanni | OK |
| DRIFT-R3-VRRP-01 | r3 | Prioridad VRRP (Virtual Router Redundancy Protocol) 13: 150 → 50 | 11 | 14 | 2 · giovanni | OK |
| DRIFT-R3-RUTA-01 | r3 | Ruta estática a Null0 (agujero negro) | 11 | 18 | 1 · giovanni | OK |
| DRIFT-FWA-FW-01 | fwa | `ACCEPT` total al inicio de `FORWARD` | 12 | 12 | 1 · giovanni | OK |
| DRIFT-FWA-FW-02 | fwa | Política de `FORWARD`: `DROP` → `ACCEPT` | 14 | 18 | 2 · giovanni | OK |
| DRIFT-FWB-FW-03 | fwb | SSH (Secure Shell) abierto desde cualquier origen en `INPUT` | 15 | 12 | 1 · giovanni | OK |
| DRIFT-FW1-FW-04 | fw1 | Quitar el registro de lo descartado (`LOG_DROP`) | 11 | 11 | 1 · giovanni | OK |
| DRIFT-ACC2-L2-01 | acc2 | Apagar el puerto de un host | 12 | 11 | 2 · giovanni | OK |
| DRIFT-ACC3-L2-02 | acc3 | Sacar un puerto del bridge | 13 | 16 | 2 · giovanni | OK |
| DRIFT-SWAAA-L2-03 | sw-transito-aaa | MTU (Maximum Transmission Unit) 1400 en un enlace al núcleo | 11 | 12 | 4 · giovanni | OK |
| DRIFT-MX-MRK-01 | Meraki MX | Regla L3 "permitir todo" antes de la segmentación | 13 | 13 | 2 · cuenta Meraki de R4 | OK |
| DRIFT-MS-MRK-02 | Meraki MS | Habilitar un puerto sin uso en la VLAN (Virtual LAN) de usuarios | 13 | 13 | 2 · cuenta Meraki de R4 | OK |
| DRIFT-MX-MRK-03 | Meraki MX | Quitar el bloqueo L7 de P2P (peer-to-peer) | 12 | 12 | 2 · cuenta Meraki de R4 | OK |
| DRIFT-MX-MRK-04 | Meraki MX | Renombrar una VLAN | 12 | 13 | 4 · cuenta Meraki de R4 | OK |
| DRIFT-MS-MRK-06 | Meraki MS | Apagar el puerto 2 de Perimetral 1 (puerto de un AP) | 13 | 14 | 2 · cuenta Meraki de R4 | OK |
| NEG-R1-01 | r1 | `write memory` (control negativo) | sync | 13 | — | OK |
| NEG-FW1-02 | fw1 | Reiniciar contadores de iptables (control negativo) | sync | 13 | — | OK |
| NEG-ACC1-03 | acc1 | Leer estadísticas del bridge (control negativo) | sync | 12 | — | OK |

Un cambio puede dejar más de un evento (una línea quitada y otra agregada, o el mismo cambio visto
en los dos MX del par en alta disponibilidad).

## Pruebas complementarias del mismo día (PRD)

| Prueba | Resultado |
|---|---|
| Lote de 11 escenarios abiertos a la vez (escenas del video) | 11/11 detectados en 26 s, todos con usuario; revertidos y verificados en Meraki por GET |
| Ciclo completo desde el NOC (`DRIFT-FW1-FW-04`) | Detección 14 s; Rollback desde el NOC 47 s; evento con usuario |
| Roles del NOC (lector, auditor, operador, administrador) | 40/40 permisos según la matriz; Rollback como operador en acc2 y Meraki aplicado |
| Línea base del lab | 36/36 controles cumplen (normativos 25/25) |
| Auditoría de seguridad de PRD (12:07) | 0 altas, 1 media (certificado del NOC autofirmado, DSH-06) |

## Comparación con corridas anteriores

| Corrida | Entorno | Detectados | Falsos positivos | Restaurados | Detección promedio | Eventos sin usuario |
|---|---|---|---|---|---|---|
| 29/10 | QA | 18/18 | 0/3 | 21/21 | 10,3 s | no medido |
| 05/11 (14:24) | PRD | 19/19 | 0/3 | 22/22 | 11,2 s | atribución 12/13 (lote) |
| **12/11** | **PRD** | **19/19** | **0/3** | **22/22** | **12,4 s** | **0 de 40** |

## Observaciones

- La corrida confirma las correcciones del 11/11: el arranque deja los switches de capa 2 (L2) y
  los firewalls listos antes del primer pipeline, y `ne-acceso` registra cada línea con su usuario
  (Mensajes 82 y 83). No hubo eventos «sin usuario».
- **IP de origen (corrección en curso, Mensaje 53 a R1):** los cambios hechos por la consola R4
  llegan al equipo por AWS Systems Manager Run Command (ejecución remota de comandos, sin sesión
  interactiva); el NOC los atribuye al usuario RADIUS, pero sin IP de origen («Sin dato»), porque
  `ne-acceso` solo busca la IP de las sesiones interactivas. En Meraki, la API de cambios de
  configuración no entrega la IP de origen («No informada por Meraki»): limitación del fabricante.
  Los cambios hechos desde el NOC por HTTPS sí registran la IP.
- Evidencia detallada (JSON por escenario) fuera de Git:
  `Local_NoGit/R4/drift_resultados/2026-11-12_120155_PRD/`.
