# Marco normativo verificado — NetEnforcer (R4)

> Versión 1.2 · 04-11-2026 (v1.1: 01-11-2026; v1.0: 24-10-2026) · verificado en los textos oficiales (BCN/LeyChile y
> Compendio de la Superintendencia de Pensiones). Base legal del catálogo de controles
> (`controles.yaml` v0.5) y anexo del Informe. Las conclusiones de aplicabilidad son del proyecto
> académico, no una opinión legal.

## 1. Normas y su aplicación al caso AFP UNO

| Norma | Qué exige (artículo) | ¿Aplica a AFP UNO? |
|---|---|---|
| **Ley 21.663**, Ley Marco de Ciberseguridad | Art. 4: los servicios esenciales incluyen los de instituciones privadas en "administración de prestaciones de seguridad social" y "servicios financieros". Art. 7: aplicar de forma permanente medidas para **prevenir, reportar y resolver** incidentes. Art. 9: reporte al CSIRT Nacional — **alerta temprana en 3 horas**, actualización en **72 horas** (24 h para un operador de importancia vital con el servicio afectado) e **informe final en 15 días corridos**. Art. 8: deberes adicionales de los **operadores de importancia vital** (sistema de gestión de seguridad, registro de acciones, planes de continuidad revisados al menos cada dos años, ejercicios y simulacros, delegado de ciberseguridad). | **Sí** (servicio esencial, arts. 4, 7 y 9). Art. 8 **solo si la Agencia Nacional de Ciberseguridad (ANCI) la califica** como operador de importancia vital. |
| **NCG N° 278** de la Superintendencia de Pensiones (Compendio, Libro V, Título XVIII, Cap. II "Modelo de Gestión de Seguridad de la Información y Ciberseguridad") | Controles técnicos D.1 a D.10, entre ellos: D.5 a) menor privilegio, D.5 b) **más de un factor de autenticación**, D.5 e) accesos privilegiados; D.6 a) gestión de configuración, b) **registro de eventos protegido contra alteración**, d) vulnerabilidades y parches, e) criptografía, f) gestión de cambios, i) respaldos y pruebas de restauración, j) **controles en redes y comunicaciones**, k) protección de transacciones en redes públicas; D.9 recuperación de TIC y **redundancias**; D.10 cumplimiento técnico. B.2 gestión de incidentes. C.4 a) comunicación a la Superintendencia **"en forma inmediata"**. | **Sí** (norma sectorial obligatoria para las AFP). |
| **Ley 21.719** (modifica la Ley 19.628, protección de datos personales) | Art. 14 quinquies: medidas para la **confidencialidad, integridad, disponibilidad y resiliencia**; menciona **seudonimización y cifrado**, capacidad de **restaurar** el acceso tras un incidente y **verificación regular** de la eficacia; el responsable debe **acreditar** sus medidas. Art. 14 sexies: reportar vulneraciones a la Agencia **"sin dilaciones indebidas"** (sin plazo en horas) y comunicar a los titulares en ciertos casos (datos financieros, entre otros). | **Sí**: la AFP trata datos personales y financieros de afiliados. **Vigencia:** primer día del mes 24 tras su publicación (13-12-2024) → **1-12-2026**. Prórroga en trámite (Boletín 18.623-07, ingresado el 01-09-2026): el Ejecutivo propone el 01-12-2027 y la Comisión de Constitución aprobó el 15-10-2027 (27-10-2026). **Mientras no se publique una ley, rige el 01-12-2026** (verificado el 01-11-2026), antes de la defensa del proyecto (03-12-2026). |
| **Ley 21.459**, delitos informáticos | Art. 1: ataque a la integridad de un sistema. Art. 2: **acceso ilícito**, que exige acceder sin autorización **"superando barreras técnicas o medidas tecnológicas de seguridad"**. El art. 16 está **derogado desde el 1-1-2025**; la exención para investigación autorizada quedó en el propio art. 2 (con inscripción ante la ANCI). | **Sí, de forma indirecta:** sin barreras técnicas, un acceso indebido podría no configurar delito. Los controles de acceso son también la condición para perseguirlo. |

## 2. Requisitos normativos → controles del proyecto (estado al 01-11-2026)

Estado en QA según la pre-auditoría v0.5 de la consola R4, medida contra los equipos reales el
01-11-2026. PRD (el lab) se mide en la fase D del paso QA→PRD (05–08/11): hasta entonces su
columna queda «por medir».

| Requisito | Fuente | Control del proyecto | QA (01-11) | PRD |
|---|---|---|---|---|
| Autenticación multifactor | NCG 278 D.5 b) | Meraki: 2FA obligatorio (M1) | ✅ | ✅ (mismo sitio) |
| | | AWS: MFA en los usuarios IAM con consola (A5) | ✅ con riesgo aceptado: `Cursor`, segundo usuario de Cristian (R2), sin MFA hasta el paso a PRD | ✅ (misma cuenta) |
| | | NOC: inicio de sesión con MFA para todos los roles (A2, DSH-01); cuentas personales, con MFA, segundo MFA de los administradores y sin cuentas sin uso (DSH-02 a DSH-05, desde el 04-11) | ✅ | por medir (genéricas aceptadas hasta el 08-11, Mensaje 63) |
| | | Equipos del lab: acceso administrativo por RADIUS sin texto claro ni secreto de fábrica (R1, R5) | ✅ | por medir |
| Menor privilegio y control de accesos | NCG 278 D.5 a), c), e); Ley 21.459 art. 2 | Firewalls F1–F7 (fw1, fwa, fwb), AAA segmentado, SG propio por EC2, firewall de host (E3) | ✅ | por medir |
| | | vtysh con contraseña local además de AAA (R7, FRR-03) | ❌ pendiente (R1 + R2) | riesgo aceptado: login RADIUS personal por `ne-acceso` |
| | | Cuentas RADIUS personales, sin genéricas (AAA-04) | — | operador1/2 aceptadas hasta el 08-11 |
| | | IAM sin administrador total en el trabajo diario (AWS-13, desde el 04-11) | — | riesgo aceptado del laboratorio (5 usuarios con AdministratorAccess) |
| Barrera técnica y aviso legal | Ley 21.459 art. 2 | Aviso de acceso solo autorizado en los equipos (R8, FRR-04) | ❌ pendiente (R1 + R2) | por medir |
| Bloqueo e inactividad de sesiones | NCG 278 D.5 c) | Meraki M2 (5 intentos, 30 min); NOC (15 min de inactividad) | ✅ | ✅ Meraki · NOC por medir |
| Registro de eventos protegido | NCG 278 D.6 b); Ley 21.663 art. 8 b) | Syslog central de los equipos del lab (L1), retención 90 días | ⚠️ solo 3 orígenes en el registro reciente | por medir |
| | | Meraki M4: eventos por API al syslog central | ✅ | por medir |
| | | Hora sincronizada (E1) y auditoría del sistema `auditd` (E2) en la EC2 | ✅ hora · ❌ auditd (EC2-08, R1) | por medir |
| Gestión de configuración y de cambios | NCG 278 D.6 a), f) | **SoT versionada en Git + detección de drift + PR** (núcleo de NetEnforcer); el arranque despliega la SoT de la topología (E4) | ✅ | por medir (requiere `sot-ha.conf`) |
| Vulnerabilidades | NCG 278 D.6 d) | Auditorías por tipo, escaneo de secretos, firmware estable (M6) | ✅ parcial | ✅ M6 · resto por medir |
| Criptografía y redes públicas | NCG 278 D.6 e), k); Ley 21.719 art. 14 quinquies | IPsec (PRD), discos EBS cifrados (A6), NOC solo por HTTPS (A2) | ✅ | ✅ EBS · resto por medir |
| Controles en redes | NCG 278 D.6 j) | Segmentación (perímetro, núcleo, LAN, AAA), filtros BGP (B1, B2), VRRP, OSPF autenticado (R2), switches L2 conformes (W1) | ✅ | por medir |
| | | Firewall L3 de Meraki con denegación explícita (M3) | ✅ | ✅ (mismo sitio) |
| | | SG sin puertos abiertos a internet salvo HTTPS con login (A1) | ✅ | ⚠️ IKE abierto: riesgo aceptado T7 (WAN del MX dinámica) |
| Respaldos y restauración | NCG 278 D.6 i); Ley 21.719 art. 14 quinquies | AMI, respaldos de Meraki, reversiones probadas | ✅ | por medir |
| Redundancia y recuperación | NCG 278 D.9; Ley 21.663 art. 8 c) | Topología de alta disponibilidad con pruebas de falla medidas | ✅ | por medir (fase B) |
| Gestión y reporte de incidentes | NCG 278 B.2 y C.4; Ley 21.663 art. 9; Ley 21.719 art. 14 sexies | `PROCEDIMIENTO_INCIDENTES.md` con plazos (3 h / 72 h / 15 días; inmediato a la SP) y alertas por webhook | ✅ procedimiento · ❌ alertas pendientes (R3) | igual |
| Verificación periódica | NCG 278 D.10 b); Ley 21.719 art. 14 quinquies | Pre-auditoría (36 controles, v0.5) y auditoría formal de la consola R4 | ✅ | fase D |

## 3. Fuentes

- Ley 21.663: [BCN/LeyChile](https://www.bcn.cl/leychile/navegar?idNorma=1202434)
- Ley 21.719: [BCN/LeyChile](https://www.bcn.cl/leychile/navegar?idNorma=1209272)
- Ley 21.459: [BCN/LeyChile](https://www.bcn.cl/leychile/navegar?idNorma=1177743)
- NCG 278, Compendio SP, Libro V, Título XVIII, Cap. II: [spensiones.cl](https://www.spensiones.cl/portal/compendio/596/w3-propertyvalue-10526.html)
- Prórroga de la Ley 21.719 (Boletín 18.623-07), en trámite al 01-11-2026: [Cariola, septiembre 2026](https://www.cariola.cl/app/uploads/2026/09/Alerta-legal_-2septiembre.pdf) · [Carey](https://www.carey.cl/gobierno-ingresa-proyecto-de-ley-que-posterga-en-un-ano-entrada-en-vigor-de-la-ley-sobre-proteccion-de-datos-personales) · [AZ, 27-10-2026](https://www.az.cl/?p=264338)
