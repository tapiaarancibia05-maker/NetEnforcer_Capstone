"""Ciclo del motor: correr el pipeline ahora y el modo demo (ciclo de 1 min con vuelta automática).

Pensado para grabar el video de la demo (máx. 3 min) sin esperar el ciclo de 5 min del cron:

- **Correr pipeline ahora:** una corrida, con el mismo candado (`flock`) que el cron. No cambia
  ninguna configuración: no hay nada que revertir.
- **Modo demo:** respalda `/etc/cron.d/netenforcer-pipeline`, deja el pipeline cada 1 min y
  programa en la misma EC2 (`systemd-run`, temporizador de una sola vez) la vuelta al archivo
  original. Vuelve solo al vencer el plazo aunque la consola se cierre; también se puede volver
  antes.

Todo corre por SSM en la EC2 del entorno activo (QA, o PRD con la confirmación PRD).
"""

from __future__ import annotations

from typing import Any

from consola_r4.drift import ULTIMA_CORRIDA

CRON = "/etc/cron.d/netenforcer-pipeline"
CANDADO = "/run/netenforcer-pipeline.lock"
PIPELINE = "/opt/netenforcer/netenforcer-pipeline-ec2.sh"
DEMO_DIR = "/root/ciclo-demo"
RESPALDO = f"{DEMO_DIR}/netenforcer-pipeline.orig"
# Hora de la vuelta automática (hora de Chile): systemd no la informa en tiempo real para un
# temporizador --on-active, así que se anota al activarlo.
VUELVE = f"{DEMO_DIR}/vuelve"
UNIDAD = "netenforcer-ciclo-demo-fin"
LOG = "/var/log/netenforcer/ciclo-demo.log"
MINUTOS_PERMITIDOS = (10, 15, 30, 60)

# Resumen de la última corrida: hora de término, equipos revisados y los que tienen drift.
_RESUMEN_CORRIDA = f"""
import json
d = json.load(open("{ULTIMA_CORRIDA}"))
h = d.get("diff", {{}}).get("hosts", [])
print("TERMINO=" + str(d.get("finished_at", "")))
print("EQUIPOS=%d" % len(h))
print("DRIFT=" + ",".join(x["host"] for x in h if x.get("status") == "drift"))
"""

# Estado del ciclo: línea del cron, si el modo demo está activo y cuándo vuelve solo.
_ESTADO = (
    f"echo \"LINEA=$(grep -E 'pipeline' {CRON} | grep -v '^#' | head -1)\"\n"
    f'if [ -f {RESPALDO} ]; then echo "DEMO=si"; else echo "DEMO=no"; fi\n'
    f'echo "VUELVE=$(cat {VUELVE} 2>/dev/null || true)"\n'
)


def script_pipeline_ahora() -> str:
    """Una corrida del pipeline con el candado del cron; imprime su duración y su resultado."""
    return (
        "set -eu\n"
        "T0=$(date +%s)\n"
        f"flock -w 900 {CANDADO} {PIPELINE} > /tmp/r4-pipeline-ahora.log 2>&1 || true\n"
        'echo "SEGUNDOS=$(( $(date +%s) - T0 ))"\n'
        f"python3 - <<'EOP'\n{_RESUMEN_CORRIDA.strip()}\nEOP\n"
        "rm -f /tmp/r4-pipeline-ahora.log\n"
    )


def script_demo_activar(minutos: int) -> str:
    """Ciclo de 1 min por `minutos`, con la vuelta programada antes de tocar el cron."""
    if minutos not in MINUTOS_PERMITIDOS:
        raise ValueError(f"Plazo no permitido: {minutos} (usa {MINUTOS_PERMITIDOS}).")
    volver = (
        f"cp -p {RESPALDO} {CRON} && rm -f {RESPALDO} {VUELVE} && "
        f'echo "$(date -Is) vuelta" >> {LOG}'
    )
    return (
        "set -eu\n"
        f"test -f {CRON} || {{ echo 'ERROR=no existe {CRON}'; exit 0; }}\n"
        f"if [ -f {RESPALDO} ]; then echo 'AVISO=el modo demo ya estaba activo'; else\n"
        f"  mkdir -p {DEMO_DIR}; chmod 700 {DEMO_DIR}\n"
        f"  cp -p {CRON} {RESPALDO}\n"
        # Primero la vuelta automática: si no se puede programar, el cron no se toca.
        f"  systemctl stop {UNIDAD}.timer 2>/dev/null || true\n"
        f"  systemctl reset-failed {UNIDAD}.service 2>/dev/null || true\n"
        f"  systemd-run --unit={UNIDAD} --on-active={minutos}m /bin/sh -c '{volver}' > /dev/null\n"
        f"  TZ=America/Santiago date -d '+{minutos} min' '+%H:%M:%S del %d/%m (hora de Chile)'"
        f" > {VUELVE}\n"
        # Solo cambia el minuto de las líneas del pipeline: */5 → * (cada minuto).
        f"  sed -i -E '/pipeline/ s#^\\*/[0-9]+ #* #' {CRON}\n"
        f'  echo "$(date -Is) demo {minutos} min" >> {LOG}\n'
        "fi\n" + _ESTADO
    )


def script_demo_volver() -> str:
    """Vuelve ahora al cron original y cancela la vuelta programada."""
    return (
        "set -eu\n"
        f"systemctl stop {UNIDAD}.timer 2>/dev/null || true\n"
        f"if [ -f {RESPALDO} ]; then cp -p {RESPALDO} {CRON} && rm -f {RESPALDO} {VUELVE}\n"
        f'  echo "$(date -Is) vuelta manual" >> {LOG}; echo "VUELTA=si"\n'
        "else echo 'VUELTA=no (no estaba activo)'; fi\n" + _ESTADO
    )


def script_estado() -> str:
    return "set -eu\n" + _ESTADO


def script_ultima_corrida() -> str:
    """Solo lectura: equipos con drift en la última corrida del pipeline (sin correr nada)."""
    return "set -eu\n" + _ESTADO + f"python3 - <<'EOP'\n{_RESUMEN_CORRIDA.strip()}\nEOP\n"


def leer(salida: str) -> dict[str, Any]:
    """Las líneas CLAVE=valor de la salida remota; `demo` como booleano."""
    datos: dict[str, Any] = {}
    for linea in salida.splitlines():
        clave, sep, valor = linea.partition("=")
        if sep and clave.isupper():
            datos[clave.lower()] = valor.strip()
    if "demo" in datos:
        datos["demo"] = datos["demo"] == "si"
    if "drift" in datos:
        datos["drift"] = [x for x in datos["drift"].split(",") if x]
    return datos
