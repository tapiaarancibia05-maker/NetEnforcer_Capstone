# fw1: persistencia de la línea base después de un reinicio

**Responsable:** Giovanni Borzone (R4). **Estado al 31/10/2026:** resuelto en QA; condición
pendiente de verificar en PRD durante el paso de QA a PRD (05–08/11).

## Problema original (22/10)

fw1 perdía la línea base de seguridad (FW-01 a FW-07) en cada reinicio de la EC2 o redespliegue
de Containerlab: el contenedor volvía a la política `ACCEPT` y había que reaplicarla con
`aplicar-fw1-qa.sh aplicar`.

## Cómo quedó resuelto

1. El servicio `netenforcer-lab-boot` ejecuta `lab-boot-redeploy-ec2.sh` en cada arranque, y este
   llama a `05_Laboratorio/Scripts_Setup/deploy-lab-merged-ec2.sh`.
2. En la sección «FW1 BASELINE», el despliegue copia `${SOT_FW}/fw1.rules` al contenedor, aplica
   `sysctl-fw1.conf` y carga la política con `iptables-restore`. `SOT_FW` vale
   `${SOT_FRR}/../fw`; en QA, `SOT_FRR` apunta a la topología con alta disponibilidad
   (`propuesta_ha/frr`), así que la política sale de `05_Laboratorio/dev/propuesta_ha/fw/fw1.rules`.
3. Ese archivo **contiene la línea base completa** de `fw1.rules.propuesto` (verificado el 31/10:
   ninguna regla de la línea base falta) y agrega 4 reglas propias de la topología HA (orígenes
   `10.3.0.0/16` hacia RADIUS y syslog, y el acceso a la base de datos de la SoT). El
   `sysctl-fw1.conf` es idéntico al de la línea base.

**Evidencia:** el 29/10, después de reiniciar la sandbox, QA quedó `healthy: True`, con 0 drift y
fw1 conservando su línea base (tablero de R4, estado al 29/10).

## Riesgo para PRD

Si en la EC2 `fw1.rules` no existe en `${SOT_FW}`, el despliegue usa el respaldo
`05_Laboratorio/dev/aaa/fw1-baseline-rules.sh`, que **no** es la línea base: deja `INPUT` y
`OUTPUT` en `ACCEPT`, sin la cadena `LOG_DROP` ni la restricción de SSH. En ese caso FW-01 a
FW-07 fallarían después de cada arranque.

## Verificación (solo lectura)

- **Auditoría:** los controles `FW-01` a `FW-07` de `07_Pruebas/Auditoria_Seguridad`
  (`ne_auditoria/reglas.py`) revisan fw1 en vivo. Deben salir `cumple` después de un reinicio.
- **Estado manual:** `bash aplicar-fw1-qa.sh estado` muestra `iptables-save` y los `sysctl` del
  contenedor.

## Lista para el paso a PRD (05–08/11)

1. En la EC2 del lab: confirmar que existe `${SOT_FW}/fw1.rules` (es decir, que `SOT_FRR` apunta
   a la topología HA) antes del primer arranque con la topología nueva.
2. Reiniciar una vez y correr la auditoría en PRD: FW-01 a FW-07 en `cumple`.
3. Registrar el resultado en la bitácora y en `07_Pruebas/Metricas/INFORME_METRICAS.md`.
