# Procedimiento de respuesta a incidentes de seguridad — NetEnforcer / caso AFP UNO

> Versión 1.0 · 24-10-2026 · R4 (ciberseguridad). Cumple el control "gestión y reporte de incidentes" de
> `MARCO_NORMATIVO.md`: NCG 278 (B.2 y C.4), Ley 21.663 (arts. 7 y 9) y Ley 21.719 (art. 14 sexies).
> En el proyecto académico los reportes externos se simulan; el procedimiento describe cómo operaría AFP UNO.

## 1. Alcance

Incidentes que afecten la confidencialidad, integridad o disponibilidad de la red de AFP UNO: el sitio
Meraki (MX100 y MS120), la red simulada en AWS (borde, firewalls, núcleo, acceso y módulo AAA) y la
plataforma NetEnforcer. Incluye cambios no autorizados de configuración (drift), que NetEnforcer detecta.

## 2. Fuentes de detección

| Fuente | Qué detecta |
|---|---|
| **NetEnforcer (drift)** | Cambios de configuración fuera de la SoT, con severidad high, medium o low |
| **Syslog central** | Cambios de vecinos BGP y OSPF, descartes de los firewalls (`FW*-DROP`), accesos AAA |
| **Eventos de Meraki** (por API → syslog) | Cambios en el panel, eventos de los MX y los MS |
| **CloudTrail / SSM** | Encendido y apagado de instancias, sesiones y cambios en la cuenta AWS |
| **Monitoreo de disponibilidad** | Equipos fuera de línea, túneles caídos, conmutaciones por falla |

## 3. Clasificación

| Nivel | Criterio | Ejemplos |
|---|---|---|
| **Crítico** | Afecta un servicio esencial o datos de afiliados; **efecto significativo** según Ley 21.663 (art. 27) | Caída de la conectividad del sitio, acceso indebido a RADIUS o syslog, exfiltración |
| **Alto** | Drift de severidad high no autorizado en borde, firewalls o núcleo; caída de un equipo redundante | Regla de firewall abierta, vecino BGP alterado, conmutación inesperada de fwa a fwb |
| **Medio** | Drift medium; intentos de acceso rechazados repetidos | Cambio de VLAN, ráfagas de `FW*-DROP` |
| **Bajo** | Drift low o cambio planificado sin ticket | Descripción de interfaz modificada |

Todo drift **sin ticket de cambio aprobado** se trata como incidente hasta demostrar lo contrario.

## 4. Roles

| Rol | Responsable | Función |
|---|---|---|
| Coordinación del incidente | R4 (ciberseguridad) | Clasifica, coordina, registra y prepara los reportes |
| Infraestructura AWS y lab | R1 | Contención y recuperación en la red simulada y las EC2 |
| Plataforma y SoT | R2 | Motor, SoT y evidencias de drift; RADIUS, syslog y cuenta AWS |
| Dashboard y sitio Meraki | R3 / Product Owner | Comunicación con AFP UNO y acceso físico al DC |
| Dirección de AFP UNO | Cliente | Decide la comunicación externa (Superintendencia, ANCI, afiliados) |

## 5. Flujo (NCG 278, B.2)

1. **Detección y registro:** abrir el registro del incidente (fecha y hora de conocimiento, fuente, equipos).
2. **Clasificación** según la sección 3. Si es crítico, se activan de inmediato los plazos de la sección 6.
3. **Contención:** aislar el equipo o revertir el cambio con la SoT (reversión controlada; la remediación
   automática está diferida por acuerdo con el cliente).
4. **Erradicación:** eliminar la causa (credencial comprometida, regla indebida, acceso no autorizado).
5. **Recuperación:** volver a la configuración de la SoT y verificar (pre-auditoría y SYNC en NetEnforcer).
6. **Análisis de causa raíz y lecciones aprendidas:** actualizar controles, línea base y SoT.
7. **Cierre:** informe final y evidencias protegidas (registros, extracts, diff de NetEnforcer).

## 6. Plazos de comunicación (verificados en los textos oficiales)

| Destinatario | Cuándo | Plazo | Fuente |
|---|---|---|---|
| **Superintendencia de Pensiones** | Incidente que pueda comprometer la seguridad, la información de afiliados o la reputación del sistema | **Inmediato** | NCG 278, C.4 a) |
| **CSIRT Nacional (ANCI)** — alerta temprana | Incidente con efecto significativo en un servicio esencial | **Máximo 3 horas** desde que se conoce | Ley 21.663, art. 9 a) |
| CSIRT Nacional — actualización | Ídem | **Máximo 72 horas** (24 h si es operador de importancia vital y el servicio está afectado) | Ley 21.663, art. 9 b) |
| CSIRT Nacional — informe final | Ídem | **Máximo 15 días corridos** desde la alerta temprana | Ley 21.663, art. 9 c) |
| **Agencia de Protección de Datos** | Vulneración con riesgo razonable para los titulares | **Sin dilaciones indebidas** (vigente desde el 1-12-2026) | Ley 21.719, art. 14 sexies |
| **Afiliados afectados** | Si se vulneran datos sensibles o financieros | En lenguaje claro y sencillo | Ley 21.719, art. 14 sexies |
| Directorio de AFP UNO | Estado de la seguridad y ciberseguridad | Informe mensual | NCG 278, C.4 |

## 7. Plantilla de alerta temprana (3 horas)

- Institución y contacto (delegado de ciberseguridad, si existe).
- Fecha y hora de detección y de conocimiento.
- Servicio esencial afectado y alcance preliminar (sitio, equipos, usuarios).
- Tipo de incidente según la taxonomía de la ANCI.
- Medidas de contención aplicadas.
- Indicadores de compromiso conocidos (IP, cuentas, cambios de configuración detectados por NetEnforcer).

## 8. Evidencia y ejercicios

- La evidencia (syslog, extracts, diff, CloudTrail) se conserva y se protege contra alteración (NCG 278
  D.6 b); la retención vigente del syslog es de 90 días.
- **Simulacros:** las pruebas de drift y de conmutación por falla del proyecto sirven como ejercicios
  (Ley 21.663, art. 8 d). Cada ejercicio registra el tiempo de detección y de recuperación.
