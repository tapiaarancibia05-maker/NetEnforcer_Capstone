"""Cruza drift (SoT vs running) con syslog para atribución quién/cuándo."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from netenforcer.config.settings import Settings, get_settings
from netenforcer.config.sot_registry import get_entry
from netenforcer.diff_engine.compare import DiffResult, compare_configs

_SYSLOG_LINE = re.compile(
    r"^(?P<ts_syslog>\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+"
    r"(?P<tag>[\w-]+):\s+"
    r"(?P<msg>.+)$"
)
_KV = re.compile(r"(\w+)=([^\s]+)")


@dataclass
class SyslogEvent:
    """Evento parseado de syslog."""

    raw: str
    host: str
    tag: str
    message: str
    ts_syslog: str
    ts_iso: Optional[str] = None
    user: Optional[str] = None
    fields: dict[str, str] = field(default_factory=dict)


@dataclass
class AttributionReport:
    """Informe unificado por host."""

    schema: str = "netenforcer.attribution_report.v1"
    generated_at: str = ""
    host: str = ""
    has_drift: bool = False
    diff: dict = field(default_factory=dict)
    attribution: dict = field(default_factory=dict)


def latest_extract(extract_dir: Path, host: str) -> Optional[Path]:
    """Último extract de un host (prefiere *_aws.txt del lab EC2)."""
    if host == "meraki":
        latest = extract_dir / "meraki" / "latest.txt"
        if latest.is_file():
            return latest
    aws = sorted(extract_dir.glob(f"{host}_*_aws.txt"))
    if aws:
        return aws[-1]
    matches = sorted(extract_dir.glob(f"{host}_*.txt"))
    return matches[-1] if matches else None


def parse_syslog(text: str) -> list[SyslogEvent]:
    """Parsea líneas device-auth / device-config (y fw1-* legacy)."""
    events: list[SyslogEvent] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if not any(t in line for t in ("device-auth", "device-config", "fw1-auth", "fw1-config")):
            continue
        match = _SYSLOG_LINE.match(line)
        if not match:
            continue
        fields = dict(_KV.findall(match.group("msg")))
        user = fields.get("user") or fields.get("by")
        events.append(
            SyslogEvent(
                raw=line,
                host=match.group("host"),
                tag=match.group("tag"),
                message=match.group("msg"),
                ts_syslog=match.group("ts_syslog"),
                ts_iso=fields.get("at"),
                user=user,
                fields=fields,
            )
        )
    return events


def _parse_iso(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def correlate_host(host: str, diff: DiffResult, events: list[SyslogEvent]) -> AttributionReport:
    """Asocia drift de un host con login/config en syslog."""
    host_events = [e for e in events if e.host == host or e.fields.get("host") == host]
    auth_ok = [e for e in host_events if "auth" in e.tag and "success" in e.message]
    auth_fail = [e for e in host_events if "auth" in e.tag and "failure" in e.message]
    config_ev = [e for e in host_events if "config" in e.tag]

    user: Optional[str] = None
    login_log: Optional[str] = None
    config_log: Optional[str] = None
    confidence = "none"

    if config_ev:
        latest_cfg = config_ev[-1]
        config_log = latest_cfg.raw
        user = latest_cfg.user or latest_cfg.fields.get("by")
        cfg_ts = _parse_iso(latest_cfg.ts_iso)
        for ev in reversed(auth_ok):
            ev_ts = _parse_iso(ev.ts_iso)
            if user and ev.user and ev.user != user:
                continue
            if cfg_ts and ev_ts and ev_ts > cfg_ts:
                continue
            login_log = ev.raw
            user = user or ev.user
            break
        if not login_log and auth_ok:
            login_log = auth_ok[-1].raw
            user = user or auth_ok[-1].user
        if user and login_log and config_log:
            confidence = "high"
        elif user or config_log:
            confidence = "medium"
    elif auth_ok and diff.has_drift:
        login_log = auth_ok[-1].raw
        user = auth_ok[-1].user
        confidence = "medium" if user else "low"

    changes = [
        {
            "operation": c.operation,
            "line": c.line,
            "severity": c.severity,
        }
        for c in diff.changes
    ]

    return AttributionReport(
        generated_at=datetime.now(timezone.utc).isoformat(),
        host=host,
        has_drift=diff.has_drift,
        diff={"equal_count": diff.equal_count, "changes": changes},
        attribution={
            "user": user,
            "confidence": confidence,
            "method": "syslog_correlation",
            "login_log": login_log,
            "config_log": config_log,
            "failed_logins_recent": len(auth_fail),
            "notes": (
                "Sin drift: no se busca responsable."
                if not diff.has_drift
                else (
                    "Usuario identificado: login RADIUS + device-config en syslog."
                    if confidence == "high"
                    else "Correlacion parcial en syslog; revisar login y device-config."
                )
            ),
        },
    )


def diff_hosts(
    host_ids: list[str],
    settings: Settings | None = None,
) -> list[tuple[str, DiffResult]]:
    """Compara SoT vs último extract por host."""
    settings = settings or get_settings()
    extract_dir = settings.extracted_configs_dir
    results: list[tuple[str, DiffResult]] = []
    for name in host_ids:
        entry = get_entry(name)
        if entry is None:
            continue
        sot_path = entry.resolve(settings)
        extract_path = latest_extract(extract_dir, name)
        if not sot_path.is_file():
            continue
        if extract_path is None:
            continue
        diff = compare_configs(
            name,
            sot_path.read_text(encoding="utf-8"),
            extract_path.read_text(encoding="utf-8"),
            kind=entry.kind,
        )
        results.append((name, diff))
    return results


def build_reports(
    syslog_text: str,
    host_ids: list[str],
    settings: Settings | None = None,
) -> list[AttributionReport]:
    """Genera informes de atribución para los hosts indicados."""
    events = parse_syslog(syslog_text)
    diffs = diff_hosts(host_ids, settings)
    return [correlate_host(host, diff, events) for host, diff in diffs]


def render_text(reports: list[AttributionReport]) -> str:
    """Informe legible en consola."""
    lines: list[str] = [
        "",
        "=" * 60,
        "  NetEnforcer — Informe drift + atribución",
        "=" * 60,
    ]
    any_drift = False
    for rep in reports:
        lines.append("")
        lines.append(f"Host: {rep.host}")
        if not rep.has_drift:
            lines.append("  Estado: OK — sin drift vs SoT")
            continue
        any_drift = True
        lines.append("  Estado: DRIFT detectado")
        for ch in rep.diff.get("changes", []):
            verb = (
                "FALTA en equipo (estaba en SoT)"
                if ch["operation"] == "delete"
                else "EXTRA en equipo"
            )
            lines.append(f"    [{ch['severity']}] {verb}: {ch['line']}")
        att = rep.attribution
        lines.append("  --- Atribucion (syslog) ---")
        user = att.get("user")
        confidence = att.get("confidence", "none")
        if user and confidence == "high":
            lines.append(f"    Usuario: {user}")
        elif user:
            lines.append(f"    Usuario probable: {user}")
            lines.append("    Motivo: evidencia parcial en syslog (sin correlacion completa)")
        else:
            lines.append("    Usuario: no identificado en syslog")
            lines.append("    Tip: entra con ne-auth-vtysh.sh, no docker exec vtysh")
        if att.get("login_log"):
            lines.append(f"    Login: {att['login_log']}")
        if att.get("config_log"):
            lines.append(f"    Cambio: {att['config_log']}")
    lines.append("")
    if any_drift:
        lines.append("Resumen: hay drift — revisa usuario y timestamp arriba.")
    else:
        lines.append("Resumen: sin drift en los hosts consultados.")
    lines.append("")
    return "\n".join(lines)


def write_json_report(
    reports: list[AttributionReport],
    output_path: Path,
) -> None:
    """Persiste informe en JSON."""
    payload = {
        "schema": "netenforcer.attribution_report.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "hosts": [asdict(r) for r in reports],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def default_attribution_hosts() -> list[str]:
    """Hosts con login RADIUS (atribución syslog)."""
    return ["r1", "r2"]
