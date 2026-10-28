"""Rollback del dashboard deja expediente en db-sot."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from netenforcer.dashboard.actions import apply_rollback
from netenforcer.remediacion.rollback import RollbackResult


def test_apply_rollback_records_change_control() -> None:
    result = RollbackResult(
        host_id="r4",
        status="applied",
        sot_commit="deadbee",
        audit_id="RB-r4-test",
        operator="cristian",
        reason="CHG-051 shutdown eth2 no autorizado",
        verification_status="sync",
        detail="cambios_restantes=0",
    )
    body = {
        "operator": "cristian",
        "reason": "CHG-051 shutdown eth2 no autorizado",
        "confirm": "r4",
        "reviewed": {"remove": [" shutdown"], "restore": []},
    }
    with (
        patch("netenforcer.dashboard.actions.rollback_host", return_value=result),
        patch("netenforcer.sot.history_db.record_rollback_event") as rec,
        patch("netenforcer.config.sot_registry.get_entry", return_value=None),
    ):
        out = apply_rollback("r4", body, settings=MagicMock())

    assert out["auditId"] == "RB-r4-test"
    rec.assert_called_once()
    kwargs = rec.call_args.kwargs
    assert kwargs["audit_id"] == "RB-r4-test"
    assert kwargs["host_id"] == "r4"
    assert kwargs["operator"] == "cristian"
    assert kwargs["reviewed"]["remove"] == [" shutdown"]
