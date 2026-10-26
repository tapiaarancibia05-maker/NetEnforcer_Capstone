# Source of Truth (SoT)

## ⚠️ Esta rama es la SoT de QA

**Rama `qa/sot` = SoT (Source of Truth, configuración aprobada) del ambiente QA (Quality
Assurance, `netenforcer-sandbox`).** PRD (producción, `netenforcer-lab`) usa la rama `main`.

- La EC2 de QA la sigue con `NETENFORCER_GIT_BRANCH=qa/sot` en su `.env`. El pipeline sincroniza
  `04_Source_of_Truth/` desde esta rama antes de cada comparación.
- QA tiene una topología propia de alta disponibilidad (HA = High Availability): isp1/isp2,
  fwa/fwb, r1–r4 y acc1–acc3. **No es igual al lab y no hay que "corregirla"** con la topología o
  la SoT de `main`.
- Para revisar QA, se lee esta rama. Para cambiar QA, primero se coordina con R4 (Giovanni).
- Pasar cambios de QA a PRD (`qa/sot` → `main`) requiere acuerdo del equipo.

El resto de este archivo describe el procedimiento general de la SoT; donde dice `main`, en QA se
entiende `qa/sot`.

---

Configs aprobadas versionadas en Git. El Diff Engine compara el estado
extraído del lab contra estos archivos.

**Fuente de verdad:** rama `main` en GitHub
(`04_Source_of_Truth/`). En la EC2 el pipeline hace `git fetch` de esta
carpeta antes de cada diff (`sync-sot-github-ec2.sh`).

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
| sw1 | `frr/sw1.conf` | RID 5.5.5.5, L3 switch (FRR) |

## Firewall (iptables)

| Host | Archivo | Formato |
|------|---------|---------|
| fw1 | `fw1/fw1.rules` | `iptables-save` tabla *filter* (normalizado en diff) |

## Switches de acceso L2 (solo QA, topología HA)

| Host | Archivo | Formato |
|------|---------|---------|
| acc1 | `l2/acc1.conf` | Bridge Linux `br0`: puertos miembro y estado de cada puerto (LAN A) |
| acc2 | `l2/acc2.conf` | Ídem (LAN B) |
| acc3 | `l2/acc3.conf` | Ídem (LAN C, servidores) |
| sw-transito-aaa | `l2/sw-transito-aaa.conf` | Ídem (tránsito núcleo ↔ fw1 del módulo AAA) |

Una línea por dato (`bridge br0 member eth1`, `interface eth1 admin up`), extraída de
`/sys/class/net` por `L2SwitchExtractor`. RADIUS y syslog son servidores, no equipos de red:
quedan fuera de la supervisión de drift.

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
