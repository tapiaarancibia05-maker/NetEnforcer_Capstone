# 11_Diseño_Dashboard

Dashboard con el diseño NOC de NetEnforcer, conectado al motor (API) del lab. Un solo archivo,
sin build ni dependencias de Node.

- `NetEnforcer_Dashboard.html`: HTML + CSS + JS (incluye la simbología de equipos: switch, firewall, ap, router, pc, server, printer, phone).
- `servir.py`: servidor local (solo Python estándar) que sirve el HTML y reenvía `/api/*` al motor.

## Cómo usarlo en una prueba de laboratorio

1. Tener el motor accesible (la EC2 `netenforcer-lab` encendida, o la API local en `127.0.0.1:8000`).
2. Desde esta carpeta:

```powershell
python servir.py --api http://54.166.12.174      # API del lab en la EC2 (puerto 80, nginx)
python servir.py                                  # API local en http://127.0.0.1:8000
python servir.py --port 5180                      # puerto del dashboard (por defecto 5180)
```

3. Abrir https://localhost:5180/ (requiere certificados TLS, ver `05_Laboratorio/TLS_Dashboard_Local.md`). Enlaces directos: `#topologia`, `#inventario`, `#eventos`,
   `#conectividad`, `#vpn` y `#equipo/r2`.

También sirve abrir el HTML con `?api=http://HOST` (requiere que la API permita CORS desde ese origen).

## De dónde salen los datos (no hay datos de ejemplo)

| Vista | Fuente |
|---|---|
| Inventario, KPIs, gráficos de Inicio | `GET /api/devices` + nodos de `GET /api/topology` |
| Comparación / Source of Truth de un equipo | `GET /api/devices/{id}` (diff) |
| Usuario y evidencia del cambio | `GET /api/attribution` (syslog + RADIUS; hoy r1 y r2) |
| Topología, Conectividad, VPN | `GET /api/topology` (cada 8 s) |
| Eventos de auditoría | Drift vigente de cada equipo + cambios de estado vistos con la página abierta. Una fila por cada línea en drift, con usuario, IP de origen y hora (ver abajo) |

### Atribución por línea (Eventos de auditoría → columna Usuario)

El dashboard lee, dentro de cada host de `GET /api/attribution`, una lista opcional `changes`:

```json
{ "host": "r1", "hasDrift": true, "...": "...",
  "changes": [
    { "operation": "added", "line": "description CAMBIO-OPERADOR1-PRUEBA",
      "user": "operador1", "sourceIp": "10.2.10.10", "ts": "2026-10-17 14:03:40",
      "channel": "ssh", "confidence": "high",
      "evidence": "vtysh[operador1@10.2.10.10]: description CAMBIO-OPERADOR1-PRUEBA" } ] }
```

- `operation` + `line` se emparejan con la línea `added`/`removed` del diff de `GET /api/devices/{id}` (se ignoran los espacios de los bordes).
- `channel`: `ssh` (consola: syslog + RADIUS + registro de comandos) o `meraki` (`configurationChanges`: `adminEmail`, `page`, `label`, `oldValue`, `newValue`).
- `ts` en UTC, igual que `lastCheck`.
- Si una línea no tiene registro, la fila muestra **No identificado**. El motor todavía no entrega `changes`: hay que acordarlo con R2.

Si el motor no responde se muestra un aviso y los contadores quedan en 0; no se inventan datos.

## Cosas a tener en cuenta

- **Sitio Meraki en la topología:** ec2-gw → túnel IPsec → Router ISP (no gestionado) → par HA
  (MX100 Primario y Secundario) → un switch MS bajo cada MX (Perimetral 1 → Primario, Perimetral 2 →
  Secundario, por orden de nombre). El nodo `meraki` de `GET /api/topology` no es un equipo: es la
  configuración de red del par HA, y su estado se ve en la etiqueta del recuadro «Par HA» (clic → detalle).
  Solo los modelos `MX*` entran al par HA; el resto de los nodos `meraki-*` cuelga de los MX.
- El motor no entrega oficinas, severidades ni historial de eventos. El gráfico de Inicio agrupa por
  **sitio** (lab AWS / AFP UNO · Meraki); no hay un gráfico de AP porque no hay APs registrados (queda en 0).
- «Marcar como revisada» solo se guarda en el navegador de quien la usa (no se comparte con el equipo).
- Las horas de los eventos de drift se muestran tal como las entrega el servidor (`lastCheck`).
- Solo dos acciones cambian algo, y solo las dispara un usuario: **Rollback** (cambia el equipo) y
  **Actualizar SoT** (cambia su fuente de verdad). Ver abajo.

## Botones Rollback y Actualizar SoT (contrato propuesto para el backend)

El frontend ya los tiene. El motor todavía no expone estos endpoints: mientras no existan,
los botones muestran el error que devuelva la API, sin inventar datos. Para conectarlo, basta con
que el motor implemente los endpoints de abajo y levantar `python servir.py --api http://<motor>`
(el dashboard llama siempre a `/api/...` en su mismo origen; `servir.py` reenvía al motor).
El frontend se probó contra una API simulada local que cumple este contrato; un ejemplo real de lo
que dejan un rollback y una actualización de SoT está en `registro_acciones/ejemplo_registro_dashboard.jsonl`.

| Botón | Dónde | Endpoint |
|---|---|---|
| **Actualizar SoT** | cabecera del equipo, si tiene SoT (conforme o con drift) | `POST /api/devices/{id}/sot/refresh` |
| **Rollback** | cabecera del equipo, solo con drift | `POST /api/devices/{id}/rollback` |

Los dos son **solo por acción humana** y usan el mismo modal: alerta, lo que va a cambiar, y los
campos Usuario, Nota (≥ 10 caracteres) y «Para confirmar, escribe <id>». En la API, Usuario y Nota
llegan como `operator` y `reason`. No hace falta marcar la alerta antes: **si la acción se aplica,
el dashboard deja la alerta como revisada**; si el usuario cancela o el motor la rechaza, la alerta
queda como estaba.

Cuerpo común (Rollback agrega `reviewed`; Actualizar SoT agrega `fromCommit` / `toCommit`):

```json
{ "trigger": "manual", "confirm": "r1", "operator": "isidora", "reason": "CHG-051 · cambio no autorizado",
  "expectedLastCheck": "2026-10-26 23:01:12",
  "reviewed": { "remove": [" description CAMBIO-OPERADOR1-PRUEBA"], "restore": [" description LINK-R1-R2"] } }
```

El backend **debe volver a validar todo** (el frontend no es una barrera de seguridad), igual en los
dos endpoints: `trigger == "manual"`, `confirm == id`, usuario y nota presentes, y que
`expectedLastCheck` coincida con el último extract (si no, 409: el equipo cambió desde que se revisó).
El rollback además exige que el equipo siga en drift (si no, 409). Ningún proceso automático debe
llamar a estos endpoints. **Cada intento, aplicado o rechazado, se guarda en el registro histórico**
(formato y base de datos en [`registro_acciones/`](registro_acciones/README.md)); el `auditId` de la
respuesta es el `id` de esa fila.

Rollback responde:

```json
{ "status": "applied", "deviceId": "r1", "auditId": "RB-0001", "sotCommit": "4f92580",
  "appliedAt": "2026-10-26 23:44:03", "operator": "isidora",
  "removedLines": ["..."], "restoredLines": ["..."], "verification": { "status": "sync", "lastCheck": "..." } }
```

Actualizar SoT lleva la SoT del equipo a la última versión de Git y lo vuelve a comparar. No toca el
equipo. `GET /api/sot` → última versión `{ commit, branch, author, committedAt, message }`;
`GET /api/devices/{id}` incluye `sot` con la versión del equipo. Responde:

```json
{ "status": "applied", "deviceId": "r3", "auditId": "SOT-0002", "operator": "isidora",
  "previous": { "commit": "4f92580", "...": "..." }, "current": { "commit": "c186e03", "...": "..." },
  "comparedAt": "2026-10-27 01:02:30", "before": "sync", "after": "drift" }
```

`status` es `no_change` si la SoT del equipo ya estaba en la última versión. Los errores van como
`{ "detail": "texto para el usuario" }`.

`servir.py` reenvía los POST a `/api/` solo con `Content-Type: application/json` y desde el mismo
origen (evita que otra página dispare una acción en segundo plano), y le pasa al motor la IP de
origen en `X-Forwarded-For` para el registro.
