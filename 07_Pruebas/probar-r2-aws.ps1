# Prueba R2 contra el lab AWS: salud (Docker/OSPF/ping) + extract + diff local.
# Uso: desde PowerShell, carpeta 07_Pruebas:
#   Set-ExecutionPolicy -Scope Process Bypass -Force
#   .\probar-r2-aws.ps1

$ErrorActionPreference = "Stop"
$InstanceId = "i-074bb42f940068d89"
$Region = "us-east-1"
$Profile = "cursor"
$Repo = Split-Path $PSScriptRoot -Parent
if (-not (Test-Path (Join-Path $Repo "03_Codigo_Fuente"))) {
    $Repo = "C:\Users\tapia\Documentos\NetEnforcer_Capstone"
}
$Code = Join-Path $Repo "03_Codigo_Fuente"
$ExtractDir = Join-Path $Code "extracted_configs"
$ParamsFile = Join-Path $env:TEMP "netenforcer-ssm-r2.json"

Write-Host "=== 1/4 Encender VM y esperar SSM ===" -ForegroundColor Cyan
aws ec2 start-instances --profile $Profile --region $Region --instance-ids $InstanceId | Out-Null
aws ec2 wait instance-running --profile $Profile --region $Region --instance-ids $InstanceId
$online = $false
for ($i = 0; $i -lt 20; $i++) {
    $ping = aws ssm describe-instance-information --profile $Profile --region $Region --filters "Key=InstanceIds,Values=$InstanceId" --query "InstanceInformationList[0].PingStatus" --output text
    if ($ping -eq "Online") { $online = $true; break }
    Write-Host "SSM aun no Online (intento $($i+1)/20)..."
    Start-Sleep -Seconds 8
}
if (-not $online) { throw "SSM no quedo Online. Espera un minuto y vuelve a correr el script." }

$script = @'
set -eu
echo "===DOCKER==="
docker ps --format "{{.Names}} {{.Status}}"
FRR_COUNT=$(docker ps --format "{{.Names}}" | grep -cE 'clab-netenforcer-dev-r[1-4]$|clab-netenforcer-dev-sw1$' || true)
AAA_COUNT=$(docker ps --format "{{.Names}}" | grep -cE 'clab-netenforcer-dev-(fw1|radius|syslog|host-aaa)$' || true)
echo "===COUNTS==="
echo "frr=${FRR_COUNT} aaa=${AAA_COUNT}"
R1=$(docker ps --format "{{.Names}}" | grep -E "dev-r1$" | head -n 1)
H1=$(docker ps --format "{{.Names}}" | grep -E "dev-host1$" | head -n 1)
if [ -z "$R1" ]; then echo "NO_R1"; exit 1; fi
if [ "$FRR_COUNT" -lt 5 ]; then echo "FRR_INCOMPLETE"; exit 1; fi
echo "===R1_NAME==="
echo "$R1"
echo "===R1_INT==="
docker exec "$R1" ip -br addr
echo "===R1_OSPF==="
docker exec "$R1" vtysh -c "show ip ospf neighbor" || true
echo "===PING==="
docker exec "$H1" ping -c 2 -W 2 10.1.13.1 || true
for n in r1 r2 r3 r4 sw1; do
  C=$(docker ps --format "{{.Names}}" | grep -E "dev-${n}$" | head -n 1)
  echo "===RUN_${n}==="
  docker exec "$C" vtysh -c "show running-config" || true
done
FW=$(docker ps --format "{{.Names}}" | grep -E "dev-fw1$" | head -n 1)
echo "===RUN_fw1==="
docker exec "$FW" iptables-save -t filter || true
echo "===END==="
'@

$payload = @{ commands = @($script) } | ConvertTo-Json -Compress
# Evitar BOM que rompe AWS CLI
[System.IO.File]::WriteAllText($ParamsFile, $payload)

Write-Host "=== 2/4 Correr chequeos en la VM (Docker, OSPF, ping, configs) ===" -ForegroundColor Cyan
$cid = aws ssm send-command --profile $Profile --region $Region --instance-ids $InstanceId --document-name "AWS-RunShellScript" --timeout-seconds 180 --parameters "file://$ParamsFile" --query "Command.CommandId" --output text
if (-not $cid) { throw "No se pudo enviar el comando SSM." }
$inv = $null
for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Seconds 3
    $raw = aws ssm get-command-invocation --profile $Profile --region $Region --command-id $cid --instance-id $InstanceId --output json 2>$null
    if (-not $raw) { continue }
    $inv = $raw | ConvertFrom-Json
    if ($inv.Status -in @("Success", "Failed", "Cancelled", "TimedOut")) { break }
    Write-Host "Esperando resultado SSM ($($inv.Status))..."
}
if (-not $inv) { throw "No se obtuvo resultado SSM." }
$inv = $raw | ConvertFrom-Json
$text = [string]$inv.StandardOutputContent
$err = [string]$inv.StandardErrorContent
if ($inv.Status -ne "Success") {
    Write-Host $text
    Write-Host $err
    throw "El comando en la VM fallo (Status=$($inv.Status))."
}

Write-Host $text.Substring(0, [Math]::Min(1800, $text.Length))
if ($text -match "FRR_INCOMPLETE") { throw "Faltan contenedores FRR (r1-r4, sw1). Corre fix en la EC2." }
if ($text -notmatch "frr=5") {
    Write-Host "AVISO: se esperaban 5 nodos FRR en COUNTS." -ForegroundColor Yellow
}
if ($text -notmatch "aaa=4") {
    Write-Host "AVISO: modulo AAA incompleto (fw1/radius/syslog/host-aaa). Diff FRR sigue igual." -ForegroundColor Yellow
}
if ($text -notmatch "Full") {
    throw "OSPF no esta en Full. Mira el bloque R1_OSPF arriba."
}
if ($text -notmatch "0% packet loss" -and $text -notmatch "2 packets received") {
    Write-Host "AVISO: ping host1->r1 no mostro 0% loss. Sigue el diff igual." -ForegroundColor Yellow
}

Write-Host "=== 3/4 Guardar extracts en tu PC ===" -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $ExtractDir | Out-Null
$stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
foreach ($n in @("r1", "r2", "r3", "r4", "sw1", "fw1")) {
    $marker = "===RUN_${n}==="
    $idx = $text.IndexOf($marker)
    if ($idx -lt 0) { throw "No vino running-config de $n" }
    $rest = $text.Substring($idx + $marker.Length)
    $next = $rest.IndexOf("===RUN_")
    $end = $rest.IndexOf("===END===")
    if ($next -ge 0) { $chunk = $rest.Substring(0, $next) }
    elseif ($end -ge 0) { $chunk = $rest.Substring(0, $end) }
    else { $chunk = $rest }
    $path = Join-Path $ExtractDir "${n}_${stamp}_aws.txt"
    [System.IO.File]::WriteAllText($path, $chunk.Trim() + "`n")
    Write-Host "  $path"
}

Write-Host "=== 4/4 Diff contra la SoT ===" -ForegroundColor Cyan
$venvPy = Join-Path $Code "venv\Scripts\python.exe"
$venvNe = Join-Path $Code "venv\Scripts\netenforcer.exe"
Push-Location $Code
try {
    if (Test-Path $venvNe) {
        & $venvNe diff --all
        $code = $LASTEXITCODE
    } elseif (Test-Path $venvPy) {
        $env:PYTHONPATH = Join-Path $Code "src"
        $py = @"
import sys
sys.argv = ["netenforcer", "diff", "--all"]
from netenforcer.main import cli
cli()
"@
        & $venvPy -c $py
        $code = $LASTEXITCODE
    } else {
        throw "No esta el venv en 03_Codigo_Fuente\venv. Activalo o avisa."
    }
} finally {
    Pop-Location
}

if ($code -eq 0) {
    Write-Host ""
    Write-Host "PRUEBA OK: lab AWS vivo y sin drift vs SoT." -ForegroundColor Green
    Write-Host "Cuando termines: aws ec2 stop-instances --profile cursor --region us-east-1 --instance-ids $InstanceId"
} else {
    Write-Host ""
    Write-Host "PRUEBA FALLIDA: el diff encontro drift (o error). Revisa las lineas de arriba." -ForegroundColor Red
    exit $code
}
