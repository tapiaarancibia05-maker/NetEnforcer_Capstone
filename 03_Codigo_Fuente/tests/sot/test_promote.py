"""Tests del promote SoT (cambio planificado → Git)."""

from __future__ import annotations

from pathlib import Path

import pytest

from netenforcer.config.settings import Settings
from netenforcer.sot.promote import PromoteError, promote_host


@pytest.fixture
def sot_workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    """Árbol temporal SoT + extracts + registro vía Settings."""
    sot_root = tmp_path / "04_Source_of_Truth"
    (sot_root / "frr").mkdir(parents=True)
    (sot_root / "fw1").mkdir(parents=True)
    extracts = tmp_path / "extracted_configs"
    extracts.mkdir()

    (sot_root / "frr" / "r1.conf").write_text(
        "hostname r1\ninterface eth1\nip address 10.1.12.1/24\nexit\n",
        encoding="utf-8",
    )
    (sot_root / "fw1" / "fw1.rules").write_text(
        "*filter\n:FORWARD DROP [0:0]\nCOMMIT\n",
        encoding="utf-8",
    )
    (sot_root / "meraki").mkdir()
    (sot_root / "meraki" / "netenforcer_duoc.txt").write_text(
        "device MX PRIMARY\n",
        encoding="utf-8",
    )

    settings = Settings(
        sot_root=sot_root,
        extracted_configs_dir=extracts,
        nornir_inventory_dir=tmp_path / "inventory",
    )
    monkeypatch.setattr("netenforcer.sot.promote.get_settings", lambda: settings)
    return settings


def test_promote_r1_dry_run_shows_drift(sot_workspace: Settings) -> None:
    """Dry-run no escribe; detecta línea extra en el extract."""
    extract = sot_workspace.extracted_configs_dir / "r1_20260925T000000Z.txt"
    extract.write_text(
        "Building configuration...\n"
        "hostname r1\n"
        "interface eth1\n"
        "ip address 10.1.12.1/24\n"
        "exit\n"
        "interface eth2\n"
        "description PLANIFICADO\n"
        "ip address 10.1.13.1/24\n"
        "exit\n",
        encoding="utf-8",
    )
    sot_before = (sot_workspace.sot_root / "frr" / "r1.conf").read_text(encoding="utf-8")

    result = promote_host("r1", "CHG-100", dry_run=True, settings=sot_workspace)

    assert result.dry_run is True
    assert result.wrote is False
    assert result.diff_before.has_drift
    assert any("PLANIFICADO" in c.line for c in result.diff_before.changes)
    assert (sot_workspace.sot_root / "frr" / "r1.conf").read_text(encoding="utf-8") == sot_before
    assert "CHG-100" in result.commit_hint


def test_promote_r1_writes_normalized_sot(sot_workspace: Settings) -> None:
    """Promote escribe SoT sin encabezado vtysh y queda sin drift."""
    extract = sot_workspace.extracted_configs_dir / "r1_20260925T000001Z.txt"
    extract.write_text(
        "Building configuration...\n"
        "hostname r1\n"
        "interface eth1\n"
        "ip address 10.1.12.1/24\n"
        "exit\n",
        encoding="utf-8",
    )

    result = promote_host("r1", "CHG-101", dry_run=False, settings=sot_workspace)

    assert result.wrote is True
    body = result.sot_path.read_text(encoding="utf-8")
    assert "Building configuration" not in body
    assert "hostname r1" in body
    from netenforcer.diff_engine.compare import compare_configs

    after = compare_configs("r1", body, extract.read_text(encoding="utf-8"), kind="frr")
    assert after.has_drift is False


def test_promote_meraki_blocked_without_force(sot_workspace: Settings) -> None:
    """Meraki demo no se promueve sin --force."""
    (sot_workspace.extracted_configs_dir / "meraki").mkdir()
    (sot_workspace.extracted_configs_dir / "meraki" / "latest.txt").write_text(
        "device MX PRIMARY\n",
        encoding="utf-8",
    )
    with pytest.raises(PromoteError, match="bloqueado"):
        promote_host("meraki", "CHG-999", settings=sot_workspace)


def test_promote_requires_ticket(sot_workspace: Settings) -> None:
    """Ticket vacío falla."""
    with pytest.raises(PromoteError, match="ticket"):
        promote_host("r1", "  ", settings=sot_workspace)


def test_promote_fw1_iptables(sot_workspace: Settings) -> None:
    """Promote fw1 escribe tabla filter normalizada."""
    extract = sot_workspace.extracted_configs_dir / "fw1_20260925T000002Z.txt"
    extract.write_text(
        "# Generated\n"
        "*filter\n"
        ":INPUT ACCEPT [1:2]\n"
        ":FORWARD DROP [0:0]\n"
        ":OUTPUT ACCEPT [0:0]\n"
        "-A FORWARD -i eth1 -o eth2 -p icmp -j ACCEPT\n"
        "COMMIT\n",
        encoding="utf-8",
    )
    result = promote_host("fw1", "CHG-200", settings=sot_workspace)
    assert result.wrote is True
    body = result.sot_path.read_text(encoding="utf-8")
    assert "*filter" in body
    assert "CHG-200" in body
    assert "[0:0]" in body
