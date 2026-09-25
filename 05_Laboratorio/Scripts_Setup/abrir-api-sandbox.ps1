# Tunel SSM a la API FastAPI de netenforcer-sandbox (uvicorn :8000)
# Uso:
#   .\abrir-api-sandbox.ps1
# Dashboard local: http://127.0.0.1:5173  -> API http://127.0.0.1:8000

param(
    [string]$Profile = "cursor",
    [string]$Region = "us-east-1",
    [string]$InstanceId = "i-030df5c146b501406"
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$json = Join-Path $here "ssm-sesion-sandbox-api.json"

Write-Host "Sandbox API -> http://127.0.0.1:8000/docs" -ForegroundColor Cyan
Write-Host "Deja ESTA ventana abierta (tunel SSM). Ctrl+C para cerrar." -ForegroundColor Yellow

aws ssm start-session --profile $Profile --region $Region --cli-input-json "file://$json"
