"""Orquestacion de extract via Nornir (compartido CLI + pipeline)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from nornir import InitNornir
from nornir.core.task import Result, Task

from netenforcer.config.settings import Settings
from netenforcer.config.sot_registry import get_entry
from netenforcer.diff_engine.normalize import ocultar_secretos
from netenforcer.extractor.frr import FrrExtractor
from netenforcer.extractor.iptables import IptablesExtractor
from netenforcer.extractor.l2switch import L2SwitchExtractor
from netenforcer.extractor.srlinux import SrlinuxExtractor
from netenforcer.extractor.quality import is_extract_incomplete, is_vtysh_error_output

logger = logging.getLogger(__name__)

_EXTRACTORS = {
    "srlinux": SrlinuxExtractor,
    "frr": FrrExtractor,
    "firewall": IptablesExtractor,
    "l2switch": L2SwitchExtractor,
}


def _apply_credentials(nr, username: str, password: str) -> None:
    nr.inventory.defaults.username = username
    nr.inventory.defaults.password = password
    for host in nr.inventory.hosts.values():
        if not host.username:
            host.username = username
        if not host.password:
            host.password = password


def _extract_task(task: Task) -> Result:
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


def extract_hosts(host_names: list[str], settings: Settings) -> list[str]:
    """Extrae y guarda running-config de los hosts indicados.

    Args:
        host_names: Ids de inventario.
        settings: Rutas y credenciales.

    Returns:
        Lista de hosts guardados correctamente.
    """
    if not host_names:
        return []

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
    if len(host_names) == 1:
        nr = nr.filter(name=host_names[0])
    else:
        allowed = set(host_names)
        nr = nr.filter(lambda h: h.name in allowed)
    result = nr.run(task=_extract_task, name="extract-running-config")

    output_dir = settings.extracted_configs_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    saved: list[str] = []

    for hostname, multi in result.items():
        first = multi[0]
        if getattr(first, "skipped", False):
            logger.info("Se omite %s (sin extractor)", hostname)
            continue
        if multi.failed or not first.result:
            logger.error("Extract fallo en %s", hostname)
            continue
        raw = ocultar_secretos(str(first.result))
        # Msg 51 §5: error de vtysh no es configuración.
        if is_vtysh_error_output(raw):
            logger.error("Extract fallido en %s (salida vtysh: error); no se guarda", hostname)
            continue
        # Msg 53: no pisar el último extract bueno con una lectura incompleta
        # (p. ej. durante el arranque del lab → cientos de drift falsos).
        entry = get_entry(hostname, settings)
        if entry is not None:
            sot_path = entry.resolve(settings)
            if sot_path.is_file():
                sot_text = sot_path.read_text(encoding="utf-8")
                if is_extract_incomplete(raw, sot_text):
                    logger.warning(
                        "Extract incompleto en %s (%s líneas vs SoT); no se guarda",
                        hostname,
                        sum(1 for ln in raw.splitlines() if ln.strip()),
                    )
                    continue
        path = output_dir / f"{hostname}_{stamp}.txt"
        # Nunca se guardan claves en disco: se reemplazan por su marcador.
        path.write_text(raw, encoding="utf-8")
        logger.info("Config guardada: %s", path)
        saved.append(hostname)
    return saved
