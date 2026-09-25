# Mensajes para Giovanni (R4 — CI/CD y pruebas)

> **Destinatario:** Giovanni Borzone (R4)
> **Canal:** repo Git `NetEnforcer_Capstone` — carpeta `09_Planificacion/Mensajes_Equipo/`

---

## Mensaje 1 — Caso de prueba vivo: drift del MX

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-09-25 |
| **De** | Constanza (R1) |
| **Estado** | `nuevo` |
| **Asunto** | Qué se puede probar hoy y qué no automatizar |

### Hola Giovanni

Hay un caso real de drift en el lab, sin simular la pantalla.

### Caso

Equipo `meraki` en el dashboard: no coincide con
`04_Source_of_Truth/meraki/netenforcer_duoc.txt`. Se ve el rename de la
VLAN 1 y la regla `PRUEBANET_ENFORCER`. `fw1` también está en drift.
r1–r4 y sw1 están en sincronía.

La extracción es `netenforcer meraki` en `netenforcer-lab`, por la API
del Dashboard. No hay SSH al MX.

### Qué te toca

1. Cuando Isidora y Constanza publiquen el dashboard en la EC2, el caso
   se puede revisar sin túnel SSM. Hoy la página es local (Vite :5173
   más `abrir-api-lab.ps1`).
2. No escribas un test de CI que llame a la API de Meraki con la key
   del lab, ni que dependa del túnel IPsec.
3. No commitees `.env`, la API key ni la PSK. No apuntes pruebas a la
   red corporativa de AFP Uno.

---

*Fin del mensaje 1.*
