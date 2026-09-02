# Tareas pendientes — Cristian Tapia (R2)

> **Uso:** al iniciar sesión en Cursor, pregunta *«¿qué tarea tengo?»* o
> *«¿cuál es mi tarea pendiente?»*. El asistente debe leer este archivo y
> responder con el contenido de la tarea activa marcada abajo.

---

## Tarea activa — Incorporar cambios planificados a la SoT (promote baseline)

| Campo | Valor |
|-------|--------|
| **Registrada** | 2026-09-02 |
| **Fase** | 5–6 (GitOps / remediación complementaria) |
| **Estado** | `pendiente` |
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
| Promote / incorporar SoT | ❌ **esta tarea** |
| Ventana / ticket planificado (`drift_planned`) | ❌ opcional |
| Rollback (lab ← SoT) | ❌ Fase 6 |

### Entregables sugeridos (en orden)

1. **Documentación** — Procedimiento en `04_Source_of_Truth/README.md`:
   cambio planificado → promote manual → push → sync EC2.
2. **CLI** — `netenforcer sot promote <host> --ticket CHG-XXX [--dry-run]`:
   - Toma el extract más reciente.
   - Aplica la misma normalización del diff engine.
   - Escribe en la ruta SoT (`sot_registry.py`).
   - Sugiere mensaje de commit (`sot: CHG-042 ...`).
3. **Tests** — `tests/` para promote con extract de prueba.
4. **Opcional demo** — r1 con drift de prueba → promote → push → verificar `sync` en API.
5. **Opcional Fase 5+** — `cambios_planificados.yaml` + estado `drift_planned` en dashboard.
6. **Opcional API/UI** — `POST /api/devices/{id}/promote-sot` (contrato para Isidora;
   botón distinto de rollback).

### Procedimiento manual viable hoy (sin código)

```powershell
netenforcer extract --host r1
# Revisar extracted_configs/
# Copiar contenido normalizado a 04_Source_of_Truth/frr/r1.conf
git add 04_Source_of_Truth/frr/r1.conf
git commit -m "sot: CHG-042 descripcion r1 (cambio planificado)"
git push origin main
# EC2: sync-sot-github en próximo pipeline → r1 pasa a sync
```

### Relación con otros módulos

- **Rollback** (Fase 6): SoT → lab (revertir no autorizado).
- **Promote** (esta tarea): lab aprobado → SoT (incorporar planificado).
- **Atribución**: sigue siendo útil en cambios planificados (auditoría).

### Referencias

- `03_Codigo_Fuente/src/netenforcer/config/sot_registry.py`
- `03_Codigo_Fuente/src/netenforcer/diff_engine/normalize.py`
- `07_Pruebas/CLI_PASO_A_PASO.md`
- Conversación R2 — 2026-09-02 (diseño promote baseline)

---

## Cómo marcar completada

Cuando termines, cambia `Estado` a `completada`, añade fecha y entradas en
`BITACORA.md`. Si implementas API, avisar a Isidora en `Mensajes_Equipo/Isidora_R3.md`.

---

*Tareas futuras: añadir secciones nuevas arriba de esta plantilla, una sola
`tarea activa` a la vez (o marcar varias con prioridad).*
