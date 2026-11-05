"""Rollback L2 lab: parse SoT, script apply y rollback_host (DRIFT-ACC2-L2-01/02/03)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from netenforcer.config.sot_registry import SotEntry
from netenforcer.diff_engine.normalize import normalize_config
from netenforcer.remediacion.l2switch_rollback import (
    apply_l2_sot,
    build_l2_apply_script,
    parse_l2_sot,
)
from netenforcer.remediacion.rollback import RollbackError, rollback_host

_SOT_ACC2 = """# Source of Truth — acc2
hostname acc2
bridge br0 stp_state 0
bridge br0 vlan_filtering 0
bridge br0 member eth1
bridge br0 member eth2
bridge br0 member eth3
interface br0 admin up
interface br0 mtu 9500
interface eth1 admin up
interface eth1 mtu 9500
interface eth1 master br0
interface eth2 admin up
interface eth2 mtu 9500
interface eth2 master br0
interface eth3 admin up
interface eth3 mtu 9500
interface eth3 master br0
"""


def test_parse_l2_sot_members_and_mtu() -> None:
    lines = normalize_config(_SOT_ACC2, kind="l2switch")
    state = parse_l2_sot(lines)
    assert state.hostname == "acc2"
    assert state.members["br0"] == {"eth1", "eth2", "eth3"}
    assert state.mtu["eth3"] == 9500
    assert state.admin["eth3"] == "up"
    assert state.master["eth2"] == "br0"
    assert state.bridge_attrs["br0"]["stp_state"] == "0"


def test_build_script_covers_qa_l2_scenarios() -> None:
    """DRIFT-ACC2-L2-01 admin up, DRIFT-ACC3-L2-02 master, DRIFT-SWAAA-L2-03 mtu 9500."""
    state = parse_l2_sot(normalize_config(_SOT_ACC2, kind="l2switch"))
    script = build_l2_apply_script(state)
    assert "ip link set eth3 up" in script or "ip link set eth3 up" in script.replace("  ", " ")
    assert "master br0" in script
    assert "ip link set eth3 up" in script
    assert "ip link set eth3 master br0" in script or "master br0" in script
    assert "ip link set dev eth1 mtu 9500" in script
    assert "ip link set dev br0 mtu 9500" in script
    # Puertos antes que bridge en el script.
    assert script.index("dev eth1 mtu") < script.index("dev br0 mtu")
    assert script.strip().endswith("echo OK")


def test_apply_l2_sot_calls_docker_exec(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, object] = {}

    def fake_docker(container: str, command: list[str], timeout: int = 60) -> str:
        seen["container"] = container
        seen["command"] = command
        assert command[0] == "sh"
        assert "ip link set eth3 up" in command[2]
        return "OK\n"

    monkeypatch.setattr(
        "netenforcer.remediacion.l2switch_rollback.extract_via_docker",
        fake_docker,
    )
    detail = apply_l2_sot("acc2", _SOT_ACC2)
    assert seen["container"] == "clab-netenforcer-dev-acc2"
    assert "members=3" in detail


def test_rollback_host_l2_verifies_sync(tmp_path: Path) -> None:
    sot_path = tmp_path / "l2" / "acc2.conf"
    sot_path.parent.mkdir(parents=True)
    sot_path.write_text(_SOT_ACC2, encoding="utf-8")
    entry = SotEntry("acc2", "l2switch", "l2/acc2.conf")
    settings = MagicMock()
    settings.sot_root = tmp_path
    settings.extracted_configs_dir = tmp_path / "extracted"
    device = MagicMock()
    device.status = "drift"
    device.last_check = "2026-10-31T00:00:00Z"

    with (
        patch("netenforcer.remediacion.rollback.get_entry", return_value=entry),
        patch("netenforcer.dashboard.service.get_device", return_value=device),
        patch(
            "netenforcer.remediacion.rollback.apply_l2_sot",
            return_value="bridges=1 members=3 ifaces=4",
        ) as apply_mock,
        patch(
            "netenforcer.remediacion.rollback.extract_via_docker",
            return_value=_SOT_ACC2,
        ),
        patch(
            "netenforcer.remediacion.rollback._git_sot_commit",
            return_value="abc1234",
        ),
    ):
        result = rollback_host(
            "acc2",
            operator="cristian",
            reason="prueba rollback L2 DRIFT-ACC2-L2-01",
            confirm="acc2",
            settings=settings,
        )
    apply_mock.assert_called_once()
    assert result.status == "applied"
    assert result.verification_status == "sync"
    assert "members=3" in (result.detail or "")


def test_rollback_host_l2_rejects_simulate(tmp_path: Path) -> None:
    sot_path = tmp_path / "l2" / "acc1.conf"
    sot_path.parent.mkdir(parents=True)
    sot_path.write_text(_SOT_ACC2, encoding="utf-8")
    entry = SotEntry("acc1", "l2switch", "l2/acc1.conf")
    settings = MagicMock()
    settings.sot_root = tmp_path
    settings.extracted_configs_dir = tmp_path
    with (
        patch("netenforcer.remediacion.rollback.get_entry", return_value=entry),
        patch(
            "netenforcer.dashboard.service.get_device",
            return_value=MagicMock(status="drift", last_check=None),
        ),
        pytest.raises(RollbackError, match="simulación"),
    ):
        rollback_host(
            "acc1",
            operator="cristian",
            reason="intento simular L2 no soportado",
            confirm="acc1",
            simulate=True,
            settings=settings,
        )
