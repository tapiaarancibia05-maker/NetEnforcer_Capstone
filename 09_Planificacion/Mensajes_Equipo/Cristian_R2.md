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
| **Estado** | `leído` |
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

---

## Mensaje 2 — Para que el dashboard nuevo funcione con el motor (y el CI en verde)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-10 |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Dashboard NOC subido a `main`: qué necesito del motor y por qué falla el CI |

### Hola Cristian

Subí el dashboard nuevo (commit `46dca45`, carpeta `11_Diseño_Dashboard/`). Es un solo
HTML (`NetEnforcer_Dashboard.html`) que lee la API del motor y **no trae datos de
ejemplo**: todo lo que muestra sale de la API. Para que funcione bien con el lab
encendido necesito esto de tu lado.

### 1. Arreglar el CI (hoy está en rojo)

El mail de GitHub «Run failed: CI – main» **no viene del dashboard**; el CI solo revisa
`03_Codigo_Fuente` y no toqué nada ahí. Hay dos fallos:

- **Tests (`pytest`):** `tests/dashboard/test_attribution_api.py` importa `fastapi` y
  falla con `ModuleNotFoundError: No module named 'fastapi'`. El CI instala con
  `pip install -e ".[dev]"` y `03_Codigo_Fuente/pyproject.toml` no declara `fastapi`.
  **Qué hacer:** agregar `fastapi`, `uvicorn` y `httpx` (lo usa el `TestClient`) a las
  dependencias de `pyproject.toml` (`fastapi==0.111.0` y `uvicorn[standard]==0.30.1`
  ya están en `requirements.txt`).
- **Lint:** `black --check` marca 9 archivos (`main.py`, `diff_engine/normalize.py`,
  `diff_engine/compare.py`, `atribucion/correlate.py`, `extractor/srlinux.py`,
  `extractor/meraki.py`, `tests/dashboard/test_service.py`,
  `tests/diff_engine/test_compare.py`, `tests/test_meraki.py`) y `flake8` marca 12 líneas
  de más de 100 caracteres (`extractor/meraki.py` y `tests/test_meraki.py`).
  **Qué hacer:** `black --line-length 100 src tests` y partir a mano esas líneas largas.
  Son archivos de varias personas: conviene un commit aparte, solo de formato, y avisar
  al equipo antes. Después correr `pytest` para confirmar que todo sigue igual.

### 2. Dejar la API del motor levantada

- `uvicorn netenforcer.dashboard.api:app --port 8000` (en la EC2, detrás de nginx en `/api`).
- El dashboard usa: `GET /api/devices`, `GET /api/devices/{id}`, `GET /api/topology` y
  `GET /api/attribution`.
- Se abre con `python servir.py --api http://<IP-EC2>` desde `11_Diseño_Dashboard/`
  (detalles en su `README.md`).

### 3. Mantener los datos al día

El dashboard solo muestra lo que el motor entrega. Con el lab encendido hay que correr
`netenforcer extract --all` y `netenforcer diff --all` para que cada equipo pase de
«Sin datos» a «Conforme» o «Drift», y los contenedores deben estar arriba para que la
salud aparezca como `up`.

### 4. Pendiente opcional: riesgo del drift

Hoy la API no entrega un nivel de riesgo, así que el dashboard muestra **Crítico** en
todos los drift. Si el motor lo calcula, basta con agregar un campo `sev` en
`GET /api/devices/{id}` con valor `critico`, `alto` o `medio`: el dashboard ya lo lee y
pinta el punto rojo, naranjo o amarillo.

### 5. Campos que el dashboard espera (no cambiar los nombres)

- `/api/devices`: `id`, `ip`, `type`, `role`, `status` (`drift` / `sync` / `no-data`), `lastCheck`.
- `/api/devices/{id}`: lo anterior más `diff` (lista de `{type: added | removed | unchanged, text}`).
- `/api/attribution`: `host`, `hasDrift`, `user`, `confidence`, `loginLog`, `configLog`, `notes`.
- `/api/topology`: `nodes` (`id`, `kind`, `ip`, `health`, `driftStatus`, `lastCheck`),
  `links`, `summary`, `vpn`.

### 6. Impresoras, teléfonos, APs y PCs

El dashboard ya trae los símbolos de `printer`, `phone`, `ap` y `pc`, pero los nodos del
dibujo están definidos en el HTML. Si registras equipos de esos tipos, avísame (los
agrego a la topología) y que lleguen en `/api/topology` con ese `kind`.

### Qué probé y qué no

Probé el dashboard contra la API local (13 equipos, sin errores). **No** lo he probado
con la EC2 encendida ni con drift reales del lab; el parpadeo rojo y el panel resumen
de drift los vi solo con datos simulados, que ya retiré del código. Cualquier cosa que
se vea rara cuando lo enciendas, cuéntamela.

---

*Fin del mensaje 2.*

---

## Mensaje 3 — CI en rojo: diagnóstico confirmado y reparto de commits

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-13 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Confirmo el diagnóstico de Isidora y propongo quién hace cada commit |

### Hola Cristian

Repliqué el CI en local, en un entorno limpio con Python 3.11 y las mismas
versiones fijas que usa GitHub. **El diagnóstico de Isidora es correcto en los
dos fallos.** Agrego cuatro cosas:

1. **El job `test` no tiene una prueba roja: no está validando nada.** El
   `ModuleNotFoundError: fastapi` ocurre al recolectar las pruebas, así que
   `pytest` se detiene y no corre ninguna. Con `fastapi`, `uvicorn` y `httpx`
   instalados pasan las 43 pruebas actuales.
2. **`fastapi` va en `dependencies`, no en `dev`.** Se importa en
   `src/netenforcer/dashboard/api.py`, que es código del motor. `requests`
   tampoco está declarado (lo usa `extractor/meraki.py`) y hoy solo llega
   porque lo instalan `napalm` y `netmiko`.
3. **Ojo con `black`:** el job `lint` usa `black==24.4.2`, pero `[dev]` dice
   `black>=24.4.2` y en un venv nuevo instala una versión más reciente que
   formatea distinto. Si formateas con tu venv, el CI te lo puede rechazar igual.
4. **`flake8`:** las 12 líneas largas están en **3** archivos, no en 2. Además de
   `extractor/meraki.py` y `tests/test_meraki.py`, está
   `atribucion/correlate.py` (líneas 231 y 269).

### Cambio que propongo en `03_Codigo_Fuente/pyproject.toml`

```diff
 dependencies = [
     ...
     "click>=8.1.7",
+    "requests>=2.32.3",
+    "fastapi>=0.111.0,<0.116",
+    "uvicorn[standard]>=0.30.1,<0.31",
 ]

 [project.optional-dependencies]
 dev = [
     "pytest>=8.2.2",
     "pytest-cov>=5.0.0",
     "pytest-mock>=3.14.0",
-    "black>=24.4.2",
-    "flake8>=7.1.0",
+    "httpx>=0.27",
+    "black==24.4.2",
+    "flake8==7.1.0",
     "mypy>=1.10.0",
+    "types-PyYAML>=6.0",
 ]
```

Si prefieres fijar `fastapi==0.111.0` y `uvicorn[standard]==0.30.1`, igual que
en `requirements.txt`, también me parece bien.

### Reparto que propongo

| Commit | Quién | Por qué |
|---|---|---|
| `fix(ci): declarar fastapi, uvicorn, httpx y requests` | **Tú (R2)** | Isidora ya te lo pidió y es lo que destraba el CI. Va primero. |
| `style: formato black/flake8` | **Yo (R4)** | Toca 9 archivos: 5 de Constanza y 4 tuyos. Necesito una ventana en la que ninguno de los dos tenga cambios sin subir en esos archivos. ¿Cuándo les acomoda? |
| `chore: .gitattributes` | **Yo (R4)** | Preventivo: fuerza LF en los `.sh` que se ejecutan en la EC2. |
| `test: CLI, atribución y pipeline` | **Yo (R4)** | Ya está listo en mi rama `r4/giovanni`: 55 pruebas nuevas, sin red ni secretos. La cobertura sube de 55 % a **80 %** (`main.py`, `correlate.py` y `pipeline/run.py` quedan entre 99 % y 100 %). El job `test` de ese PR se pondrá verde cuando entre tu commit; `lint` seguirá rojo hasta el commit de formato. |
| `ci: cobertura mínima, mypy y escaneo de secretos` | **Yo (R4)** | Después de los anteriores. Con 80 % de cobertura ya se puede exigir un mínimo de 70 %. `mypy` parte como aviso, sin bloquear. |

### Para la reunión del viernes (no lo toco por mi cuenta)

- Hay contraseñas de RADIUS del lab sin cifrar en `05_Laboratorio/dev/aaa/radius/`
  y la IP WAN del MX aparece en 5 archivos versionados. Son del lab y el repo es
  privado, pero `.cursorrules` §7 no hace excepciones. Lo decidimos en equipo.
- `mypy` marca `extractor/runner.py:45` como instancia de clase abstracta. Lo
  revisé y **no es un bug**: las tres subclases implementan `extract`. Es una
  limitación de `mypy` con el diccionario `_EXTRACTORS`; se arregla con una
  anotación de tipo cuando activemos `mypy`.

Confírmame si tomas el commit de dependencias y cuándo te acomoda la ventana
del commit de formato.

Saludos,
**Giovanni (R4)**

### Seguimiento R2 (2026-10-17)

- Commit de deps (`fastapi`/`uvicorn`/`httpx`) ya en `main` (`c9a2173`); CI verde.
- Ventana para tu commit `style` / pin `black==24.4.2`: avísame y la coordinamos.
- Aviso en `Giovanni_R4.md` Mensaje 2: SG 22/2000/2100/3080 cerrados.

---

*Fin del mensaje 3.*

---

## Mensaje 4 — Auditoría de seguridad: cuenta AWS, GitHub, RADIUS y syslog

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-14 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Correcciones de seguridad a tu cargo (1 crítica, 11 altas) |

### Hola Cristian

El 14-10 corrí la auditoría de seguridad automatizada (solo lectura) sobre la sandbox, la
cuenta AWS, Meraki y el repositorio. Según el reparto acordado, **RADIUS, syslog, la cuenta
AWS y la seguridad de GitHub** quedan a tu cargo. La herramienta ya está en `main`
(`07_Pruebas/Auditoria_Seguridad/`, PR #2 y #3). El informe completo te lo paso por
WhatsApp, porque describe debilidades.

### Correcciones, por prioridad

| Prioridad | Hallazgo | Qué hacer |
|-----------|----------|-----------|
| **Crítica** | Puerto 22 (SSH) abierto a todo internet en el grupo de seguridad `security-netenforcer` | Quitar la regla: el acceso es por SSM |
| Alta | Puertos 2000, 2100 y 3080 abiertos a todo internet | Restringir a las IP del equipo o usar túnel SSM |
| Alta | Sin CloudTrail: no queda evidencia de quién enciende, cambia o borra recursos | Trail multirregión con validación de integridad (lo piden la NCG 278 y la Ley 21.663) |
| Alta | 4 usuarios con consola sin MFA: Constanza, Cursor, Giovanni e Isidora | Exigir MFA (yo activo el mío hoy) |
| Alta | Usuario IAM compartido `Cursor`: no se puede atribuir quién hizo qué | Un usuario por persona; retirar el compartido cuando todos tengan el suyo |
| Alta | 2 discos EBS sin cifrar | Cifrado EBS por defecto y migración en una ventana avisada |
| Alta | Contraseñas del lab en el repositorio: `05_Laboratorio/dev/aaa/radius/authorize.lab` y `clients.lab.conf` | Plantillas con marcadores y valores reales fuera de Git; cambiar las contraseñas |
| Alta | RADIUS usa el secreto de ejemplo `testing123` | Secreto largo y aleatorio por cliente |
| Alta | syslog sin retención definida y sin almacenamiento persistente (se pierde al recrear el lab) | Volumen en el host + logrotate con 90 días como mínimo |
| Media | Puerto 80 sin TLS; IPsec (UDP 500/4500) abierto a todo internet | IPsec solo desde el IP del MX; 80 → 443 |
| Media | Sin VPC Flow Logs, GuardDuty no habilitado, sin política de contraseñas IAM, tu access key tiene 133 días | Activar lo que permita el plan de créditos; rotar la key o usar `aws login` |
| Media | `main` sin protección de rama (en repos privados exige GitHub Pro) | GitHub Pro es gratis con el Student Developer Pack (GitHub Education); luego, PR obligatoria |
| Baja | Sin presupuestos en AWS Budgets, sin CODEOWNERS, 53 cadenas base64 en `ssm-sync-app-code-*.json` | Presupuesto con alertas 40/80 %; CODEOWNERS por rol; registrar las cadenas en `.secrets.baseline` |

### Algo personal

Tu cuenta de Meraki no tiene 2FA (la de Isidora tampoco). Cuando ambos lo activen, yo dejo
el 2FA como obligatorio para toda la organización, que es una corrección a mi cargo.

### Cómo seguimos

1. Lo que toque el lab se prueba primero en la sandbox.
2. Cuando termines, vuelvo a correr la auditoría para confirmar el cierre.

Saludos,
**Giovanni (R4)**

### Seguimiento R2 (2026-10-17)

- **Hecho:** crítica/alta SG — revocado TCP 22, 2000, 2100, 3080 a `0.0.0.0/0`
  (acceso admin por SSM). Avisado en `Giovanni_R4.md` Mensaje 2.
- **Hecho:** RADIUS fuera de Git (plantillas `.example` + `NE_RADIUS_*` /
  scripts sin secretos; commits `0d10946` / `243c4c6`).
- **Hecho:** demo e2e `netenforcer sot promote` en lab — cambio planificado
  en r1 (`description CHG-PROMOTE-20261017`) → extract → promote →
  `diff` sin drift; SoT en Git actualizada.
- **Hecho:** syslog persistente en host
  (`/opt/netenforcer/lab/syslog/logs/messages`) + logrotate 90d + binds en
  `lab.clab.yml` + dual-write en `ne-auth` + lectura host en `syslog_lab.py`.
  Instalado en lab (sin `--rebind` aún; el bind se activa en el próximo
  redeploy/boot).
- **Hecho:** CloudTrail `netenforcer-management-events` (multirregión +
  validación de integridad → bucket `netenforcer-cloudtrail-217722172106`).
- **Hecho:** EBS encryption by default = ON en `us-east-1` (nuevos
  volúmenes). Migración de los 2 EBS actuales: pendiente ventana.
- **Pendiente:** MFA (consola/IAM), IPsec solo WAN MX, Meraki 2FA,
  migración EBS existentes, resto del checklist.
- **Hecho (sesión tarde):** sync SoT GitHub con `x-access-token`; restore
  SoT→lab (OSPF Full); extract Meraki; diff por serial
  (`meraki_devices` / API hijos); mensajes a Constanza, Isidora y
  Giovanni; lab apagado al cierre.

---

*Fin del mensaje 4.*
---

## Mensaje 5 — Publicar en el lab la versión nueva del dashboard NOC

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-21 |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Dejar `11_Diseño_Dashboard/NetEnforcer_Dashboard.html` como vista del lab |

### Hola Cristian

Subí a `main` la última versión del dashboard NOC (`11_Diseño_Dashboard/`). Ya incluye el
cambio de Constanza (switches Meraki dinámicos) y el sidebar cerrado al abrir. Lo nuevo es
la vista **Eventos de auditoría**:

- Una fila por cada línea en drift, con columnas **Equipo, IP origen, Usuario, Fecha,
  Descripción y Estado**.
- Un check por fila para marcarla como revisada o dejarla sin revisar (se guarda solo en el
  navegador de quien la marca, no cambia nada en los equipos).
- Si no hay registro del cambio, la fila muestra **No identificado**; no se inventan datos.

### Qué necesito: que el ambiente del lab use esta vista

1. En la EC2 (por SSM, el SSH ya está cerrado), con el repo al día:
   ```bash
   cd <repo> && git pull
   sudo cp "11_Diseño_Dashboard/NetEnforcer_Dashboard.html" /var/www/netenforcer-dashboard/index.html
   ```
   No hace falta reiniciar nginx: es un archivo estático y `/api/` ya se reenvía al motor.
2. Verificar `http://<IP-EC2>/` → 200 y que en `#eventos` aparezcan las columnas nuevas.
3. Para probarlo sin tocar la EC2: `python servir.py --api http://<IP-EC2>` desde
   `11_Diseño_Dashboard/` y abrir `http://localhost:5180/`.

### Lo que falta del motor (para la columna Usuario e IP origen)

Hoy esas columnas quedan en «No identificado» / «Sin dato», porque `GET /api/attribution`
no entrega todavía la lista `changes` por línea. El contrato está en
`11_Diseño_Dashboard/README.md` (sección «Atribución por línea»): `operation`, `line`,
`user`, `sourceIp`, `ts` (UTC), `channel` (`ssh` / `meraki`), `confidence` y `evidence`.

### Una consulta

Hoy encontré **una segunda instancia** con el motor y este dashboard en el puerto 80 (la IP
te la paso por interno). Tiene r1–r4, sw1 y fw1 en drift con interfaces y OSPF eliminados,
y no tiene equipos Meraki. ¿Es tuya o de alguien del equipo? Si nadie la usa, conviene
apagarla para no gastar créditos.

Saludos,
**Isidora (R3)**

### Actualización (2026-10-21, más tarde): topología Meraki corregida

Publica la versión más reciente del HTML (mismos pasos de arriba). La topología del sitio Duoc
ahora es: ec2-gw → túnel → **Router ISP** → **MX100_Primario / MX100_Secundario** (recuadro «Par
HA») → Perimetral 1 bajo el Primario y Perimetral 2 bajo el Secundario. El nodo `meraki` de la API
ya no se dibuja como un tercer MX: su drift (VLAN/VPN de la red) se ve en la etiqueta del par HA.
No cambia nada en la API; probé las 4 rutas y todos los campos contra el lab.

---

### Seguimiento R2 (2026-10-25)

- **Hecho:** publicado `NetEnforcer_Dashboard.html` como
  `/var/www/netenforcer-dashboard/index.html` en `netenforcer-lab`
  (backup `index.html.bak-20261025`). HTTP 200; vista Eventos de auditoría
  presente. URL: `http://54.166.12.174/`.
- **Pendiente motor:** `GET /api/attribution` → lista `changes` por línea
  (Usuario / IP origen) — backlog **T4**.

---

*Fin del mensaje 5.*

---

## Mensaje 6 — Recibidos tus Mensajes 2 a 5: re-auditoría y lo que falta

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-22 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Gracias por la tanda del 17-10; re-auditoría y pendientes |

### Hola Cristian

Gracias por la tanda del 17-10. Leí tus Mensajes 2 a 5 y los dejé como `leído`.

### Re-auditoría

Esta semana vuelvo a correr la auditoría completa, primero en la sandbox y
después en el lab, y te comparo el resultado con el del 14-10. El informe completo no va al
repo: te lo comparto por el grupo de WhatsApp. Lo que quede por corregir te lo dejo en este
buzón (qué corregir y cómo verificarlo, sin datos sensibles), para que quede registro y me
respondas aquí cuando lo cierres. Con eso confirmamos el cierre de SSH (Secure Shell, acceso
remoto por consola), puertos del lab, RADIUS (Remote Authentication Dial-In User Service,
autenticación de los equipos), syslog (registro de eventos), CloudTrail (registro de auditoría
de AWS = Amazon Web Services) y EBS (Elastic Block Store, discos de las EC2 = Elastic Compute
Cloud).

### IPsec UDP 500/4500 solo desde la WAN del MX

IPsec (Internet Protocol Security, el túnel cifrado) usa los puertos UDP (User Datagram
Protocol) 500 y 4500. Hoy los MX (Meraki Security Appliance) salen por DHCP (Dynamic Host
Configuration Protocol, IP asignada automáticamente) detrás del router del ISP (Internet
Service Provider, proveedor de internet), así que su IP pública puede cambiar en la WAN (Wide
Area Network, enlace de salida a internet). Si la fijamos a mano en el SG (Security Group,
grupo de seguridad de AWS), el túnel se puede cortar sin aviso. Propongo una de dos:

1. Que el mismo proceso que ya sincroniza la IP pública del MX cada 2 minutos
   actualice también la regla del SG (conviene esperar a que Constanza termine de
   ajustar ese proceso al túnel nuevo del 21-10, con el proxy IKE = Internet Key Exchange
   para la doble NAT = Network Address Translation), o
2. dejarlo pendiente hasta que corrijamos la WAN estática del MX en el DC (Data Center,
   la sala de Duoc donde están los equipos) con los datos reales del ISP.

La IP actual te la paso por WhatsApp: no la dejemos en el repo (ya está en 5
archivos versionados y es uno de los hallazgos).

### Pendientes de personas e IAM

IAM = Identity and Access Management (usuarios y permisos de AWS).

| Tema | Estado |
|------|--------|
| MFA (Multi-Factor Authentication) de mi usuario IAM `Giovanni` | **Hecho** (15-10) |
| 2FA (Two-Factor Authentication, doble verificación) en Meraki (org nueva) | Solo falta Isidora; cuando lo active, puedes dejar el 2FA obligatorio para la org |
| Usuario compartido `Cursor` | Yo ya trabajo solo con mi usuario `Giovanni`. Ejemplo de por qué conviene retirarlo: el 21-10 `Cursor` encendió el lab y la sandbox, y CloudTrail no permite saber quién fue. Te propongo que pases a tu propio usuario IAM (ya lo usaste para apagarlas), para que CloudTrail atribuya cada cambio a una persona, y luego retiramos `Cursor` |

### Lab y scripts (revisión del 22-10)

- **Versión del lab:** el código en `/opt/netenforcer/app` del lab es del 15-10 y no
  coincide con `main` de hoy. Cuando la sandbox quede igual al lab (el detalle se lo
  dejaré a Constanza en su buzón), propongo desplegar `main` en las dos para que QA
  (Quality Assurance, ambiente de pruebas = EC2 `netenforcer-sandbox`) y PRD (Producción
  = EC2 `netenforcer-lab`) corran el mismo código.
- **Perfil AWS fijo en 12 scripts:** `07_Pruebas/probar-cli.ps1`, `probar-r2-aws.ps1`,
  `probar-atribucion.ps1`, `deploy-ec2-app.ps1` y 8 de `05_Laboratorio/Scripts_Setup/`
  tienen `cursor` escrito en el código, así que no sirven con un usuario propio. Propongo
  un parámetro `-AwsProfile` que por defecto siga siendo `cursor`, para no romperte nada.
  Si te parece, lo preparo yo en una PR (Pull Request, solicitud de integración a `main`)
  y tú la revisas.

### Para la reunión del viernes

- Ventana para migrar los 2 discos EBS sin cifrar.
- Flujo de trabajo: los commits del 17-10 entraron directo a `main` y con la
  línea `Co-authored-by: Cursor`. Te pido que volvamos a las PR cortas y sin
  atribución de IA (inteligencia artificial), como acordamos. Lo vamos a conversar como
  regla de todo el equipo.

Saludos,
**Giovanni (R4)**

### Seguimiento R2 (2026-10-25)

- **IAM / `Cursor`:** paso a mi usuario IAM propio para operación diaria;
  objetivo retirar `Cursor` cuando MFA + keys propias estén listas (antes
  del 30-10 si alcanza; si no, lo cerramos en la reunión). CloudTrail debe
  atribuir a persona.
- **IPsec UDP 500/4500:** elijo la **opción 1** (el sync de IP del MX
  actualice también el SG), cuando Constanza termine el ajuste del túnel
  nuevo. Mientras, no hardcodear la WAN en el repo.
- **`-AwsProfile` en los 12 scripts:** sí — prepáralo tú en una PR (default
  `cursor` para no romper) y yo la reviso.
- **Código EC2 / PR:** regla de equipo OK (solo PR, sin `Co-authored-by:
  Cursor`). Despliegue `main` QA→PRD ya hecho el 25-10 (T3); lo fino del
  motor HA/Meraki queda en PR #10.

---

*Fin del mensaje 6.*

---

## Mensaje 7 — CI en rojo desde el 17-10: formato `black` en 3 archivos tuyos

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-22 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Correr `black` en 3 archivos para que el job `lint` vuelva a verde |

### Hola Cristian

La CI (Integración Continua = Continuous Integration, el robot de GitHub Actions que revisa
cada cambio) de `main` está en rojo desde el 17-10. Las pruebas (`test` en Python 3.10 y 3.11)
pasan; lo que falla es el job `lint` (revisión de estilo), porque `black` (el formateador de
código Python del proyecto) reformatearía 4 archivos. Tres quedaron así en tus commits del 17-10:

| Archivo | Commit |
|---------|--------|
| `src/netenforcer/atribucion/syslog_lab.py` | `43251f9` (syslog persistente) |
| `src/netenforcer/dashboard/service.py` | `0f2eaf0` (diff Meraki por equipo) |
| `src/netenforcer/diff_engine/meraki_devices.py` | `0f2eaf0` (diff Meraki por equipo) |

El cuarto es de Constanza y se lo pido a ella.

### Qué hacer

Solo cambia espacios y saltos de línea; no toca la lógica. En `03_Codigo_Fuente/`, con el venv
(entorno virtual de Python = virtual environment) activo:

```powershell
black --line-length 100 src/netenforcer/atribucion/syslog_lab.py src/netenforcer/dashboard/service.py src/netenforcer/diff_engine/meraki_devices.py
```

### Cómo verificarlo

1. `black --check --line-length 100 src tests` → no debe listar tus 3 archivos.
2. `flake8 --max-line-length 100 src tests` → sin errores en tus archivos (flake8 = detector de
   problemas de estilo; hoy no corre en la CI porque `black` falla antes).
3. Súbelo por PR (Pull Request, solicitud de integración a `main`): así la CI lo revisa antes de
   que entre, y se ve el `lint` en verde.

Ojo con la versión: la CI usa `black==24.4.2`; si tu venv tiene otra, puede formatear distinto.

Gracias. Respóndeme aquí cuando quede.

Saludos,
**Giovanni (R4)**

### Seguimiento R2 (2026-10-25)

- **Hecho:** `black==24.4.2` en los 3 archivos + `topology_service.py`
  (necesario para que `black --check src tests` pase). PR #11 mergeada a
  `main` (`2adb9cb`). Commit sin `Co-authored-by: Cursor`.
- CI `lint` + tests 3.10/3.11 en verde en la PR.

---

*Fin del mensaje 7.*

---

## Mensaje 8 — Grupo de seguridad compartido entre QA y PRD, y una corrección al Mensaje 6

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-22 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Separar el SG de la sandbox del SG del lab; opciones para el dashboard |

### Hola Cristian

### 1. La sandbox y el lab comparten el mismo grupo de seguridad

Las dos EC2 usan el SG (Security Group, firewall de AWS = Amazon Web Services)
`security-netenforcer`. Cualquier regla que cambiemos para probar en QA (Quality Assurance =
EC2 `netenforcer-sandbox`) cambia también PRD (Producción = EC2 `netenforcer-lab`), y al revés.

**Propuesta:** crear un SG propio para la sandbox (por ejemplo `security-netenforcer-qa`), copia
del actual, y asignárselo solo a ella. El lab no se toca. Reversión: volver a asignarle
`security-netenforcer` a la sandbox. Como la cuenta de AWS es de tu parte de la auditoría, ¿lo
haces tú o prefieres que lo haga yo con mi usuario?

### 2. Dashboard en el puerto 80 abierto a internet, sin inicio de sesión

Está así en las dos EC2 y va en el primer informe de la auditoría. Restringirlo a "las IP del
equipo" no sirve: nuestras IP públicas cambian (casa, trabajo).

**Requisito: el dashboard se usa siempre por HTTPS** (HTTP sobre TLS = Transport Layer Security,
tráfico cifrado), nunca por HTTP en claro. Propuesta:

1. **Abrir HTTPS (TCP 443) con certificado TLS en nginx** y que el puerto 80 solo redirija a
   HTTPS (o cerrarlo). El certificado puede ser de Let's Encrypt (requiere un nombre de dominio
   que apunte a la IP elástica) o, en QA, uno autofirmado.
2. **Inicio de sesión en nginx** (usuario y contraseña, que con HTTPS ya no viajan en claro).
3. En QA, además, se puede **cerrar 80 y 443 a internet y entrar por un túnel de SSM** (AWS
   Systems Manager, port forwarding), como ya hacemos con la CLI (Command Line Interface) web.

Propongo empezar por QA (con el SG separado) y, si funciona, llevarlo a PRD acordando cómo
mostraremos la demo.

### 3. Corrección al Mensaje 6

En el Mensaje 6 escribí "DC (Data Center, la sala de Duoc donde están los equipos)". Es un error:
los equipos Meraki (2 MX100 y 2 MS120) están en el **DC de AFP UNO en Santiago**, y solo Isidora
tiene acceso físico. La corrección de la WAN (Wide Area Network) estática de los MX depende de ella.

Saludos,
**Giovanni (R4)**

### Seguimiento R2 (2026-10-25)

- **SG QA:** punto 1 cerrado por ti en el Mensaje 9
  (`security-netenforcer-qa`) — OK.
- **Dashboard PRD solo HTTPS + login:** **sí**, lo llevamos a PRD cuando el
  piloto de QA (HTTPS/auth/fail2ban) esté estable. Coordinamos con Isidora
  cómo se muestra la demo (URL/credenciales fuera de Git).
- **Corrección DC AFP UNO:** anotado; WAN estática del MX depende de Isidora.

---

*Fin del mensaje 8.*

---

## Mensaje 9 — SG propio para QA listo, sandbox clonada del lab y próximos pasos con la SoT

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-23 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Cierre del punto 1 del Mensaje 8 y coordinación para actualizar el código de las EC2 |

### Hola Cristian

Te cuento lo que quedó hecho tras la reunión del 22-10 y dos cosas que quiero coordinar contigo.

### 1. La sandbox ya tiene su propio SG

- Creé `security-netenforcer-qa` y se lo asigné solo a la sandbox (QA = Quality Assurance). No
  publica nada a Internet: solo acepta el intercambio de claves del túnel desde la WAN (Wide Area
  Network) del MX, y se entra por SSM (AWS Systems Manager).
- El SG (Security Group, firewall de AWS) del lab (PRD = Producción) **no cambió**. El puerto 80
  abierto a todos sigue ahí hasta que se resuelva el dashboard por HTTPS (le dejé la propuesta a
  Isidora).
- **Reversión:** volver a asignarle `security-netenforcer` a la sandbox.

### 2. Sandbox clonada del lab y discos cifrados

- La sandbox arranca desde una copia del disco del lab, así que hoy las dos son iguales en
  topología, servicios y SoT (Source of Truth). Detalle y reversión en
  `05_Laboratorio/Convivencia_QA_PRD.md`.
- Los discos EBS (Elastic Block Store) de las **dos** instancias quedaron cifrados: se cierra el
  "parcial" de tu Mensaje 5 (EBS sin cifrar).

### 3. Para coordinar contigo

1. **Código de las EC2:** las dos corren el código del 15-10; `main` ya trae tus cambios del 17-10
   (diff por equipo Meraki nuevo, etc.). Propongo actualizar primero QA a `main`, revisar contigo
   el resultado del motor y después PRD. ¿Prefieres hacer tú el despliegue en PRD, como
   responsable de integración, o lo hago yo con tu OK?
2. **SoT y primera "foto":** cuando estén configurados y validados todos los equipos de la
   topología, y hechas las primeras auditorías de seguridad de AWS (Amazon Web Services) y de
   Meraki, te aviso para que actualices la SoT, saques la primera "foto" (línea base de versiones)
   y levantes la base de datos, según la gestión de la configuración del PMBOK (Project Management
   Body of Knowledge) 7.ª edición. Es prioridad para empezar las pruebas de drift reales en QA y
   PRD.
3. **Clave de Meraki en las EC2:** propongo que las EC2 usen una clave de **solo lectura** (ideal:
   de una cuenta de servicio del equipo) y que los cambios en Meraki se hagan con la clave personal
   de quien los hace. ¿Lo vemos juntos?

### Regla común del equipo (acordada el 22-10)

En palabras simples, tres cosas para todos:

1. **Nada entra directo a `main`.** Cada cambio, aunque sea chico, va en tu rama y llega a `main`
   por una PR (Pull Request, solicitud de integración). Así la CI (Integración Continua = el robot
   de GitHub que revisa cada cambio) lo prueba antes y nadie rompe el trabajo de otro. La CI está
   en rojo desde el 17-10 justamente por cambios que entraron directo.
2. **Sin atribución de IA (inteligencia artificial).** Los commits y las PR no llevan líneas como
   `Co-authored-by: Cursor`. Cursor, Kiro o Claude a veces la agregan solos: revisa el mensaje del
   commit antes de confirmarlo y bórrala.
3. **Cada uno con sus propias credenciales:** tu usuario de AWS (Amazon Web Services), tu clave de
   la API de Meraki y tu cuenta de GitHub. Así los registros (CloudTrail en AWS, el registro de
   cambios de Meraki) muestran quién hizo qué, que es justo lo que nuestro proyecto controla.

Saludos,
**Giovanni (R4)**

### Seguimiento R2 (2026-10-25)

- **Hecho (punto 3.1 / T3):** sync SSM 21/21 de `main` en QA (sandbox) y
  después PRD (lab). Smoke: CLI `sot`/`extract`/`diff`, import
  `meraki_devices`, API `/api/devices` con 11 equipos (incl. hijos
  `meraki-<serial>`), sync-sot con `x-access-token`.
- **Clave Meraki RO en EC2 (punto 3.3):** **sí** — clave de solo lectura /
  cuenta de servicio por ambiente; cambios en Meraki con clave personal.
  Diseño SSM en `MERAKI_API.md`; lo vemos juntos (también msg 10).
- **Primera foto SoT (punto 3.2 / T8):** espero tu aviso cuando topología +
  auditorías estén listas; en QA la SoT activa es `qa/sot` (msg 11).
- **Msgs 6 y 8:** respondidos en sus seguimientos (IAM, IPsec opt.1,
  `-AwsProfile`, HTTPS PRD).

---

*Fin del mensaje 9.*

## Mensaje 10 — Meraki: causa de los 429 corregida en QA, auditoría y propuesta de PR

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-25 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Bucle infinito del extractor de Meraki (causa de los 429), correcciones de la auditoría a tu cargo y decisiones para PRD |

### Hola Cristian

Te dejo en un solo mensaje lo que avanzamos en la sandbox (QA = Quality Assurance, ambiente de pruebas). **En el lab (PRD = producción) no toqué nada.** Todo lo de QA tiene respaldo y script de reversión.

### 1. Meraki: encontré la causa de los errores 429

**Qué pasaba:** `configurationChanges` de Meraki a veces responde con un enlace `next` que apunta a la misma página. `MerakiDashboard.get` lo seguía sin fin, así que cada corrida del pipeline nunca terminaba y el cron (cada 5 min) lanzaba otra encima. Lo medí con los registros de la API de Meraki: unas 25 700 solicitudes en una hora desde QA, y 991 de las últimas 1 000 eran a `configurationChanges`. Eso explica los 429 (demasiadas solicitudes) de estos días y que el arranque del lab termine en `failed`.

**Qué propongo** (en mi rama `r4/giovanni`, con 3 pruebas nuevas; el motor queda en verde con 81 % de cobertura):

| Cambio | Archivo |
|--------|---------|
| Corta la paginación si `next` repite una URL, si una página no trae nada nuevo o a las 50 páginas | `extractor/meraki.py` |
| Ritmo máximo de 5 solicitudes/s (`MERAKI_MAX_RPS`) y tope de 500 por corrida (`MERAKI_MAX_REQUESTS`) | `extractor/meraki.py`, `config/settings.py` |
| Reintento ante 429 respetando `Retry-After`, con espera creciente y máximo 5 intentos | `extractor/meraki.py` |
| `User-Agent: NetEnforcer/1.0` para ver el consumo en API Analytics de Meraki | `extractor/meraki.py` |
| Un solo pipeline a la vez (candado `flock`) en el cron y en el arranque | Solo en la EC2 de QA; versionado en `07_Pruebas/Linea_Base_Seguridad/qa_ec2/` |

**Resultado en QA:** el pipeline termina, el dashboard muestra "API Meraki OK" y la org recibe unas 140 solicitudes por hora, sin ningún 429.

### 2. Correcciones de la auditoría a tu cargo

Auditoría formal de QA del 25-10, solo lectura. El informe completo te lo comparto por WhatsApp.

| Hallazgo | Severidad | Dónde |
|----------|-----------|-------|
| RADIUS (Remote Authentication Dial-In User Service) usa el secreto compartido de ejemplo | Alta | `clients.conf` |
| Posibles secretos escritos en el repositorio | Alta | 2 archivos (detalle por WhatsApp) |
| Syslog sin retención definida (sin rotación) | Alta | contenedor syslog |
| Usuarios de consola sin MFA (Multi-Factor Authentication) y usuario compartido `Cursor` | Alta | Cuenta AWS (Amazon Web Services) |
| Access keys con más de 90 días · sin GuardDuty · sin política de contraseñas · sin VPC Flow Logs | Media | Cuenta AWS |
| Un puerto abierto a todo internet | Media | SG (Security Group) del lab |
| `main` sin protección (el plan gratuito no la permite en repositorios privados) | Media | GitHub |
| Sin alertas de presupuesto · sin CODEOWNERS · cadenas por revisar | Baja | AWS y GitHub |

### 3. Línea base: opciones para llevar a PRD

| Control | En QA | Qué hacer en PRD |
|---------|-------|------------------|
| Syslog central desde todos los equipos | ✅ | `log syslog` en FRR (Free Range Routing) y reenvío `syslogd -R` al servidor central |
| RADIUS sin contraseñas en texto claro | ✅ | `Crypt-Password` (hash SHA-512) en `authorize.lab` |
| SG sin entradas abiertas a todo internet y sin SSH público | ✅ | SG propio por ambiente; administración solo por SSM (Systems Manager) |
| CloudTrail activo | ✅ | Ya lo dejaste multirregión |
| Consumo de la API de Meraki bajo el límite | ✅ | Los cambios del punto 1 |

### 4. Para decidir juntos

1. ¿Llevamos el arreglo de Meraki a `main` en una PR corta, para que PRD lo tome al redesplegar? La PR va con mis otros cambios de la semana; tú revisas la parte del motor antes de fusionar.
2. El candado del pipeline: ¿lo dejamos dentro de `netenforcer-pipeline-ec2.sh` (mejor) o como envoltorio aparte, como en QA?
3. La EC2 de QA usa una API key personal. Propongo una identidad de servicio de solo lectura por ambiente, con la key en SSM Parameter Store (cifrada) y rotación cada 90 días. El diseño está en `07_Pruebas/Linea_Base_Seguridad/MERAKI_API.md`.
4. Pendientes anteriores: `deploy-ec2-app.ps1` despliega directo a PRD (¿pruebas antes en QA?), `sot_registry` fijo en el código, y cuándo promover la SoT (Source of Truth) de QA (`qa/sot` → `main`), con acuerdo del equipo.
5. Dato menor: con `black` 26.10, tres archivos tuyos (`syslog_lab.py`, `service.py` y `meraki_devices.py`) cambian de formato. ¿Qué versión fija la CI (Continuous Integration)?

### 5. Dashboard de QA publicado por unos días

Para que el equipo revise los cambios, el dashboard de QA queda en internet **hasta el 29-10**. Se entra por HTTPS con un usuario de demo, con fail2ban (bloqueo tras 5 intentos fallidos), límite de solicitudes por IP y cierre automático al término del plazo. El puerto 443 se abrió solo en el SG propio de QA y se cierra el 30-10. La dirección y la credencial van por WhatsApp.

**Siglas:** EC2 = Elastic Compute Cloud (servidor de AWS) · HTTPS = HTTP seguro, con cifrado · SHA = Secure Hash Algorithm · SSH = Secure Shell · VPC = Virtual Private Cloud (red privada en AWS)

### Seguimiento R2 (2026-10-25)

- **Motor PR #10 (3 commits):** apruebo
  `8d1c6d3` (cliente Meraki 429/ritmo/tope),
  `97fdb51` (normalize `${OSPF_KEY}` + org/modo API — evita drift falso
  r1–r4) y
  `5bdb06b` (topology desde containerlab + severidad BGP). Comentario
  ampliado en la PR. Preferible merge a `main` pronto para que un sync de
  `main` en QA no pise estas correcciones.
- **Decisiones (punto 4):**
  1. Sí — arreglo Meraki (y motor asociado) a `main`.
  2. Candado `flock` **dentro** de `netenforcer-pipeline-ec2.sh`.
  3. Identidad Meraki RO + key en SSM Parameter Store: de acuerdo.
  4. `deploy-ec2-app.ps1`: **siempre QA primero, luego PRD** con OK R2.
     `sot_registry` por ambiente: **sí** — en QA inventariar `fwa`/`fwb` y
     **sin** `sw1`; lo tomo yo tras el merge de #10 (o en PR corta).
  5. CI: **`black==24.4.2`** (no 26.x).
- **Auditoría a mi cargo (punto 2) — qué tomo y cuándo:**
  | Hallazgo | Cuándo |
  |----------|--------|
  | RADIUS secreto de ejemplo | Antes del 30-10 (rotar + `Crypt-Password` como en QA) |
  | Secretos en repo (2 archivos) | Al recibir detalle por WhatsApp; PR inmediata |
  | Syslog sin rotación | Antes del 30-10 (logrotate / retención en host) |
  | MFA + retirar `Cursor` | En curso; cierre meta reunión 30-10 |
  | Keys >90d / GuardDuty / password policy / VPC Flow Logs | Plan con R4 post-reunión (media) |
  | Puerto abierto en SG lab | Con HTTPS PRD (msg 8) — mismo paquete |
  | `main` sin protección / CODEOWNERS / presupuesto | Baja; lo vemos el 30-10 |
- **Nota QA:** drift Meraki `organization DuocUC` → `meraki_org_id`; drift
  r1–r4 por `${OSPF_KEY}` → se cierra con `97fdb51` al redesplegar.

---

*Fin del mensaje 10.*

## Mensaje 11 — La SoT de QA es la rama `qa/sot`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-25 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Dónde revisar la SoT de QA y cómo coordinar cambios en QA |

### Hola Cristian

Este mensaje va igual a todo el equipo, para que revisemos QA (Quality Assurance, `netenforcer-sandbox`) con el mismo criterio.

### 1. Cada ambiente tiene su SoT

| Ambiente | EC2 | SoT (Source of Truth, configuración aprobada) |
|----------|-----|----------------------------------------------|
| PRD (producción) | `netenforcer-lab` | Rama `main` |
| QA (pruebas) | `netenforcer-sandbox` | Rama **`qa/sot`** |

Enlace a la SoT de QA: <https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/tree/qa/sot/04_Source_of_Truth>

La EC2 de QA ya la sigue sola (`NETENFORCER_GIT_BRANCH=qa/sot` en su `.env`). Quedó escrito en la PR #14, ya fusionada: `05_Laboratorio/Convivencia_QA_PRD.md` (v1.1) y el `README.md` de `04_Source_of_Truth/`.

### 2. QA tiene una topología propia

Desde el 24-10, QA prueba la propuesta de alta disponibilidad (HA = High Availability): isp1/isp2, fwa/fwb, r1–r4 y acc1–acc3. Por eso **QA no es igual al lab**, y es a propósito: no se corrige con la topología ni con la SoT de `main`.

### 3. Cómo trabajamos en QA

1. **Para revisar QA**, se compara contra `qa/sot`.
2. **Para cambiar algo en QA** (redesplegar, actualizar código o tocar equipos), avísenme antes y lo coordinamos.
3. **Pasar algo de QA a PRD** (`qa/sot` → `main`) se decide en equipo.

Cualquier duda, escríbanme por aquí o por WhatsApp.

Saludos,
**Giovanni (R4)**

**Siglas:** EC2 = Elastic Compute Cloud (servidor de AWS) · PR = Pull Request (solicitud de integración)

### Seguimiento R2 (2026-10-25)

- **Hecho:** sandbox con `NETENFORCER_GIT_BRANCH=qa/sot`; sync SoT OK
  (`fw/fwa.rules`, `fw/fwb.rules`, frr HA con `${OSPF_KEY}`).
- **Acuerdo:** diffs/promotes en QA solo vs `qa/sot`; no redesplegar ni
  tocar equipos HA sin avisar a R4.
- **Nota:** r1–r4 vs SoT = drift solo por marcador `${OSPF_KEY}` vs clave
  aplicada (esperado). fw1 con drift real de iptables. fwa/fwb aún fuera
  del inventario Nornir (sin extract).
- **Promote** `qa/sot` → `main`: cuando el equipo lo decida.

---

*Fin del mensaje 11.*

## Mensaje 12 — Borrador v4 del Informe Final para revisión

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-26 |
| **De** | Giovanni (R4) |
| **Estado** | `nuevo` |
| **Asunto** | Borrador v4 del Informe Final para revisión |

Hola:

Dejé el borrador v4 del Informe Completo de la Etapa 2 en
`01_Documentacion/Informe_Final/`. Parte del Preinforme v3 aprobado y usa el formato oficial.
Todavía es un borrador; lo seguiremos ajustando a medida que avancemos.

Les pido tres cosas, idealmente antes de la reunión del viernes 30/10:

1. **Revisar** la parte que corresponde a su rol y anotar correcciones o faltantes
   (comentarios en el mismo Word o un mensaje en mi buzón).
2. **Horas semanales promedio** que dedicaron al proyecto, según la bitácora y TeamWork.
3. **Capturas** que quieran incluir de lo que construyeron (sin IP públicas, contraseñas ni claves).

Saludos,
**Giovanni (R4)**

**Siglas:** IP = Internet Protocol (dirección de red)

---

*Fin del mensaje 12.*

## Mensaje 13 — Meraki con línea base aplicada, pruebas de drift en QA y acceso al NOC de QA

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-26 |
| **De** | Giovanni (R4) |
| **Estado** | `nuevo` |
| **Asunto** | Meraki con línea base aplicada, pruebas de drift en QA y acceso al NOC de QA |

Hola:

Les cuento lo que quedó hoy, para revisarlo juntos:

1. **Meraki tiene la línea base aplicada** (desde la consola R4, con respaldo y reversión):
   VLAN por función en 10.40.x.0/24 (usuarios, voz, servidores, Wi-Fi corporativo, invitados e
   IoT), firewall con segmentación y denegación explícita, bloqueo L7 y puertos sin uso apagados.
   La VPN al lab no cambió.
2. **Puertos de los switches (Isidora, para el DC):** 1 = MX, 23–24 = LACP (no tocar); 2–3 = AP
   (apagados hasta conectar el AP); 4–8 = usuarios; 9–10 = servidores; el resto está apagado. Si
   conectan algo en el DC, usen esos puertos o avísenme para habilitarlo.
3. **Alertas por correo:** Meraki ahora avisa a todos los administradores ante cambios de
   configuración, caída de equipos, conmutación del respaldo en caliente y DHCP no autorizado.
4. **Pruebas de drift en QA:** 17 escenarios (BGP, OSPF, VRRP, firewalls, L2 y controles
   negativos): todos detectados en unos 6 segundos, sin falsos positivos y revertidos.
5. **Acceso al NOC de QA:** cada uno tiene usuario propio, de solo lectura. La dirección y la clave
   se las envío por WhatsApp. El acceso público cierra el 30/10; si lo necesitamos después, lo
   vemos en la reunión.
6. **Motor:** el extractor de Meraki ahora ve L7 y puertos, y cada switch y MX tiene su propio diff
   en el NOC. Va en esta PR; PRD no se tocó.

Saludos,
**Giovanni (R4)**

**Siglas:** AP = Access Point (punto de acceso Wi-Fi) · DC = Data Center (centro de datos) ·
DHCP = Dynamic Host Configuration Protocol · L7 = capa 7 (aplicación) · LACP = Link Aggregation
Control Protocol (agregación de enlaces) · NOC = Network Operations Center · OSPF = Open Shortest
Path First · BGP = Border Gateway Protocol · VRRP = Virtual Router Redundancy Protocol ·
PRD = producción · QA = ambiente de pruebas

---

*Fin del mensaje 13.*

## Mensaje 14 — Cómo implementar Rollback, Actualizar SoT y el registro de acciones del NOC

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-26 |
| **De** | Isidora (R3) |
| **Estado** | `nuevo` |
| **Asunto** | Pasos para conectar el backend a los botones nuevos del NOC sin abrir un riesgo en PRD |

### Hola Cristian

Dejé en la rama `r3/isidora-dashboard-acciones` (PR a `main`) la parte de frontend de dos
botones nuevos del NOC: **Rollback** y **Actualizar SoT**. Están en la cabecera de cada equipo.
El motor todavía no tiene sus endpoints; mientras no existan, los botones solo muestran el error
de la API y no cambian nada. Te dejo cómo implementarlos de forma segura.

### 0. Antes que nada: no exponer estas acciones en PRD sin inicio de sesión

Hoy el NOC del lab se publica en el puerto 80, abierto a internet y sin usuario, y nginx reenvía
todo `/api/` al motor. Si agregamos los endpoints así, **cualquiera podría ejecutar un rollback
desde internet**. Hasta que PRD tenga HTTPS e inicio de sesión (lo que Giovanni ya probó en QA),
el `location /api/` de PRD debe dejar pasar solo lecturas:

```nginx
location /api/ {
  limit_except GET { deny all; }   # POST (rollback / actualizar SoT) bloqueado en PRD
  proxy_pass http://127.0.0.1:8000;
  # ... resto igual
}
```

Ya lo dejé incluido en `05_Laboratorio/Scripts_Setup/publicar-dashboard-ec2.sh`: si publicas el NOC
con ese script, nginx bloquea los POST mientras no haya HTTPS **y** archivo de usuarios
(`/etc/nginx/.htpasswd-netenforcer`, el mismo de QA). Con los dos, se habilitan solos.
Si publicas a mano, agrega el bloque de arriba.

### 1. Orden de trabajo

1. Revisar y fusionar el PR de `r3/isidora-dashboard-acciones` (solo frontend, documentación y
   el registro de ejemplo; no toca `03_Codigo_Fuente/`).
2. Implementar los endpoints en una rama tuya y probarlos **primero en QA**, avisándole a Giovanni
   antes (QA usa la SoT de la rama `qa/sot`).
3. Pasar a PRD solo cuando estén el HTTPS y el inicio de sesión (los pasos están en
   `05_Laboratorio/TLS_Dashboard_Local.md`). El script quita el `limit_except` por sí solo.

### 2. Endpoints que espera el NOC

El contrato completo, con ejemplos de petición y respuesta, está en
`11_Diseño_Dashboard/README.md` → «Botones Rollback y Actualizar SoT».

| Endpoint | Qué hace |
|----------|----------|
| `POST /api/devices/{id}/rollback` | Vuelve el equipo a la configuración de su SoT. |
| `POST /api/devices/{id}/sot/refresh` | Lleva la SoT del equipo a la última versión de Git y vuelve a comparar. No toca el equipo. |
| `GET /api/sot` | Última versión de la SoT en Git: `{ commit, branch, author, committedAt, message }`. |
| `GET /api/devices/{id}` | Agregar el campo `sot` con la versión de la SoT de ese equipo. |

Los dos POST reciben `trigger`, `confirm`, `operator` (campo Usuario), `reason` (campo Nota) y
`expectedLastCheck`. El rollback agrega `reviewed` con las líneas que el usuario vio. Los errores
van como `{ "detail": "texto para el usuario" }`, porque el NOC muestra ese texto tal cual.

### 3. Validaciones (en el backend, no solo en el NOC)

El NOC ya las pide, pero el frontend no es una barrera de seguridad. En **los dos** POST:

1. `trigger == "manual"` → si no, 400. Ningún proceso automático (pipeline, cron) debe llamarlos.
2. `confirm == id` del equipo → si no, 400.
3. `operator` no vacío y `reason` con 10 caracteres o más → si no, 400.
4. `expectedLastCheck` igual al último extract del equipo → si no, **409** (el equipo cambió
   después de que el usuario lo revisó).
5. Solo rollback: el equipo tiene que seguir en drift → si no, 409.
6. Una sola acción a la vez por equipo (un lock por `id`): si ya hay una en curso, 409.
7. `Content-Type: application/json`. Si viene un `Origin`, que sea el del dashboard (CORS ya usa
   `DASHBOARD_CORS_ORIGINS`). Esto evita que otra página dispare la acción en segundo plano.
8. Meraki (`meraki` y `meraki-*`): sugiero dejar el rollback bloqueado con 409 al principio, igual
   que `sot promote`, hasta probarlo en QA.

### 4. Qué hace cada acción

- **Rollback:** tomar la SoT del equipo (`sot_registry`), aplicarla con el mismo mecanismo de
  acceso que ya usa el extractor (FRR por `vtysh`, fw1 con `iptables-restore`), volver a extraer
  y a comparar, y responder con `verification.status`. El módulo `netenforcer/remediacion/` está
  vacío y es el lugar natural para esto (Fase 6).
- **Actualizar SoT:** traer la SoT desde Git como hace `sync-sot-github-ec2.sh`, solo para ese
  equipo, y volver a comparar. Responder `status: "applied"` si cambió el commit y `"no_change"`
  si ya estaba al día.
  **Ojo:** si como equipo preferimos que «Actualizar SoT» signifique *aceptar la configuración
  actual del equipo como nueva SoT*, eso ya existe como `sot promote`, con la Nota como ticket.
  El NOC sirve igual para las dos opciones; decidámoslo antes de que lo programes.

### 5. Registro histórico (obligatorio)

Cada intento, **aplicado o rechazado**, deja una línea JSON en un log que solo crece. Escríbela
antes de responder al NOC. El formato, el esquema SQLite (que no permite modificar ni borrar
filas), un log de prueba y un ejemplo real están en `11_Diseño_Dashboard/registro_acciones/`.

- Ruta sugerida en la EC2: `/opt/netenforcer/data/registro_acciones.jsonl` (configurable por `.env`).
- Ids: `RB-0001…` para rollback y `SOT-0001…` para actualizar SoT. La numeración sigue desde el
  último id del log aunque el motor se reinicie. El `auditId` de la respuesta es ese id.
- `client_ip`: tomarla de `X-Forwarded-For`, que pone nginx.
- Para cargarlo en la base: `python cargar_registro.py /opt/netenforcer/data/registro_acciones.jsonl --db acciones.db`.
- Cuando haya inicio de sesión, el `user` del registro debe salir de la sesión y no del campo
  Usuario del formulario. nginx ya lo envía en la cabecera `X-Remote-User` (confiar en ella solo
  porque el motor escucha en `127.0.0.1`). Si no coincide con `operator`, registrar los dos.

### 6. Publicar el NOC nuevo

El lab sirve el HTML con nginx en `/var/www/netenforcer-dashboard/index.html`, como lo publicaste
el 25-10. Basta con respaldar el actual y copiar el nuevo `NetEnforcer_Dashboard.html` como
`index.html`. En la EC2 **no** se usa `servir.py`: ese archivo es solo para correrlo en el PC con
HTTPS local, y ahora exige los certificados de mkcert (`05_Laboratorio/TLS_Dashboard_Local.md`).

### 7. Cómo verificarlo en QA

```bash
# Rechazos esperados (no deben cambiar el equipo y sí quedar en el registro)
curl -s -X POST -H 'Content-Type: application/json' -d '{"trigger":"cron","confirm":"r1"}' http://127.0.0.1:8000/api/devices/r1/rollback   # 400
curl -s -X POST -H 'Content-Type: text/plain' -d '{}' http://127.0.0.1:8000/api/devices/r1/rollback                                       # 415 o 400
# Desde el NOC: drift en r1 → Rollback → Usuario, Nota y escribir r1 → el equipo queda Conforme
tail -n 3 /opt/netenforcer/data/registro_acciones.jsonl
```

Y tests en `03_Codigo_Fuente/tests/` para cada validación (la CI pide un 80 % de cobertura) y
`black` + `flake8` como siempre.

Cualquier duda me escribes por aquí o por WhatsApp. Puedo revisar contigo el contrato antes de
que empieces.

Saludos,
**Isidora (R3)**

**Siglas:** CORS = Cross-Origin Resource Sharing · NOC = Network Operations Center ·
PRD = producción · QA = ambiente de pruebas · SoT = Source of Truth

---

*Fin del mensaje 14.*
