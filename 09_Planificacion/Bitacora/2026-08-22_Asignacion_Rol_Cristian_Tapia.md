# Acta de asignación de rol — Cristian Tapia

**Fecha:** 22 de agosto de 2026
**Proyecto:** NetEnforcer — Capstone Ingeniería en Conectividad y Redes
**Integrante:** Cristian Tapia (cri.tapiaa@duocuc.cl)

## Rol asignado

**Rol principal: R2 — Ingeniero de Automatización y Core NetDevOps**

Responsable del núcleo lógico del sistema, específicamente:

- Fase 3 (S5-S7): Motor de extracción con Nornir + Netmiko/NAPALM.
- Fase 4 (S8-S9): Diff Engine con algoritmo LCS (Longest Common Subsequence) y clasificación de cambios.
- Fase 6 (S13-S14): Módulo de auto-remediación (rollback controlado, con y sin aprobación).
- Diseño del inventario Nornir (hosts.yaml, groups.yaml) con soporte multi-vendor.
- Escritura de pruebas unitarias con pytest (meta: cobertura ≥ 70 % en el core).
- Aplicación de buenas prácticas: PEP 8, Black, Flake8, type hints, logging estructurado.

**Rol adicional: Integración (transversal)**

Además del rol R2, Cristian asume la responsabilidad del **trabajo de integración** de los distintos módulos y equipos:

- Definición y mantenimiento del contrato de la API interna que consumen los otros módulos (dashboard, alertas, remediación).
- Coordinación técnica cruzada con R1 (Infraestructura), R3 (Dashboard) y R4 (CI/CD y testing).
- Validación de que los distintos componentes desarrollados por el equipo funcionen correctamente cuando se ensamblan como sistema completo.
- Puntos de sincronización explícitos con cada rol (documentados en la sección 4 del "Division de Roles del Equipo").
- Soporte en debugging de integración durante pruebas end-to-end (Fase 7).

## Justificación de la asignación

1. **Alineación con proyecciones profesionales:** interés declarado en desempeñarse como Ingeniero DevOps/NetDevOps.
2. **Autoevaluación de competencias:** nivel Excelente Dominio (ED) en Programación de Algoritmos y Diseño de soluciones con tendencias tecnológicas.
3. **Asignaturas favoritas:** SDN-NFV, Prototipado, Programación de Algoritmos, Transformación Digital.
4. **Experiencia laboral complementaria:** ingeniero de campo en Movistar planta externa, configura equipos Cisco y Huawei diariamente en Servicios Privados. Esta experiencia aporta ventaja competitiva al validar comandos y comportamiento multi-vendor.
5. **Historial de liderazgo demostrado:** organizó y coordinó la preparación integral del proyecto (estructura, documentación, investigación de infraestructura, división de roles). Esta iniciativa sustenta el rol transversal de integración.

## Competencias del perfil de egreso ejercidas

Este rol combina las siguientes competencias del perfil de egreso:

- **C13 — Programar algoritmos para automatizar tareas** (Muy Alta, núcleo).
- **C8 — Diseñar soluciones de conectividad con tendencias tecnológicas** (Muy Alta).
- **C6 — Administrar la red de datos en empresas de gran tamaño** (Muy Alta).
- **C7 — Monitorear cumplimiento de políticas de seguridad** (Muy Alta).
- **C11 — Gestionar mecanismos de seguridad y protección** (Muy Alta).
- **C3 — Realizar soporte de redes de acceso** (Alta, reforzada por experiencia Movistar).

## Asignación final del equipo (ratificada)

| Rol | Integrante | Enfoque |
|---|---|---|
| **R1** | María Constanza Bravo | Ingeniera de Infraestructura de Red y Laboratorio |
| **R2** | Cristian Tapia | Ingeniero de Automatización y Core NetDevOps + Integración |
| **R3** | Isidora Jaramillo | Desarrolladora Full-Stack: Dashboard, UX y Notificaciones |
| **R4** | Giovanni Borzone | Ingeniero de Ciberseguridad, Testing y Gestión de Proyecto |

## Firmas

- Cristian Tapia (R2 + Integración): __________________
- María Constanza Bravo (R1 Infraestructura): __________________
- Isidora Jaramillo (R3 Full-Stack): __________________
- Giovanni Borzone (R4 CI/CD / Testing / PM): __________________

**Fecha de ratificación en reunión de equipo:** [pendiente reunión de kickoff]
