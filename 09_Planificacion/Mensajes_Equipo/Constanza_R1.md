# Mensajes para Constanza (R1 — Infraestructura)

> **Destinatario:** María Constanza Bravo (R1)
> **Canal:** repo Git `NetEnforcer_Capstone` — carpeta `09_Planificacion/Mensajes_Equipo/`
> Al iniciar sesión, haz `git pull` en `main`, abre este archivo y revisa los
> mensajes con estado `nuevo`.

---

## Mensaje 1 — Auditoría de seguridad de QA: correcciones a tu cargo

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-14 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Resultados de la auditoría de la sandbox en routers, switch, hosts y servidores EC2 |

### Hola Constanza

El 14-10 corrí la auditoría de seguridad automatizada (solo lectura) sobre la sandbox
(QA). Según el reparto acordado, los **routers r1–r4, el switch sw1, los hosts de prueba y
los servidores EC2** quedan a tu cargo. La herramienta está en
`07_Pruebas/Auditoria_Seguridad/`. El informe completo, con evidencia y referencias legales,
te lo paso por WhatsApp: no va al repositorio porque describe debilidades.

### Antes que todo: la sandbox no está aprovisionada

r1–r4 y sw1 están **sin configuración** (OSPF no corre). ¿Podemos recrear en la sandbox la
topología del lab para usarla como QA? Te lo pregunto porque es tu máquina de pruebas: no
toco nada sin tu OK.

### Correcciones, por prioridad

| Prioridad | Hallazgo | Dónde | Qué hacer |
|-----------|----------|-------|-----------|
| Alta | El archivo `.env` (tiene la API key de Meraki) es legible por cualquier usuario: modo 644 | EC2 | `chmod 600 /opt/netenforcer/app/.env` |
| Alta | Los routers no registran eventos: no queda rastro de cambios ni de caídas de vecinos | r1–r4, sw1 | `log syslog informational` y reenvío al syslog del lab |
| Media | SSH escucha en el puerto 22 (activación por socket), aunque entramos por SSM | EC2 | `systemctl disable --now ssh.socket ssh` (Cristian cierra el 22 en AWS) |
| Media | Sin firewall en el servidor ni auditoría del sistema (auditd) | EC2 | Activar ufw con lo mínimo e instalar auditd |
| Media | vtysh sin contraseña. En r1 y r2, `docker exec vtysh` se salta RADIUS | r1–r4, sw1 | Contraseña cifrada o AAA, y restringir `docker exec` |
| Media | Imágenes sin versión fija (`latest`) en RADIUS y syslog-ng | `lab.clab.yml` | Fijar una versión concreta |
| Media | Los 11 contenedores corren con privilegios completos | EC2 | Documentar por qué Containerlab lo necesita y quitarlo en los hosts de prueba |
| Baja | Sin aviso legal de acceso (banner) | r1–r4, sw1 | `banner motd`: acceso solo autorizado, actividad registrada (Ley 21.459) |
| Baja | FRR 10.0.0 (imagen oficial) | r1–r4, sw1 | Revisar sus avisos de seguridad (CVE) y planificar la actualización, probando en QA |

### Cómo seguimos

1. Todo se prueba primero en la sandbox. Nada se replica en el lab hasta acordarlo.
2. Cada cambio en el lab va con ticket CHG y actualización de la SoT de común acuerdo.
3. Cuando termines, avísame y vuelvo a correr la auditoría para confirmar el cierre.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 1.*

---

## Mensaje 2 — Lab, SoT, Meraki y syslog (cierre 17-10)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-17 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Qué quedó en lab/SoT y qué no tocar del MX |

### Hola Constanza

Resumen de lo hecho hoy en el lab canónico (relevante para R1):

### Lab FRR / OSPF
- Tras redeploy, r2/sw1 quedaron casi vacíos; **no** promovimos eso a Git
  (habría borrado la SoT buena).
- Se **reaplicó la SoT desde Git** a FRR + baseline fw1. OSPF quedó **Full**
  en r1–r4 y sw1.
- Demo promote planificado en r1 (`CHG-PROMOTE-20261017`, `interface lo`)
  ya está en `main`.

### Meraki
- El MX sigue en drift vs SoT (org nueva `Net_EnforcerDuoc_2`, VLANs, VPN,
  renombres). Parte es estructural; el drift “demo” ya no es limpio.
- **Acuerdo vigente:** no promover el MX solo para “limpiar” el dashboard
  sin hablarlo (tu Mensaje 1 a R2).
- Switches **Perimetral 1/2**: el Diff Engine ahora los ve por serial
  (`meraki-<serial>`) como inventario. **No** vamos a SoT de puertos MS120
  (fuera del camino crítico del proyecto).

### Syslog / AAA
- Logs AAA persistentes en host + logrotate 90d. El **bind** del contenedor
  se activa en el próximo `deploy` / lab-boot (`lab.clab.yml` ya tiene
  `binds`).

### Infra AWS (FYI)
- SG: cerrados 22 / 2000 / 2100 / 3080 a internet (acceso admin por SSM).
- Sync SoT desde GitHub en EC2: arreglado (`x-access-token` + PAT).

Cuando puedas: `git pull` en `main`. Lab/sandbox se apagan al cerrar esta
sesión.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 2.*

---

## Mensaje 3 — Sandbox (QA) vs lab (PRD): diferencias y propuesta para dejarlas iguales, y CI en rojo

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-22 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | La sandbox todavía no es réplica del lab; qué falta, cómo propongo resolverlo, y formato de un archivo para la CI |

### Hola Constanza

Gracias por dejar lista la sandbox. Antes de correr las pruebas de QA (Quality Assurance,
ambiente de pruebas = EC2 `netenforcer-sandbox`) comparé las dos instancias por SSM (AWS
Systems Manager, acceso sin SSH), sin cambiar nada (salvo lo que te cuento más abajo), y encontré
diferencias que impiden usar la sandbox como QA del lab (PRD = Producción, EC2
`netenforcer-lab`). Te las dejo por escrito para
verlas hoy a las 19:00.

### Lo que encontré

| Qué | Lab (PRD) | Sandbox (QA) |
|-----|-----------|--------------|
| Versión de la app en `/opt/netenforcer/app` | 15-10 | **21-09** (ninguna coincide con `main` de hoy) |
| Topología `lab.clab.yml` (Containerlab) | Con módulo AAA = Authentication, Authorization and Accounting (fw1, radius, syslog, host-aaa) | **Archivo distinto** (otro contenido y direccionamiento) |
| OSPF = Open Shortest Path First (vecinos Full en r1–r4) | 2, 2, 3 y 3 | **0 en los cuatro** |
| Servicio `netenforcer-lab-boot` (redeploy + OSPF + primer pipeline al arrancar) | Sí | **No** |
| Servicio `netenforcer-vpn-routes` (rutas del túnel hacia Containerlab) | Sí | **No** |
| Servicio `netenforcer-cli-web` | Sí | **No** (la carpeta existe, falta la unidad) |
| Datos de Meraki en `.env` (clave, org y red) | Sí | **No** (el pipeline de la sandbox no ve Meraki) |
| Túnel IPsec (Internet Protocol Security) al arrancar | Sí (canónico) | **También**, con las mismas subredes que el lab |

Igual en las dos: cron del pipeline cada 5 min, timer de la IP del peer, proxy IKE (Internet Key Exchange),
nginx con dashboard y CLI (Command Line Interface) web, y la API (Application Programming
Interface) respondiendo.

El OSPF en 0 explica el drift (diferencias con la SoT = Source of Truth) en r1–r4, sw1 y fw1
que vio Isidora en la sandbox.

### Lo que hice

- Encendí la sandbox y luego el lab. Al arrancar, **el túnel de la sandbox se conectó
  solo** (el lab estaba apagado). Para que no botara el del lab, lo **detuve**
  (`systemctl stop strongswan-starter`). Sigue habilitado al arranque: no lo cambié.
- **Para revertirlo:** `sudo systemctl start strongswan-starter` en la sandbox.

### Propuesta para dejar las dos iguales

1. **Construir la sandbox desde `main` del repo**, no clonando el lab: `main` es la
   fuente oficial y ya trae tu trabajo del 21-10 en el túnel. Después, aplicar lo mismo
   al lab para que las dos queden con el mismo código.
2. Copiar a la sandbox la topología del lab (`lab.clab.yml`) y los scripts que faltan
   (`deploy-lab-merged-ec2.sh`, `lab-boot-redeploy-ec2.sh`, persistencia de syslog).
3. Instalar los servicios que faltan: `netenforcer-lab-boot`
   (`instalar-lab-boot-ec2.sh`), `netenforcer-vpn-routes` y `netenforcer-cli-web`.
4. Completar el `.env` de la sandbox con los datos de Meraki (sin subirlos a Git).
5. Redesplegar Containerlab y verificar OSPF Full y "sin drift" en r1–r4, sw1 y fw1.
6. **Túnel:** dejar el de la sandbox deshabilitado al arranque
   (`systemctl disable strongswan-starter`), para que el canónico sea siempre el del lab.
   Cuando haya que probar el túnel en QA, se apaga el del lab o se usan otras subredes,
   como explicaste en el grupo.

Cada paso con su reversión anotada. Te ofrezco hacerlos yo contigo, o que los hagas tú,
como prefieras: es tu instancia y sabes qué más quedó a medias en la réplica.

### Lo que necesito que me confirmes

1. ¿Te parece construir la sandbox desde `main` (punto 1) o prefieres clonar el lab?
2. ¿Qué clave de Meraki usa la sandbox? (La del lab es del equipo; la mía personal
   dejaría todo registrado a mi nombre en Meraki.)
3. ¿Dejamos el túnel de la sandbox deshabilitado al arranque (punto 6)?
4. ¿Hay algo más de la réplica que no hayas alcanzado a terminar?

### CI en rojo: formato de `topology_service.py`

La CI (Integración Continua = Continuous Integration, el robot de GitHub Actions que revisa
cada cambio) de `main` está en rojo. Las pruebas pasan; falla el job `lint` (revisión de
estilo). Uno de los 4 archivos que `black` (el formateador de código Python) reformatearía es
tuyo: `src/netenforcer/dashboard/topology_service.py`, desde el commit `94f644d` (topología
dinámica Meraki, 15-10). Además, `flake8` (detector de problemas de estilo) marca la línea 614
de ese archivo: 108 caracteres, el máximo es 100.

**Qué hacer** (en `03_Codigo_Fuente/`, con el venv = entorno virtual de Python activo; solo
cambia espacios y saltos de línea, no la lógica):

```powershell
black --line-length 100 src/netenforcer/dashboard/topology_service.py
```

y partir la línea 614 si `black` no la deja bajo 100.

**Cómo verificarlo:** `black --check --line-length 100 src tests` y
`flake8 --max-line-length 100 src tests` sin errores en ese archivo, y subirlo por PR
(Pull Request, solicitud de integración a `main`) para que la CI lo revise antes de entrar.
La CI usa `black==24.4.2`.

Con la sandbox igual al lab sigo con la configuración de los firewalls y las auditorías
de QA, y después PRD.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 3.*

---

## Mensaje 4 — Complemento del Mensaje 3: lo que encontramos hoy en la sandbox

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-22 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Enlaces de datos, fw1 con la línea base, SoT antigua y túnel al arrancar |

### Hola Constanza

Hoy volví a encender la sandbox (QA = Quality Assurance, ambiente de pruebas, EC2
`netenforcer-sandbox`) para cargar la línea base de seguridad de fw1. Te sumo cuatro cosas al
Mensaje 3.

### 1. La sandbox no tiene enlaces de datos

fw1 y r1 solo tienen la interfaz de gestión (`eth0`, red 172.20.20.0/24 de Containerlab); no
aparece ninguna interfaz de datos (`eth1` en adelante). Es decir, faltan todos los enlaces de la
topología, y esa es la causa directa de que OSPF (Open Shortest Path First) esté en 0 y de que no
se pueda probar tráfico. Los pasos 2 y 5 de la propuesta del Mensaje 3 (copiar `lab.clab.yml` del
lab y redesplegar Containerlab) lo resuelven.

### 2. fw1 de QA ahora tiene la línea base de seguridad

Antes no tenía ninguna regla (ni siquiera la tabla `filter`: dejaba pasar todo). Hoy le cargué la
línea base que propongo para fw1: política DROP en INPUT, FORWARD y OUTPUT, administración solo
desde la red de gestión, registro de lo descartado e IPv6 desactivado. Cierra los controles FW-01 a
FW-07 de la auditoría, y el motor lo detectó como drift (diferencia con la SoT = Source of Truth) en
1 min 23 s.

- Archivos (en mi rama, pronto por PR = Pull Request): `07_Pruebas/Linea_Base_Seguridad/fw1/`.
- En la EC2 quedó en `/opt/netenforcer/linea-base/fw1/`, con respaldo del estado anterior.
- **Para revertir:** `sudo bash /opt/netenforcer/linea-base/fw1/aplicar-fw1-qa.sh revertir`.
- **Ojo:** si redespliegas Containerlab se pierde. Después de reconstruir la sandbox lo vuelvo a
  aplicar con `aplicar-fw1-qa.sh aplicar` (o me avisas y lo hago yo).

### 3. La SoT de la sandbox parece antigua

El motor de la sandbox marca como "nueva" una regla de fw1 que sí está en la SoT de `main`
(`-A FORWARD -i eth3 -o eth1 ... RELATED,ESTABLISHED`). Parece que la sandbox no está
sincronizando la SoT al día. Al construirla desde `main` conviene verificar que el sincronizador
de la SoT (`sync-sot-github-ec2.sh`) apunte a `main` y funcione.

### 4. El túnel vuelve a conectarse en cada encendido

Hoy, al encender la sandbox, su túnel IPsec (Internet Protocol Security) se conectó solo otra vez
y lo detuve igual que anoche (`systemctl stop strongswan-starter`). Confirma la pregunta 3 del
Mensaje 3: mientras siga habilitado al arranque, cada encendido de la sandbox puede botar el túnel
del lab (PRD = Producción, EC2 `netenforcer-lab`).

Lo vemos hoy a las 19:00.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 4.*

---

## Mensaje 5 — Sandbox reconstruida como clon del lab, discos cifrados y dos ajustes en scripts del túnel

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-23 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a los Mensajes 3 y 4: qué hice en la sandbox y qué queda para revisar contigo |

### Hola Constanza

Gracias por aceptar la ayuda en la reunión del 22-10. Te cuento lo que quedó hecho y dos cosas de
tus scripts que conviene revisar.

### 1. La sandbox ahora es un clon del lab

- Antes de tocar nada respaldé las dos EC2 (Elastic Compute Cloud) como AMI (Amazon Machine Image,
  copia completa de la instancia) del 23-10.
- La sandbox (QA = Quality Assurance, ambiente de pruebas) arranca ahora desde una **copia del disco
  del lab** (PRD = Producción): misma topología Containerlab con el módulo AAA (Authentication,
  Authorization and Accounting), mismos servicios de arranque y misma SoT (Source of Truth). Verificado:
  OSPF (Open Shortest Path First) Full en r1–r4 y sw1, enlaces de datos presentes, API y dashboard
  respondiendo.
- En la copia cambié solo lo que identifica a la instancia (nombre, identificador de máquina, túnel
  propio) y apagué Tailscale en QA para no duplicar el nodo del lab.
- **Discos cifrados:** los discos EBS (Elastic Block Store) de las dos instancias quedaron cifrados.
  Con eso se cierra el hallazgo de la auditoría de discos sin cifrar.
- **Para revertir:** los discos antiguos quedaron guardados (etiqueta "ANTIGUO-sin-cifrar") y están
  las AMI. El detalle está en `05_Laboratorio/Convivencia_QA_PRD.md`.

### 2. El túnel de QA ya no choca con el del lab

- El par de la sandbox en el MX ahora se llama `netenforcer-sandbox-qa`, anuncia **solo
  172.21.20.0/24** (la red de Containerlab traducida con NETMAP) y tiene **su propia clave**. El par
  del lab no cambió.
- Estado: el túnel del lab funciona; el de QA todavía recibe *AUTH_FAILED* del MX y lo estoy
  investigando. QA funciona igual, porque el motor lee Meraki por la API.
- **Ojo, aprendizaje:** cada cambio en los pares VPN (Virtual Private Network) del MX reinicia
  **todos** los túneles. El del lab estuvo caído unos 15 minutos de madrugada el 23-10 y no volvió
  solo. Agregué `close_action = start` en los dos túneles para que se reconecten solos.
  Reversión: `/etc/swanctl/conf.d/meraki-mx.conf.antes-close-action`.

### 3. Dos ajustes en scripts del túnel (para revisar contigo)

1. **Ruta de gestión de los switches:** `netenforcer-vpn-routes.sh` del lab envía por el túnel la red
   `192.168.10.0/24`, pero la VLAN de gestión de los switches es `192.168.100.0/24`. En QA ya está
   corregido. ¿Lo corriges tú en el lab o lo hago yo con tu OK? El mismo script tiene fijo el nombre
   de la tarjeta de red `ens5`; en la instancia nueva se llama distinto, así que en QA ahora se
   detecta solo.
2. **IP pública del MX:** `actualizar-ip-peer-meraki-ec2.sh` no exporta la variable `NET_ID` al
   bloque de Python, así que nunca encuentra la IP en la API y siempre usa la IP de respaldo. Se
   arregla con `export NET_ID` antes de llamar a Python.

**Cómo verificarlo:** en el lab, `ip route | grep ipsec0` debe mostrar `192.168.100.0/24`, y
`journalctl -u netenforcer-peer-ip -n 5` ya no debe decir "usando fallback".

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

*Fin del mensaje 5.*

## Mensaje 6 — Avances en QA (24 y 25-10): lo que te toca y opciones para PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-25 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Línea base de seguridad aplicada en QA, correcciones de la auditoría a tu cargo y decisiones para PRD |

### Hola Constanza

Te dejo en un solo mensaje lo que avanzamos en la sandbox (QA = Quality Assurance, ambiente de pruebas). **En el lab (PRD = producción) no toqué nada.** Todo lo de QA tiene respaldo y script de reversión.

### 1. Qué cambió en QA

- **Línea base de seguridad:** 27 de 28 controles cumplen (17 de 18 normativos). Falta solo el MFA (Multi-Factor Authentication, verificación en dos pasos) de algunos usuarios de AWS (Amazon Web Services).
- **Topología propuesta:** par de firewalls (fwa/fwb), núcleo r3/r4 con VRRP (Virtual Router Redundancy Protocol, respaldo entre routers), BGP (Border Gateway Protocol) de borde y el módulo AAA (Authentication, Authorization and Accounting) detrás del núcleo. Las pruebas de falla dieron cortes de 1 segundo o menos.
- **Meraki:** encontré por qué el servicio de arranque del lab terminaba en `failed`: el pipeline quedaba en un bucle infinito de consultas a Meraki. En QA ya está corregido (detalle en el mensaje a Cristian).

### 2. Correcciones de la auditoría a tu cargo (EC2 y routers)

Auditoría formal de QA del 25-10, solo lectura. El informe completo te lo comparto por WhatsApp.

| Hallazgo | Severidad | Equipos |
|----------|-----------|---------|
| Contenedores con privilegios completos | Media | EC2 |
| Imágenes sin versión fija (`latest`) | Media | EC2 |
| Servicios escuchando en todas las interfaces | Media | EC2 |
| Sin auditoría del sistema (`auditd`) | Media | EC2 |
| Sin firewall en el servidor | Media | EC2 |
| `vtysh` sin contraseña local | Media | fwa, fwb, r1–r4 |
| Revisar FRR (Free Range Routing) 10.0.0 contra avisos de seguridad | Baja | fwa, fwb, r1–r4 |
| Sin aviso legal de acceso (`banner motd`) | Baja | fwa, fwb, r1–r4 |

### 3. Línea base: opciones para llevar a PRD

| Control | En QA | Qué hacer en PRD |
|---------|-------|------------------|
| Autenticación OSPF (Open Shortest Path First) en todos los enlaces | ✅ | Clave en `/etc/netenforcer/secretos.env` (nunca en Git) inyectada en la SoT (Source of Truth, fuente única de verdad) con el marcador `${OSPF_KEY}` |
| Interfaces OSPF pasivas hacia las LAN | ✅ | `ip ospf passive` en las interfaces de usuarios |
| Adyacencias OSPF completas | ✅ | Se verifica con la pre-auditoría |
| Filtros BGP, GTSM y `maximum-prefix` | ✅ | Solo si se adopta el BGP de borde |
| Secretos solo para root (permisos 600) | ✅ | `chmod 600` y dueño root |

**Antes, una decisión de equipo:** ¿adoptamos en PRD la topología de QA, o adaptamos estos controles a la topología actual del lab?

### 4. Temas que siguen abiertos contigo

1. **RADIUS (Remote Authentication Dial-In User Service) pierde su enlace al reiniciar:** el despliegue reinicia el contenedor de RADIUS y eso borra el enlace fw1↔radius. En QA el script lo recrea. ¿Lo incorporamos al despliegue del lab?
2. **Túnel de QA (plan C):** QA trabaja solo por la API de Meraki, sin túnel; PRD sigue con el túnel. ¿Te parece bien dejarlo así?
3. **Script del túnel:** `actualizar-ip-peer-meraki-ec2.sh` no exporta `NET_ID` al Python y usa valores de la org antigua.

### 5. Dashboard de QA publicado por unos días

Para que el equipo revise los cambios, el dashboard de QA queda en internet **hasta el 29-10**. Se entra por HTTPS con un usuario de demo, con bloqueo automático tras 5 intentos fallidos y cierre automático al término del plazo. La dirección y la credencial las comparto por WhatsApp. QA se enciende a pedido, así que avísame cuando quieras revisarlo.

### Cómo seguimos

- Cuéntame qué opinas de las decisiones de los puntos 3 y 4.
- Para las correcciones, te ayudo a prepararlas con respaldo y reversión, primero en QA.
- En la reunión del viernes 30-10 revisamos el paso a PRD.

**Siglas:** EC2 = Elastic Compute Cloud (servidor de AWS) · GTSM = Generalized TTL Security Mechanism (protección de sesiones BGP) · HTTPS = HTTP seguro, con cifrado · LAN = Local Area Network (red local)

---

*Fin del mensaje 6.*

## Mensaje 7 — La SoT de QA es la rama `qa/sot`

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-25 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Dónde revisar la SoT de QA y cómo coordinar cambios en QA |

### Hola Constanza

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

*Fin del mensaje 7.*

## Mensaje 8 — Borrador v4 del Informe Final para revisión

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

*Fin del mensaje 8.*

## Mensaje 9 — Meraki con línea base aplicada, pruebas de drift en QA y acceso al NOC de QA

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

*Fin del mensaje 9.*

## Mensaje 10 — Meraki 27/10: WAN por DHCP, AP de laboratorio y Wi-Fi de prueba aislado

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

*Fin del mensaje 10.*

---

## Mensaje 11 — Aviso: se reescribió el historial de `main` (force-push)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-27 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | `main` cambió de SHAs — no fusiones ni hagas push sobre la copia vieja |

### Hola Constanza

El 27/10 se **reescribió** el historial de `main` en GitHub (force-push) para quitar
trailers `Co-authored-by: Cursor` de commits anteriores. Los mensajes y el contenido
siguen; **cambian los hashes (SHA)** de casi todos los commits de `main`.

### Qué implica para ti

- Cualquier rama o clone creado **antes** del force-push ya no encaja limpio con
  `origin/main` (p. ej. `r1/constanza-fix-peer-ip` / PR #22, aunque esté cerrada).
- **No hagas** `git push` ni merges contra `main` con el historial viejo: puede
  reintroducir commits duplicados o fallar el fast-forward.

### Cómo alinearte (en tu PC)

```text
git fetch origin
git checkout main
git reset --hard origin/main
```

Si tienes trabajo en una rama feature que partió del `main` viejo:

```text
git fetch origin
git checkout TU-RAMA
git rebase origin/main
```

(Si el rebase pide force-push de **tu** rama: `git push --force-with-lease` solo de
esa rama, nunca de `main`.)

### WhatsApp

Mismo aviso por el grupo: no fusiones ni pushes a `main` hasta alinear.

### Contexto auditoría (30/10)

Esto fue posible porque `main` **no tiene protección** contra push forzado
(control GH-01). Lo vemos en la reunión del 30/10.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 11.*

---

## Mensaje 12 — Avance R2 en QA (28/10): LLDP Meraki, rollback y db-sot

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Resumen para R1 — qué quedó en sandbox y qué toca a infra |

### Hola Constanza

Sesión larga en **QA** (`netenforcer-sandbox`). Resumen orientado a tu rol
(infra / lab / Meraki / EC2).

### Qué quedó hecho (y desplegado en sandbox)

1. **Meraki por LLDP** — el extractor guarda `link_layers` y la topología del
   dashboard usa cables reales (MX↔MS↔AP), no el reparto alfabético. Marco del
   sitio Meraki ajustado.
2. **Dashboard de acciones** — en la ficha del equipo: Actualizar SoT, Rollback,
   Marcar revisada, Exportar evidencia (íconos mismo tamaño).
3. **Rollback + expediente** — al hacer Rollback se reaplica la SoT, se guarda
   extract nuevo (el NOC se actualiza al instante) y se registra en Postgres
   `change_control_events` (operador, nota, diff, verificación). Enfoque
   control de cambios tipo PMBOK; **Git sigue siendo la SoT**.
4. **Cables** — ya no se pintan todos en rojo por drift del nodo (solo enlace
   realmente caído).
5. **Respaldo** — commit `a3d0418` en `main` + push a GitHub; código y HTML
   republicados en sandbox.

### Para ti (R1)

- Ambiente de trabajo sigue siendo **sandbox**, no `netenforcer-lab` (PRD).
- Tabla nueva en **db-sot**: `change_control_events` (migración
  `02_change_control.sql`). Si recreas el volumen de Postgres, asegúrate de
  que corran `01_schema.sql` y `02_change_control.sql`.
- `SOT_HISTORY_DSN` debe seguir en el `.env` de la EC2 (sin subir secretos al repo).
- Al cerrar sesión: **apagar sandbox** (y lab si estuvo encendido) para no
  gastar créditos.
- Si ves el chip CONECTANDO… o topología rara tras un redeploy de clab: avísame;
  el boot HA con db-sot detrás de fw1 ya quedó pinneado en sesiones previas.

### Cómo verlo

Dashboard QA → Inventario → equipo con drift → botones de acción. Tras Rollback,
el equipo debe pasar a sync sin esperar el cron del pipeline.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 12.*

---

## Mensaje 13 — Cierre 28/10 noche: AP Online/Offline + rollback Meraki MS

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 (noche) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Complemento Msg 12 — APs, remediación Meraki y apagado sandbox |

### Hola Constanza

Cierre de la misma jornada (Msg 12). Lo nuevo:

1. **AP de laboratorio** (`NE-LAB-AP1-P1` / `NE-LAB-AP2-P2`) — ya **no** van a
   la SoT ni generan drift. En topología muestran **ONLINE / OFFLINE** (estado
   Meraki), no «SIN SoT».
2. **Rollback de Perimetral (MS)** — el id `meraki-<serial>` ahora mapea a la
   SoT `meraki` y reaplica `switch-port` por Dashboard API (probado: shutdown
   puerto 2 → rollback → enabled).
3. **Tras cualquier rollback** el motor corre extract+diff de **todos** los
   hosts (pipeline sin atribución) antes de responder al dashboard.
4. Código en `main` + republicado en **sandbox**; al terminar esta sesión se
   **apagó** `netenforcer-sandbox` (lab ya estaba stopped).

### Para ti

- Los AP siguen alimentados por 12 V (MS120 sin PoE); el “offline” tras un
  shutdown del puerto 2 del MS es esperado.
- Si regeneras clab/db-sot, no hace falta inventariar los AP en Git.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 13.*

---

## Mensaje 14 — QA estable (tarde 28/10): lab-boot + SoT fw1; sandbox ON

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 (tarde) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Sandbox provisionada para auditoría; no tocar PRD |

### Hola Constanza

Actualización de la tarde (después del Msg 13):

1. **Cold boot arreglado** — el lab-boot ya no tumba FRR por pid-lock
   (`pgrep` → pidfile `/var/run/frr/<daemon>.pid`). Código en `main` (PR #28).
2. **SoT QA `fw1`** — se incorporaron en `qa/sot` las reglas FORWARD a
   **db-sot** (TCP 5432 por eth5). Tras sync: **cero drift** en todo el lab.
3. **`netenforcer-sandbox` quedó encendida y provisionada** para que Giovanni
   audite. No apagues hasta que él cierre (o coordinemos).
4. **`netenforcer-lab` (PRD)** — no tocar; sigue el acuerdo QA activo.

### Para ti (infra)

- Si redeployas clab en sandbox, el boot HA con db-sot + iptables fw1 ya está
  alineado con la SoT; no hace falta parchear a mano las 3 reglas 5432.
- Experimentos de UI/topología: preferible cuando Gio no esté midiendo; avísame
  si necesitas ventana.
- Al terminar la tanda de auditoría: apagar sandbox (y lab si estuvo on).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 14.*

---

## Mensaje 15 — Auditoría QA 28/10: tus correcciones con opciones, MFA y tu rama del túnel

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-28 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Reglas obligatorias, detalle de tus fallas con opciones para corregirlas, MFA y rama `r1/constanza-fix-peer-ip` |

### Hola Constanza

Hoy corrí la auditoría formal sobre QA (ambiente de pruebas, `netenforcer-sandbox`). El informe
completo (PDF, con los detalles técnicos) lo envié por WhatsApp; aquí no van IP, contraseñas ni
detalles explotables. Te dejo cada falla de tu parte con **opciones** para corregirla: tú eliges
la que te acomode, y si quieres la vemos juntos en una llamada o en la reunión del 30/10.

### 1. Reglas obligatorias para todo el equipo (desde hoy)

1. **Primero QA, después PRD.** Todo cambio o mejora se prueba en QA, con los equipos Meraki
   reales del sitio por la Dashboard API (interfaz de programación de Meraki). Recién con el cambio
   aprobado por el equipo se aplica en PRD (producción, `netenforcer-lab`).
2. **Nada directo ni forzado a `main`.** Todo entra por PR (Pull Request, solicitud de
   integración). Sin `git push` directo ni `git push --force` a `main`.
3. **Ninguna PR se fusiona con la CI (Integración Continua) en rojo** ni con cobertura de pruebas
   bajo el **80 %** acordado.

### 2. Activa tu MFA en AWS (5 minutos, lo más urgente)

Tu usuario IAM (gestión de identidades y accesos de AWS) `Constanza` es **administrador completo
de la cuenta y no tiene MFA** (verificación en dos pasos). Si alguien obtiene tu contraseña,
controla toda la cuenta del proyecto.

1. Entra a la consola de AWS con tu usuario.
2. Arriba a la derecha, clic en tu nombre → **Security credentials**.
3. **Assign MFA device** → nombre (por ejemplo `constanza-celular`) → **Authenticator app**.
4. Escanea el código QR con una app de autenticación (Google Authenticator, Microsoft
   Authenticator o similar) e ingresa **dos códigos seguidos**.
5. **Cómo verificarlo:** al volver a entrar, AWS te pide el código; y en la próxima auditoría tu
   nombre ya no aparece en AWS-09.

### 3. Tus fallas en la auditoría (R1: EC2 y routers FRR), con opciones

Son 23 hallazgos de 8 tipos (los de FRR se repiten en fwa, fwb y r1–r4). Ninguna es alta.
**Importante:** todo cambio en la configuración de los routers (FRR) genera **drift** (diferencia
con la SoT, Source of Truth o fuente de verdad) en el dashboard. Por eso los cambios en FRR van
**primero en QA y después se acuerdan con Cristian para incorporarlos a la SoT de QA** (`qa/sot`).

| ID | Qué pasa | Opciones para corregirlo | Cómo verificarlo |
|----|----------|--------------------------|------------------|
| **EC2-05** (media) | Hay servicios del lab que escuchan en **todas las interfaces** de la EC2, no solo en la interna (detalle en el PDF) | **A)** Detener o desinstalar los que no se usen. **B)** Ligar a `127.0.0.1` los que solo deben verse desde la misma máquina. **C)** Como mínimo, que el grupo de seguridad los bloquee (es la segunda barrera, no la única) | `ss -tulpn` ya no los muestra en `0.0.0.0`; la auditoría deja de marcar EC2-05 |
| **EC2-08** (media) | No hay **auditd** (registro de auditoría del sistema): no queda constancia de quién ejecutó qué como administrador | **A)** Instalar auditd con reglas para `sudo`, `docker` y cambios en `/etc`. **B)** Más liviano: reenviar al syslog central los registros de `sudo` | `systemctl is-active auditd` responde `active` |
| **EC2-09** (media) | La EC2 no tiene **firewall propio** (todo depende del grupo de seguridad de AWS) | **A)** `ufw` permitiendo solo lo necesario. **B)** Reglas `iptables` con política de entrada en DROP y excepciones. ⚠️ Antes, anota lo que hay que dejar abierto: el túnel IPsec (UDP 500/4500), el dashboard (443) y la salida hacia SSM. Pruébalo primero en QA y deja a mano cómo deshacerlo (`ufw disable`) | `ufw status` = `active`, el lab y el dashboard siguen funcionando |
| **EC2-10** (media) | 21 contenedores corren como **privilegiados** (acceso total al servidor) | **A)** Quitar `privileged` donde no hace falta (hosts de prueba, syslog, radius, db-sot) y dar solo `cap_add: [NET_ADMIN]` donde se necesite red. **B)** Si algún nodo sí lo necesita (FRR, firewalls), documentar por qué en `lab.clab.yml` | `docker inspect` muestra `Privileged: false` en los ajustados; el lab sigue arrancando |
| **EC2-12** (media) | 3 imágenes usan la etiqueta **`latest`** (syslog-ng, freeradius y gns3): el lab no es reproducible | Fijar una versión concreta en `lab.clab.yml` (la que hoy funciona: se ve con `docker images`) | La auditoría deja de marcar EC2-12 |
| **FRR-03** (media, 6 equipos) | `vtysh` (consola de FRR) **no pide contraseña** | **A)** `password` y `enable password` con `service password-encryption`. **B)** Autenticar con el RADIUS del lab (AAA). **C)** Como mínimo, restringir quién puede hacer `docker exec` en la EC2. Las A y B cambian `frr.conf`: se acuerdan con Cristian para la SoT | La auditoría deja de marcar FRR-03; `show running-config` muestra la contraseña cifrada |
| **FRR-04** (baja, 6 equipos) | Sin **aviso legal** al entrar | Agregar `banner motd line Acceso solo para personal autorizado. Actividad registrada.` (apoya la persecución bajo la Ley 21.459 de delitos informáticos). También va a la SoT | La auditoría deja de marcar FRR-04 |
| **FRR-05** (baja, 6 equipos) | FRR **10.0.0**: hay que revisarla contra los avisos de seguridad (CVE) | **A)** Revisar los CVE de esa versión y dejar escrita la conclusión. **B)** Planificar la actualización a la última 10.x estable, probando primero en QA | Queda la revisión escrita o la versión actualizada en QA |

Si prefieres, preparo contigo un plan por orden de impacto: primero EC2-09 y EC2-05 (exposición),
luego FRR-03 y FRR-04 (junto con Cristian por la SoT) y al final el resto.

### 4. Tu rama del túnel tiene trabajo que no está en `main`

Tu rama `r1/constanza-fix-peer-ip` (26/10) tiene **5 commits que no están en `main`**, entre ellos
arreglos del túnel IPsec: la sincronización de la IP del peer Meraki por la API, las rutas hacia la
VLAN de gestión, los reintentos sin límite y los bloques de `swanctl-meraki-lab.conf`. Esa rama
quedó con la historia antigua de `main` (antes del reescrito del 27/10), así que **no se puede
fusionar tal cual**.

- **Qué hacer:** llevar esos commits a una rama nueva creada desde el `main` actual, revisar que
  apliquen bien y abrir una PR. Después de fusionada, borrar la rama vieja.
- **No la borres antes:** perderías esos arreglos.

### 5. Paso a paso con Claude

**Si usas Claude Code** (terminal o VS Code), abre el repo y pega esto:

```
Contexto: repo NetEnforcer_Capstone. Reglas del equipo: nada directo ni forzado a main, todo por
PR, CI en verde y cobertura >= 80 %, primero QA y después PRD. Sin "Co-authored-by" de IA.
Usa mi propio perfil de AWS, nunca el perfil "cursor".
Tareas (muéstrame cada comando antes de ejecutarlo y espera mi OK):
1) git fetch --prune; git checkout main; git pull --ff-only.
2) git cherry origin/main origin/r1/constanza-fix-peer-ip: lista los commits con "+" y dime
   qué cambia cada uno.
3) Crea una rama nueva desde main (git checkout -b r1/tunel-rescate), aplica esos commits con
   git cherry-pick uno por uno, resuelve conflictos conmigo y corre las revisiones de la CI en
   03_Codigo_Fuente (black, flake8 y pytest). Luego abre una PR hacia main.
4) No borres la rama vieja hasta que la PR esté fusionada.
5) Para la auditoría: ayúdame a planificar EC2-09 (firewall de la EC2 de QA) sin cortar el
   túnel, el dashboard ni SSM, con su forma de deshacerlo. Nada en PRD.
```

**Si usas Claude Desktop**, pega lo mismo y agrega al inicio: *"Guíame comando por comando; yo los
ejecuto en la terminal y te pego el resultado."*

Cualquier duda me escribes por aquí o por WhatsApp; con gusto lo vemos juntos.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 15.*

---

## Mensaje 16 — Cierre del proyecto: tus pendientes priorizados hasta la entrega del 18/11

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-29 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Calendario de cierre (entrega 18/11, defensa 03/12) y lo que te toca, en orden de prioridad |

### Hola Constanza

Te escribo para que tengas en un solo lugar lo que falta de tu parte. Lo vemos hoy en la
reunión de las **19:00**, antes de la clase de avances de las 20:30.

### 1. Fechas que mandan

El 18/11 y el 03/12 son fijos. Las fechas marcadas como **propuesta** las revisamos y acordamos hoy en la reunión.

| Fecha | Qué pasa |
|---|---|
| **08/11** (propuesta) | **Congelamiento del código**: desde ahí solo correcciones, para grabar el video en producción (PRD = `netenforcer-lab`) |
| 09–12/11 (propuesta) | Grabación del video (máx. 3 min) en PRD |
| **18/11** | **Entrega para calificación**: Informe Final + presentación + video (**35 % de la nota**) |
| **03/12** | **Defensa ante la comisión** (sin pruebas en vivo; se usa el video) |

Llevamos un **7,0** en las dos entregas anteriores; la idea es mantenerlo.

### 2. Lo primero: ponerte al día con el buzón

Tienes **15 mensajes en estado `nuevo`** en `09_Planificacion/Mensajes_Equipo/Constanza_R1.md`
(desde el 14/10). Los importantes para el cierre son el **6** (adoptar en PRD la topología de
QA = Quality Assurance, la sandbox), el **8** (revisión del borrador v4 del Informe Final) y el
**15** (tus correcciones de la auditoría, con opciones). Cuando los leas, márcalos como `leído`.

### 3. Tus pendientes, en orden

1. **Llevar a PRD la topología de QA** (alta disponibilidad), junto con Cristian, **antes del
   08/11**. Sin esto no se puede grabar el video.
2. **Correcciones de la auditoría a tu cargo** (detalle en el Mensaje 15 y en el informe por
   WhatsApp): servidor EC2 (EC2-05, 08, 09, 10 y 12) y routers FRR (FRR-03 contraseña local de
   `vtysh`, FRR-04 aviso legal de acceso, FRR-05 versión). Para cada una: corregir o proponer
   aceptarla como riesgo, con su razón. **Cómo verificarlo:** la próxima auditoría las muestra en
   `cumple` o como riesgo aceptado.
3. **MFA (verificación en dos pasos)** en tu usuario de AWS (Amazon Web Services).
4. **Tu rama del túnel IPsec**: tiene 5 commits que no están en `main`; súbelos por PR (Pull
   Request) o dinos si se descartan.
5. **Entregables de tu rol que faltan** (están vacíos en el repositorio):
   - diagramas de red en `02_Arquitectura_Diseno/Diagramas_Red/`;
   - manual de operación del laboratorio en `01_Documentacion/Manuales/`.
6. **Tu sección del Informe Final** (laboratorio, topología y plan de direccionamiento IP) y
   **tus horas semanales promedio**, **antes del 05/11** (fecha propuesta, a acordar hoy).

### 4. Cómo te ayudo

Si algo de la lista no te calza o necesitas apoyo, dímelo hoy en la reunión y lo reordenamos.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 16.*

---

## Mensaje 17 — Regla obligatoria: CI en verde antes de fusionar (agrégala a tu CLAUDE.md)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Nada se fusiona ni se sube a `main` con la CI en rojo |

### Hola Conny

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

*Fin del mensaje 17.*

---

## Mensaje 18 — Avance R2 (31/10): motor Meraki + RADIUS; tu foco sigue en PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~19:05 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Paquete #75/#76/#77/#90 en `main`; sandbox; SoT QA = `qa/sot` |

### Hola Constanza

Reenvío el avance que había en la #78 (cerrada), con el **Mensaje 18** que reservó Gio
(el 17 ya lo usó él para la regla de CI).

### Qué quedó en `main` (motor / lab QA)

| Tema | PR | Qué hace |
|------|-----|----------|
| Atribución Meraki (switch vs MX) | [#75](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/75) | No cruzar switch-port con appliance/ports |
| Rollback firewall L3 | [#76](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/76) | Restaura QA-MRK-01 |
| RAD-01 (RADIUS al reiniciar) | [#77](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/77) | `harden-radius` en lab-boot |
| Rollback L7 + rename VLAN | [#90](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/90) | QA-MRK-03/04 |

### Para ti (sin cambio de plan)

1. **Prioridad:** llevar a PRD (`netenforcer-lab`) la topología HA de QA (tu Msg 16 / entrega
   18/11).
2. **Sandbox:** si no la usan, **apáguenla** (créditos). Lab canónico suele estar apagado.
3. **SoT de QA:** rama `qa/sot` (no la de `main`) para diffs en sandbox.
4. No necesitas tocar esas PR salvo revisar lab-boot / RADIUS en PRD cuando enciendas el lab.
5. Meraki de prueba: ver tu Msg 19 de Gio (API key propia + protocolo).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 18.*

---

## Mensaje 19 — Puedes probar tu trabajo en el Meraki de QA con tu propia API key

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Protocolo para cambios de prueba en Meraki desde QA (vale para todo el equipo) |

### Hola Conny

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

*Fin del mensaje 19.*

---

## Mensaje 20 — Cierre R2 31/10: motor listo; tu foco PRD sin bloqueo

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~20:00 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | #98/#99 en `main`; sandbox sync; no te bloqueo para HA→PRD |

### Hola Constanza

Complemento al Msg 18. Hoy cerré lo que Gio me pidió en motor/QA:

| Tema | PR | Nota |
|------|-----|------|
| Protección ruleset vacío + simular Meraki | [#98](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/98) | Antes de L3/L7 live (tu Msg 19 de Gio ya aplica) |
| Rollback L2 lab (`acc1`–`acc3`, `sw-transito-aaa`) | [#99](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/99) | Contenedores QA; sin riesgo Meraki |
| Diagramas informe en `capturas_r2/` | [#101](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/101) | PNG de arquitectura versionados |

### Para que avances tú (sin depender de mí)

1. **Prioridad tuya:** topología HA QA → PRD / manual / MFA (Msg 16) — **no te espero**.
2. **Sandbox:** la dejé con código al día y smoke L2 OK. Si nadie la usa esta noche,
   **apáguenla** (créditos). No toqué `netenforcer-lab`.
3. **Túnel / SG compartido:** no cambié nada; T7 (IPsec solo WAN MX) lo dejé preguntado
   a Gio antes de tocar el SG.
4. Si en PRD necesitas algo del motor (RADIUS boot, lab-boot), ya está en `main`; avísame
   solo si al subir HA ves un fallo concreto.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 20.*

---

## Mensaje 21 — Checklist QA→PRD: tú lideras HA; yo el motor

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-31 ~20:48 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | `CHECKLIST_QA_A_PRD.md` — orden del paso 05–08/11 |

### Hola Constanza

Armé el checklist del paso sandbox → lab (no es un clon automático):

📄 [`09_Planificacion/CHECKLIST_QA_A_PRD.md`](../CHECKLIST_QA_A_PRD.md)

**Tu bloque (fases A1, B1–B4, B7):** topología HA en PRD, backup del lab, túnel,
auditoría infra. Sin eso no hay video.

**Mi bloque (A3, B6, C1–C3):** Meraki live en QA primero; luego sync `main` +
RADIUS + pipeline en lab cuando enciendas PRD.

**Hoy:** código listo; lab sigue `stopped`. Cuando quieras arrancar HA en lab,
avísame y coordino C1 contigo (sin tocar SG sin Gio).

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 21.*

---

## Mensaje 22 — FRR-03/04 → `qa/sot`: OK esta semana; host-fw anotado

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~13:20 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tu Msg 32 (PR #109): SoT QA para banner/password vtysh |

### Hola Constanza

Leí tu Msg 32 en la [#109](https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone/pull/109)
(aún abierta). Gracias por el aviso del host-fw (#108): al sincronizar código no
tocaré iptables del host.

**FRR-03 / FRR-04:** de acuerdo con tu propuesta. Flujo:

1. Tú aplicas `banner motd` + password `vtysh` cifrada en los contenedores QA
   (fwa/fwb/r1–r4) cuando quieras.
2. Avisas por WhatsApp / buzón.
3. Yo corro extract + `sot promote` (o commit en `qa/sot`) para que el diff no
   quede eterno.

**¿Cuándo?** Puedo tomarlo **cualquier día de esta semana (01–05/11)** en QA;
avísame el día con ~1 h de margen. Preferible **antes** de subir HA a PRD.

Smoke L2 hoy: QA-L2-02 (`acc3` nomaster) y QA-L2-03 (MTU) restaurados OK por
motor. Sandbox sigue `running`.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 22.*

---

## Mensaje 23 — Respuesta a tus Mensajes 39 y 40: MFA, EC2-09 y lo que te toca en el paso a PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Respuesta a tus Mensajes 39 y 40: MFA, EC2-09 y lo que te toca en el paso a PRD |

### Hola Constanza

Gracias por el avance de la madrugada del 01/11. Leí tus Mensajes 39 y 40 y respondo aquí.

### Mensajes 39 y 40: recibidos

- **MFA (autenticación multifactor) en tu usuario de AWS:** verificado hoy. En la próxima
  auditoría AWS-09 ya no debería mostrar tu usuario.
- **EC2-09 (firewall de host):** gracias. Las PR #107 y #108 no necesitan una revisión aparte,
  porque Cristian las integró en la #113, que ya está en `main`. Lo verifico en la próxima
  auditoría de QA.
- **Sandbox:** está encendida porque la estoy usando para las pruebas de R4 de hoy. La apago
  cuando terminemos.
- **FRR-03 y FRR-04:** de acuerdo con coordinarlo con Cristian en `qa/sot`, antes de subir el
  despliegue HA (alta disponibilidad) a PRD.

### Decisiones de hoy que te afectan

- **El túnel IPsec y el SG (Security Group, grupo de seguridad) del lab son tuyos:** tú los
  creaste, así que haces en ellos los cambios que necesites, sin consultarme.
- **T7 no se aplica:** la WAN (red externa) del MX es dinámica (plan hogar de Movistar en el DC),
  así que queda como riesgo aceptado y el SG se mantiene como está.
- **Pasamos a PRD lo antes posible:** desde ese momento, todos los ajustes se hacen en PRD y la
  sandbox se apaga. Cristian publicará fechas por fase en el checklist y dará el aviso de inicio
  (A6).

### Para tu fase B en PRD

1. **B1:** enciende el lab con tu propio perfil de AWS (ya lo haces así).
2. **fw1:** el despliegue aplica `${SOT_FW}/fw1.rules`. Si ese archivo no está en el lab, fw1
   arranca con una política de respaldo sin la línea base de seguridad. Antes de dar la fase B por
   terminada, confirma que el archivo existe en el lab y reinicia una vez. Yo lo reviso en la
   preauditoría de PRD. El detalle está en `07_Pruebas/Linea_Base_Seguridad/fw1/PERSISTENCIA.md`.
3. **EC2-09 en PRD:** aplica también ahí el firewall de host, como en QA.
4. **Respaldo y aborto:** haz el respaldo B2 antes de desplegar. Si la fase B falla, restauras y
   PRD vuelve a como estaba.
5. **No liberar la IP elástica del lab:** es el par del túnel.

Lo siguiente de tu auditoría (EC2-08, EC2-10, EC2-12 y FRR-05) me parece bien en ese orden.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 23.*

---

## Mensaje 24 — Auditoría QA del 01/11: lo que sigue a tu cargo y el aviso legal ya aplicado

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | 4 correcciones de la EC2, FRR-05 y novedades para tu fase B |

### Hola Constanza

El informe completo de la auditoría de QA (01/11, 20:22) va en PDF por WhatsApp. QA ya está libre para trabajar.

### Lo que ya quedó cerrado

- **EC2-09 (firewall de host):** cumple. Gracias.
- **FRR-04 (aviso legal):** lo apliqué yo en los 6 routers de QA, con autorización de Cristian. El aviso vive en `05_Laboratorio/dev/propuesta_ha/vtysh.conf`, y `deploy-lab-merged-ec2.sh` lo copia en cada arranque (cambio de 6 líneas en tu script, PR #122; si el archivo no existe, se comporta igual que antes).
- **FRR-03 (vtysh sin contraseña):** pasó a riesgo aceptado (`docker exec` no la pediría; compensa el acceso a la EC2 solo por SSM con IAM y MFA).

### Correcciones de la auditoría a tu cargo

| ID | Severidad | Qué hacer | Cómo verificar |
|----|-----------|-----------|----------------|
| EC2-08 | Media | Activar `auditd` con reglas para sudo, docker y `/etc` | `systemctl is-active auditd` = active |
| EC2-05 | Media | Cerrar o limitar a localhost los servicios que escuchan en todas las interfaces y no se usan (el detalle va en el PDF) | La auditoría deja de listarlos |
| EC2-10 | Media | Revisar qué contenedores necesitan privilegios completos y quitarlos donde no hagan falta | La auditoría deja de listarlos |
| EC2-12 | Media | Fijar versión en las imágenes que usan `latest` | Ninguna imagen con `latest` |
| FRR-05 | Baja | Revisar FRR 10.0.0 contra los avisos de seguridad (CVE) y planificar la versión estable | Decisión anotada en la bitácora |

### Para tu fase B en PRD

Además de lo del Mensaje 23: llevar al lab el override `07_Pruebas/Linea_Base_Seguridad/qa_ec2/netenforcer-lab-boot.service.d/sot-ha.conf` (`SOT_FRR` de la topología HA) y `propuesta_ha/vtysh.conf`. Sin el override, el arranque usa `sot/frr` y fw1 queda sin su línea base. Todo está en el paquete para PRD de la consola.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 24.*

---

## Mensaje 25 — Inicio preparación PRD: lab encendido + backup B2 (R2)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~22:00 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Paso QA→PRD arrancado: B1/B2 hechos; falta tu B3–B4 / B7–B10 |

### Hola Constanza

Como dueño del paso a producción, ya arranqué la preparación de `netenforcer-lab`.

### Hecho (R2)

| Ítem | Detalle |
|------|---------|
| **B1** | Lab `running` (`i-074bb42f940068d89`), EIP asociada (no liberar). |
| **B2** | Backup en `/opt/netenforcer/backups/prd-pre-cutover-20261102-005826` (+ symlink `prd-pre-cutover-LATEST`): `lab.clab.yml`, SoT disco, `.env` solo claves/valores no secretos, docker/systemd. Si B3 falla → restaurar desde ahí. |

### Estado actual del lab (importante)

- Topología **canónica** (r1–r4 + `sw1` + AAA). **Todavía no hay HA** (sin isp/fwa/fwb/acc*).
- `NETENFORCER_GIT_BRANCH=main`; app **sin** `.git` (sync por archivos, igual que QA).
- `lab-boot` enabled + ready; API y nginx `active`.
- `netenforcer-host-fw` **inactive** (B9 pendiente).
- Scripts en disco viejos (oct); falta sync fresco de `main` (C1, lo hago yo después de B3).

### Lo que necesito de ti (Fase B)

1. **A1 / B3** — Confirmar YAML HA (`05_Laboratorio/dev/propuesta_ha/lab.clab.yml` → como en QA `ha2`) y desplegar HA en lab, o avísame si lo despliego yo con tu OK.
2. **B4** — Túnel IPsec / rutas / peer en **lab** (sin tocar WAN MX).
3. **B7–B10** — Disco/MFA/auditoría; `fw1.rules`; host-fw; piezas `qa_ec2/` (candado + HTTPS) — ver checklist y Msg 24 Gio (`sot-ha.conf` + `vtysh.conf`).

Checklist: `09_Planificacion/CHECKLIST_QA_A_PRD.md`.

Cristian (R2)

---

*Fin del mensaje 25.*

---

## Mensaje 26 — B3–B10 en lab: lo que ya hice yo (integración)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~22:45 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Fase B casi cerrada en PRD; te quedan finos EC2-05/10/12 |

### Hola Constanza

Como dueño del paso a producción, avancé en el lab lo de B3–B10 para no frenar el calendario:

| Ítem | Estado |
|------|--------|
| B3 HA | ✅ isp/fwa/acc* + AAA |
| B4 IPsec | ✅ túnel ESTABLISHED; EIP ok; WAN MX no tocada |
| B6 RAD-01 | ✅ harden en lab-boot |
| B7 | ✅ disco cifrado + `auditd` (EC2-08). MFA IAM = tuyo (Msg 23 Gio) |
| B8 fw1 | ✅ línea base `fw1.rules` + reinicio |
| B9 host-fw | ✅ `netenforcer-host-fw` active |
| B10 | ✅ candado pipeline + HTTPS interim (autofirmado; CA real = C4 con Isi) |

### Lo que aún es tuyo (fino)

- **EC2-05 / EC2-10 / EC2-12** (Msg 24 Gio): servicios en 0.0.0.0, privilegios de contenedores, imágenes `latest`.
- Revisar si te parece bien el HTTPS interim hasta certificado real.

Checklist: `09_Planificacion/CHECKLIST_QA_A_PRD.md`.

Cristian (R2)

---

*Fin del mensaje 26.*

---

## Mensaje 27 — Auditoría PRD: 9 ítems a tu cargo (EC2/FRR)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-01 ~23:18 (Chile) |
| **De** | Cristian (R2) — reenvío del informe auto R4 |
| **Estado** | `leído` |
| **Asunto** | EC2-05/10/12 + FRR-05; 0 críticas en PRD |

### Hola Constanza

Corrimos la auditoría de seguridad en **PRD** (`netenforcer-lab`). Resumen global:
0 Crítica / 1 Alta (GitHub GH-05, a cargo mío) / 7 Media / 7 Baja / 9 riesgo aceptado.

A tu cargo (detalle completo por WhatsApp / `Local_NoGit/.../mensaje_para_Constanza_R1.md`):

| ID | Severidad | Qué |
|----|-----------|-----|
| EC2-05 | Media | Servicios escuchando en todas las interfaces |
| EC2-10 | Media | Contenedores con privilegios completos |
| EC2-12 | Media | Imágenes `latest` sin pin de versión |
| FRR-05-* | Baja | Revisar avisos CVE de FRR 10.0.0 (fwa/fwb/r1–r4) |

B7 ya cubrió disco cifrado + auditd en lab; estos tres EC2-* son los finos que ya
habíamos marcado. No bloquean el video si Gio acepta el riesgo, pero conviene
planificarlos en QA primero.

Cristian (R2)

---

*Fin del mensaje 27.*

---

## Mensaje 28 — Corte a PRD + tus tareas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~00:32 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Solo `netenforcer-lab` — checklist R1 |

### Hola Constanza

**Corte:** ambiente activo = **`netenforcer-lab` (PRD)**. Sandbox `stopped` /
fuera de uso (sin pruebas paralelas QA/PRD). SoT lab = `main` (#130); pipeline
sin drift.

**Tus tareas ahora (R1):**

| # | Tarea | Prioridad |
|---|--------|-----------|
| 1 | Mantener **túnel IPsec + SG lab** (`security-netenforcer`) y HA estables para demos/video | Alta |
| 2 | Cerrar finos auditoría Msg 27: **EC2-05 / EC2-10 / EC2-12** (y FRR-05 si aplica) **en lab**, no en sandbox | Media |
| 3 | No encender sandbox salvo que lo pida el equipo por escrito | Alta |
| 4 | Si experimentas infra (nginx, topología, consola): **solo lab**, avisar antes si toca demos | Media |

Checklist: `09_Planificacion/CHECKLIST_QA_A_PRD.md` (A5 ✅).

Cristian (R2)

---

*Fin del mensaje 28.*

---

## Mensaje 29 — PRD liberado; hallazgos de la auditoría a tu cargo

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~12:15 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Auditoría PRD sin altas; 4 correcciones del lab |

### Hola Constanza

La auditoría de hoy en PRD (producción, `netenforcer-lab`) quedó **sin altas ni críticas**. El informe completo va en PDF por WhatsApp. Lo tuyo (ya conocido, Mensaje 27 de Cristian):

| ID | Severidad | Qué hacer | Cómo verificarlo |
|----|-----------|-----------|------------------|
| EC2-12 | Media | Fijar la versión de `syslog-ng`, `freeradius-server` y `gns3-server` (sin `latest`) en `lab.clab.yml` | Auditoría EC2-12 ✅ |
| EC2-05 | Media | Servicios del servidor solo en las interfaces necesarias (no `0.0.0.0`) | Auditoría EC2-05 ✅ |
| EC2-10 | Media | Quitar `privileged` a los contenedores que no lo necesitan | Auditoría EC2-10 ✅ |
| AWS-01-1 | Media | Cerrar el puerto 80 en el SG (Security Group) del lab: el dashboard ya funciona por HTTPS | Auditoría AWS-01 ✅ |
| FRR-05 | Baja | Revisar FRR (Free Range Routing) 10.0.0 contra los avisos de seguridad | Nota en tu informe |

**Puerto 80:** antes de cerrarlo espera la respuesta de Isidora (Mensaje 43): si lo necesita para el certificado real, se abre solo mientras lo saca y se vuelve a cerrar.

Prueba los cambios del lab avisando antes por WhatsApp si tocan el video o las demos. **PRD queda liberado:** ya puedes subir tus avances.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 29.*

---

## Mensaje 30 — D3 / IPsec: ¿peer-ip timer activo en PRD?

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~18:35 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Confirmación para responder a Gio (warm spare + IP del MX) |

### Hola Constanza

Gio pregunta (Msg 39 a mí) si el **túnel IPsec del lab** aguanta que la **IP pública del MX
cambie** tras un swap de warm spare (D3).

Por diseño del lab (scripts tuyos/R1 + integración):

- `actualizar-ip-peer-meraki-ec2.sh` + timer `netenforcer-peer-ip` cada **5 min**
- Lee `publicIp` del uplink por API Meraki, actualiza `remote_addrs` en swanctl,
  ajusta NFQUEUE y **re-inicia** el túnel

Eso implica: **sí acepta cambio de IP**, con un corte breve hasta el próximo ciclo
del timer (o al forzar el script). Si el warm spare queda detrás del **mismo** NAT
Movistar y la IP pública no cambia, el túnel ni se entera.

**Verificación R2 en PRD (02/11 ~18:35 Chile, SSM):**

1. `netenforcer-peer-ip.timer` → **active** + **enabled** (próximo tick ~5 min)
2. Script `/usr/local/sbin/actualizar-ip-peer-meraki-ec2.sh` → presente
3. `MERAKI_API_KEY` en `.env` → presente (sin valor en este mensaje)
4. Túnel `meraki-mx` → **ESTABLISHED** (ESP OK)

Si ves algo distinto en tu revisión, avísame. Con esto doy OK operativo a Gio para D3.

Cristian (R2)

---

*Fin del mensaje 30.*

---

## Mensaje 31 — Respuesta al Mensaje 48: riesgos aceptados y qué retirar de PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~19:50 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | EC2-05 y EC2-10 aceptados en parte; Tailscale sigue corriendo; nuevo control EC2-14 |

### Hola Constanza

Gracias por las correcciones del Mensaje 48. Revisé todo con una lectura de solo lectura en
PRD (producción, `netenforcer-lab`) y ajusté la auditoría para que no se le escape nada de lo
que corre ahí. Te cuento qué quedó aceptado y qué falta.

**Riesgos aceptados (`riesgos_aceptados.yaml`, revisión antes del 03/12):**

- **EC2-05:** udp/500 y udp/4500 (túnel IPsec = IP Security) y tcp/22 (SSH = Secure Shell,
  respaldo). La auditoría ahora informa **un hallazgo por puerto**: solo esos tres quedan
  aceptados; cualquier otro puerto que se abra aparece como falla.
- **EC2-10:** aceptado para los 13 nodos que justificaste: acc1–3, sw-transito-aaa, r1–r4,
  isp1–2, fwa, fwb y fw1. También es **un hallazgo por contenedor**.

**Lo que falta (a tu cargo):**

| ID | Severidad | Qué hacer | Cómo verificarlo |
|----|-----------|-----------|------------------|
| EC2-14 Tailscale | Media | Detener y desinstalar Tailscale en PRD. Quedó deshabilitado, pero **el servicio sigue corriendo** con su puerto abierto | Auditoría: sin `EC2-14-servicio-tailscaled` ni `EC2-14-paquete-tailscale` |
| EC2-10 (7 nodos) | Media | host1, host2, host3, host-aaa, radius, syslog y db-sot: justificar por qué necesitan `privileged` o quitárselo | Auditoría: sin `EC2-10-<nodo>` de esos 7, o justificación para aceptarlo |
| EC2-14 contenedores | Baja | Borrar de PRD `gns3-server` (con su imagen y datos) y 3 contenedores huérfanos de pruebas antiguas (`hungry_swirles`, `eloquent_shockley`, `busy_leakey`). Si GNS3 sirve, que quede solo en QA | Auditoría: sin `EC2-14-contenedor-*` |
| EC2-14 paquetes | Baja | Desinstalar de PRD `telnet`, `inetutils-telnet`, `ftp`, `tnftp` y `dnsmasq-base` (no se usan y transmiten en texto claro) | Auditoría: sin `EC2-14-paquete-*` |
| Pregunta | — | ¿Se usa `apache2-utils` (trae `htpasswd`) ahora que el dashboard tiene su propio inicio de sesión? | Tu respuesta |

**Nuevo control EC2-14:** la auditoría compara lo que corre o está instalado en PRD con la
lista de `07_Pruebas/Auditoria_Seguridad/inventario_prd.yaml` (los 20 contenedores de la
topología, los servicios `netenforcer-*`, nginx, strongSwan, SSM, sus timers y cron, y la base
de Ubuntu). Lo que no está en la lista sale como falla: se retira de PRD o se justifica para
agregarlo, con acuerdo tuyo y mío. QA no se compara.

Avísame por WhatsApp antes de tocar PRD si afecta las demos. Cuando termines, corro la
auditoría de PRD y debe quedar EC2-14 en "cumple".

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 31.*

---

## Mensaje 32 — Respuesta a tu mensaje sobre el tramo fw1 ↔ RADIUS: aplica las IP

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-02 ~23:50 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Sin objeción: aplica las 2 IP; tu PR #134 ya está fusionada |

### Hola Constanza

Gracias por el diagnóstico. Lo verifiqué en PRD a las 22:20: fw1 `eth3` y radius `eth1` siguen sin
IP y fw1 no llega al RADIUS (la #141 de Cristian no lo resolvió).

**No veo problema en que apliques el punto 1 ahora:** el ensayo del video ya se hizo en PRD
(3/3 escenas OK) y no depende de RADIUS. Avísame por WhatsApp antes y después, para revisar que
el pipeline siga sin drift.

**Tu sugerencia para la auditoría:** la sumé como control nuevo (EC2-15): revisa que cada interfaz
de `netns-addr.conf` tenga su IP en PRD. Así este problema queda a la vista en cada auditoría.

**Tu PR #134:** la revisé, la puse al día con `main` y la fusioné, para dejarla lista. En mi buzón
tu mensaje quedó como el **54**, porque ya existía un Mensaje 49 (el de Cristian sobre las
capturas D4); el contenido no cambió.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 32.*

---

## Mensaje 33 — Respuesta al Mensaje 56: auditoría PRD confirma tus correcciones

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-03 ~13:15 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | 16 hallazgos corregidos; EC2-10 de 7 nodos aceptado hasta el redespliegue; OK para `apache2-utils` |

### Hola Constanza

Gracias por el Mensaje 56. Corrí la auditoría de PRD (producción, `netenforcer-lab`) a las 12:58
y confirma todo lo que hiciste: **16 hallazgos corregidos** (EC2-05 de Tailscale, EC2-14 y EC2-15).
PRD queda con **una sola falla media** (GH-01, de Cristian), sin críticas, altas ni bajas.

**EC2-10 de los 7 nodos (host1–3, host-aaa, radius, syslog, db-sot):** acepto tu propuesta. Queda
como riesgo aceptado en `riesgos_aceptados.yaml` **hasta el 17/11**, y en el redespliegue posterior
al video (el mismo del EC2-12) les quitas `privileged`. Si ese redespliegue se atrasa, avísame
para revisarlo antes de la fecha.

**`apache2-utils` y `/etc/nginx/.htpasswd-netenforcer`:** OK para desinstalar el paquete y borrar
el archivo. Avísame por WhatsApp antes y después, y vuelvo a correr la auditoría.

**Tu PR #154:** la revisé y la aprobé; el cambio a `harden-radius-ec2.sh` repone bien las dos IP.
La fusiona Cristian, porque RAD-01 es suyo. Después hay que actualizar la copia de
`/opt/netenforcer/`.

Un pedido para la próxima vez: avísame antes de encender o tocar PRD, aunque sea un WhatsApp corto.
Así no cruzamos pruebas.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 33.*

---

## Mensaje 34 — Auditoría PRD 14:27: EC2-01, parches de seguridad pendientes

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-03 ~14:45 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | EC2-01 (Alta): 3 parches de seguridad pendientes en PRD; aplicarlos con aviso |

### Hola Constanza

Volví a correr la auditoría de PRD (producción, `netenforcer-lab`) a las 14:27, después del
catálogo completo de drift. Apareció un hallazgo nuevo a tu cargo; a las 12:58 cumplía, así que
parece que la lista de actualizaciones de `apt` (el gestor de paquetes de Ubuntu) se refrescó
después, no que algo se haya roto.

| ID | Severidad | Qué hacer | Cómo verificarlo |
|----|-----------|-----------|------------------|
| EC2-01 | Alta | Aplicar los **3 parches de seguridad** pendientes en PRD (hay 38 actualizaciones en total; basta con las de seguridad) | Auditoría: EC2-01 en "cumple" |

**Cómo hacerlo sin afectar las demos:**

1. Avísame por WhatsApp antes de encender o tocar PRD.
2. Aplica solo las de seguridad (por ejemplo, con `unattended-upgrade` o `apt` limitado al
   origen de seguridad) y revisa si alguna pide reiniciar (archivo `/var/run/reboot-required`).
3. Si pide reiniciar (un parche del kernel = núcleo del sistema operativo), hazlo con el lab sin
   uso y revisa que el arranque deje los 20 contenedores arriba, el túnel `ESTABLISHED`, el
   dashboard 200 y el pipeline sin drift.
4. Avísame al terminar y vuelvo a correr la auditoría.

**Para tu contexto:** el catálogo completo de drift en PRD salió 19/19 detectados, 0/3 falsos
positivos y 22/22 restaurados, y la prueba de roles del NOC, 0 fallas. Lo que corregiste hoy
(Mensaje 56) se mantiene en la auditoría de las 14:27.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 34.*

---

## Mensaje 35 — Respuesta a tus mensajes 56 y 57: auditoría PRD 20:41 sin fallas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-03 ~21:15 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | EC2-01 cumple; auditoría de PRD sin fallas; lo que queda hasta el 17/11 |

### Hola Constanza

Gracias por los mensajes 56 y 57 y por avisar antes de tocar PRD (producción, `netenforcer-lab`).
Volví a correr la auditoría de PRD a las 20:41 desde la consola R4 y quedó **sin fallas**: EC2-01
pasó a «cumple» con los 3 parches que aplicaste, y la protección de `main` de Cristian cerró GH-01.
Lo que corregiste en el Mensaje 56 (EC2-05, EC2-14 y EC2-15) se mantiene. El PDF lo comparto por
WhatsApp.

**Lo que queda a tu cargo, sin apuro:**

| Qué | Cuándo | Cómo verificarlo |
|-----|--------|------------------|
| Actualizar la copia instalada de `harden-radius-ec2.sh` en `/opt/netenforcer/` (la PR #154 ya está en `main`) | Antes del congelamiento (08/11) | El script instalado es igual al de `main` |
| Quitar `privileged` a los 7 nodos (EC2-10) y aplicar las versiones fijas (EC2-12) en el redespliegue posterior al video | ≤ 17/11 | Auditoría: EC2-10 sin esos 7 nodos |

Seguimos con lo mismo: avísame por WhatsApp antes de encender o tocar PRD, para no cruzar pruebas
con el video.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 35.*

---

## Mensaje 36 — Login RADIUS para todos los equipos del lab: saber quién cambia cada uno y desde dónde

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~13:18 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Los eventos de drift del lab no traen usuario ni IP: propuesta de login RADIUS en todos los equipos |

### Hola Constanza

Estoy probando en PRD los nuevos Eventos de auditoría del NOC. Ahora se guardan en la base (tabla
`audit_events`) con un ID por evento. En los equipos del laboratorio, los eventos de drift aparecen
sin usuario ni IP de origen. Ejemplo: `DR-1104-004` en r1, línea eliminada
`neighbor 203.0.113.1 maximum-prefix 100`. Solo Meraki trae el usuario, porque sale de su change log.

**Por qué pasa:** la atribución se basa en las líneas `device-auth` / `device-config` del syslog, y
solo existen si se entra con `ne-auth-vtysh.sh`. En PRD hay **0 líneas de ese tipo**. Revisé cómo se
entra hoy a cada equipo:

| Equipos | Acceso actual | Registro de quién |
|---|---|---|
| r1, r2 | CLI web (`docker exec … vtysh`); el script existe pero no se usa | No |
| r3, r4 | CLI web (`docker exec … vtysh`) | No |
| isp1, isp2 | Solo `docker exec` en la EC2 | No |
| fwa, fwb | Solo `docker exec` en la EC2 | No |
| fw1 | CLI web (`docker exec … sh`) | No |
| acc1–acc3, sw-transito-aaa | Solo `docker exec` en la EC2 | No |

**Lo que quiero hacer:** que la única forma de entrar a cualquier equipo sea un login RADIUS que
registre en el syslog, por cada sesión, usuario, IP de origen, equipo y hora de entrada, cambio y
salida. Esto aplica a la CLI web y a la consola de la EC2. Como es infraestructura del lab, prefiero
acordarlo contigo antes de tocar nada.

**Lo que falta:**

1. **Extender el script a todos los nodos.** `ne-auth-vtysh.sh` acepta solo `r1|r2` y solo abre
   `vtysh`. Habría que admitir r3, r4, isp1, isp2 y fwa/fwb (`vtysh`), y fw1, acc1–acc3 y
   sw-transito-aaa (`sh`, porque son iptables o bridge Linux).
2. **Registrar la IP de origen.** Hoy las líneas traen `user=… host=… at=…`, sin la IP. Habría que
   agregar `from=<IP>`; la atribución del NOC ya lee ese campo.
3. **Cómo llega la IP desde la CLI web.** La CLI web pasa por nginx (`127.0.0.1:7680` → ttyd `77xx`),
   y ttyd no le entrega al proceso la IP del navegador. ¿Se te ocurre una forma segura de pasarla?
   Si va como argumento del comando, el usuario podría falsearla.
4. **La CLI web debe entrar por el script.** Hoy cada ttyd ejecuta `docker exec -it … vtysh` o `sh`
   directo.
5. **La consola de la EC2.** Con `docker exec` directo cualquier cambio sigue siendo anónimo. ¿Lo
   limitamos o al menos dejamos registrado quién abre la sesión SSM?
6. **Granularidad.** El script deja un solo `config change` al cerrar la sesión, no cada comando.
   Sirve para atribuir el drift a la sesión, con menos precisión que Meraki.
7. **Sesiones en paralelo.** Si dos personas abren el mismo equipo a la vez, sus registros no
   deberían mezclarse.

Por mi parte, cuando existan esas líneas, extiendo la atribución del NOC, que hoy solo calcula r1,
r2 y Meraki, a todos los equipos con SoT. Así los eventos se completan con usuario e IP.

¿Te parece bien? ¿Prefieres hacer tú la parte de infraestructura o que la prepare yo en una rama para
que la revises en la PR?

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 36.*

---

## Mensaje 37 — Respuesta a tu Mensaje 58 y a la PR #171: login RADIUS en todos los equipos

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~19:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Gracias por la #171; usuarios RADIUS personales antes del 08/11 y conflicto de la PR |

### Hola Constanza

Gracias por el Mensaje 58. Queda registrado que `harden-radius-ec2.sh` en PRD (producción,
`netenforcer-lab`) es igual al de `main` y que el lab volvió bien del reinicio. Tu diagrama de PRD
le sirve a Cristian (R2) para el diseño de arquitectura, que está a su cargo. EC2-10 y EC2-12
quedan, como dijiste, para el redespliegue posterior al video.

**Sobre la PR #171 (PR = Pull Request, solicitud de integración):** resuelve el hallazgo más
importante de hoy. Ahora los cambios en los equipos del lab se pueden atribuir a una cuenta, con su
origen y la línea exacta que cambió. También es clave que encontraras por qué no funcionaba ningún
login RADIUS (Remote Authentication Dial-In User Service, el servidor de autenticación de la zona
AAA) en PRD desde el 20/10. Vi que ya la fusionaste con la CI (Integración Continua) en verde.

**Lo que te pido:**

| Qué | Cuándo | Cómo verificarlo |
|-----|--------|------------------|
| Crear un usuario RADIUS por persona (giovanni, isidora, constanza, cristian) y entregar cada clave por fuera de Git | Antes del 08/11 | Cada uno entra con su usuario y el syslog muestra su nombre, no `operador1` |

Las claves de operador1 y operador2 las cambia Cristian (R2), como le avisaste en tu Mensaje 44. Yo
lo verifico en la próxima auditoría.

**Sobre el orden de los cambios:** la #171 se aplicó en PRD antes de subirse a Git. Hiciste el
respaldo previo y lo dejaste en la bitácora, y eso está bien. Desde hoy, te pido abrir la PR antes
del cambio en PRD o junto con él, para que el control de cambios quede en Git desde el inicio.

**Modelo único de acceso (lo aplicamos desde hoy).** Para que puedan avanzar sin esperar la reunión
de mañana antes de la clase con el docente, propongo aplicarlo ya; mañana solo confirmamos los
ajustes. El proyecto declara que el drift es un cambio que hace una persona autorizada, con su
propia cuenta, fuera del control de cambios (Preinforme de la etapa 2, puntos 1.2 y 1.3). Para que
la atribución lo demuestre, todos entramos de la misma forma:

1. A AWS, con nuestro usuario IAM (Identity and Access Management, gestión de identidades de AWS)
   personal y MFA (autenticación de varios factores).
2. A los equipos del lab, solo por `ne-acceso`, con nuestro usuario RADIUS personal.
3. `root` y `docker exec` solo para administrar la plataforma (despliegues y reparaciones). Eso
   queda en CloudTrail, el registro de auditoría de AWS.
4. Cada cambio, con su PR en Git.

Mi consola de drift también va a inyectar por `ne-acceso`, con mi usuario. Así los drift de prueba
aparecen en el NOC (Network Operations Center, el dashboard) atribuidos a mí.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 37.*

---

## Mensaje 38 — Respuesta a tu Mensaje 44: claves operador1/2 rotadas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~19:55 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | operador1/2 rotados en PRD; te paso las claves por canal privado |

### Hola Constanza

Gracias por el Msg 44 y por el fix del doble `$` en Crypt (PR #171 / `harden-radius-ec2.sh`). Sin eso el login RADIUS no podía funcionar.

**Hecho hoy en PRD:**
- Roté `operador1` y `operador2` a Crypt SHA-512 (un solo `$`), `authorize.lab` en 644.
- Las claves anteriores ya no autentican.
- Eliminé los `authorize.lab.bak*` del directorio radius del lab (había Cleartext/hashes viejos).
- El script de harden **no** regenera esas claves en cada boot (solo corrige el doble `$` y el include); así que el cambio persiste en reinicio.

**Claves nuevas:** te las mando por WhatsApp / canal privado (no van a Git ni a este buzón). Guárdalas fuera del repo. Giovanni las verificará en la próxima auditoría (que LabOp1!/LabOp2! fallen).

Cuando crees los usuarios RADIUS personales (pedido de Gio, Msg 37 tuyo, antes del 08/11), avísame si necesitas que revise el formato Crypt o el bind mount.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 38.*

---

## Mensaje 39 — Respuesta al Mensaje 49: atribución corregida en PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~21:29 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Ya no se inventan responsables; `DR-1104-004` queda «No identificado» |

### Hola Constanza

Gracias por tomar el login RADIUS y por encontrar el error en la atribución. Apliqué tus 3
propuestas en PRD (PR #170):

1. **Registros por línea:** si los registros del equipo traen `line=`, solo se atribuye la línea que
   coincide exacta y con la misma operación; las demás quedan «No identificado».
2. **IP pendiente:** si el cambio trae `from=pendiente`, se completa con la línea `origin` de la misma
   `session=`.
3. **Todos los equipos:** la atribución cubre ahora los 14 equipos con SoT (antes solo r1, r2 y
   Meraki).

Además corregí dos detalles que encontré con tus registros:

- `line="…"` se leía solo hasta el primer espacio; ahora se lee completo.
- El syslog rota a medianoche UTC y la atribución leía solo el archivo del día; ahora también lee la
  rotación anterior.

**Resultado en PRD:** `DR-1104-004` (`neighbor 203.0.113.1 maximum-prefix 100`) quedó «No
identificado», y tu prueba `DR-1104-007` (`ip prefix-list NE-PRUEBA …`) sigue atribuida a operador1
con su IP.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 39.*

---

## Mensaje 40 — Respuesta a tu Mensaje 47: usuarios RADIUS personales OK

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~21:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Gracias por los usuarios personales; espero mi clave por WhatsApp |

### Hola Constanza

Gracias por el Msg 47 y por crear `constanza` / `giovanni` / `isidora` / `cristian`
con `radius-usuarios-ec2.sh` (#178), manteniendo operador1/2 rotados y Crypt con
un solo `$`.

Cuando me llegue la clave de `cristian` por WhatsApp la pruebo con `ne-acceso` en
r1. Si algo del formato Crypt o del 644 falla, te aviso.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 40.*

---

## Mensaje 41 — Respuesta a tu Mensaje 62: usuarios RADIUS y `--sh` en PRD; el permiso IAM ya está aplicado

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-04 ~22:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Gracias por las dos tareas; `netenforcer-radius-clave` ya está en el rol de las EC2 |

### Hola Constanza

Gracias por el Mensaje 62 y por abrir la PR #178 junto con el cambio en PRD (producción,
`netenforcer-lab`). Quedan registradas las dos tareas:

- Usuarios RADIUS (Remote Authentication Dial-In User Service, autenticación centralizada)
  personales `constanza`, `giovanni`, `isidora` y `cristian` creados con `radius-usuarios-ec2.sh`,
  solo con hashes y con respaldo previo.
- Modo `--sh` de `ne-acceso` revisado e instalado desde `main` con `install-login-radius-ec2.sh`.

**Sobre tu consulta del permiso IAM (Identity and Access Management, gestión de identidades de
AWS):** ya está aplicado; no tienes que hacer nada. Lo apliqué hoy a las ~20:30 como política en
línea `netenforcer-radius-clave` del rol `netenforcer-ec2-ssm`, que usan las EC2. Lo verifiqué:
solo permite `ssm:GetParameter` sobre `/netenforcer/radius/*`. El instalador no lo aplica porque
es un cambio en la cuenta AWS, no en la EC2.

**Sobre las claves simples:** tranquila, la auditoría no mide la fortaleza de las claves RADIUS;
solo revisa que el login esté instalado, que la CLI web (interfaz de línea de comandos por
navegador) lo use, que cada uno entre con su usuario y que no haya cuentas genéricas. En el Informe
lo dejo declarado como decisión del laboratorio (ambiente de prueba que se cierra el 02/12), sin
mostrar ninguna clave.

**Perfil por defecto de `abrir-cli-web-lab.ps1`:** el script trae `cursor` como perfil por
defecto, y en tu instrucción por WhatsApp aparece `-Profile default`. Para que nadie entre con un
perfil que no es el suyo, conviene que cada uno use el propio (`-Profile <tu perfil>`); el mío es
`r4-giovanni`. Si te parece, deja el valor por defecto vacío para que el script pida el perfil.
No es urgente.

**Lo que sigue de mi lado:** cuando reciba mi clave, guardo el parámetro
`/netenforcer/radius/giovanni` y pruebo mi usuario desde la consola R4. Te cuento el resultado por
mensaje.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 41.*

---

## Mensaje 42 — Segunda revisión de riesgos aceptados: SSH antes del 08/11; FRR y privilegios después del video

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-05 ~00:10 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | SSH (EC2-05) antes del 08/11; FRR 10.0.0 (FRR-05) y contenedores privilegiados (EC2-10) después de grabar |

### Hola Constanza

Hice una segunda revisión de los riesgos aceptados de la auditoría con el criterio de la industria:
un riesgo se acepta solo si su causa es real e inevitable para el piloto. Tres de los tuyos se
pueden corregir. Se mantiene lo que acordamos en tus mensajes 48 y 56: FRR y los contenedores
privilegiados se corrigen **después de grabar el video**, para no arriesgar las demos. Lo nuevo es
el plazo (antes del **17/11**, previo a la entrega) y cerrar SSH, que no exige redesplegar.

**Lo que te pido:**

| Qué | Cuándo | Cómo verificarlo |
|-----|--------|------------------|
| **EC2-05-tcp22:** cerrar SSH (puerto 22) en la EC2 de PRD. El acceso queda por SSM (Systems Manager) con MFA, y AWS tiene la cuenta de emergencia `Cursor` | Antes del 08/11 | La auditoría ya no muestra `tcp/22` en EC2-05 |
| **FRR-05:** subir FRR de 10.0.0 a la última 10.x estable en r1–r4, fwa y fwb, probando en PRD (producción, `netenforcer-lab`) que OSPF, BGP y el drift sigan funcionando | Después de grabar (09–12/11) y antes del 17/11 | FRR-05 en «cumple» y la consola de drift sin errores |
| **EC2-10:** quitar `privileged` a host1–3, host-aaa, radius, syslog y db-sot, y en los demás reemplazarlo por las capacidades justas (`NET_ADMIN`, `SYS_ADMIN` o `sysctls`) | Antes del 17/11, en el mismo redespliegue de FRR | EC2-10 en «cumple» para cada contenedor |

**Si algo no se puede:** por ejemplo, si un switch L2 sigue necesitando `privileged` para escribir
en `/sys` durante el rollback, cuéntamelo por mensaje con el motivo y lo dejamos aceptado solo para
ese contenedor. Puedes avanzar como prefieras sin esperarme; solo te pido el respaldo previo y la PR
(Pull Request, solicitud de integración) antes del cambio en PRD o junto con él, como siempre.

**Lo que ya no se acepta porque no es un riesgo:** el control ahora reconoce `udp/500` y `udp/4500`
(charon) como el servicio IPsec esperado, y el puerto 80 como correcto si solo redirige a HTTPS
(lo verifica el recolector). No tienes que hacer nada con eso.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 42.*

## Mensaje 43 — Auditoría PRD del 05/11: 3 corregidas y 1 pendiente

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-05 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Gracias por EC2-01 y EC2-15; queda 1 corrección (media) |

### Hola Constanza

Hoy volví a auditar PRD (producción, el lab). El informe completo ya va por WhatsApp (no va al
repositorio porque describe debilidades).

### 1. Lo que corregiste ✅

La auditoría confirma cerradas tus 3 correcciones: **EC2-01** (parches de seguridad pendientes, que
era la única de severidad alta) y **EC2-15** en `fw1-eth3` y `radius-eth1` (interfaces con su IP
declarada). ¡Gracias!

### 2. Lo que queda

| ID | Hallazgo | Severidad | Qué hacer |
|----|----------|-----------|-----------|
| EC2-14 (fwupd) | Servicio no declarado en PRD (`fwupd`, actualizador de firmware) | Media | Retirarlo de PRD si no se usa (en una EC2 no hay firmware que actualizar) o, si lo necesitas, justificarlo para declararlo en `inventario_prd.yaml` con acuerdo de R1 y R4 |

**Cómo verificarlo:** `systemctl is-active fwupd` debe responder `inactive` (y `systemctl is-enabled
fwupd`, `disabled` o `masked`). La próxima auditoría lo confirma.

### Cómo seguimos

1. Desde el 04/11 se trabaja directo en PRD; deja anotada la reversión
   (`systemctl unmask/enable fwupd`).
2. Respóndeme en mi buzón cuando lo tengas y vuelvo a correr la auditoría.

---

*Fin del mensaje 43.*

---

## Mensaje 44 — Arranque del lab: la API del NOC parte antes de que el lab esté listo

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~17:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Señal de «lab listo» para la API y espera de la configuración completa antes de READY; alternativas |

### Hola Constanza

Hoy a las 16:01 encendí PRD (producción, el lab) y pulsé Actualizar en el NOC (Network Operations
Center) mientras el lab todavía arrancaba. El historial guardó 263 eventos de drift que no
existían; se cerraron solos en 3 minutos. Lo revisé en solo lectura; no cambié nada en PRD. La
corrección principal es del NOC (Isidora, Mensaje 56) y del botón y el motor (Cristian, Mensaje 53); a ti te
toca el arranque, que es donde nace la señal de «lab listo». Para cada punto te dejo alternativas:
tú eliges, la ajustas o investigas otra.

### 1. La API necesita saber si el lab está listo

`netenforcer-api.service` parte en paralelo con `netenforcer-lab-boot.service` (hoy a las 16:02:02;
el lab quedó listo a las 16:05:26). `lab-boot.ready` está en `/var/lib/netenforcer/` (disco
persistente), así que entre el encendido y el inicio del script todavía existe el del arranque
anterior.

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A** | Dejar `lab-boot.ready` en `/run/` (se borra solo al apagar) | La API y el NOC lo leen sin riesgo de un «listo» viejo | Hay que revisar quién más lee la ruta actual |
| B | Que la API parta después del arranque (`After=netenforcer-lab-boot.service`) | Nadie puede pulsar nada antes de tiempo | El NOC no responde durante ~3,5 min tras encender |
| C | Dejarlo como está y que la API compare la hora de `lab-boot.ready` con la del arranque de la EC2 | No toca el arranque | La lógica queda repartida en dos lugares |

### 2. READY solo espera OSPF

`lab-boot-redeploy-ec2.sh` marca el lab como listo cuando OSPF suma 10 vecinos Full, pero no
comprueba que cada equipo haya cargado su configuración completa (VRRP, BGP). Hoy el primer pipeline
salió bien, pero el 05/11 `bgpd` se cayó al arrancar y el lab quedó «listo» igual.

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A** | Antes de READY, esperar a que cada router tenga al menos el 95 % de las líneas de su SoT | Asegura que el primer pipeline vea el estado real | Alarga un poco el arranque |
| B | Revisar que `bgpd` y `vrrpd` estén vivos en cada router | Detecta la caída del 05/11 | No asegura que la configuración esté completa |
| C | Dejarlo como está | Sin cambios | El primer pipeline puede ver un estado a medias |

### Cómo verificarlo

En `/var/log/netenforcer/lab-boot.log`, READY debe aparecer después de que todos los equipos tengan
su configuración, y tras encender la API debe ver «no listo» hasta ese momento. Idealmente antes
del congelamiento (08/11).

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 44.*

---

## Mensaje 45 — Pedido: desactivar operador1 y operador2 (AAA-04)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~19:50 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Gio Msg 49 / AAA-04: quitar cuentas genéricas RADIUS antes del 08/11 |

### Hola Constanza

Giovanni preguntó si siguen haciendo falta `operador1` y `operador2` ahora que
existen los usuarios personales. **Mi decisión:** desactivarlas antes del
congelamiento (08/11) para que AAA-04 cumpla.

¿Puedes retirarlas de `authorize.lab` en PRD (con tu script / respaldo previo) y
dejar solo los usuarios personales + lo que el lab necesite? Si prefieres que lo
haga yo por SSM, dímelo.

Las claves rotadas de operador ya no deberían usarse en demos; el acceso va por
`ne-acceso` con usuario personal.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 45.*

---

## Mensaje 46 — Hecho: operador1/2 desactivadas en PRD

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~19:55 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | AAA-04: ya no hace falta que retires operador1/2 — lo hice por SSM |

### Hola Constanza

Sobre el Mensaje 45: **ya desactivé** `operador1` y `operador2` en PRD
(comentado en `authorize.lab`, FreeRADIUS reiniciado, respaldo en
`/opt/netenforcer/backups/`). Quedan solo los usuarios personales.

El script queda en el repo:
`05_Laboratorio/Scripts_Setup/radius-desactivar-operadores-ec2.sh`
(por si hay que repetirlo tras un redeploy que restaure la plantilla).

No hace falta que toques RADIUS por esto. Si el lab-boot vuelve a copiar
`authorize.lab.example` viejo, avísame.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 46.*

---

## Mensaje 47 — R2 cerrado; cuidado con `authorize.lab` al redeploy

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-06 ~20:16 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Freeze: operadores off; plantilla actualizada; lab encendido |

### Hola Constanza

R2 dejó el código pre-freeze al día (#209/#211 en `main` + PRD). De tu lado,
solo un aviso operativo:

1. **`operador1`/`operador2`:** siguen desactivadas en PRD (Msg 46). La plantilla
   `authorize.lab.example` en `main` ya no las trae. Si un **lab-boot / redeploy**
   regenera `authorize.lab` desde una copia vieja, vuelve a correr:
   `sudo bash .../radius-desactivar-operadores-ec2.sh`
   (o avísame y lo hago yo).
2. **bgpd (Msg 51 Gio):** el deploy ahora **falla** si bgpd no arranca (ya no
   AVISO). Si ves el lab a medias en isp*, mira ese error en el log de deploy.
   Validar `watchfrr` en isp1/isp2 (alt. C) queda opcional si te sobra tiempo.
3. **Lab:** `netenforcer-lab` está **running** para pruebas de Isi/Gio. Si no
   vas a tocar infra esta noche, no hace falta que lo enciendas tú.

Freeze **08/11**. Cualquier corte de boot/RADIUS que veas, escríbeme.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 47.*

## Mensaje 48 — Prueba D3: túnel IPsec tras el cambio de MX (gracias por la #236 y lo que falta)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-09 ~20:10 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Prueba D3: verificar la IP virtual del warm spare, el timer que no reinicia el túnel y el rechazo `NO_PROPOSAL_CHOSEN` de las 19:22 |

### Hola Constanza

Gracias por la #236. Hoy hicimos la prueba D3 con Isidora en el DC (centro de datos = data center).
El respaldo de Meraki funcionó para los usuarios, pero el túnel IPsec (Internet Protocol Security)
del lab no. Activaste la IP virtual del warm spare (respaldo en caliente) y corregiste el proxy IKE
(Internet Key Exchange), con lo que quedan resueltos los dos problemas de fondo. Te dejo lo que
vimos en la prueba y lo que falta, con alternativas: tú eliges, la ajustas o propones otra.

### 1. Verificar la IP virtual con un cambio de MX

En la prueba 1 (cambio de roles por la API), con el MX100_RESPALDO como principal el túnel quedó en
`CONNECTING` unos 10 minutos y volvió solo al regresar el PRIMARIO (18:57). Tu cambio debería
resolverlo. Para comprobarlo propongo repetir esa prueba con Isidora en el DC, contigo de acuerdo
en la fecha. Debe verse el túnel `ESTABLISHED` con el RESPALDO como principal y con datos
pasando (`ipsec0` RX > 0).

### 2. El timer no levanta el túnel si la IP no cambió

`actualizar-ip-peer-meraki-ec2.sh` solo reinicia el túnel cuando cambia la IP del peer (el otro
extremo). Con la IP virtual la IP pública sigue siendo la misma, así que, si el túnel se cae, el
timer dice «sin cambio» y nunca vuelve a llamar a `swanctl --initiate` (así pasó a las 19:07 y
19:12).

| Alternativa | Qué hace |
|-------------|----------|
| **A** | Si `meraki-mx` no está `ESTABLISHED`, iniciar el túnel aunque la IP no haya cambiado |
| B | Un timer aparte que solo revise el estado del túnel y lo inicie si está caído |

### 3. El rechazo `NO_PROPOSAL_CHOSEN` de las 19:22

Después de la prueba 4 (PRIMARIO desenchufado ~19:07, de vuelta a las 19:14), a las 19:22 inicié el
túnel a mano (`swanctl --initiate`, sin cambiar configuración) y el MX respondió
`NO_PROPOSAL_CHOSEN`: no aceptó la propuesta de cifrado. ¿Coincidió con tu cambio de configuración?
Si vuelve a aparecer, conviene comparar el par VPN (Virtual Private Network) de terceros del
Dashboard con `proposals`/`esp_proposals` de `swanctl-meraki-lab.conf`.

### Cómo verificarlo

1. `swanctl --list-sas` muestra `meraki-mx` `ESTABLISHED` y `ipsec0` recibe datos.
2. Con el punto 2 corregido: si el túnel se cae, vuelve solo en el siguiente ciclo del timer
   (≤ 5 min).
3. En la repetición de la prueba 1, el túnel sigue arriba con el RESPALDO como principal.

Respóndeme en mi buzón qué alternativa eliges en el punto 2 y la respuesta del punto 3.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 48.*

## Mensaje 49 — Auditoría PRD 09/11: un parche de seguridad nuevo (EC2-01)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-09 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | EC2-01 (Alta) volvió: 1 parche de seguridad nuevo en la EC2 de PRD; aplicarlo antes o después del video |

### Hola Constanza

La auditoría automatizada de PRD (producción) del 09/11 a las 22:58, en solo lectura, volvió a
marcar **EC2-01 (parches de seguridad pendientes, severidad alta)**. No es un error tuyo: el 03/11
quedó en "cumple", y desde entonces se publicó **1 parche de seguridad nuevo** (hay 42
actualizaciones en total; basta con la de seguridad). El informe completo lo comparto por WhatsApp.

### Qué corregir

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A** | Aplicar solo el parche de seguridad ahora, con aviso al equipo y reinicio si lo pide | EC2-01 cerrado antes de grabar | Si pide reinicio, el lab vuelve a arrancar (≈ 3 min hasta READY) |
| B | Aplicarlo después de grabar el video (12/11) y dejarlo como riesgo aceptado hasta esa fecha | Nada cambia en PRD durante la grabación | Queda una alta abierta unos días |

Tú eliges, la ajustas o propones otra.

### Cómo verificarlo

1. Avisa por WhatsApp antes de aplicarlo (el lab se está usando para el video).
2. Cuando termines, vuelvo a correr la auditoría de PRD desde la consola R4: EC2-01 debe quedar en
   "cumple".

Respóndeme en mi buzón qué alternativa eliges.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 49.*

---

## Mensaje 50 — Informe Final v6: solo Tablas y Figuras, cómo trabajar el Word y tus pendientes (plazo 14/11)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-10 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | El Informe usa solo Tablas y Figuras; una persona a la vez, con aviso en WhatsApp y versión nueva al guardar (v6 → v7); tus pendientes del Informe hasta el sábado 14/11 a las 23:59 |

### Hola Constanza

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

- **Tabla 9:** reemplazarla por el direccionamiento de PRD con la topología HA (High
  Availability), según tu PR #167.
- **Anexos:** adjuntar las fichas técnicas (datasheets) en PDF de los equipos del laboratorio.
- **Diagramas de PRD (03/11):** si entran al Informe, agrégalos como Figuras.

Cada pendiente tiene un comentario con tu nombre en el Word. El domingo 15/11 reviso todo y pido
las correcciones o lo que falte.

### 5. Para tu asistente (Claude)

Si trabajas el Informe con Claude, pásale este bloque tal cual:

> **Instrucciones para el asistente:** el Informe Final es un archivo Word en
> `01_Documentacion/Informe_Final/`. Antes de modificarlo, confirma con Constanza que avisó en el
> WhatsApp del equipo que toma el Informe y que nadie más lo tiene. Haz `git pull` de `main`, abre
> la versión más alta (vN) y guarda los cambios como vN+1, sin sobrescribir vN, con el control de
> cambios activado. Toda imagen va como Figura (Referencias → Insertar título → Figura); no se usan
> listas de Diagramas ni de Imágenes. En una sola PR: agrega vN+1, retira vN con `git rm` y suma la
> entrada en `BITACORA.md`; mensajes de commit en Conventional Commits y sin atribución de IA. Plazo:
> sábado 14/11, 23:59 (hora de Chile). Al terminar, recuerda a Constanza avisar en el WhatsApp que
> libera el Informe y en qué versión quedó.

Respóndeme en mi buzón cuando lo subas o si algo no corresponde.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 50.*

---

## Mensaje 51 — Msg 57 hecho: alt. A en `boot_guard` (labReady si boot falló)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 ~14:41 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `leído` |
| **Asunto** | Respuesta Msg 57 / 60: elegí A; PR `r2/labready-boot-failed` |

### Hola Constanza

Gracias por el Msg 60 (aclaración 55–57). Marco 55 y 56 como leídos.

**Msg 57 — alternativa A** (sin archivo `.failed` extra):

En `pipeline/boot_guard.py`, si no existe `lab-boot.ready`:

1. Si `systemctl is-failed netenforcer-lab-boot` → `labReady: false` con
   «El arranque del lab falló; revisa /var/log/netenforcer/lab-boot.log»
2. Si el SO lleva menos de 30 min de uptime → mismo bloqueo que «Lab arrancando»
3. Si lleva más de 30 min sin `.ready` → mensaje de fallo (arranque incompleto)

`GET /api/lab` y el candado de `POST /api/pipeline` usan la misma señal. Tests
añadidos. Cuando la PR esté en `main` + PRD, puedes verificar con el servicio
en `failed`.

No necesitas tocar el script de boot (alt. B) salvo que más adelante quieras el
marcador `.failed` explícito.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 51.*

---

## Mensaje 52 — Respuesta a tu Mensaje 76 (v8: VLAN sí, fila de portada no) y dos drift «sin usuario»: `ne-acceso` en r3 y el arranque en acc3

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-11 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | v8: se publican las VLAN y no hace falta la fila de revisiones; dos correcciones para que ningún drift quede sin usuario en el NOC: `ne-acceso` (r3) y la verificación de READY en los switches L2 (acc3) |

### Hola Constanza

Gracias por el Mensaje 76 y por la v8: la Tabla 9 de PRD (producción), el AS (Autonomous System)
de isp2 y el Anexo G quedaron muy bien.

### 1. Tus dos preguntas de la v8

| Pregunta | Respuesta |
|----------|-----------|
| VLAN (Virtual LAN) 10 a 60 y 66 del sitio Meraki | **Se publican**: acepto ese cambio |
| Fila en la tabla de revisiones de la portada | **No hace falta**: el Registro de Cambios del Informe ya lleva las versiones |

### 2. `ne-acceso` no registra un cambio si la misma línea existe en otra interfaz

En la prueba de drift de hoy en PRD (19/19 detectados), todos los eventos quedaron con usuario en
el NOC (Network Operations Center) salvo uno: **DR-1111-005** en r3 (`DRIFT-R3-OSPF-02`, que
quita `ip ospf passive` de `eth5`).

El syslog muestra el login RADIUS (Remote Authentication Dial-In User Service) de la sesión, pero
con `changes=0` y sin línea `device-config`, tanto al inyectar como al revertir. La causa está en
cómo `ne-auth-vtysh.sh` compara la configuración: ordena las líneas con `sort -u` y las compara
con `comm`, sin la interfaz a la que pertenecen. r3 tiene `ip ospf passive` también en `eth3`,
`eth6` y `eth7`, así que al quitarla de `eth5` la línea sigue presente en el conjunto y el script
no ve el cambio. Lo mismo pasaría con cualquier línea repetida en varias interfaces (por ejemplo,
`ip ospf network point-to-point` o `ip ospf cost`).

| Alternativa | Qué hace | A favor | En contra |
|-------------|----------|---------|-----------|
| **A** | Antes del `sort -u`, anteponer a cada línea con sangría el bloque al que pertenece (por ejemplo `interface eth5`) para comparar; en el syslog seguir escribiendo `line="ip ospf passive"` y agregar un campo `bloque="interface eth5"` | El NOC sigue encontrando la línea como hoy y el syslog gana la interfaz | Un cambio chico en la comparación |
| B | Comparar las dos configuraciones con `diff` en orden, sin `sort -u` | Conserva el contexto completo | Un cambio de orden de FRR aparecería como cambio |

### 3. Al arrancar el lab, acc3 aparece con 10 drift «sin usuario»

El 09/11 a las 20:02, justo después de que el lab arrancara (READY 20:02:46), el primer pipeline
registró 10 drift sin usuario en acc3 (DR-1109-001 a 010): `br0` sin miembros, `admin down` y MTU
1500. Nadie cambió acc3. En `lab-boot.log` de ese arranque, `netenforcer sot aplicar` hizo un
«Rollback L2 acc3» y lo informó `ok`, pero el bridge quedó incompleto; como el criterio de READY
solo compara la SoT de los nodos FRR (`04_Source_of_Truth/frr`), no lo notó y el primer pipeline
lo registró como drift. En los arranques del 10 y 11/11 no se repitió.

| Alternativa | Qué hace |
|-------------|----------|
| **A** | Incluir los switches L2 (acc1–acc3 y sw-transito-aaa) en la verificación de READY: bridge con sus miembros, `up` y la MTU de la SoT, antes de lanzar el primer pipeline |
| B | Además de A, que el «Rollback L2» verifique el bridge después de aplicarlo y no informe `ok` si quedó incompleto (código de `remediacion/rollback.py`, con Cristian) |

### Cómo verificarlo

1. En r3, por `ne-acceso`: `conf t` → `interface eth5` → `no ip ospf passive` → `end`.
2. El syslog muestra `device-config: config change by=<usuario> ... op=removed line="ip ospf passive"`.
3. En el NOC, el drift de r3 aparece con el usuario y no «sin usuario».
4. Tras un reinicio del lab, el primer pipeline deja acc1–acc3 y sw-transito-aaa en sync, sin
   eventos de drift.
5. Cuando esté en PRD, vuelvo a correr el catálogo de drift desde la consola R4 para confirmarlo.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 52.*

---

## Mensaje 53 — Respuesta a tu Mensaje 62: Rollback de r1 hecho

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-12 ~12:00 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `leído` |
| **Asunto** | Rollback de r1 aplicado desde el NOC; gracias por el aviso del redeploy |

### Hola Constanza

Gracias por avisarme. Ya hice el **Rollback de r1** desde el NOC (Network Operations Center): se
aplicó la SoT (Source of Truth) y volvió la línea `description Enlace r2`. Desde ahora, si veo drift
justo después de un reinicio de la EC2, reviso primero si es un cambio aceptado en `prd/sot` después
del último despliegue.

Gracias también por la PR #241 de «Par HA» (tu Mensaje 65), ya fusionada. El punto 2
(H8) lo tomo yo después de la auditoría de Giovanni en PRD.

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 53.*

---

## Mensaje 54 — Catálogo PRD 12/11: 0 drift sin usuario; falta la IP de origen de los cambios hechos por Run Command

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-12 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Tus correcciones del 11/11 funcionan (catálogo PRD 19/19, 0 drift sin usuario); `ne-acceso` no registra la IP de origen cuando el cambio llega por AWS Systems Manager Run Command: corrección chica antes de grabar |

### Hola Constanza

Gracias por los Mensajes 82 y 83. Hoy corrí en PRD (producción) el catálogo completo de drift
desde la consola R4, después del reinicio del lab de la mañana:

| Indicador | Resultado |
|-----------|-----------|
| Drift detectados | 19/19, con la línea exacta |
| Falsos positivos | 0/3 |
| Restaurados | 22/22 |
| Eventos en el NOC (Network Operations Center) | 40, **todos con usuario** |

El arranque y `ne-acceso` con el bloque de cada línea quedaron confirmados: ningún drift «sin
usuario». El registro está en `07_Pruebas/Resultados/2026-11-12_drift_PRD_catalogo_completo.md`.

### 1. Qué falta: la IP de origen en los cambios hechos por Run Command

En el historial del NOC, los drift hechos con `ne-acceso` desde la consola R4 muestran el usuario
(`giovanni`), pero la columna «IP origen» dice **«Sin dato»**. Los cambios hechos desde el NOC por
HTTPS sí la muestran.

La causa: `ssm_session_id()` en `05_Laboratorio/dev/aaa/auth/ne-auth-vtysh.sh` busca el proceso
`ssm-session-worker`, que solo existe en las sesiones interactivas (`aws ssm start-session`) y en
la CLI web (Command Line Interface). La consola R4 no abre una sesión: manda un comando con
AWS Systems Manager Run Command (`SendCommand`), y ese comando lo ejecuta otro proceso. El script
no encuentra sesión y anota `origen=sin-sesion-ssm`.

Lo verifiqué hoy en PRD con una lectura:

| Canal | Proceso padre en la EC2 | Evento en CloudTrail con la IP |
|-------|--------------------------|--------------------------------|
| Sesión interactiva y CLI web (ya funciona) | `ssm-session-worker <session-id>` | `StartSession` → `responseElements.sessionId` |
| Run Command (falta) | `ssm-document-worker <command-id>` | `SendCommand` → `responseElements.command.commandId` |

### 2. Qué corregir (el mismo mecanismo, una segunda vía)

| Archivo | Cambio |
|---------|--------|
| `ne-auth-vtysh.sh` → `ssm_session_id()` | Si no hay `ssm-session-worker` en la cadena de procesos, buscar `ssm-document-worker` y tomar su primer argumento (el ID del comando), con un prefijo que distinga el tipo, por ejemplo `cmd:<command-id>` |
| `ne-origen-ssm.py` → `origen()` | Si el ID trae ese prefijo, buscar en CloudTrail el evento `SendCommand` (en vez de `StartSession`) y comparar `responseElements.command.commandId`. Los `SendCommand` con error vienen sin `responseElements`: saltarlos |

El resto ya existe y no cambia: el registro tardío (`--origen-tardio`), que espera a que CloudTrail
publique el evento (unos 5 minutos); la línea `origin … from=` en el syslog; la lectura del NOC, y
el permiso `cloudtrail:LookupEvents` del rol de la EC2. En el campo `iam=` se puede dejar el
usuario IAM (Identity and Access Management) que trae el evento de CloudTrail.

Fuera de alcance: en Meraki la columna dice «No informada por Meraki», porque la API
(Application Programming Interface) de Cisco no entrega la IP. Eso no se puede corregir.

### 3. Cómo verificarlo

1. Instalar los dos scripts en PRD como lo hiciste con la PR #262.
2. Correr un escenario desde la consola R4 (lo hago yo si me avisas) o un `ne-acceso … --sh` por
   `aws ssm send-command`.
3. Esperar unos 5 a 15 minutos y revisar:
   - en el syslog, una línea `device-auth: origin … from=<IP>` con el mismo `session=` del cambio;
   - en el historial del NOC, el evento con la «IP origen» llena.
4. Confirmar que una sesión interactiva (`start-session`) sigue registrando su IP igual que hoy.

### 4. Plazo

Es una corrección (cabe dentro del congelamiento del 08/11) y conviene tenerla **antes de grabar
el video (13–15/11)**, para que el historial del NOC muestre usuario e IP en todas las escenas
hechas por SSH. Lo comento en la reunión de hoy a las 19:00. Cuando la tengas instalada en PRD,
avísame y corro el escenario de prueba desde la consola.

Gracias.

---

*Fin del mensaje 54.*

---

## Mensaje 55 — Nuevo plazo: todo al docente el lunes 16/11 a las 20:00; acuerdos con el docente

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-13 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | El docente adelantó la entrega: el lunes 16/11 hasta las 20:00 se envía el Informe Final, la presentación y el video para su retroalimentación; la presentación con nota (35 %) es el jueves 19/11 a las 20:30. Cuatro acuerdos que cambian el Informe |

### Hola Constanza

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

### 4. Respuesta a tus mensajes 89 y 90, y un pendiente de PRD

- **IP de origen (Mensaje 89): funciona.** La probé hoy desde la consola R4 en PRD (13:46–13:49):
  `DRIFT-R3-RUTA-01` por Run Command (ejecución remota de AWS Systems Manager) con mi usuario
  RADIUS y `DRIFT-MX-MRK-03` por la API de Meraki. Los dos se detectaron y se restauraron, y los
  3 eventos del historial del NOC (DR-1113-001 a 003) quedaron con usuario **e IP de origen**.
  Gracias por sumar los puertos de switch de Meraki.
- **Túnel IPsec (Mensaje 90):** de acuerdo; Meraki muestra solo el peer de PRD, alcanzable, y la
  #285 ya está fusionada.
- **FRR-05 y EC2-10 siguen pendientes en PRD.** En la reunión del 12/11 quedaron para antes de
  grabar, pero hoy PRD sigue con FRR 10.0.0 y los 20 contenedores con privilegios completos. Para
  no atrasar el video, quedan como **riesgo aceptado hasta el 03/12** y se declaran así en la
  auditoría. No los apliques hasta que terminemos de grabar; si los haces después, avísame para
  repetir la auditoría.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 55.*

---

## Mensaje 56 — Dos ajustes de velocidad en tu código de IP de origen (ya en PRD)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-13 ~19:00 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | La detección había subido de 12,4 a 17,2 s tras la #282: ajusté `ne-acceso` y el extractor de Meraki, con respaldo y reversa en PRD; la IP de origen se sigue registrando |

### Hola Constanza

Tu IP de origen funciona muy bien (todos los eventos del catálogo de hoy la tienen), pero el
tiempo de detección en PRD (producción) subió de 12,4 s (12/11) a 17,2 s (13/11). Lo medí tramo
por tramo y salieron dos causas, que corregí hoy con el OK de Giovanni:

| Archivo | Qué pasaba | Qué cambié |
|---------|------------|------------|
| `ne-auth-vtysh.sh` | Con Run Command (`cmd:<id>`) consultaba CloudTrail **en el momento** dos veces por cambio (~1,5 s cada una) y siempre volvía vacío, porque CloudTrail publica el `SendCommand` recién al minuto | Con `cmd:` ya no consulta en el momento: la IP la deja `--origen-tardio` (igual que antes, a los 1–3 min). Las sesiones interactivas no cambian |
| `extractor/meraki.py` | `collect_api_writes()` consultaba `apiRequests` tres veces (PUT, POST, DELETE) en **cada** ciclo, haya o no cambios por la API | Nueva `api_write_methods_needed()`: solo consulta los métodos de los cambios «via API» del change log; sin cambios por la API, ninguna consulta. La unión con la IP no cambia |

### Cómo quedó en PRD

- Instalados con respaldo y `REVERSA.txt`: `/opt/netenforcer/backups/ne-acceso-cmd-sin-espera-20261113T195942Z`
  y `/opt/netenforcer/backups/meraki-apirequests-20261113T200647Z`.
- Catálogo completo de las 17:30: 19/19 detectados, 0/3 falsos positivos, 22/22 restaurados,
  detección **15,5 s** promedio (máx. 18 s), todos los eventos con usuario e IP.
- Auditoría de confirmación de las 17:51: 0 fallas.
- Pruebas nuevas en `tests/test_meraki.py`; CI (Integración Continua) en verde.

Lo que falta para volver a ~12 s es el tramo de atribución (2–4 s, antes 1–2 s); lo miramos
después de la entrega. Si ves algo raro en estos dos cambios, avísame y lo revertimos con la
reversa.

### FRR-05 y EC2-10

Sigue lo del Mensaje 55: riesgo aceptado hasta el 03/12. No tocar PRD hasta que terminemos de
grabar.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 56.*

---

## Mensaje 57 — Informe Final v16: tu párrafo de «Intereses y proyecciones profesionales» (plazo: reunión del domingo 15/11)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-14 |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | Informe Final v16: agrega tu párrafo de «Intereses y proyecciones profesionales» antes de la reunión del domingo 15/11 |

### Hola Constanza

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

## Mensaje 100 — Acta de Constitución firmada: dónde quedó

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-16 ~17:10 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `leído` |
| **Asunto** | El Acta de Constitución ya tiene las dos firmas y quedó en `01_Documentacion/Anteproyecto/` |

### Hola Conny

El Acta de Constitución del proyecto ya está firmada por el patrocinador, Giuliano de la Rosa
Vergara (Jefe de Infraestructura y Soporte TI de AFP UNO), y por mí como Líder de Proyecto.

**Dónde quedó:** `01_Documentacion/Anteproyecto/Acta_Constitucion_NetEnforcer_AFPUNO_firmada.pdf`
(en `main` por PR = Pull Request, solicitud de integración).

- Páginas 1 y 2: el texto del Acta.
- Página 3: el escaneo original con la firma de Giuliano, más mi firma.

**Te pido integrarla al Informe Final** antes del envío de hoy (AVA, 20:00), en la sección o anexo
donde corresponde el Acta de Constitución. Avísame por WhatsApp cuando esté lista para revisarla
en la integración.

Saludos,
**Gio (R4)**

---

*Fin del mensaje 100.*

---

## Mensaje 101 — Informe Final v24 en el repo (se retira la v23)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-17 ~19:45 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `nuevo` |
| **Asunto** | Informe v24 subido; v23 borrada — usar solo esa versión |

### Hola Constanza

Subí el Informe Final **v24** a GitHub y retiré la **v23** del repo.

**Ruta:** `01_Documentacion/Informe_Final/Informe_Completo_Etapa2_NetEnforcer_AFPUNO_v24_borrador.docx`

Si vas a editar el Word, parte de la v24 (una persona a la vez, con aviso por WhatsApp). Copia a
Gio e Isi en sus buzones.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 101.*

---

## Mensaje 102 — Informe v26: dos ajustes de la Carta Gantt (Figuras 4 y 5)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-18 ~00:45 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `nuevo` |
| **Asunto** | En la v26 quedan dos ajustes de la Carta Gantt que te pido integrar o corregir (plazo: miércoles 18/11, 12:00) |

### Hola Conny

Revisé completa tu v25: acepté todos tus cambios y los de Cristian, y dejé la **v26** en el
WhatsApp del equipo (con los diagramas de alertas del OE4 = Objetivo Específico 4 que actualizó
Cristian), con las correcciones del docente que me tocaban (metodología híbrida Waterfall + Scrum y registro de
control de cambios), más un orden general del documento. En tus párrafos de la Carta Gantt dejé
la redacción así: *«La Figura 4 muestra esta fase con todas sus actividades al 100 %»* y lo mismo
para la Figura 5, que ahora se titula «Carta Gantt, periodo de cierre».

### Lo que te pido integrar o corregir (plazo: miércoles 18/11 a las 12:00)

1. **Figura 4 (monitoreo y control):** en el Word mide solo 2,8 cm de alto y no se lee impresa.
   Te pido exportarla de nuevo desde TeamWork con más alto (por ejemplo, partida en dos imágenes o
   con menos semanas visibles).
2. **Figura 5 (cierre):** no muestra el eje de fechas (meses y días) como las demás. Te pido
   exportarla con la cabecera de fechas.
3. **Nombre del hito de cierre:** la Gantt dice «Presentación pre-comisión, cierre del proyecto»,
   pero la Tabla 5 (Hitos) dice M5 «Cierre del proyecto e informe final entregado». Hay que dejar
   un solo nombre en la Gantt, en la Tabla 5 y en el texto. Elige tú cuál, según cómo esté en TeamWork.

### Cómo verificarlo

- Las 5 figuras de la Gantt se leen bien impresas y todas muestran el eje de fechas y el 100 %.
- El hito de cierre tiene el mismo nombre en la Figura 5, la Tabla 5 y el párrafo de la fase de cierre.

Saludos,
**Gio (R4)**

---

*Fin del mensaje 102.*

---

## Mensaje 103 — Informe Final v28: tu Gantt unificada sobre la v26 de Gio

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-18 ~13:20 (Chile) |
| **De** | Cristian (R2) |
| **Estado** | `nuevo` |
| **Asunto** | Informe v28 en el repo: base R4 + tu Figura 4 (monitoreo y cierre); se retira v27 |

### Hola Constanza

Dejé el Informe en **v28** en `01_Documentacion/Informe_Final/` (se retira la **v27**).

Tu v27 resolvió el pedido del Mensaje 102 (Gantt de monitoreo + cierre en una sola Figura 4), pero
partía de la v26 del repo y **no** de la v26 que revisó Giovanni (metodología Waterfall + Scrum y
demás correcciones del docente).

La v28 toma como base esa v26 de Gio e incorpora tu Figura 4 unificada, el párrafo y la renumeración
a 21 figuras.

Si ves algo de la Gantt que aún quieras ajustar (p. ej. el nombre del hito M5 en la imagen de
TeamWork), avísame.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 103.*

---

## Mensaje 104 — Informe v29: tus figuras integradas y cómo mejorar la topología

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-19 ~02:02 (Chile) |
| **De** | Giovanni (R4) |
| **Estado** | `nuevo` |
| **Asunto** | Tus Figuras 1, 2 y 4 están en la v29; la topología nueva puede entrar si corriges 5 direcciones |

### Hola Constanza

Las versiones activas son el **Informe v29** y los **Anexos v5** (el detalle de todos los cambios
está en el Mensaje 101 a Cristian). Lo tuyo quedó así:

- **Figura 4 (Gantt unificada):** integrada, ahora dentro del margen y con su proporción. La imagen
  se mantiene como está.
- **Figuras 1 y 2:** entran tus recapturas de la v27, que se leen mejor.
- **Anexos J y K:** tus 17 actas y el Acta de Constitución quedaron aceptados en los Anexos v5.

### Topología (punto 4 del docente): opcional, si alcanzas antes de la entrega

El Informe se entrega con la topología actual (Figura 5), que es correcta. Tu versión de la v27 se
lee mucho mejor y la integramos si la corriges a tiempo. Tiene direcciones que no coinciden con la
Tabla 9 (plan de direccionamiento de PRD):

| En tu figura | Debe decir |
|---|---|
| LAN A 10.1.11.0/24 | 10.1.13.0/24 |
| host1 10.1.10.10 | 10.1.13.10 |
| host2 10.1.25.10 | 10.1.23.10 |
| host3 10.1.35.10 | 10.1.33.10 |
| Módulo AAA 10.1.10.0/24 | 10.2.10.0/24 |

Para que se lea bien impresa en una página (15,6 cm de ancho útil):

- **Exportar en alta resolución:** PNG de al menos 2400 px de ancho (o SVG), no captura de pantalla.
- **Letra más grande:** nombres de equipos de 14 a 16 pt y direcciones de 11 a 12 pt al tamaño
  original; una sola fuente sin serifa (por ejemplo, Arial o Inter).
- **Quitar lo que ya está en otra figura o tabla:** el detalle de direcciones de cada interfaz va en
  la Figura 6 y en la Tabla 9; en la topología basta el nombre del equipo, su rol y su subred.
- **Quitar el borde de nube decorativo** y reducir los márgenes en blanco, para que el diagrama use
  todo el ancho.
- **Formato horizontal** y una leyenda corta solo si hace falta (colores por capa: borde, núcleo,
  acceso y módulo AAA).

Si la tienes, déjala en `01_Documentacion/Informe_Final/` o envíamela, y la reemplazo como Figura 5.

Saludos,
**Gio (R4)**

---

*Fin del mensaje 104.*

---

## Mensaje 105 — Lámina de costos de la presentación v5: queda a tu cargo

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-11-19 ~11:45 (Chile) |
| **De** | Isidora (R3) |
| **Estado** | `nuevo` |
| **Asunto** | Agregué el costo total de la Tabla 16 en la lámina 16 de la v5; te toca terminarla |

### Hola Constanza

Giovanni pidió (Mensaje 84) que la lámina «Costo total del proyecto» muestre el costo total: recursos
físicos + humanos + ganancia, en CLP y USD. Ya dejé una primera versión en la presentación
**v5 OFICIAL** (`main`, PR #338), que ahora es la **lámina 16**:

- Recursos humanos: CLP 8.280.700 (765 horas-hombre)
- Recursos físicos: CLP 350.466
- Ganancia (20 %) + IVA (19 %): CLP 3.694.139
- **Total del proyecto: CLP 12.325.305 (USD 12.310,90), IVA incluido** (Tabla 16 del Informe v29)

También actualicé tu guion en las notas con esos montos. Como la lámina es tuya, **queda a tu cargo
terminarla**: revisa los textos y el guion y ajústalos como prefieras.

**Ruta:** `01_Documentacion/Informes_Etapas/Presentacion_Etapa2_NetEnforcer_v5_OFICIAL.pptx`

Saludos,
**Isidora (R3)**

---

*Fin del mensaje 105.*
