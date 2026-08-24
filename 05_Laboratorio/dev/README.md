# Laboratorio de desarrollo local (Containerlab)

**Lab en esta PC (Docker Desktop):** 4 routers FRR + 1 switch L3 (FRR) + 2 hosts Alpine.

Nokia SR Linux no se usa aquí (no bootea en Docker Desktop). `sw1` es un **L3 switch** con FRR/OSPF.

Management: `172.20.20.0/24`.

## Desplegar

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
host1 ---- r1 -------- r2 ---- host2
            |          |
           r3 -------- r4
            |          |
            +--- sw1 --+
```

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

SoT: `04_Source_of_Truth/frr/`.

## Extraer configs

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\03_Codigo_Fuente
.\venv\Scripts\activate
netenforcer extract --all
```

Lab en **AWS** (extract por SSM, diff en el PC):  
[`07_Pruebas/Manual_Pruebas_R2_AWS.md`](../../07_Pruebas/Manual_Pruebas_R2_AWS.md)

Vista web de la topología: abre `topologia.html` (doble clic) o, para la UI oficial de Containerlab, ejecuta `05_Laboratorio/Scripts_Setup/abrir-web-containerlab.ps1` y luego `http://127.0.0.1:50080`.
