"""Cruza drift (SoT vs running) con syslog para atribución quién/cuándo."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from netenforcer.config.settings import Settings, get_settings
from netenforcer.config.sot_registry import get_entry
from netenforcer.diff_engine.compare import DiffResult, compare_configs

logger = logging.getLogger(__name__)

_SYSLOG_LINE = re.compile(
    r"^(?P<ts_syslog>\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+"
    r"(?P<tag>[\w-]+):\s+"
    r"(?P<msg>.+)$"
)
_KV = re.compile(r"(\w+)=([^\s]+)")

# Diff LCS → contrato dashboard (README «Atribución por línea»).
_OP_TO_API = {"insert": "added", "delete": "removed"}
_IP_FIELD_KEYS = ("sourceIp", "source_ip", "from", "ip", "src", "client", "clientIp")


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


def _norm_line(text: str) -> str:
    """Normaliza texto de línea para emparejar diff ↔ evidencia."""
    return " ".join(str(text or "").split())


def _ts_display(ts: Optional[str]) -> Optional[str]:
    """Formato UTC ``YYYY-MM-DD HH:MM:SS`` que espera el dashboard."""
    if not ts:
        return None
    dt = _parse_iso(ts)
    if dt is not None:
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    cleaned = str(ts).replace("T", " ").replace("Z", "").strip()
    if "." in cleaned:
        cleaned = cleaned.split(".", 1)[0]
    return cleaned or None


def _source_ip_from_event(event: SyslogEvent) -> Optional[str]:
    """IP de origen si el syslog la trae (campos opcionales)."""
    for key in _IP_FIELD_KEYS:
        value = event.fields.get(key)
        if value:
            return value
    return None


def _event_mentions_line(event: SyslogEvent, line: str) -> bool:
    """True si el mensaje/cmd del evento contiene la línea de drift."""
    needle = _norm_line(line)
    if len(needle) < 3:
        return False
    haystacks = [
        event.message,
        event.fields.get("cmd", ""),
        event.fields.get("line", ""),
        event.fields.get("config", ""),
    ]
    return any(needle in _norm_line(h) for h in haystacks if h)


def _line_attribution_ssh(
    diff: DiffResult,
    *,
    config_ev: list[SyslogEvent],
    host_user: Optional[str],
    host_confidence: str,
    host_ip: Optional[str],
    host_ts: Optional[str],
    host_evidence: Optional[str],
) -> list[dict]:
    """Arma ``changes[]`` por línea (contrato dashboard, channel=ssh).

    Si un ``device-config`` menciona el texto de la línea → confianza alta y
    evidencia de ese evento. Si no, hereda la atribución del host (syslog
    actual no registra cada comando vtysh) para que el NOC no muestre
    «No identificado» cuando sí hay usuario a nivel equipo.
    """
    rows: list[dict] = []
    for change in diff.changes:
        api_op = _OP_TO_API.get(change.operation)
        if api_op is None:
            continue
        matched = next((e for e in reversed(config_ev) if _event_mentions_line(e, change.line)), None)
        if matched is not None:
            rows.append(
                {
                    "operation": api_op,
                    "line": change.line,
                    "user": matched.user or matched.fields.get("by") or host_user,
                    "sourceIp": _source_ip_from_event(matched) or host_ip,
                    "ts": _ts_display(matched.ts_iso) or host_ts,
                    "channel": "ssh",
                    "confidence": "high",
                    "evidence": matched.raw,
                }
            )
            continue
        if not host_user and host_confidence in ("none", "low"):
            # Sin responsable de host: omitir → UI «No identificado».
            continue
        rows.append(
            {
                "operation": api_op,
                "line": change.line,
                "user": host_user,
                "sourceIp": host_ip,
                "ts": host_ts,
                "channel": "ssh",
                "confidence": host_confidence if host_confidence != "none" else "low",
                "evidence": host_evidence,
            }
        )
    return rows


def _meraki_event_blobs(event: dict) -> list[str]:
    """Textos del change log útiles para emparejar con líneas SoT."""
    blobs: list[str] = []
    for key in ("label", "page", "oldValue", "newValue", "ssidName", "vlanId"):
        value = event.get(key)
        if value is None:
            continue
        if isinstance(value, (dict, list)):
            blobs.append(json.dumps(value, ensure_ascii=False, sort_keys=True))
        else:
            blobs.append(str(value))
    return blobs


def _meraki_event_matches_line(event: dict, line: str) -> bool:
    needle = _norm_line(line)
    if len(needle) < 3:
        return False
    for blob in _meraki_event_blobs(event):
        norm = _norm_line(blob)
        if needle in norm or norm in needle:
            return True
        # Tokens significativos (p. ej. nombre VLAN / puerto) dentro del label.
        tokens = [t for t in needle.split() if len(t) >= 4 and not t.isdigit()]
        if tokens and all(t.lower() in norm.lower() for t in tokens[:3]):
            return True
    return False


def load_meraki_change_events(extract_dir: Path) -> list[dict]:
    """Lee ``configuration_changes`` del último snapshot Meraki (JSON)."""
    latest = extract_dir / "meraki" / "latest.json"
    if not latest.is_file():
        return []
    try:
        payload = json.loads(latest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("No se pudo leer change log Meraki: %s", exc)
        return []
    events: list[dict] = []
    for org in payload.get("organizations") or []:
        if not isinstance(org, dict):
            continue
        for item in org.get("configuration_changes") or []:
            if isinstance(item, dict):
                events.append(item)
    return events


def _line_attribution_meraki(diff: DiffResult, events: list[dict]) -> list[dict]:
    """``changes[]`` Meraki: empareja diff con ``configurationChanges``."""
    rows: list[dict] = []
    if not diff.has_drift:
        return rows
    # Último admin conocido del change log (fallback si no hay match fino).
    latest_admin: Optional[str] = None
    latest_ts: Optional[str] = None
    latest_ev: Optional[dict] = None
    for event in events:
        email = event.get("adminEmail") or event.get("adminName")
        if email:
            latest_admin = str(email)
            latest_ts = _ts_display(str(event.get("ts") or "") or None)
            latest_ev = event

    for change in diff.changes:
        api_op = _OP_TO_API.get(change.operation)
        if api_op is None:
            continue
        matched = next(
            (e for e in reversed(events) if _meraki_event_matches_line(e, change.line)),
            None,
        )
        if matched is not None:
            admin = matched.get("adminEmail") or matched.get("adminName") or latest_admin
            evidence = (
                f"{matched.get('ts')} {admin} {matched.get('page')} — {matched.get('label')}"
            )
            rows.append(
                {
                    "operation": api_op,
                    "line": change.line,
                    "user": str(admin) if admin else None,
                    "sourceIp": None,
                    "ts": _ts_display(str(matched.get("ts") or "") or None),
                    "channel": "meraki",
                    "confidence": "high" if admin else "medium",
                    "evidence": evidence.strip(),
                }
            )
            continue
        if latest_admin is None:
            continue
        evidence = ""
        if latest_ev is not None:
            evidence = (
                f"{latest_ev.get('ts')} {latest_admin} "
                f"{latest_ev.get('page')} — {latest_ev.get('label')}"
            ).strip()
        rows.append(
            {
                "operation": api_op,
                "line": change.line,
                "user": latest_admin,
                "sourceIp": None,
                "ts": latest_ts,
                "channel": "meraki",
                "confidence": "medium",
                "evidence": evidence or None,
            }
        )
    return rows


def correlate_host(host: str, diff: DiffResult, events: list[SyslogEvent]) -> AttributionReport:
    """Asocia drift de un host con login/config en syslog (por host y por línea)."""
    host_events = [e for e in events if e.host == host or e.fields.get("host") == host]
    auth_ok = [e for e in host_events if "auth" in e.tag and "success" in e.message]
    auth_fail = [e for e in host_events if "auth" in e.tag and "failure" in e.message]
    config_ev = [e for e in host_events if "config" in e.tag]

    user: Optional[str] = None
    login_log: Optional[str] = None
    config_log: Optional[str] = None
    confidence = "none"
    source_ip: Optional[str] = None
    host_ts: Optional[str] = None

    if config_ev:
        latest_cfg = config_ev[-1]
        config_log = latest_cfg.raw
        user = latest_cfg.user or latest_cfg.fields.get("by")
        source_ip = _source_ip_from_event(latest_cfg)
        host_ts = _ts_display(latest_cfg.ts_iso)
        cfg_ts = _parse_iso(latest_cfg.ts_iso)
        for ev in reversed(auth_ok):
            ev_ts = _parse_iso(ev.ts_iso)
            if user and ev.user and ev.user != user:
                continue
            if cfg_ts and ev_ts and ev_ts > cfg_ts:
                continue
            login_log = ev.raw
            user = user or ev.user
            source_ip = source_ip or _source_ip_from_event(ev)
            break
        if not login_log and auth_ok:
            login_log = auth_ok[-1].raw
            user = user or auth_ok[-1].user
            source_ip = source_ip or _source_ip_from_event(auth_ok[-1])
        if user and login_log and config_log:
            confidence = "high"
        elif user or config_log:
            confidence = "medium"
    elif auth_ok and diff.has_drift:
        login_log = auth_ok[-1].raw
        user = auth_ok[-1].user
        source_ip = _source_ip_from_event(auth_ok[-1])
        host_ts = _ts_display(auth_ok[-1].ts_iso)
        confidence = "medium" if user else "low"

    diff_changes = [
        {
            "operation": c.operation,
            "line": c.line,
            "severity": c.severity,
        }
        for c in diff.changes
    ]
    line_changes = _line_attribution_ssh(
        diff,
        config_ev=config_ev,
        host_user=user,
        host_confidence=confidence,
        host_ip=source_ip,
        host_ts=host_ts,
        host_evidence=config_log or login_log,
    )

    return AttributionReport(
        generated_at=datetime.now(timezone.utc).isoformat(),
        host=host,
        has_drift=diff.has_drift,
        diff={"equal_count": diff.equal_count, "changes": diff_changes},
        attribution={
            "user": user,
            "confidence": confidence,
            "method": "syslog_correlation",
            "login_log": login_log,
            "config_log": config_log,
            "source_ip": source_ip,
            "failed_logins_recent": len(auth_fail),
            "changes": line_changes,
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


def correlate_meraki_host(
    diff: DiffResult,
    *,
    change_events: list[dict] | None = None,
    extract_dir: Path | None = None,
) -> AttributionReport:
    """Atribución Meraki vía change log Dashboard (channel=meraki)."""
    events = change_events
    if events is None and extract_dir is not None:
        events = load_meraki_change_events(extract_dir)
    events = events or []

    line_changes = _line_attribution_meraki(diff, events)
    user: Optional[str] = None
    confidence = "none"
    evidence: Optional[str] = None
    if line_changes:
        # Preferir el primer match high; si no, el admin heredado.
        high = next((c for c in line_changes if c.get("confidence") == "high"), None)
        pick = high or line_changes[0]
        user = pick.get("user")
        confidence = str(pick.get("confidence") or "medium")
        evidence = pick.get("evidence")
    elif events:
        last = events[-1]
        user = last.get("adminEmail") or last.get("adminName")
        if user:
            user = str(user)
            confidence = "medium" if diff.has_drift else "none"
            evidence = (
                f"{last.get('ts')} {user} {last.get('page')} — {last.get('label')}"
            ).strip()

    diff_changes = [
        {"operation": c.operation, "line": c.line, "severity": c.severity}
        for c in diff.changes
    ]
    return AttributionReport(
        generated_at=datetime.now(timezone.utc).isoformat(),
        host="meraki",
        has_drift=diff.has_drift,
        diff={"equal_count": diff.equal_count, "changes": diff_changes},
        attribution={
            "user": user,
            "confidence": confidence,
            "method": "meraki_configuration_changes",
            "login_log": None,
            "config_log": evidence,
            "source_ip": None,
            "failed_logins_recent": 0,
            "changes": line_changes,
            "notes": (
                "Sin drift: no se busca responsable."
                if not diff.has_drift
                else (
                    "Admin Meraki correlacionado con change log (configurationChanges)."
                    if confidence == "high"
                    else (
                        "Admin Meraki del change log (match parcial o heredado)."
                        if user
                        else "Sin admin en change log Meraki para este drift."
                    )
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
    """Genera informes de atribución para los hosts indicados.

    ``meraki`` usa el change log del snapshot JSON; el resto, syslog + RADIUS.
    """
    settings = settings or get_settings()
    events = parse_syslog(syslog_text)
    diffs = diff_hosts(host_ids, settings)
    meraki_events = load_meraki_change_events(settings.extracted_configs_dir)
    reports: list[AttributionReport] = []
    for host, diff in diffs:
        if host == "meraki":
            reports.append(
                correlate_meraki_host(diff, change_events=meraki_events)
            )
        else:
            reports.append(correlate_host(host, diff, events))
    return reports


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
    """Hosts con atribución automática (RADIUS/syslog + Meraki change log)."""
    return ["r1", "r2", "meraki"]
