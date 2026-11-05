#!/bin/bash
# QA (R4, 24-10-2026): un solo pipeline a la vez. Sin esto, el cron */5 y el arranque se
# acumulan (cada extraccion de Meraki tardaba > 5 min) y agotan el limite de la API (HTTP 429).
# Se instala en /opt/netenforcer/pipeline-con-candado.sh; el cron y el override
# netenforcer-lab-boot.service.d/pipeline-candado.conf lo llaman en vez del pipeline directo.
# Reversion: /root/rollback-pipeline-candado.sh
exec 9>/run/netenforcer-pipeline.lock
if ! flock -n 9; then echo "[$(date +%T)] pipeline ya en curso: se omite esta corrida"; exit 0; fi
exec /opt/netenforcer/netenforcer-pipeline-ec2.sh "$@"
