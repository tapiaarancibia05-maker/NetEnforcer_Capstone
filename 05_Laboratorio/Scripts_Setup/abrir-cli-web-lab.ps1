# Tunel SSM a la CLI web de netenforcer-lab (ttyd + nginx remoto :7680)
# Puerto local: 17680 (el 7680 de Windows suele estar ocupado por svchost)
# Uso:
#   .\abrir-cli-web-lab.ps1
#   .\abrir-cli-web-lab.ps1 -Nodo r1
# La topologia usa http://127.0.0.1:17680/<nodo>/
# No abras a la vez el tunel de la sandbox: ambos usan el puerto local 17680.

param(
    [string]$Nodo = "",
    [string]$Profile = "cursor",
    [string]$Region = "us-east-1",
    [string]$InstanceId = "i-074bb42f940068d89"
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$json = Join-Path $here "ssm-sesion-lab-cliweb.json"
$localPort = 17680

Write-Host "Lab CLI web -> http://127.0.0.1:$localPort/" -ForegroundColor Cyan
Write-Host "Deja ESTA ventana abierta (tunel SSM). Ctrl+C para cerrar." -ForegroundColor Yellow

if ($Nodo) {
    $url = "http://127.0.0.1:$localPort/$Nodo/"
    Start-Process $url
    Write-Host "Abriendo $url (si el tunel aun no esta listo, refresca en 3s)" -ForegroundColor Green
}

aws ssm start-session --profile $Profile --region $Region --cli-input-json "file://$json"
