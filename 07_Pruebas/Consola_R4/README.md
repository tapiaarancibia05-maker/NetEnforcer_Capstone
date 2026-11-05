# Consola R4 — NetEnforcer

Panel de mando de R4 (ciberseguridad, pruebas y Scrum Master): inicio de sesión, revisiones de
infraestructura, línea base y auditorías, con guardas de seguridad y explicación de cada paso.

## Cómo se usa

```powershell
cd 07_Pruebas\Consola_R4
..\..\03_Codigo_Fuente\venv\Scripts\python.exe r4.py            # menú (pregunta QA o PRD)
..\..\03_Codigo_Fuente\venv\Scripts\python.exe r4.py inicio      # inicio de sesión en tablas
..\..\03_Codigo_Fuente\venv\Scripts\python.exe r4.py inicio --json
```

Dependencias: `requirements-r4.txt` (click, rich, requests, fastapi, uvicorn). AWS se consulta con
la CLI `aws` y el perfil personal; la API key de Meraki se lee de la variable de usuario
`MERAKI_API_KEY` y nunca se muestra.

## Consola web (interfaz gráfica)

```powershell
..\..\03_Codigo_Fuente\venv\Scripts\python.exe r4_web.py      # abre http://127.0.0.1:8765
```

Las mismas 9 opciones, en pestañas, sobre los mismos módulos de `consola_r4/` (la terminal sigue
funcionando igual). Cada opción corre por detrás como una tarea con pasos y luces de estado
(pendiente, corriendo, OK, falla, aviso, riesgo aceptado), su registro detallado y su resultado;
las consultas de estado (AWS, EC2, Meraki y Git) se cargan solas y en paralelo al abrir la página.
El **modo estudio** muestra en cada opción qué hace, por qué, qué norma lo pide y el comando
equivalente, con las siglas explicadas al pasar el mouse. La pestaña **Resumen** junta lo último de
cada opción y lo exporta en Markdown con las IP públicas tapadas.

- **Solo local:** escucha en `127.0.0.1`. Cada arranque crea una llave aleatoria que el navegador
  guarda en una cookie `HttpOnly` y `SameSite=Strict`; sin ella la API responde 401. Se rechazan los
  encabezados Host y Origin ajenos (protección CSRF y DNS rebinding) y la página usa una política
  de contenido (CSP) que no permite código de terceros.
- **Doble confirmación:** toda acción que cambia algo se arma primero como plan de solo lectura
  (qué se hará, riesgo, entorno y reversión) y se ejecuta solo si se escribe la palabra que
  corresponde: `SI` (cambio local), `CONFIRMO` (QA, Meraki o GitHub) o `PRD`. El código del plan
  sirve una vez y vence a los 10 minutos.
- **Reglas que se mantienen:** nunca en `main`; PRD (el lab) no se enciende ni se apaga desde la
  consola; Meraki con respaldo y reversión; Git con «mensajes primero» antes de push, PR o fusión,
  mensajes en Conventional Commits y sin atribución de IA.
- **Opción 8 (Git) desbloqueada en la web:** cambios con su diff, revisiones de la CI (black,
  flake8, pytest del motor, de la consola y de la auditoría), commit de los archivos elegidos, push,
  PR y fusión, cada paso con su confirmación.
- **Meraki (opción 3):** además del estado, encender y apagar un SSID (p. ej. el Wi-Fi de prueba).
- **Nada de adorno (28/10):** cada tarea termina en un estado verificado (en fila, corriendo,
  aplicada, sin cambios, revertida, revertida por caída o falla). Antes de escribir en Meraki se
  toma otra foto: si la etapa ya está aplicada, termina en «sin cambios». Una acción no se lanza dos
  veces mientras la anterior corre. La vigilancia de 4 minutos se ve con su cuenta regresiva. Las
  brechas se eligen una por una (Meraki y lab).
- **Historial de cambios en disco** (`Local_NoGit/R4/consola/cambios.jsonl` y `tareas.jsonl`):
  sobrevive al reinicio y tiene «Revertir» con verificación posterior. Se revierte como una pila
  (solo el último cambio de cada etapa o grupo) y se bloquea si Meraki cambió después de la carga
  en lo que la reversión tocaría. Al aplicar o revertir deja un borrador de bitácora en
  `Local_NoGit/R4/borradores/` y recuerda actualizar la SoT.
- **Auditoría:** botón «Descargar PDF» (Chrome o Edge sin ventana, con perfil temporal; el
  informe en modo impresión con el detalle de cada hallazgo). La comparación entre corridas
  separa corregido, compensado, pasó a riesgo aceptado, sigue y nuevo.
- Código en `web/` (`servidor.py`, `acciones.py`, `tareas.py`, `historial.py`, `seguridad.py`,
  `didactica.py` y `static/`); pruebas en `tests/test_web.py` y `tests/test_mejoras.py` (las
  pruebas nunca escriben en los registros reales: `tests/conftest.py`).

- **Paso QA→PRD (01/11):** la carga de línea base, su reversión y las pruebas de drift también
  corren en PRD, siempre con la palabra `PRD`. La SoT de la topología no se asume: cada script la
  lee en la EC2 desde `SOT_FRR` del servicio `netenforcer-lab-boot` y no aplica nada si falta.
  Una medición hecha en un entorno no se carga en el otro, y cada cambio se revierte solo en el
  entorno donde se hizo.

- **Prueba de roles del NOC (opción 10, en la terminal y en la pestaña «7 · Roles NOC» de la web):** con la cuenta de administrador crea
  `gio.lector`, `gio.auditor` y `gio.operador`, registra su MFA, mide la matriz de permisos de cada
  rol (ver, usuarios, Rollback, Actualizar SoT, apagar el MFA) y las elimina al terminar, aunque
  algo falle. Opcional A4: drift L2 y L7 (`DRIFT-ACC2-L2-01`, `DRIFT-MX-MRK-03`) con Rollback desde la API del
  NOC como operador (Meraki simula antes). La clave y el código MFA se piden en la consola: no se
  guardan ni viajan por SSM. Informe en `Local_NoGit/auditoria_resultados/roles_noc_*.md`.
- **Pre-auditoría v0.5 (01/11):** 36 controles (`controles.yaml`) para QA y PRD; nuevos R5
  (RADIUS sin secreto de fábrica), R7/R8 (vtysh con clave y aviso legal), W1 (switches L2), E1–E3
  (hora, auditd y firewall de host de la EC2) y E4 (SoT de la topología en el arranque). Un equipo
  que no existe en el lab se informa como «no existe». Riesgos aceptados a la vista: `Cursor` sin
  MFA (A5) e IKE abierto en el SG del lab (A1, T7).

## Diseño

- **Una consola, varios módulos:** `consola_r4/nucleo.py` (contexto, guardas, riesgo, registro) y un
  módulo por área (`inicio.py`; próximos: infraestructura, auditoría, Git).
- **Entorno al iniciar:** QA por defecto; PRD exige escribir `PRD`.
- **Guardas:** identidad AWS = usuario IAM personal (nunca el perfil `cursor`); nunca en `main`.
- **Sesión AWS vencida:** la consola no se cierra; ofrece ejecutar `aws login` en la misma terminal
  (o seguir sin AWS) y vuelve al menú. Las opciones que usan AWS verifican la sesión antes de correr.
  Ninguna opción cierra la consola por un error: se muestra y se vuelve al menú.
- **Inicio de sesión (opción 1)** = comando `/inicio`: commits nuevos en `main` con alertas (sin PR o
  con atribución de IA), mensajes que traen esos commits antes de poner al día la rama
  (`git merge --ff-only main`, con confirmación), buzón, EC2, Meraki, notas de claude.ai pendientes,
  tablero y nota de sesión en `Local_NoGit/R4/sync/sesiones/`.
- **Pre-auditoría (opción 4):** evalúa `Linea_Base_Seguridad/controles.yaml` contra el entorno, AWS
  y Meraki. Si la EC2 está apagada ofrece parcial, encender o volver; espera el arranque del lab
  (o 10 minutos encendida) antes de medir. Leyenda "Cómo leer la matriz" en pantalla y en el archivo.
- **Carga de línea base (opción 5):** corrige en QA los controles que fallan reaplicando la SoT de QA
  (`/opt/netenforcer/lab/propuesta_ha` en la EC2): firewalls (`iptables-restore` + `sysctl`), FRR
  (`frr-reload.py`, con la clave OSPF inyectada desde `secretos.env`), syslog, permisos de secretos,
  dashboard HTTPS y recolector M4. Cada carga deja `/root/respaldo-lb-<grupo>-<fecha>` y
  `/root/rollback-lb-<grupo>-<fecha>.sh`; después vuelve a medir. Lo manual (AWS, Meraki, MFA, RADIUS)
  queda indicado con su responsable. Desde el paso QA→PRD (01/11) también corre en PRD, solo con la
  palabra PRD. (El «paquete de cambio para PRD» se retiró el 05/11: PRD ya tiene la línea base y se
  mide en vivo.)
- **Línea base Meraki (opción 5 → m):** estado deseado en
  `Linea_Base_Seguridad/meraki/linea_base_meraki.yaml` (VLAN por función en 10.40.0.0/16, firewall
  L3/L7, alertas, puertos del MX y de los switches, seguridad L2). Toma una foto (GET), calcula
  solo las brechas y las aplica por etapa (A, B, C) con `CONFIRMO`, respaldo, `reversion.json`,
  vigilancia de 4 minutos y reversión automática si un equipo se cae. Nunca toca los puertos
  protegidos (MX ↔ switches y LACP). Si no hay brechas, ofrece pasar directo a la auditoría.
  Respaldos en `Local_NoGit/R4/respaldo_meraki/<fecha>_lb_<etapa>/`; `r` revierte la última carga.
- **Auditoría formal (opción 7):** corre `07_Pruebas/Auditoria_Seguridad/auditoria.py` contra la org
  Meraki nueva, verifica que se auditó la org correcta, compara con la corrida anterior (corregido /
  sigue / nuevo) y deja los borradores de mensaje en la carpeta de la corrida. No publica nada.
- **Cierre (opción 9):** Git pendiente, apagado de las EC2 (avisa si las encendió otra persona; PRD
  exige escribir `PRD`) y nota de sesión con el estado final. El tablero lo actualiza Claude Code
  (`/cierre`), que es su único escritor.
- **Pruebas de drift (opción 6, solo QA):** catálogo `07_Pruebas/Casos_Prueba/drift.yaml`
  (BGP, OSPF, VRRP, rutas, firewalls, L2, Meraki y controles negativos, con su referencia MITRE
  ATT&CK, MANRS o normativa). Cada escenario: respaldo → inyección → pipeline → espera del estado
  en la API del NOC → pausa opcional para mirarlo → reversión → verificación de `sync`. Mide la
  detección y la restauración; modo `f` fuerza el pipeline (demo) y `c` espera al cron (métrica
  real). En la EC2 queda `/root/drift/<id>-<fecha>/revertir.sh`. Resultados (JSON y tabla) en
  `Local_NoGit/R4/drift_resultados/`. En la consola web, además:
  - **Dejar para el NOC:** el drift queda abierto para resolverlo con el botón Rollback del NOC
    (solo escenarios con ✓ en la columna NOC: FRR, iptables y puerto de switch Meraki). La consola
    espera hasta 15 min a ver `sync` y mide la restauración; si no llega, el escenario queda en
    **Pendientes** (`drift_resultados/pendientes/`) con «Verificar en el NOC» y «Revertir desde la
    consola». No revierte sola: la alerta por drift abierto la decide R3.
  - **No esperar al NOC (acumular drift):** cada drift detectado queda abierto en Pendientes y la
    consola pasa al siguiente sin esperar el Rollback. «Verificar todos en el NOC» cierra los que
    ya volvieron a `sync`. Uno por equipo: solo se inyecta sobre un equipo en `sync`.
  - **Acceso a los equipos (04/11):** por defecto, **login RADIUS con el usuario personal**
    (`ne-acceso --sh`, PR #171). Es el caso que declara el proyecto: un cambio de una persona
    autorizada, con su cuenta, fuera del control de cambios; el NOC lo atribuye a esa persona.
    La reversión de la consola también entra por `ne-acceso`. La clave no viaja en el comando
    SSM: la EC2 la lee del parámetro SecureString `/netenforcer/radius/<usuario>` (configuración:
    `"radius": {"usuario", "parametro"}` en `config.json`). «Probar mi acceso RADIUS» lo valida
    sin cambiar nada. «Plataforma» (`docker exec`) queda como respaldo explícito y el resultado lo
    marca sin usuario. Meraki va por la API key personal (change log a tu nombre).
  - **Escenarios lentos** (DRIFT-AP1-MRK-05, caída del AP, ~15 min) no entran en «Todo» ni en «Meraki».
    DRIFT-MS-MRK-06 (puerto 2 de Perimetral 1) es el drift rápido del switch. Con cron, el plan estima
    la duración.
  - Antes de cada PUT de Meraki, el estado previo queda en `drift_resultados/meraki_antes/`.
  - **PRD:** permitido en la web para el video, con la palabra `PRD` y acuerdo del equipo (la
    terminal sigue solo en QA).
- **Opción 8 (respaldo en Git):** visible pero bloqueada hasta validar las opciones 5, 7 y 9.
- **Niveles de riesgo:** 🟢 lectura · 🟡 cambio local o en la rama · 🔴 cambio compartido o en un
  equipo real (pide escribir `CONFIRMO`, o `PRD` en producción, y muestra la reversión).
- **Modo aprendizaje:** cada opción explica qué hace, por qué y el comando real equivalente.
- **Registro:** cada acción queda en `Local_NoGit/R4/consola/registro_acciones.jsonl`.
- **Configuración personal** (perfil, rama, IDs): `Local_NoGit/R4/consola/config.json` (fuera de Git).

## Etapas

| Etapa | Contenido | Estado |
|---|---|---|
| A | Núcleo + inicio de sesión completo (Git, mensajes, EC2, Meraki, tablero, nota) | ✅ |
| A2 | Cierre de sesión (opción 9) | ✅ |
| A2 | Respaldo en Git: commit, push y PR (opción 8) | 🔒 Bloqueada |
| B1 | Pre-auditoría de infraestructura (matriz de cumplimiento) | ✅ |
| B2 | Carga de línea base de políticas (opción 5) | ✅ |
| C | Auditoría formal y mensajes de corrección (opción 7) | ✅ |
| B3 | Línea base Meraki por estado deseado (opción 5 → m) | ✅ |
| E | Pruebas de drift con reversión, visibles en el NOC (opción 6) | ✅ |
| W | Consola web local con las 9 opciones, modo estudio y doble confirmación (`r4_web.py`) | ✅ (probada en QA el 28/10) |
| D | Preparación de la defensa (preguntas de la comisión) | Pendiente |
