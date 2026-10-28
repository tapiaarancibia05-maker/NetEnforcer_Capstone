"""Historial auxiliar de control de cambios en Postgres (db-sot detrás de fw1).

La Source of Truth canónica sigue siendo Git. Esta capa audita decisiones
(promote / rollback) al estilo control de cambios (PMBOK) cuando
``Settings.sot_history_dsn`` está definido. Si la BD no responde, se registra
un WARNING y la acción de red **no** falla (best-effort).
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence

from netenforcer.config.settings import Settings, get_settings
from netenforcer.sot.promote import PromoteResult

logger = logging.getLogger(__name__)

_DIFF_SUMMARY_MAX = 4000
_ACTION_PROMOTE = "promote"
_ACTION_ROLLBACK = "rollback"


@dataclass(frozen=True)
class PromoteHistoryRow:
    """Fila leída de ``sot_promote_events`` (legacy)."""

    id: int
    created_at: str
    host_id: str
    kind: str
    ticket: str
    ambiente: str
    change_count: int
    dry_run: bool
    wrote: bool
    git_branch: str | None
    git_commit: str | None


@dataclass(frozen=True)
class ChangeControlRow:
    """Fila del expediente unificado ``change_control_events``."""

    id: int
    created_at: str
    audit_id: str
    action: str
    host_id: str
    status: str
    operator: str
    reason: str
    ticket: str
    verification_status: str | None
    change_count: int
    sot_commit: str | None


def _clip(text: str, max_len: int = _DIFF_SUMMARY_MAX) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


def _diff_summary_promote(result: PromoteResult) -> str:
    """Texto corto de los cambios previos al promote (para auditoría)."""
    lines: list[str] = []
    for change in result.diff_before.changes[:40]:
        lines.append(f"{change.operation}:{change.severity}:{change.line}")
    body = "\n".join(lines)
    if len(result.diff_before.changes) > 40:
        body += f"\n… +{len(result.diff_before.changes) - 40} más"
    return _clip(body)


def diff_summary_from_reviewed(reviewed: Mapping[str, Any] | None) -> tuple[int, str]:
    """Arma resumen de drift desde el snapshot del modal de Rollback.

    Args:
        reviewed: ``{remove: [...], restore: [...]}`` enviado por el dashboard.

    Returns:
        ``(change_count, diff_summary)``.
    """
    if not reviewed:
        return 0, ""
    remove = [str(x) for x in (reviewed.get("remove") or []) if str(x).strip()]
    restore = [str(x) for x in (reviewed.get("restore") or []) if str(x).strip()]
    lines = [f"removed:{x}" for x in remove[:40]] + [f"added:{x}" for x in restore[:40]]
    extra = max(0, len(remove) + len(restore) - 40)
    body = "\n".join(lines)
    if extra:
        body += f"\n… +{extra} más"
    return len(remove) + len(restore), _clip(body)


def _ticket_from_reason(reason: str) -> str:
    reason = (reason or "").strip()
    if reason.upper().startswith("CHG"):
        return reason.split()[0][:64]
    return f"CHG-UI-{reason[:24]}" if reason else ""


def _relpath_sot(sot_path: Any, settings: Settings) -> str:
    try:
        return str(sot_path.relative_to(settings.sot_root))
    except ValueError:
        return str(sot_path)


def _connect(dsn: str):
    """Abre conexión psycopg o None si no hay driver / la BD no responde."""
    try:
        import psycopg
    except ImportError:
        logger.warning(
            "psycopg no instalado: no se registra historial en db-sot. "
            "Añade psycopg[binary] a requirements.txt en la EC2."
        )
        return None
    try:
        return psycopg.connect(dsn, connect_timeout=5)
    except Exception as exc:  # noqa: BLE001 — best-effort
        logger.warning("No se pudo conectar a db-sot: %s", exc)
        return None


def record_change_control_event(
    *,
    audit_id: str,
    action: str,
    host_id: str,
    status: str,
    operator: str,
    reason: str,
    kind: str = "",
    ticket: str = "",
    sot_commit: str | None = None,
    sot_relpath: str | None = None,
    verification_status: str | None = None,
    change_count: int = 0,
    diff_summary: str | None = None,
    detail: str | None = None,
    settings: Settings | None = None,
) -> bool:
    """Inserta una fila en ``change_control_events`` (best-effort).

    Args:
        audit_id: Id único de la acción (``RB-…`` / ``SOT-…``).
        action: ``promote`` o ``rollback``.
        host_id: Equipo.
        status: ``applied`` / ``noop`` / ``rejected``.
        operator: Quién decidió en el dashboard o CLI.
        reason: Nota del formulario (≥ 10 en UI).
        kind: Vendor/tipo SoT (frr, iptables, …).
        ticket: CHG-… derivado de la nota.
        sot_commit: SHA corto de la SoT aplicada o tip.
        sot_relpath: Ruta relativa del archivo SoT.
        verification_status: Post-check (``sync`` / ``drift`` / …).
        change_count: Líneas de drift documentadas.
        diff_summary: Resumen textual del diff.
        detail: Texto libre (errores, restos, …).
        settings: Lee ``sot_history_dsn``.

    Returns:
        True si se insertó; False si no hay DSN o falló la BD.
    """
    settings = settings or get_settings()
    dsn = (settings.sot_history_dsn or "").strip()
    if not dsn:
        logger.debug("SOT_HISTORY_DSN vacío: omito change_control_events")
        return False

    if action not in (_ACTION_PROMOTE, _ACTION_ROLLBACK):
        logger.warning("action inválida para control de cambios: %s", action)
        return False

    conn_cm = _connect(dsn)
    if conn_cm is None:
        return False

    params = (
        audit_id,
        action,
        host_id,
        kind or "",
        (settings.netenforcer_ambiente or "").strip(),
        status,
        operator or "unknown",
        reason or "",
        ticket or _ticket_from_reason(reason),
        sot_commit,
        sot_relpath,
        verification_status,
        int(change_count),
        diff_summary,
        detail,
    )
    sql = """
        INSERT INTO change_control_events (
            audit_id, action, host_id, kind, ambiente, status,
            operator, reason, ticket, sot_commit, sot_relpath,
            verification_status, change_count, diff_summary, detail
        ) VALUES (
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s
        )
        ON CONFLICT (audit_id) DO NOTHING
    """
    try:
        with conn_cm as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
            conn.commit()
    except Exception as exc:  # noqa: BLE001 — best-effort
        logger.warning("No se pudo registrar change_control en db-sot: %s", exc)
        return False

    logger.info(
        "Control de cambios: %s %s audit=%s status=%s",
        action,
        host_id,
        audit_id,
        status,
    )
    return True


def record_rollback_event(
    *,
    audit_id: str,
    host_id: str,
    operator: str,
    reason: str,
    status: str,
    sot_commit: str,
    verification_status: str,
    kind: str = "",
    sot_relpath: str | None = None,
    reviewed: Mapping[str, Any] | None = None,
    detail: str | None = None,
    settings: Settings | None = None,
) -> bool:
    """Registra un rollback en el expediente de control de cambios.

    Args:
        audit_id: ``RB-{host}-{stamp}``.
        host_id: Equipo.
        operator: Usuario del modal.
        reason: Nota del modal.
        status: Resultado (``applied``, …).
        sot_commit: Commit de la SoT reaplicada.
        verification_status: Estado post-rollback.
        kind: Tipo SoT.
        sot_relpath: Ruta relativa SoT.
        reviewed: Snapshot ``remove``/``restore`` del diff revisado.
        detail: Detalle de verificación u error.
        settings: Settings con DSN.

    Returns:
        True si se insertó la fila.
    """
    change_count, summary = diff_summary_from_reviewed(reviewed)
    return record_change_control_event(
        audit_id=audit_id,
        action=_ACTION_ROLLBACK,
        host_id=host_id,
        status=status,
        operator=operator,
        reason=reason,
        kind=kind,
        ticket=_ticket_from_reason(reason),
        sot_commit=sot_commit,
        sot_relpath=sot_relpath,
        verification_status=verification_status,
        change_count=change_count,
        diff_summary=summary or None,
        detail=detail,
        settings=settings,
    )


def record_promote_event(
    result: PromoteResult,
    *,
    settings: Settings | None = None,
    actor: str | None = None,
    git_branch: str | None = None,
    git_commit: str | None = None,
    note: str | None = None,
    audit_id: str | None = None,
) -> bool:
    """Inserta promote en ``sot_promote_events`` y en ``change_control_events``.

    Args:
        result: Resultado de ``promote_host``.
        settings: Settings (lee ``sot_history_dsn``).
        actor: Quién ejecutó el promote (opcional).
        git_branch: Rama Git de la SoT (opcional).
        git_commit: SHA tip tras el promote (opcional).
        note: Nota libre (razón del modal o CLI).
        audit_id: Id de expediente; si falta se genera ``SOT-{host}-{stamp}``.

    Returns:
        True si al menos el insert legacy o el unificado tuvo éxito con DSN.
    """
    settings = settings or get_settings()
    dsn = (settings.sot_history_dsn or "").strip()
    if not dsn:
        logger.debug("SOT_HISTORY_DSN vacío: omito registro de historial")
        return False

    conn_cm = _connect(dsn)
    if conn_cm is None:
        return False

    actor = actor or os.environ.get("USER") or os.environ.get("USERNAME") or "unknown"
    note = note or result.ticket
    legacy_ok = False
    params = (
        result.host_id,
        result.kind,
        result.ticket,
        (settings.netenforcer_ambiente or "").strip(),
        git_branch,
        git_commit,
        result.extract_path.name,
        _relpath_sot(result.sot_path, settings),
        len(result.diff_before.changes),
        result.dry_run,
        result.wrote,
        actor,
        note,
        _diff_summary_promote(result),
    )
    sql_legacy = """
        INSERT INTO sot_promote_events (
            host_id, kind, ticket, ambiente, git_branch, git_commit,
            extract_name, sot_relpath, change_count, dry_run, wrote,
            actor, note, diff_summary
        ) VALUES (
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s
        )
    """
    try:
        with conn_cm as conn:
            with conn.cursor() as cur:
                cur.execute(sql_legacy, params)
            conn.commit()
        legacy_ok = True
    except Exception as exc:  # noqa: BLE001 — best-effort; no tumbar promote
        logger.warning("No se pudo registrar promote en db-sot: %s", exc)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    unified_id = audit_id or f"SOT-{result.host_id}-{stamp}"
    unified_ok = record_change_control_event(
        audit_id=unified_id,
        action=_ACTION_PROMOTE,
        host_id=result.host_id,
        status="applied" if result.wrote else "noop",
        operator=actor,
        reason=note or result.ticket,
        kind=result.kind,
        ticket=result.ticket,
        sot_commit=git_commit,
        sot_relpath=_relpath_sot(result.sot_path, settings),
        verification_status=None,
        change_count=len(result.diff_before.changes),
        diff_summary=_diff_summary_promote(result) or None,
        detail=f"dry_run={result.dry_run}; extract={result.extract_path.name}",
        settings=settings,
    )

    if legacy_ok:
        logger.info(
            "Historial SoT: registrado promote %s ticket=%s (wrote=%s)",
            result.host_id,
            result.ticket,
            result.wrote,
        )
    return legacy_ok or unified_ok


def list_promote_events(
    *,
    limit: int = 20,
    host_id: str | None = None,
    settings: Settings | None = None,
) -> Sequence[PromoteHistoryRow]:
    """Lista los últimos eventos de promote (tabla legacy).

    Args:
        limit: Máximo de filas (1–200).
        host_id: Filtro opcional por equipo.
        settings: Settings con DSN.

    Returns:
        Filas más recientes primero. Lista vacía si no hay DSN o hay error.

    Raises:
        ValueError: Si ``limit`` es inválido.
    """
    if limit < 1 or limit > 200:
        raise ValueError("limit debe estar entre 1 y 200")

    settings = settings or get_settings()
    dsn = (settings.sot_history_dsn or "").strip()
    if not dsn:
        return []

    conn_cm = _connect(dsn)
    if conn_cm is None:
        return []

    where = ""
    args: list[Any] = []
    if host_id:
        where = "WHERE host_id = %s"
        args.append(host_id)
    args.append(limit)

    sql = f"""
        SELECT id, created_at::text, host_id, kind, ticket, ambiente,
               change_count, dry_run, wrote, git_branch, git_commit
        FROM sot_promote_events
        {where}
        ORDER BY created_at DESC, id DESC
        LIMIT %s
    """
    try:
        with conn_cm as conn:
            with conn.cursor() as cur:
                cur.execute(sql, args)
                rows = cur.fetchall()
    except Exception as exc:  # noqa: BLE001
        logger.warning("No se pudo listar historial SoT: %s", exc)
        return []

    return [
        PromoteHistoryRow(
            id=int(r[0]),
            created_at=str(r[1]),
            host_id=str(r[2]),
            kind=str(r[3]),
            ticket=str(r[4]),
            ambiente=str(r[5] or ""),
            change_count=int(r[6]),
            dry_run=bool(r[7]),
            wrote=bool(r[8]),
            git_branch=r[9],
            git_commit=r[10],
        )
        for r in rows
    ]


def list_change_control_events(
    *,
    limit: int = 20,
    host_id: str | None = None,
    action: str | None = None,
    settings: Settings | None = None,
) -> Sequence[ChangeControlRow]:
    """Lista el expediente unificado de control de cambios.

    Args:
        limit: Máximo de filas (1–200).
        host_id: Filtro opcional por equipo.
        action: ``promote`` o ``rollback`` (opcional).
        settings: Settings con DSN.

    Returns:
        Filas más recientes primero.

    Raises:
        ValueError: Si ``limit`` es inválido.
    """
    if limit < 1 or limit > 200:
        raise ValueError("limit debe estar entre 1 y 200")

    settings = settings or get_settings()
    dsn = (settings.sot_history_dsn or "").strip()
    if not dsn:
        return []

    conn_cm = _connect(dsn)
    if conn_cm is None:
        return []

    clauses: list[str] = []
    args: list[Any] = []
    if host_id:
        clauses.append("host_id = %s")
        args.append(host_id)
    if action:
        clauses.append("action = %s")
        args.append(action)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    args.append(limit)

    sql = f"""
        SELECT id, created_at::text, audit_id, action, host_id, status,
               operator, reason, ticket, verification_status, change_count, sot_commit
        FROM change_control_events
        {where}
        ORDER BY created_at DESC, id DESC
        LIMIT %s
    """
    try:
        with conn_cm as conn:
            with conn.cursor() as cur:
                cur.execute(sql, args)
                rows = cur.fetchall()
    except Exception as exc:  # noqa: BLE001
        logger.warning("No se pudo listar change_control_events: %s", exc)
        return []

    return [
        ChangeControlRow(
            id=int(r[0]),
            created_at=str(r[1]),
            audit_id=str(r[2]),
            action=str(r[3]),
            host_id=str(r[4]),
            status=str(r[5]),
            operator=str(r[6]),
            reason=str(r[7]),
            ticket=str(r[8] or ""),
            verification_status=r[9],
            change_count=int(r[10]),
            sot_commit=r[11],
        )
        for r in rows
    ]
