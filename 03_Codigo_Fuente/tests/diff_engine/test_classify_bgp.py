"""Severidad de las líneas BGP en el drift de FRR."""

from __future__ import annotations

import pytest

from netenforcer.diff_engine.classify import classify_line


@pytest.mark.parametrize(
    "line",
    [
        "router bgp 65001",
        "bgp router-id 1.1.1.1",
        "neighbor 203.0.113.1 remote-as 65100",
        "neighbor 203.0.113.1 route-map RM-ISP-IN in",
        "address-family ipv4 unicast",
        "ip prefix-list PL-ISP-IN seq 30 deny 10.0.0.0/8 le 32",
        "route-map RM-ISP-OUT permit 10",
        "match ip address prefix-list PL-PROPIOS",
        "ip route 198.51.100.0/24 Null0",
    ],
)
def test_bgp_es_alta(line: str) -> None:
    """Vecinos, políticas y filtros BGP cambian el enrutamiento de borde: severidad alta."""
    assert classify_line(line) == "high"


def test_linea_sin_impacto_sigue_baja() -> None:
    """Las líneas sin efecto en el enrutamiento no suben de severidad."""
    assert classify_line("description CHG-PROMOTE-20261017") == "low"
