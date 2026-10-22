# Línea base de seguridad — NetEnforcer (R4)

> Versión 0.1 · 22-10-2026 · Responsable: Giovanni Borzone (R4). Borrador para revisión del equipo.
> QA (Quality Assurance, ambiente de pruebas) = EC2 `netenforcer-sandbox`.
> PRD (Producción) = EC2 `netenforcer-lab`. Todo se prueba primero en QA.

## 1. Objetivo y alcance

Definir la configuración mínima de seguridad de los equipos del laboratorio que simula el borde
de red de AFP UNO, separando lo que **exige la normativa chilena** de lo que es **buena práctica
internacional**. Cada control indica cómo se verifica con la auditoría automatizada
(`07_Pruebas/Auditoria_Seguridad/`, códigos FW-xx, MRK-xx, etc.).

Alcance: fw1 (firewall Linux con iptables), routers FRR (r1–r4) y switch sw1, grupo de seguridad
(SG = Security Group) de AWS (Amazon Web Services) de las EC2 (Elastic Compute Cloud), y Meraki
(2 MX100 en respaldo en caliente y 2 MS120). Fuera de alcance: la red corporativa real de AFP UNO.

## 2. Marco normativo

| Fuente | Qué exige (resumen) | Estado de la cita |
|--------|---------------------|-------------------|
| **Ley 21.663**, Marco de Ciberseguridad (2024) | Deberes de las instituciones obligadas: medidas para prevenir, reportar y resolver incidentes; los artículos 5, 8 y 9 rigen desde el 1-03-2025. Reporte de incidentes significativos al CSIRT (Equipo de Respuesta a Incidentes de Seguridad Informática) Nacional por la plataforma de la ANCI (Agencia Nacional de Ciberseguridad), con alerta temprana en plazo breve (3 horas según las guías). La auditoría trata a la AFP como servicio esencial (seguridad social) | Artículos y plazos **por verificar** en leychile.cl |
| **Ley 21.719**, Protección de Datos Personales (2024) | Principio de seguridad (art. 3 letra f) y deber de adoptar medidas de seguridad apropiadas (art. 14 quinquies). Vigencia desde el 1-12-2026 (hay un proyecto para postergarla) | Artículos **por verificar** en leychile.cl |
| **Superintendencia de Pensiones**, Compendio de Normas, Libro V, Título XVIII "Modelo de Gestión de Seguridad de la Información y Ciberseguridad" (desde 2021) | Sistema de gestión de seguridad y ciberseguridad para AFP y AFC, con política aprobada y revisada cada año por el directorio, gestión de incidentes y reporte de avance | Texto vigente **por verificar** en spensiones.cl. La auditoría lo cita como "NCG 278": confirmar el número |
| **Ley 21.459**, Delitos Informáticos (2022) | Tipifica el acceso ilícito y la interceptación; justifica registrar accesos y conservar evidencia | Por verificar |
| **CIS Controls v8** (Center for Internet Security) | Controles 4 (configuración segura), 8 (registros), 12 y 13 (infraestructura y monitoreo de red) | Referencia internacional |
| **NIST CSF 2.0** (National Institute of Standards and Technology, Cybersecurity Framework) | Funciones PR (proteger) y DE (detectar) | Referencia internacional |
| **ISO/IEC 27001:2022**, Anexo A | 8.15 registros, 8.16 monitoreo, 8.20 seguridad de redes, 8.22 segregación de redes | Referencia internacional |

Tipo de control en las tablas: **N** = exigido o derivado de la normativa chilena;
**B** = buena práctica internacional.

## 3. Controles por tipo de equipo

### 3.1 fw1 (firewall Linux, iptables) — archivos en `fw1/`

| # | Control | Tipo | Auditoría | Implementación |
|---|---------|------|-----------|----------------|
| F1 | Política FORWARD en DROP (lista blanca) | N | FW-01 | `fw1.rules.propuesto` |
| F2 | INPUT en DROP; administración solo desde la red de gestión | N | FW-02 | `fw1.rules.propuesto` |
| F3 | Registrar el tráfico descartado, con límite de tasa | N | FW-03 | cadena `LOG_DROP` |
| F4 | IPv6 desactivado o filtrado | B | FW-04 | `sysctl-fw1.conf` |
| F5 | Protección contra suplantación de IP (rp_filter) | B | FW-05 | `sysctl-fw1.conf` |
| F6 | No aceptar ni enviar redirecciones ICMP; registrar paquetes imposibles | B | FW-06 | `sysctl-fw1.conf` |
| F7 | Salida del propio firewall limitada (DNS, NTP, syslog, RADIUS) | B | FW-07 | `fw1.rules.propuesto` |
| F8 | Reglas versionadas en la SoT (Source of Truth) y cambios solo por PR (Pull Request) | N | drift del motor | `04_Source_of_Truth/fw1/fw1.rules` |

### 3.2 Routers FRR (r1–r4) y switch sw1

| # | Control | Tipo |
|---|---------|------|
| R1 | Acceso administrativo autenticado por RADIUS (Remote Authentication Dial-In User Service) con registro en syslog (AAA = Authentication, Authorization and Accounting) | N |
| R2 | Autenticación de OSPF (Open Shortest Path First) entre vecinos | B |
| R3 | Interfaces pasivas de OSPF hacia los hosts | B |
| R4 | Registro de eventos centralizado y hora sincronizada (NTP = Network Time Protocol) | N |
| R5 | Configuración igual a la SoT; todo cambio fuera de ella es drift | N |

### 3.3 AWS (EC2 de QA y PRD)

| # | Control | Tipo | Estado al 22-10 |
|---|---------|------|-----------------|
| A1 | **Un SG por ambiente**: QA y PRD no comparten reglas | B | ❌ La sandbox y el lab usan el mismo SG (`security-netenforcer`) |
| A2 | Dashboard **solo por HTTPS** (TLS = Transport Layer Security) con inicio de sesión; el puerto 80 solo redirige a HTTPS o se cierra. No se restringe por IP: las IP del equipo son dinámicas | N | ❌ HTTP en claro, abierto a internet en las dos y sin inicio de sesión |
| A3 | IPsec (UDP 500/4500) solo desde la WAN del MX | B | Pendiente (Mensaje 6 a Cristian) |
| A4 | Administración solo por SSM (Systems Manager), sin SSH público | N | ✅ Desde el 17-10 |
| A5 | Usuarios IAM (Identity and Access Management) personales con MFA (Multi-Factor Authentication); sin usuarios compartidos | N | Parcial: sigue `Cursor` |
| A6 | CloudTrail y discos EBS (Elastic Block Store) cifrados | N | CloudTrail ✅; EBS parcial |

### 3.4 Meraki (MX100 y MS120)

| # | Control | Tipo | Auditoría |
|---|---------|------|-----------|
| M1 | 2FA (doble verificación) obligatorio para administradores | N | MRK-02, MRK-03 |
| M2 | Bloqueo tras intentos fallidos y cierre de sesión por inactividad | N | MRK-04, MRK-05 |
| M3 | Firewall L3 con denegación explícita al final y reglas mínimas entre VLAN | N | MRK-09 |
| M4 | Envío de registros a syslog | N | MRK-13 |
| M5 | Acceso al panel solo desde IP permitidas | B | MRK-07 |
| M6 | Firmware al día | B | MRK-08, MRK-22 |

Meraki **no tiene QA**: los cambios se aplican solo con OK explícito de Giovanni, con la
reversión anotada antes, y fuera de horario de demo.

## 4. Procedimiento de prueba en QA (fw1)

1. Respaldo del estado actual (`aplicar-fw1-qa.sh` lo hace solo).
2. `bash aplicar-fw1-qa.sh aplicar` en la sandbox, por SSM.
3. Verificar: auditoría FW-01 a FW-07 sin fallas; tráfico permitido pasa y el bloqueado queda
   registrado con el prefijo `FW1-DROP`; el motor detecta la diferencia con la SoT (drift esperado).
4. Revertir si algo falla: `bash aplicar-fw1-qa.sh revertir`.
5. Con QA validado y acuerdo del equipo: actualizar `lab.clab.yml` y la SoT por PR, y recién
   entonces aplicar en PRD.

## 5. Pendientes de esta línea base

- Verificar el texto exacto de los artículos citados (leychile.cl y spensiones.cl).
- Probar el tráfico real a través de fw1 cuando la sandbox tenga sus enlaces de datos
  (hoy solo tiene la interfaz de gestión; ver Mensaje 3 a Constanza).
- Separar el SG de QA del de PRD (control A1) antes de cambiar reglas de AWS.
- Completar los controles de routers y switch con su configuración FRR concreta.
