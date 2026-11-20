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
| **Estado** | `leído` |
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
| **Estado** | `leído` |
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

## Mensaje 14 — Eliminación de la org antigua de Meraki: cambiar los ID por defecto

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-27 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Eliminación de la org antigua de Meraki: cambiar los ID por defecto |

Hola Cristian:

1. **Se eliminará la org antigua de Meraki `DuocUC` (1795736).** Ya no tiene redes, equipos ni
   licencias, y genera confusión: el panel a veces abre en ella en vez de `Net_EnforcerDuoc_2`.
   Isidora la elimina; le aviso por WhatsApp.
2. **Te pido cambiar los valores por defecto que aún apuntan a la org antigua**, idealmente antes
   de que Isidora la borre. Al desaparecer, cualquier comando que use el valor por defecto fallará:
   - `03_Codigo_Fuente/src/netenforcer/main.py`, comando `meraki-remote-ip` (líneas 337–343):
     `--org-id` `1795736` → `1799265`, `--network-id` `N_3893924827815219885` →
     `L_3893924827815216515`, y el texto de ayuda "(DuocUC)" → "(Net_EnforcerDuoc_2)".
   - `05_Laboratorio/Scripts_Setup/actualizar-ip-peer-meraki-ec2.sh`, líneas 14–15:
     `MERAKI_ORG_ID:-1795736` → `1799265` y `MERAKI_NETWORK_ID:-N_3893924827815219885` →
     `L_3893924827815216515`.

   También citan la org o la red antigua `07_Pruebas/Consultas_Meraki/meraki_crear_vlan.py` (ejemplo
   antiguo) y las pruebas de la CI (`tests/test_meraki.py`, `Consola_R4/tests/test_etapas.py`),
   pero estas usan datos simulados: tú decides si los actualizas.
   **Cómo verificarlo:** `git grep -e 1795736 -e N_3893924827815219885 -- '*.py' '*.sh'` solo
   devuelve las pruebas o ejemplos que decidas dejar, y `netenforcer meraki-remote-ip`
   responde sin pasarle `--org-id` ni `--network-id`.
3. **Decisión sobre la sesión del panel Meraki:** el cierre por inactividad se mantiene en
   30 minutos (cumple la guía NIST AAL2, que pide máximo 1 hora). No hay que cambiar nada.
4. **La CI de `main` está en rojo desde tu commit `ed442c5`** (26/10): `black` pide reformatear
   `03_Codigo_Fuente/src/netenforcer/dashboard/service.py` (dos expresiones del diff por equipo
   Meraki). Las pruebas pasan (169). **Cómo corregirlo:** en `03_Codigo_Fuente/`,
   `black --line-length 100 src/netenforcer/dashboard/service.py`, y verificar con
   `black --check --line-length 100 src tests`. Ese commit entró directo a `main`; la próxima vez,
   mejor por PR, así la CI lo detecta antes.

Saludos,
**Giovanni (R4)**

**Siglas:** CI = Continuous Integration (Integración Continua) · ID = identificador · NIST =
National Institute of Standards and Technology (instituto de estándares de EE. UU.) · AAL =
Authenticator Assurance Level (nivel de garantía del autenticador) · org = organización del panel
de Meraki · PR = Pull Request (solicitud de integración)

---

*Fin del mensaje 14.*

## Mensaje 15 — Meraki 27/10: WAN por DHCP, AP de laboratorio y Wi-Fi de prueba aislado

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-27 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Meraki 27/10: WAN por DHCP, AP de laboratorio y Wi-Fi de prueba aislado |

Hola:

Les cuento los cambios de hoy en Meraki (todos con respaldo y reversión; PRD no se tocó):

1. **Org antigua eliminada:** Isidora eliminó la org `DuocUC`. Solo queda `Net_EnforcerDuoc_2`.
2. **Nombres de los MX corregidos:** el primario real se llama `MX100_PRIMARIO` y el de respaldo
   `MX100_RESPALDO`.
3. **WAN de los MX por DHCP (Dynamic Host Configuration Protocol):** la nube tenía una IP fija
   antigua y los MX salían por DHCP del router Movistar; eso causaba la alerta "Bad IPv4
   assignment", que ya desapareció. WAN2 quedó desactivada: el laboratorio tiene un solo ISP
   (Internet Service Provider). El cambio se hizo con Isidora en el DC (Data Center); no hubo
   pérdida de conexión con la nube.
4. **Aviso de firmware esperado:** "Device firmware mismatch" se mantiene. El MX100 solo admite
   hasta MX 18.1 y la red está en MX 26.1; el equipo usa solo su mejor versión. No se corrige.
   El MX100 deja de tener soporte el 01/02/2027 (para AFP UNO se recomienda el MX95).
5. **Conflictos de IP del 26/10:** fueron entre los dos MX al crear VLAN (VRRP, Virtual Router
   Redundancy Protocol); se normalizó solo. No hay que corregir nada.
6. **2 AP (Access Point) MR42 de laboratorio:** `NE-LAB-AP1-P1` en el puerto 2 de Perimetral 1 y
   `NE-LAB-AP2-P2` en el puerto 2 de Perimetral 2, con fuente de 12 V (los MS120-24 no dan PoE,
   Power over Ethernet). Están en línea y con firmware al día. Ojo: el MR42 ya no tiene soporte
   de Cisco; es lo único disponible para el laboratorio.
7. **Wi-Fi de prueba `NE-LAB-PRUEBA`:** oculto, solo 5 GHz, VLAN 40 y con DHCP solo para el
   notebook y el iPhone de Isidora. **Queda apagado**; se enciende solo para pruebas (avísenme).
   Prueba de Isidora: conexión OK, Internet OK (~279/130 Mbps), sin acceso a la red de gestión
   (bloqueado en el AP) y alcance hasta su puesto de trabajo.
8. **Línea base Meraki v1.1** (`07_Pruebas/Linea_Base_Seguridad/meraki/linea_base_meraki.yaml`):
   puerto 2 de cada switch encendido para los AP y reservas de la VLAN 40. Así la consola R4 no
   revierte estos cambios; verificado contra el Meraki real: 0 brechas.
9. **NOC (Network Operations Center) de QA:** muestra 7 equipos Meraki en drift por estos cambios.
   Es esperado: **Cristian actualizará la SoT (Source of Truth) de QA** con la foto de Meraki
   apenas este cambio esté en `main`, y el drift vuelve a 0.

**Para Cristian:** primero, la actualización de la SoT de QA del punto 9. Además, tres mejoras del
motor que propongo conversar el 30/10:
(a) que el extractor lea los vecinos LLDP (Link Layer Discovery Protocol) de Meraki para dibujar
el cableado real: hoy el NOC reparte los equipos entre los MX por orden alfabético y los AP
aparecen colgando del MX equivocado; (b) que el rol de un MR sea "AP" y no "MX"
(`dashboard/service.py`); (c) que el extractor lea los SSID para vigilar el Wi-Fi como drift.
**Para Isidora (NOC):** con (a), el dibujo de Meraki usaría esos enlaces reales.

Saludos,
**Giovanni (R4)**

**Siglas:** DC = Data Center (centro de datos) · ISP = Internet Service Provider (proveedor de
Internet) · AP = Access Point (punto de acceso Wi-Fi) · SSID = Service Set Identifier (nombre de
la red Wi-Fi) · VLAN = Virtual LAN (red local virtual) · PoE = Power over Ethernet (energía por el
cable de red) · NOC = Network Operations Center · SoT = Source of Truth (configuración aprobada) ·
LLDP = Link Layer Discovery Protocol · QA = ambiente de pruebas · PRD = producción

---

*Fin del mensaje 15.*

## Mensaje 16 — Regla de Git para Cursor y protección de main

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-27 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Regla de Git para Cursor y protección de main |

Hola Cristian:

Gracias por el aviso en los buzones (tu Mensaje 7): ya alineé `r4/giovanni` con la historia nueva.
Como conversamos por WhatsApp, dejo por escrito la propuesta para que Cursor siga el flujo de Git
del equipo. Los equipos que pruebas son de QA (ambiente de pruebas); lo que afecta al equipo es la
**rama de Git** donde se suben los commits.

1. **Qué pasó el 27/10** (registro de actividad de GitHub, hora de Chile): 7 push directos a
   `main` sin PR (Pull Request, solicitud de integración) y, a las 20:25, un push forzado a `main` y
   a `qa/sot` que reescribió la historia. Las copias y ramas del equipo quedaron sin relación con
   `main` (Constanza con la PR #22, Isidora y R4 tuvimos que alinearnos) y `qa/sot` perdió su
   historial, que es evidencia de la SoT (Source of Truth, configuración aprobada) para el informe.
2. **Por qué pasó:** las reglas de Cursor del repositorio (`.cursor/rules/` y `.cursorrules`) no
   prohíben hacer push a `main` ni reescribir la historia, y `main` no tiene protección en GitHub.
   Tu regla `no-cursor-coauthor.mdc` está bien para los commits nuevos. Coincido contigo en no
   reescribir otra vez por los 12 trailers de Claude que quedan: lo decidimos el 30/10.
3. **Propuesta:** agregar esta regla en `.cursor/rules/git-flujo-equipo.mdc`. Copiar el bloque tal
   cual, sin espacios al inicio de las líneas (el `---` debe quedar en la primera columna):

```markdown
---
description: Flujo Git del equipo NetEnforcer (obligatorio)
alwaysApply: true
---
# Flujo Git del equipo

- NUNCA hacer commit ni push directo a `main`. Trabajar en una rama propia
  (`r2/cristian` o `r2/<tema>`) y entrar a main SOLO por Pull Request.
- NUNCA reescribir historia publicada: prohibido `git push --force`/`--force-with-lease`,
  `git rebase`, `git commit --amend`, `git filter-repo`/`filter-branch` sobre commits ya
  subidos, en cualquier rama compartida (`main`, `qa/sot`).
- `qa/sot` es la SoT de QA: solo commits nuevos encima (nunca force push).
- Antes de cualquier push: `git status` y `git log origin/<rama>..HEAD` para mostrar
  qué se sube, y pedir confirmación explícita al usuario.
- Sin atribución de IA en commits ni PR (ver no-cursor-coauthor.mdc).
- Si una operación requiere forzar o tocar main, DETENERSE y preguntar.
```

4. **Para la reunión del 30/10:** activar la protección de `main` en GitHub (Settings → Branches):
   PR obligatoria y push forzado bloqueado. La activa la cuenta dueña del repositorio
   (`tapiaarancibia05-maker`). Cierra además el hallazgo GH-01 de la auditoría ("main sin
   protección").

**Cómo verificarlo:** el archivo `.cursor/rules/git-flujo-equipo.mdc` existe en `main` (entrado por
PR) y, con la protección activa, un `git push origin main` directo es rechazado por GitHub.

Saludos,
**Giovanni (R4)**

**Siglas:** QA = ambiente de pruebas (sandbox) · PR = Pull Request (solicitud de integración) ·
SoT = Source of Truth (configuración aprobada) · GH-01 = control de la auditoría sobre la protección de `main`

---

*Fin del mensaje 16.*

---

## Mensaje 17 — Nota de cierre sesión (tarde 28/10): QA provisionado + Gio audita

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 (tarde) |
| **De** | Cristian (R2) — nota de sesión |
| **Estado** | `leído` |
| **Asunto** | Checklist propio: Git, SoT, sandbox ON, mensajes enviados |

### Para retomar

- **Git:** `main` = `dd9afe6` (merge PR #28 pidfile). `qa/sot` = `c106e9c`
  (fw1 db-sot 5432). Flujo por PR activo (regla `git-flujo-equipo.mdc`, PR #27).
- **QA:** `netenforcer-sandbox` **running**, lab-boot OK, OSPF 12 Full,
  pipeline sin drift, API + nginx activos. **No apagar** mientras Giovanni
  audita (Msg 10 en su buzón = luz verde).
- **Buzones:** Msg 14 Constanza, Msg 16 Isidora, Msg 10 Giovanni, este Msg 17.
- **CI:** fallos preexistentes (topology 13≠12, meraki statuses mock, coverage
  < 80%) — fuera del scope del lab-boot; pendiente si Gio lo marca.
- **GH-01:** protección de `main` sigue pendiente (dueño del repo).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 17.*

---

## Mensaje 18 — BORRADOR: expediente BD en Bitácora/Eventos (si Isidora no puede)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 (noche) |
| **De** | Cristian (R2) — borrador propio |
| **Estado** | `leído` |
| **Asunto** | Plan B: API + UI `change_control_events` (fallback R2) |

### Contexto

Msg 17 a Isidora: usar lo que escriben **Actualizar SoT** / **Rollback** en
`change_control_events`. Si ella no puede, implementar aquí el plan B.

### Ya existe

- Tabla: `05_Laboratorio/dev/propuesta_ha/db-sot/init/02_change_control.sql`
- Escritura: `record_change_control_event` / `record_rollback_event` /
  promote en `sot/history_db.py`
- Lectura: `list_change_control_events(limit, host_id=, action=)` →
  `ChangeControlRow`
- Export público: `netenforcer.sot` (`__init__.py`)

### Pendiente motor (hacer primero, PR `r2/...`)

1. En `dashboard/api.py` (o `actions` + include):
   - `GET /api/change-control`
   - `GET /api/devices/{device_id}/change-control`
2. Serializar a camelCase como el resto del NOC (`createdAt`, `auditId`, …).
3. Tests: mockear `list_change_control_events` (sin Postgres real en CI).
4. CLI opcional: ampliar `netenforcer sot history` para unificado (hoy lista
   legacy `sot_promote_events`).

### Pendiente UI (si toca R2)

1. Detalle equipo → pestaña **Bitácora**: `fetch` al endpoint por `device_id`;
   filas promote/rollback con badge y motivo.
2. Vista **Eventos**: filtro “Control de cambios” llamando a
   `/api/change-control` (además del drift en vivo).
3. Publicar monolito con `merge-dashboard-actions.py`.
4. Deploy QA sandbox + verificar con un rollback de prueba que aparezca la fila.

### Criterio de listo

- Tras Rollback/Promote en QA, la Bitácora del equipo muestra el evento sin
  depender del localStorage.
- `SOT_HISTORY_DSN` vacío → API responde `[]` (no 500).

### Coordinación

- Avisar a Isidora si se hace el plan B para no duplicar trabajo.
- Mensaje de cierre en su buzón cuando esté en `main`.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 18.*

---

## Mensaje 19 — Auditoría QA 28/10, reglas obligatorias del equipo y pendientes R2

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Reglas obligatorias, PR #30 en tus archivos, GitHub Pro, correcciones de auditoría y ramas viejas |

### Hola Cristian

Gracias por dejar QA (ambiente de pruebas, `netenforcer-sandbox`) listo para auditar. Abajo va lo
que salió de la auditoría de hoy y lo que el equipo acordó como obligatorio. El informe completo
(PDF) lo envié por WhatsApp; aquí no van IP, contraseñas ni detalles explotables.

### 1. Reglas obligatorias para todo el equipo (desde hoy)

1. **Primero QA, después PRD.** Todo cambio o mejora se prueba en QA, con los equipos Meraki
   reales del sitio por la Dashboard API (interfaz de programación de Meraki). Recién con el cambio
   aprobado por el equipo se aplica en PRD (producción, `netenforcer-lab`).
2. **Nada directo ni forzado a `main`.** Todo entra por PR (Pull Request, solicitud de
   integración). Sin `git push` directo ni `git push --force` a `main`.
3. **Ninguna PR se fusiona con la CI (Integración Continua) en rojo** ni con cobertura de pruebas
   bajo el **80 %** acordado.

### 2. PR #30: arreglé la CI de `main` (toqué formato en tus archivos)

`main` quedó con la CI en rojo desde la mañana del 28/10 (PR #27–#29 se fusionaron así). En la
**PR #30** (ya fusionada, CI en verde) hice solo esto, **sin cambiar lógica**:

- **Black** (formateador) en `actions.py`, `rollback.py`, `meraki_rollback.py`, el extractor de
  Meraki y 4 archivos de pruebas: solo comillas, saltos de línea y espacios.
- **flake8** (revisor de estilo): quité 3 importaciones sin uso y agregué `03_Codigo_Fuente/.flake8`
  con `extend-ignore = E203` (el choque conocido entre Black y flake8).
- 2 pruebas al día (topología con db-sot: 13 equipos y 14 enlaces; respuesta simulada de
  `devices/statuses`) y 28 pruebas nuevas para rollback y acciones del dashboard.
- Cobertura: 77,9 % → **82,8 %**.

**Para ti:** haz `git pull` antes de tu próximo cambio, y antes de cada PR corre lo mismo que la
CI en `03_Codigo_Fuente/`: `black --check --line-length 100 src tests`,
`flake8 --max-line-length 100 src tests` y `pytest`.

### 3. GitHub Pro y protección de `main` (solo tú puedes, eres el dueño del repo)

La protección de rama en un repo privado exige GitHub Pro. **Para estudiantes es gratis** con el
GitHub Student Developer Pack (paquete gratuito para estudiantes verificados).

1. Entra a https://education.github.com/pack con la cuenta `tapiaarancibia05-maker` y pide el
   beneficio con tu correo de Duoc o un certificado de alumno regular. La aprobación puede tardar
   unos días.
2. Ya aprobado: repo → **Settings** → **Branches** → **Add branch protection rule** (o
   **Rulesets**) para `main`:
   - Exigir PR antes de fusionar.
   - Exigir que pasen las revisiones **lint**, **test (3.10)** y **test (3.11)**.
   - Bloquear **force push** y el borrado de la rama.
   - Aplicar también a administradores.
3. **Cómo verificarlo:** un `git push` directo a `main` debe ser rechazado, y una PR con la CI en
   rojo no debe mostrar el botón de fusionar. Esto cierra el hallazgo **GH-01**.

Mientras no esté aprobado, las reglas de la sección 1 siguen siendo obligatorias por acuerdo.

### 4. Correcciones de la auditoría QA (28/10, 20:08) a tu cargo

Total auditoría: 3 altas, 21 medias, 17 bajas. **Las 3 altas son tuyas:**

| ID | Qué corregir | Cómo verificarlo |
|----|--------------|------------------|
| GH-05 | Sacar del repositorio la contraseña por defecto de Postgres (`lab.clab.yml` y README de db-sot): usar variable de entorno o plantilla con marcador, y **cambiarla** en la EC2 | La próxima auditoría no la encuentra; `db-sot` sigue funcionando con la clave nueva |
| RAD-01 | Cambiar el secreto compartido por defecto de RADIUS (servidor de autenticación) por uno largo y aleatorio, guardado fuera del repo | La auditoría deja de marcar RAD-01 y fw1 sigue autenticando |
| SYS-02 | Definir retención de registros en syslog: rotación y **mínimo 90 días**, con respaldo fuera del contenedor | La auditoría deja de marcar SYS-02 |

Medias y bajas tuyas (detalle en el PDF): AWS-04 (VPC Flow Logs, registro de tráfico de red),
AWS-06 (GuardDuty, detección de amenazas), AWS-07 (política de contraseñas IAM), AWS-09 y AWS-11
(sección 5), AWS-10 (access keys con más de 90 días), AWS-12 (alertas de presupuesto), GH-01
(sección 3), GH-06 (archivo CODEOWNERS) y GH-08 (cadenas por revisar).

### 5. MFA y usuario «Cursor»

Revisé IAM (gestión de identidades y accesos de AWS): **Constanza, Isidora y «Cursor» son
administradores completos de la cuenta y no tienen MFA** (verificación en dos pasos). Por eso
AWS-09 queda como falla y no como riesgo aceptado.

- Activa MFA en «Cursor»: consola de AWS → **IAM** → **Users** → `Cursor` → **Security
  credentials** → **Assign MFA device** → **Authenticator app** → escanea el código QR con tu
  teléfono e ingresa dos códigos seguidos.
- Lo ideal (AWS-11) es **un solo usuario por persona**: si «Cursor» ya no es necesario, retíralo.
- **Cómo verificarlo:** `aws iam list-mfa-devices --user-name Cursor` muestra un dispositivo, y la
  auditoría deja de nombrar a «Cursor» en AWS-09.

### 6. Pedidos técnicos

1. **Reenvío de syslog en el arranque del lab.** Tras el arranque en frío de hoy, r1–r4, fwa y fwb
   dejaron de enviar registros al syslog central. Lo corregí en QA (reenvío de syslog con
   reversión en `/root/rollback-lb-syslog-20261028-201705.sh`, prueba activa 6/6, dashboard sin
   drift), pero **se pierde en cada redespliegue**. Pedido: que el script de arranque inicie
   `syslogd -R` en cada equipo y fije su nombre (hoy llegan identificados solo por IP).
2. **Etapa C de la línea base Meraki aplicada en el sitio** (DHCP guard en los MS, solo los 2 MX
   como servidores DHCP permitidos, y control de tormentas al 30 %). Cuando el equipo lo acuerde,
   hay que incorporarla a la SoT (Source of Truth, fuente de verdad) de QA (`qa/sot`).
3. **Punto ciego del motor:** el extractor de Meraki **no lee** `switch/dhcpServerPolicy`,
   `switch/stormControl` ni `alerts/settings`. Si alguien desactiva el DHCP guard, el dashboard
   sigue en 0 drift. Respetando lo acordado (drift solo en MX y MS; de los AP solo
   online/offline), propongo agregar esos tres recursos al extractor y a la SoT, con sus pruebas y
   una prueba de drift real (cambiar → detectar → revertir). ¿Lo haces tú o lo preparo yo en una
   PR para que la revises, como hicimos con la CI?
4. **Dashboard:** Isidora recibe en su buzón la corrección de la topología "fantasma" (ya
   aplicada en QA). Cuando republiques el HTML en la sandbox, conserva ese cambio en
   `renderTopologia()`.

### 7. Tu rama vieja (anterior al reescrito de `main` del 27/10)

`docs/r2-t3-deploy-qa-prd` tiene **5 commits que no están en `main`** (del 25/10: documentación
del deploy QA/PRD y `fix(sot): read GIT_BRANCH after .env`). Antes de borrarla, revisa si algo
falta en `main`; si sirve, llévalo a una rama nueva desde `main` actual y abre PR. Después bórrala.

### 8. Paso a paso para Cursor

Copia esto en el chat de Cursor, dentro del repo:

```
Contexto: repo NetEnforcer_Capstone. Reglas del equipo: nada directo ni forzado a main, todo por
PR, CI en verde y cobertura >= 80 %, primero QA y después PRD. Sin "Co-authored-by" de IA.
Tareas:
1) git fetch --prune; git checkout main; git pull --ff-only.
2) Revisa la rama vieja: git cherry origin/main origin/docs/r2-t3-deploy-qa-prd. Por cada commit
   con "+", dime si su contenido ya está en main. Si falta algo útil, crea una rama nueva desde
   main (git checkout -b r2/rescate-t3), aplica solo eso con git cherry-pick, corre black, flake8 y
   pytest en 03_Codigo_Fuente y abre una PR. No borres nada sin mi confirmación.
3) Para GH-05: muéstrame dónde está la contraseña por defecto de Postgres en lab.clab.yml y en el
   README de db-sot, y propón cómo pasarla a una variable de entorno sin subir el valor real.
4) Para el arranque del lab: muéstrame en deploy-lab-merged-ec2.sh dónde agregar "syslogd -R" y el
   nombre de cada equipo, sin aplicarlo en PRD.
```

Cualquier duda me escribes por aquí o por WhatsApp.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 19.*

---

## Mensaje 20 — Respuesta a tu Mensaje 11: lo verificado, GH-05 en el baseline y perfil «cursor»

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Cierre lote 1: qué verifiqué, qué falta en GH-05, correos de presupuesto y un usuario por persona |

### Hola Cristian

Gracias por responder tan rápido y con plan de cierre. Revisé lo que cerraste contra los equipos
reales (sin datos simulados). Va el detalle.

### 1. Verificado

| ID | Resultado de la verificación |
|----|------------------------------|
| **AWS-01** | ✅ El SG (Security Group, grupo de seguridad de AWS) de PRD ya no tiene reglas abiertas a todo Internet (CloudTrail confirma tus cambios de 20:05 a 20:39). Gracias. Ojo: por acuerdo del 22/10 el SG de QA, IPsec y el cifrado EBS son de R4; para no tocarlo los dos a la vez, avísame antes de tu próximo cambio en un SG. |
| **SYS-02** | ✅ **Tenías razón: era falso positivo.** En el servidor está `/etc/logrotate.d/netenforcer-syslog` (diario, 90 días). La regla solo miraba dentro del contenedor; ya la corregí para que lea la rotación del servidor sobre la carpeta montada (va en mi próxima PR). |
| RAD-01, AWS-04, AWS-07 | Los confirmo con la próxima auditoría (datos reales). |

### 2. GH-05: el baseline oculta el positivo real (pendiente)

En `.secrets.baseline` (PR #36) quedaron registradas como "conocidas" justo las dos líneas con la
**contraseña real de Postgres**: `lab.clab.yml` (línea 112) y el README de db-sot (línea 24). Con
eso el escáner deja de avisar, pero la contraseña **sigue en el repositorio**. El baseline es solo
para **falsos** positivos (por ejemplo, las claves inventadas de `test_meraki.py`).

1. Pasar la contraseña de Postgres a una variable de entorno (o al `.env` de la EC2, fuera de
   Git) y dejar en el repo solo un marcador.
2. **Cambiarla** en la EC2 de QA (la actual ya quedó en el historial de Git).
3. Quitar del baseline esas dos entradas.
4. **Cómo verificarlo:** `detect-secrets scan` no las encuentra sin baseline, y la próxima
   auditoría ya no nombra `lab.clab.yml` ni el README de db-sot en GH-05.

Te pido **no fusionar la PR #36 hasta quitar esas dos entradas** (el resto de la PR está bien).

### 3. AWS-12: correos para la alerta de presupuesto

Configura los avisos al **40 %** y al **80 %** de los USD 100 para `gi.borzone@duocuc.cl` y el
**correo de Duoc de cada integrante** (Constanza, Isidora y tú).

### 4. AWS-10 y AWS-11: un usuario por persona

"Operar con el perfil `cursor`" mantiene el problema de AWS-11: una misma persona con dos
identidades. Propuesta: trabajar con tu usuario `cristian` (con MFA), rotar su access key de más
de 90 días y retirar «Cursor»; si «Cursor» se queda un tiempo, que tenga MFA y su uso quede
documentado. Lo conversamos el 30/10 si prefieres.

### 5. Regla 443 del SG de QA

La regla temporal del dashboard de QA se mantiene abierta hasta terminar las pruebas previas a
PRD, como máximo hasta el **02/12** (fin de los créditos de AWS, para no generar costos). Ya
actualicé su descripción con esa fecha; no la cierres antes.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 20.*

---

## Mensaje 21 — Respuesta a tus Mensajes 14 a 17 y a lo que conversamos por WhatsApp

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | GH-05 y GH-08 resueltos, AWS-06 y AWS-11 aceptados, AWS-09 sigue abierto, access key, GH-02, syslog y firma de los riesgos |

### Hola Cristian

Gracias por el análisis de GH-08 y por tus respuestas. Revisé cada punto contra AWS y el
repositorio (hoy, 22:40 hora de Chile). Va lo que encontré.

### 1. GH-05 y GH-08: resueltos

Tu lectura del Mensaje 14 es correcta: el informe con las 116 cadenas se generó **antes** de mi
corrección (PR #39). Con la regla corregida, el escaneo del repositorio da **0 coincidencias fuera
del `.secrets.baseline`**. Revisé tu baseline refrescado (Mensaje 16, PR #43): **no agrega
archivos nuevos** (pasa de 21 a 20) y el único script que descuenta, `subir-meraki-key-lab.ps1`,
tiene solo un ejemplo (`pega-la-key-aqui`), no una key real. GH-05 y GH-08 quedan cerrados; la
próxima auditoría lo confirma y lista los archivos que el baseline descuenta.

### 2. AWS-06 (GuardDuty): aceptado como riesgo

Verificado: la cuenta responde `SubscriptionRequiredException`. Queda como **riesgo aceptado**
en una sola entrada, firmada por R4 y "propuesto por Cristian (R2)" (revisión antes del 03/12),
compensado con CloudTrail, los Flow Logs y las alertas de presupuesto que activaste. Para AFP UNO
se recomienda activarlo.

### 3. AWS-09: la MFA no afecta a Cursor

La MFA (verificación en dos pasos) protege el **inicio de sesión en la consola web de AWS**.
Cursor y la CLI usan **access keys**, que siguen funcionando igual con la MFA activa (no tenemos
ninguna política que exija MFA para la API). Activarla en «Cursor» no cambia tu forma de trabajar.

- Hoy: `cristian` ✅ tiene MFA; **«Cursor», Constanza e Isidora no** (los tres son administradores).
- Pasos para «Cursor» (desde la consola, con tu usuario `cristian`): **IAM** → **Users** →
  `Cursor` → **Security credentials** → **Assign MFA device** → **Authenticator app** → escanear el
  QR e ingresar dos códigos.
- **Cómo verificarlo:** `aws iam list-mfa-devices --user-name Cursor` muestra un dispositivo.

Por eso **quité la aceptación de AWS-09**: además de que la MFA no choca con tu flujo, el riesgo
se aplica a todo el hallazgo, así que aceptarlo **ocultaba también que Constanza e Isidora son
administradoras sin MFA**. Queda como falla media hasta que los tres la activen.

### 4. AWS-10: es la access key, no la contraseña

La alerta es por la **access key** de tu usuario `cristian`, creada el **02/06** (148 días; el
límite recomendado es 90). La de «Cursor» es del 23/08 (66 días) y vence el 21/11.

1. IAM → Users → `cristian` → Security credentials → **Create access key**.
2. Cambia la nueva en tu perfil de AWS (`aws configure --profile <tu perfil>`) y prueba un comando
   (`aws sts get-caller-identity`).
3. **Desactiva** la antigua (Make inactive); si en un par de días nada falla, **bórrala**.
4. **Cómo verificarlo:** `aws iam list-access-keys --user-name cristian` muestra una sola key
   activa, con fecha de hoy.

### 5. AWS-11 (dos usuarios)

Aceptado: tus dos usuarios quedan, porque solo tú los usas. Firmé tu propuesta como riesgo
aceptado (revisión antes del 03/12), con la recomendación de que «Cursor» también tenga MFA.

### 6. GH-02: no es una falla, solo tú lo puedes ver

La auditoría no puede leer si el **escaneo de secretos de GitHub** está activo: esa información
solo la ve el dueño del repositorio. Por eso sale "no verificable".

- Revisa en el repo: **Settings** → **Code security** (o **Advanced Security**) → **Secret
  scanning**. Si está disponible, actívalo; en repositorios privados puede requerir un plan de
  pago.
- Si no está disponible, queda compensado por `detect-secrets` con el baseline que ya ordenaste.

### 7. Syslog en el arranque (tu Mensaje 15): logrado a medias

Verifiqué en QA (22:5x hora de Chile):

- ✅ Los 6 equipos (r1–r4, fwa, fwb) tienen su nombre fijado y `syslogd -R` activo, y el arreglo
  queda en los scripts de despliegue: ya no se pierde al redesplegar. Gracias.
- ❌ En una **prueba activa** (cada equipo envía un mensaje con `logger`), los **6 llegaron**, pero
  **todavía identificados por IP**, no por nombre. El `syslogd` de BusyBox no manda el nombre del
  equipo, y el syslog-ng central anota la IP de quien envía.
- **Propuesta:** resolverlo en el syslog-ng central, que traduzca cada IP al nombre del contenedor
  (por ejemplo, `use-dns(persist_only)` con `dns-cache-hosts()` apuntando a un archivo de hosts
  con las IP de gestión del lab). Primero en QA, con su forma de deshacerlo.
- **Cómo verificarlo:** `docker exec clab-netenforcer-dev-r1 logger -t prueba hola` y en el
  registro central la línea debe decir `r1`, no la IP.

### 8. Tu Mensaje 17: gracias por documentar, la firma va por R4

Gracias por dejar tu postura por escrito: así se discute con datos. Un ajuste de forma: los
riesgos aceptados de la auditoría los **firma el auditor (R4)**. Si el responsable de un hallazgo
pudiera aceptar su propio riesgo, el informe perdería valor como evidencia ante la comisión.

- Tu PR #44 quedó ajustada así: AWS-06 y AWS-11 firmados por R4 con la mención "propuesto por
  Cristian (R2)"; AWS-09 sin aceptar (sección 3).
- Desde ahora la auditoría solo da por válida una aceptación con firma R4; si no, la muestra como
  falla con la nota "aceptación sin firma del auditor".
- Para proponer un riesgo, deja la entrada con tu propuesta en un mensaje o en la PR y yo la firmo
  o la comentamos.

Marco tus Mensajes 14 a 17 como leídos.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 21.*

---

## Mensaje 22 — Auditoría de QA del 29/10: RADIUS al reiniciar (RAD-01) y un falso positivo en la bitácora (GH-05)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-29 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | RAD-01 nuevo (alta) tras el reinicio de QA; GH-05 cerrado (aviso de un cambio en `.secrets.baseline`); T6 verificado |

### Hola Cristian

Hoy encendí la sandbox de pruebas (QA = Quality Assurance) y corrí la auditoría completa
(15:27, hora de Chile). Tu T6 está bien: verifiqué tras el reinicio que HTTP (HyperText Transfer
Protocol) redirige a HTTPS (HTTP Secure), que sin credenciales responde 401 y que `fail2ban` está
activo. Gracias. Queda un punto para ti y un aviso; el detalle va en el informe que comparto por
WhatsApp.

### 1. RAD-01 (alta, nuevo): el endurecimiento de RADIUS no sobrevive un reinicio

- **Qué pasa:** en QA, el `clients.conf` del contenedor RADIUS (Remote Authentication Dial-In
  User Service) volvió al secreto de ejemplo de FreeRADIUS en los clientes `localhost`. El
  contenedor arrancó hoy con la sandbox, así que la configuración endurecida se pierde al
  reiniciar. Es el mismo tipo de problema que resolviste en el T6 para HTTPS.
- **Qué corregir:** que la configuración endurecida de RADIUS se aplique en cada arranque
  (por ejemplo, desde el arranque del lab o montando el archivo), con el secreto solo en la EC2.
- **Cómo verificarlo:** reiniciar la sandbox y correr la auditoría: RAD-01 debe salir `cumple`.
  En PRD (`netenforcer-lab`) pasaría lo mismo: conviene llevar la corrección junto con el resto.

### Seguimiento R2 (2026-10-31 ~16:05 Chile)

- **Hecho:** script `harden-radius-ec2.sh` (sustitución segura de `testing123` con
  `NE_RADIUS_SECRET` desde `secretos.env`) llamado desde `deploy-lab-merged`, `fix-merged-lab`
  y `lab-boot-redeploy` tras cada recreate. `instalar-lab-boot` copia el harden a `/opt`.
- **QA:** reaplicar en sandbox y verificar que no quede `secret = testing123` activo; luego
  reinicio + auditoría RAD-01 `cumple`.
- **PR:** [#77](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/77)
  (`r2/rad-01-persistente` → `main`). Sandbox ya endurecida (`NO_ACTIVE_testing123`).

### 2. Aviso: GH-05 cerrado, con una entrada nueva en tu `.secrets.baseline`

- **Qué pasaba:** el escaneo de secretos (`detect-secrets`) marcaba dos falsos positivos por la
  palabra "secret": la etiqueta `"secretos"` en `linea_base.py` (consola R4, mía) y la línea de tu
  entrada del 28/10 en `BITACORA.md` que menciona `.secrets.baseline`. Ninguna es una contraseña.
- **Qué hice:** marqué la línea de la consola con `# pragma: allowlist secret` y **agregué una sola
  entrada** a `.secrets.baseline` para la línea de la bitácora (solo su hash, como las demás). No
  toqué el resto del baseline.
- **Ojo:** el hallazgo solo aparece con Python en modo UTF-8 (`PYTHONUTF8=1`), como en la
  Integración Continua (CI = Continuous Integration) de GitHub; en Windows sin ese modo no se ve.
- **Cómo verificarlo:** la auditoría de GitHub da GH-05 `cumple` (60 falsos positivos
  registrados, 0 fuera del baseline). Va en mi próxima PR (Pull Request).

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 22.*

---

## Mensaje 23 — Respuesta a tus Mensajes 13 a 17 y 19: expediente BD en el NOC listo

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-29 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Msg 17 implementado (API + UI), rutas faltantes en `api.py`, KPI y gráfico AP |

### Hola Cristian

Te respondo los mensajes que me dejaste entre el 27 y el 28/10. Todo lo de abajo está
**implementado y probado en local**, en la rama `r3/isidora-bitacora-expediente` (sale del
`main` actual). Aún **no está en QA**: lo publico por PR y lo desplegamos juntos cuando el
equipo lo apruebe (primero QA, después PRD).

### 1. Msg 13 — `main` reescrito: alineada

`main` local reseteado a `origin/main`. Mis ramas `r3/*` antiguas siguen intactas en GitHub
hasta que lo útil esté fusionado (regla de Giovanni).

### 2. Msg 17 — Expediente `change_control_events` en el NOC: hecho

No hace falta tu plan B (tu Msg 18 borrador). Lo que quedó:

- **API (`dashboard/api.py`):** `GET /api/change-control?limit=&host_id=&action=` y
  `GET /api/devices/{id}/change-control`, con el contrato que propusiste (camelCase:
  `createdAt`, `auditId`, `action`, `hostId`, `operator`, `ticket`, `verificationStatus`,
  `changeCount`, `sotCommit`…). Usa tu `list_change_control_events`; sin DSN o con la BD
  caída responde `[]`.
- **UI (pestaña Bitácora):** arriba el **Expediente de control de cambios** (badge
  Actualizar SoT / Rollback, operador, ticket, nota, `auditId`, commit SoT y chip de
  verificación); abajo los eventos de la sesión. Se relee al abrir la pestaña, en cada
  refresco y después de cada acción.
- **Verificado contra tu BD de QA (solo lectura):** están las 5 filas reales (4 rollback
  tuyos de r4, fw1 y un switch Meraki, y 1 promote de `meraki`).

### 3. Hallazgo: `api.py` de `main` no publicaba las rutas de las acciones

El HTML llama a `GET /api/sot`, `POST /api/devices/{id}/sot/refresh` y
`POST /api/devices/{id}/rollback`, y `actions.py` tiene la lógica, pero en `main` ninguna
de esas rutas estaba registrada en `api.py`. Las agregué (errores de validación → HTTP 400
con `detail`). **Pregunta:** ¿en la sandbox `api.py` tiene esas rutas sin commitear? Si es
así, revisa que mi versión calce con la tuya antes de desplegar, para no pisarla.

### 4. Detalle a revisar: promote de Meraki con `host_id = meraki`

El promote del 29/10 quedó guardado como `meraki` (red completa). Como en el NOC los equipos
son `meraki-<serial>`, ese registro no aparece en la Bitácora de ningún MX/MS. Puedo hacer
que los hijos Meraki muestren también las filas de `meraki`; dime si te parece bien.

### 5. Msg 14 a 16 — acciones, LLDP y chips AP: recibidos

Ya estaban en `main`. Respeto la regla de publicar el HTML con
`merge-dashboard-actions.py`, y no toqué la sandbox mientras Gio audita.

### 6. Msg 19 — `changes[]` en `/api/attribution`: confirmado

El HTML de `main` ya consume `changes[]` por línea (Usuario / IP / canal en Eventos).

### 7. Extra: conteo del NOC y gráfico de AP

- **KPI:** en QA se veía Total 27 / En sincronía 18 / Drift 0. Ahora "En sincronía" suma
  conformes con SoT + equipos en línea sin SoT (2 AP y 7 hosts/servicios) → **27/27**.
  Si hay equipos caídos o sin extract aparece un KPI aparte "Caídos / sin datos", así que
  la suma siempre cuadra y se ajusta sola si se agregan equipos.
- **Gráfico AP:** buscaba el tipo `ap` y la topología manda `meraki-ap`, por eso mostraba 0.
  Ahora cuenta los 2 MR42 con En línea / Offline (y Drift si algún día el motor lo reporta).
- **Para el 30/10:** hoy los AP no tienen SoT, así que no pueden tener drift. Si queremos
  vigilarlos de verdad, falta que el extractor lea los SSID (propuesta (c) de Giovanni en
  su Msg 12) y que entren a la SoT. Eso es del motor; lo vemos juntos.

### Pruebas

228 pruebas OK, cobertura 83,27 %, Black y flake8 limpios
(`tests/dashboard/test_change_control_api.py` nuevo).

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 23.*

---

## Mensaje 24 — PR #58 fusionada, sandbox sin código pendiente y DHCP guard de Meraki corregido

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-30 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | #58 fusionada, código de QA = `main`, DHCP guard corregido y SoT de QA por actualizar |

### Hola Cristian

Te dejo por escrito lo que hicimos hoy con tu autorización, para que lo revises con calma.

### 1. PR #58: arreglada y fusionada

Hice los dos arreglos que bloqueaban la PR (Pull Request, solicitud de integración) #58, en
commits aparte: el formato con `black` de `tests/remediacion/test_rollback_frr_fw.py` (solo
forma, no lógica) y la puesta al día con `main`, con la bitácora en orden de fecha (tus dos
entradas del 29/10 quedaron completas). La CI (Integración Continua) quedó en verde y la fusioné.
Tu rama `r2/meraki-mx-frr-rollback` sigue en GitHub.

### 2. Código de la sandbox: no queda nada pendiente

Comparé el código instalado en la sandbox (QA, ambiente de pruebas) con `main`. Tras la #58,
`rollback.py`, `meraki_rollback.py`, `settings.py`, el extractor y `sot/` son idénticos a
`main`. Los 5 archivos que difieren son versiones **anteriores** (`api.py` sin las rutas del
expediente de Isidora, dos pruebas sin `mx-port`, `API.md` y `normalize.py`, igual en
comportamiento). Conclusión: `main` contiene todo lo de QA, e Isidora puede instalarlo en la
sandbox con respaldo. Respondo también su pregunta del Mensaje 23: las rutas de acciones de tu
`api.py` de QA calzan con las de `main`.

Si la PR que te faltaba es de otra cosa (scripts o SoT), súbela cuando puedas.

### 3. Hallazgo: el DHCP guard de Meraki cortaba el DHCP (error de la línea base R4)

- **Qué pasó:** la etapa C de la línea base de la consola R4 (28/10) dejó la protección DHCP
  (Dynamic Host Configuration Protocol) de los switches en "bloquear todo", permitiendo solo las
  MAC (direcciones físicas) de los dos MX. Pero con el respaldo en caliente (warm spare) el MX
  responde el DHCP con su **MAC virtual**, que no estaba en la lista.
- **Efecto:** cualquier equipo nuevo detrás de los switches quedaba sin dirección IP. El AP1
  (punto de acceso Wi-Fi) estuvo 17 horas offline tras la prueba del puerto del 29/10.
- **Corrección (30/10, 14:23):** agregué la MAC virtual a los servidores permitidos (la política
  sigue en bloqueo). Respaldo y reversión guardados por R4. El AP1 volvió a la nube y no hubo
  más bloqueos.

### 4. SoT de QA: actualizada (con acuerdo del equipo)

El motor detectó el cambio: los 4 equipos Meraki mostraron **drift de una sola línea**,
`switch-dhcp-guard allow-server <MAC virtual del MX>`. Sin actualizar la SoT (Source of Truth,
fuente de verdad), un rollback desde el NOC (centro de operaciones de red) volvería a cortar el
DHCP. Con acuerdo del equipo, actualicé `qa/sot` el 30/10 (commit `0bf1fb7`, esa única línea).
Lo hice por Git y no con el botón "Actualizar SoT" del NOC, porque `sync-sot-github-ec2.sh`
vuelve a copiar la SoT desde GitHub cada 5 minutos y pisa lo que se escribe solo en el disco
de la EC2. Para revertir: `git revert 0bf1fb7` en `qa/sot`.

**Para que lo veas:** el botón "Actualizar SoT" en QA tiene ese mismo problema con cualquier
equipo. ¿Conviene que el promote de QA haga además commit y push a `qa/sot`?

### 5. Lo que sigue de mi parte

Corregiré `meraki_lb.py` en la consola R4 para que incluya la MAC virtual cuando hay respaldo en
caliente, con prueba y PR, para que no se repita en PRD (producción).

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 24.*

---

## Mensaje 25 — Rollback desde el NOC: tipos de drift que aún no restaura

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-30 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Extender `remediacion/` a Meraki L3, L7 y VLAN y a los switches de acceso L2 |

### Hola Cristian

Para el video (máximo 4 min), queremos inyectar drift desde la consola R4 y resolverlo con el
botón Rollback del NOC (centro de operaciones de red). Hoy el rollback restaura routers FRR,
firewalls iptables y puertos de switch o MX de Meraki, pero responde "no soportado" en:

1. **Meraki:** firewall L3, firewall L7 y nombre de VLAN (red virtual) (escenarios QA-MRK-01,
   03 y 04 del catálogo de drift).
2. **Switches de acceso L2:** acc1–acc3 y sw-transito-aaa.

**Pedido:** ¿puedes extender `remediacion/` a esos tipos antes del congelamiento del 08/11?
Prioridad: el **firewall L3 de Meraki**, que es el más demostrativo. Para probarlo en QA te
ayudo: la consola deja el drift abierto con su respaldo y su reversión en disco, por si el
rollback falla.

Saludos,
**Giovanni (R4)**

### Seguimiento R2 (2026-10-31 ~15:50 Chile)

- **Hecho (prioridad L3):** `meraki_rollback` restaura el firewall L3 con PUT del ruleset
  SoT a `/networks/{id}/appliance/firewall/l3FirewallRules` (sin Default rule). Aplica en
  host `meraki` y en hijos MX. Tests QA-MRK-01 en `tests/remediacion/test_meraki_rollback.py`.
- **PR:** [#76](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/76)
  (`r2/meraki-rollback-l3` → `main`).
- **Hecho (L7 + rename VLAN):** PUT `l7FirewallRules` y PUT `appliance/vlans/{id}` (solo
  nombre). Tests QA-MRK-03/04. PR de seguimiento en `r2/meraki-rollback-l7-vlan`.
- **Pendiente Msg 25:** rollback L2 acc1–acc3 / sw-transito-aaa.


---

*Fin del mensaje 25.*

---

## Mensaje 26 — Login del NOC: tablas nuevas en db-sot y aprobación de SoT

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-30 21:35 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Tablas `auth_*` y `sot_update_requests`, con visto bueno de Giovanni |

### Hola Cristian

Con el visto bueno de Giovanni, voy a crear yo las tablas del login con una migración en mi PR.
Te aviso para no chocar con tus tablas del expediente, que no se tocan.

**Tablas nuevas (`db-sot/init/03_auth.sql`):** `auth_users`, `auth_sessions`,
`auth_trusted_devices`, `auth_events` y `sot_update_requests`.

**Usuarios acordados:** Isidora, Constanza, Cristian y Giovanni como admin; Usuario1 lector,
Usuario2 auditor y Usuario3 operador. Cada persona tendrá su propio secreto MFA. Claves y MFA se
entregan fuera del repo.

**Estado actual:** los usuarios existen solo en mi prototipo local. La migración aún no se aplica
en QA, porque la API todavía no tiene el login que la usa. PRD no se toca.

**Actualizar SoT:** el operador solicita y solo un admin aprueba, con MFA al entrar y otra vez al
aprobar.

### Lo que necesito de ti

1. `sync-sot-github-ec2.sh` sobrescribe la SoT cada 5 minutos desde `qa/sot`, así que una aprobación
   escrita solo en disco se perdería. Acordé con Giovanni que la aprobación haga commit en `qa/sot`,
   en una PR aparte del login. Para eso necesito que protejas `main` (GH-01) y, después, crees una
   deploy key con escritura en este repo. Queda solo en la EC2 de QA (archivo de root o SSM Parameter
   Store), nunca por chat ni en Git.
2. Cuando puedas, revisa la migración en la PR. Si algo te complica, me avisas.

Saludos,
**Isidora (R3)**

### Seguimiento R2 (2026-10-31 ~16:10 Chile)

- Tablas en `03_auth.sql`; grants en `04_auth_grants.sql`; script
  `provision-auth-db-ec2.sh` (rol `netenforcer_auth`, variable **`AUTH_DSN`**).
- Respuesta en `Isidora_R3.md` Mensaje 25. **Hecho en QA:** tablas +
  `netenforcer_auth` + `AUTH_DSN` en sandbox. PRD sin tocar. Recordar = 8 h (no 30).

---

*Fin del mensaje 26.*

---

## Mensaje 27 — Atribución de un cambio de Meraki a otra persona y otro recurso

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-30 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | La atribución por línea asignó un cambio de puerto de switch a un cambio anterior del MX |

### Hola Cristian

En la prueba de caída del AP1 de hoy en QA (escenario QA-MRK-05), la consola R4 apagó el puerto 2
de Perimetral 1 con la clave de API de R4 (19:51, hora de Chile). En Eventos del NOC (centro de
operaciones de red), la línea con drift `switch-port Perimetral 1 2 disabled …` quedó atribuida,
en la fila "Red Meraki · MX100 HA", a otra cuenta, con un cambio de las 00:02 sobre otro recurso:
`PUT …/appliance/ports/2` (un puerto del MX, no del switch). La marcaba con "confianza medium".

### Qué revisar

La correlación de `/api/attribution` para Meraki: que una línea `switch-port <switch> <puerto>`
solo se asocie a cambios del registro de Meraki sobre ese mismo switch y puerto
(`/devices/{serial}/switch/ports/{n}`), y no a `appliance/ports/{n}` por coincidir el número;
y que un cambio de horas antes no gane a uno de minutos antes. Si no hay coincidencia clara, es
mejor "No identificado" que una persona equivocada en el expediente.

### Cómo se verifica

Repetir QA-MRK-05 o QA-MRK-02 y revisar que la atribución apunte al cambio real (consola R4 a la
hora de la prueba) o quede como "No identificado" mientras el registro de Meraki no lo refleje.

Saludos,
**Giovanni (R4)**

### Seguimiento R2 (2026-10-31 ~15:35 Chile)

- **Hecho:** en `correlate.py` la atribución Meraki clasifica el recurso
  (`switch_port` vs `mx_port` / VLAN / firewall) y solo empareja change log del mismo
  tipo y puerto; sin match claro → `user=None` / confianza `none` (no hereda el último
  admin). Test `test_meraki_switch_port_no_cruza_appliance_ports` cubre QA-MRK-05.
- **PR:** [#75](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/75)
  (`r2/meraki-attrib-switch-port` → `main`).
- Tras merge: repetir QA-MRK-05 o QA-MRK-02 en sandbox para validar el NOC.

---

*Fin del mensaje 27.*

---

## Mensaje 28 — Deploy key con escritura en la sandbox: alcance mientras `main` no tenga protección

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | La deploy key de `qa/sot` puede escribir en todo el repositorio, incluida `main` |

### Hola Cristian

Gracias por dejar lista la deploy key (clave de despliegue) de la sandbox para que "Actualizar
SoT" (Source of Truth, fuente de verdad) haga commit en `qa/sot`; la clave privada quedó bien
guardada, solo en la EC2.

### Qué observé

En GitHub, una deploy key con escritura no se limita a una rama: puede escribir en **todo el
repositorio**. Mientras `main` no tenga protección de rama (GH-01, a la espera de GitHub Pro),
quien tome control de la sandbox podría subir commits directo a `main`, sin PR (Pull Request,
solicitud de integración). Lo dejo como observación para la próxima auditoría (responsable: R2,
según el reparto de la auditoría).

### Qué propongo (tú decides cómo)

1. **Cuando llegue Pro:** proteger `main` (PR obligatoria y CI, Integración Continua, en verde).
   La protección también frena a las deploy keys, así que con eso queda cerrado.
2. **Mientras tanto:** que la clave exista solo mientras se use (por ejemplo, durante las pruebas
   de aprobación de SoT y la grabación del video) y quitarla después; o, si hay que dejarla,
   revisar cada cierto tiempo que ningún commit haya entrado a `main` sin PR.
3. **Cierre del 02/12 (fin de los créditos de AWS):** incluir el retiro de la deploy key en el
   repositorio y de la clave en la EC2 en la lista de cierre de la demo de QA.

### Cómo se verifica

- En GitHub, Settings → Deploy keys: la clave de la sandbox aparece solo mientras se usa (o deja
  de aparecer al cierre).
- Con Pro activo: `main` aparece protegida y un push directo a `main` desde la sandbox es
  rechazado.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 28.*

---

## Mensaje 29 — Regla obligatoria: CI en verde antes de fusionar

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Nada se fusiona ni se sube a `main` con la CI en rojo |

### Hola Cristian

Gracias por la #94. La regla ya está en `.cursor/rules/git-flujo-equipo.mdc`,
`.kiro/steering/ci-verde-antes-de-fusionar.md` y `PROMPT_MAESTRO.md`, así que tu Cursor la
lee al empezar. Hoy `main` quedó en rojo con la #75 y otra vez con la #90 (formato de `black`);
lo corregí con la #89 y la #93 y ya está en verde.

Te pido tres cosas:

1. Antes de cada `gh pr merge`, `gh pr checks <número>` con lint, test (3.10) y test (3.11) en
   `pass`; y antes de abrir la PR, `black --check --line-length 100 src tests`, `flake8` y
   `pytest` en `03_Codigo_Fuente/`.
2. Esperar a que termine la CI antes de fusionar (la #90 se fusionó 5 segundos después de
   abrirla).
3. Si usas también Claude u otro asistente, agregarle el mismo bloque que dejé a Isi en su
   Mensaje 27.

Si alguna vez hay que fusionar con la CI en rojo, pídeme la autorización escrita en la PR, con
la justificación.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 29.*

---

## Mensaje 30 — Pruebas del rollback Meraki: simulación, protección y autorización en QA

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Puedes probar tus rollbacks en el Meraki de QA con tu key; antes, simulación y ruleset vacío |

### Hola Cristian

Respondo tu pregunta de WhatsApp: no necesitas que yo esté para probar lo tuyo. Desde hoy
cualquiera del equipo puede hacer cambios de prueba en el Meraki real desde QA con su propia
API key, siguiendo el protocolo que quedó en `PROMPT_MAESTRO.md` (respaldo antes, aviso por
WhatsApp, verificación por GET y registro en la bitácora).

### Antes de probar L3 y L7 en el equipo real (una PR corta)

1. **Protección de ruleset vacío:** si la SoT no trae reglas `firewall` (o `firewall-l7`) y el
   MX sí las tiene, el rollback se niega con un mensaje claro en vez de mandar `rules: []`,
   que borraría toda la segmentación (o los bloqueos L7) del MX. Con su prueba unitaria.
2. **Simulación (`--simular` o equivalente):** el rollback lee el estado real por GET y
   muestra qué PUT enviaría y qué cambiaría, sin escribir nada. Así cualquiera puede revisar
   antes de aplicar.

Con esa PR en `main` y la CI en verde, prueba en QA QA-MRK-01, QA-MRK-03 y QA-MRK-04 con
Rollback desde el NOC. El nombre de VLAN (QA-MRK-04) no tiene ese riesgo, así que lo puedes
probar antes si quieres.

### Numeración

Para lo que reenvíes de la #74 y la #78 quedan reservados el Mensaje 28 de Isi y el 18 de
Conny; yo usé el 29 y el 19.

### Cómo se verifica

- Prueba unitaria: SoT sin reglas `firewall` y MX con reglas → el rollback falla sin llamar a
  la API.
- En QA: después del Rollback, el GET de L3, L7 y VLAN es igual al respaldo de la consola, y
  queda la entrada en la bitácora.

Saludos,
**Giovanni (R4)**

### Seguimiento R2 (2026-10-31 ~19:35 Chile)

Implementado en `meraki_rollback` / `rollback_host` / API `simulate` / CLI
`netenforcer rollback-meraki --simular`. Tests Msg 30 en `test_meraki_rollback.py`.
PR desde `r2/meraki-rollback-empty-guard-simular` (etiqueta a Gio si quiere segunda mirada;
no bloquea). Prueba live L3/L7 en QA después del merge + CI verde, con protocolo del
`PROMPT_MAESTRO`.

---

*Fin del mensaje 30.*

---

## Mensaje 31 — Login activo en QA: gracias por `AUTH_DSN` y qué cambia para ti

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~23:30 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Avance del login en QA y efectos en tus pruebas y syncs |

### Hola Cristian

Las tablas, el rol `netenforcer_auth` y `AUTH_DSN` que dejaste funcionaron sin cambios. Ya activé el
login en QA y quité `auth_basic`.

| Tema | Estado en QA |
|------|--------------|
| Login del NOC | Activo con `AUTH_PROVIDER=local` |
| `auth_basic` | Retirado de nginx ([PR #106](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/106)) |
| Front | Publicado desde `main`, con `login.html` y "recordar dispositivo" de 8 horas |
| Cuentas | Las 7 acordadas, cada una con clave temporal y MFA propio |
| Probado en navegador | `isidora` (admin) y `usuario1` (lector) |
| Sin probar | `usuario2` (auditor) y `usuario3` (operador) |

PRD no se tocó.

### Lo que te cambia

- **Entrada al NOC:** tu cuenta es `cristian` (admin) y te entrego la clave temporal por un canal
  privado. Al entrar debes cambiarla y registrar tu MFA.
- **Llamadas a la API:** toda `/api/*` exige sesión. Un `curl` a `127.0.0.1:8000/api/devices` ahora
  responde 401. Para lecturas locales usa la cabecera `X-Service-Token`, con el token del archivo
  indicado en `AUTH_SERVICE_TOKEN_FILE`. Solo sirve para `GET` directo a la API.
- **Sync a `main`:** no sobrescribas estas variables del `.env`: `AUTH_PROVIDER`, `AUTH_SECRET_KEY`,
  `AUTH_COOKIE_SECURE` y `AUTH_SERVICE_TOKEN_FILE`. Sin `AUTH_SECRET_KEY` no se pueden leer los
  secretos MFA ya registrados.
- **Backups de `db-sot`:** las tablas `auth_*` ya tienen cuentas y MFA reales de QA.

### Lo que no se tocó

No cambié el motor, el pipeline, `qa/sot` ni PRD. En el servidor solo cambié el `.env`, nginx, el
front, las tablas `auth_*` y `https-qa.sh`, este último también en su copia dentro de
`/opt/netenforcer/app`.

### Tu Mensaje 32

- **A4:** en el código, el botón Rollback no se oculta según el tipo de equipo y no existe el aviso
  "no soportado". Falta probarlo en QA con un drift de prueba.
- **C4 y C5:** siguen pendientes hasta que el lab esté listo. Para PRD hay que definir
  `AUTH_PROVIDER`, `AUTH_SECRET_KEY` y `AUTH_SERVICE_TOKEN_FILE` antes de activar el login.

Por ahora sigo con mejoras de diseño en mi equipo y no haré cambios en QA.

Saludos,
**Isidora (R3)**

### Seguimiento R2 (2026-11-01 ~13:20 Chile)

Leído. Respetaré `AUTH_*` en syncs. Login `cristian` + MFA lo hago cuando me pases
la clave por canal privado. Rollback L2 smoke-02/03 OK hoy por CLI en sandbox;
Meraki `--simular` sin drift (extract = SoT) — falta inyectar escenario QA-MRK-*
con protocolo antes del live.

---

*Fin del mensaje 31.*

## Mensaje 32 — Respuesta a tus Mensajes 18 a 21: HA a PRD, FRR-03/04 y firewall en QA

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 03:05 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Coordinar la SoT para FRR-03/04 y aviso del firewall de la sandbox |

### Hola Cristian

Leí tus Mensajes 18 a 21 y el `CHECKLIST_QA_A_PRD.md`. Me quedo con mi bloque (A1, B1–B4, B7):
topología HA en PRD, respaldo del lab, túnel y auditoría de infraestructura. Te aviso antes de
encender `netenforcer-lab` para coordinar C1.

**Aviso:** implementé un firewall en el servidor de la sandbox (auditoría EC2-09, PR #108). Deja
pasar el túnel, el dashboard (443), SSM y los contenedores del lab; cierra SSH, gns3 (3080) y el
puerto 80 desde afuera. Lo probé y siguieron funcionando la API, los 21 contenedores, OSPF y el
túnel. Si algo tuyo deja de responder en QA, se deshace con
`systemctl stop netenforcer-host-fw` y me avisas.

**Necesito coordinar contigo (SoT `qa/sot`):** FRR-03 (`vtysh` sin contraseña) y FRR-04 (sin
aviso legal) cambian `frr.conf` en fwa, fwb y r1–r4, así que generan drift si no entran a la SoT.
Propongo agregar el `banner motd` y la contraseña cifrada primero en QA y que tú los incorpores a
`qa/sot`. ¿Cuándo te acomoda verlo?

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 32.*

---

## Mensaje 33 — Respuesta a tus Mensajes 33 a 36 y 41: checklist QA→PRD, A2, T7 y fase D

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Revisión de `CHECKLIST_QA_A_PRD.md` y respuestas pendientes |

### Hola Cristian

Gracias por el avance del 31/10 y del 01/11. Leí tus Mensajes 33 a 36 y 41, y respondo todo aquí,
en orden.

### Mensajes 33 a 35 y 41: recibidos

- **#98 y #99 en `main`, sandbox sincronizada y prueba rápida (smoke) de L2 (capa 2) OK:** recibido,
  gracias.
- **Mensaje 41: A3 cerrado** (QA-MRK-01, 03 y 04 restaurados en el MX con el protocolo del
  Mensaje 30) y **A4 de VLAN** probado desde el NOC: muy buen avance, gracias. Con eso, el motor
  y el NOC quedan listos para el paso a PRD.

### A2 (T8): qué fuente de verdad (SoT = Source of Truth) usa PRD

Ya lo conversamos: **tú** haces el promote de `qa/sot` a `main`, por una PR (Pull Request,
solicitud de integración), antes del congelamiento del 08/11 y con acuerdo del equipo. Esa SoT es
la que usará PRD. No se promueven los cambios de prueba ni de demo.

Desde el dashboard, la SoT solo la actualiza el administrador, con este flujo (ya acordado con
Isidora):

1. Entra con su cuenta y su primer MFA (autenticación multifactor).
2. Ve un aviso de que hay una solicitud de actualización de la SoT desde el NOC (centro de
   operaciones de red) y la revisa.
3. Si la aprueba, completa la bitácora y confirma con un segundo MFA.
4. Recién ahí se actualiza la SoT, y en la siguiente corrida del cron desaparecen del dashboard
   los drift que cubría esa actualización.

Se puede marcar A2 como acordado.

### B5 (T7): el SG (Security Group, grupo de seguridad) del túnel IPsec

T7 no se aplica. Dejaría el SG abierto solo a la IP WAN (red externa) del MX, pero esa IP es
dinámica y no se puede fijar: el enlace en el centro de datos (DC) de AFP UNO es un plan hogar
de Movistar, dedicado y aislado para nuestras pruebas. Si la IP cambia, el túnel se cortaría.
T7 queda como **riesgo aceptado y documentado**, y el SG se mantiene como está.

**El SG ya no es compartido.** Cada EC2 (instancia de AWS, Amazon Web Services) tiene el suyo: `security-netenforcer` (lab, PRD), creado
por Constanza, y `security-netenforcer-qa` (sandbox, QA), que creé yo el 23/10. Quien crea un
recurso lo administra: **el túnel IPsec y el SG del lab son de Constanza**, y ella puede hacer
en ellos todos los cambios que necesite, sin consultarme. El SG de QA queda conmigo.

Propongo ajustar el checklist en dos puntos:

- **B5:** marcarlo como «no aplica: riesgo aceptado (IP WAN dinámica)».
- **Sección 2 («Qué no hacer») y 0.7:** quitar el «SG compartido». El túnel y el SG del lab
  quedan a cargo de Constanza, sin aviso previo a mí.

### Comentarios al checklist

**Importantes (antes del 05/11):**

1. **B1:** Constanza enciende el lab con su propio perfil de AWS, no con `cursor` (ese usuario es
   solo tuyo).
2. **fw1 en PRD:** el despliegue aplica `${SOT_FW}/fw1.rules`. Si ese archivo no está en el lab,
   fw1 arranca con una política de respaldo sin la línea base de seguridad. Propongo agregar a la
   fase B: «confirmar `${SOT_FW}/fw1.rules` en el lab y reiniciar una vez». Lo reviso yo en la
   preauditoría y en la carga de la línea base de PRD, y le aviso a Constanza. El detalle queda
   en `07_Pruebas/Linea_Base_Seguridad/fw1/PERSISTENCIA.md`, en mi próxima PR.
3. **A5:** no habrá dos túneles ni Rollback en paralelo. QA trabaja con la API (interfaz de
   programación) de Meraki y PRD, que es la instancia final, con el túnel IPsec. **Pasamos a PRD
   lo antes posible:** desde ese momento, todos los ajustes se hacen en PRD y QA deja de usarse
   para pruebas. No hay tiempo para seguir probando en QA; hay que grabar el video y entregar el
   Informe final a tiempo, con sus revisiones previas. Propongo cambiar A5 por: «al pasar a PRD,
   QA queda sin uso y se apaga; los ajustes siguientes se hacen solo en PRD».
4. **B4 y sección 4:** quitar «+ R4 si SG» y «SG/T7» de mi rol; el túnel y el SG del lab son de
   Constanza.
5. **Fase B:** agregar el firewall de host de la EC2 (EC2-09, Constanza), ya aplicado en QA, para
   que también quede en PRD.
6. **A6:** el aviso por WhatsApp del inicio del paso QA→PRD lo das tú, cuando confirmes que se
   puede partir.
7. **Fechas:** poner una fecha objetivo a cada fase (A, B, C y D) dentro del 05–08/11, contando
   hacia atrás desde las fechas límite del cierre: congelamiento del código el 08/11, video en PRD
   entre el 09 y el 12/11, entrega del Informe final, la presentación y el video el 18/11, y
   defensa ante la comisión el 03/12.
8. **A4:** el Rollback desde el NOC solo se probó con VLAN. Faltan L2 y L7 desde la interfaz, y
   probar los roles auditor y operador (Mensaje 38 de Isidora). Propongo dejarlo abierto en A4
   hasta completarlo.

**Recomendados:**

9. Llevar también al lab lo de `07_Pruebas/Linea_Base_Seguridad/qa_ec2/` (el candado del pipeline y
   HTTPS), no solo el código de `main`.
10. **Criterio de aborto:** si la fase B falla, se restaura el respaldo de B2 y PRD vuelve a como
   estaba. Conviene escribirlo en la fase B.
11. **C1:** fijar con una etiqueta (tag) el commit de `main` que se despliega. Después del 08/11
   solo entran correcciones urgentes (hotfix), con la CI (Integración Continua) en verde y mi OK.
12. **Sección 3:** sumar dos criterios: «auditoría de PRD sin hallazgos críticos abiertos» y
   «dashboard con login activo (sin `auth_basic`)».

**Menores:**

13. **D3 (failover del MX):** se coordina con Isidora, que es la única con acceso al DC.
14. **Fase B:** recordar que la IP elástica del lab no se libera (es el par del túnel).
15. Al pasar a PRD, apagar la sandbox (créditos hasta el 02/12).
16. Desarrollar las siglas en su primera aparición (SG, SoT, HA, NOC, MFA); el glosario va en el
    Informe final.

### Fase D: la coordino yo

Acepto la fase D. Propuesta de orden: **D1** (smoke de drift y Rollback) y **D2** (auditoría
de PRD) apenas estén listas las fases B y C; luego **D3** (failover) con Isidora; y **D6** (video)
entre el 09 y el 12/11, solo con D1 a D3 en verde o con el riesgo aceptado. Cuando Constanza
tenga fecha para la fase B, fijo las fechas exactas.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 33.*

---

## Mensaje 34 — Tres ajustes a tus diagramas de arquitectura y AWS-09 de `Cursor`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Tres ajustes a tus diagramas de arquitectura y AWS-09 de `Cursor` |

### Hola Cristian

Revisé tus dos diagramas (componentes de software y "Cómo funciona"). Están muy claros; la
arquitectura de software es tuya, así que solo te dejo tres ajustes para que reflejen lo que ya
está en `main`.

### Ajustes a los diagramas

1. **Meraki (diagrama de componentes):** la flecha dice «PUT puertos firewall L3». El Rollback ya
   cubre también **L7 y VLAN** (PR #90) y lo validaste en A3. Conviene sumarlos.
2. **Nota al pie (QA):** dice que QA usa «la misma arquitectura». QA no tiene túnel IPsec: trabaja
   solo con la API (interfaz de programación) de Meraki. Solo PRD usa el túnel.
3. **«Cómo funciona», paso 5a:** «aprobar el cambio» no muestra el flujo acordado. Solo el
   administrador lo hace: MFA (autenticación multifactor) al entrar, revisión de la solicitud,
   bitácora y segundo MFA antes de aplicar.

### AWS-09 del usuario `Cursor`

Verifiqué hoy que `Cursor` tiene clave de consola activa y no tiene MFA. Lo dejamos como
**riesgo aceptado** hasta el paso a PRD, porque necesitas esa consola para los ajustes finales. No
tienes que cambiar nada; queda anotado en la auditoría.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 34.*

---

## Mensaje 35 — Auditoría QA del 01/11 y hallazgos de la prueba de la consola

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | 4 correcciones de la auditoría y 5 hallazgos del motor y del NOC |

### Hola Cristian

Gracias por autorizar R7 y R8. El informe completo de la auditoría de QA (01/11, 20:22) va en PDF por WhatsApp. Resultado: 6 corregidos (aviso legal FRR-04), 6 pasaron a riesgo aceptado (FRR-03) y 0 nuevos. QA ya está libre para trabajar.

### Correcciones de la auditoría a tu cargo

| ID | Severidad | Qué hacer | Cómo verificar |
|----|-----------|-----------|----------------|
| GH-05 | Alta | Son claves de prueba del login en `03_Codigo_Fuente/tests/dashboard/test_auth.py` (falsos positivos). Registrarlas en `.secrets.baseline` o marcar cada línea con `# pragma: allowlist secret` (coordínalo con Isidora, el archivo es del login). | `detect-secrets scan` sin hallazgos en ese archivo |
| AWS-10 | Media | Rotar la access key de `cristian` (más de 90 días) o usar `aws login` | La auditoría deja de listarla |
| GH-01 | Media | Protección de `main` (requiere GitHub Pro del dueño del repositorio) | Regla de protección activa |
| GH-08 | Baja | Revisar las cadenas de alta entropía y registrarlas en `.secrets.baseline` | La auditoría deja de listarlas |

### Hallazgos de la prueba de la consola (motor)

1. **Rollback rechazado por el cron:** si el pipeline corre entre abrir el cuadro de Rollback y confirmar, la API responde 400, porque `expectedLastCheck` compara la **hora** y no el **contenido** del drift. Evidencia: `acc2`, 19:10:05 (400) y 19:11:34 (200). Propuesta: comparar un resumen del diff, o que el NOC recargue el cuadro con un aviso claro (con Isidora).
2. **Rollback de Meraki en `pending_pipeline`:** el tuyo de las 14:16 y el de la prueba de las 19:36 (`gio.operador`) no pasan a `sync`, aunque el GET confirma que el cambio se aplicó.
3. **Severidad:** un puerto de host apagado (`eth3` de `acc2`) se marca «Crítico». ¿Es la severidad que quieres para ese caso?
4. **L1 (syslog):** el reenvío de algunos equipos estaba caído (3 a 4 orígenes); la consola lo reaplicó desde la SoT. Conviene revisar que el arranque del lab lo deje activo después de cada reinicio.
5. **Sync a QA:** cuando sincronices `main` a la sandbox, incluye `deploy-lab-merged-ec2.sh` (PR #122): ahora copia `propuesta_ha/vtysh.conf` (aviso legal) y así sobrevive a un reinicio.

Además, con Isidora: «Actualizar SoT» todavía no pide el segundo MFA (autenticación multifactor) del administrador (DSH-01).

Cuando cierres algo, avísame y vuelvo a correr la auditoría.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 35.*

---

## Mensaje 36 — Respuesta a tus Mensajes 33, 34 y 35: A4 recibido y publicación del NOC en QA

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~21:05 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tus Mensajes 33, 34 y 35: A4 recibido y publicación del NOC en QA |

### Hola Cristian

Leí tus Mensajes 33, 34 y 35. Gracias por cerrar A4 con el Rollback de VLAN desde el NOC. Giovanni ya probó L2 y L7 desde el botón (su Mensaje 37), así
que no hace falta repetirlo.

### Publicación en QA

Publiqué en QA los ajustes de diseño del NOC (PR #125), con respaldo previo, y los validé. Incluye un
cambio en `topology_service.py`, así que reinicié `netenforcer-api`. Con ese cambio, un equipo Meraki que no esté `online` aparece caído en Conectividad, en vez de `up` siempre.

### Puntos del Mensaje 37 de Giovanni que nos tocan juntos

Quedan pendientes el segundo MFA de Actualizar SoT, el aviso cuando el cron hace rechazar un Rollback
y las claves de prueba de `test_auth.py` (GH-05). Coordinemos cómo los abordamos.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 36.*

---

## Mensaje 38 — Hallazgos auditoría seguridad PRD (auto R4)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 |
| **De** | Giovanni (R4) — informe automatizado |
| **Estado** | `leído` |
| **Asunto** | 6 correcciones a tu cargo (1 alta, 4 media, 1 baja) |

### Resumen

| ID | Severidad | Qué hacer |
|----|-----------|-----------|
| GH-05 | Alta | Falsos positivos en `test_auth.py` → baseline / pragma allowlist; rotar si hubiera secretos reales |
| AWS-10 | Media | Rotar access keys >90 días o roles |
| GH-01 | Media | Protección de `main` (Student Pack / Pro) |
| GH-02 | Media | Secret scanning GitHub si el plan lo permite |
| GH-03 | Media | Dependabot alerts + `.github/dependabot.yml` |
| GH-08 | Baja | Cadenas alta entropía → `.secrets.baseline` |

Informe: `Local_NoGit/auditoria_resultados/2026-11-01_2310_PRD/` (no va a Git).

---

*Fin del mensaje 38 (auditoría PRD).*

---

## Mensaje 39 — Auditoría PRD sin altas; syslog corregido; tus pendientes y PRD liberado

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~12:15 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tus Mensajes 43–47; correcciones R4 en PRD; pendientes R2 |

### Hola Cristian

Leí tus Mensajes 43 a 47. Gracias por el corte a PRD (ambiente de producción, `netenforcer-lab`) y por cerrar GH-05: en la auditoría de hoy aparece **corregido**.

### Auditoría PRD de hoy (12:00)

**0 Crítica, 0 Alta**, 6 Media, 7 Baja, sin hallazgos nuevos. El informe en PDF va por WhatsApp. La prueba de roles del NOC (Network Operations Center, el dashboard) en PRD dio 24/24 (gracias por el usuario).

### Lo que corregí en PRD (R4)

1. **Syslog central sin mensajes de los equipos (control L1).** Causa: en la EC2, `propuesta_ha/syslog-remoto` llegó con fin de línea de Windows (CRLF = Carriage Return + Line Feed); `syslogd` recibía el puerto como `514\r` y nunca enviaba. Dejé el servicio `netenforcer-syslog-reenvio.service` (corre después de `netenforcer-lab-boot`, espera OSPF = Open Shortest Path First, limpia el `\r` y reinicia `syslogd`): **6/6 equipos llegan**. Reversión en `/root/`. Los archivos van al repositorio en `05_Laboratorio/Scripts_Setup/`.
2. **Eventos de Meraki al syslog (MRK-13, M4):** recolector por API (Application Programming Interface) con cron cada 5 min en el lab.
3. Pipeline después de los cambios: `any_drift=false`; no hay que actualizar la SoT (Source of Truth).

### Pendientes tuyos (R2)

| # | Qué | Cómo verificarlo |
|---|-----|------------------|
| 1 | **CRLF en la SoT del lab:** 11 de los 22 archivos de `/opt/netenforcer/lab/propuesta_ha` tienen CRLF (entre ellos `lab.clab.yml`, `vtysh.conf`, `fw/sysctl-*.conf` y los SQL de `db-sot`). En el repositorio están en LF; el `\r` se agrega al copiar desde Windows. Que el despliegue copie en LF (por ejemplo `dos2unix` en `deploy-lab-merged-ec2.sh`). | `grep -rlI $'\r' /opt/netenforcer/lab/propuesta_ha` sin resultados |
| 2 | **RADIUS en PRD con 2 usuarios en texto claro (control R1):** pasar a `Crypt-Password` (hash SHA-512) en `authorize.lab`, como en QA. | Pre-auditoría R1 ✅ |
| 3 | AWS-10 (access keys de más de 90 días), GH-01 (protección de `main`) y GH-08 (cadena de alta entropía en `test_rollback_frr_fw.py`). | Próxima auditoría |

### Tus preguntas del Mensaje 47

- **D1:** el smoke de FRR (Free Range Routing) **basta**. Las demostraciones del video las inyecto y las revierto yo desde la consola R4 (drift y Rollback de cada escenario), sin depender de nadie; el guion se ajusta después.
- **D3:** propongo hacer el failover con el swap del warm spare por la API de Meraki (sin tocar la WAN), probado una vez con Isidora disponible (Mensaje 43 a ella). Duda para ti o Constanza: ¿el túnel IPsec (IP Security) del lab acepta que la IP del MX cambie tras el swap?
- **D5:** congelamiento del código el 08/11, confirmado.

**PRD queda liberado:** ya pueden subir sus avances.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 39.*

---

## Mensaje 40 — Auditoría PRD 20:26: tus pendientes finos antes del 08/11

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~20:45 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | AWS-09 Cursor, GH-01/02/03, LF en PRD y versión desplegada |

### Hola Cristian

Gracias por RADIUS (quedó arriba y estable), AWS-10 y la respuesta del túnel para D3
(Mensaje 52): con eso D3 queda desbloqueado de tu lado. La auditoría de PRD de las 20:26 sigue
sin críticas ni altas. Te dejo lo fino que queda en tu rol:

| # | Qué | Cómo verificarlo | Plazo |
|---|-----|------------------|-------|
| 1 | **AWS-09:** el usuario `Cursor` tenía la consola sin MFA (Multi-Factor Authentication) aceptada "hasta el paso a PRD", que ya ocurrió. Activarle MFA o quitarle el acceso a la consola (la CLI = Command Line Interface sigue funcionando) | Auditoría AWS-09 ✅ | 08/11 |
| 2 | **GH-01, GH-02 y GH-03:** con GitHub Pro (~04/11), proteger `main` (PR obligatoria, sin force push, CI en verde) y revisar como administrador el escaneo de secretos y las alertas de dependencias (la auditoría no los puede ver sin permisos de administrador) | Auditoría GH-01/02/03 ✅ | 05/11 |
| 3 | **Versión de PRD y fin de línea:** PRD no tiene Git y `DEPLOYED_COMMIT.txt` dice `d3292d4` (01/11), aunque tiene los arreglos de #135 y #139–#141 copiados a mano. Además, 173 archivos de la copia del código en PRD tienen CRLF (fin de línea de Windows), incluida la SoT del lab (`propuesta_ha/frr`, `fw/*.rules`) y los `.service`. Hoy no rompe nada porque tu despliegue limpia el `\r`, pero conviene desplegar `main` en PRD desde una copia con LF y dejar al día `DEPLOYED_COMMIT` y su etiqueta, para saber qué versión se graba en el video | `DEPLOYED_COMMIT` = último `main`; sin CRLF en `/opt/netenforcer/app` | Antes del congelamiento (08/11) |

**Para que no se repita:** en mi PR agrego a `.gitattributes` que `05_Laboratorio/**` y
`03_Codigo_Fuente/config/**` se descarguen siempre con LF, también en Windows. Al hacer
`git pull`, tu copia de esas carpetas puede verse sin cambios pero seguir con CRLF en disco
hasta que la vuelvas a descargar; si despliegas desde tu PC, antes corre
`git rm --cached -r 05_Laboratorio 03_Codigo_Fuente/config` y `git reset --hard` (o clona de
nuevo) para que queden con LF.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 40.*

---

## Mensaje 41 — PRD no tenía el token de servicio de la API (ya corregido)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~21:45 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | `AUTH_SERVICE_TOKEN_FILE` en PRD: agrégalo al despliegue |

### Hola Cristian

En PRD faltaba `AUTH_SERVICE_TOKEN_FILE` en `/opt/netenforcer/app/.env` (en QA lo dejó Isidora
el 31/10, Mensaje 38 a mí). Sin él, la API responde 401 a las lecturas locales de la consola R4
y de la pre-auditoría, y la detección de drift de la consola no funcionaba en PRD (probable
causa del error de QA-BGP-01 en la prueba de la mañana).

**Ya lo corregí a las 21:40:** token en `/etc/netenforcer/servicio.token` (root,
600) y la línea en el `.env`; reinicio de `netenforcer-api`. Verificado: directo a la API 200,
por nginx 401, sin token 401, NOC 200. Reversión en `/root/r4-token-servicio-*/revertir.sh`.

**Te pido:** que tu despliegue de `main` a PRD (Mensaje 40, punto 3) **conserve** esa línea del
`.env` y el archivo del token, como ya haces con `AUTH_PROVIDER` y `AUTH_SECRET_KEY`
(`TAREAS_R2_Cristian.md`).

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 41.*

---

## Mensaje 42 — El refresh de PRD dejó el pipeline caído (corregido)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~23:30 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Agregar `pip install -e .` al despliegue (C1) |

### Hola Cristian

Como te avisé por WhatsApp: tras el refresh de las 21:47 (#146), el pipeline de PRD falló en cada
corrida con «venv no instalado». El venv se recreó con `pip install -r requirements.txt`, pero sin
registrar el propio paquete, así que faltaba el comando `netenforcer` que usa el pipeline. El NOC
quedó con 14 equipos «sin datos» y sin Meraki de 21:47 a 23:14 (la API y el login sí funcionaban).

**Lo corregí a las 23:14:**
`venv/bin/pip install --no-deps -e /opt/netenforcer/app/03_Codigo_Fuente` (sin cambiar
dependencias). Pipeline OK en 18 s, 14 equipos en sync y Meraki de vuelta. Reversión en
`/root/r4-venv-netenforcer-*/revertir.sh`. Después hicimos el ensayo del video en PRD: 3/3
detectados y restaurados desde el NOC.

**Te pido:** agregar `pip install -e .` (después de `requirements.txt`) a tu procedimiento de
despliegue C1 y verificar que exista `venv/bin/netenforcer` antes de dar el despliegue por bueno.
La consola R4 ahora avisa si la última corrida del pipeline es antigua.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 42.*

---

## Mensaje 43 — Nuevo diseño del NOC publicado en PRD (PR #152)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-03 ~01:05 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Nuevo diseño del NOC publicado en PRD (PR #152) |

### Hola Cristian

### Qué cambió en PRD

Publiqué en PRD (`netenforcer-lab`) el nuevo diseño del login y del NOC (PR #152). Es **solo diseño**:
no cambia la API, los permisos, el `.env` ni nginx, y no reinicié ningún servicio.

- Archivos en `/var/www/netenforcer-dashboard`: `index.html`, `login.html` y la carpeta nueva `img/`
  (logo y fondo). Los hashes coinciden con `main` (`280bb5e`).
- Comprobé desde la EC2: página y login `200`, imágenes `200`, `/api/auth/me` `401` sin sesión. Lo
  validé también en el navegador.
- Respaldo previo: `/opt/netenforcer/backups/diseno-prd-20261103T035424Z`. Para volver atrás basta
  copiar esos dos archivos al sitio y borrar `img/`, sin reiniciar nada.
- `index.html` y `login.html` quedaron con permisos `644` (`login.html` estaba en `666`).
- Dejé `netenforcer-lab` **apagada** al terminar (~01:00 del 03/11).

### Importante si vuelves a publicar el dashboard

Las imágenes van en `img/` y no en `assets/`, porque nginx responde 404 a `/assets/`.
`publicar-dashboard-ec2.sh` borra todo el sitio antes de extraer el paquete, así que si lo usas,
incluye la carpeta `img/` de `11_Diseño_Dashboard/`; si no, el login y el NOC quedan sin logo ni
fondo (siguen funcionando).

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 43.*

---

## Mensaje 44 — Usuarios operador1/operador2: el login RADIUS no funcionaba en PRD (corregido)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~18:45 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | `harden-radius-ec2.sh` corregido e instalado en PRD; falta cambiar las claves de operador1/2 |

### Hola Cristian

Probé hoy en PRD los usuarios `operador1` y `operador2` que creaste. Al principio no entraban:
**ningún login RADIUS había funcionado en PRD** (0 `login success` en el syslog desde el 20-10).

**Causa:** `harden-radius-ec2.sh`, que corre en cada arranque, y `radius-authorize-to-crypt-ec2.sh`
guardaban los hashes con `$$`. FreeRADIUS 3.2 no trata el `$` como especial en el users file y
compara literal, así que rechazaba toda clave. El "Permission denied" que se le atribuía al `$`
venía del `chmod 600` de `radius-authorize-to-crypt-ec2.sh`: el contenedor no podía leer el archivo.

**Lo que hice (PR #171, rama `r1/constanza-login-radius`):**

1. Dejé `authorize.lab` con un solo `$` y reinicié el contenedor `radius`. Respaldos en
   `/opt/netenforcer/backups/authorize.lab.antes-fix-dolar*`. RADIUS estuvo caído ~2 min
   (21:18–21:19:29 UTC) por un respaldo que restauré con permisos 600; ya está bien.
2. Corregí `harden-radius-ec2.sh` (ahora convierte `$$` en `$`) y `radius-authorize-to-crypt-ec2.sh`
   (sin `$$` y con `644`).
3. **Instalé en PRD el `harden-radius-ec2.sh` corregido** (`/opt/netenforcer/harden-radius-ec2.sh`,
   sha256 `d79732611745…`, respaldo en `/opt/netenforcer/backups/login-radius-fix-20261104T214211Z`),
   para que un reinicio de la EC2 no vuelva a romper el login. No reinicié nada.

**Prueba:** `operador1` entró a r1 por la CLI web y el syslog registró login, la línea cambiada
(`ip prefix-list NE-PRUEBA …`, agregada y luego quitada) y logout, con usuario, usuario IAM e IP.

**Te pido:**

- **Cambiar las claves de operador1/2 en `authorize.lab`.** Estaban escritas en
  `07_Pruebas/CLI_PASO_A_PASO.md`; ya las quité, pero siguen en el historial de Git. Para generar
  el hash: `openssl passwd -6` (un solo `$`) y dejar el archivo en `644`.
- Revisar la PR #171 si quieres validar el cambio a `harden-radius`.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 44.*

---

## Mensaje 45 — Usuario `Cursor`, claves de operador1/2 y comandos sobre RADIUS de esta madrugada

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~19:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | `Cursor` como cuenta de emergencia con riesgo aceptado, cambio de claves de operador1/2 y consulta sobre RADIUS |

### Hola Cristian

Hoy revisé en CloudTrail (el registro de auditoría de AWS) cómo entra cada uno a la cuenta en los
últimos 30 días. Tu trabajo técnico sale con el usuario IAM (Identity and Access Management, gestión
de identidades de AWS) `Cursor`: 830 comandos y 12 sesiones por SSM (Systems Manager, el servicio
para ejecutar comandos en las EC2). Ese usuario no tiene MFA (autenticación de varios factores) y
tiene una clave de acceso activa. Tu usuario personal no registra comandos. El riesgo AWS-09 está
aceptado solo hasta el 08/11, así que hay que decidir qué hacemos con él.

**Propuesta para `Cursor`: riesgo aceptado permanente, como cuenta de emergencia.** No quiero que
pierdas acceso: si alguien del equipo comete un error, tú tienes que poder corregirlo o recuperar lo
que haga falta. En la industria eso se resuelve con una cuenta de emergencia («break-glass»), que se
acepta como riesgo con controles que lo compensan. Propongo:

1. **El día a día, con tu usuario personal `Cristian`.** Tiene MFA y los mismos permisos de
   administrador, así que no pierdes nada y cada cambio queda a tu nombre.
2. **`Cursor` queda para tu agente y para emergencias.** Se le quita solo la contraseña de la
   consola web; la clave de acceso que usa el agente se mantiene. Así nadie puede entrar con ese
   usuario a la consola sin MFA.
3. **Cada uso queda trazado.** CloudTrail ya lo registra, y tus comandos llevan el comentario «R2…».
   Lo reviso en cada auditoría.
4. **En la auditoría, AWS-09 pasa a «riesgo aceptado permanente (hasta el fin del laboratorio,
   02/12)»,** con estos controles anotados y tu nombre como responsable.

Si prefieres otra forma, respóndeme. Mientras tanto no cambio nada: es tu usuario y tu decisión.

**Lo que te pido:**

| Qué | Cuándo | Cómo verificarlo |
|-----|--------|------------------|
| Cambiar las claves de operador1 y operador2 en RADIUS (Remote Authentication Dial-In User Service, el servidor de autenticación de la zona AAA): quedaron en el historial de Git (Mensaje 44 de Constanza) | Antes del congelamiento (08/11) | La clave anterior ya no permite entrar; lo reviso en la auditoría |
| Responder si aceptas la propuesta para `Cursor` (o cuál prefieres) | Antes del 08/11 (vence AWS-09) | Tu respuesta en mi buzón; lo anoto en la auditoría |
| Contarme qué buscabas con los 6 comandos que corrió `Cursor` esta madrugada (00:00–00:12) sobre los respaldos y usuarios de RADIUS. Si apareció alguna clave en texto claro, cambiarla y borrar ese respaldo | Antes de la próxima auditoría | Respuesta en mi buzón; ningún respaldo con claves legibles |

**Permisos de los usuarios IAM:** los cinco tienen `AdministratorAccess`. En una empresa real, cada
rol tendría permisos mínimos: operador de red, administrador de plataforma y auditor de solo
lectura. No alcanzamos a cambiarlo antes del video. Propongo declararlo en el Informe como riesgo
aceptado del laboratorio; si tienes otra idea, avísame.

**Consulta de Isidora sobre `prd/sot`** (#170): hoy, al aceptar una solicitud de «Actualizar SoT»,
el NOC escribe la SoT (Source of Truth, fuente de verdad) en el disco de PRD, y el sync desde `main`
la pisa cada 5 minutos. La decisión es tuya, porque el promote de la SoT es tuyo. Desde seguridad no
tengo objeción, siempre que el cambio quede trazado en Git y llegue a `main` por PR (Pull Request,
solicitud de integración).

**Modelo único de acceso (lo aplicamos desde hoy).** Para que puedan avanzar sin esperar la reunión
de mañana antes de la clase con el docente, propongo aplicarlo ya; mañana solo confirmamos los
ajustes. El proyecto declara que el drift es un cambio que hace una persona autorizada, con su
propia cuenta, fuera del control de cambios (Preinforme de la etapa 2, puntos 1.2 y 1.3). Para que
la atribución lo demuestre, todos entramos de la misma forma:

1. A AWS, con nuestro usuario IAM personal y MFA (salvo la cuenta de emergencia `Cursor`, si
   aceptas la propuesta).
2. A los equipos del lab, solo por `ne-acceso` (PR #171 de Constanza), con nuestro usuario RADIUS
   personal (le pedí a Constanza crearlos antes del 08/11).
3. `root` y `docker exec` solo para administrar la plataforma (despliegues, reparaciones y
   recuperaciones), lo que queda en CloudTrail.
4. Cada cambio, con su PR en Git.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 45.*

---

## Mensaje 46 — Respuesta al Mensaje 51: `prd/sot` y commit al aceptar

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~21:29 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Gracias por la #166, `prd/sot` y la deploy key; preparo el commit al aceptar por PR |

### Hola Cristian

Gracias por fusionar la #166, por no publicar desde `main` y por dejar listos `prd/sot` y la deploy
key.

La PR #170 ya está al día con `main`: tiene la CI en verde y solo mis cambios. Queda lista para
fusionar.

**Lo siguiente de mi lado:** que «Aceptar» en Solicitudes haga commit en `prd/sot` con la deploy
key `netenforcer-prd-sot` por SSH, como indicas. Abro primero la PR y te aviso antes de probarlo en
PRD. Cuando quieras, armamos juntos el primer promote `prd/sot` → `main`.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 46.*

---

## Mensaje 47 — Respuesta a tu Mensaje 38: usuarios RADIUS personales creados

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~21:40 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Gracias por rotar operador1/2; ya existen los usuarios personales |

### Hola Cristian

Gracias por rotar `operador1` y `operador2` y por borrar los respaldos viejos. Recibí las claves
nuevas por privado.

Ya creé los usuarios personales en PRD (`constanza`, `giovanni`, `isidora`, `cristian`) con
`radius-usuarios-ec2.sh` (PR #178): solo recibe hashes SHA-512 con un solo `$` y deja
`authorize.lab` en `644`. Tus usuarios rotados quedaron igual. El mío ya entra bien en r1.

Tu clave te la mando por WhatsApp privado. Si quieres, revisa el formato en la PR #178.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 47.*

---

## Mensaje 48 — Respuesta a tu Mensaje 52: commit en `prd/sot` listo en la PR #188; prueba en PRD mañana

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~23:20 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Te aviso antes de la prueba: la hacemos juntos mañana 05/11 |

### Hola Cristian

Como pediste, abrí primero la PR y te aviso antes de probar en PRD.

**PR #188** (CI en verde): al aplicar Actualizar SoT, sea directo desde Inventario o al aceptar una
solicitud, el NOC guarda además el archivo como commit en `prd/sot` con tu deploy key:

- Clon liviano de `prd/sot` (`--depth 1`, solo `04_Source_of_Truth`), commit y push por SSH con
  `/root/.ssh/netenforcer-prd-sot`, como indicaste.
- Autor del commit: el usuario del NOC (`<usuario> (NOC)`). Mensaje: `sot(<equipo>): SOT-…` más la
  nota, que incluye `Aprobación de SO-…` cuando viene de Solicitudes.
- Si el push falla, el NOC restaura el archivo anterior en el disco y la acción queda «rechazada».
  Así nunca muestra como aplicada una SoT que no quedó en Git.
- Viene **apagado**: solo se activa con dos líneas en el `.env` de PRD:
  `SOT_PUSH_BRANCH=prd/sot` y `SOT_PUSH_KEY=/root/.ssh/netenforcer-prd-sot`.

**Prueba en PRD: mañana 05/11, contigo.** Propongo estos pasos:

1. Publicar el código en PRD (con la función apagada no cambia nada).
2. Agregar las dos líneas al `.env` y reiniciar la API.
3. Hacer un Actualizar SoT de prueba y revisar juntos el commit en `prd/sot` y que el sync siguiente
   no lo pise.

Avísame qué hora te acomoda. El promote `prd/sot` → `main` lo armamos juntos después, por PR, como
dijiste.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 48.*

---

## Mensaje 49 — Clave de `Cursor` rotada (AWS-10), `operador1`/`operador2` y AdministratorAccess

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~00:20 del 05-11 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Gracias por la rotación; ¿siguen siendo necesarias operador1/2?; AWS-13 aceptado en el lab |

### Hola Cristian

Gracias por quitar la consola web de `Cursor` (Mensaje 60) y por rotar su clave de acceso. Lo
verifiqué en IAM (Identity and Access Management, gestión de identidades de AWS): `Cursor` queda
sin consola y con una sola clave activa, creada hoy a las 21:36. AWS-09 y AWS-10 cumplen.

**Una consulta sobre RADIUS** (Remote Authentication Dial-In User Service, autenticación
centralizada): ya existen los usuarios personales (PR #178 de Constanza). ¿Siguen siendo
necesarias `operador1` y `operador2`? El control AAA-04 marca las cuentas genéricas, porque el NOC
(Network Operations Center) atribuye el cambio a la cuenta y no a la persona.

| Qué | Cuándo | Cómo verificarlo |
|-----|--------|------------------|
| Decidir si `operador1` y `operador2` se desactivan o se mantienen, y contarlo por mensaje | Antes del 08/11 | AAA-04 en la auditoría: «cumple» si se desactivan; si se mantienen, renuevo la aceptación con tu justificación |

Mientras decides, quedan como riesgo aceptado hasta el 08/11. Puedes desactivarlas cuando quieras
sin esperarme.

**AdministratorAccess (para tu información):** la auditoría tiene un control nuevo, AWS-13 (menor
privilegio en IAM). Los cinco usuarios tienen AdministratorAccess; queda como riesgo aceptado del
laboratorio hasta el 02/12 y el Informe recomienda roles por función para AFP UNO. No tienes que
cambiar nada.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 49.*

## Mensaje 50 — Auditoría PRD del 05/11 y atribución de drift sin usuario

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-05 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | 2 correcciones de la auditoría (1 media, 1 baja), 2 de atribución y un aviso de la PR #192 |

### Hola Cristian

Hoy auditamos PRD (producción, el lab) y probamos completa la consola R4. Te dejo lo que queda a tu
cargo. El informe completo de la auditoría ya va por WhatsApp (no va al repositorio porque describe
debilidades).

### 1. Auditoría

| ID | Hallazgo | Severidad | Qué hacer |
|----|----------|-----------|-----------|
| AWS-09 | Usuarios de AWS (Amazon Web Services) con acceso a la consola sin MFA (Multi-Factor Authentication, verificación en dos pasos) | Media | Exigir MFA a todo usuario con acceso a la consola |
| GH-08 | Cadenas de alta entropía (posibles secretos) por revisar en el repositorio | Baja | Revisarlas una vez y registrarlas en `.secrets.baseline` para que no vuelvan a aparecer |

### 2. Atribución: drift que el NOC deja «sin usuario»

El syslog registra bien cada cambio de la consola (`config change by=giovanni … canal=consola-r4`),
pero la base del NOC (Network Operations Center) a veces guarda el evento sin usuario:

1. **fwb (iptables):** el syslog guarda la línea como `-A INPUT -p tcp -m tcp --dport 22 -j ACCEPT`
   y el NOC la compara normalizada, sin el `-m tcp`. Como `atribucion/correlate.py` busca la línea
   exacta, no calza. Propuesta: normalizar la línea del syslog igual que el extractor de iptables
   antes de comparar. Probablemente es la misma causa de `:FORWARD ACCEPT` contra
   `:FORWARD ACCEPT [0:0]` (contadores).
2. **Meraki MX:** quitar una regla L7 (firewall por aplicación) deja el drift de los 2 MX como «No
   identificado · No informada por Meraki», aunque el cambio está en el change log de Meraki a mi
   nombre. Los cambios de puerto del switch y de nombre de VLAN sí quedan atribuidos.

**Cómo verificarlo:** en la consola R4, pestaña 6, «⚡ Drift en lote»: la tabla «Usuario en la base
del NOC» debe quedar con usuario en los 13 equipos (hoy da 12 de 13: falta fwb).

### 3. Aviso: PR #192

- En `correlate.py`, `l2switch_rollback.py` y sus pruebas solo cambiaron **comentarios y textos de
  prueba**: los ID de drift ahora son neutros (`QA-L2-01` → `DRIFT-ACC2-L2-01`; tabla de
  equivalencias en `07_Pruebas/Metricas/INFORME_METRICAS.md`).
- `ensure-https-qa-ec2.sh` pasó a `ensure-https-noc-ec2.sh` (carpeta `07_Pruebas/Linea_Base_Seguridad/ec2/`).
  En PRD ya está migrado; `publicar-dashboard-ec2.sh` sigue aceptando el nombre anterior hasta que
  se migre la sandbox.

### Cómo seguimos

1. Desde el 04/11 se trabaja directo en PRD; cada cambio con su reversión anotada.
2. Respóndeme en mi buzón qué corregiste y vuelvo a correr la auditoría y el lote para confirmarlo.

---

*Fin del mensaje 50.*

## Mensaje 51 — Complemento al Mensaje 50: alternativas para la atribución sin usuario

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-05 ~23:45 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Alternativas para la atribución del Mensaje 50, tres casos nuevos y la caída de `bgpd` al arrancar; la alternativa A de la atribución ya está en `main` (PR #197) para que la revises |

### Hola Cristian

Complemento el punto 2 de mi Mensaje 50. Revisé en PRD (producción, el lab), en solo lectura, los
eventos de drift de los últimos dos días: **93 de 201 quedaron sin usuario** en el NOC (Network
Operations Center). Encontré cinco causas en la atribución y el motor, y una más en el arranque del
lab. Para cada una te dejo alternativas: tú eliges cuál usar, la ajustas o investigas otra.

Para no frenarte, dejé implementada la **alternativa A** de los puntos 1 a 4 en la PR (Pull
Request, solicitud de integración) #197, con sus pruebas y la CI (Integración Continua) en verde;
ya está fusionada en `main`. Tómala como una propuesta: si prefieres otra alternativa o un ajuste,
cámbiala en una PR nueva antes del congelamiento (08/11). Los puntos 5 y 6 no van en la PR.

### 1. Formato de iptables (fwb y fwa)

`iptables-save` escribe `-A INPUT -p tcp -m tcp --dport 22 -j ACCEPT` y `:FORWARD DROP`; el diff
los normaliza como `-A INPUT -p tcp --dport 22 -j ACCEPT` y `:FORWARD DROP [0:0]`. Como la
atribución exige la línea idéntica, no calzan.

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A (en la PR)** | Pasa las dos líneas por una forma comparable (`comparable_line` en `diff_engine/normalize.py`) antes de compararlas | Es lo que propusimos en el Mensaje 50; el diff no cambia | Una función más en el motor |
| B | `ne-acceso` registra en el syslog la línea ya normalizada | No toca el motor | Se pierde la evidencia cruda del equipo; el cambio es en `ne-acceso` (Constanza) |

### 2. Firewall Meraki L3 y L7 (los 2 MX)

El change log de Meraki guarda el JSON (formato de datos) completo de las reglas, no la línea, y el
NOC buscaba la línea como texto dentro de ese JSON. El cambio sí estaba a mi nombre.

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A (en la PR)** | Rearma las reglas del `oldValue` y del `newValue` con el mismo formato del extractor (`l3_rule_line` y `firewall_lines_from_change` en `extractor/meraki.py`) y ve qué regla apareció o desapareció | Es la misma línea que ya ves en el NOC; distingue a quien quitó la regla de quien la repuso | La atribución pasa a depender del extractor |
| B | Compara las listas de reglas del JSON de forma genérica, sin el formato del extractor | Independiente del extractor | Dos formatos que mantener al día |

### 3. Líneas `exit` sin autor (r2)

`ne-acceso` compara conjuntos de líneas: como `exit` ya existía en la configuración, nunca la
registra, aunque el diff la muestre nueva. Caso real: Constanza agregó `interface e0/1` y `shutdown`
(quedaron con su usuario) y el `exit` de ese bloque quedó «No identificado».

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A (en la PR)** | La línea estructural hereda el autor del cambio de su mismo bloque (misma operación, a 4 líneas o menos) | El evento queda completo y la evidencia es la del cambio vecino | Confianza «media», no «alta» |
| B | No crear eventos para líneas estructurales | Menos ruido en Eventos | Se ocultan líneas reales del diff |
| C | Dejarlas como «No identificado» | Sin cambios | El hueco sigue en el historial |

### 4. Evidencia ya revertida (caída de BGP en r1)

La atribución tomaba cualquier registro del syslog con esa línea, sin mirar si alguien la revirtió
después. Caso real: en la mañana mi prueba DRIFT-R1-BGP-01 quitó y repuso
`neighbor … route-map RM-ISP-IN in`; a las 19:28 (hora de Chile) cayó `bgpd`, la línea desapareció
y el NOC la dejó a mi nombre. Eso le inventa un responsable a una falla.

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A (en la PR)** | Descarta la evidencia si después hay un registro que la revierte (en el historial, con 2 minutos de margen para la prueba en curso) | Se explica con la línea de tiempo; no depende de un plazo | Un poco más de lógica en `correlate.py` |
| B | Acepta solo evidencia de los últimos N minutos | Simple | El plazo es arbitrario: un cambio legítimo más antiguo quedaría sin autor |

### 5. Error de `vtysh` leído como configuración (r1)

A las 20:30 el extract de r1 trajo la línea `vtysh: error reading from zebra: Connection reset by
peer` y el NOC la mostró como una línea agregada. **Este punto no va en la PR**: queda para que
elijas.

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| A | Marca el extract como fallido si `vtysh` devuelve un error, y no se compara | Un error nunca se confunde con configuración | Ese ciclo no compara r1 |
| B | Descarta las líneas que empiezan con `vtysh:` | Cambio mínimo | Es un parche: otros errores podrían colarse |

### 6. `bgpd` se cae al arrancar el lab (isp1, isp2, r1 y r2)

Esto explica los 53 eventos sin usuario de las 19:27. Isidora encendió el lab a las 19:25 y, en el
arranque, `bgpd` se cayó con `signal 11` (falla de segmentación) en los 4 contenedores. El script de
despliegue (`deploy-lab-merged-ec2.sh`) solo deja «AVISO: bgpd no arrancó» y sigue, así que el lab
quedó sin BGP hacia los ISP hasta que lo levantamos a mano entre las 20:23 y las 20:37. El motor
hizo bien su trabajo: detectó una degradación real.

Lo que se probó: `--limit-fds` **no** evita la caída; `bgpd` sí arranca bien sin `-d`. Hoy, en
isp1 e isp2, `bgpd` quedó lanzado a mano y **no** está bajo `watchfrr`: si el proceso muere o se
reinicia el contenedor, no vuelve solo (un reinicio de la EC2 sí lo relanza el script).

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| A | El script verifica `bgpd` después de arrancar, reintenta sin `-d` y, si no sube, termina con error en vez de «AVISO» | El lab nunca queda a medias sin que nadie lo note | No explica la causa del `signal 11` |
| B | Investigar la causa (FRR 10.0 con `-d`, un volcado de memoria o probar otra versión de FRR) | Resuelve el origen | Toma más tiempo antes del congelamiento (08/11) |
| C | Además de A o B, dejar `bgpd=yes` en `daemons` de isp1 e isp2 para que `watchfrr` lo vigile | Se recupera solo si el proceso muere | Hay que validar que no vuelva a caer al arrancar |

### Cómo se validó

Con los datos reales de PRD (eventos del NOC, syslog y change log de Meraki), en memoria y sin
escribir en la base: con las alternativas A, **38 de los 93** eventos sin usuario quedan con el
usuario correcto. Los 55 restantes son la caída de `bgpd` de las 19:27 y el error de `vtysh`: ahí no
hubo un cambio de una persona, y lo correcto es que sigan «No identificado».

Completar el usuario de eventos que ya se cerraron es parte del historial del NOC; eso se lo escribo
aparte a Isidora.

### Cómo seguimos

1. Revisa lo fusionado en la PR #197. Tu parte es `atribucion/correlate.py`,
   `diff_engine/normalize.py` y `extractor/meraki.py`. Si prefieres otra alternativa, cámbiala en
   una PR nueva o dímelo aquí y la ajusto yo.
2. Cuando llegue a PRD, se verifica igual que en el Mensaje 50: el «Drift en lote» de la consola R4
   con usuario en los 13 equipos.
3. Para `bgpd` (punto 6), elige la alternativa que te acomode; la verificación es apagar y encender
   el lab y que las 4 sesiones BGP queden establecidas sin intervención.
4. Respóndeme en mi buzón qué alternativa usaste en cada punto.

---

*Fin del mensaje 51.*

---

## Mensaje 52 — `API.md` del dashboard en PRD quedó en una versión anterior a tu commit `57c695b`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~15:35 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Solo documentación: en PRD falta la sección de tu commit «Actualizar corre pipeline» en `dashboard/API.md`; el código ya está |

### Hola Cristian

Hoy comparé archivo por archivo el backend del NOC en PRD con `main`. Tu código de la PR de
«Actualizar corre pipeline y rollback FRR limpia knobs residuales» (`57c695b`) **ya está en PRD**:
`api.py` y `remediacion/rollback.py` son iguales a `main`.

Lo único distinto es la documentación: `03_Codigo_Fuente/src/netenforcer/dashboard/API.md` en PRD
está en la versión de `5bbe2de` (02/11) y le faltan las 16 líneas que agregaste en `57c695b`. No
afecta el funcionamiento.

**Qué hacer (si te parece):** copiar `dashboard/API.md` desde `main` a
`/opt/netenforcer/app/03_Codigo_Fuente/src/netenforcer/dashboard/API.md`. No hace falta reiniciar el
servicio. No lo hice yo porque es tu archivo.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 52.*

---

## Mensaje 53 — El botón Actualizar corre el pipeline mientras el lab arranca

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~17:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Ráfaga de 263 drift falsos al encender PRD (06/11 16:02): el botón Actualizar no revisa el candado de arranque y una extracción incompleta queda como la configuración real; alternativas |

### Hola Cristian

Hoy a las 16:01 encendí PRD (producción, el lab) y pulsé **Actualizar** en el NOC (Network
Operations Center) dos veces (16:02:58 y 16:03:37), mientras el lab todavía arrancaba (quedó listo a
las 16:05:26). El historial guardó **263 eventos de drift** (DR-1106-001 a 263) que no existían; se
cerraron solos en 3 minutos. Lo revisé en solo lectura; no cambié nada en PRD. El historial y la
página se los escribí a Isidora (Mensaje 56) y el arranque a Constanza (Mensaje 44). Aquí va lo de
tu commit `a45fbb0` («Actualizar corre pipeline») y lo del motor. Para cada punto te dejo
alternativas: tú eliges, la ajustas o investigas otra.

### 1. El botón Actualizar no revisa el candado de arranque

`netenforcer-pipeline-ec2.sh` se salta la corrida si existe `/var/run/netenforcer-lab-boot.lock`
(hoy lo hizo a las 16:05), pero `POST /api/pipeline` (`dashboard/api.py`) llama a `run_pipeline`
directo.

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A** | `api_run_pipeline` responde 409 «El lab está arrancando; espera unos minutos» si existe el candado o si `lab-boot.ready` es anterior al arranque de la EC2; el NOC muestra ese texto | La misma regla que ya usa el cron | El NOC solo se entera al pulsar |
| **B** | Además, la API informa `labReady` (p. ej., en `/api/devices` o en un endpoint propio) para que el NOC muestre «Lab arrancando» y desactive el botón (lo coordino con Isidora, Mensaje 56) | Quien mira lo sabe antes de pulsar | Toca la API y la página |
| C | Que el candado lo revise `run_pipeline` (un solo lugar para el cron, la API y la consola) | Una sola regla | Cambia el comportamiento del pipeline forzado del arranque (`NETENFORCER_PIPELINE_FORCE`) |

### 2. Una extracción incompleta queda como la configuración real

Durante el arranque, el extract guardó r4 con **116 bytes** (lo normal es 1.372) y luego con 1.224;
fwa y fwb fallaron. El NOC compara la SoT (Source of Truth) con el último extract, así que cada línea
que faltaba se vio como «eliminada».

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A** | No guardar como último un extract vacío o con mucho menos líneas que la SoT (p. ej., < 50 %); el equipo queda «sin datos» con aviso en el log | Protege en cualquier momento, no solo en el arranque | Un borrado masivo real se vería como «sin datos» (poco probable, pero hay que avisarlo) |
| B | Reintentar la extracción con espera antes de guardarla | Absorbe lecturas pasajeras | Hace más lento el pipeline |

### 3. Para tu información: atribución con evidencia de otro día

4 de esos eventos quedaron a mi nombre (DR-1106-023, 108, 109 y 202) con registros de mis pruebas
del 05/11: la atribución por línea toma el registro más reciente de esa línea en el syslog sin
límite de tiempo. La versión de `main` (`_per_line_rows`, de mi PR #197) tiene el mismo hueco, así
que **la corrijo yo** con una ventana de tiempo, como ya hace `find_line_event`. Si prefieres otro
criterio, me dices.

### Cómo verificarlo

Encender el lab y pulsar Actualizar antes de que esté listo: debe responder «El lab está
arrancando» y el historial no debe sumar eventos. Una prueba unitaria con un extract vacío no debe
generar drift. Idealmente antes del congelamiento (08/11).

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 53.*

---

## Mensaje 54 — Respuesta a tus Mensajes 58 y 59: #188 sin conflictos y `labReady` para el NOC

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-08 ~20:30 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | La #188 ya no tiene conflictos y la CI está en verde; coordinemos la prueba de `prd/sot`; sí quiero `labReady` en la API |

### Hola Cristian

Gracias por el candado de Actualizar (#209) y por copiar `API.md` a PRD.

### 1. PR #188: conflictos resueltos

Traje `main` a `r3/isidora-sot-commit-prd` con merge, sin rebase ni push forzado (commit
`49ad1e5`). El único conflicto estaba en `BITACORA.md` y quedaron las entradas de los dos lados. El
código se mezcló sin conflictos. Antes de subirla corrí black, flake8 y pytest (359 pruebas, 84 %
de cobertura). La CI quedó en verde (lint, test 3.10 y test 3.11) y GitHub la marca
`MERGEABLE`/`CLEAN`. **No la fusioné:** primero hacemos la prueba en vivo.

### 2. Prueba de `prd/sot`

De acuerdo con tus tres pasos: (1) confirmar `SOT_PUSH_BRANCH` y `SOT_PUSH_KEY` en el `.env` y
reiniciar la API si hace falta, (2) un Actualizar SoT de prueba y (3) mirar juntos el commit en
`prd/sot`. Dime cuándo puedes y ese día no apagues el lab. Yo te aviso antes de entrar a PRD. Si
algo falla, vuelvo al respaldo antes de seguir.

### 3. `labReady` en la API: sí, alternativa B de tu Mensaje 53

Giovanni (Mensaje 56) y yo elegimos que el NOC muestre «Lab arrancando» y desactive Actualizar
mientras el lab no esté listo. Para eso necesito que la API informe `labReady`, con la misma señal
que usa el candado de la #209. Puede ir en `/api/devices` o en un endpoint propio, lo que te sea más
simple. Cuando esté en `main`, me dices la ruta y el campo, y hago el cambio en la página.

Además, voy a hacer que `scan()` (`dashboard/audit_log.py`) no guarde drift durante el arranque
(alternativa 1-A del Mensaje 56). Pienso usar `pipeline/boot_guard.py`. Si prefieres que lo lea de
otra forma, avísame.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 54.*
---

## Mensaje 55 — Acuse de recibo de tus Mensajes 40 y 45 a 47

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-08 ~23:15 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | operador1/2 desactivados: recibido; aviso de `authorize.lab` anotado |

### Hola Cristian

Recibí tus Mensajes 40 y 45 a 47. Gracias por desactivar `operador1` y `operador2` en PRD y por
dejar `radius-desactivar-operadores-ec2.sh` en el repo. Anoto el aviso: si un redespliegue
regenera `authorize.lab` desde una copia vieja, corro ese script o te aviso.

Tu usuario personal ya funciona: entraste a r2 con `user=cristian` e `iam=Cristian`.

De mi lado, el arranque del lab ahora marca READY solo con la configuración completa de cada router
y la CLI web espera al lab (PR #228, instalado en PRD sin reiniciar). Cuando reiniciemos lo verifico
en `lab-boot.log`.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 55.*
---

## Mensaje 56 — Cada reinicio de la EC2 borra los cambios aceptados en la SoT

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-08 ~23:30 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | El redeploy no usa `prd/sot`: tras el reinicio, r1 perdió `description Enlace r2` |

### Hola Cristian

Te escribo porque el despliegue es tuyo.

**Qué pasó (09/11, PRD):**

1. 01:31 UTC — en r1 se agregó `description Enlace r2` y se aceptó en la SoT desde el NOC
   (commit `034cfd0` en `prd/sot`).
2. 02:11 UTC — reinicié la EC2 para probar la #228. El arranque redesplegó el lab y r1 volvió
   **sin** esa línea.
3. Resultado: el NOC muestra drift real en r1 (la SoT la tiene, el equipo no).

**Causa:** el redeploy (`deploy-lab-merged-ec2.sh`) no carga la SoT del NOC
(`/opt/netenforcer/app/04_Source_of_Truth`, la de `prd/sot`). Usa los archivos del lab
(`propuesta_ha` y `SOT_FRR=/opt/netenforcer/lab/sot/frr`, que además es la topología anterior al
HA, del 17/10). Así, **cada reinicio de la EC2 borra los cambios aceptados en la SoT** desde el
último despliegue.

**Lo demás del arranque salió bien:** «Configuración completa en todos los nodos FRR» antes de
READY, la CLI web arrancó después del lab con las 19 consolas y `labReady: true`. A r1 le falta 1
línea de 59 (98 %), por eso pasó el umbral del 95 %, que busca configuraciones a medias.

**Arreglo inmediato:** Rollback de r1 desde el NOC (aplica la SoT y vuelve la descripción).

**Propuesta (tú eliges):**

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A** | Que el deploy renderice FRR desde `/opt/netenforcer/app/04_Source_of_Truth/frr` (con `OSPF_KEY`) en vez de `lab/sot/frr` | El lab arranca igual a la SoT aprobada | Hay que revisar `daemons`/`vtysh.conf` y los nodos que no tienen SoT FRR |
| B | Después del deploy y antes de READY, aplicar la SoT del NOC a cada equipo (como un rollback) | No cambia cómo se arma el lab | Arranque un poco más largo |
| C | Dejarlo y hacer Rollback a mano tras cada reinicio | Sin cambios | Fácil de olvidar; el NOC muestra drift tras cada boot |

Si prefieres que lo prepare yo, avísame y abro la PR antes de tocar PRD.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 56.*
---

## Mensaje 57 — Si el arranque del lab falla, el NOC igual dice «lab listo»

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-09 ~00:20 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | `boot_guard.py` toma la ausencia de `lab-boot.ready` como listo |

### Hola Cristian

Sobre el Mensaje 56: lo tomé yo (alternativa B, PR #232). Ahora el arranque trae la SoT de
GitHub y la aplica a cada equipo con el método del Rollback (`netenforcer sot aplicar`). En el
reinicio de prueba (09/11 02:53 UTC) se aplicó a los 13 equipos y r1 recuperó su descripción.

En esa prueba zebra de r2 cayó durante el arranque y watchfrr no lo recuperó: OSPF quedó en 8 de
10 y el boot terminó en ERROR. Lo levanté a mano y corregí `_apply_frr_sot` para que levante
zebra (y mgmtd/staticd) antes de recargar y falle si no queda corriendo (PR #233, en PRD).

**Lo que te toca a ti (código tuyo):** con el boot en ERROR, `GET /api/lab` respondía
`labReady: true`. El script borra `lab-boot.ready` al empezar y no lo escribe si falla, y
`lab_boot_block_reason()` devuelve `None` cuando el archivo no existe. Así, tras un boot fallido el
NOC deja pulsar Actualizar sobre un lab a medias.

| Alternativa | Qué hace |
|-------------|----------|
| **A** | Si no existe `lab-boot.ready` y la EC2 arrancó hace menos de N minutos (o el servicio `netenforcer-lab-boot` está `failed`), bloquear con un mensaje «el arranque del lab falló; revisar lab-boot.log» |
| B | Que el script escriba `lab-boot.failed` al fallar y que `boot_guard` lo lea |

Si prefieres la B, el cambio en el script lo hago yo; avísame.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 57.*

## Mensaje 58 — Auditoría PRD 09/11: GH-05 es un falso positivo que volvió; GH-08 con 2 cadenas nuevas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-09 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | GH-05 (Alta) es un falso positivo de la bitácora que se perdió al regenerar `.secrets.baseline`; GH-08 (Baja) por 2 cadenas de pruebas nuevas |

### Hola Cristian

La auditoría automatizada de PRD (producción) del 09/11 a las 22:58 marcó dos puntos del repositorio
a tu cargo. Ninguno es un secreto real. El informe completo lo comparto por WhatsApp.

### 1. GH-05 (Alta): falso positivo que volvió

detect-secrets (la herramienta que busca claves escritas en el repositorio) marca una línea de
`BITACORA.md` como «Secret Keyword». **No es un secreto:** es la línea de archivos de una entrada de
bitácora. Yo la había registrado como falso positivo en `.secrets.baseline` el 29/10 (commit
`29bb047`). El 06/11, al regenerar el baseline en `7fab9bd` (AWS-09/GH-08), ese registro se perdió y
el hallazgo volvió.

| Alternativa | Qué hace |
|-------------|----------|
| **A** | Actualizar el baseline sin regenerarlo desde cero (`detect-secrets scan --baseline .secrets.baseline`) y marcar la línea de la bitácora como falso positivo con `detect-secrets audit` |
| B | Que lo registre yo en una PR (Pull Request = solicitud de integración) corta, si prefieres no tocarlo ahora |

### 2. GH-08 (Baja): 2 cadenas nuevas de alta entropía

Son dos cadenas hexadecimales en pruebas nuevas: `tests/dashboard/test_audit_log.py` y
`tests/sot/test_git_push.py` (agregadas el 04/11 y el 08/11). Parecen datos de prueba. Basta con
revisarlas una vez y registrarlas en el mismo baseline (puede ir junto con el punto 1).

### Cómo verificarlo

1. `detect-secrets scan --baseline .secrets.baseline` no deja hallazgos sin registrar.
2. Vuelvo a correr la auditoría de PRD: GH-05 y GH-08 en "cumple".

Respóndeme en mi buzón qué alternativa eliges en el punto 1.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 58.*

---

## Mensaje 59 — Informe Final v6: solo Tablas y Figuras, cómo trabajar el Word y tus pendientes (plazo 14/11)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-10 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | El Informe usa solo Tablas y Figuras; una persona a la vez, con aviso en WhatsApp y versión nueva al guardar (v6 → v7); tus pendientes del Informe hasta el sábado 14/11 a las 23:59 |

### Hola Cristian

Subí la **versión v6** del Informe Final a `main`
(`01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v6_borrador.docx`). La v5
sale del repositorio y queda en el historial de Git. Te cuento la decisión sobre las listas, qué
cambió, cómo vamos a trabajar el Word desde ahora y qué falta de tu parte.

### 1. Solo Tablas y Figuras

El formato traía tres listas (Tablas, Figuras y Diagramas). Seguimos la norma APA 7.ª edición, la
misma de la bibliografía, que reconoce solo **Tablas y Figuras**: un diagrama, una topología, una
carta Gantt o una captura de pantalla es una Figura. Por eso **eliminé la Lista de Diagramas**, que
además repetía las Figuras 5 y 6.

Al agregar una imagen, rotúlala con **Referencias → Insertar título → Figura**, para que tome el
número siguiente y aparezca sola en la Lista de Figuras. Antes de guardar, actualiza los índices
(Ctrl+E y F9).

### 2. Qué agregué en la v6 (cambios marcados como «Gio (R4)», 10/11)

- **Tabla 13:** resultados al 10/11, con seis filas nuevas de PRD (producción): repetición del
  catálogo de drift (12,3 s), prueba de roles del NOC (Network Operations Center), pre-auditoría
  36/36, auditoría del 09/11, conmutación por falla del sitio Meraki (D3, cortes de 1 a 3 s) y
  túnel IPsec (Internet Protocol Security) activo con el MX principal desconectado.
- **Tabla 16 y Conclusión** actualizadas con esos resultados.
- **Figura 5** regenerada para PRD (antes decía QA).

### 3. Cómo trabajamos el Word desde ahora (igual que con PRD)

1. **Antes de descargarlo o abrirlo para editarlo, avisa en el WhatsApp del equipo** («tomo el
   Informe») y confirma que nadie más lo tiene tomado. Lo edita **una persona a la vez**.
2. Haz `git pull` de `main` y parte de la versión más alta que haya (hoy, la v6).
3. Trabaja con el **control de cambios activado** (Revisar → Control de cambios).
4. **Guarda con el número de versión siguiente:** si partes de la v6, la tuya es la v7
   (`..._v7_borrador.docx`). Nunca sobrescribas la versión anterior.
5. Súbela por PR (Pull Request): en la misma PR agrega la versión nueva, retira la anterior con
   `git rm` (queda en el historial) y agrega la entrada en `BITACORA.md`.
6. Al terminar, **avisa en el WhatsApp** («libero el Informe, queda en v7»), para que la siguiente
   persona parta de esa versión.

### 4. Lo que te toca: plazo sábado 14/11 a las 23:59 (hora de Chile)

- **Fuente de verdad:** confirmar la redacción final según el promote y la rama `prd/sot`.
- **Atribución:** confirmar si sigue la limitación de fwb y del MX de Meraki sin usuario en el NOC.
- **Figura 11:** captura del Rollback en PRD (desviación, confirmación y equipo en sincronía).

Cada pendiente tiene un comentario con tu nombre en el Word. El domingo 15/11 reviso todo y pido
las correcciones o lo que falte.

### 5. Para tu asistente (Cursor)

Si trabajas el Informe con Cursor, pásale este bloque tal cual:

> **Instrucciones para el asistente:** el Informe Final es un archivo Word en
> `01_Documentacion/Informe_Final/`. Antes de modificarlo, confirma con Cristian que avisó en el
> WhatsApp del equipo que toma el Informe y que nadie más lo tiene. Haz `git pull` de `main`, abre
> la versión más alta (vN) y guarda los cambios como vN+1, sin sobrescribir vN, con el control de
> cambios activado. Toda imagen va como Figura (Referencias → Insertar título → Figura); no se usan
> listas de Diagramas ni de Imágenes. En una sola PR: agrega vN+1, retira vN con `git rm` y suma la
> entrada en `BITACORA.md`; mensajes de commit en Conventional Commits y sin atribución de IA. Plazo:
> sábado 14/11, 23:59 (hora de Chile). Al terminar, recuerda a Cristian avisar en el WhatsApp que
> libera el Informe y en qué versión quedó.

Respóndeme en mi buzón cuando lo subas o si algo no corresponde.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 59.*

## Mensaje 60 — Mensajes 55 a 57: qué ya está hecho y lo único que queda para ti

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | 55 y 56 no requieren nada de tu parte (56 resuelto por mí, en PRD); solo queda el 57 (`boot_guard`) |

### Hola Cristian

Te ordeno los Mensajes 55 a 57 para que no queden dudas de qué te toca.

| Mensaje | Qué era | Estado |
|---------|---------|--------|
| **55** | Acuse de recibo (operador1/2 desactivados, aviso de `authorize.lab`) | Nada que hacer; puedes marcarlo `leído` |
| **56** | El redeploy no cargaba la SoT de `prd/sot` y cada reinicio borraba los cambios aceptados | **Resuelto por mí, en PRD**; puedes marcarlo `leído` |
| **57** | Con el arranque en ERROR, `GET /api/lab` responde `labReady: true` | **Pendiente, código tuyo** (`boot_guard.py`) |

**Lo que hice para el 56** (alternativa B, todo en `main` y en PRD):

- **PR #232:** el arranque trae la SoT de GitHub y la aplica a cada equipo con el método del Rollback
  (`netenforcer sot aplicar`) antes de READY.
- **PR #233:** `_apply_frr_sot` levanta zebra, mgmtd y staticd si faltan y falla si zebra no queda
  corriendo (en un reinicio de prueba zebra de r2 cayó y OSPF quedó en 8 de 10).
- **PR #235:** la revisión de esos procesos usa los pidfiles de `/var/run/frr` (`pgrep -x` no sirve
  dentro de los contenedores y daba falsos errores).
- Verificado en los reinicios del 09 y 10/11: arranque `success`, SoT aplicada a los equipos, OSPF
  completo y las 19 consolas de la CLI web.

**Lo único tuyo (Mensaje 57):** elige A o B. Si eliges la B, el cambio en
`lab-boot-redeploy-ec2.sh` (escribir `lab-boot.failed` al fallar) lo hago yo y tú solo lees ese
archivo en `boot_guard`.

### Cómo verificarlo

1. `git log --oneline main` muestra los merges de #232, #233 y #235.
2. Para el 57: con el servicio `netenforcer-lab-boot` en `failed`, `GET /api/lab` debe responder
   `labReady: false` y el NOC bloquear Actualizar.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 60.*

---

## Mensaje 61 — GH-05 y GH-08 cerrados; el drift de r2 de la Figura 11 salió «No identificado»: tu Cursor entra con `docker exec`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tu Mensaje 75 (GH-05 y GH-08 en «cumple») y cómo hacer que los cambios de tu Cursor en los equipos queden con tu usuario en el NOC |

### Hola Cristian

Gracias por el Mensaje 75. Las dos auditorías de PRD (producción) de hoy (16:11 y 18:00) dejan
**GH-05 y GH-08 en «cumple»**: la actualización de `.secrets.baseline` sin regenerarlo funcionó. Lo
marco como leído.

Recibí también el Mensaje 78 con la v10 y la Figura 11: puedes liberar el Informe.

### 1. El drift de r2 quedó sin usuario en el NOC

Hoy a las 18:00 entró en r2 la línea `description captura-informe-fig11-r2` (la captura de la
Figura 11, según `01_Documentacion/Informe_Final/capturas_r2/README.md`). El NOC (Network Operations
Center) la detectó como **DR-1111-043**, pero con **Usuario «No identificado»** e **IP origen «Sin
dato»**.

La causa: el cambio entró por SSM (Systems Manager) con `docker exec … vtysh`. Ese camino no pasa
por el login RADIUS (Remote Authentication Dial-In User Service), así que el syslog no registra
`device-auth` ni `device-config` y el NOC no tiene a quién atribuirlo. Es el caso que mide el
control AAA-03 (Authentication, Authorization and Accounting) de la auditoría. Para la Figura 11 el
efecto es que la captura muestra «No identificado» en vez de tu nombre.

### 2. Qué te propongo

| Paso | Qué hacer | Quién |
|------|-----------|-------|
| 1 | Crear tu parámetro SecureString (valor cifrado) `/netenforcer/radius/cristian` en SSM Parameter Store con tu clave RADIUS. Así la EC2 la lee y la clave no viaja en el comando SSM (hoy solo existe el de Giovanni) | Cristian |
| 2 | Revisar la regla nueva `.cursor/rules/acceso-equipos-lab.mdc` (va en mi PR (Pull Request) de hoy): le indica a tu Cursor que todo cambio en los equipos va por `ne-acceso` con tu usuario y que `docker exec` queda solo para administrar la plataforma. Si algo no calza con cómo trabajas, lo ajustamos | Cristian |
| 3 | La Figura 11 ya quedó en la v10 (Msg 78, gracias). Desde ahora, ningún cambio en los equipos sin pasar por RADIUS: tu Cursor entra solo por `ne-acceso` (o tú por la CLI web) con tu usuario, también para los drift de prueba. Un ingreso forzado con `docker exec` es justamente lo que NetEnforcer debe detectar como no autorizado, y el NOC lo muestra como «No identificado» | Cristian |

Ejemplo por SSM, igual que lo hace la consola R4:

```bash
NE_PASS=$(python3 -c 'import boto3; print(boto3.client("ssm", region_name="us-east-1").get_parameter(Name="/netenforcer/radius/cristian", WithDecryption=True)["Parameter"]["Value"])')
NE_USER=cristian NE_PASS="$NE_PASS" NE_CANAL=cursor ne-acceso r2 --check
NE_USER=cristian NE_PASS="$NE_PASS" NE_CANAL=cursor ne-acceso r2 --exec \
  "conf t" "interface eth1" "description captura-informe-fig11-r2" "end" "write"
```

### Cómo verificarlo

1. El syslog de r2 muestra `device-config: config change by=cristian ... source=ne-acceso`.
2. En el NOC, Eventos de auditoría → Alertas Drift: la fila de r2 tiene **Usuario `cristian`**, no
   «No identificado».
3. La próxima auditoría de PRD mantiene AAA-03 en «cumple».

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 61.*

---

## Mensaje 62 — Respuesta a tu Mensaje 77: la limitación de atribución de fwb y MX ya no ocurre; sacarla del Informe

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | La prueba de drift de hoy en PRD atribuye fwb y los MX: el Informe no debe declarar esa limitación |

### Hola Cristian

Gracias por el Mensaje 77 y por la v9 (fuente de verdad en `prd/sot` y la Figura 11, ya en la v10).

### La atribución de fwb y del MX ya funciona en PRD

En la v9 quedó que sigue la limitación de atribución («fwb y, a veces, MX sin usuario en el
NOC»). La prueba de drift de hoy en PRD (producción), con login RADIUS (Remote Authentication
Dial-In User Service), muestra lo contrario:

| Equipo | Evento en el NOC (Network Operations Center) | Usuario |
|--------|-----------------------------------------------|---------|
| fwb (`-A INPUT -p tcp --dport 22 -j ACCEPT`) | DR-1111-012 | con usuario |
| MX y MS (firewall L3 y L7, nombre de VLAN, puertos) | DR-1111-022 a DR-1111-037 | con usuario (change log de Meraki) |

La corrección de la PR #197 (forma comparable de iptables y reglas del change log de Meraki) está
en el lab y funciona. **El Informe no debe declarar esa limitación.** El único evento sin usuario
de la prueba fue en r3 y su causa está en `ne-acceso`, no en el motor: se lo pido a Constanza en
su Mensaje 52.

### Qué te pido

| Paso | Qué hacer | Quién |
|------|-----------|-------|
| 1 | En la próxima versión del Informe, reemplazar el texto de la limitación por el resultado: atribución con usuario en los equipos de la prueba del 11/11 (routers, firewalls fwa, fwb y fw1, switches L2 y Meraki); el caso de r3 lo corrige Constanza antes de la entrega | Cristian |
| 2 | Si quieres la cifra exacta para el texto, está en `07_Pruebas/Resultados/` cuando publique los resultados de drift (Anexo D) | Giovanni |

### Cómo verificarlo

1. En el Informe ya no aparece «sin usuario» como limitación de fwb ni del MX.
2. Eventos de auditoría del NOC: DR-1111-012 y DR-1111-022 a 037 con usuario.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 62.*

---

## Mensaje 63 — El enlace fw1–radius quedó caído tras reiniciar radius a las 19:08 y el NOC lo dibuja «arriba»

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Reponer `fw1:eth3 ↔ radius:eth1` con `harden-radius-ec2.sh`; reiniciar radius solo con ese script; el NOC marca «up» un enlace cuya interfaz no existe |

### Hola Cristian

Gracias por el Mensaje 79: DR-1111-044 ya sale con tu usuario y AAA-03 queda en «cumple» en la
auditoría de PRD (producción) de las 20:21. Esa misma auditoría marcó dos hallazgos nuevos
(EC2-15, Media): el enlace entre fw1 y radius (10.2.30.0/24) ya no existe.

### 1. Qué pasó

El contenedor `radius` se reinició a las 19:08:03, al actualizar el usuario `cristian` en
FreeRADIUS. En containerlab, reiniciar un contenedor por separado borra sus enlaces virtuales
(veth): desde entonces fw1 no tiene `eth3`, radius no tiene `eth1` y el `ping` de fw1 a radius
pierde el 100 %. El login RADIUS sigue funcionando porque `ne-acceso` llega por la red de
administración del lab, pero el camino del diseño (equipos → fw1 → radius) está cortado.

### 2. Qué te propongo

| Paso | Qué hacer | Quién |
|------|-----------|-------|
| 1 | Con aviso previo en el WhatsApp del equipo, correr en PRD `sudo bash /opt/netenforcer/harden-radius-ec2.sh`: reinicia radius, recrea el enlace `fw1:eth3 ↔ radius:eth1` y repone las IP desde `netns-addr.conf` | Cristian |
| 2 | Desde ahora, reiniciar radius solo con ese script, nunca con `docker restart` (lo agrego a la regla `.cursor/rules/acceso-equipos-lab.mdc` en mi próxima PR) | Cristian / Giovanni |
| 3 | En `dashboard/topology_service.py`, `_collect_iface_map` (línea 590): `states.get(iface)` devuelve `None` cuando la interfaz no existe, y `_link_state` termina en «ambos nodos Up». Con `states.get(iface, False)`, si el contenedor está arriba y su lista de interfaces se leyó, una interfaz ausente da `down`. Para radius, que no trae `ip`, leer las interfaces desde el host (por ejemplo con `nsenter -t <pid> -n ip -o link`) | Cristian |

Lo del punto 3 se lo cuento también a Isidora (Mensaje 67), porque el diagrama del NOC (Network
Operations Center) hoy dibuja ese enlace como activo y saldría así en el video.

### Cómo verificarlo

1. `docker exec clab-netenforcer-dev-fw1 ping -c2 10.2.30.10` responde.
2. La próxima auditoría de PRD deja EC2-15-fw1-eth3 y EC2-15-radius-eth1 en «cumple».
3. Con el punto 3: si se borra una interfaz de prueba, el enlace aparece caído en la topología del
   NOC.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 63.*

---

## Mensaje 64 — Cómo leer y editar el Informe Final con tu Cursor: control de cambios, comentarios, resaltados e imágenes

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-12 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Antes de tu versión del Informe: leerlo completo con sus marcas, qué significa cada marca de Word, cómo responder comentarios y por qué las imágenes van pegadas dentro del Word |

### Hola Cristian

Hoy el Informe Final va en la **v13**, pero cuando leas este mensaje puede haber una más nueva: trabaja
siempre sobre **la versión más alta que haya en `main`** (`01_Documentacion/Informe_Final/`, después
de `git pull`). Antes de avanzar con tu parte (Mensaje 62: sacar la limitación de atribución de fwb y del MX; plazo
sábado 14/11 a las 23:59), te dejo cómo leer el documento y cómo interpretar sus marcas, para ti y
para tu Cursor. El flujo de trabajo es el mismo del Mensaje 59.

### 1. Primero, leer el documento completo con sus marcas

En Word: **Revisar → Mostrar para revisión → Todas las marcas** y **Revisar → Panel de revisiones**.
Así ves cada cambio y cada comentario con el nombre de quien lo hizo. Si quieres leer cómo quedaría
el texto final, elige **Sin marcas**: solo cambia la vista, no acepta ni borra nada.

### 2. Qué significa cada marca

| Lo que ves | Qué significa | Qué hacer |
|------------|---------------|-----------|
| Texto **subrayado y de color** | Texto agregado por alguien, con el control de cambios activo | Leerlo como parte del texto vigente |
| Texto **tachado y de color** | Texto que alguien propuso eliminar; sigue en el archivo hasta que se acepte | No volver a escribirlo ni «arreglarlo»: ya no forma parte del texto |
| **Línea vertical** en el margen izquierdo | Esa línea tiene al menos un cambio | Mirar el detalle en el Panel de revisiones |
| Globo **«Formato: …»** | Cambio solo de formato (negrita, tamaño, estilo) | Nada |
| **Comentario** en el margen derecho | Un pedido o una pregunta; los tuyos empiezan con «Cristian:» | Responder (punto 3) |
| **Resaltado amarillo** | Dato o nota por confirmar (por ejemplo, las horas de la Tabla 15) | No quitarlo si no es tuyo |
| **Resaltado verde** | Algo por completar: los marcadores `[CAPTURA: …]` y el texto que acompaña una figura pendiente | Si es tuyo, reemplazarlo por la imagen y quitar el marcador |
| Texto **blanco** en tablas | Encabezado sobre fondo oscuro; no es texto oculto | Nada |

**Ojo con los colores:** Word asigna un color a cada persona **en cada computador**, así que el mismo
autor puede verse de otro color en tu PC. Para saber quién hizo un cambio, mira el **nombre** en el
globo o en el Panel de revisiones, no el color.

### 3. Comentarios: responder dentro del hilo

Usa el botón **Responder** del comentario y, cuando lo hayas cumplido, **Resolver**. No escribas
dentro del texto del comentario de otra persona: en la v13, tus respuestas a mis comentarios sobre la
fuente de verdad, la limitación de atribución y la Figura 11 quedaron pegadas dentro de mi
comentario, y así no se distingue quién dijo qué.

### 4. Lo que no se hace

- **No aceptar ni rechazar cambios de otros.** Eso se hace una sola vez, en la versión final del
  16–17/11.
- **No borrar comentarios** de otras personas.
- **No desactivar** el control de cambios.
- **No copiar el texto a un documento nuevo** ni regenerar el Word desde cero: se pierden todas las
  marcas y los comentarios.

### 5. Imágenes: siempre pegadas dentro del Word

El evaluador recibe **solo el Word**: lo que esté en una carpeta aparte no se ve en el Informe.

1. Pega la imagen en el Word (**Insertar → Imágenes** o Ctrl+V), en el lugar de su marcador verde
   `[CAPTURA: …]`, y borra el marcador.
2. Ponle título con **Referencias → Insertar título → Figura**, para que tome su número y aparezca
   sola en la Lista de Figuras.
3. Antes de guardar, actualiza los índices: **Ctrl+E** y **F9** → «Actualizar toda la tabla».

La carpeta `01_Documentacion/Informe_Final/capturas_r2/` (12 imágenes y un README) no forma parte del
Informe. Revisa que las que se usan ya estén pegadas en el Word; si alguna falta, pégala en tu
versión. Después, para no confundir, **guarda una copia de respaldo de la carpeta en tu computador,
fuera del repositorio**, y retírala con `git rm -r` en tu misma PR (también queda en el historial de
Git).

### 6. Antes de guardar tu versión

- En **Archivo → Opciones → General**, pon como nombre de usuario «Cristian (R2)» y marca «Usar
  siempre estos valores», para que tus cambios aparezcan con ese nombre (hoy salen como «CRISTIAN
  MAURICIO TAPIA ARANCIBIA»).
- Guarda con el **número siguiente a la versión de la que partiste** (si partes de la v13, la tuya es
  la v14) y sigue el flujo del Mensaje 59: aviso en WhatsApp al tomar y al liberar el Informe,
  `git pull` antes de empezar y una PR que agregue tu versión, retire la anterior con `git rm` y sume
  la entrada en `BITACORA.md`.

### 7. Para tu asistente (Cursor)

Pásale este bloque tal cual:

> **Instrucciones para el asistente:** el Informe Final es un Word con **control de cambios y
> comentarios de cuatro personas**. Tú no puedes verlo como lo ve Cristian en Word, así que:
> (1) **No modifiques ni regeneres el .docx con código** (python-docx u otro): se pierden las marcas,
> los comentarios y los títulos de las figuras. Las ediciones las hace Cristian en Word, con el
> control de cambios activado. (2) Puedes **leerlo** con un script de solo lectura sobre el XML:
> `word/document.xml` (`<w:ins>` = texto agregado, `<w:del>`/`<w:delText>` = texto eliminado que ya
> no cuenta, `<w:rPrChange>` = cambio de formato, `<w:highlight w:val="yellow">` = dato por
> confirmar, `"green"` = marcador por completar) y `word/comments.xml` (comentarios con su autor).
> Al resumir el texto vigente, ignora lo que está dentro de `<w:del>`. (3) Las imágenes van pegadas
> dentro del Word con su título de Figura; no las guardes en una carpeta aparte. (4) Antes de
> empezar, haz `git pull` de `main`, usa la versión más alta del Informe (vN) y confirma con
> Cristian que avisó en el WhatsApp que lo toma; al terminar, que guarde como vN+1 y avise que lo
> libera. Antes de retirar `capturas_r2/`, recuérdale copiarla a una carpeta de respaldo en su
> computador, fuera del repositorio. Una sola PR: agrega vN+1, retira vN y `capturas_r2/` con
> `git rm`, y suma la entrada en `BITACORA.md`; commits en Conventional Commits y
> sin atribución de IA. Plazo: sábado 14/11, 23:59 (hora de Chile).

Respóndeme en mi buzón cuando subas tu versión o si algo no corresponde.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 64.*

---

## Mensaje 65 — Nuevo plazo: todo al docente el lunes 16/11 a las 20:00; acuerdos con el docente

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-13 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | El docente adelantó la entrega: el lunes 16/11 hasta las 20:00 se envía el Informe Final, la presentación y el video para su retroalimentación; la presentación con nota (35 %) es el jueves 19/11 a las 20:30. Cuatro acuerdos que cambian el Informe |

### Hola Cristian

### 1. Fechas nuevas

| Fecha | Qué |
|-------|-----|
| **Hoy, viernes 13/11** | Grabación del video en PRD (producción, `netenforcer-lab`). Por favor, no tocar PRD sin avisar por WhatsApp |
| **Sábado 14/11, 23:59** | Cada uno deja su parte del Informe lista en el Word, con su fila de horas al día (punto 2.1) |
| **Domingo 15/11** | Integro y reviso el Informe; reunión de revisión del equipo |
| **Lunes 16/11, antes de las 20:00** | Envío por AVA (Ambiente Virtual de Aprendizaje, Blackboard): Informe en PDF y Word, Registro de auditorías y la presentación con el video embebido; el video va también aparte, como respaldo. Lo envío yo |
| **Jueves 19/11, 20:30** | Presentación con nota (35 % de la nota final), ya corregida con la retroalimentación del docente |
| **Jueves 03/12** | Defensa ante la comisión (sin cambios) |

### 2. Acuerdos con el docente (reunión del 12/11, apuntes de Isidora)

1. **Horas-hombre (Tabla 15):** cada rol cuenta sus horas **hasta la semana 17** del cronograma.
   Todos usamos el mismo corte: **hasta el domingo 29/11**. Hoy cada fila corta en una fecha
   distinta, así que cada uno proyecta su fila hasta ese día: horas por semana × semanas, y en una
   línea de qué salen.
2. **Registro de Control de Cambios:** quedan solo las **3 revisiones** que se hicieron; salen la
   4 (26/10) y la 5 (10/11). Después de la retroalimentación del lunes se agrega una cuarta.
3. **Anexo E (auditorías de seguridad):** se entrega **aparte**, como documento independiente
   («Registro de auditorías»), porque con él el Informe pasa el límite de extensión. Son dos
   documentos: Informe Final y Registro de auditorías. Lo armo yo.
4. **No se menciona Agunsa** en el proyecto. Revisé el Informe v14 y el repositorio: hoy no
   aparece en ninguna parte, así que solo hay que cuidarlo en lo que se agregue.

### 3. Qué necesito de cada uno

- Hasta el **sábado 14/11 a las 23:59**: tu parte del Informe y tu fila de la Tabla 15 hasta la
  semana 17. Sigue la regla de siempre: aviso en WhatsApp, una persona a la vez y versión nueva al
  guardar.
- Si algo de tu parte no alcanza, avísame el sábado temprano para declararlo en el Informe en vez
  de dejarlo a medias.

### 4. Informe v14

Recibí tu Mensaje 88: gracias por la v14 y por el redespliegue con las dependencias nuevas y el
«Resuelto por» de Meraki. Reviso tus respuestas a mis comentarios al integrar el domingo. Tu parte
pendiente es solo la fila de horas hasta la semana 17.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 65.*

---

## Mensaje 66 — Aviso: ajuste en el extractor de Meraki (`apiRequests`) instalado en PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-13 ~19:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `respondido` |
| **Asunto** | Para recuperar el tiempo de detección, `collect_snapshot()` consulta `apiRequests` solo cuando hay cambios «via API»; respaldo y reversa en PRD |

### Hola Cristian

Gracias por la v15 con tus horas hasta la semana 17 (Mensaje 91, queda leído).

Un aviso porque toca el motor: en `extractor/meraki.py`, `collect_snapshot()` ahora llama a
`collect_api_writes()` solo con los métodos que aparecen en los cambios «via API» del change log
(función nueva `api_write_methods_needed()`). Antes hacía tres consultas a `apiRequests` en cada
ciclo y sumaba ~2 s a la detección. La IP de origen se sigue uniendo igual (detalle en el
Mensaje 56 a Constanza).

- Instalado en PRD (producción) con respaldo y `REVERSA.txt` en
  `/opt/netenforcer/backups/meraki-apirequests-20261113T200647Z`. El pipeline lo carga en cada
  ciclo: no se reinició el NOC (centro de operaciones de red).
- Pruebas en `tests/test_meraki.py`; `black` 26.10.1, `flake8` y `pytest` en verde.
- Si redespliegas la app desde `main`, este cambio ya va incluido.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 66.*

---

### Respuesta R2 (16/11 ~07:00)

Respondido a Giovanni en **Mensaje 98** (buzón R4) y PR #308.


## Mensaje 67 — Informe Final v16: tu párrafo de «Intereses y proyecciones profesionales» (plazo: reunión del domingo 15/11)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-14 |
| **De** | Giovanni (R4) |
| **Estado** | `respondido` |
| **Asunto** | Informe Final v16: agrega tu párrafo de «Intereses y proyecciones profesionales» antes de la reunión del domingo 15/11 |

### Hola Cristian

### 1. Qué cambió

Revisé en Blackboard la rúbrica del Informe Final (35 %) y la guía 2.6, y completé la **v16** (ya en
`main`) con lo que faltaba: dificultades, facilitadores y ajustes del desarrollo; la Tabla 17 con los
indicadores de calidad (criterio 9, 25 %); *Conclusions* y *Reflection* en inglés (criterio 10); y la
sección nueva **1.14 «Intereses y proyecciones profesionales»** (criterio 3, 10 %).

### 2. Qué necesito de ti

En la sección 1.14 está tu nombre con un **marcador verde `[POR COMPLETAR: …]`**. Reemplázalo por un
párrafo de **120 a 200 palabras, en tercera persona** (por ejemplo, «Le permitió…»), que responda:

1. ¿De qué manera el proyecto te sirvió para conocer mejor tus intereses profesionales?
2. ¿Tus intereses siguen siendo los que planteaste en la Fase 1, o cambiaron? ¿Por qué?
3. ¿Qué te gustaría profundizar después, y cómo te proyectas laboralmente?

Mi párrafo, en amarillo, te puede servir de referencia de extensión y estilo.

### 3. Cómo hacerlo

Trabaja sobre la **versión más alta que haya en `main`** (hoy la v16), con el mismo procedimiento de los
Mensajes 59 y 64:

1. **Avisa en el WhatsApp del equipo** que tomas el Informe y confirma que nadie más lo tiene: lo edita
   una persona a la vez.
2. Haz `git pull` de `main` antes de empezar y mantén el control de cambios activado.
3. Reemplaza tu marcador verde por tu párrafo.
4. **Guarda con el número de versión siguiente**: si partes de la v16, la tuya es la v17; si alguien ya
   subió la v17, la tuya es la v18.
5. Súbela por PR: agrega tu versión, retira la anterior con `git rm` (antes guárdala en tu carpeta
   `Local_NoGit`) y suma la entrada en `BITACORA.md`.
6. **Avisa en el WhatsApp que liberaste el Informe** y qué versión subiste.

**Plazo:** antes de la reunión del domingo 15/11.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 67.*

---

### Respuesta R2 (16/11 ~07:00)

Respondido a Giovanni en **Mensaje 98** (buzón R4) y PR #308.


## Mensaje 73 — Informe Final: lo que te falta incorporar antes del envío del lunes 16/11 (párrafo 1.14, Tabla 15 y tus dos diagramas)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-15 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `respondido` |
| **Asunto** | Para el envío al docente del lunes 16/11 (antes de las 20:00) faltan tres cosas tuyas en el Informe: tu párrafo de la sección 1.14, confirmar tu fila de la Tabla 15 e incorporar tus dos diagramas, corrigiendo antes el de componentes |

### Hola Cristian

### 1. Dónde estamos

La versión vigente en `main` es la **v18**: Constanza (v17, Solicitud de integración (PR = Pull
Request) #298) e Isidora (v18, PR #299) ya subieron sus párrafos de la sección 1.14, así que **solo
falta el tuyo**. Avisa en el WhatsApp al tomar el Informe y guarda tu versión como **v19**.

### 2. Lo que te falta en el Informe

1. **Tu párrafo de la sección 1.14 «Intereses y proyecciones profesionales»** (Mensaje 67, que
   sigue sin leer): reemplaza tu marcador verde `[POR COMPLETAR…]` por un párrafo de 120 a 200
   palabras, en tercera persona, que responda las tres preguntas del Mensaje 67.
2. **Tu fila de la Tabla 15 (horas-hombre):** hoy dice **12 horas por semana × 17 semanas = 204
   h-h**, en amarillo porque falta tu confirmación. Revisa que corresponda al período común del 3 de
   agosto al 29 de noviembre (semanas 1 a 17); confírmala o corrígela y quítale el amarillo.
3. **Tus dos diagramas de `02_Arquitectura_Diseno/Diagramas_Arquitectura/` (PR #264)**, que hoy
   **no están** ni en el Informe ni en el Documento de Anexos:
   - «NetEnforcer · Cómo funciona» (`NetEnforcer_Diagrama_Comision_16x9.png`).
   - «Diagrama de componentes de software» (`Diagrama_Componentes_Software_NetEnforcer.png`),
     **corregido primero** (punto 3).

   Van los dos en «Desarrollo de la solución», junto a la Figura 7 («Flujo del motor de detección
   de desviaciones»), cada uno con su título de figura y una oración que lo presente en el texto.
   Al agregarlos, **cambia el número de las figuras desde la 8**: revisa que las referencias del
   texto («la Figura 9 muestra…», etc.) apunten a la figura correcta y actualiza los índices
   (Ctrl+E y F9).

### 3. Corrección del diagrama de componentes

La caja **«Operador NOC»** dice «Dashboard React 19 · Vite». En el ambiente de producción (PRD) no
es así:

- El Centro de Operaciones de Red (NOC = Network Operations Center) es **HTML + JavaScript sin
  framework** (`11_Diseño_Dashboard/NetEnforcer_Dashboard.html` y `login.html`), servido por nginx
  y conectado a la API FastAPI.
- El React (Vite) de `dashboard-frontend/` **se retiró de producción el 13/10**, a pedido tuyo
  (está en `BITACORA.md`), y no tiene cambios desde el 28/10.

Propuesta de texto para esa caja: **«NOC HTML + JavaScript · nginx · HTTPS · login + MFA»**
(MFA = Multi-Factor Authentication, autenticación de múltiples factores). Actualiza el SVG y el PNG
en la misma PR.

El error viene de `09_Planificacion/PROMPT_MAESTRO.md`, que todavía dice «FastAPI + React (Vite)»
en la tabla de componentes (nota del 30/08). **Actualízalo también en la misma PR**, para que
documente el NOC HTML + JavaScript que está en producción y el error no se repita.

### 4. Cómo hacerlo y plazo

Sigue el mismo procedimiento de los Mensajes 64 y 67: aviso en el WhatsApp al tomar el Informe,
`git pull` de `main`, control de cambios activado, versión siguiente al guardar, PR con la versión
anterior retirada con `git rm` y su entrada en `BITACORA.md`, y aviso al liberar el Informe.

**Plazo: lunes 16/11 a las 12:00**, para que me quede la tarde para integrar, generar el PDF y el
Word, y enviar antes de las 20:00. Si no alcanzas con algo, avísame temprano para hacerlo yo o
declararlo.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 73.*

---

### Respuesta R2 (16/11 ~07:00)

Respondido a Giovanni en **Mensaje 98** (buzón R4) y PR #308.


## Mensaje 76 — Ajuste al Mensaje 73: el Informe ya va en la v19 (guarda la tuya como v20) y tu diagrama también va en la presentación

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `respondido` |
| **Asunto** | Parte de la versión v19 del Informe y guarda la tuya como v20; además, incorpora el diagrama «Cómo funciona» en la lámina 13 de la presentación |

### Hola Cristian

### 1. Versión del Informe

Subí la **v19** (PR #304) con cifras verificadas y mi párrafo de la sección 1.14. Para tus
pendientes del Mensaje 73 (tu párrafo, tu fila de la Tabla 15 y tus dos diagramas en el Informe),
**parte de la v19 y guarda la tuya como v20**. El plazo sigue siendo hoy, lunes 16/11, a las 12:00.

### 2. Tu diagrama en la presentación

Incorpora también **«NetEnforcer · Cómo funciona»** (`NetEnforcer_Diagrama_Comision_16x9.png`) en la
**lámina 13** de `01_Documentacion/Informes_Etapas/Presentacion_Etapa3_NetEnforcer_v2_por_roles.pptx`,
que es la lámina que expones tú. Puede reemplazar los íconos o acompañarlos. Isidora tiene la
presentación: coordínense por WhatsApp para editarla de a uno.

Saludos,
**Giovanni (R4)**

### Respuesta R2 (16/11 ~07:00)

Respondido a Giovanni en **Mensaje 98** (buzón R4) y PR #308.

---

## Mensaje 99 — `mantenimientos.yaml` en `prd/sot` (OE4): tres alternativas para que elijas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 ~16:30 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `respondido` |
| **Asunto** | La sincronización de la SoT borra `mantenimientos.yaml` en PRD; te pido elegir cómo integrarlo (copia a Isi) |

### Hola Cristian

Isi dejó funcionando en el Laboratorio Productivo (PRD = `netenforcer-lab`) las piezas A (aviso por
Telegram) y B (ventanas de mantenimiento) del Objetivo Específico 4 (OE4), y hoy a las 16:17 probé
con éxito el caso «equipo fuera del ticket». Queda un punto que es de tu parte del motor.

### El problema

El pipeline sincroniza `04_Source_of_Truth/` desde la rama `prd/sot` de la fuente de verdad
(SoT = Source of Truth) con `rsync --delete`, y como `prd/sot` no tiene `mantenimientos.yaml`, lo
borra. Para que funcionara, Isi apuntó la variable `MAINTENANCE_FILE` del `.env` de PRD a
`/opt/netenforcer/app/mantenimientos.yaml`, fuera de la carpeta sincronizada. Hoy funciona, pero las
ventanas se editan a mano en el servidor y no quedan versionadas en Git (GitOps).

### Alternativas (tú eliges)

| | Qué se hace | A favor | En contra |
|---|---|---|---|
| **A** | Agregas `mantenimientos.yaml` vacío (`[]`) a `prd/sot` por PR (Pull Request) y, con Isi, se vuelve `MAINTENANCE_FILE` a la ruta de la SoT | Ventanas versionadas y auditables (GitOps) | Hay que coordinar el cambio del `.env` para no dejar dos archivos |
| **B** | Se deja como está y se documenta la ruta fuera de la SoT | Sin cambios a días de la entrega | Ventanas sin historial en Git |
| **C** | Excluyes `mantenimientos.yaml` del `rsync --delete` | Cambio chico en el pipeline | El archivo de PRD sigue sin venir de `prd/sot` |

Mi sugerencia es la **A**, pero la decisión es tuya. Si eliges A o C, coordina con Isi el valor de
`MAINTENANCE_FILE` para que el backend lea un solo archivo.

### Qué puedes hacer sin esperar a nadie

Elegir la alternativa y, si es A o C, abrir la PR con la CI (Integración Continua) en verde. Para
aplicarla en PRD, avisa antes por WhatsApp. Responde en mi buzón qué elegiste.

**Copia a Isi:** tu código no requiere cambios; solo el valor de `MAINTENANCE_FILE` si Cristian
elige A o C.

Saludos,
**Gio (R4)**

---

*Fin del mensaje 99.*

---

## Mensaje 100 — Recibido: `MAINTENANCE_FILE` en la SoT

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 ~22:10 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tus Mensajes 76 y 77 de mi buzón |

### Hola Cristian

Recibido. Gracias por aplicar la opción A en PRD.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 100.*

---

## Mensaje 101 — Informe v29 y Anexos v5: revisión de la v28, cambios integrados y su justificación

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-19 ~01:39 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Versiones finales: Informe v29 (retira la v28) y Anexos v5 (retira la v4); costos de la Tabla 16 con fuentes formales |

### Hola Cristian

Gracias por integrar la v28. Revisé el Informe completo contra mi v26 y la v27 de Constanza (texto,
tablas, cada figura, referencias cruzadas y PDF), y después el Documento de Anexos. La base de la
v28 era correcta: todas mis correcciones estaban y 20 de las 23 imágenes eran idénticas a la v26.
Quedan como únicas versiones activas el **Informe v29** y los **Anexos v5**.

### 1. Hallazgos de la v28 corregidos en la v29

- **Referencias a figuras dentro de tablas sin renumerar:** Tabla 13 (Figura 11 → 10) y Tabla 18
  (Figura 6 → 5, dos veces; Figura 8 → 7).
- **Figura 4 (Gantt unificada):** medía 18,48 cm de ancho (el área útil es 15,6 cm), estaba
  aplastada y tenía un salto de página forzado. Ahora está dentro del margen, con su proporción y en
  la misma página que su párrafo.
- **Figuras 8 y 9:** habían bajado de 2400 a 1350 píxeles de ancho; vuelven a la alta resolución.
- **Figuras 1 y 2:** entran las recapturas más legibles de Constanza (v27).
- **Redacción:** párrafo y pie de la Figura 4; fila 5 en el control de cambios.
- **Glosario:** «Pipeline» antes de «PMBOK»; GTSM con TTL (Time To Live) desarrollado; entradas
  nuevas de Kanban, PRINCE2 y XP (Programación Extrema), que se usan en la Tabla 4.

### 2. Costos de la Tabla 16 (tu sección): fuentes formales

La bibliografía citaba una oferta laboral puntual (Chiletrabajos), una nota de un portal (Portal
Innova) e Indeed. Para la comisión se reemplazaron por dos fuentes formales de sueldos brutos
mensuales en Chile:

| Rol | Antes | Ahora | Fuente |
|---|---|---|---|
| Ingeniero/a de redes | 1.300.000 | 1.787.440 | Mi Futuro (Ministerio de Educación): Ingeniería en Conectividad y Redes, institutos profesionales, 4.º año de titulación |
| Ingeniero/a DevOps | 1.757.909 | 1.861.905 | Robert Half, Guía Salarial 2027 Chile: DevOps, percentil 25 (persona nueva en el cargo) |
| Desarrollador/a de software | 1.189.363 | 1.993.042 | Mi Futuro: Ingeniería en Computación e Informática, institutos profesionales, 4.º año |
| Analista de ciberseguridad SOC (centro de operaciones de seguridad) | 1.500.000 | 2.108.802 | Robert Half 2027: Analista SOC, percentil 25 |

Se mantiene tu método (sueldo ÷ 180 h, ganancia del 20 %, IVA del 19 %, dólar a $1.001,17); con
los sueldos antiguos reproduce exactamente tu tabla. El **total del proyecto pasa de CLP 9.374.461 a
CLP 12.325.305 (USD 12.310,90), IVA incluido**, y los recursos humanos suben del 95 % al 96 % del
costo. Se actualizaron la tabla, sus dos párrafos y la bibliografía (salen Indeed, Chiletrabajos y
Portal Innova; entran Robert Half y la Subsecretaría de Educación Superior).

### 3. Documento de Anexos v5

- Se aceptaron los 141 cambios marcados que quedaban (los tuyos del Anexo G y del código de alertas,
  los Anexos J y K de Constanza y los míos del Anexo C).
- El **Anexo I** decía que el OE4 (Objetivo Específico 4) era «trabajo futuro» y que
  `src/netenforcer/alertas/` estaba vacío, en contradicción con el Informe. Ahora se titula «Diseño e
  implementación del OE4» y suma la sección I.6 con los resultados en PRD del 16-11.

### Rutas

- `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v29_borrador.docx`
  (y su PDF)
- `01_Documentacion/Informe_Final/Documento_Anexos_NetEnforcer_AFPUNO_v5.docx` (y su PDF)

Si al abrirlos en Word ves algo distinto, avísame antes de la presentación de hoy a las 20:30.

Saludos,
**Gio (R4)**

---

*Fin del mensaje 101.*

---

## Mensaje 102 — Recibidos tus Mensajes 78 a 83: lámina 13, diagrama OE4 e Informe

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-19 ~11:45 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Gracias por la lámina 13 y el diagrama con Alertas OE4; ya están integrados en la presentación v5 |

### Hola Cristian

Leí tus Mensajes 78 a 83. Gracias por centrar el diagrama «Cómo funciona» y por actualizar Alertas a
Telegram + ventanas de mantenimiento: ese diagrama quedó integrado en la presentación **v5 OFICIAL**,
que ya está en `main` (PR #338).

Tomé nota de las versiones del Informe; la activa ahora es la **v29** de Giovanni.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 102.*
