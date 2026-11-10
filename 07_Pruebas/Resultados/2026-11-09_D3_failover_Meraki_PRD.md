# Prueba D3 en PRD: failover del par MX100 de Meraki (centro de datos)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-09, 18:28 a 19:15 (hora de Chile) |
| **Ambiente** | PRD (producción, `netenforcer-lab`) y sitio Meraki real (org `Net_EnforcerDuoc_2`) |
| **Responsables** | Giovanni (R4), en remoto con la consola R4 y la Dashboard API (solo lectura); Isidora (R3), en el DC (centro de datos) |
| **Equipos** | 2 MX100 en warm spare (respaldo en caliente): MX100_PRIMARIO y MX100_RESPALDO; 2 switches MS120-24 (Perimetral 1 y 2), unidos por los puertos 23 y 24 |
| **Medición** | Notebook por cable en la VLAN (Virtual Local Area Network) 10 de Perimetral 2, con `ping -t` a Internet y a la puerta de enlace, y una videollamada constante con Isidora |
| **Criterio (R4)** | Los usuarios siguen con red al fallar un MX o un enlace; el par vuelve solo a su estado inicial |

## Resultado: aprobada para los usuarios

| Prueba | Qué se hizo | Corte medido (Isidora) | Línea de tiempo del Dashboard |
|--------|-------------|------------------------|-------------------------------|
| 1 | Cambio de roles por la API (consola R4), ida y vuelta | Ida 1 s · vuelta 1 s | Ida 18:42:53; vuelta 18:52:58 |
| 2 | Sacar el cable del puerto 23 (enlace entre switches) | Al sacar 1 s · al reconectar 1 s | Puerto 23 fuera 18:52:21–18:57:42; el puerto 24 nunca cayó |
| 3 | Sacar el cable de Internet (WAN 1) del MX principal | Al sacar 1 s · al reconectar 1 s | WAN 1 fuera 19:01:01–19:04:08; el respaldo procesa tráfico a los ~7 s y devuelve el rol 19:05:54 |
| 4 | Desenchufar el MX principal | Al apagar 3 s · al volver 3 s | Fuera ~19:07:29–19:12:15; el respaldo devuelve el rol 19:13:28; principal en línea 19:14:32 |

En las cuatro pruebas el corte fue **casi imperceptible**: la videollamada no se cortó. Al terminar,
el MX100_PRIMARIO quedó como principal y los 6 equipos en línea.

## Hallazgos

| # | Hallazgo | Responsable | Estado |
|---|----------|-------------|--------|
| H1 | El túnel IPsec (Internet Protocol Security) del lab no siguió al MX de respaldo: el router del ISP (Internet Service Provider) reenviaba el túnel solo al MX principal. Además, el proxy IKE (Internet Key Exchange) marcaba como IKE los datos cifrados, así que el túnel negociaba pero no pasaban datos | R1 (Constanza) | Corregido en la PR #236 (IP virtual del warm spare y arreglo del proxy); falta repetir la prueba 1 para verificarlo (Mensaje 48) |
| H2 | El timer que actualiza la IP del peer no reinicia el túnel si la IP no cambió | R1 (Constanza) | Alternativas en el Mensaje 48 |
| H3 | Después de la prueba 4, el MX rechazó el túnel con `NO_PROPOSAL_CHOSEN` (19:22) | R1 (Constanza) | Por confirmar si coincidió con su cambio de configuración (Mensaje 48) |
| H4 | El Dashboard marcó offline al MX desenchufado recién a los ~4 minutos | — | Comportamiento de la nube de Meraki; para la medición vale el ping, no el Dashboard |
| H5 | En la vuelta de la prueba 1 hubo 8 cambios de rol VRRP (Virtual Router Redundancy Protocol) en menos de 2 minutos y una alerta «Client IP conflict»; coincidió con la prueba 2 | R4 | Sin corte para los usuarios; observar en la repetición de la prueba 1 |
| H6 | El NOC (Network Operations Center) muestra en rojo el enlace «PAR HA» (High Availability) porque Meraki dejó de informar el enlace lógico entre los MX (18:35) y el NOC lo recuerda caído; el camino físico está completo | R3 (Isidora) | Por proponer: no recordar ese enlace o limpiar la memoria antes del video |
| H7 | El resultado de la consola R4 marca el túnel `up` a los 0 s en la ida de la prueba 1, mientras el lab lo mostraba en `CONNECTING` | R4 | Revisar cómo mide el túnel la consola |

## Notas

- Fuera de la guía, a las 18:28 se desconectó por ~4 minutos el cable LAN del MX principal; ese
  minuto no cuenta como prueba.
- En Meraki todo fue de solo lectura, salvo el cambio de roles de la prueba 1 (consola R4, con
  confirmación y vuelta automática).
- La prueba 1 se repetirá con la IP virtual del warm spare para verificar H1.
