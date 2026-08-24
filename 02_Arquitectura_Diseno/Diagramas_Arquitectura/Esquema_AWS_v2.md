# Esquema AWS NetEnforcer — v2 (créditos a dic 2026)

Para presentar al equipo. Complementa `05_Laboratorio/Solucion_Infra_AWS_v2_Creditos.md`.

---

## Vista 1 — Dónde trabaja cada uno

```mermaid
flowchart LR
  subgraph equipo["Equipo (casas)"]
    C[Cristian PC + lab Docker]
    Co[Constanza]
    I[Isidora]
    G[Giovanni]
  end

  subgraph gh["GitHub"]
    SoT["SoT 04_Source_of_Truth"]
    Code["Código extract + diff"]
  end

  subgraph aws["AWS us-east-1  ·  créditos USD 101 hasta 2 dic"]
    EC2["EC2 netenforcer-lab\nt3.large 8 GB\nSTOP si no hay demo"]
  end

  C -->|desarrollo diario| Code
  C -->|desarrollo diario| SoT
  Co -->|SSH / Tailscale solo demos| EC2
  I -->|SSH / Tailscale solo demos| EC2
  G -->|SSH / Tailscale solo demos| EC2
  EC2 -->|cron 5 min cuando está ON| SoT
  Code --> EC2
```

---

## Vista 2 — Dentro de AWS (una sola VM)

```mermaid
flowchart TB
  Internet((Internet))
  TS[Tailscale mesh]

  subgraph vpc["VPC vpc-netenforcer  10.10.0.0/16"]
    IGW[Internet Gateway]
    subgraph sub["Subnet pública  ·  us-east-1a"]
      SG["SG: SSH 22 solo IPs/Tailscale\n(sin 80/443 abiertos a 0.0.0.0/0)"]
      subgraph vm["EC2 netenforcer-lab  ·  t3.large"]
        D[Docker + Containerlab]
        P[Python NetEnforcer + cron]
        subgraph clab["Red clab 172.20.20.0/24  — no es CIDR de la VPC"]
          R1[r1 FRR]
          R2[r2]
          R3[r3]
          R4[r4]
          SW[sw1]
          H1[host1]
          H2[host2]
        end
      end
    end
  end

  Internet --> IGW
  IGW --> SG
  TS --> SG
  SG --> vm
  D --> clab
  P -->|docker exec o SSH interno| R1
  P --> R2
```

---

## Vista 3 — Flujo de un ciclo (cuando la EC2 está encendida)

```mermaid
sequenceDiagram
  participant Cron
  participant Extract
  participant Diff
  participant Git as SoT en GitHub
  participant Lab as FRR en Docker

  Cron->>Extract: cada 5 min
  Extract->>Lab: running-config
  Extract->>Diff: texto extraído
  Diff->>Git: lee configs aprobadas
  Diff-->>Cron: OK o DRIFT
  Note over Cron,Git: El SoT no se escribe solo. Cambio aprobado = commit.
```

---

## Texto para pizarra / WhatsApp

```
                    GITHUB (SoT + código)
                           ▲
                           │ pull / commit
        ┌──────────────────┴──────────────────┐
        │                                     │
   PC Cristian                          AWS  (ON solo demo)
   lab Docker local                     t3.large 8 GB
   extract/diff diario                  Docker+clab+Python
                                        172.20.20.0/24 DENTRO
        │                                     │
        └──────── Tailscale / SSH ────────────┘
                      equipo R1 R3 R4

  Créditos ~USD 101  →  2 dic 2026
  NO: t3.xlarge 24/7   NO: 2da EC2   NO: Nokia permanente
```

---

## Qué hay hoy vs este esquema

| Hoy (23 ago) | Objetivo v2 |
|--------------|-------------|
| `t3.micro` running | `t3.large` + **stop** |
| SSH 22/80/443/3080 a internet | Solo 22 a IPs/Tailscale |
| Sin cron | Cron en la misma VM |
| Key `key` | Key `netenforcer-lab` |
