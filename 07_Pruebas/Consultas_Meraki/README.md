# Consultas Meraki — Bitácora de laboratorio (API real, solo lectura)

Evidencia y aprendizajes de la exploración inicial de la API de Meraki
Dashboard, hecha sobre la cuenta trial (30 días, Full Access) de la
organización **DuocUC**, como insumo para la metodología del capstone
"NetEnforcer".

**Importante:** todas las consultas son `GET` (solo lectura). No se aplicó
ningún cambio de configuración sobre el MX ni sobre ninguna otra entidad de
Meraki. Ejecutadas con [`meraki_lab_test.py`](meraki_lab_test.py), que usa el
SDK oficial `meraki` y lee la API key exclusivamente desde
`os.environ["MERAKI_API_KEY"]` (poblada localmente vía un `.env` en la raíz
del repo, ignorado por git — la key nunca se hardcodea ni se imprime).

## Contexto detectado

- Organización: **DuocUC** (id `1795736`), licenciamiento co-term, región
  North America.
- Red: **NetEnforcer_Duoc** (id `N_3893924827815219885`), `productTypes:
  ["appliance"]` — la red trial solo tiene el MX habilitado, sin switches
  Meraki ni APs inscritos todavía.
- Dispositivos: **2x MX100** ("MX Primario" y "MX Secundario"), lo que indica
  que la organización trial viene preconfigurada con un par de alta
  disponibilidad (HA) en vez de un único MX.

Por eso las consultas 7 (`switch/ports`) y 8 (`wireless/ssids`) se
**omitieron automáticamente**: el script revisa `productTypes` de la red y el
prefijo del modelo de cada device antes de llamarlas, y no hay switches ni
wireless que consultar en este momento. Si más adelante se agregan esos
equipos a la red trial, basta con volver a correr el script para que esas
consultas se ejecuten y generen sus propias carpetas.

## Consultas ejecutadas, en orden

| # | Carpeta | Endpoint | Resultado |
|---|---------|----------|-----------|
| 1 | [`01_organizations/`](01_organizations/) | `GET /organizations` | 1 organización (DuocUC) |
| 2 | [`02_networks/`](02_networks/) | `GET /organizations/{organizationId}/networks` | 1 red (NetEnforcer_Duoc) |
| 3 | [`03_devices/`](03_devices/) | `GET /networks/{networkId}/devices` | 2 dispositivos (par HA de MX100) |
| 4 | [`04_firewall_rules/`](04_firewall_rules/) | `GET /networks/{networkId}/appliance/firewall/l3FirewallRules` | 1 regla (la regla default `allow any/any`) |
| 5 | [`05_uplinks/`](05_uplinks/) | `GET /devices/{serial}/appliance/uplinks/settings` | WAN1 y WAN2 configuradas, ambas con IP estática |
| 6 | [`06_uplink_public_ip/`](06_uplink_public_ip/) | `GET /organizations/{organizationId}/appliance/uplink/statuses` | IP pública real de WAN1 en ambos MX; WAN2 sin conectar |
| 7 | — (omitida) | `GET /devices/{serial}/switch/ports` | No aplica: no hay switches Meraki en la red |
| 8 | — (omitida) | `GET /networks/{networkId}/wireless/ssids` | No aplica: la red no tiene `productType` `wireless` |

Cada carpeta contiene:
- `request.txt` — método, endpoint y parámetros usados (sin la API key).
- `response.json` — la respuesta completa de la API, indentada.
- `resumen.txt` — explicación en lenguaje simple de qué significa esa
  respuesta.

## Qué aprendí de cada consulta

1. **`/organizations`** — Confirma que una API key de Meraki puede tener
   visibilidad sobre múltiples organizaciones; en este caso la cuenta trial
   solo expone una (DuocUC). El `id` de esta respuesta es el que hay que
   pasar como `organizationId` en la consulta siguiente — es la puerta de
   entrada a toda la jerarquía de la API.

2. **`/organizations/{organizationId}/networks`** — Una "network" en Meraki
   agrupa dispositivos de un mismo sitio y define, vía `productTypes`, qué
   familias de API aplican a esa red (`appliance`, `switch`, `wireless`,
   etc.). Esto es clave: antes de llamar a un endpoint específico de
   switch/wireless, conviene revisar `productTypes` para no consultar (o
   asumir) equipos que no existen — así se evita el patrón de "adivinar" el
   inventario, que es justo lo que NetEnforcer busca reemplazar por datos
   reales.

3. **`/networks/{networkId}/devices`** — El inventario real reveló algo que
   no era evidente de antemano: la red trial no tiene un único MX, sino un
   **par en alta disponibilidad** (MX Primario / MX Secundario). Esto es
   relevante para el diseño de NetEnforcer: al modelar drift de
   configuración sobre equipos Meraki, hay que decidir si el "objeto"
   comparable es el MX individual (por serial) o la pareja HA como unidad
   lógica.

4. **`/networks/{networkId}/appliance/firewall/l3FirewallRules`** — La red
   trial trae únicamente la regla default (`allow Any/Any/Any`), que Meraki
   siempre agrega implícitamente al final de la lista aunque no se haya
   configurado ninguna regla propia. Aprendizaje metodológico: al comparar
   este endpoint contra un "source of truth" declarativo, el diff engine
   debe tratar esta regla default como un elemento esperado y no como un
   hallazgo de drift.

5. **`/devices/{serial}/appliance/uplinks/settings`** — Expone directamente
   cómo el MX arma WAN1/WAN2 (modo estático vs DHCP, gateway, DNS). A
   diferencia de un `show running-config` por SSH, acá la configuración
   llega ya estructurada en JSON por interfaz — no hay que parsear texto. Es
   el mismo tipo de dato que hoy se extrae por Netmiko en el Catalyst
   9200L, pero obtenido sin ninguna sesión CLI/SSH, solo HTTPS + API key.

6. **`/organizations/{organizationId}/appliance/uplink/statuses`** — Esta
   consulta se agregó después, a pedido puntual, para rescatar la **IP
   pública real** de ambos MX (a diferencia de `/appliance/uplinks/settings`,
   que solo muestra la configuración solicitada, no el estado). Dos hallazgos
   no evidentes de antemano:
   - Ambos MX reportan la **misma IP pública** en WAN1
     (`186.106.31.249`), porque los dos están detrás del mismo router/NAT
     local (`gateway 192.168.1.1`) y reciben su IP interna por DHCP —  no es
     que Meraki "comparta" una IP pública entre el par HA, es una
     consecuencia de la topología de laboratorio. WAN2 aparece
     `status: "not connected"` en ambos.
   - El campo `highAvailability.role` (`primary`/`spare`) que reporta la API
     **no coincide** con el nombre que el administrador le puso a cada
     equipo en el dashboard: el dispositivo llamado "MX Primario" tiene rol
     real `spare`, y "MX Secundario" tiene rol real `primary`. El script
     detecta y marca automáticamente esta discrepancia en el `resumen.txt`.
     Es un ejemplo concreto, con datos reales, de por qué el "source of
     truth" de NetEnforcer debe basarse en el **estado reportado por la
     API/equipo** y no en una etiqueta o nombre asignado manualmente — ese
     tipo de desalineación es justamente una forma de drift.

7. **`/devices/{serial}/switch/ports`** (no aplicable todavía) — Confirmé
   que el endpoint solo tiene sentido si el device tiene modelo `MS*`; el
   script lo detecta filtrando `devices` por prefijo de modelo antes de
   llamarlo, evitando una llamada innecesaria (y un 404) contra la API.

8. **`/networks/{networkId}/wireless/ssids`** (no aplicable todavía) — Mismo
   patrón: solo aplica si `productTypes` de la red incluye `wireless`. Es un
   ejemplo concreto de por qué, al automatizar consultas contra múltiples
   redes/organizaciones, conviene siempre consultar capacidades (`networks`,
   `devices`) antes de asumir qué endpoints de producto existen.

## Aprendizaje general para la metodología

La API de Meraki reemplaza por completo la necesidad de CLI/SSH para esta
parte de la topología: toda la información de inventario, firewall y
uplinks llega ya en JSON estructurado, lo que simplifica el diseño del
`extractor` de NetEnforcer para los equipos Meraki en comparación con el
extractor basado en Netmiko/NAPALM usado para el Catalyst 9200L. El costo es
que cada consulta depende de conocer primero `organizationId` y `networkId`
(no hay un único endpoint "dame todo"), y de revisar `productTypes` /
modelo de dispositivo antes de saber qué sub-API's (`switch`, `wireless`)
tienen sentido llamar.
