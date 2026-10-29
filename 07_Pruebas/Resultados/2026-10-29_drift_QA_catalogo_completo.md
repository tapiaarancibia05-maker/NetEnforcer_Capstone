# Pruebas de drift en QA — catálogo completo (29/10/2026)

**Responsable:** Giovanni Borzone (R4). **Entorno:** sandbox de pruebas (QA = Quality Assurance,
`netenforcer-sandbox`) y sitio Meraki de la organización `Net_EnforcerDuoc_2`. Producción
(PRD = `netenforcer-lab`) no se tocó.
**Catálogo:** `07_Pruebas/Casos_Prueba/drift_qa.yaml` v1.0 (21 escenarios: 18 con drift esperado y
3 controles negativos). **Herramienta:** módulos de la consola R4 (`07_Pruebas/Consola_R4`, opción 9),
con el protocolo de la Parte E: aviso al equipo, foto inicial sin drift, respaldo, inyección,
medición en la API del centro de operaciones de red (NOC = Network Operations Center), reversión y
verificación de `sync`. Ningún cambio de prueba se promovió a la fuente de verdad
(SoT = Source of Truth).

## Resultado global

| Indicador | Resultado |
|---|---|
| Drift detectado | **18/18** (0 falsos negativos) |
| Falsos positivos (controles negativos) | **0/3** |
| Línea exacta identificada en el diff | **18/18** |
| Escenarios restaurados | **21/21** |
| Estado final de QA | `healthy: True`, 27/27 equipos, 0 drift |
| Meraki tras la reversión | igual al respaldo previo en los 4 escenarios (verificado por GET) |

## 1. Borde BGP — modo cron real (pipeline automático cada 5 min)

Métrica de tiempo de detección para el informe. BGP = Border Gateway Protocol.

| ID | Equipo | Cambio | Detección (s) | Restauración (s) | Línea en el diff | Veredicto |
|---|---|---|---|---|---|---|
| QA-BGP-01 | r1 | Quitar el filtro de prefijos de entrada desde ISP1 | 220 | 301 | `- neighbor 203.0.113.1 route-map RM-ISP-IN in` | OK |
| QA-BGP-02 | r1 | Quitar el límite de prefijos del vecino ISP1 | 296 | 296 | `- neighbor 203.0.113.1 maximum-prefix 100` | OK |
| QA-BGP-03 | r1 | Apagar la sesión BGP con ISP1 | 295 | 292 | `+ neighbor 203.0.113.1 shutdown` | OK |
| NEG-01 | r1 | `write memory` (control negativo) | sync | 301 | — | OK |

Detección promedio 270 s (máx. 296 s): dentro de un ciclo del pipeline.

## 2. Resto del catálogo — modo pipeline forzado

El pipeline corre justo después de inyectar: valida la detección, no el tiempo del ciclo.

| ID | Equipo | Cambio | Detección (s) | Restauración (s) | Veredicto |
|---|---|---|---|---|---|
| QA-OSPF-01 | r2 | Costo OSPF (Open Shortest Path First) 500 en un enlace | 10 | 12 | OK |
| QA-OSPF-02 | r3 | Quitar interfaz pasiva OSPF hacia la LAN de usuarios | 11 | 10 | OK |
| QA-VRRP-01 | r3 | Prioridad VRRP (Virtual Router Redundancy Protocol) 13: 150 → 50 | 9 | 13 | OK |
| QA-RUTA-01 | r3 | Ruta estática a Null0 (agujero negro) | 12 | 11 | OK |
| QA-FW-01 | fwa | `ACCEPT` total al inicio de `FORWARD` | 10 | 10 | OK |
| QA-FW-02 | fwa | Política de `FORWARD`: `DROP` → `ACCEPT` | 11 | 10 | OK |
| QA-FW-03 | fwb | SSH (Secure Shell) abierto desde cualquier origen en `INPUT` | 11 | 10 | OK |
| QA-FW-04 | fw1 | Quitar el registro de lo descartado (`LOG_DROP`) | 9 | 10 | OK |
| QA-L2-01 | acc2 | Apagar el puerto de un host | 10 | 10 | OK |
| QA-L2-02 | acc3 | Sacar un puerto del bridge | 10 | 9 | OK |
| QA-L2-03 | sw-transito-aaa | MTU (Maximum Transmission Unit) 1400 en un enlace al núcleo | 9 | 8 | OK |
| NEG-02 | fw1 | Reiniciar contadores de iptables (control negativo) | sync | 10 | OK |
| NEG-03 | acc1 | Leer estadísticas del bridge (control negativo) | sync | 8 | OK |
| QA-MRK-01 | Meraki MX | Regla L3 "permitir todo" antes de la segmentación | 11 | 10 | OK |
| QA-MRK-02 | Meraki MS | Habilitar un puerto sin uso en la VLAN de usuarios | 11 | 11 | OK |
| QA-MRK-03 | Meraki MX | Quitar el bloqueo L7 de P2P (peer-to-peer) | 11 | 10 | OK |
| QA-MRK-04 | Meraki MX | Renombrar una VLAN (Virtual LAN) | 10 | 13 | OK |

Detección promedio 10,3 s (máx. 12 s).

## Observaciones

- No hubo hallazgos que corregir en el motor: todos los cambios se detectaron con la línea
  correcta y los controles negativos no generaron alertas.
- El drift queda visible en el NOC solo entre la detección y la reversión (≈1–2 min en modo cron,
  segundos en modo forzado). Para una demostración en pantalla conviene usar la pausa de la
  consola R4 ("¿Pausa para mirar el NOC antes de revertir?" = `s`).
- Evidencia detallada (JSON por escenario y respaldos Meraki) fuera de Git:
  `Local_NoGit/R4/drift_resultados/2026-10-29_150018_QA/` y `2026-10-29_150901_QA/`.
