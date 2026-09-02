# Despliega NetEnforcer app (pipeline + API) en netenforcer-lab via SSM.
# Uso:
#   cd 07_Pruebas
#   .\deploy-ec2-app.ps1
#   .\deploy-ec2-app.ps1 -SoloPipeline   # solo corre pipeline una vez

param(
    [switch]$SoloPipeline,
    [switch]$SoloGenerar
)

$ErrorActionPreference = "Stop"
$InstanceId = "i-074bb42f940068d89"
$Region = "us-east-1"
$Profile = "cursor"
$Repo = Split-Path $PSScriptRoot -Parent
$Setup = Join-Path $Repo "05_Laboratorio\Scripts_Setup"
$GenPy = Join-Path $Setup "gen-ssm-install-netenforcer.py"
$SsmJson = Join-Path $Setup "ssm-install-netenforcer.json"

function Invoke-SsmJson {
    param([string]$JsonPath, [string]$Label)
    Write-Host "=== $Label ===" -ForegroundColor Cyan
    $cid = aws ssm send-command --profile $Profile --region $Region `
        --instance-ids $InstanceId `
        --document-name "AWS-RunShellScript" `
        --timeout-seconds 600 `
        --parameters "file://$JsonPath" `
        --query "Command.CommandId" --output text
    if (-not $cid) { throw "No se pudo enviar comando SSM" }
    $inv = $null
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Seconds 5
        $raw = aws ssm get-command-invocation --profile $Profile --region $Region `
            --command-id $cid --instance-id $InstanceId --output json 2>$null
        if (-not $raw) { continue }
        $inv = $raw | ConvertFrom-Json
        if ($inv.Status -in @("Success", "Failed", "Cancelled", "TimedOut")) { break }
        Write-Host "  SSM $($inv.Status)..."
    }
    if ($inv.StandardOutputContent) { Write-Host $inv.StandardOutputContent }
    if ($inv.StandardErrorContent) { Write-Host $inv.StandardErrorContent -ForegroundColor Yellow }
    if ($inv.Status -ne "Success") {
        throw "SSM fallo: $($inv.Status)"
    }
}

Write-Host "=== Comprobar EC2 ===" -ForegroundColor Cyan
$state = aws ec2 describe-instances --profile $Profile --region $Region `
    --instance-ids $InstanceId --query "Reservations[0].Instances[0].State.Name" --output text
if ($state -ne "running") {
    Write-Host "Encendiendo EC2..."
    aws ec2 start-instances --profile $Profile --region $Region --instance-ids $InstanceId | Out-Null
    aws ec2 wait instance-running --profile $Profile --region $Region --instance-ids $InstanceId
}

if ($SoloPipeline) {
    $payload = @{
        commands = @(
            "export APP_ROOT=/opt/netenforcer/app",
            "bash /opt/netenforcer/netenforcer-pipeline-ec2.sh"
        )
    } | ConvertTo-Json -Compress
    $tmp = Join-Path $env:TEMP "ne-ssm-pipeline-once.json"
    [System.IO.File]::WriteAllText($tmp, $payload)
    Invoke-SsmJson -JsonPath $tmp -Label "Pipeline manual"
    Write-Host "OK: pipeline ejecutado." -ForegroundColor Green
    exit 0
}

Write-Host "=== Generar SSM install ===" -ForegroundColor Cyan
python $GenPy
if ($SoloGenerar) {
    Write-Host "Generado: $SsmJson"
    exit 0
}

Invoke-SsmJson -JsonPath $SsmJson -Label "Subir scripts install"

Write-Host "=== Sync codigo local a EC2 ===" -ForegroundColor Cyan
python (Join-Path $Setup "gen-ssm-sync-app-code.py")
$batchFiles = Get-ChildItem (Join-Path $Setup "ssm-sync-app-code-*.json") |
    Where-Object { $_.Name -match '^ssm-sync-app-code-\d+\.json$' } |
    Sort-Object Name
if (-not $batchFiles) { throw "No se generaron lotes ssm-sync-app-code" }
$bi = 0
foreach ($bf in $batchFiles) {
    $bi++
    Invoke-SsmJson -JsonPath $bf.FullName -Label "Sync codigo lote $bi/$($batchFiles.Count)"
}

$installPayload = @{
    commands = @(
        "export APP_ROOT=/opt/netenforcer/app",
        "bash /opt/netenforcer/install-netenforcer-ec2.sh"
    )
} | ConvertTo-Json -Compress
$tmpInstall = Join-Path $env:TEMP "ne-ssm-install-run.json"
[System.IO.File]::WriteAllText($tmpInstall, $installPayload)
Invoke-SsmJson -JsonPath $tmpInstall -Label "Cron + systemd API"

Write-Host ""
Write-Host "=== Verificar API en EC2 ===" -ForegroundColor Cyan
$check = @{
    commands = @(
        "curl -s http://127.0.0.1:8000/api/devices | head -c 500",
        "systemctl is-active netenforcer-api"
    )
} | ConvertTo-Json -Compress
$tmp2 = Join-Path $env:TEMP "ne-ssm-api-check.json"
[System.IO.File]::WriteAllText($tmp2, $check)
Invoke-SsmJson -JsonPath $tmp2 -Label "Health API"

Write-Host ""
Write-Host "DEPLOY OK. Proximo: nginx + frontend (Isidora/R1)." -ForegroundColor Green
Write-Host "Pipeline manual: .\deploy-ec2-app.ps1 -SoloPipeline"
