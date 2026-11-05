# Informe de métricas de NetEnforcer — QA (corte 31/10/2026)

**Responsable:** Giovanni Borzone (R4, pruebas y métricas).
**Ambiente:** sandbox de pruebas (QA = Quality Assurance, `netenforcer-sandbox`) y sitio Meraki
de AFP UNO (organización `Net_EnforcerDuoc_2`). Producción (PRD = `netenforcer-lab`) se mide entre
el 05 y el 08/11, después del paso de QA a PRD; sus columnas quedan marcadas «pendiente».
**Fuentes:** cada cifra indica de dónde sale (sección 6). Ninguna se calculó con datos simulados,
salvo la cobertura de la CI (Integración Continua), que por diseño no accede a los equipos.

## 1. Qué se mide y con qué meta

Las métricas responden al objetivo general (reducir el tiempo de detección de cambios) y a los
objetivos específicos OE3 (detectar y clasificar) y OE4 (reducir el tiempo medio de reparación,
MTTR = Mean Time To Repair).

| Indicador | Definición | Meta | Objetivo |
|---|---|---|---|
| Tiempo de detección | Desde que se inyecta el cambio hasta que el NOC (centro de operaciones de red) lo muestra en drift | < 5 min con el ciclo normal | General |
| Precisión de la detección | Cambios detectados / cambios inyectados (falsos negativos) | 100 % | OE3 |
| Falsos positivos | Alertas en los controles negativos (acciones que no cambian la configuración) | 0 | OE3 |
| Exactitud del diff | Cambios en que el diff muestra la línea exacta modificada | 100 % | OE3 |
| Tiempo de restauración | Desde la orden de reversión hasta que el equipo vuelve a «en sincronía» | < 5 min | OE4 |
| Restauraciones exitosas | Escenarios que vuelven a la línea base después de la prueba | 100 % | OE4 |
| Conmutación por falla | Corte de servicio al caer un equipo de un par redundante | < 5 s | Alcance (alta disponibilidad) |
| Calidad del código | Cobertura de pruebas automáticas en la CI | ≥ 80 % | Calidad |

## 2. Resultados en QA

### 2.1 Detección y restauración (catálogo completo, 29/10)

Catálogo `07_Pruebas/Casos_Prueba/drift.yaml` (v1.0, antes `drift_qa.yaml`): 21 escenarios (18 con drift y 3 controles
negativos) en routers, switches, firewalls y el sitio Meraki.

| Indicador | Ciclo normal (cron cada 5 min) | Ciclo forzado (pipeline al inyectar) | Meta | Cumple |
|---|---|---|---|---|
| Tiempo de detección promedio | 270 s (máx. 296 s), 4 escenarios BGP | 10,3 s (máx. 12 s), 17 escenarios | < 5 min | Sí |
| Tiempo de restauración | 292–301 s (espera el ciclo siguiente para verificar) | 8–13 s | < 5 min | Sí |
| Precisión de la detección | 18/18 (0 falsos negativos) | — | 100 % | Sí |
| Falsos positivos | 0/3 controles negativos | — | 0 | Sí |
| Exactitud del diff | 18/18 con la línea exacta | — | 100 % | Sí |
| Restauraciones exitosas | 21/21; Meraki igual al respaldo en los 4 escenarios (verificado por GET) | — | 100 % | Sí |

**Lectura:** con el ciclo normal, la detección queda dentro de un ciclo del pipeline (≤ 5 min),
como exige la meta. Con el pipeline forzado (el que se usa para el video), detección y
restauración toman segundos.

### 2.2 Resolución desde el NOC (30/10)

| Prueba | Resultado |
|---|---|
| DRIFT-FWA-FW-01 en fwa («aceptar todo» al inicio de `FORWARD`), resuelto con Rollback desde el NOC | Detectado en 11 s, con la línea exacta; restaurado y registrado en el expediente |

### 2.3 Caída de un punto de acceso Meraki (DRIFT-AP1-MRK-05, 30/10)

| Medición | Resultado | Comentario |
|---|---|---|
| Enlace caído visible en el NOC | 2 s | Lo detecta el estado del puerto del switch |
| Meraki declara el AP fuera de línea | ≈ 5,5 min | Plazo propio de Meraki, no configurable |
| AP de nuevo en línea tras reactivar el puerto | ≈ 3 min | 0 bloqueos DHCP después de la corrección del 30/10 |

### 2.4 Conmutación por falla (24/10)

| Prueba | Corte medido | Meta | Cumple |
|---|---|---|---|
| Cae fwa → fwb asume | ≈ 1,0 s | < 5 s | Sí |
| Cae r3 → r4 asume (VRRP) | < 0,2 s | < 5 s | Sí |
| Cae el enlace r1–isp1 → salida por r2 | < 0,2 s | < 5 s | Sí |

### 2.5 Calidad del código (31/10)

| Indicador | Resultado | Meta | Cumple |
|---|---|---|---|
| Cobertura de pruebas (CI) | 85,5 % | ≥ 80 % | Sí |
| Núcleo del motor (comparación, normalización y clasificación) | 100 % | 100 % | Sí |
| CI de `main` | En verde (31/10, 19:08) | Verde antes de cada fusión | Sí, con regla obligatoria desde el 31/10 |

## 3. Evolución de la detección

| Fecha | Prueba | Resultado |
|---|---|---|
| 22/10 | Drift en fw1 (QA), ciclo normal | Detectado en 1 min 23 s |
| 25/10 | 4 drift inyectados (QA) | 4/4 detectados, corregidos y revertidos |
| 26/10 | 17 escenarios del laboratorio, ciclo forzado | 14/14 detectados, 0 falsos positivos; detección 6,4 s y restauración 6,9 s en promedio |
| 29/10 | Catálogo completo con Meraki (21 escenarios) | 18/18, 0/3 falsos positivos, 21/21 restaurados; 270 s (normal) y 10,3 s (forzado) |
| 30/10 | Resolución desde el NOC y DRIFT-AP1-MRK-05 | 11 s; enlace caído visible en 2 s |

## 4. Tiempo de reparación (MTTR) estimado

El MTTR de un cambio no autorizado se compone de detección + decisión del operador + restauración.
Con los datos de QA:

| Escenario | Detección | Restauración | MTTR técnico (sin la decisión del operador) |
|---|---|---|---|
| Operación normal (cron cada 5 min) | ≤ 5 min (270 s promedio) | segundos con Rollback desde el NOC; ≤ 5 min hasta verificar en el ciclo siguiente | ≤ 10 min |
| Pipeline forzado | ≈ 10 s | ≈ 10 s | ≈ 20 s |

**Referencia:** antes de NetEnforcer, el incidente que motivó el proyecto (un cambio no documentado
que detuvo la facturación de AFP UNO) tardó horas en encontrarse.

## 5. Observaciones y lecciones

- **Las cifras de QA son la línea de comparación para PRD.** El catálogo se repite en PRD entre el
  05 y el 08/11 con el mismo procedimiento (Parte E de la guía: aviso, foto inicial, inyección,
  medición, reversión y registro).
- **El plazo de Meraki para declarar un equipo fuera de línea (≈ 5,5 min) no depende de
  NetEnforcer.** Por eso el NOC usa el estado del puerto del switch, que lo muestra en 2 s.
- **Lección de la línea base (30/10):** la protección DHCP de la línea base permitía solo las MAC
  físicas de los MX; el MX en respaldo responde con su MAC virtual y el AP1 quedó 17 h fuera de
  línea. Se corrigió en Meraki, en la SoT de QA y en la consola. Toda regla de seguridad nueva se
  prueba también con el equipo de respaldo activo.
- **Lección de la CI (31/10):** varias fusiones con la CI en rojo dejaron `main` sin verificar.
  Desde el 31/10 es obligatorio fusionar solo con la CI en verde.

## 6. Pendiente para PRD (05–08/11)

| Indicador | QA | PRD |
|---|---|---|
| Detección promedio, ciclo normal | 270 s | pendiente |
| Detección promedio, ciclo forzado | 10,3 s | pendiente |
| Precisión / falsos positivos / línea exacta | 18/18 · 0/3 · 18/18 | pendiente |
| Restauraciones exitosas | 21/21 | pendiente |
| Equipos y duración de un ciclo del pipeline | (no medido) | pendiente |
| Conmutación por falla de Meraki (MX en respaldo, LACP) | (no medido; requiere el centro de datos) | pendiente, con Isidora |

## 7. Fuentes

- `07_Pruebas/Resultados/2026-10-29_drift_QA_catalogo_completo.md` (sección 2.1; evidencia JSON fuera
  de Git).
- `09_Planificacion/BITACORA.md`: entradas del 22/10 (fw1), 26/10 (14/14), 30/10 (NOC y DRIFT-AP1-MRK-05)
  y 31/10 (CI).
- Informe Final v4, Tabla 13 (conmutación por falla del 24/10).
- CI de GitHub Actions y `pytest` local (cobertura del 31/10).

## Anexo · Equivalencia de los ID de drift (desde el 05/11/2026)

Desde la versión 1.1 del catálogo (`07_Pruebas/Casos_Prueba/drift.yaml`), los escenarios usan ID
neutros que nombran el equipo que tocan: `DRIFT-<EQUIPO>-<TIPO>-NN` (y `NEG-<EQUIPO>-NN` para los
controles negativos). Los registros con fecha anteriores (bitácora, mensajes, resultados) conservan
el ID de entonces; esta tabla los relaciona. El catálogo guarda el ID anterior en `antes:` y la
consola R4 lo traduce al leer corridas y pendientes antiguos.

| ID vigente | ID anterior |
|---|---|
| DRIFT-R1-BGP-01 | QA-BGP-01 |
| DRIFT-R1-BGP-02 | QA-BGP-02 |
| DRIFT-R1-BGP-03 | QA-BGP-03 |
| DRIFT-R2-OSPF-01 | QA-OSPF-01 |
| DRIFT-R3-OSPF-02 | QA-OSPF-02 |
| DRIFT-R3-VRRP-01 | QA-VRRP-01 |
| DRIFT-R3-RUTA-01 | QA-RUTA-01 |
| DRIFT-FWA-FW-01 | QA-FW-01 |
| DRIFT-FWA-FW-02 | QA-FW-02 |
| DRIFT-FWB-FW-03 | QA-FW-03 |
| DRIFT-FW1-FW-04 | QA-FW-04 |
| DRIFT-ACC2-L2-01 | QA-L2-01 |
| DRIFT-ACC3-L2-02 | QA-L2-02 |
| DRIFT-SWAAA-L2-03 | QA-L2-03 |
| DRIFT-MX-MRK-01 | QA-MRK-01 |
| DRIFT-MS-MRK-02 | QA-MRK-02 |
| DRIFT-MX-MRK-03 | QA-MRK-03 |
| DRIFT-MX-MRK-04 | QA-MRK-04 |
| DRIFT-AP1-MRK-05 | QA-MRK-05 |
| DRIFT-MS-MRK-06 | QA-MRK-06 |
| NEG-R1-01 | NEG-01 |
| NEG-FW1-02 | NEG-02 |
| NEG-ACC1-03 | NEG-03 |
