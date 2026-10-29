"""Ejecuta el ciclo completo: extract, diff y atribucion."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from netenforcer.atribucion import build_reports, default_attribution_hosts, write_json_report
from netenforcer.atribucion.correlate import latest_extract
from netenforcer.atribucion.syslog_lab import fetch_lab_syslog
from netenforcer.config.settings import Settings, get_settings
from netenforcer.config.sot_registry import iter_entries
from netenforcer.diff_engine.compare import compare_configs
from netenforcer.extractor.runner import extract_hosts

logger = logging.getLogger(__name__)


def _run_diff(settings: Settings) -> dict[str, object]:
    """Compara SoT vs ultimo extract por host monitoreado."""
    summary: dict[str, object] = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "hosts": [],
        "any_drift": False,
    }
    hosts_out: list[dict] = []
    for entry in iter_entries(settings):
        sot_path = entry.resolve(settings)
        extract_path = latest_extract(settings.extracted_configs_dir, entry.host_id)
        if not sot_path.is_file():
            logger.warning("Sin SoT: %s", entry.host_id)
            continue
        if extract_path is None:
            hosts_out.append({"host": entry.host_id, "status": "no-data"})
            continue
        diff = compare_configs(
            entry.host_id,
            sot_path.read_text(encoding="utf-8"),
            extract_path.read_text(encoding="utf-8"),
            kind=entry.kind,
        )
        if diff.has_drift:
            summary["any_drift"] = True
        hosts_out.append(
            {
                "host": entry.host_id,
                "status": "drift" if diff.has_drift else "sync",
                "changes": len(diff.changes),
            }
        )
        logger.info(
            "%s: %s (%s cambios)",
            entry.host_id,
            "DRIFT" if diff.has_drift else "OK",
            len(diff.changes),
        )
    summary["hosts"] = hosts_out
    return summary


def _run_attribution(settings: Settings) -> Path | None:
    """Correlaciona drift con syslog del lab y change log Meraki."""
    try:
        syslog_text = fetch_lab_syslog(settings)
    except (RuntimeError, FileNotFoundError) as exc:
        logger.warning("No se pudo leer syslog: %s", exc)
        syslog_text = ""
    meraki_snap = settings.extracted_configs_dir / "meraki" / "latest.json"
    if not syslog_text.strip():
        logger.warning(
            "Syslog vacio (sin device-auth/device-config); se intenta Meraki igual"
        )
        if not meraki_snap.is_file():
            return None
    hosts = default_attribution_hosts()
    reports = build_reports(syslog_text, hosts, settings)
    if not reports:
        return None
    out_path = settings.attribution_json_path
    write_json_report(reports, out_path)
    logger.info("Informe atribucion: %s", out_path)
    return out_path


def _extract_meraki(settings: Settings) -> bool:
    """Baja Meraki y lo deja como extract. No corta el pipeline si la API falla.

    Args:
        settings: Incluye `MERAKI_API_KEY`.

    Returns:
        True si se guardó un extract.
    """
    if not settings.meraki_api_key.strip():
        logger.info("Meraki omitido: sin MERAKI_API_KEY")
        return False
    from netenforcer.extractor.meraki import MerakiApiError, pull_and_diff

    try:
        report = pull_and_diff(settings)
    except MerakiApiError as exc:
        logger.error("Extract Meraki fallo: %s", exc)
        return False
    logger.info("Meraki: %s", "CAMBIO" if report.has_changes else "OK")
    return True


def run_pipeline(
    settings: Settings | None = None,
    *,
    include_attribution: bool = True,
) -> dict[str, object]:
    """Pipeline completo para cron en EC2 (y post-rollback del dashboard).

    Args:
        settings: Rutas y parametros de runtime.
        include_attribution: Si False, solo extract + diff (verificación rápida
            tras rollback; el cron sigue con atribución completa).

    Returns:
        Resumen JSON-serializable del ciclo.
    """
    settings = settings or get_settings()
    settings.state_dir.mkdir(parents=True, exist_ok=True)

    monitored = [e.host_id for e in iter_entries(settings) if e.kind != "meraki"]
    logger.info("=== Pipeline: extract (%s) ===", ", ".join(monitored))
    extracted = extract_hosts(monitored, settings)
    if _extract_meraki(settings):
        extracted.append("meraki")

    logger.info("=== Pipeline: diff ===")
    diff_summary = _run_diff(settings)
    diff_path = settings.state_dir / "diff" / "latest.json"
    diff_path.parent.mkdir(parents=True, exist_ok=True)
    diff_path.write_text(json.dumps(diff_summary, indent=2) + "\n", encoding="utf-8")

    attr_path: Path | None = None
    if include_attribution:
        logger.info("=== Pipeline: atribucion ===")
        attr_path = _run_attribution(settings)
    else:
        logger.info("=== Pipeline: atribucion omitida (verificación post-rollback) ===")

    result = {
        "schema": "netenforcer.pipeline_run.v1",
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "extracted_hosts": extracted,
        "diff": diff_summary,
        "attribution_path": str(attr_path) if attr_path else None,
    }
    run_log = settings.state_dir / "pipeline" / "last_run.json"
    run_log.parent.mkdir(parents=True, exist_ok=True)
    run_log.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    logger.info("Pipeline terminado: %s", run_log)
    return result
