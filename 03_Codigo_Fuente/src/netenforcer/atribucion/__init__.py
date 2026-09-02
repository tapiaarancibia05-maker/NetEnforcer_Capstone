"""Atribución: cruce diff + syslog (quién/cuándo)."""

from netenforcer.atribucion.correlate import (
    AttributionReport,
    build_reports,
    default_attribution_hosts,
    render_text,
    write_json_report,
)

__all__ = [
    "AttributionReport",
    "build_reports",
    "default_attribution_hosts",
    "render_text",
    "write_json_report",
]
