# Extract + diff contra Laboratorio Productivo (PRD) AWS (netenforcer-lab)

**Entrada rápida:** [`CLI_PASO_A_PASO.md`](./CLI_PASO_A_PASO.md) — guía completa paso a paso.

```powershell
cd 07_Pruebas
.\probar-cli.ps1
```

Atajo para el pipeline del diff engine sin repetir pasos manuales.

## Requisito

- AWS CLI perfil `cursor`
- venv en `03_Codigo_Fuente/venv`
- SoT en `04_Source_of_Truth/` (FRR: `frr/*.conf`, firewall: `fw1/fw1.rules`)
- EC2 **netenforcer-lab** (`i-074bb42f940068d89`) — lab unificado FRR + AAA

> **No uses** `netenforcer extract --all` desde el PC contra AWS: Docker no ve los
> contenedores de la EC2. El extract va por **SSM** (script abajo).

## Un comando (recomendado)

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\07_Pruebas
Set-ExecutionPolicy -Scope Process Bypass -Force
.\probar-r2-aws.ps1
```

Hace: encender VM (si hace falta) → salud Docker/OSPF → extract vía SSM →
`netenforcer diff --all` en tu PC.

## Solo diff (si ya tienes extracts recientes)

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\03_Codigo_Fuente
.\venv\Scripts\netenforcer.exe diff --all
```

## Tras stop/start de la EC2

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\05_Laboratorio\Scripts_Setup
python gen-ssm-upload-merged-lab.py
python gen-ssm-fix-merged-lab.py
# Enviar cada JSON con aws ssm send-command a i-074bb42f940068d89
```

Luego vuelve a `.\probar-r2-aws.ps1`.

## Sandbox

`netenforcer-sandbox` está **apagada** (ahorro créditos). Todo el trabajo va en
**netenforcer-lab**.
