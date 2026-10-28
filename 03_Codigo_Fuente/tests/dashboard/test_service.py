"""Tests del servicio del dashboard (inventario + SoT + extracts -> DeviceDetail)."""

from __future__ import annotations

from pathlib import Path

from netenforcer.config.settings import Settings
from netenforcer.dashboard.service import get_device, list_devices

_HOSTS_YAML = """
r1:
  hostname: 172.20.20.21
  groups:
    - frr
r2:
  hostname: 172.20.20.22
  groups:
    - frr
sin_sot:
  hostname: 172.20.20.99
  groups:
    - frr
"""


def _build_settings(tmp_path: Path) -> Settings:
    inventory_dir = tmp_path / "inventory"
    sot_root = tmp_path / "sot_root"
    frr_dir = sot_root / "frr"
    extracted_dir = tmp_path / "extracted"
    inventory_dir.mkdir()
    frr_dir.mkdir(parents=True)
    extracted_dir.mkdir()
    (inventory_dir / "hosts.yaml").write_text(_HOSTS_YAML, encoding="utf-8")
    (frr_dir / "r1.conf").write_text("hostname r1\ninterface eth1\n", encoding="utf-8")
    (frr_dir / "r2.conf").write_text("hostname r2\n", encoding="utf-8")
    return Settings(
        nornir_inventory_dir=inventory_dir,
        sot_root=sot_root,
        sot_dir=frr_dir,
        extracted_configs_dir=extracted_dir,
    )


def test_host_sin_sot_queda_fuera(tmp_path: Path) -> None:
    """`sin_sot` está en hosts.yaml pero no tiene .conf: no se monitorea."""
    settings = _build_settings(tmp_path)
    ids = [d.id for d in list_devices(settings)]
    assert "sin_sot" not in ids
    assert set(ids) == {"r1", "r2"}


def test_host_sin_extract_es_no_data(tmp_path: Path) -> None:
    """Con SoT pero sin extract, el estado es `no-data` y el diff está vacío."""
    settings = _build_settings(tmp_path)
    device = get_device("r1", settings)
    assert device is not None
    assert device.status == "no-data"
    assert device.diff == []


def test_extract_igual_a_sot_es_sync(tmp_path: Path) -> None:
    """Extract idéntico al SoT (tras normalizar) da `sync` y solo líneas unchanged."""
    settings = _build_settings(tmp_path)
    (settings.extracted_configs_dir / "r1_20260830T000000Z.txt").write_text(
        "Building configuration...\nhostname r1\ninterface eth1\nend\n", encoding="utf-8"
    )
    device = get_device("r1", settings)
    assert device is not None
    assert device.status == "sync"
    assert all(line.type == "unchanged" for line in device.diff)


def test_extract_con_cambios_es_drift(tmp_path: Path) -> None:
    """Una línea agregada en el equipo se marca `added` y dispara drift."""
    settings = _build_settings(tmp_path)
    (settings.extracted_configs_dir / "r2_20260830T000000Z.txt").write_text(
        "hostname r2\nno ip domain-lookup\n", encoding="utf-8"
    )
    device = get_device("r2", settings)
    assert device is not None
    assert device.status == "drift"
    added = [line for line in device.diff if line.type == "added"]
    assert any("no ip domain-lookup" in line.text for line in added)


def test_get_device_inexistente_devuelve_none(tmp_path: Path) -> None:
    settings = _build_settings(tmp_path)
    assert get_device("no-existe", settings) is None


def test_meraki_fuera_de_hosts_se_compara_con_sot(tmp_path: Path) -> None:
    """Meraki no está en el inventario SSH: igual entra al dashboard vía SoT."""
    settings = _build_settings(tmp_path)
    meraki_sot = settings.sot_root / "meraki"
    meraki_sot.mkdir()
    (meraki_sot / "netenforcer_duoc.txt").write_text("vlan 1\n name Default\n", encoding="utf-8")
    extracted = settings.extracted_configs_dir / "meraki"
    extracted.mkdir()
    (extracted / "latest.txt").write_text("vlan 1\n name Default_Prueba\n", encoding="utf-8")

    device = get_device("meraki", settings)
    assert device is not None
    assert device.status == "drift"
    assert device.type == "Cisco Meraki MX"
    removed = [line.text for line in device.diff if line.type == "removed"]
    added = [line.text for line in device.diff if line.type == "added"]
    assert any("name Default" in text and "Prueba" not in text for text in removed)
    assert any("Default_Prueba" in text for text in added)


def test_meraki_nuevo_dispositivo_tiene_diff_propio(tmp_path: Path) -> None:
    """Un switch nuevo en el extract aparece como hijo meraki-<serial> en drift."""
    settings = _build_settings(tmp_path)
    meraki_sot = settings.sot_root / "meraki"
    meraki_sot.mkdir()
    (meraki_sot / "netenforcer_duoc.txt").write_text(
        "organization Demo\n"
        "device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA\n"
        "network Lab\n",
        encoding="utf-8",
    )
    extracted = settings.extracted_configs_dir / "meraki"
    extracted.mkdir()
    (extracted / "latest.txt").write_text(
        "organization Demo\n"
        "device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA\n"
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD\n"
        "network Lab\n",
        encoding="utf-8",
    )

    child = get_device("meraki-q2dx-xlmj-7ggd", settings)
    assert child is not None
    assert child.status == "drift"
    assert child.role == "MS"
    assert any(line.type == "added" and "Perimetral 1" in line.text for line in child.diff)

    # Alta de otro equipo: el MX no hereda líneas ``device`` (solo red compartida).
    known = get_device("meraki-q2jn-aaaa-aaaa", settings)
    assert known is not None
    assert known.status == "sync"


def test_puerto_de_switch_cambiado_pone_en_drift_solo_a_ese_switch(tmp_path: Path) -> None:
    """Un puerto habilitado fuera de la SoT marca al switch que lo tiene, no al otro."""
    settings = _build_settings(tmp_path)
    base = (
        "organization Demo\n"
        "device MX100_Primario model MX100 serial Q2JN-AAAA-AAAA\n"
        "device Perimetral 1 model MS120-24 serial Q2DX-1111-1111\n"
        "device Perimetral 2 model MS120-24 serial Q2DX-2222-2222\n"
        "network Lab\n"
        "firewall deny any Any:Any -> Any:Any LB11\n"
        "switch-port Perimetral 1 15 disabled access vlan 999 voice None\n"
        "switch-port Perimetral 2 15 disabled access vlan 999 voice None\n"
    )
    meraki_sot = settings.sot_root / "meraki"
    meraki_sot.mkdir()
    (meraki_sot / "netenforcer_duoc.txt").write_text(base, encoding="utf-8")
    extracted = settings.extracted_configs_dir / "meraki"
    extracted.mkdir()
    (extracted / "latest.txt").write_text(
        base.replace(
            "switch-port Perimetral 1 15 disabled access vlan 999",
            "switch-port Perimetral 1 15 enabled access vlan 10",
        ),
        encoding="utf-8",
    )

    p1 = get_device("meraki-q2dx-1111-1111", settings)
    assert p1 is not None and p1.status == "drift"
    assert any(x.type == "added" and "15 enabled" in x.text for x in p1.diff)
    p2 = get_device("meraki-q2dx-2222-2222", settings)
    mx = get_device("meraki-q2jn-aaaa-aaaa", settings)
    assert p2 is not None and p2.status == "sync"
    assert mx is not None and mx.status == "sync"


def test_meraki_hijos_heredan_drift_de_vlan(tmp_path: Path) -> None:
    """VLAN nueva en la red marca MX y Perimetral en drift (iconos del front)."""
    settings = _build_settings(tmp_path)
    meraki_sot = settings.sot_root / "meraki"
    meraki_sot.mkdir()
    (meraki_sot / "netenforcer_duoc.txt").write_text(
        "organization Demo\n"
        "device MX100_Primario model MX100 serial Q2JN-STXX-JB35\n"
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD\n"
        "network Lab\n"
        "vlan 1\n"
        " name Default\n",
        encoding="utf-8",
    )
    extracted = settings.extracted_configs_dir / "meraki"
    extracted.mkdir()
    (extracted / "latest.txt").write_text(
        "organization Demo\n"
        "device MX100_Primario model MX100 serial Q2JN-STXX-JB35\n"
        "device Perimetral 1 model MS120-24 serial Q2DX-XLMJ-7GGD\n"
        "network Lab\n"
        "vlan 1\n"
        " name Default\n"
        "vlan 66\n"
        " name Default_Prueba\n"
        " subnet 10.10.66.0/24\n",
        encoding="utf-8",
    )

    mx = get_device("meraki-q2jn-stxx-jb35", settings)
    ms = get_device("meraki-q2dx-xlmj-7ggd", settings)
    assert mx is not None and mx.status == "drift"
    assert ms is not None and ms.status == "drift"
    assert any(line.type == "added" and "vlan 66" in line.text for line in mx.diff)

    # Pestaña SoT: proyección aprobada (sin VLAN 66) por serial.
    assert any("vlan 1" in line for line in mx.sot_lines)
    assert not any("vlan 66" in line for line in mx.sot_lines)
    assert any("Q2JN-STXX-JB35" in line.upper() for line in mx.sot_lines)
    assert any("Q2DX-XLMJ-7GGD" in line.upper() for line in ms.sot_lines)
    # Un MS no arrastra la línea device del MX en su SoT proyectada.
    assert not any("Q2JN-STXX-JB35" in line.upper() for line in ms.sot_lines)


def test_host_frr_expone_sot_lines_aunque_no_haya_extract(tmp_path: Path) -> None:
    """Sin extract sigue habiendo baseline SoT para la pestaña Source of Truth."""
    settings = _build_settings(tmp_path)
    device = get_device("r1", settings)
    assert device is not None
    assert device.status == "no-data"
    assert any("hostname r1" in line for line in device.sot_lines)
    assert device.running_lines == []


def test_meraki_ap_solo_online_offline_sin_sot(tmp_path: Path) -> None:
    """AP (MR) no se versiona en SoT: estado Online/Offline y sin diff."""
    settings = _build_settings(tmp_path)
    meraki_sot = settings.sot_root / "meraki"
    meraki_sot.mkdir()
    (meraki_sot / "netenforcer_duoc.txt").write_text(
        "organization Demo\n"
        "device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA\n"
        "network Lab\n"
        "vlan 1\n"
        " name Default\n",
        encoding="utf-8",
    )
    extracted = settings.extracted_configs_dir / "meraki"
    extracted.mkdir()
    (extracted / "latest.txt").write_text(
        "organization Demo\n"
        "device MX PRIMARY model MX100 serial Q2JN-AAAA-AAAA\n"
        "device AP1 model MR42 serial Q2XX-AP01-AP01\n"
        "network Lab\n"
        "vlan 1\n"
        " name Default\n",
        encoding="utf-8",
    )
    (extracted / "latest.json").write_text(
        '{"organizations":[{"devices":['
        '{"serial":"Q2XX-AP01-AP01","model":"MR42","name":"AP1","status":"online"},'
        '{"serial":"Q2JN-AAAA-AAAA","model":"MX100","name":"MX PRIMARY","status":"online"}'
        "]}]}",
        encoding="utf-8",
    )

    ap = get_device("meraki-q2xx-ap01-ap01", settings)
    assert ap is not None
    assert ap.role == "AP"
    assert ap.status == "online"
    assert ap.diff == []
    assert ap.sot_lines == []

    # El AP nuevo no pone en drift a la red agregada ``meraki``.
    net = get_device("meraki", settings)
    assert net is not None
    assert net.status == "sync"
