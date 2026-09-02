"""Tests del Diff Engine (LCS)."""

from netenforcer.diff_engine.compare import compare_configs
from netenforcer.diff_engine.normalize import normalize_config


def test_normalize_quita_ruido_vtysh() -> None:
    """Encabezados de vtysh no entran al LCS."""
    text = (
        "Building configuration...\n"
        "Current configuration:\n"
        "hostname r1\n"
        "!\n"
        "end\n"
    )
    assert normalize_config(text) == ["hostname r1"]


def test_normalize_ignora_bom_y_building() -> None:
    """UTF-8 BOM de PowerShell no debe marcar drift."""
    text = "\ufeffBuilding configuration...\nhostname r1\n"
    assert normalize_config(text) == ["hostname r1"]


def test_normalize_iptables_filtra_nat_y_state() -> None:
    """iptables-save: solo filter, sin contadores ni módulo state legacy."""
    raw = """# comment
*filter
:FORWARD DROP [12:34]
-A FORWARD -m state --state RELATED,ESTABLISHED -j ACCEPT
COMMIT
*nat
:PREROUTING ACCEPT [0:0]
COMMIT
"""
    assert normalize_config(raw, kind="iptables") == [
        "*filter",
        ":FORWARD DROP [0:0]",
        "-A FORWARD -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT",
        "COMMIT",
    ]


def test_compare_fw1_sin_drift() -> None:
    """SoT y running fw1 equivalentes tras normalizar iptables."""
    sot = """*filter
:FORWARD DROP [0:0]
-A FORWARD -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
COMMIT
"""
    running = """*filter
:FORWARD DROP [99:1]
-A FORWARD -m state --state RELATED,ESTABLISHED -j ACCEPT
COMMIT
"""
    result = compare_configs("fw1", sot, running, kind="iptables")
    assert result.has_drift is False


def test_compare_sin_drift() -> None:
    """SoT y running equivalentes tras normalizar."""
    sot = "hostname r1\ninterface eth1\n ip address 10.1.12.1/24\n"
    running = (
        "Building configuration...\n"
        "hostname r1\n"
        "interface eth1\n"
        " ip address 10.1.12.1/24\n"
        "end\n"
    )
    result = compare_configs("r1", sot, running)
    assert result.has_drift is False
    assert result.equal_count == 3


def test_compare_detecta_linea_faltante() -> None:
    """Una línea solo en SoT es delete."""
    sot = "hostname r1\ninterface eth1\n"
    running = "hostname r1\n"
    result = compare_configs("r1", sot, running)
    assert any(c.operation == "delete" and "interface eth1" in c.line for c in result.changes)
    """Una IP solo en running es insert high."""
    sot = "hostname r1\ninterface eth1\n"
    running = "hostname r1\ninterface eth1\n ip address 10.9.9.9/24\n"
    result = compare_configs("r1", sot, running)
    assert result.has_drift is True
    assert any(c.operation == "insert" and "10.9.9.9" in c.line for c in result.changes)
    assert any(c.severity == "high" for c in result.changes)
