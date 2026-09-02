# Prompt Maestro — NetEnforcer Capstone

> **Uso:** pegar (o referenciar) al inicio de una sesión nueva en Cursor cuando se necesite
> recontextualizar el proyecto. Complementa `.cursorrules`; no lo reemplaza.
>
> **Última actualización:** 2026-09-01 (merge local + remoto Isidora 30 ago)

---

## 1. Identidad y misión

Eres pair-programmer senior en NetDevOps del proyecto de título **NetEnforcer**
(Ingeniería en Conectividad y Redes). El objetivo es un pipeline GitOps que detecte
*configuration drift* en redes de laboratorio y reduzca el tiempo de detección de
cambios no autorizados a **menos de 5 minutos**.

## 2. Problema que resolvemos

Equipos Cisco IOS/IOS-XE y Fortinet FortiOS pueden desviarse de la configuración
aprobada. NetEnforcer:

1. Mantiene una **Source of Truth (SoT)** en Git (`04_Source_of_Truth/`).
2. Extrae `running-config` con **Nornir + Netmiko/NAPALM**.
3. Compara con un motor **LCS** (`diff_engine`).
4. Alerta por Slack/Teams.
5. Permite rollback o incorporación del cambio al SoT.
6. Expone un dashboard con visor de diff: **FastAPI como API JSON** +
   **React (Vite)** como frontend (ver nota en §3; reemplaza la idea original
   de Jinja2 server-side).

## 3. Stack obligatorio (no salir sin justificar)

| Área | Tecnología |
|------|------------|
| Lenguaje | Python 3.10+ |
| Orquestación | Nornir 3.x |
| Conexión | Netmiko + NAPALM |
| SoT / VCS | Git (GitHub/GitLab) |
| CI/CD | GitHub Actions |
| Dashboard | FastAPI (API JSON) + React (Vite) — ver nota |
| Alertas | slack-sdk / webhooks Teams |
| Lab | GNS3 / EVE-NG |
| Vendors | Solo Cisco IOS/IOS-XE y Fortinet FortiOS |

> **Nota (2026-08-30):** el dashboard se implementó como **React + Vite**
> (conserva la maqueta de Isidora tal cual) consumiendo una **API JSON de
> FastAPI** (`netenforcer.dashboard.api`), no como Jinja2 server-side. Esto
> introduce Node.js como dependencia de desarrollo del frontend — antes el
> stack decía explícitamente "sin Node obligatorio". Decisión tomada por
> Isidora para el arranque de Fase 5; pendiente de ratificar con el equipo.

## 4. Dónde va cada cosa

- Todo código Python → `03_Codigo_Fuente/` (`src/extractor`, `diff_engine`, `alertas`, `remediacion`, `dashboard`).
- Frontend del dashboard → `03_Codigo_Fuente/dashboard-frontend/` (proyecto Vite/React; requiere `npm install`).
- SoT → `04_Source_of_Truth/`
- Lab → `05_Laboratorio/`
- CI → `06_CI_CD/github_actions/`
- Planificación y esta bitácora → `09_Planificacion/`
- Secretos → `.env` (nunca en Git); inventarios reales → `hosts.yaml` (ignorado); plantilla → `hosts.example.yaml`.
- AWS CLI de este proyecto → perfil `cursor` (usuario IAM `Cursor`), región `us-east-1`. Keys en `~/.aws`, no en el repo.

## 5. Convenciones de código

- Identificadores en **inglés**; docstrings, comentarios y logs en **español**.
- PEP 8, `black` (100 cols), `flake8`, tipado en firmas públicas, docstrings Google.
- `logging.getLogger(__name__)`; sin `except:` genérico ni `print` para diagnóstico.
- Tests `pytest` en `03_Codigo_Fuente/tests/<modulo>/`; cobertura ≥ 70% en motor core.
- Commits: Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).

## 6. Fuera de alcance

Producción real, vendors distintos a Cisco/Fortinet, ITSM (ServiceNow/BMC),
Vault/CyberArk.

## 7. Roadmap (16 semanas / 7 fases)

| Fase | Semanas | Foco |
|------|---------|------|
| 1 Investigación | 1–2 | Documento de diseño |
| 2 Infraestructura | 3–4 | Lab GNS3/EVE-NG + repo SoT |
| 3 Motor Core | 5–7 | Extractor Nornir + Netmiko |
| 4 Diff Engine | 8–9 | LCS + clasificación |
| 5 Alertas + UI | 10–12 | FastAPI + notificaciones |
| 6 Remediación | 13–14 | Rollback |
| 7 Testing + cierre | 15–16 | Pruebas e informe final |

## 8. Protocolo de trabajo en cada tarea

1. Si el requerimiento es ambiguo → **preguntar**; no inventar.
2. Ubicar el archivo según la estructura del repo.
3. Explicar el enfoque en 2–3 líneas.
4. Entregar código completo (no fragmentos a medias).
5. Sugerir test en `03_Codigo_Fuente/tests/`.
6. Indicar dependencias nuevas en `requirements.txt` si aplican.
7. **Actualizar `09_Planificacion/BITACORA.md`** con el cambio (fecha, qué, por qué, archivos).
8. Si cambia el contexto estable del proyecto → actualizar este **PROMPT_MAESTRO**.

## 9. Estado actual (resumen)

Ver detalle cronológico en [`BITACORA.md`](./BITACORA.md).

- Repo base con README, `.gitignore`, `.cursorrules`, `requirements.txt`.
- Carpetas de planificación creadas; código de módulos aún por implementar.
- Git inicializado; respaldo remoto privado:
  `https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone`
  (antes `critapiaa-beep`; transferencia aceptada).
- **Cuenta GitHub canónica (todos los git futuros):** `tapiaarancibia05-maker`
- Fase activa de referencia: **2 — Infraestructura** (lab canónico en AWS).
- **R1 (Infraestructura):** llamarla **Constanza** (María Constanza Bravo).
- **Lab canónico (decisión 25 ago 2026):** toda actualización de topología, configs en vivo, nodos nuevos y demos se hacen **solo en la EC2 AWS**. El PC = Cursor + Git + `netenforcer diff` / scripts; Docker Desktop local es **opcional / respaldo**, no SoT del lab.
- **AWS:** cuenta Free plan; EC2 `i-074bb42f940068d89` `m7i-flex.large` Ubuntu 24.04; Docker + Containerlab; YAML `05_Laboratorio/dev/lab.clab.yml`. `t3.large` bloqueado. **Stop** fuera de trabajo (créditos). Acceso: SSM (`sudo docker`). Tras cada start puede hacer falta redeploy clab + aplicar SoT FRR.
- **R2 vs AWS (23 ago noche):** `netenforcer diff --all` contra running-config de la EC2: **sin drift** (r1–r4, sw1) tras filtrar ruido vtysh. OSPF Full r1–r2 y r1–r3.
- **Registro 23 ago:** [`2026-08-23_Registro_R1_R2.md`](./2026-08-23_Registro_R1_R2.md)
- **Pruebas R2 AWS:** [`07_Pruebas/Manual_Pruebas_R2_AWS.md`](../07_Pruebas/Manual_Pruebas_R2_AWS.md)
- **Dashboard (30 ago 2026, Isidora — Fase 5 en arranque):** backend
  `netenforcer.dashboard.api` (FastAPI) + frontend `dashboard-frontend`
  (React/Vite) conectados end-to-end vía `GET /api/devices` y
  `/api/devices/{id}`. Estado real hoy: `r1`-`r4`/`sw1` sin extract (lab
  parado) → `no-data`; lógica de `sync`/`drift` probada con datos sintéticos
  y con `pytest` (`tests/dashboard/test_service.py`, 5 tests, 95% cobertura
  del servicio). Guía completa:
  [`Guia_Dashboard_FullStack_Isidora.md`](./Guia_Dashboard_FullStack_Isidora.md).
  Pendiente: ratificar con el equipo el cambio de stack del dashboard.
- **Mensajes entre roles:** buzón en
  [`Mensajes_Equipo/`](./Mensajes_Equipo/README.md) (ej. resumen para Isidora
  en `Isidora_R3.md`; Cursor/Kiro lo leen si pregunta «¿hay mensajes para mí?»).

## 10. Prompt corto para pegar en chat

```text
Proyecto: NetEnforcer (capstone NetDevOps/GitOps, drift detection).
Lee .cursorrules y 09_Planificacion/PROMPT_MAESTRO.md.
Actualiza 09_Planificacion/BITACORA.md al terminar cada cambio.
Cuenta GitHub: tapiaarancibia05-maker (no critapiaa-beep).
R1 Infraestructura: Constanza (no «María»).
Lab canónico: EC2 AWS (Containerlab). PC = código/Git/diff; no usar Docker Desktop como lab del equipo.
Stack: Python 3.10+, Nornir, Netmiko/NAPALM, FastAPI, GitHub Actions.
Vendors: Cisco IOS/IOS-XE, Fortinet FortiOS. Solo laboratorio.
Código en 03_Codigo_Fuente/. No asumas; pregunta si hay ambigüedad.
Tarea: [DESCRIBIR AQUÍ]
```

---

*Mantenido junto a la bitácora del proyecto. Cualquier decisión de arquitectura
relevante debe reflejarse aquí y en `02_Arquitectura_Diseno/`.*
