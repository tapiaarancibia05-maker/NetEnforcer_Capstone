# Bitácora — NetEnforcer Capstone

Registro cronológico de cambios **desde el inicio del proyecto hasta el cierre**.
Cada entrada debe indicar: fecha, fase, qué se hizo, por qué, y archivos tocados.

**Convención de entrada:**

```markdown
### YYYY-MM-DD — Título corto
- **Fase:** N — Nombre
- **Qué:** ...
- **Por qué:** ...
- **Archivos:** `ruta/archivo` ...
- **Notas:** (opcional)
```

---

## Índice rápido

| Fecha | Fase | Resumen |
|-------|------|---------|
| 2026-08 (previo) | 0 / 1 | Arranque del repositorio base |
| 2026-08-19 | 1 | Prompt maestro + bitácora + regla Cursor |
| 2026-08-19 | 1 | Respaldo inicial en GitHub (repo privado) |

---

## Entradas

### 2026-08 (fecha exacta no registrada) — Arranque del repositorio

- **Fase:** 0–1 — Inicialización / Investigación
- **Qué:** Se creó la base del proyecto de título NetEnforcer en el workspace
  `NetEnforcer_Capstone`, con README de presentación, reglas del asistente,
  dependencias Python previstas e ignore de secretos/artefactos.
- **Por qué:** Establecer la “Única Fuente de Verdad” documental del repo y el
  contrato de trabajo con Cursor antes de escribir el motor core.
- **Archivos:**
  - `README.md` — descripción, stack, estructura, fases, alcance
  - `.cursorrules` — rol, ciclo de 5 fases, stack, estructura, código, seguridad,
    protocolo de trabajo, roadmap 16 semanas, fuera de alcance, entregables
  - `.gitignore` — Python, venv, `.env`, inventarios reales, configs extraídas,
    logs, IDE, GNS3
  - `03_Codigo_Fuente/requirements.txt` — Nornir/Netmiko/NAPALM, FastAPI,
    Slack, GitPython, dotenv, pytest, black/flake8/mypy
- **Notas:** Aún no existen módulos bajo `src/` ni carpetas 01–10 pobladas
  (salvo esta planificación). El dashboard previsto es FastAPI + Jinja2
  (sin Node obligatorio).

### 2026-08-19 — Prompt maestro y bitácora formal

- **Fase:** 1 — Investigación / gobernanza del proyecto
- **Qué:** Se crearon el **prompt maestro** reutilizable para sesiones de Cursor
  y esta **bitácora** para trazar cambios de principio a fin. Además, una regla
  de proyecto en `.cursor/rules/` para que el asistente actualice ambos
  documentos de forma sistemática.
- **Por qué:** Evitar pérdida de contexto entre chats, documentar decisiones y
  cumplir el entregable de planificación (`09_Planificacion/`: Gantt, sprints,
  bitácora).
- **Archivos:**
  - `09_Planificacion/PROMPT_MAESTRO.md` (nuevo)
  - `09_Planificacion/BITACORA.md` (nuevo, este archivo)
  - `.cursor/rules/prompt-maestro-y-bitacora.mdc` (nuevo)
- **Notas:** A partir de esta fecha, toda feature, fix, docs o refactor
  relevante debe añadir una entrada aquí al cerrar la tarea.

### 2026-08-19 — Respaldo inicial en GitHub

- **Fase:** 1 — Investigación / gobernanza del proyecto
- **Qué:** Se inicializó Git en el workspace y se creó el repositorio remoto
  privado `critapiaa-beep/NetEnforcer_Capstone` como respaldo. Primer commit
  con README, reglas, dependencias, prompt maestro y bitácora.
- **Por qué:** El proyecto aún no era un repo Git; se necesita un remoto para
  no perder el trabajo y alinear el SoT con GitHub (stack obligatorio).
- **Archivos:**
  - Repo Git local (`.git/`) y remoto `origin`
  - Contenido versionado: `README.md`, `.cursorrules`, `.gitignore`,
    `03_Codigo_Fuente/requirements.txt`, `09_Planificacion/`, `.cursor/rules/`
- **Notas:** Repositorio **privado** (respaldo). El entregable final del título
  pide un repo público; se puede cambiar la visibilidad más adelante. Sin
  secretos ni inventarios reales.

---

## Plantilla para copiar

### YYYY-MM-DD — Título corto
- **Fase:** N — Nombre
- **Qué:**
- **Por qué:**
- **Archivos:**
- **Notas:**

---

## Historial de fases (marcar al completar)

- [ ] Fase 1 — Investigación (documento de diseño)
- [ ] Fase 2 — Infraestructura (lab + SoT)
- [ ] Fase 3 — Motor Core (extractor)
- [ ] Fase 4 — Diff Engine (LCS)
- [ ] Fase 5 — Alertas + UI
- [ ] Fase 6 — Remediación (rollback)
- [ ] Fase 7 — Testing + cierre (informe final)

---

*Fin de la bitácora activa. Las entradas nuevas van al final de `## Entradas`,
antes de la plantilla (orden cronológico ascendente: más antiguo primero).*
