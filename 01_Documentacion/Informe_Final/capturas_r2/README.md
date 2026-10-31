# Capturas R2 (Informe Final) — checklist

Responsable: Cristian (R2). Sin IP públicas, contraseñas ni claves en las imágenes.

## Obligatorias (comentario Word de Giovanni)

| # | Captura | Ambiente | Estado |
|---|---------|----------|--------|
| 1 | **Rollback** en el NOC: equipo en desviación → confirmación → sincronía (Fig. 11) | **PRD** tras paso QA→PRD (05–08/11) | pendiente |
| 2 | Ubicación del **expediente** / Bitácora (con Isidora) | PRD | pendiente |

## Complementarias (evidencia de lo construido; se pueden tomar en QA)

| # | Captura | Notas | Estado |
|---|---------|-------|--------|
| 3 | Visor de diff + **atribución** Meraki (recurso correcto) | ocultar IP elástica | pendiente QA/PRD |
| 4 | Diff / rollback **L3** Meraki (ruleset SoT) | sin API keys | pendiente |
| 5 | Resultado catálogo drift (detectados / FP / restaurados) | ya documentado en `07_Pruebas/Resultados/2026-10-29_drift_QA_catalogo_completo.md` | texto OK; figura PRD |

## Cómo sacarlas (recordatorio)

1. Preferir hostname de topología (`r1`, `meraki`, etc.), no la IP pública de la EC2.
2. Recortar barra de URL si muestra el dominio/IP.
3. Guardar aquí como `01_rollback_prd.png`, `02_expediente_prd.png`, etc. y referenciar en el Word.

Fecha de este checklist: 2026-10-31 (Chile).
