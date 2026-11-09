"""Acciones del dashboard: info Git de la SoT, Actualizar SoT y errores del rollback."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from netenforcer.dashboard import actions
from netenforcer.remediacion.rollback import RollbackResult
from netenforcer.sot.promote import PromoteError


def _settings(tmp_path: Path) -> MagicMock:
    settings = MagicMock()
    settings.sot_root = tmp_path
    settings.sot_push_branch = ""  # commit en Git apagado (solo disco)
    return settings


def test_sot_git_info_lee_el_ultimo_commit(tmp_path: Path) -> None:
    respuestas = {
        "HEAD": "abc1234def",
        "--pretty=%s": "feat: SoT r4",
        "--pretty=%an": "cristian",
        "--pretty=%cI": "2026-10-28T10:00:00-03:00",
    }

    def fake(cmd: list[str], **_kw: Any) -> str:
        if "--abbrev-ref" in cmd:
            raise subprocess.CalledProcessError(1, cmd)
        return respuestas[cmd[-1]] + "\n"

    with patch.object(actions.subprocess, "check_output", side_effect=fake):
        info = actions.sot_git_info(_settings(tmp_path))
    assert info["commit"] == "abc1234def"
    assert info["message"] == "feat: SoT r4"
    assert info["author"] == "cristian"
    assert info["branch"] == ""


def test_sot_git_info_sin_repositorio(tmp_path: Path) -> None:
    with patch.object(actions.subprocess, "check_output", side_effect=OSError("sin git")):
        info = actions.sot_git_info(_settings(tmp_path))
    assert info["commit"] == "local"
    assert info["root"] == str(tmp_path)


@pytest.mark.parametrize(
    ("body", "mensaje"),
    [
        ({"confirm": "r3", "operator": "gio", "reason": "nota suficiente"}, "Confirmación"),
        ({"confirm": "r4", "operator": " ", "reason": "nota suficiente"}, "operador"),
        ({"confirm": "r4", "operator": "gio", "reason": "corta"}, "10 caracteres"),
    ],
)
def test_actualizar_sot_valida_el_modal(tmp_path: Path, body: dict[str, str], mensaje: str) -> None:
    with pytest.raises(PromoteError, match=mensaje):
        actions.apply_sot_refresh("r4", body, settings=_settings(tmp_path))


def test_actualizar_sot_equipo_inexistente(tmp_path: Path) -> None:
    body = {"confirm": "r9", "operator": "gio", "reason": "nota suficiente"}
    with patch.object(actions, "get_device", return_value=None):
        with pytest.raises(PromoteError, match="no encontrado"):
            actions.apply_sot_refresh("r9", body, settings=_settings(tmp_path))


def test_actualizar_sot_promueve_con_ticket(tmp_path: Path) -> None:
    body = {"confirm": "r4", "operator": "gio", "reason": "ajuste aprobado en QA"}
    antes, despues = MagicMock(status="drift"), MagicMock(status="sync")
    promote = MagicMock(return_value=MagicMock(wrote=True, sot_path=tmp_path / "r4.conf"))
    with (
        patch.object(actions, "get_device", side_effect=[antes, despues]),
        patch.object(actions, "sot_git_info", return_value={"commit": "c1", "message": "m"}),
        patch.object(actions, "promote_host", promote),
    ):
        out = actions.apply_sot_refresh("r4", body, settings=_settings(tmp_path))
    assert out["status"] == "applied"
    assert (out["before"], out["after"]) == ("drift", "sync")
    assert out["current"]["message"].startswith("CHG-UI-")
    assert out["auditId"].startswith("SOT-r4-")
    assert promote.call_args.kwargs["actor"] == "gio"


def test_rollback_meraki_sin_pipeline_queda_unknown(tmp_path: Path) -> None:
    result = RollbackResult(
        host_id="meraki-q2dx-aaaa-bbbb",
        status="applied",
        sot_commit="abc1234",
        audit_id="RB-meraki-test",
        operator="gio",
        reason="prueba de rollback en QA",
        verification_status="pending_pipeline",
        detail="",
    )
    body = {"operator": "gio", "reason": "prueba de rollback en QA", "confirm": result.host_id}
    with (
        patch.object(actions, "rollback_host", return_value=result),
        patch("netenforcer.sot.history_db.record_rollback_event", side_effect=RuntimeError),
        patch("netenforcer.pipeline.run.run_pipeline", side_effect=RuntimeError("sin red")),
    ):
        out = actions.apply_rollback(result.host_id, body, settings=_settings(tmp_path))
    assert out["verification"]["status"] == "unknown"
    assert out["pipeline"] is None


def test_action_error_detail() -> None:
    assert actions.action_error_detail(ValueError("falla")) == "falla"
    assert actions.action_error_detail(ValueError()) == "ValueError"
