"""Incorporar extract aprobado a la Source of Truth (promote baseline)."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from netenforcer.config.settings import Settings, get_settings
from netenforcer.config.sot_registry import SotEntry, get_entry
from netenforcer.diff_engine.compare import DiffResult, compare_configs
from netenforcer.diff_engine.normalize import normalize_config

logger = logging.getLogger(__name__)

# Demo Meraki Duoc: no promover salvo --force (mensaje R1 2026-09-25).
_DEMO_BLOCKED_HOSTS = frozenset({"meraki"})


@dataclass(frozen=True)
class PromoteResult:
    """Resultado de un promote (dry-run o escrito)."""

    host_id: str
    kind: str
    ticket: str
    extract_path: Path
    sot_path: Path
    dry_run: bool
    wrote: bool
    diff_before: DiffResult
    new_body: str
    commit_hint: str


class PromoteError(Exception):
    """Error de negocio al promover (host, extract, política)."""


def latest_extract_path(output_dir: Path, host_id: str) -> Path | None:
    """Resuelve el extract más reciente de un host.

    Args:
        output_dir: ``extracted_configs``.
        host_id: Id de inventario / SoT.

    Returns:
        Path al extract o None.
    """
    if host_id == "meraki":
        latest = output_dir / "meraki" / "latest.txt"
        if latest.is_file():
            return latest
        stamped = sorted(output_dir.glob("meraki_*.txt"))
        return stamped[-1] if stamped else None
    matches = sorted(output_dir.glob(f"{host_id}_*.txt"))
    return matches[-1] if matches else None


def _build_sot_body(entry: SotEntry, extract_text: str, ticket: str) -> str:
    """Arma el contenido a escribir en la SoT (texto normalizado + cabecera)."""
    lines = normalize_config(extract_text, kind=entry.kind)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if entry.kind == "iptables":
        header = [
            f"# Source of Truth — {entry.host_id} (iptables filter)",
            f"# Promovido ticket={ticket} at={stamp}",
            "# Comparar con: iptables-save -t filter (normalizado por diff_engine)",
            "",
        ]
        return "\n".join(header + lines) + "\n"
    if entry.kind == "l2switch":
        header = [
            f"# Source of Truth — {entry.host_id} (switch de acceso L2)",
            f"# Promovido ticket={ticket} at={stamp}",
            "# Comparar con: extract de L2SwitchExtractor (bridge, puertos y estado)",
            "",
        ]
        return "\n".join(header + lines) + "\n"
    if entry.kind == "meraki":
        header = [
            "# Source of Truth — Meraki (promovido)",
            f"# ticket={ticket} at={stamp}",
            "",
        ]
        return "\n".join(header + lines) + "\n"
    # FRR: mismas líneas que usa el Diff Engine (sin ruido vtysh).
    return "\n".join(lines) + "\n"


def promote_host(
    host_id: str,
    ticket: str,
    *,
    dry_run: bool = False,
    force: bool = False,
    settings: Settings | None = None,
    actor: str | None = None,
    note: str | None = None,
    audit_id: str | None = None,
) -> PromoteResult:
    """Copia el último extract normalizado sobre el archivo SoT del host.

    Args:
        host_id: Host del registro SoT (ej. ``r1``, ``fw1``).
        ticket: Referencia del cambio planificado (obligatoria).
        dry_run: Si True, no escribe disco; solo calcula.
        force: Permite hosts bloqueados de demo (``meraki``).
        settings: Settings opcional.
        actor: Operador (dashboard / CLI) para el expediente db-sot.
        note: Nota libre del cambio (modal); por defecto el ticket.
        audit_id: Id del expediente (``SOT-…``); si falta se genera.

    Returns:
        ``PromoteResult`` con diff previo y cuerpo propuesto.

    Raises:
        PromoteError: Host sin SoT, sin extract, ticket vacío o política demo.
    """
    settings = settings or get_settings()
    ticket = ticket.strip()
    if not ticket:
        raise PromoteError("Indica un ticket no vacío (ej. CHG-042)")

    entry = get_entry(host_id)
    if entry is None:
        raise PromoteError(f"Sin SoT registrada para: {host_id}")

    if host_id in _DEMO_BLOCKED_HOSTS and not force:
        raise PromoteError(
            f"{host_id}: bloqueado para promote (demo). "
            "No incorpores VLAN rename ni PRUEBANET_ENFORCER. "
            "Usa --force solo si el equipo lo aprueba explícitamente."
        )

    extract_path = latest_extract_path(settings.extracted_configs_dir, host_id)
    if extract_path is None or not extract_path.is_file():
        raise PromoteError(
            f"Sin extract para {host_id}. Corre: netenforcer extract --host {host_id} "
            "(o netenforcer meraki si aplica)"
        )

    sot_path = entry.resolve(settings)
    sot_text = sot_path.read_text(encoding="utf-8") if sot_path.is_file() else ""
    extract_text = extract_path.read_text(encoding="utf-8")
    diff_before = compare_configs(host_id, sot_text, extract_text, kind=entry.kind)
    new_body = _build_sot_body(entry, extract_text, ticket)
    commit_hint = f"sot: {ticket} promover {host_id} (cambio planificado)"

    wrote = False
    if not dry_run:
        sot_path.parent.mkdir(parents=True, exist_ok=True)
        sot_path.write_text(new_body, encoding="utf-8")
        wrote = True
        logger.info(
            "SoT actualizada: %s ← %s (ticket=%s)",
            sot_path,
            extract_path.name,
            ticket,
        )
    else:
        logger.info(
            "Dry-run promote %s: %s cambio(s) vs SoT actual; no se escribió disco",
            host_id,
            len(diff_before.changes),
        )

    result = PromoteResult(
        host_id=host_id,
        kind=entry.kind,
        ticket=ticket,
        extract_path=extract_path,
        sot_path=sot_path,
        dry_run=dry_run,
        wrote=wrote,
        diff_before=diff_before,
        new_body=new_body,
        commit_hint=commit_hint,
    )
    # Best-effort: historial en db-sot (Postgres detrás de fw1). No tumba el promote.
    from netenforcer.sot.history_db import record_promote_event

    record_promote_event(
        result,
        settings=settings,
        actor=actor,
        note=note,
        audit_id=audit_id,
        git_commit=None,
    )
    return result
