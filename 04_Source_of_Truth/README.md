# Source of Truth (SoT)

Configs aprobadas versionadas en Git. El Diff Engine compara el estado
extraído del lab contra estos archivos.

**Fuente de verdad:**

| Ambiente | Rama Git | Nota |
|----------|----------|------|
| **PRD** (lab canónico) | `main` | r1–r4, sw1, fw1, meraki |
| **QA** (sandbox HA) | `qa/sot` | r1–r4, isp1/isp2, fw1, fwa/fwb, meraki (MX/MS) |

En la EC2 el pipeline hace `git fetch` de esta carpeta antes de cada diff
(`sync-sot-github-ec2.sh`); en QA usa `NETENFORCER_GIT_BRANCH=qa/sot`.

Registro canónico en código: `03_Codigo_Fuente/src/netenforcer/config/sot_registry.py`

## Cambio planificado → incorporar a la SoT (promote)

Cuando el lab **ya tiene** el cambio aprobado y Git está atrasado, no es un
incidente: hay que **actualizar la SoT**.

```powershell
# 1. Extract fresco
netenforcer extract --host r1

# 2. Revisar qué se incorporaría (sin escribir)
netenforcer sot promote r1 --ticket CHG-042 --dry-run

# 3. Escribir SoT local
netenforcer sot promote r1 --ticket CHG-042

# 4. Versionar
git add 04_Source_of_Truth/
git commit -m "sot: CHG-042 promover r1 (cambio planificado)"
git push origin main
```

La EC2 toma la nueva SoT en el próximo sync/pipeline → el host pasa a `sync`.

| Situación | Acción |
|-----------|--------|
| Cambio **no autorizado** | Rollback (Fase 6) — no promote |
| Cambio **planificado** (lab FRR/fw1) | `netenforcer sot promote` |
| Drift **demo Meraki** (VLAN rename / PRUEBANET_ENFORCER) | **No promover** (bloqueado salvo `--force`) |

Módulo: `03_Codigo_Fuente/src/netenforcer/sot/`

## FRR (routers y switch L3)

| Host | Archivo | Rol |
|------|---------|-----|
| r1 | `frr/r1.conf` | RID 1.1.1.1, core |
| r2 | `frr/r2.conf` | RID 2.2.2.2, core |
| r3 | `frr/r3.conf` | RID 3.3.3.3, distribución |
| r4 | `frr/r4.conf` | RID 4.4.4.4, distribución |
| sw1 | `frr/sw1.conf` | RID 5.5.5.5, L3 switch (FRR) — solo PRD |
| isp1 | `frr/isp1.conf` | BGP AS 65100 — solo QA |
| isp2 | `frr/isp2.conf` | BGP AS 65200 — solo QA |

## Firewall (iptables)

| Host | Archivo | Formato |
|------|---------|---------|
| fw1 | `fw1/fw1.rules` | `iptables-save` tabla *filter* (normalizado en diff) |
| fwa | `fw/fwa.rules` | Perímetro HA — solo QA |
| fwb | `fw/fwb.rules` | Perímetro HA — solo QA |

## Meraki (Dashboard API)

| Host | Archivo | Formato |
|------|---------|---------|
| meraki | `meraki/netenforcer_duoc.txt` | Texto estable (org, MX, VLAN, firewall, VPN) |

**Modo auditoría (desde 2026-09-25):** la SoT refleja el estado **aprobado**
del lab Duoc (extract Dashboard API). Tras el sync en EC2, `meraki` debe
verse `sync`. Cualquier cambio posterior en el Dashboard = **drift**.

Para incorporar un cambio planificado en el MX:

```powershell
netenforcer meraki
netenforcer sot promote meraki --ticket CHG-XXX --force
git add 04_Source_of_Truth/meraki/ && git commit && git push
```

Extract lab AWS: `iptables-save -t filter` vía SSM (`probar-r2-aws.ps1`).
