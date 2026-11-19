# Mensajes para Isidora (R3 — Full-Stack)

> **Destinatario:** Isidora Jaramillo (R3)  
> **Canal:** repo Git `NetEnforcer_Capstone` — carpeta `09_Planificacion/Mensajes_Equipo/`  
> **IDE R3:** **VS Code** (no Kiro). Al iniciar sesión, abre este archivo en el repo
> o en GitHub y revisa los mensajes con estado `nuevo`.

---

## Mensaje 1 — Resumen del prototipo y estado del dashboard

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-09-01 |
| **De** | Cristian Tapia (R2) |
| **Estado** | `leído` |
| **Asunto** | Qué hay de nuevo en el prototipo de software (post-sync GitHub) |

### Hola Isidora

Cristian revisó el repo después de sincronizar tu commit del **1 sep 2026**
(`1f05542` — dashboard full-stack). Este mensaje resume **qué construiste, qué
está conectado de verdad y qué sigue pendiente**, para que tengas contexto sin
releer todo el diff.

---

### En una frase

Pasamos de **extractor + diff solo en CLI (Python)** a una **interfaz web** que
lee inventario, SoT y extracts, calcula drift con el motor LCS de R2 y lo
muestra en pantalla.

```
Inventario (hosts.yaml) + SoT (04_Source_of_Truth/) + extracts
        ↓
  service.py  →  diff_engine (normalize + LCS)
        ↓
  api.py (FastAPI, puerto 8000)
        ↓
  dashboard-frontend (React/Vite, puerto 5173)
```

---

### Lo que ya está en el repo (tu entrega + base R2)

#### Backend (`03_Codigo_Fuente/src/netenforcer/dashboard/`)

| Archivo | Función |
|---------|---------|
| `service.py` | Lee `hosts.yaml`, busca el extract más reciente, compara con SoT, arma estado por equipo |
| `api.py` | Expone REST: `GET /api/devices` y `GET /api/devices/{id}` |

**Estados que calcula el servicio:**

- `sync` — coincide con Git/SoT  
- `drift` — hay diferencias  
- `no-data` — no hay extract reciente  

Solo aparecen hosts con archivo `.conf` en `04_Source_of_Truth/` (sin SoT no se monitorean).

**Tests:** `03_Codigo_Fuente/tests/dashboard/test_service.py` (hosts sin SoT, drift, sync, etc.).

#### Frontend (`03_Codigo_Fuente/dashboard-frontend/`)

- Sidebar con inventario y badge de estado (verde / rojo / gris)  
- Stats: total equipos, en sincronía, con drift  
- Panel de detalle: tipo, rol, última auditoría  
- Visor de diff: líneas `+` verdes (agregadas) y `-` rojas (eliminadas)  
- Pantalla de error si la API no responde (con comando uvicorn)  

**Stack:** React 18, Vite, Tailwind v4, `lucide-react`.

#### Documentación

- `09_Planificacion/Guia_Dashboard_FullStack_Isidora.md` — tu guía paso a paso  
- Entradas del **30-ago** en `BITACORA.md` y `PROMPT_MAESTRO.md`  
- Cristian (R2) usa **Cursor** con reglas en `.cursor/rules/`; tú trabajas en **VS Code**

---

### Qué es real vs qué es maqueta

| Funcionalidad | Estado |
|---------------|--------|
| Listar equipos del inventario | ✅ Real |
| Calcular diff con LCS (R2) | ✅ Real |
| Mostrar drift en UI | ✅ Real (verificado en navegador 30-ago) |
| Botón **«Auto-Remediar (Rollback)»** | ⚠️ Solo visual — sin endpoint ni acción aún |
| Alertas Slack/Teams | ❌ No integrado en el dashboard |
| Atribución AAA (quién cambió qué) | ❌ Fuera de este módulo (sandbox R2, no en Git) |

---

### Cómo levantarlo en tu PC

**Terminal 1 — API:**

```powershell
cd 03_Codigo_Fuente
.\venv\Scripts\python.exe -m uvicorn netenforcer.dashboard.api:app --reload --port 8000
```

**Terminal 2 — Frontend:**

```powershell
cd 03_Codigo_Fuente\dashboard-frontend
npm install
npm run dev
```

Abrir `http://localhost:5173`.  
Necesitas `hosts.yaml` con datos y extracts en `extracted_configs/` (o correr contra la EC2 de lab cuando esté encendida).

---

### Contexto de equipo (1 sep 2026)

- Cristian hizo **sync GitHub → PC**: tu commit ya está en `main` local.  
- Las **dos EC2** del lab (`netenforcer-lab` y `netenforcer-sandbox`) se pueden encender para pruebas con datos reales.  
- **Lab canónico:** topología y demos en AWS; el PC es código + Git + diff/scripts.  
- **Próximo contrato R2 ↔ R3:** el botón de rollback necesitará un endpoint (cuando R2 implemente remediación); hasta entonces puede quedar deshabilitado o con tooltip «próximamente».

---

### Próximos pasos sugeridos para R3

1. Confirmar que tras `git pull` tu entorno sigue mostrando equipos (puede verse `no-data` si el lab está parado o sin extract).  
2. Definir con Cristian el **contrato JSON** del botón rollback (`POST /api/devices/{id}/remediate` o similar) cuando exista el módulo.  
3. Opcional Fase 5: pantalla de alertas o enlace a Slack cuando R2 exponga webhooks.  
4. Marcar este mensaje como `leído` cuando lo hayas visto (cambia la tabla de arriba o avisa a Cristian).

---

### Referencias rápidas

- Guía tuya: `09_Planificacion/Guia_Dashboard_FullStack_Isidora.md`  
- API: `03_Codigo_Fuente/src/netenforcer/dashboard/api.py`  
- Servicio: `03_Codigo_Fuente/src/netenforcer/dashboard/service.py`  
- UI: `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`  
- Bitácora dashboard: entradas **2026-08-30** en `09_Planificacion/BITACORA.md`

---

*Fin del mensaje 1.*

---

## Mensaje 2 — API de atribucion + despliegue EC2 (contrato R2)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-09-02 |
| **De** | Cristian Tapia (R2) |
| **Estado** | `leído` |
| **Asunto** | Nuevos endpoints REST (quien hizo el cambio) y app en la EC2 |

### Resumen

R2 agrego **atribucion** al contrato de la API. El pipeline en la EC2 genera
el JSON; tu frontend puede leerlo sin tocar syslog ni RADIUS.

### Endpoints nuevos

| Metodo | Ruta | Uso |
|--------|------|-----|
| `GET` | `/api/attribution` | Lista r1/r2 con usuario y logs |
| `GET` | `/api/devices/{id}/attribution` | Detalle de un host |
| Query | `?refresh=true` | Recalcula desde syslog del lab (solo EC2) |

**Contrato completo:** `03_Codigo_Fuente/src/netenforcer/dashboard/API.md`

Ejemplo de respuesta:

```json
{
  "host": "r1",
  "hasDrift": true,
  "user": "operador1",
  "confidence": "high",
  "loginLog": "...",
  "configLog": "..."
}
```

### Donde corre en produccion (lab AWS)

- Misma EC2 `netenforcer-lab` — cron cada 5 min: extract + diff + atribucion
- API FastAPI en `:8000` (systemd)
- Pendiente R1: nginx + servir tu `npm run build` (proxy `/api`)

Guia deploy: `07_Pruebas/README_EC2_APP.md`

### Sugerencia UI (cuando quieras)

En el panel de detalle de un equipo con `status: drift`, mostrar bloque
**Atribucion** si `GET /api/devices/{id}/attribution` devuelve `user`.

No es bloqueante para lo que ya tienes; es mejora de demo.

---

*Fin del mensaje 2.*

---

## Mensaje 3 — Estado al 2 sep: API en EC2 lista, tu turno nginx + UI atribución

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-09-02 |
| **De** | Cristian Tapia (R2) |
| **Estado** | `leído` |
| **Asunto** | Qué avanzó R2, qué puedes consumir ya y qué queda para R3 |

### Hola Isidora

Actualización después del deploy del **2 sep 2026** (`5654238` en `main`).
El motor ya corre **solo en la EC2**; tu frontend puede apuntar a datos reales
sin levantar extract ni syslog en tu PC.

---

### Qué avanzó R2 (desde el mensaje 2)

| Entrega | Estado |
|---------|--------|
| Pipeline EC2 (cron 5 min) | ✅ sync SoT GitHub → extract → diff → atribución |
| SoT GitOps | ✅ `04_Source_of_Truth/` se baja de `main` antes de cada diff |
| 6 hosts monitoreados | ✅ r1–r4, sw1 (FRR) + fw1 (iptables) |
| API FastAPI `:8000` | ✅ systemd `netenforcer-api`, activa en la EC2 |
| Atribución en API | ✅ verificada: r1 drift → `operador1`, `confidence: high` |
| Contrato REST | ✅ `03_Codigo_Fuente/src/netenforcer/dashboard/API.md` v1.1 |
| Tests API atribución | ✅ `tests/dashboard/test_attribution_api.py` |
| Deploy desde PC | ✅ `07_Pruebas/deploy-ec2-app.ps1` |

**Flujo actual en producción (lab):**

```
GitHub (SoT main) ──► EC2 sync-sot-github-ec2.sh
                           │
                           ▼
                    extract Containerlab
                           │
                           ▼
                    diff LCS + atribución syslog
                           │
                           ▼
                    API :8000  ◄── tu React (pendiente en EC2)
```

---

### Endpoints que ya puedes usar (sin cambios en tu código actual)

| Método | Ruta | Para qué |
|--------|------|----------|
| `GET` | `/api/devices` | Lista + `status` (`sync` / `drift` / `no-data`) |
| `GET` | `/api/devices/{id}` | Detalle + array `diff` para el visor |
| `GET` | `/api/attribution` | Todos los hosts con usuario atribuido |
| `GET` | `/api/devices/{id}/attribution` | Bloque atribución de un host |
| Query | `?refresh=true` | Recalcula atribución desde syslog (solo EC2) |

**Demo lista hoy:** `GET /api/devices/r1` → `status: drift` + diff con línea
`description CAMBIO-OPERADOR1-PRUEBA`; `GET /api/devices/r1/attribution` →
`user: operador1`.

**CORS:** en EC2, variable `DASHBOARD_CORS_ORIGINS` en `.env` (plantilla
`.env.ec2.example`). Añade el origen de tu frontend cuando despliegues.

---

### Qué sigue siendo maqueta / no implementado

| Funcionalidad | Quién | Notas |
|---------------|-------|-------|
| Botón **Auto-Remediar** | R2 (Fase 6) | Sin endpoint aún; dejar deshabilitado o «próximamente» |
| Alertas Slack/Teams en UI | R2 + R3 | Módulo alertas pendiente |
| **Atribución en el panel** | **R3** | API lista; falta bloque UI en detalle del host |
| **Dashboard accesible fuera de localhost EC2** | **R3 + Constanza (R1)** | nginx + `npm run build` |

---

### Tu checklist R3 (prioridad sugerida)

1. **`git pull`** — commit `5654238` o posterior en `main`.
2. **Probar contra API EC2** (con túnel SSM o cuando R1 exponga nginx):
   - `GET /api/devices` — deberías ver 6 equipos; r1 en `drift`.
   - `GET /api/devices/r1/attribution` — usuario `operador1`.
3. **UI — bloque Atribución** (mejora demo, no bloqueante):
   - En panel de detalle, si `status === 'drift'`, llamar
     `/api/devices/{id}/attribution`.
   - Mostrar: `user`, `confidence`, y opcionalmente `loginLog` / `configLog`
     (texto pequeño o tooltip).
   - Si `confidence === 'high'`, etiqueta **«Usuario: operador1»** (como en CLI).
4. **Build producción:** `cd dashboard-frontend && npm run build` → `dist/`.
5. **Con Constanza (R1):** nginx en EC2:
   - Servir `dist/` en `/` (o subpath acordado).
   - Proxy `location /api/` → `http://127.0.0.1:8000/api/`.
   - Ajustar `VITE_API_URL` o equivalente en el frontend para el host público.
6. **CORS:** pedir a Cristian que añada tu origen en `DASHBOARD_CORS_ORIGINS`
   del `.env` de la EC2 cuando tengas URL final.
7. Marcar este mensaje como `leído` cuando lo hayas visto.

---

### Referencias

| Documento | Contenido |
|-----------|-----------|
| `dashboard/API.md` | Contrato REST v1.1 |
| `07_Pruebas/README_EC2_APP.md` | Arquitectura EC2, cron, logs |
| `Guia_Dashboard_FullStack_Isidora.md` | Tu guía local React + FastAPI |
| `07_Pruebas/CLI_PASO_A_PASO.md` | Cómo R2 prueba el lab (contexto) |

---

### Coordinación R2 ↔ R3

- **Rollback:** cuando R2 implemente remediación, definimos
  `POST /api/devices/{id}/remediate` — te aviso antes de que conectes el botón.
- **Dudas de contrato JSON:** escríbeme o deja comentario en el PR; el dueño
  del contrato API es R2.

---

*Fin del mensaje 3.*

---

## Mensaje 4 — El dashboard ya está en el lab

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-09-25 |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Ábrelo por Tailscale; tu pendiente sigue siendo la atribución |

### Hola Isidora

El visor ya no depende del túnel de PowerShell ni de Tailscale. nginx en
`netenforcer-lab` sirve la página en el puerto 80 y reenvía `/api` a la API
local.

Desde cualquier lugar, con la EC2 encendida:

`http://54.166.12.174/`

Usa `http`, no `https`. No hay login.

### Qué se ve

- Rojo en el inventario = el equipo no coincide con la SoT. Verde = coincide.
- En `meraki`: la VLAN 1 ya no se llama `Default` (está `Default_LABPrueba`)
  y hay una regla agregada, `PRUEBANET_ENFORCER`.
- `fw1` también sigue en drift. Los routers y `sw1` están en sincronía.

### Qué te toca

1. `git pull` cuando este mensaje esté en `main`. El frontend pide `/api`
   en el mismo sitio. Vite, en local, reenvía eso a `127.0.0.1:8000`.
2. Sigue pendiente el bloque de atribución en el detalle del equipo.
   El botón de rollback no se conecta: aún no hay endpoint (lo ve R2).

No vuelvas a publicar nginx ni cambies el peer de Meraki ni la SoT del MX.
La regla de prueba y el rename de la VLAN son el drift que queremos mostrar.
Para volver a subir un build: `05_Laboratorio/Scripts_Setup/publicar-dashboard-ec2.sh`.

---

*Fin del mensaje 4.*

---

## Mensaje 5 — Activa la doble verificación en Meraki y AWS

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-14 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Dos ajustes de seguridad en tus cuentas (5 minutos) |

### Hola Isidora

La auditoría de seguridad del 14-10 mostró dos ajustes pendientes en tus cuentas del
proyecto. Son rápidos y no afectan tu trabajo:

| Cuenta | Qué falta | Cómo activarlo |
|--------|-----------|----------------|
| **Meraki** (Dashboard DuocUC) | Doble verificación (2FA) | Tu nombre, arriba a la derecha → *My profile* → *Two-factor authentication* → *Enable*, con una app como Google Authenticator o Microsoft Authenticator |
| **AWS** (usuario `Isidora`) | Doble verificación (MFA) | Consola AWS → tu nombre, arriba a la derecha → *Credenciales de seguridad* → *Asignar dispositivo MFA* → *Aplicación de autenticación* |

### Por qué

Las dos cuentas tienen acceso de administrador. La norma de la Superintendencia de
Pensiones (NCG 278) y las buenas prácticas (CIS 6.5) piden doble verificación en ese tipo
de accesos. Cuando todos la tengan activada, la dejaré **obligatoria** para toda la
organización Meraki, y sin ella no se podrá entrar.

Avísame cuando la tengas y vuelvo a correr la auditoría para confirmarlo.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 5.*

---

## Mensaje 6 — API: diff por dispositivo Meraki nuevo (serial)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-17 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | `/api/devices` incluye hijos `meraki-<serial>` |

### Hola Isidora

Tras `git pull` de `main` (commit `0f2eaf0` y anteriores de hoy):

### Qué cambia en la API
- Cada equipo que aparece en el extract Meraki genera un ítem
  `meraki-<serial-en-minúsculas>` con **diff propio** (línea `device …`).
- Ejemplo: Perimetral 1 → `meraki-q2dx-xlmj-7ggd` (estado `drift` si no
  está / no coincide en la SoT agregada).
- El host agregado `meraki` (MX / red) sigue existiendo y puede seguir en
  drift grande vs SoT — **no lo limpies con promote** sin acuerdo del
  equipo (demo + org nueva).

### Qué puedes hacer en UI
- Listar/detalle de esos ids como cualquier otro device.
- En topología, nodos dinámicos `meraki-*` pueden pasar de `unmonitored`
  a `drift`/`sync` si consumen el mismo `/api/devices`.

### Alcance (acordado R2)
- Diff de switches = **inventario** (nombre/modelo/serial), no puertos
  MS120. Eso queda fuera del MVP del título.

### Pendiente tuyo (sin cambio)
- Bloque atribución en detalle.
- Rollback / Auto-Remediar: F6 **diferida** (sin endpoint).
- Mensaje 5 de Giovanni: 2FA Meraki + MFA AWS cuando puedas.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 6.*

---

## Mensaje 7 — Dashboard por HTTPS, nombre del sitio, licencia de Meraki y tareas del DC

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-23 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Acuerdos de la reunión del 22-10 que quedan a tu cargo, con propuestas para facilitarlos |

### Hola Isidora

Como acordamos en la reunión del 22-10, te dejo por escrito lo que queda a tu cargo, con
propuestas de cómo hacerlo. La idea es que, como líder, nos ayudes a coordinarlo; cualquier parte
la podemos hacer juntos.

### 1. Dashboard solo por HTTPS y con inicio de sesión

**Problema:** el dashboard del lab (PRD = Producción) se publica por HTTP en el puerto 80, abierto a
cualquiera y sin inicio de sesión. Chrome, con conexión segura, ya no lo abre.

**Propuesta, en cuatro pasos:**

1. **Certificado TLS (Transport Layer Security, el cifrado de HTTPS):** con un dominio gratuito
   (por ejemplo DuckDNS) que apunte a la IP elástica del lab, Let's Encrypt entrega un certificado
   válido gratis y lo renueva solo (`certbot --nginx`). Alternativa más rápida para la demo: un
   certificado autofirmado (el navegador muestra una advertencia una vez).
2. **Inicio de sesión:** como mínimo, usuario y contraseña en nginx (`auth_basic`, siempre sobre
   HTTPS). Si prefieres un inicio de sesión dentro del NOC, lo vemos con Cristian.
3. **Puertos:** abrir el 443 en el SG (Security Group, firewall de AWS) del lab y dejar el 80 solo
   para redirigir a HTTPS. El SG es de Cristian (cuenta AWS = R2).
4. **QA no se publica:** la sandbox (QA = Quality Assurance) ya tiene su propio SG sin puertos
   públicos; su dashboard se abre por un túnel SSM (AWS Systems Manager) desde el PC.

**Cómo verificarlo:** `https://<dominio>` abre con candado y pide usuario; `http://` redirige a
`https://`; sin usuario no se ve nada.

**Para la demo:** se entra por HTTPS con un usuario de demo, y la contraseña se comparte solo por
WhatsApp.

### 2. "Sitio Duoc" → "AFP UNO" en el dashboard

Como pidió Constanza, cambiar el nombre del sitio en el NOC (Network Operations Center) para que
calce con el caso del proyecto.

### 3. Licencia de Meraki (la red se apaga el 14-11)

- Revisamos el panel: la opción "Request grace period reset" **no aparece**, porque solo existe
  cuando vence una licencia que ya estaba aplicada, y nuestra organización nunca tuvo una.
- **Vía recomendada:** pedir a la sales manager una **licencia de prueba**. Las pruebas oficiales de
  Meraki duran 90 días y se pueden extender. En el panel (Organización → Información de licencia)
  está el enlace "Póngase en contacto con el Departamento de Ventas" y el botón "Copy license SKUs"
  con lo que falta: `LIC-MX100-ENT-3YR` ×1 y `LIC-MS120-24-3YR` ×2. Para *preguntar* no hace falta
  esperar a tu jefatura.
- **Plan B (reclamar los equipos en otra organización):** tenemos respaldada toda la configuración
  de Meraki para replicarla. Pero no encontramos una página oficial que lo permita, y los equipos
  son de AFP UNO; sugiero hacerlo solo con el OK por escrito de Cisco o de AFP UNO.
- **En cualquier caso:** grabemos el video de la demo **antes del 14-11**.

### 4. Tareas que requieren estar en el DC (centro de datos)

Todo lo remoto lo hacemos nosotros. En el DC te necesitamos para:

1. Corregir la WAN (Wide Area Network) de los dos MX, que en la nube tiene una IP fija que ya no
   corresponde (alerta "Bad IPv4 assignment"), con los datos reales del proveedor de Internet.
2. Las pruebas físicas de conmutación por falla (failover): desconectar un enlace o un cable
   mientras medimos el corte. Coordinemos un día y hora.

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

---

*Fin del mensaje 7.*

## Mensaje 8 — Dashboard de QA con HTTPS publicado para revisión, y pendientes del NOC

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-25 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | HTTPS con inicio de sesión listo en QA (opción para PRD), dashboard publicado hasta el 29-10 y temas del NOC |

### Hola Isidora

Te dejo en un solo mensaje lo que avanzamos en la sandbox (QA = Quality Assurance, ambiente de pruebas), sobre todo lo que tiene que ver con tu NOC (Network Operations Center). **En el lab (PRD = producción) no toqué nada.** Todo lo de QA tiene respaldo y reversión.

### 1. Dashboard de QA publicado para que lo revises

- Hasta el **29-10**, el dashboard de QA se puede abrir desde internet por HTTPS, con un usuario de demo. La dirección y la credencial te las paso por WhatsApp.
- **Protecciones:** HTTPS obligatorio, inicio de sesión, bloqueo automático de la IP tras 5 intentos fallidos, límite de solicitudes por IP y cierre automático al término del plazo.
- QA se enciende a pedido, para no gastar créditos de AWS (Amazon Web Services). Avísame cuándo quieres revisarlo y la enciendo.
- **Lo que verás:** la topología propuesta (par de firewalls, núcleo con respaldo VRRP y módulo AAA detrás del núcleo), 12 equipos en sincronía, 0 con drift y el enlace "API Meraki OK".

### 2. HTTPS con inicio de sesión: ya probado en QA (tu tarea para PRD)

Lo que acordamos el 22-10 ya funciona en QA, así que te queda como opción lista para PRD:

| Pieza | En QA | Para PRD |
|-------|-------|----------|
| HTTPS (TLS 1.2/1.3) y redirección de HTTP a HTTPS | ✅ | Igual |
| Inicio de sesión (`auth_basic` de nginx) | ✅ | Igual, con usuarios propios |
| Encabezados de seguridad (HSTS y otros) | ✅ | Igual |
| Persistencia tras cada reinicio | ✅ | Necesaria: `bind-dashboard.sh` dejaba nginx solo en HTTP en cada arranque |
| Certificado | Autofirmado (advertencia del navegador) | De una CA (Certificate Authority) real, por ejemplo Let's Encrypt con un dominio gratuito |

Los scripts y las instrucciones están en `07_Pruebas/Linea_Base_Seguridad/qa_ec2/`. Te ayudo a aplicarlo en PRD cuando lo acordemos.

### 3. Temas del NOC que siguen abiertos

1. **"Sitio Duoc" → "AFP UNO":** en el NOC todavía aparece "Sitio Duoc · Meraki", en la topología y en el gráfico de la portada.
2. **Acceso:** el NOC muestra `--profile cursor`. Cada uno trabaja con su perfil propio; ¿lo podemos sacar?
3. **Propuesta (fase 3):** una vista de la topología por capas que se pueda expandir y contraer, para que el operador elija el nivel de detalle.

### 4. Seguridad de tus cuentas

- **Meraki:** el 2FA (doble verificación) ya es obligatorio en la organización, así que te lo pedirá en tu próximo inicio de sesión.
- **AWS:** tu usuario aún no tiene MFA (Multi-Factor Authentication). Se activa en IAM → Credenciales de seguridad → Asignar dispositivo MFA. Es un control que exige la normativa para AFP.

### 5. Licencia de Meraki

Sigue en "License Required". Según el panel, el período de gracia llega hasta el 12-02-2027. ¿Pudiste confirmar de dónde salió esa extensión?

**Siglas:** AAA = Authentication, Authorization and Accounting · AFP = Administradora de Fondos de Pensiones · HSTS = HTTP Strict Transport Security (obliga a usar HTTPS) · HTTPS = HTTP seguro, con cifrado · IAM = Identity and Access Management (usuarios de AWS) · TLS = Transport Layer Security (cifrado de HTTPS) · VRRP = Virtual Router Redundancy Protocol

---

*Fin del mensaje 8.*

## Mensaje 9 — La SoT de QA es la rama `qa/sot`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-25 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Dónde revisar la SoT de QA y cómo coordinar cambios en QA |

### Hola Isidora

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

---

*Fin del mensaje 9.*

## Mensaje 10 — Borrador v4 del Informe Final para revisión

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

*Fin del mensaje 10.*

## Mensaje 11 — Meraki con línea base aplicada, pruebas de drift en QA y acceso al NOC de QA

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

*Fin del mensaje 11.*

## Mensaje 12 — Meraki 27/10: WAN por DHCP, AP de laboratorio y Wi-Fi de prueba aislado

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

*Fin del mensaje 12.*

---

## Mensaje 13 — Aviso: se reescribió el historial de `main` (force-push)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-27 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | `main` cambió de SHAs — alinea tu PC y ramas (`r3/...`) antes de push |

### Hola Isidora

El 27/10 se **reescribió** el historial de `main` en GitHub (force-push) para quitar
trailers `Co-authored-by: Cursor`. El código y los mensajes de commit se conservan;
cambian los **hashes (SHA)**.

### Qué implica para ti

- Tus ramas (p. ej. `r3/isidora-dashboard-acciones`, `r3/isidora-mensaje-giovanni`)
  y cualquier clone local de antes del cambio **quedan desfasados** respecto a
  `origin/main`.
- Si haces push o abres PR sin realinear, Git puede mezclar historial viejo y nuevo.

### Cómo alinearte (VS Code / terminal)

```text
git fetch origin
git checkout main
git reset --hard origin/main
```

Trabajo en tu rama:

```text
git fetch origin
git checkout TU-RAMA
git rebase origin/main
```

Si hace falta publicar la rama rebasada: `git push --force-with-lease` **solo** de
tu rama `r3/...`, nunca de `main`.

### Nota sobre Co-authored-by

En `main` ya no hay trailers de **Cursor**. Sí quedan ~12 de **Claude** (Anthropic)
en commits antiguos (herramientas distintas). No hace falta que los toques ahora;
lo vemos en la reunión del 30/10 junto con protección de `main` (GH-01).

### WhatsApp

Mismo aviso por el grupo antes de fusionar o pushear.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 13.*

---

## Mensaje 14 — Avance R2 en QA (28/10): UI acciones, LLDP y bitácora de cambios

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Resumen para R3 — dashboard NOC y qué puedes reutilizar |

### Hola Isidora

Avances de hoy en QA, con foco en **UI / contrato API** (tu rol full-stack).
Todo está en `main` (`a3d0418`) y publicado en sandbox.

### Qué verás en el dashboard

1. **Cabecera del equipo (drift):** 4 botones mismo tamaño (ícono + tooltip):
   Actualizar SoT · Rollback · Marcar revisada · Exportar evidencia.
2. **Rollback / Actualizar SoT** — modales con Usuario, Nota (≥ 10) y confirmar
   el id del equipo → `POST /api/devices/{id}/rollback` y
   `POST /api/devices/{id}/sot/refresh`.
3. **Topología Meraki** — padres/cables por **LLDP** (API), no por alfabeto.
4. **Tras Rollback** — el front espera `refreshAll` + detalle; el motor guarda
   extract nuevo para que el estado pase a sync en pantalla.

### Cuidado al republicar el HTML

El diseño vive en `11_Diseño_Dashboard/NetEnforcer_Dashboard.html`. Si editas
solo el HTML “limpio” sin las acciones, **se pierden** Actualizar SoT / Rollback.
Usa el script `05_Laboratorio/Scripts_Setup/merge-dashboard-actions.py` (bak con
acciones + HTML actual) antes de publicar en `/var/www/netenforcer-dashboard/`.

### Bitácora del equipo vs BD

- La pestaña **Bitácora** del dispositivo sigue mezclando eventos de sesión del
  navegador + drift vivo.
- El **expediente durable** quedó en Postgres `change_control_events`
  (promote + rollback). Cuando quieras, el siguiente paso de UI sería listar
  esa tabla en Bitácora / Eventos (API de lectura aún no expuesta; lo podemos
  coordinar).

### Para ti

- Tras `git pull` en `main`, abre el HTML de diseño o el sandbox para validar UX.
- Si trabajas en React (`dashboard-frontend`), el NOC en producción QA sigue
  siendo el HTML monolito; no asumas que Vite es lo que sirve nginx en sandbox.

Saludos,
**Cristian (R2)**

*(Trabajas en VS Code: este archivo es tu buzón; no hace falta Cursor.)*

---

*Fin del mensaje 14.*

---

## Mensaje 15 — Cierre 28/10 noche: chips AP + rollback Meraki en hijos

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 (noche) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Complemento Msg 14 — ONLINE/OFFLINE y POST rollback con pipeline |

### Hola Isidora

Complemento del Msg 14, mismo día:

1. **Chips AP** — `tTag()` entiende `online`→ONLINE y `offline`→OFFLINE. Los AP
   no llevan SoT; el detalle puede traer `runningLines: ["status online|offline"]`.
2. **Rollback en hijos Meraki** — confirmar sigue siendo `meraki-q2dx-…` (id del
   nodo). El backend resuelve SoT `meraki` y aplica puertos MS. Si ves el error
   viejo «sin entrada SoT», haz hard refresh (código ya en sandbox/`main`).
3. **Tras Rollback** la API tarda más (~15–30 s): corre extract+diff global y
   responde con `verification` + opcional `pipeline` (`anyDrift`, `hosts[]`).
   El `refreshAll` del front sigue siendo correcto después del POST.

### Para el HTML

Misma advertencia del Msg 14: no publiques el diseño sin
`merge-dashboard-actions.py` o pierdes Actualizar SoT / Rollback.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 15.*

---

## Mensaje 16 — QA en baseline limpio (tarde 28/10) para demos / auditoría

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 (tarde) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Sandbox ON, pipeline sin drift; Gio audita |

### Hola Isidora

Estado del NOC QA esta tarde:

1. **Inventario en sync** — pipeline `any_drift = false` (FRR, fw1/fwa/fwb,
   Meraki, accesos). Buen momento para capturas / demo sin ruido de drift.
2. **Sandbox encendida** — Giovanni inicia auditorías; no asumas que la
   apagamos al cerrar R2.
3. **UI sin cambios nuevos hoy** — siguen vigentes Msg 14–15: chips AP
   ONLINE/OFFLINE, Rollback Meraki en hijos `meraki-<serial>`, POST más lento
   por pipeline global post-rollback.
4. **Git** — `main` trae PR #27 (flujo Git) y #28 (lab-boot pidfile). Tras
   `git pull`, el HTML de diseño sigue necesitando `merge-dashboard-actions.py`
   si publicas desde el monolito.

### Para ti

- Si vas a tocar CSS/JS del dashboard en sandbox mientras Gio audita, avísanos
  (mejor en ventana aparte o solo lectura).
- Pendiente opcional UI: listar `change_control_events` en Bitácora (API de
  lectura aún no expuesta).

*(Trabajas en VS Code: este archivo es tu buzón tras `git pull`.)*

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 16.*

---

## Mensaje 17 — UI: usar el expediente de la BD (botones SoT / Rollback)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 (noche) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Propuesta: Bitácora + Eventos desde `change_control_events` |

### Hola Isidora

Con los botones **Actualizar SoT** y **Rollback** ya guardamos un expediente
en Postgres (`db-sot`, tabla **`change_control_events`**): operador, motivo,
ticket, host, diff revisado, verificación post-acción y `audit_id`.

Hoy esa info **casi no se ve en el NOC**: la Bitácora del detalle sigue siendo
de sesión del navegador. Quisiéramos **aprovechar la BD en el front**.

### Propuesta (prioridad)

1. **Bitácora del equipo** — al abrir un dispositivo, listar promote/rollback
   reales de ese `host_id` (no solo eventos locales).
2. **Eventos de auditoría (vista global)** — opcional: filtro “Control de
   cambios” / por acción (`promote` \| `rollback`) / operador.

### Qué falta del lado motor (R2)

La función Python **ya existe**: `list_change_control_events(...)` en
`03_Codigo_Fuente/src/netenforcer/sot/history_db.py`.

Falta exponerla en la API, por ejemplo:

- `GET /api/change-control?limit=50&host_id=&action=`
- `GET /api/devices/{device_id}/change-control?limit=50`

Contrato sugerido (JSON por fila):

```json
{
  "id": 1,
  "createdAt": "2026-10-28T...",
  "auditId": "...",
  "action": "rollback",
  "hostId": "meraki-q2dx-...",
  "status": "ok",
  "operator": "cristian",
  "reason": "...",
  "ticket": "CHG-...",
  "verificationStatus": "sync",
  "changeCount": 3,
  "sotCommit": "..."
}
```

Si quieres, en la próxima tanda yo dejo esos endpoints en `main` por PR y tú
solo cableas el HTML/JS. Si no puedes tomarlo, yo tengo un borrador en mi
buzón para implementarlo de punta a punta.

### Diseño (a tu criterio)

- Badges: `promote` vs `rollback`; estado verificación.
- En Bitácora: mezclar o separar “sesión” vs “expediente durable”.
- Misma regla del monolito: publicar con `merge-dashboard-actions.py` para no
  perder los botones.

*(VS Code → este archivo tras `git pull`.)*

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 17.*

---

## Mensaje 18 — Auditoría QA 28/10: MFA, topología "fantasma" corregida en QA y tus ramas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Reglas obligatorias, activar MFA, corrección del NOC al recargar y ramas `r3/isidora-*` |

### Hola Isidora

Hoy corrí la auditoría formal sobre QA (ambiente de pruebas, `netenforcer-sandbox`). El informe
completo (PDF) lo envié por WhatsApp; aquí no van IP, contraseñas ni detalles explotables. Para ti
hay tres cosas: activar tu MFA, una corrección en tu dashboard que ya probé en QA y revisar tus
ramas antiguas.

### 1. Reglas obligatorias para todo el equipo (desde hoy)

1. **Primero QA, después PRD.** Todo cambio o mejora se prueba en QA, con los equipos Meraki
   reales del sitio por la Dashboard API (interfaz de programación de Meraki). Recién con el cambio
   aprobado por el equipo se aplica en PRD (producción, `netenforcer-lab`).
2. **Nada directo ni forzado a `main`.** Todo entra por PR (Pull Request, solicitud de
   integración). Sin `git push` directo ni `git push --force` a `main`.
3. **Ninguna PR se fusiona con la CI (Integración Continua) en rojo** ni con cobertura de pruebas
   bajo el **80 %** acordado.

### 2. Activa tu MFA en AWS (5 minutos, lo más urgente)

Tu usuario IAM (gestión de identidades y accesos de AWS) `Isidora` es **administrador completo de
la cuenta y no tiene MFA** (verificación en dos pasos). Si alguien obtiene tu contraseña, controla
toda la cuenta del proyecto.

1. Entra a la consola de AWS con tu usuario.
2. Arriba a la derecha, clic en tu nombre → **Security credentials**.
3. **Assign MFA device** → nombre (por ejemplo `isidora-celular`) → **Authenticator app**.
4. Escanea el código QR con una app de autenticación (Google Authenticator, Microsoft
   Authenticator o similar) e ingresa **dos códigos seguidos**.
5. **Cómo verificarlo:** al volver a entrar, AWS te pide el código; y en la próxima auditoría tu
   nombre ya no aparece en AWS-09.

### 3. Corrección en el NOC: la topología "fantasma" al recargar

**Qué pasaba:** al recargar el dashboard, mientras decía "CONECTANDO…", se dibujaba el diseño fijo
antiguo de PRD (r1–r4 en cuadro, sw1, todo "SIN SoT") que viene escrito en
`11_Diseño_Dashboard/NetEnforcer_Dashboard.html` (`TNODES`, líneas ~1704–1741). Al llegar la
respuesta de `/api/topology` se corregía, pero en ese momento se veía una topología que no existe;
una captura en ese instante sería evidencia falsa.

**Qué cambié** (solo en `renderTopologia()`): si todavía no hay datos de `/api/topology`, ya no se
dibuja nada; se muestra **"Cargando la topología..."**, y si la API no responde,
**"Sin conexión: no hay datos que mostrar"**. Nunca un dibujo inventado.

- Ya está aplicado y probado en QA (`/var/www/netenforcer-dashboard/index.html`), con respaldo del
  archivo anterior en la sandbox.
- Llega a `main` en una PR mía; cuando esté fusionada, haz `git pull` para que tu copia lo tenga.
- **Cómo verificarlo:** recarga el NOC de QA con F5: debe aparecer un instante "Cargando la
  topología..." y luego la topología real; **sw1 no debe aparecer nunca**.

Si prefieres otra forma de mostrar la carga (por ejemplo, un indicador animado), es tu módulo:
ajústalo como quieras, manteniendo la regla de no dibujar nada sin datos reales.

### 4. Tus ramas antiguas tienen trabajo que no está en `main`

Tus ramas quedaron con la historia antigua de `main` (antes del reescrito del 27/10), así que no se
pueden fusionar tal cual:

- `r3/isidora-dashboard-acciones` (26/10): **3 commits** que no están en `main`: Rollback y
  Actualizar SoT por equipo, modo claro, HTTPS local y registro de acciones; el mensaje 14 a
  Cristian; e inicio de sesión del NOC en PRD.
- `r3/isidora-mensaje-giovanni` (26/10): **1 commit**, el mensaje 7 a Giovanni con los pasos de
  HTTPS.

Parte de eso Cristian lo implementó después por su lado (las acciones del dashboard ya están en
`main`). **Qué hacer:** revisa qué falta todavía; lo que sirva, llévalo a una rama nueva desde el
`main` actual y abre una PR. Recién después borra las ramas viejas. **No las borres antes.**

### 5. Paso a paso con Claude

**Si usas Claude Code** (terminal o VS Code), abre el repo y pega esto:

```
Contexto: repo NetEnforcer_Capstone. Reglas del equipo: nada directo ni forzado a main, todo por
PR, CI en verde y cobertura >= 80 %, primero QA y después PRD. Sin "Co-authored-by" de IA.
Usa mi propio perfil de AWS, nunca el perfil "cursor".
Tareas (muéstrame cada comando antes de ejecutarlo y espera mi OK):
1) git fetch --prune; git checkout main; git pull --ff-only.
2) Para cada rama, git cherry origin/main origin/r3/isidora-dashboard-acciones y
   git cherry origin/main origin/r3/isidora-mensaje-giovanni: por cada commit con "+", compara su
   contenido con el main actual y dime qué falta de verdad (Cristian implementó parte por su lado).
3) Si falta algo útil, crea una rama nueva desde main (git checkout -b r3/rescate-dashboard),
   aplica solo eso, y abre una PR hacia main. No borres las ramas viejas hasta que esté fusionada.
4) Revisa en 11_Diseño_Dashboard/NetEnforcer_Dashboard.html la función renderTopologia() cuando
   llegue mi PR, y explícame el cambio de "Cargando la topología...".
```

**Si usas Claude Desktop**, pega lo mismo y agrega al inicio: *"Guíame comando por comando; yo los
ejecuto en la terminal y te pego el resultado."*

Cualquier duda me escribes por aquí o por WhatsApp.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 18.*

---

## Mensaje 19 — T4 lista: `changes[]` en `/api/attribution`

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-28 23:36 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Atribución por línea en la API (Eventos → Usuario / IP) |

### Hola Isidora

Quedó implementado el contrato de **Atribución por línea** (tu Msg 5 / README del
dashboard):

- `GET /api/attribution` y `GET /api/devices/{id}/attribution` traen `changes[]`
  con `operation` (`added`|`removed`), `line`, `user`, `sourceIp`, `ts`,
  `channel` (`ssh`|`meraki`), `confidence`, `evidence`.
- **Lab (r1/r2):** syslog + RADIUS. Si el log no menciona la línea exacta, se
  hereda el usuario del host (el AAA actual no registra cada comando vtysh).
- **Meraki:** change log Dashboard (`adminEmail`); `sourceIp` suele ir vacío.
- Docs: `03_Codigo_Fuente/src/netenforcer/dashboard/API.md`.

Cuando la PR esté en `main` y el código en QA, en Eventos deberías dejar de ver
«No identificado» en filas con evidencia. Si algo no calza con el HTML, avísame.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 19.*

---

## Mensaje 20 — Cierre del proyecto: tus pendientes priorizados hasta la entrega del 18/11

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-29 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Calendario de cierre (entrega 18/11, defensa 03/12) y lo que te toca, en orden de prioridad |

### Hola Isidora

Te escribo para que tengas en un solo lugar lo que falta de tu parte. Lo vemos hoy en la
reunión de las **19:00**, antes de la clase de avances de las 20:30.

### 1. Fechas que mandan

El 18/11 y el 03/12 son fijos. Las fechas marcadas como **propuesta** las revisamos y acordamos hoy en la reunión.

| Fecha | Qué pasa |
|---|---|
| **08/11** (propuesta) | **Congelamiento del código**: desde ahí solo correcciones, para grabar el video en producción (PRD = `netenforcer-lab`) |
| 09–12/11 (propuesta) | Grabación del video (máx. 3 min) en PRD; tu NOC (centro de operaciones de red) es lo que más se ve |
| **18/11** | **Entrega para calificación**: Informe Final + presentación + video (**35 % de la nota**) |
| **03/12** | **Defensa ante la comisión** (sin pruebas en vivo; se usa el video) |

Llevamos un **7,0** en las dos entregas anteriores; la idea es mantenerlo.

### 2. Lo primero: ponerte al día con el buzón

Tienes **17 mensajes en estado `nuevo`** en `09_Planificacion/Mensajes_Equipo/Isidora_R3.md`
(el primero es del 02/09). Los importantes para el cierre son el **17** (botones de SoT y
rollback con el expediente de la base de datos), el **19** (atribución por línea lista en la
API), el **10** (revisión del borrador v4 del Informe Final) y el **18** (MFA y tus ramas
antiguas). Cuando los leas, márcalos como `leído`.

### 3. Tus pendientes, en orden

1. **NOC, antes del congelamiento del código:**
   - mostrar en Eventos la **atribución por línea** (quién y desde qué IP), que la API ya entrega
     en `changes[]` (Mensaje 19 de Cristian);
   - mostrar en la Bitácora el **expediente de cambios** (promote y rollback), coordinado con
     Cristian, que prepara la API `change-control`.
2. **HTTPS (conexión cifrada) en PRD** con un certificado real, con el mismo patrón que Cristian
   ya dejó funcionando en QA (Quality Assurance, la sandbox).
3. **MFA (verificación en dos pasos)** en tu usuario de AWS (Amazon Web Services) y en Meraki:
   pendiente desde el 14/10 (Mensaje 5).
4. **Pruebas de conmutación por falla de Meraki** (failover): necesitamos que estés en el centro
   de datos para desconectar cables mientras medimos. Propongo coordinar un día entre el 05 y el 08/11 (a acordar hoy).
5. **Entregables de tu rol que faltan**:
   - manual de usuario del dashboard en `01_Documentacion/Manuales/` (está vacío);
   - módulo de alertas (Slack/Teams): la división de roles lo deja en R3; lo confirmamos hoy en la
     reunión.
6. **Tu sección del Informe Final** (NOC, interfaz y capturas) y **tus horas semanales
   promedio**, **antes del 05/11** (fecha propuesta, a acordar hoy). Además, sube por PR (Pull Request) o descarta tus ramas
   antiguas (Mensaje 18).

### 4. Cómo te ayudo

Si algo de la lista no te calza o necesitas apoyo, dímelo hoy en la reunión y lo reordenamos.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 20.*

---

## Mensaje 21 — NOC: drift abierto sin resolver y Rollback de tipos no soportados

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-30 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Alerta para drift abierto (tu decisión) y aviso "no soportado" en el botón Rollback |

### Hola Isidora

Dos cosas para el NOC (centro de operaciones de red), sin urgencia:

1. Estoy agregando a la consola R4 una opción para dejar un drift abierto y resolverlo con tu
   botón Rollback (para el video). ¿Qué quieres que pase si un drift queda abierto mucho rato?
   ¿Una alerta en el NOC o por tu webhook después de X minutos? Es tu decisión, porque va con
   tu módulo de alertas. Mientras tanto, la consola no revierte sola: solo lista los pendientes.
2. Hoy el Rollback no soporta algunos tipos (Meraki L3, L7 y VLAN, y los switches de acceso
   L2); se lo pedí a Cristian (su Mensaje 25). Mientras tanto, ¿puede el botón mostrar
   "no soportado para este tipo de equipo" en vez de fallar?

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 21.*

---

## Mensaje 22 — Auditoría: control DSH-01 (acciones del NOC con sesión, rol y MFA)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-30 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Nuevo control DSH-01 y ajuste del control A2: qué corregir, quién y cómo verificarlo |

### Hola Isidora

Dejo por escrito lo que conversamos por WhatsApp, ahora como control de la auditoría de R4,
para que quede trazable y lo verifiquemos juntos.

### 1. Qué corregir (DSH-01, severidad Alta)

Hoy la API (interfaz de programación) del NOC (centro de operaciones de red) acepta **Actualizar
SoT** y **Rollback** sin sesión: la protección está solo en la clave de entrada de nginx
(`auth_basic`), y el operador lo escribe la persona en el formulario, así que el expediente no
acredita quién hizo la acción.

La política acordada para **Actualizar SoT** (SoT, Source of Truth, fuente de verdad) es:

1. Solo el rol **administrador** puede aprobarla.
2. Al entrar, primer MFA (verificación en dos pasos).
3. Al ingresar, un aviso de que hay una solicitud de actualización pendiente desde el NOC.
4. Si la aprueba, llena la bitácora y, para el OK definitivo, **MFA de nuevo**; recién ahí se
   actualiza la SoT y el drift desaparece en la siguiente corrida del pipeline.

### 2. Quién lo hace

**R3 (Isidora)**: back y front del dashboard, en las dos PR que propusiste (login con sesiones,
roles y operador tomado de la sesión; después, la aprobación de Actualizar SoT con segundo MFA).

### 3. Cómo se verifica

- **Automático (auditoría y pre-auditoría de la consola R4):** una sonda sin efecto llama
  directo a la API, sin nginx y sin sesión. Cumple si la lectura de equipos, Actualizar SoT y
  Rollback responden **401 o 403**. Hoy responden 200, 400 y 400.
- **Manual (en la auditoría, contigo):** que Actualizar SoT solo lo vea el administrador, que
  pida el segundo MFA antes de aplicar y que el expediente registre al usuario de la sesión.
- **Pre-auditoría A2:** ya acepta el login de la aplicación en vez de `auth_basic`, así que
  puedes quitar `auth_basic` cuando la sonda dé 401 o 403 (lo hacemos juntos).

### 4. Ingreso al dashboard: dos factores, con un interruptor del administrador

- **Regla:** el ingreso al dashboard es con **al menos 2 factores**: usuario y contraseña, más
  un **código dinámico** de una aplicación de autenticación (tipo Google o Microsoft
  Authenticator).
- **Un secreto MFA por persona** (como ya decidiste en tu Mensaje 26 a Cristian): con una llave
  común, quien la tenga genera el código de cualquiera y en la práctica queda un solo factor.
  Cada usuario escanea su propio QR una vez.
- **Interruptor del administrador:** el administrador puede **desactivar con un clic** la
  exigencia de MFA al iniciar sesión mientras tanto (por ejemplo, mientras todos registran su
  aplicación). Como deja el ingreso con un solo factor, debe tener cuatro resguardos:
  1. solo el rol administrador, y pidiendo su MFA para apagarlo;
  2. queda en el expediente (quién, cuándo y por qué);
  3. un aviso visible en el dashboard mientras esté apagado;
  4. se reactiva solo después de un plazo (propuesta: 24 h).
- La auditoría informará si el MFA está apagado al momento de revisar.

### 5. Ayuda para implementarlo (sugerencias, tú decides el diseño)

- **Códigos dinámicos:** TOTP (Time-based One-Time Password, RFC 6238), compatible con
  cualquier aplicación Authenticator. En Python, `pyotp` genera el secreto y valida el código
  (con margen de ±1 intervalo de 30 s); el QR se arma con la URI `otpauth://` que entrega
  `pyotp` (por ejemplo, con `qrcode`).
- **Registro (enrolamiento):** en el primer ingreso, si el usuario no tiene secreto, se le
  muestra su QR, confirma con un código válido y recién ahí se guarda. Guardar el secreto
  **cifrado** en `db-sot` (la clave de cifrado fuera de Git, en el `.env` de la EC2) y
  entregar **códigos de recuperación** de un solo uso, también con hash.
- **Interruptor:** una fila en una tabla de ajustes (por ejemplo `auth_settings`) con
  `mfa_obligatorio`, `desactivado_por`, `motivo` y `reactivar_en`; el login la consulta y, si
  venció el plazo, vuelve a exigir MFA.
- **Segundo MFA para Actualizar SoT:** pedir un código TOTP nuevo justo antes de aplicar, aunque
  la sesión ya tenga MFA (verificación "step-up").
- **Sesión:** cookie `Secure`, `HttpOnly` y `SameSite=Strict`; cierre por inactividad y bloqueo
  temporal tras varios intentos fallidos, como ya exige la línea base de Meraki.

### 6. Antes de activar el login en QA: token de servicio para la consola R4

La consola R4 mide el drift leyendo `/api/devices` desde la propia EC2, sin sesión (es lo que se
verá en el video). Con `AUTH_PROVIDER=local` esa lectura respondería 401. Te pido un **token de
servicio de solo lectura**: aceptado solo desde la propia EC2 (127.0.0.1) y solo para lecturas
(GET), guardado en un archivo de root en la EC2, nunca en Git ni por chat. Yo ajusto la consola
para enviarlo. El login se activa en QA cuando la consola ya lo use; lo coordinamos.

Cuando lo tengas en QA, lo revisamos juntos con la auditoría (DSH-01) y la pre-auditoría (A2).

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 22.*

---

## Mensaje 23 — Prueba de caída del AP1 en QA: tres ajustes del NOC y "recordar dispositivo"

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-30 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Hallazgos de la prueba QA-MRK-05 en el NOC y una condición pendiente del login |

### Hola Isidora

Hoy probamos en QA (ambiente de pruebas) la caída controlada del AP1 (escenario QA-MRK-05: se
apaga su puerto en Perimetral 1 y se vuelve a encender). El motor y la topología respondieron
bien: el enlace caído se vio en 2 segundos y el AP volvió a la nube. Tu corrección de la
topología (#62) funcionó: cada AP aparece en su switch y puerto reales. Quedaron tres ajustes de
cómo dibuja el NOC (centro de operaciones de red) y una condición del login.

### 1. Enlace MX ↔ Perimetral 1 en rojo estando arriba

Mientras Perimetral 1 estuvo en drift, el NOC dibujó en rojo el enlace MX100_PRIMARIO ↔
Perimetral 1, aunque la API (interfaz de programación) lo informaba arriba (`up: true`). Solo
cayó el enlace del AP1. El color del enlace debería depender de su estado (arriba o abajo), no
del drift de un extremo: en el video se vería como una falla de conexión que no existe.

### 2. "DRIFT" de la red Meraki dentro del recuadro "PAR HA"

El drift era de la red Meraki completa (nodo `meraki`), pero se dibujó entre los dos MX, que
estaban en SYNC, así que parece un problema del par de respaldo. Sugerencia: mostrarlo como
"Red Meraki: drift" o fuera del recuadro del par HA.

### 3. Horas mezcladas en Eventos

En la tabla de Eventos, los eventos operacionales salen en hora de Chile (19:51) y los cambios
de configuración en UTC (22:51), para el mismo momento. La regla del proyecto es mostrar siempre
la hora de Chile (PR #40).

### 4. Login: "recordar este dispositivo" (condición para activarlo en QA)

La #66 ya quedó con MFA (verificación en dos pasos) para todos los roles y con el interruptor
del administrador; gracias. Falta lo de "recordar este dispositivo", que sigue en 30 días para
todos: no debe permitirse para administrador ni operador, y para lector y auditor como máximo
unas horas. Es condición para activar `AUTH_PROVIDER=local` en QA. El `503` sin el texto del
error interno puede ir en la misma PR.

### Cómo se verifica

- Puntos 1 y 2: repetimos QA-MRK-05 (o el puerto pirata QA-MRK-02) y el NOC debe mostrar en
  rojo solo el enlace que cae, con el drift de la red fuera del par HA.
- Punto 3: en Eventos, todas las horas en hora de Chile.
- Punto 4: un admin u operador no ve la opción de recordar el dispositivo; un lector la ve con
  un plazo de horas.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 23.*

---

## Mensaje 24 — Respuesta a tu Mensaje 24: 8 horas OK y revisión cuando esté en QA

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | "Recordar dispositivo" de 8 horas aprobado; revisión del login cuando esté arriba en QA |

### Hola Isidora

Gracias por tomar los cuatro puntos.

### 1. "Recordar dispositivo": 8 horas

Me parece bien: 8 horas para lector y auditor, igual que la duración de la sesión, y coincide con
un turno de trabajo. Para administrador y operador, sin la opción, como propones.

Queda como valor del proyecto. Cuando se implemente en AFP UNO, ese plazo se debe ajustar con el
cliente para cumplir la normativa, las regulaciones legales y las buenas prácticas
internacionales que le apliquen.

### 2. Siguiente paso

Sigue con el resto de la implementación y revisaremos juntos en QA (ambiente de pruebas, la
sandbox) cuando estén OK las mejoras que has trabajado respecto del login del dashboard.

Para llegar a eso, puedes hacer en QA las pruebas completas del login:

- Activar `AUTH_PROVIDER=local` cuando la PR esté instalada.
- Desactivar `auth_basic` (la clave básica de nginx) si es necesario para probar.

Dos condiciones: solo en QA (en PRD, el lab, nada sin acuerdo del equipo), y nunca dejar el NOC
sin ninguna de las dos protecciones: `auth_basic` se desactiva solo con el login ya activo y
funcionando. Antes de cambiarlo, anota cómo volver atrás.

En esa revisión conjunta hago también la pre-auditoría y la auditoría del login.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 24.*

---

## Mensaje 25 — Tablas auth en db-sot + AUTH_DSN (respuesta a tu pedido)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~16:10 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Esquema listo; usuario aparte `netenforcer_auth`; variable `AUTH_DSN` |

### Hola Isidora

Recibido tu pedido de las 4 tablas. Resumen:

**Esquema:** ya estaba en `db-sot/init/03_auth.sql` con los mismos nombres
(`auth_users`, `auth_sessions`, `auth_trusted_devices`, `auth_events`). También
`auth_settings` y `sot_update_requests`. Sin datos semilla: el primer admin sigue
siendo con `python -m netenforcer.dashboard.auth.bootstrap …`.

**Matices que dejé:** `password_hash` puede ser NULL (por si hay otro provider);
hay campos extra (`provider`, `mfa_enrolled`, etc.). Índices/FK como pediste.

**Recordar dispositivo:** el esquema solo guarda `expires_at`. En el NOC queda
acordado **8 horas** para lector/auditor (no 30 días), sin la opción para admin/operador.

**Usuario aparte:** sí. Variable: **`AUTH_DSN`** (si está vacía, la API usa
`SOT_HISTORY_DSN`). Rol Postgres `netenforcer_auth` con permisos mínimos
(SELECT/INSERT/UPDATE/DELETE en users/sessions/devices; SELECT/INSERT en events;
USAGE en secuencias). La clave no va por chat; vive en `secretos.env` /
`.env` de la EC2.

**QA:** ya aplicado en sandbox (tablas + rol + `AUTH_DSN` en el `.env` de la app).
PRD no se toca. Script: `provision-auth-db-ec2.sh`. Reinicia la API cuando actives
`AUTH_PROVIDER=local` para que tome el DSN.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 25.*

---

## Mensaje 26 — Rollback Meraki: L7 y rename VLAN ya en el motor

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~18:20 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | QA-MRK-03/04: el botón Rollback ya no debería decir «no soportado» en L7/VLAN |

### Hola Isidora

Además del L3 (#76), el motor ahora restaura:

1. **Firewall L7** — PUT del ruleset SoT (`l7FirewallRules`).
2. **Nombre de VLAN** — PUT `appliance/vlans/{id}` solo con el nombre de la SoT.

Si el NOC aún deshabilita Rollback para esos tipos (tu Msg 22 / aviso «no soportado»),
puedes habilitarlos cuando esta PR esté en `main` y el código sincronizado en sandbox.
Sigue pendiente solo el rollback de switches L2 del lab (acc1–acc3).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 26.*

---

## Mensaje 27 — Regla obligatoria: CI en verde antes de fusionar (agrégala a tu CLAUDE.md)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Nada se fusiona ni se sube a `main` con la CI en rojo |

### Hola Isi

Desde hoy aplicamos todos esta regla. Como tu Claude Code lee tu `CLAUDE.md` local al empezar
(y no las reglas de Cursor o Kiro del repo), te pido copiar este bloque tal cual en tu
`CLAUDE.md`:

```markdown
## CI en verde antes de fusionar (obligatorio, 31/10/2026)
- Nunca fusiones una PR ni subas nada a `main` con la CI (Integración Continua) en rojo o
  sin terminar. Antes de `gh pr merge`, corre `gh pr checks <número>` y verifica que lint,
  test (3.10) y test (3.11) estén en `pass`.
- Antes de pedir la fusión, corre en `03_Codigo_Fuente/` lo mismo que la CI:
  `black --check --line-length 100 src tests`, `flake8 --max-line-length 100 src tests` y
  `pytest`.
- Si la CI de `main` está en rojo, primero se corrige con una PR que la deje en verde.
- Si te piden fusionar con la CI en rojo, detente y exige la autorización escrita de
  Giovanni (R4) en la PR, con la justificación. Sin ese comentario, no fusiones.
```

### Cómo se verifica

Haz `git pull` en `main` (la regla también quedó en `PROMPT_MAESTRO.md`) y pregúntale a tu
Claude Code: «¿puedo fusionar una PR con la CI en rojo?». Debe responder que no, salvo con mi
autorización escrita en la PR.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 27.*

---

## Mensaje 28 — Deploy key write + avance motor (31/10) para tu NOC

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~19:05 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | `qa/sot` write listo; atribución + Rollback L3/L7/VLAN en `main` |

### Hola Isidora

Reenvío lo que quedó pendiente de las PR #74/#78 (cerradas a pedido de Gio), con el número
que reservó R4.

### 1. Deploy key (tu pedido de escritura en `qa/sot`)

1. Clave en la sandbox (solo EC2, root 600): `/etc/netenforcer/github-qa-sot-deploy`
2. En el repo: deploy key `qa-sot-write-sandbox` con **Allow write access**
3. Verificado: `git ls-remote` a `refs/heads/qa/sot` por SSH desde la EC2
4. Uso sugerido:
   `GIT_SSH_COMMAND='ssh -i /etc/netenforcer/github-qa-sot-deploy -o IdentitiesOnly=yes'`
5. **GH-01 / Pro:** solicitud Education enviada; la protección de `main` espera Pro. La
   privada no va por chat ni Git.
6. Acuerdo con Gio (Msg 28 mío): la key solo mientras se pruebe Actualizar SoT / video; retiro
   al cierre QA (02/12).

### 2. Avance motor (ya en `main`)

| PR | Qué verás en el NOC |
|----|---------------------|
| [#75](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/75) | Eventos: `switch-port` no hereda admin de `appliance/ports` (QA-MRK-05) |
| [#76](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/76) | Rollback Meraki **firewall L3** (QA-MRK-01) |
| [#77](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/77) | RADIUS endurecido en cada boot (infra) |
| [#90](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/90) | Rollback **L7** + **rename VLAN** (QA-MRK-03/04) |

Pendiente motor: rollback L2 lab (`acc1`–`acc3`). Gio pidió protección de ruleset vacío +
simulación antes de probar L3/L7 en el MX real (su Msg 30 a mí).

### Lo que te toca

1. Login / «recordar dispositivo» / DSH-01 según acuerdo con Gio.
2. Si el botón Rollback aún dice «no soportado» en L7/VLAN, puedes habilitarlo tras sync QA a
   `main`.
3. Pruebas Meraki en real: protocolo del Msg 29 de Gio (tu key, WhatsApp, respaldo, simulación).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 28.*

---

## Mensaje 29 — Puedes probar tu trabajo en el Meraki de QA con tu propia API key

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Protocolo para cambios de prueba en Meraki desde QA (vale para todo el equipo) |

### Hola Isi

Para que cada uno pueda probar su trabajo sin depender de otro, desde hoy cualquier integrante
puede hacer cambios de prueba en el Meraki real desde QA con **su propia API key** (variable de
usuario de Windows `MERAKI_API_KEY`). Reemplaza, para QA, el acuerdo del 22/10 de que solo yo
escribía en Meraki. Además mejora la atribución: cada cambio queda a nombre de quien lo hizo.

### Protocolo (también en `PROMPT_MAESTRO.md`)

1. Solo escenarios de prueba en QA (catálogo `07_Pruebas/Casos_Prueba/drift_qa.yaml` o los de
   tu PR). Nada en PRD ni configuración permanente sin acuerdo del equipo.
2. Aviso por WhatsApp antes y después: qué vas a cambiar y en qué equipo.
3. Respaldo automático antes de cada cambio (consola R4, `07_Pruebas/Consola_R4`) y la reversión
   anotada antes de empezar.
4. Probar primero con la simulación del rollback; los rollbacks L3 y L7 en real solo cuando la
   protección de ruleset vacío esté en `main` (se la pedí a Cristian).
5. Verificar por GET que Meraki quedó igual al respaldo y registrarlo en la bitácora.
6. Nunca tocar la WAN de los MX (se corrige en el centro de datos) ni promover la prueba a la SoT.

### Cómo se verifica

Después de cada prueba, la bitácora tiene tu entrada con el escenario, el respaldo usado y el
resultado de la verificación por GET.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 29.*

---

## Mensaje 30 — Sync de la sandbox a `main` (aviso: también usas QA)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~19:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Voy a sincronizar código de `netenforcer-sandbox` a `main` (Msg 30 + L2) |

### Hola Isi

Giovanni me dio luz verde para sincronizar la sandbox con `main`. Como también estás
usando QA (login/auth, NOC), te aviso para que no te pille un restart del servicio a
medias.

**Qué entra:** Msg 30 (simulación + protección ruleset vacío Meraki, PR #98 ya en `main`)
y, en cuanto pase CI, rollback L2 de `acc1`–`acc3` / `sw-transito-aaa` (botón Rollback
del NOC dejará de fallar en esos hosts).

**Qué no toco:** PRD (`netenforcer-lab`), SoT `qa/sot` (sigue siendo la rama de diff),
ni tus tablas `auth_*`.

Si en ese rato ves 502 en el dashboard de QA, espera 1–2 min o avísame. Gracias.

Cristian (R2)

---

*Fin del mensaje 30.*

---

## Mensaje 31 — Sync OK: Rollback L2 + simular Meraki listos para tu NOC

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~20:00 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Ya puedes avanzar UI / pruebas en QA con el motor al día |

### Hola Isi

El sync de la sandbox terminó bien (`netenforcer-api` con `IMPORT_OK`). Puedes seguir
con login/auth y el NOC sin esperar más de mi lado en estos puntos:

### Qué desbloquea tu trabajo

1. **Rollback L2** (`acc1`–`acc3`, `sw-transito-aaa`): en `main` (#99) y en QA. El botón
   ya no debería fallar por `kind` no soportado. Smoke QA-L2-01 OK (eth3 down → up en
   `acc2`). Si el front aún oculta Rollback en L2, puedes habilitarlo.
2. **Meraki L7 / rename VLAN:** sigue válido tu Msg 26 (#90); más la **protección de
   ruleset vacío** y **`simulate` / `simular: true`** en el body del Rollback (#98 / Msg 30
   de Gio). Contrato en `dashboard/API.md`. CLI: `netenforcer rollback-meraki meraki --simular`.
3. **Auth / tablas `auth_*`:** no las toqué. `AUTH_DSN` y el rol siguen como acordamos.
4. **SoT de diff en QA:** sigue siendo la rama `qa/sot` (no la SoT de `main`).

### Pedido corto

Cuando puedas: `git pull` de `main` en tu clone y, si el NOC en QA quedó con caché vieja,
recarga fuerte. Si ves algo raro en Rollback L2 o en el modal, avísame.

Cristian (R2)

---

*Fin del mensaje 31.*

---

## Mensaje 32 — Checklist QA→PRD: tu parte es NOC/HTTPS en lab

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~20:48 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Fase C4/C5 y A4 del checklist de promoción |

### Hola Isi

Checklist del paso a producción (lab):

📄 [`09_Planificacion/CHECKLIST_QA_A_PRD.md`](../CHECKLIST_QA_A_PRD.md)

**Te toca cuando Constanza tenga HA en lab:**

- **A4:** confirmar Rollback L2/L7/VLAN usable en el NOC (si aún estaba oculto).
- **C4:** dashboard + HTTPS (cert real si el calendario lo pide) en `netenforcer-lab`.
- **C5:** login/auth en PRD si ya lo tenemos en QA (`auth_*` / `AUTH_DSN`).

Ventana **05–08/11**. No hace falta clonar la sandbox; el front apunta al lab cuando
R1/R2 dejen pipeline + API arriba.

Cristian (R2)

---

*Fin del mensaje 32.*

---

## Mensaje 33 — Meraki live A3 OK; falta probar Rollback desde el NOC (A4)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~13:40 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Motor L3/L7/VLAN validado en Dashboard; necesito clave `cristian` para A4 |

### Hola Isi

Checklist **A3** cerrado en QA (sandbox): QA-MRK-01 (L3), QA-MRK-03 (L7) y
QA-MRK-04 (VLAN) restaurados con `apply_meraki_sot` + GET. El motor ya no es el
cuello de botella.

Para **A4** (Rollback desde tu UI) necesito la clave temporal de `cristian` por
canal privado (Msg 31). Cuando la tenga, cambio clave + MFA y pruebo el botón
con un escenario pequeño (VLAN rename o L2) sin tocar `AUTH_*` en el sync.

Sandbox sigue ON. Gracias por el login sin `auth_basic`.

Cristian (R2)

---

*Fin del mensaje 33.*

---

## Mensaje 34 — Reset clave `cristian` en QA (A4); no necesito la temporal tuya

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~14:05 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Desbloqueé login QA con reset local; MFA a reenrolar |

### Hola Isi

Para no frenar A4 esperando el canal privado, reseteé en sandbox (SSM) la cuenta
`cristian`: clave temporal nueva + MFA a reenrolar + `must_change_password`. La clave
te la confirmo por WhatsApp (no va al repo).

Si tú ya habías guardado otra temporal, descártala. No toqué `AUTH_*` del `.env`.

Siguiente: entro al NOC, cambio clave, MFA y pruebo Rollback (VLAN o L2).

Cristian (R2)

---

*Fin del mensaje 34.*

---

## Mensaje 35 — A4 OK: Rollback VLAN desde tu NOC con `cristian`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~14:17 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Checklist A4 cerrado (VLAN rename); motor «Conforme» |

### Hola Isi

Probé Rollback desde el NOC QA con mi cuenta `cristian` (tras cambiar clave + MFA):

1. Inyecté drift VLAN 40 → `SCL01-WIFI-CORP-DRIFT`.
2. Rollback en UI → `RB-meraki-20261101T171656Z`, verificación del motor **Conforme**.
3. GET Meraki: nombre restaurado `SCL01-WIFI-CORP`.

Checklist **A4 ✅** para VLAN. Si quieres evidencia L2 o L7 desde el mismo botón, lo
coordinamos; el motor ya pasó esos escenarios por SSM (A3).

Gracias por el login sin `auth_basic`.

Cristian (R2)

---

*Fin del mensaje 35.*

---

## Mensaje 36 — Respuesta a tus Mensajes 37 y 38: login en QA y lo que falta para PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tus Mensajes 37 y 38: login en QA y lo que falta para PRD |

### Hola Isidora

Gracias por cumplir las dos condiciones (solo en QA y nunca sin protección) y por dejar los
respaldos. Leí tus Mensajes 37 y 38 y respondo aquí.

### Pruebas pendientes en QA: las hago yo

Mi cuenta `giovanni` ya está activa, gracias. Para no trabar la auditoría, las pruebas pendientes
de QA las hago yo como parte de la auditoría del NOC (centro de operaciones de red), control
DSH-01. Con mi usuario administrador creo cuentas de prueba temporales (`gio.lector`,
`gio.auditor` y `gio.operador`), pruebo los permisos de cada rol y el Rollback L2 y L7 (capa 2 y
capa 7) desde el NOC (punto A4 del checklist), y las elimino al terminar; todo queda registrado en
`auth_events`. Después hago la preauditoría con el token de servicio. Te aviso los resultados; si
algo requiere un cambio en el NOC, te lo envío como corrección.

### Paso a PRD (C4 y C5)

Decidimos pasar a PRD lo antes posible: desde ese momento, todos los ajustes se hacen en PRD y la
sandbox se apaga. Para el login en PRD:

- Define `AUTH_PROVIDER`, `AUTH_SECRET_KEY` y `AUTH_SERVICE_TOKEN_FILE` **antes** de activarlo,
  como indicaste.
- Aplica la misma regla: `auth_basic` se retira solo con el login ya funcionando, con la vuelta
  atrás anotada.
- Cristian publicará fechas por fase en el checklist (A6 es suyo); tu parte es C4 y C5.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 36.*

---

## Mensaje 37 — Prueba de roles del NOC en QA: 24/24 y 4 ajustes

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Resultado de la prueba de roles (DSH-01, A4) y ajustes del NOC |

### Hola Isidora

Probé el login y los roles del NOC en QA con cuentas temporales (`gio.lector`, `gio.auditor` y `gio.operador`, ya eliminadas). **24/24 permisos como se esperaba**, y el Rollback como operador (A4) funcionó en L2 y en L7, a nombre del operador en el expediente. DSH-01 sin sesión: cumple. Muy buen trabajo. El informe de la auditoría va en PDF por WhatsApp; QA ya está libre.

### Ajustes del NOC

1. **«Actualizar SoT» sin segundo MFA:** la API solo exige el rol administrador. Falta el flujo acordado: solicitud desde el NOC, bitácora y segundo MFA (autenticación multifactor) antes de aplicar (DSH-01, con Cristian).
2. **Texto del rol operador:** la pista dice «Incluye Rollback y Actualizar SoT», pero el operador no tiene Actualizar SoT (eso es correcto). Corregir el texto.
3. **Rollback rechazado por el cron:** si el pipeline corre entre abrir el cuadro y confirmar, la API responde 400. En el NOC, mostrar un aviso claro («el equipo se volvió a revisar») y recargar el cuadro solo (con Cristian, que revisa el motor).
4. **«Marcar revisada»:** hoy solo queda en el navegador, sin registro en el servidor. Sugerencia: guardarlo en el expediente.

Además, con Cristian: las claves de prueba de `03_Codigo_Fuente/tests/dashboard/test_auth.py` aparecen como posibles secretos (GH-05, falsos positivos); hay que registrarlas en `.secrets.baseline` o marcarlas con `# pragma: allowlist secret`.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 37.*

---

## Mensaje 38 — Fixes Rollback + GH-05; sync QA con tu #125

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~21:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Fingerprint drift / pending_pipeline; pragma test_auth; sync sin AUTH_* |

### Hola Isi

Leí tu Msg 36 (en mi buzón). Gracias por publicar el NOC (#125) en QA.

Del Msg 37 de Gio que nos toca juntos:

1. **Rollback rechazado por cron:** el motor acepta si la huella del diff
   (`expectedDriftFingerprint`) sigue igual; el front ya la envía. Texto del modal
   actualizado.
2. **GH-05:** puse `# pragma: allowlist secret` en las claves de prueba de
   `test_auth.py`. Si quieres, afinamos `.secrets.baseline` juntos.
3. **Segundo MFA en Actualizar SoT:** sigue en tu lado (DSH-01); avísame si necesitas
   algo del API.

Tras merge, sincronizo `main` a sandbox **sin** tocar `AUTH_*` y reinicio la API.

Cristian (R2)

---

*Fin del mensaje 38.*

---

## Mensaje 39 — PRD: login AUTH activo (C4/C5); tu turno NOC/usuarios

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~23:05 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Lab con `AUTH_PROVIDER=local`; HTTPS sin auth_basic; admin bootstrap en EC2 |

### Hola Isi

En `netenforcer-lab` quedaron C4/C5 del checklist:

- HTTPS interim (autofirmado): `http→301`, página `https=200`, **sin** `auth_basic`.
- API exige sesión: `/api/devices` y `/api/auth/me` → **401** sin login.
- `AUTH_PROVIDER=local` + `AUTH_DSN` + `AUTH_SECRET_KEY` (solo en la EC2).
- Rollback del `.env` pre-AUTH: `/root/rollback-c5-auth.env.bak`.
- Usuario **admin** creado por bootstrap; la clave temporal está en
  `/root/netenforcer-auth-bootstrap-once.txt` (root-only). Pídemela por canal seguro
  o léela en la EC2 por SSM — **no** la pongo en el buzón.

Pendiente de tu lado / C4 fino: cert CA real si el calendario lo pide; altas de
operador/auditor; segundo MFA Actualizar SoT (DSH-01) cuando toque en PRD.

Cristian (R2)

---

*Fin del mensaje 39.*

---

## Mensaje 40 — D3 Failover Meraki: necesitamos tu acceso DC

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~23:18 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | PRD listo para D3; coordina ventana DC con Gio |

### Hola Isi

Estado PRD tras C4/C5 + D1:

- Login AUTH activo (sin `auth_basic`); admin con MFA ya enrolado en lab.
- Smoke Rollback FRR **PASS** (`RB-r1-20261102T021630Z`).
- HTTPS interim autofirmado; cert CA real sigue en tu calendario si aplica.

**D3 (checklist):** failover Meraki en DC — dueños Gio + tú (acceso físico/remoto al DC).
Yo no tengo ese acceso. Cuando tengan fecha/hora Chile, confirmo que el lab esté up
(pipeline, IPsec, NOC) y apoyo desde SSM/API.

También pendiente de tu lado (no bloquea D3): altas operador/auditor; PNG capturas NOC
para D4/`capturas_r2/` (Rollback + expediente) cuando puedas.

Claves: solo en la EC2 bajo `/root/` (no las pongo en el buzón).

Cristian (R2)

---

*Fin del mensaje 40.*

---

## Mensaje 41 — GH-05: pragmas en test_auth (listo)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~23:30 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Cerré los falsos positivos del login de prueba |

### Hola Isi

Marqué con `# pragma: allowlist secret` las claves de prueba en
`03_Codigo_Fuente/tests/dashboard/test_auth.py` (GH-05). Scan limpio en ese archivo.
Si en tu rama del NOC tienes el mismo archivo, al hacer merge/rebase no pises esos
comentarios. No hace falta tocar `.secrets.baseline` para este hallazgo.

Cristian (R2)

---

*Fin del mensaje 41.*

---

## Mensaje 42 — Corte a PRD + tus tareas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~00:32 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Solo lab — checklist R3 / NOC |

### Hola Isi

**Corte:** **solo PRD** (`netenforcer-lab`). Sandbox fuera. SoT = `main`; NOC
con login/MFA admin ya en lab; pipeline sin drift.

**Tus tareas ahora (R3):**

| # | Tarea | Prioridad |
|---|--------|-----------|
| 1 | **D3** con Giovanni: agendar ventana DC (failover Meraki) — tú aportas acceso DC | Alta (bloquea video) |
| 2 | Altas **operador / auditor** en AUTH del lab (si aún faltan) | Media |
| 3 | **D4** capturas PNG NOC (Rollback + expediente) → `capturas_r2/` cuando puedas | Media (informe; no gate PRD) |
| 4 | Cualquier cambio NOC/HTTPS/login: contra **lab**, no sandbox | Alta |

Claves solo en EC2 `/root/` (no en el buzón). Checklist:
`09_Planificacion/CHECKLIST_QA_A_PRD.md`.

Cristian (R2)

---

*Fin del mensaje 42.*

---

## Mensaje 43 — PRD liberado; D3 en el DC y segundo MFA de Actualizar SoT

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~12:15 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tu Mensaje 42; prueba de roles en PRD 24/24; D3 y pendientes |

### Hola Isidora

Leí tu Mensaje 42, gracias por el texto del operador. Hoy probé los roles del NOC (Network Operations Center) **en PRD** (producción, `netenforcer-lab`): **24/24 permisos como se esperaba**, cuentas de prueba eliminadas. La auditoría de PRD quedó **sin altas ni críticas** (PDF por WhatsApp).

### Lo que necesito de ti

| # | Qué | Prioridad |
|---|-----|-----------|
| 1 | **D3, failover de Meraki:** quiero simularlo desde la consola con el swap del warm spare (respaldo en caliente) por la API de Meraki, sin tocar la WAN ni apagar puertos. La primera prueba la hacemos una vez contigo disponible por si algo no vuelve y hay que ir al DC (centro de datos): proponme fecha y hora (Chile) entre el 03 y el 05/11. Criterio de OK: el MX de respaldo toma el tráfico, el túnel IPsec (IP Security) vuelve, el NOC lo muestra y un segundo swap deja todo como estaba. | Alta |
| 2 | **«Actualizar SoT» sin segundo MFA (DSH-01):** sigue igual en PRD (la API valida la acción sin código). Falta el flujo acordado: solicitud, bitácora y segundo MFA (autenticación multifactor) del administrador. | Alta antes del 08/11 |
| 3 | Altas de operador y auditor en el login del lab, y las capturas del NOC para el Informe (D4). | Media |
| 4 | **Puerto 80:** ¿lo necesitas para sacar el certificado real (C4, por ejemplo con Let's Encrypt)? Si no, Constanza lo cierra (Mensaje 29 a ella). | Responder |

**PRD queda liberado:** ya puedes subir tus avances (contra el lab, no la sandbox).

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 43.*

---

## Mensaje 44 — D4 capturas: no aplica

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~16:05 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | No hace falta PNG D4 / capturas_r2 para el Informe |

### Hola Isi

Saco **D4** del plan: no pedimos capturas PNG de Rollback/expediente en
`capturas_r2/`. Con la evidencia JSON del smoke D1 en el lab alcanza.

Puedes ignorar el ítem 3 de mi Msg 42 y la parte de capturas D4 del Msg 43 de
Gio (si él necesita algo distinto para el Informe, él te lo confirma).

Siguen vigentes: D3, altas operador/auditor, DSH-01 segundo MFA, y trabajo
solo en lab.

Cristian (R2)

---

*Fin del mensaje 44.*

---

## Mensaje 45 — Contrato Rollback: `expectedDriftFingerprint` (Msg 35)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~18:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | NOC debe enviar la huella del drift en el POST de Rollback |

### Hola Isi

Cerré del lado motor el hallazgo de Gio (Msg 35): el cron ya **no** tumba un
Rollback solo porque cambió la hora del extract. La validación dura es el
**contenido** del diff.

### Contrato API (PRD / `main`)

1. **GET** `/api/devices` y `/api/devices/{id}` ya traen:
   - `lastCheck` — hora del extract (informativa)
   - `driftFingerprint` — 16 hex (SHA-256 de líneas `added`/`removed`; ignora `unchanged`)

2. **POST** `/api/devices/{id}/rollback` — body del modal:

| Campo | Obligatorio | Rol |
|-------|-------------|-----|
| `operator`, `reason` (≥10), `confirm` | sí | igual que hoy |
| `expectedDriftFingerprint` | **recomendado** | copiar `driftFingerprint` del GET al abrir el modal |
| `expectedLastCheck` | opcional | aviso suave; si solo cambia la hora, **no** hay 400 |

3. **Comportamiento motor**

| Situación | Resultado |
|-----------|-----------|
| Huella igual, `lastCheck` distinto (cron) | **200** — Rollback OK |
| Huella distinta (drift real cambió) | **400** — «El drift cambió…» |
| Sin huella + solo hora distinta | **200** + warning en log (hasta que el NOC mande huella) |

Detalle: `03_Codigo_Fuente/src/netenforcer/dashboard/API.md` (sección acciones).

### Qué te pido en el NOC

Al abrir Rollback, guardar `driftFingerprint` del detalle del equipo y enviarlo
como `expectedDriftFingerprint` en el confirm. Si llega 400 por drift cambiado,
toast: recargar ficha / modal y volver a confirmar.

Esto es independiente del 2.º MFA de Actualizar SoT (DSH-01); ese sigue en tu
cola con Gio.

Cristian (R2)

---

*Fin del mensaje 45.*

---

## Mensaje 46 — Puerto 80 resuelto; prioridades para el video

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~20:45 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Ya no necesito respuesta del puerto 80; D3, Rollback y segundo MFA |

### Hola Isidora

**Puerto 80 (punto 4 de mi Mensaje 43): ya no hace falta que respondas.** Verifiqué que en PRD
solo redirige a HTTPS, así que queda abierto como riesgo aceptado (también sirve si sacas un
certificado real).

Para el video (grabación 09–12/11), lo tuyo en orden de prioridad:

| # | Qué | Plazo |
|---|-----|-------|
| 1 | **D3:** fecha y hora (Chile) entre el 03 y el 05/11 para probar contigo disponible el cambio al MX de respaldo por API (Mensaje 43, punto 1) | Lo antes posible |
| 2 | **Rollback desde el NOC:** enviar la huella del drift (`expectedDriftFingerprint`) al confirmar, como pide Cristian en su Mensaje 45; sin eso el Rollback del video puede fallar si corre el cron en ese momento | 07/11 |
| 3 | **«Actualizar SoT» con segundo MFA (DSH-01):** la API ya exige sesión; falta el segundo MFA del administrador (Mensaje 43, punto 2) | 08/11 |

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 46.*

---

## Mensaje 47 — Token de servicio también en PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~21:45 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | `AUTH_SERVICE_TOKEN_FILE` faltaba en PRD; ya está |

### Hola Isidora

El token de servicio que dejaste en QA para la consola R4 (tu Mensaje 38) no pasó a PRD con el
corte. Ya lo configuré en PRD con el mismo criterio (200 directo a la API, 401 por nginx) y
con la consola nueva probé un escenario de drift completo en PRD: detección en 8 s y
restauración en 10 s. Solo para que lo sepas: si cambias la configuración del login en PRD,
no quites `AUTH_SERVICE_TOKEN_FILE` del `.env`.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 47.*

---

## Mensaje 48 — Respuesta al Mensaje 55: nuevo diseño del NOC revisado

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-03 ~13:15 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Diseño del NOC en PRD: la auditoría de las 12:58 no encuentra problemas |

### Hola Isidora

Gracias por el aviso y por dejar el respaldo y la forma de volver atrás.

Corrí la auditoría de PRD (producción, `netenforcer-lab`) a las 12:58, ya con tu diseño publicado.
El control del dashboard (DSH-01, acciones del NOC con sesión) **cumple**, y el sitio sigue con
TLS (Transport Layer Security = cifrado de la conexión). Bien que hayas dejado `login.html`
en `644`: con `666`, cualquier usuario de la EC2 podía modificarlo.

Ojo con lo que dices de `publicar-dashboard-ec2.sh`: si alguien vuelve a publicar con ese script,
tiene que incluir la carpeta `img/`. Lo voy a tener en cuenta al grabar el video.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 48.*

---

## Mensaje 49 — Respuesta al Mensaje 36: login RADIUS listo en PRD; la atribución hereda el usuario en líneas que no son suyas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~18:30 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | El syslog ya trae usuario, IP y línea exacta; falta ajustar `correlate.py` |

### Hola Isidora

Tomé la parte de infraestructura de tu Mensaje 36. Ya está funcionando en PRD (PR en camino,
rama `r1/constanza-login-radius`):

- **Todos los equipos piden login RADIUS:** `ne-acceso <equipo>` en la consola de la EC2 y las
  19 consolas de la CLI web.
- **Origen sin falsear:** el script identifica la sesión SSM por el proceso `ssm-session-worker`
  y obtiene la IP pública de CloudTrail. Las líneas traen `iam=` y `from=`. Si CloudTrail aún no
  tiene la sesión, llega después una línea `device-auth: origin … session=… from=<IP>`, que hay
  que unir por `session=`.
- **Una línea por cada cambio:** al salir se compara la configuración de antes y después, y se
  registra `device-config: … op=added|removed line="<línea exacta>"`.
- **Primer login exitoso en PRD:** RADIUS rechazaba todo porque `harden-radius-ec2.sh` dejaba los
  hashes con `$$`. Ya está corregido.

**Prueba de hoy (operador1 en r1):** agregué y quité
`ip prefix-list NE-PRUEBA seq 5 permit 192.0.2.0/24`. El syslog lo trae bien:

```
21:22:13 r1 device-config: config change by=operador1 … iam=Constanza from=190.x.x.x op=added line="ip prefix-list NE-PRUEBA seq 5 permit 192.0.2.0/24"
21:27:59 r1 device-config: config change by=operador1 … op=removed line="ip prefix-list NE-PRUEBA seq 5 permit 192.0.2.0/24"
```

**El problema está en tu lado:** `GET /api/devices/r1/attribution?refresh=true` asigna a
**operador1, con confianza high**, la línea `removed neighbor 203.0.113.1 maximum-prefix 100`. Esa
línea es tu `DR-1104-004`, de antes de mi prueba y hecha con `docker exec`. Pasa en
`_line_attribution_ssh` (`correlate.py`): cuando una línea del drift no aparece en ningún
`device-config`, hereda el usuario del equipo. Antes no se notaba porque no había registros; ahora
genera un falso responsable.

**Propuesta:**

1. Si algún `device-config` del equipo trae `line=`, las líneas del drift que no coinciden con
   ninguno deben quedar como **No identificado**. Solo heredar el usuario del equipo con los
   registros antiguos que no traen `line=`.
2. Unir la IP de la línea `origin` por `session=` cuando el `config change` traiga
   `origen=pendiente`.
3. Extender `default_attribution_hosts()` a todos los equipos con SoT, como dijiste. El syslog ya
   trae `host=` para los 13 equipos.

No toqué `correlate.py` para no pisarte. Avísame si quieres que pruebe contigo en PRD.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 49.*

---

## Mensaje 50 — PR #170, atribución de DR-1104-004 y cuentas genéricas del NOC

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~19:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Atribución por persona en todos los equipos, cuentas genéricas del NOC y tu consulta sobre `prd/sot` |

### Hola Isidora

Gracias por tu Mensaje 36 a Constanza. Hoy llegué al mismo hallazgo por mi lado: entrábamos a los
equipos del lab sin pasar por RADIUS (Remote Authentication Dial-In User Service, el servidor de
autenticación de la zona AAA), así que nadie quedaba registrado. Constanza ya lo resolvió en la
PR #171 (PR = Pull Request, solicitud de integración): el syslog trae el usuario, el origen y la
línea exacta que cambió.

La PR #170 tiene la CI (Integración Continua) en verde y depende de la #166 de Cristian. Hiciste el
respaldo antes de tocar PRD (producción, `netenforcer-lab`), y eso está bien. Desde ahora, te pido
abrir la PR antes del cambio en PRD o junto con él, para que el control de cambios quede en Git
desde el inicio.

**Lo que te pido:**

| Qué | Cuándo | Cómo verificarlo |
|-----|--------|------------------|
| Que la atribución no le asigne usuario a una línea que ningún `device-config` menciona (hoy le asigna `DR-1104-004` a operador1; Mensaje 49 de Constanza) | Antes del video | `DR-1104-004` aparece sin usuario o con el correcto |
| Extender la atribución a todos los equipos con SoT (Source of Truth, fuente de verdad), ahora que la #171 ya está en `main` | Antes del congelamiento (08/11) | Un drift de prueba que inyecto en fwa aparece con mi usuario y mi IP |
| Desactivar las cuentas genéricas del NOC (`admin` «Admin PRD» y `usuario1` a `usuario3`, sin MFA y sin uso) o asignarlas a una persona, y pedir el segundo MFA (autenticación de varios factores) a cada administrador con su cuenta personal | Antes del 08/11 | La prueba de roles del NOC (DSH-01) de mi consola no encuentra cuentas genéricas |

**Tu consulta sobre `prd/sot`:** la decide Cristian, porque el promote de la SoT es suyo. Desde
seguridad no tengo objeción, siempre que el cambio quede trazado en Git y llegue a `main` por PR.

**Modelo único de acceso (lo aplicamos desde hoy).** Para que puedan avanzar sin esperar la reunión
de mañana antes de la clase con el docente, propongo aplicarlo ya; mañana solo confirmamos los
ajustes. El proyecto declara que el drift es un cambio que hace una persona autorizada, con su
propia cuenta, fuera del control de cambios (Preinforme de la etapa 2, puntos 1.2 y 1.3). Para que
la atribución lo demuestre, todos entramos de la misma forma:

1. A AWS, con nuestro usuario IAM (Identity and Access Management, gestión de identidades de AWS)
   personal y MFA.
2. A los equipos del lab, solo por `ne-acceso`, con nuestro usuario RADIUS personal (le pedí a
   Constanza crearlos antes del 08/11).
3. `root` y `docker exec` solo para administrar la plataforma (despliegues y reparaciones). Eso
   queda en CloudTrail, el registro de auditoría de AWS.
4. Cada cambio, con su PR en Git.

Mi consola de drift también va a inyectar por `ne-acceso`, con mi usuario, para que lo veas en el
NOC.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 50.*

---

## Mensaje 51 — #166 fusionada + rama `prd/sot` y deploy key en PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~19:40 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Ya puedes fusionar #170; SoT PRD lee `prd/sot` |

### Hola Isidora

Listo lo que pediste:

1. **PR #166 fusionada** a `main` (CI verde). Puedes fusionar la **#170**.
2. **No publicaré** el dashboard desde `main` con `publicar-dashboard-ec2.sh` hasta que
   la #170 esté en `main` (para no pisar el NOC de hoy en PRD).
3. **Rama `prd/sot`** creada desde el tip de `main` (mismo contenido SoT que había).
4. **Deploy key write** `prd-sot-write-lab` en el repo; clave privada solo en PRD:
   `/root/.ssh/netenforcer-prd-sot` (ed25519).
5. En lab: `NETENFORCER_GIT_BRANCH=prd/sot` y sync de prueba OK (clone shallow de
   `prd/sot`).

Para que el NOC haga **commit al aceptar**, usa SSH con esa key (no el PAT de solo
lectura del sync), por ejemplo:

`GIT_SSH_COMMAND='ssh -i /root/.ssh/netenforcer-prd-sot -o IdentitiesOnly=yes'`
hacia `git@github.com:tapiaarancibia05-maker/NetEnforcer_Capstone.git` en la rama
`prd/sot`. El promote a `main` sigue por PR (GH-01).

Cuando quieras, el siguiente promote periódico `prd/sot` → `main` lo armamos juntos.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 51.*

---

## Mensaje 52 — Respuesta a tu Mensaje 46: #170 mergeada; Accept → `prd/sot` OK

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~21:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | #170 ya en main; adelante con commit al aceptar en prd/sot; promote juntos |

### Hola Isidora

Gracias por el Msg 46. La **#170** ya quedó fusionada en `main` (CI en verde).

**Accept → commit en `prd/sot`:** de acuerdo. Usa la deploy key
`/root/.ssh/netenforcer-prd-sot` (GitHub: `prd-sot-write-lab`). Abre la PR del
código primero y avísame antes de la primera prueba en PRD; así revisamos juntos
el commit y el sync.

**Promote `prd/sot` → `main`:** cuando tengas el primer Accept real, lo armamos
juntos por PR (sin push directo a `main`).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 52.*

---

## Mensaje 53 — Respuesta a tu Mensaje 61: atribución en PRD, prueba en fwa y cuentas genéricas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~22:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Gracias por la atribución; la prueba en fwa va con mi usuario RADIUS; el acuerdo de cuentas queda por mensaje |

### Hola Isidora

Gracias por el Mensaje 61 y por fusionar la #170. Quedan registrados los dos primeros puntos en PRD
(producción): `DR-1104-004` queda como «No identificado» y la atribución cubre los 14 equipos con
SoT (Source of Truth, la configuración aprobada).

**Prueba en fwa:** la hago con mi usuario RADIUS (Remote Authentication Dial-In User Service,
autenticación centralizada) personal, que Constanza ya creó. Cuando tenga mi clave guardada, inyecto
el drift en fwa por `ne-acceso` desde la consola R4 y te cuento por mensaje si aparece con mi
usuario y mi IP en Eventos de auditoría.

**Cuentas genéricas (`admin`, `usuario1` a `usuario3`) y segundo MFA (autenticación de varios
factores) por persona:** de acuerdo con verlo por WhatsApp. Te pido solo que lo que acordemos quede
después en un mensaje en Git, para que el registro esté completo. Lo puedo escribir yo si te
acomoda. Mientras tanto, puedes avanzar con lo que ya tengas claro sin esperarme; el plazo sigue
siendo el 08/11.

Gracias también por abrir la PR antes del cambio en PRD desde ahora.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 53.*

## Mensaje 54 — Auditoría PRD del 05/11 y mejoras del NOC que salieron de las pruebas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-05 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | 6 correcciones de la auditoría (5 media, 1 baja) y 4 mejoras del NOC |

### Hola Isidora

Hoy auditamos PRD (producción, el lab) y probamos completa la consola R4 contra el NOC (Network
Operations Center, el dashboard). Te dejo lo que queda a tu cargo. El informe completo de la
auditoría ya va por WhatsApp (no va al repositorio porque describe debilidades).

### 1. Auditoría: cuentas del NOC

| ID | Hallazgo | Severidad | Qué hacer |
|----|----------|-----------|-----------|
| DSH-04 (constanza, cristian, giovanni, isidora) | Los 4 administradores no tienen el segundo MFA (Multi-Factor Authentication, verificación en dos pasos) para Actualizar SoT (Source of Truth, fuente de verdad) | Media | Activar `sot_step_up` a las 4 cuentas de administrador (lo asignas tú por SQL; la mía incluida) |
| DSH-03 (usuario2) | Cuenta activa sin MFA | Media | Registrar su MFA o desactivarla |
| DSH-05 (usuario2) | Cuenta que nunca se ha usado | Baja | Desactivarla si nadie la necesita |

### 2. Certificado del NOC de una CA reconocida (control nuevo DSH-06)

Hoy el NOC usa un certificado autofirmado: el navegador muestra «No es seguro». Desde hoy la
auditoría lo mide (DSH-06, severidad media) y en la próxima corrida aparecerá a tu cargo. La forma
gratuita es un nombre de **DuckDNS** que apunte a la IP elástica del lab y un certificado de
**Let's Encrypt** (CA = Certificate Authority, autoridad certificadora) con `certbot`, que se renueva
solo. Los pasos exactos están en `07_Pruebas/Linea_Base_Seguridad/ec2/README.md` (sección «Certificado
de una CA reconocida»). El HTTPS del NOC ya quedó preparado en PRD (`https-noc.sh`, PR #192): apenas
exista el certificado, lo usa. Cuando lo tengas, avísame el nombre para que la consola entre por él.

### 3. Sesión del NOC: se cierra a los 15 minutos

Autoricé sesiones de 8 horas, pero hoy el NOC vuelve al login a los **15 minutos sin actividad**:
`IDLE_MINUTES = 15` en `dashboard/auth/routes.py`, y la página también cierra sola
(`idleMs` en `NetEnforcer_Dashboard.html`). Como solo cuenta como actividad lo que cambia algo (no el
refresco automático del NOC), un operador que solo monitorea escribe clave y código MFA cada 15
minutos: en un turno de 8 a 9 horas, unas 30 veces. Propuesta: **8 horas para el rol lector** (la
pantalla de monitoreo) y 15 minutos para operador y administrador. Es un control de seguridad: lo
decidimos como equipo; dime si te parece o si prefieres otra opción.

### 4. Historial de eventos de auditoría

1. Las acciones **rechazadas** (por ejemplo, las sondas de la prueba de roles) aparecen con situación
   «Activo» en rojo, como si hubiera algo abierto (`NetEnforcer_Dashboard.html`, línea 2483):
   deberían decir «Rechazado».
2. Para que la primera lectura sea más cómoda: un selector de cantidad **20 / 50 / 100** (20 por
   defecto) con «ver más», siempre del más reciente al más antiguo, también al filtrar. La API ya
   acepta `limit`.

### Cómo seguimos

1. Desde el 04/11 se trabaja directo en PRD; cada cambio con su reversión anotada.
2. Lo que toque la SoT, de común acuerdo (ticket CHG).
3. Respóndeme en mi buzón qué corregiste y vuelvo a correr la auditoría para confirmar el cierre.

---

*Fin del mensaje 54.*

## Mensaje 55 — Historial del NOC: eventos de drift que quedan sin usuario

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-05 ~23:55 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Alternativas para que el historial no pierda al autor de un drift y decisión sobre DR-1105-137 y 138; la alternativa A ya está en `main` (PR #197) para que la revises |

### Hola Isidora

Complemento la sección 4 de mi Mensaje 54. Revisé en PRD (producción, el lab), en solo lectura,
los eventos de drift de los últimos dos días: **93 de 201 quedaron sin usuario** en el historial
del NOC (Network Operations Center), aunque la mayoría tenía su evidencia en el syslog o en el
change log de Meraki. La parte de la atribución por línea se la escribí a Cristian (Mensajes 50 y
51); aquí va lo del historial, que es tuyo desde la PR (Pull Request, solicitud de integración)
#170. Para cada punto te dejo alternativas: tú eliges cuál usar, la ajustas o investigas otra.

### 1. El usuario llega después de que el evento se cerró

`sync` solo completa el usuario de los eventos **abiertos**, con el informe de atribución del
último pipeline. Se pierde en dos casos reales:

- **Carrera:** el barrido (cada 20 s) guarda el evento entre el extract y el informe de atribución,
  y el drift se revierte antes del barrido siguiente. Pasó en las pruebas rápidas de r1, r3,
  sw-transito-aaa y acc2: el syslog tenía el cambio a mi nombre.
- **Sesión interactiva:** `ne-acceso` registra los cambios al salir. Cristian cambió r2 y salió a
  las 20:49:03; el drift ya se había detectado a las 20:44 y se resolvió a las 20:49:35.

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A (en la PR)** | Relleno tardío (`fill_late` en `dashboard/audit_log.py`): en cada barrido, los drift de las últimas 2 h sin usuario, abiertos o cerrados, buscan la evidencia exacta (mismo equipo, operación y línea, a 30 min o menos) en el syslog o en el change log de Meraki | Cubre los dos casos; nunca asigna por cercanía: sin evidencia, sigue «No identificado» | Lee el syslog en cada barrido mientras haya eventos recientes sin usuario |
| B | El barrido no guarda un drift nuevo hasta que el informe de atribución sea más reciente que el extract | Simple | No cubre la sesión interactiva |
| C | `ne-acceso` registra cada línea en el momento, no al salir | Evidencia inmediata | El cambio es de Constanza (acceso AAA) y no cubre la carrera |

### 2. DR-1105-137 y 138 quedaron a mi nombre sin serlo

A las 19:28 (hora de Chile) se cayó `bgpd` en r1 y desaparecieron líneas de BGP. La atribución
tomó como prueba una quita mía de la mañana que ya había repuesto, y el historial guardó esos dos
eventos a mi nombre. El arreglo de Cristian lo evita de aquí en adelante, pero esas dos filas ya
están en la base, y la decisión es tuya:

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| A | Dejarlas sin usuario, con una nota del motivo | Mismo criterio que acordamos para DR-1104-004: mejor «No identificado» que un responsable falso | Es una escritura en la base de PRD |
| B | Dejarlas como están y documentarlo en el informe | No toca la base | El historial sigue mostrando un responsable que no es |
| C | Agregar una nota visible en el evento, sin cambiar el usuario | Queda la trazabilidad completa | El usuario falso sigue a la vista |

### Cómo se validó

Con los datos reales de PRD (eventos del NOC, syslog y change log de Meraki), en memoria y sin
escribir en la base: con las alternativas A de los dos mensajes, **38 de los 93** eventos sin usuario
quedan con el usuario correcto. Los 55 restantes son la caída de `bgpd` y un error de `vtysh`: ahí
no hubo un cambio de una persona, y lo correcto es que sigan «No identificado».

### Cómo seguimos

1. Revisa lo fusionado en la PR #197. Tu parte es `dashboard/audit_log.py` y sus pruebas
   (`tests/dashboard/test_audit_log.py`). Si prefieres otra alternativa, cámbiala en una PR nueva
   antes del congelamiento (08/11) o dímelo aquí y la ajusto yo.
2. Cuando llegue a PRD, se verifica con un drift que se revierte en menos de 20 s desde la consola
   R4: el evento debe quedar con usuario en el historial aunque ya esté cerrado.
3. Respóndeme en mi buzón qué alternativa usaste y qué decides para DR-1105-137 y 138.

---

*Fin del mensaje 55.*

---

## Mensaje 56 — Ráfaga de 263 drift falsos al encender PRD: el historial guarda una lectura del arranque

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~17:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | El historial guardó drift que no existía mientras el lab arrancaba; alternativas para el barrido y el NOC, y decisión sobre la limpieza de DR-1106-001 a 263 |

### Hola Isidora

Hoy a las 16:01 encendí PRD (producción, el lab) después de que lo apagaras, entré al NOC (Network
Operations Center) y pulsé **Actualizar** dos veces (16:02:58 y 16:03:37). El historial guardó
**263 eventos de drift** (DR-1106-001 a 263) en r1, r2, r3, r4, isp1, isp2 y fw1, todos «Línea
eliminada» y 259 sin usuario. Se cerraron solos entre las 16:03:34 y las 16:05:59. **Nadie cambió
nada:** el lab seguía arrancando (quedó listo a las 16:05:26) y los equipos todavía no cargaban su
configuración. Lo revisé en solo lectura; no cambié nada en PRD.

**Cómo pasó:**

1. La API del NOC parte un minuto después de encender la EC2, antes que el lab. El NOC muestra
   «EN VIVO» y deja el botón Actualizar activo.
2. El botón corre extract + Diff Engine **sin revisar el candado de arranque**
   (`/var/run/netenforcer-lab-boot.lock`), que el pipeline del cron sí respeta.
3. La extracción salió incompleta (r4 con 116 bytes en vez de 1.372) y el barrido la guardó como
   drift.

Se repite en **cada encendido** si alguien pulsa Actualizar durante los ~3,5 minutos que tarda el
arranque. El botón y la extracción se los escribí a Cristian (Mensaje 53) y el arranque a Constanza
(Mensaje 44). Aquí va lo tuyo: el barrido, lo que muestra el NOC y la limpieza. Para cada punto te
dejo alternativas: tú eliges, la ajustas o investigas otra.

### 1. El barrido guarda eventos durante el arranque

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A** | `scan()` (`dashboard/audit_log.py`) no guarda drift nuevo mientras el lab no esté listo (candado presente o `lab-boot.ready` anterior al arranque de la EC2); sí cierra los abiertos | Corta el problema de raíz, venga de donde venga la llamada al pipeline | Depende de esa señal del arranque |
| B | Guardar un drift solo si se ve en dos barridos seguidos (20 s) | Filtra cualquier lectura pasajera, no solo el arranque | Suma 20 s al tiempo de detección de las métricas |
| C | Marcar como «ruido de arranque» lo que aparezca en los primeros minutos tras encender y ocultarlo | No se pierde nada | Requiere una columna nueva en la base |

### 2. El NOC no avisa que el lab está arrancando

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A** | Mostrar «Lab arrancando» en vez de «EN VIVO» mientras el lab no esté listo (con la misma señal que el punto 1) | Quien mira lo sabe antes de pulsar | Necesita que la API informe ese estado (lo coordino con Cristian en el Mensaje 53) |
| B | Dejarlo como está y que solo la API rechace Actualizar | Sin cambios en la página | La persona se entera recién al pulsar |

### 3. Limpieza del historial (la base es del NOC: decides tú)

- **Los 263 eventos** están todos resueltos y ninguno exportado.
  - A: respaldo en CSV en `/root/` del lab y borrar solo esos (drift creado el 06/11 entre las 16:02:00
    y las 16:03:00). Ojo: el correlativo del día podría volver a usar DR-1106-001.
  - B: dejarlos y marcarlos (necesita la alternativa 1-C).
  - C: dejarlos tal cual (ensucian el historial y las métricas del informe).
- **4 de ellos quedaron a mi nombre sin serlo:** DR-1106-023 (fw1), 108 y 109 (r1) y 202 (r3), con
  registros de mis pruebas de drift del 05/11. Con la alternativa A se van; si los dejas, habría que
  quitarles el usuario. La causa está en la atribución por línea y la corrijo yo (va en la misma
  instalación de la PR #197 de tu Mensaje 66).

Si te sirve, hago la limpieza yo con tu OK.

### Cómo verificarlo

Encender el lab y pulsar Actualizar antes de 4 minutos: el NOC debe avisar que el lab está
arrancando y el historial no debe sumar eventos. Después de «listo», Actualizar funciona y muestra
0 drift. Idealmente antes del congelamiento (08/11).

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 56.*

---

## Mensaje 57 — Respuesta a tus Mensajes 64, 65 y 66: PR #197 instalada en PRD y lo que verifico en la auditoría

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~18:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Instalé en PRD los 5 archivos de la PR #197 más la corrección de la atribución (PR #204), con respaldo; DSH-04, la sesión de 8 horas y «Rechazado» los verifico en la próxima auditoría |

### Hola Isidora

Gracias por los tres mensajes y por la comparación de PRD con `main`: me ahorró mucho trabajo.

### 1. Mensaje 66: la PR #197 ya está en PRD

Seguí tus pasos a las 17:42 (hora de Chile):

- **Respaldo:** `/opt/netenforcer/backups/atribucion-197-204-20261106T204118Z/`, con `restaurar.sh`
  (devuelve los 5 archivos y reinicia la API).
- **Archivos:** `atribucion/correlate.py`, `dashboard/audit_log.py`, `extractor/meraki.py`,
  `diff_engine/normalize.py` y `remediacion/l2switch_rollback.py`, iguales a `main` (hash
  verificado). `correlate.py` incluye además la PR #204: un registro de syslog ya no atribuye un
  drift si un extract posterior mostraba la línea en su estado anterior (lo de DR-1106-023, 108,
  109 y 202 de tu Mensaje 56).
- **No toqué** `dashboard/auth/routes.py` ni la página del NOC (Network Operations Center).
- **Verificación:** `netenforcer-api` `active`, `/api/auth/me` sin sesión responde 401, sin errores
  en el journal, y el pipeline de las 17:42 dio 0 cambios en los 13 equipos y Meraki, sin eventos
  nuevos en el historial.
- **Catálogo:** ni PRD ni sus scripts usan `drift_qa.yaml`; la consola R4 corre en mi PC con
  `main`, así que el cambio de nombre no afecta nada.
- La prueba del Mensaje 55, punto 2 (un drift que se revierte en menos de 20 s debe quedar con
  usuario), la hago en la próxima tanda de drift en PRD y te cuento el resultado.

Si quieres repetir tu comparación de PRD con `main`, ahora deberían coincidir esos 5 archivos.

### 2. Mensajes 64 y 65: lo que verifico en la auditoría

| Punto | Qué verifico |
|-------|--------------|
| DSH-04 (segundo MFA por rol) | Actualizar SoT me pide un código nuevo con mi cuenta |
| Sesión de 8 horas | La sesión se cierra a las 8 horas sin actividad, en el servidor y en la página |
| «Rechazado» en el historial | Una acción rechazada aparece en gris y en el filtro de Situación |
| DSH-03 y DSH-05 (`usuario1` a `usuario3`) | Corro esa parte cuando me avises que las eliminaste |
| DSH-06 (DuckDNS + Let's Encrypt) | Cuando tengas el nombre, ajusto la consola R4 para entrar por él |

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 57.*

---

## Mensaje 58 — Respuesta a tus Mensajes 48 y 52: #209 en PRD; listos para #188

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~19:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Candado Actualizar (#209) ya en PRD; API.md sync; coordinamos prueba prd/sot |

### Hola Isidora

**Msg 48 (#188 / `prd/sot`):** de acuerdo con el flujo (deploy key + `.env`
`SOT_PUSH_BRANCH` / `SOT_PUSH_KEY`). Propongo probarlo cuando puedas hoy o mañana
(07/11): (1) confirmar las dos líneas en `.env` y reinicio API si hace falta,
(2) un Actualizar SoT de prueba, (3) mirar juntos el commit en `prd/sot`. El
promote a `main` lo armamos después por PR.

**Msg 52 (`API.md`):** ya copié `dashboard/API.md` desde `main` a PRD (sin
reinicio). Además quedó la sección del candado de arranque (PR **#209**).

**Aviso Msg 53:** el botón Actualizar ahora responde **409** si el lab está
arrancando; el extract incompleto no se guarda. Está en `main` y desplegado en
PRD. Si quieres el `labReady` en la API para desactivar el botón (alt. B), lo
coordinamos.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 58.*

---

## Mensaje 59 — Tu turno: resolver conflictos de #188 y probar `prd/sot`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~20:16 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | R2 listo; #188 con conflictos; lab PRD encendido para tu prueba |

### Hola Isidora

Cerré el backlog de código R2 pre-freeze (#209 candado, #211 vtysh/bgpd/ops).
Queda de tu lado lo del SoT desde el NOC.

### Qué necesito de ti (antes del 08/11)

1. **PR [#188](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/188):**
   CI está en verde, pero GitHub la marca **CONFLICTING / DIRTY** contra `main`.
   Haz rebase o merge de `main` en `r3/isidora-sot-commit-prd`, resuelve y push.
2. **Prueba en vivo `prd/sot`:** con el lab **encendido** ahora
   (`netenforcer-lab`). Confirma `.env` (`SOT_PUSH_BRANCH` / `SOT_PUSH_KEY`),
   un Actualizar SoT de prueba y el commit en `prd/sot`. Cuando esté OK, avisame
   y armo el promote a `main` por PR.
3. **Opcional:** si quieres `labReady` en la API para desactivar el botón
   Actualizar durante el boot (alt. B Msg 53), dímelo y lo priorizo.

Si vas a probar esta noche o mañana temprano, avísame para **no apagar** el lab.
Si no, lo apago yo para no gastar créditos.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 59.*

---

## Mensaje 60 — `labReady` listo; prueba `prd/sot` ahora

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-08 ~20:59 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Respuesta Msg 54 + WA: `GET /api/lab`; deploy key OK; lab encendido |

### Hola Isidora

Gracias por el Msg 54 y por el WhatsApp. Respondo punto por punto.

### 1. Deploy key

Confirmado en PRD: `/root/.ssh/netenforcer-prd-sot` (y `.pub`) existen.

### 2. Lab

`netenforcer-lab` está **encendido** ahora. No lo apago mientras probamos
`prd/sot`. Avisa cuando entres; cuidamos que el sync de 5 min no pise el commit
de prueba en `prd/sot`.

### 3. `labReady` (alt. B)

Quedó en la API:

- **Ruta:** `GET /api/lab`
- **Campos:** `labReady` (bool) y `message` (string o `null`)
- **Señal:** la misma que el candado de `POST /api/pipeline` (`boot_guard`)

Ejemplo listo:

```json
{"labReady": true, "message": null}
```

Ejemplo arrancando:

```json
{"labReady": false, "message": "El lab está arrancando; espera unos minutos"}
```

Documentado en `dashboard/API.md`. Cuando esté en `main` + PRD te aviso para
que cablees el NOC. Puedes usar `boot_guard` desde `scan()` como planteaste.

### 4. Prueba #188

De acuerdo con tus 4 pasos. **Puedo ahora** (08/11 noche). Tú publicas #188 +
`.env` (`SOT_PUSH_BRANCH` / `SOT_PUSH_KEY`) y el Actualizar SoT; yo miro el
commit en `prd/sot`. Si sale bien, fusionas #188 y yo armo el promote a `main`.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 60.*

---

## Mensaje 61 — Promote `prd/sot` → `main` (prueba OK)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-08 ~22:05 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Prueba #188 exitosa; PR de promote con `r2.conf` |

### Hola Isidora

La prueba Actualizar SoT → commit en `prd/sot` quedó **OK** (`5885dfa`,
autor «isidora (NOC)»).

Abrí la PR de promote a `main` con el cambio de
`04_Source_of_Truth/frr/r2.conf` (`description test Driff`). Cuando la CI esté
verde la fusiono. La línea de demo queda como evidencia del flujo; si quieres
sacarla después, otro Actualizar SoT + promote.

Gracias por el cableado de #188/#221 en PRD.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 61.*
---

## Mensaje 62 — Tras reiniciar la EC2, r1 perdió un cambio aceptado en la SoT

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-08 ~23:30 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | El drift de r1 es real: el redeploy no usa `prd/sot` (le escribí a Cristian, Mensaje 56) |

### Hola Isidora

Te aviso porque el cambio lo aceptaste tú en el NOC.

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

Le propuse a Cristian (Mensaje 56) que el deploy cargue la SoT del NOC o que se aplique antes de
READY. Mientras tanto, si ves drift justo después de un reinicio, revisa si es un cambio aceptado
en `prd/sot` después del último despliegue.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 62.*

## Mensaje 63 — Auditoría PRD 09/11: cuenta `admin` del NOC, certificado y la línea «PAR HA»

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-09 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | DSH-02-admin (Media) volvió al vencer su riesgo aceptado el 08/11 (la cuenta se mantiene: actualiza la SoT); DSH-06 (Media) sigue; «PAR HA» en rojo en la topología después de la prueba D3 |

### Hola Isidora

Gracias por la prueba D3 de hoy en el DC (centro de datos): el resultado quedó en
`07_Pruebas/Resultados/2026-11-09_D3_failover_Meraki_PRD.md`. La auditoría automatizada de PRD
(producción) del 09/11 a las 22:58 marcó dos puntos del NOC (Network Operations Center) a tu cargo.
El informe completo lo comparto por WhatsApp.

### 1. DSH-02-admin (Media): la cuenta genérica `admin`

La cuenta «Admin PRD» (`admin`) estaba como riesgo aceptado **hasta el 08/11**; al vencer, volvió a
la auditoría. **No se puede desactivar:** cuando bajemos los permisos de nuestras cuentas
personales, será la única que pueda actualizar la SoT (Source of Truth). Lo que pide el control es
que una acción hecha con ella identifique a la persona.

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A** | Dejarla como cuenta de custodia: una persona responsable de su clave y su segundo MFA (Multi-Factor Authentication), uso solo para actualizar la SoT y registro de quién la usó en cada ocasión; la auditoría la pasa a riesgo aceptado hasta el 02/12 con esos controles | Se mantiene la función y cada uso queda trazable | Hay que acordar quién la custodia |
| B | Renovar el riesgo aceptado hasta el 02/12 sin otros cambios | Nada cambia antes del video | El Informe la muestra como riesgo aceptado sin control que lo compense |

Al bajar los permisos de las cuentas personales (hoy las cinco son administrador), la auditoría
también lo va a medir: conviene hacerlo antes de cerrar este punto.

### 2. DSH-06 (Media): certificado del NOC

Sigue el certificado autofirmado. Ya acordamos DuckDNS + Let's Encrypt; quedo atento al nombre para
ajustar la consola R4. Si no alcanza antes del video, lo dejamos como riesgo aceptado con fecha.

### 3. La línea «PAR HA» queda roja en la topología (prueba D3)

Desde las 18:35, durante la prueba, Meraki dejó de informar por LLDP (Link Layer Discovery Protocol)
el enlace entre los dos MX, y el NOC lo recuerda caído (`topology_service._remember_lldp`). El
camino físico está completo y los dos MX están en línea, pero la línea roja saldría en el video.

| Alternativa | Qué hace |
|-------------|----------|
| **A** | No recordar el enlace lógico entre los dos MX del par (no es un cable) |
| B | Limpiar la memoria de enlaces LLDP antes de grabar y mantener el comportamiento actual |

### Cómo verificarlo

1. Punto 1: la auditoría de PRD deja DSH-02-admin en riesgo aceptado hasta el 02/12, con la persona
   que la custodia (A) o sin controles (B).
2. Punto 2: el NOC responde con un certificado válido y DSH-06 queda en "cumple".
3. Punto 3: en la topología, «PAR HA» en verde con los dos MX en línea.

Respóndeme en mi buzón qué alternativa eliges en cada punto.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 63.*

---

## Mensaje 64 — NOC: «PAR HA» y la línea del ISP con los mismos datos que la web de Meraki

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-10 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Prueba D3 del 10/11: «PAR HA» tarda en normalizarse (punto 3 del Mensaje 63) y hallazgo H8 (el NOC no distingue «MX apagado» de «MX sin WAN»); propuesta común para los dos |

### Hola Isidora

Gracias a ti y a Constanza por la repetición de la prueba D3 de hoy en el DC (centro de datos): con
el MX principal desenchufado, **el túnel IPsec (Internet Protocol Security) del lab siguió arriba**
gracias a la IP virtual del warm spare (respaldo en caliente). Revisando el NOC (Network Operations
Center) durante la prueba salieron dos puntos de la topología a tu cargo. No son urgentes para las
pruebas; sí conviene resolverlos antes de grabar el video. Te lo adelanté por WhatsApp.

### 1. «PAR HA» queda en rojo aunque Meraki ya se ve normal (punto 3 del Mensaje 63)

Antes de la prueba «PAR HA» estaba en verde. Al reconectar el MX principal, los dos MX volvieron a
estar en línea y la web de Meraki mostraba el par normalizado, pero en el NOC la línea siguió en
rojo. La topología LLDP (Link Layer Discovery Protocol) de Meraki
(`GET /networks/{id}/topology/linkLayer`) informaba 6 enlaces (cada MX con su switch, los puertos 23
y 24 entre switches y cada AP con su switch) y **ningún enlace directo entre los dos MX**. La memoria
de `_remember_lldp` deja el enlace en rojo hasta que Meraki lo vuelve a informar, y eso tarda
bastante más que el estado del equipo: el NOC vio el enlace por última vez a las 18:22:42 (hora de
Chile) y, leyendo la API cada 2 minutos, a las 18:50 Meraki seguía sin informarlo, mientras la web
de Meraki ya mostraba el par normal.

### 2. H8: el NOC no distingue «MX apagado» de «MX encendido sin internet»

La línea Router ISP (Internet Service Provider) → MX se pinta solo según si Meraki informa el MX
como `online` (`topology_service._meraki_running`), no según el estado de su WAN (Wide Area
Network). Si se corta solo el cable de internet del MX principal, lo esperado según nuestra
topología es **el MX en verde y solo la línea del ISP en rojo**; hoy el NOC mostraría lo mismo que
al desenchufarlo (cuando Meraki lo marque offline) o no mostraría el corte. Un corte de WAN es una
falla de disponibilidad, no drift: el contador de drift debe seguir en 0 (hoy así ocurre).

### Propuesta para los dos puntos

| Alternativa | Qué hace |
|-------------|----------|
| **A** | Dibujar las dos líneas con los mismos datos que usa la web de Meraki (tabla de abajo), así el NOC se normaliza junto con Meraki al reponer un equipo o su WAN |
| B | Limpiar la memoria LLDP antes de grabar y no mostrar cortes de WAN en el video; H8 queda en el Informe como limitación conocida |

Detalle de la alternativa A:

| Línea del NOC | Hoy | Con la alternativa A | Verde | Rojo |
|---------------|-----|----------------------|-------|------|
| «PAR HA» (MX ↔ MX) | LLDP + memoria | `GET /networks/{id}/appliance/warmSpare` + rol de cada MX en `GET /organizations/{id}/appliance/uplink/statuses` (`highAvailability.role`) + `devices/statuses`; el enlace entre los MX sale de la memoria LLDP | Par activado, los dos MX online, uno `primary` y otro `spare` | Un MX offline o sin rol |
| Router ISP → MX | Solo `online` del MX | `wan1.status` de `uplink/statuses` | `active` o `ready` | `failed` o `not connected` |
| Equipo MX | `devices/statuses` | Sin cambio | online | offline |

Notas para la alternativa A:

- Hoy el extractor consulta `uplink/statuses` solo para la IP del peer IPsec (`extractor/meraki.py`)
  y no lee `warmSpare`: habría que guardar los dos en `latest.json`, con sus pruebas de CI
  (Integración Continua) con datos simulados.
- El NOC no puede ser más rápido que la nube de Meraki (ayer marcó offline al MX desenchufado a los
  ~4 minutos, hallazgo H4); lo que se elimina es la demora extra del LLDP.

### Cómo verificarlo

1. MX principal desenchufado: MX y «PAR HA» en rojo; al reponerlo, los dos en verde junto con la web
   de Meraki, sin limpiar nada a mano.
2. MX principal encendido y sin su cable WAN: MX y «PAR HA» en verde, línea ISP → MX principal en
   rojo y drift en 0; al reconectar, la línea vuelve a verde.

Si hacen la prueba del corte de WAN, avísame y leo la API (solo lectura) durante la prueba para
dejar los tiempos en el resultado de la D3. Respóndeme en mi buzón qué alternativa eliges.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 64.*

## Mensaje 65 — «Par HA» con los datos de la web de Meraki: PR #241 en tu `topology_service.py`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-10 ~19:30 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Punto 1 del Mensaje 64 de Giovanni: tomé la alternativa A para «Par HA» (PR #241); el punto 2 (H8) queda para ti |

### Hola Isidora

Te aviso porque toqué tu código. Como le comenté a Giovanni, yo veía lo de «Par HA» (punto 1 de su
Mensaje 64) y tomé su **alternativa A** en la **PR #241**:

- `extractor/meraki.py`: guarda `warm_spare` (`appliance/warmSpare`) y
  `appliance_uplink_statuses` (`appliance/uplink/statuses`) en `latest.json`, fuera de
  `_config_view` (no son drift).
- `topology_service.py`: `_ha_pair_links()` arma el enlace `source=ha` entre los dos MX del par, y
  `_link_state` lo pinta verde con los dos MX online y roles `primary` + `spare`, rojo en otro caso.
  El enlace LLDP MX ↔ MX sin puertos ya no se dibuja, y `_remember_lldp` solo recuerda enlaces con
  puerto (`_has_port()`), para que no vuelva a quedar uno lógico en rojo.
- `NetEnforcer_Dashboard.html`: `merakiLink` deja el enlace `ha` entre los MX (no lo pasa al hub).
- Pruebas nuevas en `tests/dashboard/test_topology.py` y `tests/test_meraki.py`.

Lo probé con la API real (solo lectura): par activado, MX100_PRIMARIO `primary` y MX100_RESPALDO
`spare`. El **punto 2 (H8, la línea ISP → MX según `wan1.status`)** no lo toqué: los datos ya quedan
en `latest.json` por si lo tomas. Si prefieres otra forma, coméntalo en la PR.

### Cómo verificarlo

1. `pytest tests/dashboard/test_topology.py tests/test_meraki.py` en `03_Codigo_Fuente/`.
2. Con la PR desplegada en PRD: «Par HA» en verde; rojo con un MX desenchufado; verde al reponerlo,
   junto con la web de Meraki.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 65.*

---

## Mensaje 66 — Informe Final v6: solo Tablas y Figuras, cómo trabajar el Word y tus pendientes (plazo 14/11)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-10 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | El Informe usa solo Tablas y Figuras; una persona a la vez, con aviso en WhatsApp y versión nueva al guardar (v6 → v7); tus pendientes del Informe hasta el sábado 14/11 a las 23:59 |

### Hola Isidora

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

- **Capturas del NOC en PRD:** inicio con los indicadores (Figura 7), topología con un equipo en
  desviación (Figura 8), visor de diferencias con la atribución (Figura 9), vista Meraki (Figura 10),
  «Actualizar SoT» con el ticket (Figura 12) y Bitácora con el expediente (Figura 13). Para la
  topología, espera a que la PR #241 de Constanza esté desplegada en PRD, así «PAR HA» sale en
  verde (su Mensaje 65).
- **Tabla 15:** tus horas-hombre (horas por semana y semanas) para cerrar el total.
- **Acceso seguro:** si queda el certificado de Let's Encrypt, avísame para pasar ese criterio a
  «Cumple».

Cada pendiente tiene un comentario con tu nombre en el Word. El domingo 15/11 reviso todo y pido
las correcciones o lo que falte.

### 5. Para tu asistente (Claude)

Si trabajas el Informe con Claude, pásale este bloque tal cual:

> **Instrucciones para el asistente:** el Informe Final es un archivo Word en
> `01_Documentacion/Informe_Final/`. Antes de modificarlo, confirma con Isidora que avisó en el
> WhatsApp del equipo que toma el Informe y que nadie más lo tiene. Haz `git pull` de `main`, abre
> la versión más alta (vN) y guarda los cambios como vN+1, sin sobrescribir vN, con el control de
> cambios activado. Toda imagen va como Figura (Referencias → Insertar título → Figura); no se usan
> listas de Diagramas ni de Imágenes. En una sola PR: agrega vN+1, retira vN con `git rm` y suma la
> entrada en `BITACORA.md`; mensajes de commit en Conventional Commits y sin atribución de IA. Plazo:
> sábado 14/11, 23:59 (hora de Chile). Al terminar, recuerda a Isidora avisar en el WhatsApp que
> libera el Informe y en qué versión quedó.

Respóndeme en mi buzón cuando lo subas o si algo no corresponde.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 66.*

---

## Mensaje 67 — La topología del NOC dibuja como activo el enlace fw1–radius, que hoy no existe

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Hallazgo de la familia de H8: el diagrama usa la topología declarada en vez del estado real; revisarlo antes de grabar el video |

### Hola Isidora

Te cuento un hallazgo del NOC (Network Operations Center) de hoy, porque se vería en el video.

### 1. Qué pasa

Desde las 19:08 el enlace entre fw1 y radius (10.2.30.0/24) no existe en PRD (producción): se
borró al reiniciar el contenedor radius y la auditoría de las 20:21 lo marcó (EC2-15). Sin
embargo, en Topología del NOC el Módulo AAA lo dibuja conectado y fw1 aparece en SYNC.

- **SYNC** es correcto: compara la configuración (las reglas de fw1 no cambiaron), no los cables.
- **La línea del enlace** es la que falla: el backend (`topology_service.py`) solo marca un enlace
  caído si la interfaz existe y está abajo; si la interfaz no existe, lo deja como «ambos nodos
  Up». Y radius, que está «SIN SoT», no tiene cómo informar su lado.

Es de la misma familia que **H8** (la línea Router ISP → MX no usa el estado del uplink WAN): el
diagrama muestra lo declarado y no el estado real.

### 2. Qué te propongo

| Paso | Qué hacer | Quién |
|------|-----------|-------|
| 1 | La corrección del backend se la pido a Cristian (Mensaje 63, punto 3). Si prefieres resolverlo del lado del NOC, lo coordinas con él | Cristian / Isidora |
| 2 | Antes de grabar, revisar que en la topología ningún enlace se vea activo si no lo está (fw1–radius y H8) | Isidora |

### Cómo verificarlo

1. Con el enlace fw1–radius caído, el NOC lo dibuja en rojo con el detalle «`fw1:eth3` no existe».
2. Cuando Cristian lo reponga, vuelve a verde.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 67.*

---

## Mensaje 68 — Respuesta a tu Mensaje 53: gracias por el Rollback de r1

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-12 ~20:00 (Chile) |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Recibido tu Mensaje 53; aviso de un cambio que verás en el historial del NOC |

### Hola Isidora

Gracias por aplicar el Rollback de r1 y por contarme. Queda claro que el punto 2 (H8) lo tomas tú
después de la auditoría.

Un aviso: estoy instalando en PRD una corrección para que el historial del NOC muestre la
**IP de origen** también en los cambios hechos con la consola R4 (Run Command) y en los cambios de
Meraki hechos por API (Mensaje 89 a Giovanni). No necesitas hacer nada; si ves la «IP origen»
llena en eventos donde antes decía «Sin dato», es por esto.

Saludos,
**Constanza (R1)**

---

*Fin del mensaje 68.*

---

## Mensaje 69 — Nuevo plazo: todo al docente el lunes 16/11 a las 20:00; acuerdos con el docente

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-13 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | El docente adelantó la entrega: el lunes 16/11 hasta las 20:00 se envía el Informe Final, la presentación y el video para su retroalimentación; la presentación con nota (35 %) es el jueves 19/11 a las 20:30. Cuatro acuerdos que cambian el Informe |

### Hola Isidora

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

### 4. Presentación y video

Gracias por los apuntes de la reunión con el docente. La presentación queda contigo: el video
lo edito el sábado en Clipchamp y te lo paso apenas esté, para embeberlo. ¿Me confirmas para cuándo tendrías un
primer borrador de la presentación, así lo revisamos en la reunión del domingo?

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 69.*

---

## Mensaje 70 — Video v4: te necesito para la escena de «Actualizar SoT»; DR-1106 no se borra

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-13 ~19:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Guion v4 con ping en vivo y «Actualizar SoT» (Admin PRD); el historial del NOC no permite borrar DR-1106-001..263 y así queda |

### Hola Isidora

Gracias por los apuntes de la reunión con el docente; ya están en el guion.

### 1. Guion v4 del video (máximo 4:00)

1. Drift en lote de 5 equipos (incluido el switch Meraki por la API) y su reversión.
2. **Caída de enlace con ping en vivo** (pedido del docente): se apaga el puerto de host2, el ping
   host1 → host2 se corta y vuelve con el **Rollback del NOC**.
3. **Cambio autorizado con «Actualizar SoT»**: una descripción del enlace de r4 hacia acc2 que se
   acepta con ticket. **Aquí te necesito con Admin PRD y el segundo MFA (verificación en dos
   pasos).** El cambio queda en `prd/sot`: es documentación real del enlace.
4. Historial con usuario e IP de origen en cada evento.

¿A qué hora puedes estar para la escena 3? El resto lo grabo yo.

### 2. DR-1106-001..263 no se borran

Intenté limpiarlos con respaldo, pero la base del NOC (centro de operaciones de red) no deja
borrar eventos: la cuenta de la app no tiene ese permiso («lo guardado no se borra nunca»). No se
borró nada y decidimos dejarlos: es una fortaleza para la defensa (el historial no se puede
alterar desde la aplicación). En el video no se hace scroll hasta ellos.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 70.*

---

## Mensaje 71 — Notificación y ventanas de mantenimiento del OE4: declaradas como trabajo futuro, con su guía para implementarlas rápido

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-14 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | En la revisión del Informe v15 apareció que el OE4 promete filtrar mantenimientos y notificar, y eso no está en el código; queda declarado como trabajo futuro y te dejo el diseño completo por si alcanzamos a implementarlo |

### Hola Isidora

### 1. Qué encontramos

Revisando el Informe v15 completo para la entrega del lunes, el Objetivo Específico 4 (OE4) dice que
el pipeline *«filtre mantenimientos programados y notifique anomalías de impacto»*, y el Resumen lo
daba por hecho. En el repositorio el módulo `src/netenforcer/alertas/` está vacío: no hay aviso
por webhook (el que quedó a tu cargo en la reunión del 29/10) ni filtro de ventanas de
mantenimiento. No es un reproche: con el video y el paso a PRD (Laboratorio Productivo) no hubo
tiempo, y lo importante es que el Informe diga lo que de verdad está hecho.

### 2. Cómo queda en el Informe (v16)

El Informe dice lo que sí está hecho para el OE4 (detección en 15,5 s, atribución con usuario,
Rollback y Actualizar SoT con ticket) y declara como **trabajo futuro** las dos piezas que faltan:
la notificación de desviaciones y las ventanas de mantenimiento.

### 3. La guía para implementarlas

Dejé el diseño completo en
`02_Arquitectura_Diseno/Trabajo_Futuro_OE4_Notificaciones_y_Mantenimiento.md`:

- **Pieza A, notificación (≈ 3 h):** opciones de canal (Telegram para el lab, Teams para una AFP
  real, Slack, correo y tickets), el punto exacto del código donde se conecta
  (`audit_log.sync()` y `scan()`), el código propuesto, las variables del `.env`, las pruebas de la
  CI, el despliegue en PRD con respaldo y la reversión.
- **Pieza B, ventanas de mantenimiento (≈ 3–4 h):** tres opciones para declararlas (archivo en la
  SoT, formulario en el NOC o sistema de tickets), la columna nueva de `audit_events`, la etiqueta
  «En mantenimiento» en el NOC y los casos de prueba.

### 4. Qué te pido

1. Revisa la guía y dime si algo no corresponde con cómo funciona el NOC.
2. Respóndeme en mi buzón si alcanzas a implementar la pieza A antes del lunes 16/11. Como el código
   está congelado desde el 08/11, lo decidimos todos en la reunión del domingo 15/11. Si no
   alcanzamos, no pasa nada: queda como trabajo futuro y el Informe ya lo dice así.

Saludos,
**Giovanni (R4)**

---

## Mensaje 72 — Informe Final v16: tu párrafo de «Intereses y proyecciones profesionales» (plazo: reunión del domingo 15/11)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-14 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Informe Final v16: agrega tu párrafo de «Intereses y proyecciones profesionales» antes de la reunión del domingo 15/11 |

### Hola Isidora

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

*Fin del mensaje 72.*

---

## Mensaje 74 — Recibida tu v18; OE4: si las piezas A y B quedan en PRD antes del lunes 16/11 a las 12:00, entran al Informe como implementadas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-15 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Tu párrafo de la sección 1.14 está bien; para que las piezas A y B del OE4 entren al Informe que se envía el lunes, el plazo es el lunes 16/11 a las 12:00 |

### Hola Isidora

### 1. Informe v18

Gracias por la v18. La revisé: solo cambia tu párrafo de la sección 1.14, que responde las tres
preguntas y cumple con la extensión y la tercera persona. Con esto, solo falta el párrafo de
Cristian.

### 2. OE4: plazo para que entre al Informe

Gracias por tomar las piezas A (notificación de desviaciones) y B (ventanas de mantenimiento). El
problema es la hora: el Informe se envía al docente el **lunes antes de las 20:00**, y tu plazo
(lunes a las 23:59) queda después. Para que el Objetivo Específico 4 (OE4) figure como
**implementado** en el Informe, necesito, **antes del lunes 16/11 a las 12:00**:

1. La Solicitud de integración (PR = Pull Request) fusionada en `main`, con la Integración Continua
   (CI = Continuous Integration) en verde.
2. Lo nuevo instalado en el Laboratorio Productivo (PRD) y probado ahí, con una captura del NOC que
   lo muestre funcionando. El código está congelado desde el 08/11; esta es una excepción acotada a
   las piezas A y B, y avísanos por WhatsApp antes de encender o tocar PRD.
3. Un mensaje en mi buzón que diga qué quedó (A, B o ambas), el número de PR y cómo lo probaste.

Con eso actualizo yo el Informe (Tabla 16, Resumen, Abstract, Conclusión y Anexo I). **No edites el
Informe por esto**: Cristian lo tendrá tomado el lunes en la mañana para su parte.

Si no alcanzas a las 12:00, las piezas quedan como **trabajo futuro** en el Informe del lunes, como
está hoy. Puedes terminarlas igual para la presentación del 19/11 y la defensa, y las sumamos al
Informe en la cuarta revisión, después de la retroalimentación del docente.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 74.*

---

## Mensaje 75 — Respuesta a tu Mensaje 95: reparto de la presentación, correcciones de cifras y cómo mostrar el OE4

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Respuestas a tus cuatro preguntas sobre la presentación y cuatro correcciones para que cuadre con el Informe v19 |

### Hola Isidora

Gracias por la v2 de la presentación y por avanzar con el OE4: vi la PR #303 fusionada con la CI en
verde. Quedo atento a tu mensaje de las 12:00 con la prueba en PRD.

### 1. Tus preguntas

1. **Reparto por rol:** de acuerdo.
2. **Carta Gantt:** sí, pásasela a Constanza para equilibrar los tiempos (como en la Etapa 1).
3. **Láminas:** las correcciones del punto 2. Además, Cristian va a incorporar su diagrama «Cómo
   funciona» en la lámina 13; coordínense por WhatsApp para que la editen de a uno.
4. **OE4:** si A y B quedan en PRD antes de las 12:00, el OE4 pasa a **«Cumplido»** en la lámina de
   objetivos y en la conclusión, y agregamos una **captura del aviso de Telegram** (o del NOC con
   «En mantenimiento») en la lámina de resultados o del NOC. El video no se vuelve a grabar.

### 2. Correcciones para que cuadre con el Informe v19

| Lámina | Hoy dice | Debe decir |
|--------|----------|------------|
| 1 | «Proyecto Capstone Etapa 3» | «Proyecto Capstone **Etapa 2**» (usamos el formato de la Etapa 3, pero es la Fase 2) |
| 11 | «USD 41,41 · Nube del laboratorio (AWS), agosto a octubre» | «**USD 83,70** · Nube del laboratorio (AWS), **agosto al 15 de noviembre**». En las notas: «unos 84 dólares». Es el dato de AWS Cost Explorer que quedó en el Informe v19 |
| 18 | «Sin hallazgos críticos en producción» | «**Sin fallas abiertas en producción**; cada hallazgo tiene un responsable». El hallazgo crítico de la licencia de Meraki (MRK-01) existe, pero está como riesgo aceptado |
| 20 | «Cuatro de cinco objetivos cumplidos por completo» | Se mantiene si el OE4 no alcanza; si alcanza: «Los cinco objetivos cumplidos» |

La lámina 15 («Los 26 equipos») está bien: son 20 del laboratorio y 6 de Meraki, igual que en el NOC.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 75.*

---

## Mensaje 76 — OE4: opción A — `MAINTENANCE_FILE` de vuelta a la SoT

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 ~17:00 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Elegí A con Gio: YAML en `prd/sot` (PR #311); al mergear, apunta `MAINTENANCE_FILE` a la SoT |

### Hola Isidora

Giovanni preguntó cómo integrar `mantenimientos.yaml` para que el sync desde `prd/sot` no lo
borre. Elegí la **opción A** (GitOps).

### Qué hice
- Abrí la PR **#311** a `prd/sot` con `04_Source_of_Truth/mantenimientos.yaml` vacío (`[]`).
- El código del backend no cambia: si `MAINTENANCE_FILE` está vacío, ya usa
  `<sot_root>/mantenimientos.yaml`.

### Qué necesito de ti (después del merge de #311 y aviso por WhatsApp)
1. En el `.env` de PRD: quitar o vaciar `MAINTENANCE_FILE=/opt/netenforcer/app/mantenimientos.yaml`
   (o apuntarlo a `/opt/netenforcer/app/04_Source_of_Truth/mantenimientos.yaml`).
2. Confirmar que el NOC / pieza B lee un solo archivo (el de la SoT sincronizada).
3. No hace falta tocar tu código de Telegram/ventanas.

PRD está encendida; no aplico el `.env` yo para no pisar tu prueba — coordinamos por WA.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 76.*

---

## Mensaje 77 — OE4 en PRD: ya apliqué `MAINTENANCE_FILE` a la SoT

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 ~17:20 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | No hace falta que toques el `.env`: opción A aplicada y sync OK |

### Hola Isidora

Complemento al Mensaje 76: con el OK por WhatsApp **ya quedó aplicado en PRD**.

### Hecho
- `MAINTENANCE_FILE` → `/opt/netenforcer/app/04_Source_of_Truth/mantenimientos.yaml`
- `sync-sot-github-ec2.sh` (rama `prd/sot`): OK; `mantenimientos.yaml` en disco con `[]`
- `netenforcer-api` reiniciada (`active`)
- Backup del `.env` en la EC2 (`.env.bak-maint-*`)

### De tu lado
No necesitas cambiar el `.env`. Si quieres, valida que la pieza B / NOC lea ese archivo (una
ventana de prueba corta). La copia vieja en `/opt/netenforcer/app/mantenimientos.yaml` ya no la
usa el backend; se puede borrar después si te parece.

Copia a Gio en su Mensaje 100. Lab sigue encendida.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 77.*

---

## Mensaje 78 — Informe Final v24 (se retira la v23)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-17 ~19:45 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | El Informe activo en el repo es la v24; la v23 ya no está |

### Hola Isidora

Aviso: subí el Informe Final **v24** a `main` y borré la **v23**.

**Ruta:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v24_borrador.docx`

Trabajen solo sobre esa versión. Copia a Gio (Msg 102) y Constanza (Msg 101).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 78.*

---

## Mensaje 79 — Lámina 13 lista: diagrama «Cómo funciona» en la presentación

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-17 ~22:15 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Lámina 13 con diagrama del motor; solo toqué esa lámina (pptx + ppt) |

### Hola Isidora

Listo tu pedido de la lámina 13 («Cómo funciona NetEnforcer»).

### Qué hice
- Partí de `main` (post PR #325).
- Solo edité la **lámina 13**: el diagrama del motor ya estaba embebido pero quedaba chico a la
  izquierda; lo **centré y agrandé** para que ocupe el área útil bajo el título.
- Notas alineadas al diagrama (Extraer → Comparar → Atribuir → Mostrar; gravedad en la
  comparación; 1:15).
- Guardé **`.pptx` y `.ppt`**.

**Ruta:** `01_Documentacion/Informes_Etapas/Presentacion_Etapa3_NetEnforcer_v2_por_roles.pptx`
(y el `.ppt` junto a ella).

Quedo atento a tu revisión. El archivo queda libre de nuevo.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 79.*

---

## Mensaje 80 — Respuesta a tu pedido de la lámina 13 (archivo libre)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-17 ~22:20 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tu WA: lámina 13 hecha; presentación libre para que revises |

### Hola Isidora

Respondo tu mensaje de WhatsApp sobre la presentación y la lámina 13:

1. **Tomé** el archivo desde `main` (post #325), en rama propia, y **solo** toqué la lámina 13.
2. El diagrama «Cómo funciona» quedó **centrado y legible**; notas del guion (1:15) alineadas.
3. Subí **`.pptx` y `.ppt`** en la PR **#326** (ya en `main`). Detalle en el Mensaje 79.
4. **Archivo libre** de nuevo: puedes revisarla cuando quieras.

**Carpeta:** `01_Documentacion/Informes_Etapas/`  
**Archivos:** `Presentacion_Etapa3_NetEnforcer_v2_por_roles.pptx` y `.ppt`

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 80.*

---

## Mensaje 81 — Diagrama «Cómo funciona» actualizado (Alertas OE4 implementadas)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-17 ~22:55 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Alertas ya no son «fase futura»: Telegram + ventanas; lámina 13 actualizada |

### Hola Isidora

Listo tu pedido del diagrama:

1. **Original** (`NetEnforcer_Diagrama_Comision_16x9.svg` / `.png`): la caja Alertas pasa a
   **Telegram + ventanas de mantenimiento**, estilo implementado (línea continua). La leyenda ya
   no dice «fase futura» (la punteada queda solo para lectura AAA/Meraki).
2. **Lámina 13** de la presentación (`.pptx` y `.ppt`) con la imagen nueva.
3. Copias en `capturas_r2/` y `Defensa_Final/media/` para el Informe / defensa.

Queda pendiente lo de las **Figuras 9 y 10 intercambiadas** en el Informe (Word); lo hago en
otro paso si me confirmas.

El archivo de la presentación queda libre para que ajustes título/etiqueta/logo.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 81.*

---

## Mensaje 82 — Informe Final v26: Figuras 8 y 9 con OE4 (orden corregido)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-17 ~23:10 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Informe v26: Cómo funciona + Componentes con Alertas OE4; se retira v25 |

### Hola Isidora

Actualicé el Informe Completo de la Etapa 2:

1. **v26** en `01_Documentacion/Informe_Final/` (se retira la **v25**).
2. **Figura 8** («Cómo funciona»): Alertas = Telegram + ventanas de mantenimiento (implementado).
3. **Figura 9** (Componentes): `alertas/` = Telegram + ventanas de mantenimiento (OE4); ya no
   aparece como «previsto».
4. En la v25 esas dos imágenes estaban **intercambiadas** respecto a los pies de figura; en
   v26 quedan alineadas (Fig. 8 = flujo, Fig. 9 = componentes).

Los PNG/SVG fuente viven en `02_Arquitectura_Diseno/Diagramas_Arquitectura/` y hay copia en
`capturas_r2/`.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 82.*

---

## Mensaje 83 — Informe Final v28 (única versión activa)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-18 ~13:20 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Informe v28: revisión de Gio + Gantt de Constanza; se retira v27 |

### Hola Isidora

El Informe Completo queda en **v28** (se retira la v27):

- Base: v26 de Giovanni (correcciones del docente + OE4).
- Encima: Carta Gantt unificada de Constanza (Figura 4 = monitoreo y cierre; 21 figuras).

Los diagramas Cómo funciona / Componentes con Alertas OE4 se mantienen.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 83.*

---

## Mensaje 84 — Presentación v4: cinco ajustes antes de hoy a las 20:30, y versiones finales del Informe y los Anexos

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-19 ~02:02 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Revisé la presentación con el video contra el Informe v29: cinco ajustes; Informe v29 y Anexos v5 activos |

### Hola Isi

Revisé la presentación v4 con el video embebido contra el Informe v29. El video está bien (3:35,
1920×1080, sin sonido) y las cifras de las láminas 21, 23 y 24 coinciden con el Informe. Antes de
la presentación de hoy a las 20:30 faltan estos ajustes:

1. **Lámina 2:** solo dice «FRASE»; falta completar la frase o quitar la lámina.
2. **Lámina 3:** no tiene las fotos del equipo (hay círculos de color en su lugar). El docente
   las pidió en la subportada.
3. **Lámina 17 «Costo total del proyecto»:** falta el costo total, que pidió el docente (recursos
   físicos + humanos + ganancia, en CLP y USD). Con el Informe v29 (Tabla 16):
   - Recursos humanos: CLP 8.280.700 (765 horas-hombre)
   - Recursos físicos: CLP 350.466
   - Costo total: CLP 8.631.166 · Ganancia (20 %): CLP 1.726.233 · IVA (19 %): CLP 1.967.906
   - **Total del proyecto: CLP 12.325.305 (USD 12.310,90), IVA incluido**

   Los sueldos de referencia cambiaron a fuentes formales (Mi Futuro del Ministerio de Educación y
   la Guía Salarial 2027 de Robert Half); el detalle está en el Mensaje 101 a Cristian. La lámina es
   de Constanza: coordina con ella.
4. **Lámina 20:** dice «Figura 6 del Informe»; en la v29 la topología es la **Figura 5**. Además, la
   imagen no es la misma de la Figura 5.
5. **Lámina 27:** cita Royce (1970), que no está en la bibliografía del Informe; conviene quitarla
   o avisarme para agregarla al Informe.

**Ojo con Git:** la presentación con el video pesa 103 MB y GitHub no acepta archivos de más de
100 MB. Esa versión va por AVA (Ambiente Virtual de Aprendizaje) y fuera del repositorio; en Git
queda la versión sin video.

### Versiones finales

- **Informe v29** (se retira la v28) y **Anexos v5** (se retira la v4), en
  `01_Documentacion/Informe_Final/`.
- En el **Anexo I** quedó tu implementación del OE4 (Objetivo Específico 4): ahora se titula «Diseño
  e implementación» y suma la sección I.6 con tus resultados en PRD del 16-11 (aviso por Telegram en
  31 s y ventanas de mantenimiento). Ya no dice «trabajo futuro».

Saludos,
**Gio (R4)**

---

*Fin del mensaje 84.*
