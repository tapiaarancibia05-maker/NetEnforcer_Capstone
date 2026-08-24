# Tunel SSM correcto (CLI JSON). Debe imprimir: Port 50080 opened for sessionId ...
# Deja la ventana abierta y abre http://127.0.0.1:50080
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$json = Join-Path $here "ssm-sesion-grafo.json"
Write-Host "Si NO ves la linea 'Port 50080 opened', el tunel fallo. Ctrl+C y avisa."
aws ssm start-session --profile cursor --region us-east-1 --cli-input-json "file://$json"
