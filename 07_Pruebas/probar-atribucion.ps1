# NetEnforcer - informe drift + atribucion (Laboratorio Productivo PRD, EC2)
# Uso:
#   .\probar-atribucion.ps1
#   .\probar-atribucion.ps1 -SoloInforme   # syslog ya en atribucion\_syslog-last.txt
#
# Flujo: extract SSM (probar-r2-aws) -> syslog via SSM -> netenforcer informe

param(
    [switch]$SoloInforme,
    [string[]]$HostName = @()
)

$ErrorActionPreference = "Stop"
$InstanceId = "i-074bb42f940068d89"
$Region = "us-east-1"
$Profile = "cursor"
$SyslogContainer = "clab-netenforcer-dev-syslog"
$Repo = Split-Path $PSScriptRoot -Parent
$Code = Join-Path $Repo "03_Codigo_Fuente"
$VenvNe = Join-Path $Code "venv\Scripts\netenforcer.exe"
$VenvPy = Join-Path $Code "venv\Scripts\python.exe"
$AttrDir = Join-Path $PSScriptRoot "atribucion"
$SyslogLocal = Join-Path $AttrDir "_syslog-last.txt"
$ParamsFile = Join-Path $env:TEMP "netenforcer-ssm-syslog-fetch.json"

function Invoke-NetenforcerInforme {
    param([string[]]$Targets = @())
    $jsonOut = Join-Path $AttrDir "ultimo-informe.json"
    Push-Location $Code
    try {
        if (Test-Path $VenvNe) {
            $neArgs = @("informe", "--syslog-file", $SyslogLocal, "--json-out", $jsonOut)
            foreach ($h in $Targets) { $neArgs += @("--host", $h) }
            & $VenvNe @neArgs
        } else {
            $env:PYTHONPATH = Join-Path $Code "src"
            $argv = @("netenforcer", "informe", "--syslog-file", $SyslogLocal, "--json-out", $jsonOut)
            foreach ($h in $Targets) { $argv += @("--host", $h) }
            $argvJson = ($argv | ConvertTo-Json -Compress)
            & $VenvPy -c "import sys, json; sys.argv = json.loads('$($argvJson -replace "'", "''")'); from netenforcer.main import cli; cli()"
        }
    } finally {
        Pop-Location
        Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
    }
}

function Fetch-SyslogFromLab {
    $state = aws ec2 describe-instances --profile $Profile --region $Region --instance-ids $InstanceId --query "Reservations[0].Instances[0].State.Name" --output text
    if ($state -ne "running") {
        throw "Lab EC2 no running. Enciende netenforcer-lab ($InstanceId)."
    }

    # Comillas: sh -c con comillas dobles (las simples internas rompen el JSON SSM).
    $dockerCmd = "docker exec $SyslogContainer sh -c `"grep -E 'device-auth|device-config|fw1-auth|fw1-config' /var/log/messages | tail -80`""
    $payload = @{ commands = @($dockerCmd, "echo ===SYSLOG_END===") } | ConvertTo-Json -Compress
    [System.IO.File]::WriteAllText($ParamsFile, $payload)

    $cid = aws ssm send-command --profile $Profile --region $Region --instance-ids $InstanceId --document-name "AWS-RunShellScript" --timeout-seconds 60 --parameters "file://$ParamsFile" --query "Command.CommandId" --output text
    $inv = $null
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Seconds 3
        $inv = (aws ssm get-command-invocation --profile $Profile --region $Region --command-id $cid --instance-id $InstanceId --output json | ConvertFrom-Json)
        if ($inv.Status -in @("Success", "Failed", "Cancelled", "TimedOut")) { break }
    }
    if (-not $inv -or $inv.Status -ne "Success") {
        Write-Host $inv.StandardOutputContent
        Write-Host $inv.StandardErrorContent
        throw "Fallo al traer syslog desde $SyslogContainer."
    }
    $syslog = [string]$inv.StandardOutputContent
    $syslog = ($syslog -split "===SYSLOG_END===")[0].Trim()
    if ([string]::IsNullOrWhiteSpace($syslog)) {
        Write-Host "  Grep vacio; intentando tail completo de /var/log/messages..." -ForegroundColor DarkYellow
        $fallbackCmd = "docker exec $SyslogContainer tail -80 /var/log/messages"
        $payload2 = @{ commands = @($fallbackCmd, "echo ===SYSLOG_END===") } | ConvertTo-Json -Compress
        [System.IO.File]::WriteAllText($ParamsFile, $payload2)
        $cid2 = aws ssm send-command --profile $Profile --region $Region --instance-ids $InstanceId --document-name "AWS-RunShellScript" --timeout-seconds 60 --parameters "file://$ParamsFile" --query "Command.CommandId" --output text
        Start-Sleep -Seconds 6
        $inv2 = (aws ssm get-command-invocation --profile $Profile --region $Region --command-id $cid2 --instance-id $InstanceId --output json | ConvertFrom-Json)
        $syslog = ([string]$inv2.StandardOutputContent -split "===SYSLOG_END===")[0].Trim()
    }
    if ([string]::IsNullOrWhiteSpace($syslog)) {
        throw "Syslog vacio. Entra con: sudo /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1 (no docker exec vtysh)."
    }
    New-Item -ItemType Directory -Force -Path $AttrDir | Out-Null
    [System.IO.File]::WriteAllText($SyslogLocal, $syslog + "`n")
    $lineCount = ($syslog -split "`n").Count
    Write-Host "  Syslog guardado: $SyslogLocal ($lineCount lineas)" -ForegroundColor DarkGray
}

if (-not $SoloInforme) {
    Write-Host "=== 1/3 Extract + diff (EC2 lab) ===" -ForegroundColor Cyan
    & (Join-Path $PSScriptRoot "probar-r2-aws.ps1")
    $diffCode = $LASTEXITCODE
    if ($diffCode -ne 0) {
        Write-Host "(Hay drift vs SoT; el informe de atribucion lo detallara abajo.)" -ForegroundColor DarkYellow
    }

    Write-Host "`n=== 2/3 Traer syslog desde lab ===" -ForegroundColor Cyan
    Fetch-SyslogFromLab
} else {
    if (-not (Test-Path $SyslogLocal)) {
        throw "No existe $SyslogLocal. Corre sin -SoloInforme o copia syslog ahi."
    }
    Write-Host "=== Modo -SoloInforme (syslog local) ===" -ForegroundColor Cyan
}

Write-Host "`n=== 3/3 Correlacionar drift + quien/cuando ===" -ForegroundColor Cyan
Invoke-NetenforcerInforme -Targets $HostName
$attrCode = $LASTEXITCODE

$jsonPath = Join-Path $AttrDir "ultimo-informe.json"
if ($attrCode -eq 0) {
    Write-Host "ATRIBUCION OK: sin drift en r1/r2." -ForegroundColor Green
} else {
    Write-Host "ATRIBUCION: hay drift - revisa usuario y timestamp arriba." -ForegroundColor Yellow
    Write-Host "JSON: $jsonPath" -ForegroundColor DarkGray
}

exit $attrCode
