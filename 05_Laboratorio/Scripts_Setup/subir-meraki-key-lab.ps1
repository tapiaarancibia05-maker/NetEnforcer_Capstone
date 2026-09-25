# Sube MERAKI_API_KEY al .env de netenforcer-lab y corre la auditoria.
# La key no se escribe en el repo. Pasala solo por la variable de esta ventana:
#   $env:MERAKI_API_KEY = "pega-la-key-aqui"
#   .\subir-meraki-key-lab.ps1

param(
    [string]$Profile = "cursor",
    [string]$Region = "us-east-1",
    [string]$InstanceId = "i-074bb42f940068d89"
)

$ErrorActionPreference = "Stop"
if (-not $env:MERAKI_API_KEY -or $env:MERAKI_API_KEY.Trim().Length -lt 8) {
    throw "Define `$env:MERAKI_API_KEY en esta ventana de PowerShell. No la pegues en el chat."
}

$key = $env:MERAKI_API_KEY.Trim()
$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($key))
$script = @"
set -eu
ENV=/opt/netenforcer/app/.env
touch "`$ENV"
KEY=`$(echo '$b64' | base64 -d)
grep -v '^MERAKI_API_KEY=' "`$ENV" > "`$ENV.tmp" || true
printf 'MERAKI_API_KEY=%s\n' "`$KEY" >> "`$ENV.tmp"
mv "`$ENV.tmp" "`$ENV"
chmod 600 "`$ENV"
unset KEY
cd /opt/netenforcer/app/03_Codigo_Fuente
set -a
. /opt/netenforcer/app/.env
set +a
./venv/bin/netenforcer meraki
"@
$script = $script.Replace("`r`n", "`n")
$scriptB64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($script))
$remote = "echo $scriptB64 | base64 -d | bash"
$params = @{ commands = @($remote) } | ConvertTo-Json -Compress
$tmp = Join-Path $env:TEMP "ne-meraki-key.json"
[IO.File]::WriteAllText($tmp, $params)
Write-Host "Subiendo key a netenforcer-lab y consultando Meraki..." -ForegroundColor Cyan
$cid = aws ssm send-command --profile $Profile --region $Region `
    --instance-ids $InstanceId `
    --document-name AWS-RunShellScript `
    --timeout-seconds 180 `
    --parameters "file://$tmp" `
    --query Command.CommandId --output text
Remove-Item $tmp -Force
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 4
    $raw = aws ssm get-command-invocation --profile $Profile --region $Region `
        --command-id $cid --instance-id $InstanceId --output json
    $inv = $raw | ConvertFrom-Json
    if ($inv.Status -in @("Success", "Failed", "Cancelled", "TimedOut")) { break }
}
if ($inv.StandardOutputContent) { Write-Host $inv.StandardOutputContent }
$texto = [string]$inv.StandardOutputContent
if ($texto -match "CAMBIO:") {
    Write-Host "Listo: se detectaron cambios en Meraki. El codigo de salida 1 es el aviso, no un fallo." -ForegroundColor Green
    exit 0
}
if ($inv.Status -eq "Success" -and $texto -match "Sin cambios") {
    Write-Host "Listo: no hay cambios respecto a la lectura anterior." -ForegroundColor Green
    exit 0
}
if ($inv.Status -ne "Success") {
    Write-Host $inv.StandardErrorContent -ForegroundColor Yellow
    throw "La auditoria Meraki no termino bien ($($inv.Status))."
}
