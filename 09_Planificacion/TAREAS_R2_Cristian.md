# Tareas pendientes — Cristian Tapia (R2)

> **Uso:** al iniciar sesión en Cursor, pregunta *«¿qué tarea tengo?»* o
> *«¿cuál es mi tarea pendiente?»*. El asistente debe leer este archivo y
> responder con el **backlog activo** (abajo) y los mensajes `nuevo` en
> `Mensajes_Equipo/Cristian_R2.md`.

---

## Próxima sesión — tarea activa

| Campo | Valor |
|-------|--------|
| **Tarea** | **T4** — API atribución **por línea** |
| **Estado** | `pendiente` — retomar al abrir la próxima sesión |
| **Prioridad** | P1 |
| **Hecho cuando** | Isidora deja de ver «No identificado» en Usuario/IP; `changes[]` en attribution |
| **Cómo arrancar** | Preguntar *«¿qué tarea tengo?»* → el asistente prioriza T4 |

---

## Backlog activo — desde mensajes 5–9 (2026-10-25)

| Campo | Valor |
|-------|--------|
| **Actualizada** | 2026-10-28 |
| **Origen** | Isidora Msg 5; Giovanni Msg 6–9 |
| **Estado** | `en_curso` — **siguiente: T4** |
| **Reglas de equipo** | Nada directo a `main` (solo PR); sin `Co-authored-by: Cursor`; credenciales propias |

### Orden sugerido (prioridad)

| # | Prioridad | Tarea | Mensaje | Hecho cuando |
|---|-----------|--------|---------|--------------|
| **T1** | P0 | CI verde: `black` en 3 archivos tuyos + PR | R4 #7 | `completada` — PR #11 mergeada (`2adb9cb`) |
| **T2** | P0 | Publicar NOC nuevo en **lab** (`index.html`) | R3 #5 | `completada` — 2026-10-25 en `/var/www/.../index.html` |
| **T3** | P1 | Desplegar `main` en **QA** (sandbox), validar motor, luego **PRD** (lab) | R4 #9 | `completada` — 2026-10-25 SSM 21/21 QA+PRD; smoke CLI/API OK |
| **T4** | P1 | API atribución **por línea** (`changes[]`: user, sourceIp, ts, …) | R3 #5 | **`pendiente` — próxima sesión** |
| **T5** | P1 | Responder buzón Giovanni: OK despliegue PRD; Meraki key RO; `-AwsProfile` | R4 #6/#8/#9/#10/#11 | `completada` respuesta — msgs 6/8/9/10/11 `leído` + seguimiento; PR #10 motor ×3 OK |
| **T6** | P2 | Dashboard HTTPS (+ auth nginx); empezar QA con SG separado | R4 #8 | Propuesta acordada con Isidora; piloto QA |
| **T7** | P2 | IPsec SG solo WAN MX (cuando IP estable / sync automático) | R4 #6 | UDP 500/4500 no `0.0.0.0/0` |
| **T8** | P2 | Primera «foto» SoT + línea base (cuando R4 avise topología/auditorías) | R4 #9 | SoT actualizada; drift de prueba real en QA/PRD |
| **T9** | P3 | IAM propio (no `Cursor`); MFA; 2FA Meraki org | R4 #6 | CloudTrail atribuye a tu usuario |

### Detalle T1 — black (rápido)

```powershell
cd 03_Codigo_Fuente
# venv con black==24.4.2 (misma versión que CI)
black --line-length 100 `
  src/netenforcer/atribucion/syslog_lab.py `
  src/netenforcer/dashboard/service.py `
  src/netenforcer/diff_engine/meraki_devices.py
# Rama + PR (no push directo a main)
```

### Detalle T2 — publicar dashboard lab

```bash
# En netenforcer-lab por SSM, repo al día:
git pull
sudo cp "11_Diseño_Dashboard/NetEnforcer_Dashboard.html" /var/www/netenforcer-dashboard/index.html
# Verificar http://<IP-lab>/ → #eventos con columnas nuevas
```

### Detalle T3 — despliegue código

**Estado:** `completada` 2026-10-25 (SSM 21/21 QA→PRD; smoke CLI/API OK).

1. Sync app/`main` primero en **sandbox** (QA).  
2. Correr extract/diff o pipeline; revisar r1–fw1 + meraki.  
3. Con OK → mismo despliegue en **lab** (tú como integración, salvo que delegues a R4).  
4. Documentar en bitácora; avisar Isidora si cambia contrato API.

### Detalle T4 — atribución por línea (motor) ← **próxima sesión**

| Campo | Valor |
|-------|--------|
| **Estado** | `pendiente` (2026-10-28: aparcada para la siguiente sesión) |
| **Contrato** | `11_Diseño_Dashboard/README.md` («Atribución por línea») |
| **Alcance** | Extender `GET /api/attribution` (o refresh por device) con lista `changes[]` por línea de drift: `user`, `sourceIp`, `ts`, `channel`, `confidence`, `evidence` |
| **Entrega** | Tests `pytest` + PR a `main` (no push directo). Coordinar con Isidora (R3) cuando el contrato esté en `main` |
| **Ambiente** | Desarrollar/probar en **QA** (`netenforcer-sandbox`) |

### En espera / no bloquear

- **SoT foto (T8):** la dispara Giovanni cuando topología + auditorías estén listas.  
- **F6 rollback:** `completada` en QA (2026-10-28) — módulo + dashboard + `change_control_events`.  
- **Promote baseline:** `completada` (2026-10-17).

---

## Archivo — Incorporar cambios planificados a la SoT (promote baseline)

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
