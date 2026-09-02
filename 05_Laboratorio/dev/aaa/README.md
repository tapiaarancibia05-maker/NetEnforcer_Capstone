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

## Credenciales lab

| Usuario | Password |
|---------|----------|
| `operador1` | `LabOp1!` |
| `operador2` | `LabOp2!` |

## Acceso autenticado (EC2)

```bash
sudo /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1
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
