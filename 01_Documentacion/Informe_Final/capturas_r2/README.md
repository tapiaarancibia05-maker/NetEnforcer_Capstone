# Capturas R2 (Informe Final) — checklist

Responsable histórico: Cristian (R2). Coordinación Word/figuras: Giovanni (R4).
Sin IP públicas, contraseñas ni claves en las imágenes.

**Actualizado:** 2026-11-08 (Chile) — post freeze código / prueba `#188` OK.

## Qué hay ya en esta carpeta

| Archivo | Uso | Estado vs sistema actual |
|---------|-----|--------------------------|
| `Diagrama_Componentes_Software_NetEnforcer.png` | Arquitectura (31/10) | Parcial: falta `prd/sot`, topología HA, candado/`labReady` |
| `NetEnforcer_Diagrama_Comision_16x9.png` | Ciclo extract→diff→atribuir→NOC | OK a alto nivel (alertas Slack siguen «fase futura») |

Los PNG son **diagramas**, no capturas de pantalla del NOC.

## Obligatorias (comentario Word de Giovanni)

En TAREAS R2 (02/11) la tarea **INF-cap** quedó **cancelada** como backlog R2
(D4 fuera de tareas R2; figuras las cierra R4 en el Word). Si aún se necesitan
para el informe, sacarlas en PRD con esta lista mínima:

| # | Archivo sugerido | Qué mostrar | Ambiente | Estado |
|---|------------------|-------------|----------|--------|
| 1 | `01_rollback_prd.png` | Equipo con drift → modal Rollback → post-rollback sincronía | PRD | **pendiente** |
| 2 | `02_expediente_prd.png` | Bitácora / eventos del equipo tras Actualizar SoT o Rollback | PRD | **pendiente** |

## Complementarias (si sobra tiempo)

| # | Archivo sugerido | Notas | Estado |
|---|------------------|-------|--------|
| 3 | `03_diff_atribucion_prd.png` | Visor diff + atribución (ocultar IP elástica) | pendiente |
| 4 | `04_meraki_l3_prd.png` | Diff / rollback L3 Meraki (sin API keys) | pendiente |
| 5 | — | Catálogo drift: texto en `07_Pruebas/Resultados/` (QA 29/10 + PRD 06/11) | texto OK |

## Lista mínima para sacar esta noche en PRD (recomendado)

Lab debe estar **running** y listo (`GET /api/lab` → `labReady: true`).

1. **Rollback (obligatoria Gio):** en el NOC, un FRR con drift pequeño (p. ej. `description`
   de prueba en r2) → capturar (a) tarjeta/diff en rojo, (b) modal Rollback, (c) equipo OK.
   Guardar `01_rollback_prd.png` (o tres archivos `01a`/`01b`/`01c`).
2. **Expediente:** misma acción → pestaña/historial Bitácora con operador, motivo y hora.
   Guardar `02_expediente_prd.png`.
3. **Opcional SoT GitOps:** tras Actualizar SoT, captura del commit en GitHub `prd/sot`
   (autor «… (NOC)») — evidencia `#188` (ya probado 08/11).

Recortar barra de URL / IP pública. Preferir hostnames (`r1`, `r2`, `meraki`).

## Cómo sacarlas (recordatorio)

1. Hostname de topología, no la IP pública de la EC2.
2. Recortar barra de URL si muestra dominio/IP.
3. Guardar aquí con los nombres de la tabla y referenciar en el Word.

## Fuera de alcance de esta carpeta

- Actualizar los diagramas PNG (arquitectura HA / `prd/sot`) → otra tarea docs/arquitectura.
- Alertas Slack/Teams → no implementadas (sigue «previsto» en el diagrama).
