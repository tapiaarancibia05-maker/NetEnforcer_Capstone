# Tareas pendientes — Cristian Tapia (R2)

> **Uso:** al iniciar sesión en Cursor, pregunta *«¿qué tarea tengo?»* o
> *«¿cuál es mi tarea pendiente?»*. El asistente debe leer este archivo y
> responder con el contenido de la tarea activa marcada abajo.

---

## Tarea activa — Incorporar cambios planificados a la SoT (promote baseline)

| Campo | Valor |
|-------|--------|
| **Registrada** | 2026-09-02 |
| **Actualizada** | 2026-10-17 |
| **Fase** | 5 (GitOps / SoT) — **sin** remediación F6 |
| **Estado** | `completada` — demo e2e lab 2026-10-17 (`CHG-PROMOTE-20261017` en r1) |
| **Prioridad** | Media — demo capstone + cierre ciclo GitOps (promote) |

### Contexto (qué problema resuelve)

Hoy NetEnforcer detecta **drift** (lab ≠ SoT en Git) y atribuye quién cambió.
Eso sirve para cambios **no autorizados**. Falta el otro camino legítimo del
ciclo GitOps:

> Cuando hay un **cambio planificado y aprobado** por red/arquitectura, no debe
> quedar como error para siempre: la **nueva SoT en Git** debe actualizarse
> para reflejar la realidad aprobada.

| Situación | Significado del drift | Acción correcta |
|-----------|----------------------|-----------------|
| Cambio **no autorizado** | Desviación vs política | Alerta + atribución (+ rollback **solo si** el cliente lo aprueba; F6 diferida) |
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
| Demo end-to-end en lab (r1 → promote → sync) | ✅ 2026-10-17 |
| Ventana / `drift_planned` | ❌ opcional |
| Rollback (lab ← SoT) / botón Auto-Remediar | ⏸️ **Fase 6 diferida** (acuerdo cliente) |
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

## Decisión — Fase 6 (remediación / rollback) al final

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-14 |
| **Quién** | Cristian (R2), acuerdo con cliente pendiente |
| **Estado** | `diferida` |

No implementar todavía el endpoint de rollback ni el botón Auto-Remediar.
El cliente aún no decide si el producto se queda en **alertas** (detectar +
notificar + atribución) o si además lleva **rollback** desde el dashboard.
Hasta ese acuerdo, R2 prioriza Fase 5 (API estable, promote demo, alertas si
aplica) y pruebas; F6 queda al cierre.

La UI puede mostrar el botón deshabilitado / “próximamente” sin backend.

---

## Cómo marcar completada

Cuando la demo end-to-end esté hecha, cambia `Estado` a `completada`, añade
fecha y entradas en `BITACORA.md`. Si hay API, avisar a Isidora.
