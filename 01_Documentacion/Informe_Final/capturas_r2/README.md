# Capturas R2 (Informe Final) — checklist

Responsable histórico: Cristian (R2). Coordinación Word/figuras: Giovanni (R4).
Sin IP públicas, contraseñas ni claves en las imágenes.

**Actualizado:** 2026-11-11 (Chile) — Fig.11 Rollback NOC PRD capturada y embebida en Informe v10.

## Qué hay ya en esta carpeta

| Archivo | Uso | Estado vs sistema actual |
|---------|-----|--------------------------|
| `Diagrama_Componentes_Software_NetEnforcer.png` | Arquitectura (31/10) | Parcial: falta `prd/sot`, topología HA, candado/`labReady` |
| `NetEnforcer_Diagrama_Comision_16x9.png` | Ciclo extract→diff→atribuir→NOC | OK a alto nivel (alertas Slack siguen «fase futura») |

Los PNG son **diagramas**, no capturas de pantalla del NOC.

## Obligatorias (comentario Word de Giovanni)

En TAREAS R2 (02/11) la tarea **INF-cap** quedó **cancelada** como backlog R2
(D4 fuera de tareas R2; figuras las cierra R4 en el Word). Si aún se necesitan
para el informe, sacarlas en PRD con la guía de abajo.

| # | Archivo sugerido | Qué mostrar | Ambiente | Estado |
|---|------------------|-------------|----------|--------|
| 1 | `01_rollback_prd.png` (+ `01a`/`01b`/`01c`) | Equipo con drift → modal Rollback → post-rollback sincronía | PRD | **listo** (11/11 ~19:35: pantallazos atribuibles DR-1111-044 · cristian; embebidos en Informe v11) |
| 2 | `02_expediente_prd.png` | Bitácora / eventos del equipo tras Rollback (u Actualizar SoT) | PRD | **listo** (AC-1111-008 Rollback por cristian) |

## Complementarias (si sobra tiempo)

| # | Archivo sugerido | Notas | Estado |
|---|------------------|-------|--------|
| 3 | `03_drift_atribuido_cristian_*.png` | Drift r2 vía `ne-acceso` (usuario **cristian**, no «No identificado») | **listo** 11/11 |
| 4 | `04_meraki_l3_prd.png` | Diff / rollback L3 Meraki (sin API keys) | pendiente |
| 5 | `03_commit_prd_sot.png` | Commit en GitHub `prd/sot` autor «… (NOC)» — evidencia `#188` | opcional |
| 6 | — | Catálogo drift: texto en `07_Pruebas/Resultados/` (QA 29/10 + PRD 06/11) | texto OK |

---

## Paso a paso (PRD) — lista mínima

Guardar los PNG en esta misma carpeta:
`01_Documentacion/Informe_Final/capturas_r2/`.

### 0. Antes (≈5 min)

1. Lab **running** y listo (tras el boot no debe decir «Lab arrancando» en el NOC;
   misma señal que `GET /api/lab` → `labReady: true`).
2. Entra al NOC con usuario **operador** o **admin** + MFA.
3. Capturas con Snipping Tool / Win+Shift+S.
4. Recorta barra de URL / IP pública; en pantalla solo hostnames (`r2`, etc.).

| Acción en el NOC | Rol |
|------------------|-----|
| Actualizar (pipeline) | operador / admin |
| Rollback | operador / admin |
| Actualizar SoT | solo **admin** (+ MFA step-up) |

### 1. Rollback — `01a` / `01b` / `01c` (o un solo `01_rollback_prd.png`)

**A. Generar un drift chico en `r2`**

1. Por CLI web o `ne-acceso` (usuario RADIUS **personal**, no `operador1`):

   ```text
   conf t
   interface eth1
    description captura-informe-r2
   end
   write
   ```

2. En el NOC: botón **Actualizar** (pipeline) y espera a que termine.
3. Abre **Inventario → r2** y verifica el diff (línea `description` añadida).

**B. Fotos**

| Archivo | Qué enmarcar |
|---------|----------------|
| `01a_drift_r2_prd.png` | Diff de r2 con el cambio visible |
| `01b_modal_rollback_prd.png` | Clic **Rollback** → modal: operador, motivo (≥10 caracteres), confirmar escribiendo el nombre del equipo, OTP si pide |
| `01c_rollback_ok_prd.png` | Tras confirmar: éxito / r2 en sincronía (o Actualizar otra vez y diff limpio) |

Una sola foto vale si muestra modal + resultado; mejor las tres para el Word.

### 2. Expediente / Bitácora — `02_expediente_prd.png`

1. En el mismo **r2**, abre la pestaña **Bitácora** (eventos / change-control).
2. Debe verse el evento del Rollback (operador, motivo, hora, acción).
3. Captura esa tabla → `02_expediente_prd.png`.

Si está vacía: refresca la página o espera ~20 s (el barrido de auditoría corre en la API).

### 3. Opcional — commit SoT GitOps — `03_commit_prd_sot.png`

Evidencia extra de `#188` (flujo ya probado 08/11):

1. Genera otro drift mínimo **o** usa una solicitud **Actualizar SoT**.
2. Como **admin**, confirma **Actualizar SoT** (segundo MFA si aplica).
3. En GitHub → rama `prd/sot` → último commit (autor tipo `… (NOC)`).
4. Captura el commit (sin tokens) → `03_commit_prd_sot.png`.

### 4. Después

1. Comprueba que los PNG quedaron en esta carpeta.
2. El lab debería quedar limpio si el Rollback terminó bien (r2 = SoT).
3. No subas capturas con IP elástica, Tailscale ni claves.
4. Avisa a Giovanni (R4) para meterlas en el Word / Fig. 11.

---

## Fuera de alcance de esta carpeta

- Actualizar los diagramas PNG (arquitectura HA / `prd/sot`) → otra tarea docs/arquitectura.
- Alertas Slack/Teams → no implementadas (sigue «previsto» en el diagrama).
