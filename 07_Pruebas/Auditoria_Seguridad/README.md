# Auditoría de seguridad automatizada (R4)

Revisa, **solo en modo lectura**, la configuración de seguridad de toda la topología
NetEnforcer y la compara con una línea base construida a partir de:

- **Normativa chilena:** NCG 278 de la Superintendencia de Pensiones (sistema de gestión de
  seguridad y ciberseguridad de las AFP), Ley 21.663 Marco de Ciberseguridad, Ley 21.719 de
  protección de datos personales (art. 14 quinquies, vigente desde el 01-12-2026) y
  Ley 21.459 de delitos informáticos.
- **Buenas prácticas:** CIS Controls v8.1, NIST CSF 2.0 e ISO/IEC 27002:2022.

## Qué revisa

| Componente | Equipos | Responsable de corregir |
|------------|---------|-------------------------|
| `ec2` | Servidor EC2 (QA o PRD) y contenedores del lab: r1–r4, sw1, fw1, RADIUS, syslog, hosts | Según el equipo (ver abajo) |
| `aws` | Cuenta AWS: grupos de seguridad, IMDSv2, cifrado EBS, Flow Logs, CloudTrail, GuardDuty, IAM, presupuestos | R2 |
| `meraki` | 2 × MX100, 2 × MS120 y 2 × MR42: licencia, administradores y 2FA, firmware que corre cada MX, fin de soporte de cada modelo, firewall, IDS/IPS, syslog, SNMP, alertas, alta disponibilidad, VPN | R4 |
| `github` | Protección de `main`, escaneo de secretos, Dependabot, colaboradores, `detect-secrets` | R2 |
| `dashboard` | NOC: **DSH-01**, Actualizar SoT y Rollback exigen sesión en la propia API (no solo `auth_basic` de nginx). Política: Actualizar SoT solo el administrador, con MFA al entrar, aviso de la solicitud del NOC, aprobación con bitácora y MFA de nuevo antes de aplicar (el rol y el doble MFA se revisan a mano) | R3 |

Responsables acordados: firewalls (fw1 y MX) = **R4**; routers, switch, hosts y EC2 =
**R1**; RADIUS, syslog, cuenta AWS y GitHub = **R2**; dashboard (NOC, back y front) = **R3**.

## Cómo correrla

Desde la raíz del repositorio, con el venv de `03_Codigo_Fuente`:

```powershell
# Credenciales: sesión AWS propia (aws login) y API key de Meraki en una variable de entorno
$env:MERAKI_API_KEY = "<tu key>"     # solo en esta ventana; nunca en archivos

# QA (sandbox) — la máquina debe estar encendida
.\03_Codigo_Fuente\venv\Scripts\python.exe .\07_Pruebas\Auditoria_Seguridad\auditoria.py --entorno QA --perfil <tu-perfil>

# Solo cuenta AWS, Meraki y GitHub (no requiere encender ninguna EC2)
.\03_Codigo_Fuente\venv\Scripts\python.exe .\07_Pruebas\Auditoria_Seguridad\auditoria.py --componentes aws,meraki,github

# Reanalizar una corrida anterior sin red
.\03_Codigo_Fuente\venv\Scripts\python.exe .\07_Pruebas\Auditoria_Seguridad\auditoria.py --desde-json <carpeta>\datos.json
```

**PRD está bloqueado por defecto:** todo se valida primero en QA. Para auditar el lab hay
que agregar `--permitir-prd`, y solo cuando el equipo lo autorice.

## Qué entrega

En `Local_NoGit/auditoria_resultados/<fecha>_<entorno>/` (fuera de Git):

| Archivo | Uso |
|---------|-----|
| `informe.html` | Página con resumen por severidad y responsable, filtros, evidencia, recomendación y referencias legales y normativas |
| `correcciones.csv` | Lista de trabajo (separada por `;`, se abre en Excel) con columna `estado_correccion` |
| `mensaje_para_<Nombre_Rol>.md` | Borrador del mensaje para el buzón de cada responsable (`09_Planificacion/Mensajes_Equipo/`) |
| `datos.json` | Datos crudos recolectados, para comparar corridas |

Los resultados describen debilidades: **no se suben a Git**. Se comparten solo con el equipo.

## Riesgos aceptados

Algunas fallas no se pueden corregir en el laboratorio porque dependen del hardware o de los
servicios que AFP UNO facilita (por ejemplo, MX100 limitado a MX 18.1 y con fin de soporte el
01-02-2027, o AP MR42 sin soporte). Esas fallas **no se ocultan**: se declaran en
[`riesgos_aceptados.yaml`](riesgos_aceptados.yaml) con justificación, compensación, quién lo
aprobó, fecha y `revisar_antes`. El informe las muestra con el estado `riesgo_aceptado` y su
severidad original, el CSV las marca como `aceptado` y no generan mensajes de corrección. Al
pasar la fecha de revisión vuelven a ser falla, con la nota "Aceptación VENCIDA".
En la implementación real en AFP UNO ninguna de estas aceptaciones aplica.

## Salvaguardas

- Solo comandos de consulta (`show`, `iptables-save`, `docker inspect`, `describe`, `get`, `list`).
  La única acción remota es `ssm send-command`, que ejecuta el recolector de solo lectura y
  después borra `/tmp/ne-audit`. Única excepción, sin efecto: la sonda de DSH-01 hace un POST
  a un equipo inexistente con una confirmación inválida, directo a la API del NOC (sin nginx);
  la API lo rechaza antes de tocar nada y solo se guarda el código HTTP.
- El cliente Meraki solo implementa `GET` (no existe método para escribir) y respeta el límite
  de solicitudes, con reintento ante HTTP 429.
- **Secretos:** las contraseñas y claves de FRR se reemplazan por `<oculto>` en la EC2, antes
  de salir. De RADIUS solo se informa si se usa el secreto de ejemplo y cuántos usuarios hay en
  texto plano. La PSK de las VPN y la comunidad SNMP de Meraki se ocultan antes de guardar.
  De `detect-secrets` solo se guarda el archivo y el tipo, nunca el valor.
- **Minimización de datos (Ley 21.719):** de los administradores de Meraki no se guarda el
  correo, solo el nombre, el rol y si tienen 2FA.

## Pruebas

Sin red, sin AWS y sin Meraki (datos simulados):

```powershell
cd 07_Pruebas\Auditoria_Seguridad
..\..\03_Codigo_Fuente\venv\Scripts\python.exe -m pytest -q tests
```

## Estructura

```
auditoria.py              orquestador (línea de comandos)
riesgos_aceptados.yaml    fallas del laboratorio aceptadas, con justificación y fecha de revisión
ne_auditoria/
  recolector_ec2.py       se ejecuta en la EC2 vía SSM (Python 3.6+, solo biblioteca estándar)
  aws.py                  transporte SSM y lectura de la cuenta AWS
  meraki.py               Dashboard API, solo GET
  github.py               gh api y detect-secrets
  reglas.py               línea base: datos → hallazgos con severidad y referencias
  riesgos.py              aplica riesgos_aceptados.yaml a los hallazgos
  informe.py              HTML, CSV y borradores de mensajes
  modelo.py               hallazgo, severidades, responsables, normativa
tests/                    pruebas con datos simulados
```
