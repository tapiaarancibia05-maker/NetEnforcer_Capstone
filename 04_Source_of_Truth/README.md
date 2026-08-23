# Source of Truth (SoT)

Configs aprobadas versionadas en Git. El Diff Engine compara el
`running-config` extraído contra estos archivos.

## Lab local (FRR)

| Host | Archivo | Rol |
|------|---------|-----|
| r1 | `frr/r1.conf` | RID 1.1.1.1, core |
| r2 | `frr/r2.conf` | RID 2.2.2.2, core |
| r3 | `frr/r3.conf` | RID 3.3.3.3, distribución |
| r4 | `frr/r4.conf` | RID 4.4.4.4, distribución |
| sw1 | `frr/sw1.conf` | RID 5.5.5.5, L3 switch (FRR) |
