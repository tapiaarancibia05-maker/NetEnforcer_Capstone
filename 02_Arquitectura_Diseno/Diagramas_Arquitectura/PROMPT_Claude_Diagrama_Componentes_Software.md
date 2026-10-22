# Prompt Claude — Diagrama de componentes (software NetEnforcer)

Copia todo el bloque **«PROMPT PARA CLAUDE»** a Claude (Artifacts / Projects).
Pídele el diagrama en **Mermaid `C4Context` o `flowchart`**, más una versión
exportable (descripción para draw.io o SVG conceptual). No inventes vendors ni
módulos fuera del stack listado.

---

## PROMPT PARA CLAUDE

Eres arquitecto de software NetDevOps. Diseña un **diagrama de componentes /
arquitectura de software** del proyecto académico **NetEnforcer** (capstone
Ingeniería en Conectividad y Redes).

### Qué es NetEnforcer

Pipeline GitOps para detectar *configuration drift* en redes de laboratorio:
compara el estado real de equipos contra una Única Fuente de Verdad (SoT) en
Git, notifica y (en el futuro) puede remediar. Objetivo: detección &lt; 5 minutos.

### Stack obligatorio (no agregues otros)

| Pieza | Tecnología |
|-------|------------|
| Lenguaje | Python 3.10+ |
| Orquestación / extract | Nornir 3.x + Netmiko/NAPALM; FRR vía `docker exec` |
| Meraki | Dashboard API (`MERAKI_API_KEY`) |
| Diff | Motor propio LCS + normalización + clasificación |
| SoT | GitHub `04_Source_of_Truth/` (FRR, fw1 iptables, Meraki texto) |
| API | FastAPI (`netenforcer-api`, puerto 8000) |
| UI | Dashboard NOC HTML / React (consume `/api`) |
| Lab | EC2 AWS + Containerlab (`clab-netenforcer-dev-*`) |
| CI | GitHub Actions |
| Auth lab AAA | FreeRADIUS + syslog (atribución) |

### Módulos Python reales (bajo `03_Codigo_Fuente/src/netenforcer/`)

- `extractor/` — running-config lab + Meraki API  
- `diff_engine/` — normalize, LCS, classify; `meraki_devices` (hijos por serial)  
- `atribucion/` — cruza drift con syslog AAA  
- `sot/` — `sot promote` (cambio planificado → SoT)  
- `dashboard/` — FastAPI + service (devices, diff, attribution, topology)  
- `pipeline/` — cron: sync SoT → extract → diff → atribución  
- `alertas/` — Slack/Teams (si aparece, marcar como previsto / parcial)  
- `remediacion/` — rollback **Fase 6 diferida** (mostrar como futuro / deshabilitado)

### Actores / sistemas externos

- Operador / dashboard (navegador)  
- GitHub (SoT + código)  
- EC2 `netenforcer-lab` (systemd: API, lab-boot, cron pipeline)  
- Containerlab: r1–r4, sw1, fw1, radius, syslog, hosts  
- Cisco Meraki (org/red demo; MX + switches MS como inventario)  
- AWS (SG, SSM; CloudTrail ya existe — opcional en el dibujo)

### Entregables que debes producir

1. **Diagrama de componentes** claro, una sola vista principal (no saturar).  
   - Agrupa: *Cliente UI* | *API / motor* | *Persistencia extracts+SoT* | *Lab / Meraki* | *GitHub*.  
   - Flechas con etiqueta de protocolo o dato (HTTPS API, git sync, docker exec, Meraki REST).  
2. Código **Mermaid** listo para pegar en GitHub Markdown (`flowchart TB` o C4).  
3. Lista breve (viñetas) de **límites**: F6 rollback diferido; switches Meraki =
   inventario/serial, no SoT de puertos MS120; lab solo virtualizado.  
4. Título sugerido del archivo:  
   `Diagrama_Componentes_Software_NetEnforcer.md`  
   bajo `02_Arquitectura_Diseno/Diagramas_Arquitectura/`.

### Estilo

- Idioma: español (etiquetas del diagrama).  
- Aspecto profesional académico (informe de título), no marketing.  
- Evita emojis, glows y púrpuras de plantilla genérica.  
- Prefiere legibilidad: máximo ~12–15 cajas en el diagrama principal; detalles
  secundarios en nota al pie o segundo diagrama opcional “detalle motor R2”.

### No hagas

- No inventes ServiceNow, Vault, Kubernetes ni vendors fuera de Cisco/FRR/Fortinet/Meraki.  
- No dibujes producción real ni multi-cloud.  
- No reemplaces el Diff Engine por “GitHub Actions alone”.

Cuando termines, entrega primero el Mermaid y después 5–8 líneas de narrativa
para el informe final (qué muestra el diagrama y por qué).

---

*Fin del prompt.*
