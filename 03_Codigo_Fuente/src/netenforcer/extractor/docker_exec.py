"""Ejecuta comandos en nodos Containerlab vía `docker exec`.

En Docker Desktop (Windows) el PC no alcanza la red 172.20.20.0/24.
SSH/Netmiko falla por timeout. `docker exec` sí llega al contenedor.
En AWS/VPC se usará Netmiko (sin `data.container` en el inventario).
"""

from __future__ import annotations

import logging
import shutil
import subprocess

logger = logging.getLogger(__name__)


def extract_via_docker(container: str, command: list[str], timeout: int = 60) -> str:
    """Corre un comando dentro del contenedor y devuelve stdout.

    Args:
        container: Nombre del contenedor Docker.
        command: Argumentos tras `docker exec <container>`.
        timeout: Segundos máximos de espera.

    Returns:
        Salida estándar (texto).

    Raises:
        FileNotFoundError: Si `docker` no está en el PATH.
        RuntimeError: Si el comando falla o no hay salida usable.
    """
    docker_bin = shutil.which("docker")
    if not docker_bin:
        raise FileNotFoundError("No se encontró el ejecutable docker en el PATH")

    cmd = [docker_bin, "exec", container, *command]
    logger.info("docker exec %s %s", container, " ".join(command))
    completed = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if completed.returncode != 0:
        err = (completed.stderr or completed.stdout or "").strip()
        raise RuntimeError(
            f"docker exec falló en {container} (código {completed.returncode}): {err}"
        )
    output = completed.stdout or ""
    if not output.strip():
        raise RuntimeError(f"docker exec en {container} no devolvió configuración")
    return output
