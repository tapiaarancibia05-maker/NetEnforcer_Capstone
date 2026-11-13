# Laboratorio Containerlab (YAML compartido)

**Laboratorio Productivo (PRD) del equipo (desde 25 ago 2026):** EC2 AWS (`netenforcer-lab`, Containerlab nativo).  
Ahí se actualiza topología, configs en vivo, nodos nuevos y demos. El PC = Cursor/Git/`netenforcer diff` o `07_Pruebas/probar-r2-aws.ps1`.

**Desde 2026-09-01:** el Laboratorio Productivo (PRD) incluye el **módulo AAA** (fw1, RADIUS, syslog, host-aaa) integrado en la misma topología — antes vivía solo en `netenforcer-sandbox`.

**Esta carpeta:** el mismo `lab.clab.yml` / SoT FRR + `aaa/` para firewall/auth. El deploy en Docker Desktop abajo es **opcional** (respaldo offline), no la fuente de verdad del lab.

Topología: 4 routers FRR + 1 switch L3 (FRR) + 2 hosts Alpine + **fw1 + RADIUS + syslog + host-aaa**.  
Nokia SR Linux no bootea en Docker Desktop; `sw1` es FRR L3. En AWS, Nokia/firewall quedan para fases posteriores (créditos).

Management: `172.20.20.0/24` (dentro de Docker/clab, no es CIDR de la VPC).

## Desplegar en EC2 (lab unificado)

```bash
# En netenforcer-lab vía SSM (desde el PC, tras generar JSON):
cd 05_Laboratorio/Scripts_Setup
python gen-ssm-upload-merged-lab.py
python gen-ssm-deploy-merged-lab.py   # deploy + clab --reconfigure
# Si FRR/RADIUS fallan, post-fix:
python gen-ssm-fix-merged-lab.py
```

Archivos en la EC2: `/opt/netenforcer/lab/` (`lab.clab.yml`, `aaa/`, `sot/frr/`).

## Desplegar local (Docker Desktop, opcional)

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\05_Laboratorio\dev
docker run --rm --privileged --network host --pid host `
  -v /var/run/docker.sock:/var/run/docker.sock `
  -v "${PWD}:/lab" -w /lab `
  --entrypoint /usr/bin/containerlab `
  ghcr.io/srl-labs/clab deploy -t lab.clab.yml
```

Después del deploy, copiar configs (`frr/*.conf` y `frr/daemons.conf`) con `docker cp` y `vtysh -b`. En Docker Desktop el bind-mount de archivos a `/etc/frr` falla.

No usar `docker restart` en nodos FRR (corta los veth).

## Topología

```
                    host-aaa ---- fw1 ---- r1 -------- r2 ---- host2
                                  |  \     |          |
                               radius syslog r3 -------- r4
                                            |          |
host1 ---- r1 (eth2)                        +--- sw1 --+
```

**Core FRR** (sin cambios de IP desde ago 2025):

```
host1 ---- r1 -------- r2 ---- host2
            |          |
           r3 -------- r4
            |          |
            +--- sw1 --+
```

**Módulo AAA** (añadido sep 2026): `host-aaa` → `fw1` → `r1:eth4` (10.2.20.0/24); `fw1` enlaza `radius` y `syslog`.  
Detalle: [`aaa/README.md`](aaa/README.md).

OSPF area 0 en todos los enlaces entre r1–r4 y sw1. Las LAN hacia host1/host2 no anuncian OSPF.

| Nodo | Mgmt | Data plane |
|------|------|------------|
| r1 | 172.20.20.21 | 10.1.12.1 (r2), 10.1.13.1 (host1), 10.1.14.1 (r3) |
| r2 | 172.20.20.22 | 10.1.12.2 (r1), 10.1.23.1 (host2), 10.1.24.1 (r4) |
| r3 | 172.20.20.23 | 10.1.14.2 (r1), 10.1.34.1 (r4), 10.1.35.1 (sw1) |
| r4 | 172.20.20.24 | 10.1.24.2 (r2), 10.1.34.2 (r3), 10.1.45.1 (sw1) |
| sw1 | 172.20.20.25 | 10.1.35.2 (r3), 10.1.45.2 (r4) |
| host1 | 172.20.20.31 | 10.1.13.10 |
| host2 | 172.20.20.32 | 10.1.23.10 |
| host-aaa | 172.20.20.33 | 10.2.10.10 (LAN no confiable) |
| radius | 172.20.20.40 | — |
| syslog | 172.20.20.41 | — |
| fw1 | 172.20.20.50 | 10.2.10.1 (LAN), 10.2.20.1 (hacia r1) |

SoT: `04_Source_of_Truth/frr/`; fw1 baseline: `dev/aaa/sot/fw1-baseline.rules`.

## Acceso autenticado (EC2)

```bash
sudo /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1
```

## Extraer configs

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\03_Codigo_Fuente
.\venv\Scripts\activate
netenforcer extract --all
```

Lab en **AWS** (extract por SSM, diff en el PC):  
[`07_Pruebas/Manual_Pruebas_R2_AWS.md`](../../07_Pruebas/Manual_Pruebas_R2_AWS.md)

Vista web de la topología: abre `topologia.html` (doble clic) o, para la UI oficial de Containerlab, ejecuta `05_Laboratorio/Scripts_Setup/abrir-web-containerlab.ps1` y luego `http://127.0.0.1:50080`.
