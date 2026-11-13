# Prompt Claude — Diagrama de secuencia (pipeline NetEnforcer)

Copia todo el bloque **«PROMPT PARA CLAUDE»** a Claude. Pídele un **diagrama de
secuencia UML** de **una corrida completa** del pipeline (cron ~5 min) más un
flujo corto opcional de **promote** (cambio planificado). Salida preferida:
**Mermaid `sequenceDiagram`**.

---

## PROMPT PARA CLAUDE

Eres arquitecto NetDevOps. Diseña un **diagrama de secuencia** del ciclo de
operación de **NetEnforcer** en el Laboratorio Productivo (PRD) (EC2 + Containerlab +
Meraki API).

### Escenario A — Pipeline periódico (principal; dibujar completo)

Actores / lifelines (usa estos nombres o equivalentes cortos):

1. `Cron` (timer ~5 min en EC2)  
2. `Pipeline` (`netenforcer pipeline` / `netenforcer-pipeline-ec2.sh`)  
3. `SyncSoT` (`sync-sot-github-ec2.sh` → GitHub, PAT read-only; auth
   `x-access-token`)  
4. `Extractor` (Nornir/docker exec FRR+fw1; `netenforcer meraki` Dashboard API)  
5. `DiffEngine` (normalize + LCS + classify; Meraki agregado + hijos por serial)  
6. `Atribucion` (syslog host/contenedor AAA)  
7. `API` (FastAPI lee extracts + SoT; no es quien corre el cron)  
8. `Dashboard` (UI NOC / React)  
9. `LabFRR` (contenedores r1–r4, sw1, fw1)  
10. `MerakiAPI`  
11. `GitHub` (SoT)

Secuencia esperada (puedes compactar mensajes, no omitas fases):

1. Cron dispara Pipeline.  
2. Pipeline → SyncSoT → GitHub: clona/actualiza `04_Source_of_Truth/`.  
3. Pipeline → Extractor → LabFRR: extract running-config (hosts monitoreados).  
4. Pipeline → Extractor → MerakiAPI: snapshot org/red (VLANs, firewall, VPN,
   devices); manejar 429 como nota (reintentos).  
5. Extracts a disco (`extracted_configs/`).  
6. DiffEngine: SoT vs extract por host (`r1`…`fw1`, `meraki`); dispositivos
   Meraki nuevos → ids lógicos `meraki-<serial>`.  
7. Si hay drift: Atribucion lee syslog AAA y correlaciona (ej. operador1).  
8. Dashboard → API: `GET /api/devices`, `GET /api/devices/{id}` (diff),
   attribution; API lee estado ya materializado en disco (no re-extrae en cada
   click, salvo refresh explícito si existe).

Notas a incluir en el diagrama o en cajas `Note`:

- Tras stop/start EC2: `lab-boot` redeploy + OSPF antes de confiar en extracts.  
- Fase 6 rollback: **no** está en este flujo (diferida).  
- Meraki switches: diff de inventario (device line), no puertos MS120.

### Escenario B — Promote (secundario; diagrama corto aparte)

Lifelines: `Operador`, `CLI` (`netenforcer sot promote`), `Extractor` (extract
previo), `SotModule`, `GitHub`, `SyncSoT` (siguiente pipeline).

Flujo:

1. Cambio **planificado** ya aplicado en lab (o aceptado).  
2. Extract fresco del host.  
3. `sot promote <host> --ticket CHG-…` escribe SoT local.  
4. Commit/push a GitHub (humano o proceso acordado).  
5. Próximo SyncSoT + Diff → **sync** (sin drift).  
6. **No** promover `meraki` sin `--force` ni sin acuerdo del equipo (demo).

### Entregables

1. Mermaid `sequenceDiagram` del Escenario A (principal).  
2. Mermaid corto del Escenario B (promote).  
3. Leyenda de colores/estilos si usas `rect` / `alt` (ej. rama “con drift” vs
   “sin drift”).  
4. Título sugerido:  
   `Diagrama_Secuencia_Pipeline_NetEnforcer.md`  
   en `02_Arquitectura_Diseno/Diagramas_Arquitectura/`.  
5. Párrafo (5–8 líneas) para el informe: qué ciclo demuestra y el SLA &lt; 5 min.

### Estilo

- Español en mensajes y notas.  
- Académico, claro, sin sobrecargar: máximo ~1 pantalla útil por diagrama.  
- Sin emojis ni estética “AI purple gradient”.

### No hagas

- No inventes cola Kafka, ServiceNow ni rollback automático activo.  
- No pongas el Diff Engine dentro del navegador.  
- No uses SSH público al lab como camino normal (acceso ops: SSM).

Entrega primero los dos Mermaid y luego la narrativa breve.

---

*Fin del prompt.*
