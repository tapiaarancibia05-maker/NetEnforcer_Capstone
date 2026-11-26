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
| 2026-10-30 | 5 | Dashboard: login real con roles, MFA por persona y proveedor intercambiable |
| 2026-10-30 | 5 | Dashboard: topología de AP por puerto del switch, gráficos y nombres |
| 2026-10-15 | 5 | Topología dinámica: nuevos equipos Meraki se integran automáticamente |
| 2026-10-15 | 5 | Motor de extracción verificado funcional con nueva org Meraki (Net_EnforcerDuoc_2) |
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
| 2026-08-22 | 2 | AWS CLI: perfil `cursor` como default del proyecto |
| 2026-08-22 | 1 | R1 se nombra Constanza (trato) |
| 2026-08-22 | 2 | Lab local FRR: OSPF + SoT mínima |
| 2026-08-22 | 2 | Lab local ampliado: r3, r4, sw1, host2 |
| 2026-08-22 | 2 | Handoff AWS para Constanza (R1) |
| 2026-08-22 | 2 | Prompt setup PC/Cursor de Constanza |
| 2026-08-22 | 2 | Prompt Cursor para crear VPC/EC2 AWS Fase A |
| 2026-08-22 | 4 | Diff Engine LCS SoT vs extract |
| 2026-08-22 | 4 | Pruebas manuales drift en r1 (OK) |
| 2026-08-22 | 1 | Resumen de logros del día para el equipo |
| 2026-08-23 | 2 | Solución infra AWS v2 (créditos USD 101 a dic) |
| 2026-08-23 | 1 | Apuntes presentación avances R2 |
| 2026-08-23 | 2 | EC2 lab AWS: m7i-flex.large + Docker/clab + FRR |
| 2026-08-23 | 3–4 | Prueba R2 extract+diff contra lab AWS (sin drift) |
| 2026-08-23 | 3–4 | Manual paso a paso pruebas R2 vs AWS |
| 2026-08-23 | 4 | Falso drift Building configuration (BOM) |
| 2026-08-23 | 2 | Stop EC2 lab (fin de sesión) |
| 2026-08-23 | 1–4 | Registro del día R1+R2 + respaldo GitHub |
| 2026-08-25 | 1 | Presentación R2 equipo (slides HTML + guion) |
| 2026-08-25 | 2 | Lab canónico = solo AWS (PC = código/Git/diff) |
| 2026-08-30 | 5 | Guía dashboard full-stack + Node.js instalado (Isidora) |
| 2026-08-30 | 5 | Backend FastAPI del dashboard conectado al diff_engine (Isidora) |
| 2026-09-01 | 5 | Buzón mensajes equipo + resumen prototipo para Isidora (R3) |
| 2026-09-01 | 2 | Lab canónico unificado: FRR + módulo AAA en netenforcer-lab |
| 2026-09-01 | 3–4 | Sandbox apagada; lab canónico listo para extract+diff (sin drift) |
| 2026-09-01 | 4 | fw1 en SoT + diff engine (iptables); registro sot_registry |
| 2026-09-01 | 4 | Guía CLI paso a paso + script probar-cli.ps1 |
| 2026-09-07 | 2 | Regla cierre sesión: respaldo local/GitHub + apagar EC2 |
| 2026-09-07 | 1 | Acta reunión trabajo 2 en Documentación |
| 2026-09-22 | 4 | SoT fw1: regla retorno RADIUS eth3→eth1 |
| 2026-09-22 | 1 | Prompt informe AFP Uno / Meraki (Claude) + autoevaluación APT122 |
| 2026-09-24 | 3 | Exploración API Meraki real + creación VLAN Prueba_isi (Isidora) |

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

### 2026-08-22 — AWS CLI: perfil Cursor por defecto

- **Fase:** 2 — Infraestructura
- **Qué:** Se dejó el usuario IAM `Cursor` como perfil AWS por defecto de este
  proyecto (`cursor` y `[default]` en la máquina local). Convención documentada
  para no mezclar con el perfil `cristian`.
- **Por qué:** La CLI no usaba perfil default; el laboratorio cloud (ADR-001)
  debe ejecutarse siempre con el mismo principal IAM.
- **Archivos:**
  - `.env.example` — `AWS_PROFILE=cursor`, región `us-east-1`
  - `.env` — local, ignorado por git
  - `.cursor/rules/aws-perfil-cursor.mdc`
  - `09_Planificacion/PROMPT_MAESTRO.md`
- **Notas:** Access keys no van en el repositorio ni en esta bitácora.

### 2026-08-22 — R1: nombre de trato Constanza

- **Fase:** 1 — Gobernanza / equipo
- **Qué:** A R1 Infraestructura se la nombra **Constanza** (nombre completo:
  María Constanza Bravo). Queda en reglas de Cursor, prompt maestro y ADR-001.
- **Por qué:** El nombre de trato del equipo es Constanza, no María.
- **Archivos:**
  - `.cursor/rules/equipo-nombres.mdc`
  - `.cursorrules`
  - `09_Planificacion/PROMPT_MAESTRO.md`
  - `02_Arquitectura_Diseno/Diagramas_Arquitectura/ADR-001_Eleccion_Cloud_Provider.md`
- **Notas:** Correos y cuentas técnicas no se cambian.

### 2026-08-22 — Config mínima FRR (OSPF) y SoT local

- **Fase:** 2 — Infraestructura (lab local)
- **Qué:** Se cargó hostname, direccionamiento e OSPF area 0 entre r1 y r2
  (punto a punto). host1 tiene IP LAN. La misma config quedó en el lab y en
  `04_Source_of_Truth/frr/` para el Diff Engine.
- **Por qué:** El running-config vacío no servía para comparar drift.
- **Archivos:**
  - `05_Laboratorio/dev/lab.clab.yml`
  - `05_Laboratorio/dev/frr/`
  - `04_Source_of_Truth/frr/r1.conf`, `r2.conf`
  - `05_Laboratorio/dev/README.md`
- **Notas:** Adyacencia OSPF en Full. No hacer `docker restart` de los nodos FRR
  (rompe enlaces clab).

### 2026-08-22 — Lab local más grande (4 routers + sw1 + 2 hosts)

- **Fase:** 2 — Infraestructura (lab local)
- **Qué:** Se eliminaron los contenedores sueltos de clab/srlinux. Se amplió la
  topología a r1–r4, sw1 (L3 con FRR) y host1–host2, OSPF Full en todos los
  adyacencias. Inventario Nornir y SoT actualizados.
- **Por qué:** El arquetipo de 2 routers era insuficiente para demostrar drift
  en una red más realista. Nokia sigue fuera de este PC.
- **Archivos:**
  - `05_Laboratorio/dev/lab.clab.yml`
  - `05_Laboratorio/dev/frr/`
  - `03_Codigo_Fuente/config/inventory/hosts.yaml`
  - `04_Source_of_Truth/frr/`
- **Notas:** Bind-mount de `/etc/frr` no funciona en Docker Desktop; configs se
  aplican con `docker cp` + `vtysh -b`.

### 2026-08-22 — Handoff infra AWS para Constanza (R1)

- **Fase:** 2 — Infraestructura
- **Qué:** Documento de qué levantar en AWS (VPC, EC2, SG, fases A/B, imágenes,
  budgets) para que R1 no reutilice `VPCtest` ni subdimensione RAM de Nokia.
- **Por qué:** El lab local ya extrae config; el siguiente cuello es la VM cloud.
- **Archivos:** `05_Laboratorio/AWS_Handoff_R1_Constanza.md`
- **Notas:** Sin secretos ni keys.

### 2026-08-22 — Prompt setup PC de Constanza (Cursor)

- **Fase:** 2 — Infraestructura / onboarding
- **Qué:** Prompt para clonar GitHub, `gh`, AWS CLI y mismas reglas Cursor en el
  PC de R1, sin copiar keys de Cristian.
- **Por qué:** Constanza debe respaldar y trabajar contra el mismo repo.
- **Archivos:** `09_Planificacion/PROMPT_CURSOR_Setup_PC_Constanza.md`
- **Notas:** El remoto canónico es GitHub, no GitLab.

### 2026-08-22 — Prompt crear infra de red AWS (Fase A)

- **Fase:** 2 — Infraestructura
- **Qué:** Prompt autocontenido para que Cursor cree VPC `10.10.0.0/16`,
  subnet, SG y EC2 `t3.xlarge` en us-east-1, sin clab ni secretos en Git.
- **Por qué:** Constanza/R1 necesita un encargo ejecutable, no solo el handoff.
- **Archivos:** `09_Planificacion/PROMPT_CURSOR_AWS_Infra_FaseA.md`

### 2026-08-22 — Diff Engine LCS (R2)

- **Fase:** 4 — Diff Engine (anticipo sobre el lab local)
- **Qué:** Comparador LCS línea a línea SoT vs último extract, CLI
  `netenforcer diff --all`, clasificación high/medium/low. Validado en lab:
  r1–r4 y sw1 sin drift.
- **Por qué:** El extractor ya entrega running-config; el core R2 sigue con
  la detección de drift.
- **Archivos:**
  - `03_Codigo_Fuente/src/netenforcer/diff_engine/`
  - `03_Codigo_Fuente/tests/diff_engine/`
  - `03_Codigo_Fuente/src/netenforcer/main.py`

### 2026-08-22 — Pruebas manuales de drift (R2)

- **Fase:** 4 — Diff Engine
- **Qué:** Cristian validó en lab: cambio manual en r1 con vtysh, extract +
  diff detecta DRIFT; rollback contra SoT y vuelve a sin drift.
- **Por qué:** Cerrar el ciclo extractor → comparación con evidencia real.
- **Archivos:** (sin cambio de código; validación operativa)
- **Notas:** Remediación automática aún no implementada.

### 2026-08-22 — Resumen de logros para el equipo

- **Fase:** 1–4 (comunicado interno)
- **Qué:** Nota simple de lo hecho hoy (lab, extractor, diff, AWS, GitHub)
  para Constanza, Isidora y Giovanni.
- **Por qué:** Que el equipo pueda ponerse al día sin leer toda la bitácora.
- **Archivos:** `09_Planificacion/Bitacora/2026-08-22_Resumen_Logros_Equipo.md`

### 2026-08-23 — Solución infra AWS v2 (créditos)

- **Fase:** 2 — Infraestructura
- **Qué:** Nueva guía de sizing: 1× `t3.large` con stop, sin xlarge 24/7, sin
  segunda EC2; ADR-001-A; reutilizar VPC que ya creó Constanza.
- **Por qué:** USD 101,36 de crédito hasta el 2 dic 2026.
- **Archivos:**
  - `05_Laboratorio/Solucion_Infra_AWS_v2_Creditos.md`
  - `02_Arquitectura_Diseno/Diagramas_Arquitectura/ADR-001-A_Sizing_EC2_Creditos.md`

### 2026-08-23 — Apuntes presentación avances R2

- **Fase:** 1 — Comunicación de equipo
- **Qué:** Guion 8–10 min + demo para Meet (lab, extract/diff, AWS v2, pendientes).
- **Archivos:** `08_Presentaciones/2026-08-23_Apuntes_Avances_R2.md`

### 2026-08-23 — Lab AWS R1: instancia 8 GB + Docker + Containerlab + FRR

- **Fase:** 2 — Infraestructura
- **Qué:** Se redimensionó `netenforcer-lab1` a `m7i-flex.large` (8 GB) porque `t3.large` está bloqueado por Free plan. Se recortó el SG (SSH solo IP de Cristian). Se instaló Docker + Containerlab por SSM y se desplegó `lab.clab.yml` (4× FRR + sw1 + 2 hosts) con SoT OSPF. Vecinos r1↔r2 y r1↔r3 en Full.
- **Por qué:** Tener infra de equipo/demo en AWS sin romper el techo de créditos ni el Free plan.
- **Archivos:**
  - `05_Laboratorio/Scripts_Setup/bootstrap-ec2-docker-clab.sh`
  - `05_Laboratorio/Scripts_Setup/gen-ssm-apply-frr.py`
  - `05_Laboratorio/Solucion_Infra_AWS_v2_Creditos.md`
  - `02_Arquitectura_Diseno/Diagramas_Arquitectura/ADR-001-A_Sizing_EC2_Creditos.md`
- **Notas:** No hacer `docker restart` ni matar PID 1 en nodos FRR. IP pública cambia en cada start. Budgets 40/80 y Tailscale siguen pendientes. Stop la VM al terminar la sesión.

### 2026-08-23 — Prueba R2: extract + diff sobre el lab AWS

- **Fase:** 3–4 — Extractor / Diff Engine
- **Qué:** Se extrajo `show running-config` de r1–r4 y sw1 en la EC2 (mismo `docker exec` + `vtysh` que el extractor) y se corrió `netenforcer diff --all` contra la SoT. Resultado: **sin drift** en los 5 nodos. OSPF Full r1↔r2 y r1↔r3; ping host1→r1 `10.1.13.1` OK.
- **Por qué:** Confirmar que la infra de R1 es usable por el pipeline de R2, no solo que Docker está instalado.
- **Archivos:** extracts en `03_Codigo_Fuente/extracted_configs/` (gitignored)
- **Notas:** El extractor Nornir aún no corre *dentro* de la EC2 (Docker socket es local). Esta prueba replica el camino `docker exec` vía SSM.

### 2026-08-23 — Manual de pruebas R2 contra AWS

- **Fase:** 3–4 — Extractor / Diff Engine
- **Qué:** Runbook para repetir a mano: start/SSM, Docker/OSPF/ping, extract en EC2, diff en PC, inyección de drift y stop.
- **Por qué:** Poder validar el lab sin depender de una sesión de Cursor.
- **Archivos:** `07_Pruebas/Manual_Pruebas_R2_AWS.md`, `07_Pruebas/probar-r2-aws.ps1`

### 2026-08-23 — Diff: falso drift `Building configuration...`

- **Fase:** 4 — Diff Engine
- **Qué:** El script de prueba AWS guardó extracts con BOM UTF-8; esa marca hacía que `Building configuration...` no se filtrara y el diff marcara 1 cambio por nodo (falso).
- **Por qué:** La prueba R2 no debe fallar por ruido de `vtysh`.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/diff_engine/normalize.py`, `03_Codigo_Fuente/tests/diff_engine/test_compare.py`, `07_Pruebas/probar-r2-aws.ps1`

### 2026-08-23 — Stop EC2 lab (fin de sesión)

- **Fase:** 2 — Infraestructura
- **Qué:** Stop de `netenforcer-lab` (`i-074bb42f940068d89`, `m7i-flex.large`). No terminate.
- **Por qué:** Cerrar el cómputo del día y no gastar créditos.

### 2026-08-23 — Registro local R1+R2 y respaldo GitHub

- **Fase:** 1–4 — Documentación / cierre de jornada
- **Qué:** Acta fechada de infra AWS (R1) y pruebas extractor/diff/SSM/grafo (R2); push a `origin`.
- **Por qué:** Trazabilidad del capstone y copia remota.
- **Archivos:** `09_Planificacion/2026-08-23_Registro_R1_R2.md`

### 2026-08-25 — Presentación avances R2 para reunión de equipo

- **Fase:** 1 — Comunicación de equipo
- **Qué:** Slides HTML con diagramas (pipeline, topología interactiva, barras de avance, AWS) y guion markdown con mermaid para Meet.
- **Por qué:** Mostrar avances R2 con gráficos sin depender de capturas en vivo.
- **Archivos:** `08_Presentaciones/2026-08-25_Presentacion_R2_Equipo.html`, `08_Presentaciones/2026-08-25_Avances_R2_Equipo.md`

### 2026-08-25 — Lab canónico: solo AWS

- **Fase:** 2 — Infraestructura
- **Qué:** Acuerdo de equipo: topología, configs en vivo, nodos nuevos y demos solo en la EC2. Docker Desktop queda opcional. Documentado en prompt maestro, solución AWS v2 y README del lab.
- **Por qué:** Un solo lab vivo, alineado con créditos (stop fuera de uso) y con extract/diff reales.
- **Archivos:** `09_Planificacion/PROMPT_MAESTRO.md`, `05_Laboratorio/dev/README.md`, `05_Laboratorio/Solucion_Infra_AWS_v2_Creditos.md`

### 2026-08-30 — Guía dashboard full-stack, Node.js y proyecto Vite (Isidora)

- **Fase:** 5 — Alertas + UI (arranque)
- **Qué:** Isidora definió su rol de desarrolladora full-stack para el dashboard
  (conectar la maqueta React ya diseñada al `diff_engine` real vía una API
  FastAPI) y se creó una guía paso a paso con glosario. Se instaló Node.js LTS
  24.19.0 + npm 11.17.0 (vía winget) y se generó el proyecto base
  `dashboard-frontend` con Vite (plantilla React) dentro de
  `03_Codigo_Fuente/`; `npm install` y `npm run dev` verificados sin errores.
  Se instaló Tailwind CSS v4 (`tailwindcss` + `@tailwindcss/vite`) y
  `lucide-react`; se limpió el CSS de demo de Vite y se confirmó build
  (`npm run build`) generando CSS de Tailwind correctamente.
- **Por qué:** El dashboard (Fase 5) no tenía dueño de implementación ni ruta
  de arranque definida; la maqueta React existía solo como snippet suelto.
- **Archivos:**
  - `09_Planificacion/Guia_Dashboard_FullStack_Isidora.md`
  - `03_Codigo_Fuente/dashboard-frontend/` (proyecto Vite nuevo)
  - `03_Codigo_Fuente/dashboard-frontend/vite.config.js`
  - `03_Codigo_Fuente/dashboard-frontend/src/index.css`
- **Notas:** Stack asumido para el dashboard: **React (Vite) + FastAPI como
  API JSON**, pendiente de confirmar formalmente y reflejar en
  `PROMPT_MAESTRO.md` §3 (hoy documenta "FastAPI + Jinja2, sin Node
  obligatorio"). `node_modules`/`dist` ya cubiertos por `.gitignore` raíz.
  Tailwind resolvió v4 (no v3): setup vía plugin de Vite, sin
  `tailwind.config.js`/`postcss.config.js`. Se migró la maqueta React
  completa (visor de drift, sidebar, stats, diff viewer) a `src/App.jsx` con
  `mockDevices` como datos de ejemplo; `npm run build` y `npm run dev`
  verificados sin errores (CSS de Tailwind generado ~18.5 KB con las clases
  reales de la maqueta). Verificación visual en navegador pendiente por parte
  de Isidora — no se pudo confirmar el render final desde esta sesión.
  Próximo paso: backend FastAPI mínimo con los mismos datos mock (Paso 5 de
  la guía).

### 2026-08-30 — Backend FastAPI del dashboard conectado al diff_engine real (Isidora)

- **Fase:** 5 — Alertas + UI
- **Qué:** Se cerró el ciclo completo del dashboard (Pasos 5–9 de la guía).
  Se creó el venv de `03_Codigo_Fuente/` (no existía en este equipo) y se
  instalaron `requirements.txt` + el paquete `netenforcer` en modo editable.
  Se agregó `netenforcer/dashboard/service.py` (lee `hosts.yaml` + SoT +
  último extract por host, sin pasar por Nornir/SSH) y
  `netenforcer/dashboard/api.py` (FastAPI: `GET /api/devices`,
  `GET /api/devices/{id}`, CORS habilitado para `localhost:5173`). El
  frontend (`App.jsx`) se reescribió para consumir esa API con `fetch`,
  reemplazando `mockDevices`, y se agregaron estados de carga y error
  (pantalla de "API no disponible", "sin extract reciente" como tercer
  estado `no-data` además de `sync`/`drift`). Se agregaron tests
  (`tests/dashboard/test_service.py`, 5 casos) y se corrigió una dependencia
  faltante (`pydantic-settings`, usada por `config/settings.py` pero ausente
  de `requirements.txt`).
- **Por qué:** Cerrar el ciclo extractor → diff_engine → dashboard con datos
  reales, no solo con `mockDevices`, y dejar la Fase 5 con un backend
  probado en vez de solo una maqueta visual.
- **Archivos:**
  - `03_Codigo_Fuente/src/netenforcer/dashboard/service.py` (nuevo)
  - `03_Codigo_Fuente/src/netenforcer/dashboard/api.py` (nuevo)
  - `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`
  - `03_Codigo_Fuente/dashboard-frontend/index.html`
  - `03_Codigo_Fuente/tests/dashboard/test_service.py` (nuevo)
  - `03_Codigo_Fuente/requirements.txt`
  - `09_Planificacion/Guia_Dashboard_FullStack_Isidora.md`
  - `09_Planificacion/PROMPT_MAESTRO.md`
- **Notas:**
  - Probado end-to-end: backend + frontend corriendo juntos, `/api/devices`
    responde JSON con la forma esperada, CORS confirmado, 404 en equipo
    inexistente.
  - Estado real hoy: como ni el lab local ni la EC2 AWS están corriendo, los
    5 equipos con SoT (`r1`-`r4`, `sw1`) devuelven `no-data` — comportamiento
    correcto, no un bug. La lógica de `sync`/`drift` se validó con extracts
    sintéticos y con `pytest` (5/5 verdes, `service.py` al 95% de cobertura).
  - `host1`/`host2` (grupo `alpine`) quedan fuera del dashboard a propósito:
    no tienen archivo `.conf` en `04_Source_of_Truth/frr/`, así que no se
    consideran equipos monitoreados.
  - El botón "Auto-Remediar (Rollback)" sigue sin funcionalidad — Fase 6
    (Remediación) no ha arrancado.
  - **Pendiente crítico:** verificación visual en navegador real. Esta
    sesión no tiene forma de abrir un navegador; Isidora debe correr
    `uvicorn netenforcer.dashboard.api:app --reload --port 8000` y
    `npm run dev` (en `dashboard-frontend/`) y confirmar que se ve y
    funciona como se espera antes de dar la Fase 5 por iniciada de verdad.
  - `PROMPT_MAESTRO.md` §3/§4/§9 actualizados con el stack real del
    dashboard (React+Vite+FastAPI); queda pendiente ratificarlo con el
    resto del equipo (Cristian, Constanza, Giovanni).

### 2026-08-30 — Fix comando uvicorn en PowerShell (Isidora)

- **Fase:** 5 — Alertas + UI
- **Qué:** El comando sugerido `venv\Scripts\uvicorn ...` fallaba en
  PowerShell (`El módulo 'venv' no pudo cargarse`) porque PowerShell no
  ejecuta rutas relativas sin el prefijo `.\`. Se corrigió a
  `.\venv\Scripts\python.exe -m uvicorn netenforcer.dashboard.api:app
  --reload --port 8000` (más robusto que invocar el `.exe` shim
  directamente) en los dos lugares donde aparecía en la guía.
- **Por qué:** Isidora lo ejecutó siguiendo la guía tal cual y se bloqueó;
  el error es específico de PowerShell, no un problema del backend.
- **Archivos:** `09_Planificacion/Guia_Dashboard_FullStack_Isidora.md`
- **Notas:** Verificado en esta sesión que el comando corregido sí funciona
  (`Running uvicorn 0.30.1 with CPython 3.11.9 on Windows`). **Isidora
  confirmó visualmente en su navegador que el dashboard carga y muestra los
  equipos detectados** — queda cerrado el pendiente crítico de verificación
  visual del cierre del ciclo (entrada anterior del mismo día). Fase 5 del
  dashboard: base full-stack operativa de punta a punta (inventario → SoT →
  extract → diff → API → UI.

### 2026-09-01 — Buzón de mensajes para Isidora (resumen prototipo dashboard)

- **Fase:** 5 — Alertas + UI (comunicación de equipo)
- **Qué:** Carpeta `09_Planificacion/Mensajes_Equipo/` con README, mensaje
  `Isidora_R3.md` (resumen del prototipo full-stack post-sync GitHub) y reglas
  en `.cursor/rules/mensajes-equipo.mdc` + `.kiro/steering/mensajes-equipo.md`
  para que Cursor/Kiro respondan a «¿hay mensajes para mí?».
- **Por qué:** Isidora debe poder abrir su IDE y recibir contexto del estado del
  dashboard sin depender de chat con R2.
- **Archivos:**
  - `09_Planificacion/Mensajes_Equipo/README.md`
  - `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`
  - `.cursor/rules/mensajes-equipo.mdc`
  - `.kiro/steering/mensajes-equipo.md`
- **Notas:** Mensaje 1 en estado `nuevo`; Isidora puede marcarlo `leído` al verlo.

### 2026-09-01 — Lab canónico unificado: FRR + módulo AAA en netenforcer-lab

- **Fase:** 2 — Infraestructura
- **Qué:** Integración del sandbox AAA (fw1, RADIUS, syslog, host-aaa, auth) en
  `lab.clab.yml` del lab canónico sin romper el core FRR (r1–r4, sw1, host1/2).
  Archivos en `05_Laboratorio/dev/aaa/`; scripts SSM
  `gen-ssm-deploy-merged-lab.py`, `gen-ssm-upload-merged-lab.py`,
  `fix-merged-lab-ec2.sh`. Desplegado y verificado en EC2 `netenforcer-lab`.
- **Por qué:** Un solo lab vivo para extract/diff, demos R2 y atribución AAA;
  evitar mantener dos EC2 con topologías divergentes.
- **Archivos:**
  - `05_Laboratorio/dev/lab.clab.yml`
  - `05_Laboratorio/dev/aaa/**`
  - `05_Laboratorio/Scripts_Setup/deploy-lab-merged-ec2.sh`
  - `05_Laboratorio/Scripts_Setup/fix-merged-lab-ec2.sh`
  - `05_Laboratorio/Scripts_Setup/gen-ssm-*-merged-lab.py`
  - `05_Laboratorio/dev/README.md`
- **Notas:** Verificado OSPF Full r1↔r2/r3, fw1 iptables baseline, RADIUS
  Access-Accept operador1, `ne-auth-vtysh.sh r1 --check` OK. `netenforcer-sandbox`
  queda como respaldo histórico; trabajo nuevo solo en lab canónico.

### 2026-09-01 — Sandbox apagada; lab canónico listo para diff engine

- **Fase:** 3–4 — Motor core + diff
- **Qué:** EC2 `netenforcer-sandbox` detenida (ahorro créditos). Actualizado
  `07_Pruebas/probar-r2-aws.ps1` para lab unificado (12 contenedores). Añadido
  `07_Pruebas/README_DIFF_LAB_AWS.md`. Ejecutado pipeline SSM extract +
  `netenforcer diff --all`: **sin drift** en r1–r4 y sw1.
- **Por qué:** Un solo lab operativo; el diff engine corre desde el PC con
  extracts vía SSM (no `extract --all` local contra AWS).
- **Archivos:** `07_Pruebas/probar-r2-aws.ps1`, `07_Pruebas/README_DIFF_LAB_AWS.md`
- **Notas:** Comando habitual: `.\07_Pruebas\probar-r2-aws.ps1`

### 2026-09-01 — fw1 integrado al SoT y al diff engine (iptables)

- **Fase:** 4 — Diff Engine
- **Qué:** SoT canónica `04_Source_of_Truth/fw1/fw1.rules`; registro
  `config/sot_registry.py`; extractor `IptablesExtractor`; normalización
  iptables (`state`→`conntrack`, sin contadores/nat); `fw1` en `hosts.yaml`
  (grupo `firewall`). `probar-r2-aws.ps1` extrae y diff incluye fw1.
- **Por qué:** Parte 7 sandbox (fw1 en revisión automática) cerrada en lab
  canónico; un solo pipeline diff para FRR + firewall.
- **Archivos:**
  - `04_Source_of_Truth/fw1/fw1.rules`
  - `03_Codigo_Fuente/src/netenforcer/config/sot_registry.py`
  - `03_Codigo_Fuente/src/netenforcer/extractor/iptables.py`
  - `03_Codigo_Fuente/src/netenforcer/diff_engine/normalize.py`
  - `03_Codigo_Fuente/config/inventory/hosts.yaml`
  - `07_Pruebas/probar-r2-aws.ps1`
- **Notas:** Verificado `netenforcer diff --all` → r1–r4, sw1, **fw1** sin drift.

### 2026-09-01 — Guía CLI paso a paso y script `probar-cli.ps1`

- **Fase:** 4 — Diff / pruebas R2
- **Qué:** `07_Pruebas/CLI_PASO_A_PASO.md` (instalación, pipeline AWS, diff por
  host, prueba de drift, troubleshooting) y `probar-cli.ps1` (entrada única:
  pipeline completo, `-SoloDiff`, `-HostName`).
- **Por qué:** Dejar el lab listo para demo y uso diario sin recordar comandos SSM.
- **Archivos:** `07_Pruebas/CLI_PASO_A_PASO.md`, `07_Pruebas/probar-cli.ps1`,
  `03_Codigo_Fuente/README.md`, `07_Pruebas/README_DIFF_LAB_AWS.md`

### 2026-09-01 — Atribución drift + syslog portada al lab canónico

- **Fase:** 4 — Diff / pruebas R2
- **Qué:** Módulo `atribucion/correlate.py`, comando CLI `netenforcer informe`,
  script `07_Pruebas/probar-atribucion.ps1` (extract SSM + syslog EC2 lab +
  informe quién/cuándo). Sección 4.1 en `CLI_PASO_A_PASO.md`.
- **Por qué:** Recuperar el flujo del sandbox AAA (`probar-atribucion-sandbox.ps1`)
  sobre `netenforcer-lab` (`clab-netenforcer-dev-syslog`).
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/atribucion/`,
  `03_Codigo_Fuente/src/netenforcer/main.py`, `07_Pruebas/probar-atribucion.ps1`,
  `07_Pruebas/CLI_PASO_A_PASO.md`

### 2026-09-02 — App NetEnforcer en EC2: pipeline, API y atribucion

- **Fase:** 4–5 — Motor core + dashboard / integracion
- **Que:** Modulo `pipeline` (`netenforcer pipeline`), deploy EC2
  (`install-netenforcer-ec2.sh`, cron 5 min, systemd API), endpoints
  `/api/attribution`, contrato `dashboard/API.md`, `deploy-ec2-app.ps1`,
  `README_EC2_APP.md`.
- **Por que:** Correr diff engine y atribucion en la misma EC2 del lab (ADR-001-A)
  sin depender del PC; base para que Isidora consuma atribucion desde la API.
- **Archivos:** `src/netenforcer/pipeline/`, `extractor/runner.py`,
  `dashboard/attribution_service.py`, `dashboard/api.py`, `config/settings.py`,
  `05_Laboratorio/Scripts_Setup/install-netenforcer-ec2.sh`,
  `07_Pruebas/deploy-ec2-app.ps1`, `tests/dashboard/test_attribution_api.py`
- **Notas:** Deploy verificado en EC2 (sep 2026): API activa, pipeline extract+diff+atribucion OK; r1 drift + operador1 via `/api/devices/r1/attribution`.

### 2026-09-02 — SoT GitOps desde GitHub + PAT en EC2 (verificado)

- **Fase:** 4–5 — Motor core + integración transversal
- **Qué:** Script `sync-sot-github-ec2.sh` (clone shallow o `git checkout` de
  `04_Source_of_Truth/` desde `main`); integrado en `netenforcer-pipeline-ec2.sh`
  antes de extract/diff. SoT `fw1/fw1.rules` commiteada en GitHub. Deploy EC2
  completo (`deploy-ec2-app.ps1`); `GITHUB_TOKEN` (PAT read-only) configurado en
  `/opt/netenforcer/app/.env`. Commit `5654238` pusheado a `main`.
- **Por qué:** La SoT canónica vive en GitHub; la EC2 debe alinearse sin depender
  del deploy SSM manual cada vez que cambia la SoT (GitOps real).
- **Archivos:**
  - `05_Laboratorio/Scripts_Setup/sync-sot-github-ec2.sh`
  - `05_Laboratorio/Scripts_Setup/netenforcer-pipeline-ec2.sh`
  - `05_Laboratorio/Scripts_Setup/gen-ssm-install-netenforcer.py`
  - `04_Source_of_Truth/fw1/fw1.rules`, `04_Source_of_Truth/README.md`
  - `07_Pruebas/README_EC2_APP.md`
  - `09_Planificacion/Mensajes_Equipo/Isidora_R3.md` (mensaje 3)
- **Notas:** Verificado vía SSM: sync OK (r1–sw1 + fw1.rules desde GitHub);
  pipeline 6 hosts; API `r1` drift + atribución `operador1` confianza `high`.
  Pendiente R3/R1: nginx + frontend en EC2.

### 2026-09-02 — Tarea R2 promote SoT + corrección buzón Isidora (VS Code)

- **Fase:** 5–6 — GitOps (diseño) + coordinación equipo
- **Qué:** Archivo `TAREAS_R2_Cristian.md` (incorporar cambios planificados a SoT /
  `netenforcer sot promote`); regla Cursor `tareas-r2-cristian.mdc`. Corrección:
  Isidora (R3) usa **VS Code**, no Kiro/Cursor, para leer `Isidora_R3.md`.
- **Por qué:** Retomar diseño promote baseline en próxima sesión; alinear docs del
  buzón de mensajes con el IDE real de R3.
- **Archivos:**
  - `09_Planificacion/TAREAS_R2_Cristian.md`
  - `.cursor/rules/tareas-r2-cristian.mdc`
  - `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`, `README.md`
  - `.cursor/rules/mensajes-equipo.mdc`
  - `09_Planificacion/PROMPT_MAESTRO.md`

### 2026-09-07 — Regla Cursor: checklist al cerrar sesión (R1)

- **Fase:** 2 — Infraestructura / gobernanza
- **Qué:** Regla always-apply para recordar a Constanza (R1), al terminar por hoy
  o al cerrar una actualización: respaldo local, push a GitHub y apagar EC2 del lab.
- **Por qué:** Evitar gastar créditos AWS y perder trabajo sin respaldo entre sesiones.
- **Archivos:**
  - `.cursor/rules/cierre-sesion-respaldo-aws.mdc`
- **Notas:** No apagar ni hacer push automáticamente; solo recordar. Hoy ambas EC2
  están `stopped`.

### 2026-09-07 — Acta reunión trabajo 2 en el repo

- **Fase:** 1 — Documentación / gobernanza
- **Qué:** Se versionó el acta `ACTA REUNION TRABAJO 2.odt` en
  `01_Documentacion/Actas_Reuniones/` (copia desde SharePoint/OneDrive del grupo).
- **Por qué:** Dejar las actas del equipo en el repositorio canónico de GitHub.
- **Archivos:**
  - `01_Documentacion/Actas_Reuniones/ACTA_REUNION_TRABAJO_2.odt`
- **Notas:** Subido por Constanza (R1).

### 2026-09-21 — Sandbox R1: CLI web, topología UI y arranque local unificado

- **Fase:** 2 / 5 — Infraestructura + UI (pruebas Constanza en sandbox)
- **Qué:** CLI web en `netenforcer-sandbox` (ttyd + nginx remoto :7680 → local
  :17680 por conflicto Windows en :7680). Botón **Ver topología** y
  `topologia.html` con iconos + **Abrir CLI web**. Scripts PowerShell para
  levantar/apagar la sandbox en conjunto (EC2 + túneles API :8000 y CLI :17680 +
  dashboard Vite :5173). Sandbox apagada al cierre.
- **Por qué:** Simplificar acceso a routers sin SSH manual; repetir el flujo de
  prueba con un solo comando local la próxima sesión.
- **Archivos:**
  - `05_Laboratorio/Scripts_Setup/levantar-sandbox-completo.ps1`
  - `05_Laboratorio/Scripts_Setup/apagar-sandbox.ps1`
  - `05_Laboratorio/Scripts_Setup/abrir-api-sandbox.ps1`
  - `05_Laboratorio/Scripts_Setup/abrir-cli-web-sandbox.ps1`
  - `05_Laboratorio/Scripts_Setup/ssm-sesion-sandbox-cliweb.json`
  - `03_Codigo_Fuente/dashboard-frontend/public/topologia.html`
  - `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`
- **Notas:** FRR r1–r4 en sandbox siguen sin SoT cargada (solo hostname); aplicar
  en sesión futura si se necesita OSPF. Sin push a GitHub (pedido Constanza).

### 2026-09-22 — Prompt informe AFP Uno / Meraki + autoevaluación Fase 1

- **Fase:** 1 — Documentación / redefinición de alcance
- **Qué:** Prompt autocontenido para generar en Claude un informe ilustrado
  (lab híbrido FRR + Meraki Dashboard API, topologías AFP Uno). Se versionó
  también la autoevaluación APT122 Fase 1 completada en Marco Teórico.
- **Por qué:** Contexto empresa pasa a AFP Uno (borde Meraki); documentar estrategia
  de fidelidad del lab sin subir IPs reales de producción.
- **Archivos:**
  - `09_Planificacion/PROMPT_Informe_AFP_Uno_Meraki_Claude.md`
  - `01_Documentacion/Marco_Teorico/1.3_APT122_Autoevaluacion_Fase1_COMPLETADA.docx`

### 2026-09-23 — CLI web de sandbox llevada a netenforcer-lab

- **Fase:** 2 / 5 — Infraestructura + UI
- **Qué:** Se instaló en `netenforcer-lab` (`i-074bb42f940068d89`) la CLI web
  ya probada en sandbox: ttyd 1.7.7 + nginx en `127.0.0.1:7680`, systemd
  `netenforcer-cli-web`, nodos r1–r4, sw1, fw1, hosts, radius y syslog.
  Verificado en el host: nginx y `/r1/` responden 200; API `:8000` sigue 200;
  los 11 contenedores `clab-netenforcer-dev-*` siguieron en marcha y el
  running-config FRR de r1 (IPs + OSPF) no se tocó. Script e túnel local
  en el repo (`install-cli-web-ec2.sh`, `abrir-cli-web-lab.ps1`, puerto
  local 17680).
- **Por qué:** Dejar en el lab canónico lo que Constanza validó en sandbox,
  sin copiar las configs vacías de FRR de la sandbox.
- **Archivos:**
  - `05_Laboratorio/Scripts_Setup/install-cli-web-ec2.sh`
  - `05_Laboratorio/Scripts_Setup/abrir-cli-web-lab.ps1`
  - `05_Laboratorio/Scripts_Setup/ssm-sesion-lab-cliweb.json`
  - `09_Planificacion/PROMPT_MAESTRO.md`
- **Notas:** Al encender el lab, r1 solo tenía eth0 (management); eth1+ de
  Containerlab no volvieron. No se ejecutó `deploy-lab-merged-ec2.sh`
  (`--reconfigure`) para no recrear contenedores en esta pasada. El `.env`
  de CORS no estaba en la ruta esperada; no se modificó. Se quitó el sitio
  default de nginx: queda solo `127.0.0.1:7680` (CLI) y `127.0.0.1:8000`
  (API). Documento Word de cambios nuevos: no llegó al chat. Sandbox
  permanece apagada. Lab quedó encendido.

### 2026-09-24 — Exploración API Meraki: consultas reales + creación de VLAN de prueba (Isidora)

- **Fase:** 3 — Motor Core (extractor Meraki)
- **Qué:** Script `07_Pruebas/Consultas_Meraki/meraki_lab_test.py` (SDK oficial
  `meraki`, solo lectura) que documenta 8 consultas reales contra la
  organización trial DuocUC (organizations, networks, devices, firewall
  rules, uplinks, IP pública real; switch ports/wireless omitidos porque la
  red trial no tiene esos equipos). Detectó que la red trae un par HA de
  MX100 y que el nombre de cada equipo no coincide con su rol HA real
  reportado por la API. Además, script `meraki_crear_vlan.py` que habilitó
  VLANs en la red y creó la VLAN `Prueba_isi` (id 10, `192.168.10.0/24`,
  gateway `192.168.10.1`), verificada en el dashboard de Meraki.
- **Por qué:** Documentar y validar cómo responde la API de Meraki, como
  evidencia y material de metodología, antes de construir el extractor real
  para la parte Meraki de la topología híbrida (MX/MS130/APs).
- **Archivos:** `07_Pruebas/Consultas_Meraki/` (scripts, evidencias
  `01_organizations/` a `06_uplink_public_ip/` y `09_crear_vlan_prueba_isi/`,
  `README.md`), `03_Codigo_Fuente/requirements.txt` (dependencia `meraki`),
  `.env.example` (placeholder `MERAKI_API_KEY`)
- **Notas:** Todas las consultas de exploración son `GET` (solo lectura); la
  creación de la VLAN es el único cambio real y se ejecutó con confirmación
  explícita de Isidora antes de correrla. La API key vive solo en un `.env`
  local (ignorado por git) y nunca se commitea ni aparece en la evidencia
  guardada.

### 2026-09-24 — Auditoría Meraki por API en netenforcer-lab

- **Fase:** 3–4 — Extractor / diff
- **Qué:** Comando `netenforcer meraki` que consulta la Dashboard API
  (equipos, VLANs, firewall L3, VPN sitio a sitio y change log) y compara
  contra el snapshot anterior en `extracted_configs/meraki/`. Código copiado
  a `netenforcer-lab`. No se usó VPN, IP elástica ni vMX.
- **Por qué:** Detectar cambios en los MX sin estar en la LAN. La IP pública
  del router Movistar es dinámica y no sirve para un customer gateway.
- **Archivos:**
  - `03_Codigo_Fuente/src/netenforcer/extractor/meraki.py`
  - `03_Codigo_Fuente/src/netenforcer/main.py`
  - `03_Codigo_Fuente/src/netenforcer/config/settings.py`
  - `03_Codigo_Fuente/tests/test_meraki.py`
  - `05_Laboratorio/Scripts_Setup/subir-meraki-key-lab.ps1`
  - `.env.example`, `03_Codigo_Fuente/.env.ec2.example`
  - `09_Planificacion/PROMPT_MAESTRO.md`
- **Notas:** En la EC2 aún no está `MERAKI_API_KEY`. Tests locales: 5 passed.
  La key se sube con el script, no por Git. Probado el mismo día: VLAN 1
  `Default` → `Default_Prueba` se detectó. El change log de la org responde
  404 con esta key. El volcado de texto queda en `extracted_configs/meraki/latest.txt`.

### 2026-09-24 — Meraki en el dashboard, comparado contra la SoT

- **Fase:** 4–5 — Diff + dashboard
- **Qué:** La config aprobada de los MX queda en
  `04_Source_of_Truth/meraki/netenforcer_duoc.txt` (VLAN 1 `Default`).
  `netenforcer meraki` y el pipeline comparan el extract contra ese archivo.
  El dashboard lista el equipo `meraki` con el mismo visor de líneas
  (verde lo agregado, rojo lo quitado).
- **Por qué:** Ver en la pantalla el cambio concreto, igual que en los routers
  del lab, y no solo un aviso genérico en la consola.
- **Archivos:**
  - `04_Source_of_Truth/meraki/netenforcer_duoc.txt`
  - `04_Source_of_Truth/README.md`
  - `03_Codigo_Fuente/src/netenforcer/config/sot_registry.py`
  - `03_Codigo_Fuente/src/netenforcer/extractor/meraki.py`
  - `03_Codigo_Fuente/src/netenforcer/dashboard/service.py`
  - `03_Codigo_Fuente/src/netenforcer/pipeline/run.py`
  - `03_Codigo_Fuente/src/netenforcer/diff_engine/normalize.py`
  - `03_Codigo_Fuente/src/netenforcer/diff_engine/classify.py`
  - `03_Codigo_Fuente/src/netenforcer/atribucion/correlate.py`
  - `03_Codigo_Fuente/tests/test_meraki.py`
  - `03_Codigo_Fuente/tests/dashboard/test_service.py`
  - `05_Laboratorio/Scripts_Setup/sync-sot-github-ec2.sh`
  - `05_Laboratorio/Scripts_Setup/abrir-api-lab.ps1`
  - `05_Laboratorio/Scripts_Setup/ssm-sesion-lab-api.json`
- **Notas:** Copiado a `netenforcer-lab` y la API quedó activa. El extract
  real de la VLAN 1 es `Default_LABPrueba` frente a la SoT `Default`, y
  `/api/devices/meraki` responde drift con esas dos líneas. El lab no tiene
  `.git`: el sync de SoT desde GitHub usa `rsync --delete` y había borrado
  `meraki/`. El script ahora no borra esa carpeta si GitHub aún no la trae.
  Tests locales de Meraki y del servicio del dashboard: passed.

### 2026-09-24 — Túnel IPsec del MX hacia Containerlab

- **Fase:** 2 — Infraestructura (R1)
- **Qué:** IP elástica asociada a `netenforcer-lab`, UDP 500 y 4500 en el
  grupo de seguridad, strongSwan en la EC2 escuchando IKEv2, y la red
  Meraki en modo hub con las VLAN 192.168.128.0/24 y 192.168.10.0/24
  marcadas para VPN. El tráfico del túnel sale hacia `172.20.20.0/24`.
- **Por qué:** Los nodos de Containerlab no están en la VPC. El MX, detrás
  de NAT con IP dinámica, necesita un destino fijo en la EC2.
- **Archivos:**
  - `05_Laboratorio/Scripts_Setup/instalar-vpn-meraki-ec2.sh`
  - `04_Source_of_Truth/meraki/netenforcer_duoc.txt`
  - `09_Planificacion/PROMPT_MAESTRO.md`
- **Notas:** La API key puede cambiar el modo VPN de la red, pero el alta
  del peer no-Meraki responde HTTP 404. El túnel queda a la espera de ese
  peer en el dashboard de Meraki. La PSK vive solo en la EC2. Con la
  instancia apagada, la IP elástica sigue teniendo costo.

### 2026-09-24 — Diagrama AWS + Docker

- **Fase:** 2 — Infraestructura (R1)
- **Qué:** Dibujo de la red que existe: VPC `10.10.0.0/16`, subred
  `10.10.1.0/24`, EC2 `m7i-flex.large` y, dentro, Containerlab en
  `172.20.20.0/24` con los iconos del dashboard. El IPsec hacia el MX
  queda marcado como no establecido.
- **Por qué:** Mostrar la topología del lab al estilo del esquema AWS
  de la empresa, sin inventar cuentas ni un transit gateway.
- **Archivos:**
  - `02_Arquitectura_Diseno/Diagramas_Arquitectura/topologia-aws-docker.html`
- **Notas:** Abrir el HTML en el navegador. Las IP de gestión salen de
  `lab.clab.yml` y las de datos, de la SoT FRR.

### 2026-09-25 — Nueva IP elástica para el túnel

- **Fase:** 2 — Infraestructura (R1)
- **Qué:** Se encendió `netenforcer-lab`, se asignó una IP elástica nueva
  y strongSwan quedó escuchando en UDP 500 y 4500 con esa identidad.
  Containerlab volvió a subir con la instancia. La IP anterior se había
  liberado, así que el peer de Meraki hay que actualizarlo a mano.
- **Por qué:** Sin una IP fija el MX no tiene a dónde mandar el IKE.
- **Archivos:**
  - `02_Arquitectura_Diseno/Diagramas_Arquitectura/topologia-aws-docker.html`
- **Notas:** La PSK no se rotó. El túnel sigue abajo hasta que el peer
  apunte a la IP nueva y el router de la sala TI deje salir UDP 500/4500.
  La sandbox sigue apagada.

### 2026-09-25 — Túnel IPsec establecido

- **Fase:** 2 — Infraestructura (R1)
- **Qué:** El lab pasó a iniciar IKE hacia la IP pública del MX. La
  asociación quedó establecida, con NAT en ambos lados, y el tráfico
  `172.20.20.0/24` hacia las dos VLAN del MX.
- **Por qué:** Con el lab en espera no llegaba ningún paquete. El DMZ
  del router de hogar sí entrega el IKE cuando lo inicia la EC2.
- **Archivos:**
  - `02_Arquitectura_Diseno/Diagramas_Arquitectura/topologia-aws-docker.html`
- **Notas:** La identidad del MX es su IP de WAN privada. La PSK no se
  tocó. La IP pública de la línea puede cambiar; si cambia, hay que
  volver a apuntar el extremo remoto en la EC2.

### 2026-09-25 — Puerto LAN del MX para un PC

- **Fase:** 2 — Infraestructura (R1)
- **Qué:** El DHCP de las VLAN 1 y 10 ya estaba en «Run a DHCP server».
  Los puertos LAN 3 a 11 eran trunk y descartaban tráfico sin etiqueta,
  así que un PC no recibía IP. El puerto 3 quedó en acceso, VLAN 1.
- **Por qué:** Poder conectar un PC a la LAN del MX y probar el túnel.
- **Archivos:** ninguno en el repo; el cambio está en el dashboard Meraki.
- **Notas:** El resto de los puertos LAN sigue en trunk.

### 2026-09-25 — Ping de la LAN del MX a Containerlab

- **Fase:** 2 — Infraestructura (R1)
- **Qué:** Un PC en la VLAN 1 del MX, con IP entregada por DHCP, hizo
  ping a r1 (`172.20.20.21`) y recibió respuesta.
- **Por qué:** Comprobar que el túnel IPsec transporta tráfico, no solo
  que la asociación está establecida.
- **Archivos:** ninguno.
- **Notas:** El primer intento perdió un paquete. Los siguientes
  respondieron cerca de 120 ms.

### 2026-09-25 — Regla de firewall del MX en el dashboard

- **Fase:** 5 — Alertas + UI
- **Qué:** En el MX se creó la regla outbound `PRUEBANET_ENFORCER`
  (TCP `192.168.128.0/24` hacia puerto 8443). El dashboard del lab la
  muestra en verde, como línea agregada fuera de la SoT.
- **Por qué:** Demostrar el mismo visor de drift del equipo con un
  cambio real del firewall, no con un dibujo en el frontend.
- **Archivos:** ninguno en el repo. El extract vive en el lab.
- **Notas:** También sigue el drift del nombre de la VLAN 1
  (`Default` frente a `Default_LABPrueba`).

### 2026-09-25 — Subred de la EC2 dentro del túnel

- **Fase:** 2 — Infraestructura (R1)
- **Qué:** El peer VPN-PRUEBA y strongSwan anuncian `172.20.20.0/24` y
  `10.10.1.0/24` hacia las VLAN del MX. El túnel quedó establecido con
  esos selectores. El router de la sala TI no se modificó.
- **Por qué:** La subred de la EC2 no estaba en el túnel; solo la red
  Docker.
- **Archivos:** ninguno en el repo. El cambio está en Meraki y en la EC2.
- **Notas:** En el formulario de Meraki las subredes van en una sola
  línea, separadas por coma.

### 2026-09-25 — Estado para el equipo

- **Fase:** 5 — Alertas + UI
- **Qué:** El plan maestro queda con el túnel establecido, la extracción
  Meraki solo por API y el dashboard todavía local. Mensajes `nuevo` para
  Isidora, Cristian y Giovanni con lo que le toca a cada rol.
- **Por qué:** El resto del equipo no ve la página ni debe promover el
  drift de la demo a la SoT.
- **Archivos:**
  - `09_Planificacion/PROMPT_MAESTRO.md`
  - `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`
  - `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`
  - `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`
  - `09_Planificacion/Mensajes_Equipo/README.md`
  - `.cursor/rules/mensajes-equipo.mdc`

### 2026-09-25 — Dashboard en Tailscale, sin túnel SSM

- **Fase:** 5 — Alertas + UI
- **Qué:** nginx en `netenforcer-lab` sirve el build del dashboard solo en
  la IP de Tailscale y reenvía `/api` a la API en `127.0.0.1:8000`.
  Desde el PC del equipo la página y `/api/devices` responden. El equipo
  `meraki` sigue en drift.
- **Por qué:** El túnel SSM se caía por inactividad y cada persona tenía
  que abrirlo en PowerShell.
- **Archivos:**
  - `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`
  - `03_Codigo_Fuente/dashboard-frontend/vite.config.js`
  - `05_Laboratorio/Scripts_Setup/publicar-dashboard-ec2.sh`
  - `09_Planificacion/PROMPT_MAESTRO.md`
  - `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`
  - `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`
  - `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`
- **Notas:** No se abrió el puerto 80 a internet. La EC2 tiene que estar
  encendida. El PC que publicó el dashboard puede estar apagado: la página
  no depende de él. Quien no esté en esa Tailnet no llega.

### 2026-09-25 — Dashboard visible fuera de Tailscale

- **Fase:** 5 — Alertas + UI
- **Qué:** nginx escucha en el puerto 80 de todas las interfaces del lab y
  el grupo de seguridad permite TCP 80. El enlace público responde la página
  y `/api/devices`.
- **Por qué:** El equipo tiene que ver el drift desde otros lugares, no solo
  desde la Tailnet de Constanza.
- **Archivos:**
  - `05_Laboratorio/Scripts_Setup/publicar-dashboard-ec2.sh`
  - `09_Planificacion/PROMPT_MAESTRO.md`
  - `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`
  - `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`
  - `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`
- **Notas:** No hay login. Quien tenga el enlace ve el lab. La EC2 tiene que
  estar encendida. En el celular hay que usar `http`, no `https`.

### 2026-09-25 — Docs Diff Engine: consumidores, Meraki y dashboard

- **Fase:** 4 — Diff Engine (documentación)
- **Qué:** Actualización de `diff_engine/README.md`: kinds `frr`/`iptables`/
  `meraki`, flujo normalize→LCS→classify, quién lo consume (CLI, pipeline,
  atribución, dashboard vía `service.py`), mapeo opcodes→UI.
- **Por qué:** Dejar claro que el dashboard público se alimenta del Diff Engine
  (no de datos hardcodeados) y que Meraki ya entra por el mismo motor.
- **Archivos:**
  - `03_Codigo_Fuente/src/netenforcer/diff_engine/README.md`
  - `03_Codigo_Fuente/src/netenforcer/diff_engine/normalize.py` (docstring kind)

### 2026-09-25 — Botón Actualizar en el dashboard

- **Fase:** 5 — Alertas + UI
- **Qué:** El visor tiene un botón Actualizar que vuelve a pedir el
  inventario y el equipo abierto, sin recargar el navegador.
- **Por qué:** La página solo leía la API al abrirse. Un cambio nuevo no
  se veía hasta cerrar y volver a entrar.
- **Archivos:**
  - `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`
- **Notas:** El botón muestra el último extracto guardado en el lab. No
  baja el MX en ese instante. El cron sigue corriendo cada unos 5 minutos.

### 2026-09-25 — El motor compara VLAN, IP y VPN sitio a sitio

- **Fase:** 4 — Diff Engine
- **Qué:** `netenforcer meraki` ahora vuelca DHCP y DNS de cada VLAN, IP fija
  o reservada, subredes que entran a la VPN, peers no-Meraki (IP pública y
  subredes privadas) y rutas estáticas. La PSK no se guarda. Si el change
  log responde 429, igual se escribe el extracto. En el lab apareció la
  VLAN 30.
- **Por qué:** El visor solo veía nombre, subred, IP del MX, firewall y el
  modo VPN. Un peer o una VLAN nueva no siempre se dibujaban.
- **Archivos:**
  - `03_Codigo_Fuente/src/netenforcer/extractor/meraki.py`
  - `03_Codigo_Fuente/src/netenforcer/diff_engine/classify.py`
  - `03_Codigo_Fuente/tests/test_meraki.py`
- **Notas:** La IP pública del uplink del MX no se compara: la línea de la
  sala TI cambia y marcaría drift permanente.

### 2026-09-25 — Lab apagado, IP elástica conservada

- **Fase:** 2 — Infraestructura (R1)
- **Qué:** Se apagó `netenforcer-lab`. La sandbox ya estaba apagada. La IP
  elástica sigue asociada.
- **Por qué:** Cerrar la sesión sin gastar cómputo y sin perder el destino
  del peer VPN.
- **Archivos:** ninguno.
- **Notas:** Al encender de nuevo, el dashboard vuelve en el mismo enlace.
  No liberar la IP elástica.

### 2026-09-25 — CLI `netenforcer sot promote` (cambio planificado → SoT)

- **Fase:** 5–6 — GitOps / R2
- **Qué:** Módulo `netenforcer.sot.promote`: copia el último extract normalizado
  a `04_Source_of_Truth/`; CLI `netenforcer sot promote <host> --ticket …`
  (`--dry-run`, `--force`). Meraki bloqueado por defecto salvo `--force`.
  Tests `tests/sot/test_promote.py` (5 OK). Docs en `04_Source_of_Truth/README.md`.
- **Por qué:** Cerrar el ciclo GitOps: drift planificado deja de ser error al
  actualizar la SoT (complemento del rollback).
- **Archivos:**
  - `03_Codigo_Fuente/src/netenforcer/sot/`
  - `03_Codigo_Fuente/src/netenforcer/main.py`
  - `03_Codigo_Fuente/tests/sot/test_promote.py`
  - `04_Source_of_Truth/README.md`
  - `09_Planificacion/TAREAS_R2_Cristian.md`
- **Notas:** Demo e2e r1 pendiente.

### 2026-09-25 — Baseline Meraki en SoT (modo auditoría)

- **Fase:** 4–5 — Diff / SoT Meraki
- **Qué:** Se actualizó `04_Source_of_Truth/meraki/netenforcer_duoc.txt` con el
  extract vivo del MX Duoc (VLANs 1/10/30, firewall PRUEBANET_ENFORCER,
  peer VPN-PRUEBA). Pasa a **baseline de auditoría**: lo aprobado en Git;
  desvíos futuros = drift.
- **Por qué:** R2 necesita contrastar Meraki contra SoT como el resto de la red.
- **Archivos:**
  - `04_Source_of_Truth/meraki/netenforcer_duoc.txt`
  - `04_Source_of_Truth/README.md`
- **Notas:** Lab Duoc, no producción AFP Uno. Incluye IP elástica del lab en
  peer VPN (dato de laboratorio).

### 2026-09-25 — Meraki: normalizar comentarios SoT (falso drift auditoría)

- **Fase:** 4 — Diff Engine / extractor Meraki
- **Qué:** `_normalize_meraki` ignora líneas `#`. `text_diff` del extractor
  Meraki usa esa normalización al contrastar SoT vs extract (antes era
  `splitlines` crudo → encabezado de auditoría = falso CAMBIO).
- **Por qué:** Cerrar baseline modo auditoría sin drift por metadatos en Git.
- **Archivos:**
  - `03_Codigo_Fuente/src/netenforcer/diff_engine/normalize.py`
  - `03_Codigo_Fuente/src/netenforcer/extractor/meraki.py`
  - `03_Codigo_Fuente/tests/test_meraki.py`
- **Notas:** Verificar en EC2: `netenforcer meraki` → sync / sin cambios.

### 2026-09-25 — Redeploy lab + OSPF Full + LAN hosts en área 0

- **Fase:** 2 — Infraestructura / lab canónico
- **Qué:** Tras reboot, eth1+ caídos → `containerlab destroy/deploy` +
  `fix-merged-lab-ec2.sh`. OSPF Full en r1–r4 y sw1. Se anunciaron
  `10.1.13.0/24` (r1) y `10.1.23.0/24` (r2) en área 0; hosts con GW vía FRR.
  host1↔host2 0% loss.
- **Por qué:** Plano de datos sin vecinos OSPF ni rutas; LANs de host no
  estaban en SoT OSPF.
- **Archivos:**
  - `04_Source_of_Truth/frr/r1.conf`, `r2.conf`
  - `05_Laboratorio/dev/frr/r1.conf`, `r2.conf`
- **Notas:** Cambios SoT locales pendientes de commit/push. Lab sigue
  `running`.

### 2026-09-25 — fw1 alineado a SoT (regla eth3→eth1)

- **Fase:** 4 — Diff / remediación lab
- **Qué:** Se reaplicó `fw1-baseline-rules.sh` (regla AAA
  `eth3→eth1 RELATED,ESTABLISHED`). Pipeline: todos sync incl. fw1.
  Smoke: host1↔host2, fw1↔r1, Meraki VPN VLANs OK.
- **Por qué:** Drift tras redeploy; el `lab.clab.yml` no incluía esa regla.
- **Archivos:** ninguno en Git (solo estado vivo EC2).
- **Notas:** La regla no afecta el camino Meraki↔mgmt ni OSPF.

### 2026-09-25 — Promote SoT desde extracts vivos (CHG-LAB-20260925)

- **Fase:** 5–6 — GitOps / SoT
- **Qué:** Promote de r1–r4, sw1, fw1 y meraki (`--force`) desde extracts
  del lab canónico. Espejo FRR en `05_Laboratorio/dev/frr/`.
- **Por qué:** Congelar el estado real actual (OSPF con LAN hosts, fw1 AAA,
  Meraki VLANs 1/10/30) como baseline en Git.
- **Archivos:**
  - `04_Source_of_Truth/frr/*`, `fw1/fw1.rules`, `meraki/netenforcer_duoc.txt`
  - `05_Laboratorio/dev/frr/*`
- **Notas:** Ticket `CHG-LAB-20260925`. VLAN 30 sigue en SoT Meraki; el túnel
  lab aún no la incluye (fail ping `.30.1` esperado).

### 2026-09-25 — Topología interactiva en vivo (`/topologia.html`)

- **Fase:** 5 — Dashboard / UI
- **Qué:** `GET /api/topology` (nodos docker, drift SoT, OSPF Full, VPN
  Meraki, ping host1→host2). `topologia.html` con auto-refresh 8s, badges
  sync/drift, enlaces animados y nodo Meraki.
- **Por qué:** Demostrar estado y funcionalidad de la red en tiempo real.
- **Archivos:**
  - `03_Codigo_Fuente/src/netenforcer/dashboard/topology_service.py`
  - `03_Codigo_Fuente/src/netenforcer/dashboard/api.py`
  - `03_Codigo_Fuente/dashboard-frontend/public/topologia.html`
  - `03_Codigo_Fuente/tests/dashboard/test_topology.py`
- **Notas:** Desplegado en EC2 lab (`healthy=true` verificado).

### 2026-09-25 — Topología UI: contraste, layout y restore dashboard

- **Fase:** 5 — Dashboard
- **Qué:** Chips de leyenda con alto contraste; más aire sw1↔r1; restore del
  `dist` completo tras 403 (faltaba `index.html`).
- **Por qué:** Legibilidad y evitar solape de iconos; recuperar `/` en nginx.
- **Archivos:**
  - `03_Codigo_Fuente/dashboard-frontend/public/topologia.html`
  - `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`
- **Notas:** Abrir `topologia.html?v=4`.

### 2026-09-26 — Topología NOC: símbolos de red y estado OSPF por enlace

- **Fase:** 5 — Dashboard / UI (+ API)
- **Qué:** `topologia.html` rehecha como vista tipo NOC: SVG único con
  símbolos de red estilo Cisco (router, switch L3, firewall, servidor, host,
  gateway VPN, appliance Meraki), capas jerárquicas (AAA, core área 0,
  LAN A/B, sitio Meraki dentro de la EC2), interfaces `ethX` y subred en cada
  enlace, anillo de estado SoT por nodo (drift pulsa), panel lateral con salud,
  eventos entre refrescos y leyenda, detalle por nodo (vecinos OSPF, enlaces,
  comandos SSM), zoom/pan y capas conmutables (interfaces, subredes, mgmt OOB,
  tráfico). El túnel IPsec termina en `ec2-gw` (strongSwan en el host),
  no en r1. API: `/api/topology` agrega `aIf`/`bIf`/`subnet` y `state`
  (up/degraded/down/unknown) por enlace según vecino OSPF Full en esa
  interfaz; `ospf.neighbors` por router FRR; `summary.ospfAdjUp/Total`;
  caché de 4 s. Enlace del dashboard pasa a `topologia.html?v=5`.
- **Por qué:** Antes el estado de un enlace era solo "ambos contenedores
  arriba" y las líneas OSPF quedaban tapadas por la zona del core; la vista
  debía mostrar la red como un diagrama de red estándar.
- **Archivos:**
  - `03_Codigo_Fuente/dashboard-frontend/public/topologia.html`
  - `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`
  - `03_Codigo_Fuente/src/netenforcer/dashboard/topology_service.py`
  - `03_Codigo_Fuente/src/netenforcer/dashboard/api.py`
  - `03_Codigo_Fuente/src/netenforcer/dashboard/API.md`
  - `03_Codigo_Fuente/tests/dashboard/test_topology.py`
- **Notas:** Tests dashboard 14 OK. Validado con datos simulados (no contra
  el lab). Falta: build del frontend + `deploy-ec2-app.ps1` y reiniciar
  `netenforcer-api`; verificar el parser con salida real de `vtysh`. Los
  iconos de `public/topology-icons/` ya no se usan.

### 2026-09-26 — Dashboard: Ver topología en la misma pestaña

- **Fase:** 5 — Dashboard / UI
- **Qué:** El botón «Ver topología» deja de usar `window.open(..., '_blank')`
  y navega con `window.location.href` a `/topologia.html?v=5`, igual que
  el enlace Dashboard de la vista de topología.
- **Por qué:** Evitar acumular pestañas al ir y volver entre auditoría y mapa.
- **Archivos:**
  - `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`
- **Notas:** Rebuild Vite + publicar dist en `/var/www/netenforcer-dashboard`.

### 2026-09-26 — Dashboard: auto-refresh del inventario (sin clic)

- **Fase:** 5 — Dashboard / UI
- **Qué:** El visor de auditoría reconsulta `/api/devices` y el detalle del
  equipo cada 30 s (`AUTO_REFRESH_MS`), con `cache: 'no-store'`. Indicador
  «auto 30s» junto al botón Actualizar (el manual sigue disponible).
- **Por qué:** El cron del lab ya escribía extracts a tiempo (r3 sync a las
  03:15 UTC tras levantar eth1), pero el React solo pedía datos al montar o
  al clic; parecía que el backend no se actualizaba.
- **Archivos:**
  - `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`
- **Notas:** Topología ya tenía poll de 8 s; el dashboard queda alineado en
  idea (intervalo más largo porque el ciclo de auditoría es 5 min).

### 2026-09-26 — Topología: enlace down si la iface está shutdown

- **Fase:** 5 — Dashboard / UI (+ API)
- **Qué:** `/api/topology` consulta `ip -br link` por contenedor y marca el
  enlace `down` si `aIf`/`bIf` no está UP (p. ej. `r1:eth4` hacia fw1). Antes
  los enlaces AAA solo miraban si ambos contenedores corrían, así un
  `shutdown` no se veía en el mapa.
- **Por qué:** Tras apagar eth4 de r1 el panel mostraba el enlace fw1↔r1 en Up
  (verde) pese al drift SoT por `shutdown`.
- **Archivos:**
  - `03_Codigo_Fuente/src/netenforcer/dashboard/topology_service.py`
  - `03_Codigo_Fuente/tests/dashboard/test_topology.py`
- **Notas:** 7 tests topology OK. Reiniciar `netenforcer-api` en lab.

### 2026-09-26 — Topología: ifaces BusyBox + verificación de todos los enlaces

- **Fase:** 5 — Dashboard / UI (+ API)
- **Qué:** Fallback `ip -o link` / `ip link` cuando `ip -br` no existe
  (BusyBox en host1/host2/fw1). Parser usa `state UP|DOWN` y trata
  `NO-CARRIER` como down. Verificado en lab: matriz 13 enlaces OK; probe
  shutdown OSPF (r2 eth1) y access (host1 eth1) → API `down` y restore.
- **Por qué:** Al comprobar todos los enlaces, hosts/fw devolvían None con
  solo `ip -br`; el peer a veces bastaba, pero el extremo BusyBox no se leía.
- **Archivos:**
  - `03_Codigo_Fuente/src/netenforcer/dashboard/topology_service.py`
  - `03_Codigo_Fuente/tests/dashboard/test_topology.py`
- **Notas:** radius/syslog sin binario `ip` (se cubre por el extremo fw1).
  VPN Meraki sigue por strongSwan, no por ifaces.

### 2026-10-02 — SoT promovida (CHG-LAB-20261002) + WAN Meraki

- **Fase:** 3–5 — SoT / lab / VPN
- **Qué:** Promote de extracts vivos a `04_Source_of_Truth/` con ticket
  `CHG-LAB-20261002` (r1–r4, sw1, fw1, meraki `--force`). Meraki incorpora
  VLAN 40 `GIO_PRUEBA` (192.168.40.0/24) y `use-vpn yes` en el hub. Comentario
  SoT `# mx-wan public-ip 186.106.89.245` (peer IPsec `right` en ec2-gw).
  Actualizado resumen de uplink en `07_Pruebas/Consultas_Meraki/`.
- **Por qué:** Tras redeploy del lab y cambio de IP pública del MX, dejar la
  baseline Git alineada al estado aprobado del lab.
- **Archivos:**
  - `04_Source_of_Truth/frr/*.conf`, `fw1/fw1.rules`, `meraki/netenforcer_duoc.txt`
  - `07_Pruebas/Consultas_Meraki/06_uplink_public_ip/resumen.txt`
- **Notas:** En EC2 el paquete instalado aún no expone `netenforcer sot`;
  promote hecho en local desde extracts bajados del lab.

### 2026-10-02 — Sync automático de la IP pública del MX

- **Fase:** 2 — Infraestructura (R1)
- **Qué:** Timer `netenforcer-peer-ip` cada 2 minutos: consulta
  `/organizations/.../appliance/uplink/statuses`, toma la `publicIp` activa
  del MX (prioriza HA primary) y, si cambió, actualiza `right=` en
  `/etc/ipsec.conf` y reinicia el conn `meraki-mx`. CLI
  `netenforcer meraki-remote-ip`. El peer de Meraki sigue apuntando a la
  IP elástica de la EC2 (fija).
- **Por qué:** La línea Movistar cambia de IP y el túnel se caía hasta
  tocar strongSwan a mano.
- **Archivos:**
  - `03_Codigo_Fuente/src/netenforcer/extractor/meraki.py`
  - `03_Codigo_Fuente/src/netenforcer/main.py`
  - `03_Codigo_Fuente/tests/test_meraki.py`
  - `05_Laboratorio/Scripts_Setup/actualizar-ip-peer-meraki-ec2.sh`
  - `05_Laboratorio/Scripts_Setup/instalar-sync-ip-peer-meraki-ec2.sh`
  - `09_Planificacion/PROMPT_MAESTRO.md`
- **Notas:** Probado en `netenforcer-lab`: timer `active`, túnel
  ESTABLISHED hacia la IP actual del uplink. No hace falta tocar el
  router de hogar.

### 2026-10-07 — Dashboard con diseño NOC conectado al motor (Isidora)

- **Fase:** 5 — Alertas + UI
- **Qué:** Isidora armó una versión del dashboard con el diseño NOC (panel
  lateral con iconos, gráficos de torta en Inicio, inventario, eventos de
  auditoría, comparación contra la SoT, conectividad, VPN y la topología en
  vivo con zoom/arrastre/capas/tráfico). Un solo HTML sin build. Todos los
  datos salen del motor: `/api/devices`, `/api/devices/{id}`,
  `/api/attribution` y `/api/topology`; no hay datos de ejemplo. Sin
  conexión muestra un aviso y no inventa datos. `servir.py` sirve el HTML y
  reenvía `/api` al motor (`--api http://54.166.12.174` para el lab).
- **Por qué:** Tener una vista usable en pruebas de laboratorio reales.
- **Archivos:**
  - `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`
  - `11_Diseño_Dashboard/servir.py`
  - `11_Diseño_Dashboard/README.md`
- **Notas:** No reemplaza `dashboard-frontend` (React). El motor no entrega
  oficinas ni severidades ni historial de eventos: el gráfico agrupa por
  sitio (lab AWS / sitio Duoc), los eventos se derivan del drift vigente y
  de los cambios de estado vistos con la página abierta, y «Marcar como
  revisada» solo se guarda en el navegador de quien la usa. Verificado con
  una API simulada y con la API local sin datos; falta probarlo contra la
  EC2 encendida.

### 2026-10-10 — Dashboard NOC con simbología NetEnforcer (versión lista para el lab)
- **Fase:** 5 — Alertas + UI
- **Qué:** Isidora actualizó `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`. La topología dibuja
  cada equipo con la simbología NetEnforcer (router, switch, firewall, servidor, PC; ap/printer/phone
  se dibujan cuando la API los entregue), con equipos arrastrables (posiciones guardadas en el
  navegador), parpadeo rojo tenue en equipos con drift y panel resumen del drift con botón
  «Ir a la configuración» hacia Inventario. En Evento registrado: Hora detectado, Usuario, Detectado
  por y Riesgo (punto de color). Con el menú lateral oculto el contenido ocupa todo el ancho.
- **Por qué:** dejar el diseño listo para conectarse al motor y a las EC2 sin datos de ejemplo:
  se retiró todo modo demo; todo sale de `/api/devices`, `/api/topology` y `/api/attribution`.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html` (reemplaza la versión anterior; la
  simbología va dentro del mismo HTML), `servir.py` (acepta `?` en la URL), `README.md`.
- **Notas:** el riesgo por drift aún no lo entrega la API: se muestra «Crítico» por defecto.
  Probado contra la API local; falta probarlo con la EC2 encendida y drift reales.

### 2026-10-10 — Mensaje a Cristian: dashboard nuevo, CI en rojo y datos del motor
- **Fase:** 5 — Alertas + UI
- **Qué:** Isidora dejó el Mensaje 2 en `Mensajes_Equipo/Cristian_R2.md`: causa del CI en rojo
  (falta `fastapi` en `pyproject.toml`, lint de `black`/`flake8`), cómo dejar la API levantada,
  campos que el dashboard espera y el pendiente del riesgo (`sev`) por drift.
- **Por qué:** que el dashboard nuevo (`11_Diseño_Dashboard`) funcione con el lab encendido.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`, `09_Planificacion/BITACORA.md`
- **Notas:** sin secretos en el mensaje (IP de la EC2 como `<IP-EC2>`).

### 2026-10-13 — Diagnóstico del CI en rojo y mensaje a Cristian (R4)
- **Fase:** 7 — Testing (comunicación de equipo)
- **Qué:** Giovanni replicó el CI en local (Python 3.11, mismas versiones fijas que GitHub) y
  confirmó los dos fallos que describió Isidora: `test` se detiene al recolectar las pruebas
  porque falta `fastapi` (no corre ninguna) y `lint` marca 9 archivos de `black` y 12 líneas
  de `flake8` en 3 archivos. Dejó el Mensaje 3 en `Mensajes_Equipo/Cristian_R2.md` con el
  cambio propuesto para `pyproject.toml` y el reparto de commits. Marcó como leído el
  Mensaje 1 de `Giovanni_R4.md`.
- **Por qué:** dejar el CI en verde sin que dos personas hagan el mismo commit.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`,
  `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`, `09_Planificacion/BITACORA.md`
- **Notas:** sin secretos ni IP reales en el mensaje. Temas para la reunión: credenciales
  RADIUS del lab versionadas e IP WAN del MX en 5 archivos.

### 2026-10-13 — `.gitattributes` para fin de línea (R4)
- **Fase:** 7 — Testing
- **Qué:** se agrega `.gitattributes` en la raíz: normalización automática de texto
  (`* text=auto`), LF obligatorio en los `.sh` y marca de binario para documentos e imágenes.
- **Por qué:** los `.sh` se copian a la EC2 Linux; si llegan con CRLF desde Windows, `bash`
  falla. El índice del repo ya está en LF, así que no reescribe archivos existentes.
- **Archivos:** `.gitattributes`
- **Notas:** no se usó `git add --renormalize`.

### 2026-10-13 — Pruebas del CLI, la atribución y el pipeline (R4)
- **Fase:** 7 — Testing
- **Qué:** 55 pruebas nuevas, todas sin red, sin Docker, sin AWS y sin API de Meraki (dobles
  de prueba y carpetas temporales). Cubren los comandos del CLI (`extract`, `diff`,
  `informe`, `meraki`, `pipeline`, `sot promote`, `meraki-remote-ip`), la correlación
  drift + syslog (confianza alta, media, baja y sin drift) y el ciclo completo del pipeline.
- **Por qué:** la cobertura estaba en 55 %, bajo la meta de 70 %. Pasa a **80 %**:
  `main.py` 0 % → 99 %, `atribucion/correlate.py` 24 % → 99 %, `pipeline/run.py` 0 % → 100 %.
  98 pruebas en total, todas en verde.
- **Archivos:** `03_Codigo_Fuente/tests/test_main_cli.py`,
  `03_Codigo_Fuente/tests/atribucion/` (nuevo), `03_Codigo_Fuente/tests/pipeline/` (nuevo)
- **Notas:** el job `test` del CI quedará en verde cuando entre el commit de dependencias de R2
  (`fastapi` en `pyproject.toml`). Las pruebas usan la IP de documentación 192.0.2.10
  (RFC 5737), nunca la real del MX. Pasan `black` 24.4.2, `flake8` y `detect-secrets`.

### 2026-10-13 — Catálogo de escenarios controlados de drift (R4)
- **Fase:** 7 — Testing
- **Qué:** catálogo de 22 escenarios de drift (FRR r1–r4, sw1, fw1, Meraki), cada uno con
  comando de inyección y de reversión, diff y severidad esperados, atribución, métricas
  (tiempo de detección, precisión, tiempo de reversión) y precondiciones. Incluye 7
  controles negativos para medir falsos positivos. Solo diseño: nada ejecutado.
- **Por qué:** preparar las pruebas de detección y las métricas de tiempo (responsabilidad R4)
  con el protocolo de la Parte E de la guía.
- **Archivos:** `07_Pruebas/Casos_Prueba/CATALOGO_ESCENARIOS_DRIFT.md`
- **Notas:** el diff esperado se verificó corriendo `compare_configs` sobre configs simuladas.
  Seis hallazgos para R2 (sección 6): severidad `low` en `shutdown` e `ip route`, líneas sin
  interfaz, atribución heredada en cambios fuera de banda, tabla `nat` no comparada.
  Ningún escenario se promueve a la SoT.

### 2026-10-13 — CI verde: fastapi/uvicorn/httpx en pyproject + black/flake8
- **Fase:** 5 — Alertas + UI / 7 — Testing
- **Qué:** Cristian (R2) atendió el Mensaje 2 de Isidora: `fastapi==0.111.0`,
  `uvicorn[standard]==0.30.1` y `httpx>=0.27.0` en `pyproject.toml` (y `httpx` en
  `requirements.txt`); `black --line-length 100` en 9 archivos; E501 en
  `extractor/meraki.py` partido a mano. Mensaje 2 marcado `leído`.
- **Por qué:** el CI de `main` fallaba por `ModuleNotFoundError: fastapi` (install
  con `pip install -e ".[dev]"`) y por lint; el dashboard NOC de R3 no era la causa.
- **Archivos:** `03_Codigo_Fuente/pyproject.toml`, `requirements.txt`,
  `src/netenforcer/{main,diff_engine/*,atribucion/correlate,extractor/meraki,extractor/srlinux}.py`,
  `tests/{dashboard/test_service,diff_engine/test_compare,test_meraki}.py`,
  `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`, `BITACORA.md`
- **Notas:** `pytest -q --no-cov` local OK (todos passed). Pendientes del msg 2:
  campo opcional `sev` y endpoint Auto-Remediar (fase 6).

### 2026-10-13 — Dashboard NOC publicado en el lab (puerto 80)
- **Fase:** 5 — Alertas + UI
- **Qué:** Se reemplazó el `index.html` Vite/React en
  `/var/www/netenforcer-dashboard` del lab (`netenforcer-lab`) por
  `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`. nginx sigue en :80 con
  proxy `/api/` → `127.0.0.1:8000`. Respaldo del index React:
  `index.react.bak.html`.
- **Por qué:** Isidora dejó el NOC listo en el repo; el lab aún servía el
  frontend React antiguo. Producción del equipo = lab canónico público.
- **Archivos:** contenido en EC2 `/var/www/netenforcer-dashboard/index.html`
  (fuente repo `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`); bitácora.
- **Notas:** Verificado `http://54.166.12.174/` → 200 (HTML NOC) y
  `/api/devices` → 200. No se tocó sandbox.

### 2026-10-13 — Revertido: `/` vuelve al React; NOC en `/noc/`
- **Fase:** 5 — Alertas + UI
- **Qué:** Cristian indicó que el reemplazo no estaba bien. Se restauró
  `index.react.bak.html` → `index.html` (Vite/React + topología). El HTML
  NOC quedó en `/var/www/netenforcer-dashboard/noc/index.html`.
- **Por qué:** la producción del lab seguía siendo el dashboard React
  (topología OSPF / drift / VPN); el NOC de `11_Diseño_Dashboard` no debía
  sustituir `/` sin acuerdo.
- **Archivos:** EC2 `/var/www/netenforcer-dashboard/{index.html,noc/}`; bitácora.
- **Notas:** `http://54.166.12.174/` = React; `http://54.166.12.174/noc/` = NOC.
  *(entrada superada por la siguiente: el React no debe quedar en producción.)*

### 2026-10-13 — React de auditoría retirado de producción; `/` = NOC
- **Fase:** 5 — Alertas + UI
- **Qué:** Se bajó el «Dashboard de Auditoría» (Vite/React) de
  `http://54.166.12.174/`. Assets y `topologia.html` movidos a
  `/var/www/netenforcer-dashboard/_react_retiro/`. `/` sirve de nuevo el
  HTML NOC de `11_Diseño_Dashboard`.
- **Por qué:** Cristian: esa página React no debía estar en producción.
- **Archivos:** EC2 `/var/www/netenforcer-dashboard/`; bitácora.
- **Notas:** Hard refresh (Ctrl+F5) si el navegador cachea el React.

### 2026-10-13 — NOC: menú lateral contraído al iniciar
- **Fase:** 5 — Alertas + UI
- **Qué:** `sidebarCollapsed: true` por defecto en
  `11_Diseño_Dashboard/NetEnforcer_Dashboard.html` (y en el `index.html` del lab).
- **Por qué:** al abrir la página el panel del menú debe partir cerrado.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`; EC2
  `/var/www/netenforcer-dashboard/index.html`; bitácora.

### 2026-10-14 — Fase 6 (rollback) diferida hasta acuerdo con el cliente
- **Fase:** 5–6 — priorización
- **Qué:** Se acuerda no implementar aún remediación/rollback ni el botón
  Auto-Remediar. F6 queda al final del proyecto. R2 sigue con promote demo,
  API/alertas (Fase 5) y pruebas.
- **Por qué:** con el cliente aún no hay acuerdo entre producto solo con
  **alertas** vs alertas + **rollback** desde el dashboard.
- **Archivos:** `09_Planificacion/TAREAS_R2_Cristian.md`,
  `09_Planificacion/PROMPT_MAESTRO.md`, `09_Planificacion/BITACORA.md`
- **Notas:** la UI puede dejar el botón deshabilitado / “próximamente”
  sin endpoint. No inventar `POST .../rollback` hasta nueva decisión.

### 2026-10-14 — Buzón de mensajes para Constanza (R4)
- **Fase:** 7 — Testing
- **Qué:** nuevo buzón `09_Planificacion/Mensajes_Equipo/Constanza_R1.md` (sin mensajes aún);
  fila de R1 actualizada en el `README` de mensajes y en `.cursor/rules/mensajes-equipo.mdc`.
- **Por qué:** R1 corregirá los hallazgos de la auditoría de seguridad en routers, switch,
  hosts de prueba y servidores EC2; hasta ahora no tenía dónde recibir mensajes.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Constanza_R1.md` (nuevo),
  `09_Planificacion/Mensajes_Equipo/README.md`, `.cursor/rules/mensajes-equipo.mdc`
- **Notas:** sigue la convención del buzón (un archivo por destinatario, `Nombre_Rol.md`).

### 2026-10-14 — Boot EC2: redeploy Containerlab + chequeo OSPF
- **Fase:** 2 / 3 — Infra + motor
- **Qué:** systemd `netenforcer-lab-boot.service` (oneshot) ejecuta
  `lab-boot-redeploy-ec2.sh` tras el arranque: espera Docker,
  `deploy-lab-merged-ec2.sh` (`clab deploy --reconfigure` + SoT FRR + AAA),
  espera vecinos OSPF Full (≥10) y deja
  `/var/lib/netenforcer/lab-boot.ready`. El pipeline cron hace SKIP si
  existe el lock `/var/run/netenforcer-lab-boot.lock`. Instalado y
  `enabled` en `netenforcer-lab` (no se forzó redeploy en caliente).
- **Por qué:** tras stop/start de la EC2 los contenedores vuelven pero
  los veth eth1+ / OSPF suelen quedar rotos; hacía falta un boot
  automático para demos.
- **Archivos:** `05_Laboratorio/Scripts_Setup/lab-boot-redeploy-ec2.sh`,
  `netenforcer-lab-boot.service`, `instalar-lab-boot-ec2.sh`,
  `netenforcer-pipeline-ec2.sh`; bitácora; PROMPT_MAESTRO.
- **Notas:** log `/var/log/netenforcer/lab-boot.log`. Timeout unit 900s
  (incluye primer pipeline). Prueba real: próximo start/reboot. Manual:
  `systemctl start netenforcer-lab-boot`.

### 2026-10-14 — Boot: tras OSPF Ready arranca el Diff Engine (pipeline)
- **Fase:** 3–4 — Motor + Diff
- **Qué:** al terminar el chequeo OSPF, `lab-boot-redeploy-ec2.sh` libera el
  lock y ejecuta `netenforcer-pipeline-ec2.sh` (extract + LCS + atribución)
  para dejar extracts frescos antes del cron.
- **Por qué:** Cristian: faltaba arrancar el Diff Engine cuando el lab ya
  está operativo tras el boot.
- **Archivos:** `lab-boot-redeploy-ec2.sh`, `netenforcer-lab-boot.service`,
  `netenforcer-pipeline-ec2.sh`; bitácora.
- **Notas:** un exit del pipeline por drift no falla el boot (`LAB_BOOT_OK`).

### 2026-10-14 — Auditoría de seguridad automatizada de la topología (R4)
- **Fase:** 7 — Testing
- **Qué:** herramienta de auditoría de solo lectura en `07_Pruebas/Auditoria_Seguridad/`.
  Revisa la EC2 y los contenedores del lab (por SSM), la cuenta AWS, los 2 MX100 (Dashboard
  API, solo GET) y el repositorio GitHub. Compara contra una línea base con referencias a la
  NCG 278 de la Superintendencia de Pensiones, las leyes 21.663, 21.719 y 21.459, CIS
  Controls v8.1, NIST CSF 2.0 e ISO/IEC 27002:2022. Entrega un informe HTML con filtros, un CSV
  de correcciones con responsable y borradores de mensajes para los buzones del equipo.
- **Por qué:** auditar antes de proponer la configuración base de cada equipo (acuerdo del
  equipo; firewalls = R4, FRR/hosts/EC2 = R1, RADIUS/syslog/AWS/GitHub = R2).
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/` (nuevo)
- **Notas:** primera corrida real en QA (sandbox) el 14-10: 59 fallas (2 críticas: fw1 sin
  ninguna regla de filtrado y reenviando tráfico; puerto 22 abierto a internet en el grupo de
  seguridad). Los resultados quedan fuera de Git (`Local_NoGit/`) porque describen
  debilidades. Los secretos nunca se guardan (se ocultan en origen) y de Meraki no se guardan
  correos de administradores (minimización, Ley 21.719). PRD bloqueado salvo
  `--permitir-prd`. Pendiente: validar el colector de Meraki con la API key de R4. 35 pruebas
  sin red; pasan `black`, `flake8` y `detect-secrets`.


### 2026-10-14 — Auditoría de seguridad: correcciones tras la validación con Meraki (R4)
- **Fase:** 7 — Testing
- **Qué:** cada componente (EC2, AWS, Meraki, GitHub) queda aislado: si uno falla, la corrida
  sigue y lo reporta como "no verificable" sin exponer la API key. Cliente Meraki tolerante a
  cortes de red y SSL; salida de `aws`/`gh` leída en UTF-8. Reglas de Meraki ajustadas con datos
  reales: licencia en estado distinto de OK = crítica; antimalware no verificable sin licencia;
  nueva regla de página de estado local sin contraseña; aviso si el firmware de los equipos
  difiere del configurado en la red; ahora se informa también lo que cumple (warm spare, VPN,
  SNMP).
- **Por qué:** la primera corrida con la API key de R4 falló sin resultados y mostró que la
  licencia de la organización estaba marcada solo como información.
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/` (auditoria.py, ne_auditoria/, tests/)
- **Notas:** corrida real de Meraki el 14-10: 11 fallas (crítica: organización sin licencia
  válida, "License Required"; altas: 2FA no obligatorio y 2 administradores sin 2FA, firewall L3
  sin reglas de bloqueo, MX sin syslog). Cumple: warm spare entre los 2 MX, VPN IKEv2
  AES-256/SHA-256/grupo 14, SNMP apagado. 39 pruebas sin red; pasan `black`, `flake8` y
  `detect-secrets`.

### 2026-10-14 — Mensajes de la auditoría de seguridad a R1 y R2 (R4)
- **Fase:** 7 — Testing
- **Qué:** Mensaje 1 a Constanza (`Constanza_R1.md`) y Mensaje 4 a Cristian (`Cristian_R2.md`)
  con las correcciones a su cargo, agrupadas por prioridad, según el reparto acordado
  (R1: routers, switch, hosts y EC2; R2: RADIUS, syslog, cuenta AWS y GitHub).
- **Por qué:** cerrar el ciclo de la auditoría del 14-10: cada responsable recibe lo suyo en
  su buzón, visible en `main`.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Constanza_R1.md`,
  `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`
- **Notas:** a Constanza se le pide permiso para recrear la topología del lab en la sandbox
  (hoy sin configuración). Los mensajes no incluyen IP ni secretos; el informe completo se
  comparte por WhatsApp.

### 2026-10-14 — Mensaje a Isidora: doble verificación en Meraki y AWS (R4)
- **Fase:** 7 — Testing
- **Qué:** Mensaje 5 en `Isidora_R3.md` con los pasos para activar 2FA en Meraki y MFA en AWS.
- **Por qué:** la auditoría del 14-10 mostró sus dos cuentas de administración sin doble
  verificación (NCG 278, CIS 6.5). Es requisito previo para exigir 2FA a toda la organización
  Meraki (corrección a cargo de R4).
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`
- **Notas:** sin datos sensibles.

---


### 2026-10-26 — Dashboard diseño (11_) en rama `qa/sot`
- **Fase:** 5 (Alertas + UI) / QA
- **Qué:** Commit y push de `11_Diseño_Dashboard/NetEnforcer_Dashboard.html` (colores unificados añadido/eliminado en rojo, leyenda «Cambio vs SoT») a `origin/qa/sot` (`b458f84`).
- **Por qué:** Mantener el mockup de diseño alineado con la UI del lab QA en la rama de SoT/QA.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html` (solo en `qa/sot`).
- **Notas:** Working tree local en `main` sigue con el mismo cambio sin commitear; resto de fixes dashboard (service/App/tests) aún locales.

## Plantilla para copiar

### YYYY-MM-DD — Título corto
- **Fase:** N — Nombre
- **Qué:**
- **Por qué:**
- **Archivos:**
- **Notas:**

### 2026-10-15 — Topología dinámica Meraki + verificación motor extracción
- **Fase:** 5 — Alertas + UI
- **Qué:** Se implementó integración automática de nuevos dispositivos Meraki en la topología del dashboard. El motor de extracción fue verificado funcionando correctamente con la nueva org `Net_EnforcerDuoc_2` (renovación de licencia gratuita). Se confirmó que el API key existente tiene acceso a la nueva org.
- **Por qué:** Al renovar la licencia Meraki, el equipo agregó nuevos equipos físicos (Perimetral 1 y Perimetral 2, switches MS120-24). La topología hardcodeaba los nodos, impidiendo que aparecieran nuevos dispositivos sin modificar código.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/dashboard/topology_service.py` (nueva función `_load_dynamic_meraki_nodes()`), `11_Diseño_Dashboard/NetEnforcer_Dashboard.html` (extensión dinámica de TNODES en polling loop)
- **Notas:** Cambios desplegados en netenforcer-lab EC2 (i-074bb42f940068d89). Los nodos Meraki con nombre en el Dashboard API aparecen automáticamente en la zona SITIO DUOC - MERAKI sin requerir cambios de código. El motor extrajo 5 snapshots en el día con ORG_ID `1799265` y NET_ID `L_3893924827815216515`.

### 2026-10-17 — SG: cierre SSH/lab ports + mensaje a Giovanni
- **Fase:** 7 — Testing / seguridad
- **Qué:** En `security-netenforcer` se revocó ingress `0.0.0.0/0` en TCP 22,
  2000, 2100 y 3080. Quedan 80 (dashboard) e IPsec UDP 500/4500. Mensaje 2
  a Giovanni en `Mensajes_Equipo/Giovanni_R4.md` avisando lo hecho.
- **Por qué:** Mensaje 4 de R4 (auditoría): crítica SSH abierto a internet;
  acceso admin vía SSM. No afecta Diff Engine.
- **Archivos:** AWS SG `sg-075ba623ce876bced`;
  `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`; bitácora.
- **Notas:** Pendiente restringir IPsec a WAN del MX y resto del checklist R2
  (RADIUS, CloudTrail, MFA, etc.).

### 2026-10-17 — RADIUS fuera de Git + avance tareas R2
- **Fase:** 7 — Testing / seguridad
- **Qué:** `authorize.lab` y `clients.lab.conf` dejan de versionarse; quedan
  plantillas `.example`. Scripts deploy/fix/ne-auth usan
  `NE_RADIUS_SECRET` / `NE_USER` / `NE_PASS` (sin `testing123` ni passwords
  en el script). Mensajes 3 y 4 de Cristian marcados `leído` con seguimiento.
  Mensaje a Giovanni ya en `main` (`9ef68b7`).
- **Por qué:** auditoría R4 — secretos AAA no deben vivir en el repo.
- **Archivos:** `05_Laboratorio/dev/aaa/radius/*.example`, `README.md`,
  `auth/ne-auth-vtysh.sh`, `deploy-lab-merged-ec2.sh`, `fix-merged-lab-ec2.sh`,
  `.gitignore`, `.env.ec2.example`, `Mensajes_Equipo/Cristian_R2.md`, bitácora.
- **Notas:** En la EC2 deben existir aún los archivos reales bajo
  `/opt/netenforcer/lab/aaa/radius/`.

### 2026-10-17 — Demo e2e `sot promote` r1 (CHG-PROMOTE-20261017)
- **Fase:** 5 — GitOps / SoT
- **Qué:** En `netenforcer-lab`: cambio planificado en FRR r1
  (`interface lo` / `description CHG-PROMOTE-20261017`) → extract →
  `netenforcer sot promote r1 --ticket CHG-PROMOTE-20261017` →
  `diff --host r1` sin drift. SoT `04_Source_of_Truth/frr/r1.conf`
  incorporada a Git. CLI `sot` sincronizada a la EC2 (antes sin el comando).
- **Por qué:** cerrar tarea activa R2 (promote baseline / ciclo GitOps).
- **Archivos:** `04_Source_of_Truth/frr/r1.conf`,
  `09_Planificacion/TAREAS_R2_Cristian.md`, `Mensajes_Equipo/Cristian_R2.md`,
  bitácora.
- **Notas:** F6 rollback sigue diferida. Boot pipeline del lab puede
  quedar lento por Meraki HTTP 429; la demo no dependió del pipeline completo.

### 2026-10-17 — Syslog persistente host + logrotate 90d
- **Fase:** 7 — Testing / seguridad
- **Qué:** Volumen host para logs AAA, logrotate 90 días, binds en
  `lab.clab.yml`, dual-write en `ne-auth-vtysh.sh`, lectura preferente
  del host en `syslog_lab.py`, script `install-syslog-persist-ec2.sh`.
  Instalado en `netenforcer-lab` (sin `--rebind` para no tumbar topología).
  Mensaje 3 a Giovanni.
- **Por qué:** auditoría R4 — syslog se perdía al recrear Containerlab.
- **Archivos:** `05_Laboratorio/dev/lab.clab.yml`, `aaa/syslog/`,
  `Scripts_Setup/install-syslog-persist-ec2.sh`, `deploy-lab-merged-ec2.sh`,
  `aaa/auth/ne-auth-vtysh.sh`, `aaa/README.md`,
  `03_Codigo_Fuente/src/netenforcer/atribucion/syslog_lab.py`,
  `tests/atribucion/test_syslog_lab_host.py`, `Mensajes_Equipo/Giovanni_R4.md`,
  bitácora.
- **Notas:** El bind del contenedor queda pendiente del próximo redeploy/boot.

### 2026-10-17 — CloudTrail multirregión + validación integridad
- **Fase:** 7 — Testing / seguridad
- **Qué:** Trail `netenforcer-management-events` (IsMultiRegionTrail +
  EnableLogFileValidation) hacia S3 `netenforcer-cloudtrail-217722172106`
  con block public access y bucket policy SourceArn. Script idempotente
  `setup-cloudtrail-ec2.py`. Mensaje 4 a Giovanni.
- **Por qué:** auditoría R4 — sin evidencia de quién cambia recursos AWS.
- **Archivos:** `05_Laboratorio/Scripts_Setup/setup-cloudtrail-ec2.py`,
  `Mensajes_Equipo/Giovanni_R4.md`, bitácora.
- **Notas:** Management events; sin data events (costo). Logging activo.
  También: `enable-ebs-encryption-by-default` en us-east-1 (nuevos EBS).
  Migración de volúmenes existentes no hecha (ventana aparte).

### 2026-10-17 — Fix sync SoT GitHub en EC2 (x-access-token)
- **Fase:** 5 — GitOps / SoT
- **Qué:** `sync-sot-github-ec2.sh` usa
  `https://x-access-token:${GITHUB_TOKEN}@...` (PATs `github_pat_*`).
  Verificado en lab: clone shallow OK.
- **Por qué:** el formato `https://TOKEN@` fallaba en SSM/cron con
  `could not read Username for 'https://github.com'`.
- **Archivos:** `05_Laboratorio/Scripts_Setup/sync-sot-github-ec2.sh`, bitácora.
- **Notas:** PC/`gh` ya estaban OK; el fallo era solo el sync en EC2.

### 2026-10-17 — Diff por dispositivo Meraki descubierto
- **Fase:** 4/5 — Diff Engine + dashboard
- **Qué:** Módulo `meraki_devices.py`: cada serial del extract Meraki
  genera un hijo `meraki-<serial>` en `/api/devices` con diff propio
  (línea `device ...`). Severidad `device` → high. Extract Meraki corrido
  en lab (incluye Perimetral 1/2).
- **Por qué:** switches nuevos no tenían host Nornir; quedaban
  `unmonitored` en topología aunque ya salían en el snapshot.
- **Archivos:** `diff_engine/meraki_devices.py`, `classify.py`,
  `dashboard/service.py`, tests, bitácora.
- **Notas:** No hay extract de puertos MS120; el diff es de inventario
  (presencia/nombre/modelo/serial vs SoT agregada).

### 2026-10-17 — Mensajes equipo + cierre sesión (apagar EC2)
- **Fase:** 7 / coordinación
- **Qué:** Mensajes nuevos: Constanza (lab/SoT/Meraki/syslog), Isidora
  (API `meraki-<serial>`), Giovanni (checklist seguridad cerrado/parcial).
  Commit+push a `main`. Apagado `netenforcer-lab` (sandbox ya stopped).
- **Por qué:** informar al equipo lo de hoy y no dejar instancias gastando.
- **Archivos:** `Mensajes_Equipo/Constanza_R1.md`, `Isidora_R3.md`,
  `Giovanni_R4.md`, `Cristian_R2.md`, bitácora.
- **Notas:** sin secretos en los mensajes.

### 2026-10-21 — Isidora: eventos de auditoría por línea + aviso a Cristian para publicar la vista
- **Fase:** 5 — Alertas + UI
- **Qué:** Isidora subió la versión nueva de `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`:
  Eventos de auditoría con una fila por línea en drift (equipo, IP origen, usuario, fecha,
  descripción, check de revisión). Mensaje 5 en `Mensajes_Equipo/Cristian_R2.md` con los pasos
  para dejarla como `index.html` del lab.
- **Por qué:** que el ambiente del lab muestre esta vista para todo el equipo.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`, `11_Diseño_Dashboard/README.md`,
  `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`, bitácora.
- **Notas:** probado con `servir.py` contra la EC2 encendida (`/api/devices`, `/api/topology`,
  `/api/attribution` → 200). La columna Usuario depende de `changes[]` en `/api/attribution`
  (pendiente R2). Sin secretos ni IPs en el mensaje.

### 2026-10-21 — Isidora: topología Meraki con router ISP y par MX100 HA
- **Fase:** 5 — Alertas + UI
- **Qué:** Isidora corrigió el sitio Duoc en `NetEnforcer_Dashboard.html`: túnel ec2-gw → Router ISP
  → par HA (MX100 Primario/Secundario) → Perimetral 1/2 bajo cada MX. El nodo `meraki` (config de
  red) deja de dibujarse como tercer MX y de contarse como firewall; los MS120 cuentan como Switch.
- **Por qué:** la vista mostraba 3 MX y apilaba los equipos en una columna; el lab real tiene 2 MX
  en HA detrás del router del ISP.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`, `11_Diseño_Dashboard/README.md`,
  `Mensajes_Equipo/Cristian_R2.md` (actualización del Mensaje 5), bitácora.
- **Notas:** contrato probado contra la EC2 (`/api/devices`, `/api/devices/{id}` ×11,
  `/api/topology`, `/api/attribution` → 200, sin campos faltantes). Sin cambios en el backend.
  Las posiciones guardadas de la topología se reinician (clave `ne-topo-pos-v2`).

### 2026-10-22 — Respuesta a Cristian (R2): re-auditoría y pendientes (R4)
- **Fase:** 7 — Testing
- **Qué:** Giovanni respondió los Mensajes 2 a 5 de Cristian con el Mensaje 6 en su buzón:
  re-auditoría en QA (Quality Assurance = EC2 `netenforcer-sandbox`) y luego PRD (Producción =
  EC2 `netenforcer-lab`); IPsec (Internet Protocol Security) UDP 500/4500 solo desde la WAN del MX;
  pendientes de IAM (Identity and Access Management) y retiro del usuario compartido `Cursor`;
  versión del lab distinta de `main`; perfil AWS `cursor` fijo en 12 scripts. Los Mensajes 2 a 5
  quedan como `leído`.
- **Por qué:** cerrar la tanda de seguridad del 17-10 y dejar registro de lo pendiente. Desde ahora,
  el informe completo de cada auditoría se comparte por WhatsApp y las correcciones van por los
  buzones de `Mensajes_Equipo/` (qué corregir y cómo verificarlo, sin datos sensibles).
- **Archivos:** `Mensajes_Equipo/Cristian_R2.md` (Mensaje 6), `Mensajes_Equipo/Giovanni_R4.md`
  (estados), bitácora.
- **Notas:** sin IP, claves ni contraseñas en el mensaje.

### 2026-10-22 — Mensajes de R4 a Constanza (sandbox y CI) y a Cristian (formato black)
- **Fase:** 7 — Testing
- **Qué:** Mensaje 3 a Constanza: la sandbox (QA = Quality Assurance, EC2 `netenforcer-sandbox`)
  todavía no es réplica del lab (PRD = Producción, EC2 `netenforcer-lab`): código del 21-09 vs
  15-10, otra topología de Containerlab, OSPF (Open Shortest Path First) en 0, faltan los servicios
  `netenforcer-lab-boot`, `netenforcer-vpn-routes` y `netenforcer-cli-web`, sin datos de Meraki en
  el `.env` y túnel IPsec (Internet Protocol Security) que arranca solo con las mismas subredes que
  el lab; propuesta en 6 pasos y 4 preguntas. Mensaje 7 a Cristian y sección en el Mensaje 3 de
  Constanza: la CI (Integración Continua) de `main` está en rojo desde el 17-10 porque `black` no
  aprueba 4 archivos (3 de Cristian, 1 de Constanza, que además tiene una línea de 108 caracteres
  para `flake8`).
- **Por qué:** dejar QA igual a PRD antes de configurar los firewalls y correr las auditorías, y
  volver a tener la CI en verde. Cada autor corrige su archivo y responde en su buzón.
- **Archivos:** `Mensajes_Equipo/Constanza_R1.md` (Mensaje 3), `Mensajes_Equipo/Cristian_R2.md`
  (Mensaje 7), bitácora.
- **Notas:** la revisión de las EC2 fue por SSM (AWS Systems Manager), de solo lectura, salvo la
  detención del túnel de la sandbox (`systemctl stop strongswan-starter`; reversión:
  `systemctl start strongswan-starter`). Sin IP, claves ni contraseñas en los mensajes.

### 2026-10-22 — Línea base de seguridad de fw1 en QA y mensajes a Constanza y Cristian (R4)
- **Fase:** 7 — Testing
- **Qué:** nueva carpeta `07_Pruebas/Linea_Base_Seguridad/` con la línea base de seguridad (marco
  normativo: Ley 21.663, Ley 21.719, Compendio de la Superintendencia de Pensiones Libro V
  Título XVIII, Ley 21.459; buenas prácticas CIS Controls v8, NIST CSF 2.0 e ISO/IEC 27001:2022) y
  los archivos de fw1: reglas propuestas, parámetros del kernel y un script que aplica, revierte o
  muestra el estado (solo corre en QA = Quality Assurance, EC2 `netenforcer-sandbox`). Se aplicó en
  fw1 de QA: los controles FW-01 a FW-07 de la auditoría quedan cerrados y el motor lo detectó como
  drift en 1 min 23 s. Mensaje 4 a Constanza (enlaces de datos de la sandbox, fw1 con la línea base,
  SoT antigua, túnel al arrancar) y Mensaje 8 a Cristian (SG = Security Group compartido entre QA y
  PRD = Producción, dashboard solo por HTTPS, corrección: los equipos Meraki están en el DC de
  AFP UNO en Santiago).
- **Por qué:** definir y probar en QA la configuración de seguridad de los firewalls antes de PRD y
  antes de que Cristian actualice la SoT (Source of Truth).
- **Archivos:** `07_Pruebas/Linea_Base_Seguridad/README.md`, `fw1/fw1.rules.propuesto`,
  `fw1/sysctl-fw1.conf`, `fw1/aplicar-fw1-qa.sh`, `Mensajes_Equipo/Constanza_R1.md` (Mensaje 4),
  `Mensajes_Equipo/Cristian_R2.md` (Mensaje 8), bitácora.
- **Notas:** la SoT de fw1 no cambia. El cambio en QA se pierde con un redespliegue de Containerlab;
  respaldo en la EC2 y reversión con `aplicar-fw1-qa.sh revertir`. Los artículos legales se
  verificarán en leychile.cl y spensiones.cl. La sandbox aún no tiene enlaces de datos, así que no
  se probó tráfico a través de fw1.

### 2026-10-22 — Prompts Claude para diagramas de software
- **Fase:** 1/2 — Documentación / arquitectura
- **Qué:** Dos prompts para que Claude diseñe (1) diagrama de componentes y
  (2) diagrama de secuencia del pipeline (+ promote). Índice README en
  `Diagramas_Arquitectura/`.
- **Por qué:** material listo para Claude Artifacts sin dibujar a mano aquí.
- **Archivos:**
  `02_Arquitectura_Diseno/Diagramas_Arquitectura/PROMPT_Claude_Diagrama_Componentes_Software.md`,
  `PROMPT_Claude_Diagrama_Secuencia_Pipeline.md`,
  `README_Prompts_Diagramas_Claude.md`, bitácora.
- **Notas:** piden salida Mermaid; el diagrama final lo genera Claude.

### 2026-10-23 — Sandbox clonada del lab, discos cifrados, convivencia QA/PRD y mensajes (R4)
- **Fase:** 7 — Testing / seguridad (ambientes QA y PRD)
- **Qué:** Respaldo de las dos EC2 como AMI (Amazon Machine Image) y de la configuración de Meraki
  (solo lectura, fuera de Git). La sandbox (QA = Quality Assurance) se reconstruyó desde una copia
  del disco del lab (PRD = Producción); los discos EBS (Elastic Block Store) de ambas quedaron
  cifrados. SG (Security Group) propio `security-netenforcer-qa` para QA. En el MX, el par VPN
  (Virtual Private Network) de QA pasó a `netenforcer-sandbox-qa`, con solo 172.21.20.0/24
  (NETMAP) y clave propia. `close_action = start` en los túneles de QA y PRD (también en las
  plantillas `swanctl-*.conf`). Mensajes a
  Constanza (5), Cristian (9) e Isidora (7) con los acuerdos de la reunión del 22-10 y la regla común
  del equipo.
- **Por qué:** acuerdos de la reunión del 22-10: QA y PRD idénticos, funcionando a la vez con un solo
  Meraki; cerrar el hallazgo de discos sin cifrar.
- **Archivos:** `05_Laboratorio/Convivencia_QA_PRD.md`,
  `05_Laboratorio/Scripts_Setup/netenforcer-qa-netmap.sh`, `netenforcer-qa-netmap.service`,
  `swanctl-meraki-lab.conf`, `swanctl-meraki-sandbox.conf`, `Mensajes_Equipo/Constanza_R1.md`,
  `Cristian_R2.md`, `Isidora_R3.md`, bitácora.
- **Notas:** el túnel de QA recibe *AUTH_FAILED* del MX (en revisión); QA funciona por la API. Cada
  cambio en los pares VPN del MX reinicia todos los túneles: el del lab estuvo caído ~15 min el 23-10
  de madrugada. Discos antiguos y AMI guardados para revertir. El código de las EC2 sigue siendo el
  del 15-10 (actualización a `main` por coordinar con Cristian).

### 2026-10-25 — Consola R4, línea base en QA, causa de los 429 de Meraki y dashboard de QA publicado (R4)
- **Fase:** 7 — Testing / seguridad (QA; PRD sin cambios)
- **Qué:** Consola R4 con inicio de sesión completo, reconexión de la sesión AWS (Amazon Web
  Services), pre-auditoría, carga de línea base con respaldo y reversión, auditoría formal y cierre
  (la opción 7 queda bloqueada). Línea base de QA: 27/28 controles (17/18 normativos), con el nuevo
  control M7 sobre el consumo de la API (Application Programming Interface) de Meraki. Causa de los
  errores 429: el extractor seguía sin fin una paginación repetida de `configurationChanges`
  (≈ 25 700 solicitudes por hora); se corrigió el cliente (ritmo de 5/s, corte de paginación,
  reintento con `Retry-After`, tope por corrida) y se agregó un candado para un solo pipeline a la
  vez. Auditoría: la org se elige por nombre exacto y se eliminaron falsos positivos (OSPF en
  interfaces pasivas, ISP simulados, comparación entre corridas). HTTPS del dashboard persistente
  tras cada reinicio. Dashboard de QA publicado hasta el 29-10 (usuario de demo, fail2ban y cierre
  automático). Semana anterior (7 commits): BGP (Border Gateway Protocol) y alta disponibilidad en
  QA, topología automática, autenticación OSPF (Open Shortest Path First), marco normativo y
  consola etapa A.
- **Por qué:** dejar QA conforme a la línea base antes de la SoT (Source of Truth) y de las pruebas
  de drift; los 429 dejaban sin datos al motor, al NOC y a la consola.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/extractor/meraki.py`, `config/settings.py`,
  `tests/test_meraki.py`, `07_Pruebas/Auditoria_Seguridad/`, `07_Pruebas/Consola_R4/`,
  `07_Pruebas/Linea_Base_Seguridad/` (`controles.yaml`, `MERAKI_API.md`, `qa_ec2/`),
  `Mensajes_Equipo/Constanza_R1.md`, `Cristian_R2.md`, `Isidora_R3.md`, bitácora.
- **Notas:** el commit del motor espera la revisión de Cristian antes de fusionar. La CI sigue en rojo
  por el formato de 3 archivos ajenos a este cambio (pendiente del Mensaje 7 a Cristian). El acceso
  público a QA se cierra el 30-10.

### 2026-10-25 — Backlog R2 desde mensajes 5–9
- **Fase:** 5/7 — Automatización + testing
- **Qué:** Actualizado `TAREAS_R2_Cristian.md` con backlog priorizado T1–T9
  (CI black, publicar NOC lab, deploy QA→PRD, atribución por línea, etc.).
- **Por qué:** mensajes `nuevo` de Isidora y Giovanni definen el trabajo
  siguiente; promote queda como archivo completado.
- **Archivos:** `09_Planificacion/TAREAS_R2_Cristian.md`, bitácora.
- **Notas:** lab y sandbox estaban `running` al armar el backlog.

### 2026-10-25 — T1: black 24.4.2 en 3 archivos R2 + backlog en PR
- **Fase:** 7 — CI / testing
- **Qué:** Formateo con `black==24.4.2` de `syslog_lab.py`, `service.py`,
  `meraki_devices.py`. Rama `fix/black-lint-r2-t1` + PR (regla: no push
  directo a `main`). Incluye backlog T1–T9 en `TAREAS_R2_Cristian.md`.
- **Por qué:** Mensaje 7 Giovanni — job `lint` en rojo desde 17-10.
- **Archivos:** los 3 `.py` citados; `TAREAS_R2_Cristian.md`; bitácora.
- **Notas:** sin lógica cambiada; solo formato.

### 2026-10-25 — T1 mergeada + T2 NOC publicado en lab
- **Fase:** 5/7 — UI + CI
- **Qué:** PR #11 mergeada a `main` (`2adb9cb`). Dashboard NOC Isidora
  publicado en lab (`/var/www/netenforcer-dashboard/index.html`); HTTP 200
  y sección Eventos de auditoría. Msgs 5 y 7 → `leído` con seguimiento.
- **Por qué:** cerrar T1/T2 del backlog R2.
- **Archivos:** EC2 lab www; `Cristian_R2.md`; `TAREAS_R2_Cristian.md`; bitácora.
- **Notas:** backup `index.html.bak-20261025`. Siguiente: T3 deploy `main` QA→PRD.

### 2026-10-25 — T3: `main` desplegado en QA y PRD
- **Fase:** 7 — Testing / ambientes
- **Qué:** Sync SSM de app code (21/21 batches) primero en sandbox (QA =
  `i-030df5c146b501406`), smoke OK (`sot` CLI, `meraki_devices`, extract+diff
  r1, `/api/devices` n=11 con hijos Meraki, `NETENFORCER_AMBIENTE=qa`). Luego
  mismo sync en lab (PRD = `i-074bb42f940068d89`): API active, r1 sin drift,
  n=11 devices, sync-sot con `x-access-token`.
- **Por qué:** Mensaje 9 Giovanni — código EC2 aún del 15-10; actualizar
  QA→validar→PRD.
- **Archivos:** EC2 `/opt/netenforcer/app` (ambas); batches
  `ssm-sync-app-code-*.json`; `TAREAS_R2_Cristian.md`; `Cristian_R2.md`
  (msg 9 seguimiento); bitácora.
- **Notas:** PRD no marca `NETENFORCER_AMBIENTE` en `.env` (esperado).
  Siguiente backlog: T4 atribución por línea; T5 resto buzón Giovanni.

### 2026-10-25 — QA: restaurar core OSPF canónico (sw1)
- **Fase:** 7 — Testing / ambientes (QA)
- **Qué:** En sandbox el core OSPF salía en rojo porque corría la topología
  HA experimental (`lab.clab.yml.ha*`: `sw1` reconvertido a `acc3`; sin
  contenedor `sw1`). Se respaldó esa topo, se copió desde el lab canónico
  `lab.clab.yml` + SoT FRR (`r1`–`r4`/`sw1`) y se redeployó con
  `deploy-lab-merged-ec2.sh`. Resultado: `ospfAdjUp=6/6`, `sw1` up, enlaces
  r3–sw1 y r4–sw1 en Full.
- **Por qué:** el dashboard (`topology_service`) modela el core canónico con
  `sw1`. Nota: QA mantiene su topología propia de alta disponibilidad (HA) y PRD la
  canónica, según `05_Laboratorio/Convivencia_QA_PRD.md` v1.1; por eso se restauró la
  HA (entrada siguiente).
- **Archivos:** EC2 sandbox `/opt/netenforcer/lab/` (yml + sot/frr); backup
  `lab.clab.yml.ha-backup-*`; bitácora.
- **Notas:** `healthy=false` sigue por VPN Meraki QA (IPsec DOWN, conocido).
  Propuesta HA queda en backups locales de la sandbox, no destruida del disco.

### 2026-10-25 — QA: restaurar topología HA (vista UNO AFP)
- **Fase:** 7 — Testing / sandbox QA
- **Qué:** Tras el alineamiento canónico, el dashboard HA de sandbox no
  mostraba `isp1`/`fwa`/`acc*`. Se volvió a desplegar `lab.clab.yml.ha2` +
  configs `propuesta_ha/frr`, y se restauró
  `/root/respaldo-ha2-20261024-0233/topology_service.py` (el sync de `main`
  había dejado el servicio canónico sin zona `perimetro`). API: 25 nodos,
  `fwa`/`fwb` en `perimetro`, `missing=[]`, OSPF Full en r1 hacia fwa/fwb.
- **Por qué:** la UI `HA_LAYOUT` solo aplica si la API trae nodos
  `zone=perimetro`; hace falta lab HA + topology_service HA juntos.
- **Archivos:** EC2 sandbox lab + `topology_service.py` (backup canónico
  `.canonical-bak-*`); bitácora.
- **Notas:** `sw1` sigue en el modelo fijo como down (fantasma). Políticas
  iptables fwa/fwb/fw1 best-effort (apk DNS). Solo QA; lab PRD no tocado.

### 2026-10-25 — QA: SoT del diff desde rama `qa/sot`
- **Fase:** 7 — Testing / GitOps QA
- **Qué:** Acordado que el Diff Engine en sandbox usa
  `04_Source_of_Truth/` de la rama
  [`qa/sot`](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/tree/qa/sot/04_Source_of_Truth).
  En EC2: `NETENFORCER_GIT_BRANCH=qa/sot` + sync. Corregido
  `sync-sot-github-ec2.sh` para leer `.env` **antes** de resolver la rama
  (antes quedaba siempre en `main`). Sync OK: frr r1–r4 con `${OSPF_KEY}`
  y redes 10.3.x, `fw/fwa.rules`, `fw/fwb.rules`, meraki.
- **Por qué:** separar SoT canónica PRD (`main`) de la línea base HA de QA.
- **Archivos:** sandbox `.env` + SoT en disco; `sync-sot-github-ec2.sh`;
  regla `r2-ambiente-qa-activo.mdc`; bitácora.
- **Notas:** smoke `diff r1` con drift residual (p. ej. clave OSPF
  sustituida en running vs marcador en SoT). PRD no tocado.

### 2026-10-25 — SoT de QA documentada: rama `qa/sot` (R4)
- **Fase:** 7 — Testing (QA; PRD sin cambios)
- **Qué:** Se deja escrito en un solo criterio que la SoT (Source of Truth) de QA (Quality
  Assurance, `netenforcer-sandbox`) es la rama `qa/sot` y la de PRD (producción, `netenforcer-lab`)
  es `main`. Aviso al inicio del `README.md` de la SoT en `qa/sot`; tabla de ambientes en el
  `README.md` de la SoT en `main`; `Convivencia_QA_PRD.md` v1.1 corrige la fila "SoT" (decía
  `main` para QA) y agrega que QA tiene topología propia de alta disponibilidad (HA = High
  Availability).
- **Por qué:** que todo el equipo revise QA contra la misma SoT; la documentación anterior indicaba
  `main` para los dos ambientes.
- **Archivos:** `04_Source_of_Truth/README.md` (en `main` y en `qa/sot`),
  `05_Laboratorio/Convivencia_QA_PRD.md`, bitácora.
- **Notas:** cambios en QA se coordinan antes con R4; `qa/sot` → `main` solo con acuerdo del
  equipo. Pendiente aparte: el registro del motor (`sot_registry.py`) no incluye fwa/fwb y vigila
  sw1, que no existe en QA.

### 2026-10-25 — Mensajes al equipo: avances en QA y aviso de la SoT de QA (R4)
- **Fase:** 7 — Testing (QA; PRD sin cambios)
- **Qué:** Llegan a `main` los mensajes del 25-10 que esperaban en la PR #10 (Constanza 6,
  Cristian 10, Isidora 8: avances en QA, correcciones de la auditoría y decisiones para PRD) y un
  aviso igual para los tres (Constanza 7, Cristian 11, Isidora 9): la SoT (Source of Truth) de QA
  (Quality Assurance) es la rama `qa/sot`, QA tiene topología propia de alta disponibilidad (HA =
  High Availability) y los cambios en QA se coordinan antes con R4.
- **Por qué:** que el equipo lea los mensajes sin esperar la revisión del código de la PR #10 y
  revise QA con el mismo criterio.
- **Archivos:** `Mensajes_Equipo/Constanza_R1.md`, `Cristian_R2.md`, `Isidora_R3.md`, bitácora.
- **Notas:** los mensajes 6, 10 y 8 no cambian respecto de la PR #10; esa PR sigue abierta por el
  commit del motor (`8d1c6d3`).

### 2026-10-25 — R2: review motor Meraki PR #10 + seguimiento msgs 10/11
- **Fase:** 7 — Integración / Meraki
- **Qué:** Review del cliente Meraki en PR #10 (OK para merge de esa parte).
  Respuestas a decisiones 4.1–4.5 en buzón. Msgs 10 y 11 → `leído` con
  seguimiento. Confirmado uso de `qa/sot` en sandbox.
- **Por qué:** R4 pidió no fusionar hasta review R2 del motor; desbloquear
  el fix 429 hacia `main`.
- **Archivos:** comentario en PR #10; `Cristian_R2.md`; `TAREAS_R2_Cristian.md`;
  bitácora.
- **Notas:** PR #10 sigue grande (HA/consola); OK R2 acotado al motor.

### 2026-10-25 — R2: cierra buzón 6/8/9/10/11 y aprueba 3 commits motor
- **Fase:** 7 — Coordinación R2/R4
- **Qué:** Respuestas en `Cristian_R2.md` a msgs 6, 8, 9, 10 (auditoría con
  fechas; IPsec opt.1; `-AwsProfile`; HTTPS PRD; Meraki RO/SSM; `sot_registry`
  QA sin sw1). Review ampliada en PR #10: OK `8d1c6d3`, `97fdb51`, `5bdb06b`.
- **Por qué:** plan de Giovanni (WhatsApp) antes del viernes 30-10.
- **Archivos:** `Cristian_R2.md`; `TAREAS_R2_Cristian.md` (T5); bitácora;
  comentario PR #10.
- **Notas:** reunión equipo 30-10 19:00 para lo que no cierre antes.

### 2026-10-25 — QA: enlace EC2↔Duoc por API Meraki (plan C)
- **Fase:** 5 — Alertas + UI / motor topología
- **Qué:** Con `MERAKI_MODO=api` el enlace `meraki-lab` deja de depender de
  strongSwan/IPsec y usa frescura de `extracted_configs/meraki/latest.json`
  (< 15 min). Dashboard muestra «API Meraki OK». Aplicado en sandbox + repo.
- **Por qué:** en QA el sitio Duoc se audita por Dashboard API; el túnel IPsec
  queda solo para PRD (plan C acordado con R1/R4).
- **Archivos:** `topology_service.py`; `test_topology.py`;
  `NetEnforcer_Dashboard.html`; bitácora. En QA: reinicio `netenforcer-api`.
- **Notas:** `MERAKI_MODO=api` ya estaba en `.env` de sandbox; faltaba la lógica
  en el servicio (se había perdido al restaurar topo HA).

### 2026-10-25 — Motor QA: extract+diff de todo el perímetro + MX
- **Fase:** 3–4 — Motor core / Diff Engine
- **Qué:** El registry QA ahora incluye `isp1`/`isp2` (FRR/BGP) además de
  r1–r4, fw1, fwa/fwb y `meraki`. Foto SoT `frr/isp{1,2}.conf`. Filtro
  `MERAKI_ORG_ID` en `collect_snapshot`. Pipeline en sandbox: 10/10 sync;
  hijos Meraki (2×MX100 + 2×MS120) sync.
- **Por qué:** cubrir todos los equipos QA con SoT (incl. MX vía API) contra
  la SoT de `qa/sot`.
- **Archivos:** `sot_registry.py`; `hosts.yaml`; `meraki.py`; `pipeline/run.py`;
  `service.py`; `frr/isp1.conf`; `frr/isp2.conf`; `README` SoT; tests;
  bitácora. Desplegado en sandbox.
- **Notas:** `acc*` son Alpine sin config FRR/iptables → fuera de SoT.
  `isp*.conf` persistidos en Git: commit `fe1ad87` en rama `qa/sot`.

### 2026-10-25 — Mensaje a Giovanni (R4): avance motor QA
- **Fase:** 7 — Coordinación
- **Qué:** Mensaje 6 en `Giovanni_R4.md` (estado `nuevo`): resumen de
  extract/diff QA vs `qa/sot`, modo API Meraki, foto isp, MX/MS sync.
- **Por qué:** dejar a R4 el estado de sandbox antes del cierre / 30-10.
- **Archivos:** `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-26 — Motor: switches de acceso L2 en QA y nombre "AFP UNO" en el dashboard (R4)
- **Fase:** 7 — Testing (QA; PRD sin cambios)
- **Qué:** El motor supervisa los switches de acceso de la topología de alta disponibilidad (HA =
  High Availability) de QA (Quality Assurance, `netenforcer-sandbox`): acc1–acc3 y
  `sw-transito-aaa`. Tipo nuevo `l2switch` (L2 = capa 2, enlace): `L2SwitchExtractor` lee
  `/sys/class/net` del bridge Linux por `docker exec` y deja una línea por dato (`bridge br0 member
  eth1`, `interface eth1 admin up`). Severidad alta si un puerto sale del bridge, se apaga o cambia
  su IP; media para parámetros del bridge, MTU (Maximum Transmission Unit) y hostname. Grupo de
  inventario `l2switch`, registro de QA con los 4 switches y 15 pruebas nuevas. La SoT (Source of
  Truth) de los switches va en `l2/` de la rama `qa/sot`. En el dashboard, "Sitio Duoc" pasa a
  "AFP UNO" (NOC, topología y README). Mensaje 6 de Cristian marcado `leído`.
- **Por qué:** el alcance del proyecto son los equipos de la infraestructura de red (routers,
  switches y firewalls; Guía del Estudiante Fase 1, objetivo específico 2). RADIUS y syslog son
  servidores de apoyo y quedan fuera del drift; del módulo AAA (Authentication, Authorization and
  Accounting) se supervisan fw1 y `sw-transito-aaa`. El sitio Meraki está en AFP UNO, no en Duoc.
- **Archivos:** `extractor/l2switch.py`, `extractor/runner.py`, `config/sot_registry.py`,
  `diff_engine/normalize.py`, `diff_engine/classify.py`, `sot/promote.py`, `dashboard/service.py`,
  `config/inventory/hosts.yaml` y `groups.yaml`, `tests/diff_engine/test_l2switch.py`,
  `tests/test_sot_registry.py`, `11_Diseño_Dashboard/NetEnforcer_Dashboard.html` y `README.md`,
  `dashboard-frontend/public/topologia.html`, `Mensajes_Equipo/Giovanni_R4.md`, bitácora.
- **Notas:** probado en QA con los equipos reales (extract de los 4 switches y SoT generada con
  el mismo código). En QA también se instaló el código de `main` (PR #10 y #17) y el
  `deploy-lab-merged-ec2.sh` de `main` como script de arranque: el arranque del 26-10 había
  fallado porque el script instalado era el canónico (r1–r4 + sw1) y no cargaba FRR en la
  topología HA. Tras el arranque: 0 drift en los 10 equipos, OSPF y BGP arriba. `NetEnforcer_Duoc`
  se mantiene: es el nombre real de la red en Meraki.

### 2026-10-26 — Informes de etapas validados por el docente, en el repositorio (R4)
- **Fase:** 7 — Documentación
- **Qué:** Se publican en `01_Documentacion/Informes_Etapas/` los entregables de cada etapa ya
  validados por el docente: Guía del Estudiante Fase 1 (V6, PDF), presentación Etapa 1 (V3, PPTX
  y PDF), Preinforme Fase 2 (v3, DOCX y PDF), el formato oficial `Formato Informe Proyecto
  Capstone 2026.docx` y el formato de la presentación final (Etapa 3).
- **Por qué:** que todo el equipo los tenga al actualizar su repositorio. El Informe Final se
  arma sobre el Preinforme v3 (sin cambiar lo ya aprobado) y respeta el formato oficial.
- **Archivos:** `01_Documentacion/Informes_Etapas/` (7 archivos); bitácora.
- **Notas:** pendientes antes del Informe Final: correcciones menores del TeamWork y de la carta
  Gantt. Documentos revisados sin datos sensibles (sin IP públicas ni secretos).

### 2026-10-26 — CI: umbral de cobertura obligatorio y núcleo del motor al 100 % (R4)
- **Fase:** 7 — Testing (endurecimiento de la CI)
- **Qué:** La integración continua (CI = Continuous Integration) falla si la cobertura total de
  pruebas baja del 80 % (`--cov-fail-under=80` en `pyproject.toml`, aplica igual en local). El
  núcleo del motor (`diff_engine/classify.py` y `normalize.py`) queda con cobertura del 100 %: 19
  pruebas nuevas para todas las ramas de severidad por tipo de equipo y los casos borde de la
  normalización. Total: 160 pruebas, cobertura del 82 %. Nuevo `06_CI_CD/README.md` con la
  estrategia de pruebas: qué verifica la CI, metas de cobertura y qué se valida en QA.
- **Por qué:** antes la cobertura solo se informaba; un cambio sin pruebas podía bajarla sin que
  la CI lo detectara. El preinforme compromete una cobertura mínima como tarea de R4. El 100 % se
  exige donde se decide la desviación y su severidad; la extracción contra equipos reales no se
  prueba en la CI (sin datos reales por regla) y se valida con las pruebas de drift en QA.
- **Archivos:** `03_Codigo_Fuente/pyproject.toml`,
  `03_Codigo_Fuente/tests/diff_engine/test_nucleo_severidad_normalizacion.py`,
  `06_CI_CD/README.md`, bitácora.
- **Notas:** probado en local que el umbral falla con cobertura insuficiente (exit 1).

### 2026-10-26 — Borrador v4 del Informe Completo Etapa 2, para revisión del equipo (R4)
- **Fase:** 7 — Documentación
- **Qué:** Se publica en `01_Documentacion/Informe_Final/` el borrador v4 del Informe Completo
  de la Etapa 2, armado sobre el Preinforme v3 aprobado y con el formato oficial. Agrega la
  implementación (topología, plan de direccionamiento IP (Internet Protocol), requerimientos,
  desarrollo y resultados), los recursos y costos, la conclusión, la bibliografía y los anexos.
- **Por qué:** que todo el equipo lo revise y aporte antes de la entrega del 18–19/11.
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v4_borrador.docx`;
  `Mensajes_Equipo/` (Constanza, Cristian e Isidora); bitácora.
- **Notas:** es un borrador y se seguirá ajustando. Pendientes marcados en el texto: fichas
  técnicas (datasheets), capturas del dashboard NOC (Network Operations Center) y horas por
  integrante; además, el catálogo de drift y las métricas (hito M4, 20/11). Sin datos sensibles.

### 2026-10-26 — Línea base Meraki aplicada y pruebas de drift con reversión en QA (R4)
- **Fase:** 7 — Testing (y línea base de seguridad)
- **Qué:** (1) Línea base del sitio Meraki como estado deseado (`linea_base_meraki.yaml`): VLAN
  por función en 10.40.0.0/16 (usuarios, voz, servidores, Wi-Fi corporativo, invitados e IoT),
  firewall L3 con segmentación y denegación explícita, bloqueo L7 (P2P, intercambio de archivos
  web y administración remota), 10 alertas, puertos sin uso apagados y perfiles de puerto en los
  MS120. Etapas A y B aplicadas desde la consola R4 (opción 5 → m) con respaldo, vigilancia y
  reversión automática; etapa C (DHCP guard y control de tormentas) pendiente. (2) El extractor
  Meraki ahora lee L7, puertos del MX, STP y puertos de los switches, y cada MX y MS del NOC
  (Network Operations Center) tiene su propio diff. (3) Opción 9 de la consola: catálogo de 21
  pruebas de drift (`drift_qa.yaml`) con referencia MITRE ATT&CK, MANRS (Mutually Agreed Norms
  for Routing Security) o normativa, inyección, espera en el NOC, reversión y métricas.
- **Por qué:** cumplir la línea base en todos los equipos (no solo AWS) y medir la detección con
  evidencia. Antes los switches Meraki solo se comparaban por existencia: un cambio de puerto no
  se veía.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/{extractor/meraki.py, diff_engine/classify.py,
  diff_engine/meraki_devices.py, dashboard/service.py}` y pruebas; `07_Pruebas/Consola_R4/`;
  `07_Pruebas/Linea_Base_Seguridad/meraki/`; `07_Pruebas/Casos_Prueba/drift_qa.yaml`;
  `PROMPT_MAESTRO.md`; `Mensajes_Equipo/`; bitácora.
- **Notas:** QA: 17 escenarios del lab, 14/14 detectados, 0 falsos positivos, detección de 6,4 s en
  promedio (pipeline forzado) y restauración de 6,9 s; 18/18 en sync al final. SoT de Meraki en
  `qa/sot` (`1f87dba`). Faltan los 4 escenarios Meraki y la medición con el cron (≤ 5 min). PRD
  no se tocó.

### 2026-10-26 — Dashboard: MX/Perimetral heredan drift de red; cambios en rojo
- **Fase:** 5 — Alertas + UI
- **Qué:** Hijos Meraki (`meraki-<serial>`) heredan drift de red compartida (VLAN, etc.)
  sin mezclar puertos de otros equipos. Diff UI: altas y bajas en el mismo rojo.
  Mockup `11_Diseño_Dashboard` también en `qa/sot` (`b458f84`).
- **Por qué:** la VLAN 66 de prueba no se veía en MX/MS; solo en host `meraki`.
- **Archivos:** `dashboard/service.py`; `NetEnforcer_Dashboard.html`; `App.jsx`; tests.
- **Notas:** commit en `main` local tras sync con `origin/main` (`20c04d8`).

### 2026-10-27 — Mensaje 14 a Cristian: ID de Meraki por defecto antes de eliminar la org antigua
- **Fase:** 7 — Testing + cierre
- **Qué:** Mensaje 14 en `Cristian_R2.md`. Isidora eliminará la org antigua de Meraki `DuocUC`
  (1795736), que ya no tiene redes, equipos ni licencias. Se pide a Cristian cambiar los valores
  por defecto de la org y la red antigua (`N_3893924827815219885`) por los de `Net_EnforcerDuoc_2`
  (1799265, `L_3893924827815216515`) en `main.py` (`meraki-remote-ip`) y en
  `actualizar-ip-peer-meraki-ec2.sh`. Se informa que el cierre por inactividad del panel Meraki
  se mantiene en 30 minutos. Se pide además corregir el formato `black` de
  `dashboard/service.py`, que dejó en rojo la CI (Continuous Integration) de `main` desde `ed442c5`.
- **Por qué:** al desaparecer la org antigua, los comandos que usen el valor por defecto fallarán;
  además, el panel abría a veces en la org antigua y generaba confusión. Los 30 minutos cumplen
  NIST (National Institute of Standards and Technology) SP 800-63B, nivel AAL2 (Authenticator
  Assurance Level 2), que pide un máximo de 1 hora.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`; bitácora.
- **Notas:** la org antigua tiene 4 administradores (2 sin 2FA = Two-Factor Authentication); el
  aviso a Isidora va por WhatsApp.

### 2026-10-27 — Meraki: WAN por DHCP, AP de laboratorio, Wi-Fi de prueba aislado y línea base v1.1
- **Fase:** 7 — Testing + cierre
- **Qué:** cambios en Meraki con respaldo y reversión (PRD no se tocó): org antigua `DuocUC`
  eliminada (Isidora); nombres de los MX corregidos (`MX100_PRIMARIO` / `MX100_RESPALDO`); WAN1
  de los dos MX a DHCP (Dynamic Host Configuration Protocol) y WAN2 desactivada (un solo ISP =
  Internet Service Provider); 2 AP (Access Point) MR42 `NE-LAB-AP1-P1` y `NE-LAB-AP2-P2` en el
  puerto 2 de cada switch; Wi-Fi de prueba `NE-LAB-PRUEBA` (SSID = Service Set Identifier)
  oculto, solo 5 GHz, VLAN 40, DHCP solo para los equipos autorizados y apagado fuera de las
  pruebas. Línea base Meraki v1.1 (`linea_base_meraki.yaml`) con el puerto 2 encendido y las
  reservas de la VLAN 40; mensaje al equipo en los tres buzones.
- **Por qué:** la alerta "Bad IPv4 assignment" venía de una IP fija antigua en la nube; el piloto
  necesita probar Wi-Fi sin interferir con las redes de AFP UNO. La línea base v1.1 evita que la
  consola R4 revierta estos cambios.
- **Archivos:** `07_Pruebas/Linea_Base_Seguridad/meraki/linea_base_meraki.yaml`;
  `09_Planificacion/Mensajes_Equipo/{Isidora_R3,Constanza_R1,Cristian_R2}.md`; bitácora.
- **Notas:** pruebas de Isidora: conexión de notebook y iPhone con IP fija, Internet ~279/130 Mbps,
  sin acceso a la red de gestión (bloqueado en el AP) y alcance hasta su puesto. Línea base v1.1
  contra el Meraki real: 0 brechas en las etapas A y B. "Device firmware mismatch" queda como
  aviso esperado (MX100 limitado a MX 18.1; fin de soporte 01/02/2027). Cristian actualiza la SoT
  (Source of Truth) de QA con la foto de Meraki cuando esto esté en `main`.

### 2026-10-27 — Auditoría: riesgos aceptados, firmware real de los MX y fin de soporte
- **Fase:** 7 — Testing + cierre
- **Qué:** (1) estado nuevo `riesgo_aceptado` con `riesgos_aceptados.yaml` (justificación,
  compensación, aprobación y fecha de revisión; al vencer vuelve a ser falla). Aceptados: MRK-01
  licencia en gracia, MRK-08 y MRK-22 (MX100 limitado a MX 18.1) y MRK-23 de MX100 y MR42.
  (2) MRK-08 ahora compara la versión que corre cada MX, no solo la configurada en la red.
  (3) Control nuevo MRK-23: fin de soporte por modelo (MX100, MR42 y MS120-24). (4) MRK-09 da
  "cumple" con una regla "deny any → any" antes de la regla por defecto de Meraki.
- **Por qué:** el hardware del laboratorio no se puede cambiar y sus fallas no deben ocultarse ni
  generar mensajes de corrección imposibles; MRK-08 daba un "OK" falso (la red en MX 26.1, los
  equipos en 18.1) y MRK-09 un falso positivo (la línea base ya tiene denegación explícita).
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/{auditoria.py, riesgos_aceptados.yaml, README.md}`,
  `ne_auditoria/{modelo.py, riesgos.py, reglas.py, informe.py}`, `tests/test_riesgos.py`;
  bitácora.
- **Notas:** 54 pruebas OK. Corrida real de Meraki (solo lectura): 5 riesgos aceptados, MRK-09
  cumple; quedan 3 fallas (MRK-13 sin syslog en los MX, MRK-07 y MRK-12). Informe fuera de Git.

### 2026-10-27 — Dashboard: proyección SoT por equipo Meraki (híbrido escalable)
- **Fase:** 5 — Alertas + UI
- **Qué:** Un solo archivo SoT de red Meraki en Git; cada hijo `meraki-<serial>` expone
  `sotLines` / `runningLines` (red compartida + config propia) y diff LCS entre esas
  proyecciones. Pestaña Source of Truth del mockup NOC lee `sotLines` (ya no reconstruye
  quitando `added` del diff). Roles MR/MS/MX por modelo.
- **Por qué:** ver la baseline aprobada por MX/MS al escalar equipos sin partir la SoT en
  N archivos; VLAN marca a todos, puerto solo al dueño.
- **Archivos:** `diff_engine/meraki_devices.py`, `dashboard/{service,api}.py`,
  `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`, tests dashboard/diff_engine; bitácora.
- **Notas:** 14 pruebas OK. Commit `05f8060` en `main`; desplegado en sandbox QA
  (API + `/noc/index.html`). Smoke: hijo MS con `sotLines` propias y sin serial del otro MS.

---


### 2026-10-27 — SoT QA: promote baseline extracts (ticket QA-BASELINE-20261027)
- **Fase:** 4/5 — Diff + UI / QA
- **Qué:** Promote de extracts actuales (lab HA + Meraki) a `04_Source_of_Truth` y push
  a `origin/qa/sot` (`3e7d3dc`). Meraki incorpora VLAN 66, APs, renombres MX y puertos.
- **Por qué:** alinear SoT con el estado real del lab para dejar el NOC en sync y seguir
  midiendo solo drift nuevo.
- **Archivos:** `fw/*.rules`, `fw1`, `l2/*`, `meraki/netenforcer_duoc.txt` en rama `qa/sot`.
- **Notas:** FRR ya estaba alineado (sin diff). Disco QA + GitHub `qa/sot` sincronizados.

### 2026-10-27 — Topología: cables ya no se pintan rojos por drift del nodo
- **Fase:** 5 — Alertas + UI
- **Qué:** Se eliminó la clase `to-drift` del mockup NOC. Un cable solo queda rojo/ámbar
  por `state` real del enlace (`down`/`degraded` vía iface/OSPF/BGP); el drift sigue
  solo en el nodo (glow + tag DRIFT).
- **Por qué:** un `shutdown` de FRR en una sola iface (p. ej. r2 eth1) marcaba en rojo
  todos los cables del equipo y confundía caída L2 con desviación de config.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`; HTML servido en
  sandbox QA (`/var/www/netenforcer-dashboard/`).
- **Notas:** Verificado en lab: solo eth1 DOWN; API ya reportaba el resto `up`.
  Commit `d4ee21c` en `main`; desplegado en sandbox QA (`index.html` + `/noc/`).

### 2026-10-27 — Aviso de equipo: reescritura de `main` (respuesta a auditoría)
- **Fase:** 7 — Testing + cierre / gobierno Git
- **Qué:** Mensajes nuevos en buzones R1/R3/R4 avisando el force-push de `main`
  (alinear clones/ramas; no push/merge con historial viejo). Se confirma: 0
  trailers Cursor en `origin/main`; quedan 12 `Co-authored-by` de Claude
  (Anthropic). Evidencia para GH-01 (main sin protección) en reunión 30/10.
- **Por qué:** la auditoría señaló que faltó el aviso en buzón y el impacto en
  ramas (p. ej. PR #22 / `r3/*`).
- **Archivos:** `Mensajes_Equipo/{Constanza_R1,Isidora_R3,Giovanni_R4}.md`; bitácora.
- **Notas:** WhatsApp al grupo lo envía Cristian. No se hace un segundo rewrite
  de los trailers Claude sin acuerdo del equipo.

### 2026-10-27 — db-sot: Postgres historial de promotes detrás de fw1 (QA HA)
- **Fase:** 4/5 — SoT + lab QA
- **Qué:** Nodo Containerlab `db-sot` (Postgres 16) enlazado a `fw1:eth5`
  (`10.2.50.10`, mgmt `172.20.20.42`). Tabla `sot_promote_events`. El motor
  registra cada `sot promote` si `SOT_HISTORY_DSN` está en `.env` (best-effort;
  no tumba el promote). CLI `netenforcer sot history`. Git sigue siendo la SoT.
- **Por qué:** auditoría/versionado operativo de promotes sin sustituir GitOps.
- **Archivos:** `propuesta_ha/{lab.clab.yml,netns-addr.conf,fw/fw1.rules,db-sot/}`;
  `sot/history_db.py`, `promote.py`, `settings.py`, `main.py`, `requirements.txt`,
  `.env.example`, tests `tests/sot/test_history_db.py`; bitácora.
- **Notas:** Despliegue en sandbox = redeploy HA + mkdir data + DSN en `.env`.
  Password de imagen lab-only; cambiar en EC2. Commit `32eae35`; en QA:
  contenedor `clab-netenforcer-dev-db-sot`, IPs `fw1 eth5` / `10.2.50.10`,
  FORWARD 5432, `SOT_HISTORY_DSN` en `.env`, API reiniciada. El redeploy
  reinicia el lab (se pierde estado demo tipo shutdown en r2).

### 2026-10-27 — Mensaje 16 a Cristian: regla de Git para Cursor y protección de main
- **Fase:** 7 — Testing + cierre
- **Qué:** Mensaje 16 en `Cristian_R2.md` con la regla propuesta `.cursor/rules/git-flujo-equipo.mdc`
  (nada de commit ni push directo a `main`, nada de reescribir historia publicada ni force push en
  `main` o `qa/sot`, mostrar y confirmar antes de cada push, sin atribución de IA) y la propuesta de
  activar la protección de `main` el 30/10 (PR obligatoria, push forzado bloqueado; cierra GH-01).
  Mensaje 7 de Cristian (aviso del force-push) marcado como leído.
- **Por qué:** el 27/10 hubo 7 push directos a `main` sin PR y un push forzado a `main` y `qa/sot`
  que dejó sin relación con `main` las copias y ramas del equipo; las reglas de Cursor no lo
  prohibían y `main` no tiene protección.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Cristian_R2,Giovanni_R4}.md`; bitácora.
- **Notas:** `r4/giovanni` se alineó con la historia nueva (respaldo local en
  `Local_NoGit/R4/respaldos/`) y se sube con `--force-with-lease` por única vez, solo en esa rama.

### 2026-10-27 — Boot QA: topología siempre con db-sot (fw1:eth5)
- **Fase:** 2/5 — Lab + UI
- **Qué:** `lab-boot-redeploy-ec2.sh` re-copia `propuesta_ha/lab.clab.yml`
  (con `db-sot`) a `lab.clab.yml` / `.ha2` en cada arranque; crea volumen
  `db-sot/data`. Dashboard: nodo/enlace fijos (`topology_service` + `HA_LAYOUT`,
  subred `10.2.50.0/24`).
- **Por qué:** el módulo AAA debe iniciarse siempre como en el diagrama
  (host-aaa, fw1, db-sot, radius, syslog, sw-transito-aaa).
- **Archivos:** `lab-boot-redeploy-ec2.sh`, `deploy-lab-merged-ec2.sh`,
  `topology_service.py`, `NetEnforcer_Dashboard.html`; bitácora.
- **Notas:** Commit `1e14af2`.

### 2026-10-27 — Dashboard Meraki: cables por LLDP (API), no por alfabeto
- **Fase:** 5 — Alertas + UI
- **Qué:** El extractor Meraki guarda `link_layers` (`/networks/.../topology/linkLayer`).
  `topology_service` arma enlaces `source=lldp` entre `meraki-<serial>`; el dashboard
  (`NetEnforcer_Dashboard.html`) usa esos padres (MX→MS→MR) y solo cae al índice
  alfabético si no hay LLDP. Desplegado en sandbox QA (`index.html` + extract fresco).
- **Por qué:** el sitio AFP UNO dibujaba AP/MS colgando del MX equivocado; la API
  muestra PRIMARIO↔Perimetral 1 y RESPALDO↔Perimetral 2 (APs en el MS).
- **Archivos:** `extractor/meraki.py`, `dashboard/topology_service.py`,
  `NetEnforcer_Dashboard.html`, tests Meraki/topology; bitácora.
- **Notas:** `link_layers` queda fuera de `_config_view` (no genera drift). En QA:
  6 links LLDP + 2 WAN MX. Recargar el dashboard (cache pos `ne-topo-pos-v9`).

### 2026-10-27 — Marco AFP UNO · Meraki cubre ISP + MX + MS + AP
- **Fase:** 5 — UI
- **Qué:** `fitMerakiSiteZone()` recalcula el recuadro `site` al bbox de Router ISP y
  todos los `meraki-*` (padding título/SYNC). Zona por defecto más alta.
- **Por qué:** con LLDP los AP quedaban bajo el marco fijo y fuera del sitio.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`; bitácora.
- **Notas:** publicado en sandbox QA (`/var/www/.../index.html`).

### 2026-10-27 — Fix chip CONECTANDO… (HA_KIND + loading)
- **Fase:** 5 — UI
- **Qué:** `HA_KIND` pasa al scope de módulo (lo usaba `addLabNodes` tras
  `applyHaLayout` y lanzaba `ReferenceError`). `refreshAll` con `try/finally` para
  no dejar `live.loading` trabado ni `lastOk` en null.
- **Por qué:** el lab HA disparaba el error; el chip quedaba en CONECTANDO… con
  datos ya cargados (27 equipos).
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`; bitácora.
- **Notas:** desplegado en sandbox QA.

### 2026-10-28 — QA: re-publicar dashboard sin `to-drift` en cables
- **Fase:** 5 — UI
- **Qué:** El `index.html` de sandbox aún tenía `to-drift` (pinta en rojo todos
  los cables de un nodo en drift). Se republicó el HTML local (sin esa clase).
- **Por qué:** con `shutdown` solo en r4 eth2, el diagrama mostraba varios cables
  de r4 en rojo aunque la API solo reportaba `r3-r4` down.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html` →
  `/var/www/netenforcer-dashboard/index.html`; bitácora.
- **Notas:** Ctrl+F5 en el navegador. Drift de config = badge r4; cable rojo =
  solo enlace L2/OSPF caído (eth2 r3↔r4).

### 2026-10-28 — Topología: marcas de enlace uniformes (eth + subred)
- **Fase:** 5 — UI
- **Qué:** Las etiquetas de interfaz/subred dejan de “buscar hueco libre” (podían
  pegarse a otro cable) y se anclan en fracciones fijas del trazo (20% / 50% / 80%).
- **Por qué:** las marcas no se veían iguales en todos los enlaces y confundían
  qué eth pertenecía a qué cable (p. ej. eth2 cerca de acc3).
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`; bitácora.
- **Notas:** desplegado en sandbox QA.

### 2026-10-28 — Dashboard: botones drift siempre visibles
- **Fase:** 5 — UI
- **Qué:** En la ficha del equipo con drift, «Marcar como revisada» y «Exportar
  evidencia» quedan siempre visibles. Tras ack el primero pasa a «Quitar marca
  de revisada» (toggle); `acknowledge`/`unacknowledge` llaman a `render()`.
- **Por qué:** los botones «se perdían» al marcar revisada (`status!==nuevo`
  ocultaba el botón) o tras refrescos sin re-render.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html` →
  `/var/www/netenforcer-dashboard/index.html` (sandbox); bitácora.
- **Notas:** Ctrl+F5. Solo aparecen con `status===drift`.

### 2026-10-28 — Dashboard: restaurar Actualizar SoT + Rollback
- **Fase:** 5–6 — UI / remediación
- **Qué:** Se re-mergeó el HTML de diseño con el bak QA que tenía los modales
  y botones **Actualizar SoT** / **Rollback**. Los 4 botones quedan en la
  cabecera del equipo (SoT, Rollback, revisar, exportar).
- **Por qué:** al republicar solo el HTML de `11_Diseño_Dashboard/` se perdían
  las acciones (espacio vacío a la izquierda de Marcar/Exportar).
- **Archivos:** `merge-dashboard-actions.py` + patch en EC2;
  `11_Diseño_Dashboard/NetEnforcer_Dashboard.html` sincronizado con el merge;
  `/var/www/netenforcer-dashboard/index.html`; bitácora.
- **Notas:** Ctrl+F5 en ficha r4. No volver a desplegar el diseño sin pasar
  por el merge de acciones.

### 2026-10-28 — Dashboard: 4 botones cabecera mismo tamaño
- **Fase:** 5 — UI
- **Qué:** Revisar y Exportar pasan a `btn-icon` 36×36 (como Rollback/SoT);
  el nombre queda en tooltip.
- **Por qué:** la fila de acciones tenía anchos distintos.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html` → sandbox www;
  bitácora.
- **Notas:** Ctrl+F5.

### 2026-10-28 — db-sot: expediente PMBOK (rollback + promote)
- **Fase:** 6 — Remediación / control de cambios
- **Qué:** Tabla `change_control_events` (promote|rollback) con operador, nota,
  ticket, diff revisado, verificación y `audit_id`. El botón Rollback registra
  el expediente tras aplicar; promote también dual-write. Best-effort si la BD
  no responde.
- **Por qué:** enmarcar NetEnforcer en control de cambios (PMBOK): cada decisión
  queda archivada sin sustituir Git como SoT.
- **Archivos:** `db-sot/init/02_change_control.sql`; `sot/history_db.py`;
  `dashboard/actions.py`; `sot/promote.py`; tests; READMEs; bitácora.
- **Notas:** migrar volúmenes existentes con `02_change_control.sql`.

### 2026-10-28 — Rollback: extract inmediato para refrescar dashboard
- **Fase:** 6 — Remediación
- **Qué:** Tras rollback se guarda `{host}_{stamp}.txt` en `extracted_configs`
  (antes solo verificaba en memoria). El front espera `refreshAll` +
  `ensureDetail` post-acción.
- **Por qué:** el dashboard lee el extract en disco; sin archivo nuevo seguía
  mostrando drift hasta el siguiente ciclo del pipeline (~1 min).
- **Archivos:** `remediacion/rollback.py`; `NetEnforcer_Dashboard.html`; bitácora.
- **Notas:** el rollback de Cristian en r4 sí aplicó (BD `sync`, eth2 sin
  shutdown); el lag era solo de UI/extract.

### 2026-10-28 — Mensajes al equipo: avance QA 28/10 (R1/R3/R4)
- **Fase:** 5–6 — Coordinación
- **Qué:** Buzones con resumen por rol: Constanza Msg 12 (infra/db-sot),
  Isidora Msg 14 (UI/acciones/LLDP), Giovanni Msg 8 (PMBOK/tests/main).
- **Por qué:** informar avance LLDP, rollback, expediente `change_control_events`
  y commit `a3d0418` desplegado en sandbox.
- **Archivos:** `Mensajes_Equipo/Constanza_R1.md`, `Isidora_R3.md`,
  `Giovanni_R4.md`; bitácora.

### 2026-10-28 — T4 aparcada: atribución por línea = próxima sesión
- **Fase:** 5 — Atribución / API
- **Qué:** En `TAREAS_R2_Cristian.md`, T4 queda como tarea activa de la
  próxima sesión (API `changes[]` por línea de drift).
- **Por qué:** cerrar la sesión de hoy sin perder el hilo del backlog R2.
- **Archivos:** `09_Planificacion/TAREAS_R2_Cristian.md`; bitácora.

### 2026-10-28 — Meraki AP: solo Online/Offline (sin SoT)
- **Fase:** 5 — Motor / dashboard
- **Qué:** Los AP (MR/CW) dejan de compararse contra la SoT y de generar
  drift. El extract guarda `status` de la API; el hijo muestra `online` /
  `offline`. Las líneas `device` de AP se omiten del diff de red.
- **Por qué:** los AP de laboratorio no se versionan en Git; solo importa
  presencia en la red Meraki.
- **Archivos:** `meraki_devices.py`, `extractor/meraki.py`, `dashboard/service.py`,
  `topology_service.py`, dashboard HTML, tests; bitácora.
- **Notas:** hace falta un extract Meraki fresco en QA para ver Online real.

### 2026-10-28 — Chip topología AP: ONLINE/OFFLINE (no «SIN SoT»)
- **Fase:** 5 — UI
- **Qué:** `tTag()` mapea `online`→ONLINE y `offline`→OFFLINE; el chip bajo
  NE-LAB-AP* ya no cae al default «SIN SoT».
- **Por qué:** el motor ya devolvía offline, pero el dibujo no conocía esas clases.
- **Archivos:** `NetEnforcer_Dashboard.html`; `topology_service.py`; bitácora.

### 2026-10-28 — Rollback Meraki MS (hijos `meraki-<serial>`)
- **Fase:** 6 — Remediación
- **Qué:** El rollback acepta ids de topología `meraki-<serial>` mapeándolos a
  la SoT canónica `meraki`. Aplica por Dashboard API los `switch-port` MS
  divergentes (p. ej. re-enable puerto 2 de Perimetral 1) y refresca el extract.
- **Por qué:** el modal de Perimetral 1 fallaba con «sin entrada SoT» y además
  `kind=meraki` no tenía apply (solo FRR/iptables).
- **Archivos:** `remediacion/meraki_rollback.py`, `remediacion/rollback.py`,
  `extractor/meraki.py` (`put`), `dashboard/actions.py`, tests remediación;
  deploy QA; bitácora.
- **Notas:** fuera de alcance aún: firewall L3/L7 y `mx-port` del appliance.

### 2026-10-28 — Post-rollback: pipeline extract+diff de todos
- **Fase:** 6 — Remediación
- **Qué:** Tras un rollback exitoso, `apply_rollback` corre `run_pipeline`
  (extract + diff, sin atribución) de todos los hosts monitoreados y devuelve
  el resumen en la respuesta API; la verificación del equipo usa ese extract.
- **Por qué:** el dashboard debe reflejar el estado global, no solo el host
  remedado (Meraki + FRR/fw/acc).
- **Archivos:** `dashboard/actions.py`, `pipeline/run.py`,
  `meraki_rollback.py` (sin pull duplicado), tests; bitácora.

### 2026-10-28 — Cierre sesión: commit/push, mensajes equipo, apagado QA
- **Fase:** 5–6 / cierre
- **Qué:** Respaldo Git (`main` + GitHub), mensajes Constanza 13 / Isidora 15 /
  Giovanni 9 (AP + rollback Meraki + post-pipeline), sync código QA y apagado
  de `netenforcer-sandbox` (lab ya stopped).
- **Por qué:** cierre de jornada con respaldo y crédito AWS.
- **Archivos:** `Mensajes_Equipo/*`; bitácora; push `main`.

### 2026-10-28 — Lab boot: no matar daemons FRR ya vivos
- **Fase:** 2 / infra lab
- **Qué:** `deploy-lab-merged-ec2.sh` deja de hacer `pkill`+restart incondicional
  de ospfd/bgpd/vrrpd; solo arranca lo que falta y espera zebra del entrypoint.
  `lab-boot` cuenta OSPF solo en nodos presentes (HA sin sw1). Mismo criterio en
  `fix-merged-lab-ec2.sh`. Opt-in `FORCE_RESTART_FRR=1` para debug.
- **Por qué:** tras boot de sandbox, el lab-boot fallaba con pid-lock/segfault y
  dejaba r1–r4 sin OSPF aunque los contenedores estuvieran up.
- **Archivos:** `deploy-lab-merged-ec2.sh`, `lab-boot-redeploy-ec2.sh`,
  `fix-merged-lab-ec2.sh`; bitácora.

### 2026-10-28 — Regla Cursor: flujo Git por PR (sin push a main)
- **Fase:** proceso / equipo
- **Qué:** `.cursor/rules/git-flujo-equipo.mdc` (`alwaysApply`): ramas
  `r2/<tema>`, entrada a `main` solo por PR; prohibido force/rebase/amend sobre
  historia publicada; confirmación antes de push; alinea con `no-cursor-coauthor`.
- **Por qué:** formalizar el acuerdo del equipo (GH-01 / Msg Giovanni) y dejar
  de empujar directo a `main` como en cierres QA recientes.
- **Archivos:** `.cursor/rules/git-flujo-equipo.mdc`; bitácora.

### 2026-10-28 — Cold boot QA: pidfile FRR (pgrep engañaba al deploy)
- **Fase:** 2 / infra lab
- **Qué:** Tras stop/start sandbox el lab-boot volvió a fallar: `pgrep -x zebra`
  no veía el daemon, el script relanzaba zebra → pid-lock → `set -e` abortaba
  antes de `vtysh -b`/iptables. Detección por `/var/run/frr/<daemon>.pid` y
  arranques con aviso (no fallan el deploy).
- **Por qué:** cold-boot test demostró que el fix anterior no bastaba.
- **Archivos:** `deploy-lab-merged-ec2.sh`, `fix-merged-lab-ec2.sh`; bitácora.

### 2026-10-28 — SoT QA fw1: FORWARD db-sot (eth5/TCP 5432)
- **Fase:** 4 / Diff + SoT QA
- **Qué:** Tras lab-boot OK (OSPF Full=12) quedaba `fw1: drift changes=3`:
  reglas FORWARD a `10.2.50.10:5432` y return path eth5→eth2 presentes en el
  equipo (lab-boot / `lab/sot/fw`) pero ausentes en `qa/sot` `fw1.rules`.
  Se añadieron a la SoT QA y se sincronizó en sandbox.
- **Por qué:** el nodo `db-sot` es parte del diseño HA; el diff no debe marcar
  esas reglas como drift residual tras un boot limpio.
- **Archivos:** `04_Source_of_Truth/fw1/fw1.rules` (rama `qa/sot`); bitácora.

### 2026-10-28 — Mensajes equipo: QA listo + luz verde auditoría R4
- **Fase:** coordinación / planificacion
- **Qué:** Buzones actualizados tras baseline QA (lab-boot pidfile, SoT fw1
  db-sot, sandbox ON, pipeline sin drift). Msg 14 Constanza, Msg 16 Isidora,
  Msg 10 Giovanni (puede iniciar auditorías), Msg 17 Cristian (checklist).
- **Por qué:** Giovanni necesita luz verde explícita; el resto del equipo debe
  saber que sandbox queda provisionada y no apagarla a mitad de auditoría.
- **Archivos:** `Mensajes_Equipo/{Constanza_R1,Isidora_R3,Giovanni_R4,Cristian_R2}.md`;
  bitácora.

### 2026-10-28 — CI en verde: formato, pruebas al día y cobertura sobre 80 %
- **Fase:** Fase 7 — Testing (endurecimiento de la Integración Continua, CI = Continuous Integration)
- **Qué:** `main` tenía la CI en rojo desde el 28/10 en la mañana (PR #27–#29
  fusionadas así). Se aplicó Black en 8 archivos (solo formato), se agregó
  `.flake8` con E203 ignorado (compatibilidad con Black), se borraron 3
  importaciones sin uso, se actualizaron 2 pruebas (topología con db-sot y
  respuesta simulada de Meraki `devices/statuses`) y se sumaron 28 pruebas
  para rollback y acciones del dashboard. Cobertura: 77,9 % → 82,8 %
  (219 pruebas OK).
- **Por qué:** el umbral acordado es 80 %; ninguna PR debe fusionarse con la
  CI en rojo. No se cambió la lógica del código.
- **Archivos:** `03_Codigo_Fuente/.flake8`, `src/netenforcer/{dashboard/actions,
  extractor/meraki,remediacion/rollback,remediacion/meraki_rollback}.py`
  (formato), `tests/` (2 actualizadas, 2 archivos nuevos); bitácora.

### 2026-10-28 — Msg 14: defaults Meraki a Net_EnforcerDuoc_2 + buzón R2
- **Fase:** 3 / motor + coordinación
- **Qué:** Defaults de `meraki-remote-ip` y `actualizar-ip-peer-meraki-ec2.sh`
  pasan de org/red antigua (`1795736` / `N_…19885`) a `1799265` /
  `L_…16515` (`Net_EnforcerDuoc_2`). Buzón R2: Msg 13/14/16/17 → `leído`;
  quedan `nuevo` Msg 12 (informe) y Msg 15 (propuestas 30/10 + SoT Meraki).
- **Por qué:** la org `DuocUC` ya no existe; sin el cambio fallan peer-IP y CLI.
- **Archivos:** `main.py`, `actualizar-ip-peer-meraki-ec2.sh`,
  `Mensajes_Equipo/Cristian_R2.md`; bitácora.

### 2026-10-28 — Msg Isidora: UI expediente BD + borrador plan B R2
- **Fase:** 5 / dashboard + coordinación
- **Qué:** Msg 17 a Isidora: Bitácora/Eventos desde `change_control_events`
  (botones SoT/Rollback); contrato API sugerido. Msg 18 en buzón Cristian:
  borrador plan B (API + UI) si R3 no puede.
- **Por qué:** el expediente ya se escribe en db-sot y no se consume en el NOC.
- **Archivos:** `Mensajes_Equipo/Isidora_R3.md`, `Cristian_R2.md`; bitácora.

### 2026-10-28 — Mensajes al equipo tras la auditoría QA (reglas obligatorias y correcciones)
- **Fase:** coordinación / planificación (Scrum Master, R4)
- **Qué:** Mensaje 19 a Cristian (PR #30, GitHub Pro gratis con el Student Developer Pack y
  protección de `main`, altas GH-05, RAD-01 y SYS-02, MFA de «Cursor», reenvío de syslog en el
  arranque, etapa C en `qa/sot`, punto ciego del motor y su rama vieja); Mensaje 15 a Constanza
  (MFA, sus 23 fallas con opciones de corrección y su rama del túnel con 5 commits fuera de
  `main`); Mensaje 18 a Isidora (MFA, topología "fantasma" corregida en QA y sus ramas antiguas).
  Los tres incluyen las reglas obligatorias y un paso a paso para su herramienta (Cursor o
  Claude). Mensajes 8, 9 y 10 de Cristian marcados `leído`.
- **Por qué:** auditoría formal QA del 28/10 (3 altas, 21 medias, 17 bajas; informe completo por
  WhatsApp) y reglas del equipo: primero QA con Meraki real y después PRD; nada directo ni forzado
  a `main`; ninguna PR (Pull Request, solicitud de integración) con la CI (Integración Continua)
  en rojo o con cobertura bajo el 80 %.
- **Archivos:** `Mensajes_Equipo/{Cristian_R2,Constanza_R1,Isidora_R3,Giovanni_R4}.md`;
  bitácora.

### 2026-10-28 — Dashboard: sin topología "fantasma" al recargar
- **Fase:** Fase 5 — Alertas + UI (interfaz)
- **Qué:** al recargar el NOC, mientras decía "CONECTANDO…", `renderTopologia()` dibujaba
  el diseño fijo antiguo de PRD (r1–r4, sw1, todo "SIN SoT"). Ahora, sin datos de
  `/api/topology`, muestra "Cargando la topología..." o, si la API no responde,
  "Sin conexión: no hay datos que mostrar". Aplicado y probado en QA, con respaldo
  `index.html.bak-pre-topo-cargando-20261028T203126Z` en la sandbox.
- **Por qué:** una captura en ese instante habría sido evidencia falsa; el NOC solo
  muestra datos reales. Avisado a Isidora (Mensaje 18) y a Cristian (Mensaje 19).
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`; bitácora.

### 2026-10-28 — Consola web R4, auditoría sin placebo y recolector M4 ampliado
- **Fase:** Fase 7 — Testing (auditorías y herramientas de R4)
- **Qué:** consola web R4 (127.0.0.1:8765) probada en QA: estados verificados, foto de
  Meraki justo antes de escribir, sin lanzamientos dobles, vigilancia visible, brechas una a
  una, historial en disco con reversión en pila (bloqueada si Meraki cambió después), borrador
  de bitácora y PDF de la auditoría. Auditoría: MRK-13 exige que los eventos lleguen al syslog
  central (estado nuevo "compensado"), AWS-01 y AWS-03 pasan a R4 (acuerdo del 22/10), AWS-09 y
  AWS-11 a Media (decisión de R4). Recolector M4: también eventos de seguridad del MX.
- **Por qué:** nada de adorno: toda acción debe mostrar un resultado aplicado o revertido y
  verificado contra el equipo real.
- **Archivos:** `07_Pruebas/Consola_R4/`, `07_Pruebas/Auditoria_Seguridad/`,
  `05_Laboratorio/Scripts_Setup/meraki-eventos-syslog.py`; bitácora.

### 2026-10-28 — Cierre hallazgos auditoría R2 (lote 1)
- **Fase:** 7 / seguridad + cuenta AWS
- **Qué:** Plan en `09_Planificacion/Auditoria/2026-10-28_Plan_Cierre_R2.md`.
  SYS-02 evidenciado (logrotate 90d `netenforcer-syslog`, FP de nombre).
  RAD-01: rotación `NE_RADIUS_SECRET` en sandbox + sin `testing123` activo;
  deploy/fix cargan secretos.env y sustituyen el default. AWS-01: SG lab
  IPsec solo MX, sin HTTP 80 abierto al mundo. AWS-04 Flow Logs ACTIVE,
  AWS-07 password policy IAM, AWS-12 budget mensual. Repo: CODEOWNERS +
  `.secrets.baseline` en rama `r2/audit-cierre-2026-10-28` (PR **#36**).
- **Por qué:** respuesta al informe QA 2026-10-28 de Giovanni (ítems R2).
- **Archivos:** `CODEOWNERS`, `.secrets.baseline`, `deploy-lab-merged-ec2.sh`,
  `fix-merged-lab-ec2.sh`, plan Auditoria, bitácora; cambios AWS en cuenta
  (no Git).
- **Notas:** pendiente email en Budgets 40/80 %; MFA/GH-01/keys/GuardDuty;
  repetir RAD-01 en lab canónico al encenderlo.

### 2026-10-28 — Msg 11 Giovanni: respuesta formal a auditoría QA
- **Fase:** coordinación / seguridad
- **Qué:** Mensaje 11 en buzón R4 con tabla de hallazgos R2 cerrados,
  PR #36 y pendientes de equipo (MFA, GH-01, GuardDuty, email Budgets).
- **Por qué:** Giovanni necesita trazabilidad de qué se corrigió tras su
  informe del 28-10.
- **Archivos:** `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-28 — Auditoría: SYS-02 lee la rotación del servidor; respuesta a Cristian (Mensaje 20)
- **Fase:** Fase 7 — Testing (auditorías de R4)
- **Qué:** SYS-02 marcaba falla aunque la rotación de registros existe en el servidor
  (`/etc/logrotate.d/netenforcer-syslog`, diaria, 90 días): la regla solo miraba dentro del
  contenedor. Ahora el recolector lee la rotación del servidor sobre la carpeta montada en
  `/var/log` y la regla exige 90 días o más. Mensaje 20 a Cristian: lo verificado de su cierre
  (AWS-01, SYS-02), GH-05 pendiente (el `.secrets.baseline` de la PR #36 registra la contraseña
  real de Postgres en vez de corregirla), correos de la alerta de presupuesto y un usuario IAM
  por persona. La regla 443 del SG de QA queda hasta el 02/12 (fin de créditos de AWS).
- **Por qué:** una auditoría que marca falsos positivos o acepta un baseline que oculta un
  secreto real deja de ser evidencia confiable.
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/ne_auditoria/{recolector_ec2,reglas}.py`,
  `tests/`; `Mensajes_Equipo/Cristian_R2.md`; bitácora.

### 2026-10-28 — GH-05 Postgres + AWS-12 budget (respuesta Msg 20)
- **Fase:** 7 / seguridad
- **Qué:** Sacada la password de Postgres del repo (`${NE_POSTGRES_PASSWORD}` en
  `lab.clab.yml`; README y `.env.example` solo marcadores). Rotada en sandbox QA
  (SCRAM: nueva OK, antigua rechazada); secretos solo en EC2. Baseline sin esas
  dos entradas. Deploy exige el env. Budget: notificaciones 40/80 % a
  `gi.borzone@duocuc.cl` y `cri.tapiaa@duocuc.cl`. Msg 12 a Giovanni (respuesta
  formal al Msg 20); Msg 20 → `leído`.
- **Por qué:** el baseline no puede ocultar un secreto real (Msg 20 / GH-05).
- **Archivos:** `propuesta_ha/lab.clab.yml`, `db-sot/README.md`, `.env.example`,
  `deploy-lab-merged-ec2.sh`, `.secrets.baseline`, `Mensajes_Equipo/*`, bitácora.
- **Notas:** faltan correos Duoc de Constanza e Isidora; 443 QA intacta.

### 2026-10-28 — PR #36 fusionada + Msg 13 a Giovanni
- **Fase:** coordinación / seguridad
- **Qué:** Merge de `r2/audit-cierre-2026-10-28` → `main` (`8d8d785`). Msg 13
  en buzón R4 avisando que el cierre lote 1 ya está en `main`.
- **Por qué:** Giovanni pidió no fusionar hasta corregir GH-05; ya corregido y
  mergeado con CI verde.
- **Archivos:** `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-28 — Convención: hora Chile en chat, bitácora y mensajes
- **Fase:** coordinación
- **Qué:** Regla `.cursor/rules/hora-chile.mdc` (`America/Santiago`). Fechas y
  horas nuevas siempre en Chile; al citar GitHub/AWS convertir desde UTC. No se
  reescribe el historial antiguo.
- **Por qué:** timestamps UTC (p. ej. merge 01:14 UTC) se leían como “otro día”.
- **Archivos:** `hora-chile.mdc`, `prompt-maestro-y-bitacora.mdc`,
  `Mensajes_Equipo/README.md`; bitácora.

### 2026-10-28 — Mensajes 11, 12 y 13 de R2 revisados; PR #36 aprobada por R4
- **Fase:** coordinación / planificación (Scrum Master, R4)
- **Qué:** mensajes 11, 12 y 13 de Cristian (respuesta a la auditoría QA, al Mensaje 20 y aviso de la PR #36 en `main`) revisados
  y verificados contra los equipos reales: GH-05 corregido (contraseña de Postgres en variable de
  entorno, fuera del repo y del baseline) y AWS-12 (alertas de presupuesto al 40 % y 80 %). PR
  #36 aprobada por R4 y fusionada por R2. Los tres mensajes marcados `leído`.
- **Por qué:** cerrar el ciclo auditoría → corrección → verificación con evidencia.
- **Archivos:** `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-28 — Auditoría: GH-05 respeta el baseline sin dejar de vigilarlo
- **Fase:** Fase 7 — Testing (auditorías de R4)
- **Qué:** la auditoría QA de las 22:22 mostró 9 hallazgos corregidos y 0 nuevos (3 → 1 alta);
  su única alta (GH-05) era un falso positivo: el detector corría sin descontar
  `.secrets.baseline` y contaba el propio archivo. Ahora descuenta lo registrado, no escanea el
  baseline y la evidencia lista los archivos descontados para que un secreto real no quede
  oculto. Probado contra el repositorio: 0 secretos fuera del baseline (59 ya revisados).
- **Por qué:** la auditoría debe distinguir un secreto real de un falso positivo ya revisado,
  sin que el baseline sirva para esconder uno real.
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/ne_auditoria/{github,reglas}.py`, `tests/`;
  bitácora.

### 2026-10-28 — Msg 14 Giovanni: análisis GH-08 para revisión R4
- **Fase:** coordinación / seguridad
- **Qué:** Mensaje 14 a Giovanni con el pantallazo GH-08 (116 cadenas / FP), causa
  (scan sin baseline vs fix ya en `main`) y pedido de re-auditar o actualizar
  baseline; R2 no modifica el recolector.
- **Por qué:** GH-08 es de la herramienta de auditoría (R4); R2 aporta diagnóstico.
- **Archivos:** `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-28 — Syslog boot: hostname + reenvío durable (Msg 19 §6.1)
- **Fase:** 2 / lab
- **Qué:** Deploy y fix fijan hostname del nodo y `syslogd -R`; reapply al final
  del deploy. Aplicado en caliente en sandbox. Msg 15 a Giovanni.
- **Por qué:** tras cold boot los nodos dejaban de reenviar y solo se veían por IP.
- **Archivos:** `deploy-lab-merged-ec2.sh`, `fix-merged-lab-ec2.sh`,
  `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-28 — GH-08: refresh `.secrets.baseline` (59 FP, 0 fuera)
- **Fase:** 7 / seguridad
- **Qué:** Regenerado baseline con detect-secrets (sin escanear el baseline).
  59 falsos positivos registrados; verificación local 0 fuera. Msg 16 a Giovanni.
- **Por qué:** GH-08 pedía registrar cadenas de alta entropía (ssm-sync / tests).
- **Archivos:** `.secrets.baseline`, `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-28 — Riesgos aceptados AWS-06 / AWS-09 / AWS-11 + Msg 17 Gio
- **Fase:** 7 / seguridad
- **Qué:** Añadidos a `riesgos_aceptados.yaml` (GuardDuty de pago; MFA Cursor no;
  dos usuarios IAM deliberados). Msg 17 a Giovanni con la postura R2.
- **Por qué:** documentar decisiones del piloto para que la auditoría no las trate
  como fallas abiertas sin justificación.
- **Archivos:** `riesgos_aceptados.yaml`, `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-28 — Extractor Meraki: DHCP guard, storm y alertas (Msg 19 §6.3)
- **Fase:** 3 / motor
- **Qué:** `collect_snapshot` / `snapshot_to_text` leen y vuelcan
  `switch/dhcpServerPolicy`, `switch/stormControl` y `alerts/settings`. Tests
  actualizados. Msg 18 a Giovanni. Promote post-extract: ver entrada siguiente.
- **Por qué:** sin esos recursos el dashboard no detecta drift de etapa C / alertas.
- **Archivos:** `extractor/meraki.py`, `tests/test_meraki.py`,
  `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-28 — Mensaje 21 a Cristian y AWS-06 aceptado como riesgo
- **Fase:** coordinación / Fase 7 — Testing (auditorías de R4)
- **Qué:** respuesta a los Mensajes 14, 15 y 16 de Cristian y a sus respuestas por WhatsApp,
  verificadas contra AWS y la sandbox: GH-05 y GH-08 cerrados (0 secretos fuera del baseline; el
  baseline refrescado no agrega archivos); AWS-06 (GuardDuty sin suscripción) registrado como
  riesgo aceptado por R4 hasta el 03/12; la MFA no afecta a Cursor (usa access keys); rotar la
  access key de `cristian` (148 días); GH-02 solo lo ve el dueño del repo; syslog: nombre y
  reenvío durables, pero en una prueba activa los equipos aún llegan por IP (corregir en el
  syslog-ng central). Mensajes 14, 15 y 16 marcados `leído`.
- **Por qué:** cerrar cada hallazgo con evidencia y dejar por escrito lo que se acepta y por qué.
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/riesgos_aceptados.yaml`,
  `Mensajes_Equipo/{Cristian_R2,Giovanni_R4}.md`; bitácora.

### 2026-10-28 — Riesgos aceptados: solo valen con firma del auditor (R4)
- **Fase:** Fase 7 — Testing (auditorías de R4)
- **Qué:** la PR #44 aceptó AWS-06, AWS-09 y AWS-11 firmados por el responsable de esos
  hallazgos. Ajuste (decisión de Giovanni, R4): AWS-06 en una sola entrada y AWS-11 firmados por R4
  ("propuesto por Cristian (R2)"); AWS-09 (MFA) sin aceptar, porque la MFA no afecta a la CLI y
  aceptarlo ocultaba también a dos administradoras sin MFA. La auditoría ahora solo da por válida
  una aceptación firmada por R4; si no, la falla se mantiene con la nota "aceptación sin firma del
  auditor". Mensaje 21 actualizado con la respuesta al Mensaje 17; Mensaje 17 leído.
- **Por qué:** que nadie acepte su propio riesgo sin que se note; la auditoría debe ser evidencia
  confiable.
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/{riesgos_aceptados.yaml,ne_auditoria/riesgos.py,
  tests/test_riesgos.py}`, `Mensajes_Equipo/{Cristian_R2,Giovanni_R4}.md`; bitácora.

### 2026-10-28 — QA: promote Meraki dhcp/storm/alerts → `qa/sot`
- **Fase:** 3/4 — Extractor + SoT QA
- **Qué:** En sandbox: sync `meraki.py` (PR #46), `netenforcer meraki` live → 43
  líneas nuevas (DHCP guard, storm 30/30/30, 36 alerts). Promote
  `QA-MERAKI-BLINDSPOT-20261028 --force`; recheck exit 0. Push SoT a
  `origin/qa/sot` (`49bf89a`) y `sync-sot-github-ec2.sh` en disco QA.
- **Por qué:** cerrar el blind spot también en la baseline GitOps de QA.
- **Archivos:** `04_Source_of_Truth/meraki/netenforcer_duoc.txt` (rama `qa/sot`);
  bitácora.
- **Notas:** Disco sandbox ya tenía el promote antes del sync GitHub; ambos
  alineados. MX/MS sin otro drift al recheck.

### 2026-10-28 — Actualizar `TAREAS_R2_Cristian.md` (estado real)
- **Fase:** coordinación / backlog R2
- **Qué:** T4 sigue como tarea activa. Se corrige F6 (completada en QA, no
  «diferida»), T8 parcial, T10 Meraki blind spot cerrada, regla promote Meraki
  (`--force` + ticket), buzón `nuevo` (12/15/18/19/21) y Msg 18 como paralelo.
- **Por qué:** el archivo contradecía bitácora y el trabajo de esta noche.
- **Archivos:** `09_Planificacion/TAREAS_R2_Cristian.md`; bitácora.

### 2026-10-28 — T4: atribución por línea (`changes[]` en `/api/attribution`)
- **Fase:** 5 — Alertas + UI / motor
- **Qué:** `GET /api/attribution` entrega `changes[]` por línea de drift
  (`operation` added|removed, user, sourceIp, ts, channel ssh|meraki,
  confidence, evidence). SSH: match fino si syslog menciona la línea; si no,
  hereda usuario del host. Meraki: change log Dashboard. Hosts r1/r2/meraki.
  Tests + API.md; TAREAS T4 → completada.
- **Por qué:** contrato R3 (Eventos → Usuario/IP); sin `changes[]` el NOC
  mostraba «No identificado».
- **Archivos:** `atribucion/correlate.py`, `dashboard/attribution_service.py`,
  `pipeline/run.py`, `dashboard/API.md`, tests; `TAREAS_R2_Cristian.md`; bitácora.

### 2026-10-28 — T6: HTTPS + auth nginx persistente en QA
- **Fase:** 5 / seguridad acceso NOC
- **Qué:** Tras un `bind-dashboard` el NOC de sandbox había vuelto a HTTP sin
  login. Se reaplicó `https-qa.sh` (301→HTTPS, 401 sin credencial, fail2ban).
  `bind-dashboard.sh` llama a `https-qa.sh`; script
  `ensure-https-qa-ec2.sh`; drop-in systemd intacto. SG QA ya era
  `security-netenforcer-qa` (443 temporal abierto).
- **Por qué:** T6 (Msg R4 #8) — piloto QA estable antes de llevar HTTPS a PRD.
- **Archivos:** `Scripts_Setup/{ensure-https-qa-ec2,publicar-dashboard-ec2}.sh`,
  `qa_ec2/README.md`, `TAREAS_R2_Cristian.md`; bitácora.
- **Notas:** Cert/htpasswd solo en EC2 (no Git). Credencial demo por WhatsApp.

### 2026-10-28 — TAREAS_R2: resumen sesión nocturna (T4/T6/T10)
- **Fase:** coordinación / backlog R2
- **Qué:** `TAREAS_R2_Cristian.md` con bloque «Sesión 2026-10-28», PRs #46–#50,
  T4/T6/T10 cerradas, Msg 18 como próxima, buzón y criterios de arranque.
- **Por qué:** dejar el backlog alineado con lo ejecutado hoy antes de cerrar.
- **Archivos:** `09_Planificacion/TAREAS_R2_Cristian.md`; bitácora.

### 2026-10-29 — Verificación R4 del T6 (HTTPS en QA) y Mensaje 19 leído
- **Fase:** Fase 7 — Testing (verificación de R4)
- **Qué:** con la sandbox de pruebas (QA = Quality Assurance, `netenforcer-sandbox`) recién
  encendida, R4 comprobó por AWS Systems Manager (SSM) y con comandos de solo lectura el
  Mensaje 19 de Cristian: HTTP (HyperText Transfer Protocol) responde 301 hacia HTTPS (HTTP
  Secure), HTTPS sin credenciales responde 401 (también 60 s después del arranque), `nginx`
  activo y la regla `nginx-http-auth` de `fail2ban` activa. El HTTPS con inicio de sesión de QA
  se mantiene tras un reinicio. Mensaje 19 marcado `leído`.
- **Por qué:** cerrar el T6 con evidencia propia antes de llevar el mismo patrón a producción
  (PRD = `netenforcer-lab`).
- **Archivos:** `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-29 — Catálogo de drift completo en QA, ciclo del motor en la consola R4 y auditoría
- **Fase:** Fase 7 — Testing (pruebas de drift y auditoría de R4)
- **Qué:** (1) Los 21 escenarios de `drift_qa.yaml` corridos en QA: 18/18 drift detectados con la
  línea exacta, 0/3 falsos positivos, 21/21 restaurados; BGP (Border Gateway Protocol) con el
  pipeline cada 5 min (detección promedio 270 s) y el resto con el pipeline forzado (10 s);
  Meraki verificado igual al respaldo tras revertir. Registro en
  `07_Pruebas/Resultados/2026-10-29_drift_QA_catalogo_completo.md`. (2) Consola R4, pestaña 9:
  «Correr pipeline ahora» y «Modo demo» (pipeline cada 1 min por 10–60 min, con vuelta automática
  programada en la EC2 con `systemd-run` antes de tocar el cron), «Volver al ciclo normal» y «Ver
  ciclo»; QA o PRD (palabra PRD). Probados en QA real, incluida la vuelta automática.
  (3) Auditoría de QA (15:27): Alta 2 · Media 14 · Baja 14; nuevo RAD-01 (RADIUS, Remote
  Authentication Dial-In User Service, pierde el endurecimiento al reiniciar) para R2; GH-05
  cerrado (`pragma: allowlist secret` en la consola y una entrada en `.secrets.baseline` para un
  falso positivo de la bitácora). Mensaje 22 a Cristian.
- **Por qué:** dejar evidencia de detección para el informe y preparar la grabación del video de
  la demo (máx. 3 min, en PRD) sin esperar el ciclo de 5 min.
- **Archivos:** `07_Pruebas/Consola_R4/{consola_r4/ciclo.py,consola_r4/linea_base.py,web/*,
  tests/test_ciclo.py}`, `07_Pruebas/Resultados/`, `.secrets.baseline`,
  `Mensajes_Equipo/Cristian_R2.md`, `PROMPT_MAESTRO.md` (demo = video de 3 min en PRD, por
  instrucción del docente guía); bitácora.
- **Notas:** la auditoría espera los **nombres** de la org y la red de Meraki (`--meraki-org`,
  `--meraki-red`), no sus IDs; sus valores por defecto ya son los de la org nueva.

### 2026-10-29 — Mensajes de cierre a Constanza (16) e Isidora (20)
- **Fase:** coordinación / Fase 7 — Testing y cierre
- **Qué:** revisión del avance de cada rol frente a la entrega del 18/11 (Informe Final,
  presentación y video, 35 % de la nota) y la defensa ante la comisión del 03/12. Mensaje 16 a
  Constanza y Mensaje 20 a Isidora con sus pendientes priorizados, los mensajes `nuevo` de su
  buzón que más importan y las fechas propuestas (congelamiento del código 08/11, grabación del
  video 09–12/11, secciones del informe y horas antes del 05/11), a acordar en la reunión de hoy
  a las 19:00.
- **Por qué:** sus buzones acumulaban 15 y 17 mensajes sin leer; ordenar el cierre con tiempo.
- **Archivos:** `Mensajes_Equipo/{Constanza_R1,Isidora_R3}.md`; bitácora.

### 2026-10-29 — Isidora: expediente de control de cambios en la Bitácora del NOC (Msg 17)
- **Fase:** 5 — Dashboard / control de cambios
- **Qué:** Isidora expuso en la API `GET /api/change-control` y
  `GET /api/devices/{id}/change-control` (lectura de `change_control_events` vía
  `list_change_control_events`) y cableó en `api.py` las rutas que el HTML ya usaba pero
  no estaban en `main`: `GET /api/sot`, `POST …/sot/refresh` y `POST …/rollback`
  (errores de validación → 400). En el NOC, la pestaña Bitácora muestra arriba el
  **Expediente de control de cambios** (Actualizar SoT / Rollback con operador, ticket,
  nota, `auditId`, commit SoT y verificación) y abajo los eventos de la sesión; se
  relee al abrir la pestaña, en cada refresco y tras cada acción.
- **Por qué:** Msg 17 de Cristian: el expediente durable quedaba en Postgres pero no
  se veía en el NOC. Además, con el `main` actual el dashboard local no podía usar los
  botones porque `api.py` no publicaba las rutas de `actions.py`.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/dashboard/api.py`, `API.md`;
  `03_Codigo_Fuente/tests/dashboard/test_change_control_api.py`;
  `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`; buzón R3; bitácora.
- **Notas:** 228 pruebas OK, cobertura 83,27 %, Black y flake8 limpios. Para QA/PRD
  hay que desplegar la API nueva y publicar el HTML con `merge-dashboard-actions.py`
  (Msg 14); con una API antigua la pestaña avisa que el expediente no está publicado.

### 2026-10-29 — Isidora: KPI de sincronía y gráfico de AP en el NOC
- **Fase:** 5 — Dashboard
- **Qué:** Isidora unificó el criterio de estado de KPI y gráficos (`opState`: drift,
  conforme, en línea sin SoT, caído/offline, sin datos). "En sincronía" suma conformes +
  equipos en línea sin SoT, y aparece un KPI "Caídos / sin datos" solo si hay alguno.
  El gráfico AP reconoce `kind: meraki-ap` (antes buscaba `ap` y quedaba en 0) y muestra
  En línea / Offline; "Host" pasa a "Hosts y servicios" (incluye radius, syslog, db-sot).
- **Por qué:** en QA el NOC mostraba Total 27 / En sincronía 18 / Drift 0: los 2 AP y
  los 7 hosts/servicios sin SoT no se contaban. Con datos reales de QA ahora da 27/27.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`; bitácora.
- **Notas:** solo local (no publicado en la sandbox). Los AP no tienen SoT en el motor,
  así que hoy no pueden marcar drift; el gráfico ya lo mostraría si el motor lo reporta.

### 2026-10-29 — Isidora responde mensajes de Cristian y Giovanni
- **Fase:** coordinación
- **Qué:** Isidora dejó el Msg 23 a Cristian (Msg 13–17 y 19: expediente BD en el NOC,
  rutas de acciones faltantes en `api.py`, promote Meraki con `host_id=meraki`, KPI y AP)
  y el Msg 20 a Giovanni (Msg 18 y 12: reglas, MFA, topología al recargar, ramas `r3/*`).
  Buzón R3 al día (mensajes 3–19 leídos).
- **Por qué:** cerrar el ciclo de los pedidos ya implementados en local antes de la PR.
- **Archivos:** `Mensajes_Equipo/Cristian_R2.md`, `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-29 — Reunión de cierre del equipo: calendario y decisiones
- **Fase:** coordinación / Fase 7 — Testing y cierre
- **Qué:** reunión de cierre (19:00, conducida por el Scrum Master). Calendario acordado: 05/11
  secciones del Informe Final y horas de cada integrante; 05–08/11 paso de QA (Quality
  Assurance, la sandbox) a PRD (producción, el lab), con pruebas de drift y auditoría en PRD y
  prueba de failover de Meraki en el centro de datos; 08/11 congelamiento del código; 09–12/11
  guion y grabación del video en PRD (máximo 3 min); 13–17/11 presentación y versión final.
  Decisiones: (1) pasan a PRD la topología con alta disponibilidad, el código de `main`, HTTPS
  (HyperText Transfer Protocol Secure) con certificado real, la línea base de seguridad y RADIUS
  (Remote Authentication Dial-In User Service) persistente, a cargo de Constanza y Cristian;
  (2) el módulo de alertas queda en Isidora, como alerta mínima por webhook; (3) el rollback
  (Fase 6) se muestra funcionando en el video; (4) `qa/sot` pasa a `main` (SoT, Source of Truth,
  la fuente de verdad) antes del congelamiento, con el promote a cargo de una sola persona con
  permisos de administrador del repositorio, por PR (Pull Request) y con acuerdo del equipo;
  (5) próxima revisión de avance el lunes 02/11.
- **Por qué:** fijar fechas, responsables y alcance para la entrega del 18/11 (Informe Final,
  presentación y video, 35 % de la nota) y la defensa del 03/12.
- **Archivos:** `PROMPT_MAESTRO.md` (Fase 6 en el video, calendario de cierre y promote de la
  SoT); `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v4_borrador.docx`
  (alcances del docente: contexto de los requerimientos técnicos, secciones «Vistas finales de la
  implementación» y «Criterios de aceptación, reversión y control de cambios», y Conclusión
  corregida; las capturas pendientes van resaltadas en verde); bitácora.

### 2026-10-29 (~21:15 CL) — Rollback Meraki: soporte `mx-port` (LAN MX)
- **Fase:** 6 — Remediación
- **Qué:** El rollback Meraki solo cubría `switch-port` (MS); al hacer drift en
  LAN del MX (`mx-port 2 disabled`) el dashboard fallaba. Se añadió
  `MxPortDesired` + plan/apply vía
  `PUT /networks/{id}/appliance/ports/{n}` (requiere `MERAKI_NETWORK_ID`).
  Tests 8/8; sync a sandbox QA; rollback live
  `meraki-q2jn-stxx-jb35` → `puertos_ms=0 mx_ports=1`, verificación `sync`,
  puerto 2 `enabled=True`.
- **Por qué:** demo de remediación Meraki sobre el mismo drift que detecta el
  diff engine (MX LAN, no solo MS).
- **Archivos:** `remediacion/meraki_rollback.py`, `config/settings.py`,
  `tests/remediacion/test_meraki_rollback.py`, `.env.ec2.example`; bitácora.
- **Notas:** Verificado en sandbox QA. Rama `r2/meraki-mx-frr-rollback`.

### 2026-10-29 (~21:30 CL) — OSPF r2: causa + fix + prevención rollback FRR
- **Fase:** 6 — Remediación / lab QA
- **Qué:** r2 quedó con 0 vecinos OSPF. Causa: `POST /api/devices/r2/rollback`
  (00:03 UTC) empujó la SoT con marcador literal `${OSPF_KEY}` (el diff no lo
  ve porque `ocultar_secretos` normaliza ambos lados). Se re-aplicó SoT
  renderizada con `/etc/netenforcer/secretos.env` → r2 Full con r1/fwa/fwb.
  Parche en `_apply_frr_sot`: `_render_frr_sot_secrets` antes del `docker cp`.
- **Por qué:** el deploy del lab sí sustituye la key; el rollback FRR no — bug
  de contrato SoT↔runtime.
- **Archivos:** `remediacion/rollback.py`, `tests/remediacion/test_rollback_frr_fw.py`;
  bitácora.
- **Notas:** Prevención: nunca empujar SoT FRR sin render; post-rollback verificar
  `show ip ospf neighbor`. Sandbox con parche API.
### 2026-10-30 — Isidora responde el Mensaje 20 de Giovanni (cierre del proyecto)
- **Fase:** coordinación / cierre
- **Qué:** Isidora marcó como leído el Msg 20 de Giovanni y le dejó el Msg 21: calendario y
  pendientes según lo conversado presencialmente, más el avance verificable (buzón al día y
  expediente en la Bitácora en la PR #56, MFA de Meraki y AWS activados).
- **Por qué:** cerrar el ciclo del mensaje de cierre antes de la entrega del 18/11.
- **Archivos:** `Mensajes_Equipo/Isidora_R3.md`, `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-30 — R4: revisión de PR abiertas y buzón al día
- **Fase:** coordinación / Fase 7 — Testing y cierre
- **Qué:** Giovanni (R4) revisó las PR (Pull Request, solicitud de integración) abiertas.
  #54 y #55 de Constanza: CI (Integración Continua) en verde, cobertura 83,3 %, sin
  conflictos ni secretos, y el diagrama de QA sin IP públicas reales; aprobadas en GitHub
  (las fusiona Constanza). #58 de Cristian: en espera (formato con `black` y conflicto en
  la bitácora; Cristian la revisa). Mensajes 20 y 21 de Isidora marcados como leídos.
- **Por qué:** destrabar las PR pendientes antes de la revisión de avance del 02/11.
- **Archivos:** `Mensajes_Equipo/Giovanni_R4.md`; bitácora.

### 2026-10-30 — R4: PR #58 al día, DHCP guard de Meraki corregido y SoT de QA
- **Fase:** 6 — Remediación / línea base de seguridad (QA)
- **Qué:** con autorización de Cristian, Giovanni (R4) pasó `black` y puso al día con `main`
  la PR (Pull Request, solicitud de integración) #58, y la fusionó con la CI (Integración
  Continua) en verde. Comparó el código de la sandbox (QA, ambiente de pruebas) con `main`:
  `main` lo contiene todo. Encontró que el DHCP guard (protección contra servidores DHCP,
  Dynamic Host Configuration Protocol, no autorizados) de la línea base Meraki (etapa C,
  28/10) permitía solo las MAC físicas de los MX, mientras el MX en respaldo en caliente
  (warm spare) responde con su MAC virtual: los clientes nuevos detrás de los switches
  quedaban sin dirección IP (el AP1, punto de acceso Wi-Fi, estuvo 17 h offline). Se agregó
  la MAC virtual en Meraki (con respaldo y reversión), el motor detectó el cambio como drift
  de una línea en los 4 equipos y, con acuerdo del equipo, se actualizó `qa/sot`
  (commit `0bf1fb7`). Mensaje 24 a Cristian.
- **Por qué:** destrabar la #58 y la publicación de Isidora en QA, y devolver el DHCP a la red
  Meraki sin perder la protección de la línea base.
- **Archivos:** `Mensajes_Equipo/Cristian_R2.md`; bitácora (`qa/sot`:
  `04_Source_of_Truth/meraki/netenforcer_duoc.txt`).
- **Notas:** el botón "Actualizar SoT" en QA escribe solo en el disco de la EC2 y
  `sync-sot-github-ec2.sh` lo pisa cada 5 min (pregunta abierta a Cristian). Corregido también
  `07_Pruebas/Consola_R4/consola_r4/meraki_lb.py`: con respaldo en caliente activo, el DHCP guard
  permite la MAC virtual del MX primario (3 pruebas nuevas; 151 OK; contra el Meraki real, sin
  brechas en la etapa C).

### 2026-10-30 — R4: rollback del NOC para todos los tipos de drift (mensajes 25 y 21)
- **Fase:** 6 — Remediación / coordinación
- **Qué:** Giovanni (R4) revisó qué restaura el botón Rollback del NOC (centro de operaciones
  de red): routers FRR, firewalls iptables y puertos de switch o MX de Meraki. No restaura el
  firewall L3 y L7 ni el nombre de VLAN (red virtual) de Meraki, ni los switches de acceso L2.
  Mensaje 25 a Cristian (extender `remediacion/` antes del 08/11; prioridad: firewall L3 de
  Meraki) y Mensaje 21 a Isidora (alerta para drift abierto, decisión suya, y aviso
  "no soportado" en el botón mientras tanto).
- **Por qué:** el video (máximo 4 min) mostrará drift inyectado desde la consola R4 y resuelto
  desde el NOC.
- **Archivos:** `Mensajes_Equipo/{Cristian_R2,Isidora_R3}.md`; bitácora.

### 2026-10-30 — Consola R4: drift resuelto desde el NOC y «Preparar grabación»
- **Fase:** 7 — Testing y cierre (demo en video)
- **Qué:** la pestaña Drift de la consola R4 suma la opción **«Dejar para el NOC»**: el drift
  queda abierto para resolverlo con el botón Rollback del NOC (centro de operaciones de red) y
  la consola mide la detección y la restauración. Si no se resuelve en 15 min, queda en
  **Pendientes** con su reversión («Verificar en el NOC» o «Revertir desde la consola»); no
  revierte sola (la alerta por drift abierto la decide R3). Solo admite lo que el Rollback
  restaura hoy (FRR, iptables y puerto de switch Meraki). En Meraki, el estado previo se guarda
  en disco antes de cada cambio. Botón **«Preparar grabación»**: exige 0 pendientes y 0 drift y
  apura el motor (pipeline cada 1 min) con vuelta automática. El drift de la consola web se
  permite en PRD con la palabra «PRD» y acuerdo del equipo.
- **Por qué:** el video (máximo 4 min) mostrará drift inyectado y resuelto desde el NOC.
- **Archivos:** `07_Pruebas/Consola_R4/` (`consola_r4/drift.py`, `web/acciones.py`,
  `web/servidor.py`, `web/static/app.js`, `web/static/estilos.css`, pruebas y README); bitácora.
- **Notas:** 161 pruebas OK. Prueba real en QA: QA-FW-01 en fwa detectado en 11 s con la línea
  exacta y resuelto desde el NOC (168 s, incluye llenar el formulario del Rollback).

### 2026-10-30 — Dashboard: topología de AP por puerto del switch, gráficos y nombres
- **Fase:** 5 — Alertas + UI
- **Qué:** cada AP se ubica por el vecino LLDP del puerto del switch; sin enlace observado no se
  dibuja; un puerto que no está Connected marca el enlace caído. Gráficos AP Online/Offline y resto
  Sync/Drift; nombres en vez de seriales (serial solo en el detalle); confirmación de acciones por
  nombre; sin el texto bajo "AFP UNO · Meraki".
- **Por qué:** el NOC mostraba "Port 0" (puerto del propio AP) y podía colgar un AP offline del
  switch equivocado.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/extractor/meraki.py`,
  `03_Codigo_Fuente/src/netenforcer/dashboard/topology_service.py`, sus pruebas y
  `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`.

### 2026-10-30 — Isidora responde el Mensaje 21 de Giovanni (alerta de drift y Rollback)
- **Fase:** 5 — Alertas + UI
- **Qué:** Mensaje 21 marcado como leído y respuesta en el Mensaje 22 de Giovanni: alerta en el NOC
  a los 30 minutos sin webhook por ahora, y botón Rollback deshabilitado con aviso "no soportado"
  para los tipos que aún no restaura.
- **Por qué:** Giovanni necesitaba la decisión de Isidora para la consola R4 y el video.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`,
  `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`.
- **Notas:** la implementación va en una PR aparte, después de la PR #62.

### 2026-10-30 — Isidora avisa a Cristian de las tablas del login (Mensaje 26)
- **Fase:** 5 — Alertas + UI
- **Qué:** aviso de la migración `03_auth.sql` (tablas nuevas, sin tocar el expediente), de los
  usuarios y roles acordados y del flujo de aprobación de SoT por admin con MFA.
- **Por qué:** coordinar con Cristian, con el visto bueno de Giovanni; abre la pregunta del sync de
  SoT, que sobrescribe lo escrito solo en disco.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`.
- **Notas:** sin claves ni secretos en el repo.

### 2026-10-30 — R4: control DSH-01 y login del dashboard (Mensaje 22 a Isidora)
- **Fase:** 5 — Dashboard / auditoría de seguridad
- **Qué:** Giovanni (R4) dejó a Isidora el Mensaje 22 con el nuevo control de auditoría
  **DSH-01**: Actualizar SoT y Rollback deben exigir sesión en la propia API (interfaz de
  programación) del NOC (centro de operaciones de red), no solo `auth_basic` de nginx. Política:
  Actualizar SoT solo el administrador, con MFA (verificación en dos pasos) al entrar, aviso de
  la solicitud del NOC, aprobación con bitácora y MFA de nuevo antes de aplicar. Ingreso al
  dashboard con al menos 2 factores (clave y código de una aplicación Authenticator), un secreto
  MFA por persona e interruptor del administrador para desactivar el MFA con resguardos
  (expediente, aviso visible y reactivación automática a las 24 h). Pide además un token de
  servicio de solo lectura para la consola R4 antes de activar el login en QA. Mensaje 22 de
  Isidora a R4 marcado como leído.
- **Por qué:** el expediente debe acreditar quién hizo cada acción (NCG 278, Ley 21.663) y la
  consola debe seguir midiendo el drift con el login activo.
- **Archivos:** `Mensajes_Equipo/{Isidora_R3,Giovanni_R4}.md`; bitácora.

### 2026-10-30 — Isidora responde el Mensaje 22 de Giovanni (DSH-01)
- **Fase:** 5 — Alertas + UI
- **Qué:** Mensaje 22 marcado como leído y respuesta en el Mensaje 23 de Giovanni: MFA para todos
  los roles e interruptor del administrador en la PR #66; códigos de recuperación como trabajo futuro.
- **Por qué:** dejar trazable cómo se resuelve el control DSH-01 de la auditoría R4.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`,
  `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`.

### 2026-10-30 — Dashboard: login real con roles, MFA por persona y proveedor intercambiable
- **Fase:** 5 — Alertas + UI
- **Qué:** módulo `dashboard/auth` (clave Argon2, MFA con QR propio, sesiones, dispositivo recordado
  30 días, bloqueo por intentos y clave temporal obligatoria de cambiar). Roles validados en el
  backend: Rollback para operador y admin, Actualizar SoT solo para admin; el operador del
  Expediente sale de la sesión. Migración `03_auth.sql` con tablas nuevas.
- **Por qué:** QA solo tenía `auth_basic`, sin identidad ni roles. El login es parte del rol R3.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/dashboard/auth/`, `dashboard/api.py`,
  `config/settings.py`, `tests/dashboard/test_auth.py`, `requirements.txt`, `pyproject.toml`,
  `05_Laboratorio/dev/propuesta_ha/db-sot/init/03_auth.sql`, `11_Diseño_Dashboard/login.html` y
  `NetEnforcer_Dashboard.html`.
- **Notas:** sin `AUTH_PROVIDER` no se activa nada. Migración validada en `db-sot` de QA con
  transacción revertida. La aprobación de SoT con segundo MFA va en otra PR, tras GH-01 y la deploy
  key. Usuario1, 2 y 3 son cuentas de QA y video: en PRD se desactivan o se documentan como demostración.

### 2026-10-30 — Consola R4 (parte 3), control DSH-01 y pre-auditoría con login
- **Fase:** 7 — Testing y cierre / auditoría de seguridad
- **Qué:** consola R4: orden de pestañas 1 Inicio · 2 EC2 · 3 Meraki · 4 Pre-auditoría ·
  5 Línea base · 6 Drift · 7 Auditoría · 8 Git · 9 Cierre (web, terminal, modo estudio y
  README); semáforo único de las EC2 y del SSID (verde encendido, ámbar en tránsito, gris
  apagado); Resumen con todas las corridas de drift; archivo descargado con hora de Chile; marca
  ✎ en los botones que cambian algo; escenario **QA-MRK-05** (caída y recuperación del AP1: apaga
  su puerto hallado por LLDP, espera offline y luego online). La consola de drift envía el token
  de servicio de solo lectura cuando el login del NOC (centro de operaciones de red) está activo.
  Auditoría: control **DSH-01** (Actualizar SoT y Rollback deben exigir sesión en la propia API,
  interfaz de programación), con una sonda sin efecto; componente `dashboard` a cargo de R3;
  corregido el borrador de mensaje para R3. Pre-auditoría A2: acepta el login de la aplicación en
  vez de `auth_basic` y prueba que el token de servicio no sirva a través de nginx. Mensaje 23 de
  Isidora marcado como leído.
- **Por qué:** cerrar las mejoras de la consola para el video y verificar el login de R3 sin
  romper las pruebas de drift.
- **Archivos:** `07_Pruebas/Consola_R4/`, `07_Pruebas/Auditoria_Seguridad/`,
  `07_Pruebas/Casos_Prueba/drift_qa.yaml`, `Mensajes_Equipo/Giovanni_R4.md`; bitácora.
- **Notas:** consola 169 pruebas, auditoría 73. Pruebas reales en QA: QA-MRK-05 OK (enlace caído
  visible en 2 s; Meraki declara offline en ~5,5 min, no configurable; AP1 online de nuevo en
  ~3 min, 0 bloqueos DHCP). Auditoría QA 2026-10-30_2058: DSH-01 nuevo (Alta, R3), como se
  esperaba sin login activo.

### 2026-10-30 — R4: hallazgos de la prueba de caída del AP1 (mensajes 23 y 27)
- **Fase:** 7 — Testing y cierre
- **Qué:** tras la prueba QA-MRK-05 en QA, Giovanni (R4) dejó a Isidora el Mensaje 23 (enlace
  MX ↔ Perimetral 1 dibujado en rojo estando arriba; drift de la red Meraki dibujado en el
  recuadro del par HA; horas mezcladas Chile/UTC en Eventos; "recordar este dispositivo" sigue
  en 30 días para todos, condición pendiente para activar el login en QA) y a Cristian el
  Mensaje 27 (la atribución por línea asignó un cambio de puerto de switch a un cambio anterior
  de un puerto del MX, de otra cuenta).
- **Por qué:** que el NOC (centro de operaciones de red) muestre la realidad en el video y que
  el expediente no atribuya cambios a la persona equivocada.
- **Archivos:** `Mensajes_Equipo/{Isidora_R3,Cristian_R2}.md`; bitácora.

### 2026-10-31 — Isidora responde el Mensaje 23 de Giovanni (ajustes del NOC y login)
- **Fase:** 5 — Alertas + UI
- **Qué:** Mensaje 23 marcado como leído y respuesta en el Mensaje 24 de Giovanni: color de enlaces
  por estado, drift de la red fuera del par HA, horas en Chile, recordar dispositivo limitado y
  `503` genérico, en una PR nueva antes de activar el login en QA.
- **Por qué:** son condiciones de R4 tras la prueba QA-MRK-05 y la revisión de la PR #66.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`,
  `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`.

### 2026-10-31 — Dashboard: ajustes de la prueba QA-MRK-05 y recordar dispositivo por rol
- **Fase:** 5 — Alertas + UI
- **Qué:** el color del enlace depende de su estado y no del drift de un extremo; "Red Meraki: drift"
  fuera del recuadro del par HA; horas del NOC en Chile; recordar dispositivo solo para lector y
  auditor, por 8 horas; `503` con mensaje genérico.
- **Por qué:** hallazgos y condiciones de R4 (Mensaje 23) para activar el login en QA.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/dashboard/auth/routes.py`,
  `dashboard/API.md`, `tests/dashboard/test_auth.py`, `11_Diseño_Dashboard/login.html` y
  `NetEnforcer_Dashboard.html`.
- **Notas:** falta repetir QA-MRK-05 en QA para confirmar el enlace caído y las horas de atribución.

### 2026-10-31 — R4 responde el Mensaje 24 de Isidora (recordar dispositivo y pruebas del login)
- **Fase:** 5 — Alertas + UI
- **Qué:** Mensaje 24 de Isidora marcado como leído y respuesta en el Mensaje 24 de Giovanni:
  "recordar dispositivo" de 8 horas para lector y auditor aprobado (sin la opción para
  administrador y operador), a ajustar con el cliente al implementar en AFP UNO; Isidora puede
  hacer en QA (ambiente de pruebas, la sandbox) las pruebas completas del login, activar
  `AUTH_PROVIDER=local` y desactivar `auth_basic` si hace falta, solo con el login ya activo y
  con la reversión anotada; revisión conjunta en QA con pre-auditoría y auditoría del login.
- **Por qué:** que Isidora avance sin esperas y que el NOC (centro de operaciones de red) nunca
  quede sin protección de acceso.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`,
  `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`.

### 2026-10-31 ~15:35 — R2: atribución Meraki sin cruzar switch-port y appliance/ports (Msg 27)
- **Fase:** 5 — Alertas + UI / atribución
- **Qué:** la correlación Meraki clasifica el recurso de cada línea de drift y de cada
  evento del change log (`switch_port` vs `mx_port`, VLAN, firewall); solo empareja el mismo
  tipo y puerto. Sin coincidencia clara no se hereda el último admin (mejor «No identificado»).
  Mensaje 27 marcado como leído; test de regresión del escenario QA-MRK-05.
- **Por qué:** en QA-MRK-05 un `PUT …/appliance/ports/2` de otra cuenta se atribuía al drift
  `switch-port Perimetral 1 2` solo por coincidir el número de puerto.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/atribucion/correlate.py`,
  `tests/atribucion/test_correlate.py`, `Mensajes_Equipo/Cristian_R2.md`,
  `Mensajes_Equipo/Giovanni_R4.md`; bitácora.
- **Notas:** rama `r2/meraki-attrib-switch-port`; validar en sandbox tras merge (QA-MRK-05/02).

### 2026-10-31 ~15:50 — R2: rollback Meraki firewall L3 (Msg 25, prioridad)
- **Fase:** 6 — Remediación
- **Qué:** `meraki_rollback` restaura reglas L3 divergentes con un PUT del ruleset SoT
  (sin «Default rule»). Aplica en `meraki` y en hijos MX. Tests de parseo/plan/apply
  (escenario QA-MRK-01). Mensaje 25 marcado leído; aviso a Giovanni (Msg 26).
- **Por qué:** el video y el botón Rollback del NOC fallaban en «no soportado» al inyectar
  la regla «permitir todo» (QA-MRK-01).
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/remediacion/meraki_rollback.py`,
  `tests/remediacion/test_meraki_rollback.py`, `Mensajes_Equipo/{Cristian_R2,Giovanni_R4}.md`;
  bitácora.
- **Notas:** L7, VLAN rename y L2 acc quedan pendientes del mismo Msg 25.

### 2026-10-31 ~16:05 — R2: RAD-01 persistente en boot (Msg 22)
- **Fase:** 7 — Testing / auditoría
- **Qué:** `harden-radius-ec2.sh` reaplica clients/authorize y reemplaza `testing123` con
  `NE_RADIUS_SECRET` (Python, seguro con caracteres especiales). Se invoca desde
  deploy, fix-merged y `lab-boot-redeploy` tras el recreate de containerlab; el instalador
  de lab-boot lo deja en `/opt/netenforcer/`. Mensaje 22 marcado leído.
- **Por qué:** tras reiniciar la sandbox, FreeRADIUS volvía al secreto de fábrica y RAD-01
  reaparecía en alta (mismo patrón que T6 HTTPS).
- **Archivos:** `05_Laboratorio/Scripts_Setup/harden-radius-ec2.sh`,
  `lab-boot-redeploy-ec2.sh`, `deploy-lab-merged-ec2.sh`, `fix-merged-lab-ec2.sh`,
  `instalar-lab-boot-ec2.sh`, `Mensajes_Equipo/Cristian_R2.md`; bitácora.
- **Notas:** verificar en sandbox y, al encender PRD, el mismo endurecimiento.

### 2026-10-31 ~16:10 — R2: AUTH_DSN + rol auth en db-sot (QA)
- **Fase:** 5 — Alertas + UI / login
- **Qué:** grants `04_auth_grants.sql`, script `provision-auth-db-ec2.sh` (rol
  `netenforcer_auth`, variable `AUTH_DSN`), mensaje a Isidora (Msg 25) y Msg 26 de
  Cristian marcado leído. Aplicación en sandbox; PRD sin tocar.
- **Por qué:** Isidora pide tablas auth administradas por R2 y usuario Postgres aparte
  con permisos mínimos para el login del NOC.
- **Archivos:** `db-sot/init/04_auth_grants.sql`, `db-sot/README.md`,
  `Scripts_Setup/provision-auth-db-ec2.sh`, `Mensajes_Equipo/{Isidora_R3,Cristian_R2}.md`,
  bitácora.
- **Notas:** clave solo en `secretos.env` / `.env` de la EC2; no en Git ni en el buzón.

### 2026-10-31 — Informe Final v4: resultados del catálogo de drift en la Tabla 13
- **Fase:** 7 — Testing y cierre
- **Qué:** el párrafo que sigue a la Tabla 13 ya no dice que el catálogo de escenarios de drift
  queda para el hito M4 (20/11): informa la ejecución completa en QA (ambiente de pruebas) del
  29/10 (18 de 18 desviaciones detectadas con la línea exacta, 0 de 3 falsos positivos, 21 de 21
  restaurados; detección promedio de 270 s con el ciclo de 5 min y 10,3 s con el ciclo forzado)
  y su repetición en PRD (producción) del 05 al 08/11. La Tabla 13 suma tres filas (catálogo
  completo, drift resuelto desde el NOC y caída de un punto de acceso Meraki, QA-MRK-05) y su
  fecha de corte pasa al 30/10.
- **Por qué:** el texto anunciaba como pendiente una prueba que ya se hizo; registro en
  `07_Pruebas/Resultados/2026-10-29_drift_QA_catalogo_completo.md`.
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v4_borrador.docx`.
- **Notas:** queda por acordar el 02/11 la fecha del hito M4 (20/11), posterior a la entrega del
  18/11.

### 2026-10-31 — R4: deploy key con escritura en la sandbox (Mensaje 28 a Cristian)
- **Fase:** 7 — Testing y cierre
- **Qué:** Giovanni (R4) deja a Cristian el Mensaje 28: la deploy key (clave de despliegue) con
  escritura que usa la sandbox para hacer commit en `qa/sot` puede escribir en todo el
  repositorio, incluida `main`, mientras `main` no tenga protección de rama (GH-01). Propone
  proteger `main` cuando llegue GitHub Pro, que la clave exista solo mientras se use y retirarla
  en el cierre del 02/12.
- **Por qué:** observación de seguridad para la próxima auditoría (GitHub = R2).
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`.

### 2026-10-31 — Informe Final v4: índices actualizados y pendientes asignados por responsable
- **Fase:** 7 — Testing y cierre
- **Qué:** Giovanni (R4) actualiza las tablas e índices del borrador v4 y agrega 15 comentarios
  de Word, uno por cada marca de pendiente o captura, con su responsable: Isidora (capturas del
  NOC, Actualizar SoT y Bitácora), Cristian (captura del Rollback y ubicación del expediente,
  con Isidora), Constanza (datasheets), Giovanni (resultados del catálogo en PRD, columna Estado
  y conclusión) y todos (horas semanales promedio). Las capturas de PRD (producción) se toman
  después del paso de QA a PRD (05 al 08/11).
- **Por qué:** que cada integrante vea en el margen del Word lo que le toca revisar antes de la
  entrega de secciones y horas del 05/11.
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v4_borrador.docx`.

### 2026-10-31 — Scripts del túnel sin IP públicas reales (PR #60 de Constanza)
- **Fase:** 2 — Infraestructura
- **Qué:** se fusiona la PR #60 de Constanza (R1), aprobada por Giovanni (R4) el 30/10 y que había
  quedado sin fusionar. Los scripts del túnel IPsec (`ike-nfq-proxy.service`,
  `instalar-vpn-meraki-ec2.sh` y las plantillas `swanctl-meraki-*.conf`) ya no traen las IP
  públicas del MX ni de las EC2: usan marcadores y variables del `.env`, y el instalador se
  detiene si falta la IP del MX. Lo ya instalado en las EC2 no cambia.
- **Por qué:** regla del equipo de no dejar IP reales en el repositorio.
- **Archivos:** `05_Laboratorio/Scripts_Setup/` (4 archivos).
- **Notas:** las IP siguen en el historial de Git y en otros 11 archivos; limpiar el historial lo
  decide el equipo (revisión del 02/11).

### 2026-10-31 ~17:45 — R2: respuesta Msg 28 (deploy key solo mientras se use)
- **Fase:** 7 — Testing / auditoría
- **Qué:** Msg 28 de Giovanni marcado `leído`. Respuesta: se acepta la opción 2 (clave
  `qa-sot-write-sandbox` solo durante pruebas Actualizar SoT / video) y el retiro en el
  cierre QA del 02/12; GH-01 cuando llegue Pro. Checklist A–D añadido al plan de cierre R2.
- **Por qué:** cerrar la observación de auditoría sin esperar GitHub Pro.
- **Archivos:** `Mensajes_Equipo/{Cristian_R2,Giovanni_R4}.md`,
  `Auditoria/2026-10-28_Plan_Cierre_R2.md`, bitácora.

### 2026-10-31 ~17:55 — R2: Informe Final v4 — sección motor/SoT/atribución/rollback
- **Fase:** 7 — Testing y cierre
- **Qué:** revisión del borrador v4; textos actualizados de atribución Meraki (match por
  recurso) y rollback (puertos + L3); nota de expediente QA vs PRD. Msg 12 leído; Msg 29 a
  Giovanni. Horas y captura Rollback quedan para el 05/11 / paso PRD.
- **Por qué:** plazo de entrega de sección 05/11; alinear el Word con lo ya mergeado (#75/#76).
- **Archivos:** `01_Documentacion/Informe_Final/…_v4_borrador.docx`,
  `Mensajes_Equipo/{Cristian_R2,Giovanni_R4}.md`, bitácora.

### 2026-10-31 ~18:00 — R2: horas Informe (Tabla 15) + checklist capturas
- **Fase:** 7 — Testing y cierre
- **Qué:** Rol 2 en Tabla 15 = 12 h/semana × 10 semanas = 120 h-h (Git + bitácora; validar
  con TeamWork si difiere). Checklist de capturas en `capturas_r2/` (Rollback/expediente en
  PRD 05–08/11). Msg 30 a Giovanni.
- **Por qué:** pedido de horas y capturas antes del 05/11.
- **Archivos:** borrador v4 `.docx`, `capturas_r2/README.md`, `Mensajes_Equipo/Giovanni_R4.md`,
  bitácora.
- **Notas:** no hay export TeamWork en el repo; sandbox running pero capturas visuales del
  NOC quedan para la ventana PRD según comentarios del Word.

### 2026-10-31 ~18:10 — R2: smoke QA sandbox post-merge (#75/#76/#77)
- **Fase:** 7 — Testing
- **Qué:** sandbox tenía código viejo; se sincronizó `main` (clone + rsync) a
  `/opt/netenforcer/app/03_Codigo_Fuente`. Pytest OK (`test_correlate` + `test_meraki_rollback`,
  33 tests, `--no-cov`). RAD-01: `harden-radius-ec2.sh` OK, sin `secret=testing123` activo.
  Reinicio `netenforcer-api` (import `_meraki_line_kind` / `plan_l3_firewall_rules` OK).
- **Por qué:** validar atribución QA-MRK-05 (unidad), rollback L3 y RADIUS tras los merges.
- **Archivos:** (solo EC2 QA; bitácora + Msg 31 a Giovanni).
- **Notas:** no se inyectó drift Meraki live (smoke unitario + RAD-01). Sandbox sigue `running`.

### 2026-10-31 ~18:20 — R2: rollback Meraki L7 + rename VLAN (Msg 25)
- **Fase:** 6 — Remediación
- **Qué:** `meraki_rollback` restaura firewall L7 (ruleset SoT) y nombres de VLAN
  divergentes. Tests QA-MRK-03/04. Msg 18 no aplica (Isidora ya entregó change-control).
  Pendiente Msg 25: L2 lab. Texto Informe v4 (Reversión) actualizado; avisos a Gio/Isidora.
- **Por qué:** cerrar el tramo Meraki del Msg 25 tras L3 (#76).
- **Archivos:** `remediacion/meraki_rollback.py`, `tests/remediacion/test_meraki_rollback.py`,
  borrador v4 `.docx`, `Mensajes_Equipo/{Cristian_R2,Giovanni_R4,Isidora_R3}.md`, bitácora.

### 2026-10-31 ~19:10 — R2: docs Isi Msg 28 + Conny Msg 18 (#74/#78 cerradas)
- **Fase:** coordinación
- **Qué:** cerradas PR #74 y #78. Nueva PR con Isidora Mensaje 28 (deploy key + avance
  motor) y Constanza Mensaje 18 (avance R2/sandbox/PRD). Buzón: Msg 29 y lote 15/18/19/21/23/24
  en `leído`. Msg 30 (ruleset vacío + simulación) queda activo. TAREAS_R2 actualizado.
- **Por qué:** pedido de Giovanni en el aviso CI / numeración reservada.
- **Archivos:** `Mensajes_Equipo/{Isidora_R3,Constanza_R1,Cristian_R2,Giovanni_R4}.md`,
  `TAREAS_R2_Cristian.md`, bitácora.


### 2026-10-31 — R4 lee los mensajes 25 a 30 de Cristian
- **Fase:** 7 — Testing y cierre
- **Qué:** Giovanni (R4) marca como leídos los mensajes 25 a 30 de Cristian (R2): atribución
  Meraki por tipo de recurso (#75), rollback del firewall L3 (#76), RAD-01 en cada arranque
  (#77), deploy key solo mientras se usa y retiro al cierre del 02/12 (respuesta al Mensaje 28),
  sección R2 del Informe v4 y horas R2 (12 h por semana, 120 horas-hombre en la Tabla 15).
- **Por qué:** mantener el buzón de R4 al día antes de la revisión de avance del 02/11.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`.
- **Notas:** la CI de `main` quedó en rojo desde la #75 (formato de
  `tests/atribucion/test_correlate.py`); se corrige en la entrada siguiente.

### 2026-10-31 — CI de main de vuelta en verde y regla «nada se fusiona en rojo»
- **Fase:** 7 — Testing y cierre
- **Qué:** se aplica `black` a `tests/atribucion/test_correlate.py` (una línea en blanco; sin
  cambios de lógica), que dejaba la CI de `main` en rojo desde la #75. Giovanni (R4) fija como
  obligatoria para todo el equipo y sus asistentes la regla de no fusionar ni subir nada a
  `main` con la CI en rojo o sin terminar; si alguien insiste, su asistente debe exigir la
  autorización escrita de Giovanni con justificación en la PR. La regla queda en
  `.cursor/rules/git-flujo-equipo.mdc`, `.kiro/steering/ci-verde-antes-de-fusionar.md` y
  `PROMPT_MAESTRO.md`, que además corrige el video a máximo 4 minutos.
- **Por qué:** el 31/10 se fusionaron cuatro PR con la CI en rojo y sin aprobación.
- **Archivos:** `03_Codigo_Fuente/tests/atribucion/test_correlate.py`,
  `.cursor/rules/git-flujo-equipo.mdc`, `.kiro/steering/ci-verde-antes-de-fusionar.md`,
  `09_Planificacion/PROMPT_MAESTRO.md`.

### 2026-10-31 — CI de main en verde otra vez (formato de la PR #90) y mensajes 31–32 leídos
- **Fase:** 7 — Testing y cierre
- **Qué:** la PR #90 (rollback Meraki L7 y nombre de VLAN) se fusionó con el lint en rojo y
  volvió a dejar la CI de `main` en rojo. Se aplica `black` a `meraki_rollback.py` y
  `test_meraki_rollback.py` (solo formato; el texto de retorno queda en un f-string único, con
  el mismo resultado). Giovanni (R4) marca como leídos los mensajes 31 (smoke de QA tras #75,
  #76 y #77) y 32 (rollback L7 y VLAN) de Cristian.
- **Por qué:** regla del 31/10: nada se fusiona ni se sube a `main` con la CI en rojo.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/remediacion/meraki_rollback.py`,
  `03_Codigo_Fuente/tests/remediacion/test_meraki_rollback.py`,
  `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`.

### 2026-10-31 — R4 comunica la regla de CI en verde a cada integrante
- **Fase:** 7 — Testing y cierre
- **Qué:** Giovanni (R4) deja el Mensaje 27 a Isidora, el 17 a Constanza y el 29 a Cristian
  con la regla obligatoria de no fusionar ni subir nada a `main` con la CI en rojo o sin
  terminar. A Isidora y Constanza les entrega el bloque para copiar en su `CLAUDE.md` local
  (Claude Code no lee las reglas de Cursor ni de Kiro) y cómo verificarlo; a Cristian le pide
  esperar la CI antes de cada fusión.
- **Por qué:** que todos los asistentes del equipo apliquen la regla, no solo Cursor y Kiro.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Isidora_R3,Constanza_R1,Cristian_R2}.md`.

### 2026-10-30 — Constanza: buzón al día, rescate del túnel y diagrama de red de QA
- **Fase:** Fase 2 — Infraestructura / Fase 7 — Testing y cierre
- **Qué:** (1) Lectura de los Mensajes 1 a 16 del buzón de R1 y paso a `leído`; quedan como
  pendientes reales los del Mensaje 16 (MFA, topología HA a PRD, correcciones de la auditoría,
  manual de operación y sección del informe). (2) Rescate de los 4 arreglos del túnel IPsec de la
  rama antigua `r1/constanza-fix-peer-ip` en `r1/tunel-rescate` (PR #54, CI en verde): sync de
  la IP del peer por la API, rutas a la VLAN de gestión `192.168.100.0/24`, `keyingtries = 0` y
  bloques multilínea en `swanctl`. Un conflicto con `76d9272` resuelto sin perder sus cambios.
  (3) Diagrama de red del ambiente QA en `Diagramas_Red/` (PR #55, CI en verde), con datos del
  dashboard de QA y sin IP públicas. (4) Revisión de la sandbox: encendida, túnel sin conexión
  (QA trabaja por la API de Meraki, plan C).
- **Por qué:** ponerse al día con el buzón (Mensaje 16) y cerrar entregables de R1 antes del
  congelamiento del código.
- **Archivos:** `Mensajes_Equipo/Constanza_R1.md`; bitácora. En PR aparte:
  `05_Laboratorio/Scripts_Setup/` (#54 y #60) y `02_Arquitectura_Diseno/Diagramas_Red/` (#55).
- **Notas:** PR #54 y #55 aprobadas por Giovanni y fusionadas por Constanza el 30/10. La PR #60
  (scripts del túnel sin IP públicas) la fusionó Giovanni el 31/10 y tiene su propia entrada; la
  EIP del lab sigue en otros archivos del repo y en el historial de git. El manual de operación
  está en borrador, todavía sin PR.

### 2026-10-31 — Protocolo para cambios de prueba en Meraki desde QA (todo el equipo)
- **Fase:** 7 — Testing y cierre
- **Qué:** Giovanni (R4) autoriza a cualquier integrante a escribir en Meraki desde QA con su
  propia API key para probar su trabajo, con un protocolo de seis puntos (solo QA, aviso,
  respaldo y reversión anotada, simulación primero, verificación por GET y bitácora, sin
  tocar la WAN ni promover a la SoT), registrado en `PROMPT_MAESTRO.md`. Mensajes: 29 a
  Isidora, 19 a Constanza y 30 a Cristian; a Cristian le pide la protección de ruleset vacío
  y la simulación del rollback Meraki antes de probar L3 y L7 en real.
- **Por qué:** que cada uno pruebe su rol sin depender de otro, sin arriesgar la segmentación
  del MX real (compartido por QA y PRD).
- **Archivos:** `09_Planificacion/PROMPT_MAESTRO.md`,
  `09_Planificacion/Mensajes_Equipo/{Isidora_R3,Constanza_R1,Cristian_R2}.md`.

### 2026-10-31 19:35 — Msg 30: protección ruleset vacío + simulación rollback Meraki
- **Fase:** 6 — Remediación / 7 — Testing
- **Qué:** Cristian (R2) implementa el gate de Giovanni (Msg 30) antes de probar L3/L7 en el
  MX real: (1) `plan_l3`/`plan_l7` niegan `rules: []` si el MX tiene reglas y la SoT no;
  (2) `apply_meraki_sot(simulate=True)`, API `simulate`/`simular` y CLI
  `netenforcer rollback-meraki --simular` calculan el plan sin PUT. Tests unitarios Msg 30.
  Mensaje 30 marcado `leído`. Visto bueno de Gio para avanzar L2 lab, sync sandbox, T7/T9
  en QA sin esperar pair-review (etiqueta en PR si quiere segunda mirada). Fusionado PR **#98**.
- **Por qué:** un PUT vacío borraría la segmentación/bloqueos L7 del MX compartido QA/PRD.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/remediacion/meraki_rollback.py`,
  `rollback.py`, `dashboard/actions.py`, `main.py`,
  `tests/remediacion/test_meraki_rollback.py`,
  `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`, `BITACORA.md`.

### 2026-10-31 19:50 — Rollback L2 lab (acc1–acc3, sw-transito-aaa)
- **Fase:** 6 — Remediación
- **Qué:** Cristian (R2) añade `l2switch_rollback`: reaplica SoT bridge Linux con `ip link` /
  sysfs vía docker exec; enganche en `rollback_host` + verificación con `L2_EXTRACT_SCRIPT`.
  Tests QA-L2-01/02/03 a nivel de script y `rollback_host`. Fusionado PR **#99**.
- **Por qué:** el NOC ya mostraba drift L2 pero el botón Rollback fallaba (`kind` no soportado).
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/remediacion/l2switch_rollback.py`,
  `rollback.py`, `extractor/l2switch.py`, `tests/remediacion/test_l2switch_rollback.py`.

### 2026-10-31 ~19:55 — Sync sandbox + smoke L2 QA-L2-01; T7 en pausa (SG)
- **Fase:** 7 — Testing / coordinación
- **Qué:** código remediación (#98/#99) subido a `netenforcer-sandbox` por SSM (sin git en
  `/opt/netenforcer/app`); `netenforcer-api` reiniciado (`IMPORT_OK`). Smoke: `acc2` eth3
  down → `apply_l2_sot` → eth3 up. Aviso a Isidora (Msg 30). Msg 34 a Giovanni: T7 (IPsec
  SG) **no se toca** sin su OK (SG compartido QA/PRD); T9 MFA Cursor aún vacío.
- **Por qué:** Isi usa QA; Gio pidió avisar antes de tocar SG/túnel/PRD.
- **Archivos:** EC2 QA; `Mensajes_Equipo/{Isidora_R3,Giovanni_R4}.md`; bitácora.

### 2026-10-31 ~20:00 — Mensajes para que el equipo avance (Isi 31, Conny 20, Gio 35)
- **Fase:** coordinación
- **Qué:** Cristian deja en el buzón: (1) Isidora Msg 31 — sync OK, Rollback L2 + `simulate`
  listos para el NOC/auth; (2) Constanza Msg 20 — motor cerrado, foco PRD sin bloqueo,
  apagar sandbox si no la usan; (3) Giovanni Msg 35 — smoke L2 OK, Meraki live con
  protocolo pendiente, T7 sigue esperando su OK.
- **Por qué:** que R1/R3/R4 no queden esperando al motor R2 para seguir su trabajo.
- **Archivos:** `Mensajes_Equipo/{Isidora_R3,Constanza_R1,Giovanni_R4}.md`, `BITACORA.md`.

### 2026-10-31 ~20:05 — TAREAS_R2 actualizado (post #98–#102)
- **Fase:** coordinación
- **Qué:** backlog R2 al día: tarea activa = prueba Meraki live (protocolo Msg 30);
  motor L2/Msg30/sync marcados completados; T7 pausada; capturas PRD y GH-01 en espera.
- **Por qué:** siguiente sesión sin reabrir trabajo ya cerrado en código.
- **Archivos:** `09_Planificacion/TAREAS_R2_Cristian.md`, `BITACORA.md`.

### 2026-10-31 ~20:48 — Checklist QA→PRD (quién/qué/orden)
- **Fase:** 7 — cierre / coordinación
- **Qué:** Cristian publica `CHECKLIST_QA_A_PRD.md` (fases A–D, no-hacer, criterio
  video). Mensajes: Constanza 21 (HA), Isidora 32 (NOC/HTTPS), Giovanni 36 (T7/T8/D).
  Enlace en `PROMPT_MAESTRO` y `TAREAS_R2`.
- **Por qué:** el equipo preguntó condiciones para “clonar” sandbox→lab; hace falta
  un orden claro sin promover a ciegas.
- **Archivos:** `09_Planificacion/CHECKLIST_QA_A_PRD.md`, `PROMPT_MAESTRO.md`,
  `TAREAS_R2_Cristian.md`, `Mensajes_Equipo/{Constanza_R1,Isidora_R3,Giovanni_R4}.md`,
  `BITACORA.md`.

### 2026-10-31 ~22:00 — Isidora lee los mensajes 24 a 32 y confirma las 8 horas
- **Fase:** 7 — cierre / coordinación
- **Qué:** Isidora marca como leídos los mensajes 24 a 32 de su buzón y responde a Giovanni
  (Mensaje 37) que recibió la aprobación de "recordar dispositivo" por 8 horas.
- **Por qué:** cerrar el acuerdo antes de seguir con las pruebas del login en QA y las
  indicaciones de Cristian.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Isidora_R3,Giovanni_R4}.md`, `BITACORA.md`.
### 2026-10-31 ~23:00 — Isidora activa el login del NOC en QA y retira auth_basic
- **Fase:** 7 — cierre / coordinación
- **Qué:** Isidora activa `AUTH_PROVIDER=local` en la sandbox, publica el front de `main` y crea las
  7 cuentas acordadas. `https-qa.sh` deja de pedir `auth_basic` cuando el `.env` tiene
  `AUTH_PROVIDER`; sin esa variable, `auth_basic` sigue activo.
- **Por qué:** con los dos activos, el 401 de la API hace que el navegador deje de enviar la clave de
  nginx y no se llega al login. El ingreso de administrador se probó antes por túnel SSM, sin
  `auth_basic`. Isidora validó también lector; quedan sin probar auditor y operador.
- **Archivos:** `07_Pruebas/Linea_Base_Seguridad/qa_ec2/https-qa.sh`,
  `05_Laboratorio/Scripts_Setup/{ensure-https-qa-ec2,publicar-dashboard-ec2}.sh`, `BITACORA.md`.

### 2026-10-31 ~23:30 — Isidora informa el avance del login en QA
- **Fase:** 7 — cierre / coordinación
- **Qué:** Isidora informa a Giovanni (Mensaje 38) y a Cristian (Mensaje 31) el estado del login en
  QA, lo que cambia para cada uno y lo pendiente antes de la auditoría.
- **Por qué:** QA ya no usa `auth_basic` y las llamadas a la API sin sesión responden 401.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Giovanni_R4,Cristian_R2}.md`, `BITACORA.md`.

### 2026-11-01 — Constanza: MFA activado en AWS (auditoría AWS-09)
- **Fase:** Fase 7 — Testing y cierre (correcciones de la auditoría)
- **Qué:** Constanza (R1) activó el MFA de su usuario IAM `Constanza` con una app de
  autenticación (31/10, 18:34 Chile), verificado con `aws iam list-mfa-devices`. Aviso a Giovanni
  en su buzón (Mensaje 39). Además, se borró de GitHub la rama vieja `r1/constanza-fix-peer-ip`
  (sus arreglos ya están en `main` por la PR #54); queda una copia local de respaldo. Mensajes 17
  a 21 del buzón de R1 leídos (regla de CI en verde, protocolo Meraki en QA y checklist QA→PRD).
- **Por qué:** el usuario era administrador sin MFA (Mensaje 15 §2, control AWS-09).
- **Archivos:** `Mensajes_Equipo/{Giovanni_R4,Constanza_R1}.md`; bitácora.
- **Notas:** siguen pendientes de R1 en la auditoría: EC2-05, 08, 09, 10, 12 y FRR-03, 04, 05.

### 2026-11-01 — Constanza: firewall de host en la EC2 de QA (auditoría EC2-09)
- **Fase:** Fase 7 — Testing y cierre (correcciones de la auditoría)
- **Qué:** firewall de host en `netenforcer-sandbox` con `iptables`: entrada (`INPUT`) en DROP y
  cadena `NE-HOST-IN` que permite solo loopback, respuestas a conexiones propias (SSM, API de
  Meraki, apt), túnel IPsec (UDP 500/4500, ESP, `ipsec0`), dashboard 443, contenedores del lab
  (`docker0`, `br-*`, `virbr0`), ICMP y DHCP. Quedan bloqueados SSH 22, gns3 3080 y el 80. No toca
  `FORWARD` ni `nat`, así que Docker y Containerlab siguen igual. Se aplica al arrancar con
  `netenforcer-host-fw.service`. Probado en QA con reversión automática a 10 minutos: SSM,
  dashboard (200), API (200), 21 contenedores, OSPF de r1 en `Full`, túnel y proxy activos;
  `quitar` y `aplicar` idempotentes.
- **Por qué:** la EC2 dependía solo del grupo de seguridad de AWS (Mensaje 15 §3, EC2-09).
- **Archivos:** `05_Laboratorio/Scripts_Setup/netenforcer-host-fw.{sh,service}`; bitácora.
- **Notas:** deshacer con `systemctl stop netenforcer-host-fw` (vuelve a `INPUT ACCEPT`). Solo
  IPv4 (lo que revisa la auditoría). PRD no se tocó: se aplica en `netenforcer-lab` con el paso
  QA→PRD. Ayuda también con EC2-05 (puertos 22 y 3080 dejan de responder desde fuera).

### 2026-11-01 — Constanza: avisos a Giovanni y Cristian (EC2-09, HA a PRD y FRR-03/04)
- **Fase:** Fase 7 — Testing y cierre (correcciones de la auditoría)
- **Qué:** Mensaje 40 a Giovanni (EC2-09 aplicado en QA, revisión de las PR #107 y #108, sandbox
  encendida) y Mensaje 32 a Cristian (R1 toma su bloque del checklist QA→PRD, aviso del firewall
  de la sandbox y coordinación de FRR-03/04 con la SoT `qa/sot`).
- **Por qué:** cerrar el día con los responsables avisados de lo que depende de ellos.
- **Archivos:** `Mensajes_Equipo/{Giovanni_R4,Cristian_R2}.md`; bitácora.

### 2026-11-01 ~13:20 — Pauta baja→alta: L2-02/03 OK; MFA QR; Meraki sin drift
- **Fase:** 7 — Testing
- **Qué:** Cristian arranca desde P2: (1) MFA IAM virtual `CursorConsole` + QR local (falta
  activar con 2 TOTP); (2) smoke QA-L2-02/03 OK en sandbox; (3) `rollback-meraki --simular`
  sin divergencias; (4) Msg 31 Isi `leído`; Msg 22 a Constanza (FRR-03/04 → `qa/sot`).
- **Por qué:** cerrar smoke L2 restante y coordinar SoT con R1.
- **Archivos:** EC2 QA; `Mensajes_Equipo/{Cristian_R2,Constanza_R1}.md`;
  `CHECKLIST_QA_A_PRD.md`; bitácora.

### 2026-11-01 ~13:25 — MFA IAM `Cursor` cancelado (no operador NOC)
- **Fase:** coordinación / seguridad
- **Qué:** Cristian decide no activar MFA en el usuario IAM `Cursor`: solo sirve para
  programar (CLI/SSM/Git), no opera el NOC. Se elimina el MFA virtual `CursorConsole`
  (nunca asignado) y el QR temporal. MFA del login NOC (`cristian`) y 2FA Meraki siguen
  aparte si aplican.
- **Por qué:** no mezclar cuenta de automatización con cuenta de operador.
- **Archivos:** IAM cuenta `217722172106`; `TAREAS_R2_Cristian.md`; bitácora.

### 2026-11-01 ~13:40 — Meraki live QA-MRK-01/03/04 PASS (sandbox)
- **Fase:** 7 — Testing / remediación
- **Qué:** En `netenforcer-sandbox`, protocolo Msg 30 vía SSM + `apply_meraki_sot`:
  (1) **QA-MRK-04** VLAN 40 rename → `vlan_names=1` → GET `SCL01-WIFI-CORP`;
  (2) **QA-MRK-01** L3 allow-all delante → `l3_rules=11` → GET 11 reglas propias;
  (3) **QA-MRK-03** quitar 1ª L7 → `l7_rules=3` → GET 3 reglas. Cada caso: respaldo en
  `/var/log/netenforcer/respaldo-qa-mrk-0X-*`, `--simular` primero, luego apply, VERIFY_OK.
  Scripts temporales locales `_tmp_ssm_qa_mrk_0{1,3,4}.py` (no versionar).
- **Por qué:** cerrar checklist A3 antes de QA→PRD; validar L3/L7/VLAN en Dashboard real.
- **Archivos:** EC2 QA; `CHECKLIST_QA_A_PRD.md` A3; `TAREAS_R2_Cristian.md`; Msg Gio 41;
  bitácora. Sin push a SoT ni WAN MX.

### 2026-11-01 ~13:50 — Integrar #108/#109 (conflictos) + Msg 32 leído
- **Fase:** 7 — coordinación / Git
- **Qué:** #108 y #109 no mergeaban a `main` (DIRTY). Rama
  `r2/integrar-r1-108-109-meraki-a3` resuelve bitácora + buzones; Msg 32 Conny → `leído`
  (respuesta FRR ya en Msg 22); Meraki A3 documentado como Gio Msg 41 (39–40 son de R1).
- **Por qué:** desbloquear contenido de Constanza y cerrar pauta P0 Msg 32.
- **Archivos:** host-fw scripts; `BITACORA.md`; `Mensajes_Equipo/*`; `CHECKLIST_QA_A_PRD.md`;
  `TAREAS_R2_Cristian.md`.

### 2026-11-01 ~14:05 — Reset cuenta NOC `cristian` en QA (A4)
- **Fase:** 7 — Testing / auth
- **Qué:** Sin clave temporal de Isi por canal privado, Cristian resetea en sandbox
  (SSM + store auth) usuario `cristian`: nueva clave temporal, `must_change_password`,
  MFA a reenrolar, sesiones/dispositivos borrados. Aviso Msg 34 a Isidora. Clave **no**
  en repo ni bitácora (solo chat/WhatsApp).
- **Por qué:** desbloquear login NOC para probar Rollback UI (checklist A4).
- **Archivos:** EC2 QA `auth_*`; `Mensajes_Equipo/Isidora_R3.md`; bitácora.

### 2026-11-01 ~14:17 — A4 PASS: Rollback VLAN desde NOC (`cristian`)
- **Fase:** 7 — Testing / remediación UI
- **Qué:** Drift VLAN 40 (`SCL01-WIFI-CORP-DRIFT`) inyectado por SSM; Rollback desde el
  NOC QA como `cristian` → registro `RB-meraki-20261101T171656Z`, UI «Conforme». GET
  Meraki confirma `SCL01-WIFI-CORP`. Checklist **A4 ✅** (VLAN; L2/L7 UI pendientes si
  el video los pide).
- **Por qué:** cerrar el camino operador NOC → motor Meraki antes de QA→PRD.
- **Archivos:** EC2 QA; `CHECKLIST_QA_A_PRD.md` A4; Msg Isi 35; bitácora.

### 2026-11-01 ~14:30 — Respaldo GitHub + local (post A3/A4)
- **Fase:** coordinación / cierre parcial
- **Qué:** `main` = `origin/main` (`cbec5d5`, #116). Fetch `qa/sot`. Respaldo local en
  `Documentos/NetEnforcer_Backups/sesion-20261101-1430/` (MANIFEST, `main.bundle`,
  scripts `_tmp_*` SSM). `.gitignore` ignora `_tmp_*` y `Claude outputs/`.
- **Por qué:** no perder avance de la sesión ni filtrar scripts temporales a GitHub.
- **Archivos:** `.gitignore`; bitácora. Sin secretos en el respaldo.

### 2026-10-31 — R4: informe de métricas y persistencia de fw1
- **Fase:** 7 — Testing y cierre
- **Qué:** (1) `07_Pruebas/Metricas/INFORME_METRICAS.md`: indicadores con meta (detección,
  precisión, falsos positivos, exactitud del diff, restauración, conmutación por falla y
  cobertura), resultados de QA con su fuente, evolución del 22/10 al 30/10, MTTR (tiempo medio
  de reparación) estimado, lecciones y tabla pendiente para PRD. (2) fw1: se verifica que la
  línea base ya persiste en cada arranque (el despliegue reaplica `propuesta_ha/fw/fw1.rules`,
  que la contiene completa); `PERSISTENCIA.md` documenta el mecanismo, la evidencia del 29/10,
  el riesgo para PRD si falta la SoT de firewalls y la lista para el paso del 05–08/11; se
  corrige el encabezado de `aplicar-fw1-qa.sh`.
- **Por qué:** entregables de R4 que no dependen del paso a PRD.
- **Archivos:** `07_Pruebas/Metricas/INFORME_METRICAS.md`,
  `07_Pruebas/Linea_Base_Seguridad/fw1/{PERSISTENCIA.md,aplicar-fw1-qa.sh}`.

### 2026-11-01 — R4 responde a Cristian (Mensaje 33): checklist QA→PRD
- **Fase:** 7 — cierre / coordinación
- **Qué:** Giovanni responde los Mensajes 33 a 36 y 41 de Cristian. A2 acordado: Cristian hace el
  promote de `qa/sot` a `main` por PR antes del 08/11, y en el dashboard la SoT (Source of Truth,
  fuente de verdad) la actualiza solo el administrador con doble MFA (autenticación
  multifactor). T7 no se aplica: la IP WAN (red externa) del MX es dinámica (riesgo aceptado).
  Los SG (Security Group, grupo de seguridad) no son compartidos: el túnel IPsec y el SG del lab
  son de Constanza. Paso a PRD lo antes posible, con QA apagada tras el paso. Comentarios al
  checklist: B1 sin perfil `cursor`, `fw1.rules` en PRD, B4 y contacto sin R4 en el SG, firewall
  de host (EC2-09) en PRD, A6 a cargo de Cristian, fechas por fase hacia el 08/11 y el 18/11, A4
  abierto (L2, L7 y roles), criterio de aborto, etiqueta de `main` y criterios de video. Fase D coordinada por R4. Mensajes 33 a 36 y 41 marcados `leído`.
- **Por qué:** cerrar las preguntas abiertas del paso QA→PRD (05–08/11) sin bloquear al equipo.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Cristian_R2,Giovanni_R4}.md`, `BITACORA.md`.

### 2026-11-01 — R4 responde a Isidora (Mensaje 36): login en QA y pruebas de roles
- **Fase:** 7 — cierre / coordinación
- **Qué:** Giovanni responde los Mensajes 37 y 38 de Isidora. Las pruebas pendientes del login en
  QA las hace R4 en la auditoría del NOC (DSH-01): cuentas de prueba temporales por rol (lector,
  auditor y operador) creadas con su usuario administrador, matriz de permisos, Rollback L2 y L7
  desde el NOC (A4) y registro en `auth_events`; las cuentas se eliminan al terminar. Para PRD
  (C4 y C5): variables `AUTH_*` antes de activar el login y `auth_basic` retirado solo con el login
  funcionando. Mensajes 37 y 38 marcados `leído`.
- **Por qué:** no trabar la auditoría completa antes del paso QA→PRD.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Isidora_R3,Giovanni_R4}.md`, `BITACORA.md`.

### 2026-11-01 — R4 responde a Constanza (Mensaje 23) y ajustes de diagramas a Cristian (Mensaje 34)
- **Fase:** 7 — cierre / coordinación
- **Qué:** (1) Mensaje 23 a Constanza: MFA de su usuario de AWS verificado; EC2-09 integrado por
  la PR #113; túnel IPsec y SG (Security Group, grupo de seguridad) del lab a su cargo; T7 como
  riesgo aceptado; para la fase B en PRD: perfil propio, `${SOT_FW}/fw1.rules` más un reinicio,
  firewall de host, respaldo B2 con criterio de aborto e IP elástica sin liberar. Mensajes 39 y 40
  marcados `leído`. (2) Mensaje 34 a Cristian: tres ajustes a sus diagramas de arquitectura
  (Rollback Meraki L7 y VLAN, QA sin túnel, doble MFA del administrador en el paso 5a) y AWS-09 de
  `Cursor` (consola sin MFA) como riesgo aceptado hasta el paso a PRD.
- **Por qué:** dejar al día el buzón de R4 antes de las pruebas de la consola y del paso QA→PRD.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Constanza_R1,Cristian_R2,Giovanni_R4}.md`,
  `BITACORA.md`.

### 2026-11-01 — R4: consola para el paso QA→PRD, pre-auditoría v0.5 y prueba de roles del NOC
- **Fase:** 7 — Testing y cierre
- **Qué:** (1) La consola R4 carga la línea base, revierte y hace drift también en PRD, siempre con
  la palabra PRD (encender o apagar el lab sigue bloqueado); la SoT (Source of Truth, fuente de
  verdad) de la topología se lee en cada EC2 desde `SOT_FRR` y no se aplica nada si falta.
  (2) Hallazgo: en QA, `SOT_FRR` lo fija un override local del arranque que no estaba en el
  repositorio; sin él, PRD desplegaría `sot/frr` y fw1 arrancaría sin la línea base. Se versiona
  como `qa_ec2/netenforcer-lab-boot.service.d/sot-ha.conf`. (3) Pre-auditoría v0.5: 36 controles
  para QA y PRD (nuevos R5, R7, R8, W1 y E1–E4); medición real en QA: 32/36. (4) Riesgos
  aceptados acotados por evidencia: `Cursor` sin MFA (autenticación multifactor) hasta el 08/11 y
  T7 (IKE en el SG, Security Group, del lab). (5) Opción 10: prueba de roles del NOC (Network
  Operations Center, centro de operaciones de red) con cuentas temporales y A4 (Rollback como
  operador). (6) `MARCO_NORMATIVO.md` v1.1.
- **Por qué:** dejar la consola lista para la fase D en PRD y la auditoría completa.
- **Archivos:** `07_Pruebas/Consola_R4/`, `07_Pruebas/Auditoria_Seguridad/`,
  `07_Pruebas/Linea_Base_Seguridad/`, `BITACORA.md`.
- **Notas:** fallan en QA R7/R8 (FRR-03/04), L1 (syslog con 3 orígenes) y E2 (auditd); la línea
  base de Meraki v1.1 no tiene brechas.

### 2026-11-01 — R4: Documento de Diseño de Arquitectura v1.1 (borrador)
- **Fase:** 7 — Testing y cierre
- **Qué:** `02_Arquitectura_Diseno/Documento_Diseno_Arquitectura.md` v1.1 con alcance de R4:
  contexto, despliegue, flujo, datos, seguridad, ambientes, decisiones y atributos de calidad. La
  vista de componentes de software es de Cristian (R2) y se remite a sus diagramas de
  `Diagramas_Arquitectura/`. Al día con el paso QA→PRD (QA solo con la API de Meraki, PRD con el
  túnel; después del paso todo se ajusta en PRD), el riesgo aceptado T7, el firewall de host, la
  prueba de roles del NOC y el segundo MFA pendiente en «Actualizar SoT».
- **Por qué:** entregable de R4 para el Informe Final y la defensa.
- **Archivos:** `02_Arquitectura_Diseno/Documento_Diseno_Arquitectura.md`, `BITACORA.md`.
- **Notas:** pendiente la topología de PRD después de la fase B y medir en PRD los atributos de la
  sección 10 (fase D).

### 2026-11-01 — R4: prueba de roles del NOC también en la consola web
- **Fase:** 7 — Testing y cierre
- **Qué:** la opción 10 (prueba de roles del NOC, DSH-01, y Rollback como operador, A4) pasa a la
  consola web como pestaña «10 · Roles NOC», con el mismo flujo de plan, confirmación y tarea en
  vivo. La clave y el código MFA (autenticación multifactor) se usan una sola vez: no vuelven al
  navegador, no se registran y se borran del plan al ejecutarlo. La búsqueda de la IP del NOC y el
  recorrido de A4 quedan en `consola_r4/roles.py`, compartidos por la terminal y la web.
- **Por qué:** la prueba completa de la consola se hace en la web, que es la que usa R4.
- **Archivos:** `07_Pruebas/Consola_R4/` (`consola_r4/roles.py`, `r4.py`, `web/acciones.py`,
  `web/servidor.py`, `web/didactica.py`, `web/static/app.js`, `web/static/index.html`,
  `tests/test_roles.py`, `README.md`), `BITACORA.md`.

### 2026-11-01 — R4: prueba completa de la consola web en QA y correcciones
- **Fase:** 7 — Testing y cierre
- **Qué:** prueba de las opciones de la consola web contra los equipos reales de QA: inicio, EC2,
  Meraki (SSID encendido y apagado), pre-auditoría (33/36), línea base de Meraki (0 brechas) y del
  lab (reenvío de syslog cargado y revertido; L1 corregido), drift (QA-FW-01 detectado en 9 s,
  NEG-01 sin falso positivo, QA-L2-01 resuelto con Rollback desde el NOC), ciclo del pipeline,
  auditoría formal con PDF y prueba de roles del NOC (24/24; A4: Rollback L2 y L7 del operador
  de prueba, con las 3 cuentas eliminadas). Correcciones durante la prueba: falsos positivos de
  secretos en `test_roles.py` (GH-05), entorno propio en el historial de cambios, textos con «QA»
  fijo, refresco del historial tras una carga y escenarios que restaura el Rollback del NOC (L2 y
  Meraki L3, L7 y VLAN).
- **Por qué:** validar la consola antes de la auditoría completa y del paso QA→PRD.
- **Archivos:** `07_Pruebas/Consola_R4/` (`consola_r4/drift.py`, `web/historial.py`,
  `web/acciones.py`, `web/static/app.js`, `tests/`), `BITACORA.md`.
- **Notas:** hallazgos para el equipo (por mensaje, con el PDF de la auditoría): Rollback
  rechazado si el cron corre entre abrir y confirmar; Rollback de Meraki que queda en
  `pending_pipeline`; «Actualizar SoT» sin segundo MFA; persistencia del reenvío de syslog.

### 2026-11-01 — R4: aviso legal en los routers (R8, FRR-04) y R7 como riesgo aceptado
- **Fase:** 7 — Testing y cierre
- **Qué:** (1) R8: el aviso legal de acceso (Ley 21.459) es de vtysh y vive en `vtysh.conf`, no
  en `show running-config`; se agrega `05_Laboratorio/dev/propuesta_ha/vtysh.conf` y el arranque
  (`deploy-lab-merged-ec2.sh`) lo copia a cada router si existe (si no, vacío como antes). Aplicado
  en los 6 routers de QA con respaldo y reversión (`/root/rollback-r8-vtysh-20261101-230623.sh`);
  pre-auditoría 34/36 y 0 drift en el NOC. Se corrige la medición de FRR-04 (auditoría) y R8
  (pre-auditoría), que solo miraban `show running-config`. (2) R7 / FRR-03 (vtysh sin contraseña)
  pasa a riesgo aceptado con compensación. Autorización de Cristian (R2) por WhatsApp.
- **Por qué:** cerrar hallazgos de la auditoría antes del paso QA→PRD sin agregar secretos a la SoT.
- **Archivos:** `05_Laboratorio/dev/propuesta_ha/vtysh.conf`,
  `05_Laboratorio/Scripts_Setup/deploy-lab-merged-ec2.sh`, `07_Pruebas/Auditoria_Seguridad/`,
  `07_Pruebas/Consola_R4/consola_r4/`, `BITACORA.md`.
- **Notas:** el aviso sobrevive a un reinicio de QA cuando el script nuevo llegue a la EC2 (sync de
  R2 desde `main`).

### 2026-11-01 — R4: mensajes con la auditoría de QA y los hallazgos de la prueba de la consola
- **Fase:** 7 — Testing y cierre
- **Qué:** auditoría de QA del 01/11 20:22 (Alta 1, Media 6, Baja 9; 6 corregidos, 6 a riesgo
  aceptado, 0 nuevos; PDF por WhatsApp). Mensaje 35 a Cristian (GH-05 falsos positivos de
  `test_auth.py`, AWS-10, GH-01, GH-08; Rollback rechazado por el cron, Meraki en
  `pending_pipeline`, severidad de un puerto de host, persistencia del syslog y sync del script de
  arranque). Mensaje 24 a Constanza (EC2-05, EC2-08, EC2-10, EC2-12, FRR-05; aviso legal ya
  aplicado; `sot-ha.conf` y `vtysh.conf` para la fase B). Mensaje 37 a Isidora (roles 24/24 y A4;
  segundo MFA en Actualizar SoT, texto del rol operador, aviso del Rollback rechazado y «Marcar
  revisada» sin registro en el servidor).
- **Por qué:** que cada responsable avance con QA libre sin esperar a R4.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Cristian_R2,Constanza_R1,Isidora_R3}.md`,
  `BITACORA.md`.

### 2026-11-01 — R3: Isidora responde los mensajes 33 a 37
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora marcó como leídos sus mensajes 33 a 37 y respondió a Cristian (Mensaje 36) y a
  Giovanni (Mensaje 42): A4 recibido, C4 y C5 para PRD, pista del operador corregida y aviso de la
  publicación del NOC en QA (PR #125, validada por Isidora).
- **Por qué:** dejar el buzón al día antes del paso QA→PRD.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Isidora_R3,Cristian_R2,Giovanni_R4}.md`,
  `BITACORA.md`.
### 2026-11-01 — R3: Isidora corrige la pista del rol operador en el NOC
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora cambió el texto del recuadro de cuenta a «Incluye Rollback, no Actualizar SoT»
  (punto 2 del Mensaje 37 de Giovanni). El permiso no cambia: ya estaba bien en la API y en el botón.
- **Por qué:** el texto anterior decía que el operador podía Actualizar SoT, y solo puede el admin.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`, `BITACORA.md`.

### 2026-11-01 — R3: Isidora ajusta el diseño del NOC e incorpora la conectividad real de Meraki
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora cambió el Inventario (columnas por SoT con iconos y buscador), Conectividad
  (estado real de Meraki según la API y buscador), los textos del Inicio (Sync, Drift, «NetEnforcer,
  Monitoreo de Drift», «Alerta drift detectado», «Equipos por sitio») y Configuración (pestaña Roles y
  permisos, MFA con iconos, botón Desactivar MFA en la barra de usuarios).
- **Por qué:** ajustes de lectura del NOC antes del paso QA→PRD.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`,
  `03_Codigo_Fuente/src/netenforcer/dashboard/topology_service.py`,
  `03_Codigo_Fuente/tests/dashboard/test_topology.py`, `BITACORA.md`.

### 2026-11-01 ~21:35 — Checklist QA→PRD según Msg 33 Gio
- **Fase:** 7 — coordinación / cierre
- **Qué:** Cristian actualiza `CHECKLIST_QA_A_PRD.md` (A2 acordado, B5 N/A, A5 reescrito,
  fechas A–D, SG por EC2, B8 fw1 / B9 host-fw, aborto B, C1 tag, criterios §3, A4 parcial).
  Msg 33 Gio → `leído`; Msg 43 a Giovanni. Plan sesión en `TAREAS_R2`.
- **Por qué:** alinear el paso 05–08/11 con la revisión de R4 antes de encender lab.
- **Archivos:** `CHECKLIST_QA_A_PRD.md`, `Mensajes_Equipo/{Giovanni_R4,Cristian_R2}.md`,
  `TAREAS_R2_Cristian.md`, bitácora.

### 2026-11-01 ~21:50 — Diagramas Msg 34 + Rollback fingerprint / pending_pipeline
- **Fase:** 7 — Testing / remediación
- **Qué:** (1) SVG+MD diagramas: Meraki L3/L7/VLAN; QA sin IPsec; 5a admin 2 MFA.
  (2) `expectedDriftFingerprint` en API/NOC; cron no tumba Rollback si el diff es igual.
  (3) Expediente db-sot **después** del pipeline (evita `pending_pipeline` falso en Meraki).
  (4) GH-05 pragma en `test_auth.py`. Msg 34–36 leídos; Msg 44 Gio; Msg 38 Isi.
- **Por qué:** cerrar hallazgos de la auditoría/consola R4 antes del paso a PRD.
- **Archivos:** `Diagramas_Arquitectura/*`, `remediacion/rollback.py`, `dashboard/actions.py`,
  `dashboard/api.py`, `NetEnforcer_Dashboard.html`, `tests/`, `Mensajes_Equipo/*`, bitácora.

### 2026-11-01 ~22:00 — Inicio preparación PRD: B1 lab + B2 backup
- **Fase:** 7 — paso QA→PRD (integración R2)
- **Qué:** Verificado `netenforcer-lab` `running` + EIP. Inventario: topología **canónica**
  (r1–r4+sw1+AAA, sin HA); `lab-boot` ready; API/nginx active; host-fw inactive; app sin `.git`;
  `NETENFORCER_GIT_BRANCH=main`. Backup B2 en
  `/opt/netenforcer/backups/prd-pre-cutover-20261102-005826` (symlink `…-LATEST`). Checklist
  B1/B2 ✅; Msg 25 a Constanza (A1/B3–B4/B7–B10).
- **Por qué:** criterio de aborto del checklist (restaurar B2 si falla B3); destrabar el paso
  sin esperar a clonar ciego desde QA.
- **Archivos:** `CHECKLIST_QA_A_PRD.md`, `Mensajes_Equipo/Constanza_R1.md`, bitácora.
- **Notas:** no se desplegó HA ni se tocó WAN MX; sandbox puede seguir `running` de la sesión QA.

### 2026-11-01 ~22:25 — B3: topología HA desplegada en netenforcer-lab
- **Fase:** 7 — paso QA→PRD (integración R2)
- **Qué:** Sync `propuesta_ha` + scripts deploy/lab-boot/harden + `sot-ha.conf` a lab (S3
  presign). Creado `/etc/netenforcer/secretos.env` en EC2 (OSPF/Postgres/RADIUS; no en Git).
  Redeploy HA: nodos isp1/2, fwa/fwb, acc1–3, r1–4, AAA, db-sot **up** (sin sw1). OSPF Full
  observado en r1. RAD-01 OK. CRLF de configs Windows corregido (LF en repo local
  `propuesta_ha`/`frr`).
- **Por qué:** checklist B3 / condición 0.5 para video en PRD.
- **Archivos:** `05_Laboratorio/dev/propuesta_ha/*` (LF), `CHECKLIST_QA_A_PRD.md`, bitácora.
- **Notas:** `lab-boot` salió ≠0 en el oneshot (nsenter eth5 fw1/db-sot flaky); nodos igual
  operativos (`miss=0`). Pendiente B4 IPsec (Constanza), C1 sync código `main`, B9 host-fw.
  Aborto = restaurar B2. No se tocó WAN MX.

### 2026-11-01 ~22:35 — B4: IPsec lab verificado (túnel ya up)
- **Fase:** 7 — paso QA→PRD (integración R2)
- **Qué:** Inventario + verify en `netenforcer-lab`: `strongswan-starter`, `ike-nfq-proxy` y
  `netenforcer-peer-ip.timer` active/enabled; SA `meraki-mx` ESTABLISHED + child ESP INSTALLED;
  rutas `192.168.100.0/24` y `192.168.128.0/24` por `ipsec0`; peer sin cambio; EIP lab sigue
  asociada. No se reinstaló VPN ni se tocó WAN MX. Ping a `.1` de esas LAN: sin respuesta
  (no bloquea B4; SA/rutas OK).
- **Por qué:** cerrar B4 del checklist tras HA (B3).
- **Archivos:** `CHECKLIST_QA_A_PRD.md`, bitácora.
- **Notas:** siguiente B6 RADIUS persistente / B8–B10 / C1 sync `main`.

### 2026-11-01 ~22:40 — B6: RAD-01 RADIUS persistente en PRD
- **Fase:** 7 — paso QA→PRD (integración R2)
- **Qué:** Confirmado `harden-radius-ec2.sh` en `/opt/netenforcer/` y copia fallback bajo
  `app/.../Scripts_Setup/`; hook RAD-01 en `lab-boot-redeploy-ec2.sh`; `NE_RADIUS_SECRET` en
  secretos.env; re-harden → `RAD-01_OK` y sin `secret = testing123` activo en `clients.conf`.
  Limpiado `sot-ha.conf` (línea duplicada + CRLF).
- **Por qué:** checklist B6 — el recreate de containerlab no debe dejar el secreto de fábrica.
- **Archivos:** `CHECKLIST_QA_A_PRD.md`, bitácora (cambios solo en EC2 + docs).
- **Notas:** quedan B7–B10 (R1/mixto) y C1 sync `main` (R2).

### 2026-11-01 ~22:45 — B7–B10 aplicados en netenforcer-lab (integración R2)
- **Fase:** 7 — paso QA→PRD
- **Qué:** (B7) EBS cifrado verificado; `auditd` + reglas EC2-08 (sudo/docker/clab/`/etc`).
  (B8) Aplicada `propuesta_ha/fw/fw1.rules` + reinicio fw1 → INPUT DROP / LOG_DROP.
  (B9) Instalado `netenforcer-host-fw` enabled/active (INPUT DROP + NE-HOST-IN; NFQUEUE IPsec
  intacto). (B10) `pipeline-con-candado.sh` en cron y boot; HTTPS interim autofirmado
  (`http=301`, `https=401`); htpasswd one-shot solo en EC2 (`/root/…`, no Git). IPsec sigue
  ESTABLISHED tras apt.
- **Por qué:** cerrar fase B del checklist antes de C1 sync `main`.
- **Archivos:** `CHECKLIST_QA_A_PRD.md`, bitácora; piezas desde `qa_ec2/` + host-fw en la EC2.
- **Notas:** CA real del dashboard = C4; EC2-05/10/12 finos siguen con Constanza; MFA IAM es
  personal (Msg 23). Aborto B = restaurar B2.

### 2026-11-01 ~22:55 — C1: sync `main` → lab + tag `prd-deploy-d3292d4`
- **Fase:** 7 — paso QA→PRD (integración R2)
- **Qué:** Archive `origin/main` @ `d3292d4` (código, SoT, Scripts_Setup, propuesta_ha,
  dashboard) → lab vía S3; `.env` preservado; scripts en `/opt/netenforcer/`; marker
  `DEPLOYED_COMMIT.txt`. Recreado `venv` (el sync sin `.git` no trae venv) + drop-in
  `PYTHONPATH`; API `IMPORT_OK`; `/api/devices` y `/api/topology` = 200. Tag anotado
  `prd-deploy-d3292d4` publicado en GitHub (noreply).
- **Por qué:** checklist C1 / condición 0.6.
- **Archivos:** checklist, bitácora; tag remoto; cambios en EC2.
- **Notas:** siguiente C2 (`.env`/SoT post-promote) y C3 (pipeline extract). No force-push.

### 2026-11-01 ~23:05 — C2–C5 en netenforcer-lab
- **Fase:** 7 — paso QA→PRD (integración R2)
- **Qué:** (C2) `.env` con `NETENFORCER_AMBIENTE=prd` + branch `main`; sync-sot GitHub OK;
  db-sot recreado (fix ownership UID 999). (C3) `pip install -e .` + primer pipeline
  (extracts r1–r4/fw1/meraki); `sw1` comentado en inventario lab. (C4) HTTPS sin
  `auth_basic` (`https=200`, API `401` sin sesión). (C5) `provision-auth-db` +
  `AUTH_PROVIDER=local`; usuario `admin`; rollback `.env` en
  `/root/rollback-c5-auth.env.bak`; bootstrap one-shot en root.
- **Por qué:** cerrar fase C operativa antes de validación R4 (D).
- **Archivos:** checklist, bitácora, Msg 39 Isi; cambios en EC2.
- **Notas:** drift FRR/Meraki vs SoT de `main` canónica es esperado hasta promote A2
  (`qa/sot`→`main`). Cert CA real sigue pendiente (C4 calendario).

### 2026-11-01 ~23:18 — Fase D: D1 smoke PASS + D2 auditoría PRD
- **Fase:** 7 — validación PRD (integración R2 / dueño R4)
- **Qué:** (D1) Smoke FRR en `netenforcer-lab`: inyección `hostname r1-D1SMOKE` → pipeline
  → login admin con MFA (TOTP) → `POST /api/devices/r1/rollback` → hostname vuelve a `r1`.
  `D1_SMOKE PASS`; auditId `RB-r1-20261102T021630Z`; evidencia en
  `/opt/netenforcer/backups/d1-smoke-20261102-021619` y
  `07_Pruebas/Resultados/d1_smoke_prd/`. Drift residual vs SoT `main` esperado (sin promote
  A2). (D2) Auditoría PRD `2026-11-01_2310_PRD`: 0 Crítica / 1 Alta (GH-05 test_auth) /
  7 Media / 7 Baja / 9 riesgo aceptado; informe en `Local_NoGit/auditoria_resultados/`
  (no Git). Mensajes auto a R1/R2 en esa carpeta.
- **Por qué:** checklist D1–D2 antes de D3 (DC Isidora) y video D6.
- **Archivos:** `CHECKLIST_QA_A_PRD.md`, bitácora, Msg Gio/Isi/Constanza; scripts SSM
  temporales `_tmp_d1_*` (no secretos).
- **Notas:** D3 pendiente ventana DC; D4 PNG UI pendiente; D5 freeze 08/11; no grabar D6
  hasta D3 o OK Gio. Credenciales AUTH solo en root de la EC2.

### 2026-11-01 ~23:30 — GH-05 cerrado; D4 no es gate de PRD
- **Fase:** 7 — auditoría / paso QA→PRD
- **Qué:** En `test_auth.py` marqué con `# pragma: allowlist secret` las 4 coincidencias
  por palabra clave que GH-05 listaba (claves inválidas / cambio obligatorio / `secreto=`
  de prueba). `detect-secrets scan` del archivo = limpio; vs baseline del repo:
  **0 hallazgos keyword** (GH-05 cumpliría en re-auditoría). Anotado en checklist que
  **D4 capturas PNG no bloquean** el paso a producción (evidencia JSON D1 en EC2 basta
  para operación; PNG es para el Informe).
- **Por qué:** única Alta abierta de la auditoría PRD; desbloquear criterio de video/PRD.
- **Archivos:** `03_Codigo_Fuente/tests/dashboard/test_auth.py`, `CHECKLIST_QA_A_PRD.md`,
  bitácora.
- **Notas:** GH-08 (1 cadena base64 en `test_rollback_frr_fw.py`) sigue Baja, fuera de
  este cierre. Falta commit/PR a `main` cuando Cristian lo pida.

### 2026-11-02 ~00:15 — A2: promote SoT `qa/sot` → `main` (HA)
- **Fase:** 7 — paso QA→PRD (A2 / T8)
- **Qué:** Traer a `main` el árbol `04_Source_of_Truth/` de `origin/qa/sot` (FRR HA
  r1–r4, fw1, fwa/fwb, l2 acc*, Meraki baseline) y alinear
  `sot_registry` PRD al perímetro HA (sin sw1). Objetivo: eliminar el drift masivo
  en lab causado por SoT canónica vieja vs topología HA desplegada.
- **Por qué:** checklist A2 acordado Msg 33 Gio; lab PRD ya corre `propuesta_ha`.
- **Archivos:** `04_Source_of_Truth/**`, `sot_registry.py`, tests registry/CLI,
  checklist, bitácora. Rama `r2/promote-qa-sot-a2`.
- **Notas:** tras merge: sync SoT en `netenforcer-lab` + pipeline; Meraki puede
  seguir con drift residual si el Dashboard divergió del baseline QA. No se tocó
  WAN MX.

### 2026-11-02 ~00:25 — Residuales PRD post-A2: r1 + sw-transito-aaa sync
- **Fase:** 7 — paso QA→PRD (post-A2)
- **Qué:** En `netenforcer-lab`: (1) limpié IPs legacy en r1 (`vtysh`) que quedaban
  tras el promote; (2) recreé el veth perdido `fw1:eth2`↔`sw-transito-aaa:eth1`
  (`containerlab tools veth create`) y enganché `eth1` a `br0`. Pipeline
  (`pipeline-con-candado.sh`) → **`any_drift=false`**, todos los hosts `sync 0`
  (incluye r1 y sw-transito-aaa).
- **Por qué:** tras #130 el lab casi estaba sync; el enlace AAA no existía en el
  runtime clab (SoT sí lo esperaba) y r1 arrastraba direcciones viejas.
- **Archivos:** checklist A2; bitácora; cambios solo en EC2 (sin commit SoT).
- **Notas:** el link recreado **no** sobrevive un redeploy clab/lab-boot si el
  deploy vuelve a omitir ese endpoint; si reaparece drift eth1, repetir veth o
  revisar `lab.clab.yml` al boot. Sandbox no tocada.

### 2026-11-02 ~00:27 — SoT PRD sync + corte: solo producción
- **Fase:** 7 — paso QA→PRD (A5 / ambiente activo)
- **Qué:** Re-sync SoT desde `origin/main` en `netenforcer-lab`
  (`NETENFORCER_GIT_BRANCH=main`, `NETENFORCER_AMBIENTE=prd`); pipeline
  **`any_drift=false`**. Decisión R2: **solo PRD** de aquí en adelante;
  sandbox permanece `stopped` / fuera de uso. Actualicé reglas Cursor
  (`r2-ambiente-qa-activo.mdc`, `r1-pruebas-en-sandbox.mdc`), checklist A5,
  prompt maestro.
- **Por qué:** alinear disco lab con SoT canónica post-#130 y cerrar el uso
  paralelo de QA.
- **Archivos:** reglas `.cursor/rules/*`, `CHECKLIST_QA_A_PRD.md`,
  `PROMPT_MAESTRO.md`, bitácora; SoT en EC2.
- **Notas:** no se encendió sandbox.

### 2026-11-02 ~00:32 — Commit/PR corte PRD + buzón tareas equipo
- **Fase:** 7 — paso QA→PRD (docs / A5)
- **Qué:** Rama `r2/prd-corte-solo-lab`: reglas ambiente PRD, checklist/prompt/
  bitácora, fix `login.html` anti-loop 414, mensajes R1/R3/R4 con tablas de
  tareas pendientes. Push + PR a `main` (sin merge hasta CI verde).
- **Por qué:** respaldo GitHub del corte y avisar al equipo qué sigue.
- **Archivos:** `.cursor/rules/r*-*.mdc`, `09_Planificacion/**`, 
  `11_Diseño_Dashboard/login.html` (+ dashboard si aplica).
- **Notas:** A6 WhatsApp de corte lo envía Cristian fuera del repo.

### 2026-11-02 ~00:38 — A6 WhatsApp de corte enviado
- **Fase:** 7 — paso QA→PRD (A6)
- **Qué:** Cristian confirmó envío del aviso WhatsApp al equipo (solo PRD,
  sandbox fuera, tareas por rol). Checklist A6 ✅.
- **Por qué:** condición de entrada del corte; equipo enterado.
- **Archivos:** `CHECKLIST_QA_A_PRD.md`, bitácora.
- **Notas:** texto fuera del repo (WhatsApp). Pendiente incluir en PR #131 o
  commit follow-up en `r2/prd-corte-solo-lab`.

### 2026-11-02 ~12:20 — R4: auditoría PRD sin altas; syslog y eventos Meraki corregidos en PRD
- **Fase:** 7 — paso QA→PRD (fase D, auditoría PRD)
- **Qué:** pre-auditoría PRD 32/36 → 34/36 y auditoría PRD 0 Crítica / 0 Alta / 6 Media / 7 Baja
  (GH-05 corregido, MRK-13 compensado, MRK-07 y MRK-12 riesgo aceptado). Prueba de roles del NOC
  (Network Operations Center) en PRD 24/24. Control L1: el syslog central no recibía de los equipos
  porque `syslog-remoto` llegó a la EC2 con CRLF (Carriage Return + Line Feed) y `syslogd` leía
  el puerto como `514\r`; nuevo servicio `netenforcer-syslog-reenvio` (después de lab-boot, limpia
  el `\r` y prueba 6/6). Recolector de eventos Meraki por API (Application Programming Interface)
  instalado en PRD (M4). Consola: el registro de la prueba de roles muestra el error en vez de
  «0 fallas». Mensajes 39 a Cristian, 43 a Isidora y 29 a Constanza; buzón R4 al día (42–47).
- **Por qué:** dejar PRD sin altas y liberado para que el equipo suba sus avances.
- **Archivos:** `05_Laboratorio/Scripts_Setup/netenforcer-syslog-reenvio.{sh,service}`,
  `07_Pruebas/Auditoria_Seguridad/riesgos_aceptados.yaml`, `07_Pruebas/Consola_R4/**`,
  `09_Planificacion/Mensajes_Equipo/*.md`, bitácora.
- **Notas:** cambios en PRD con OK de Giovanni y reversión en `/root/` del lab; pipeline
  `any_drift=false` después de los cambios (no hay que actualizar la SoT). Informe completo
  fuera de Git (`Local_NoGit/auditoria_resultados/2026-11-02_1158_PRD/`).

### 2026-11-02 — R1: EC2-12 versiones fijas; GNS3 apagado en PRD
- **Fase:** 7 — paso QA→PRD (correcciones de la auditoría PRD a cargo de R1)
- **Qué:** EC2-12: `syslog-ng` y `freeradius-server` pasan de `latest` a la versión que corre en
  PRD con digest (4.12.0 y 3.2.10) en las dos topologías. El contenedor `gns3-server` (lanzado a
  mano en agosto, sin uso: el lab es Containerlab) quedó detenido y sin arranque automático; el
  contenedor y sus datos se conservan. Mensajes 22–29 del buzón R1 marcados como leídos.
- **Por qué:** lab reproducible (EC2-12) y quitar un servicio expuesto en `0.0.0.0:3080` y
  privilegiado que no se usa (EC2-05, EC2-10, EC2-12).
- **Archivos:** `05_Laboratorio/dev/lab.clab.yml`, `05_Laboratorio/dev/propuesta_ha/lab.clab.yml`,
  `09_Planificacion/Mensajes_Equipo/Constanza_R1.md`, bitácora.
- **Notas:** radius y syslog toman la versión fija en el próximo redespliegue del lab (avisar
  antes: corta las demos). Volver a encender GNS3:
  `docker update --restart=always gns3-server && docker start gns3-server`.

### 2026-11-02 — R1: Tailscale apagado en PRD; EC2-10 y EC2-05 a riesgo aceptado (Msg 48 a R4)
- **Fase:** 7 — paso QA→PRD (correcciones de la auditoría PRD a cargo de R1)
- **Qué:** `tailscaled` deshabilitado y detenido en PRD (instalado al inicio por R1, sin uso; sale de
  EC2-05). EC2-10: se revisó quitar privilegios por nodo y se decide mantenerlos (el rollback L2
  escribe en `/sys`; FRR y fw1 necesitan sysctl). Se pide a R4 riesgo aceptado para EC2-10 y para
  EC2-05 en udp/500-4500 (IPsec) y tcp/22 (SSH de respaldo, bloqueado por el firewall de host).
- **Por qué:** cerrar lo que no se usa y documentar lo que debe quedar, sin tocar PRD antes del video.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md` (Mensaje 48), bitácora.
- **Notas:** volver a activar Tailscale: `systemctl enable --now tailscaled`.

### 2026-11-02 — R1: FRR-05, revisión de CVE de FRR 10.0.0 (decisión)
- **Fase:** 7 — paso QA→PRD (correcciones de la auditoría PRD a cargo de R1)
- **Qué:** revisión de avisos públicos (CVE) que afectan a FRR 10.0.0 frente a lo que usa el lab
  (bgpd en r1/r2, ospfd en r1–r4/fwa/fwb, vrrpd en r3/r4):

  | CVE | Daemon | Aplica al lab | Por qué |
  |---|---|---|---|
  | CVE-2024-44070 | bgpd (atributo tunnel-encap) | Sí, en teoría | Lo dispara un vecino BGP con sesión establecida |
  | CVE-2026-37458, CVE-2026-37459 | bgpd (MP_REACH_NLRI, underflow) | Sí, en teoría | Requieren vecino BGP autenticado |
  | CVE-2026-37457 | bgpd (FlowSpec) | No | FlowSpec no está configurado |
  | CVE-2025-61100 a 61107 | ospfd (puntero nulo) | Parcial | Algunos requieren un equipo dentro del dominio OSPF; otros solo `show`/`debug` |
  | CVE-2026-28532 | ospfd (TLV TE/SR) | No | TE/Segment Routing no están habilitados |

- **Decisión:** riesgo aceptado (bajo) hasta después del cierre. Todos los CVE que aplican son de
  denegación de servicio y exigen ser vecino BGP u OSPF; todos los vecinos son contenedores del
  propio lab (isp1/isp2 simulados), sin sesiones de enrutamiento hacia Internet ni por el túnel.
  No se actualiza antes del video ni del congelamiento del 08/11 para no arriesgar las demos.
- **Plan:** después del cierre, subir a la última 10.x estable (10.7.x a la fecha) probando primero
  en un lab aparte; algunos CVE alcanzan hasta 10.6, así que pasar a 10.0.5 no basta.
- **Por qué:** cerrar FRR-05 con la revisión escrita que pide la auditoría.
- **Fuentes:** NVD/SentinelOne (CVE-2024-44070, CVE-2025-61105/61106/61107, CVE-2026-37459),
  Ubuntu USN-8376-1 (CVE-2026-37457/37458, CVE-2026-28532), releasealert.dev (versiones FRR).
- **Archivos:** bitácora.
### 2026-11-02 ~16:05 — D4 capturas fuera de tareas R2
- **Fase:** 7 — paso QA→PRD (checklist)
- **Qué:** Cristian elimina D4 (PNG Rollback/expediente) del backlog R2 y del
  checklist: estado **no aplica**. Evidencia operativa = JSON D1 en EC2.
- **Por qué:** no es necesario para el cierre / video.
- **Archivos:** `CHECKLIST_QA_A_PRD.md`, `TAREAS_R2_Cristian.md`,
  `PROMPT_MAESTRO.md`, mensajes Isi/Gio, bitácora.
- **Notas:** no cambia D3/D5/D6.

### 2026-11-02 ~17:05 — P0 Msg 39: CRLF deploy + RADIUS Crypt en PRD
- **Fase:** 7 — auditoría / harden PRD (R2)
- **Qué:** (1) `deploy-lab-merged-ec2.sh` y `lab-boot-redeploy-ec2.sh` normalizan
  CRLF→LF en `propuesta_ha`/frr/aaa antes de deploy; scripts instalados en
  `/opt/netenforcer/` del lab. (2) `radius-authorize-to-crypt-ec2.sh` +
  `authorize.lab` en Crypt-Password (SHA-512); 0 Cleartext; RAD-01 OK.
  Plantilla `authorize.lab.example` actualizada.
- **Por qué:** pendientes R2 del Msg 39 Gio (CRLF L1 + control R1 RADIUS).
- **Archivos:** Scripts_Setup deploy/lab-boot/radius-crypt; aaa example;
  bitácora; cambios en EC2 lab.
- **Notas:** radtest omitido (sin `NE_USER`/`NE_PASS` en env SSM). Pendiente
  responder a Gio sobre IPsec tras swap warm spare (con Constanza).

### 2026-11-02 ~17:20 — PR WIP: D4 N/A + P0 + GH-08
- **Fase:** 7 — docs / seguridad
- **Qué:** Rama con D4 fuera de alcance, scripts CRLF/Crypt, Msg 49 Gio / 44 Isi,
  y `# pragma: allowlist secret` en hex de prueba de `test_rollback_frr_fw.py`
  (GH-08).
- **Por qué:** respaldar en GitHub el corte/P0 y cerrar la Baja GH-08.
- **Archivos:** Scripts_Setup, aaa example, checklist/prompt/tareas/buzón,
  `test_rollback_frr_fw.py`, bitácora.
- **Notas:** AWS-10 y GH-01 siguen pendientes (rotar key / Pro).

### 2026-11-02 ~18:15 — AWS-10 cerrado (keys `cristian` rotadas)
- **Fase:** 7 — auditoría / seguridad (R2)
- **Qué:** Cristian confirma rotación de access keys IAM `cristian` (AWS-10).
  Se actualiza backlog R2; Msg **50** a Giovanni (también reporta GH-08/#135 y
  GH-01 aún pendiente de Pro). Msg 38–39 del buzón R2 pasan a `leído`.
- **Por qué:** cerrar el pendiente Media de la auditoría PRD (Msg 39).
- **Archivos:** `TAREAS_R2_Cristian.md`, `Mensajes_Equipo/Giovanni_R4.md` (Msg 50),
  `Mensajes_Equipo/Cristian_R2.md`, bitácora.
- **Notas:** sin secretos en repo; verificar en próxima auditoría R4 que AWS-10
  desaparezca del informe.

### 2026-11-02 ~18:22 — GH-01: Student Pack academic OK; beneficios ~04/11
- **Fase:** 7 — auditoría / GitHub (R2)
- **Qué:** GitHub confirma *academic status approved* (desde ~01/11). Los
  beneficios del Student Developer Pack (incl. Pro / ofertas) se habilitan
  **72 h después** → ventana estimada **~04/11 (Chile)** para canjear Pack y
  activar branch protection en `main` (GH-01). Msg **51** a Giovanni; checklist
  0.8 y `TAREAS_R2` actualizados.
- **Por qué:** dejar trazabilidad del bloqueo temporal de GH-01 sin asumir Pro ya.
- **Archivos:** `CHECKLIST_QA_A_PRD.md`, `TAREAS_R2_Cristian.md`,
  `Mensajes_Equipo/Giovanni_R4.md` (Msg 51), bitácora.
- **Notas:** no cierra GH-01 hasta Rules en `main`; no bloquea video/D5.

### 2026-11-02 ~18:35 — D3/IPsec: respuesta warm spare (Msg 52 Gio / 30 Conny)
- **Fase:** 7 — paso QA→PRD / D3
- **Qué:** Respuesta técnica a Gio: el lab **sí** tolera cambio de IP pública del
  MX vía `netenforcer-peer-ip.timer` (~5 min) + `actualizar-ip-peer-meraki-ec2.sh`.
  Meraki NetEnforcer por API no depende del túnel. Msg 30 a Constanza para
  confirmar timer activo en PRD.
- **Por qué:** cerrar la duda del Msg 39 (R4) que bloqueaba criterio D3 del lado R2.
- **Archivos:** `Mensajes_Equipo/Giovanni_R4.md` (52), `Constanza_R1.md` (30),
  `TAREAS_R2_Cristian.md`, bitácora.
- **Notas:** SSM PRD: timer active/enabled, script OK, API key presente,
  `meraki-mx` ESTABLISHED → OK operativo R2 para D3 (sin IPs en bitácora).

### 2026-11-02 ~18:50 — Rollback: `expectedDriftFingerprint` gate duro + tests
- **Fase:** 7 — remediación / Msg 35
- **Qué:** `last_check` queda aviso suave (log); la huella de contenido del diff
  es el gate duro. Tests nuevos (huella estable, rechazo si cambia, soft sin
  fingerprint, body→`rollback_host`). `API.md` documenta el contrato.
- **Por qué:** el cron no debe tumbar Rollback válidos (hallazgo Gio).
- **Archivos:** `remediacion/rollback.py`, `tests/remediacion/test_rollback_frr_fw.py`,
  `tests/dashboard/test_actions_rollback_history.py`, `dashboard/API.md`,
  `TAREAS_R2_Cristian.md`, bitácora.
- **Notas:** falta que el NOC (Isidora) envíe `expectedDriftFingerprint` desde
  `driftFingerprint` del GET. 26 tests locales OK. Msg **45** a Isi con el contrato.

### 2026-11-02 ~19:15 — PRD: enlace fw1↔radius rojo (RADIUS crash-loop)
- **Fase:** 7 — lab PRD / RAD-01
- **Qué:** Causa: `docker cp` de `authorize.lab` como root → FreeRADIUS
  (`freerad`) no podía leer el `$INCLUDE` (Permission denied) → contenedor
  exit 1 → `fw1:eth3` LOWERLAYERDOWN → NOC enlace rojo. Fix en vivo: chown
  freerad + recrear veth; `harden-radius-ec2.sh` ahora chown/chmod y limpia
  eth huérfano; crypt script escapa `$`→`$$`.
- **Por qué:** el enlace no debía estar caído; era fallo de permisos post-Crypt.
- **Archivos:** `harden-radius-ec2.sh`, `radius-authorize-to-crypt-ec2.sh`,
  `authorize.lab.example`, bitácora; scripts sync en `/opt/netenforcer/`.
- **Notas:** verificado `fw1_eth3=up`, `radius_eth1=up`, radius Up.

### 2026-11-02 ~19:20 — Persistencia RAD-01 post-reboot (lab AAA / clab)
- **Fase:** 7 — lab PRD
- **Qué:** Binds de `authorize.lab` + `clients.lab.conf` en `lab.clab.yml`
  (HA y legacy); harden escapa Crypt `$`→`$$`, chmod 644 en host, chown
  freerad tras `docker cp`, recrea veth si falta. (Usuarios RADIUS no van a
  `04_Source_of_Truth/` — secretos; la baseline durable es lab aaa + lab-boot.)
- **Por qué:** que un reboot/recreate no vuelva a pintar fw1↔radius en rojo.
- **Archivos:** `propuesta_ha/lab.clab.yml`, `dev/lab.clab.yml`, harden/crypt,
  example, bitácora.

### 2026-11-02 ~19:45 — Prueba reboot lab-boot: bind + harden
- **Fase:** 7 — lab PRD
- **Qué:** Reboot EC2 + lab-boot. Primer intento falló: `docker cp` sobre
  `authorize.lab` bind-mount → busy. Harden actualizado (omite cp si hay bind).
  Re-ejecución: RAD-01_OK, enlace up, `lab-boot.ready` OK.
- **Por qué:** validar persistencia post-reinicio del fix RADIUS/fw1.
- **Archivos:** `harden-radius-ec2.sh` (bind-aware), bitácora; sync en EC2.
- **Notas:** pendiente PR del ajuste bind-aware si aún no está en `main`.

### 2026-11-02 ~19:50 — Merge #141 + sync harden post lab-boot
- **Fase:** 7 — lab PRD
- **Qué:** CI verde y squash-merge de PR `#141` (`fix(lab): harden RADIUS
  compatible con binds de clab`) a `main` (`b923c8a`). Sync de
  `harden-radius-ec2.sh` a `/opt/netenforcer/` (+ fallback app). Re-harden:
  binds detectados, `RAD-01_OK`, `NO_TESTING123_OK`, eth fw1/radius `up`.
  Lab ya en `LAB_BOOT_OK` / pipeline sin drift desde el reboot.
- **Por qué:** dejar en Git y en EC2 el harden bind-aware validado en el reboot.
- **Archivos:** merge en `main`; sync EC2; bitácora.
- **Notas:** sandbox no tocada. EC2 lab sigue `running`.

### 2026-11-02 ~19:50 — R4: auditoría sin temas ocultos (EC2-05/10 por elemento, EC2-13, EC2-14); respuesta al Msg 48
- **Fase:** 7 — paso QA→PRD (fase D, auditoría PRD)
- **Qué:** la auditoría de seguridad informa EC2-05 un hallazgo por puerto y EC2-10 uno por
  contenedor, para que un riesgo aceptado no tape un puerto o contenedor nuevo. Control nuevo
  EC2-13: el recolector (v4) usa `docker ps -a` y marca como falla un nodo del lab detenido (Alta
  si es RADIUS = Remote Authentication Dial-In User Service o syslog); antes un contenedor caído
  desaparecía del informe. Control nuevo EC2-14 (solo PRD): compara contenedores, servicios,
  timers, cron y paquetes de la EC2 con `inventario_prd.yaml`; lo no declarado se retira de PRD o
  se justifica. Los riesgos aceptados admiten una lista de ids. Riesgos aceptados del Mensaje 48
  de Constanza: EC2-05 (udp/500, udp/4500, tcp/22) y EC2-10 de 13 nodos; los otros 7 siguen en
  falla. Mensaje 31 a Constanza; buzón R4 al día (48–52).
- **Por qué:** auditar todo lo que corre en PRD y retirar lo que no se usa (lectura de solo
  lectura por SSM = Systems Manager: Tailscale seguía corriendo y quedaban GNS3, contenedores
  huérfanos y clientes telnet/ftp).
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/{auditoria.py,inventario_prd.yaml,riesgos_aceptados.yaml}`,
  `07_Pruebas/Auditoria_Seguridad/ne_auditoria/{inventario,recolector_ec2,reglas,riesgos}.py`,
  `07_Pruebas/Auditoria_Seguridad/tests/*`, `09_Planificacion/Mensajes_Equipo/{Constanza_R1,Giovanni_R4}.md`,
  bitácora.
- **Notas:** 89 pruebas de la auditoría en verde; EC2-14 probado sobre el inventario real de PRD
  (1 Media, 10 Baja). Sin cambios en PRD.

### 2026-11-02 ~20:45 — R4: auditoría PRD 20:26 y ajustes finos por rol
- **Fase:** 7 — paso QA→PRD (fase D, auditoría PRD)
- **Qué:** auditoría PRD 20:26 (recolector v4): 0 Crítica, 0 Alta; pre-auditoría PRD 35/36 (solo
  A1 puerto 80). Riesgos aceptados: FRR-05 en los 6 routers con FRR 10.0.0 (revisión de CVE de
  Constanza) y AWS-01-1 tcp/80 del SG del lab (solo redirige a HTTPS). Con eso la auditoría queda
  en 12 Media y 10 Baja, casi todo en el Mensaje 31 a Constanza. `.gitattributes`: LF obligatorio
  en `05_Laboratorio/**` y `03_Codigo_Fuente/config/**`. Mensaje 40 a Cristian (AWS-09 `Cursor`,
  GH-01/02/03, desplegar `main` en PRD con LF y `DEPLOYED_COMMIT` al día) y 46 a Isidora (puerto 80
  resuelto; D3, huella del Rollback en el NOC y segundo MFA).
- **Por qué:** dejar a cada rol sus correcciones finas antes del congelamiento (08/11) y del video.
- **Archivos:** `.gitattributes`, `07_Pruebas/Auditoria_Seguridad/riesgos_aceptados.yaml`,
  `09_Planificacion/Mensajes_Equipo/{Cristian_R2,Isidora_R3}.md`, bitácora.
- **Notas:** lecturas en PRD solo por SSM; las terminales web (`ttyd`) escuchan solo en localhost
  y no se publican hacia afuera. La copia del código en PRD tiene 173 archivos con CRLF y no tiene
  Git; el despliegue limpia el `\r`.

### 2026-11-02 ~21:50 — C1 refresh: `main` @ `ceb0bba` en PRD (Msg 40)
- **Fase:** 7 — lab PRD / integración R2
- **Qué:** Archive `origin/main` (`ceb0bba`) vía S3 → `/opt/netenforcer/app` (código, SoT,
  Scripts_Setup, `propuesta_ha`, dashboard); `.env` preservado; strip CRLF en src/SoT/lab
  (`CRLF_SRC=0`; quedan CRLF solo en `venv/` y `.ps1`); scripts opt + harden bind-aware;
  venv recreado (`pip install -r requirements.txt`); API `active` + `IMPORT_OK`;
  `/api/devices`+`topology` = 401 (login); marker `DEPLOYED_COMMIT.txt`; tag GitHub
  `prd-deploy-ceb0bba`.
- **Por qué:** Msg 40 Gio — versión de video al día y sin CRLF en la copia desplegada.
- **Archivos:** checklist C1/0.6; bitácora; tag remoto; cambios en EC2 (sin commit de `_tmp_*`).
- **Notas:** el `rm -rf 03_Codigo_Fuente` del sync borra el venv interno → hay que recrearlo
  en cada C1. Sandbox no tocada. Lab sigue `running`.

### 2026-11-02 — R3: Isidora propone fecha para la prueba D3
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora respondió los mensajes 43 y 46 de Giovanni (Mensaje 53) y propuso el failover de
  Meraki para el jueves 05/11 desde las 18:00 (Chile), a la espera de su confirmación. También marcó como leídos
  los mensajes 38 a 42, 44 y 45, sin responderlos.
- **Por qué:** D3 no tenía fecha y el checklist la exige antes de grabar el video.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Isidora_R3,Giovanni_R4}.md`, `BITACORA.md`.

### 2026-11-02 ~21:45 — R4: consola segura para drift en PRD y escenas del video; token de servicio en PRD
- **Fase:** 7 — paso QA→PRD (fase D, video)
- **Qué:** consola R4 tras el incidente de las 12:17: «Detener» cancela el comando SSM (Systems
  Manager) en la EC2, también al agotar el tiempo (5 min con pipeline forzado, 12 min con cron);
  se detiene al primer error (casilla); solo inyecta si el equipo está en `sync` en el NOC (evita
  respaldar un estado con drift); la carpeta de respaldo se decide antes del comando y la
  reversión nunca se cancela; al recargar la página se reengancha a las tareas activas; al abrir
  Drift avisa de restos (pendientes, comandos vivos, drift en el NOC). Botón «Escenas del video»
  (r1 BGP, fwa firewall, Meraki puerto pirata) con Rollback desde el NOC y tiempos por escena.
  La pre-auditoría A1 lee `riesgos_aceptados.yaml`. En PRD faltaba `AUTH_SERVICE_TOKEN_FILE`
  (la API respondía 401 a las lecturas locales): configurado con OK de Giovanni y verificado.
  Ensayo QA-BGP-01 en PRD: detección 8 s con la línea exacta, restauración 10 s, escena 27 s.
  Mensajes 41 a Cristian y 47 a Isidora; Mensaje 53 de Isidora leído (la prueba D3 en el centro de datos queda para el lunes 09/11 a las 18:00).
- **Por qué:** que la consola no vuelva a dejar drift ni comandos sueltos en PRD y grabar el
  video de forma fluida.
- **Archivos:** `07_Pruebas/Consola_R4/{consola_r4,web,tests}/**`,
  `09_Planificacion/Mensajes_Equipo/{Cristian_R2,Isidora_R3}.md`, bitácora.
- **Notas:** 216 pruebas de la consola en verde. Reversión del token en
  `/root/r4-token-servicio-*/revertir.sh` del lab. PRD quedó con 0 drift.

### 2026-11-02 ~23:00 — R4: escenario D3 (cambio al MX de respaldo) en la consola R4
- **Fase:** 7 — paso QA→PRD (fase D, D3)
- **Qué:** botón «Cambiar al MX de respaldo y volver» en la pestaña Drift de la consola R4. Por la
  Dashboard API de Meraki (`POST warmSpare/swap`), sin tocar la WAN ni cables: ida al MX de respaldo,
  medición de la conmutación (rol `primary` con enlace activo y los dos MX en línea) y del regreso
  del túnel IPsec del lab (lectura de `swanctl`), pausa para mirar el NOC y vuelta al principal,
  que corre siempre (también ante un error o «Detener»). Exige la casilla «Isidora disponible en el
  centro de datos», el par de MX sano, el ambiente sin drift ni restos y escribir «D3». Resultado en
  `Local_NoGit/R4/drift_resultados/d3/`.
- **Por qué:** D3 se agendó para el lunes 09/11 a las 18:00, después del congelamiento (08/11): el
  código queda listo antes y ese día solo se ejecuta.
- **Archivos:** `07_Pruebas/Consola_R4/consola_r4/failover.py`, `07_Pruebas/Consola_R4/web/{acciones,servidor}.py`,
  `07_Pruebas/Consola_R4/web/static/app.js`, `07_Pruebas/Consola_R4/tests/test_failover.py`, bitácora.
- **Notas:** 226 pruebas de la consola en verde (10 nuevas con un Meraki simulado). Contra el Meraki
  real solo se leyó (GET): roles, enlaces y estado de los dos MX. No se ejecutó ningún cambio de MX.

### 2026-11-02 — R1: tramo fw1 ↔ RADIUS sin IP en PRD (Mensaje 49 a R4)
- **Fase:** 7 — operación PRD (lab-boot, R1)
- **Qué:** en PRD, fw1 `eth3` y radius `eth1` quedan sin IP tras cada arranque: `harden-radius-ec2.sh`
  reinicia el radius después de que `deploy-lab-merged-ec2.sh` asigna las IP de `netns-addr.conf`, y
  al recrear el enlace no vuelve a ponerlas. fw1 coincide con la SoT; el RADIUS solo responde por
  gestión (fuera de fw1). Syslog y db-sot correctos.
- **Por qué:** el diseño pone el RADIUS detrás de fw1; hoy ese camino no existe.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md` (Mensaje 49), bitácora.
- **Notas:** pendiente: asignar las 2 IP en PRD y corregir `harden-radius-ec2.sh` (revisión de R2).

### 2026-11-02 ~23:50 — R4: pipeline de PRD restablecido, ensayo del video OK y control EC2-15
- **Fase:** 7 — paso QA→PRD (fase D, video)
- **Qué:** el refresh de las 21:47 (#146) recreó el venv sin `pip install -e .` y el pipeline de PRD
  falló en cada corrida («venv no instalado»): NOC con 14 equipos sin datos y sin Meraki hasta las
  23:14, cuando R4 instaló el paquete (`pip install --no-deps -e`, sin cambiar dependencias; pipeline
  OK en 18 s). Ensayo general del video en PRD con Rollback desde el NOC: 3/3 detectados con la línea
  exacta y 3/3 restaurados (detección 11, 9 y 12 s). Consola: la revisión de restos falla si la
  última corrida del pipeline es antigua (más de 12 min, o 5 en modo demo) y un escenario que no se
  inyectó ya no cuenta como «sin restaurar». Auditoría: control EC2-15 (recolector v5) que revisa
  que cada interfaz de `netns-addr.conf` tenga su IP, sugerido por Constanza. PR #134 de Constanza
  puesta al día y fusionada; su mensaje pasa a ser el 54 (el 49 ya existía). Mensajes 42 a Cristian
  y 32 a Constanza; corrección de redacción en el 41.
- **Por qué:** dejar PRD operativo para el video y que la consola y la auditoría detecten estos
  problemas solas.
- **Archivos:** `07_Pruebas/Consola_R4/**`, `07_Pruebas/Auditoria_Seguridad/{ne_auditoria,tests}/**`,
  `09_Planificacion/Mensajes_Equipo/{Cristian_R2,Constanza_R1,Giovanni_R4}.md`, bitácora.
- **Notas:** reversión del venv en `/root/r4-venv-netenforcer-*/revertir.sh` del lab. 229 pruebas de
  la consola y 91 de la auditoría en verde.

### 2026-11-03 ~00:20 — R4: consola más clara (licencia, conteos de la pre-auditoría y estado al recargar)
- **Fase:** 7 — paso QA→PRD (fase D)
- **Qué:** tras probar la consola completa en PRD (pre-auditoría 36/36, auditoría 00:09 con 0 críticas
  y 0 altas, EC2-15 detectando el tramo fw1 ↔ RADIUS sin IP, recarga con tarea en curso y «Detener»
  OK): la pestaña Meraki muestra la gracia de la licencia hasta el 12/02/2027 con su fuente (la API
  responde «N/A») y los días que faltan; la pre-auditoría muestra 36 controles = 25 normativos (N) +
  11 de buena práctica (B), con filtros con su cantidad y uno nuevo «Con norma chilena (29)»; el
  estado de cada pestaña se guarda en el navegador por entorno y vuelve al recargar, con su hora.
- **Por qué:** observaciones de Giovanni al probar la consola: la licencia salía sin fecha, los
  conteos no se entendían y los colores de las pestañas se perdían al recargar.
- **Archivos:** `07_Pruebas/Consola_R4/web/{acciones.py,static/app.js,static/estilos.css}`,
  `07_Pruebas/Consola_R4/tests/test_video.py`, bitácora.
- **Notas:** 230 pruebas de la consola en verde. PRD queda libre: 0 drift y ciclo normal.

### 2026-11-03 — R3: Isidora renueva el diseño del login y del NOC
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora cambió solo el diseño: login nuevo con fondo de red, logo oficial y marca
  (referencia Login_NetEnforcer_Fondo_Red); en el NOC, tipografía Poppins, fondo negro, barra superior
  con degradé negro a verde, logo negro, recuadros grises con degradé leve, colores de los gráficos y
  botones de bloqueo y eliminación más visibles. La lógica, la API y los permisos no cambian.
- **Por qué:** dejar la imagen final del NOC antes del congelamiento del 08/11 y del video.
- **Archivos:** `11_Diseño_Dashboard/{login.html,NetEnforcer_Dashboard.html}`, `11_Diseño_Dashboard/img/`,
  `BITACORA.md`.
- **Notas:** las imágenes van en `img/` porque nginx responde 404 a `/assets/`. Al publicar, copiar
  también `img/` al sitio web.

### 2026-11-03 — R3: Isidora publica el nuevo diseño del NOC en PRD
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora publicó en PRD el diseño de la PR #152 (`index.html`, `login.html` e `img/`), con
  respaldo previo en `/opt/netenforcer/backups/diseno-prd-20261103T035424Z`, sin reiniciar servicios, y
  lo validó en el navegador. Avisó a Cristian (Mensaje 43) y a Giovanni (Mensaje 55) y dejó
  `netenforcer-lab` apagada.
- **Por qué:** dejar en PRD la imagen final del NOC antes del congelamiento del 08/11.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Isidora_R3,Cristian_R2,Giovanni_R4}.md`, `BITACORA.md`.

### 2026-11-03 — R1: auditoría PRD del 03/11, EC2-14 y EC2-15 aplicados (Mensaje 56 a R4)
- **Fase:** 7 — correcciones de la auditoría PRD a cargo de R1
- **Qué:** en PRD: `apt purge` de tailscale, telnet, inetutils-telnet, ftp, tnftp y dnsmasq-base
  (arrastró ubuntu-fan y ubuntu-standard); `docker rm` de gns3-server, hungry_swirles,
  eloquent_shockley y busy_leakey, más las imágenes de GNS3 y hello-world; IP de fw1 `eth3` y
  radius `eth1` desde `netns-addr.conf`. `harden-radius-ec2.sh` repone esas IP tras recrear el
  enlace. Mensajes 30–32 del buzón R1 leídos.
- **Por qué:** EC2-05, EC2-14 y EC2-15 de la auditoría PRD (Mensajes 31 y 32 de R4).
- **Archivos:** `05_Laboratorio/Scripts_Setup/harden-radius-ec2.sh`,
  `09_Planificacion/Mensajes_Equipo/{Giovanni_R4,Constanza_R1}.md`, bitácora.
- **Notas:** verificado después: pipeline sin drift, túnel ESTABLISHED, dashboard 200, ping
  fw1 → radius 2/2. Tailscale volvía a arrancar en cada encendido aunque estaba deshabilitado.
  EC2-10 de 7 nodos propuesto como riesgo hasta el redespliegue posterior al video.

### 2026-11-03 — R4: auditoría PRD de confirmación, EC2-10 aceptado y respuestas a R1 y R3
- **Fase:** 7 — Testing y cierre
- **Qué:** auditoría de PRD (producción) a las 12:58: confirma los 16 hallazgos corregidos por
  Constanza (EC2-05 de Tailscale, EC2-14 y EC2-15); queda solo GH-01 (Media, R2). EC2-10 de host1–3,
  host-aaa, radius, syslog y db-sot pasa a riesgo aceptado hasta el 17/11 (se quita `privileged` en
  el redespliegue posterior al video). OK a Constanza para retirar `apache2-utils` y el `.htpasswd`
  sin uso. Aprobada la PR #154. Mensaje 33 a Constanza y 48 a Isidora; Mensaje 55 leído.
- **Por qué:** cerrar la auditoría PRD antes de la revisión del 03/11 y del congelamiento del 08/11.
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/riesgos_aceptados.yaml`,
  `09_Planificacion/Mensajes_Equipo/{Constanza_R1,Isidora_R3,Giovanni_R4}.md`, `BITACORA.md`.

### 2026-11-03 — R4: catálogo completo de drift en PRD y Mensaje 34 a R1 (EC2-01)
- **Fase:** 7 — Testing y cierre
- **Qué:** desde la consola R4, catálogo completo de drift en PRD (producción), 22 escenarios con
  pipeline forzado (13:53–14:22): 19/19 detectados, 0/3 falsos positivos, 22/22 restaurados;
  detección de ≈ 14,5 s en promedio (QA-MRK-05 tarda 644 s por la nube de Meraki). La reversión del
  firewall L3 de Meraki quedó verificada en el equipo real. Prueba de roles del NOC (centro de
  operaciones de red) en PRD: 0 fallas. La auditoría de PRD de las 14:27 muestra un hallazgo nuevo,
  EC2-01 (Alta, 3 parches de seguridad pendientes); Mensaje 34 a Constanza para aplicarlos con aviso.
- **Por qué:** cerrar las pruebas de PRD antes del congelamiento del 08/11 y corregir EC2-01.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Constanza_R1.md`, `BITACORA.md`.

### 2026-11-03 ~17:10 — R2: AWS-09 MFA en `Cursor` fuera del paso a paso
- **Fase:** 7 — cierre fino / IAM
- **Qué:** Cristian decide **no** activar MFA ni quitar consola del IAM `Cursor`: es el
  usuario de **programación** (CLI/SSM/Cursor IDE) y debe conservar acceso directo.
  Sacado del plan activo en `TAREAS_R2_Cristian.md` (alineado a T9 cancelado 01/11).
- **Por qué:** Msg 40 pedía MFA o retirar consola; no aplica al flujo R2 de desarrollo.
- **Archivos:** `TAREAS_R2_Cristian.md`, bitácora.
- **Notas:** si la auditoría lo exige, documentar como riesgo aceptado con Gio (R4); no
  bloquea freeze/video. Sin commit aún.

### 2026-11-03 — R1: EC2-01 aplicado en PRD y `apache2-utils` retirado
- **Fase:** 7 — Testing y cierre
- **Qué:** con aviso previo a Giovanni (R4), en PRD (`netenforcer-lab`, por SSM) se instalaron solo los
  3 parches de seguridad pendientes (`bind9-dnsutils`, `bind9-host`, `bind9-libs` a
  `1:9.18.39-0ubuntu0.24.04.9`); `apt-check` pasó de `38;3` a `35;0`, sin reinicio. Se desinstaló
  `apache2-utils` y se borró `/etc/nginx/.htpasswd-netenforcer` (OK de R4 en su Mensaje 33).
  Verificado después: 20 contenedores, túnel `ESTABLISHED`, dashboard 200, host-fw activo y
  `nginx -t` OK. Mensajes 33 y 34 marcados como leídos; Mensaje 57 a Giovanni.
- **Por qué:** cerrar EC2-01 (Alta) de la auditoría PRD de las 14:27 y retirar un paquete sin uso.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Constanza_R1,Giovanni_R4}.md`, `BITACORA.md`.
- **Notas:** las 35 actualizaciones que no son de seguridad no se aplicaron para no arriesgar las
  demos antes del congelamiento (08/11).

### 2026-11-03 — R4: auditoría PRD 20:41 sin fallas, consola R4 mejorada y Mensaje 35 a R1
- **Fase:** 7 — Testing y cierre
- **Qué:** auditoría de PRD (producción) de confirmación desde la consola R4 a las 20:41: 0 fallas;
  EC2-01 (parches de seguridad, R1) y GH-01 (protección de `main`, R2) corregidos desde las 14:27.
  Mejoras de la consola: pestañas en orden de trabajo (Roles NOC 7, Auditoría 8, Git 9, Cierre 10),
  Drift y Roles en bloques, Inicio con la sección «0-hoy» del tablero y aviso si quedó atrás de la
  nota de sesión, «Poner al día» avisa «Ya está al día», la pestaña Git se refresca al entrar, se
  abre siempre en Chrome con el perfil de alumno y se filtra el `ConnectionResetError` de Windows.
  Mensaje 35 a Constanza; mensajes 55 a 57 del buzón R4 leídos.
- **Por qué:** confirmar en PRD las correcciones antes del congelamiento (08/11) y dejar la consola
  lista para grabar el video.
- **Archivos:** `07_Pruebas/Consola_R4/` (`r4_web.py`, `web/navegador.py`, `web/acciones.py`,
  `consola_r4/inicio.py`, `web/static/*`, `README.md` y pruebas),
  `09_Planificacion/Mensajes_Equipo/{Constanza_R1,Giovanni_R4}.md`, `BITACORA.md`.
- **Notas:** 239 pruebas de la consola en verde. AWS-09 (usuario Cursor sin MFA) está aceptado solo
  hasta el 08/11: se decide en la reunión del 03/11.

### 2026-11-03 — R1: diagrama de topología del ambiente PRD (lab)
- **Fase:** 7 — Testing y cierre
- **Qué:** `Topologia_NetEnforcer_PRD_2026-11-03.jpg`, con el mismo formato del de QA, a partir de
  `GET /api/topology` del lab (04-11 00:14 UTC): 27/27 equipos, 37/37 enlaces, OSPF 10/10, sin drift,
  túnel IPsec IKEv2 al MX100 Primario `ESTABLISHED`. La sandbox (QA) aparece detenida. Se borraron,
  sin subirlos, dos borradores del de QA que estaban sueltos en `Diagramas_Arquitectura/`.
- **Por qué:** documentar la topología de PRD antes del congelamiento del 08/11.
- **Archivos:** `02_Arquitectura_Diseno/Diagramas_Red/Topologia_NetEnforcer_PRD_2026-11-03.jpg`,
  `BITACORA.md`.
- **Notas:** sin IP públicas ni secretos. fwa "activo" / fwb "en espera" se toma del diagrama de QA
  (misma topología HA); no se revisó por separado en PRD. En la misma PR: Mensaje 35 de R4 leído
  (auditoría PRD 20:41 sin fallas) y Mensaje 58 a Giovanni (copia de `harden-radius-ec2.sh` en
  `/opt/netenforcer/` igual a `main`, con respaldo; reinicio del lab ~18:13 verificado). Se sube
  también `01_Documentacion/Manuales/Manual_Operacion_Laboratorio.md` (v1.1): PRD usa la topología
  HA, el enlace fw1 ↔ RADIUS lo repone `harden-radius-ec2.sh` y el túnel figura `ESTABLISHED` con
  la prueba de tráfico pendiente.

### 2026-11-03 — R1: actas de reunión 3 a 14 y versión JPG de las 14
- **Fase:** Monitoreo y control
- **Qué:** actas n.º 3 a 14 en `01_Documentacion/Actas_Reuniones/` (`.odt`, mismo formato del acta
  n.º 2): reuniones del 28-08, 04-09, 11-09, 25-09, 02-10, 09-10, 16-10, 23-10, 29-10 (reunión de
  cierre), 30-10, 02-11 (revisión de avance) y 03-11 (21:30). Cada una indica que se elaboró el
  03-11-2026 a partir de la bitácora y del historial del repositorio. Además, las 14 actas en `.jpg`.
- **Por qué:** solo estaban versionadas las actas 1 y 2; la Carta Gantt pide registro de las
  reuniones del equipo en Monitoreo y control.
- **Archivos:** `01_Documentacion/Actas_Reuniones/ACTA_REUNION_TRABAJO_{1..14}.jpg`,
  `ACTA_REUNION_TRABAJO_{3..14}.odt`, `BITACORA.md`.
- **Notas:** sin acta el 18-09 (sin actividad registrada). Asistentes y presidente según las
  actas 1 y 2; R4 (dueño de las actas) puede corregirlos.

### 2026-11-03 — R1: horas-hombre de Rol 1 en la Tabla 15 del Informe Final
- **Fase:** Monitoreo y control
- **Qué:** en el borrador v4 del Informe Final, fila Rol 1 de la Tabla 15: 10 h/semana × 10 semanas
  = 100 h-h (mismo criterio que Rol 2: ago–oct 2026), resaltada en amarillo como la de Rol 2.
  Solo cambia esa fila. Estimación: ~30 h medidas en las sesiones de Claude Code (14-10 al 03-11),
  ~40 h de trabajo con Cursor al mismo ritmo (sep–oct), ~14 h de reuniones (14 actas), ~15 h del
  inicio del proyecto y ~6 h en el centro de datos.
- **Por qué:** el informe pide las horas de cada integrante antes del 05/11.
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v4_borrador.docx`,
  `BITACORA.md`.
- **Notas:** a la fecha (03-11) son ~105 h; al cierre (03-12) se proyectan ~135–145 h.

### 2026-11-03 — R1: diagrama de direccionamiento IP de PRD (vista de capa 3)
- **Fase:** Monitoreo y control
- **Qué:** `Direccionamiento_IP_Capa3_NetEnforcer_PRD_2026-11-03.jpg`: cada subred como óvalo y solo
  los equipos que enrutan, con la dirección de host de cada uno en cada subred. Incluye los 8
  tránsitos /30 del perímetro HA, iBGP r1–r2, núcleo r3–r4, LAN A/B/C con VRRP (r3 .2, r4 .3,
  VIP .1), tránsito AAA (VIP .254) y servicios detrás de fw1, el túnel IPsec y las 9 VLAN del
  sitio Meraki (1, 66 y 100 en la VPN; 10–60 solo locales). Datos: SoT de `main`,
  `propuesta_ha/lab.clab.yml`, `netns-addr.conf`, `/api/topology` y el extracto Meraki de PRD
  del 04-11 01:50 UTC.
- **Por qué:** apoyar la sección «Plan de direccionamiento IP» del Informe Final con una vista
  distinta del diagrama de topología.
- **Archivos:** `02_Arquitectura_Diseno/Diagramas_Red/Direccionamiento_IP_Capa3_NetEnforcer_PRD_2026-11-03.jpg`,
  `BITACORA.md`.
- **Notas:** sin IP públicas (203.0.113.x y 192.0.2.x son rangos de documentación). Los switches
  Perimetral 1 y 2 tienen IP fija en la VLAN 1 (.11 y .22). En la misma PR se corrige
  `Topologia_NetEnforcer_PRD_2026-11-03.jpg` (decía 192.168.100.3 y .2) y su recuadro de VLAN
  (VLAN 1, 66 y 100 en la VPN; 10–60 locales). El de QA no se corrige: hoy solo importa PRD.

### 2026-11-03 ~22:30 — R2: botón Actualizar del NOC corre el pipeline
- **Fase:** 5/7 — Dashboard + Diff Engine
- **Qué:** el botón rojo **Actualizar** de la topología ya no solo relee la API: llama
  `POST /api/pipeline` (extract + Diff Engine + atribución vía `run_pipeline`) y después
  refresca la vista. Candado anti-doble clic (**409** si ya corre). Permiso `acciones`
  (operador/admin); lector/auditor siguen con refresco de API solamente. UI muestra
  «Corriendo…» mientras dura.
- **Por qué:** el operador esperaba re-auditar el lab desde el NOC, no solo recargar JSON.
- **Archivos:** `dashboard/api.py`, `dashboard/auth/routes.py`, `dashboard/API.md`,
  `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`, `tests/dashboard/test_pipeline_api.py`,
  `tests/dashboard/test_auth.py`, bitácora.
- **Notas:** 11 tests locales en verde. Sync hot a PRD (`netenforcer-lab`) vía S3/SSM:
  API + `index.html` OK (`/api/pipeline` en OpenAPI).

### 2026-11-03 ~22:45 — R2: rollback FRR no limpiaba knobs omitidos en la SoT
- **Fase:** 6 — Remediación
- **Qué:** el botón Rollback sí respondía **200 applied**, pero en FRR `vtysh -b` no
  elimina knobs que la SoT omite (p. ej. `ip ospf cost 500` en r2 eth1). Se añadió
  `_frr_purge_sticky_cmds` (mismo patrón que `no shutdown`) y se verificó en PRD:
  r2 quedó `sync` y eth1 sin el cost residual.
- **Por qué:** el NOC mostraba éxito y el Diff Engine seguía en drift → sensación de
  que el rollback «no hacía nada».
- **Archivos:** `remediacion/rollback.py`, `tests/remediacion/test_rollback_frr_fw.py`,
  bitácora.
- **Notas:** fix ya en API de `netenforcer-lab`.

### 2026-11-04 — R3: Isidora marca como leído el Mensaje 48 de R4
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora marcó como leído el Mensaje 48 de Giovanni (auditoría de PRD de las 12:58 con
  el nuevo diseño del NOC publicado: DSH-01 cumple, TLS activo, `login.html` en `644`). Sin
  respuesta, porque el mensaje no pide ninguna acción.
- **Por qué:** mantener el buzón de R3 al día.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`, `BITACORA.md`.
- **Notas:** queda anotado el aviso de R4: si se vuelve a publicar con `publicar-dashboard-ec2.sh`,
  hay que incluir la carpeta `img/`.

### 2026-11-04 — R3: Isidora envía el Mensaje 36 a R1 (login RADIUS en todos los equipos del lab)
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora dejó el Mensaje 36 en el buzón de Constanza. Propone que la única entrada a los
  equipos del lab (CLI web y consola de la EC2) sea un login RADIUS que registre usuario, IP de
  origen y equipo, y detalla lo que falta: extender `ne-auth-vtysh.sh` a todos los nodos, agregar
  `from=<IP>`, pasar la IP desde la CLI web y que ttyd entre por el script.
- **Por qué:** en PRD los eventos de drift del lab no traen usuario ni IP. Hoy se entra con
  `docker exec` directo, y el syslog no tiene ninguna línea `device-auth` / `device-config`.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Constanza_R1.md`, `BITACORA.md`.
- **Notas:** cuando existan esos registros, Isidora extiende la atribución del NOC (hoy solo r1, r2
  y Meraki) a todos los equipos con SoT.
### 2026-11-04 — R1: login RADIUS para todos los equipos del lab, con usuario, origen y línea cambiada
- **Fase:** 7 — Testing y cierre
- **Qué:** `ne-auth-vtysh.sh` (también `ne-acceso`) ahora abre los 19 nodos del lab HA (vtysh,
  bash o sh según el equipo) tras validar usuario y clave en FreeRADIUS. Por cada sesión deja en
  syslog login, una línea `device-config` por cada línea agregada o quitada (compara la
  configuración de antes y después) y logout, con `session=`, usuario IAM e IP de origen. La
  sesión SSM se identifica por el proceso `ssm-session-worker`; la IP sale de CloudTrail
  (`ne-origen-ssm.py`, rol de la EC2 con `cloudtrail:LookupEvents`). La CLI web pasa por el
  script (nginx manda el puerto de origen en `X-NE-Puerto`; ttyd lo entrega en `TTYD_USER`) y su
  lista de nodos quedó en la topología HA (sin sw1). Instalador: `install-login-radius-ec2.sh`.
- **Arreglo RADIUS:** ningún login había funcionado en PRD (0 `login success` desde el 20-10).
  `harden-radius-ec2.sh` y `radius-authorize-to-crypt-ec2.sh` guardaban los hashes con `$$`, y
  FreeRADIUS 3.2 los compara literal. Ahora quedan con un solo `$`; el "Permission denied" que
  se atribuía al `$` venía del `chmod 600` de `radius-authorize-to-crypt-ec2.sh` (ahora 644).
- **Prueba en PRD (operador1 en r1, CLI web):** login success 21:21:48 UTC; `op=added` y
  `op=removed` de `ip prefix-list NE-PRUEBA seq 5 permit 192.0.2.0/24` con `iam=Constanza` e IP;
  r1 quedó como antes. Durante el arreglo, RADIUS estuvo caído ~2 min (21:18–21:19:29 UTC) por un
  respaldo restaurado con permisos 600.
- **Seguridad:** se quitaron de `07_Pruebas/CLI_PASO_A_PASO.md` las claves de operador1/2 (siguen
  en el historial de Git: hay que cambiarlas en `authorize.lab`).
- **Archivos:** `05_Laboratorio/dev/aaa/auth/{ne-auth-vtysh.sh,ne-origen-ssm.py}`,
  `05_Laboratorio/Scripts_Setup/{install-login-radius-ec2.sh,install-cli-web-ec2.sh,harden-radius-ec2.sh,radius-authorize-to-crypt-ec2.sh}`,
  `05_Laboratorio/Scripts_Setup/iam/netenforcer-ec2-origen-ssm.json`,
  `05_Laboratorio/dev/aaa/{README.md,radius/authorize.lab.example}`, `07_Pruebas/CLI_PASO_A_PASO.md`.
- **Notas:** pendiente en el NOC (Isidora, Mensaje 49): no heredar el usuario del equipo en líneas
  que ningún `device-config` menciona, y extender la atribución a todos los equipos.

### 2026-11-04 — R1: Constanza responde a Isidora (Mensaje 49): login RADIUS en PRD y atribución heredada
- **Fase:** 7 — Testing y cierre
- **Qué:** Constanza dejó el Mensaje 49 en el buzón de Isidora. Le cuenta que el login RADIUS ya
  funciona en PRD para todos los equipos (consola EC2 y CLI web), con usuario, IAM, IP de origen y
  línea exacta en el syslog, y le reporta que la atribución del NOC asigna a operador1 una línea de
  drift que no hizo (`DR-1104-004`) porque `_line_attribution_ssh` hereda el usuario del equipo.
- **Por qué:** con registros por línea, la herencia del usuario del equipo produce falsos
  responsables con confianza alta.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`, `BITACORA.md`.
- **Notas:** la corrección de `correlate.py` queda en manos de Isidora (código del NOC).

### 2026-11-04 — R1: harden-radius corregido instalado en PRD y Mensaje 44 a Cristian
- **Fase:** 7 — Testing y cierre
- **Qué:** se instaló en PRD el `harden-radius-ec2.sh` corregido (sha256 `d79732611745`) y el
  `ne-auth-vtysh.sh` sin la línea duplicada en syslog (`6425299d9e6c`), con respaldo en
  `/opt/netenforcer/backups/login-radius-fix-20261104T214211Z`; no se reinició nada. Constanza dejó
  el Mensaje 44 a Cristian con la causa del fallo de RADIUS y le pide cambiar las claves de
  operador1/2.
- **Por qué:** sin el harden corregido, el siguiente arranque de la EC2 volvía a poner `$$` en los
  hashes y el login RADIUS dejaba de funcionar.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`, `BITACORA.md`.
- **Notas:** Constanza asumió el riesgo de instalarlo sin esperar la respuesta de Cristian.

### 2026-11-04 — R4: consola de drift con opción para acumular drift en el NOC sin esperar el Rollback
- **Fase:** 7 — Testing y cierre
- **Qué:** la pestaña Drift de la consola R4 suma la casilla «No esperar al NOC (acumular drift)».
  Cada drift detectado queda abierto en el NOC (Network Operations Center, el dashboard) y en
  Pendientes con su reversión, y la consola pasa al siguiente sin esperar el Rollback. Un drift
  abierto a propósito no detiene la corrida con «Detener al primer error», y el plan avisa si se
  eligen dos escenarios del mismo equipo (solo se inyecta sobre un equipo en `sync`). En
  Pendientes, el botón «Verificar todos en el NOC» cierra los que ya volvieron a `sync`.
- **Por qué:** Isidora pidió varios drift fuera de Meraki, sin reversión automática, para
  resolverlos desde el NOC. Con «Dejar para el NOC», la consola esperaba hasta 15 min el `sync` de
  cada escenario antes de seguir.
- **Archivos:** `07_Pruebas/Consola_R4/consola_r4/drift.py`, `web/acciones.py`, `web/servidor.py`,
  `web/static/app.js`, `tests/test_drift.py`, `tests/test_video.py`, `tests/test_web.py`,
  `BITACORA.md`.
- **Notas:** black, flake8 y pytest de la consola en verde (247 pruebas). La inyección sigue
  usando `docker exec`. Con la PR #171 (login RADIUS) ya en `main`, el siguiente paso es inyectar
  por `ne-acceso` con un usuario RADIUS personal, para que el drift de prueba quede atribuido a una
  persona.

### 2026-11-04 — R4: mensajes 37 a R1, 45 a R2 y 50 a R3 (modelo único de acceso) y Mensaje 58 leído
- **Fase:** 7 — Testing y cierre
- **Qué:** Giovanni marcó como leído el Mensaje 58 de Constanza y dejó tres mensajes:
  - **37 a Constanza:** respuesta al 58 y a la PR #171. Le pide crear un usuario RADIUS (Remote
    Authentication Dial-In User Service) por persona antes del 08/11.
  - **45 a Cristian:** propone dejar el usuario IAM (Identity and Access Management) `Cursor` como
    cuenta de emergencia, con riesgo aceptado permanente (AWS-09) y controles compensatorios: el
    día a día con su usuario personal y sin contraseña de consola web para `Cursor`. Le pide cambiar
    las claves de operador1/2 y aclarar los comandos sobre RADIUS de la madrugada del 04/11.
  - **50 a Isidora:** atribución errónea de `DR-1104-004`, extensión de la atribución a todos los
    equipos, y cuentas genéricas del NOC (`admin`, `usuario1` a `usuario3`).
- **Por qué:** el 04/11 se confirmó con CloudTrail que cada integrante entraba a los equipos del lab
  por SSM (Systems Manager) como `root` y `docker exec`, sin pasar por el AAA (Authentication,
  Authorization and Accounting). Así el NOC no podía atribuir el drift a una persona, que es lo que
  el proyecto declara (Preinforme de la etapa 2, puntos 1.2 y 1.3: cambios no documentados hechos
  por personas autorizadas). El modelo único de acceso se aplica desde hoy y se confirma en la
  reunión del 05/11, antes de la clase.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Constanza_R1.md`, `Cristian_R2.md`,
  `Isidora_R3.md`, `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** sin secretos ni IP. La PR #171 trajo el Mensaje 44 a Cristian y el 49 a Isidora; por
  eso estos mensajes van con los números 45 y 50. La CI (Integración Continua) de la #171 quedó en
  verde.

### 2026-11-04 ~19:40 — R2: #166 mergeada, rama `prd/sot` + deploy key PRD
- **Fase:** 5/7 — Dashboard / SoT GitOps
- **Qué:** fusionada PR **#166** (Actualizar→pipeline + purge FRR sticky) a `main`.
  Creada rama **`prd/sot`** (desde `main`); deploy key write **`prd-sot-write-lab`**
  (privada en `/root/.ssh/netenforcer-prd-sot` en `netenforcer-lab`). En EC2:
  `NETENFORCER_GIT_BRANCH=prd/sot` y sync SoT verificado. Mensaje 51 a Isidora:
  puede fusionar #170; no publicar dashboard desde `main` hasta entonces.
- **Por qué:** Isidora necesita #166 antes de #170; la SoT aceptada en NOC no debe
  pisarse cada 5 min desde `main` (GH-01).
- **Archivos:** GitHub (`prd/sot`, deploy key), lab `.env`, `Isidora_R3.md`, bitácora.
- **Notas:** no se usó `publicar-dashboard-ec2.sh`. Clave deploy no va a Git.

### 2026-11-04 — R4: consola y auditoría con acceso atribuible (login RADIUS), QA-MRK-06 y modo --sh de ne-acceso
- **Fase:** 7 — Testing y cierre
- **Qué:**
  - **`ne-acceso --sh`** (script de R1, a revisión de Constanza en la PR): ejecuta un comando
    `sh` en cualquier equipo con login RADIUS (Remote Authentication Dial-In User Service). Deja
    las mismas líneas `device-config` que una sesión; el stdin pasa al equipo y devuelve el
    código de salida real. Antes solo existía `--exec` para vtysh, y iptables y L2 quedaban
    fuera.
  - **Consola R4, drift:** inyecta y revierte por `ne-acceso` con el usuario RADIUS personal de
    quien prueba (canal `consola-r4`).
    - La clave no va en el comando SSM (Systems Manager): la EC2 la lee del parámetro
      SecureString `/netenforcer/radius/<usuario>`.
    - «Plataforma» (`docker exec`) queda como respaldo explícito, y el resultado lo marca sin
      usuario. Se agrega el botón «Probar mi acceso RADIUS» y las escenas del video entran con
      RADIUS.
    - Escenario nuevo **QA-MRK-06** (puerto 2 de Perimetral 1, drift de configuración del
      switch); reemplaza al puerto pirata (QA-MRK-02) en la escena 3 del video.
    - QA-MRK-05 (caída del AP, ~15 min) sale de «Todo». La espera del Rollback del NOC lee el
      estado sin aguardar otra corrida del pipeline, y con cron el plan estima la duración.
  - **Auditoría:** controles AAA-01 a AAA-04 (login RADIUS instalado, CLI web por el login,
    cambios con usuario en el syslog y cuentas RADIUS genéricas). El recolector pasa a la v6 y
    lee solo los nombres de las cuentas, nunca las claves.
  - **Prueba de roles del NOC (Network Operations Center):** marca las cuentas activas
    genéricas, sin MFA (autenticación de varios factores) o que nunca han entrado.
  - **Política IAM (Identity and Access Management) preparada, sin aplicar:**
    `iam/netenforcer-ec2-radius-clave.json` (solo `ssm:GetParameter` sobre `/netenforcer/radius/*`).
- **Por qué:** el proyecto declara que el drift es un cambio que hace una persona autorizada,
  con su propia cuenta, fuera del control de cambios (Preinforme de la etapa 2, puntos 1.2 y
  1.3). Las pruebas entraban por `docker exec`, sin pasar por el AAA (Authentication,
  Authorization and Accounting), y el NOC no podía atribuirlas a nadie.
- **Archivos:** `05_Laboratorio/dev/aaa/auth/ne-auth-vtysh.sh`, `05_Laboratorio/dev/aaa/README.md`,
  `05_Laboratorio/Scripts_Setup/iam/netenforcer-ec2-radius-clave.json`,
  `07_Pruebas/Casos_Prueba/drift_qa.yaml`, `07_Pruebas/Consola_R4/` (`consola_r4/drift.py`,
  `roles.py`, `web/acciones.py`, `servidor.py`, `static/app.js`, `README.md`, pruebas),
  `07_Pruebas/Auditoria_Seguridad/` (`recolector_ec2.py`, `reglas.py`, pruebas), `BITACORA.md`.
- **Notas:** consola 266 pruebas, auditoría 96 y motor 85,46 %, todo en verde. Para usar el modo
  RADIUS faltan cuatro pasos, cada uno con su OK:
  1. El usuario RADIUS personal (Constanza).
  2. El SecureString con la clave (lo crea cada persona).
  3. La política IAM en el rol `netenforcer-ec2-ssm`.
  4. Instalar el `ne-acceso` nuevo en PRD tras la revisión.

  Mientras falten, el modo RADIUS no inyecta («no se inyectó: …») y no toca nada.

### 2026-11-04 ~19:55 — R2: msgs 44–45 leídos; rotación operador1/2; respuesta Gio/Conny

- **Fase:** 7 — Testing y cierre / AAA
- **Qué:** Marcados leídos Msg 44 (Constanza) y 45 (Giovanni) en `Cristian_R2.md`.
  Rotadas claves RADIUS `operador1`/`operador2` en PRD (`authorize.lab` Crypt
  SHA-512, un solo `$`, 644); LabOp1!/LabOp2! rechazadas; `.bak` con Cleartext
  eliminados del dir radius. Claves nuevas solo en `Local_NoGit/` (gitignored) y
  canal privado hacia Constanza. Mensaje **59** a Giovanni (acepta Cursor
  break-glass AWS-09; explica SSM madrugada; `prd/sot` OK). Mensaje **38** a
  Constanza (rotación hecha; claves por WhatsApp).
- **Por qué:** Gio Msg 45 + Conny Msg 44 pedían rotar antes del 08/11 y responder
  la propuesta break-glass / inspección RADIUS.
- **Archivos:** `Cristian_R2.md`, `Giovanni_R4.md` (Msg 59), `Constanza_R1.md`
  (Msg 38), `BITACORA.md`; lab `authorize.lab` (no en Git).
- **Notas:** sin secretos en Git/bitácora. No republicar dashboard desde `main`
  hasta merge #170.

### 2026-11-04 — R4: Cursor como cuenta de emergencia (AWS-11), AWS-09 hasta el 08/11 y política IAM de claves RADIUS
- **Fase:** 7 — Testing y cierre
- **Qué:**
  - Giovanni marcó como leído el Mensaje 59 de Cristian. En él, Cristian acepta que el usuario
    IAM (Identity and Access Management) `Cursor` sea la cuenta de emergencia (break-glass) y
    que el `AdministratorAccess` de los cinco usuarios quede como riesgo aceptado del
    laboratorio.
  - `riesgos_aceptados.yaml`:
    - **AWS-11** pasa a riesgo aceptado permanente hasta el 02/12. El día a día va con el usuario
      personal, con MFA (autenticación de varios factores), y `Cursor` solo con la clave del
      agente; CloudTrail registra cada uso.
    - **AWS-09** queda aceptado solo hasta el 08/11, porque `Cursor` **todavía tiene contraseña
      de consola web** (verificado con la API de IAM el 04/11). Al quitarla, AWS-09 pasa solo a
      «cumple».
  - **Política IAM `netenforcer-radius-clave` aplicada** (con OK de Giovanni) al rol
    `netenforcer-ec2-ssm`: solo `ssm:GetParameter` sobre `/netenforcer/radius/*`, para que la
    consola R4 lea en la EC2 la clave RADIUS (Remote Authentication Dial-In User Service) de
    quien prueba.
- **Por qué:** registrar en la auditoría lo acordado con R2 sin dar por aplicado un control que
  todavía no existe, y dejar lista la parte de AWS del acceso con login RADIUS personal.
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/riesgos_aceptados.yaml`,
  `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`, `BITACORA.md`. En AWS: política en línea
  `netenforcer-radius-clave` del rol `netenforcer-ec2-ssm`.
- **Notas:** reversión de la política con
  `aws iam delete-role-policy --role-name netenforcer-ec2-ssm --policy-name netenforcer-radius-clave`.
  La clave de acceso de `Cursor` cumple 90 días el 21/11 y desde ahí AWS-10 la marcará.
  Pendientes para usar el modo RADIUS:
  1. El usuario RADIUS personal (R1).
  2. El SecureString con la clave de cada persona.
  3. Instalar el `ne-acceso --sh` en PRD (R1, tras revisar la PR #175).

### 2026-11-04 ~20:50 — R2: sin contraseña de consola en IAM `Cursor` (AWS-09)

- **Fase:** 7 — Testing y cierre / seguridad AWS
- **Qué:** Eliminado el login profile (consola web) del usuario IAM `Cursor`.
  Access key del agente permanece Active. Mensaje **60** a Giovanni para
  re-auditoría AWS-09.
- **Por qué:** acuerdo Msg 59 (break-glass) y pendiente que Gio verificó aún
  abierto (password de consola seguía activa).
- **Archivos:** `Giovanni_R4.md` (Msg 60), `BITACORA.md`,
  `riesgos_aceptados.yaml` (retirada aceptación temporal AWS-09); cambio IAM en AWS.
- **Notas:** sin secretos ni Access Key Id en el buzón. Perfil CLI `cursor` sigue
  operativo para SSM/agente. AWS-09 debe figurar como cumple (sin consola).


### 2026-11-04 — R3: Isidora guarda los Eventos de auditoría en la base y los ordena en pestañas
- **Fase:** 7 — Testing y cierre
- **Qué:** a partir de una prueba en PRD (apagó el puerto 2 del switch Perimetral 1, el que va a
  NE-LAB-AP1-P1), Isidora corrigió los Eventos de auditoría del NOC:
  - Nueva tabla `audit_events` (`db-sot/init/05_audit_events.sql`). La API (`audit_log.py`) revisa
    el estado cada 20 s y guarda un evento por hallazgo nuevo. Antes la lista se armaba en el
    navegador y se perdía al recargar.
  - ID corto por tipo y día: `DR-MMDD-NNN` (drift), `AC-MMDD-NNN` (acción) y `EN-MMDD-NNN` (enlace).
  - Pestañas **Alertas Drift**, **Cambios ejecutados** (Rollback / Actualizar SoT con usuario,
    IP de origen y nota) y **Enlaces** (enlaces caídos, túnel Meraki y Red Meraki · MX100 HA).
    Se quitaron los filtros Todos / Sin revisar / Cambios de configuración / Operacionales y el
    subtítulo.
  - Pestaña **Historial**: todos los eventos guardados de los últimos 30 días (drift, enlaces y
    cambios ejecutados), con `GET /api/audit-events?days=30`; al hacer clic se abre su pestaña
    filtrada por el ID. Se verificó que los eventos siguen en la base tras reiniciar la API.
  - En Enlaces, el estado es un punto: amarillo si hay drift y rojo si está caído.
  - Vista del equipo: se quitó «Marcar como revisada». Al terminar un Rollback o Actualizar SoT,
    el botón Cerrar pasa a **Resuelto** y marca la alerta como revisada; la X o Esc no la marcan.
  - Alertas Drift muestra solo los drift vigentes; los resueltos quedan en Historial.
  - «Revisada» se guarda en la base (`06_audit_reviews.sql`: quién, cuándo y desde qué IP) con
    `POST /api/devices/{id}/review` (permiso `revisar`). Antes vivía en el navegador de cada
    usuario; ahora todos ven lo mismo.
  - Flujo: alerta en Alertas Drift → equipo → Rollback / Actualizar SoT → Resuelto. Alertas Drift ya no
    tiene la columna Estado: muestra solo drift vigente y sin revisar; lo revisado o resuelto pasa a Historial.
  - Evidencia en `.txt` legible, generada por la API (`GET /api/audit-events/{id}/evidence` y
    `/api/devices/{id}/evidence`, permiso `exportar`): ID del evento, equipo, horas en Chile, SoT
    comparada, usuario e IP, contexto al detectarlo, quién exportó y SHA-256. Cada descarga queda en el
    evento (`07_audit_evidence.sql`). Botón en «Evento registrado» y 9.ª columna Evidencia en Historial;
    reemplaza el JSON que armaba el navegador.
  - Botón para copiar el ID de cada evento; no abre el equipo (tampoco al seleccionar el texto).
  - Segundo MFA (DSH-01) al Actualizar SoT solo para el administrador del sitio (`admin`, Admin PRD):
    columna `auth_users.sot_step_up` (`08_auth_sot_step_up.sql`), activada solo para `admin`. Pide un
    código TOTP nuevo antes de aplicar; si falla, no se aplica, queda «rechazado» en Cambios ejecutados
    y cuenta para el bloqueo. Los administradores del equipo no lo tienen (pasarán a operador).
  - Pestaña **Solicitudes** (al lado de Alertas Drift, solo administradores): el operador pide
    «Solicitar actualización de SoT» (`SO-MMDD-NNN`, con nota e IP); el administrador la revisa y la
    aprueba (abre Actualizar SoT, con segundo MFA si su cuenta lo exige; queda enlazada al `AC-…`) o
    la rechaza con motivo. Si el drift cambia antes, vence. Se guardan en `audit_events`
    (`09_audit_requests.sql`) con Historial y evidencia; `sot_update_requests` queda sin uso.
  - Ajustes de Isidora a Solicitudes: Alertas Drift con columna Estado en símbolos (Pendiente, En
    revisión, Respondido); ventana «Solicitud Actualización» (ID con copiar, Solicitada por, Fecha,
    Nota, DRIFT DETECTADO; Cancelar a la izquierda, Rechazar y Aceptar en verde); Rechazar pide
    confirmación Sí/No y guarda siempre «Solicitud rechazada: drift considerado no legítimo.
    Realizar Rollback.»; el operador ve el aviso en el equipo y no puede volver a pedir por el mismo
    drift. Aceptar ya no pide nota ni confirmación (las completa la API desde la solicitud): solo el
    segundo MFA para `admin`; los administradores del equipo aplican con un clic mientras sean admin.
    Solicitudes muestra solo las pendientes.
  - El aviso «SO-… rechazada …: realiza Rollback» en el equipo lo ve solo quien solicita (sin permiso
    `sot`); los administradores no lo ven.
  - Pestaña **Bitácora** del equipo: ahora lee `audit_events` (`GET /api/audit-events?host_id=…&days=30`)
    y muestra una línea por evento del equipo (drift, correcciones y solicitudes): fecha, ID con copiar
    y el comando agregado o eliminado. El detalle se busca por ID en Eventos de auditoría. Se quitó el
    expediente `change_control_events` (vacío en PRD, falta `SOT_HISTORY_DSN`). La base guarda sin
    límite (la API no puede borrar); el NOC muestra 30 días. Falta definir respaldo de la base (`pg_dump`).
  - Enlaces muestra solo lo vigente (lo restablecido queda en Historial). Situación con 4 estados:
    Activo, Pendiente, Rollback y Actualizado (Resuelto para enlaces restablecidos), aplicados a todos
    los eventos registrados según los criterios que confirmó Isidora. Historial con filtros ID (DR,
    SO, AC, EN), Equipo (categorías de los gráficos), Fecha (calendario) y Situación, y tabla más
    compacta. Bitácora del equipo con buscador y filtros ID y Fecha. Ambos con botón «Limpiar filtros»
    (borra búsqueda y filtros; deshabilitado si no hay nada que limpiar).
  - «Red Meraki · MX100 HA» pasa a llamarse **Configuración de red Meraki** (configuración de red del sitio, no un
    equipo ni un enlace). Sale del Inicio, de los contadores y de los gráficos; ya no genera evento en
    Enlaces (su drift queda en el equipo afectado) y la API rechaza solicitudes sobre ella. La
    `SO-1104-001` pedida sobre la red quedó anulada. «Alerta drift detectado» del Inicio muestra solo
    drift sin revisar (Activo o Pendiente), sin el recuadro Revisada/Sin revisar, que marcaba
    «Revisada» por error cuando no encontraba el evento.
  - Historial: columna Tipo con ícono de color + texto (sin píldoras) y Situación con punto de color +
    texto; Activo y Pendiente destacados con halo, los cerrados en texto tenue. Mismo estilo en la
    Situación de Enlaces (Vigente / Restablecido), sin texto debajo del estado. Filtros y datos sin
    cambios.
  - Atribución con el login RADIUS de R1 (Msg 49): con registros por línea (`op=… line="…"`), una línea
    del drift solo se atribuye si coincide exacta; si no, queda «No identificado» (antes heredaba el
    último usuario del equipo e inventaba responsables). La IP pendiente se une por `session=` con la
    línea `origin`; `line="…"` se lee completo; se lee también la rotación diaria del syslog; y la
    atribución cubre todos los equipos con SoT (14). En PRD, `DR-1104-004` (maximum-prefix) tenía a
    operador1 como responsable falso: se limpió y queda «No identificado».
  - Pendiente con el equipo (opción a): en PRD el sync reemplaza la SoT desde `main` cada 5 min y
    `main` está protegida (checks obligatorios), así que una SoT aceptada se pierde. Se propone una
    rama `prd/sot` con deploy key de escritura (Cristian) que lea el sync de PRD.
  - La Red Meraki · MX100 HA ya no figura en el inventario ni en las alertas de drift: el drift
    queda en el equipo afectado.
  - Debajo de cada línea dice solo «Línea agregada» o «Línea eliminada».
  - Usuario vacío: el emparejador del change log Meraki no reconocía el label «Perimetral 1 / 2»
    y tomaba el cambio más antiguo. Ahora exige switch y puerto y toma el más reciente.
- **Por qué:** el registro de auditoría debe sobrevivir a recargas, ser el mismo para todos los
  usuarios e indicar quién, desde dónde y por qué.
- **Archivos:** `dashboard/audit_log.py`, `dashboard/api.py`, `dashboard/auth/routes.py`,
  `atribucion/correlate.py`, `atribucion/syslog_lab.py`, `tests/dashboard/test_audit_log.py`,
  `tests/atribucion/test_correlate.py`,
  `db-sot/init/05_audit_events.sql`, `06_audit_reviews.sql`, `07_audit_evidence.sql`, `08_auth_sot_step_up.sql`, `09_audit_requests.sql`, `tests/dashboard/test_auth.py`,
  `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`, `BITACORA.md`.
- **Notas:** publicado directo en PRD por decisión de Isidora, sobre la rama de la PR #166.
  Respaldo previo: `/opt/netenforcer/backups/noc-prd-completo-20261104T145010Z` (`restaurar.sh`).
  Meraki no entrega la IP de origen de los cambios hechos en su Dashboard: se muestra «No
  informada por Meraki». En PRD falta `SOT_HISTORY_DSN`, por eso `change_control_events` estaba
  vacía; las acciones ahora quedan en `audit_events`.

### 2026-11-04 — R3: Isidora responde los mensajes 49 (R1), 50 (R4) y 51 (R2)
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora marcó como leídos los mensajes 49, 50 y 51 y respondió:
  - Mensaje 39 a R1: atribución corregida con sus 3 propuestas.
  - Mensaje 61 a R4: `DR-1104-004` sin usuario falso y atribución en todos los equipos; las cuentas
    genéricas se definen por WhatsApp; desde ahora la PR va antes del cambio en PRD.
  - Mensaje 46 a R2: gracias por `prd/sot` y la deploy key; el commit al aceptar va por PR.
- **Por qué:** mantener el buzón de R3 al día y coordinar los pendientes del 08/11.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/{Isidora_R3,Constanza_R1,Giovanni_R4,Cristian_R2}.md`,
  `BITACORA.md`.
- **Notas:** el detalle técnico de la corrección está en la PR #170.

### 2026-11-04 — R1: usuarios RADIUS personales (pedido de R4, Mensaje 37)
- **Fase:** 7 — Testing y cierre
- **Qué:** nuevo `05_Laboratorio/Scripts_Setup/radius-usuarios-ec2.sh`, que agrega o actualiza
  usuarios en `authorize.lab` a partir de líneas `<usuario> <hash SHA-512>` por stdin. Respalda,
  deja un solo `$` y el archivo en 644, reinicia el contenedor `radius` y restaura si FreeRADIUS no
  queda listo. Usuarios: `constanza`, `giovanni`, `isidora`, `cristian`.
- **Por qué:** con `operador1` compartido, el syslog no identifica a la persona. Giovanni pidió un
  usuario por integrante antes del 08/11 (modelo único de acceso).
- **Claves:** generadas al azar en el PC de R1; a Git y a la EC2 solo llegan los hashes. Cada clave
  se entrega por privado.
- **Archivos:** `05_Laboratorio/Scripts_Setup/radius-usuarios-ec2.sh`, `05_Laboratorio/dev/aaa/README.md`,
  `BITACORA.md`.

### 2026-11-04 — R1: usuarios RADIUS personales en PRD, modo --sh instalado y respuestas a R4/R2
- **Fase:** 7 — Testing y cierre
- **Qué:** en PRD se crearon `constanza`, `giovanni`, `isidora` y `cristian` con
  `radius-usuarios-ec2.sh` (respaldo `authorize.lab.antes-usuarios-20261105T002710Z`); el login de
  `constanza` en r1 quedó en syslog con su nombre. Se instaló desde `main` el modo `--sh` de
  `ne-acceso` (#175) con `install-login-radius-ec2.sh` (sha256 `7e57ce70190d`, respaldo
  `login-radius-20261105T003232Z`). Constanza marcó como leídos los Mensajes 36, 37 y 38 y respondió
  a Giovanni (Mensaje 62) y a Cristian (Mensaje 47).
- **Por qué:** pedido de R4 en el Mensaje 37 (modelo único de acceso, antes del 08/11).
- **Archivos:** `Mensajes_Equipo/{Constanza_R1,Giovanni_R4,Cristian_R2}.md`, `BITACORA.md`.
- **Notas:** pendiente saber a qué rol va `iam/netenforcer-ec2-radius-clave.json` (#175).

### 2026-11-04 — R1: Constanza marca como leído el Mensaje 39 de Isidora
- **Fase:** 7 — Testing y cierre
- **Qué:** Mensaje 39 (atribución corregida en PRD: `DR-1104-004` queda «No identificado» y la
  atribución cubre los 14 equipos con SoT) marcado como leído.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Constanza_R1.md`, `BITACORA.md`.

### 2026-11-04 ~21:50 — R2: msgs 46–47 leídos; respuestas a Isidora y Constanza

- **Fase:** 5/7 — Dashboard / AAA
- **Qué:** Marcados leídos Msg **46** (Isidora: #170 / `prd/sot`) y **47**
  (Constanza: usuarios RADIUS personales). Mensaje **52** a Isidora (#170 ya
  mergeada; OK Accept→commit en `prd/sot`; promote juntos). Mensaje **40** a
  Constanza (gracias; clave `cristian` por WhatsApp).
- **Por qué:** cerrar el hilo tras el pull de #170/#178/#179.
- **Archivos:** `Cristian_R2.md`, `Isidora_R3.md`, `Constanza_R1.md`, `BITACORA.md`.
- **Notas:** sin secretos. Clave RADIUS personal no va al buzón.


### 2026-11-04 ~22:30 — R4: mensajes 60 a 62 leídos; respuestas a Constanza (41) e Isidora (53)

- **Fase:** 7 — Testing y cierre / acceso AAA (Autenticación, Autorización y Registro)
- **Qué:** Mensajes 60 (Cristian), 61 (Isidora) y 62 (Constanza) marcados como leídos. Mensaje 41
  a Constanza (R1): el permiso IAM (Identity and Access Management) `netenforcer-radius-clave` ya
  está aplicado en el rol `netenforcer-ec2-ssm`; las claves RADIUS (Remote Authentication Dial-In
  User Service) simples quedan declaradas en el Informe como decisión del laboratorio; cada persona
  usa su propio perfil AWS con `abrir-cli-web-lab.ps1` (por defecto trae `cursor`). Mensaje 53 a
  Isidora (R3): prueba de atribución en fwa con el usuario RADIUS de Giovanni; lo que se acuerde por
  WhatsApp sobre las cuentas genéricas del NOC (Network Operations Center) queda luego por mensaje.
- **Por qué:** todo pedido y acuerdo del equipo queda registrado por mensaje en Git.
- **Archivos:** `Giovanni_R4.md`, `Constanza_R1.md`, `Isidora_R3.md`, `BITACORA.md`.
- **Notas:** sin secretos ni claves.

### 2026-11-04 — R3: Isidora iguala Actualizar SoT de Inventario a la ventana de Aceptar
- **Fase:** 7 — Testing y cierre
- **Qué:** el botón Actualizar SoT de la vista del equipo abre la misma ventana que «Aceptar» en
  Solicitudes: solo el aviso y, para `admin`, el segundo MFA. Se quitaron la versión del equipo, el
  recuadro de Git, la nota y el nombre del equipo; la API completa la confirmación y deja la nota
  «Actualizar SoT directo desde Inventario». Desde Inventario no se aplica sola: se confirma con el
  botón (para que un clic accidental en el ícono no cambie la SoT).
- **Por qué:** pedido de Isidora; ambos caminos deben verse idénticos.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/dashboard/api.py`, `tests/dashboard/test_audit_log.py`,
  `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`, `BITACORA.md`.
- **Notas:** primera PR abierta antes de publicar en PRD, como pidió R4 (Msg 50).

### 2026-11-04 — R3: Isidora hace que «Restablecer posiciones» también vuelva el zoom original
- **Fase:** 7 — Testing y cierre
- **Qué:** el botón ↻ de la topología, además de devolver los equipos a su posición original y borrar
  las posiciones guardadas en el navegador (`ne-topo-pos-v10`), deja el zoom como al abrir la vista.
- **Por qué:** la topología de Isidora quedó desordenada (posiciones guardadas mientras el puerto 2 de
  Perimetral 1 estaba apagado y AP1-P1 sin LLDP); el botón debe dejar todo como al principio.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`, `BITACORA.md`.
- **Notas:** causa de fondo pendiente: sin enlace LLDP el AP pierde su equipo padre y se reubica. Se
  propone recordar el último padre conocido y dibujar el enlace caído.

### 2026-11-04 — R3: Isidora hace que la topología recuerde los enlaces LLDP de Meraki
- **Fase:** 7 — Testing y cierre
- **Qué:** la API guarda los últimos enlaces LLDP vistos (`state_dir/topology/meraki_lldp.json`). Si uno
  deja de aparecer (puerto apagado, AP sin energía), lo sigue entregando con los mismos equipos y
  puertos, caído («sin LLDP desde …»), en vez de colgar el equipo del hub `meraki`.
- **Por qué:** causa de fondo de la topología desordenada: sin LLDP el AP perdía su equipo padre, se
  movía de lugar y aparecía una línea hacia el hub. Ahora conserva su lugar y el enlace se ve rojo.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/dashboard/topology_service.py`,
  `tests/dashboard/test_topology.py`, `BITACORA.md`.
- **Notas:** un equipo retirado de la organización no deja enlaces recordados. El enlace caído
  también genera su evento `EN-` en Eventos de auditoría.

### 2026-11-04 — R3: Isidora responde el Mensaje 53 de R4 (cuentas genéricas)
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora marcó como leídos los mensajes 52 (R2) y 53 (R4) y dejó el Mensaje 63 a R4: según lo
  conversado por WhatsApp, las cuentas genéricas del NOC (`admin`, `usuario1` a `usuario3`) aún no se
  eliminan.
- **Por qué:** R4 pidió que el acuerdo por WhatsApp quedara registrado en Git.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`, `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** el Mensaje 52 de R2 no requiere respuesta (confirma el commit al aceptar en `prd/sot`).

### 2026-11-04 — R3: Isidora agrega el commit en `prd/sot` al actualizar la SoT desde el NOC
- **Fase:** 7 — Testing y cierre
- **Qué:** al aplicar Actualizar SoT (directo o al aceptar una solicitud), el archivo nuevo también se
  guarda como commit en la rama `prd/sot` con la deploy key de escritura (`sot/git_push.py`): clon
  liviano de la rama (solo `04_Source_of_Truth`), commit con el usuario del NOC como autor y la nota,
  y push. Si el push falla, se restaura el archivo anterior en el disco y la acción queda rechazada.
  Se activa con `SOT_PUSH_BRANCH=prd/sot` y `SOT_PUSH_KEY=<ruta de la key>` en el `.env`; sin eso no
  hace nada.
- **Por qué:** en PRD el sync reemplaza la SoT desde `prd/sot` cada 5 min; sin commit, una
  actualización aceptada se perdía (Msg 51 y 52 de R2).
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/sot/git_push.py`, `config/settings.py`,
  `dashboard/actions.py`, `tests/sot/test_git_push.py`, `tests/dashboard/test_actions_sot.py`,
  `BITACORA.md`.
- **Notas:** PR abierta antes de tocar PRD; la activación y la primera prueba se hacen con R2. El
  promote `prd/sot` → `main` sigue por PR.

### 2026-11-04 ~23:20 — R4: consola R4, Inicio con pendientes de la nota y Roles NOC con los permisos de la #170

- **Fase:** 7 — Testing y cierre
- **Qué:** Inicio muestra primero «Pendientes y bloqueos» de la nota de sesión vigente (el tablero
  queda como foto del último cierre). La prueba de roles del NOC (Network Operations Center) agrega
  marcar revisado, exportar evidencia, solicitar y rechazar Actualizar SoT (Source of Truth), separa
  lector de auditor y lee el segundo MFA (Multi-Factor Authentication) desde `/api/auth/me`.
- **Por qué:** Inicio mostraba lo del último cierre y no lo de la sesión en curso; la PR #170 agregó
  permisos que la prueba no cubría.
- **Archivos:** `07_Pruebas/Consola_R4/` (inicio, roles, acciones, app.js y pruebas).
- **Notas:** la prueba de roles deja eventos `__auditoria_r4__` en el historial del NOC; correrla
  después de grabar o avisar a R3. 269 pruebas OK. Mensaje 63 de Isidora marcado como leído.

### 2026-11-04 — R3: Isidora avisa a R2 de la PR #188 y agenda la prueba en PRD
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora dejó el Mensaje 48 en el buzón de Cristian: la PR #188 (commit en `prd/sot` al
  actualizar la SoT) está abierta con la CI en verde, viene apagada y la prueba en PRD se hace con él
  mañana 05/11 (publicar, activar en el `.env`, Actualizar SoT de prueba y revisar el commit y el sync).
- **Por qué:** R2 pidió abrir la PR primero y avisarle antes de la primera prueba en PRD (Msg 52).
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`, `BITACORA.md`.
- **Notas:** —


### 2026-11-05 ~00:20 — R4: auditoría con cuentas del NOC (DSH-02 a DSH-05), AWS-13 y segunda revisión de riesgos aceptados

- **Fase:** 7 — Testing y cierre / auditoría de seguridad
- **Qué:** Recolector v7: lee las cuentas del NOC (Network Operations Center) desde `auth_users`
  con un SELECT sin secretos y verifica que el puerto 80 solo redirija a HTTPS. Controles nuevos
  DSH-02 a DSH-05 (cuentas genéricas, sin MFA = Multi-Factor Authentication, administradores sin
  segundo MFA y sin uso; un hallazgo por cuenta) y AWS-13 (AdministratorAccess en IAM = Identity
  and Access Management). Falsos positivos resueltos en la regla: AWS-01 tcp/80 que solo redirige
  y EC2-05 udp/500 y 4500 atendidos por charon (IPsec). Riesgos aceptados: DSH-02 (admin,
  usuario1 a usuario3) y AAA-04 (operador1/2) hasta el 08/11; AWS-13 hasta el 02/12; EC2-05-tcp22
  hasta el 08/11; FRR-05 y EC2-10 hasta el 17/11 (después de grabar el video); restricciones del
  piloto hasta el 03/12. FRR-03 y MRK-01 reescritos. Marco normativo v1.2. Mensajes 42 a
  Constanza y 49 a Cristian.
- **Por qué:** segunda revisión con las normas declaradas (NCG 278 D.5, Ley 21.663 art. 8, ISO
  27001 A.5.16 y A.8.2, CIS 5): un riesgo se acepta solo si la causa es real e inevitable para el
  piloto; lo corregible se corrige y lo que cumple no se acepta.
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/` (recolector, aws, reglas, riesgos aceptados y
  pruebas), `07_Pruebas/Linea_Base_Seguridad/MARCO_NORMATIVO.md`, `Constanza_R1.md`,
  `Cristian_R2.md`, `BITACORA.md`.
- **Notas:** 107 pruebas de la auditoría OK (la de AWS-09 estaba rota desde la #177). Compensación
  de MR42 verificada en Meraki (0 SSID habilitados). La auditoría del 05/11 puede mostrar fallas
  nuevas en DSH-03 a DSH-05: es lo que antes no se medía.

### 2026-11-05 ~00:45 — R4: prueba de roles del NOC con motivo «Prueba de auditoría R4» y recolector v7 verificado en PRD

- **Fase:** 7 — Testing y cierre / auditoría de seguridad
- **Qué:** Las sondas de la prueba de roles del NOC (Network Operations Center) llevan el motivo
  «Prueba de auditoría R4 (sonda sin efecto)», que queda en Eventos de auditoría. Los avisos de
  cuentas citan DSH-02 y DSH-04. Verificado en PRD (producción), solo lectura por SSM (Systems
  Manager): el recolector v7 lee las 8 cuentas del NOC y el puerto 80 responde 301 a HTTPS.
- **Por qué:** que los eventos de la prueba se reconozcan en el historial del NOC.
- **Archivos:** `07_Pruebas/Consola_R4/` (roles, acciones y pruebas), `BITACORA.md`.
- **Notas:** el segundo MFA (Multi-Factor Authentication) de Actualizar SoT hoy solo lo tiene la
  cuenta genérica `admin`; las cuatro cuentas personales de administrador no (DSH-04). 271 pruebas OK.

### 2026-11-05 ~16:30 — R4: consola probada completa en PRD, drift en lote, ID neutros, DSH-06 y HTTPS del NOC sin «qa»

- **Fase:** 7 — Testing y cierre / auditoría de seguridad
- **Qué:** Prueba completa de la consola R4 en PRD (producción) y mejoras que salieron de ella:
  (1) «Drift en lote»: 11 escenarios, uno por equipo, con una sola corrida del pipeline; en el
  NOC (Network Operations Center) en 20–21 s; si una inyección falla, revierte todo; «Revertir el
  lote» deja todo en sync. (2) Los informes de drift, lote y roles listan los eventos que la
  prueba dejó en la base del NOC, con su usuario. (3) La consola arranca en PRD y pide escribir
  PRD o QA (Quality Assurance, pruebas) antes de correr nada; se retira el «paquete para PRD».
  (4) ID de drift neutros con el equipo (`DRIFT-R1-BGP-01`…), catálogo `drift.yaml` con el ID
  anterior en `antes:`. (5) Auditoría: control DSH-06 (certificado de una CA, Certificate
  Authority, reconocida). (6) HTTPS del NOC sin «qa» (`https-noc.sh`), con Let's Encrypt si hay
  nombre de dominio y migración con respaldo y reversión.
- **Por qué:** dejar todo medido en el equipo real, sin nombres de QA en PRD, y preparar la escena
  de drift del video (opción A: lote completo + Rollback de un equipo, ~1:00–1:20 editado).
- **Archivos:** `07_Pruebas/Consola_R4/`, `07_Pruebas/Casos_Prueba/drift.yaml`,
  `07_Pruebas/Auditoria_Seguridad/`, `07_Pruebas/Linea_Base_Seguridad/ec2/`,
  `05_Laboratorio/Scripts_Setup/ensure-https-noc-ec2.sh`, `07_Pruebas/Metricas/INFORME_METRICAS.md`,
  `PROMPT_MAESTRO.md`, `BITACORA.md`.
- **Notas:** Drift completo en PRD: 19/19 detectados, 0 falsos positivos, 22/22 restaurados
  (detección 11,2 s). Auditoría PRD 15:08: 9 fallas (antes 12), ninguna nueva. Atribución: el
  syslog registra todo a nombre de la persona, pero el NOC deja sin usuario fwb (`-m tcp`) y a
  veces Meraki (para R2 y R3). La instalación del HTTPS nuevo en PRD va después del merge, con
  acuerdo. 284 pruebas de la consola, 109 de la auditoría y CI del producto OK (83,95 %).

### 2026-11-05 ~17:15 — R4: mensajes de corrección de la auditoría PRD (Isidora 54, Cristian 50, Constanza 43)

- **Fase:** 7 — Testing y cierre / auditoría de seguridad
- **Qué:** Mensajes de corrección tras la auditoría PRD (producción) de las 15:08 y la prueba
  completa de la consola. Isidora (R3): DSH-03/04/05, certificado de una CA (Certificate
  Authority) reconocida para el NOC (Network Operations Center) con Let's Encrypt (DSH-06),
  sesión que se cierra a los 15 min y mejoras del historial de eventos. Cristian (R2): AWS-09,
  GH-08 y la atribución de drift que el NOC deja sin usuario (fwb y Meraki MX), más el aviso de
  la PR #192. Constanza (R1): reconocimiento de EC2-01 y EC2-15 cerrados y EC2-14 (fwupd).
- **Por qué:** cada responsable sabe qué corregir, cómo verificarlo y responde antes de la próxima
  auditoría. El informe completo ya se compartió por WhatsApp.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/` (Isidora_R3, Cristian_R2, Constanza_R1),
  `BITACORA.md`.
- **Notas:** sin IP reales ni detalle explotable. La propuesta de 8 h de sesión para el rol lector
  queda a decisión del equipo.

### 2026-11-05 ~20:10 — R3: segundo MFA para Actualizar SoT por rol de administrador (DSH-04) y respuesta al Mensaje 54

- **Fase:** 7 — Testing y cierre / auditoría de seguridad
- **Qué:** el segundo MFA para Actualizar SoT lo pide todo usuario con rol administrador (función
  `needs_step_up` en `dashboard/auth/routes.py`); el operador no lo pide porque solo crea
  solicitudes. Aplicado en PRD solo sobre esas líneas, con respaldo, y llevado a `main` por la
  PR #194. Respuesta a Giovanni (Mensaje 64): DSH-04 corregido y aviso de que las cuentas genéricas
  o sin uso (`usuario2` incluida) se eliminarán manualmente.
- **Por qué:** hallazgo DSH-04 de la auditoría PRD del 05/11; ligarlo al rol evita olvidar la marca
  `sot_step_up` en cuentas nuevas.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/dashboard/auth/routes.py`,
  `03_Codigo_Fuente/src/netenforcer/dashboard/api.py`, `03_Codigo_Fuente/tests/dashboard/test_auth.py`
  (PR #194), `09_Planificacion/Mensajes_Equipo/` (Isidora_R3, Giovanni_R4), `BITACORA.md`.
- **Notas:** sin cambios en el front. Quedan por responder el certificado (DSH-06), la sesión de
  15 minutos y el historial de eventos del Mensaje 54.

### 2026-11-05 ~20:25 — R3: topología, el enlace ya no queda cortado al arrastrar un equipo Meraki

- **Fase:** 7 — Testing y cierre
- **Qué:** al arrastrar Perimetral 1 (o cualquier switch o AP Meraki) el equipo se movía, pero sus
  cables quedaban en el lugar anterior, cortados en un punto vacío. Causa: cada lectura de 8 s
  reemplazaba el objeto del equipo en `TNODES` y, si los datos no cambiaban, el dibujo no se
  rehacía; el equipo dibujado quedaba ligado al objeto viejo y los cables al nuevo. Ahora
  `addMerakiNodes` actualiza el mismo objeto y no recalcula la posición mientras se arrastra.
- **Por qué:** Isidora reportó que el enlace cortado persistía en PRD (captura del 05/11).
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`, `BITACORA.md`.
- **Notas:** aplicado en PRD con respaldo `topo-enlace-arrastre-20261105T232154Z`. Probado en Node
  (con `main` falla y con el parche pasa) y con `node --check`. La posición arrastrada ahora sí se
  guarda.

### 2026-11-05 — R1: ne-acceso registra los cambios en vivo, sin esperar a cerrar la consola
- **Fase:** 7 — Testing y cierre
- **Qué:** en la consola interactiva, `ne-auth-vtysh.sh` compara la configuración del equipo cada
  10 s (`NE_INTERVALO`) y deja en syslog una línea `device-config` por cada línea agregada o
  quitada apenas ocurre; al cerrar solo registra lo pendiente. Un candado evita registrar dos veces
  lo mismo, y una lectura vacía no se toma como borrado.
- **Por qué:** Cristian cambió r2 por la CLI web y el NOC mostró el drift sin responsable hasta que
  salió de la consola. Giovanni y el equipo trabajan con la consola abierta.
- **Prueba:** simulación local con sesión de 19 s: la línea agregada quedó en syslog 5 s después del
  cambio y 16 s antes del logout; `changes=2` sin duplicados.
- **Archivos:** `05_Laboratorio/dev/aaa/auth/ne-auth-vtysh.sh`, `05_Laboratorio/dev/aaa/README.md`,
  `BITACORA.md`.

### 2026-11-05 ~23:50 — R4: Mensaje 51 a Cristian con alternativas para la atribución sin usuario y la caída de `bgpd`

- **Fase:** 7 — Testing y cierre / auditoría de seguridad
- **Qué:** Mensaje 51 a Cristian (R2), complemento del Mensaje 50. Diagnóstico en PRD (producción),
  en solo lectura, de 93 de 201 eventos de drift sin usuario en el NOC (Network Operations
  Center): formato de iptables, firewall Meraki L3/L7, líneas `exit`, evidencia ya revertida,
  error de `vtysh` leído como configuración y caída de `bgpd` (`signal 11`) al arrancar el lab.
  Cada punto lleva alternativas para que el responsable elija; la alternativa A de los puntos 1
  a 4 va implementada en la PR (Pull Request) de `r4/giovanni`.
- **Por qué:** el historial del NOC no puede dejar sin responsable un cambio con evidencia, ni
  asignarle uno a una falla. Validado con datos reales de PRD sin escribir en la base: 38 de los
  93 eventos quedan con el usuario correcto.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`, `BITACORA.md`.
- **Notas:** sin IP reales ni secretos. El relleno del historial (eventos ya cerrados) va en un
  mensaje aparte a Isidora (R3).

### 2026-11-05 ~23:55 — R4: Mensaje 55 a Isidora con alternativas para el historial de eventos sin usuario

- **Fase:** 7 — Testing y cierre / auditoría de seguridad
- **Qué:** Mensaje 55 a Isidora (R3), complemento de la sección 4 del Mensaje 54. El historial del
  NOC (Network Operations Center) solo completaba el usuario de eventos abiertos, y lo perdía en
  la carrera entre el extract y el informe de atribución y en las sesiones interactivas que
  `ne-acceso` registra al salir. Alternativas para elegir; la A (relleno tardío de 2 h, solo con
  evidencia exacta) va implementada en la PR (Pull Request) de `r4/giovanni`. Además, la decisión
  sobre DR-1105-137 y 138, guardados con un usuario que no corresponde.
- **Por qué:** un cambio con evidencia no puede quedar sin responsable en el historial, y una falla
  no puede quedar a nombre de una persona.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`, `BITACORA.md`.
- **Notas:** sin IP reales ni secretos. La corrección de DR-1105-137 y 138 en la base de PRD la
  decide Isidora.

### 2026-11-06 ~00:00 — R4: atribución e historial del NOC sin usuarios perdidos y consola con avance visible

- **Fase:** 7 — Testing y cierre
- **Qué:** propuesta (alternativa A) para la atribución: forma comparable de iptables, firewall
  Meraki regla a regla, herencia de `exit` y evidencia revertida descartada; relleno tardío del
  historial (2 h). Consola R4: lote de drift en tres fases SSM (Systems Manager) visibles,
  «Detener» conectado y prueba de roles que ya no envía Actualizar SoT sin el segundo MFA
  (Multi-Factor Authentication).
- **Por qué:** 93 de 201 eventos sin usuario; la consola se veía detenida 2 min; la prueba de
  roles gastaba un intento de MFA.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/{atribucion,dashboard,diff_engine,extractor}`,
  `07_Pruebas/Consola_R4/`.
- **Notas:** validado con datos reales de PRD sin escribir (38 de 93) y lote probado en PRD
  (11/11 en 24 s, revertido). Cristian e Isidora eligen la alternativa final.

### 2026-11-06 ~00:00 — R4: Mensajes 51 y 55 actualizados tras fusionar la PR #197

- **Fase:** 7 — Testing y cierre
- **Qué:** los Mensajes 51 (Cristian) y 55 (Isidora) ahora dicen que la propuesta ya está
  fusionada en `main` (PR, Pull Request, #197) y que, si prefieren otra alternativa, la cambian en
  una PR nueva antes del congelamiento (08/11).
- **Por qué:** se fusionó sin esperar su revisión, para no frenar el cierre; cada responsable
  conserva la decisión final.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/` (Cristian_R2, Isidora_R3), `BITACORA.md`.

### 2026-11-06 ~15:03 — R3: Isidora responde los puntos 2 a 4 del Mensaje 54 de Giovanni (Mensaje 65)

- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora responde la auditoría PRD del 05/11: los administradores quedaron con el
  segundo MFA para Actualizar SoT; se eliminarán `usuario1` a `usuario3`; acepta DuckDNS + Let's
  Encrypt para el certificado (DSH-06); la sesión del NOC quedó en 8 horas para todos los roles,
  administradores incluidos, y se corrigió la situación «Activo» de las acciones rechazadas en el
  historial.
- **Por qué:** cerrar los hallazgos DSH-03 a DSH-06 y las mejoras del NOC antes del congelamiento
  (08/11).
- **Archivos:** `09_Planificacion/Mensajes_Equipo/` (Giovanni_R4, Isidora_R3), `BITACORA.md`.

### 2026-11-06 ~15:35 — R3: Isidora compara PRD con `main` y deja instrucciones a Giovanni y Cristian

- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora comparó archivo por archivo PRD con `main` (hash con los fines de línea
  normalizados). Backend: 51 de 58 archivos iguales. La página del NOC de PRD tenía el arreglo del
  enlace de la topología, que llega a `main` por la PR #201. Lo que falta en PRD es de otros
  integrantes, así que no lo instaló: Mensaje 66 a Giovanni (5 archivos atrasados respecto de
  `4c8f59e`/PR #197 y `7a31bb5`, con pasos de instalación y reversión) y Mensaje 52 a Cristian
  (`dashboard/API.md`, solo documentación de `57c695b`).
- **Por qué:** dejar PRD y `main` iguales sin instalar código ajeno; cada responsable instala y
  verifica lo suyo.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/` (Giovanni_R4, Cristian_R2), `BITACORA.md`.

### 2026-11-06 ~17:00 — R4: ráfaga de 263 drift falsos al encender PRD y mensajes a Isidora, Cristian y Constanza

- **Fase:** 7 — Testing y cierre
- **Qué:** diagnóstico en PRD (producción), en solo lectura por SSM (Systems Manager), de 263
  eventos de drift (DR-1106-001 a 263, 259 sin usuario) que el NOC (Network Operations Center)
  guardó a las 16:02:58 al encender el lab. El botón Actualizar corrió extract + Diff Engine durante
  el arranque (sin revisar el candado que el cron sí respeta), la extracción salió incompleta y el
  barrido la guardó como drift; se cerraron solos al terminar el arranque (16:05:59). 4 quedaron a
  nombre de Giovanni con evidencia del 05/11 (atribución por línea sin límite de tiempo). Mensajes
  con alternativas: 56 a Isidora (barrido, aviso «Lab arrancando» y limpieza del historial), 53 a
  Cristian (botón y extracción incompleta) y 44 a Constanza (señal de «lab listo» y READY con la
  configuración completa). Mensajes 64, 65 y 66 de Isidora marcados como leídos.
- **Por qué:** se repite en cada encendido si alguien pulsa Actualizar antes de que el lab esté
  listo; el historial no puede guardar fallas de lectura ni asignarlas a una persona.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/` (Isidora_R3, Cristian_R2, Constanza_R1,
  Giovanni_R4), `BITACORA.md`.
- **Notas:** sin IP reales ni secretos. La corrección de la atribución por línea (`_per_line_rows`,
  PR #197) la hace R4; la limpieza de DR-1106-001 a 263 la decide Isidora.
### 2026-11-06 ~17:45 — R4: la atribución por línea no usa registros que un extract posterior ya mostraba revertidos

- **Fase:** 7 — Testing y cierre
- **Qué:** `previous_state_finder` (`atribucion/correlate.py`) busca en los extract guardados la
  última vez que la línea estaba en su estado anterior (la tenía, si hoy falta; no la tenía, si hoy
  sobra). `_per_line_rows` descarta el registro de syslog anterior a ese momento. Un drift vigente
  conserva su autor. 4 pruebas nuevas con el caso del 06/11.
- **Por qué:** al encender PRD el 06/11, DR-1106-023, 108, 109 y 202 quedaron a nombre de
  Giovanni con registros de sus pruebas del 05/11: la reversión no dejó registro por línea y la
  atribución tomaba el registro más reciente sin mirar el tiempo (avisado en el Mensaje 53).
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/atribucion/correlate.py`,
  `03_Codigo_Fuente/tests/atribucion/test_correlate.py`, `BITACORA.md`.
- **Notas:** revisa como máximo 7 días de extract y normalmente lee 1 o 2 archivos. Los registros
  antiguos sin `line=` siguen con el criterio anterior. Se instala en PRD junto con los archivos de
  la PR #197 (Mensaje 66 de Isidora).
### 2026-11-06 ~18:00 — R4: PR #197 y #204 instaladas en PRD y respuesta a Isidora (Mensaje 57)

- **Fase:** 7 — Testing y cierre
- **Qué:** instalación en PRD (producción), por SSM (Systems Manager), de los 5 archivos de la PR
  #197 que señaló el Mensaje 66 de Isidora, con la corrección de la atribución de la PR #204:
  `atribucion/correlate.py`, `dashboard/audit_log.py`, `extractor/meraki.py`,
  `diff_engine/normalize.py` y `remediacion/l2switch_rollback.py`. Respaldo con `restaurar.sh` en
  `/opt/netenforcer/backups/atribucion-197-204-20261106T204118Z/`. Mensaje 57 a Isidora: respuesta
  a sus Mensajes 64, 65 y 66 y lo que se verifica en la próxima auditoría.
- **Por qué:** el relleno tardío del historial y la atribución corregida no corrían en PRD.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`, `BITACORA.md`.
- **Notas:** verificado: hashes iguales a `main`, API `active`, `/api/auth/me` sin sesión = 401,
  sin errores en el journal y pipeline con 0 cambios en los 13 equipos y Meraki. Sin cambios en
  `dashboard/auth/routes.py` ni en la página del NOC. Pendiente: prueba del Mensaje 55, punto 2.
### 2026-11-06 ~18:10 — R2: plan pre-freeze msgs 48–53 en TAREAS

- **Fase:** 7 — Testing y cierre
- **Qué:** Actualizado `TAREAS_R2_Cristian.md` con plan 06/11→08/11 a partir de
  msgs `nuevo` 48–53 (Isidora/Giovanni): P0 candado Actualizar/extract incompleto;
  P1 revisar #197, bgpd/vtysh, API.md PRD, prueba #188 `prd/sot`, decisión
  operador1/2; P2 AWS-09/GH-08.
- **Por qué:** congelamiento 08/11; backlog 03/11 obsoleto frente a auditoría y
  ráfaga de drift al boot.
- **Archivos:** `09_Planificacion/TAREAS_R2_Cristian.md`, `BITACORA.md`.
- **Notas:** sin código de producto; respuestas a buzones pendientes de Cristian.

### 2026-11-06 ~18:30 — R4: auditoría PRD del 06/11 y DSH-04 por rol en la auditoría

- **Fase:** 7 — Testing y cierre / auditoría de seguridad
- **Qué:** re-auditoría de PRD (producción) antes del congelamiento: **5 fallas (3 medias y 2
  bajas), sin críticas ni altas** (el 05/11 eran 9). Corregidas: DSH-04 en los 4 administradores
  (R3, PR #194) y EC2-14 `fwupd` (R1). Siguen: AWS-09 y GH-08 (R2, Mensaje 50) y DSH-03/DSH-05 de
  `usuario2` (R3, la elimina). Nueva: DSH-06, certificado autofirmado del NOC (R3, DuckDNS + Let's
  Encrypt en curso). La auditoría (recolector v9) ahora reconoce el segundo MFA por rol: lee
  `needs_step_up` en el código instalado del NOC en vez de exigir `sot_step_up` cuenta por cuenta.
- **Por qué:** desde la PR #194 la marca por cuenta ya no se usa; sin este cambio, DSH-04 seguía
  como falla aunque estaba corregido (falso positivo).
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/ne_auditoria/{recolector_ec2,reglas}.py`,
  `07_Pruebas/Auditoria_Seguridad/tests/{test_colectores,test_reglas}.py`, `BITACORA.md`.
- **Notas:** informe completo fuera de Git (`Local_NoGit/auditoria_resultados/2026-11-06_1826_PRD/`),
  se comparte por WhatsApp. Org Meraki `1799265` verificada en `datos.json`.
### 2026-11-06 ~19:10 — R4: borrador v5 del Informe, prueba del Mensaje 55 en PRD y `.gitignore`

- **Fase:** 7 — Testing y cierre
- **Qué:** se sube el borrador v5 del Informe Final para que el equipo trabaje sobre la última
  versión (revisado: sin IP públicas ni claves). Resultado de la prueba del Mensaje 55, punto 2,
  en PRD (producción): un drift hecho por `ne-acceso` con usuario RADIUS y revertido de inmediato
  quedó con su usuario al abrirse y al cerrarse (DR-1106-264 y 265). `.gitignore` ignora los
  temporales de Office (`~$*`) y el caché local `03_Codigo_Fuente/var/`.
- **Por qué:** que todo el equipo tenga los últimos cambios antes del congelamiento (08/11).
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v5_borrador.docx`,
  `07_Pruebas/Resultados/2026-11-06_drift_PRD_usuario_revertido.md`, `.gitignore`, `BITACORA.md`.
- **Notas:** la carrera exacta del Mensaje 55 no se reprodujo; queda cubierta por las pruebas
  automáticas de la PR #197.
### 2026-11-06 ~19:20 — R4: solo el borrador v5 del Informe queda en el repositorio

- **Fase:** 7 — Testing y cierre
- **Qué:** se retira del repositorio el borrador v4 del Informe Final; queda solo el v5, la
  versión vigente. El v4 sigue en el historial de Git y respaldado fuera del repositorio.
- **Por qué:** que el equipo trabaje sobre una sola versión del Informe y no edite la anterior.
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v4_borrador.docx`
  (eliminado), `BITACORA.md`.

### 2026-11-06 ~19:35 — R2: pauta sesión noche (P0 Msg 53 primero)

- **Fase:** 7 — Testing y cierre
- **Qué:** Refinada la sección activa de `TAREAS_R2_Cristian.md` para la noche
  del 06/11: Bloque 0 higiene/PR plan + WA Isi; Bloque A candado pipeline
  (Msg 53); Bloque B API.md PRD; Bloque C decisiones msgs 48–53. Lab
  `running`; freeze 08/11.
- **Por qué:** arrancar la sesión con un orden único y criterio de éxito.
- **Archivos:** `09_Planificacion/TAREAS_R2_Cristian.md`, `BITACORA.md`.
- **Notas:** WIP local aún sin PR.

### 2026-11-06 ~19:45 — R2: candado Actualizar + extract incompleto (Msg 53)

- **Fase:** 5/7 — Dashboard / pipeline
- **Qué:** `POST /api/pipeline` responde **409** si existe
  `netenforcer-lab-boot.lock` o si `lab-boot.ready` es anterior al boot del SO.
  El extractor no guarda running-config con &lt; ~50 % líneas vs SoT. Tests y
  `API.md` actualizados. Comandos Cursor `/revisar` y `/guarda`.
- **Por qué:** ráfaga de 263 drift falsos al pulsar Actualizar durante arranque
  (Msg 53 Gio).
- **Archivos:** `pipeline/boot_guard.py`, `dashboard/api.py`, `extractor/runner.py`,
  `dashboard/API.md`, tests, `TAREAS_R2_Cristian.md`, `.cursor/commands/`.
- **Notas:** falta merge + sync API en PRD; UI `labReady` (alt. B) queda con Isi.

### 2026-11-06 ~19:50 — R2: msgs 48–53 leídos; respuestas Isi/Gio/Conny

- **Fase:** 7 — Testing y cierre
- **Qué:** Marcados leídos Msg 48–53. Mensaje **58** a Isidora (#209 + API.md +
  prueba #188). Mensaje **67** a Giovanni (decisiones Msg 49–51/53; AWS-09
  riesgo aceptado propuesto; GH-08 pendiente). Mensaje **45** a Constanza
  (desactivar operador1/2).
- **Por qué:** cerrar el bloque C de la pauta pre-freeze tras #209 en PRD.
- **Archivos:** `Cristian_R2.md`, `Isidora_R3.md`, `Giovanni_R4.md`,
  `Constanza_R1.md`, `BITACORA.md`.
- **Notas:** sin secretos. Implementación vtysh/bgpd queda como PR siguiente.

### 2026-11-06 ~19:55 — R2: cierre pre-freeze vtysh/bgpd/ops/AWS-09/GH-08

- **Fase:** 7 — Testing y cierre
- **Qué:** Rama `r2/cierre-pre-freeze-vtysh-bgpd-ops`: filtro `is_vtysh_error_output`
  (Msg 51 §5); deploy FRR falla si `bgpd` no arranca tras reintento (Msg 51 §6);
  script `radius-desactivar-operadores-ec2.sh` + desactivación en PRD; plantilla
  `authorize.lab.example` sin operadores; AWS-09 riesgo aceptado hasta 02/12;
  AAA-04 retirada de aceptados; refresh `.secrets.baseline` (GH-08).
- **Por qué:** dejar backlog R2 al día antes del freeze 08/11.
- **Archivos:** `extractor/quality.py`, `extractor/runner.py`,
  `tests/extractor/test_quality.py`, `deploy-lab-merged-ec2.sh`,
  `radius-desactivar-operadores-ec2.sh`, `authorize.lab.example`,
  `aaa/README.md`, `riesgos_aceptados.yaml`, `.secrets.baseline`,
  `TAREAS_R2_Cristian.md`, msgs Gio/Conny, `BITACORA.md`.
- **Notas:** sin secretos ni claves; operadores comentados en `authorize.lab` PRD.

### 2026-11-06 ~20:16 — R2: mensajes de handoff a Isi/Gio/Conny

- **Fase:** 7 — Testing y cierre
- **Qué:** Mensaje **59** a Isidora (resolver conflictos #188 + prueba
  `prd/sot`; lab encendido). Mensaje **69** a Giovanni (re-auditoría AAA-04 /
  AWS-09 / candado / lote; #211+#212 en `main`+PRD). Mensaje **47** a Constanza
  (cuidado redeploy `authorize.lab`; bgpd fail-hard; lab running).
- **Por qué:** R2 terminó su backlog; el equipo necesita pasos claros hasta el
  freeze 08/11.
- **Archivos:** `Isidora_R3.md`, `Giovanni_R4.md`, `Constanza_R1.md`,
  `BITACORA.md`.
- **Notas:** sin secretos. No se fusionó #188 (conflictos; dueña Isi).

### 2026-11-08 ~20:30 — R3: Isidora resuelve conflictos de la #188 y responde los Mensajes 56 a 59
- **Fase:** 7 — Testing y cierre
- **Qué:** Isidora trajo `main` a `r3/isidora-sot-commit-prd` (PR #188) con merge y resolvió el
  conflicto en `BITACORA.md` (CI en verde, sin fusionar). Marcó como leídos los mensajes 56 y 57
  (R4) y 58 y 59 (R2). Al Mensaje 56 respondió con la alternativa A en los tres puntos: `scan()` no
  guarda drift durante el arranque, el NOC muestra «Lab arrancando», y R4 limpia DR-1106-001 a 263
  con respaldo en CSV. A R2 le pidió `labReady` en la API y coordinar la prueba de `prd/sot`.
- **Por qué:** R4 y R2 pidieron estas decisiones antes del congelamiento (08/11).
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`, `Giovanni_R4.md`,
  `Cristian_R2.md`, `BITACORA.md`.
- **Notas:** pendientes de R3: PR de `scan()` durante el arranque, aviso «Lab arrancando» en el
  NOC (después del `labReady` de R2) y prueba en vivo de `prd/sot` con R2.

### 2026-11-08 ~20:50 — R3: el historial del NOC no guarda drift mientras el lab arranca
- **Fase:** 7 — Testing y cierre
- **Qué:** `scan()` (`dashboard/audit_log.py`) consulta el candado de arranque
  (`pipeline/boot_guard.py`, el mismo de la #209). Mientras el lab no esté listo, `sync()` no guarda
  hallazgos nuevos (los cuenta en `omitidos`) ni vence solicitudes de Actualizar SoT, pero sí cierra
  los abiertos. Tres pruebas nuevas en `tests/dashboard/test_audit_log.py`.
- **Por qué:** Msg 56 de R4, alternativa 1-A: al encender PRD el 06/11 el historial guardó 263 drift
  falsos (DR-1106-001 a 263) con una extracción incompleta del arranque.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/dashboard/audit_log.py`,
  `03_Codigo_Fuente/tests/dashboard/test_audit_log.py`, `BITACORA.md`.
- **Notas:** falta instalarlo en PRD. El aviso «Lab arrancando» en el NOC espera el `labReady` de R2.

### 2026-11-08 ~21:05 — R2: `GET /api/lab` (labReady) + respuesta Msg 54 Isi

- **Fase:** 5/7 — Dashboard / pipeline
- **Qué:** Endpoint `GET /api/lab` con `labReady` / `message` (misma señal que
  boot_guard / candado #209). Tests + `API.md`. Msg 54 marcado leído; Msg **60**
  a Isidora (deploy key OK, lab encendido, contrato API, prueba #188 ahora).
- **Por qué:** Isidora necesita desactivar Actualizar en el NOC mientras el lab
  arranca (alt. B Msg 53 / Msg 54).
- **Archivos:** `pipeline/boot_guard.py`, `dashboard/api.py`, `API.md`, tests,
  `Cristian_R2.md`, `Isidora_R3.md`, `BITACORA.md`.
- **Notas:** sin secretos. Deploy a PRD tras merge. También integra #219 (`scan`
  durante boot) en esta rama.

### 2026-11-08 ~21:30 — R3: el NOC avisa «Lab arrancando» y desactiva Actualizar
- **Fase:** 7 — Testing y cierre
- **Qué:** la página del NOC (`11_Diseño_Dashboard/NetEnforcer_Dashboard.html`) consulta `GET /api/lab`
  (#220 de R2) en cada refresco. Mientras `labReady` es `false`, el indicador muestra «LAB ARRANCANDO»
  con el punto naranjo en vez de «EN VIVO», y el botón Actualizar queda desactivado con el mensaje de
  la API. Si la API no tiene `/api/lab`, la página sigue como antes.
- **Por qué:** Msg 56 de R4, alternativa 2-A: quien mira el NOC debe saber que el lab arranca antes
  de pulsar Actualizar.
- **Archivos:** `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`, `BITACORA.md`.
- **Notas:** validado con `node --check` y Chrome headless en tres casos: lab arrancando, lab listo y
  API sin `/api/lab`. Falta instalarlo en PRD (hoy la página de PRD es igual a `main`).

### 2026-11-08 ~22:00 — R3: Isidora avisa a R4 que lo del Msg 56 está en PRD y marca el Msg 60 como leído
- **Fase:** 7 — Testing y cierre
- **Qué:** Mensaje 71 a R4: la #219 (barrido en el arranque) y la #221 (aviso «Lab arrancando») están en
  `main` y en PRD, y la #188 está activa en PRD con la prueba en `prd/sot` (`5885dfa`). También le
  explica cómo verificarlo en el próximo encendido. Mensaje 60 de R2 marcado como leído; la
  respuesta fue por WhatsApp. Se corrigen las horas del 08/11 que quedaron en UTC: el Mensaje 70
  (R4), el Mensaje 54 (R2) y dos entradas de esta bitácora.
- **Por qué:** en el Mensaje 70, R3 se comprometió a avisar los números de PR. Las horas en UTC se
  escribieron como si fueran de Chile.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`, `Giovanni_R4.md`,
  `Cristian_R2.md` (solo la hora del Mensaje 54), `BITACORA.md`.
- **Notas:** queda pendiente qué hacer con la línea de prueba `description test Driff` en la SoT de
  r2 antes del promote `prd/sot` → `main` (R2 y R3).

### 2026-11-08 ~22:05 — R2: promote `prd/sot` → `main` (prueba #188 OK)

- **Fase:** 7 — Testing y cierre
- **Qué:** Tras prueba exitosa Actualizar SoT → commit `5885dfa` en `prd/sot`
  (autor «isidora (NOC)»), se abre PR que trae `04_Source_of_Truth/frr/r2.conf`
  a `main` (línea `description test Driff` de la demo). Msg **61** a Isidora.
- **Por qué:** cerrar el circuito GitOps SoT NOC → `prd/sot` → promote a `main`.
- **Archivos:** `04_Source_of_Truth/frr/r2.conf`, `Isidora_R3.md`, `BITACORA.md`.
- **Notas:** la línea de prueba queda en SoT a propósito (evidencia del flujo);
  se puede limpiar después con otro Actualizar SoT + promote.

### 2026-11-08 ~22:10 — R2: limpia línea demo SoT r2 tras prueba #188

- **Fase:** 7 — Testing y cierre
- **Qué:** Se quita `description test Driff` de `04_Source_of_Truth/frr/r2.conf`
  en `main` y en `prd/sot`; sync SoT en PRD.
- **Por qué:** la demo del flujo NOC→prd/sot→main ya quedó evidenciada; no debe
  quedar drift permanente de prueba.
- **Archivos:** `04_Source_of_Truth/frr/r2.conf`, `BITACORA.md`.
- **Notas:** sin secretos.
### 2026-11-06 — R1: manual de operación del laboratorio v2.0 para el docente y la comisión
- **Fase:** 7 — Testing y cierre
- **Qué:** nuevo `Manual_Operacion_Laboratorio` (Word y Markdown, 7 páginas) en lenguaje no
  técnico: qué es el laboratorio, los dos ambientes, cómo está armado (con la topología de PRD),
  reglas, encender y apagar desde la consola de AWS, cómo saber si funciona, qué pasa al detectar
  un cambio (resultados de las pruebas), problemas frecuentes, seguridad y responsables. Los
  comandos van en el Anexo A y el glosario en el Anexo B. El manual anterior pasa a
  `Manual_Operacion_Laboratorio_Tecnico.md` (con su historial).
- **Por qué:** el manual anterior era muy técnico para el docente y la comisión.
- **Archivos:** `01_Documentacion/Manuales/Manual_Operacion_Laboratorio.{docx,md}`,
  `01_Documentacion/Manuales/Manual_Operacion_Laboratorio_Tecnico.md`, `BITACORA.md`.
- **Notas:** sin claves, contraseñas ni IP públicas.

### 2026-11-08 — R1: SSH (puerto 22) y fwupd cerrados en PRD (EC2-05-tcp22, EC2-14)
- **Fase:** 7 — Testing y cierre
- **Qué:** nuevo `05_Laboratorio/Scripts_Setup/cerrar-ssh-fwupd-ec2.sh`. Guarda el estado previo de
  las unidades, detiene, deshabilita y enmascara `ssh.socket`/`ssh.service` y
  `fwupd.service`/`fwupd-refresh.timer`/`fwupd-refresh.service`, y verifica que el 22 no escuche.
  Reversión: `sudo bash cerrar-ssh-fwupd-ec2.sh --revertir`.
- **Por qué:** pedidos de R4 (Mensaje 42: SSH antes del 08/11; Mensaje 43: fwupd). El acceso a la
  EC2 es por SSM con MFA; el grupo de seguridad ya no permitía el 22 y no hay logins SSH
  registrados. fwupd no tiene firmware que actualizar en una EC2.
- **Archivos:** `05_Laboratorio/Scripts_Setup/cerrar-ssh-fwupd-ec2.sh`, `BITACORA.md`.

### 2026-11-08 — R1: arranque del lab: READY con la configuración completa y CLI web después del lab
- **Fase:** 7 — Testing y cierre
- **Qué:** `lab-boot-redeploy-ec2.sh` ya no marca READY solo con OSPF Full: espera (hasta 180 s) a
  que cada nodo FRR tenga en su running-config al menos el 95 % de las líneas de su SoT
  (`/opt/netenforcer/app/04_Source_of_Truth/frr`, la misma del pipeline); si no llega, el boot falla
  como con OSPF. `netenforcer-cli-web.service` arranca después de `netenforcer-lab-boot.service`.
- **Por qué:** Mensaje 44 de Giovanni (263 drift falsos al pulsar Actualizar durante el arranque;
  el 05/11 bgpd cayó y el lab quedó «listo» igual). Tras el reinicio del 05/11 la CLI web partió
  antes que los contenedores y solo levantó r1–r4 y fw1.
- **Punto 1 del Mensaje 44 (señal «lab listo» vieja):** ya resuelto por R2 en `boot_guard.py`
  (#209, alternativa C); no se mueve `lab-boot.ready` para no romper esa lógica.
- **Prueba en PRD (solo lectura):** con la SoT real, r1–r4, isp1 e isp2 al 100 %; con umbral 101 %
  la verificación lista los 6 nodos. La SoT de `/opt/netenforcer/lab/sot/frr` es la topología
  anterior al HA (17/10) y no sirve para esta comparación.
- **Archivos:** `05_Laboratorio/Scripts_Setup/lab-boot-redeploy-ec2.sh`,
  `05_Laboratorio/Scripts_Setup/install-cli-web-ec2.sh`, `BITACORA.md`.
### 2026-11-08 — R1: Mensajes 40 a 47 leídos y respuesta a Giovanni (Mensaje 72)
- **Fase:** 7 — Testing y cierre
- **Qué:** Constanza marcó como leídos los Mensajes 40 a 47 (Giovanni y Cristian) y respondió a
  Giovanni con el Mensaje 72: SSH y fwupd cerrados en PRD (#227) y arranque del lab corregido
  (#228), con respaldos y reversión.
  Acuse de recibo a Cristian (Mensaje 55) por la desactivación de operador1/2.
- **Archivos:** `Mensajes_Equipo/{Constanza_R1,Giovanni_R4,Cristian_R2}.md`, `BITACORA.md`.

### 2026-11-08 — R1: reinicio de PRD para probar #228; el redeploy no usa `prd/sot`
- **Fase:** 7 — Testing y cierre
- **Qué:** reinicio de la EC2 a las 02:11 UTC (09/11). El arranque nuevo funcionó: «Configuración
  completa en todos los nodos FRR» antes de READY (02:13:35), CLI web después del lab con 19
  consolas, `labReady: true`. Tras el boot, r1 quedó con drift real: perdió `description Enlace r2`,
  aceptada en `prd/sot` (commit `034cfd0`, 01:31 UTC) porque el redeploy no carga la SoT del NOC.
  Constanza avisó a Cristian (Mensaje 56, con alternativas) e Isidora (Mensaje 62).
- **Arreglo inmediato:** Rollback de r1 desde el NOC.
- **Archivos:** `Mensajes_Equipo/{Cristian_R2,Isidora_R3}.md`, `BITACORA.md`.

### 2026-11-09 — R1: el arranque aplica la SoT del NOC tras el redeploy (alt. B del Mensaje 56)
- **Fase:** 7 — Testing y cierre
- **Qué:** nuevo `netenforcer sot aplicar` (`apply_sot_to_lab` en `remediacion/rollback.py`):
  aplica la SoT a cada equipo del lab (FRR, iptables, L2; Meraki fuera) con las mismas funciones
  del Rollback, e informa `ok`/`sin-sot`/`sin-contenedor`/`error` por equipo sin detenerse.
  `lab-boot-redeploy-ec2.sh` lo llama tras el redeploy y `harden-radius`, después de traer la SoT
  de GitHub (`sync-sot-github-ec2.sh`, como el pipeline) y antes de esperar OSPF.
- **Por qué:** el redeploy arma los equipos desde los archivos del lab, sin los cambios aceptados en
  `prd/sot`; el reinicio del 09/11 borró `description Enlace r2` de r1 (Mensajes 56 y 62). R1 lo
  toma en el arranque, con acuerdo del equipo.
- **Pruebas:** tests nuevos de `apply_sot_to_lab` y del comando; suite completa 84,49 % de
  cobertura. En PRD `rollback.py` y `main.py` son iguales a `main`, el venv es editable, existen
  `sync-sot-github-ec2.sh` y `OSPF_KEY`.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/{remediacion/rollback.py,main.py}`,
  `03_Codigo_Fuente/tests/{remediacion/test_rollback_frr_fw.py,test_main_cli.py}`,
  `05_Laboratorio/Scripts_Setup/lab-boot-redeploy-ec2.sh`, `BITACORA.md`.

### 2026-11-09 — R1: reinicio de prueba de #232; r2 sin zebra y corrección del método de Rollback
- **Fase:** 7 — Testing y cierre
- **Qué pasó:** reinicio de PRD a las 02:53 UTC. El arranque aplicó la SoT a los 13 equipos (`ok`)
  y r1 recuperó `description Enlace r2`, pero OSPF quedó en 8 de 10 y el boot terminó en ERROR:
  zebra de r2 cayó a las 02:55:28 (`read returned EOF`) y watchfrr no lo recuperó; sin zebra,
  ospfd no ve interfaces. Se levantó zebra en r2 a mano (03:03 UTC): r2 con 3 vecinos y 12 Full.
- **Corrección:** `_apply_frr_sot` (Rollback del NOC y `sot aplicar` del arranque) levanta
  mgmtd, zebra y staticd si faltan antes de `vtysh -b`, y falla si zebra no queda corriendo.
- **Pendiente detectado:** si el boot falla, `labReady` igual queda `true` (no hay
  `lab-boot.ready` y `boot_guard` lo toma como listo); avisar a R2.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/remediacion/rollback.py`,
  `03_Codigo_Fuente/tests/remediacion/test_rollback_frr_fw.py`, `BITACORA.md`.

### 2026-11-09 — R1: Mensaje 57 a Cristian: «lab listo» tras un arranque fallido
- **Fase:** 7 — Testing y cierre
- **Qué:** aviso a R2 de que `boot_guard.py` toma la ausencia de `lab-boot.ready` como listo, así
  que con el boot en ERROR el NOC permite Actualizar. Alternativas A (bloquear si el servicio
  falló) y B (`lab-boot.failed` escrito por el script, que haría R1).
- **Archivos:** `Mensajes_Equipo/Cristian_R2.md`, `BITACORA.md`.

### 2026-11-09 — R1: segundo reinicio de prueba: arranque completo; `pgrep -x` no sirve en los contenedores
- **Fase:** 7 — Testing y cierre
- **Qué pasó:** reinicio de PRD a las 03:14 UTC. El arranque terminó bien: SoT aplicada, READY
  03:17:24 con 12 vecinos OSPF, «Configuración completa», `LAB_BOOT_OK`, r1 con su descripción,
  19 consolas y ningún drift. Pero `sot aplicar` informó `error` en los 6 routers: el chequeo de
  zebra de #233 usaba `pgrep -x`, que en estos contenedores no encuentra ningún demonio (tampoco
  ospfd), así que daba zebra por caído, intentaba levantar copias y fallaba al final.
- **Corrección:** `_apply_frr_sot` decide si un demonio vive por su pidfile en `/var/run/frr/`
  (`kill -0`). Probado en PRD en solo lectura: r1, r2 e isp1 con zebra, mgmtd, staticd, ospfd y
  bgpd vivos. También corrige el `pgrep -x ospfd`/`bgpd` previo, que levantaba copias en cada
  Rollback.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/remediacion/rollback.py`,
  `03_Codigo_Fuente/tests/remediacion/test_rollback_frr_fw.py`, `BITACORA.md`.

### 2026-11-09 — R1: túnel Meraki con IP virtual del warm spare y corrección del proxy IKE (datos)
- **Fase:** 7 — Testing y cierre
- **Qué pasó:** en la prueba de disponibilidad (desconectar el MX primario), el túnel cayó: el
  router del ISP reenviaba UDP 500/4500 solo al primario (192.168.1.45) y el respaldo
  (192.168.1.41) quedaba como master sin recibir el IKE. Se activó en Meraki la IP virtual del
  warm spare (`uplinkMode: virtual`, WAN 1 = 192.168.1.5) y en el router la DMZ y los mapeos de
  UDP 500/4500 pasaron a la .5. El túnel subió con el MX identificado como 192.168.1.5.
- **Hallazgo:** el túnel negociaba pero no pasaban datos (`ipsec0` RX = 0 desde el arranque; ping
  del MX desde la VLAN 100 a 172.20.20.21 con 100 % de pérdida). El MX manda IKE y ESP por el
  puerto 500, y `ike_nfq_proxy.py` (21/10) les agregaba a todos el marcador NONESP: el ESP llegaba
  a strongSwan como IKE y se descartaba.
- **Corrección:** el proxy agrega el marcador solo a IKE (versión 0x20 en el byte 17 y largo en
  los bytes 24-27); el ESP pasa sin marcador para que lo descifre el kernel. Prueba local: IKE de
  80 bytes reconocido; 0 de 200.000 paquetes aleatorios de 136 bytes tomados por IKE.
- **Archivos:** `05_Laboratorio/Scripts_Setup/ike_nfq_proxy.py`, `BITACORA.md`.
- **Notas:** la configuración del router del ISP no estaba documentada: DMZ y mapeos UDP 500/4500
  a 192.168.1.5 (antes DMZ .42 y mapeos a .45).

### 2026-11-09 — R4: prueba D3 (failover Meraki) y Mensaje 48 a Constanza (túnel IPsec)
- **Fase:** 7 — Testing y cierre
- **Qué:** prueba D3 (disponibilidad del par MX100 en warm spare, respaldo en caliente) con
  Isidora en el DC (centro de datos): 1) cambio de roles por la API, 2) un enlace menos entre los
  switches, 3) WAN (Wide Area Network) del MX principal fuera y 4) MX principal desenchufado. El
  respaldo de Meraki tomó el tráfico de los usuarios; el túnel IPsec (Internet Protocol Security)
  del lab no se recuperó con el respaldo como principal (lo corrigió Constanza en la #236). Se le
  deja el Mensaje 48: verificar la IP virtual repitiendo la prueba 1, el timer que no reinicia el
  túnel si la IP no cambia y el rechazo `NO_PROPOSAL_CHOSEN` de las 19:22. Mensajes 67 a 72 de R4
  marcados como leídos.
- **Por qué:** cerrar la prueba D3 por Git, con alternativas para quien corresponde el túnel (R1).
- **Archivos:** `Mensajes_Equipo/Constanza_R1.md`, `Mensajes_Equipo/Giovanni_R4.md`,
  `BITACORA.md`.

### 2026-11-09 — R4: resultado de la prueba D3 (failover Meraki) en PRD
- **Fase:** 7 — Testing y cierre (paso QA→PRD, D3)
- **Qué:** se registra el resultado de la prueba D3 (respaldo del par MX100 en warm spare) hecha con
  Isidora en el DC (centro de datos). Corte medido con ping desde un notebook por cable: 1 s en el
  cambio de roles por la API, al sacar un enlace entre los switches y al sacar la WAN (Wide Area
  Network) del MX principal; 3 s con el MX principal desenchufado. Casi imperceptible para los
  usuarios. D3 queda en verde en el checklist; el túnel IPsec (Internet Protocol Security) del lab
  queda en corrección por R1 (#236, Mensaje 48).
- **Por qué:** el checklist exige D3 antes de grabar el video (D6).
- **Archivos:** `07_Pruebas/Resultados/2026-11-09_D3_failover_Meraki_PRD.md`,
  `CHECKLIST_QA_A_PRD.md`, `BITACORA.md`.

### 2026-11-09 — R4: pruebas en PRD desde la consola y mensajes de la auditoría (49, 58 y 63)
- **Fase:** 7 — Testing y cierre
- **Qué:** desde la consola R4 en PRD (producción): pre-auditoría 36/36; 22 escenarios de drift
  (19/19 detectados, 3/3 negativos en sync, 0 falsos positivos, 22/22 restaurados; detección media
  12,3 s); prueba de roles del NOC (Network Operations Center) sin fallas y rollback como operador
  (A4) en FRR y Meraki; auditoría de PRD con 2 altas, 2 medias y 1 baja. Mensajes con las
  correcciones: 49 a Constanza (EC2-01, 1 parche de seguridad nuevo), 58 a Cristian (GH-05, falso
  positivo que volvió al regenerar `.secrets.baseline`; GH-08) y 63 a Isidora (DSH-02-admin: la
  cuenta se mantiene porque actualiza la SoT, Source of Truth; DSH-06; línea «PAR HA» de la
  topología tras la prueba D3).
- **Por qué:** cerrar los hallazgos antes de grabar el video, cada uno con su responsable.
- **Archivos:** `Mensajes_Equipo/Constanza_R1.md`, `Mensajes_Equipo/Cristian_R2.md`,
  `Mensajes_Equipo/Isidora_R3.md`, `BITACORA.md`.

### 2026-11-09 — R4: consola y auditoría corregidas tras las pruebas del 09/11 en PRD
- **Fase:** 7 — Testing y cierre
- **Qué:** (1) Drift: tras detectar cada escenario, la consola espera su evento en el historial del
  NOC (Network Operations Center) antes de revertir (hasta 45 s) y lo anota en la columna «Evento en
  el NOC». (2) Prueba de roles: el certificado autofirmado (DSH-06) ya no deja la prueba en
  «falla»; queda «verificada · certificado sin CA» (Certificate Authority). (3) Mensajes de la
  auditoría: sin «primero QA» y con el número más alto del buzón + 1. (4) D3: el túnel IPsec
  (Internet Protocol Security) cuenta como arriba solo con una sesión posterior al cambio de MX,
  instalada y con datos. Se ajustan 2 pruebas de riesgos aceptados al cambio del 06/11 (`7fab9bd`).
- **Por qué:** el 09/11, 5 de 19 drift no quedaron en el historial porque la consola revertía en
  ~12 s y el NOC registra en su barrido de 20 s (diseño de la prueba, no error del NOC); la consola
  dio el túnel por arriba con la sesión vieja; y la auditoría propuso el Mensaje 57 a Cristian
  cuando correspondía el 58 (falta el 37 en su buzón).
- **Archivos:** `07_Pruebas/Consola_R4/consola_r4/{drift,failover}.py`, `web/acciones.py` y sus
  pruebas; `07_Pruebas/Auditoria_Seguridad/ne_auditoria/informe.py`, `tests/test_riesgos.py`;
  `BITACORA.md`.

### 2026-11-10 — R4: Mensaje 64 a Isidora («PAR HA» y la línea del ISP en la topología del NOC)
- **Fase:** 7 — Testing y cierre (paso QA→PRD, D3)
- **Qué:** en la repetición de la prueba D3 (Isidora y Constanza en el DC, centro de datos), con el
  MX principal desenchufado, el túnel IPsec (Internet Protocol Security) del lab siguió arriba con la
  IP virtual del warm spare. En el NOC (Network Operations Center) se vieron dos puntos: «PAR HA»
  siguió en rojo después de reponer el MX (la topología LLDP, Link Layer Discovery Protocol, de
  Meraki no volvió a informar el enlace entre los MX hasta al menos 28 minutos después), y la línea
  Router ISP (Internet Service Provider) → MX no usa el estado de la WAN (Wide Area Network), así
  que no distingue un MX apagado de un MX sin internet (hallazgo H8). Se propone dibujar las dos
  líneas con los mismos datos que usa la web de Meraki (`appliance/warmSpare` y
  `appliance/uplink/statuses`).
- **Por qué:** que el NOC se normalice junto con Meraki antes de grabar el video (D6).
- **Archivos:** `Mensajes_Equipo/Isidora_R3.md`, `BITACORA.md`.

### 2026-11-10 — R1: «Par HA» del NOC con los datos de la web de Meraki (warm spare y roles)
- **Fase:** 7 — Testing y cierre
- **Qué:** el extractor guarda `appliance/warmSpare` y `appliance/uplink/statuses` en `latest.json`
  (fuera del diff de config); el NOC dibuja «Par HA» desde el warm spare, verde con los dos MX
  online y roles `primary` + `spare`, rojo en otro caso; el enlace LLDP MX ↔ MX sin puertos ya no se
  dibuja ni se recuerda (PR #241, alternativa A del Mensaje 64 de Giovanni a Isidora). Respuesta a
  Giovanni (Mensaje 73: túnel D3 verificado, caídas por la configuración anterior del router, timer
  con la alternativa A) y aviso a Isidora (Mensaje 65). Mensaje 48 de Constanza marcado leído.
- **Por qué:** la API de Meraki informa a ratos el enlace lógico entre los MX; el NOC lo recordaba y
  lo dibujaba caído aunque el par estuviera normal (hallazgo H6 de la prueba D3).
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/extractor/meraki.py`,
  `src/netenforcer/dashboard/topology_service.py`, `tests/dashboard/test_topology.py`,
  `tests/test_meraki.py`; `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`;
  `Mensajes_Equipo/{Constanza_R1,Giovanni_R4,Isidora_R3}.md`; `BITACORA.md`.

### 2026-11-10 — R1: EC2-01, parche de seguridad aplicado por actualizaciones automáticas
- **Fase:** 7 — Testing y cierre
- **Qué:** respuesta al Mensaje 49 de Giovanni (Mensaje 74): `unattended-upgrades` instaló
  `python3-pyasn1` (`0.4.8-4ubuntu0.4`) en la EC2 de PRD el 10/11 a las 21:47 UTC, sin reinicio;
  `apt list --upgradable` ya no muestra paquetes `-security`. Mensaje 49 de Constanza marcado leído.
- **Por qué:** la auditoría de PRD del 09/11 marcó EC2-01 (Alta) por ese parche nuevo.
- **Archivos:** `Mensajes_Equipo/{Constanza_R1,Giovanni_R4}.md`; `BITACORA.md`.

### 2026-11-10 — R4: D3 cerrada como un solo evento, Informe Final v6 y mensajes 50, 59 y 66 al equipo
- **Fase:** 7 — Testing y cierre (D3 e Informe Final)
- **Qué:** (1) La prueba D3 (conmutación por falla del par MX100) queda como un solo evento: pruebas
  del 09/11 y verificación del 10/11, en que el túnel IPsec (Internet Protocol Security) del lab
  siguió arriba con el MX principal desconectado (H1 corregido; H6 corregido por R1 en la PR #241;
  sigue H8 en el NOC, Network Operations Center). (2) Informe Final v6: Tabla 13 al 10/11 con seis
  filas de PRD (producción), Tabla 16, Conclusión, Figura 5 de PRD, revisión 5 del Registro de
  Control de Cambios, portada de noviembre y solo Tablas y Figuras (se elimina la Lista de
  Diagramas, según APA 7.ª edición); la v5 sale del repositorio. (3) Mensajes 50 (Constanza),
  59 (Cristian) y 66 (Isidora): cómo trabajar el Word (aviso en WhatsApp, una persona a la vez,
  versión nueva al guardar) y pendientes de cada uno hasta el sábado 14/11 a las 23:59. Mensajes 73
  y 74 de Constanza marcados como leídos.
- **Por qué:** cerrar la evidencia de la D3 e integrar el Informe antes de la entrega del 18/11.
- **Archivos:** `07_Pruebas/Resultados/2026-11-09_D3_failover_Meraki_PRD.md`,
  `CHECKLIST_QA_A_PRD.md`, `01_Documentacion/Informe_Final/` (v6), `Mensajes_Equipo/` (4 buzones),
  `BITACORA.md`.

### 2026-11-10 — R4: Informe Final v6 limpia para el trabajo del equipo
- **Fase:** 7 — Testing y cierre (Informe Final)
- **Qué:** la v6 queda sin cambios marcados (todos aceptados), con los índices actualizados, los
  comentarios resueltos borrados y solo los 14 pendientes de cada integrante. La Tabla 13 fusiona
  en una fila por prueba los resultados de PRD (producción) del 05/11 y del 09/11 (catálogo de
  drift, roles del NOC, pre-auditoría y auditoría): pasa de 27 a 23 filas. El control de cambios
  queda activado para lo que agregue el equipo. 49 páginas.
- **Por qué:** que el equipo parta de una versión limpia, según los mensajes 50, 59 y 66 (una persona
  a la vez, aviso en WhatsApp y versión nueva al guardar; plazo sábado 14/11 a las 23:59).
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v6_borrador.docx`,
  `BITACORA.md`.

### 2026-11-10 — R3: Informe Final v7 con las capturas del NOC en PRD
- **Fase:** 7 — Testing y cierre (Informe Final)
- **Qué:** Isidora toma el Informe (aviso en WhatsApp) y sube la v7, que parte de la v6 limpia, con
  control de cambios a su nombre («Isidora (R3)»). Inserta las capturas del NOC (Network Operations
  Center) tomadas en PRD (producción) el 08/11 en las Figuras 7 (inicio con indicadores, p. 43), 8
  (topología con r1 en drift, p. 44), 9 (visor de diferencias con la atribución, p. 45), 10 (sitio
  Meraki, p. 46), 12 («Actualizar SoT» con MFA y resultado Drift → Conforme, p. 49) y 13 (Bitácora
  de r1, p. 50), y elimina sus marcadores `[CAPTURA: …]`. En «Atribución de cambios y
  visualización» (pp. 35-36) reemplaza el marcador por una remisión a las Figuras 7 y 9. Los
  comentarios de Gio quedan anclados a cada captura para que los resuelva al revisar. La v6 sale
  del repositorio y queda en el historial.
- **Por qué:** pendientes de Isidora en el Informe según el Mensaje 66 (plazo sábado 14/11).
- **Pendiente:** Figura 8 provisoria, se vuelve a tomar con la PR #241 desplegada en PRD («PAR HA»
  en verde); Figura 12 sin número de ticket visible; Figura 13 sin el expediente de una reversión
  (depende de la Figura 11 de Cristian); horas de Rol 3 en la Tabla 15; actualizar índices (Ctrl+E,
  F9) en la próxima versión.
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v7_borrador.docx`,
  `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v6_borrador.docx`
  (retirada), `BITACORA.md`.

### 2026-11-11 ~14:20 — R2: pauta sesión (msgs 55–59 + labReady + Informe)

- **Fase:** 7 — Testing y cierre
- **Qué:** Actualizada `TAREAS_R2_Cristian.md` para el 11/11: Bloque A fix
  `labReady` si boot falló (Msg 57 alt. A); Bloque B baseline GH-05/08 (Msg 58);
  Bloque C respuestas buzón; Bloque D Informe (Fig. 11, SoT, atribución) plazo
  14/11. Lab `stopped`; repo en `466a407` (Informe v7 ya en `main`).
- **Por qué:** ordenar la tarde con los 5 mensajes `nuevo` y el plazo del Word.
- **Archivos:** `09_Planificacion/TAREAS_R2_Cristian.md`, `BITACORA.md`.
- **Notas:** sin secretos. No se tocó el Word en esta entrada.

### 2026-11-11 — R1: Mensaje 60 a Cristian (estado de los Mensajes 55 a 57)
- **Fase:** 7 — Testing y cierre
- **Qué:** se aclara a Cristian que el 55 es un acuse y el 56 quedó resuelto por R1 en PRD (#232,
  #233 y #235, verificados en los reinicios del 09 y 10/11); solo queda el 57 (`boot_guard`, código de
  R2), con la oferta de hacer el lado del script si elige la alternativa B.
- **Por qué:** el resumen del buzón de Cristian mostraba los tres mensajes como pendientes.
- **Archivos:** `Mensajes_Equipo/Cristian_R2.md`, `BITACORA.md`.

### 2026-11-11 ~14:41 — R2: Msg 57 alt. A — labReady falso si boot falló

- **Fase:** 5/7 — Dashboard / pipeline
- **Qué:** `boot_guard`: sin `lab-boot.ready`, bloquea si el unit
  `netenforcer-lab-boot` está `failed`, si el uptime &lt; 30 min (arrancando) o
  si el uptime es mayor sin `.ready` (fallo). Misma señal en `GET /api/lab` y
  `POST /api/pipeline`. Tests + `API.md`. Msgs 55/56/57/60 leídos; Msg **51**
  a Constanza.
- **Por qué:** tras boot en ERROR el NOC dejaba Actualizar habilitado (Msg 57).
- **Archivos:** `pipeline/boot_guard.py`, tests, `API.md`, `Constanza_R1.md`,
  `Cristian_R2.md`, `TAREAS_R2_Cristian.md`, `BITACORA.md`.
- **Notas:** sin secretos. Deploy a PRD tras merge.

### 2026-11-11 ~14:55 — R2: merge #249 + sync PRD labReady-fail

- **Fase:** 5/7 — Dashboard / pipeline
- **Qué:** PR **#249** CI verde y merge a `main` (`eaef8c7`). Sync SSM de
  `boot_guard.py` + `API.md` a `netenforcer-lab`; API reiniciada; import OK;
  `lab_boot_block_reason()=None` (lab con `.ready`); `GET /api/lab` → 401 sin
  sesión (AUTH).
- **Por qué:** cerrar Msg 57 en PRD para que el NOC bloquee Actualizar si el boot falla.
- **Archivos:** PRD `/opt/.../pipeline/boot_guard.py`, `API.md`, `DEPLOYED_COMMIT.txt`.
- **Notas:** sin secretos.

### 2026-11-11 ~15:00 — R2: Msg 58 alt. A — baseline GH-05 / GH-08

- **Fase:** 7 — Seguridad / auditoría
- **Qué:** Actualizado `.secrets.baseline` sin regenerar desde cero: FP bitácora
  (GH-05) + hex de prueba en `test_git_push` / `test_audit_log` (GH-08). Msg 58
  leído; Msg **75** a Giovanni. Scan local 0 fuera del baseline.
- **Por qué:** la regeneración del 06/11 perdió el FP de GH-05; volvieron hallazgos.
- **Archivos:** `.secrets.baseline`, `Giovanni_R4.md`, `Cristian_R2.md`,
  `TAREAS_R2_Cristian.md`, `BITACORA.md`.
- **Notas:** sin secretos reales.

### 2026-11-11 ~15:25 — R2: respaldo + verificación PRD post #249/#250

- **Fase:** 5/7 — cierre operativo antes del Informe
- **Qué:** Confirmado `main` local = `origin/main` (`9a45cfc`, PRs **#249**
  labReady-fail, **#250** baseline, **#251** TAREAS). Working tree limpio.
  En PRD (`netenforcer-lab`): `boot_guard` con `BOOT_FAIL_MSG` /
  `_systemd_lab_boot_failed`, `DEPLOYED=eaef8c7`, `lab-boot.ready` presente,
  `is_lab_ready=True`, `GET /api/lab` con token de servicio → `labReady: true`,
  20 devices, pipeline CLI `rc=0` (todos los hosts 0 cambios; Meraki VPN peers
  HTTP 404 ya conocido).
- **Por qué:** respaldar A1/B y probar funcionamiento antes del Informe (Msg 59).
- **Archivos:** bitácora; PRD `/opt/.../pipeline/boot_guard.py` (sin cambios
  nuevos en esta verificación).
- **Notas:** `.secrets.baseline` es solo repo (no requiere sync a EC2). Sin
  secretos en buzón/bitácora.

### 2026-11-10 — R1: Informe Final v8 (Tabla 9 de PRD con alta disponibilidad)
- **Fase:** 7 — Testing y cierre
- **Qué:** v7 → v8 con control de cambios de «Constanza (R1)»: Tabla 9 reemplazada por el
  direccionamiento de PRD con la topología HA, con `db-sot` (fw1 `eth5` 10.2.50.1 ↔ 10.2.50.10) y el
  AS de isp2 corregido (65200, también en la Tabla 8); Tabla 8 rotulada «QA, en uso hasta el 2 de
  noviembre de 2026»; competencias con la topología actual; par de MX con IP virtual; párrafo del
  arranque del lab; Perimetral 1 y 2 y los dos MR42 en la topología; VLAN del sitio; Anexo G con los datasheets
  (MX, MS120, MR42 y M7i-flex de AWS) en `Informe_Final/Anexo_G_Datasheets/`. Respuesta al comentario de la Tabla 9. La v7 sale con `git rm`.
  Mensaje 76 a Giovanni; Mensaje 50 de Constanza marcado leído.
- **Por qué:** pendientes del Mensaje 50 (plazo 14/11); datos verificados contra la configuración
  del lab, los contenedores de PRD y la API de Meraki.
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v8_borrador.docx`
  (y retiro de la v7), `Informe_Final/Anexo_G_Datasheets/*.pdf`; `Mensajes_Equipo/{Constanza_R1,Giovanni_R4}.md`; `BITACORA.md`.

### 2026-11-11 ~18:05 — R2: Informe Final v9 (Msg 59 SoT / atribución / Fig.11)

- **Fase:** 7 — Informe Final
- **Qué:** WhatsApp «tomo el Informe» confirmado. Partí de **v8** → **v9** con
  control de cambios. Actualicé Única Fuente de Verdad (`prd/sot` + promote a
  `main`) y atribución (limitación fwb/MX vigente al 11/11). Figura 11: texto
  de los tres pasos; en PRD drift en `r2` + pipeline `DRIFT (1)` para captura
  NOC (MFA). Msg 59 leído; Msg **77** a Giovanni.
- **Por qué:** cerrar comentarios R2 del Msg 59 antes del 14/11 23:59.
- **Archivos:** `Informe_..._v9_borrador.docx` (add), `Informe_..._v8_...` (rm),
  `Giovanni_R4.md`, `Cristian_R2.md`, `TAREAS_R2_Cristian.md`, `BITACORA.md`,
  `capturas_r2/README.md`.
- **Notas:** sin secretos. PNG Fig.11 pendiente de login MFA del operador.

### 2026-11-11 ~18:50 — R2: Fig.11 capturada + Informe v10

- **Fase:** 7 — Informe Final
- **Qué:** Tras login MFA en el NOC PRD: captura drift/modal/sync de `r2`
  (`description captura-informe-fig11-r2`); Rollback UI (AC-1111-007, cristian)
  + reapply SoT residual hasta `r2: OK (0)`; Sync 26/26. Collage
  `01_rollback_prd.png` + paneles y `02_expediente_prd.png`. Informe **v10**
  (desde v9) con control de cambios e imagen embebida; Msg **78** a Giovanni.
- **Por qué:** cerrar PNG Fig.11 del Msg 59 antes del 14/11.
- **Archivos:** `Informe_..._v10_borrador.docx`, `capturas_r2/01_*`,
  `02_expediente_prd.png`, `capturas_r2/README.md`, `Giovanni_R4.md`,
  `TAREAS_R2_Cristian.md`, `BITACORA.md` (v9 sale al publicar la PR).
- **Notas:** sin secretos / sin IP elástica en el collage. Lab quedó sync.
  Recordar WhatsApp «libero el Informe» y apagar EC2 al cerrar.

### 2026-11-11 ~19:00 — R4: Mensaje 61 a Cristian y regla de acceso a los equipos para Cursor

- **Fase:** 7 — Testing + cierre
- **Qué:** Mensaje 61 a Cristian: GH-05 y GH-08 quedan en «cumple» en las dos auditorías de
  PRD (producción) del 11/11 (16:11 y 18:00), y el drift de r2 de la Figura 11 (DR-1111-043)
  salió «No identificado» en el NOC (Network Operations Center) porque entró con
  `docker exec … vtysh` por SSM (Systems Manager), sin login RADIUS (Remote Authentication
  Dial-In User Service). Regla nueva `.cursor/rules/acceso-equipos-lab.mdc`: todo cambio en los
  equipos del lab va por `ne-acceso` con el usuario personal y la clave leída en la EC2 desde
  `/netenforcer/radius/<usuario>`; `docker exec` solo para administrar la plataforma. El
  mensaje responde también el Msg 78 (Figura 11 en la v10: puede liberar el Informe). Msgs 75
  y 78 marcados `leído`.
- **Por qué:** ningún cambio en los equipos sin pasar por RADIUS: un ingreso con `docker exec`
  es lo que NetEnforcer debe detectar como no autorizado, y el NOC lo muestra «No identificado»
  (control AAA-03 = Authentication, Authorization and Accounting).
- **Archivos:** `.cursor/rules/acceso-equipos-lab.mdc` (nuevo), `Cristian_R2.md`,
  `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** sin secretos ni IP. El informe de la auditoría va por WhatsApp.

### 2026-11-11 ~19:10 — R2: AAA-03 — ne-acceso + drift atribuido (DR-1111-044)

- **Fase:** 7 — Auditoría / Informe
- **Qué:** Apliqué la regla de Gio (`acceso-equipos-lab.mdc`): parámetro SSM
  SecureString `/netenforcer/radius/cristian` (clave solo ahí; se cambiará
  después); FreeRADIUS `cristian` con hash en EC2; reinyección en `r2` con
  `ne-acceso` (`NE_CANAL=cursor`). Syslog `config change by=cristian`; evento
  **DR-1111-044** con usuario **cristian**. Capturas
  `03_drift_atribuido_cristian_*.png`. Msg **79** a Giovanni.
- **Por qué:** repetir evidencia Fig.11 / auditoría con atribución correcta.
- **Archivos:** `capturas_r2/03_*`, `README.md`, `Giovanni_R4.md`, `BITACORA.md`,
  `TAREAS_R2_Cristian.md`.
- **Notas:** sin clave en Git/buzón. IP origen puede seguir «Sin dato» hasta
  CloudTrail. Drift r2 abierto para verificación del auditor. Apagar EC2 al cerrar.

### 2026-11-11 ~19:35 — R2: Informe v11 con Fig.11 atribuible (pantallazos nuevos)

- **Fase:** 7 — Informe Final
- **Qué:** Cristian reemplazó pantallazos en `capturas_r2/` (home/diff/modal/
  sync/expediente) con atribución **cristian** / DR-1111-044. Regeneré collage
  `01_rollback_prd.png` e Informe **v11** (desde v10, control de cambios) con
  Fig.11 + bitácora embebidas. Msg **80** a Giovanni.
- **Por qué:** cerrar AAA-03 también en la figura del Informe (no solo en el lab).
- **Archivos:** `Informe_..._v11_borrador.docx`, `capturas_r2/01_*`, `02_*`,
  `README.md`, `Giovanni_R4.md`, `BITACORA.md` (v10 sale en la PR).
- **Notas:** sin secretos. Liberar Informe por WhatsApp cuando Gio confirme.

### 2026-11-11 — R1: EC2-01, parche de seguridad de Perl aplicado en PRD
- **Fase:** 7 — Testing y cierre
- **Qué:** `unattended-upgrade` en PRD (22:44 UTC, con aviso en el WhatsApp): `perl`, `perl-base`,
  `libperl5.38t64` y `perl-modules-5.38` a `5.38.2-3.2ubuntu0.7`; 0 parches de seguridad pendientes,
  sin reinicio, API y túnel arriba. Mensaje 81 a Giovanni; Mensaje 51 de Cristian marcado leído.
- **Por qué:** la auditoría de PRD del 11/11 marcó EC2-01 por ese parche; la corrida automática de
  las 19:37 UTC no terminó y la siguiente era el 12/11 a las 06:40 UTC.
- **Archivos:** `Mensajes_Equipo/{Constanza_R1,Giovanni_R4}.md`; `BITACORA.md`. En PRD: respaldo en
  `/opt/netenforcer/backups/parche-perl-20261111T224416Z/`.

### 2026-11-11 ~20:10 — R4: Mensajes 52 y 62 (drift sin usuario) y «Admin PRD» como cuenta de custodia

- **Fase:** 7 — Testing + cierre
- **Qué:** Revisión del historial del NOC (Network Operations Center) del 09 al 11/11: 13 drift
  sin usuario con tres causas. Mensaje 52 a Constanza: responde el Mensaje 76 (se publican las VLAN
  y no hace falta la fila de revisiones en la portada); `ne-acceso` no registra un cambio cuando la
  misma línea existe en otra interfaz (r3, `ip ospf passive`), y READY no verifica los switches L2
  (10 drift de acc3 tras el arranque del 09/11). Mensaje 62 a Cristian: la atribución de fwb y del
  MX funciona en PRD (prueba del 11/11, PR #197), así que el Informe no debe declararla como
  limitación. `riesgos_aceptados.yaml`: DSH-02-admin («Admin PRD») como cuenta de custodia de
  Isidora (R3) hasta el 02/12. Mensajes 76 y 77 marcados `leído`.
- **Por qué:** ningún drift debe quedar sin usuario en el NOC; «Admin PRD» se mantiene porque será
  la única cuenta que actualice la SoT (Source of Truth) cuando las personales pasen a Operador.
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/riesgos_aceptados.yaml`,
  `Mensajes_Equipo/{Constanza_R1,Cristian_R2,Giovanni_R4}.md`, `BITACORA.md`.
- **Notas:** sin secretos ni IP. Los SSID de los AP siguen fuera del alcance del drift (acuerdo:
  AP solo en línea o fuera de línea); se declara en el Informe como límite del alcance.

### 2026-11-11 ~21:00 — R4: enlace fw1–radius caído (EC2-15), Mensajes 63 y 67 y regla de Cursor

- **Fase:** 7 — Testing + cierre
- **Qué:** La auditoría de PRD (producción) de las 20:21 deja EC2-01, AAA-03 y GH-05 en «cumple» y
  DSH-02-admin como riesgo aceptado; marca EC2-15 (Media) en fw1 y radius: el contenedor radius se
  reinició a las 19:08 y containerlab borró el enlace `fw1:eth3 ↔ radius:eth1` (10.2.30.0/24). El
  NOC (Network Operations Center) lo dibuja activo porque `topology_service.py` trata una interfaz
  ausente como dato desconocido. Mensaje 63 a Cristian: reponer el enlace con
  `harden-radius-ec2.sh`, reiniciar radius solo con ese script y corregir la línea 590. Mensaje 67
  a Isidora: hallazgo de la familia de H8, revisar la topología antes de grabar. Regla de Cursor:
  no reiniciar contenedores del lab por separado. Mensajes 79, 80 y 81 marcados `leído`.
- **Por qué:** el camino de diseño hacia RADIUS quedó cortado sin que el NOC lo mostrara.
- **Archivos:** `.cursor/rules/acceso-equipos-lab.mdc`,
  `Mensajes_Equipo/{Cristian_R2,Isidora_R3,Giovanni_R4}.md`, `BITACORA.md`.
- **Notas:** sin secretos ni IP públicas. Informe de la auditoría por WhatsApp.

### 2026-11-11 ~22:30 — R1: `ne-acceso` compara cada línea con su bloque y READY verifica los switches L2 (Mensaje 82)

- **Fase:** 7 — Testing + cierre
- **Qué:** Respuesta al Mensaje 52 de R4 (alternativa A en los dos puntos).
  `ne-auth-vtysh.sh`: cada línea con sangría se compara junto con su bloque, así que quitar una
  línea repetida en varias interfaces (DR-1111-005, `ip ospf passive` en r3 eth5) ya se registra;
  el syslog agrega `bloque=` y mantiene `line=`. `lab-boot-redeploy-ec2.sh`: antes de READY,
  acc1–acc3 y sw-transito-aaa deben tener el 100 % de su SoT L2, y fwa, fwb y fw1 al menos el 95 %
  de sus reglas iptables (antes READY no revisaba los firewalls); si no, no hay READY ni pipeline.
  Test nuevo en `test_correlate.py`. Mensaje 52 marcado `leído`.
- **Por qué:** ningún drift debe quedar «sin usuario» en el NOC (r3 el 11/11 y acc3 el 09/11).
- **Archivos:** `05_Laboratorio/dev/aaa/auth/ne-auth-vtysh.sh`,
  `05_Laboratorio/Scripts_Setup/lab-boot-redeploy-ec2.sh`,
  `03_Codigo_Fuente/tests/atribucion/test_correlate.py`,
  `Mensajes_Equipo/{Constanza_R1,Giovanni_R4}.md`, `BITACORA.md`.
- **Notas:** sin secretos ni IP. Revisado en PRD en modo solo lectura (routers, firewalls y switches al 100 %). El
  despliegue en PRD va después de fusionar, con aviso por WhatsApp. La alternativa B
  (`rollback.py`) queda con Cristian (R2).

### 2026-11-11 ~21:40 — R1: PR #262 desplegada en PRD y probada en r3 (Mensaje 83)

- **Fase:** 7 — Testing + cierre
- **Qué:** `ne-auth-vtysh.sh` y `lab-boot-redeploy-ec2.sh` de la PR #262 desplegados en PRD (12/11
  00:20 UTC) con respaldo y nota de reversa. Prueba en r3: quitar `ip ospf passive` de `eth5` por
  `ne-acceso` queda en el syslog con `bloque="interface eth5"` y en el NOC con usuario `constanza`
  y confianza alta; luego Rollback desde el NOC y r3 en sync. Reinicio del lab (00:40–00:43 UTC, con aviso): READY
  con firewalls y switches L2 verificados y primer pipeline con 0 drift en los 14 equipos. Mensaje
  83 a Giovanni.
- **Por qué:** cerrar el Mensaje 52 (ningún drift «sin usuario»).
- **Archivos:** `Mensajes_Equipo/Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** sin secretos ni IP. Solo se reinició el lab con su servicio de arranque. Pendiente: re-corrida del catálogo de drift (R4).

### 2026-11-11 ~21:55 — R2: EC2-15 enlace fw1–radius + topología iface ausente

- **Fase:** 7 — Lab PRD / dashboard
- **Qué:** Msg 63: restauré `fw1:eth3 ↔ radius:eth1` con
  `/opt/netenforcer/harden-radius-ec2.sh` (ping 10.2.30.10 2/2). Fix
  `topology_service.py`: `states.get(iface, False)` + `nsenter` si el contenedor
  no trae `ip` (radius); tests nuevos. Msg 63 leído; Msg **84** a Gio.
- **Por qué:** hallazgo EC2-15 tras `docker restart` al actualizar usuario RADIUS.
- **Archivos:** `topology_service.py`, `tests/dashboard/test_topology.py`,
  `Cristian_R2.md`, `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** sin secretos. Desplegar API en PRD tras merge.

### 2026-11-11 ~22:30 — R1: diagramas de PRD corregidos (par de MX con IP virtual, sin recuadro de QA)

- **Fase:** 7 — Testing + cierre
- **Qué:** Los dos diagramas de PRD del 03/11 se corrigen sobre la misma imagen y pasan a llevar
  fecha 12-11. Topología: MX100 Respaldo con WAN .41 (decía .43); IP virtual .5 del par en la
  barra del par HA, en el reenvío del router del ISP y en la etiqueta del túnel IPsec; recuadro
  «Estado» con el NOC del 12-11 00:56 UTC (enlaces 38/38 por el enlace del par HA); se quita el
  recuadro de la EC2 de QA. Direccionamiento: WAN del sitio con MX1 .45, MX2 .41 y VIP .5, y la
  fuente de ese dato. El Manual de Operación apunta a los archivos nuevos.
- **Por qué:** los diagramas irán como Figuras en el Informe y deben coincidir con PRD (warm spare
  en modo virtual desde el 09/11).
- **Archivos:** `02_Arquitectura_Diseno/Diagramas_Red/{Topologia,Direccionamiento_IP_Capa3}_NetEnforcer_PRD_2026-11-12.jpg`
  (reemplazan a los del 03-11), `01_Documentacion/Manuales/Manual_Operacion_Laboratorio.md`,
  `BITACORA.md`.
- **Notas:** IP privadas del sitio y rangos de documentación; sin IP públicas ni secretos.

### 2026-11-11 ~23:00 — R1: Informe v12, diagramas de PRD como Figuras 5 y 6

- **Fase:** 7 — Testing + cierre
- **Qué:** v11 → v12 con cambios marcados («Constanza (R1)»). Figura 5: el diagrama de topología
  de PRD de la v8 (03-11) se reemplaza por el corregido del 12-11 (WAN .41 del MX de respaldo, IP
  virtual .5 del par, sin la EC2 de QA). Figura 6 nueva después de la Tabla 9: direccionamiento IP
  de capa 3 de PRD, con un párrafo que la presenta. Las Figuras 6 a 13 pasan a 7 a 14 (títulos,
  lista de figuras y referencias del texto, incluidas las de Cristian, que quedan dentro de su
  inserción).
- **Por qué:** Mensaje 50 de Giovanni: los diagramas van al Informe solo como Figuras (plazo
  14/11).
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v12_borrador.docx`
  (reemplaza a la v11), `BITACORA.md`.
- **Notas:** validado contra la v11 (todos los cambios marcados) y revisado en PDF (62 páginas).
  Informe tomado por WhatsApp; se libera al fusionar.

### 2026-11-11 ~23:20 — R4: Mensajes 82 a 84 leídos (correcciones de Constanza y Cristian verificadas)

- **Fase:** 7 — Testing + cierre
- **Qué:** los Mensajes 82 y 83 (Constanza, R1) y 84 (Cristian, R2) pasan a `leído` en el buzón de R4.
  R4 verificó en el historial de comandos de Systems Manager (SSM) del lab de producción (PRD) que el
  enlace fw1–radius quedó repuesto, que la topología del NOC (Network Operations Center) instalada
  marca caída una interfaz ausente y que el arranque llegó a READY revisando routers, firewalls y
  switches de capa 2 (L2).
- **Por qué:** respuestas a los Mensajes 52 y 63; no requieren respuesta. La confirmación final es la
  re-corrida del catálogo de drift en PRD desde la consola R4 (12/11).
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** sin secretos ni IP públicas.

### 2026-11-12 ~10:40 — R4: Informe v12 con campos actualizados (índices y numeración de figuras)

- **Fase:** 7 — Testing + cierre
- **Qué:** en la v12 se actualizan los campos de Word (cambios marcados como «Giovanni Borzone»):
  índice general, lista de tablas y lista de figuras con la paginación vigente, y títulos de las
  Figuras 7 a 14 con su número nuevo tras la inserción de la Figura 6. Sin cambios de texto ni de
  imágenes.
- **Por qué:** dejar al equipo la v12 con referencias y páginas correctas antes de las entregas del
  14/11.
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v12_borrador.docx`,
  `BITACORA.md`.
- **Notas:** validado contra la v12 de `main` (mismas 19 imágenes y 15 comentarios). Sin secretos ni IP públicas.

### 2026-11-12 ~12:00 — R3: respuestas a los Mensajes 62 a 67 (cuenta `admin`, H8 y horas)

- **Fase:** 7 — Testing + cierre
- **Qué:** en el buzón de R3, los Mensajes 61 a 67 pasan a `leído`. Mensaje 85 a Giovanni (R4):
  alternativa A para DSH-02-admin, con Isidora como custodia; DSH-06 con DuckDNS + Let's Encrypt
  (en curso); «PAR HA» resuelto con la PR #241;
  H8 con la alternativa A, a implementar por PR después de la auditoría de R4 en PRD; enlace
  fw1–radius resuelto con la PR #265; horas para la Tabla 15 (45 h en 5 semanas, provisorio). Mensaje 53 a
  Constanza (R1): Rollback de r1 aplicado desde el NOC.
- **Por qué:** responder las propuestas de los Mensajes 63, 64, 66 y 67 y cerrar el aviso del
  Mensaje 62 antes de las entregas del 14/11.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`,
  `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`, `09_Planificacion/Mensajes_Equipo/Constanza_R1.md`,
  `BITACORA.md`.
- **Notas:** H8 queda pendiente hasta que R4 avise el término de la auditoría en PRD. Sin secretos ni
  IP públicas.

### 2026-11-12 ~12:40 — R4: catálogo de drift en PRD (19/19, 0 sin usuario) y Mensaje 54 a Constanza

- **Fase:** 7 — Testing + cierre
- **Qué:** registro del catálogo completo de drift en PRD (producción) corrido desde la consola R4
  (11:44–12:01): 19/19 detectados con la línea exacta, 0/3 falsos positivos, 22/22 restaurados,
  detección promedio 12,4 s y 40 eventos del NOC (Network Operations Center), todos con usuario.
  Incluye las pruebas del mismo día: lote del video 11/11, ciclo desde el NOC, roles del NOC 40/40,
  línea base 36/36 y auditoría PRD de las 12:07 (0 altas, 1 media: DSH-06). Mensaje 54 a Constanza
  (R1): confirma sus correcciones del 11/11 y pide que `ne-acceso` registre la IP de origen de los
  cambios hechos por AWS Systems Manager Run Command (hoy «Sin dato» en el NOC). Se corrige la hora
  de la entrada anterior (~10:40, no ~13:40).
- **Por qué:** evidencia para el Anexo D del Informe Final; atribución completa (usuario e IP) antes
  de grabar el video (13–15/11).
- **Archivos:** `07_Pruebas/Resultados/2026-11-12_drift_PRD_catalogo_completo.md`,
  `09_Planificacion/Mensajes_Equipo/Constanza_R1.md`, `BITACORA.md`.
- **Notas:** verificado en PRD con lecturas de SSM y CloudTrail (proceso `ssm-document-worker` y
  evento `SendCommand` con `commandId`). Sin IP públicas ni secretos.

### 2026-11-12 ~13:00 — R3: DSH-06, certificado de Let's Encrypt en el NOC de PRD

- **Fase:** 7 — Testing + cierre
- **Qué:** el NOC de PRD queda en `netenforcer.duckdns.org` con un certificado de Let's Encrypt
  (vence el 10/02/2027), emitido con `certbot` por validación HTTP-01 y renovación automática
  (`certbot.timer` + hook que recarga nginx; `certbot renew --dry-run` OK). `NOC_DOMINIO` en el
  `.env`, y `https-noc.sh` toma el certificado solo. El firewall de host (`netenforcer-host-fw.sh`,
  EC2-09) agrega la regla tcp/80, que faltaba para la validación; la política de INPUT sigue en DROP.
  Mensaje 86 a Giovanni (R4) con el nombre para su consola y la nueva medición de DSH-06 y EC2-09.
- **Por qué:** punto 2 del Mensaje 63 (DSH-06, Media): el NOC presentaba un certificado autofirmado.
- **Archivos:** `05_Laboratorio/Scripts_Setup/netenforcer-host-fw.sh`,
  `07_Pruebas/Linea_Base_Seguridad/ec2/README.md`, `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`,
  `BITACORA.md`.
- **Notas:** respaldo previo en PRD: `/opt/netenforcer/backups/dsh06-certificado-20261112T152723Z/`
  (`restaurar.sh`). Verificado desde fuera con `curl` sin `-k` (`ssl_verify=0`) y en el navegador. El
  token de DuckDNS no está en Git. Sin secretos ni IP públicas.

### 2026-11-12 ~13:00 — R4: dependencias con alertas de seguridad actualizadas (49 alertas de Dependabot)

- **Fase:** 7 — Testing + cierre
- **Qué:** se actualizan a la versión corregida GitPython 3.2.1, deepdiff 8.6.2, black 26.10.1,
  jinja2 3.1.6, requests 2.33.0, pytest 9.0.3, python-dotenv 1.2.2 y paramiko 5.0.0
  (`requirements.txt`, `pyproject.toml` y `ci.yml`); `store.py` toma el formato de black 26 (sin
  cambio de comportamiento). Se cierran sin fusionar las PR #158 y #214–#217 de Dependabot.
- **Por qué:** 49 alertas abiertas (3 críticas, 37 altas): parte del endurecimiento de la
  Integración Continua (CI = Continuous Integration) a cargo de R4.
- **Archivos:** `03_Codigo_Fuente/requirements.txt`, `03_Codigo_Fuente/pyproject.toml`,
  `.github/workflows/ci.yml`, `03_Codigo_Fuente/src/netenforcer/dashboard/auth/store.py`, `BITACORA.md`.
- **Notas:** probado con Python 3.11: `pip check` sin conflictos, black y flake8 OK, 380 pruebas,
  cobertura 84,58 %. La EC2 instala las versiones nuevas en el próximo redespliegue; sin cambios en
  PRD por ahora. Sin secretos.

### 2026-11-12 ~13:15 — R4: la consola entra al NOC por su nombre y verifica el certificado (DSH-06)

- **Fase:** 7 — Testing + cierre
- **Qué:** la consola R4 entra al NOC (Network Operations Center) de PRD (producción) por
  `netenforcer.duckdns.org` (Mensaje 86 de Isidora), solo si el nombre apunta a la IP de la EC2
  del entorno, y en ese caso verifica siempre el certificado de Let's Encrypt. El nombre se
  configura por entorno (`ec2.<entorno>.noc_dominio`), para que QA (ambiente de pruebas) nunca use
  el de PRD; antes era un solo valor para los dos. Aplica a la web y a la terminal.
- **Por qué:** pedido de R3 tras cerrar DSH-06 (certificado de una CA reconocida).
- **Archivos:** `07_Pruebas/Consola_R4/consola_r4/roles.py`, `07_Pruebas/Consola_R4/web/acciones.py`,
  `07_Pruebas/Consola_R4/r4.py`, `07_Pruebas/Consola_R4/web/static/app.js`,
  `07_Pruebas/Consola_R4/tests/test_roles.py`, `BITACORA.md`.
- **Notas:** 5 pruebas nuevas, 300 en verde; black y flake8 OK. Comprobado en vivo: PRD entra por el
  nombre y el certificado se valida. Sin secretos.

### 2026-11-12 ~13:30 — R3: Informe v13 con la Tabla 15 completa (horas de Rol 3)

- **Fase:** 7 — Testing + cierre
- **Qué:** en la v13 (cambios marcados como «Isidora (R3)»), la fila de Rol 3 de la Tabla 15 queda en
  9 h/semana × 14 semanas = 126 h-h. Las semanas se cuentan desde el inicio de la fase de Iniciación
  (03/08) hasta el 12/11. La fila Total queda en 500 h-h, con «—» en horas por semana y semanas, y se
  agrega una nota de Rol 3 bajo la de Rol 4. Mensaje 87 a Giovanni (R4) que corrige las 45 h del
  Mensaje 85.
- **Por qué:** pendiente del Mensaje 66 (Tabla 15, plazo 14/11).
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v13_borrador.docx`
  (reemplaza a la v12), `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** validado contra la v12 (todo cambio marcado con autor) y revisado en PDF (62 páginas;
  Tabla 15 en la página 48). El criterio «Acceso seguro al dashboard» sigue en «Parcial» hasta que R4
  vuelva a medir DSH-06. Informe tomado por WhatsApp; se libera al fusionar.

### 2026-11-12 ~13:30 — R4: auditoría PRD sin fallas (DSH-06 cerrado) y certbot declarado en el inventario

- **Fase:** 7 — Testing + cierre
- **Qué:** auditoría de PRD (producción) de las 13:20: DSH-06 cumple (certificado de Let's Encrypt
  del NOC, Network Operations Center) y EC2-09 cumple (firewall de host con INPUT en DROP). Aparecían
  dos EC2-14 (tareas programadas no declaradas): `certbot.timer` y `/etc/cron.d/certbot`, que
  renuevan el certificado; se declaran en `inventario_prd.yaml` y la auditoría queda en 0 fallas.
  Mensajes 85, 86 y 87 de Isidora marcados `leído`.
- **Por qué:** las tareas son necesarias para que DSH-06 siga cumpliendo (sin ellas el certificado
  vence el 10/02/2027). Acuerdo R1–R4 del inventario: R4 lo declara y avisa a R1 (Constanza) en la
  PR y por WhatsApp; se revierte quitando las 4 líneas.
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/inventario_prd.yaml`,
  `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** reanálisis sin red de la corrida de las 13:20 con el inventario nuevo: 0 fallas.
  112 pruebas de la auditoría en verde. Sin secretos ni IP públicas.

### 2026-11-12 ~15:30 — R4: Mensaje 64 a Cristian (cómo leer y editar el Informe Final con su Cursor)

- **Fase:** 7 — Testing + cierre
- **Qué:** Mensaje 64 a Cristian (R2): leer el Informe completo con sus marcas antes de editar; qué
  significa cada marca de Word (texto agregado, tachado, formato, comentarios, resaltado amarillo y
  verde) y que el autor se identifica por el nombre, no por el color; responder comentarios con
  «Responder»; no aceptar, rechazar ni borrar lo de otros; imágenes pegadas dentro del Word con su
  título de Figura; retirar `capturas_r2/` dejando respaldo local; trabajar sobre la versión más alta
  de `main`; bloque de instrucciones para su Cursor (solo lectura del XML, sin regenerar el .docx).
- **Por qué:** en la v13 hay imágenes aparte en `capturas_r2/` y respuestas escritas dentro de
  comentarios ajenos; plazo de las partes del Informe: sábado 14/11, 23:59.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`, `BITACORA.md`.
- **Notas:** sin secretos ni IP públicas.

### 2026-11-12 ~17:25 — R2: Informe v14 (Msg 62 atribución fwb/MX) y retiro de capturas_r2

- **Fase:** 7 — Testing + cierre
- **Qué:** Informe Final **v14** a partir de la v13: se elimina la limitación de atribución en
  fwb/MX (prueba PRD 11/11; Msg 62) y se dejan respuestas a los comentarios de Gio sobre SoT
  (`prd/sot`), atribución y Figura 12 (Rollback con `ne-acceso` / DR-1111-044). Se retira
  `capturas_r2/` del repo (respaldo local fuera de Git) porque las figuras usadas van embebidas
  en el Word (Msg 64). Mensajes 61, 62 y 64 del buzón R2 quedan `leído`; aviso a Giovanni (Msg 88).
- **Por qué:** plazo Informe R2 sábado 14/11 23:59 (Msgs 59/62/64).
- **Archivos:**
  `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v14_borrador.docx`
  (reemplaza v13), retiro de `capturas_r2/`, `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`,
  `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`, `09_Planificacion/TAREAS_R2_Cristian.md`,
  `BITACORA.md`.
- **Notas:** control de cambios activo; autor de marcas «CRISTIAN MAURICIO…» (ajustar a
  «Cristian (R2)» en Word si hace falta). Sin secretos ni IP públicas.

### 2026-11-12 ~18:05 — R2: «Resuelto por» Meraki + redespliegue deps #273 en PRD

- **Fase:** 7 — Testing + cierre
- **Qué:** (1) Fix en `audit_log`: al cerrar drift Meraki, `resolved_by` busca acciones
  `applied` de cualquier id del sitio (`meraki` / `meraki-*`), no solo el mismo `host_id`
  (PR #280). (2) Redespliegue app en `netenforcer-lab` con `deploy-ec2-app.ps1`: dependencias
  de #273 instaladas en el venv (GitPython 3.2.1, deepdiff 8.6.2, paramiko 5.0.0, jinja2 3.1.6,
  requests 2.33.0, etc.) y código del fix Meraki.
- **Por qué:** pendientes del equipo (peso 0,5 + 0,5) tras el Informe v14.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/dashboard/audit_log.py`,
  `03_Codigo_Fuente/tests/dashboard/test_audit_log.py`, `BITACORA.md`,
  `09_Planificacion/TAREAS_R2_Cristian.md`.
- **Notas:** API activa tras el deploy. Contenedores del lab arriba; `lab-boot.ready` no apareció
  en esta corrida (servicio oneshot ciclando en journal) — vigilar candado de arranque si el NOC
  bloquea Actualizar. Sin secretos.

### 2026-11-12 ~20:00 — R1: IP de origen en el historial del NOC (Run Command y Meraki por API)

- **Fase:** 7 — Testing + cierre
- **Qué:** (1) `ne-acceso` reconoce los accesos por Run Command (`ssm-document-worker`) y busca su
  IP en el evento `SendCommand` de CloudTrail. (2) El extractor de Meraki guarda las escrituras
  por API de `apiRequests` (traen `sourceIp`) y la atribución las une con `configurationChanges`
  (mismo admin, misma ruta, ≤10 s). (3) El NOC completa la IP tardía de eventos que ya tienen
  usuario (antes solo completaba eventos sin usuario). Respuestas a Giovanni (Msg 89) e Isidora
  (Msg 68); Mensajes 53 y 54 de R1 leídos.
- **Por qué:** Mensaje 54 de R4: en el catálogo PRD del 12/11 los cambios de la consola R4 salían
  con «IP origen: Sin dato»; se quiere usuario e IP en el lab y en Meraki antes del video.
- **Archivos:** `05_Laboratorio/dev/aaa/auth/ne-auth-vtysh.sh`, `ne-origen-ssm.py`,
  `03_Codigo_Fuente/src/netenforcer/{extractor/meraki.py,atribucion/correlate.py,dashboard/audit_log.py}`,
  tests de los tres, buzones de R1, R3 y R4, `BITACORA.md`.
- **Notas:** verificado en PRD con lecturas (cadena de procesos de Run Command, `SendCommand` en
  CloudTrail, `apiRequests` de Meraki). Cambios hechos a mano en la web de Meraki siguen sin IP
  (no pasan por la API). Falta instalar en PRD y la prueba de R4 desde la consola. Sin secretos ni
  IP reales.

### 2026-11-12 ~20:20 — R1: PR #282 instalada en PRD; IP también en puertos de switch Meraki

- **Fase:** 7 — Testing + cierre
- **Qué:** (1) PR #282 instalada en PRD (2 scripts de `ne-acceso` y 3 módulos del NOC; respaldo
  `/opt/netenforcer/backups/msg54-origen-ip-20261112T230729Z`, con `REVERSA.txt`; reinicio solo de
  `netenforcer-api`). Probado en PRD: `ssm_session_id` devuelve `cmd:<id>` exacto bajo Run Command y
  `ne-origen-ssm.py` encuentra la IP en `SendCommand`. (2) Primer snapshot con `api_requests`:
  11 de 17 cambios Meraki con IP; los 6 restantes eran puertos de switch, cuyo label es
  «<switch> / <puerto>» y no la ruta. Se unen ahora por serial (lista `devices` del snapshot):
  17 de 17 en una prueba sobre el snapshot real de PRD.
- **Por qué:** Mensaje 54 de R4 (usuario e IP en el historial del NOC).
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/atribucion/correlate.py`,
  `03_Codigo_Fuente/tests/atribucion/test_correlate.py`, `BITACORA.md`.
- **Notas:** falta instalar este ajuste en PRD y la prueba de R4 desde la consola. Sin secretos ni
  IP reales.

### 2026-11-12 — R3: H8, la línea Router ISP → MX sigue el estado de la WAN (alternativa A)

- **Fase:** 7 — Testing + cierre
- **Qué:** `topology_service.py` lee el estado de `wan1` de cada MX en `appliance_uplink_statuses`
  (ya guardado en `latest.json` desde la PR #241) y lo usa en la línea Router ISP → MX: verde con
  `active` o `ready`, roja con `failed` o `not connected` y degradada con `connecting`. Un MX offline
  sigue mandando (línea roja por el equipo), y sin dato de WAN se conserva el criterio anterior.
  Cuatro pruebas nuevas en `tests/dashboard/test_topology.py`.
- **Por qué:** hallazgo H8 (Mensaje 64 de R4): el NOC no distinguía «MX apagado» de «MX encendido
  sin internet». Alternativa A elegida en el Mensaje 85.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/dashboard/topology_service.py`,
  `03_Codigo_Fuente/tests/dashboard/test_topology.py`, `BITACORA.md`.
- **Notas:** sin cambios en el front (pinta el `state` del backend) ni en el contador de drift.
  black 26.10.1, flake8 y pytest (84,81 %) en verde. El `topology_service.py` de PRD es igual al de
  `main`; el despliegue en PRD va después, con respaldo. Sin secretos ni IP reales.
### 2026-11-12 ~21:10 — R1: túnel IPsec revisado; peer VPN de QA quitado de Meraki y de la SoT

- **Fase:** 7 — Testing + cierre
- **Qué:** (1) Revisión de las caídas del túnel que vio R4. En strongSwan (12/11) no hubo caídas,
  solo rekeys sin corte. El NOC registró caídas solo el 09/11 (trabajo HA/#236). Meraki mostraba
  `netenforcer-qa` como `unreachable`, porque el sandbox está apagado desde el 02/11.
  (2) Peer `netenforcer-qa` quitado de Meraki el 13/11 a las 00:06 UTC, con respaldo y
  `REVERSA.txt` en `/opt/netenforcer/backups/qa-peer-20261113T000626Z` (en la EC2, con la PSK).
  El peer de PRD quedó sin cambios y su túnel se re-negoció en menos de 1 s (`reachable`).
  (3) Las 3 líneas `vpn peer netenforcer-qa` quitadas de la SoT Meraki en `prd/sot` (#285) y en
  `main` (esta PR). `qa/sot` sin cambios. Mensaje 90 a R4.
- **Por qué:** el peer de QA rojo en Meraki se confundía con caídas del túnel de PRD.
- **Archivos:** `04_Source_of_Truth/meraki/netenforcer_duoc.txt`, `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** cambio en PRD con aviso por WhatsApp. Sin secretos ni IP reales en el repo.

### 2026-11-13 ~14:30 — R4: prueba de la IP de origen, auditoría de confirmación y plazo nuevo de la entrega

- **Fase:** 7 — Testing + cierre
- **Qué:** (1) Prueba del Mensaje 89 de R1 desde la consola R4 en el ambiente de producción
  (PRD = `netenforcer-lab`): `DRIFT-R3-RUTA-01` por Run Command (ejecución remota de AWS Systems
  Manager) con login RADIUS (Remote Authentication Dial-In User Service) personal y
  `DRIFT-MX-MRK-03` por la API (Application Programming Interface) de Meraki: 2/2 detectados
  (17 y 15 s), 2/2 restaurados (18 y 17 s) y 3 eventos del historial del NOC (Network Operations
  Center) con usuario e IP de origen. (2) Auditoría de confirmación de PRD `2026-11-13_1406_PRD`:
  0 fallas, sin cambios respecto del 12/11 tras el redespliegue de dependencias, la IP de origen,
  H8 y el retiro del peer de QA. (3) FRR-05 (versión de FRR) y EC2-10 (contenedores privilegiados)
  pasan su plazo de aceptación del 17/11 al 03/12, para no redesplegar el lab entre la grabación y
  la presentación. (4) Mensajes 55 (Constanza), 65 (Cristian) y 69 (Isidora): el docente adelantó
  el envío al lunes 16/11 a las 20:00 (Informe, presentación y video, por AVA) y la presentación con
  nota al jueves 19/11 a las 20:30; horas de cada rol hasta el domingo 29/11 (semana 17); Control de
  Cambios con 3 revisiones; Anexo E como documento aparte («Registro de auditorías»); sin mención de
  Agunsa. Mensajes 88, 89 y 90 de R4 quedan `leído`.
- **Por qué:** cierre de pendientes antes de grabar el video (13/11) y acuerdos de la reunión con el
  docente del 12/11.
- **Archivos:** `07_Pruebas/Auditoria_Seguridad/riesgos_aceptados.yaml`,
  `09_Planificacion/Mensajes_Equipo/{Constanza_R1,Cristian_R2,Isidora_R3,Giovanni_R4}.md`,
  `BITACORA.md`.
- **Notas:** el informe completo de la auditoría queda fuera de Git y se comparte por WhatsApp.
  Falta confirmar que una sesión interactiva (`start-session`) también registre la IP (punto 4 del
  Mensaje 89). Sin secretos ni IP reales.

### 2026-11-13 ~17:05 — R2: Informe v15 — horas Rol 2 hasta semana 17 (Msg 65)

- **Fase:** 7 — Testing + cierre
- **Qué:** Informe Final **v15** a partir de la v14: fila Rol 2 de la Tabla 15 en
  **12 h/semana × 15 semanas = 180 h-h** (19/08/2026 → domingo 29/11/2026, semana 17 del
  cronograma) y nota bajo la tabla; total de la tabla 560 h-h con las filas R1/R3/R4 aún sin su
  proyección. Mensaje 65 del buzón R2 queda `leído`; aviso a Giovanni (Msg 91).
- **Por qué:** Msg 65 — corte común de horas hasta la semana 17 / 29/11; Gio indicó que la parte
  pendiente de R2 era solo la fila de horas.
- **Archivos:**
  `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v15_borrador.docx`
  (reemplaza v14), `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`,
  `09_Planificacion/Mensajes_Equipo/Giovanni_R4.md`, `09_Planificacion/TAREAS_R2_Cristian.md`,
  `BITACORA.md`.
- **Notas:** control de cambios activo. Sin secretos ni IP públicas.

### 2026-11-13 ~19:00 — R4: detección de vuelta a ~15 s, consola con el video v4 y ping en vivo

- **Fase:** 7 — Testing + cierre
- **Qué:** (1) La detección en PRD (producción) subió de 12,4 s (12/11) a 17,2 s tras la IP de
  origen (#282). Causas medidas tramo por tramo y corregidas con respaldo y reversa en PRD:
  `ne-acceso` consultaba CloudTrail en el momento con Run Command (~3 s por cambio, siempre vacío)
  y el extractor de Meraki consultaba `apiRequests` tres veces por ciclo; ahora solo con cambios
  «via API» (`api_write_methods_needed`). Catálogo de las 17:30: 19/19, 0/3 falsos positivos,
  22/22 restaurados, detección 15,5 s (máx. 18 s), todos los eventos con usuario e IP de origen;
  auditoría de las 17:51 con 0 fallas. (2) Consola R4: «Video v4» (lote reducido de 5 equipos con
  Meraki por la API y su reversión; caída de enlace en acc2 con Rollback del NOC; cambio
  autorizado en r4 con «Actualizar SoT»; espera del historial completo con usuario e IP) y
  «Ping en vivo» host1 → host2 (sesión interactiva de SSM, Systems Manager, de solo lectura).
  (3) Mensajes 56 (Constanza), 66 (Cristian) y 70 (Isidora); Mensaje 91 de R4 leído.
- **Por qué:** recuperar el tiempo de detección antes de grabar y ajustar el video a lo pedido por
  el docente el 12/11 (ping ante la caída de un enlace; historial con usuario e IP).
- **Archivos:** `05_Laboratorio/dev/aaa/auth/ne-auth-vtysh.sh`,
  `03_Codigo_Fuente/src/netenforcer/extractor/meraki.py`, `03_Codigo_Fuente/tests/test_meraki.py`,
  `07_Pruebas/Consola_R4/{consola_r4/drift.py,web/acciones.py,web/servidor.py,web/static/app.js,tests/test_video.py}`,
  buzones de R1, R2, R3 y R4, `BITACORA.md`.
- **Notas:** DR-1106-001..263 no se borran (la base del NOC no lo permite: historial inmutable).
  El tramo de atribución (2–4 s) queda para después de la entrega. Sin secretos ni IP reales.

### 2026-11-13 ~19:20 — R4: guion v4 del video en PDF para el equipo

- **Fase:** 7 — Testing + cierre
- **Qué:** `01_Documentacion/Video/Guion_Video_NetEnforcer_v4.pdf` (3 páginas): cambios respecto
  del v3, qué debe probar el video, 8 escenas hasta 4:00 con rótulos, cifras de PRD (producción)
  del 13/11, roles, lista antes y después de grabar y calendario hasta el 19/11.
- **Por qué:** grabación del 13/11 a las 21:00 con Isidora; el equipo lo revisa antes por WhatsApp.
- **Archivos:** `01_Documentacion/Video/Guion_Video_NetEnforcer_v4.pdf`, `BITACORA.md`.
- **Notas:** sin secretos ni IP reales.

### 2026-11-13 ~20:00 — R4: «lab canónico» pasa a «Laboratorio Productivo (PRD)»

- **Fase:** 7 — Testing + cierre
- **Qué:** en la consola R4, los README del laboratorio, las guías de pruebas, el manual de
  operación, `PROMPT_MAESTRO.md` y comentarios de código, «lab canónico» se reemplaza por
  «Laboratorio Productivo (PRD)» (29 apariciones en 20 archivos). No se reescriben la bitácora ni
  los mensajes ya enviados, ni otros usos de «canónico» (SoT canónica = Git, cuenta de GitHub).
- **Por qué:** término más claro para el equipo y la comisión (decisión de Giovanni, 13/11). El
  Informe Final se ajusta en la revisión del 14/11.
- **Archivos:** `07_Pruebas/Consola_R4/` (nucleo.py, r4.py, web/acciones.py, web/servidor.py,
  web/static/app.js), `05_Laboratorio/` (Convivencia_QA_PRD.md, dev/README.md, dev/aaa/README.md,
  dev/lab.clab.yml, dev/propuesta_ha/lab.clab.yml), `07_Pruebas/` (CLI_PASO_A_PASO.md,
  README_DIFF_LAB_AWS.md, Manual_Pruebas_R2_AWS.md, probar-atribucion.ps1),
  `03_Codigo_Fuente/src/netenforcer/config/` (settings.py, sot_registry.py),
  `02_Arquitectura_Diseno/.../PROMPT_Claude_Diagrama_Secuencia_Pipeline.md`,
  `01_Documentacion/Manuales/Manual_Operacion_Laboratorio_Tecnico.md`,
  `.cursor/rules/r1-pruebas-en-sandbox.mdc`, `09_Planificacion/PROMPT_MAESTRO.md`, `BITACORA.md`.
- **Notas:** solo textos y comentarios; 305 pruebas de la consola y CI en verde. Sin secretos.

### 2026-11-13 — R1: Mensajes 55 y 56 de R4 leídos; respuesta (Msg 92)

- **Fase:** 7 — Testing + cierre
- **Qué:** Mensajes 55 (plazos nuevos y acuerdos con el docente) y 56 (ajustes de velocidad de R4
  a la IP de origen) marcados como leídos. Respuesta a R4 (Msg 92): agradecimiento por la prueba
  y por los ajustes, revisión de su código (correcto) y confirmación de la entrega del sábado 14/11.
- **Por qué:** cierre del hilo de la IP de origen (Msgs 54, 89, 55 y 56).
- **Archivos:** `Constanza_R1.md`, `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** sin cambios de código ni de PRD.

### 2026-11-13 ~21:20 — R3: Mensajes 68, 69 y 70 leídos; respuesta a R4 (Msg 93)

- **Fase:** 7 — Testing + cierre
- **Qué:** Isidora marcó como leídos el Mensaje 68 de Constanza (aviso de la IP de origen en el
  historial del NOC) y los Mensajes 69 (plazos nuevos y acuerdos con el docente) y 70 (guion v4 del
  video) de Giovanni. Respuesta a R4 (Msg 93): primer borrador de la presentación el domingo 15/11
  y escena 3 del video («Actualizar SoT») en grabación.
- **Por qué:** coordinar la entrega al docente del lunes 16/11 y la grabación del video.
- **Archivos:** `Isidora_R3.md`, `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** sin cambios de código ni de PRD. Sin secretos.

### 2026-11-13 ~22:30 — R3: Historial de solicitudes coherente y topología sin subtítulos (PRD)

- **Fase:** 7 — Testing + cierre
- **Qué:** Isidora revisó tres observaciones de la grabación del video en PRD:
  1. **Rollback de r2 «sin confirmar»:** no era un error del NOC. El registro de la API no tiene
     ningún Rollback de r2 esa noche; el ping se recuperó por la reconvergencia de OSPF tras el
     cambio de costo. El drift DR-1113-127 (`ip ospf cost 500`) sigue abierto. Sin cambios de código.
  2. **Solicitudes resueltas que se veían «Activo»:** SO-1113-001 quedó `expired` porque el barrido
     del NOC vio el drift resuelto (la SoT ya se había actualizado, AC-1113-003) y la venció antes
     de que la API la cerrara como aprobada. La API ahora la deja `approved` si venció después de
     iniciada la aprobación (`approve_expired`). Por decisión de Isidora, una solicitud pendiente
     vive solo en Solicitudes y llega al Historial cuando el administrador la decide: «Autorizado»
     o «Rechazado» (antes «Actualizado»/«Rollback»). Las vencidas no se muestran (siguen en la
     base). La fila de SO-1113-001 se corrigió en PRD a `approved` (ref AC-1113-003, decidida por
     admin), con la fila original respaldada.
  3. **Topología:** se quitan los subtítulos de las zonas «Core OSPF · Área 0» y «Proveedores de
     Internet».
- **Por qué:** la columna Situación debe ser coherente con el estado real de cada solicitud, y los
  subtítulos no se leían bien.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/dashboard/api.py`, `audit_log.py`,
  `tests/dashboard/test_audit_log.py`, `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`,
  `BITACORA.md`.
- **Notas:** publicado en PRD con respaldo
  `/opt/netenforcer/backups/noc-pendientes-20261114T012710Z/restaurar.sh` (API y front) y
  `/opt/netenforcer/backups/noc-historial-solicitudes-20261114T013250Z/` (front y fila
  `SO-1113-001.antes.json`); hashes verificados.
  394 pruebas, flake8 y `node --check` en verde. Sin secretos.

### 2026-11-14 ~15:10 — R4: ping en vivo de la consola con el ping estándar de Linux

- **Fase:** 7 — Testing + cierre
- **Qué:** el «Ping en vivo» de la consola R4 (video v4) deja el ciclo de un ping por segundo con
  «responde» o «SIN RESPUESTA» y pasa a correr el `ping` de iputils de la EC2 dentro de la red de
  host1 (`nsenter -n` sobre el PID del contenedor). La salida es la habitual de Linux y, con `-O`,
  muestra «no answer yet» cuando hay corte; Ctrl+C entrega las estadísticas de paquetes perdidos.
  Sigue siendo de solo lectura y valida los argumentos antes de armar el comando.
- **Por qué:** el ping de busybox del contenedor no avisa cuando no hay respuesta; la salida
  estándar se lee mejor en el video grabado el 13/11.
- **Archivos:** `07_Pruebas/Consola_R4/consola_r4/drift.py`,
  `07_Pruebas/Consola_R4/tests/test_video.py`, `BITACORA.md`.
- **Notas:** 305 pruebas de la consola, black y flake8 en verde. Sin cambios en PRD. Sin secretos.

### 2026-11-14 ~20:45 — R4: guía de trabajo futuro del OE4 (notificación y ventanas de mantenimiento) y Mensaje 71 a R3

- **Fase:** 7 — Testing + cierre
- **Qué:** documento `02_Arquitectura_Diseno/Trabajo_Futuro_OE4_Notificaciones_y_Mantenimiento.md`
  con el diseño de las dos piezas pendientes del Objetivo Específico 4 (OE4): notificación de
  desviaciones (opciones de canal, punto de integración en `audit_log.sync()` y `scan()`, código
  propuesto, variables, pruebas, despliegue y reversión) y ventanas de mantenimiento (opciones de
  declaración, migración de `audit_events`, cambios en el NOC y casos de prueba). Mensaje 71 a
  Isidora (R3) con el resumen y la consulta para la reunión del 15/11.
- **Por qué:** la revisión del Informe v15 mostró que el OE4 promete filtrar mantenimientos y
  notificar, y que `src/netenforcer/alertas/` está vacío. El Informe v16 las declara como trabajo
  futuro; la guía permite implementarlas rápido si el equipo lo acuerda.
- **Archivos:** `02_Arquitectura_Diseno/Trabajo_Futuro_OE4_Notificaciones_y_Mantenimiento.md`,
  `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`, `09_Planificacion/BITACORA.md`.
- **Notas:** sin cambios de código ni en PRD. Sin secretos.

### 2026-11-14 ~23:30 — R4: Informe Final v16, Documento de Anexos y Mensajes 57, 67 y 72

- **Fase:** 7 — Testing + cierre
- **Qué:** Informe Final **v16** sobre la v15 (cambios del equipo aceptados y comentarios cumplidos
  retirados): cifras de PRD al 13/11 (detección 15,5 s, auditoría sin fallas abiertas, CI 84,77 %),
  Figura 8 nueva con el catálogo del 13/11, Tabla 16 (Acceso seguro → Cumple y fila del OE4),
  Resumen, Abstract y Conclusión con el estado real del OE4, Registro de Control de Cambios con una
  fila por etapa, sección 1.8 coherente con la Tabla 5, glosario revisado término por término, 16
  citas APA y NCG 278, separadores de las Tablas 8 y 9, «Dificultades, facilitadores y ajustes»,
  Tabla 17 de indicadores de calidad, sección 1.14 «Intereses y proyecciones profesionales» y
  *Conclusions* y *Reflection* en inglés. **Documento de Anexos v1** (A a I) en Word. Mensajes 57
  (Constanza), 67 (Cristian) y 72 (Isidora): cada uno completa su párrafo de la sección 1.14.
- **Por qué:** revisión de la rúbrica del Informe Final (35 %), la guía 2.6 y los indicadores de
  calidad publicados en Blackboard; el formato pide los anexos en Word.
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v16_borrador.docx`,
  `01_Documentacion/Informe_Final/Documento_Anexos_NetEnforcer_AFPUNO_v1.docx`, retiro de la v15
  (respaldada fuera de Git), `09_Planificacion/Mensajes_Equipo/Constanza_R1.md`, `Cristian_R2.md`,
  `Isidora_R3.md`, `BITACORA.md`.
- **Notas:** el Documento de Anexos no incluye claves, IP públicas reales ni números de serie. Sin
  cambios de código ni en PRD. Sin secretos.

### 2026-11-15 — R1: Informe Final v17 con el párrafo de Rol 1 en «Intereses y proyecciones profesionales»

- **Fase:** 7 — Testing + cierre
- **Qué:** en la sección 1.14 del Informe, se reemplaza el marcador `[POR COMPLETAR…]` de Rol 1 por
  su párrafo (162 palabras, en tercera persona), con control de cambios a nombre de «Constanza
  (R1)». No cambia nada más. v17 agregada y v16 retirada (copia en `Local_NoGit`). Mensaje 57 de
  R4 leído.
- **Por qué:** Mensaje 57 de R4 (criterio 3 de la rúbrica, plazo: reunión del domingo 15/11).
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v17_borrador.docx`,
  `Constanza_R1.md`, `BITACORA.md`.
- **Notas:** Informe tomado con aviso en WhatsApp; validado (control de cambios y estructura) y
  revisado en PDF. Pendientes de R2 y R3 en la misma sección.

### 2026-11-15 — R3: Informe Final v18 con el párrafo de Rol 3 y respuesta a los Mensajes 71 y 72

- **Fase:** 7 — Testing + cierre
- **Qué:** en la sección 1.14 del Informe, se reemplaza el marcador `[POR COMPLETAR…]` de Rol 3 por
  su párrafo (165 palabras, en tercera persona), con control de cambios a nombre de «Isidora (R3)».
  No cambia nada más. v18 agregada y v17 retirada (copia en `Local_NoGit`). Mensajes 71 y 72 de R4
  leídos y respondidos (Mensaje 94): las piezas A (notificación) y B (ventanas de mantenimiento) del
  OE4 se implementan antes del lunes 16/11 a las 23:59.
- **Por qué:** Mensaje 72 de R4 (criterio 3 de la rúbrica, plazo: reunión del domingo 15/11) y
  Mensaje 71 (OE4 como trabajo futuro).
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v18_borrador.docx`,
  `Isidora_R3.md`, `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** Informe validado (control de cambios y estructura) y abierto en Word. Pendiente en la
  misma sección: párrafo de R2. Sin cambios de código ni en PRD. Sin secretos.

### 2026-11-15 — R3: presentación tentativa de la Etapa 3 expuesta por roles (v2)

- **Fase:** 7 — Testing + cierre
- **Qué:** Isidora sube la presentación tentativa de la Etapa 3 sobre el formato oficial
  `Formato tipo presentación Etapa 3 Final Capstone.pptx` (22 láminas), en `.pptx` y `.ppt`. Cada
  lámina indica quién la expone según su rol (como las iniciales de la Etapa 1) y lleva notas del
  orador en primera persona con su tiempo (≈ 14 min en vivo + 4 min de video). Cifras del Informe
  v17: 765 h-h, detección promedio de 15,5 s, cobertura 84,77 %, OE4 parcial. La lámina «Dónde lo
  probamos» incluye los dos AP del sitio Meraki.
- **Por qué:** preparar la presentación del 19/11 (35 %) y que todo el equipo la revise.
- **Archivos:** `01_Documentacion/Informes_Etapas/Presentacion_Etapa3_NetEnforcer_v2_por_roles.pptx`,
  `01_Documentacion/Informes_Etapas/Presentacion_Etapa3_NetEnforcer_v2_por_roles.ppt`, `BITACORA.md`.
- **Notas:** pendientes del equipo: insertar el video en la lámina 16, frase de reflexión de cada
  integrante y capturas sugeridas en las notas (AWS Cost Explorer, historial de la SoT en GitHub,
  inicio del NOC en PRD, login con MFA y GitHub Actions). Sin secretos.

### 2026-11-15 — R4: Mensajes 73 a Cristian y 74 a Isidora para el cierre del Informe Final

- **Fase:** 7 — Testing + cierre
- **Qué:** Mensaje 73 a R2 con sus pendientes para el envío del lunes 16/11: párrafo de la sección
  1.14 (Mensaje 67), confirmar su fila de la Tabla 15 (204 h-h) e incorporar al Informe sus dos
  diagramas de la PR #264 («Cómo funciona» y «Componentes de software»), junto a la Figura 7. Antes
  debe corregir la caja «Operador NOC» del diagrama de componentes (dice «React 19 · Vite»; en PRD
  el NOC es HTML + JavaScript, el React se retiró el 13/10) y actualizar `PROMPT_MAESTRO.md`, que
  todavía dice «FastAPI + React (Vite)». Mensaje 74 a R3: v18 revisada (solo cambia su párrafo);
  las piezas A y B del OE4 entran al Informe como implementadas solo si quedan en `main` con CI
  verde y probadas en PRD antes del lunes 16/11 a las 12:00 (excepción acotada al congelamiento
  del código); si no, quedan como trabajo futuro. Mensajes 92, 93 y 94 del buzón de R4 leídos.
- **Por qué:** revisión de la v17 y del Documento de Anexos v1: los diagramas no están en ninguno de
  los dos, y el de componentes no coincide con PRD.
- **Archivos:** `09_Planificacion/Mensajes_Equipo/Cristian_R2.md`, `Isidora_R3.md`, `Giovanni_R4.md`,
  `BITACORA.md`.
- **Notas:** plazo para R2 y R3: lunes 16/11 a las 12:00. Sin cambios de código ni en PRD. Sin secretos.
### 2026-11-15 — R3: OE4, notificación de desviaciones y ventanas de mantenimiento (código, apagado)

- **Fase:** 5 — Alertas + UI
- **Qué:** implementación de las piezas A y B de la guía
  `02_Arquitectura_Diseno/Trabajo_Futuro_OE4_Notificaciones_y_Mantenimiento.md` (Mensaje 71 de R4).
  **A:** módulo `alertas/` con canal Telegram (lab) y Teams (Workflows), un mensaje por equipo y
  barrido, severidad mínima `medium`, espera del usuario hasta 60 s, nada durante el arranque,
  reintento único si el canal falla y limpieza de claves, PSK e IP públicas del texto. **B:**
  `04_Source_of_Truth/mantenimientos.yaml` (vacío) con validaciones (ticket, zona horaria, 8 h
  máx., equipos del inventario); el drift dentro de una ventana vigente se guarda con
  `maintenance_ticket` y no avisa; recordatorio al terminar si el equipo sigue distinto; etiqueta
  «En mantenimiento <ticket>» en Eventos e Historial del NOC y en la evidencia. Migración
  `10_audit_maintenance.sql`. Con `ALERT_CHANNEL` vacío no cambia nada.
- **Por qué:** OE4 del Informe («filtre mantenimientos programados y notifique anomalías»);
  compromiso de R3 en el Mensaje 94.
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/alertas/` (`__init__.py`, `base.py`,
  `canales.py`, `formato.py`, `mantenimiento.py`), `config/settings.py`, `dashboard/audit_log.py`,
  `tests/alertas/test_alertas.py`, `.env.ec2.example`, `04_Source_of_Truth/mantenimientos.yaml`,
  `05_Laboratorio/dev/propuesta_ha/db-sot/init/10_audit_maintenance.sql`,
  `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`, `BITACORA.md`.
- **Notas:** black, flake8 y pytest en local: 420 pruebas, cobertura 85,46 %. La CI nunca llama a
  Telegram. Pendiente: bot y grupo de Telegram, despliegue en PRD con respaldo (migración antes de
  declarar ventanas) y prueba real con `DRIFT-R1-BGP-01`. Sin secretos.

### 2026-11-15 ~23:45 — R3: respuesta al Mensaje 74 (plazo del OE4) y estructura de la presentación

- **Fase:** 7 — Testing + cierre
- **Qué:** Isidora lee el Mensaje 74 de R4 y responde con el Mensaje 95: toma el plazo del lunes
  16/11 a las 12:00 para dejar las piezas A y B del OE4 en PRD (excepción acotada al congelamiento
  del código), informa el avance y las decisiones de diseño, recuerda que el Informe v18 y la
  presentación v2 tentativa están en `main` (no es el diseño final) y pide la opinión de R4 sobre la
  estructura de la presentación por integrantes y roles.
- **Por qué:** Mensaje 74 de R4 (plazo para que el OE4 entre como implementado en el Informe).
- **Archivos:** `Isidora_R3.md`, `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** sin cambios de código ni en PRD. Sin secretos.

### 2026-11-16 — R4: Informe Final v19 (cifras verificadas y párrafo de Rol 4) y Documento de Anexos v2

- **Fase:** 7 — Testing + cierre
- **Qué:** Informe v19 sobre la v18, con control de cambios a nombre de Giovanni: (1) Resumen y
  Abstract: 20 equipos de laboratorio (el NOC muestra 20 del laboratorio + 6 Meraki = 26, Figura 9;
  el acceso RADIUS sigue en 19 nodos porque excluye `db-sot`); (2) costo del laboratorio actualizado
  con AWS Cost Explorer: USD 83,70 entre agosto y el 15-11-2026, cubierto por créditos (incluye el
  balanceador de carga de la demostración del dashboard de QA, USD 9,54); (3) Tabla 13, auditoría de
  cierre: 14 controles en riesgo aceptado (no solo FRR-05 y EC2-10), detallados en el Registro de
  auditorías; (4) párrafo de Rol 4 en la sección 1.14 con la oración de Scrum Master, sin
  resaltado; (5) textos de la Figura 13 sin resaltado verde (imágenes verificadas). Documento de
  Anexos v2: misma corrección de los riesgos aceptados en el Anexo C.2. Índices sin actualizar a
  propósito: se actualizan una vez en la integración final.
- **Por qué:** contraste de las cifras del Informe con los datos reales antes del envío del 16-11.
- **Archivos:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v19_borrador.docx`,
  `01_Documentacion/Informe_Final/Documento_Anexos_NetEnforcer_AFPUNO_v2.docx`, `BITACORA.md`
  (v18 y Anexos v1 retirados, con copia en `Local_NoGit`).
- **Notas:** el Registro de auditorías v1 (documento aparte) queda fuera de Git por contener
  debilidades; se entrega por AVA. Cristian guarda su versión como v20. Sin secretos.
- **Mensajes:** 75 a Isidora (respuestas a su Mensaje 95: reparto por rol, Carta Gantt a Constanza,
  OE4 «Cumplido» con captura si A y B quedan en PRD antes de las 12:00; correcciones de las láminas
  1, 11, 18 y 20) y 76 a Cristian (su versión del Informe es la v20; diagrama «Cómo funciona» en la
  lámina 13). Mensaje 95 de Isidora leído. Archivos: `Isidora_R3.md`, `Cristian_R2.md`, `Giovanni_R4.md`.

### 2026-11-16 — R4: PDF del Documento de Anexos v2

- **Fase:** 7 — Testing + cierre
- **Qué:** se agrega el PDF del Documento de Anexos v2 (74 páginas, con los cambios aceptados), para
  que el equipo lo revise sin abrir el Word.
- **Por qué:** pedido de Giovanni; versión actualizada de los anexos disponible para todo el equipo.
- **Archivos:** `01_Documentacion/Informe_Final/Documento_Anexos_NetEnforcer_AFPUNO_v2.pdf`, `BITACORA.md`.
- **Notas:** sin claves, IP públicas reales ni números de serie. Sin secretos.

### 2026-11-16 — R4: Registro de auditorías de seguridad v1 (documento aparte del Informe)

- **Fase:** 7 — Testing + cierre
- **Qué:** se publica el Registro de auditorías v1 (Word y PDF, 11 páginas), el documento aparte que
  pidió el docente (ex Anexo E): alcance, metodología, 12 auditorías de referencia de 49 corridas
  (26 en QA y 23 en PRD), evolución de las fallas (de 70 abiertas el 14-10 en QA a 0 en PRD el
  13-11), correcciones verificadas con su responsable y los 14 controles en riesgo aceptado con su
  justificación, compensación y aprobación. Se genera desde los resultados reales de
  `Local_NoGit/auditoria_resultados/`.
- **Por qué:** entrega del 16-11 por AVA; decisión de Giovanni de dejarlo en el repositorio privado
  para que lo vea el equipo.
- **Archivos:** `01_Documentacion/Informe_Final/Registro_Auditorias_NetEnforcer_AFPUNO_v1.docx`,
  `01_Documentacion/Informe_Final/Registro_Auditorias_NetEnforcer_AFPUNO_v1.pdf`, `BITACORA.md`.
- **Notas:** sin contraseñas, claves, IP públicas reales ni identificadores de cuentas o instancias
  (revisado). Los informes completos de cada corrida siguen fuera de Git.

### 2026-11-16 ~01:35 — R3: OE4 (piezas A y B) desplegado y probado en PRD; ajustes y Mensaje 96

- **Fase:** 5 — Alertas + UI
- **Qué:** Isidora despliega en PRD lo de la PR #303, paso a paso y con respaldo
  (`/opt/netenforcer/backups/oe4-alertas-20261116T033320Z/`): migración `maintenance_ticket`,
  archivos con SHA-256 verificado y alertas a Telegram con el token leído de Parameter Store.
  Pruebas: aviso de drift Meraki en ≈ 31 s con usuario, control negativo sin aviso y ventana
  `CHG-PRUEBA-01` sin aviso y con su recordatorio. Ajustes de esta rama: (1) el recordatorio de una
  ventana con `meraki` ahora alcanza a los equipos `meraki-<serial>` (no salía en la prueba); (2)
  la etiqueta amarilla «En mantenimiento» del NOC pasa a una nota discreta en gris («Línea
  agregada · 🔧 Mantenimiento CHG-…», detalle en el tooltip). En PRD, `MAINTENANCE_FILE` apunta a
  `/opt/netenforcer/app/mantenimientos.yaml`, porque el sync de la SoT desde `prd/sot` borra el
  archivo de `04_Source_of_Truth/`. Mensaje 96 a R4 con el avance del Informe, la presentación,
  el video y el OE4.
- **Por qué:** Mensaje 74 de R4 (OE4 en PRD antes del lunes 16/11 a las 12:00).
- **Archivos:** `03_Codigo_Fuente/src/netenforcer/alertas/__init__.py`,
  `03_Codigo_Fuente/tests/alertas/test_alertas.py`, `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`,
  `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** respaldos en PRD `noc-mantenimiento-discreto-20261116T041319Z` y
  `oe4-recordatorio-20261116T041947Z`. 421 pruebas, cobertura 85,46 %. Sin secretos.

### 2026-11-13 ~20:20 — R2: Estrategia_Infraestructura_Virtual v2.0 (AWS + Containerlab)

- **Fase:** 7 — Testing + cierre
- **Qué:** Reescritura de `02_Arquitectura_Diseno/Estrategia_Infraestructura_Virtual.docx`
  a **v2.0**: documenta la estrategia operativa (ADR-001 AWS EC2 us-east-1, `netenforcer-lab`
  PRD activo / sandbox fuera de uso, Containerlab `propuesta_ha` FRR+iptables+AAA, Meraki
  IPsec, SoT Git, SSM, sin Tailscale/Oracle como guía de despliegue). Sección 7 conserva el
  contraste con la propuesta v1.0 (Oracle Always Free + Tailscale).
- **Por qué:** el doc seguía en el plan de agosto (Oracle/FortiGate/Tailscale) y desalineaba
  informe, demos y arquitectura real.
- **Archivos:** `02_Arquitectura_Diseno/Estrategia_Infraestructura_Virtual.docx`, `BITACORA.md`.
- **Notas:** pendiente commit/PR si Cristian lo pide. Sin secretos ni IP reales.

### 2026-11-13 ~22:35 — R2: documentación 02_Arquitectura_Diseno alineada a PRD

- **Fase:** 7 — Testing + cierre
- **Qué:** Actualización del paquete de arquitectura: índice `README.md`; modelo de datos
  `Modelo_Datos/` (db-sot); `Documento_Diseno_Arquitectura.md` v1.2; `Esquema_AWS_v3_Estado_Actual.md`;
  apéndice en ADR-001; ADR-001-A marcada aceptada; Esquema v2 marcado histórico; README en
  `Diagramas_Red/` y `Diagramas_Flujo/`; ajuste de `Diagrama_Componentes_Software_NetEnforcer.md`
  (QA fuera de uso, `audit_events`, `SOT_HISTORY_DSN`).
- **Por qué:** carpetas vacías o docs de ago-2026 (Tailscale/t3/QA activo) desalineados con el
  lab PRD y la revisión de db-sot del mismo día.
- **Archivos:** bajo `02_Arquitectura_Diseno/` (varios `.md`), `BITACORA.md`.
- **Notas:** PNG/SVG de componentes no regenerados. Sin secretos ni IP reales. Pendiente PR.

### 2026-11-13 ~22:40 — R2: entregables arquitectura en Word + imágenes

- **Fase:** 7 — Testing + cierre
- **Qué:** Generación de entregables usables para Informe/defensa (no solo Markdown):
  `Documento_Diseno_Arquitectura.docx`, `Modelo_Datos/Modelo_Datos_db-sot.docx`,
  `Diagramas_Arquitectura/Esquema_AWS_Estado_Actual.docx`, `Indice_Entregables_Arquitectura.docx`;
  figuras `Vista_Despliegue_PRD.jpg` y `Vista_Modelo_Datos_db-sot.jpg` embebidas en los Word.
  README de la carpeta apunta a Word/imágenes como formato canónico de entrega.
- **Por qué:** el equipo indicó que la información «así como se muestra» en MD no sirve;
  necesitan Word o imágenes.
- **Archivos:** bajo `02_Arquitectura_Diseno/` (docx + jpg), `README.md`, `BITACORA.md`.
- **Notas:** sin secretos. Pendiente PR.

### 2026-11-13 ~22:45 — R2: carpeta Defensa_Final poblada (AVA / 19-11 / 03-12)

- **Fase:** 7 — Testing + cierre
- **Qué:** Se llena `08_Presentaciones/Defensa_Final/` (antes solo `.gitkeep`): checklist AVA,
  guiones Word (video 4 min, presentación 19/11, defensa 03/12), estructura PPTX, slides HTML
  `NetEnforcer_Presentacion_Defensa.html` y `media/` con figuras de arquitectura/topología.
- **Por qué:** carpeta vacía y fechas adelantadas (Msg 65): entrega 16/11, nota 19/11, comisión 03/12.
- **Archivos:** bajo `08_Presentaciones/Defensa_Final/`, `BITACORA.md`.
- **Notas:** sin PPTX binario ni video embebido aún (lo arma el equipo / R4). Sin secretos.

### 2026-11-13 ~22:50 — R2: 08_Presentaciones toda en Word visible

- **Fase:** 7 — Testing + cierre
- **Qué:** Paquete de trabajo visible en toda `08_Presentaciones/`: índice raíz
  `00_Indice_Presentaciones.docx`; en Defensa_Final `00_ABRIR_AQUI_Indice.docx` +
  `Presentacion_NetEnforcer_Completa.docx` (~3,3 MB, 12 secciones con figuras embebidas);
  Avance_1 y Avance_2 convertidos a Word (histórico ago-2026).
- **Por qué:** el equipo necesita documentos abribles para trabajar (no MD/HTML).
- **Archivos:** bajo `08_Presentaciones/` (varios `.docx`), `BITACORA.md`.
- **Notas:** sin secretos. Pendiente PR / PPTX oficial si AVA lo exige.

### 2026-11-16 ~06:10 — R2: Informe v20 + diagrama NOC HTML/JS + lámina 13

- **Fase:** 7 — Testing + cierre
- **Qué:** Informe Final **v20** desde v19 (Msgs 73/76): párrafo §1.14 de Cristian
  (~146 palabras, 3ª persona); Tabla 15 Rol 2 confirmada **12×17 = 204 h-h** (sin amarillo);
  Figuras 8 y 9 («Cómo funciona» y componentes) en Desarrollo; renumeración de figuras
  posteriores. Diagrama de componentes corregido (NOC HTML+JS · nginx · HTTPS · MFA, no React);
  `PROMPT_MAESTRO.md` alineado. Lámina 13 del PPTX Etapa 3 con el diagrama «Cómo funciona».
  Mensajes 66, 67, 73 y 76 → `leído`; aviso a Giovanni (Msg 97).
- **Por qué:** plazo AVA lunes 16/11 (integración R4 a las 12:00 / envío 20:00).
- **Archivos:**
  `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v20_borrador.docx`
  (reemplaza v19), `Presentacion_Etapa3_NetEnforcer_v2_por_roles.pptx`,
  `02_Arquitectura_Diseno/Diagramas_Arquitectura/Diagrama_Componentes_Software_NetEnforcer.{svg,png,md}`,
  `09_Planificacion/PROMPT_MAESTRO.md`, buzones R2/R4, `BITACORA.md`.
- **Notas:** control de cambios en el Informe. Coordinar con Isidora si ella también edita el PPTX.
  Sin secretos.

### 2026-11-16 ~07:00 — R2: párrafo 1.14 mejorado + respuesta Msgs 66/67/73/76

- **Fase:** 7 — Testing + cierre
- **Qué:** Actualización del Informe **v20**: párrafo §1.14 de Rol 2 reescrito (~174 palabras;
  Análisis de Sistemas + CCNA + proyección NetDevOps/DevNet/AWS); amarillo de Tabla 15 Rol 2
  quitado. Mensaje **98** a Giovanni respondiendo 66/67/73/76; esos mensajes pasan a
  `respondido`. Commit adicional en PR #308.
- **Por qué:** contrastar el Word con los mensajes y dejar respuesta formal antes del envío AVA.
- **Archivos:** Informe v20, `Giovanni_R4.md`, `Cristian_R2.md`, `BITACORA.md`.
- **Notas:** numeración de figuras posteriores: Gio debe refrescar índice (F9) al integrar.
  Sin secretos.

### 2026-11-16 — R1: actas de reunión 15 a 17

- **Fase:** 7 — Testing + cierre
- **Qué:** actas n.º 15 (05-11), 16 (12-11, con los acuerdos con el docente) y 17 (15-11, revisión
  del Informe Final) en `01_Documentacion/Actas_Reuniones/`, en `.odt` con el mismo formato de la
  n.º 14 y en `.jpg`. Cada una indica que se elaboró el 16-11-2026 a partir de la bitácora, de los
  mensajes del equipo y del historial del repositorio.
- **Por qué:** registro de las reuniones del equipo en Monitoreo y control posteriores al acta n.º 14
  (03-11).
- **Archivos:** `01_Documentacion/Actas_Reuniones/ACTA_REUNION_TRABAJO_{15,16,17}.{odt,jpg}`,
  `BITACORA.md`.
- **Notas:** solo reuniones registradas en la bitácora y los mensajes. Hora de las tres reuniones
  supuesta de 19:00 a 20:00 (la del 15-11 no quedó registrada); asistentes, citación y presidente
  como en las actas anteriores; R4 (dueño de las actas) puede corregirlos.

### 2026-11-16 16:30 — R4: mensaje 99 a R2 (`mantenimientos.yaml` en `prd/sot`) y mensajes 96–98 leídos

- **Fase:** 7 — Testing + cierre
- **Qué:** Mensaje **99** a Cristian (R2), con copia a Isidora (R3): la sincronización de la fuente de
  verdad (SoT = Source of Truth) desde `prd/sot` con `rsync --delete` borra `mantenimientos.yaml` en
  el Laboratorio Productivo (PRD = `netenforcer-lab`); tres alternativas (A: archivo vacío en
  `prd/sot` por PR; B: dejar la ruta actual fuera de la SoT; C: excluirlo del `rsync`). Mensajes 96
  (Isidora) y 97 y 98 (Cristian) pasan a `leído`.
- **Por qué:** dejar las ventanas de mantenimiento del Objetivo Específico 4 (OE4) versionadas en Git
  (GitOps); la rama `prd/sot` y su sincronización son del motor (R2).
- **Archivos:** `Cristian_R2.md`, `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** prueba «equipo fuera del ticket» del OE4 en PRD (16:17): ventana `CHG-PRUEBA-02` solo
  para r1 y drift en fwa → aviso por Telegram (DR-1116-005); la ventana se devolvió a `[]` a las
  16:20. Sin secretos.

### 2026-11-16 ~17:00 — R2: opción A OE4 — `mantenimientos.yaml` en `prd/sot` (PR #311)

- **Fase:** 7 — Testing + cierre
- **Qué:** Decisión **A** del Mensaje 99 (Giovanni): PR **#311** agrega
  `04_Source_of_Truth/mantenimientos.yaml` vacío (`[]`) a `prd/sot` para que el sync con
  `rsync --delete` no borre las ventanas. Mensaje **99** a Giovanni y **76** a Isidora
  (apuntar `MAINTENANCE_FILE` a la SoT tras el merge). Msg 99 de R2 pasa a `respondido`.
  Instancia `netenforcer-lab` encendida para aplicar después (con aviso WA).
- **Por qué:** GitOps — ventanas de mantenimiento versionadas; alinea OE4 con la SoT única.
- **Archivos:** `04_Source_of_Truth/mantenimientos.yaml` (rama `prd/sot` vía #311),
  `Giovanni_R4.md`, `Isidora_R3.md`, `Cristian_R2.md`, `BITACORA.md`.
- **Notas:** no se tocó el `.env` de PRD aún; coordinar con Isi. Sin secretos.

### 2026-11-16 17:10 — R4: Acta de Constitución firmada y mensaje 100 a R1

- **Fase:** 7 — Testing + cierre
- **Qué:** Acta de Constitución del proyecto con las dos firmas en
  `01_Documentacion/Anteproyecto/Acta_Constitucion_NetEnforcer_AFPUNO_firmada.pdf`: páginas 1 y 2
  con el texto del Acta y página 3 con el escaneo original firmado por el patrocinador, Giuliano de
  la Rosa Vergara (AFP UNO), más la firma de Giovanni Borzone como Líder de Proyecto. La firma del
  patrocinador no se trasladó al Word: queda en el papel que firmó. Mensaje **100** a Constanza (R1)
  con la ubicación del archivo y el pedido de integrarla al Informe Final.
- **Por qué:** cerrar el pendiente de la firma del Acta (sección 3.5 del tablero de R4) e integrarla
  al Informe Final.
- **Archivos:** `Acta_Constitucion_NetEnforcer_AFPUNO_firmada.pdf`, `Constanza_R1.md`, `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-16 ~17:15 — R2: `MAINTENANCE_FILE` en PRD apunta a la SoT + sync OK

- **Fase:** 7 — Testing + cierre
- **Qué:** En `netenforcer-lab`, tras aviso por WhatsApp: `MAINTENANCE_FILE` pasa a
  `/opt/netenforcer/app/04_Source_of_Truth/mantenimientos.yaml`; se corre
  `sync-sot-github-ec2.sh` (rama `prd/sot`); el YAML queda en disco con `[]`; se reinicia
  `netenforcer-api` (active).
- **Por qué:** cerrar la opción A del Msg 99 — un solo archivo versionado (GitOps), sin la copia
  fuera de la SoT.
- **Archivos:** `.env` de PRD (solo esa variable; no en Git); SoT en disco vía sync.
- **Notas:** backup local del `.env` en la EC2 (`.env.bak-maint-*`). Lab sigue encendida. Sin
  secretos.

### 2026-11-16 ~17:20 — R2: mensajes a Gio e Isi (OE4 aplicado en PRD)

- **Fase:** 7 — Testing + cierre
- **Qué:** Mensaje **100** a Giovanni y **77** a Isidora: `MAINTENANCE_FILE` ya apunta a la SoT,
  sync `prd/sot` OK, API reiniciada; Isi no debe tocar el `.env`.
- **Por qué:** avisar formalmente el cierre operativo de la opción A (Msg 99).
- **Archivos:** `Giovanni_R4.md`, `Isidora_R3.md`, `BITACORA.md`.
- **Notas:** sin secretos. Lab sigue encendida.

### 2026-11-16 ~17:45 — R2: Documento de Anexos v3 (docx + pdf)

- **Fase:** 7 — Testing + cierre
- **Qué:** se suben al repo el Documento de Anexos **v3** en Word y PDF
  (`Documento_Anexos_NetEnforcer_AFPUNO_v3.docx` / `.pdf`) en
  `01_Documentacion/Informe_Final/`. Se mantienen las v2 previas.
- **Por qué:** versión actualizada de anexos para el envío AVA / cierre Etapa 2.
- **Archivos:** `Documento_Anexos_NetEnforcer_AFPUNO_v3.docx`,
  `Documento_Anexos_NetEnforcer_AFPUNO_v3.pdf`, `BITACORA.md`.
- **Notas:** sin secretos.
### 2026-11-16 ~18:15 — R1: Anexos v4 (Anexo J actas y Anexo K Acta de Constitución) e Informe v21 (Msg 100)

- **Fase:** 7 — Testing + cierre
- **Qué:** Documento de Anexos v4, hecho sobre la v3 de R2 (Word con control de cambios a nombre de
  «Constanza (R1)» y PDF en vista final):
  - **Anexo J. Actas de reunión del equipo:** las 17 actas (21-08 al 15-11-2026), una por página,
    cada una con su fecha, su tema y 1 o 2 líneas sobre lo que se abordó.
  - **Anexo K. Acta de Constitución del proyecto:** las 3 páginas del acta firmada que subió R4
    (`01_Documentacion/Anteproyecto/Acta_Constitucion_NetEnforcer_AFPUNO_firmada.pdf`).
  - Filas J y K en la tabla índice, con vínculo a cada anexo; se redujo el espacio sobre el título
    para que el índice siga cabiendo en la página 1. Los ajustes de formato de R2 en la v3 se mantienen.

  Informe Final v21 (desde la v20, con control de cambios): «(Anexo K)» en la fase de Iniciación de
  la metodología, frase sobre el acta firmada en el párrafo del hito M1 de la Carta Gantt, y Anexos
  J y K en la lista de ANEXOS. Mensaje 100 de R4 marcado como leído.
- **Por qué:** pedido de R4 (Msg 100) de integrar el Acta de Constitución firmada al Informe antes
  del envío de hoy, y dejar las actas de reunión como evidencia de la gestión del proyecto.
- **Archivos:** `Documento_Anexos_NetEnforcer_AFPUNO_v4.docx` y `.pdf` (reemplazan a la v2 y a la v3 de R2),
  `Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v21_borrador.docx` (reemplaza a la v20),
  `Constanza_R1.md`, `BITACORA.md`.
- **Notas:** sin secretos. La página 3 del Acta de Constitución trae los RUT de quienes firman, tal
  como está en el PDF de R4.

### 2026-11-16 ~18:40 — R1: Informe v22 (corrige la Figura 1 corrida en la v21)

- **Fase:** 7 — Testing + cierre
- **Qué:** se quita la frase sobre el acta firmada que la v21 agregó al párrafo del hito M1 de la
  Carta Gantt. La Figura 1 está anclada a ese párrafo en posición fija: con la línea extra, la
  imagen quedaba sobre el texto, tapaba el pie «Figura 1» y corría una línea las páginas 26 y 27.
  La referencia al Anexo K se mantiene en la fase de Iniciación de la metodología y en la lista de
  ANEXOS. Verificado en Word: las 74 páginas tienen las imágenes en la misma posición que la v20.
- **Por qué:** aviso del equipo sobre imágenes corridas en la v21.
- **Archivos:** `Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v22_borrador.docx` (reemplaza a la v21),
  `BITACORA.md`.
- **Notas:** sin secretos. Los Anexos v4 no tienen imágenes corridas respecto de la v3 de R2.

### 2026-11-16 ~21:45 — R3: Isidora redacta el Manual de usuario del NOC

- **Fase:** 7 — Testing + cierre
- **Qué:** Isidora deja el manual de usuario del dashboard (entregable de R3): perfiles y permisos,
  ingreso con MFA, recorrido por las vistas, estados y gravedad, tareas paso a paso (drift,
  rollback, solicitudes y actualización de la SoT, evidencia, auditoría, usuarios), avisos de
  Telegram y ventanas de mantenimiento, problemas frecuentes, soporte por rol y glosario. El
  contenido se revisó contra el código de `main` (permisos de `auth/routes.py`, NOC y clasificación
  del motor). Mensaje 101 a R4 para que lo revise.
- **Por qué:** entregable pendiente de R3 pedido por R4 (`01_Documentacion/Manuales/` estaba sin
  manual del dashboard).
- **Archivos:** `01_Documentacion/Manuales/Manual_Usuario_NOC.md`, `Manual_Usuario_NOC.docx`,
  `img_manual_noc/` (14 capturas y `figura_01_ciclo_drift.png`, BPMN del ciclo de drift ajustado
  al sistema actual), `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** sin secretos. Capturas de PRD con el correo y la IP pública difuminados; el resto
  sale de la copia local de QA con usuarios de ejemplo.

### 2026-11-16 ~22:10 — R3: Isidora responde a Cristian por `MAINTENANCE_FILE`

- **Fase:** 7 — Testing + cierre
- **Qué:** Isidora marca como leídos los Mensajes 76 y 77 de R2 (opción A del OE4 aplicada en PRD:
  `MAINTENANCE_FILE` apunta a `mantenimientos.yaml` de la SoT) y le responde «recibido» (Mensaje 100
  en el buzón de R2).
- **Por qué:** cierre de los mensajes pendientes del buzón de R3.
- **Archivos:** `Isidora_R3.md`, `Cristian_R2.md`, `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-16 22:45 — R4: Informe v23 (OE4 cumplido, evidencias y formato) y video en SharePoint

- **Fase:** 7 — Testing + cierre
- **Qué:** Informe **v23** sobre la v22 de Constanza: el Objetivo Específico 4 (OE4) pasa a
  «Cumple (PRD)» en el Resumen, el Abstract, el ajuste de alcance, la Tabla 16, la Conclusión, las
  Conclusions, la Reflection y el Anexo I; cuatro figuras de evidencia de las pruebas del 16/11 en
  el Laboratorio Productivo (PRD); leyendas, posición de figuras y numeración corregidas (Cartas
  Gantt en línea, Figuras 8 y 9 fuera del título «Única Fuente de Verdad en Git», sin página en
  blanco, numeración 1 a 21). Se retira la v22. Video final fuera de Git (~96 MB): enlace de
  SharePoint en `01_Documentacion/Video/README.md` y `*.mp4` de esa carpeta en `.gitignore`.
  Mensajes 99 y 100 (Cristian) y 101 (Isidora) pasan a `leído`.
- **Por qué:** envío del Informe, la presentación y el video al docente para retroalimentación
  (16/11, antes de las 20:00).
- **Archivos:** `Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v23_borrador.docx`, `Video/README.md`,
  `.gitignore`, `Giovanni_R4.md`, `BITACORA.md`.
- **Notas:** pendiente de R4: revisar el Manual de usuario del NOC (Mensaje 101). Sin secretos.

### 2026-11-16 ~22:55 — R2: Mensaje 100 (Isidora) marcado como leído

- **Fase:** 7 — Testing + cierre
- **Qué:** Mensaje **100** de Isidora (acuse de recibo de la opción A / `MAINTENANCE_FILE` en SoT)
  pasa de `nuevo` a `leído` en el buzón de R2.
- **Por qué:** cierre del buzón tras el acuse.
- **Archivos:** `Cristian_R2.md`, `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-17 ~19:45 — R2: Informe Final v24 (retira v23) + aviso al equipo

- **Fase:** 7 — Testing + cierre
- **Qué:** se publica
  `Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v24_borrador.docx` y se elimina la v23. Mensajes a
  Giovanni (**102**), Isidora (**78**) y Constanza (**101**).
- **Por qué:** una sola versión activa del Informe en el repo, según la regla del equipo.
- **Archivos:** Informe v24 (add), Informe v23 (delete), `Giovanni_R4.md`, `Isidora_R3.md`,
  `Constanza_R1.md`, `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-17 ~20:30 — R1: Informe Final v25 (retira v24)

- **Fase:** 7 — Testing + cierre
- **Qué:** correcciones de Constanza sobre la v24, con control de cambios: la Carta Gantt separa
  Monitoreo y control (Figura 4) y Cierre (nueva Figura 5); se renumeran las Figuras 5 a 21
  (ahora 6 a 22) y las Tablas 16 y 17 (ahora 17 y 18), con la nueva Tabla 16 «Costo total del
  proyecto» en el índice de tablas.
- **Por qué:** una sola versión activa del Informe; la v24 queda respaldada en `Local_NoGit/`.
- **Archivos:** Informe v25 (add), Informe v24 (delete), `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-17 ~21:30 — R3: presentación v2 con metodología híbrida Waterfall + Scrum y correcciones del Mensaje 75

- **Fase:** 7 — Testing + cierre
- **Qué:** Isidora aplica a la presentación v2 la retroalimentación del profesor guía: PMBOK no es
  una metodología, sino la guía de buenas prácticas que formaliza las cinco fases; la lámina 9 pasa
  a «Metodología híbrida: Waterfall + Scrum» (fases Waterfall + sprints Scrum dentro de la
  ejecución), con notas de las láminas 9 y 10 reescritas y Royce (1970) en la bibliografía. Además,
  las correcciones del Mensaje 75 de Giovanni: lámina 1 «Etapa 2»; lámina 8 OE4 «Cumplido»;
  lámina 10 (Carta Gantt) pasa a Constanza; lámina 11 «USD 83,70 · agosto al 15 de noviembre»;
  lámina 18 «Sin fallas abiertas en producción»; lámina 20 «Los cinco objetivos cumplidos»; y
  lámina 17 con la captura del aviso de Telegram (desviación ALTA, 16/11) con el correo difuminado.
- **Por qué:** retroalimentación del docente sobre la metodología y cuadrar la presentación con el
  Informe.
- **Archivos:** `Presentacion_Etapa3_NetEnforcer_v2_por_roles.pptx`, `.ppt`, `BITACORA.md`.
- **Notas:** solo la presentación; el Informe, el guion y el video quedan para el equipo. Pendiente:
  lámina 13 con el diagrama de Cristian. Sin secretos.

### 2026-11-17 ~22:15 — R2: lámina 13 de la presentación con diagrama «Cómo funciona»

- **Fase:** 7 — Testing + cierre
- **Qué:** en `Presentacion_Etapa3_NetEnforcer_v2_por_roles` (pptx + ppt) se centra y agranda el
  diagrama del motor en la lámina 13; notas alineadas al guion (1:15). Mensaje **79** a Isidora.
  No se tocaron otras láminas.
- **Por qué:** pedido de Isi tras PR #325; la lámina tenía título/expositor pero el diagrama no
  se veía usable en proyección.
- **Archivos:** `01_Documentacion/Informes_Etapas/Presentacion_Etapa3_NetEnforcer_v2_por_roles.pptx`,
  `.ppt`, `Isidora_R3.md`, `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-17 ~22:20 — R2: respaldo WIP a GitHub + Msg 80 a Isidora

- **Fase:** 7 — Testing + cierre
- **Qué:** se sube el trabajo local pendiente (arquitectura Word/diagramas, `08_Presentaciones`
  Defensa_Final y avances, `capturas_r2/`) y el `.ppt` re-guardado. Mensaje **80** a Isidora:
  respuesta explícita a su pedido WA de la lámina 13 (archivo libre; PR #326).
- **Por qué:** dejar respaldo en GitHub del WIP de R2 y cerrar el hilo con Isi en el buzón.
- **Archivos:** `02_Arquitectura_Diseno/**` (nuevos), `08_Presentaciones/**` (nuevos),
  `01_Documentacion/Informe_Final/capturas_r2/`, presentación `.ppt`, `Isidora_R3.md`, `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-17 ~22:55 — R2: diagrama Cómo funciona con Alertas OE4 + lámina 13

- **Fase:** 7 — Testing + cierre
- **Qué:** se actualiza `NetEnforcer_Diagrama_Comision_16x9` (SVG/PNG): Alertas = Telegram +
  ventanas de mantenimiento (línea continua); leyenda sin «fase futura». Se reemplaza la imagen
  en la lámina 13 (pptx/ppt) y en `capturas_r2/` / `Defensa_Final/media/`. Mensaje **81** a
  Isidora.
- **Por qué:** OE4 ya está Cumplido en la presentación; el diagrama no podía seguir como
  «fase futura».
- **Archivos:** `NetEnforcer_Diagrama_Comision_16x9.svg/.png`, presentación Etapa 3 pptx/ppt,
  copias en capturas/media, `Isidora_R3.md`, `BITACORA.md`.
- **Notas:** Figuras 9/10 del Informe (intercambiadas) quedan pendientes. Sin secretos.

### 2026-11-17 ~23:10 — R2: Informe v26 — Figuras 8/9 OE4 y orden corregido

- **Fase:** 7 — Testing + cierre
- **Qué:** se actualiza el Diagrama de Componentes (SVG/PNG) con `alertas/` = Telegram +
  ventanas de mantenimiento (OE4, línea continua; sin «previsto»). En el Informe Completo
  Etapa 2 se pasa de v25 a **v26**: Figura 8 = Cómo funciona (OE4) y Figura 9 = Componentes
  (OE4); en v25 las imágenes estaban intercambiadas respecto a los pies de figura. Se
  actualizan también las copias en `capturas_r2/` y `Defensa_Final/media/`. Mensaje **82**
  a Isidora.
- **Por qué:** OE4 ya está implementado; el Informe no puede mostrar Alertas como fase futura
  ni con las Figuras 8/9 cruzadas.
- **Archivos:** Informe v26 (add), Informe v25 (delete), diagramas Componentes/Cómo funciona,
  capturas/media, `Isidora_R3.md`, `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-18 ~00:10 — R3: presentación v3 OFICIAL (estilo Illustrator)

- **Fase:** 7 — Testing + cierre
- **Qué:** Isidora sube `Presentacion_Etapa2_NetEnforcer_v3_OFICIAL.pptx` como presentación
  oficial de la Etapa 2. Mismo contenido que la v2 por roles, rediseñado con su estilo de
  Illustrator: fondo negro, verde #1DA698, portadillas 01 a 08 (Problemática, Conceptos,
  Objetivos, Metodología, Tiempo, Costo, NetEnforcer, Conclusión) y logo Duoc UC como marca
  de agua. Incluye la metodología híbrida Waterfall + Scrum, las correcciones del Mensaje 75,
  el diagrama «Cómo funciona» corregido por Cristian (PR #328, Alertas OE4 implementadas),
  la lámina del NOC con Inicio → Topología en vivo → Detalle, el logo de NetEnforcer en
  Resultados y la captura de Telegram con el correo difuminado. 27 láminas.
- **Por qué:** dejar una versión oficial para la defensa con el diseño acordado por R3.
- **Archivos:** `Presentacion_Etapa2_NetEnforcer_v3_OFICIAL.pptx` (add),
  `Presentacion_Etapa3_NetEnforcer_v2_por_roles.pptx` y `.ppt` (delete), `BITACORA.md`.
- **Notas:** una sola versión activa: se retira la v2 por roles (con la lámina 13 de Cristian);
  Isidora guarda un respaldo local en `Local_NoGit/` por si hay que volver a ella, y además
  queda en el historial de Git. La lámina 2 («FRASE») queda en pausa hasta que el equipo
  acuerde la frase; falta insertar el video en la lámina 22. Sin secretos.

### 2026-11-18 ~00:40 — R3: presentación v4 OFICIAL (lámina 22 para el video)

- **Fase:** 7 — Testing + cierre
- **Qué:** Isidora sube `Presentacion_Etapa2_NetEnforcer_v4_OFICIAL.pptx`. Único cambio respecto
  a la v3: la lámina 22 («Demostración: NetEnforcer funcionando», sin «(video, 4 minutos)»)
  tiene un recuadro de video más grande (8,8 × 4,95 pulgadas, 16:9) y «Lo que verán» en una
  columna angosta a la derecha. Se retira la v3 OFICIAL (una sola versión activa).
- **Por qué:** que el video se vea más grande en la defensa.
- **Archivos:** `Presentacion_Etapa2_NetEnforcer_v4_OFICIAL.pptx` (add),
  `Presentacion_Etapa2_NetEnforcer_v3_OFICIAL.pptx` (delete), `BITACORA.md`.
- **Notas:** la copia con el video incrustado (~103 MB, supera el límite de GitHub) la sube
  Isidora a SharePoint; no va en Git. Respaldo local de la v3 en `Local_NoGit/`. Sin secretos.

### 2026-11-18 ~00:45 — R4: revisión completa del Informe (v26 de Giovanni) y Mensaje 102 a Constanza

- **Fase:** 7 — Testing + cierre
- **Qué:** Giovanni revisa completo el Informe v25 (texto, tablas, 22 figuras y referencias): acepta
  los cambios marcados de Cristian y Constanza (aritmética de la Tabla 16 verificada) y aplica las
  correcciones del docente que le corresponden (metodología híbrida Waterfall + Scrum, autor del
  registro de control de cambios) más un orden general: referencias a figuras renumeradas, Figuras
  9 y 10 en su lugar, certificado de Let's Encrypt, glosario (12 siglas nuevas), páginas en blanco,
  imágenes dentro del margen, cita de NetBox, Rollback L2 y Anexo A con `prd/sot`. Integra los
  diagramas de alertas del OE4 (Objetivo Específico 4) de Cristian (PR = Pull Request #328 y
  #329). La versión resultante es la **v26** que Giovanni avisó al equipo y comparte por WhatsApp;
  la v26 que Cristian subió en paralelo (PR #329) queda en el repositorio hasta que él la resuelva.
  Mensaje **102** a Constanza: Figuras 4 y 5 de la Carta Gantt y nombre del hito de cierre (plazo:
  18/11, 12:00).
- **Por qué:** retroalimentación del docente del 17/11 para la presentación con nota del 19/11.
- **Archivos:** `Constanza_R1.md`, `BITACORA.md`.
- **Notas:** el Informe no se sube en esta PR. Sin secretos.

### 2026-11-18 ~12:00 — R1: Informe Final v27 (retira v26)

- **Fase:** 7 — Testing + cierre
- **Qué:** respuesta al Mensaje 102 de R4, con control de cambios: la Carta Gantt de Monitoreo y
  control y de Cierre queda en una sola Figura 4 (18,5 × 9,4 cm, con cabecera de fechas, al 100 % y
  sin los botones de TeamWork); se eliminan la Figura 5 anterior y los dos párrafos con errores
  («PMBOOK», «pre-comision»); se actualiza el índice de figuras.
- **Base:** la v26 que está en el repositorio (PR #329). No se encontró en el WhatsApp otro archivo
  v26; si la v26 de R4 con las correcciones del docente existe, hay que integrarla sobre esta v27.
- **Por qué:** una sola versión activa del Informe; la v26 queda respaldada en `Local_NoGit/`.
- **Archivos:** Informe v27 (add), Informe v26 (delete), `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-18 ~13:20 — R2: Informe Final v28 (base R4 + Gantt v27)

- **Fase:** 7 — Testing + cierre
- **Qué:** se unifica el Informe: base = v26 de Giovanni (correcciones del docente, metodología
  híbrida Waterfall + Scrum, OE4, orden general; 0 marcas de revisión) + Carta Gantt unificada de
  Constanza (Figura 4 = monitoreo y control + cierre; 21 figuras; referencias alineadas). Se retira
  la v27 del repo. Mensajes **103** a Constanza, **83** a Isidora y **103** a Giovanni.
- **Por qué:** la v27 partió de la v26 del repo (#329) y no incluía la revisión completa de R4; la
  v26 de Gio existía fuera del repo (`v26_R4_borrador.docx`).
- **Archivos:** Informe v28 (add), Informe v27 (delete), buzones, `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-19 ~01:39 — R4: Informe Final v29 y Documento de Anexos v5 (versiones finales)

- **Fase:** 7 — Testing + cierre
- **Qué:** revisión completa de la v28 contra la v26 de Giovanni y la v27 de Constanza, y versión
  integrada **v29**: 4 referencias a figuras en las Tablas 13 y 18 renumeradas; Figura 4 dentro del
  margen, con su proporción y sin salto de página forzado; Figuras 8 y 9 de nuevo en alta
  resolución; Figuras 1 y 2 con las recapturas de Constanza; párrafo y pie de la Figura 4; fila 5
  del control de cambios; glosario (Kanban, PRINCE2, XP, GTSM con TTL, orden de Pipeline). Tabla 16
  con sueldos de referencia de fuentes formales (Mi Futuro del Ministerio de Educación y Guía
  Salarial 2027 de Robert Half): total del proyecto de CLP 9.374.461 a CLP 12.325.305 (USD
  12.310,90), IVA incluido; salen de la bibliografía Indeed, Chiletrabajos y Portal Innova.
  **Anexos v5**: 141 cambios marcados aceptados (Anexos C, G, I, J y K) y Anexo I actualizado a
  «Diseño e implementación del OE4», con la sección I.6 de resultados en PRD del 16-11.
- **Por qué:** la v28 tenía referencias desfasadas y una figura fuera del margen; las fuentes de
  sueldos no eran formales; el Anexo I contradecía al Informe (OE4 implementado el 16-11).
- **Archivos:** Informe v29 (.docx y .pdf, add), Informe v28 (delete), Anexos v5 (.docx y .pdf,
  add), Anexos v4 (.docx y .pdf, delete), `Cristian_R2.md`, `Constanza_R1.md`, `Isidora_R3.md`,
  `Giovanni_R4.md`, `BITACORA.md`.
- **Mensajes:** 101 a Cristian (cambios y su justificación), 104 a Constanza (sus figuras
  integradas y cómo mejorar la topología) y 84 a Isidora (cinco ajustes de la presentación);
  mensajes 102 y 103 de Giovanni leídos.
- **Notas:** la presentación con el video (103 MB) queda fuera de Git (GitHub no acepta archivos de
  más de 100 MB). Sin secretos.

### 2026-11-19 ~06:52 — R2: Mensaje 101 de Gio marcado como leído

- **Fase:** 7 — Testing + cierre
- **Qué:** en el buzón R2, el Mensaje **101** de Giovanni (Informe v29 / Anexos v5) pasa de
  `nuevo` a `leído`.
- **Por qué:** Cristian lo revisó.
- **Archivos:** `Cristian_R2.md`, `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-19 ~11:45 — R3: presentación v5 OFICIAL y respuestas a los Mensajes 78 a 84

- **Fase:** 7 — Testing + cierre
- **Qué:** presentación Etapa 2 **v5 OFICIAL** con los ajustes del Mensaje 84 de Giovanni (PR #338,
  fusionada): se quita la lámina FRASE (26 láminas), fotos de los integrantes, costo total de la
  Tabla 16 del Informe v29 (CLP 12.325.305 / USD 12.310,90), Figura 5 en la lámina de topología y
  Royce (1970) fuera de la bibliografía; se retira la v4. En el buzón R3 los Mensajes **78 a 84**
  pasan a `leído`. Respuestas: **104** a Giovanni, **102** a Cristian y **105** a Constanza (la
  lámina de costos queda a su cargo).
- **Por qué:** revisión de Giovanni contra el Informe v29 antes de la presentación del 19-11.
- **Archivos:** `Isidora_R3.md`, `Giovanni_R4.md`, `Cristian_R2.md`, `Constanza_R1.md`,
  `BITACORA.md`.
- **Notas:** la versión con video (105 MB) va por SharePoint, fuera de Git. Sin secretos.

### 2026-11-20 ~17:06 — R2: Mensaje 102 de Isidora marcado como leído

- **Fase:** 7 — Testing + cierre
- **Qué:** en el buzón R2, el Mensaje **102** de Isidora (lámina 13 / diagrama OE4 en
  presentación v5) pasa de `nuevo` a `leído`.
- **Por qué:** Cristian lo revisó.
- **Archivos:** `Cristian_R2.md`, `BITACORA.md`.
- **Notas:** sin secretos.

### 2026-11-26 — R4: documentación final oficial en Git

- **Fase:** 7 — Testing + cierre
- **Qué:** se agrega `01_Documentacion/DOCUMENTACION_FINAL/` con las versiones oficiales:
  Informe Completo v31, Documento de Anexos v5 y Registro de Auditorías v2 (Word y PDF),
  presentación Etapa 2 v9 OFICIAL sin video y el video final (`6- VIDEO DASHBOARD.mp4`,
  95,8 MB). La presentación con video (99,1 MB) queda fuera de Git (`*_con_video.pptx`
  en `.gitignore`). Se retiran de `01_Documentacion/Informe_Final/` el Informe v29, los
  Anexos v5 y el Registro de Auditorías v1 (quedan en el historial de Git). Se actualiza el
  README de `01_Documentacion/Video/`.
- **Por qué:** que todo el equipo tenga los documentos finales y su historial en el
  repositorio, de cara a la defensa del 03-12, con una sola versión vigente de cada uno.
- **Archivos:** `01_Documentacion/DOCUMENTACION_FINAL/` (8 archivos),
  `01_Documentacion/Informe_Final/` (6 retirados), `.gitignore`,
  `01_Documentacion/Video/README.md`, `BITACORA.md`.
- **Notas:** el video vuelve a Git por decisión de Giovanni (antes iba solo por
  SharePoint). Sin secretos (revisados los textos de los documentos).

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
