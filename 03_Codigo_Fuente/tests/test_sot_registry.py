"""SoT registry según NETENFORCER_AMBIENTE."""

from __future__ import annotations

from netenforcer.config.settings import Settings
from netenforcer.config.sot_registry import get_entry, iter_entries


def test_prd_incluye_sw1_y_no_fwa() -> None:
    """Ambiente vacío/prd = lab canónico."""
    s = Settings(netenforcer_ambiente="")
    ids = [e.host_id for e in iter_entries(s)]
    assert ids == ["r1", "r2", "r3", "r4", "sw1", "fw1", "meraki"]
    assert get_entry("sw1", s) is not None
    assert get_entry("fwa", s) is None


def test_qa_incluye_isp_fwa_fwb_meraki_sin_sw1() -> None:
    """Ambiente qa = topo HA: core + ISP + fwa/fwb + Meraki (MX/MS)."""
    s = Settings(netenforcer_ambiente="qa")
    ids = [e.host_id for e in iter_entries(s)]
    assert ids == [
        "r1",
        "r2",
        "r3",
        "r4",
        "isp1",
        "isp2",
        "fw1",
        "fwa",
        "fwb",
        "meraki",
    ]
    assert get_entry("sw1", s) is None
    fwa = get_entry("fwa", s)
    assert fwa is not None and fwa.kind == "iptables"
    assert fwa.relative_path == "fw/fwa.rules"
    isp1 = get_entry("isp1", s)
    assert isp1 is not None and isp1.kind == "frr"
    assert isp1.relative_path == "frr/isp1.conf"
