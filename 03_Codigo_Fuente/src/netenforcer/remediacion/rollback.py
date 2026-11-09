"""Rollback de lab FRR/fw/L2 y Meraki: reaplica la SoT al equipo.

Fase 6 — remediación manual desde el dashboard. FRR/fw: docker exec + ``vtysh -b``
(sin frrinit ni ``docker restart``). L2 (acc1–acc3, sw-transito-aaa): ``ip link`` /
sysfs vía docker exec. Meraki: Dashboard API (MS + mx-port + L3/L7/VLAN); los hijos
``meraki-<serial>`` usan la SoT canónica ``meraki``.

La SoT FRR guarda marcadores (``${OSPF_KEY}``, ``${BGP_PASSWORD}``); al aplicar
rollback hay que renderizarlos con ``/etc/netenforcer/secretos.env`` (igual que
``deploy-lab-merged-ec2.sh``). Sin eso, ospfd recibe el literal y pierde adyacencias.
"""

from __future__ import annotations

import logging
import os
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from netenforcer.config.settings import Settings, get_settings
from netenforcer.config.sot_registry import get_entry, iter_entries
from netenforcer.diff_engine.compare import compare_configs
from netenforcer.extractor.docker_exec import extract_via_docker
from netenforcer.extractor.l2switch import L2_EXTRACT_SCRIPT
from netenforcer.remediacion.l2switch_rollback import apply_l2_sot
from netenforcer.remediacion.meraki_rollback import (
    apply_meraki_sot,
    is_meraki_host_id,
    sot_host_for,
)

logger = logging.getLogger(__name__)

_CLAB_PREFIX = "clab-netenforcer-dev"
_SECRETOS_ENV_DEFAULT = Path("/etc/netenforcer/secretos.env")
_SOT_SECRET_MARKERS = ("${OSPF_KEY}", "${BGP_PASSWORD}")
_ENV_LINE_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$")


@dataclass(frozen=True)
class RollbackResult:
    """Resultado de un rollback aplicado o rechazado."""

    host_id: str
    status: str
    sot_commit: str
    audit_id: str
    operator: str
    reason: str
    verification_status: str
    detail: str


class RollbackError(Exception):
    """Error de negocio o de aplicación del rollback."""


def _git_sot_commit(sot_root: Path) -> str:
    """Commit corto del repo SoT, o marca local."""
    try:
        out = subprocess.check_output(
            ["git", "-C", str(sot_root), "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=10,
        )
        return out.strip() or "local"
    except (OSError, subprocess.SubprocessError):
        return "local"


def _load_lab_secrets(secrets_path: Path | None = None) -> dict[str, str]:
    """Lee secretos del lab (archivo + override por variables de entorno).

    Args:
        secrets_path: Ruta a ``secretos.env``; por defecto la canónica en EC2.

    Returns:
        Mapa nombre→valor (sin comillas externas).
    """
    path = secrets_path or _SECRETOS_ENV_DEFAULT
    out: dict[str, str] = {}
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            match = _ENV_LINE_RE.match(line)
            if not match:
                continue
            key, value = match.group(1), match.group(2)
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            out[key] = value
    for key in ("OSPF_KEY", "BGP_PASSWORD"):
        env_val = os.environ.get(key)
        if env_val:
            out[key] = env_val
    return out


def _render_frr_sot_secrets(
    sot_text: str,
    *,
    secrets_path: Path | None = None,
) -> str:
    """Sustituye marcadores de la SoT por claves reales antes de empujar a FRR.

    Args:
        sot_text: Contenido del ``.conf`` en Git (con ``${OSPF_KEY}``, etc.).
        secrets_path: Override de ``secretos.env`` (tests).

    Returns:
        Config lista para ``/etc/frr/frr.conf``.

    Raises:
        RollbackError: Si queda un marcador sin valor en secretos/entorno.
    """
    if not any(marker in sot_text for marker in _SOT_SECRET_MARKERS):
        return sot_text
    secrets = _load_lab_secrets(secrets_path)
    rendered = sot_text
    for marker in _SOT_SECRET_MARKERS:
        name = marker[2:-1]  # OSPF_KEY / BGP_PASSWORD
        if marker not in rendered:
            continue
        value = secrets.get(name, "").strip()
        if not value:
            raise RollbackError(
                f"Falta {name} en /etc/netenforcer/secretos.env para renderizar "
                f"la SoT FRR (rollback no puede empujar el marcador {marker})"
            )
        rendered = rendered.replace(marker, value)
    leftovers = [m for m in _SOT_SECRET_MARKERS if m in rendered]
    if leftovers:
        raise RollbackError(
            "Quedaron marcadores sin sustituir en la SoT FRR: " + ", ".join(leftovers)
        )
    return rendered


# Knobs de interfaz que ``vtysh -b`` NO elimina si la SoT los omite (quedan
# del running previo). Caso real PRD 2026-11-03: ``ip ospf cost 500`` en r2 eth1.
_FRR_STICKY_IFACE_KNOBS: tuple[str, ...] = (
    "ip ospf cost",
    "description",
    "bandwidth",
    "ip ospf hello-interval",
    "ip ospf dead-interval",
    "ip ospf priority",
    "ip ospf retransmit-interval",
    "ip ospf transmit-delay",
)


def _frr_iface_blocks(sot_text: str) -> dict[str, list[str]]:
    """Agrupa líneas de la SoT por ``interface`` (sin la cabecera interface)."""
    blocks: dict[str, list[str]] = {}
    iface: str | None = None
    for raw in sot_text.splitlines():
        line = raw.strip()
        if line.startswith("interface "):
            iface = line.split(None, 1)[1]
            blocks.setdefault(iface, [])
        elif line in ("exit", "!"):
            iface = None
        elif iface is not None and line:
            blocks[iface].append(line)
    return blocks


def _frr_vtysh_batch(cmds: list[str]) -> str:
    """Arma ``vtysh -c …`` con configure/end/write, o ``true`` si no hay cmds."""
    if not cmds:
        return "true"
    quoted = " ".join(f"-c '{c}'" for c in ["configure terminal", *cmds, "end", "write"])
    return f"vtysh {quoted}"


def _frr_no_shutdown_cmds(sot_text: str) -> str:
    """Genera ``no shutdown`` para ifaces de la SoT que no declaran ``shutdown``.

    ``vtysh -b`` a veces deja un ``shutdown`` residual del running previo;
    lo limpiamos de forma explícita (caso demo eth2).
    """
    cmds: list[str] = []
    for iface, block in _frr_iface_blocks(sot_text).items():
        if any(b == "shutdown" for b in block):
            continue
        cmds.append(f"interface {iface}")
        cmds.append("no shutdown")
    return _frr_vtysh_batch(cmds)


def _frr_purge_sticky_cmds(sot_text: str) -> str:
    """Genera ``no <knob>`` en ifaces donde la SoT no declara ese knob.

    Tras ``vtysh -b`` FRR conserva knobs omitidos (p. ej. un ``ip ospf cost``
    metido a mano). Sin este paso el rollback responde 200 pero el Diff Engine
    sigue viendo drift.
    """
    cmds: list[str] = []
    for iface, block in _frr_iface_blocks(sot_text).items():
        declared: set[str] = set()
        for line in block:
            for knob in _FRR_STICKY_IFACE_KNOBS:
                if line == knob or line.startswith(f"{knob} "):
                    declared.add(knob)
        for knob in _FRR_STICKY_IFACE_KNOBS:
            if knob in declared:
                continue
            cmds.append(f"interface {iface}")
            cmds.append(f"no {knob}")
    return _frr_vtysh_batch(cmds)


def _apply_frr_sot(
    host_id: str,
    sot_path: Path,
    *,
    secrets_path: Path | None = None,
) -> None:
    """Copia SoT al contenedor FRR y recarga con ``vtysh -b`` (sin frrinit).

    Renderiza ``${OSPF_KEY}`` / ``${BGP_PASSWORD}`` desde ``secretos.env`` antes
    del ``docker cp`` (mismo contrato que el deploy del lab).
    """
    container = f"{_CLAB_PREFIX}-{host_id}"
    rendered = _render_frr_sot_secrets(
        sot_path.read_text(encoding="utf-8"),
        secrets_path=secrets_path,
    )
    tmp = Path(f"/tmp/ne-rollback-{host_id}.conf")
    tmp.write_text(rendered, encoding="utf-8")
    cleanup = _frr_no_shutdown_cmds(rendered)
    purge = _frr_purge_sticky_cmds(rendered)
    try:
        subprocess.check_call(
            ["docker", "cp", str(tmp), f"{container}:/etc/frr/frr.conf"],
            timeout=30,
        )
        extract_via_docker(
            container,
            [
                "sh",
                "-c",
                # Un demonio vive si su pidfile apunta a un proceso existente. pgrep -x no sirve
                # en estos contenedores: no encuentra ni los demonios que corren (PRD 09/11).
                'vivo() { [ -f /var/run/frr/$1.pid ] && kill -0 "$(cat /var/run/frr/$1.pid)" '
                "2>/dev/null; }; "
                # Sin zebra, ospfd no ve interfaces y no arma vecinos (PRD 09/11: r2 quedó sin
                # vecinos tras el arranque). mgmtd y staticd: base de FRR 10 para vtysh -b.
                "for d in mgmtd zebra staticd; do [ -x /usr/lib/frr/$d ] || continue; "
                "vivo $d || /usr/lib/frr/$d -d -A 127.0.0.1; done; "
                "sleep 1; "
                "vivo ospfd || /usr/lib/frr/ospfd -d -A 127.0.0.1; "
                "grep -q '^router bgp' /etc/frr/frr.conf && "
                "(vivo bgpd || /usr/lib/frr/bgpd -d -A 127.0.0.1) || true; "
                "vtysh -b; "
                f"{cleanup}; "
                f"{purge}; "
                "for i in /sys/class/net/eth*; do "
                'n=$(basename "$i"); ip link set "$n" up 2>/dev/null || true; done; '
                "vivo zebra || { echo 'ERROR: zebra no está corriendo'; exit 1; }; "
                "echo OK",
            ],
        )
    finally:
        tmp.unlink(missing_ok=True)


def _apply_iptables_sot(host_id: str, sot_path: Path) -> None:
    """Restaura reglas filter desde la SoT (fw1 / fwa / fwb)."""
    container = f"{_CLAB_PREFIX}-{host_id}"
    tmp = Path(f"/tmp/ne-rollback-{host_id}.rules")
    tmp.write_text(sot_path.read_text(encoding="utf-8"), encoding="utf-8")
    try:
        subprocess.check_call(
            ["docker", "cp", str(tmp), f"{container}:/etc/iptables.rules"],
            timeout=30,
        )
        extract_via_docker(
            container,
            [
                "sh",
                "-c",
                "command -v iptables-restore >/dev/null || "
                "apk add --no-cache iptables >/dev/null; "
                "iptables-restore < /etc/iptables.rules; echo OK",
            ],
        )
    finally:
        tmp.unlink(missing_ok=True)


def _container_exists(host_id: str) -> bool:
    """True si el contenedor del lab existe (``docker inspect``)."""
    result = subprocess.run(
        ["docker", "inspect", f"{_CLAB_PREFIX}-{host_id}"],
        capture_output=True,
        timeout=30,
        check=False,
    )
    return result.returncode == 0


def apply_sot_to_lab(settings: Settings | None = None) -> list[tuple[str, str]]:
    """Aplica la SoT a todos los equipos del lab, como un Rollback sin pasar por el NOC.

    La usa el arranque del lab: el redeploy arma los equipos desde los archivos del lab, que no
    traen los cambios aceptados en la SoT (``prd/sot``); sin esto, cada reinicio de la EC2 los
    borra y el NOC muestra drift. Meraki queda fuera: es un equipo real que no se redespliega.

    Args:
        settings: Settings opcionales (tests).

    Returns:
        ``(host, resultado)`` por equipo: ``ok``, ``sin-sot``, ``sin-contenedor`` o
        ``error: <detalle>``. Un fallo en un equipo no detiene a los demás.
    """
    settings = settings or get_settings()
    results: list[tuple[str, str]] = []
    for entry in iter_entries(settings):
        if entry.kind not in ("frr", "iptables", "l2switch"):
            continue
        sot_path = entry.resolve(settings)
        if not sot_path.is_file():
            results.append((entry.host_id, "sin-sot"))
            continue
        if not _container_exists(entry.host_id):
            results.append((entry.host_id, "sin-contenedor"))
            continue
        try:
            if entry.kind == "frr":
                _apply_frr_sot(entry.host_id, sot_path)
            elif entry.kind == "iptables":
                _apply_iptables_sot(entry.host_id, sot_path)
            else:
                apply_l2_sot(entry.host_id, sot_path.read_text(encoding="utf-8"))
            results.append((entry.host_id, "ok"))
        except Exception as exc:  # noqa: BLE001 — se informa por equipo y se sigue
            logger.exception("Aplicar SoT falló en %s", entry.host_id)
            results.append((entry.host_id, f"error: {exc}"))
    return results


def drift_fingerprint(diff_lines: list[Any]) -> str:
    """Huella corta del drift (contenido), no de la hora del extract.

    El cron puede refrescar el mtime del extract sin cambiar el diff; comparar solo
    ``last_check`` rechazaba Rollback válidos (hallazgo consola R4 01/11).
    """
    import hashlib

    parts: list[str] = []
    for line in diff_lines:
        kind = getattr(line, "type", None) or (line.get("type") if isinstance(line, dict) else "")
        text = getattr(line, "text", None) or (line.get("text") if isinstance(line, dict) else "")
        if kind and kind != "unchanged" and text is not None:
            parts.append(f"{kind}\0{text}")
    digest = hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()
    return digest[:16]


def rollback_host(
    host_id: str,
    *,
    operator: str,
    reason: str,
    confirm: str,
    expected_last_check: str | None = None,
    expected_drift_fingerprint: str | None = None,
    settings: Settings | None = None,
    simulate: bool = False,
) -> RollbackResult:
    """Reaplica la SoT del host al equipo de laboratorio.

    Args:
        host_id: Id de inventario (``r4``, ``fw1``, …).
        operator: Usuario que confirma en el dashboard.
        reason: Nota (≥ 10 caracteres en el front).
        confirm: Debe coincidir con ``host_id``.
        expected_last_check: Hora del extract al abrir el modal. Solo aviso suave
            (log) si difiere; no rechaza el Rollback por sí sola (el cron refresca
            mtime sin cambiar el drift).
        expected_drift_fingerprint: Huella del diff revisado (``driftFingerprint``
            del GET). Si se envía y no coincide con el drift actual → 400. Si
            coincide, se acepta aunque ``last_check`` haya cambiado.
        settings: Settings opcional.
        simulate: Si True (Msg 30), Meraki solo calcula el plan sin PUT; FRR/fw
            no soportan simulación y se rechazan.

    Returns:
        ``RollbackResult`` con verificación post-apply (o ``status=simulated``).

    Raises:
        RollbackError: Validación o fallo al aplicar.
    """
    settings = settings or get_settings()
    if confirm.strip() != host_id:
        raise RollbackError(f"Confirmación inválida (escribe exactamente {host_id})")
    if not operator.strip():
        raise RollbackError("Indica el usuario operador")
    if len(reason.strip()) < 10:
        raise RollbackError("La nota debe tener al menos 10 caracteres")

    # Hijos Meraki (meraki-<serial>) → SoT canónica ``meraki``.
    registry_id = sot_host_for(host_id)
    entry = get_entry(registry_id, settings)
    if entry is None:
        raise RollbackError(f"Host '{host_id}' sin entrada SoT")
    sot_path = entry.resolve(settings)
    if not sot_path.is_file():
        raise RollbackError(f"No hay archivo SoT en {sot_path}")

    from netenforcer.dashboard.service import get_device

    before = get_device(host_id, settings=settings)
    if before is None:
        raise RollbackError(f"Equipo '{host_id}' no encontrado")
    # En simulación se permite ver el plan aunque el dashboard no marque drift.
    if before.status != "drift" and not simulate:
        raise RollbackError("El rollback solo aplica a equipos con drift")
    current_fp = drift_fingerprint(before.diff)
    expected_fp = (expected_drift_fingerprint or "").strip()
    last_check_mismatch = bool(
        expected_last_check and before.last_check and expected_last_check != before.last_check
    )
    # Gate duro = contenido del drift (Msg 35). last_check = aviso suave (cron).
    if expected_fp:
        if expected_fp != current_fp:
            raise RollbackError(
                "El drift cambió desde que revisaste el diff; vuelve a actualizar y confirma"
            )
        if last_check_mismatch:
            logger.info(
                "Rollback %s: last_check distinto pero drift igual (%s); se acepta",
                host_id,
                current_fp,
            )
    elif last_check_mismatch:
        logger.warning(
            "Rollback %s: last_check distinto (%s → %s) y sin expectedDriftFingerprint; "
            "aviso suave (se acepta). El NOC debería enviar la huella del GET.",
            host_id,
            expected_last_check,
            before.last_check,
        )

    kind = entry.kind
    detail = ""
    try:
        if simulate and not (kind == "meraki" and is_meraki_host_id(host_id)):
            raise RollbackError("La simulación (--simular) solo está disponible para hosts Meraki")
        if kind == "frr":
            _apply_frr_sot(host_id, sot_path)
        elif kind == "iptables":
            _apply_iptables_sot(host_id, sot_path)
        elif kind == "l2switch":
            detail = apply_l2_sot(host_id, sot_path.read_text(encoding="utf-8"))
        elif kind == "meraki" and is_meraki_host_id(host_id):
            running_path = settings.extracted_configs_dir / "meraki" / "latest.txt"
            if not running_path.is_file():
                raise RollbackError("Sin extract Meraki; corre el pipeline antes del rollback")
            detail = apply_meraki_sot(
                host_id,
                sot_path.read_text(encoding="utf-8"),
                running_path.read_text(encoding="utf-8"),
                settings=settings,
                simulate=simulate,
            )
        else:
            raise RollbackError(f"Rollback no soportado para kind={kind} (lab FRR/fw/L2/Meraki)")
    except RollbackError:
        raise
    except Exception as exc:  # noqa: BLE001 — se traduce a error de negocio
        logger.exception("Rollback falló en %s", host_id)
        raise RollbackError(f"No se pudo aplicar la SoT: {exc}") from exc

    if simulate:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        audit_id = f"RB-SIM-{host_id}-{stamp}"
        sot_commit = _git_sot_commit(settings.sot_root)
        logger.info(
            "Simulación rollback %s por %s audit=%s detail=%s",
            host_id,
            operator,
            audit_id,
            detail,
        )
        return RollbackResult(
            host_id=host_id,
            status="simulated",
            sot_commit=sot_commit,
            audit_id=audit_id,
            operator=operator.strip(),
            reason=reason.strip(),
            verification_status="skipped",
            detail=detail,
        )

    # Re-extract para verificar Y para que el dashboard deje de leer el extract viejo.
    running: str | None = None
    diff = None
    try:
        if kind == "meraki":
            # El extract fresco lo hace ``apply_rollback`` vía ``run_pipeline``.
            ver_status = "pending_pipeline"
        elif kind == "frr":
            running = extract_via_docker(
                f"{_CLAB_PREFIX}-{host_id}",
                ["vtysh", "-c", "show running-config"],
            )
            sot_text = sot_path.read_text(encoding="utf-8")
            diff = compare_configs(host_id, sot_text, running, kind=kind)
            ver_status = "sync" if not diff.has_drift else "drift"
        elif kind == "l2switch":
            running = extract_via_docker(
                f"{_CLAB_PREFIX}-{host_id}",
                ["sh", "-c", L2_EXTRACT_SCRIPT],
            )
            sot_text = sot_path.read_text(encoding="utf-8")
            diff = compare_configs(host_id, sot_text, running, kind=kind)
            ver_status = "sync" if not diff.has_drift else "drift"
        else:
            running = extract_via_docker(
                f"{_CLAB_PREFIX}-{host_id}",
                ["iptables-save", "-t", "filter"],
            )
            sot_text = sot_path.read_text(encoding="utf-8")
            diff = compare_configs(host_id, sot_text, running, kind=kind)
            ver_status = "sync" if not diff.has_drift else "drift"
    except Exception as exc:  # noqa: BLE001
        logger.warning("Verificación post-rollback incompleta: %s", exc)
        ver_status = "unknown"

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    if running and kind != "meraki":
        try:
            out_dir = settings.extracted_configs_dir
            out_dir.mkdir(parents=True, exist_ok=True)
            extract_path = out_dir / f"{host_id}_{stamp}.txt"
            extract_path.write_text(running, encoding="utf-8")
            logger.info("Extract post-rollback guardado: %s", extract_path)
        except OSError as exc:
            logger.warning("No se pudo guardar extract post-rollback: %s", exc)

    audit_id = f"RB-{host_id}-{stamp}"
    sot_commit = _git_sot_commit(settings.sot_root)
    logger.info(
        "Rollback %s por %s → verificación=%s audit=%s",
        host_id,
        operator,
        ver_status,
        audit_id,
    )
    if not detail and diff is not None:
        detail = f"cambios_restantes={len(diff.changes)}"
    return RollbackResult(
        host_id=host_id,
        status="applied",
        sot_commit=sot_commit,
        audit_id=audit_id,
        operator=operator.strip(),
        reason=reason.strip(),
        verification_status=ver_status,
        detail=detail,
    )
