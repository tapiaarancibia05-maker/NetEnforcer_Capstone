"""Switches de acceso L2 (acc1–acc3, sw-transito-aaa): extract, normalización, severidad y diff."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from netenforcer.diff_engine.classify import classify_line
from netenforcer.diff_engine.compare import compare_configs
from netenforcer.diff_engine.normalize import normalize_config
from netenforcer.extractor.l2switch import L2SwitchExtractor
from netenforcer.extractor.runner import _EXTRACTORS

_SOT = """# Source of Truth — acc1 (switch de acceso L2)
# Promovido ticket=SOT-QA at=2026-10-26T00:00:00Z

hostname acc1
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


def test_extractor_l2_usa_docker_sin_gestion(monkeypatch: pytest.MonkeyPatch) -> None:
    """Se extrae por docker exec con un script sh que omite eth0 (gestión) y lo."""

    def fake_docker(container: str, command: list[str], timeout: int = 60) -> str:
        assert container == "clab-netenforcer-dev-acc1"
        assert command[:2] == ["sh", "-c"]
        assert "/sys/class/net" in command[2]
        assert "lo|eth0) continue" in command[2]
        return "hostname acc1\nbridge br0 member eth1\n"

    monkeypatch.setattr("netenforcer.extractor.l2switch.extract_via_docker", fake_docker)
    task = MagicMock()
    task.host.name = "acc1"
    task.host.data = {"container": "clab-netenforcer-dev-acc1"}
    assert "bridge br0 member eth1" in L2SwitchExtractor().extract(task)


def test_extractor_l2_sin_container_falla() -> None:
    """Sin data.container no hay cómo llegar al switch del lab."""
    task = MagicMock()
    task.host.name = "acc1"
    task.host.data = {}
    with pytest.raises(RuntimeError, match="data.container"):
        L2SwitchExtractor().extract(task)


def test_grupo_l2switch_tiene_extractor() -> None:
    """El grupo de inventario ``l2switch`` usa el extractor L2."""
    assert _EXTRACTORS["l2switch"] is L2SwitchExtractor


def test_normalizacion_quita_cabecera_y_espacios() -> None:
    """La cabecera de la SoT es comentario y los espacios extra no son drift."""
    lines = normalize_config(_SOT.replace("member eth3", "member   eth3  "), kind="l2switch")
    assert lines[0] == "hostname acc1"
    assert "bridge br0 member eth3" in lines
    assert not any(line.startswith("#") for line in lines)


@pytest.mark.parametrize(
    ("line", "severity"),
    [
        ("bridge br0 member eth3", "high"),
        ("interface eth2 admin down", "high"),
        ("interface eth3 master br0", "high"),
        ("interface br0 ip address 10.1.10.2/24", "high"),
        ("bridge br0 stp_state 1", "medium"),
        ("interface eth1 mtu 1500", "medium"),
        ("hostname acc9", "medium"),
    ],
)
def test_severidad_l2(line: str, severity: str) -> None:
    """Puertos fuera del bridge o apagados cortan la LAN: alta; parámetros del bridge: media."""
    assert classify_line(line, kind="l2switch") == severity


def test_puerto_apagado_y_sacado_del_bridge_es_drift_alto() -> None:
    """Escenario de drift: eth3 apagado y fuera de br0 (host sin red)."""
    running = (
        _SOT.replace("bridge br0 member eth3\n", "")
        .replace("interface eth3 admin up", "interface eth3 admin down")
        .replace("interface eth3 master br0\n", "")
    )
    diff = compare_configs("acc1", _SOT, running, kind="l2switch")
    assert diff.has_drift
    cambios = {(c.operation, c.line) for c in diff.changes}
    assert ("delete", "bridge br0 member eth3") in cambios
    assert ("insert", "interface eth3 admin down") in cambios
    assert all(c.severity == "high" for c in diff.changes)


def test_sin_cambios_no_hay_drift() -> None:
    """El mismo estado que la SoT (sin cabecera) no es drift."""
    running = "\n".join(_SOT.splitlines()[3:])
    assert not compare_configs("acc1", _SOT, running, kind="l2switch").has_drift


def test_promote_l2_escribe_cabecera_y_lineas() -> None:
    """La SoT promovida de un switch L2 lleva cabecera comentada y vuelve a comparar sin drift."""
    from netenforcer.config.sot_registry import SotEntry
    from netenforcer.sot.promote import _build_sot_body

    entry = SotEntry("acc1", "l2switch", "l2/acc1.conf")
    body = _build_sot_body(entry, "\n".join(_SOT.splitlines()[3:]), "SOT-QA")
    assert body.startswith("# Source of Truth — acc1 (switch de acceso L2)")
    assert "ticket=SOT-QA" in body
    assert not compare_configs("acc1", body, _SOT, kind="l2switch").has_drift
