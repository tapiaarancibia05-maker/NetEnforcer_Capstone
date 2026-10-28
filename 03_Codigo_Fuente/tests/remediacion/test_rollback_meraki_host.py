"""rollback_host acepta hijos meraki-<serial> vía SoT canónica."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from netenforcer.config.sot_registry import SotEntry
from netenforcer.dashboard.service import DeviceDetail
from netenforcer.remediacion.rollback import RollbackError, rollback_host


def test_rollback_meraki_child_maps_sot_and_applies(tmp_path: Path) -> None:
    sot = tmp_path / "meraki.txt"
    sot.write_text(
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD\n"
        "switch-port Perimetral 1 2 enabled trunk vlan 100 voice None "
        "allowed 40,50,100 stp-guard bpdu guard name SCL01-AP\n",
        encoding="utf-8",
    )
    extract_dir = tmp_path / "extracted"
    (extract_dir / "meraki").mkdir(parents=True)
    (extract_dir / "meraki" / "latest.txt").write_text(
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD\n"
        "switch-port Perimetral 1 2 disabled trunk vlan 100 voice None "
        "allowed 40,50,100 stp-guard bpdu guard name SCL01-AP\n",
        encoding="utf-8",
    )
    settings = MagicMock()
    settings.sot_root = tmp_path
    settings.extracted_configs_dir = extract_dir
    entry = SotEntry("meraki", "meraki", "meraki.txt")
    before = DeviceDetail(
        id="meraki-q2dx-xlmj-7ggd",
        ip="",
        type="meraki",
        role="MS",
        status="drift",
        last_check="2026-10-28 05:20:09",
    )
    with (
        patch("netenforcer.remediacion.rollback.get_entry", return_value=entry),
        patch(
            "netenforcer.dashboard.service.get_device",
            return_value=before,
        ),
        patch(
            "netenforcer.remediacion.rollback.apply_meraki_sot",
            return_value="puertos_restaurados=1",
        ) as apply,
        patch(
            "netenforcer.remediacion.rollback._git_sot_commit",
            return_value="abc1234",
        ),
    ):
        result = rollback_host(
            "meraki-q2dx-xlmj-7ggd",
            operator="cristian",
            reason="tercera prueba de conexion perimetral 1 a AP",
            confirm="meraki-q2dx-xlmj-7ggd",
            settings=settings,
        )
    assert result.status == "applied"
    assert result.verification_status == "pending_pipeline"
    assert "puertos_restaurados=1" in result.detail
    apply.assert_called_once()
    assert apply.call_args[0][0] == "meraki-q2dx-xlmj-7ggd"


def test_rollback_meraki_child_still_requires_confirm() -> None:
    with pytest.raises(RollbackError, match="Confirmación"):
        rollback_host(
            "meraki-q2dx-xlmj-7ggd",
            operator="cristian",
            reason="nota suficientemente larga",
            confirm="meraki",
            settings=MagicMock(),
        )
