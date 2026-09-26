# Tareas pendientes — Cristian Tapia (R2)

> **Uso:** al iniciar sesión en Cursor, pregunta *«¿qué tarea tengo?»* o
> *«¿cuál es mi tarea pendiente?»*. El asistente debe leer este archivo y
> responder con el contenido de la tarea activa marcada abajo.

---

## Tarea activa — Incorporar cambios planificados a la SoT (promote baseline)

| Campo | Valor |
|-------|--------|
| **Registrada** | 2026-09-02 |
| **Actualizada** | 2026-09-25 |
| **Fase** | 5–6 (GitOps / remediación complementaria) |
| **Estado** | `en_curso` — CLI + tests listos; pendiente demo end-to-end en lab |
| **Prioridad** | Media — demo capstone + cierre ciclo GitOps |

### Contexto (qué problema resuelve)

Hoy NetEnforcer detecta **drift** (lab ≠ SoT en Git) y atribuye quién cambió.
Eso sirve para cambios **no autorizados**. Falta el otro camino legítimo del
ciclo GitOps:

> Cuando hay un **cambio planificado y aprobado** por red/arquitectura, no debe
> quedar como error para siempre: la **nueva SoT en Git** debe actualizarse
> para reflejar la realidad aprobada.

| Situación | Significado del drift | Acción correcta |
|-----------|----------------------|-----------------|
| Cambio **no autorizado** | Desviación vs política | Alerta + atribución + **rollback** |
| Cambio **planificado y aprobado** | Lab correcto; Git desactualizado | **Incorporar a SoT** (promote baseline) |

La aprobación formal vive en **Git** (commit/PR/merge a `main`), no en el router.

### Flujo objetivo

```
Ventana de cambio / ticket
        ↓
Aplicar config en lab (operador)
        ↓
Extract (netenforcer extract / pipeline)
        ↓
¿Coincide con lo aprobado?
        ├─ Sí → Promover a SoT → commit + push main → EC2 sync → diff: sync
        └─ No → drift real → investigar / rollback
```

### Qué ya existe en el repo

| Pieza | Estado |
|-------|--------|
| SoT en GitHub `04_Source_of_Truth/` | ✅ |
| Sync EC2 (`sync-sot-github-ec2.sh`) | ✅ |
| Extract + diff + atribución | ✅ |
| Docs promote en `04_Source_of_Truth/README.md` | ✅ (2026-09-25) |
| CLI `netenforcer sot promote` | ✅ (2026-09-25) |
| Tests `tests/sot/test_promote.py` | ✅ |
| Bloqueo Meraki demo (salvo `--force`) | ✅ |
| Demo end-to-end en lab (r1 → promote → sync) | ⏳ pendiente |
| Ventana / `drift_planned` | ❌ opcional |
| Rollback (lab ← SoT) | ❌ Fase 6 |
| API `POST .../promote-sot` | ❌ opcional (Isidora) |

### Uso

```powershell
netenforcer sot promote r1 --ticket CHG-042 --dry-run
netenforcer sot promote r1 --ticket CHG-042
```

**No** promover `meraki` para borrar el drift de demo (VLAN / `PRUEBANET_ENFORCER`)
— mensaje R1 2026-09-25.

### Entregables

1. ~~Documentación~~
2. ~~CLI~~
3. ~~Tests~~
4. **Demo lab** — r1 cambio planificado → promote → push → sync API
5. Opcional: `drift_planned` / API UI

### Referencias

- `03_Codigo_Fuente/src/netenforcer/sot/promote.py`
- `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`

---

## Cómo marcar completada

Cuando la demo end-to-end esté hecha, cambia `Estado` a `completada`, añade
fecha y entradas en `BITACORA.md`. Si hay API, avisar a Isidora.
