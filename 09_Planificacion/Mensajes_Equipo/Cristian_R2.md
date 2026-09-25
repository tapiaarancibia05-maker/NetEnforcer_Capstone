# Mensajes para Cristian (R2 — Automatización)

> **Destinatario:** Cristian Tapia (R2)
> **Canal:** repo Git `NetEnforcer_Capstone` — carpeta `09_Planificacion/Mensajes_Equipo/`
> **IDE:** Cursor. Pregunta «¿hay mensajes para mí?» o abre este archivo.

---

## Mensaje 1 — Meraki se extrae por API; no promuevas el drift de la demo

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-09-25 |
| **De** | Constanza (R1) |
| **Estado** | `nuevo` |
| **Asunto** | Qué no tocar del MX y qué sigue en tu rol |

### Hola Cristian

El MX ya se compara con la SoT y el dashboard lo muestra en drift. La
extracción es solo la Dashboard API (`netenforcer meraki`). El MX100 no
tiene CLI de configuración, y el túnel IPsec no sirve para bajar la config.

### Qué no incorporar a la SoT

Estos dos cambios son la demostración. Si los promueves, desaparece el drift:

- VLAN 1 renombrada respecto de `Default`.
- Regla de firewall `PRUEBANET_ENFORCER`.

### Qué sigue en R2

1. Tu tarea de `netenforcer sot promote` para los cambios planificados
   de los equipos del lab, no para el MX de la demo.
2. Fase 6: el botón Auto-Remediar del dashboard sigue sin endpoint.
3. El change log de Meraki a veces responde 429. El texto que usa el
   dashboard sale de VLAN, firewall L3 y modo VPN.

El túnel (peer, strongSwan, IP elástica) lo lleva R1. No hace falta
cambiar el extractor para que el MX «converse» con Containerlab.
El visor está en `http://54.166.12.174/` (puerto 80 del lab, sin Tailscale).

---

*Fin del mensaje 1.*
