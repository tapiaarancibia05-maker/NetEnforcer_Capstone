# Diff Engine

Motor de comparación **SoT vs estado real** (Fase 4). Calcula drift línea a
línea con **LCS** (subsecuencia común más larga) y clasifica severidad.

**Ubicación del código:** `03_Codigo_Fuente/src/netenforcer/diff_engine/`  
**Tests:** `03_Codigo_Fuente/tests/diff_engine/`

---

## Qué compara

| Kind (`sot_registry`) | SoT (Git) | Extract (disco) |
|-----------------------|-----------|-----------------|
| `frr` | `04_Source_of_Truth/frr/<host>.conf` | `extracted_configs/<host>_*.txt` |
| `iptables` | `04_Source_of_Truth/fw1/fw1.rules` | `extracted_configs/fw1_*.txt` |
| `meraki` | `04_Source_of_Truth/meraki/netenforcer_duoc.txt` | `extracted_configs/meraki/latest.txt` |

Registro canónico de hosts: `netenforcer.config.sot_registry`.

---

## Arquitectura del módulo

| Archivo | Rol |
|---------|-----|
| `normalize.py` | Limpia ruido (vtysh headers, contadores iptables, dump Meraki) |
| `lcs.py` | `line_opcodes()` — equal / insert / delete |
| `classify.py` | Severidad por línea (`low` / `medium` / `high`) según `kind` |
| `compare.py` | `compare_configs()` — API pública del motor (CLI, pipeline, atribución) |

Flujo interno:

```
texto SoT + texto extract
        ↓  normalize_config(kind=…)
listas de líneas
        ↓  line_opcodes (LCS)
opcodes equal|insert|delete
        ↓  classify_line (en compare_configs)
DiffResult / LineChange
```

---

## Quién lo consume

| Consumidor | Cómo |
|------------|------|
| **CLI** `netenforcer diff` | `compare_configs()` |
| **Pipeline** EC2 (cron) | `compare_configs()` tras extract |
| **Atribución** | `compare_configs()` + correlaciona syslog |
| **Dashboard API** | `normalize_config` + `line_opcodes` en `dashboard/service.py` (mismo LCS; arma el JSON del visor) |

El frontend React **no** calcula el diff: solo hace `GET /api/devices` y
`GET /api/devices/{id}`. La API recalcula contra SoT + último extract en disco.

```
Pipeline/cron → extracted_configs/
GitHub SoT   → 04_Source_of_Truth/
                    ↓
         Diff Engine (normalize + LCS)
                    ↓
         FastAPI /api/devices*
                    ↓
         Dashboard (nginx :80 en EC2 lab)
```

---

## CLI

```powershell
# Lab FRR / fw1 (vía extract previos o pipeline)
netenforcer extract --monitored
netenforcer diff --all
netenforcer diff --host r1

# Meraki (Dashboard API; requiere MERAKI_API_KEY en .env)
netenforcer meraki
netenforcer diff --host meraki
```

En EC2: `bash /opt/netenforcer/netenforcer-pipeline-ec2.sh` (sync SoT → extract →
diff → atribución).

---

## Resultados (opcodes → UI)

| Opcode LCS | Significado | Tipo en dashboard |
|------------|-------------|-------------------|
| `equal` | Línea en SoT y en el equipo | `unchanged` |
| `insert` | Solo en el equipo (añadida) | `added` |
| `delete` | Solo en la SoT (faltante en equipo) | `removed` |

`status`: `sync` si no hay insert/delete; `drift` si hay; `no-data` si no hay extract.

---

## Nota pedagógica — LCS

La **subsecuencia común más larga** entre dos secuencias de líneas es lo que
“no cambió”. Todo lo demás es alta (solo running) o baja (solo SoT). Es el
mismo enfoque que `diff` clásico, aplicado a configs de red normalizadas.

---

## Pendiente / fuera de este módulo

- Severidad rica en el **visor** del dashboard (hoy muestra tipo +/-; classify
  se usa sobre todo vía `compare_configs` en CLI/pipeline).
- Diff estructurado JSON Meraki (hoy dump texto canónico + LCS).
- Promote SoT (`netenforcer sot promote`) — tarea R2, no es el Diff Engine.
