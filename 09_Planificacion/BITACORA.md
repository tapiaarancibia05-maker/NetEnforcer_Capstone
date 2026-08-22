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
| 2026-08-20 | 1 | Invitación colaborador `connymagnetic` (write) |
| 2026-08-20 | 1 | Invitación colaborador `Gioborga` (write) |
| 2026-08-20 | 1 | Respaldo completo en GitHub (docs + bitácora) |
| 2026-08-20 | 1 | Transferencia de repos a `tapiaarancibia05-maker` (pendiente aceptar) |
| 2026-08-20 | 1 | Transferencias aceptadas; remoto actualizado a cuenta nueva |
| 2026-08-20 | 1 | Cuenta canónica GitHub: `tapiaarancibia05-maker` |
| 2026-08-21 | 1 | Invitación colaborador `isidjaramillo` (write) |
| 2026-08-21 | 1 | Respaldo pre-reunión afinamiento Fase 1 (20:30) |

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

### 2026-08-20 — Invitación de colaborador en GitHub

- **Fase:** 1 — Investigación / gobernanza del proyecto
- **Qué:** Se envió invitación de colaborador con permiso **write** (`push`)
  al usuario `connymagnetic` en el repo privado NetEnforcer_Capstone.
- **Por qué:** Permitir trabajo en equipo sobre el respaldo remoto del título.
- **Archivos:** (cambio en GitHub; sin código local)
- **Notas:** La persona debe aceptar la invitación en GitHub o por correo.
  Pendiente: usuarios de las otras personas del equipo (si aplica).

### 2026-08-20 — Invitación de colaborador `Gioborga`

- **Fase:** 1 — Investigación / gobernanza del proyecto
- **Qué:** Se envió invitación de colaborador con permiso **write** (`push`)
  al usuario `Gioborga`.
- **Por qué:** Completar el acceso del equipo al repo privado del título.
- **Archivos:** (cambio en GitHub; sin código local)
- **Notas:** Debe aceptar la invitación en GitHub o por correo.

### 2026-08-20 — Respaldo completo en GitHub

- **Fase:** 1 — Investigación / gobernanza del proyecto
- **Qué:** Commit y push de bitácora (colaboradores) y documentos nuevos:
  mapeo/autoevaluación de competencias, diario de reflexión, análisis de
  perfil de egreso, estrategia de infraestructura virtual y división de roles.
- **Por qué:** Mantener el remoto sincronizado como respaldo del trabajo del
  equipo.
- **Archivos:**
  - `09_Planificacion/BITACORA.md`
  - `09_Planificacion/Division_Roles_Equipo.docx`
  - `01_Documentacion/Informe_Final/Mapeo_Competencias_Perfil_Egreso.docx`
  - `01_Documentacion/Marco_Teorico/1.1_APT122_AutoevaluacionCompetenciasFase1_COMPLETADA.docx`
  - `01_Documentacion/Marco_Teorico/1.2_APT122_DiarioReflexionFase1_COMPLETADA.docx`
  - `01_Documentacion/Marco_Teorico/Analisis_Competencias_Perfil_Egreso.docx`
  - `02_Arquitectura_Diseno/Estrategia_Infraestructura_Virtual.docx`
- **Notas:** Sin secretos ni inventarios reales.

### 2026-08-20 — Transferencia de repos a cuenta nueva

- **Fase:** 1 — Investigación / gobernanza del proyecto
- **Qué:** Se inició la transferencia de todos los repositorios de
  `critapiaa-beep` hacia `tapiaarancibia05-maker`, incluido
  `NetEnforcer_Capstone` y 6 repos adicionales.
- **Por qué:** Continuar el trabajo desde la cuenta nueva (acceso web a
  `critapiaa-beep` bloqueado por 2FA sin recovery).
- **Archivos:** (cambio en GitHub; bitácora local)
- **Notas:** Pendiente: aceptar las transferencias iniciando sesión como
  `tapiaarancibia05-maker`. Luego actualizar `origin` local y reinvitar
  colaboradores (`Gioborga`, `connymagnetic`) si hiciera falta.

### 2026-08-20 — Transferencias aceptadas y remoto actualizado

- **Fase:** 1 — Investigación / gobernanza del proyecto
- **Qué:** Se verificó que los 7 repos ya pertenecen a
  `tapiaarancibia05-maker`. Se actualizó `origin` local de NetEnforcer a la
  nueva URL. Colaboradores `Gioborga` y `connymagnetic` conservan write;
  `critapiaa-beep` quedó como colaborador write tras la transferencia.
- **Por qué:** Cerrar el traspaso de cuenta y dejar el workspace apuntando al
  dueño correcto.
- **Archivos:**
  - `09_Planificacion/BITACORA.md`
  - `09_Planificacion/PROMPT_MAESTRO.md`
  - remoto Git `origin`
- **Notas:** URL canónica:
  `https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone`

### 2026-08-20 — Cuenta GitHub canónica para todos los git futuros

- **Fase:** 1 — Investigación / gobernanza del proyecto
- **Qué:** Se fijó `tapiaarancibia05-maker` como única cuenta para operaciones
  git/gh del proyecto (push, PRs, invitaciones, repos nuevos). Se añadió regla
  Cursor `github-cuenta-canonica.mdc` y se actualizó el prompt maestro.
- **Por qué:** Evitar seguir usando `critapiaa-beep` tras el traspaso y el
  bloqueo 2FA de la cuenta antigua.
- **Archivos:**
  - `.cursor/rules/github-cuenta-canonica.mdc`
  - `09_Planificacion/PROMPT_MAESTRO.md`
  - `09_Planificacion/BITACORA.md`
- **Notas:** Requiere autenticar `gh` en esta PC como
  `tapiaarancibia05-maker` (`gh auth login` / `gh auth switch`).

### 2026-08-21 — Invitación de colaborador `isidjaramillo`

- **Fase:** 1 — Investigación / gobernanza del proyecto
- **Qué:** Se envió invitación de colaborador con permiso **write** (`push`)
  al usuario `isidjaramillo` en
  `tapiaarancibia05-maker/NetEnforcer_Capstone`.
- **Por qué:** Incorporar al equipo de trabajo del título.
- **Archivos:** (cambio en GitHub; bitácora local)
- **Notas:** Debe aceptar la invitación en GitHub o por correo. Equipo write
  actual (tras aceptar): `Gioborga`, `connymagnetic`, `isidjaramillo`.

### 2026-08-21 — Respaldo pre-reunión afinamiento Fase 1

- **Fase:** 1 — Investigación / gobernanza del proyecto
- **Qué:** Push de bitácora (invitación `isidjaramillo`) y actualización del
  mapeo de competencias al perfil de egreso, antes de la reunión de equipo
  a las 20:30 para afinar detalles de Fase 1.
- **Por qué:** Dejar el remoto sincronizado como base común para la reunión.
- **Archivos:**
  - `09_Planificacion/BITACORA.md`
  - `01_Documentacion/Informe_Final/Mapeo_Competencias_Perfil_Egreso.docx`
- **Notas:** Objetivo de la reunión: cerrar gaps de Fase 1 (documento de
  diseño, diagramas, modelo de datos).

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
