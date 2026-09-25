# Levanta netenforcer-sandbox en conjunto: EC2 + tuneles SSM + dashboard local.
# Uso (PowerShell, desde esta carpeta o con ruta completa):
#   Set-ExecutionPolicy -Scope Process Bypass -Force
#   .\levantar-sandbox-completo.ps1
#
# Deja abiertas 2 ventanas de tunel (API :8000, CLI web :17680).
# Opcional: tercera ventana con Vite (:5173).

param(
    [string]$Profile = "cursor",
    [string]$Region = "us-east-1",
    [string]$InstanceId = "i-030df5c146b501406",
    [switch]$SinDashboard,
    [switch]$SinBrowser
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path (Split-Path $here -Parent) -Parent
$frontend = Join-Path $repoRoot "03_Codigo_Fuente\dashboard-frontend"

function Wait-SsmOnline {
    param([int]$MaxAttempts = 24)
    for ($i = 0; $i -lt $MaxAttempts; $i++) {
        $ping = aws ssm describe-instance-information `
            --profile $Profile --region $Region `
            --filters "Key=InstanceIds,Values=$InstanceId" `
            --query "InstanceInformationList[0].PingStatus" --output text 2>$null
        if ($ping -eq "Online") { return $true }
        Write-Host "SSM aun no Online ($($i + 1)/$MaxAttempts)..." -ForegroundColor DarkYellow
        Start-Sleep -Seconds 8
    }
    return $false
}

function Wait-LocalPort {
    param([int]$Port, [int]$Seconds = 45)
    for ($i = 0; $i -lt $Seconds; $i++) {
        $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
        if ($conn) { return $true }
        Start-Sleep -Seconds 1
    }
    return $false
}

function Start-TunnelWindow {
    param([string]$ScriptName, [string]$Title)
    $scriptPath = Join-Path $here $ScriptName
    Start-Process powershell -ArgumentList @(
        "-NoExit",
        "-Command",
        "`$Host.UI.RawUI.WindowTitle = '$Title'; Set-Location '$here'; & '$scriptPath'"
    )
}

Write-Host "=== NetEnforcer sandbox — arranque completo ===" -ForegroundColor Cyan

$state = aws ec2 describe-instances --profile $Profile --region $Region `
    --instance-ids $InstanceId `
    --query "Reservations[0].Instances[0].State.Name" --output text

Write-Host "Estado EC2: $state" -ForegroundColor Gray

if ($state -eq "stopped") {
    Write-Host "Encendiendo netenforcer-sandbox ($InstanceId)..." -ForegroundColor Yellow
    aws ec2 start-instances --profile $Profile --region $Region --instance-ids $InstanceId | Out-Null
    aws ec2 wait instance-running --profile $Profile --region $Region --instance-ids $InstanceId
    $state = "running"
}

if ($state -ne "running") {
    throw "La instancia no esta en estado usable: $state"
}

Write-Host "Esperando agente SSM..." -ForegroundColor Yellow
if (-not (Wait-SsmOnline)) {
    throw "SSM no quedo Online. Espera 1 minuto y vuelve a ejecutar este script."
}

Write-Host "Abriendo tuneles SSM (ventanas separadas)..." -ForegroundColor Yellow
Start-TunnelWindow -ScriptName "abrir-api-sandbox.ps1" -Title "NetEnforcer — tunel API :8000"
Start-Sleep -Seconds 2
Start-TunnelWindow -ScriptName "abrir-cli-web-sandbox.ps1" -Title "NetEnforcer — tunel CLI :17680"

Write-Host "Esperando puertos locales..." -ForegroundColor Yellow
$apiOk = Wait-LocalPort -Port 8000
$cliOk = Wait-LocalPort -Port 17680

if ($apiOk) {
    Write-Host "  API   http://127.0.0.1:8000/docs  OK" -ForegroundColor Green
} else {
    Write-Host "  API   :8000  aun no responde (revisa ventana del tunel)" -ForegroundColor Red
}

if ($cliOk) {
    Write-Host "  CLI   http://127.0.0.1:17680/     OK" -ForegroundColor Green
} else {
    Write-Host "  CLI   :17680 aun no responde (revisa ventana del tunel)" -ForegroundColor Red
}

if (-not $SinDashboard) {
    $pkg = Join-Path $frontend "package.json"
    if (Test-Path $pkg) {
        Write-Host "Iniciando dashboard Vite..." -ForegroundColor Yellow
        Start-Process powershell -ArgumentList @(
            "-NoExit",
            "-Command",
            "`$Host.UI.RawUI.WindowTitle = 'NetEnforcer — dashboard :5173'; Set-Location '$frontend'; if (-not (Test-Path node_modules)) { npm install }; npm run dev"
        )
        Start-Sleep -Seconds 4
        Write-Host "  UI    http://127.0.0.1:5173" -ForegroundColor Green
        Write-Host "  Topo  http://127.0.0.1:5173/topologia.html" -ForegroundColor Green
    } else {
        Write-Host "No se encontro dashboard en $frontend (omitido)." -ForegroundColor DarkYellow
    }
}

if (-not $SinBrowser -and (Test-Path (Join-Path $frontend "package.json"))) {
    Start-Sleep -Seconds 2
    Start-Process "http://127.0.0.1:5173/topologia.html"
}

Write-Host ""
Write-Host "Listo. Mantén abiertas las ventanas de tunel SSM." -ForegroundColor Cyan
Write-Host "Para apagar la sandbox: .\apagar-sandbox.ps1" -ForegroundColor Gray
