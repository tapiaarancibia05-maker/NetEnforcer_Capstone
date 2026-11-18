# Esquema AWS NetEnforcer — v3 (estado actual)

**Fecha:** 13/11/2026 · **Reemplaza como guía de despliegue a:** `Esquema_AWS_v2.md` (histórico).  
**Decisiones:** ADR-001, ADR-001-A · **Estrategia:** `Estrategia_Infraestructura_Virtual.docx` v2.0.

## Vista 1 — Quién usa qué

```mermaid
flowchart LR
  subgraph equipo["Equipo"]
    C[Cristian R2]
    Co[Constanza R1]
    I[Isidora R3]
    G[Giovanni R4]
  end

  subgraph gh["GitHub"]
    SoT["SoT 04_Source_of_Truth\nmain / prd/sot"]
    Code["Código + CI"]
  end

  subgraph aws["AWS us-east-1"]
    PRD["EC2 netenforcer-lab PRD\nm7i-flex.large · ON solo trabajo/demo"]
    QA["EC2 netenforcer-sandbox QA\napagada / fuera de uso"]
  end

  C --> Code
  C --> SoT
  Co -->|SSM Session Manager| PRD
  I -->|HTTPS NOC + MFA| PRD
  G -->|SSM / NOC / consola R4| PRD
  PRD -->|sync SoT / commit| SoT
  Code -->|deploy a| PRD
```

## Vista 2 — Dentro de PRD (una EC2)

```mermaid
flowchart TB
  Internet((Internet))
  Adm[Administradores]

  subgraph vpc["VPC lab · us-east-1"]
    SG["Security Group\nHTTPS 443 (NOC)\nIKE/IPsec hacia Meraki\nsin SSH 22 público"]
    subgraph vm["EC2 netenforcer-lab · m7i-flex.large"]
      NGX["nginx HTTPS → NOC React"]
      API["FastAPI :8000"]
      MOT["Pipeline cron 5 min"]
      subgraph clab["Containerlab propuesta_ha · mgmt 172.20.20.0/24"]
        ISP[isp1/isp2]
        R[r1–r4 FRR]
        FW[fwa/fwb/fw1 iptables]
        ACC[acc1–acc3]
        AAA[radius · syslog · db-sot]
      end
    end
  end

  Meraki["Sitio Meraki AFP UNO\nMX / MS / MR"]

  Internet -->|HTTPS| SG
  Adm -->|SSM| vm
  SG --> NGX --> API
  MOT --> clab
  API --> AAA
  vm <-->|"IPsec IKEv2 strongSwan"| Meraki
  API -->|Dashboard API| Meraki
```

## Vista 3 — Ciclo de detección (resumen)

```mermaid
sequenceDiagram
  participant Cron
  participant Git as SoT GitHub
  participant Lab as Lab + Meraki
  participant DB as db-sot
  participant NOC as NOC

  Cron->>Git: sync SoT (main / disco EC2)
  Cron->>Lab: extract
  Cron->>Cron: diff LCS + atribución AAA/Meraki
  Cron->>NOC: publica estado
  NOC->>Lab: rollback o Actualizar SoT
  NOC->>DB: audit_events (+ change_control si hay SOT_HISTORY_DSN)
```

## Texto corto (pizarra / WhatsApp)

```
  GitHub (código + SoT)  ←→  EC2 netenforcer-lab (PRD)
                              nginx + FastAPI + cron
                              Containerlab HA + db-sot
                              IPsec → Meraki AFP UNO
  Acceso admin: SSM (no SSH público)
  Acceso NOC: HTTPS + MFA
  QA sandbox: apagada (desde 02/11/2026)
  Apagar EC2 al cerrar sesión de trabajo
```

## Diferencias vs Esquema v2 (ago-2026)

| v2 (histórico) | v3 (actual) |
|---|---|
| `t3.large` + Tailscale / SSH 22 | `m7i-flex.large` + **SSM**; HTTPS público al NOC |
| Una VM “solo demo” | PRD canónico; sandbox existe pero **fuera de uso** |
| Lab mínimo r1–r4 + sw1 | Topología **HA** `propuesta_ha` + AAA + Meraki |
| Sin PostgreSQL en el dibujo | `db-sot` (auth + auditoría NOC) |
