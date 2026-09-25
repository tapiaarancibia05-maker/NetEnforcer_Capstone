# Abre tunel SSM a la CLI web de netenforcer-sandbox (ttyd + nginx remoto :7680)
# Puerto local: 17680 (7680 suele estar ocupado por svchost en Windows)
# Uso:
#   .\abrir-cli-web-sandbox.ps1
#   .\abrir-cli-web-sandbox.ps1 -Nodo r1
# Luego la topologia puede usar http://127.0.0.1:17680/r1/

param(
    [string]$Nodo = "",
    [string]$Profile = "cursor",
    [string]$Region = "us-east-1",
    [string]$InstanceId = "i-030df5c146b501406"
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$json = Join-Path $here "ssm-sesion-sandbox-cliweb.json"
$localPort = 17680

Write-Host "Sandbox CLI web -> http://127.0.0.1:$localPort/" -ForegroundColor Cyan
Write-Host "Deja ESTA ventana abierta (tunel SSM). Ctrl+C para cerrar." -ForegroundColor Yellow

if ($Nodo) {
    $url = "http://127.0.0.1:$localPort/$Nodo/"
    Start-Process $url
    Write-Host "Abriendo $url (si el tunel aun no esta listo, refresca en 3s)" -ForegroundColor Green
}

aws ssm start-session --profile $Profile --region $Region --cli-input-json "file://$json"
