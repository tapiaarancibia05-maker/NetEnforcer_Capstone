# Documento de Diseño de Arquitectura — NetEnforcer

**Versión:** 1.1 borrador (01/11/2026; v1.0: 31/10/2026) · **Responsable:** Giovanni Borzone (R4) ·
**Revisión:** equipo NetEnforcer (R1 Constanza, R2 Cristian, R3 Isidora).
**Fuentes:** Informe Final v4, `PROMPT_MAESTRO.md`, `BITACORA.md`, ADR-001 y ADR-001-A,
`Diagramas_Arquitectura/` (diagramas de componentes de software de R2),
`09_Planificacion/CHECKLIST_QA_A_PRD.md` y `Topologia_NetEnforcer_QA_2026-10-29.jpg` (R1).

**Alcance de este documento:** despliegue, seguridad, ambientes, decisiones y atributos de calidad.
La **arquitectura de software** (componentes, módulos y su flujo interno) es de Cristian (R2) y vive
en sus diagramas; aquí solo se remite a ellos (sección 4).

## 1. Propósito y alcance

El documento describe cómo está construido NetEnforcer: qué componentes tiene, dónde se
despliegan, cómo fluye un ciclo de detección, cómo se protege y qué decisiones de diseño lo
explican. Sirve de base para la sección de arquitectura del Informe Final y para la defensa.

**Problema que resuelve:** detectar y revertir cambios no autorizados en la configuración de los
equipos de red de AFP UNO, con trazabilidad completa, reduciendo el tiempo de detección a menos de
cinco minutos (objetivo general).

**Alcance:** un laboratorio virtualizado en AWS que replica la red de AFP UNO (sin intervenir la red
productiva) y el sitio Cisco Meraki que la AFP aportó para las pruebas. Quedan fuera: la red
productiva real, sistemas de gestión de servicios (ITSM) y bóvedas de secretos corporativas.

## 2. Vista de contexto

```mermaid
flowchart LR
  op["Operador / administrador NOC"] -->|HTTPS, login + MFA| ne["NetEnforcer"]
  aud["Auditor / lector"] -->|HTTPS, solo lectura| ne
  ne -->|SSH / docker exec| lab["Laboratorio virtualizado<br/>(routers, firewalls, switches)"]
  ne -->|Dashboard API| mk["Cisco Meraki<br/>(MX100, MS120, MR42)"]
  ne <-->|Git: SoT y código| gh["GitHub<br/>main = PRD · qa/sot = QA"]
  gh -->|GitHub Actions| ci["CI: black, flake8, pytest"]
  ne -->|webhook (previsto)| msg["Slack / Teams"]
```

| Actor o sistema | Relación con NetEnforcer |
|---|---|
| Operador NOC (centro de operaciones de red) | Revisa el drift, decide Rollback o Actualizar SoT; cada acción queda en el expediente |
| Administrador | Gestiona usuarios y aprueba la actualización de la SoT (fuente de verdad) |
| Auditor y lector | Consultan estado, diferencias y expediente, sin poder cambiar nada |
| GitHub | Guarda la SoT versionada y el código; la CI (Integración Continua) valida cada PR |
| Cisco Meraki | Equipos reales del cliente; se leen y, ante un rollback, se escriben por la Dashboard API |

## 3. Vista de despliegue

```mermaid
flowchart TB
  subgraph aws["AWS us-east-1"]
    subgraph prd["EC2 netenforcer-lab (PRD) · m7i-flex.large · EBS cifrado 20 GiB"]
      p1["nginx HTTPS → NOC"] --- p2["API FastAPI :8000"]
      p2 --- p3["Motor (cron cada 5 min)"]
      p3 --- p4["Containerlab: FRR, iptables, FreeRADIUS, syslog-ng, PostgreSQL"]
    end
    subgraph qa["EC2 netenforcer-sandbox (QA) · m7i-flex.large · EBS cifrado 40 GiB"]
      q1["Misma pila + topología con alta disponibilidad"]
    end
  end
  subgraph afp["Sitio Meraki AFP UNO (centro de datos, Santiago)"]
    mx["2 × MX100 (respaldo en caliente)"] --- ms["2 × MS120-24 (LACP)"] --- ap["2 × MR42"]
  end
  prd <-->|"Túnel IPsec IKEv2 (strongSwan)"| mx
  prd -->|Dashboard API| mk2["Meraki cloud"]
  qa -->|"Dashboard API (plan C, sin túnel)"| mk2
  adm["Administración"] -->|"SSM, sin SSH público"| prd & qa
```

| Elemento | Especificación | Notas |
|---|---|---|
| Cómputo | 2 × Amazon EC2 `m7i-flex.large` (2 vCPU, 8 GiB) | PRD y QA independientes y simultáneos (acuerdo 22/10); ADR-001-A |
| Almacenamiento | Amazon EBS gp3 cifrado (20 GiB PRD, 40 GiB QA) | Cifrado desde el 23/10 |
| Acceso | AWS Systems Manager (SSM) Session Manager | Sin SSH expuesto a internet desde el 17/10 |
| Red de PRD hacia Meraki | IPsec IKEv2 entre la EC2 (IP elástica fija) y el MX | El MX tiene WAN por DHCP; un timer sincroniza su IP pública cada 2 min |
| Red de QA hacia Meraki | Solo Dashboard API | El túnel de QA se descartó (plan C, 24/10) |
| Laboratorio | Containerlab: FRRouting 10, Alpine con iptables, FreeRADIUS, syslog-ng, PostgreSQL 16 | QA usa la topología HA: isp1/isp2, r1/r2, fwa/fwb, r3/r4 con VRRP, acc1–acc3 y módulo AAA detrás de fw1 |
| Sitio Meraki | 2 MX100 en respaldo en caliente, 2 MS120-24 con LACP, 2 MR42 | VLAN por función según la línea base (`07_Pruebas/Linea_Base_Seguridad/meraki/`) y VLAN 100 para la gestión de los switches |

## 4. Vista de componentes (a cargo de R2)

La vista oficial de componentes de software es la de Cristian (R2), en
`02_Arquitectura_Diseno/Diagramas_Arquitectura/`:

- `Diagrama_Componentes_Software_NetEnforcer.png` (y su `.md`): motor y API (`pipeline/`,
  `extractor/`, `diff_engine/`, `atribucion/`, `dashboard/`, acciones del operador), estado local
  en la EC2, laboratorio Containerlab, `db-sot` (PostgreSQL 16), Meraki y GitHub.
- `NetEnforcer_Diagrama_Comision_16x9.png`: «Cómo funciona» para la comisión (extraer, comparar,
  atribuir, mostrar; 5a = admin aprueba SoT con MFA→revisar→bitácora→2.º MFA; o Rollback).

Este documento no los repite ni los completa: cualquier ajuste se pide a R2 (Mensaje 34, 01/11).

## 5. Vista de flujo: un ciclo de detección y respuesta

```mermaid
sequenceDiagram
  participant Cron as Cron (cada 5 min)
  participant GH as GitHub (SoT)
  participant Mot as Motor
  participant Eq as Equipos (lab + Meraki)
  participant API as API / NOC
  participant Op as Operador
  Cron->>Mot: inicia el pipeline
  Mot->>GH: sincroniza la SoT (main o qa/sot)
  Mot->>Eq: extrae la configuración real
  Mot->>Mot: normaliza, compara (LCS) y clasifica
  Mot->>Mot: atribuye cada línea (syslog AAA / change log Meraki)
  Mot->>API: publica estado, diff y atribución
  API-->>Op: equipo en DRIFT con la línea exacta
  alt Cambio no autorizado
    Op->>API: Rollback (nota + confirmación)
    API->>Eq: reaplica la SoT y verifica
  else Cambio aprobado (solo administrador)
    Op->>API: Actualizar SoT (ticket; doble MFA acordado)
    API->>GH: commit con el ticket
  end
  API->>API: registra el expediente (PostgreSQL)
```

## 6. Vista de datos

| Dato | Dónde vive | Notas |
|---|---|---|
| SoT (configuración aprobada) | GitHub, `04_Source_of_Truth/` | `main` = PRD, `qa/sot` = QA; promover QA → PRD por PR con acuerdo del equipo |
| Extracciones y resultados | Disco de cada EC2 (JSON) | Se regeneran en cada ciclo |
| Expediente de cambios | PostgreSQL `db-sot`: `change_control_events`, `sot_promote_events` | Operador, nota, diff y verificación de cada acción |
| Usuarios y sesiones | PostgreSQL: tablas `auth_*` (usuarios, sesiones, dispositivos recordados, eventos y ajustes) | Rol de base de datos con permisos mínimos; `auth_events` sin borrado ni reescritura |
| Secretos | `/etc/netenforcer/secretos.env` y `.env` de cada EC2 | Nunca en Git; se insertan al aplicar (p. ej. clave OSPF) |

## 7. Vista de seguridad

| Capa | Control | Referencia |
|---|---|---|
| Acceso al NOC | HTTPS; login local con Argon2, MFA para todos los roles, «recordar dispositivo» solo lector y auditor (8 h), sesión de 8 h e inactividad de 15 min | PR #66 y #72; auditoría DSH-01 |
| Administración de las EC2 | SSM sin SSH público; usuarios IAM personales con MFA (riesgo aceptado: `Cursor` hasta el paso a PRD); firewall de host con INPUT en DROP (EC2-09) | Línea base AWS; pre-auditoría E3 |
| Roles del NOC | Lector, auditor, operador y administrador; matriz de permisos medida con cuentas temporales | Consola R4, opción 10 (DSH-01) |
| Red del laboratorio | Línea base de firewalls (FW-01 a FW-07, persistente en cada arranque), OSPF con autenticación MD5, syslog central, RADIUS sin secreto de fábrica | `07_Pruebas/Linea_Base_Seguridad/`; RAD-01 (#77) |
| Meraki | 2FA, bloqueo por intentos e inactividad, firewall L3 con segmentación y denegación explícita, eventos por API | Línea base M1–M4 |
| Cambios en el código | Toda entrada a `main` por PR, sin atribución de IA y solo con la CI en verde | Regla obligatoria del 31/10 |
| Verificación | Auditorías por tipo (firewall, router, switch, AWS, Meraki, código, motor, backend y frontend) | `07_Pruebas/Auditoria_Seguridad/` |
| Normativa | Ley 21.663 (ciberseguridad), NCG 278 (Superintendencia de Pensiones), Ley 21.719 (datos personales), Ley 21.459 (delitos informáticos) | `MARCO_NORMATIVO.md` |

## 8. Ambientes y gestión de cambios

```mermaid
flowchart LR
  dev["Rama personal<br/>(r1/…, r2/…, r3/…, r4/giovanni)"] -->|"PR + CI en verde"| main["main"]
  main -->|"hasta el paso QA→PRD"| qa["QA: netenforcer-sandbox<br/>SoT qa/sot · solo API de Meraki"]
  qa -->|"paso QA→PRD (05–08/11)<br/>checklist fases A–D"| prd["PRD: netenforcer-lab<br/>SoT main · túnel IPsec"]
  main -->|"después del paso"| prd
```

- **Hasta el paso QA→PRD:** los cambios se prueban en QA con los equipos reales (protocolo de
  Meraki del 31/10: cada integrante con su API key, respaldo, aviso, GET y bitácora).
- **Paso QA→PRD (05–08/11, `CHECKLIST_QA_A_PRD.md`):** infraestructura (R1), código y SoT (R2),
  NOC (R3) y validación (R4, fase D). Cristian promueve `qa/sot` a `main` por PR con acuerdo del
  equipo. El arranque de PRD debe fijar `SOT_FRR` en la topología HA (`qa_ec2/…/sot-ha.conf`).
- **Después del paso:** todos los ajustes se hacen en PRD y QA se apaga. Código congelado desde el
  08/11: solo correcciones urgentes, con la CI en verde.
- Ninguna PR se fusiona con la CI en rojo; una excepción requiere la autorización escrita de R4.

## 9. Decisiones de arquitectura

| # | Decisión | Motivo | Consecuencia |
|---|---|---|---|
| D1 | AWS us-east-1 para el laboratorio (ADR-001) | Créditos académicos y familiaridad del equipo | Costo controlado; apagar las EC2 cuando no se usan |
| D2 | 2 EC2 `m7i-flex.large` independientes para QA y PRD (ADR-001-A y acuerdo del 22/10) | Probar cada cambio en QA sin afectar PRD | QA y PRD funcionan a la vez |
| D3 | Containerlab con FRRouting e iptables en lugar de GNS3/EVE-NG y equipos Cisco/Fortinet virtuales | Imágenes libres, despliegue reproducible desde la SoT y bajo consumo | Sintaxis tipo Cisco en FRR; el motor es independiente del fabricante |
| D4 | Meraki solo por Dashboard API | Los MX y MS no tienen CLI de configuración | Lectura y rollback por API; respetar el límite de solicitudes |
| D5 | QA sin túnel IPsec (plan C) | El MX rechazaba la autenticación de un segundo par | QA usa solo la API de Meraki; PRD mantiene el túnel. El SG del túnel queda abierto a IKE porque la WAN del MX es dinámica (riesgo aceptado T7) |
| D6 | Motor de comparación propio (normalización + LCS + clasificación) | Control de la severidad y de la línea exacta | Núcleo con 100 % de cobertura |
| D7 | Atribución por correlación de registros, sin heredar responsables | Un responsable equivocado es peor que «No identificado» | Expediente confiable (PR #75) |
| D8 | Rollback manual con confirmación del operador | Evitar revertir un cambio legítimo | MTTR técnico de segundos con el pipeline forzado |
| D9 | PostgreSQL para el expediente y el login | Concurrencia y permisos por rol de base de datos | Reemplaza el uso inicial de SQLite |
| D10 | Login local con MFA y proveedor intercambiable (RADIUS reservado) | Requisito de auditoría DSH-01 y de la normativa | Se activa en QA antes que en PRD |

## 10. Atributos de calidad (medidos en QA)

| Atributo | Evidencia | Meta |
|---|---|---|
| Rapidez de detección | 270 s promedio con el ciclo de 5 min; 10,3 s con el pipeline forzado | < 5 min |
| Exactitud | 18/18 detectados con la línea exacta; 0/3 falsos positivos | 100 % y 0 |
| Recuperación | 21/21 escenarios restaurados; 8–13 s con el pipeline forzado | 100 % |
| Disponibilidad del laboratorio | fwa → fwb ≈ 1,0 s; VRRP r3 → r4 < 0,2 s; ISP < 0,2 s | < 5 s |
| Mantenibilidad | Cobertura de pruebas 85,5 %; CI en cada PR | ≥ 80 % |

Detalle en `07_Pruebas/Metricas/INFORME_METRICAS.md`.

## 11. Limitaciones y trabajo futuro

- Notificación de anomalías por webhook (OE4): pendiente (R3).
- Actualizar SoT con el flujo acordado (solicitud desde el NOC, bitácora y segundo MFA del
  administrador): la API hoy exige el rol administrador, pero no el segundo MFA (hallazgo DSH-01,
  01/11).
- Protección de `main` en GitHub (GH-01): depende de GitHub Pro.
- Proveedor RADIUS para el login: reservado, no habilitado.
- Implementación en la red productiva de AFP UNO: fuera del alcance; el costo proyectado está en
  el Informe Final (USD 92,16 al mes en la nube o sin costo de licencias en infraestructura propia).

## 12. Pendientes de este documento (para revisar con el equipo)

- R1: confirmar la topología de PRD después del paso del 05–08/11 y actualizar la vista de despliegue.
- Medir en PRD los atributos de calidad de la sección 10 (fase D) y completar la columna PRD.
- Exportar los diagramas Mermaid a imagen para el Informe Final.
