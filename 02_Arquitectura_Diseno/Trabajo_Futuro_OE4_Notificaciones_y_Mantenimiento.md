# Trabajo futuro del OE4: notificación de desviaciones y ventanas de mantenimiento

| Campo | Valor |
|-------|-------|
| **Versión** | 1.0 · 14-11-2026 |
| **Autor** | Giovanni Borzone (R4) |
| **Implementación propuesta** | Isidora Jaramillo (R3, módulo de alertas desde la reunión del 29/10), con apoyo de R4 |
| **Estado** | **Declarado en el proyecto y en el Informe Final como trabajo futuro.** Se implementa antes de la entrega solo con acuerdo del equipo (el código está congelado desde el 08/11). |
| **Relación** | Objetivo Específico 4 (OE4) del Informe; `src/netenforcer/alertas/` (hoy vacío) |

## 1. Contexto

El OE4 del proyecto dice: *«Reducir el tiempo medio de resolución de incidentes (MTTR, Mean Time
To Repair) mediante un pipeline automatizado que filtre mantenimientos programados y notifique
anomalías de impacto»*.

Al 14-11-2026, la solución cumple la parte central del OE4:

- **Detección:** el pipeline detecta una desviación en PRD (Laboratorio Productivo) en 15,5 s en
  promedio con ejecución forzada (catálogo del 13-11-2026: 19 de 19, 0 de 3 falsos positivos).
- **Atribución:** cada desviación queda con el usuario RADIUS (Remote Authentication Dial-In User
  Service) o la cuenta de Meraki que la hizo, la IP (Internet Protocol) de origen y la hora.
- **Resolución:** el operador revierte desde el NOC (Network Operations Center) con **Rollback**
  o aprueba el cambio con **Actualizar SoT** (Source of Truth, fuente de verdad) y su número de
  ticket.

Quedan dos piezas, que este documento deja diseñadas para implementarlas rápido:

| Pieza | Qué falta | Efecto en el MTTR |
|---|---|---|
| **A. Notificación** | Avisar a una persona apenas nace una desviación, sin que tenga el NOC abierto | Acorta el tiempo entre la detección y el inicio de la atención |
| **B. Ventanas de mantenimiento** | Reconocer un cambio que llega dentro de un mantenimiento programado y autorizado, para no tratarlo como incidente | Evita alertas falsas; sin esta pieza, la notificación también sonaría en cada mantenimiento |

Las dos se complementan: se recomienda implementar A y B juntas, o A primero con el aviso de que
los mantenimientos todavía generan alertas.

## 2. Dónde se conectan en el código actual

| Elemento | Archivo | Para qué sirve aquí |
|---|---|---|
| Barrido del NOC | `03_Codigo_Fuente/src/netenforcer/dashboard/audit_log.py`, `scan()` y `Scanner` (cada 20 s, iniciado en `dashboard/api.py`) | Es el momento en que una desviación pasa a ser un evento del historial |
| Alta de hallazgos nuevos | `audit_log.sync()`: `store.insert({...})` devuelve el `event_id` (`DR-MMDD-NNN`) | **Punto único de integración** para notificar y para marcar el mantenimiento |
| Candado de arranque | `sync(..., booting=True)` no guarda hallazgos mientras el lab arranca | La notificación hereda este comportamiento: no hay avisos durante el arranque |
| Atribución tardía | `fill_attribution()` y `_late_attribution()` completan el usuario después | El aviso puede esperar algunos segundos para salir con el usuario |
| Severidad | `diff_engine/classify.py`, `classify_line(line, kind=...)`; `kind` sale de `config/sot_registry.get_entry(host_id)` | Permite avisar solo las severidades alta y media |
| Configuración | `config/settings.py` (`Settings`, lee el `.env` de la EC2) | Variables nuevas del canal y del token |
| Tabla del historial | `05_Laboratorio/dev/propuesta_ha/db-sot/init/05_audit_events.sql` | Columna nueva para el ticket de mantenimiento (pieza B) |
| Módulo de alertas | `src/netenforcer/alertas/__init__.py` (vacío: «Notificaciones Slack/Teams (Fase 5)») | Aquí va el código nuevo |

**Recomendación de diseño:** `sync()` sigue siendo una función sin efectos externos. Se le agrega
una lista de los eventos nuevos (`event_id` y `Finding`) en su resultado, y es `scan()` quien llama
a `alertas.notificar(...)` después de `sync()`. Así, las pruebas actuales de `sync()` no cambian y
una falla del canal nunca detiene el barrido.

## 3. Pieza A: notificación de desviaciones

### 3.1 Reglas de comportamiento

1. Se avisa solo lo **nuevo**: un evento `drift` o `enlace` recién insertado. Un hallazgo que sigue
   abierto no se vuelve a avisar en cada barrido.
2. Severidad mínima configurable (por defecto **media**): una línea de severidad baja no genera un
   aviso.
3. **Agrupación:** todos los eventos nuevos de un mismo barrido van en **un solo mensaje** por
   equipo (un drift en lote de 5 equipos genera 5 líneas en un mensaje, no 20 mensajes).
4. **Espera de atribución:** el aviso sale cuando el evento tiene usuario o, como máximo, 60 s
   después (3 barridos). Si a los 60 s sigue sin usuario, sale con «usuario: en búsqueda».
5. Nunca durante el arranque del lab (`booting`) ni para eventos dentro de una ventana de
   mantenimiento vigente (pieza B).
6. Si el canal falla (sin red, token inválido, límite de envíos), se registra en el log con
   `logger.warning` y el barrido continúa. Se reintenta una vez en el barrido siguiente.
7. **Contenido mínimo y sin datos sensibles:** ambiente, equipo, severidad, operación y línea, usuario,
   hora de Chile, `event_id` y enlace al NOC. Nunca IP públicas reales, claves, PSK (Pre-Shared Key)
   ni la configuración completa del equipo: el mensaje sale a un servicio externo.

Ejemplo del mensaje:

```text
⚠️ NetEnforcer · PRD — desviación ALTA en r1
➖ neighbor 203.0.113.1 route-map RM-ISP-IN in
Usuario: giovanni (RADIUS) · 13/11 17:30 · DR-1113-047
Ver en el NOC: https://netenforcer.duckdns.org (pestaña Historial)
```

### 3.2 Opciones de canal

| Opción | Cómo se recibe | Configuración | Ventajas | Limitaciones | Uso recomendado |
|---|---|---|---|---|---|
| **Telegram** (Bot API) | Mensaje en un grupo «NetEnforcer – Alertas» | Bot creado con @BotFather; `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` | Gratis, en minutos, sin cuenta corporativa; llega al teléfono | Servicio externo y de uso personal; límite de envío por grupo (del orden de 20 mensajes por minuto) | **Laboratorio del proyecto** |
| **Microsoft Teams** (Workflows) | Mensaje en un canal de Teams | Flujo «enviar al canal cuando se recibe una solicitud de webhook» en la app Workflows; entrega una URL | Es la herramienta corporativa habitual; queda dentro del tenant de la empresa | Requiere una cuenta de Microsoft 365 con Teams | **Implementación real en AFP UNO** |
| **Slack** (Incoming Webhook) | Mensaje en un canal de Slack | App de Slack con *Incoming Webhooks*; entrega una URL | Simple, mensaje JSON | Requiere un espacio de trabajo de Slack | Alternativa |
| **Correo** (SMTP = Simple Mail Transfer Protocol) | Correo a la mesa de ayuda | Servidor SMTP, usuario y clave | No depende de una app | Más lento y se pierde entre correos | Respaldo |
| **Sistema de tickets** (por ejemplo, GLPI o Jira Service Management) | Ticket abierto automáticamente con el diff | URL de la API y token | Deja el incidente en el flujo formal de la empresa | Requiere el sistema de tickets del cliente | Trabajo futuro con AFP UNO |

**Decisión sugerida:** implementar una interfaz común y **Telegram** primero (prueba en el lab);
dejar Teams como segunda implementación de la misma interfaz.

### 3.3 Diseño del código

Archivos nuevos en `src/netenforcer/alertas/`:

```python
# alertas/base.py
from dataclasses import dataclass
from typing import Protocol


@dataclass
class Aviso:
    ambiente: str          # "PRD"
    host_id: str           # "r1"
    severidad: str         # "high" | "medium" | "low"
    lineas: list[str]      # ["➖ neighbor ... in", "➕ ..."]
    usuario: str | None
    hora_chile: str        # "13/11 17:30"
    event_ids: list[str]   # ["DR-1113-047"]
    enlace_noc: str        # URL pública del NOC (sin IP pública)


class Canal(Protocol):
    def enviar(self, aviso: Aviso) -> None: ...
```

```python
# alertas/telegram.py
import httpx  # ya es dependencia del proyecto (pyproject.toml)

from netenforcer.alertas.base import Aviso
from netenforcer.alertas.formato import formatear

_URL = "https://api.telegram.org/bot{token}/sendMessage"


class CanalTelegram:
    def __init__(self, token: str, chat_id: str, timeout: float = 5.0) -> None:
        self._token, self._chat_id, self._timeout = token, chat_id, timeout

    def enviar(self, aviso: Aviso) -> None:
        texto = formatear(aviso)  # función común en alertas/formato.py
        r = httpx.post(
            _URL.format(token=self._token),
            json={"chat_id": self._chat_id, "text": texto, "disable_web_page_preview": True},
            timeout=self._timeout,
        )
        r.raise_for_status()  # el llamador captura y registra la falla
```

```python
# alertas/__init__.py
def canal_desde(settings) -> Canal | None:
    """Devuelve el canal configurado o None si las alertas están apagadas."""
    if settings.alert_channel == "telegram" and settings.telegram_bot_token:
        return CanalTelegram(settings.telegram_bot_token, settings.telegram_chat_id)
    if settings.alert_channel == "teams" and settings.teams_workflow_url:
        return CanalTeams(settings.teams_workflow_url)
    return None


def notificar(nuevos, settings, store) -> int:
    """Agrupa por equipo, filtra severidad y mantenimiento, espera atribución y envía."""
    ...
```

Cambios en el código existente:

| Archivo | Cambio |
|---|---|
| `config/settings.py` | Campos nuevos: `alert_channel: str = ""` (apagado por defecto), `alert_min_severity: str = "medium"`, `telegram_bot_token: str = ""`, `telegram_chat_id: str = ""`, `teams_workflow_url: str = ""`, `noc_public_url: str = ""` |
| `dashboard/audit_log.py` | `sync()` devuelve también la lista de eventos nuevos; `scan()` llama a `alertas.notificar(...)` dentro de un `try/except` propio |
| `.env.ec2.example` | Las variables nuevas, **sin valores** |

Con `alert_channel` vacío, el comportamiento actual no cambia: la mejora se puede desplegar
apagada y encenderse solo con el `.env`.

### 3.4 Pasos de implementación

1. **Crear el bot (5 min):** en Telegram, hablar con @BotFather → `/newbot` → nombre
   «NetEnforcer Alertas» y usuario terminado en `bot`. Guardar el token **solo** en el gestor de
   contraseñas.
2. **Crear el grupo y obtener el `chat_id` (5 min):** crear el grupo «NetEnforcer – Alertas», agregar
   el bot y a los cuatro integrantes, escribir un mensaje y abrir
   `https://api.telegram.org/bot<TOKEN>/getUpdates`; el `chat.id` del grupo es un número negativo.
3. **Código (≈ 1 h):** `alertas/base.py`, `formato.py`, `telegram.py` y `__init__.py`; ajustes en
   `settings.py` y `audit_log.py` según 3.3.
4. **Pruebas automáticas (≈ 30 min)**, con datos simulados y `monkeypatch` sobre `httpx.post` (la
   CI nunca llama a Telegram):
   - un drift nuevo de severidad alta genera un envío con el texto esperado;
   - un hallazgo ya abierto no se vuelve a enviar;
   - severidad baja no se envía;
   - un lote de 5 equipos en un barrido genera un mensaje por equipo;
   - durante el arranque no se envía;
   - si `httpx.post` lanza un error, `scan()` termina igual y registra la advertencia;
   - sin `alert_channel` no se envía nada.
5. **Revisiones locales** (lo mismo que la CI): en `03_Codigo_Fuente/`,
   `black --check --line-length 100 src tests`, `flake8 --max-line-length 100 src tests` y
   `pytest` (cobertura ≥ 80 %).
6. **Secretos (15 min):** guardar el token en SSM (AWS Systems Manager) Parameter Store como
   `SecureString`, por ejemplo `/netenforcer/prd/telegram-bot-token`, y copiarlo al `.env` de la
   EC2 en el despliegue. Nunca en Git; revisar que el escaneo de secretos de la CI siga en verde.
7. **PR (Pull Request) a `main`** con su entrada en `BITACORA.md`, revisión de otro integrante y CI en
   verde.
8. **Despliegue en PRD (≈ 30 min)**, como los despliegues anteriores del NOC: respaldo en
   `/opt/netenforcer/backups/alertas-<fecha>/`, código por SSM (`gen-ssm-sync-app-code.py`),
   variables en `/opt/netenforcer/app/03_Codigo_Fuente/.env` y
   `systemctl restart netenforcer-api`.
9. **Prueba real (≈ 15 min):** inyectar `DRIFT-R1-BGP-01` desde la consola R4, medir el tiempo
   desde la inyección hasta el mensaje en el teléfono, revertir y registrar el resultado en
   `07_Pruebas/Resultados/`.
10. **Reversión:** dejar `ALERT_CHANNEL=` vacío en el `.env` y reiniciar `netenforcer-api`
    (sin tocar el código), o restaurar el respaldo del paso 8.

### 3.5 Criterio de aceptación

- Una desviación de severidad alta en PRD llega al grupo en **menos de 60 s** desde la inyección,
  con el usuario que la hizo.
- Los controles negativos del catálogo (NEG-R1-01, NEG-FW1-02, NEG-ACC1-03) no generan mensajes.
- Un drift en lote genera un mensaje por equipo y no uno por línea.

## 4. Pieza B: ventanas de mantenimiento

### 4.1 Comportamiento esperado

Una ventana de mantenimiento declara, **antes** del cambio, qué equipos se pueden modificar, entre
qué horas y con qué ticket. Ejemplo:

| Caso | ¿Hay ventana vigente? | Qué hace el motor |
|---|---|---|
| Se cambia el filtro BGP (Border Gateway Protocol) de **r1** el sábado a las **02:30** | Sí: CHG-1234, r1, de 02:00 a 04:00 | Registra el evento marcado «en mantenimiento CHG-1234» y **no envía alerta** |
| Se cambia el filtro de **r1** el sábado a las **05:00** | No: la ventana terminó a las 04:00 | Evento normal y **alerta** |
| Se cambia **fwa** el sábado a las **02:30** | No: fwa no está en el ticket | Evento normal y **alerta** |
| Termina la ventana y **r1** sigue distinto de la fuente de verdad | — | Recordatorio: «CHG-1234 terminó: aprobar con Actualizar SoT o revertir» |

La ventana **no aprueba** el cambio: al terminar, el operador igual decide con Actualizar SoT o
Rollback. Así se mantiene la regla del proyecto de que todo cambio entra a la fuente de verdad con
ticket.

### 4.2 Opciones para declarar las ventanas

| Opción | Dónde | Ventajas | Limitaciones | Recomendación |
|---|---|---|---|---|
| **A. Archivo en la SoT** | `04_Source_of_Truth/mantenimientos.yaml`, por PR a la rama de la SoT | Queda versionado y revisado en Git (GitOps); no requiere pantalla nueva | Declarar una ventana exige una PR | **Primera versión** |
| **B. Tabla en Postgres y formulario en el NOC** | Tabla `maintenance_windows` en db-sot; formulario «Programar mantenimiento» (rol administrador) | Más cómodo para el operador; queda en el historial con usuario | Más trabajo en el NOC (R3) y en los roles | Segunda versión |
| **C. Sistema de tickets del cliente** | Se consulta la API del sistema de cambios de AFP UNO | Una sola fuente para los cambios aprobados | Depende del sistema del cliente | Implementación real |

Formato propuesto para la opción A:

```yaml
# 04_Source_of_Truth/mantenimientos.yaml
- ticket: CHG-1234
  equipos: [r1, r2]
  desde: 2026-11-21T02:00:00-03:00   # hora de Chile con su desfase
  hasta: 2026-11-21T04:00:00-03:00
  responsable: constanza
  motivo: Actualizar el filtro de prefijos hacia ISP1
```

Validaciones (en la CI y al leer el archivo): ticket obligatorio; `hasta` posterior a `desde`;
**duración máxima de 8 h** (una ventana de días anularía el control); equipos existentes en el
inventario; fechas con zona horaria.

### 4.3 Diseño del código

- `alertas/mantenimiento.py`: `cargar_ventanas(settings) -> list[Ventana]` y
  `ventana_vigente(host_id, cuando, ventanas) -> Ventana | None`.
- `audit_log.sync()`: antes de `store.insert`, si hay ventana vigente para el equipo, se agrega
  `"maintenance_ticket": ventana.ticket` a la fila; `notificar()` omite esos eventos.
- Migración de la tabla (db-sot):

```sql
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS maintenance_ticket TEXT;
```

  y la misma columna en `05_audit_events.sql`, para que un lab nuevo la tenga desde el inicio.
- NOC (R3): etiqueta «En mantenimiento CHG-1234» en el historial y en el equipo; filtro por ticket.
- Recordatorio al cierre: en `scan()`, si una ventana terminó y quedan eventos abiertos con su
  ticket, se envía un único aviso de recordatorio.

### 4.4 Pasos de implementación

1. Crear `mantenimientos.yaml` vacío (`[]`) en la SoT de PRD por PR (≈ 15 min).
2. `alertas/mantenimiento.py` con la carga, las validaciones y `ventana_vigente` (≈ 1 h).
3. Migración de `audit_events` y ajuste de `sync()` (≈ 45 min).
4. Etiqueta y filtro en el NOC (≈ 1 h, R3).
5. Pruebas automáticas (≈ 45 min): los cuatro casos de 4.1, la ventana de más de 8 h rechazada, las
   fechas sin zona horaria rechazadas y el archivo ausente (= sin ventanas).
6. Revisiones locales, PR con `BITACORA.md`, despliegue en PRD con respaldo (como en 3.4) y
   migración con `ALTER TABLE` respaldando antes la tabla (`pg_dump -t audit_events`).
7. Prueba real: declarar una ventana de 30 min para r1, inyectar `DRIFT-R1-BGP-01` dentro y fuera
   de la ventana y en fwa; revisar los tres resultados de 4.1 y registrar en `07_Pruebas/Resultados/`.
8. Reversión: vaciar `mantenimientos.yaml`; la columna nueva puede quedar (es opcional y no rompe
   nada).

### 4.5 Criterio de aceptación

Los cuatro casos de la tabla 4.1 se comportan como se describe en PRD, y la ventana no aprueba
ningún cambio por sí sola.

## 5. Orden sugerido, esfuerzo y decisión del equipo

| Orden | Pieza | Responsable | Esfuerzo estimado | Requisito |
|---|---|---|---|---|
| 1 | A. Notificación por Telegram | R3 (con apoyo de R4) | ≈ 3 h, con la prueba en PRD | Acuerdo del equipo (código congelado desde el 08/11) |
| 2 | B. Ventanas de mantenimiento, opción A | R3 y R4 | ≈ 3–4 h | Pieza A desplegada |
| 3 | A. Canal Teams | R3 | ≈ 1 h | Cuenta de Microsoft 365 |
| 4 | B. Opción B o C | R3 | Según el cliente | Trabajo futuro con AFP UNO |

Si el equipo no las implementa antes de la entrega, el Informe Final las declara como trabajo
futuro del OE4 y este documento queda como su diseño.
