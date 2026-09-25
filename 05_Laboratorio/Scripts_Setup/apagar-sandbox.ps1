# Apaga netenforcer-sandbox (ahorro creditos AWS).
# Los tuneles SSM locales se cerraran solos al detener la instancia.

param(
    [string]$Profile = "cursor",
    [string]$Region = "us-east-1",
    [string]$InstanceId = "i-030df5c146b501406"
)

$ErrorActionPreference = "Stop"

$state = aws ec2 describe-instances --profile $Profile --region $Region `
    --instance-ids $InstanceId `
    --query "Reservations[0].Instances[0].State.Name" --output text

Write-Host "Estado actual: $state" -ForegroundColor Gray

if ($state -eq "stopped") {
    Write-Host "netenforcer-sandbox ya esta apagada." -ForegroundColor Green
    exit 0
}

if ($state -eq "stopping") {
    Write-Host "netenforcer-sandbox ya se esta apagando..." -ForegroundColor Yellow
    aws ec2 wait instance-stopped --profile $Profile --region $Region --instance-ids $InstanceId
    Write-Host "Apagada." -ForegroundColor Green
    exit 0
}

Write-Host "Apagando netenforcer-sandbox ($InstanceId)..." -ForegroundColor Yellow
aws ec2 stop-instances --profile $Profile --region $Region --instance-ids $InstanceId | Out-Null
aws ec2 wait instance-stopped --profile $Profile --region $Region --instance-ids $InstanceId
Write-Host "Sandbox apagada. Cierra ventanas de tunel SSM si quedaron abiertas." -ForegroundColor Green
