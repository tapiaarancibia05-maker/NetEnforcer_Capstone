# Prueba en PRD: drift revertido enseguida conserva el usuario (Mensaje 55, punto 2)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 (hora de Chile) |
| **Ambiente** | PRD (producción, `netenforcer-lab`) |
| **Responsable** | Giovanni (R4) |
| **Escenario** | `DRIFT-R3-VRRP-01`: bajar la prioridad VRRP 13 de r3 (r4 toma la puerta de enlace de la LAN A) |
| **Acceso** | `ne-acceso` con login RADIUS personal (`giovanni`), canal `consola-r4`; motor de la consola R4 |
| **Código en PRD** | PR #197 (relleno tardío del historial) y PR #204 (atribución por línea con extract posterior), instaladas el mismo día |

## Objetivo

Comprobar que un drift hecho por una persona autorizada y revertido de inmediato queda en el
historial del NOC (Network Operations Center) **con su usuario**, abierto y cerrado.

## Resultado

| Paso | Hora | Detalle |
|------|------|---------|
| Foto inicial | 18:42 | r3 en `sync` en el NOC; respaldo y `revertir.sh` en `/root/drift/` |
| Inyección | 18:42:46 | `vrrp 13 priority 50`; syslog `device-config … by=giovanni` |
| Detección | 18:43:35 | DR-1106-264 (removed) y 265 (added), **usuario giovanni**, canal ssh (pipeline forzado: 49 s) |
| Reversión | 18:44:20 | Por `ne-acceso`, también registrada a nombre de giovanni |
| Cierre | 18:44:46 | Los dos eventos cerrados **con el usuario**; 0 drift abiertos al final |
| Red | 18:45 | r3 Master de VRRP 13 otra vez; OSPF 12 vecinos Full; ping host1 → host2 OK |

**Veredicto:** OK. El evento conserva el usuario al abrirse y al cerrarse.

## Alcance y limitaciones

- No se reprodujo la carrera exacta del Mensaje 55 (evento guardado antes del informe de
  atribución y revertido antes del barrido siguiente): la atribución llegó en el mismo pipeline.
  Ese caso (`fill_late`) queda cubierto por las pruebas automáticas de la PR #197.
- Sin datos simulados: equipo real del lab en PRD, revertido y verificado.