"""CLI de NetEnforcer (Click)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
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


def _latest_extract(output_dir: Path, host_name: str) -> Optional[Path]:
    """El archivo extract más reciente de un host.

    Args:
        output_dir: Directorio `extracted_configs`.
        host_name: Nombre de inventario.

    Returns:
        Path o None.
    """
    matches = sorted(output_dir.glob(f"{host_name}_*.txt"))
    return matches[-1] if matches else None


@cli.command("diff")
@click.option("--host", "host_name", default=None, help="Nombre de host del inventario.")
@click.option("--all", "diff_all", is_flag=True, help="Comparar todos los hosts con SoT.")
def diff_cmd(host_name: Optional[str], diff_all: bool) -> None:
    """Compara el último extract contra el SoT (LCS).

    Args:
        host_name: Un host concreto.
        diff_all: Todos los `*.conf` del SoT.
    """
    from netenforcer.diff_engine import compare_configs

    if not host_name and not diff_all:
        raise click.UsageError("Indica --host NOMBRE o --all")

    settings = get_settings()
    sot_dir = settings.sot_dir
    output_dir = settings.extracted_configs_dir
    hosts = [host_name] if host_name else sorted(p.stem for p in sot_dir.glob("*.conf"))
    if not hosts:
        raise click.ClickException(f"No hay SoT en {sot_dir}")

    any_drift = False
    for name in hosts:
        sot_path = sot_dir / f"{name}.conf"
        if not sot_path.is_file():
            logger.warning("Sin SoT para %s (%s)", name, sot_path)
            continue
        extract_path = _latest_extract(output_dir, name)
        if extract_path is None:
            logger.warning("Sin extract para %s; corre netenforcer extract --host %s", name, name)
            continue
        result = compare_configs(
            name,
            sot_path.read_text(encoding="utf-8"),
            extract_path.read_text(encoding="utf-8"),
        )
        if not result.has_drift:
            logger.info("%s: sin drift (%s líneas iguales)", name, result.equal_count)
            continue
        any_drift = True
        logger.warning("%s: DRIFT (%s cambios)", name, len(result.changes))
        for change in result.changes:
            verb = "falta en equipo" if change.operation == "delete" else "extra en equipo"
            logger.warning("  [%s] %s: %s", change.severity, verb, change.line)

    if any_drift:
        raise SystemExit(1)


if __name__ == "__main__":
    cli()
