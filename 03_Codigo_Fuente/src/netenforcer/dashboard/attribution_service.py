"""Atribucion para el dashboard (lee cache o recalcula)."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path

from netenforcer.atribucion import build_reports, default_attribution_hosts, write_json_report
from netenforcer.atribucion.syslog_lab import fetch_lab_syslog
from netenforcer.config.settings import Settings, get_settings

logger = logging.getLogger(__name__)


@dataclass
class AttributionView:
    """Vista de atribucion para la API REST."""

    host: str
    has_drift: bool
    user: str | None
    confidence: str
    login_log: str | None
    config_log: str | None
    notes: str | None

    def to_dict(self) -> dict:
        return {
            "host": self.host,
            "hasDrift": self.has_drift,
            "user": self.user,
            "confidence": self.confidence,
            "loginLog": self.login_log,
            "configLog": self.config_log,
            "notes": self.notes,
        }


def _report_to_view(data: dict) -> AttributionView:
    att = data.get("attribution", {})
    return AttributionView(
        host=data.get("host", ""),
        has_drift=bool(data.get("has_drift")),
        user=att.get("user"),
        confidence=att.get("confidence", "none"),
        login_log=att.get("login_log"),
        config_log=att.get("config_log"),
        notes=att.get("notes"),
    )


def _load_cached(path: Path) -> list[AttributionView]:
    if not path.is_file():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    hosts = payload.get("hosts", [])
    return [_report_to_view(h) for h in hosts]


def refresh_attribution(settings: Settings | None = None) -> list[AttributionView]:
    """Recalcula atribucion desde syslog del lab y persiste JSON."""
    settings = settings or get_settings()
    try:
        syslog_text = fetch_lab_syslog(settings)
    except (RuntimeError, FileNotFoundError) as exc:
        logger.warning("Atribucion no disponible: %s", exc)
        return []
    if not syslog_text.strip():
        return []
    hosts = default_attribution_hosts()
    reports = build_reports(syslog_text, hosts, settings)
    write_json_report(reports, settings.attribution_json_path)
    return [
        AttributionView(
            host=r.host,
            has_drift=r.has_drift,
            user=r.attribution.get("user"),
            confidence=r.attribution.get("confidence", "none"),
            login_log=r.attribution.get("login_log"),
            config_log=r.attribution.get("config_log"),
            notes=r.attribution.get("notes"),
        )
        for r in reports
    ]


def list_attribution(
    settings: Settings | None = None,
    refresh: bool = False,
) -> list[AttributionView]:
    """Lista atribucion por host (cache o refresh)."""
    settings = settings or get_settings()
    if refresh:
        return refresh_attribution(settings)
    return _load_cached(settings.attribution_json_path)


def get_attribution(
    device_id: str,
    settings: Settings | None = None,
    refresh: bool = False,
) -> AttributionView | None:
    """Atribucion de un host."""
    for item in list_attribution(settings, refresh=refresh):
        if item.host == device_id:
            return item
    return None
