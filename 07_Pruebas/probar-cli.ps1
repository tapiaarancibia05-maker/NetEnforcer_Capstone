# NetEnforcer — entrada única para probar por CLI
# Uso:
#   .\probar-cli.ps1              # pipeline completo (EC2 + extract SSM + diff)
#   .\probar-cli.ps1 -SoloDiff    # solo netenforcer diff --all (extracts ya en disco)
#   .\probar-cli.ps1 -HostName fw1    # diff de un host (extracts ya en disco)

param(
    [switch]$SoloDiff,
    [string]$HostName = ""
)

$ErrorActionPreference = "Stop"
$Profile = "cursor"
$Repo = Split-Path $PSScriptRoot -Parent
$Code = Join-Path $Repo "03_Codigo_Fuente"
$VenvPy = Join-Path $Code "venv\Scripts\python.exe"
$VenvNe = Join-Path $Code "venv\Scripts\netenforcer.exe"

function Test-Prereqs {
    Write-Host "=== Comprobando requisitos ===" -ForegroundColor Cyan
    if (-not (Get-Command aws -ErrorAction SilentlyContinue)) {
        throw "AWS CLI no encontrado. Instala awscli y configura perfil '$Profile'."
    }
    $id = aws sts get-caller-identity --profile $Profile --query "Account" --output text 2>$null
    if (-not $id) {
        throw "Perfil AWS '$Profile' no autenticado. Ejecuta: aws sts get-caller-identity --profile cursor"
    }
    if (-not (Test-Path $VenvNe) -and -not (Test-Path $VenvPy)) {
        throw "No hay venv en 03_Codigo_Fuente. Ver 07_Pruebas/CLI_PASO_A_PASO.md seccion 0.2"
    }
    if (-not (Test-Path (Join-Path $Repo "04_Source_of_Truth\frr\r1.conf"))) {
        throw "SoT no encontrada en 04_Source_of_Truth/"
    }
    Write-Host "  OK: AWS ($Profile), venv, SoT" -ForegroundColor Green
}

function Invoke-NetenforcerDiff {
    param([string]$TargetHost = "")
    Push-Location $Code
    try {
        if ($TargetHost) {
            if (Test-Path $VenvNe) { & $VenvNe diff --host $TargetHost }
            else {
                $env:PYTHONPATH = Join-Path $Code "src"
                & $VenvPy -c "import sys; sys.argv=['netenforcer','diff','--host','$TargetHost']; from netenforcer.main import cli; cli()"
            }
        } else {
            if (Test-Path $VenvNe) { & $VenvNe diff --all }
            else {
                $env:PYTHONPATH = Join-Path $Code "src"
                & $VenvPy -c "import sys; sys.argv=['netenforcer','diff','--all']; from netenforcer.main import cli; cli()"
            }
        }
    } finally {
        Pop-Location
    }
}

Test-Prereqs

if ($SoloDiff -or $HostName) {
    Write-Host ""
    if ($HostName) {
        Write-Host "=== Diff solo host: $HostName ===" -ForegroundColor Cyan
        Invoke-NetenforcerDiff -TargetHost $HostName
        $code = $LASTEXITCODE
    } else {
        Write-Host "=== Diff --all (extracts locales) ===" -ForegroundColor Cyan
        $extractDir = Join-Path $Code "extracted_configs"
        $count = (Get-ChildItem $extractDir -Filter "*_aws.txt" -ErrorAction SilentlyContinue | Measure-Object).Count
        if ($count -eq 0) {
            Write-Host "AVISO: no hay extracts *_aws.txt en extracted_configs/. Corre sin -SoloDiff primero." -ForegroundColor Yellow
        }
        Invoke-NetenforcerDiff
        $code = $LASTEXITCODE
    }
    if ($code -eq 0) {
        Write-Host ""
        Write-Host "DIFF OK: sin drift." -ForegroundColor Green
    } else {
        Write-Host ""
        Write-Host "DIFF: hay drift o error (exit $code). Revisa logs arriba." -ForegroundColor Red
        exit $code
    }
    exit 0
}

Write-Host ""
Write-Host "=== Pipeline completo (EC2 + extract SSM + diff) ===" -ForegroundColor Cyan
Write-Host "Guia detallada: 07_Pruebas/CLI_PASO_A_PASO.md" -ForegroundColor DarkGray
& (Join-Path $PSScriptRoot "probar-r2-aws.ps1")
exit $LASTEXITCODE
