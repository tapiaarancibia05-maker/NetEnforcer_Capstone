"""Tests de descubrimiento de dispositivos Meraki nuevos."""

from __future__ import annotations

from netenforcer.diff_engine.classify import classify_line
from netenforcer.diff_engine.meraki_devices import (
    new_devices_vs_sot,
    parse_meraki_devices,
)
from netenforcer.diff_engine.normalize import normalize_config


def test_parse_and_detect_new_switch() -> None:
    sot = normalize_config(
        "organization Demo\n"
        "device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA\n"
        "network Lab\n",
        kind="meraki",
    )
    extract = normalize_config(
        "organization Demo\n"
        "device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA\n"
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD\n"
        "network Lab\n",
        kind="meraki",
    )
    devices = parse_meraki_devices(extract)
    assert len(devices) == 2
    news = new_devices_vs_sot(sot, extract)
    assert len(news) == 1
    assert news[0].name == "Perimetral 1"
    assert news[0].device_id == "meraki-q2dx-xlmj-7ggd"


def test_device_line_is_high_severity() -> None:
    assert (
        classify_line(
            "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD",
            kind="meraki",
        )
        == "high"
    )
