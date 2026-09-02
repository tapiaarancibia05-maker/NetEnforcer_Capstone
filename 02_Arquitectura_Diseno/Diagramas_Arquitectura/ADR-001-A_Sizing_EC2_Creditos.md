# ADR-001-A: Ajuste de sizing EC2 por créditos AWS

**Estado:** Propuesta de equipo (R2, 23 ago 2026) — ratificar viernes 19:00  
**Amenda:** ADR-001 (arquitectura de **dos** EC2 `t3.large` + `t3.small` y lab 24/7)

## Contexto

La cuenta SDN tiene **USD 101,36** de crédito hasta el **2 dic 2026**.  
Un `t3.large` 24/7 (~USD 60/mes) agota el crédito antes de diciembre.  
El lab local FRR ya cubre desarrollo R2.

## Decisión

1. **Una** EC2 `netenforcer-lab1`: **`m7i-flex.large` (8 GB)**. `t3.large` está bloqueado por Free plan de la cuenta. No xlarge salvo prueba puntual Nokia.  
2. **Stop** fuera de demos (meta ≤ 8 h/día).  
3. Python/cron **en la misma** instancia. Sin `t3.small` hasta tener más crédito.  
4. Nokia/cEOS/XRd 24/7 **pospuestos**.  
5. Budgets USD 40 y 80.

## Consecuencia

El diagrama de dos VM del ADR-001 (lab + app) queda como **visión 2027 / más crédito**, no como spend de este semestre.
