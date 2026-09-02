"""Tests unitarios del extractor (sin SSH real)."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from netenforcer.extractor.base import ConfigExtractor
from netenforcer.extractor.frr import FrrExtractor
from netenforcer.extractor.iptables import IptablesExtractor
from netenforcer.extractor.srlinux import SrlinuxExtractor


def test_config_extractor_es_abstracta() -> None:
    """No se puede instanciar la clase base sin implementar extract."""
    with pytest.raises(TypeError):
        ConfigExtractor()  # type: ignore[abstract]


def test_srlinux_extractor_usa_netmiko() -> None:
    """Sin contenedor Docker, SrlinuxExtractor usa Netmiko."""
    fake_inner = MagicMock()
    fake_inner.failed = False
    fake_inner.result = "interface ethernet-1/1\n"

    fake_multi = MagicMock()
    fake_multi.__getitem__.return_value = fake_inner

    task = MagicMock()
    task.host.name = "srl1"
    task.host.data = {}
    task.run.return_value = fake_multi

    text = SrlinuxExtractor().extract(task)
    assert "ethernet-1/1" in text
    task.run.assert_called_once()


def test_frr_extractor_usa_netmiko() -> None:
    """Sin contenedor Docker, FrrExtractor usa Netmiko."""
    fake_inner = MagicMock()
    fake_inner.failed = False
    fake_inner.result = "router ospf\n"

    fake_multi = MagicMock()
    fake_multi.__getitem__.return_value = fake_inner

    task = MagicMock()
    task.host.name = "r1"
    task.host.data = {}
    task.run.return_value = fake_multi

    text = FrrExtractor().extract(task)
    assert "ospf" in text


def test_frr_extractor_usa_docker_si_hay_container(monkeypatch: pytest.MonkeyPatch) -> None:
    """Con data.container, se extrae por docker exec y no por SSH."""

    def fake_docker(container: str, command: list[str], timeout: int = 60) -> str:
        assert container == "clab-netenforcer-dev-r1"
        assert "vtysh" in command
        return "hostname r1\n"

    monkeypatch.setattr(
        "netenforcer.extractor.frr.extract_via_docker",
        fake_docker,
    )
    task = MagicMock()
    task.host.name = "r1"
    task.host.data = {"container": "clab-netenforcer-dev-r1"}
    text = FrrExtractor().extract(task)
    assert "hostname r1" in text
    task.run.assert_not_called()


def test_iptables_extractor_usa_docker(monkeypatch: pytest.MonkeyPatch) -> None:
    """fw1 extrae iptables-save -t filter por docker exec."""

    def fake_docker(container: str, command: list[str], timeout: int = 60) -> str:
        assert container == "clab-netenforcer-dev-fw1"
        assert command == ["iptables-save", "-t", "filter"]
        return "*filter\n:FORWARD DROP [0:0]\nCOMMIT\n"

    monkeypatch.setattr(
        "netenforcer.extractor.iptables.extract_via_docker",
        fake_docker,
    )
    task = MagicMock()
    task.host.name = "fw1"
    task.host.data = {"container": "clab-netenforcer-dev-fw1"}
    text = IptablesExtractor().extract(task)
    assert "*filter" in text
