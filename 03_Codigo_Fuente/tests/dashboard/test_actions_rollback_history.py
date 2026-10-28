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
    after = MagicMock()
    after.status = "sync"
    after.diff = []
    with (
        patch("netenforcer.dashboard.actions.rollback_host", return_value=result),
        patch("netenforcer.sot.history_db.record_rollback_event") as rec,
        patch("netenforcer.config.sot_registry.get_entry", return_value=None),
        patch(
            "netenforcer.pipeline.run.run_pipeline",
            return_value={
                "finished_at": "2026-10-28T05:30:00+00:00",
                "extracted_hosts": ["r4", "meraki"],
                "diff": {
                    "any_drift": False,
                    "hosts": [{"host": "r4", "status": "sync", "changes": 0}],
                },
            },
        ) as pipe,
        patch("netenforcer.dashboard.actions.get_device", return_value=after),
    ):
        out = apply_rollback("r4", body, settings=MagicMock())

    assert out["auditId"] == "RB-r4-test"
    assert out["pipeline"]["anyDrift"] is False
    assert out["verification"]["status"] == "sync"
    pipe.assert_called_once()
    assert pipe.call_args.kwargs.get("include_attribution") is False
    rec.assert_called_once()
    kwargs = rec.call_args.kwargs
    assert kwargs["audit_id"] == "RB-r4-test"
    assert kwargs["host_id"] == "r4"
    assert kwargs["operator"] == "cristian"
    assert kwargs["reviewed"]["remove"] == [" shutdown"]
