"""Historial auxiliar de promotes SoT en Postgres (detrás de fw1 en el lab).

La Source of Truth canónica sigue siendo Git. Esta capa solo audita eventos
cuando ``Settings.sot_history_dsn`` está definido. Si la BD no responde, se
registra un WARNING y el promote no falla (best-effort).
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from typing import Any, Sequence

from netenforcer.config.settings import Settings, get_settings
from netenforcer.sot.promote import PromoteResult

logger = logging.getLogger(__name__)

_DIFF_SUMMARY_MAX = 4000


@dataclass(frozen=True)
class PromoteHistoryRow:
    """Fila leída de ``sot_promote_events``."""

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


def _diff_summary(result: PromoteResult) -> str:
    """Texto corto de los cambios previos al promote (para auditoría)."""
    lines: list[str] = []
    for change in result.diff_before.changes[:40]:
        lines.append(f"{change.operation}:{change.severity}:{change.line}")
    body = "\n".join(lines)
    if len(result.diff_before.changes) > 40:
        body += f"\n… +{len(result.diff_before.changes) - 40} más"
    if len(body) > _DIFF_SUMMARY_MAX:
        return body[: _DIFF_SUMMARY_MAX - 1] + "…"
    return body


def _relpath_sot(sot_path: Any, settings: Settings) -> str:
    try:
        return str(sot_path.relative_to(settings.sot_root))
    except ValueError:
        return str(sot_path)


def record_promote_event(
    result: PromoteResult,
    *,
    settings: Settings | None = None,
    actor: str | None = None,
    git_branch: str | None = None,
    git_commit: str | None = None,
    note: str | None = None,
) -> bool:
    """Inserta un evento de promote en Postgres si hay DSN configurado.

    Args:
        result: Resultado de ``promote_host``.
        settings: Settings (lee ``sot_history_dsn``).
        actor: Quién ejecutó el promote (opcional).
        git_branch: Rama Git de la SoT (opcional).
        git_commit: SHA tip tras el promote (opcional).
        note: Nota libre.

    Returns:
        True si se insertó la fila; False si no hay DSN o falló la BD.
    """
    settings = settings or get_settings()
    dsn = (settings.sot_history_dsn or "").strip()
    if not dsn:
        logger.debug("SOT_HISTORY_DSN vacío: omito registro de historial")
        return False

    try:
        import psycopg
    except ImportError:
        logger.warning(
            "psycopg no instalado: no se registra historial SoT. "
            "Añade psycopg[binary] a requirements.txt en la EC2."
        )
        return False

    actor = actor or os.environ.get("USER") or os.environ.get("USERNAME") or "unknown"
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
        _diff_summary(result),
    )

    sql = """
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
        with psycopg.connect(dsn, connect_timeout=5) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
            conn.commit()
    except Exception as exc:  # noqa: BLE001 — best-effort; no tumbar promote
        logger.warning("No se pudo registrar promote en db-sot: %s", exc)
        return False

    logger.info(
        "Historial SoT: registrado promote %s ticket=%s (wrote=%s)",
        result.host_id,
        result.ticket,
        result.wrote,
    )
    return True


def list_promote_events(
    *,
    limit: int = 20,
    host_id: str | None = None,
    settings: Settings | None = None,
) -> Sequence[PromoteHistoryRow]:
    """Lista los últimos eventos de promote.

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

    try:
        import psycopg
    except ImportError:
        logger.warning("psycopg no instalado: no se puede listar historial SoT")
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
        with psycopg.connect(dsn, connect_timeout=5) as conn:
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
