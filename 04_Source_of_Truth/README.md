# Source of Truth (SoT)

Configs aprobadas versionadas en Git. El Diff Engine compara el estado
extraído del lab contra estos archivos.

**Promote A2 (2026-11):** la SoT de `main` (PRD) incorporó la topología HA que
vivía en `qa/sot` (isp/fwa/fwb/acc*, FRR HA, fw1, Meraki baseline). QA sigue
sincronizando desde la rama `qa/sot`; PRD desde `main`.

| Ambiente | Rama Git | EC2 |
|----------|----------|-----|
| **PRD** | `main` → `04_Source_of_Truth/` | `netenforcer-lab` |
| **QA** | `qa/sot` → `04_Source_of_Truth/` | `netenforcer-sandbox` |

En la EC2 el pipeline hace `git fetch` de esta carpeta antes de cada diff
(`sync-sot-github-ec2.sh`); en QA usa `NETENFORCER_GIT_BRANCH=qa/sot`.

Registro canónico: `03_Codigo_Fuente/src/netenforcer/config/sot_registry.py`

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

# 4. Versionar (PR a main; nunca push directo)
git add 04_Source_of_Truth/
git commit -m "sot: CHG-042 promover r1 (cambio planificado)"
```

| Situación | Acción |
|-----------|--------|
| Cambio **no autorizado** | Rollback (Fase 6) — no promote |
| Cambio **planificado** (lab FRR/fw) | `netenforcer sot promote` |
| Drift **demo Meraki** (VLAN rename / PRUEBANET_ENFORCER) | **No promover** (bloqueado salvo `--force`) |

Módulo: `03_Codigo_Fuente/src/netenforcer/sot/`

## FRR (borde, core e ISP)

| Host | Archivo | Rol |
|------|---------|-----|
| r1 | `frr/r1.conf` | Borde / core HA |
| r2 | `frr/r2.conf` | Borde / core HA |
| r3 | `frr/r3.conf` | Núcleo HA (VRRP) |
| r4 | `frr/r4.conf` | Núcleo HA (VRRP) |
| isp1 | `frr/isp1.conf` | ISP simulado (BGP) |
| isp2 | `frr/isp2.conf` | ISP simulado (BGP) |
| sw1 | `frr/sw1.conf` | Legacy (no monitoreado en HA; lab usa acc*) |

## Firewall (iptables)

| Host | Archivo | Formato |
|------|---------|---------|
| fw1 | `fw1/fw1.rules` | `iptables-save` tabla *filter* (módulo AAA) |
| fwa | `fw/fwa.rules` | Par HA perimetral |
| fwb | `fw/fwb.rules` | Par HA perimetral |

## Switches de acceso L2

| Host | Archivo | Formato |
|------|---------|---------|
| acc1 | `l2/acc1.conf` | Bridge Linux `br0` (LAN A) |
| acc2 | `l2/acc2.conf` | Ídem (LAN B) |
| acc3 | `l2/acc3.conf` | Ídem (LAN C) |
| sw-transito-aaa | `l2/sw-transito-aaa.conf` | Tránsito núcleo ↔ fw1 AAA |

## Meraki (Dashboard API)

| Host | Archivo | Formato |
|------|---------|---------|
| meraki | `meraki/netenforcer_duoc.txt` | Texto estable (org, MX, VLAN, firewall, VPN) |

**Modo auditoría:** la SoT refleja el estado **aprobado**. Tras el sync en EC2,
`meraki` debe verse `sync` salvo cambios reales en el Dashboard.

Extract lab AWS: `iptables-save -t filter` vía SSM.
