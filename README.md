# NetEnforcer — Proyecto de Título

**Pipeline NetDevOps "GitOps" para Detección y Remediación de Desviación de Configuraciones (Configuration Drift) en Redes Empresariales**

- **Carrera:** Ingeniería en Conectividad y Redes
- **Estudiante:** Isidora Jaramillo
- **Fecha:** Agosto 2026
- **Duración estimada:** 16 semanas (7 fases, sprints de 2 semanas)

---

## Descripción

NetEnforcer es una solución automatizada basada en principios **NetDevOps / GitOps** que audita continuamente los equipos de infraestructura de red, detecta desviaciones respecto a una configuración base aprobada (Source of Truth) y reduce el tiempo de detección de cambios no autorizados de horas/días a menos de **5 minutos**, permitiendo visualización detallada y remediación automatizada.

## Ciclo de operación (5 fases)

1. **Definición (SoT):** repositorio Git como única fuente de verdad (YAML/JSON).
2. **Extracción (Pull):** orquestador Nornir extrae `running-config` vía SSH/API.
3. **Comparación (Diff):** motor con algoritmo LCS identifica adiciones/eliminaciones/modificaciones.
4. **Alerta:** notificación a Slack/Teams con severidad e impacto.
5. **Acción:** rollback automático o incorporación del cambio al SoT.

## Stack tecnológico

| Componente | Tecnología |
|---|---|
| Lenguaje | Python 3.x |
| Orquestación | Nornir |
| Conexión multi-vendor | Netmiko / NAPALM |
| Source of Truth | Git (GitHub / GitLab) |
| CI/CD | GitHub Actions |
| Notificaciones | Slack / Teams API |
| Laboratorio | GNS3 / EVE-NG |
| Vendors | Cisco IOS/IOS-XE, Fortinet FortiOS |

## Estructura del repositorio

```
NetEnforcer_Capstone/
├── 01_Documentacion/         Anteproyecto, informe final, marco teórico, manuales, actas
├── 02_Arquitectura_Diseno/   Diagramas de red, flujo, arquitectura y modelo de datos
├── 03_Codigo_Fuente/         Código Python: extractor, diff engine, alertas, remediación, dashboard
├── 04_Source_of_Truth/       Configuraciones base versionadas (Cisco, Fortinet)
├── 05_Laboratorio/           Proyectos GNS3/EVE-NG, topologías y scripts de setup
├── 06_CI_CD/                 Workflows de GitHub Actions
├── 07_Pruebas/               Casos, resultados y métricas
├── 08_Presentaciones/        Avances y defensa final
├── 09_Planificacion/         Carta Gantt, sprints y bitácora
└── 10_Referencias/           Papers, estándares (ISO 27001, NIST, IEEE 802.1Q), documentación técnica
```

## Fases del proyecto

| # | Fase | Duración | Entregable |
|---|---|---|---|
| 1 | Investigación | 2 semanas | Documento de diseño |
| 2 | Infraestructura | 2 semanas | Laboratorio operativo |
| 3 | Motor Core (extracción) | 3 semanas | Script funcional |
| 4 | Diff Engine | 2 semanas | Motor de diff |
| 5 | Alertas + UI | 3 semanas | Dashboard + alertas |
| 6 | Remediación | 2 semanas | Auto-remediación |
| 7 | Testing + Cierre | 2 semanas | Informe final |

## Alcance

**Dentro del alcance:** 3-5 equipos virtualizados, multi-vendor Cisco/Fortinet, drift en L2/L3 y firewall, dashboard con visor diff, módulo de rollback.

**Fuera del alcance:** producción real, más de 2 vendors, integración con ITSM (ServiceNow/BMC), gestión empresarial de credenciales.

## Instalación (referencial)

```bash
cd 03_Codigo_Fuente
python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows
pip install -r requirements.txt
```

## Alineación con perfil de egreso

- Diseño e implementación de redes corporativas (Alta)
- Automatización de infraestructuras (Muy Alta)
- Gestión de controles de ciberseguridad (Alta)
