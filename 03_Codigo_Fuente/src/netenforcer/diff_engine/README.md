# Diff Engine

Compara el SoT (`04_Source_of_Truth/frr/<host>.conf`) con el último
`running-config` extraído.

Usa **LCS** (subsecuencia común más larga) línea a línea: lo que no está en
esa subsecuencia es alta (`insert`, solo en el equipo) o baja (`delete`,
solo en el SoT).

```powershell
netenforcer extract --all
netenforcer diff --all
netenforcer diff --host r1
```
