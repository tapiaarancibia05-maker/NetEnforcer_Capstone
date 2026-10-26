# Marco normativo verificado — NetEnforcer (R4)

> Versión 1.0 · 24-10-2026 · verificado en los textos oficiales (BCN/LeyChile y Compendio de la
> Superintendencia de Pensiones). Base legal del catálogo de controles (`controles.yaml`) y anexo del
> Informe. Las conclusiones de aplicabilidad son del proyecto académico, no una opinión legal.

## 1. Normas y su aplicación al caso AFP UNO

| Norma | Qué exige (artículo) | ¿Aplica a AFP UNO? |
|---|---|---|
| **Ley 21.663**, Ley Marco de Ciberseguridad | Art. 4: los servicios esenciales incluyen los de instituciones privadas en "administración de prestaciones de seguridad social" y "servicios financieros". Art. 7: aplicar de forma permanente medidas para **prevenir, reportar y resolver** incidentes. Art. 9: reporte al CSIRT Nacional — **alerta temprana en 3 horas**, actualización en **72 horas** (24 h para un operador de importancia vital con el servicio afectado) e **informe final en 15 días corridos**. Art. 8: deberes adicionales de los **operadores de importancia vital** (sistema de gestión de seguridad, registro de acciones, planes de continuidad revisados al menos cada dos años, ejercicios y simulacros, delegado de ciberseguridad). | **Sí** (servicio esencial, arts. 4, 7 y 9). Art. 8 **solo si la Agencia Nacional de Ciberseguridad (ANCI) la califica** como operador de importancia vital. |
| **NCG N° 278** de la Superintendencia de Pensiones (Compendio, Libro V, Título XVIII, Cap. II "Modelo de Gestión de Seguridad de la Información y Ciberseguridad") | Controles técnicos D.1 a D.10, entre ellos: D.5 a) menor privilegio, D.5 b) **más de un factor de autenticación**, D.5 e) accesos privilegiados; D.6 a) gestión de configuración, b) **registro de eventos protegido contra alteración**, d) vulnerabilidades y parches, e) criptografía, f) gestión de cambios, i) respaldos y pruebas de restauración, j) **controles en redes y comunicaciones**, k) protección de transacciones en redes públicas; D.9 recuperación de TIC y **redundancias**; D.10 cumplimiento técnico. B.2 gestión de incidentes. C.4 a) comunicación a la Superintendencia **"en forma inmediata"**. | **Sí** (norma sectorial obligatoria para las AFP). |
| **Ley 21.719** (modifica la Ley 19.628, protección de datos personales) | Art. 14 quinquies: medidas para la **confidencialidad, integridad, disponibilidad y resiliencia**; menciona **seudonimización y cifrado**, capacidad de **restaurar** el acceso tras un incidente y **verificación regular** de la eficacia; el responsable debe **acreditar** sus medidas. Art. 14 sexies: reportar vulneraciones a la Agencia **"sin dilaciones indebidas"** (sin plazo en horas) y comunicar a los titulares en ciertos casos (datos financieros, entre otros). | **Sí**: la AFP trata datos personales y financieros de afiliados. **Vigencia:** primer día del mes 24 tras su publicación (13-12-2024) → **1-12-2026**. Hay un proyecto de prórroga (Boletín 18.623-07) cuyo estado debe confirmarse. |
| **Ley 21.459**, delitos informáticos | Art. 1: ataque a la integridad de un sistema. Art. 2: **acceso ilícito**, que exige acceder sin autorización **"superando barreras técnicas o medidas tecnológicas de seguridad"**. El art. 16 está **derogado desde el 1-1-2025**; la exención para investigación autorizada quedó en el propio art. 2 (con inscripción ante la ANCI). | **Sí, de forma indirecta:** sin barreras técnicas, un acceso indebido podría no configurar delito. Los controles de acceso son también la condición para perseguirlo. |

## 2. Requisitos normativos → controles del proyecto (estado en QA, 24-10-2026)

| Requisito | Fuente | Control del proyecto | Estado |
|---|---|---|---|
| Autenticación multifactor | NCG 278 D.5 b) | Meraki: 2FA obligatorio (M1) | ✅ aplicado 24-10 |
| | | AWS: MFA en usuarios IAM personales; sin usuarios compartidos (A5) | ⚠️ usuario compartido `Cursor` vigente |
| | | Equipos del lab: acceso administrativo por RADIUS (R1) | ⚠️ simulado (usuario de prueba en curso) |
| Menor privilegio y control de accesos | NCG 278 D.5 a), e); Ley 21.459 art. 2 | Firewalls F1–F7 (fw1, fwa, fwb), AAA segmentado, SG propio de QA | ✅ |
| Bloqueo e inactividad de sesiones | NCG 278 D.5 c) | Meraki M2 (5 intentos, 30 min) | ✅ aplicado 24-10 |
| Registro de eventos protegido | NCG 278 D.6 b); Ley 21.663 art. 8 b) | Syslog central (equipos del lab), retención 90 días | ✅ envío · ⚠️ protección contra alteración pendiente |
| | | Meraki M4: registros por syslog o API | ⚠️ pendiente |
| Gestión de configuración y de cambios | NCG 278 D.6 a), f) | **SoT versionada en Git + detección de drift + PR** (núcleo de NetEnforcer) | ✅ |
| Vulnerabilidades | NCG 278 D.6 d) | Auditorías por tipo, escaneo de secretos | ✅ parcial |
| Criptografía y redes públicas | NCG 278 D.6 e), k); Ley 21.719 art. 14 quinquies | IPsec, discos EBS cifrados | ✅ |
| | | Dashboard solo por HTTPS con inicio de sesión (A2) | ❌ |
| Controles en redes | NCG 278 D.6 j) | Segmentación (perímetro, núcleo, LAN, AAA), filtros BGP, VRRP | ✅ |
| | | Firewall L3 de Meraki con denegación explícita (M3, MRK-09) | ❌ |
| | | Autenticación entre routers OSPF (R2) | ❌ |
| Respaldos y restauración | NCG 278 D.6 i); Ley 21.719 art. 14 quinquies | AMI, respaldos de Meraki, reversiones probadas | ✅ |
| Redundancia y recuperación | NCG 278 D.9; Ley 21.663 art. 8 c) | Topología de alta disponibilidad con pruebas de falla medidas | ✅ en QA |
| Gestión y reporte de incidentes | NCG 278 B.2 y C.4; Ley 21.663 art. 9; Ley 21.719 art. 14 sexies | Procedimiento de respuesta con plazos (3 h / 72 h / 15 días; inmediato a la SP) y módulo de alertas | ❌ pendiente (R4) |
| Verificación periódica | NCG 278 D.10 b); Ley 21.719 art. 14 quinquies | Pre-auditoría y auditoría formal (consola R4) | ⚠️ en construcción |

## 3. Fuentes

- Ley 21.663: [BCN/LeyChile](https://www.bcn.cl/leychile/navegar?idNorma=1202434)
- Ley 21.719: [BCN/LeyChile](https://www.bcn.cl/leychile/navegar?idNorma=1209272)
- Ley 21.459: [BCN/LeyChile](https://www.bcn.cl/leychile/navegar?idNorma=1177743)
- NCG 278, Compendio SP, Libro V, Título XVIII, Cap. II: [spensiones.cl](https://www.spensiones.cl/portal/compendio/596/w3-propertyvalue-10526.html)
- Prórroga de la Ley 21.719 (Boletín 18.623-07), por confirmar: [Cariola, septiembre 2026](https://www.cariola.cl/app/uploads/2026/09/Alerta-legal_-2septiembre.pdf)
