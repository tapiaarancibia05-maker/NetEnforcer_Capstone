# db-sot — historial auxiliar de promotes (QA / topología HA)

Postgres **detrás de `fw1`** para registrar cada `netenforcer sot promote`.
**No sustituye** la Source of Truth: el versionado canónico sigue en Git
(`04_Source_of_Truth/`, ramas `main` / `qa/sot`).

## Direccionamiento

| Plano | Dirección | Uso |
|-------|-----------|-----|
| Gestión (clab) | `172.20.20.42:5432` | Motor NetEnforcer en la EC2 (`SOT_HISTORY_DSN`) |
| Datos (vía fw1 eth5) | `10.2.50.10:5432` | Clientes dentro del lab (núcleo → fw1 → db-sot) |
| Gateway fw1 | `10.2.50.1` | eth5 de fw1 |

Enlace Containerlab: `fw1:eth5` ↔ `db-sot:eth1`.

## Credenciales (lab)

Usuario/BD por defecto del contenedor: `netenforcer` / `sot_history`.

La contraseña **no va en Git**. En la EC2:

1. Definir `NE_POSTGRES_PASSWORD` en `/etc/netenforcer/secretos.env` (modo `600`).
2. Containerlab la inyecta en `lab.clab.yml` vía `${NE_POSTGRES_PASSWORD}`.
3. Armar el DSN en `/opt/netenforcer/app/.env` (nunca en Git):

```bash
# Sustituye <secreto> por el valor de NE_POSTGRES_PASSWORD (solo en la EC2).
SOT_HISTORY_DSN=postgresql://netenforcer:<secreto>@172.20.20.42:5432/sot_history
# Login del NOC: rol con permisos mínimos (provision-auth-db-ec2.sh).
# AUTH_DSN=postgresql://netenforcer_auth:<secreto_auth>@172.20.20.42:5432/sot_history
```

Si `SOT_HISTORY_DSN` está vacío, el promote **no falla**: solo omite el registro.
Si `AUTH_DSN` está vacío, la API de login usa `SOT_HISTORY_DSN` (mismo usuario). En QA
preferimos el rol `netenforcer_auth` (script `provision-auth-db-ec2.sh`).

## Despliegue en sandbox QA

1. Crear directorio de datos en el host (persistencia):

   ```bash
   sudo mkdir -p /opt/netenforcer/lab/db-sot/data
   sudo chown -R 999:999 /opt/netenforcer/lab/db-sot/data   # UID postgres
   ```

2. Redeploy de la topología HA (`lab.clab.yml` de `propuesta_ha`) para crear
   el nodo `db-sot` y el enlace a `fw1:eth5`.

3. Aplicar IPs de datos (`netns-addr.conf` incluye `fw1 eth5` y `db-sot eth1`).

4. Restaurar reglas fw1 con `fw/fw1.rules` (FORWARD TCP/5432 hacia `10.2.50.10`).

5. Verificar:

   ```bash
   docker exec clab-netenforcer-dev-db-sot pg_isready -U netenforcer -d sot_history
   # Desde la EC2 (mgmt):
   psql "$SOT_HISTORY_DSN" -c 'SELECT count(*) FROM sot_promote_events;'
   ```

## Esquema

| Archivo | Tabla | Rol |
|---------|-------|-----|
| `init/01_schema.sql` | `sot_promote_events` | Legacy: solo promotes |
| `init/02_change_control.sql` | `change_control_events` | **Expediente PMBOK**: promote **y** rollback (operador, nota, diff) |
| `init/03_auth.sql` | `auth_*`, `sot_update_requests` | Login del NOC (sin tocar el expediente) |
| `init/04_auth_grants.sql` | grants a `netenforcer_auth` | Permisos mínimos para `AUTH_DSN` |

En volúmenes ya creados, aplicar la migración a mano:

```bash
docker exec -i clab-netenforcer-dev-db-sot \
  psql -U netenforcer -d sot_history < init/02_change_control.sql
# Login (tablas + rol AUTH_DSN):
sudo bash 05_Laboratorio/Scripts_Setup/provision-auth-db-ec2.sh
```

Consulta del libro de cambios:

```bash
psql "$SOT_HISTORY_DSN" -c \
  "SELECT created_at, action, host_id, operator, ticket, status, verification_status
   FROM change_control_events ORDER BY id DESC LIMIT 10;"
```
