"""Cruza drift (SoT vs running) con syslog para atribución quién/cuándo."""

from __future__ import annotations

import ipaddress
import json
import logging
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Optional

from netenforcer.config.settings import Settings, get_settings
from netenforcer.config.sot_registry import get_entry
from netenforcer.diff_engine.compare import DiffResult, compare_configs
from netenforcer.diff_engine.normalize import comparable_line, normalize_config
from netenforcer.extractor.meraki import firewall_lines_from_change

logger = logging.getLogger(__name__)

# Líneas que solo cierran un bloque: ne-acceso compara conjuntos de líneas, así que un «exit»
# nuevo nunca aparece en su registro aunque el diff lo muestre. Heredan del cambio vecino.
STRUCTURAL_LINES = frozenset({"exit", "exit-address-family", "exit-vrf", "end", "!", "quit"})
# Distancia máxima (en líneas del diff) para heredar el autor del cambio vecino.
_STRUCTURAL_REACH = 4
# Holgura de reloj entre el change log de Meraki y la detección del NOC.
_CLOCK_SLACK = timedelta(seconds=60)
# Margen entre el extract que ve un drift y el momento en que el historial lo guarda.
_UNDO_MARGIN = timedelta(seconds=120)
# Hora del extract en su nombre (r4_20261106T190529Z.txt o r4_…Z_aws.txt).
_EXTRACT_TS = re.compile(r"_(\d{8}T\d{6}Z)(?:_aws)?\.txt$")
# Cuántos extract anteriores se revisan como máximo (~7 días con el cron de 5 min).
_MAX_LOOKBACK = 2016

#: Dado (operación, línea), cuándo se vio por última vez esa línea en su estado anterior.
PreviousSeen = Callable[[str, str], Optional[datetime]]

_SYSLOG_LINE = re.compile(
    r"^(?P<ts_syslog>\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+"
    r"(?P<tag>[\w-]+):\s+"
    r"(?P<msg>.+)$"
)
# Valores simples (user=x) o entre comillas con espacios (line="ip prefix-list …").
_KV = re.compile(r'(\w+)=(?:"([^"]*)"|(\S+))')

# Diff LCS → contrato dashboard (README «Atribución por línea»).
_OP_TO_API = {"insert": "added", "delete": "removed"}
_OPPOSITE = {"added": "removed", "removed": "added"}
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


def _extract_time(path: Path) -> Optional[datetime]:
    match = _EXTRACT_TS.search(path.name)
    if match is None:
        return None
    return datetime.strptime(match.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)


def previous_state_finder(
    extract_dir: Path, host: str, current: Path, *, kind: str = "frr"
) -> PreviousSeen:
    """Cuándo se vio por última vez una línea en su estado anterior, según los extract guardados.

    Para una línea ``removed`` es el último extract anterior al actual que **todavía la tenía**;
    para una ``added``, el último que **no la tenía**. Un registro de syslog anterior a ese momento
    no explica el drift de hoy: después de él, el equipo volvió a su estado anterior (06/11: una
    extracción incompleta del arranque quedaba a nombre de las pruebas del día anterior). Lee los
    extract de a uno, del más nuevo al más viejo, y solo cuando se le pregunta por una línea.
    """
    now = _extract_time(current)
    previous = [
        (ts, p)
        for p in extract_dir.glob(f"{host}_*.txt")
        if p != current and (ts := _extract_time(p)) is not None and (now is None or ts < now)
    ]
    previous.sort(key=lambda item: item[0], reverse=True)
    previous = previous[:_MAX_LOOKBACK]
    cache: dict[Path, frozenset[str]] = {}

    def lines_of(path: Path) -> frozenset[str]:
        if path not in cache:
            try:
                text = path.read_text(encoding="utf-8")
            except OSError:
                text = ""
            cache[path] = frozenset(comparable_line(x) for x in normalize_config(text, kind=kind))
        return cache[path]

    def seen(op: str, line: str) -> Optional[datetime]:
        target = comparable_line(line)
        for ts, path in previous:
            present = target in lines_of(path)
            if (op == "removed" and present) or (op == "added" and not present):
                return ts
        return None

    return seen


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
        fields = {k: q if q or v == "" else v for k, q, v in _KV.findall(match.group("msg"))}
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


_IP_PENDING = {"pendiente", "pending", "-", ""}


def _source_ip_from_event(
    event: SyslogEvent, origins: Optional[dict[str, str]] = None
) -> Optional[str]:
    """IP de origen si el syslog la trae.

    Si el evento dice ``from=pendiente`` (CloudTrail aún sin la sesión SSM), se toma la de la
    línea ``device-auth: origin … session=<id> from=<IP>`` que llega después.
    """
    for key in _IP_FIELD_KEYS:
        value = event.fields.get(key)
        if value and value.lower() not in _IP_PENDING:
            return value
    session = event.fields.get("session")
    if origins and session:
        return origins.get(session)
    return None


def session_origins(events: list[SyslogEvent]) -> dict[str, str]:
    """``session → IP`` desde las líneas ``device-auth: origin … session= from=``."""
    out: dict[str, str] = {}
    for ev in events:
        ip = ev.fields.get("from")
        session = ev.fields.get("session")
        if session and ip and ip.lower() not in _IP_PENDING:
            out.setdefault(session, ip)
    return out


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


def _event_is_change(event: SyslogEvent, op: str, line: str) -> bool:
    """Registro por línea (``op=… line="…"``): misma operación y misma línea.

    Se comparan en su forma comparable: ``iptables-save`` escribe ``-m tcp`` y la cadena sin
    ``[0:0]``, mientras el diff trae la regla normalizada (caso DRIFT-FWB-FW-03, 05/11).
    """
    return event.fields.get("op") == op and comparable_line(
        event.fields.get("line")
    ) == comparable_line(line)


def is_structural(line: Optional[str]) -> bool:
    """True si la línea solo cierra un bloque (``exit``, ``exit-address-family``…)."""
    return _norm_line(line or "") in STRUCTURAL_LINES


def _inherit_structural(changes: list[tuple[str, str]], found: dict[int, dict]) -> dict[int, dict]:
    """Autor de cada línea estructural sin evidencia: el del cambio atribuido más cercano.

    Solo hereda de un cambio con la misma operación y a lo más ``_STRUCTURAL_REACH`` líneas
    de distancia (el mismo bloque); si no hay ninguno, la línea queda «No identificado».
    """
    out: dict[int, dict] = {}
    for i, (op, line) in enumerate(changes):
        if i in found or not is_structural(line):
            continue
        near = [
            j
            for j in found
            if changes[j][0] == op
            and abs(j - i) <= _STRUCTURAL_REACH
            and not is_structural(changes[j][1])
        ]
        if near:
            src = found[min(near, key=lambda j: (abs(j - i), j))]
            out[i] = {**src, "line": line, "confidence": "medium"}
    return out


def _line_attribution_ssh(
    diff: DiffResult,
    *,
    config_ev: list[SyslogEvent],
    host_user: Optional[str],
    host_confidence: str,
    host_ip: Optional[str],
    host_ts: Optional[str],
    host_evidence: Optional[str],
    origins: Optional[dict[str, str]] = None,
    previous_seen: Optional[PreviousSeen] = None,
) -> list[dict]:
    """Arma ``changes[]`` por línea (contrato dashboard, channel=ssh).

    Con registros por línea (``ne-acceso``: ``op=… line="…"``) solo se atribuye la línea que
    coincide (y las líneas estructurales de su bloque); las demás quedan «No identificado» (no
    se hereda el último usuario del equipo: inventaría un responsable, Msg 49 de R1). Con
    registros antiguos sin ``line=``, si un ``device-config`` menciona el texto → confianza
    alta; si no, hereda la del host.
    """
    if any(e.fields.get("line") for e in config_ev):
        return _per_line_rows(
            diff, config_ev, origins, host_user, host_ip, host_ts, previous_seen=previous_seen
        )
    rows: list[dict] = []
    for change in diff.changes:
        api_op = _OP_TO_API.get(change.operation)
        if api_op is None:
            continue
        matched = next(
            (e for e in reversed(config_ev) if _event_mentions_line(e, change.line)), None
        )
        if matched is not None:
            rows.append(
                _ssh_row(matched, api_op, change.line, origins, host_user, host_ip, host_ts)
            )
            continue
        if not host_user and host_confidence in ("none", "low"):
            # Sin evidencia de esta línea: omitir → UI «No identificado».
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


def _ssh_row(
    event: SyslogEvent,
    op: str,
    line: str,
    origins: Optional[dict[str, str]],
    host_user: Optional[str] = None,
    host_ip: Optional[str] = None,
    host_ts: Optional[str] = None,
) -> dict:
    """Fila ``changes[]`` (canal ssh) respaldada por un registro ``device-config``."""
    return {
        "operation": op,
        "line": line,
        "user": event.user or event.fields.get("by") or host_user,
        "sourceIp": _source_ip_from_event(event, origins) or host_ip,
        "ts": _ts_display(event.ts_iso) or host_ts,
        "channel": "ssh",
        "confidence": "high",
        "evidence": event.raw,
    }


def _per_line_rows(
    diff: DiffResult,
    config_ev: list[SyslogEvent],
    origins: Optional[dict[str, str]],
    host_user: Optional[str],
    host_ip: Optional[str],
    host_ts: Optional[str],
    *,
    previous_seen: Optional[PreviousSeen] = None,
) -> list[dict]:
    """Registros por línea: solo lo que calza (más las líneas estructurales de ese bloque).

    Vale el registro más reciente de esa línea, y solo si nadie lo revirtió después: si la
    línea se quitó y luego se repuso, esa quita no explica que hoy vuelva a faltar (05/11: la
    caída de BGP en r1 quedaba a nombre de la prueba DRIFT-R1-BGP-01 de la mañana). Tampoco
    vale si un extract posterior al registro ya mostraba la línea en su estado anterior: la
    reversión pudo no dejar registro (consola, redespliegue), pero el extract sí la vio (06/11).
    """
    changes = [(_OP_TO_API[c.operation], c.line) for c in diff.changes if c.operation in _OP_TO_API]
    found: dict[int, dict] = {}
    for i, (op, line) in enumerate(changes):
        undo = _OPPOSITE[op]
        last = next(
            (
                e
                for e in reversed(config_ev)
                if _event_is_change(e, op, line) or _event_is_change(e, undo, line)
            ),
            None,
        )
        if last is None or not _event_is_change(last, op, line):
            continue
        since = previous_seen(op, line) if previous_seen else None
        ts = _parse_iso(last.ts_iso)
        if since is not None and ts is not None and ts < since - _CLOCK_SLACK:
            continue
        found[i] = _ssh_row(last, op, line, origins, host_user, host_ip, host_ts)
    found.update(_inherit_structural(changes, found))
    return [found[i] for i in sorted(found)]


def find_line_event(
    host: str,
    op: str,
    line: str,
    events: list[SyslogEvent],
    around: datetime,
    window_s: int = 1800,
) -> Optional[dict]:
    """Registro ``device-config`` de una línea, cerca de cuando el NOC la vio (sin diff).

    Sirve para completar la atribución de un evento ya guardado: el drift pudo resolverse
    antes de que existiera la evidencia (el informe de atribución sale después del extract,
    y ``ne-acceso`` registra la sesión interactiva al salir). Exige el mismo equipo, la misma
    operación y la misma línea; entre varios, el más cercano a ``around``.

    Returns:
        Fila ``changes[]`` (canal ssh) o None si no hay evidencia en la ventana.
    """
    origins = session_origins(events)
    undo = _OPPOSITE[op]
    mine: list[tuple[datetime, SyslogEvent]] = []
    undone: list[datetime] = []
    for ev in events:
        if "config" not in ev.tag or (ev.host != host and ev.fields.get("host") != host):
            continue
        ts = _parse_iso(ev.ts_iso)
        if ts is None:
            continue
        if _event_is_change(ev, op, line):
            mine.append((ts, ev))
        elif _event_is_change(ev, undo, line):
            undone.append(ts)
    best: Optional[tuple[float, SyslogEvent]] = None
    # El evento se guarda hasta ~1 min después del extract que lo vio: una reversión en ese
    # margen es la de la misma prueba, no una anterior (05/11: fwa y fwb en pruebas rápidas).
    limit = around - _UNDO_MARGIN
    for ts, ev in mine:
        gap = abs((ts - around).total_seconds())
        # Revertido bastante antes de que el NOC lo viera: no explica este evento.
        if gap > window_s or any(ts < u <= limit for u in undone):
            continue
        if best is None or gap < best[0]:
            best = (gap, ev)
    return _ssh_row(best[1], op, line, origins) if best else None


def find_meraki_change(
    op: str, line: str, events: list[dict], around: datetime, window_s: int = 1800
) -> Optional[dict]:
    """Cambio del change log Meraki que explica una línea, cerca de ``around`` (sin diff)."""
    candidates: list[tuple[datetime, dict]] = []
    for ev in events:
        ts = _parse_iso(str(ev.get("ts") or "") or None)
        if ts is None or abs((ts - around).total_seconds()) > window_s:
            continue
        if _meraki_event_matches_line(ev, line, op):
            candidates.append((ts, ev))
    if not candidates:
        return None
    # El más reciente que no sea posterior a la detección (con 60 s de holgura de reloj).
    before = [c for c in candidates if c[0] <= around + _CLOCK_SLACK]
    return _meraki_row(op, line, max(before or candidates, key=lambda c: c[0])[1])


# Líneas SoT Meraki → recurso del change log (evita cruzar MS con MX por el nº de puerto).
# El ancla enabled|disabled obliga a que name absorba tokens con espacio («Perimetral 1»).
_SWITCH_PORT_LINE_RE = re.compile(
    r"^switch-port\s+(?P<name>.+?)\s+(?P<port>\S+)\s+(?:enabled|disabled)\b",
    re.IGNORECASE,
)
_MX_PORT_LINE_RE = re.compile(r"^mx-port\s+(?P<port>\S+)\s+", re.IGNORECASE)
# Label del change log al editar un puerto de switch en el Dashboard: «Perimetral 1 / 2».
_LABEL_SWITCH_PORT_RE = re.compile(r"^(?P<name>[^/]+?)\s*/\s*(?P<port>[\w.-]+)$")
_VLAN_LINE_RE = re.compile(r"^vlan\s+(?P<id>\d+)\b", re.IGNORECASE)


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


def _meraki_event_haystack(event: dict) -> str:
    """Concatena page/label/valores en minúsculas para clasificar el recurso."""
    return " ".join(_meraki_event_blobs(event)).lower()


def _meraki_line_kind(line: str) -> tuple[str, dict[str, str]]:
    """Clasifica una línea de drift Meraki y extrae ids útiles.

    Returns:
        ``(kind, meta)`` con kind en
        ``switch_port`` | ``mx_port`` | ``vlan`` | ``firewall`` | ``firewall_l7`` | ``other``.
    """
    stripped = line.strip()
    match = _SWITCH_PORT_LINE_RE.match(stripped)
    if match:
        return (
            "switch_port",
            {"name": match.group("name").strip(), "port": match.group("port").strip()},
        )
    match = _MX_PORT_LINE_RE.match(stripped)
    if match:
        return ("mx_port", {"port": match.group("port").strip()})
    match = _VLAN_LINE_RE.match(stripped)
    if match:
        return ("vlan", {"id": match.group("id")})
    lower = stripped.lower()
    if lower.startswith("firewall-l7 "):
        return ("firewall_l7", {})
    if lower.startswith("firewall "):
        return ("firewall", {})
    return ("other", {})


def _meraki_event_kind(event: dict) -> str:
    """Infere el recurso del evento Dashboard (switch vs appliance vs otro)."""
    text = _meraki_event_haystack(event)
    if "appliance/ports" in text or "appliance port" in text:
        return "mx_port"
    if "switch/ports" in text or "switch port" in text:
        return "switch_port"
    if "firewall" in text and ("l7" in text or "layer 7" in text or "layer7" in text):
        return "firewall_l7"
    if "firewall" in text or "l3 firewall" in text:
        return "firewall"
    if "vlan" in text:
        return "vlan"
    return "other"


def _meraki_event_mentions_port(event: dict, port: str) -> bool:
    """True si el evento habla de ese id de puerto (path o texto), no solo el dígito suelto."""
    if not port:
        return False
    text = _meraki_event_haystack(event)
    port_l = port.lower()
    patterns = (
        f"/ports/{port_l}",
        f"/ports/{port_l}/",
        f"port {port_l}",
        f"port:{port_l}",
        f"ports/{port_l}",
    )
    if any(p in text for p in patterns):
        return True
    # Label tipo "Updated port 2 on Perimetral 1".
    if re.search(rf"\bport(?:s)?\s*{re.escape(port_l)}\b", text):
        return True
    return False


def _meraki_label_switch_port(event: dict) -> Optional[tuple[str, str]]:
    """``(switch, puerto)`` en minúsculas si el label es «<switch> / <puerto>»."""
    match = _LABEL_SWITCH_PORT_RE.match(str(event.get("label") or "").strip())
    if not match:
        return None
    return " ".join(match.group("name").lower().split()), match.group("port").lower()


def _meraki_rule_change(event: dict, line: str, op: str) -> Optional[bool]:
    """¿Este cambio agregó (o quitó) justo esa regla de firewall?

    Arma las reglas de ``oldValue`` y ``newValue`` con el mismo formato del extractor y mira
    si la línea aparece (``added``) o desaparece (``removed``). None si el evento no trae
    reglas de firewall legibles (se usa entonces el cruce por texto).
    """
    old = firewall_lines_from_change(event.get("oldValue"))
    new = firewall_lines_from_change(event.get("newValue"))
    if old is None and new is None:
        return None
    key = _norm_line(line)
    in_old = key in {_norm_line(x) for x in old or []}
    in_new = key in {_norm_line(x) for x in new or []}
    return (in_new and not in_old) if op == "added" else (in_old and not in_new)


def _meraki_event_matches_line(event: dict, line: str, op: Optional[str] = None) -> bool:
    """Empareja change log ↔ línea SoT sin cruzar MS/MX ni heredar por nº de puerto.

    Args:
        event: Ítem de ``configurationChanges``.
        line: Línea de drift normalizada (texto SoT/running).
        op: ``added`` o ``removed``; con él, las reglas de firewall se comparan regla a regla.

    Returns:
        True solo con coincidencia de recurso y (si aplica) puerto/nombre.
    """
    line_kind, meta = _meraki_line_kind(line)
    event_kind = _meraki_event_kind(event)
    haystack = _meraki_event_haystack(event)
    if not haystack.strip():
        return False

    if line_kind == "switch_port":
        # «Perimetral 1 / 2» (UI o vía API) nombra switch y puerto: deben coincidir ambos.
        labeled = _meraki_label_switch_port(event)
        if labeled is not None:
            name = " ".join(meta.get("name", "").lower().split())
            return labeled == (name, meta.get("port", "").lower())
        if event_kind not in ("switch_port", "other"):
            return False
        if event_kind == "other" and "port" not in haystack:
            return False
        port = meta.get("port", "")
        if not _meraki_event_mentions_port(event, port):
            return False
        # Si el evento declara switch/ports, basta el puerto; si es "other", exigir nombre.
        name = meta.get("name", "").lower()
        if event_kind == "other" and name:
            name_tokens = [t for t in name.split() if len(t) >= 2]
            if name_tokens and not all(t in haystack for t in name_tokens):
                return False
        return True

    if line_kind == "mx_port":
        if event_kind not in ("mx_port", "other"):
            return False
        if event_kind == "other" and "appliance" not in haystack and "mx" not in haystack:
            return False
        return _meraki_event_mentions_port(event, meta.get("port", ""))

    if line_kind == "vlan":
        if event_kind not in ("vlan", "other"):
            return False
        vlan_id = meta.get("id", "")
        if vlan_id and (
            f"vlan {vlan_id}" in haystack
            or f"vlan{vlan_id}" in haystack
            or re.search(rf"\bvlan\b.*\b{re.escape(vlan_id)}\b", haystack)
        ):
            return True
        needle = _norm_line(line)
        for blob in _meraki_event_blobs(event):
            norm = _norm_line(blob)
            if len(norm) >= 4 and (needle in norm or norm in needle):
                return True
        return False

    if line_kind in ("firewall", "firewall_l7"):
        if line_kind == "firewall_l7" and event_kind not in ("firewall_l7", "other"):
            return False
        if line_kind == "firewall" and event_kind not in ("firewall", "other"):
            return False
        if op in ("added", "removed"):
            # El change log trae el JSON completo de las reglas, no la línea (05/11: DRIFT
            # QA-MRK-01 y la regla L7 quedaban «No identificado» con el admin a la vista).
            by_rule = _meraki_rule_change(event, line, op)
            if by_rule is not None:
                return by_rule
        needle = _norm_line(line)
        if len(needle) < 8:
            return False
        for blob in _meraki_event_blobs(event):
            norm = _norm_line(blob)
            if len(norm) < 4:
                continue
            if needle in norm or norm in needle:
                return True
        return False

    # other: match textual estricto (sin dígitos sueltos cortos).
    needle = _norm_line(line)
    if len(needle) < 6:
        return False
    for blob in _meraki_event_blobs(event):
        norm = _norm_line(blob)
        if len(norm) < 4 or norm.isdigit():
            continue
        if needle in norm or norm in needle:
            return True
        tokens = [t for t in needle.split() if len(t) >= 4 and not t.isdigit()]
        if len(tokens) >= 2 and all(t.lower() in norm.lower() for t in tokens[:3]):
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
        changes = [i for i in org.get("configuration_changes") or [] if isinstance(i, dict)]
        attach_api_source_ips(changes, org.get("api_requests") or [], org.get("devices") or [])
        events.extend(changes)
    return events


#: Distancia máxima entre un cambio «via API» y su solicitud en ``apiRequests`` (en PRD,
#: 12/11, la solicitud quedó ~15 ms después del cambio).
_API_MATCH_WINDOW_S = 10.0


_SWITCH_PORT_PATH_RE = re.compile(
    r"^/api/v1/devices/(?P<serial>[^/]+)/switch/ports/(?P<port>[^/]+)$"
)


def attach_api_source_ips(
    changes: list[dict], api_requests: list[dict], devices: Optional[list[dict]] = None
) -> int:
    """Pone ``sourceIp`` a cada cambio del change log hecho por API. Devuelve cuántos.

    Un cambio «via API» trae en ``label`` el método y la ruta (``PUT /api/v1/...``); su
    solicitud en ``apiRequests`` tiene el mismo admin, la misma ruta y una hora casi igual.
    Los puertos de switch son la excepción: el label dice «<switch> / <puerto>» (p. ej.
    «Perimetral 2 / 15») y la solicitud ``PUT /api/v1/devices/<serial>/switch/ports/<puerto>``;
    el serial se traduce al nombre con ``devices`` del mismo snapshot. Se toma la solicitud más
    cercana dentro de :data:`_API_MATCH_WINDOW_S`. Sin solicitud que calce (p. ej. cambios en
    el Dashboard web), el cambio queda sin IP: nunca se adivina.
    """
    name_by_serial = {
        str(d.get("serial")): " ".join(str(d.get("name") or "").split())
        for d in devices or []
        if isinstance(d, dict) and d.get("serial") and d.get("name")
    }
    by_key: dict[tuple[str, str], list[tuple[datetime, str]]] = {}
    for req in api_requests:
        if not isinstance(req, dict):
            continue
        code = req.get("responseCode")
        if isinstance(code, int) and not 200 <= code < 300:
            continue
        ts = _parse_iso(str(req.get("ts") or "") or None)
        ip = _valid_ip(req.get("sourceIp"))
        if ts is None or ip is None:
            continue
        admin = str(req.get("adminId") or "")
        by_key.setdefault((admin, f"{req.get('method')} {req.get('path')}"), []).append((ts, ip))
        port = _SWITCH_PORT_PATH_RE.match(str(req.get("path") or ""))
        name = name_by_serial.get(port.group("serial")) if port else None
        if port and name and req.get("method") == "PUT":
            by_key.setdefault((admin, f"{name} / {port.group('port')}"), []).append((ts, ip))

    filled = 0
    for change in changes:
        label = " ".join(str(change.get("label") or "").split())
        ts = _parse_iso(str(change.get("ts") or "") or None)
        candidates = by_key.get((str(change.get("adminId") or ""), label))
        if ts is None or not candidates:
            continue
        gap, ip = min((abs((t - ts).total_seconds()), ip) for t, ip in candidates)
        if gap <= _API_MATCH_WINDOW_S:
            change["sourceIp"] = ip
            filled += 1
    return filled


def _valid_ip(value: object) -> Optional[str]:
    try:
        return str(ipaddress.ip_address(str(value or "")))
    except ValueError:
        return None


def _line_attribution_meraki(diff: DiffResult, events: list[dict]) -> list[dict]:
    """``changes[]`` Meraki: empareja diff con ``configurationChanges``.

    Sin coincidencia clara de recurso (p. ej. ``switch-port`` vs ``appliance/ports``)
    no se hereda el último admin del change log: mejor «No identificado» que
    una persona equivocada (Msg 27 / DRIFT-AP1-MRK-05).
    """
    rows: list[dict] = []
    if not diff.has_drift:
        return rows

    for change in diff.changes:
        api_op = _OP_TO_API.get(change.operation)
        if api_op is None:
            continue
        # El más reciente: el change log puede traer cambios viejos sobre el mismo recurso.
        candidates = [e for e in events if _meraki_event_matches_line(e, change.line, api_op)]
        matched = max(candidates, key=lambda e: str(e.get("ts") or ""), default=None)
        if matched is None:
            # Sin match: omitir fila con user → la UI muestra «No identificado».
            rows.append(
                {
                    "operation": api_op,
                    "line": change.line,
                    "user": None,
                    "sourceIp": None,
                    "ts": None,
                    "channel": "meraki",
                    "confidence": "none",
                    "evidence": None,
                }
            )
            continue
        rows.append(_meraki_row(api_op, change.line, matched))
    return rows


def _meraki_row(op: str, line: str, matched: dict) -> dict:
    """Fila ``changes[]`` (canal meraki) desde un ítem del change log."""
    admin = matched.get("adminEmail") or matched.get("adminName")
    ip = matched.get("sourceIp") or None
    evidence = f"{matched.get('ts')} {admin} {matched.get('page')} — {matched.get('label')}"
    if ip:
        evidence += f" (IP {ip}, apiRequests)"
    return {
        "operation": op,
        "line": line,
        "user": str(admin) if admin else None,
        "sourceIp": ip,
        "ts": _ts_display(str(matched.get("ts") or "") or None),
        "channel": "meraki",
        "confidence": "high" if admin else "medium",
        "evidence": evidence.strip(),
    }


def correlate_host(
    host: str,
    diff: DiffResult,
    events: list[SyslogEvent],
    previous_seen: Optional[PreviousSeen] = None,
) -> AttributionReport:
    """Asocia drift de un host con login/config en syslog (por host y por línea).

    ``previous_seen`` (de :func:`previous_state_finder`) descarta registros que un extract
    posterior ya mostraba revertidos.
    """
    host_events = [e for e in events if e.host == host or e.fields.get("host") == host]
    origins = session_origins(events)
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
        source_ip = _source_ip_from_event(latest_cfg, origins)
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
            source_ip = source_ip or _source_ip_from_event(ev, origins)
            break
        if not login_log and auth_ok:
            login_log = auth_ok[-1].raw
            user = user or auth_ok[-1].user
            source_ip = source_ip or _source_ip_from_event(auth_ok[-1], origins)
        if user and login_log and config_log:
            confidence = "high"
        elif user or config_log:
            confidence = "medium"
    elif auth_ok and diff.has_drift:
        login_log = auth_ok[-1].raw
        user = auth_ok[-1].user
        source_ip = _source_ip_from_event(auth_ok[-1], origins)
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
        origins=origins,
        previous_seen=previous_seen,
    )
    if any(e.fields.get("line") for e in config_ev):
        # Con registros por línea, el responsable del equipo es el de las líneas que coinciden.
        matched = [c for c in line_changes if c.get("user")]
        if matched:
            last = max(matched, key=lambda c: c.get("ts") or "")
            user, source_ip, host_ts, confidence = (
                last["user"],
                last["sourceIp"],
                last["ts"],
                "high",
            )
            config_log = last.get("evidence") or config_log
        else:
            user, source_ip, confidence, config_log, login_log = None, None, "none", None, None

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
    source_ip: Optional[str] = None
    confidence = "none"
    evidence: Optional[str] = None
    if line_changes:
        # Solo responsables con match de recurso; no heredar el último evento del log.
        high = next(
            (c for c in line_changes if c.get("confidence") == "high" and c.get("user")),
            None,
        )
        pick = high or next((c for c in line_changes if c.get("user")), None)
        if pick is not None:
            user = pick.get("user")
            source_ip = pick.get("sourceIp")
            confidence = str(pick.get("confidence") or "medium")
            evidence = pick.get("evidence")

    diff_changes = [
        {"operation": c.operation, "line": c.line, "severity": c.severity} for c in diff.changes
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
            "source_ip": source_ip,
            "failed_logins_recent": 0,
            "changes": line_changes,
            "notes": (
                "Sin drift: no se busca responsable."
                if not diff.has_drift
                else (
                    "Admin Meraki correlacionado con change log (configurationChanges)."
                    if confidence == "high"
                    else (
                        "Match Meraki parcial (mismo recurso, sin admin en el evento)."
                        if user
                        else (
                            "Sin coincidencia clara en change log Meraki "
                            "(no se hereda otro recurso ni un admin anterior)."
                        )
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
            reports.append(correlate_meraki_host(diff, change_events=meraki_events))
        else:
            reports.append(correlate_host(host, diff, events, _previous_seen(host, settings)))
    return reports


def _previous_seen(host: str, settings: Settings) -> Optional[PreviousSeen]:
    entry = get_entry(host)
    current = latest_extract(settings.extracted_configs_dir, host)
    if entry is None or current is None:
        return None
    return previous_state_finder(settings.extracted_configs_dir, host, current, kind=entry.kind)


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
    """Todos los equipos con SoT (login RADIUS ``ne-acceso`` en cada uno) + Meraki change log."""
    from netenforcer.config.sot_registry import iter_entries

    return [entry.host_id for entry in iter_entries()]
