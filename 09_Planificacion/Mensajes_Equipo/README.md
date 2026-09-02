# Mensajes del equipo — NetEnforcer

Buzón de mensajes **entre roles** para que Cursor, Kiro u otro asistente los
encuentre cuando alguien pregunte *«¿hay mensajes para mí?»* o abra una sesión
nueva.

## Cómo usarlo

| Rol | Archivo | Cuándo leerlo |
|-----|---------|---------------|
| **R3 — Isidora** | [`Isidora_R3.md`](./Isidora_R3.md) | Si Isidora pregunta por mensajes, novedades o contexto del dashboard |
| **R1 — Constanza** | *(pendiente)* | — |
| **R4 — Giovanni** | *(pendiente)* | — |

## Convención

- Un archivo por destinatario: `Nombre_Rol.md` (ej. `Isidora_R3.md`).
- Cada mensaje lleva **fecha**, **de quién** y **estado** (`nuevo` / `leído`).
- No incluir secretos (IPs reales de prod, passwords, tokens).
- Al agregar un mensaje nuevo, actualizar `BITACORA.md` y, si aplica, el steering
  en `.cursor/rules/mensajes-equipo.mdc` y `.kiro/steering/mensajes-equipo.md`.

## Pregunta típica en chat

```text
¿Hay mensajes para mí?
```

El asistente debe listar los mensajes con estado `nuevo` del buzón del usuario
(identificado por rol o nombre).
