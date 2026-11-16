"""Eventos de auditoría del NOC guardados en Postgres (tabla ``audit_events``).

Antes la lista de Eventos se armaba en el navegador: el drift vigente más lo visto con la
página abierta, y se perdía al recargar. Ahora la API revisa el estado cada pocos segundos
y guarda un evento por hallazgo nuevo:

* ``drift``: una fila por línea agregada o eliminada en un equipo, con usuario, IP y canal
  cuando la atribución los conoce.
* ``enlace``: enlaces caídos o degradados y el túnel Meraki.
* ``accion``: cada Rollback o Actualizar SoT, con usuario, IP de origen y la nota.

Un hallazgo abierto no se repite: cuando deja de verse se marca ``resolved_at`` (y la acción
que lo resolvió, si hubo una reciente en ese equipo). La API no borra filas.
"""

from __future__ import annotations

import hashlib
import logging
import re
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, Mapping, Protocol

from netenforcer.alertas import notificador, ventanas_de
from netenforcer.alertas.mantenimiento import Ventana, ventana_vigente
from netenforcer.config.settings import Settings, get_settings
from netenforcer.pipeline.boot_guard import lab_boot_block_reason

logger = logging.getLogger(__name__)

CATEGORIES = ("drift", "accion", "enlace", "solicitud")
_PREFIX = {"drift": "DR", "accion": "AC", "enlace": "EN", "solicitud": "SO"}
EXPIRED_NOTE = "El drift del equipo cambió o se resolvió antes de la aprobación"
REJECT_NOTE = "Solicitud rechazada: drift considerado no legítimo. Realizar Rollback."
_STATE_TEXT = {"down": "caído", "degraded": "degradado"}
# Una acción aplicada en este plazo se toma como la causa de que el hallazgo se cerrara.
_RESOLVE_WINDOW = timedelta(minutes=15)
# «Resuelto» tras un Rollback: también marca como revisado lo cerrado en estos minutos.
_REVIEW_RECENT_MIN = 30
MERAKI_NET = "meraki"


def is_meraki_audit_host(host_id: str) -> bool:
    """True si el id es la red Meraki o un equipo ``meraki-<serial>`` del sitio."""
    return host_id == MERAKI_NET or host_id.startswith("meraki-")


def action_matches_host(action_host: str, drift_host: str) -> bool:
    """True si una acción sobre ``action_host`` puede cerrar drift de ``drift_host``.

    En Meraki el Rollback (o Actualizar SoT) de un hijo o del agregado ``meraki`` reaplica
    la SoT del sitio entero; la acción puede quedar registrada en otro id del mismo sitio.
    Sin este emparejamiento, «Resuelto por» queda vacío en la bitácora del NOC.
    """
    if action_host == drift_host:
        return True
    return is_meraki_audit_host(action_host) and is_meraki_audit_host(drift_host)


try:
    from zoneinfo import ZoneInfo

    _CHILE = ZoneInfo("America/Santiago")
except Exception:  # noqa: BLE001 — sin tzdata se usa UTC
    _CHILE = timezone.utc


@dataclass
class Finding:
    """Hallazgo vigente (drift de una línea o estado de un enlace)."""

    key: str
    category: str
    host_id: str
    description: str
    operation: str | None = None
    line: str | None = None
    state: str | None = None
    username: str | None = None
    source_ip: str | None = None
    channel: str | None = None
    changed_at: datetime | None = None
    context: str | None = None  # drift: líneas alrededor, tal como se vieron al detectar


@dataclass
class Snapshot:
    """Lo que la API ve ahora: hallazgos y qué se pudo revisar (para no cerrar a ciegas)."""

    findings: dict[str, Finding]
    known_hosts: set[str]  # equipos con estado sync/drift en este barrido
    topology_ok: bool  # sin topología no se cierra ningún hallazgo de enlace
    sot_commit: str | None = None  # versión de la SoT contra la que se comparó
    # Huella del drift por equipo leído (None si está en sync): vence solicitudes desactualizadas.
    fingerprints: dict[str, str | None] = field(default_factory=dict)


class AuditStore(Protocol):
    def open_findings(self) -> list[dict[str, Any]]: ...

    def insert(self, row: Mapping[str, Any]) -> str: ...

    def fill_attribution(self, event_id: str, finding: Finding) -> None: ...

    def fill_source_ip(self, event_id: str, source_ip: str) -> None: ...

    def resolve(self, event_id: str, resolved_by: str | None) -> None: ...

    def recent_action(self, host_id: str, since: datetime) -> str | None: ...

    def review(self, host_id: str, username: str | None, source_ip: str, reviewed: bool) -> int: ...

    def get(self, event_id: str) -> dict[str, Any] | None: ...

    def open_drift(self, host_id: str) -> list[dict[str, Any]]: ...

    def recent_drift(self, since: datetime) -> list[dict[str, Any]]: ...

    def resolved_by(self, event_id: str) -> list[dict[str, Any]]: ...

    def mark_exported(self, event_ids: list[str], username: str | None, source_ip: str) -> None: ...

    def pending_requests(self, host_id: str | None = None) -> list[dict[str, Any]]: ...

    def requests_for(self, host_id: str) -> list[dict[str, Any]]: ...

    def decide_request(
        self, event_id: str, status: str, by: str | None, ip: str, note: str, ref: str | None
    ) -> bool: ...

    def approve_expired(
        self, event_id: str, by: str | None, ip: str, note: str, ref: str, since: datetime
    ) -> bool: ...

    def list(
        self,
        category: str | None,
        limit: int,
        days: int | None = None,
        host_id: str | None = None,
    ) -> list[dict[str, Any]]: ...


def norm_line(text: str | None) -> str:
    return re.sub(r"\s+", " ", str(text or "").strip())


def event_prefix(category: str, now: datetime | None = None) -> str:
    """``DR-1104-`` : tipo + mes/día en hora de Chile; el número lo agrega la base."""
    now = (now or datetime.now(timezone.utc)).astimezone(_CHILE)
    return f"{_PREFIX[category]}-{now:%m%d}-"


def _parse_ts(raw: Any) -> datetime | None:
    if not raw:
        return None
    text = str(raw).strip().replace(" ", "T").replace("Z", "+00:00")
    try:
        value = datetime.fromisoformat(text)
    except ValueError:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


class PgAuditStore:
    """``audit_events`` en db-sot; cada operación abre su conexión (como ``AuthStore``)."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def _run(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        import psycopg
        from psycopg.rows import dict_row

        with psycopg.connect(self._dsn, connect_timeout=5, row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return list(cur.fetchall()) if cur.description else []

    def open_findings(self) -> list[dict[str, Any]]:
        return self._run(
            "SELECT event_id, dedupe_key, category, host_id, username FROM audit_events"
            " WHERE resolved_at IS NULL AND dedupe_key IS NOT NULL"
        )

    def insert(self, row: Mapping[str, Any]) -> str:
        cols = [c for c in row if c != "category"]
        prefix = event_prefix(row["category"])
        # Número correlativo del día; si dos inserciones chocan, se reintenta con el siguiente.
        for _ in range(5):
            last = self._run(
                "SELECT event_id FROM audit_events WHERE event_id LIKE %s"
                " ORDER BY id DESC LIMIT 1",
                (prefix + "%",),
            )
            seq = int(last[0]["event_id"].rsplit("-", 1)[1]) + 1 if last else 1
            event_id = f"{prefix}{seq:03d}"
            try:
                self._run(
                    f"INSERT INTO audit_events (event_id, category, {', '.join(cols)})"
                    f" VALUES (%s, %s, {', '.join(['%s'] * len(cols))})",
                    (event_id, row["category"], *[row[c] for c in cols]),
                )
                return event_id
            except Exception as exc:  # noqa: BLE001
                if "idx_audit_events_event_id" not in str(exc):
                    raise
        raise RuntimeError("No se pudo asignar un ID de evento")

    def fill_attribution(self, event_id: str, finding: Finding) -> None:
        self._run(
            "UPDATE audit_events SET username = %s, source_ip = %s, channel = %s,"
            " changed_at = %s WHERE event_id = %s AND username IS NULL",
            (finding.username, finding.source_ip, finding.channel, finding.changed_at, event_id),
        )

    def fill_source_ip(self, event_id: str, source_ip: str) -> None:
        self._run(
            "UPDATE audit_events SET source_ip = %s WHERE event_id = %s AND source_ip IS NULL",
            (source_ip, event_id),
        )

    def resolve(self, event_id: str, resolved_by: str | None) -> None:
        self._run(
            "UPDATE audit_events SET resolved_at = now(), resolved_by = %s"
            " WHERE event_id = %s AND resolved_at IS NULL",
            (resolved_by, event_id),
        )

    def recent_action(self, host_id: str, since: datetime) -> str | None:
        # Meraki: cualquier acción applied del sitio (agregado o hijo) puede cerrar el drift.
        if is_meraki_audit_host(host_id):
            rows = self._run(
                "SELECT event_id FROM audit_events WHERE category = 'accion'"
                " AND status = 'applied' AND created_at >= %s"
                " AND (host_id = %s OR host_id LIKE 'meraki-%%')"
                " ORDER BY id DESC LIMIT 1",
                (since, MERAKI_NET),
            )
        else:
            rows = self._run(
                "SELECT event_id FROM audit_events WHERE category = 'accion' AND host_id = %s"
                " AND status = 'applied' AND created_at >= %s ORDER BY id DESC LIMIT 1",
                (host_id, since),
            )
        return rows[0]["event_id"] if rows else None

    def review(self, host_id: str, username: str | None, source_ip: str, reviewed: bool) -> int:
        """Marca (o desmarca) como revisado el drift de un equipo, para todos los usuarios.

        Al marcar, incluye lo vigente y lo cerrado hace poco (p. ej. por el Rollback que se
        acaba de aplicar). Al desmarcar, solo lo vigente.
        """
        if reviewed:
            rows = self._run(
                "UPDATE audit_events SET reviewed_at = now(), reviewed_by = %s, reviewed_ip = %s"
                " WHERE category = 'drift' AND host_id = %s AND reviewed_at IS NULL"
                " AND (resolved_at IS NULL OR resolved_at >= now() - make_interval(mins => %s))"
                " RETURNING event_id",
                (username, source_ip or None, host_id, _REVIEW_RECENT_MIN),
            )
        else:
            rows = self._run(
                "UPDATE audit_events SET reviewed_at = NULL, reviewed_by = NULL, reviewed_ip = NULL"
                " WHERE category = 'drift' AND host_id = %s AND resolved_at IS NULL"
                " RETURNING event_id",
                (host_id,),
            )
        return len(rows)

    def get(self, event_id: str) -> dict[str, Any] | None:
        rows = self._run("SELECT * FROM audit_events WHERE event_id = %s", (event_id,))
        return rows[0] if rows else None

    def open_drift(self, host_id: str) -> list[dict[str, Any]]:
        return self._run(
            "SELECT * FROM audit_events WHERE category = 'drift' AND host_id = %s"
            " AND resolved_at IS NULL ORDER BY id",
            (host_id,),
        )

    def recent_drift(self, since: datetime) -> list[dict[str, Any]]:
        """Drift creado desde ``since``, abierto o resuelto (para la atribución tardía)."""
        return self._run(
            "SELECT event_id, dedupe_key, host_id, operation, line, username, source_ip,"
            " channel, changed_at, created_at FROM audit_events"
            " WHERE category = 'drift' AND created_at >= %s ORDER BY id",
            (since,),
        )

    def resolved_by(self, event_id: str) -> list[dict[str, Any]]:
        return self._run(
            "SELECT * FROM audit_events WHERE resolved_by = %s ORDER BY id", (event_id,)
        )

    def mark_exported(self, event_ids: list[str], username: str | None, source_ip: str) -> None:
        self._run(
            "UPDATE audit_events SET exported_at = now(), exported_by = %s, exported_ip = %s,"
            " export_count = export_count + 1 WHERE event_id = ANY(%s)",
            (username, source_ip or None, list(event_ids)),
        )

    def pending_requests(self, host_id: str | None = None) -> list[dict[str, Any]]:
        where, params = ("AND host_id = %s", (host_id,)) if host_id else ("", ())
        return self._run(
            "SELECT * FROM audit_events WHERE category = 'solicitud' AND status = 'pending'"
            f" {where} ORDER BY id",
            params,
        )

    def requests_for(self, host_id: str) -> list[dict[str, Any]]:
        return self._run(
            "SELECT * FROM audit_events WHERE category = 'solicitud' AND host_id = %s ORDER BY id",
            (host_id,),
        )

    def decide_request(
        self, event_id: str, status: str, by: str | None, ip: str, note: str, ref: str | None
    ) -> bool:
        """Cierra una solicitud pendiente; False si ya no estaba pendiente."""
        rows = self._run(
            "UPDATE audit_events SET status = %s, decided_by = %s, decided_ip = %s,"
            " decision_note = %s, ref = %s, resolved_at = now()"
            " WHERE event_id = %s AND category = 'solicitud' AND status = 'pending'"
            " RETURNING event_id",
            (status, by, ip or None, note or None, ref, event_id),
        )
        return bool(rows)

    def approve_expired(
        self, event_id: str, by: str | None, ip: str, note: str, ref: str, since: datetime
    ) -> bool:
        """Aprueba una solicitud que el barrido venció mientras se aplicaba su aprobación.

        El barrido ve que el drift desapareció (porque la SoT ya se actualizó) y la marca
        ``expired`` antes de que la API alcance a cerrarla. Solo se corrige si venció
        después de ``since`` (inicio de la aprobación) y no la decidió una persona.
        """
        rows = self._run(
            "UPDATE audit_events SET status = 'approved', decided_by = %s, decided_ip = %s,"
            " decision_note = %s, ref = %s"
            " WHERE event_id = %s AND category = 'solicitud' AND status = 'expired'"
            " AND decided_by IS NULL AND resolved_at >= %s"
            " RETURNING event_id",
            (by, ip or None, note or None, ref, event_id, since),
        )
        return bool(rows)

    def list(
        self,
        category: str | None,
        limit: int,
        days: int | None = None,
        host_id: str | None = None,
    ) -> list[dict[str, Any]]:
        clauses, params = [], []
        if category:
            clauses.append("category = %s")
            params.append(category)
        if host_id:
            clauses.append("host_id = %s")
            params.append(host_id)
        if days:
            # Historial: lo creado en los últimos N días (las filas no se borran).
            clauses.append("created_at >= now() - make_interval(days => %s)")
            params.append(days)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        # Sin ventana de días, lo vigente va primero: el límite nunca deja fuera una alerta abierta.
        order = "created_at DESC" if days else "(resolved_at IS NULL) DESC, created_at DESC"
        return self._run(
            f"SELECT * FROM audit_events {where} ORDER BY {order}, id DESC LIMIT %s",
            (*params, limit),
        )


def get_store(settings: Settings | None = None) -> PgAuditStore | None:
    """Store de la base de usuarios (``AUTH_DSN``) o, si falta, la del expediente."""
    settings = settings or get_settings()
    dsn = (settings.auth_dsn or settings.sot_history_dsn or "").strip()
    return PgAuditStore(dsn) if dsn else None


# --------------------------------------------------------------------------- hallazgos


def _changes_of(attribution: Mapping[str, Any] | None) -> list[Mapping[str, Any]]:
    if not attribution:
        return []
    changes = attribution.get("changes") or []
    return [c for c in changes if isinstance(c, Mapping)]


def _who(changes: Iterable[Mapping[str, Any]], op: str, line: str) -> Mapping[str, Any] | None:
    key = norm_line(line)
    return next(
        (c for c in changes if c.get("operation") == op and norm_line(c.get("line")) == key),
        None,
    )


def drift_findings(
    devices: Iterable[Any], attribution: Mapping[str, Mapping[str, Any]]
) -> tuple[dict[str, Finding], set[str]]:
    """Una fila por línea en drift, siempre sobre un equipo.

    ``meraki`` es la red del par HA, no un equipo: sus líneas ya aparecen en el equipo
    Meraki que corresponde (p. ej. el switch). Si alguna no está en ningún equipo, se
    asigna al MX del sitio.
    """
    devices = list(devices)
    known = {d.id for d in devices if d.status in ("sync", "drift")}
    out: dict[str, Finding] = {}
    child_lines: set[tuple[str, str]] = set()
    net_lines: list[tuple[str, str]] = []
    for d in devices:
        if d.status != "drift":
            continue
        lines = [(x.type, x.text) for x in d.diff]
        if d.id == MERAKI_NET:
            net_lines = lines
            continue
        if d.id.startswith("meraki-"):
            child_lines.update((op, norm_line(t)) for op, t in lines if op != "unchanged")
        at = attribution.get(d.id)
        if at is None and d.id.startswith("meraki-"):
            at = attribution.get(MERAKI_NET)
        _add_lines(out, d.id, lines, _changes_of(at))

    if any(op != "unchanged" and (op, norm_line(t)) not in child_lines for op, t in net_lines):
        mx = sorted(d.id for d in devices if d.id.startswith("meraki-") and " MX" in d.type)
        if mx:
            _add_lines(
                out, mx[0], net_lines, _changes_of(attribution.get(MERAKI_NET)), skip=child_lines
            )
    return out, known


_CONTEXT = 3
_MARK = {"added": "+", "removed": "-", "unchanged": " "}


def _context(diff: list[tuple[str, str]], i: int) -> str:
    """Las líneas alrededor del cambio (``=>`` marca la línea del evento)."""
    out = []
    for j in range(max(0, i - _CONTEXT), min(len(diff), i + _CONTEXT + 1)):
        op, text = diff[j]
        out.append(f"{'=>' if j == i else '  '} {_MARK.get(op, ' ')} {text}")
    return "\n".join(out)


def _add_lines(
    out: dict[str, Finding],
    host_id: str,
    diff: list[tuple[str, str]],
    changes: list[Mapping[str, Any]],
    skip: set[tuple[str, str]] | None = None,
) -> None:
    for i, (op, text) in enumerate(diff):
        if op not in ("added", "removed") or (skip and (op, norm_line(text)) in skip):
            continue
        key = f"drift|{host_id}|{op}|{norm_line(text)}"
        who = _who(changes, op, text)
        out[key] = Finding(
            key=key,
            category="drift",
            host_id=host_id,
            operation=op,
            line=text,
            description="Línea agregada" if op == "added" else "Línea eliminada",
            username=(who or {}).get("user") or None,
            source_ip=(who or {}).get("sourceIp") or None,
            channel=(who or {}).get("channel") or None,
            changed_at=_parse_ts((who or {}).get("ts")),
            context=_context(diff, i),
        )


def link_findings(topology: Mapping[str, Any]) -> dict[str, Finding]:
    """Enlaces caídos o degradados y túnel Meraki.

    La «Configuración de red Meraki» (``meraki``) no es un enlace: su drift ya queda
    registrado en el equipo afectado, así que aquí no se repite.
    """
    nodes = {n.get("id"): n for n in topology.get("nodes") or []}

    def name(node_id: str) -> str:
        if node_id == MERAKI_NET:
            return "Configuración de red Meraki"
        return str((nodes.get(node_id) or {}).get("label") or node_id)

    out: dict[str, Finding] = {}
    for link in topology.get("links") or []:
        state = link.get("state") or ("up" if link.get("up") else None)
        if state not in _STATE_TEXT:
            continue
        a, b = str(link.get("a")), str(link.get("b"))
        side_a = f"{name(a)} ({link['aIf']})" if link.get("aIf") else name(a)
        side_b = f"{name(b)} ({link['bIf']})" if link.get("bIf") else name(b)
        detail = str(link.get("detail") or "").strip()
        key = f"enlace|{link.get('id')}|{state}"
        out[key] = Finding(
            key=key,
            category="enlace",
            host_id=str(link.get("id")),
            state=state,
            description=f"{side_a} ↔ {side_b}: enlace {_STATE_TEXT[state]}"
            + (f" ({detail})" if detail else ""),
        )

    vpn = topology.get("vpn") or {}
    if vpn.get("available"):
        api = vpn.get("mode") == "api"
        ok = bool(vpn.get("apiOk")) if api else bool(vpn.get("established"))
        if not ok:
            what = "API Meraki sin datos" if api else "Túnel IPsec Meraki ↔ laboratorio caído"
            detail = str(vpn.get("detail") or "").strip()
            out["enlace|vpn-meraki|down"] = Finding(
                key="enlace|vpn-meraki|down",
                category="enlace",
                host_id="vpn-meraki",
                state="down",
                description=what + (f" ({detail})" if detail else ""),
            )

    return out


def take_snapshot(settings: Settings | None = None) -> Snapshot | None:
    """Lee equipos, atribución y topología como lo hace el NOC."""
    from netenforcer.dashboard.attribution_service import list_attribution
    from netenforcer.dashboard.service import list_devices
    from netenforcer.dashboard.topology_service import build_topology

    settings = settings or get_settings()
    try:
        devices = list_devices()
    except Exception:  # noqa: BLE001 — sin equipos no se registra ni se cierra nada
        logger.exception("Auditoría: no se pudo leer el inventario")
        return None
    try:
        attribution = {a.host: a.to_dict() for a in list_attribution(settings)}
    except Exception:  # noqa: BLE001
        logger.warning("Auditoría: atribución no disponible", exc_info=True)
        attribution = {}
    findings, known = drift_findings(devices, attribution)
    topology_ok = True
    try:
        findings.update(link_findings(build_topology(max_age=4.0)))
    except Exception:  # noqa: BLE001
        logger.warning("Auditoría: topología no disponible", exc_info=True)
        topology_ok = False
    from netenforcer.remediacion.rollback import drift_fingerprint

    fingerprints = {
        d.id: drift_fingerprint(d.diff) if d.status == "drift" else None
        for d in devices
        if d.status in ("sync", "drift")
    }
    sot_commit = None
    if any(f.category == "drift" for f in findings.values()):
        try:
            from netenforcer.dashboard.actions import sot_git_info

            sot_commit = str(sot_git_info(settings).get("commit") or "") or None
        except Exception:  # noqa: BLE001 — la evidencia indicará que no se conoce
            logger.warning("Auditoría: versión de la SoT no disponible", exc_info=True)
    return Snapshot(
        findings=findings,
        known_hosts=known,
        topology_ok=topology_ok,
        sot_commit=sot_commit,
        fingerprints=fingerprints,
    )


def sync(
    store: AuditStore,
    snap: Snapshot,
    now: datetime | None = None,
    *,
    booting: bool = False,
    ventanas: Iterable[Ventana] = (),
    nuevos: list[tuple[str, Finding, str | None]] | None = None,
) -> dict[str, int]:
    """Guarda los hallazgos nuevos, completa atribución tardía y cierra los que ya no se ven.

    Args:
        booting: el lab está arrancando (candado de arranque, ``pipeline/boot_guard.py``). La
            lectura de los equipos aún no es confiable: no se guardan hallazgos nuevos (se
            cuentan en ``omitidos``) ni vencen solicitudes; sí se cierran los abiertos.
        ventanas: mantenimientos declarados (OE4, pieza B). Un drift nuevo de un equipo con
            ventana vigente se guarda con ``maintenance_ticket`` (cuenta en ``en_mantenimiento``).
        nuevos: si se entrega, recibe ``(event_id, Finding, ticket)`` de cada evento guardado
            para que ``scan()`` los notifique; ``sync`` sigue sin efectos externos.
    """
    now = now or datetime.now(timezone.utc)
    ventanas = list(ventanas)
    opened = {row["dedupe_key"]: row for row in store.open_findings()}
    stats = {"nuevos": 0, "cerrados": 0, "atribuidos": 0, "vencidas": 0, "omitidos": 0}
    if ventanas:
        stats["en_mantenimiento"] = 0
    for key, f in snap.findings.items():
        row = opened.get(key)
        if row is None and booting:
            stats["omitidos"] += 1
        elif row is None:
            data = {
                "category": f.category,
                "host_id": f.host_id,
                "dedupe_key": key,
                "operation": f.operation,
                "line": f.line,
                "state": f.state,
                "description": f.description,
                "username": f.username,
                "source_ip": f.source_ip,
                "channel": f.channel,
                "changed_at": f.changed_at,
                "context": f.context,
                "sot_commit": snap.sot_commit if f.category == "drift" else None,
            }
            ventana = ventana_vigente(f.host_id, now, ventanas) if f.category == "drift" else None
            if ventana:
                # Solo se escribe la columna si hay ventana: sin mantenimientos declarados, el
                # barrido funciona igual en una base sin la migración 10_audit_maintenance.sql.
                data["maintenance_ticket"] = ventana.ticket
                stats["en_mantenimiento"] += 1
            event_id = store.insert(data)
            if nuevos is not None:
                nuevos.append((event_id, f, ventana.ticket if ventana else None))
            stats["nuevos"] += 1
        elif not row.get("username") and f.username:
            store.fill_attribution(row["event_id"], f)
            stats["atribuidos"] += 1
    for key, row in opened.items():
        if key in snap.findings:
            continue
        # Solo se cierra lo que se pudo revisar en este barrido (equipo leído / topología OK).
        if row["category"] == "drift" and row["host_id"] not in snap.known_hosts:
            continue
        if row["category"] == "enlace" and not snap.topology_ok:
            continue
        host = row["host_id"] if row["category"] == "drift" else None
        by = store.recent_action(host, now - _RESOLVE_WINDOW) if host else None
        store.resolve(row["event_id"], by)
        stats["cerrados"] += 1
    # Una solicitud pendiente vence si el drift que se pidió ya no es el mismo (no durante el
    # arranque: la huella de una extracción incompleta no es la del equipo).
    for req in [] if booting else store.pending_requests():
        host = req["host_id"]
        if host in snap.fingerprints and snap.fingerprints[host] != req.get("drift_fingerprint"):
            store.decide_request(req["event_id"], "expired", None, "", EXPIRED_NOTE, None)
            stats["vencidas"] += 1
    return stats


#: Cuánto tiempo se sigue buscando el autor de un drift guardado sin usuario.
LATE_WINDOW = timedelta(hours=2)
#: Una línea estructural hereda del cambio del mismo equipo registrado a lo más este tiempo antes
#: o después (el mismo barrido del NOC).
_STRUCTURAL_SAME_SCAN = timedelta(seconds=60)


def _aware(value: Any) -> datetime | None:
    value = value if isinstance(value, datetime) else _parse_ts(value)
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _finding_from_change(row: Mapping[str, Any], change: Mapping[str, Any]) -> Finding:
    return Finding(
        key=str(row.get("dedupe_key") or row["event_id"]),
        category="drift",
        host_id=row["host_id"],
        description="",
        operation=row.get("operation"),
        line=row.get("line"),
        username=change.get("user") or None,
        source_ip=change.get("sourceIp") or None,
        channel=change.get("channel") or None,
        changed_at=_parse_ts(change.get("ts")),
    )


def fill_late(
    store: AuditStore,
    rows: list[dict[str, Any]],
    syslog_events: list[Any],
    meraki_events: list[dict[str, Any]],
) -> int:
    """Completa el usuario de drift ya guardado sin él, abierto o resuelto. Devuelve cuántos.

    ``sync`` solo completa lo abierto, con el informe de atribución del último pipeline. Se
    perdía el autor cuando el evento se guardaba entre el extract y ese informe y se resolvía
    antes del barrido siguiente, o cuando ``ne-acceso`` registraba la sesión interactiva al
    salir, con el drift ya resuelto (05/11: 92 de 198 eventos sin usuario). Aquí se busca la
    evidencia directa (syslog o change log Meraki) de esa misma línea cerca de cuando se vio.
    Sin evidencia, el evento sigue «No identificado»: nunca se asigna por cercanía.
    """
    from netenforcer.atribucion.correlate import (
        find_line_event,
        find_meraki_change,
        is_structural,
    )

    filled = 0
    pending = [r for r in rows if not r.get("username") and r.get("operation") and r.get("line")]
    for row in pending:
        seen = _aware(row.get("created_at"))
        if seen is None or is_structural(row.get("line")):
            continue
        op, line = str(row["operation"]), str(row["line"])
        if str(row["host_id"]).startswith("meraki-"):
            change = find_meraki_change(op, line, meraki_events, seen)
        else:
            change = find_line_event(str(row["host_id"]), op, line, syslog_events, seen)
        if change and change.get("user"):
            finding = _finding_from_change(row, change)
            store.fill_attribution(row["event_id"], finding)
            row.update(username=finding.username, source_ip=finding.source_ip)
            row.update(channel=finding.channel, changed_at=finding.changed_at)
            filled += 1
    # Con usuario pero sin IP: la IP de un acceso por Run Command (consola R4) llega minutos
    # después, cuando CloudTrail publica el evento (línea «origin … from=» del syslog). Solo se
    # completa si la evidencia de la misma línea es del mismo usuario (Msg 54 de R4).
    for row in rows:
        seen = _aware(row.get("created_at"))
        if (
            not row.get("username")
            or row.get("source_ip")
            or not row.get("operation")
            or not row.get("line")
            or seen is None
            or is_structural(row.get("line"))
        ):
            continue
        op, line = str(row["operation"]), str(row["line"])
        if str(row["host_id"]).startswith("meraki-"):
            change = find_meraki_change(op, line, meraki_events, seen)
        else:
            change = find_line_event(str(row["host_id"]), op, line, syslog_events, seen)
        if change and change.get("sourceIp") and change.get("user") == row["username"]:
            store.fill_source_ip(row["event_id"], str(change["sourceIp"]))
            row.update(source_ip=change["sourceIp"])
            filled += 1
    # «exit» y similares: el autor del cambio que el NOC vio con ellos (mismo equipo y barrido).
    for row in pending:
        seen = _aware(row.get("created_at"))
        if row.get("username") or seen is None or not is_structural(row.get("line")):
            continue
        peers: list[tuple[timedelta, dict[str, Any]]] = []
        for r in rows:
            t = _aware(r.get("created_at"))
            if (
                r is not row
                and t is not None
                and r.get("username")
                and r["host_id"] == row["host_id"]
                and r.get("operation") == row.get("operation")
                and not is_structural(r.get("line"))
                and abs(t - seen) <= _STRUCTURAL_SAME_SCAN
            ):
                peers.append((abs(t - seen), r))
        if peers:
            src = min(peers, key=lambda p: p[0])[1]
            change = {
                "user": src["username"],
                "sourceIp": src.get("source_ip"),
                "channel": src.get("channel"),
                "ts": _iso(src.get("changed_at")),
            }
            store.fill_attribution(row["event_id"], _finding_from_change(row, change))
            row.update(username=src["username"])
            filled += 1
    return filled


def _late_attribution(store: AuditStore, settings: Settings | None) -> int:
    """Lee la evidencia solo si hay drift reciente sin usuario (barato el resto del tiempo)."""
    rows = store.recent_drift(datetime.now(timezone.utc) - LATE_WINDOW)
    if not any(not r.get("username") or not r.get("source_ip") for r in rows):
        return 0
    from netenforcer.atribucion.correlate import load_meraki_change_events, parse_syslog
    from netenforcer.atribucion.syslog_lab import fetch_lab_syslog

    settings = settings or get_settings()
    try:
        syslog_events = parse_syslog(fetch_lab_syslog(settings))
    except (RuntimeError, FileNotFoundError, OSError):
        syslog_events = []
    meraki_events = load_meraki_change_events(settings.extracted_configs_dir)
    return fill_late(store, rows, syslog_events, meraki_events)


_scan_lock = threading.Lock()


def scan(
    settings: Settings | None = None, store: AuditStore | None = None
) -> dict[str, int] | None:
    """Un barrido completo (best-effort: si la base no responde, se registra y sigue)."""
    store = store or get_store(settings)
    if store is None:
        return None
    if not _scan_lock.acquire(blocking=False):
        return None
    try:
        snap = take_snapshot(settings)
        if snap is None:
            return None
        # Msg 56 (R4): en el arranque la extracción sale incompleta y se veía como drift.
        booting = lab_boot_block_reason() is not None
        settings = settings or get_settings()
        try:
            ventanas = ventanas_de(settings)
        except Exception:  # noqa: BLE001 — sin ventanas legibles, todo drift se trata normal
            logger.warning("Auditoría: ventanas de mantenimiento no disponibles", exc_info=True)
            ventanas = []
        nuevos: list[tuple[str, Finding, str | None]] = []
        stats = sync(store, snap, booting=booting, ventanas=ventanas, nuevos=nuevos)
        try:
            stats["tardios"] = _late_attribution(store, settings)
        except Exception:  # noqa: BLE001 — la atribución tardía no debe cortar el barrido
            logger.warning("Auditoría: atribución tardía no disponible", exc_info=True)
            stats["tardios"] = 0
        try:
            # Después de la atribución tardía, para que el aviso salga con el usuario.
            stats["avisos"] = notificador.notificar(
                nuevos, settings, store, ventanas=ventanas, booting=booting
            )
        except Exception:  # noqa: BLE001 — una falla de las alertas no corta el barrido
            logger.warning("Auditoría: alertas no disponibles", exc_info=True)
            stats["avisos"] = 0
        if any(
            stats[k] for k in ("nuevos", "cerrados", "vencidas", "tardios", "omitidos", "avisos")
        ):
            logger.info("Auditoría: %s", stats)
        return stats
    except Exception:  # noqa: BLE001 — el NOC no debe caerse por la auditoría
        logger.warning("Auditoría: no se pudo registrar el barrido", exc_info=True)
        return None
    finally:
        _scan_lock.release()


def record_action(
    *,
    action: str,
    host_id: str,
    username: str,
    source_ip: str,
    reason: str,
    status: str,
    ref: str | None,
    description: str,
    settings: Settings | None = None,
    store: AuditStore | None = None,
) -> str | None:
    """Registra un Rollback o Actualizar SoT (aplicado o rechazado). Devuelve el ID."""
    store = store or get_store(settings)
    if store is None:
        return None
    try:
        return store.insert(
            {
                "category": "accion",
                "host_id": host_id,
                "action": action,
                "status": status,
                "username": username or None,
                "source_ip": source_ip or None,
                "channel": "dashboard",
                "changed_at": datetime.now(timezone.utc),
                "reason": reason,
                "ref": ref,
                "description": description,
            }
        )
    except Exception:  # noqa: BLE001 — la acción de red ya ocurrió; no se tumba la respuesta
        logger.warning("Auditoría: no se pudo registrar la acción %s", action, exc_info=True)
        return None


def record_request(
    *,
    host_id: str,
    username: str,
    source_ip: str,
    reason: str,
    fingerprint: str,
    store: AuditStore,
) -> str:
    """Solicitud de Actualizar SoT de un operador (queda pendiente para un administrador)."""
    return store.insert(
        {
            "category": "solicitud",
            "host_id": host_id,
            "status": "pending",
            "username": username or None,
            "source_ip": source_ip or None,
            "channel": "dashboard",
            "changed_at": datetime.now(timezone.utc),
            "reason": reason,
            "drift_fingerprint": fingerprint,
            "description": "Solicitud de actualización de SoT",
        }
    )


def _iso(value: Any) -> str | None:
    return value.isoformat() if isinstance(value, datetime) else value


def to_api(row: Mapping[str, Any]) -> dict[str, Any]:
    """Fila de ``audit_events`` en el formato del NOC."""
    return {
        "id": row["event_id"],
        "category": row["category"],
        "createdAt": _iso(row.get("created_at")),
        "hostId": row["host_id"],
        "operation": row.get("operation"),
        "line": row.get("line"),
        "state": row.get("state"),
        "description": row.get("description") or "",
        "user": row.get("username"),
        "sourceIp": row.get("source_ip"),
        "channel": row.get("channel"),
        "changedAt": _iso(row.get("changed_at")),
        "action": row.get("action"),
        "status": row.get("status"),
        "reason": row.get("reason"),
        "ref": row.get("ref"),
        "resolvedAt": _iso(row.get("resolved_at")),
        "resolvedBy": row.get("resolved_by"),
        "reviewedAt": _iso(row.get("reviewed_at")),
        "reviewedBy": row.get("reviewed_by"),
        "reviewedIp": row.get("reviewed_ip"),
        "exportedAt": _iso(row.get("exported_at")),
        "exportedBy": row.get("exported_by"),
        "exportCount": int(row.get("export_count") or 0),
        "decidedBy": row.get("decided_by"),
        "decidedIp": row.get("decided_ip"),
        "decisionNote": row.get("decision_note"),
        "driftFingerprint": row.get("drift_fingerprint"),
        "maintenanceTicket": row.get("maintenance_ticket"),
    }


# --------------------------------------------------------------------------- evidencia

_CAT_TEXT = {
    "drift": "Alerta de drift",
    "accion": "Cambio ejecutado",
    "enlace": "Enlace",
    "solicitud": "Solicitud de Actualizar SoT",
}
_REQUEST_TEXT = {
    "pending": "pendiente",
    "approved": "aprobada",
    "rejected": "rechazada",
    "expired": "vencida",
}
_ACTION_TEXT = {"rollback": "Rollback", "promote": "Actualizar SoT"}
_STATUS_TEXT = {"applied": "aplicado", "noop": "sin cambios", "rejected": "rechazado"}
_CHANNEL_TEXT = {"ssh": "Consola SSH", "meraki": "Dashboard Meraki", "dashboard": "NOC NetEnforcer"}


def chile(value: Any) -> str:
    """Fecha en hora de Chile, como la muestra el NOC."""
    if not isinstance(value, datetime):
        value = _parse_ts(value)
    if not value:
        return "—"
    return value.astimezone(_CHILE).strftime("%d-%m-%Y %H:%M:%S") + " (hora Chile)"


def _state(row: Mapping[str, Any]) -> str:
    if row["category"] == "solicitud":
        return _REQUEST_TEXT.get(row.get("status") or "", row.get("status") or "—")
    if row["category"] == "accion":
        return _STATUS_TEXT.get(row.get("status") or "", row.get("status") or "—")
    if row.get("resolved_at"):
        text = f"resuelto el {chile(row['resolved_at'])}"
        if row.get("resolved_by"):
            text += f" por {row['resolved_by']}"
    else:
        text = "vigente"
    if row.get("reviewed_at"):
        text += f"; revisado por {row.get('reviewed_by') or '—'} el {chile(row['reviewed_at'])}"
    elif row["category"] == "drift":
        text += "; sin revisar"
    return text


def _ip(row: Mapping[str, Any]) -> str:
    if row.get("source_ip"):
        return str(row["source_ip"])
    return "No informada por Meraki" if row.get("channel") == "meraki" else "Sin dato"


def _sign(row: Mapping[str, Any]) -> str:
    return "+" if row.get("operation") == "added" else "-"


def _event_block(row: Mapping[str, Any], store: AuditStore) -> list[str]:
    cat = row["category"]
    out = [f"[{row['event_id']}] {_CAT_TEXT.get(cat, cat)} · estado: {_state(row)}"]
    out.append(f"  Registrado: {chile(row.get('created_at'))}")
    if cat == "drift":
        out.append(f"  Cambio hecho: {chile(row.get('changed_at'))}")
        out.append(f"  Usuario del cambio: {row.get('username') or 'No identificado'}")
        out.append(f"  IP de origen: {_ip(row)}")
        if row.get("channel"):
            out.append(f"  Canal: {_CHANNEL_TEXT.get(row['channel'], row['channel'])}")
        out.append(f"  SoT comparada: {row.get('sot_commit') or 'no registrada'}")
        if row.get("maintenance_ticket"):
            out.append(
                f"  Mantenimiento: dentro de la ventana {row['maintenance_ticket']}"
                " (no aprueba el cambio; se decide con Actualizar SoT o Rollback)"
            )
        out.append(f"  {row.get('description') or ''}:")
        out.append(f"    {_sign(row)} {row.get('line') or ''}")
        if row.get("context"):
            out.append("  Contexto al detectarlo (=> línea del evento; + agregada, - eliminada):")
            out.extend(f"    {ln}" for ln in str(row["context"]).splitlines())
    elif cat == "accion":
        out.append(f"  Acción: {_ACTION_TEXT.get(row.get('action') or '', row.get('action'))}")
        out.append(f"  Ejecutada por: {row.get('username') or '—'} desde {_ip(row)}")
        out.append(f"  Nota (por qué): {row.get('reason') or 'Sin nota'}")
        out.append(f"  Resultado: {row.get('description') or '—'}")
        if row.get("ref"):
            out.append(f"  Registro del motor: {row['ref']}")
        closed = store.resolved_by(row["event_id"])
        if closed:
            out.append("  Alertas que cerró:")
            for c in closed:
                out.append(
                    f"    {c['event_id']}  {_sign(c)} {c.get('line') or c.get('description')}"
                )
    elif cat == "solicitud":
        out.append(f"  Solicitada por: {row.get('username') or '—'} desde {_ip(row)}")
        out.append(f"  Motivo (por qué): {row.get('reason') or 'Sin nota'}")
        if row.get("decided_by") or row.get("decision_note"):
            out.append(
                f"  Resuelta por: {row.get('decided_by') or 'el sistema'}"
                f" el {chile(row.get('resolved_at'))}"
            )
        if row.get("decision_note"):
            out.append(f"  Motivo de la decisión: {row['decision_note']}")
        if row.get("ref"):
            out.append(f"  Aplicada con: {row['ref']}")
    else:
        out.append(f"  Estado del enlace: {row.get('state') or '—'}")
        out.append(f"  Descripción: {row.get('description') or '—'}")
    return out


def evidence_text(
    rows: list[Mapping[str, Any]],
    *,
    store: AuditStore,
    device: Mapping[str, Any] | None,
    exporter: str | None,
    exporter_ip: str,
    now: datetime | None = None,
) -> str:
    """Evidencia legible para compartir (correo, WhatsApp, impresión) con hash de integridad."""
    now = now or datetime.now(timezone.utc)
    host = rows[0]["host_id"] if rows else (device or {}).get("id", "—")
    lines = ["EVIDENCIA DE AUDITORÍA — NetEnforcer (PRD)", "=" * 60]
    lines.append("Evento(s): " + (", ".join(r["event_id"] for r in rows) or "ninguno vigente"))
    if device:
        detail = " · ".join(str(x) for x in (device.get("type"), device.get("ip")) if x)
        name = device.get("label") or host
        lines.append(f"Equipo: {name} ({detail})" if detail else f"Equipo: {name}")
    else:
        lines.append(f"Elemento: {host}")
    lines.append(f"Exportado por: {exporter or '—'} desde {exporter_ip or 'IP desconocida'}")
    lines.append(f"Exportado el: {chile(now)}")
    lines.append("=" * 60)
    for row in rows:
        lines.append("")
        lines.extend(_event_block(row, store))
    body = "\n".join(lines) + "\n"
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return (
        body
        + "\n"
        + "-" * 60
        + f"\nIntegridad: SHA-256 del texto anterior = {digest}\n"
        + "Si alguien modifica el contenido, el hash deja de coincidir.\n"
    )


class Scanner:
    """Hilo que barre el estado cada ``interval`` segundos mientras la API está arriba."""

    def __init__(self, interval: float = 20.0) -> None:
        self._interval = interval
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is None and get_store() is not None:
            self._thread = threading.Thread(target=self._loop, name="audit-scan", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        while True:
            scan()
            if self._stop.wait(self._interval):
                return
