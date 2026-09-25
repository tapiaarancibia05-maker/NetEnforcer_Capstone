# Source of Truth (SoT)

Configs aprobadas versionadas en Git. El Diff Engine compara el estado
extraído del lab contra estos archivos.

**Fuente de verdad:** rama `main` en GitHub
(`04_Source_of_Truth/`). En la EC2 el pipeline hace `git fetch` de esta
carpeta antes de cada diff (`sync-sot-github-ec2.sh`).

Registro canónico en código: `03_Codigo_Fuente/src/netenforcer/config/sot_registry.py`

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

## Meraki (Dashboard API)

| Host | Archivo | Formato |
|------|---------|---------|
| meraki | `meraki/netenforcer_duoc.txt` | Texto estable (org, MX, VLAN, firewall, VPN) |

La SoT guarda el nombre de VLAN aprobado (`Default`). Un cambio en el
dashboard de Meraki (por ejemplo `Default_Prueba`) se ve como drift hasta
que esa línea se incorpore a este archivo.

Extract en lab AWS: `iptables-save -t filter` vía SSM (`probar-r2-aws.ps1`).
