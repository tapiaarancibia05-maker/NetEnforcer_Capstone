# Presentación R2 — reunión equipo (25 agosto 2026)

**Presentador:** Cristian Tapia (R2)  
**Tiempo:** 8–10 min + demo opcional 3 min  
**Repo:** https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone  
**Slides HTML (abrir en Chrome):** [`2026-08-25_Presentacion_R2_Equipo.html`](./2026-08-25_Presentacion_R2_Equipo.html)  
**Topología interactiva (captura para slide):** [`../05_Laboratorio/dev/topologia.html`](../05_Laboratorio/dev/topologia.html)

---

## 0. Apertura (30 s)

> Soy R2: motor de extracción, diff engine e integración entre módulos.  
> Hoy muestro **qué ya funciona**, **cómo se ve en lab local y AWS**, y **qué falta** para el objetivo de detección en menos de 5 minutos.

---

## 1. Problema y meta (1 min)

```mermaid
flowchart LR
  A[Config aprobada en Git\nSoT] --> B{¿Running-config\nigual?}
  B -->|Sí| C[OK — sin drift]
  B -->|No| D[DRIFT detectado]
  D --> E[Alerta / rollback\nfases futuras]
```

- **Problema:** cambios no autorizados en equipos de red.  
- **NetEnforcer:** compara **Source of Truth (Git)** vs **estado real**.  
- **Meta del título:** detectar en **< 5 min** (cron en AWS — aún pendiente).  
- **Hoy:** el ciclo **extract → diff** ya corre; la automatización cada 5 min no.

---

## 2. Pipeline R2 (lo que construimos)

```mermaid
flowchart TB
  subgraph sot["Git — SoT"]
    FRR["04_Source_of_Truth/frr/\nr1.conf … sw1.conf"]
  end

  subgraph extract["Extractor (Nornir + docker exec)"]
    INV["config/inventory/hosts.yaml"]
    EXT["vtysh show running-config"]
    OUT["extracted_configs/*.txt"]
  end

  subgraph diff["Diff Engine (LCS)"]
    NORM["Normaliza ruido vtysh"]
    LCS["Algoritmo LCS línea a línea"]
    CLS["Clasifica severidad"]
  end

  LAB["Lab FRR\nlocal o AWS"] --> EXT
  INV --> EXT
  EXT --> OUT
  OUT --> NORM
  FRR --> NORM
  NORM --> LCS --> CLS
  CLS --> RES["sin drift / DRIFT"]
```

| Módulo | Estado | Evidencia |
|--------|--------|-----------|
| Extractor FRR | **Listo** | `netenforcer extract --all` |
| Diff Engine LCS | **Listo** | `netenforcer diff --all` |
| SoT FRR | **Listo** | 5 archivos en Git |
| Normalización vtysh | **Listo** | Ignora BOM + cabeceras |
| Remediación / alertas / UI | **No** | Fases 5–6 / R3 |
| Cron 5 min | **No** | Cuando EC2 esté ON programado |

---

## 3. Laboratorio (imagen para la slide)

**Topología:** 4× FRR + sw1 L3 + 2 hosts Alpine, OSPF area 0.

```
host1 ---- r1 -------- r2 ---- host2
            |          |
           r3 -------- r4
            |          |
            +--- sw1 --+
```

**Antes de la reunión:** abre `05_Laboratorio/dev/topologia.html` en Chrome y haz **captura de pantalla** (grafo + tabla). Esa imagen va en la slide 3 del HTML.

| Nodo | Mgmt | Rol |
|------|------|-----|
| r1–r4 | 172.20.20.21–24 | Routers OSPF |
| sw1 | 172.20.20.25 | L3 switch (FRR) |
| host1/2 | .31 / .32 | Hosts de prueba |

---

## 4. Integración con AWS (R1 + R2)

```mermaid
flowchart TB
  subgraph pc["PC Cristian"]
    CLI["netenforcer diff"]
    SSM["AWS SSM"]
  end

  subgraph aws["AWS us-east-1 — EC2 stopped fuera de demo"]
    VM["m7i-flex.large 8 GB\nFree plan — no t3.large"]
    DKR["Docker + Containerlab"]
    CLAB["Misma topología lab.clab.yml"]
  end

  subgraph gh["GitHub"]
    SOT["SoT + código"]
  end

  SSM --> VM
  DKR --> CLAB
  CLAB -->|extract vía SSM| CLI
  SOT --> CLI
```

**Hecho (23 ago):**
- Lab desplegado en EC2; OSPF Full; diff **sin drift** en 5 nodos.
- Script de prueba: `07_Pruebas/probar-r2-aws.ps1`.
- EC2 **apagada** al terminar (ahorro créditos).

**Capturas sugeridas para slides:**
1. Salida `PRUEBA OK` del script PowerShell.  
2. `topologia.html` con los 7 nodos running.  
3. (Opcional) `show ip ospf neighbor` en r1 vía SSM.

---

## 5. Demo en vivo (3 min) — elige una

### A) Lab local (si Docker Desktop está arriba)

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\03_Codigo_Fuente
.\venv\Scripts\activate
netenforcer extract --all
netenforcer diff --all
```

### B) Solo diff con extracts guardados (sin Docker)

Mostrar carpeta `extracted_configs/` + SoT + salida `sin drift`.

### C) Drift a propósito (si tienes SSM + EC2 encendida)

IP extra en r1 → script o diff → **DRIFT** → quitar IP → OK.

---

## 6. Roadmap honesto

```mermaid
gantt
    title Fases NetEnforcer (simplificado)
    dateFormat YYYY-MM-DD
    section Hecho
    Extractor + Diff FRR     :done, 2026-08-22, 2026-08-25
    Lab AWS + pruebas R2       :done, 2026-08-23, 2026-08-24
    section Próximo
    Tailscale equipo           :2026-08-26, 14d
    Cron 5 min en EC2          :2026-09-01, 14d
    API diff para R3           :2026-09-15, 21d
    Alertas Slack              :2026-10-01, 21d
    Rollback                   :2026-10-15, 21d
```

| Pendiente R2 | Depende de |
|--------------|------------|
| Org Tailscale + invitaciones | R2 kickoff |
| NetEnforcer dentro de EC2 | clone repo + venv en VM |
| Cron extract+diff 5 min | EC2 ON + systemd/cron |
| Contrato JSON para dashboard | Isidora (R3) |
| Cisco/Fortinet en lab | Fase posterior / créditos |

---

## 7. Qué pido al equipo

| Rol | Acción |
|-----|--------|
| **Constanza (R1)** | Budgets 40/80; Tailscale; IPs en SG |
| **Isidora (R3)** | Revisar contrato futuro del diff (JSON) |
| **Giovanni (R4)** | CI/tests cuando integremos cron |
| **Todos** | `git pull origin main` — commit `a494b3e` |

---

## 8. Cierre (15 s)

> R2 entrega **ciclo extract + diff** probado en lab local **y** en AWS.  
> Falta **operación continua** (cron, Tailscale, equipo en la VM).  
> Preguntas.

---

## Checklist pre-Meet (5 min antes)

- [ ] Abrir `2026-08-25_Presentacion_R2_Equipo.html` en Chrome (F11 pantalla completa).
- [ ] Captura de `topologia.html` pegada o mostrada en pestaña aparte.
- [ ] Si hay demo: Docker local ON **o** EC2 start + SSM.
- [ ] Enlace GitHub a mano para compartir chat.
