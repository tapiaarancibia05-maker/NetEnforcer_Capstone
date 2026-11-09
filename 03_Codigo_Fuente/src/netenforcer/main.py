"""CLI de NetEnforcer (Click)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import click
from nornir import InitNornir

from netenforcer.config.settings import get_settings
from netenforcer.config.sot_registry import get_entry, iter_entries
from netenforcer.extractor.runner import extract_hosts
from netenforcer.utils.logging_config import setup_logging

logger = logging.getLogger(__name__)


@click.group()
def cli() -> None:
    """NetEnforcer — extracción y auditoría de configuración."""
    setup_logging()


@cli.command("extract")
@click.option("--host", "host_name", default=None, help="Nombre de host del inventario.")
@click.option("--all", "extract_all", is_flag=True, help="Extraer todos los hosts.")
@click.option(
    "--monitored",
    "monitored_only",
    is_flag=True,
    help="Solo hosts con SoT registrada (r1-r4, sw1, fw1).",
)
def extract_cmd(
    host_name: Optional[str],
    extract_all: bool,
    monitored_only: bool,
) -> None:
    """Extrae running-config y lo guarda en disco.

    Args:
        host_name: Un host concreto.
        extract_all: Extraer el inventario completo.
        monitored_only: Solo hosts del registro SoT (recomendado en EC2).
    """
    if not host_name and not extract_all and not monitored_only:
        raise click.UsageError("Indica --host NOMBRE, --all o --monitored")

    settings = get_settings()

    if host_name:
        host_ids = [host_name]
        inventory_dir = settings.nornir_inventory_dir
        nr = InitNornir(
            runner={"plugin": "threaded", "options": {"num_workers": 1}},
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
        if host_name not in nr.inventory.hosts:
            raise click.ClickException(f"Host no encontrado: {host_name}")
    elif monitored_only:
        host_ids = [e.host_id for e in iter_entries()]
    else:
        inventory_dir = settings.nornir_inventory_dir
        nr = InitNornir(
            runner={"plugin": "threaded", "options": {"num_workers": 1}},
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
        host_ids = list(nr.inventory.hosts.keys())

    saved = extract_hosts(host_ids, settings)
    if not saved:
        raise click.ClickException("No se guardo ningun extract")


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
    output_dir = settings.extracted_configs_dir

    if host_name:
        entry = get_entry(host_name)
        if entry is None:
            raise click.ClickException(f"Sin SoT registrada para: {host_name}")
        hosts_to_check = [entry]
    else:
        hosts_to_check = list(iter_entries())

    any_drift = False
    for entry in hosts_to_check:
        sot_path = entry.resolve(settings)
        if not sot_path.is_file():
            logger.warning("Sin SoT para %s (%s)", entry.host_id, sot_path)
            continue
        extract_path = _latest_extract(output_dir, entry.host_id)
        if extract_path is None:
            logger.warning(
                "Sin extract para %s; corre netenforcer extract --host %s",
                entry.host_id,
                entry.host_id,
            )
            continue
        result = compare_configs(
            entry.host_id,
            sot_path.read_text(encoding="utf-8"),
            extract_path.read_text(encoding="utf-8"),
            kind=entry.kind,
        )
        if not result.has_drift:
            logger.info("%s: sin drift (%s líneas iguales)", entry.host_id, result.equal_count)
            continue
        any_drift = True
        logger.warning("%s: DRIFT (%s cambios)", entry.host_id, len(result.changes))
        for change in result.changes:
            verb = "falta en equipo" if change.operation == "delete" else "extra en equipo"
            logger.warning("  [%s] %s: %s", change.severity, verb, change.line)

    if any_drift:
        raise SystemExit(1)


@cli.command("informe")
@click.option(
    "--syslog-file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    default=None,
    help="Archivo syslog local (device-auth / device-config).",
)
@click.option(
    "--syslog-docker",
    is_flag=True,
    help="Leer syslog del contenedor lab (EC2; ver SYSLOG_CONTAINER en .env).",
)
@click.option(
    "--host",
    "host_names",
    multiple=True,
    help="Host a correlacionar (default: r1, r2 con login RADIUS).",
)
@click.option(
    "--json-out",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Ruta para guardar informe JSON.",
)
def informe_cmd(
    syslog_file: Optional[Path],
    syslog_docker: bool,
    host_names: tuple[str, ...],
    json_out: Optional[Path],
) -> None:
    """Diff + atribucion: cruza drift con syslog (quien/cuando)."""
    from netenforcer.atribucion import (
        build_reports,
        default_attribution_hosts,
        render_text,
        write_json_report,
    )
    from netenforcer.atribucion.syslog_lab import fetch_lab_syslog

    if not syslog_file and not syslog_docker:
        raise click.UsageError("Indica --syslog-file RUTA o --syslog-docker")
    if syslog_file and syslog_docker:
        raise click.UsageError("Usa solo uno: --syslog-file o --syslog-docker")

    settings = get_settings()
    hosts = list(host_names) if host_names else default_attribution_hosts()
    if syslog_docker:
        syslog_text = fetch_lab_syslog(settings)
    else:
        syslog_text = syslog_file.read_text(encoding="utf-8")  # type: ignore[union-attr]
    reports = build_reports(syslog_text, hosts, settings)

    click.echo(render_text(reports))

    out_path = json_out or settings.attribution_json_path
    write_json_report(reports, out_path)
    logger.info("Informe JSON: %s", out_path)

    if any(r.has_drift for r in reports):
        raise SystemExit(1)


@cli.command("meraki")
@click.option(
    "--timespan",
    default=86400,
    show_default=True,
    type=int,
    help="Segundos de historial del change log de Meraki.",
)
def meraki_cmd(timespan: int) -> None:
    """Baja config y change log de Meraki y avisa si hubo cambios.

    Args:
        timespan: Ventana de cambios a consultar, en segundos.
    """
    from netenforcer.extractor.meraki import MerakiApiError, pull_and_diff

    try:
        report = pull_and_diff(get_settings(), timespan_seconds=timespan)
    except MerakiApiError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(report.text)
    if report.has_changes:
        raise SystemExit(1)


@cli.command("pipeline")
def pipeline_cmd() -> None:
    """Extract + diff + atribucion (cron EC2)."""
    from netenforcer.pipeline.run import run_pipeline

    result = run_pipeline()
    if result.get("diff", {}).get("any_drift"):
        raise SystemExit(1)


@cli.group("sot")
def sot_group() -> None:
    """Operaciones sobre la Source of Truth (promote / GitOps)."""


@sot_group.command("promote")
@click.argument("host_name")
@click.option(
    "--ticket",
    required=True,
    help="Referencia del cambio planificado (ej. CHG-042).",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Muestra diff y cuerpo propuesto sin escribir la SoT.",
)
@click.option(
    "--force",
    is_flag=True,
    help="Permite hosts de demo bloqueados (meraki). Usar con criterio.",
)
def sot_promote_cmd(host_name: str, ticket: str, dry_run: bool, force: bool) -> None:
    """Incorpora el último extract a la SoT (cambio planificado aprobado).

    Args:
        host_name: Host del registro SoT (r1, fw1, …).
        ticket: Ticket / CHG del cambio.
        dry_run: No escribe disco.
        force: Omite bloqueo de demo Meraki.
    """
    from netenforcer.sot import PromoteError, promote_host

    try:
        result = promote_host(
            host_name,
            ticket,
            dry_run=dry_run,
            force=force,
        )
    except PromoteError as exc:
        raise click.ClickException(str(exc)) from exc

    if result.diff_before.has_drift:
        click.echo(
            f"{result.host_id}: {len(result.diff_before.changes)} cambio(s) "
            f"respecto a la SoT actual (kind={result.kind})"
        )
        for change in result.diff_before.changes[:20]:
            verb = "falta en equipo" if change.operation == "delete" else "extra en equipo"
            click.echo(f"  [{change.severity}] {verb}: {change.line}")
        if len(result.diff_before.changes) > 20:
            click.echo(f"  … y {len(result.diff_before.changes) - 20} más")
    else:
        click.echo(f"{result.host_id}: extract ya alineado con la SoT (0 drift)")

    click.echo(f"Extract: {result.extract_path}")
    click.echo(f"SoT:     {result.sot_path}")
    if dry_run:
        click.echo("Dry-run: no se escribió disco.")
        click.echo("--- cuerpo propuesto (primeras líneas) ---")
        preview = "\n".join(result.new_body.splitlines()[:25])
        click.echo(preview)
        if result.new_body.count("\n") > 25:
            click.echo("…")
    else:
        click.echo("SoT escrita. Siguiente paso:")
        click.echo(f"  git add {result.sot_path.as_posix()}")
        click.echo(f'  git commit -m "{result.commit_hint}"')
        click.echo("  git push origin main")


@sot_group.command("history")
@click.option("--limit", default=20, show_default=True, type=int, help="Filas a mostrar (1–200).")
@click.option("--host", "host_filter", default=None, help="Filtrar por host_id (ej. r2).")
def sot_history_cmd(limit: int, host_filter: str | None) -> None:
    """Lista el historial auxiliar de promotes (Postgres db-sot detrás de fw1).

    Requiere ``SOT_HISTORY_DSN`` en el entorno. La SoT canónica sigue en Git.
    """
    from netenforcer.sot import list_promote_events

    try:
        rows = list_promote_events(limit=limit, host_id=host_filter)
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc

    if not rows:
        click.echo(
            "Sin eventos (DSN vacío, BD caída o tabla sin filas). "
            "Ver 05_Laboratorio/dev/propuesta_ha/db-sot/README.md"
        )
        return

    for row in rows:
        flags = []
        if row.dry_run:
            flags.append("dry-run")
        if row.wrote:
            flags.append("wrote")
        flag_s = ",".join(flags) or "-"
        click.echo(
            f"{row.created_at}  {row.host_id:12}  ticket={row.ticket}  "
            f"changes={row.change_count}  [{flag_s}]  amb={row.ambiente or '-'}"
        )


@sot_group.command("aplicar")
def sot_aplicar_cmd() -> None:
    """Aplica la SoT a los equipos del lab (FRR, iptables y L2), como un Rollback de todos.

    La llama el arranque del lab tras el redeploy, para que los cambios aceptados en la SoT no se
    pierdan al reiniciar la EC2. Sale con código 1 si algún equipo falla.
    """
    from netenforcer.remediacion.rollback import apply_sot_to_lab

    results = apply_sot_to_lab()
    for host_id, status in results:
        click.echo(f"{host_id:16} {status}")
    if any(status.startswith("error") for _, status in results):
        raise SystemExit(1)


@cli.command("meraki-remote-ip")
@click.option(
    "--org-id",
    default="1799265",
    show_default=True,
    help="Organization ID de Meraki (Net_EnforcerDuoc_2).",
)
@click.option(
    "--network-id",
    default="L_3893924827815216515",
    show_default=True,
    help="Network ID de Net_EnforcerDuoc_2.",
)
def meraki_remote_ip_cmd(org_id: str, network_id: str) -> None:
    """Imprime la IP pública activa del MX (uplink) para el peer IPsec.

    Args:
        org_id: Organización Meraki.
        network_id: Red del lab AFP Uno / Duoc (Net_EnforcerDuoc_2).
    """
    from netenforcer.extractor.meraki import MerakiApiError, MerakiDashboard, fetch_mx_public_ip

    try:
        client = MerakiDashboard(get_settings().meraki_api_key)
        public_ip = fetch_mx_public_ip(client, organization_id=org_id, network_id=network_id)
    except MerakiApiError as exc:
        raise click.ClickException(str(exc)) from exc
    if not public_ip:
        raise click.ClickException("Meraki no reporta publicIp activa en el uplink")
    click.echo(public_ip)


@cli.command("rollback-meraki")
@click.argument("host_id", default="meraki")
@click.option(
    "--simular",
    is_flag=True,
    help="Msg 30: calcula el plan SoT vs extract y muestra PUT sin escribir.",
)
@click.option(
    "--operator",
    default="cli",
    show_default=True,
    help="Operador para auditoría (solo con apply real vía dashboard se usa NOC).",
)
@click.option(
    "--reason",
    default="simulación rollback Meraki desde CLI",
    show_default=True,
    help="Nota (≥ 10 caracteres).",
)
def rollback_meraki_cmd(host_id: str, simular: bool, operator: str, reason: str) -> None:
    """Simula (o aplica vía motor) el rollback Meraki contra el último extract.

    Uso seguro recomendado: ``netenforcer rollback-meraki meraki --simular``.
    Sin ``--simular`` exige confirmación del host_id y escribe en el MX (protocolo QA).
    """
    from netenforcer.remediacion.rollback import RollbackError, rollback_host

    if not simular:
        click.confirm(
            f"¿Aplicar rollback REAL en '{host_id}'? (usa --simular para dry-run)",
            abort=True,
        )
    try:
        result = rollback_host(
            host_id,
            operator=operator,
            reason=reason,
            confirm=host_id,
            simulate=simular,
        )
    except RollbackError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"status={result.status} audit={result.audit_id}")
    click.echo(f"detail={result.detail}")
    if result.status == "simulated":
        click.echo("(sin PUT; revisa los logs SIMULAR PUT para el plan)")


if __name__ == "__main__":
    cli()
