# Mensajes del equipo — NetEnforcer

Buzón de mensajes **entre roles**. Cada persona lee su archivo en el IDE que use
(Cristian/R2: **Cursor**; Isidora/R3: **VS Code**; también visible en GitHub).

## Cómo usarlo

| Rol | Archivo | IDE / cómo leerlo |
|-----|---------|-------------------|
| **R3 — Isidora** | [`Isidora_R3.md`](./Isidora_R3.md) | **VS Code** — abrir el archivo en el repo; mensajes `nuevo` |
| **R2 — Cristian** | [`Cristian_R2.md`](./Cristian_R2.md) | **Cursor** — «¿hay mensajes para mí?» |
| **R1 — Constanza** | [`Constanza_R1.md`](./Constanza_R1.md) | Abrir el archivo en el repo tras `git pull` |
| **R4 — Giovanni** | [`Giovanni_R4.md`](./Giovanni_R4.md) | Abrir el archivo en el repo |

## Convención

- Un archivo por destinatario: `Nombre_Rol.md` (ej. `Isidora_R3.md`).
- Cada mensaje lleva **fecha**, **de quién** y **estado** (`nuevo` / `leído`).
- **Fecha = día en Chile** (`America/Santiago`). Si se indica hora, también Chile
  (no UTC sin convertir). Ver `.cursor/rules/hora-chile.mdc`.
- No incluir secretos (IPs reales de prod, passwords, tokens).
- Al agregar un mensaje nuevo, actualizar `BITACORA.md` y, si aplica, la regla
  en `.cursor/rules/mensajes-equipo.mdc` (Cursor / R2).

## Pregunta típica en chat (R2 — Cursor)

```text
¿Hay mensajes para mí?
```

El asistente de Cursor lista los mensajes `nuevo` del buzón del rol indicado.

**R3 (Isidora):** no usa Cursor; revisa directamente `Isidora_R3.md` en VS Code
tras `git pull`.
