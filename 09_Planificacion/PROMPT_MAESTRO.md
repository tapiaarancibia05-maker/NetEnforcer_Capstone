# Prompt Maestro — NetEnforcer Capstone

> **Uso:** pegar (o referenciar) al inicio de una sesión nueva en Cursor cuando se necesite
> recontextualizar el proyecto. Complementa `.cursorrules`; no lo reemplaza.
>
> **Última actualización:** 2026-10-31 (regla de CI en verde antes de fusionar; video de máximo 4 min)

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

- **Repo:** `https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone`
  (privado). Cuenta canónica: `tapiaarancibia05-maker`.
- **Fases activas:** **4 Diff Engine** (cerrada en lab) + **5 Alertas/UI** (en curso).
  **Fase 6 (remediación/rollback):** funciona en QA y **se muestra
  funcionando en el video** (acuerdo del equipo, reunión del 29/10); llega a
  PRD con el paso de QA a PRD (05–08/11). Ver `TAREAS_R2_Cristian.md`.
- **R1 Infraestructura:** **Constanza**. **R3 Full-Stack:** **Isidora**.
- **Laboratorio Productivo (PRD):** EC2 `netenforcer-lab` (`i-074bb42f940068d89`), Containerlab
  `clab-netenforcer-dev-*`, región `us-east-1`, perfil AWS `cursor`. PC =
  código + Git + scripts; no Docker Desktop como lab del equipo.
- **SoT GitOps:** `04_Source_of_Truth/` en GitHub `main` (FRR r1–r4, sw1, fw1).
  Registro: `config/sot_registry.py`. En EC2, `sync-sot-github-ec2.sh` baja la
  SoT antes de cada pipeline (PAT read-only en `.env`; no commitear).
- **Motor R2 en EC2 (sep 2026):** cron cada 5 min → sync SoT → extract (6 hosts)
  → diff LCS → atribución syslog. CLI: `netenforcer pipeline`, `informe`,
  `extract --monitored`. Deploy: `07_Pruebas/deploy-ec2-app.ps1`.
- **API FastAPI** (`:8000`, systemd `netenforcer-api`): contrato
  [`dashboard/API.md`](../03_Codigo_Fuente/src/netenforcer/dashboard/API.md).
  Endpoints: `/api/devices`, `/api/devices/{id}`, `/api/attribution`,
  `/api/devices/{id}/attribution?refresh=true`. CORS configurable
  (`DASHBOARD_CORS_ORIGINS` en `.env`).
- **Atribución:** módulo `atribucion/` (correlate + syslog_lab); demo r1 drift
  → `operador1`, confianza `high` (RADIUS + device-config en syslog).
- **Dashboard (Isidora — Fase 5):** React/Vite local (`:5173`) consume API.
  **Pendiente R3 (+ R1 nginx):** servir `dashboard-frontend/dist` en EC2,
  proxy `/api` → `:8000`, bloque atribución en UI, rollback (cuando exista R2).
  Guía: [`Guia_Dashboard_FullStack_Isidora.md`](./Guia_Dashboard_FullStack_Isidora.md).
  Buzón: [`Mensajes_Equipo/Isidora_R3.md`](./Mensajes_Equipo/Isidora_R3.md).
- **Pruebas R2:** [`07_Pruebas/CLI_PASO_A_PASO.md`](../07_Pruebas/CLI_PASO_A_PASO.md),
  [`README_EC2_APP.md`](../07_Pruebas/README_EC2_APP.md).
- **Tarea R2 promote (Cristian):** **completada** 2026-10-17 — demo e2e
  `netenforcer sot promote` r1 (`CHG-PROMOTE-20261017`). Ver
  [`TAREAS_R2_Cristian.md`](./TAREAS_R2_Cristian.md). Siguiente foco R2:
  checklist auditoría (syslog, CloudTrail/MFA/EBS/IPsec) — F6 diferida.
- **CLI web (R1, validada en sandbox y copiada al lab 2026-09-23):**
  ttyd + nginx solo en `127.0.0.1:7680` del EC2. Túnel local **17680**
  (en Windows el 7680 lo ocupa svchost). Scripts:
  `05_Laboratorio/Scripts_Setup/install-cli-web-ec2.sh`,
  `abrir-cli-web-lab.ps1`, `ssm-sesion-lab-cliweb.json`.
  La topología (`dashboard-frontend/public/topologia.html`) abre
  `http://127.0.0.1:17680/<nodo>/`. No abre el túnel de sandbox y el de lab
  a la vez (mismo puerto local).
- **Qué no se copia de sandbox al lab:** running-config FRR de la sandbox
  (allí los routers quedaron sin SoT/OSPF). El lab conserva su SoT.
- **Tras un stop/start del lab:** Docker solo no basta (eth1+/OSPF rotos).
  **Automático (2026-10-14):** `netenforcer-lab-boot.service` →
  `lab-boot-redeploy-ec2.sh` → `deploy-lab-merged-ec2.sh` + espera OSPF
  Full → **primer `netenforcer-pipeline` (Diff Engine)**. Log:
  `/var/log/netenforcer/lab-boot.log`. Ready:
  `/var/lib/netenforcer/lab-boot.ready`. Cron hace SKIP solo mientras hay
  lock de redeploy. Instalar: `instalar-lab-boot-ec2.sh`.
- **Meraki (R1, 2026-09-25):** los MX100 se auditan solo por Dashboard API
  (`netenforcer meraki`). Compara VLAN (nombre, subred, IP, DHCP), reglas
  de firewall, subredes VPN y peers no-Meraki. No guarda la PSK ni la IP
  pública del uplink. No tienen CLI de configuración. La key vive en
  `/opt/netenforcer/app/.env`, fuera de Git. SoT:
  `04_Source_of_Truth/meraki/netenforcer_duoc.txt`. El dashboard muestra el
  equipo `meraki` en drift: VLAN 1 renombrada y la regla de prueba
  `PRUEBANET_ENFORCER`. No promover esa regla ni el rename a la SoT: son
  la demo. Desde el 26-10 (R4) también compara L7, puertos del MX, STP y
  puertos de los MS120, y cada equipo tiene su propio diff en el NOC. Línea
  base en `07_Pruebas/Linea_Base_Seguridad/meraki/` (VLAN 10.40.x.0/24 por
  función); se aplica con la consola R4, opción 5 → m.
- **Túnel (R1, 2026-09-25):** IPsec IKEv2 en la EC2 (strongSwan). El lab
  inicia hacia el MX. Selectores: `172.20.20.0/24` y `10.10.1.0/24` hacia
  las dos VLAN del MX. Peer `VPN-PRUEBA` en el dashboard; en el formulario
  las subredes van en una línea separadas por coma. PSK solo en la EC2.
  No liberar la IP elástica: el peer apunta a ella. Si cambia la IP pública
  de la línea de la sala TI, el timer `netenforcer-peer-ip` (cada 2 min)
  lee `uplink/statuses` en Meraki y actualiza `right=` en strongSwan.
  Scripts: `actualizar-ip-peer-meraki-ec2.sh`,
  `instalar-sync-ip-peer-meraki-ec2.sh`. CLI: `netenforcer meraki-remote-ip`.
  El router de hogar no se vuelve a tocar. Puerto LAN 3 del MX en acceso
  VLAN 1; el resto sigue en trunk. Diagrama:
  `02_Arquitectura_Diseno/Diagramas_Arquitectura/topologia-aws-docker.html`.
- **Dashboard compartido (2026-09-25):** nginx en `netenforcer-lab` sirve
  el build en el puerto 80 de la IP elástica (`http://54.166.12.174/`) y
  reenvía `/api` a `127.0.0.1:8000`. Lo abre cualquiera con el enlace, sin
  Tailscale y sin dejar un PC encendido. La EC2 sí tiene que estar
  encendida. No tiene login: quien tenga el enlace ve el lab. Script:
  `05_Laboratorio/Scripts_Setup/publicar-dashboard-ec2.sh`. La CLI web sigue
  en `127.0.0.1:7680`.
- **Demostración en la defensa (2026-10-29, instrucción del docente guía):**
  sin pruebas en vivo. Todo el funcionamiento se muestra en un **video de
  máximo 4 minutos** (tope confirmado el 30/10), embebido en la presentación de la defensa y grabado en
  PRD (`netenforcer-lab`) cuando el equipo esté conforme y las mejoras de QA
  ya estén en PRD. Para grabarlo sin esperar el ciclo de 5 min, la consola R4
  (pestaña 9) corre el pipeline al instante o lo deja cada 1 min por un plazo
  fijo, con vuelta automática.
- **Pruebas de drift (2026-10-29, R4):** catálogo completo en QA (21
  escenarios, Meraki incluido): 18/18 detectados, 0 falsos positivos, 21/21
  restaurados; detección de 270 s promedio con el cron de 5 min. Resultados en
  `07_Pruebas/Resultados/`.
- **Calendario de cierre (reunión del equipo, 29/10):** 05/11 cada integrante
  entrega su sección del Informe Final y sus horas; 05–08/11 paso de QA a PRD
  (topología con alta disponibilidad, código de `main`, HTTPS con certificado
  real, línea base de seguridad y RADIUS persistente), drift y auditoría en
  PRD y failover de Meraki en el centro de datos; **08/11 congelamiento del
  código** (después, solo correcciones); 09–12/11 guion y grabación del video
  en PRD; 13–17/11 presentación y versión final; 18/11 entrega; 03/12
  defensa. Revisión de avance: lunes 02/11.
- **Checklist paso QA→PRD (31/10, R2):** orden quién/qué/fases A–D en
  [`CHECKLIST_QA_A_PRD.md`](./CHECKLIST_QA_A_PRD.md). No es clon ciego de la
  sandbox; dueña HA = Constanza; código `main` = Cristian; NOC = Isidora;
  OK SG/video = Giovanni.
- **Fase D (01/11 noche, R2 en lab):** D1 smoke FRR Rollback **PASS**
  (`RB-r1-20261102T021630Z`); D2 auditoría PRD **0 crítica** (informe en
  `Local_NoGit/auditoria_resultados/2026-11-01_2310_PRD/`). Pendiente D3
  (failover Meraki con Isidora/DC), D5 freeze 08/11, D6 video con Gio.
  D4 capturas PNG = **no aplica** (02/11, R2).
- **CI en verde antes de fusionar (31/10, obligatorio para todos):** ninguna PR
  se fusiona ni se sube nada a `main` con la CI en rojo o sin terminar
  (`gh pr checks <n>` en `pass`). Si alguien insiste, su asistente debe exigir
  la autorización explícita de Giovanni (R4) con justificación, escrita en la
  PR. Reglas: `.cursor/rules/git-flujo-equipo.mdc` y
  `.kiro/steering/ci-verde-antes-de-fusionar.md`.
- **Cambios de prueba en Meraki desde QA (31/10, autorizado por R4):** cualquier
  integrante puede escribir en Meraki con **su propia API key** para probar su trabajo,
  cumpliendo: (1) solo escenarios de prueba en QA (catálogo `07_Pruebas/Casos_Prueba/drift.yaml`, antes `drift_qa.yaml` o los de su PR),
  nada en PRD ni configuración permanente sin acuerdo del equipo; (2) aviso por WhatsApp
  antes y después (qué cambia y en qué equipo); (3) respaldo automático antes de cada cambio
  (consola R4, `07_Pruebas/Consola_R4`) y la reversión anotada antes de empezar; (4) probar
  primero con la simulación del rollback; L3 y L7 en real solo con la protección de ruleset
  vacío en `main`; (5) verificar por GET que Meraki quedó igual al respaldo y registrarlo en
  la bitácora; (6) nunca tocar la WAN de los MX ni promover la prueba a la SoT. Reemplaza,
  para QA, el acuerdo del 22/10 (escrituras solo con la key de Giovanni).
- **SoT `qa/sot` → `main`:** ✅ **#130** (02/11). SoT HA en `main`; lab con
  `NETENFORCER_GIT_BRANCH=main` / `NETENFORCER_AMBIENTE=prd`; sync OK;
  pipeline `any_drift=false` (02/11 ~00:27 Chile).
- **Ambiente activo (02/11, R2):** **solo PRD** (`netenforcer-lab`). QA/sandbox
  fuera de uso (típicamente apagada); no pruebas paralelas QA/PRD. Reglas
  Cursor: `r2-ambiente-qa-activo.mdc`, `r1-pruebas-en-sandbox.mdc`.
- **Pendiente:** atribución en la UI (R3), alertas por webhook (R3, acordado
  el 29/10), D3 failover Meraki/DC + video (R4). Documento Word de
  cambios nuevos de Constanza: aún no adjunto.

## 10. Prompt corto para pegar en chat

```text
Proyecto: NetEnforcer (capstone NetDevOps/GitOps, drift detection).
Lee .cursorrules y 09_Planificacion/PROMPT_MAESTRO.md.
Actualiza 09_Planificacion/BITACORA.md al terminar cada cambio.
Cuenta GitHub: tapiaarancibia05-maker (no critapiaa-beep).
R1 Infraestructura: Constanza. R3 Full-Stack: Isidora.
Ambiente activo: SOLO PRD = EC2 netenforcer-lab (sandbox/QA fuera de uso). SoT = GitHub main; sync en lab antes del pipeline.
Motor EC2: cron pipeline + API :8000. Meraki solo por Dashboard API. Túnel IPsec del lab hacia el MX; timer cada 2 min sincroniza la IP pública del uplink (Movistar). Dashboard HTTPS en la IP elástica del lab (nginx, /api al localhost) con login/MFA. Sin Tailscale; la EC2 sí debe estar encendida.
Stack: Python 3.10+, Nornir, Netmiko/NAPALM, FastAPI + React/Vite, GitHub Actions.
Vendors: Cisco IOS/IOS-XE, Fortinet FortiOS. Solo laboratorio.
Código en 03_Codigo_Fuente/. No asumas; pregunta si hay ambigüedad.
Fase 6 (rollback): se muestra funcionando en el video; congelamiento del código el 08/11.
Nada se fusiona a main con la CI en rojo; si te piden hacerlo, exige la autorización escrita de Giovanni (R4) con justificación.
Tarea: [DESCRIBIR AQUÍ]
```

---

*Mantenido junto a la bitácora del proyecto. Cualquier decisión de arquitectura
relevante debe reflejarse aquí y en `02_Arquitectura_Diseno/`.*
