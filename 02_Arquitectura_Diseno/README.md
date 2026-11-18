# 02 — Arquitectura y diseño

Documentación de despliegue, decisiones (ADR), diagramas y modelo de datos de
**NetEnforcer**. Alineada al estado operativo de **noviembre 2026**.

> **Para Informe / defensa / WhatsApp del equipo:** usar los **Word (`.docx`)** y las
> **imágenes (`.png` / `.jpg`)**. Los `.md` son solo respaldo técnico en Git.
> Índice listo para abrir: `Indice_Entregables_Arquitectura.docx`.

## Ambiente activo

| Ambiente | Instancia | Uso |
|---|---|---|
| **PRD (activo)** | `netenforcer-lab` (`m7i-flex.large`, `us-east-1`) | Lab HA, API, NOC, pipeline, demos |
| **QA (fuera de uso)** | `netenforcer-sandbox` | Apagada desde 02/11/2026; no desplegar salvo orden explícita |

## Entregables Word (usar estos)

| Documento | Contenido |
|---|---|
| `Indice_Entregables_Arquitectura.docx` | Lista de Word + imágenes |
| `Estrategia_Infraestructura_Virtual.docx` | Estrategia v2.0 (AWS + Containerlab + Meraki) |
| `Documento_Diseno_Arquitectura.docx` | Diseño completo + figura de despliegue |
| `Modelo_Datos/Modelo_Datos_db-sot.docx` | Modelo db-sot + figura |
| `Diagramas_Arquitectura/Esquema_AWS_Estado_Actual.docx` | Esquema AWS v3 |

## Imágenes clave

| Archivo | Uso |
|---|---|
| `Diagramas_Arquitectura/Vista_Despliegue_PRD.jpg` | Despliegue PRD |
| `Diagramas_Arquitectura/Vista_Modelo_Datos_db-sot.jpg` | Modelo datos |
| `Diagramas_Arquitectura/Diagrama_Componentes_Software_NetEnforcer.png` | Componentes (R2) |
| `Diagramas_Arquitectura/NetEnforcer_Diagrama_Comision_16x9.png` | Comisión |
| `Diagramas_Red/Topologia_NetEnforcer_PRD_2026-11-12.jpg` | Topología red (R1) |
| `Diagramas_Red/Direccionamiento_IP_Capa3_NetEnforcer_PRD_2026-11-12.jpg` | L3 (R1) |

## Respaldo Markdown / ADR (Git)

| Documento | Contenido |
|---|---|
| `Documento_Diseno_Arquitectura.md` | Misma info que el Word (fuente editable) |
| `Modelo_Datos/` | Notas + Word |
| `Diagramas_Arquitectura/` | ADR-001 / ADR-001-A, prompts, SVG |
| `Diagramas_Flujo/` | Remisión a flujos en el documento de diseño |

## Diagramas de arquitectura (detalle)

| Archivo | Notas |
|---|---|
| `ADR-001_Eleccion_Cloud_Provider.md` | Decisión AWS vs Oracle (ago-2026); ver apéndice «estado actual» |
| `ADR-001-A_Sizing_EC2_Creditos.md` | Sizing `m7i-flex.large` y disciplina de apagado |
| `Esquema_AWS_v3_Estado_Actual.md` | Esquema operativo nov-2026 (SSM, HTTPS, HA) |
| `Esquema_AWS_v2.md` | Histórico (ago-2026: Tailscale / t3); no usar para despliegue |
| `Diagrama_Componentes_Software_NetEnforcer.md` (+ PNG/SVG) | Componentes de software (R2) |
| `NetEnforcer_Diagrama_Comision_16x9.png` | Vista «cómo funciona» para la comisión |

## Diagramas de red (R1)

| Archivo | Notas |
|---|---|
| `Topologia_NetEnforcer_PRD_2026-11-12.jpg` | Topología PRD vigente |
| `Direccionamiento_IP_Capa3_NetEnforcer_PRD_2026-11-12.jpg` | Direccionamiento L3 PRD |
| `Topologia_NetEnforcer_QA_2026-10-29.jpg` | Histórico QA (sandbox) |

## Fuentes de verdad relacionadas

- Lab: `05_Laboratorio/dev/propuesta_ha/`
- SoT: `04_Source_of_Truth/` (ramas `main` / `prd/sot`; `qa/sot` histórica)
- Código: `03_Codigo_Fuente/src/netenforcer/`
- Planificación: `09_Planificacion/PROMPT_MAESTRO.md`, `BITACORA.md`

**Última revisión de este índice:** 13/11/2026 (R2).
