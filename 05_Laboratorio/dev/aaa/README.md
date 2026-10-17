# Módulo AAA en el lab canónico (netenforcer-lab)

Integra en la misma topología Containerlab `netenforcer-dev`:

| Nodo | Mgmt | Rol |
|------|------|-----|
| `fw1` | 172.20.20.50 | Firewall Linux + iptables |
| `radius` | 172.20.20.40 | FreeRADIUS |
| `syslog` | 172.20.20.41 | syslog-ng |
| `host-aaa` | 172.20.20.33 | Cliente no confiable (10.2.10.10) |

El core FRR (`r1`–`r4`, `sw1`, `host1`, `host2`) **no cambia** de direccionamiento.
`r1` gana `eth4` hacia `fw1` (10.2.20.2/24) solo para el segmento AAA.

## Credenciales lab (fuera de Git)

Los passwords y el secret RADIUS **no** van al repositorio (auditoría R4 / `.cursorrules` §7).

```bash
cd 05_Laboratorio/dev/aaa/radius
cp authorize.lab.example authorize.lab
cp clients.lab.conf.example clients.lab.conf
# Editar authorize.lab y clients.lab.conf con valores fuertes y únicos.
```

En la EC2, esos archivos viven en `/opt/netenforcer/lab/aaa/radius/` (no
sincronizar secretos al repo). Para pruebas:

```bash
export NE_RADIUS_SECRET='(mismo secret= de clients.lab.conf)'
export NE_USER='operador1'
export NE_PASS='(password de authorize.lab)'
```

Opcional en `/opt/netenforcer/app/.env` (ignorado por Git):

```bash
NE_RADIUS_SECRET=...
NE_USER=operador1
NE_PASS=...
```

## Acceso autenticado (EC2)

```bash
sudo -E /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1
```

## Aplicar baseline fw1 tras redeploy

```bash
sudo docker exec clab-netenforcer-dev-fw1 sh /opt/fw1-baseline-rules.sh
# o copiar script y ejecutar (ver deploy-lab-merged-ec2.sh)
```

## Ver syslog

```bash
sudo docker exec clab-netenforcer-dev-syslog grep -E 'device-auth|device-config' /var/log/messages | tail -20
```

## Origen

Migrado desde `netenforcer-sandbox` (EC2 separada) el 2026-09-01.
Prefijo contenedores: `clab-netenforcer-dev-*` (mismo lab canónico).
