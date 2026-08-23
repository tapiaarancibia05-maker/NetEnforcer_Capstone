"""CLI de NetEnforcer (Click)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

import click
from nornir import InitNornir
from nornir.core.task import Result, Task

from netenforcer.config.settings import get_settings
from netenforcer.extractor.frr import FrrExtractor
from netenforcer.extractor.srlinux import SrlinuxExtractor
from netenforcer.utils.logging_config import setup_logging

logger = logging.getLogger(__name__)

_EXTRACTORS = {
    "srlinux": SrlinuxExtractor,
    "frr": FrrExtractor,
}


def _apply_credentials(nr, username: str, password: str) -> None:
    """Inyecta usuario/clave desde Settings en el inventario.

    Args:
        nr: Instancia Nornir.
        username: Usuario SSH.
        password: Contraseña SSH.
    """
    nr.inventory.defaults.username = username
    nr.inventory.defaults.password = password
    for host in nr.inventory.hosts.values():
        if not host.username:
            host.username = username
        if not host.password:
            host.password = password


def _extract_task(task: Task) -> Result:
    """Tarea Nornir que despacha al extractor del grupo del host.

    Args:
        task: Tarea Nornir.

    Returns:
        Resultado con el texto de configuración.
    """
    groups = {g.name if hasattr(g, "name") else str(g) for g in task.host.groups}
    extractor_cls = None
    for group_name, cls in _EXTRACTORS.items():
        if group_name in groups:
            extractor_cls = cls
            break
    if extractor_cls is None:
        logger.warning("Sin extractor para %s (grupos=%s); se omite", task.host.name, groups)
        return Result(host=task.host, result="", skipped=True)
    config_text = extractor_cls().extract(task)
    return Result(host=task.host, result=config_text)


@click.group()
def cli() -> None:
    """NetEnforcer — extracción y auditoría de configuración."""
    setup_logging()


@cli.command("extract")
@click.option("--host", "host_name", default=None, help="Nombre de host del inventario.")
@click.option("--all", "extract_all", is_flag=True, help="Extraer todos los hosts.")
def extract_cmd(host_name: Optional[str], extract_all: bool) -> None:
    """Extrae running-config y lo guarda en disco.

    Args:
        host_name: Un host concreto.
        extract_all: Extraer el inventario completo.
    """
    if not host_name and not extract_all:
        raise click.UsageError("Indica --host NOMBRE o --all")

    settings = get_settings()
    inventory_dir = settings.nornir_inventory_dir
    nr = InitNornir(
        runner={"plugin": "threaded", "options": {"num_workers": 10}},
        inventory={
            "plugin": "SimpleInventory",
            "options": {
                "host_file": str(inventory_dir / "hosts.yaml"),
                "group_file": str(inventory_dir / "groups.yaml"),
                "defaults_file": str(inventory_dir / "defaults.yaml"),
            },
        },
        logging={"enabled": False},
    )
    _apply_credentials(nr, settings.lab_username, settings.lab_password)

    if host_name:
        nr = nr.filter(name=host_name)
        if not nr.inventory.hosts:
            raise click.ClickException(f"Host no encontrado: {host_name}")

    result = nr.run(task=_extract_task, name="extract-running-config")
    output_dir = settings.extracted_configs_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    for hostname, multi in result.items():
        first = multi[0]
        skipped = bool(getattr(first, "skipped", False))
        if skipped:
            logger.info("Se omite %s (sin extractor de running-config)", hostname)
            continue
        if multi.failed or not first.result:
            logger.error("No se guardó config de %s", hostname)
            continue
        text = str(multi[0].result)
        path = output_dir / f"{hostname}_{stamp}.txt"
        path.write_text(text, encoding="utf-8")
        logger.info("Config guardada: %s", path)


if __name__ == "__main__":
    cli()
