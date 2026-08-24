#!/usr/bin/env bash
# Instala Docker Engine + Containerlab en Ubuntu 24.04 (EC2 lab).
# Idempotente: se puede reejecutar. No despliega la topología.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

if ! command -v docker >/dev/null 2>&1; then
  apt-get update -y
  apt-get install -y ca-certificates curl gnupg
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -y
  apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi

systemctl enable --now docker
usermod -aG docker ubuntu || true

if ! command -v containerlab >/dev/null 2>&1; then
  curl -fsSL https://get.containerlab.dev | bash
fi

mkdir -p /opt/netenforcer/lab
docker --version
containerlab version
echo "BOOTSTRAP_OK"
