"""README — módulo SoT (promote + historial auxiliar).

Incorpora un extract aprobado a `04_Source_of_Truth/` (cambio planificado).
Es el complemento del rollback (Fase 6): aquí Git avanza hacia el lab; allí
el lab vuelve a Git.

```text
netenforcer sot promote r1 --ticket CHG-042 --dry-run
netenforcer sot promote r1 --ticket CHG-042
netenforcer sot history --limit 20
```

## Historial / control de cambios (db-sot)

Opcional: Postgres detrás de `fw1` (QA HA) si `SOT_HISTORY_DSN` está definido.
**No reemplaza Git** (SoT canónica).

| Acción dashboard | Tabla |
|------------------|--------|
| Actualizar SoT (promote) | `sot_promote_events` + `change_control_events` |
| Rollback | `change_control_events` (drift revisado + usuario + nota) |

Detalle de lab: `05_Laboratorio/dev/propuesta_ha/db-sot/README.md`.

Meraki (`meraki`) está bloqueado por defecto (demo Duoc). Ver mensaje R1.
"""
