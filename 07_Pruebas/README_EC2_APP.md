# NetEnforcer — App en EC2 (pipeline + API)

Despliega el motor **extract + diff + atribucion** y la **API FastAPI** en
`netenforcer-lab`, en la misma VM que Containerlab (ADR-001-A).

## Arquitectura

```
EC2 netenforcer-lab
├── Containerlab (r1..fw1)
├── cron */5  → netenforcer pipeline
├── systemd   → uvicorn :8000 (API)
└── /var/lib/netenforcer/  (diff + atribucion JSON)
```

## Desde tu PC (primera vez)

```powershell
cd 07_Pruebas
.\deploy-ec2-app.ps1
```

Requisitos:
- EC2 encendida (el script la enciende si hace falta)
- Repo en GitHub accesible desde la EC2 (`git clone`)
- Perfil AWS `cursor`

Solo ejecutar pipeline una vez:

```powershell
.\deploy-ec2-app.ps1 -SoloPipeline
```

## En la EC2 (manual)

```bash
export APP_ROOT=/opt/netenforcer/app
bash /opt/netenforcer/install-netenforcer-ec2.sh
bash /opt/netenforcer/netenforcer-pipeline-ec2.sh
curl -s http://127.0.0.1:8000/api/devices
curl -s http://127.0.0.1:8000/api/attribution
```

## CLI nuevos

| Comando | Uso |
|---------|-----|
| `netenforcer extract --monitored` | Solo hosts con SoT (r1-r4, sw1, fw1) |
| `netenforcer pipeline` | Extract + diff + atribucion (cron EC2) |
| `netenforcer informe --syslog-docker` | Atribucion leyendo syslog local en EC2 |

## API (contrato para Isidora)

Ver `03_Codigo_Fuente/src/netenforcer/dashboard/API.md`

- `GET /api/devices`
- `GET /api/devices/{id}`
- `GET /api/attribution`
- `GET /api/devices/{id}/attribution?refresh=true`

## SoT desde GitHub (GitOps)

Antes de cada pipeline/cron, la EC2 actualiza `04_Source_of_Truth/` desde
GitHub (`sync-sot-github-ec2.sh`).

1. Commitea y pushea cambios de SoT a `main`
2. En la EC2, configura PAT read-only en `/opt/netenforcer/app/.env`:
   ```
   GITHUB_TOKEN=ghp_...
   NETENFORCER_GIT_BRANCH=main
   ```
3. El cron/pipeline hace: sync SoT → extract → diff → atribucion

En tu PC: `git pull` y usas la misma carpeta `04_Source_of_Truth/`.

## Variables `.env` en EC2

Plantilla: `03_Codigo_Fuente/.env.ec2.example` → copiar a `/opt/netenforcer/app/.env`

## Logs

| Archivo | Contenido |
|---------|-----------|
| `/var/log/netenforcer/pipeline.log` | Salida del cron |
| `/var/lib/netenforcer/pipeline/last_run.json` | Ultimo resumen |
| `/var/lib/netenforcer/attribution/latest.json` | Atribucion para la API |

## Proximo paso (R1 + R3)

- nginx sirviendo `dashboard-frontend/dist` + proxy `/api` → `:8000`
- Anadir origen CORS en `.env` (`DASHBOARD_CORS_ORIGINS`)
